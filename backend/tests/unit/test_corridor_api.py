"""Koridor POI uçları (HTTP): kimlik, sahiplik, filtre, sayfalama, önbellek ve hata biçimi.

Veritabanı yerine bellek içi taklitler kullanılır; PostGIS sorgusu
tests/integration/test_corridor_database.py dosyasında gerçek veritabanında doğrulanır.
"""

import dataclasses
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from geoalchemy2.shape import from_shape
from redis.exceptions import RedisError
from shapely.geometry import Point

from app.api.cookies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.api.deps import get_auth_service, get_corridor_service, get_rate_limiter
from app.core.config import Settings
from app.main import create_app
from app.models.poi import Poi, PoiCategory, PoiTranslation
from app.repositories.auth_store import AuthStore
from app.repositories.poi_repository import CorridorRow
from app.services.auth_service import AuthService
from app.services.corridor_service import CorridorPoiService, CorridorQuery
from app.services.rate_limit import RateLimiter

ROUTE_ID = 5
SIGNUP = {"email": "gezgin@example.com", "password": "Guvenli-1234", "display_name": "Gezgin"}


class FakeRouteRepository:
    """`exists_for_owner` sözleşmesi: rota kimliği -> sahip kimliği."""

    def __init__(self) -> None:
        self.owners: dict[int, int] = {}

    async def exists_for_owner(self, route_id: int, owner_id: int) -> bool:
        return self.owners.get(route_id) == owner_id


class FakePoiRepository:
    """`list_corridor_pois` taklidi: filtre, konuma göre sıralama ve OFFSET/LIMIT uygular."""

    def __init__(self) -> None:
        self.rows: list[CorridorRow] = []
        self.calls: list[dict[str, Any]] = []

    async def list_corridor_pois(
        self,
        *,
        route_id: int,
        distance_m: float,
        categories: tuple[PoiCategory, ...],
        limit: int,
        offset: int,
    ) -> list[CorridorRow]:
        self.calls.append(
            {
                "route_id": route_id,
                "distance_m": distance_m,
                "categories": categories,
                "limit": limit,
                "offset": offset,
            }
        )
        selected = [row for row in self.rows if not categories or row.poi.category in categories]
        selected.sort(key=lambda row: (row.position, row.poi.id))
        return selected[offset : offset + limit]


class MemoryCache:
    """Redis'in `get`/`set` alt kümesi. `fail` açılınca her işlem Redis hatası fırlatır."""

    def __init__(self) -> None:
        self.data: dict[str, str] = {}
        self.fail = False

    async def get(self, key: str) -> str | None:
        if self.fail:
            raise RedisError("bağlantı yok")
        return self.data.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> bool:
        if self.fail:
            raise RedisError("bağlantı yok")
        self.data[key] = value
        return True


def _poi(
    poi_id: int,
    category: PoiCategory,
    lng: float,
    lat: float,
    position: float,
    tr_name: str | None,
    en_name: str | None = None,
) -> CorridorRow:
    poi = Poi(id=poi_id, category=category, location=from_shape(Point(lng, lat), srid=4326))
    translations: list[PoiTranslation] = []
    if tr_name is not None:
        translations.append(PoiTranslation(locale="tr", name=tr_name, description=None))
    if en_name is not None:
        translations.append(PoiTranslation(locale="en", name=en_name, description=None))
    poi.translations = translations
    return CorridorRow(poi=poi, distance_m=120.04, position=position)


def _sample_rows() -> list[CorridorRow]:
    return [
        _poi(10, PoiCategory.CAFE, 28.9756, 41.0068, 0.7, "Çay bahçesi", "Tea garden"),
        _poi(11, PoiCategory.HOTEL, 28.9790, 41.0100, 0.2, "Butik otel"),
        _poi(12, PoiCategory.CAFE, 28.9768, 41.0054, 0.5, "Kafe"),
        _poi(14, PoiCategory.RESTAURANT, 28.9738, 41.0251, 0.4, "Lokanta"),
    ]


@pytest.fixture
def routes() -> FakeRouteRepository:
    return FakeRouteRepository()


@pytest.fixture
def pois() -> FakePoiRepository:
    return FakePoiRepository()


@pytest.fixture
def cache() -> MemoryCache:
    return MemoryCache()


@pytest.fixture
def corridor(
    routes: FakeRouteRepository,
    pois: FakePoiRepository,
    cache: MemoryCache,
    settings: Settings,
) -> CorridorPoiService:
    return CorridorPoiService(
        routes=routes,  # type: ignore[arg-type]
        pois=pois,  # type: ignore[arg-type]
        redis=cache,  # type: ignore[arg-type]
        settings=settings,
    )


@pytest.fixture
def client(
    auth_service: AuthService,
    store: AuthStore,
    corridor: CorridorPoiService,
) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_rate_limiter] = lambda: RateLimiter(store)
    app.dependency_overrides[get_corridor_service] = lambda: corridor
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client


def _login(client: TestClient) -> int:
    client.get("/api/v1/auth/csrf")
    token = client.cookies.get(CSRF_COOKIE_NAME)
    assert token
    response = client.post("/api/v1/auth/register", json=SIGNUP, headers={CSRF_HEADER_NAME: token})
    assert response.status_code == 201
    return int(response.json()["id"])


def _get(client: TestClient, route_id: int = ROUTE_ID, **params: Any) -> Any:
    return client.get(f"/api/v1/routes/{route_id}/corridor-pois", params=params or None)


def test_anonymous_request_is_rejected(client: TestClient, routes: FakeRouteRepository) -> None:
    routes.owners[ROUTE_ID] = 1

    response = _get(client)

    assert response.status_code == 401
    assert response.json() == {"error": {"code": "not_authenticated"}}


def test_owner_gets_pois_ordered_along_route(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    owner_id = _login(client)
    routes.owners[ROUTE_ID] = owner_id
    pois.rows = _sample_rows()

    response = _get(client)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["X-Cache"] == "MISS"
    body = response.json()
    assert [item["id"] for item in body["items"]] == [11, 14, 12, 10]
    assert body["items"][0]["distance_m"] == pytest.approx(120.0)
    assert body["items"][0]["position"] == pytest.approx(0.2)
    assert body["limit"] == 100
    assert body["offset"] == 0
    assert body["has_more"] is False


def test_second_identical_request_is_served_from_cache(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()

    first = _get(client)
    second = _get(client)

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    assert second.json() == first.json()
    assert len(pois.calls) == 1


def test_corrupt_cache_entry_is_recomputed(
    client: TestClient,
    routes: FakeRouteRepository,
    pois: FakePoiRepository,
    cache: MemoryCache,
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()
    _get(client)
    for key in cache.data:
        cache.data[key] = "{bozuk"

    response = _get(client)

    assert response.status_code == 200
    assert response.headers["X-Cache"] == "MISS"
    assert len(response.json()["items"]) == 4


def test_redis_failure_falls_back_to_database(
    client: TestClient,
    routes: FakeRouteRepository,
    pois: FakePoiRepository,
    cache: MemoryCache,
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()
    cache.fail = True

    response = _get(client)

    assert response.status_code == 200
    assert response.headers["X-Cache"] == "MISS"
    assert len(response.json()["items"]) == 4


@pytest.mark.parametrize("route_id", [ROUTE_ID, 404], ids=["baska-kullanici", "yok"])
def test_route_owned_by_someone_else_or_missing_is_not_found(
    client: TestClient,
    routes: FakeRouteRepository,
    pois: FakePoiRepository,
    route_id: int,
) -> None:
    _login(client)
    routes.owners[ROUTE_ID] = 999
    pois.rows = _sample_rows()

    response = _get(client, route_id=route_id)

    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found"}}
    # Yetkisiz istekte POI sorgusu hiç çalışmaz.
    assert pois.calls == []


def test_category_filter_is_passed_to_query_and_applied(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()

    response = client.get(
        f"/api/v1/routes/{ROUTE_ID}/corridor-pois",
        params=[("categories", "hotel"), ("categories", "cafe")],
    )

    assert response.status_code == 200
    assert pois.calls[-1]["categories"] == (PoiCategory.CAFE, PoiCategory.HOTEL)
    assert [item["id"] for item in response.json()["items"]] == [11, 12, 10]


def test_without_category_filter_all_categories_are_queried(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()

    _get(client)

    assert pois.calls[-1]["categories"] == ()
    assert pois.calls[-1]["distance_m"] == 300


def test_pagination_reports_has_more_and_next_page(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()

    first = _get(client, limit=2, offset=0).json()
    second = _get(client, limit=2, offset=2).json()

    assert [item["id"] for item in first["items"]] == [11, 14]
    assert first["has_more"] is True
    assert [item["id"] for item in second["items"]] == [12, 10]
    assert second["has_more"] is False


def test_pois_without_translation_are_skipped_and_fall_back_to_available_language(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = [
        _poi(20, PoiCategory.CAFE, 28.9756, 41.0068, 0.3, None),
        _poi(21, PoiCategory.HOTEL, 28.9790, 41.0100, 0.6, None, "English only hotel"),
    ]

    body = _get(client, locale="tr").json()

    assert [item["id"] for item in body["items"]] == [21]
    assert body["items"][0]["locale"] == "en"
    assert body["items"][0]["name"] == "English only hotel"


def test_requested_locale_is_used_when_available(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()

    body = _get(client, locale="en").json()
    cafe = next(item for item in body["items"] if item["id"] == 10)

    assert cafe["locale"] == "en"
    assert cafe["name"] == "Tea garden"


@pytest.mark.parametrize(
    "params",
    [
        {"distance_m": 9},
        {"distance_m": 2001},
        {"categories": "bogus"},
        {"limit": 0},
        {"limit": 201},
        {"offset": -1},
        {"offset": 100_001},
        {"locale": "fr"},
    ],
    ids=[
        "mesafe-alt",
        "mesafe-ust",
        "kategori-bilinmiyor",
        "limit-alt",
        "limit-ust",
        "offset-negatif",
        "offset-ust",
        "dil-desteklenmiyor",
    ],
)
def test_invalid_query_is_rejected_before_query(
    client: TestClient,
    routes: FakeRouteRepository,
    pois: FakePoiRepository,
    params: dict[str, Any],
) -> None:
    routes.owners[ROUTE_ID] = _login(client)

    response = _get(client, **params)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert pois.calls == []


@pytest.mark.parametrize("route_id", [0, 2_147_483_648], ids=["sifir", "tam-sayi-tasmasi"])
def test_invalid_route_id_is_rejected(
    client: TestClient,
    routes: FakeRouteRepository,
    pois: FakePoiRepository,
    route_id: int,
) -> None:
    routes.owners[route_id] = _login(client)

    response = _get(client, route_id=route_id)

    assert response.status_code == 422
    assert pois.calls == []


def test_corridor_requests_are_rate_limited_per_user(
    client: TestClient, routes: FakeRouteRepository, pois: FakePoiRepository
) -> None:
    routes.owners[ROUTE_ID] = _login(client)
    pois.rows = _sample_rows()

    statuses = [_get(client).status_code for _ in range(120)]
    blocked = _get(client)

    assert statuses == [200] * 120
    assert blocked.status_code == 429
    assert blocked.json() == {"error": {"code": "too_many_attempts"}}


def test_cache_key_ignores_category_order_and_depends_on_distance(
    corridor: CorridorPoiService,
) -> None:
    base = CorridorQuery(
        route_id=ROUTE_ID,
        distance_m=300,
        categories=(PoiCategory.CAFE, PoiCategory.HOTEL),
        locale="tr",
        limit=100,
        offset=0,
    )
    reordered = dataclasses.replace(base, categories=(PoiCategory.HOTEL, PoiCategory.CAFE))
    wider = dataclasses.replace(base, distance_m=500)
    unfiltered = dataclasses.replace(base, categories=())

    assert corridor.cache_key(base) == corridor.cache_key(reordered)
    assert corridor.cache_key(base) != corridor.cache_key(wider)
    assert "all" in corridor.cache_key(unfiltered)
