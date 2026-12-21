"""Rota kaydı gerçek PostgreSQL + PostGIS üzerinde: LineString, duraklar, sahiplik ve okuma.

Çalıştırma: TEST_DATABASE_URL ortam değişkeni gerekir (bkz. test_database.py). Değişken
tanımlı değilse testler atlanır. Bu veritabanı sıfırlanır; yalnızca TEST veritabanı kullanın.
OSRM taklit edilir; Redis yerine `fakeredis` kullanılır.
"""

import asyncio
import os
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config
from fakeredis import FakeAsyncRedis
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.db.session import create_session_factory
from app.models.user import User
from app.repositories.route_repository import RouteRepository
from app.schemas.route import StopInput
from app.services.osrm import OsrmClient
from app.services.route_planner import RoutePlanner
from app.services.route_service import RouteService

BACKEND_DIR = Path(__file__).resolve().parents[2]
BASE_URL = "http://osrm.test:5000"
STOPS = [
    StopInput(lat=41.0054, lng=28.9768, name="Başlangıç"),
    StopInput(lat=41.0126, lng=28.9812, name="Ara durak"),
    StopInput(lat=41.0256, lng=28.9744, name="Bitiş"),
]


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


def _straight_line_osrm() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        points = request.url.path.rsplit("/", 1)[-1].split(";")
        coordinates = [[float(lng), float(lat)] for lng, lat in (p.split(",") for p in points)]
        return httpx.Response(
            200,
            json={
                "code": "Ok",
                "routes": [
                    {
                        "distance": 2000.0,
                        "duration": 1500.0,
                        "geometry": {"type": "LineString", "coordinates": coordinates},
                    }
                ],
            },
        )

    return httpx.MockTransport(handler)


def test_saved_route_is_stored_as_linestring_with_ordered_stops(db_url: URL) -> None:
    settings = Settings(app_env="test", route_cache_version="integration")

    async def scenario() -> tuple[int, str, int, list[str], list[str]]:
        engine = create_async_engine(db_url, poolclass=NullPool)
        factory = create_session_factory(engine)
        redis = FakeAsyncRedis(decode_responses=True)
        planner = RoutePlanner(
            osrm=OsrmClient(httpx.AsyncClient(transport=_straight_line_osrm()), BASE_URL),
            redis=redis,
            settings=settings,
        )
        try:
            async with factory() as session:
                owner = User(email="rota@example.com", display_name="Rota", password_hash="x")
                session.add(owner)
                await session.commit()
                service = RouteService(RouteRepository(session), session, planner)
                created = await service.create_route(owner.id, "Entegrasyon", STOPS)

            async with factory() as session:
                geometry = await session.scalar(
                    text("SELECT ST_GeometryType(path::geometry) FROM routes WHERE id = :id"),
                    {"id": created.id},
                )
                stop_count = await session.scalar(
                    text("SELECT count(*) FROM stops WHERE route_id = :id"), {"id": created.id}
                )
                owner_id = await session.scalar(
                    text("SELECT owner_id FROM routes WHERE id = :id"), {"id": created.id}
                )

            async with factory() as session:
                fetched = await RouteService(RouteRepository(session), session, planner).get_route(
                    created.id
                )
                stop_names = [stop.name for stop in fetched.stops]
                path_points = [f"{c.lat:.4f},{c.lng:.4f}" for c in fetched.path]

            return int(stop_count or 0), str(geometry), int(owner_id or 0), stop_names, path_points
        finally:
            await engine.dispose()

    stop_count, geometry, owner_id, stop_names, path_points = asyncio.run(scenario())

    assert geometry == "ST_LineString"
    assert stop_count == 3
    assert owner_id > 0
    assert stop_names == ["Başlangıç", "Ara durak", "Bitiş"]
    assert path_points[0] == "41.0054,28.9768"
    assert path_points[-1] == "41.0256,28.9744"
