"""Koridor POI sorgusu gerçek PostgreSQL + PostGIS üzerinde: mesafe, kategori, sıralama ve indeks.

Çalıştırma: TEST_DATABASE_URL ortam değişkeni gerekir (bkz. test_database.py). Değişken
tanımlı değilse testler atlanır. Bu veritabanı sıfırlanır; yalnızca TEST veritabanı kullanın.
Redis yerine `fakeredis` kullanılır.
"""

import asyncio
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fakeredis import FakeAsyncRedis
from geoalchemy2 import WKTElement
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.db.session import create_session_factory
from app.models.poi import Poi, PoiCategory, PoiTranslation
from app.models.route import Route
from app.models.user import User
from app.repositories.poi_repository import PoiRepository
from app.repositories.route_repository import RouteRepository
from app.services.corridor_service import CorridorPoiService, CorridorQuery
from app.services.geo import line_geometry

BACKEND_DIR = Path(__file__).resolve().parents[2]

# Tarihi yarımada yürüyüş çizgisi (boylam, enlem). Örnek veriyle aynıdır.
ROUTE_PATH: tuple[tuple[float, float], ...] = (
    (28.9768, 41.0054),
    (28.9812, 41.0126),
    (28.9722, 41.0172),
    (28.9747, 41.0236),
    (28.9744, 41.0256),
)


@pytest.fixture
def db_url() -> Iterator[URL]:
    raw = os.environ.get("TEST_DATABASE_URL")
    if not raw:
        pytest.skip("TEST_DATABASE_URL tanımlı değil; entegrasyon testleri atlandı")
    url = make_url(raw)
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.attributes["database_url"] = url
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield url
    command.downgrade(config, "base")


def _poi(category: PoiCategory, lng: float, lat: float, name: str) -> Poi:
    poi = Poi(category=category, location=WKTElement(f"POINT({lng} {lat})", srid=4326))
    poi.translations = [PoiTranslation(locale="tr", name=name, description=None)]
    return poi


def _query(**overrides: object) -> CorridorQuery:
    values: dict[str, object] = {
        "route_id": 0,
        "distance_m": 300,
        "categories": (),
        "locale": "tr",
        "limit": 100,
        "offset": 0,
    }
    values.update(overrides)
    return CorridorQuery(**values)  # type: ignore[arg-type]


def test_corridor_query_filters_by_distance_and_category_and_orders_along_route(
    db_url: URL,
) -> None:
    settings = Settings(app_env="test", poi_cache_version="integration")

    async def scenario() -> dict[str, list[tuple[str, float, float]]]:
        engine = create_async_engine(db_url, poolclass=NullPool)
        factory = create_session_factory(engine)
        redis = FakeAsyncRedis(decode_responses=True)
        try:
            async with factory() as session:
                owner = User(email="koridor@example.com", display_name="Koridor", password_hash="x")
                session.add(owner)
                await session.flush()
                route = Route(owner_id=owner.id, name="Koridor", path=line_geometry(ROUTE_PATH))
                session.add(route)
                await session.flush()
                owner_id = owner.id
                route_id = route.id
                session.add_all(
                    [
                        # Rotanın üzerinde (başlangıç, orta, bitiş) ~5 m sapma.
                        _poi(PoiCategory.CAFE, 28.97685, 41.00545, "Başlangıç kafe"),
                        _poi(PoiCategory.RESTAURANT, 28.97225, 41.01725, "Orta lokanta"),
                        _poi(PoiCategory.CAFE, 28.97445, 41.02565, "Bitiş kafe"),
                        # ~1 km uzakta: 300 m'de dışarıda, 2000 m'de içeride.
                        _poi(PoiCategory.HOTEL, 28.9932, 41.0126, "Bir kilometre ötede otel"),
                        # Çok uzakta: hiçbir sınırda dahil değil.
                        _poi(PoiCategory.HOTEL, 29.0100, 41.0400, "Uzak otel"),
                    ]
                )
                await session.commit()

            results: dict[str, list[tuple[str, float, float]]] = {}
            scenarios = {
                "varsayilan": _query(route_id=route_id),
                "cafe": _query(route_id=route_id, categories=(PoiCategory.CAFE,)),
                "genis": _query(route_id=route_id, distance_m=2000),
            }
            for label, query in scenarios.items():
                async with factory() as session:
                    service = CorridorPoiService(
                        RouteRepository(session),
                        PoiRepository(session),
                        redis,  # type: ignore[arg-type]
                        settings,
                    )
                    result = await service.list_for_owner(owner_id, query)
                    results[label] = [
                        (item.name, item.position, item.distance_m) for item in result.page.items
                    ]
            return results
        finally:
            await redis.aclose()
            await engine.dispose()

    results = asyncio.run(scenario())

    default_names = [name for name, _, _ in results["varsayilan"]]
    assert default_names == ["Başlangıç kafe", "Orta lokanta", "Bitiş kafe"]

    cafe_names = [name for name, _, _ in results["cafe"]]
    assert cafe_names == ["Başlangıç kafe", "Bitiş kafe"]

    wide_names = [name for name, _, _ in results["genis"]]
    assert "Bir kilometre ötede otel" in wide_names
    assert "Uzak otel" not in wide_names

    # Rota boyunca sıralama: konum değerleri kesinlikle artmaz.
    wide_positions = [position for _, position, _ in results["genis"]]
    assert wide_positions == sorted(wide_positions)

    start_distance = results["varsayilan"][0][2]
    assert start_distance < 10


def test_corridor_query_can_use_gist_index_on_pois_location(db_url: URL) -> None:
    """`ST_DWithin` sorgusunun GIST indeksini kullanabildiğini doğrular.

    Planner'a sıralı taramayı kapatarak indeks yolunu zorlanır. Plan, koridor sorgusunun
    (rota join'i + ST_DWithin) sade bir eşdeğeridir; asıl sorgu repository'de yazılıdır.
    """

    async def scenario() -> str:
        engine = create_async_engine(db_url, poolclass=NullPool)
        factory = create_session_factory(engine)
        try:
            async with factory() as session:
                await session.execute(text("SET LOCAL enable_seqscan = off"))
                rows = await session.execute(
                    text(
                        "EXPLAIN SELECT p.id FROM pois p JOIN routes r ON r.id = 1 "
                        "WHERE ST_DWithin(p.location, r.path, 300)"
                    )
                )
                return "\n".join(str(row[0]) for row in rows.all())
        finally:
            await engine.dispose()

    plan = asyncio.run(scenario())

    assert "ix_pois_location" in plan
