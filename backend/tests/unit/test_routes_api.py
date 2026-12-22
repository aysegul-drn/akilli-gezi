"""Rota uçları (HTTP): önizleme, kaydetme, CSRF, kimlik, doğrulama, hız sınırı ve hata biçimi.

OSRM ve veritabanı yerine taklitler kullanılır; PostGIS davranışı
tests/integration/test_routes_database.py dosyasında gerçek veritabanında doğrulanır.
"""

from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.cookies import ACCESS_COOKIE_NAME, CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.api.deps import (
    get_auth_service,
    get_rate_limiter,
    get_route_planner,
    get_route_service,
)
from app.core.config import Settings
from app.main import create_app
from app.models.route import Route
from app.repositories.auth_store import AuthStore
from app.services.auth_service import AuthService
from app.services.osrm import OsrmClient
from app.services.rate_limit import RateLimiter
from app.services.route_planner import RoutePlanner
from app.services.route_service import RouteService

BASE_URL = "http://osrm.test:5000"
PASSWORD = "Guvenli-1234"
SIGNUP = {"email": "gezgin@example.com", "password": PASSWORD, "display_name": "Gezgin"}

START = {"lat": 41.0054, "lng": 28.9768}
MIDDLE = {"lat": 41.0126, "lng": 28.9812}
END = {"lat": 41.0256, "lng": 28.9744}
PLAN_BODY: dict[str, Any] = {"points": [START, END]}
SAVE_BODY: dict[str, Any] = {
    "name": "Tarihi yarımada",
    "stops": [
        {**START, "name": "Başlangıç"},
        {**END, "name": "Bitiş"},
    ],
}


class FakeOsrm:
    """OSRM taklidi. `mode`: ok | no_route | down. Her çağrıda sayaç artar."""

    def __init__(self) -> None:
        self.mode = "ok"
        self.calls = 0

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        if self.mode == "down":
            return httpx.Response(503, text="iç ayrıntı")
        if self.mode == "no_route":
            return httpx.Response(400, json={"code": "NoRoute"})
        # Başarılı yanıt: istenen noktaların düz çizgisi (boylam, enlem sırası).
        points = request.url.path.rsplit("/", 1)[-1].split(";")
        coordinates = [[float(lng), float(lat)] for lng, lat in (p.split(",") for p in points)]
        return httpx.Response(
            200,
            json={
                "code": "Ok",
                "routes": [
                    {
                        "distance": 1500.0,
                        "duration": 1080.0,
                        "geometry": {"type": "LineString", "coordinates": coordinates},
                    }
                ],
            },
        )


class MemoryCache:
    """Redis'in `get`/`set` alt kümesi (olay döngüsüne bağlı olmayan bellek içi sahte)."""

    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.data.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> bool:
        self.data[key] = value
        return True


class MemoryRouteRepository:
    def __init__(self) -> None:
        self.routes: list[Route] = []
        self._next_id = 1

    async def add(self, route: Route) -> Route:
        route.id = self._next_id
        self._next_id += 1
        self.routes.append(route)
        return route


@pytest.fixture
def osrm() -> FakeOsrm:
    return FakeOsrm()


@pytest.fixture
def routes_repository() -> MemoryRouteRepository:
    return MemoryRouteRepository()


@pytest.fixture
def client(
    auth_service: AuthService,
    store: AuthStore,
    session: Any,
    osrm: FakeOsrm,
    routes_repository: MemoryRouteRepository,
) -> Iterator[TestClient]:
    planner = RoutePlanner(
        osrm=OsrmClient(httpx.AsyncClient(transport=osrm.transport()), BASE_URL),
        redis=MemoryCache(),  # type: ignore[arg-type]
        settings=Settings(app_env="test"),
    )
    app = create_app()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_rate_limiter] = lambda: RateLimiter(store)
    app.dependency_overrides[get_route_planner] = lambda: planner
    app.dependency_overrides[get_route_service] = lambda: RouteService(
        repository=routes_repository,  # type: ignore[arg-type]
        session=session,
        planner=planner,
    )
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client


def _csrf(client: TestClient) -> str:
    client.get("/api/v1/auth/csrf")
    token = client.cookies.get(CSRF_COOKIE_NAME)
    assert token
    return token


def _post(client: TestClient, path: str, body: dict[str, Any]) -> httpx.Response:
    token = client.cookies.get(CSRF_COOKIE_NAME) or _csrf(client)
    return client.post(path, json=body, headers={CSRF_HEADER_NAME: token})


def _login(client: TestClient) -> int:
    response = _post(client, "/api/v1/auth/register", SIGNUP)
    assert response.status_code == 201
    assert client.cookies.get(ACCESS_COOKIE_NAME)
    return int(response.json()["id"])


def test_plan_returns_lat_lng_path_distance_and_duration(client: TestClient) -> None:
    response = _post(client, "/api/v1/routes/plan", PLAN_BODY)

    assert response.status_code == 200
    body = response.json()
    assert body["path"][0] == START
    assert body["path"][-1] == END
    assert body["distance_m"] == pytest.approx(1500.0)
    assert body["duration_s"] == pytest.approx(1080.0)


def test_second_identical_plan_is_served_from_cache(client: TestClient, osrm: FakeOsrm) -> None:
    first = _post(client, "/api/v1/routes/plan", PLAN_BODY)
    second = _post(client, "/api/v1/routes/plan", PLAN_BODY)

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    assert second.json() == first.json()
    assert osrm.calls == 1


def test_plan_requires_csrf_header(client: TestClient) -> None:
    _csrf(client)

    response = client.post("/api/v1/routes/plan", json=PLAN_BODY)

    assert response.status_code == 403
    assert response.json() == {"error": {"code": "csrf_failed"}}


@pytest.mark.parametrize(
    "body",
    [
        {"points": [START]},
        {"points": [START] * 11},
        {"points": [{"lat": 91.0, "lng": 28.9}, END]},
        {"points": [START, START]},
        {"points": [START, END], "extra": "alan"},
    ],
    ids=["tek-nokta", "cok-nokta", "gecersiz-enlem", "ardisik-ayni", "fazla-alan"],
)
def test_plan_rejects_invalid_input(client: TestClient, body: dict[str, Any]) -> None:
    response = _post(client, "/api/v1/routes/plan", body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_no_route_is_reported_as_route_not_found(client: TestClient, osrm: FakeOsrm) -> None:
    osrm.mode = "no_route"

    response = _post(client, "/api/v1/routes/plan", PLAN_BODY)

    assert response.status_code == 422
    assert response.json() == {"error": {"code": "route_not_found"}}


def test_unavailable_osrm_returns_generic_503(client: TestClient, osrm: FakeOsrm) -> None:
    osrm.mode = "down"

    response = _post(client, "/api/v1/routes/plan", PLAN_BODY)

    assert response.status_code == 503
    assert response.json() == {"error": {"code": "routing_unavailable"}}
    assert "iç ayrıntı" not in response.text
    assert "osrm" not in response.text.lower()


def test_plan_is_rate_limited_per_client(client: TestClient) -> None:
    statuses = [_post(client, "/api/v1/routes/plan", PLAN_BODY).status_code for _ in range(30)]
    blocked = _post(client, "/api/v1/routes/plan", PLAN_BODY)

    assert statuses == [200] * 30
    assert blocked.status_code == 429
    assert blocked.json() == {"error": {"code": "too_many_attempts"}}


def test_save_requires_login(client: TestClient) -> None:
    _csrf(client)

    response = _post(client, "/api/v1/routes", SAVE_BODY)

    assert response.status_code == 401
    assert response.json() == {"error": {"code": "not_authenticated"}}


def test_save_requires_csrf_header(client: TestClient) -> None:
    _login(client)

    response = client.post("/api/v1/routes", json=SAVE_BODY)

    assert response.status_code == 403


def test_logged_in_user_saves_route_as_linestring(
    client: TestClient, routes_repository: MemoryRouteRepository
) -> None:
    user_id = _login(client)

    response = _post(client, "/api/v1/routes", SAVE_BODY)

    assert response.status_code == 201
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["id"] == 1
    assert body["name"] == "Tarihi yarımada"
    assert body["path"][0] == START
    assert body["path"][-1] == END
    assert [stop["name"] for stop in body["stops"]] == ["Başlangıç", "Bitiş"]

    saved = routes_repository.routes[0]
    assert saved.owner_id == user_id
    assert saved.path.data.startswith("LINESTRING")  # type: ignore[union-attr]
    assert len(saved.stops) == 2


def test_saved_path_is_recomputed_by_server(client: TestClient, osrm: FakeOsrm) -> None:
    _login(client)
    body = {
        **SAVE_BODY,
        "stops": [*SAVE_BODY["stops"][:1], {**MIDDLE, "name": "Ara"}, SAVE_BODY["stops"][1]],
    }

    response = _post(client, "/api/v1/routes", body)

    assert response.status_code == 201
    assert osrm.calls == 1
    assert [stop["name"] for stop in response.json()["stops"]] == ["Başlangıç", "Ara", "Bitiş"]


def test_stop_and_route_names_are_sanitized(client: TestClient) -> None:
    _login(client)
    body = {
        "name": "  <b>Kapalı</b>\u0000 çarşı  ",
        "stops": [{**START, "name": "<i>Kapı</i>"}, {**END, "name": "Bitiş"}],
    }

    response = _post(client, "/api/v1/routes", body)

    assert response.status_code == 201
    assert response.json()["name"] == "Kapalı çarşı"
    assert response.json()["stops"][0]["name"] == "Kapı"


@pytest.mark.parametrize(
    "mutation",
    [
        lambda b: {**b, "name": "   "},
        lambda b: {**b, "name": "x" * 201},
        lambda b: {**b, "stops": [b["stops"][0]]},
        lambda b: {**b, "stops": [{**START, "name": ""}, b["stops"][1]]},
        lambda b: {**b, "stops": [{**START, "name": "<br>"}, b["stops"][1]]},
    ],
    ids=["bos-ad", "uzun-ad", "tek-durak", "bos-durak-adi", "yalnizca-etiket-durak"],
)
def test_save_rejects_invalid_input(client: TestClient, mutation: Any) -> None:
    _login(client)

    response = _post(client, "/api/v1/routes", mutation(SAVE_BODY))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_save_is_rate_limited_per_user(client: TestClient) -> None:
    _login(client)

    statuses = [_post(client, "/api/v1/routes", SAVE_BODY).status_code for _ in range(20)]
    blocked = _post(client, "/api/v1/routes", SAVE_BODY)

    assert statuses == [201] * 20
    assert blocked.status_code == 429


def test_save_with_unavailable_osrm_stores_nothing(
    client: TestClient, osrm: FakeOsrm, routes_repository: MemoryRouteRepository
) -> None:
    _login(client)
    osrm.mode = "down"

    response = _post(client, "/api/v1/routes", SAVE_BODY)

    assert response.status_code == 503
    assert routes_repository.routes == []
