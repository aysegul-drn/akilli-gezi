"""Gerçek PostgreSQL + PostGIS üzerinde çalışan entegrasyon testleri.

Çalıştırma: TEST_DATABASE_URL ortam değişkeni ayarlanmalıdır, örnek:
    TEST_DATABASE_URL=postgresql+asyncpg://user:pass@127.0.0.1:5432/akilli_gezi_test

Bu testler veritabanını sıfırlar (migrasyonları geri alır); yalnızca TEST veritabanı kullanın.
Değişken tanımlı değilse testler atlanır.
"""

import asyncio
import os
from collections.abc import Callable, Coroutine, Iterator
from pathlib import Path
from typing import Any, TypeVar

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from app.db.seed import DEMO_ROUTE_NAME, SEED_POIS, seed_demo_data
from app.db.session import create_session_factory
from app.models.poi import PoiCategory
from app.repositories.poi_repository import PoiRepository
from app.repositories.route_repository import RouteRepository
from app.schemas.common import PageParams
from app.schemas.poi import PoiListQuery
from app.services.errors import NotFoundError
from app.services.poi_service import PoiService
from app.services.route_service import RouteService

BACKEND_DIR = Path(__file__).resolve().parents[2]
EXPECTED_TABLES = {"users", "routes", "stops", "pois", "poi_translations", "audio_guides"}

T = TypeVar("T")


def _alembic_config(url: URL) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.attributes["database_url"] = url
    return config


def _run(coro: Coroutine[Any, Any, T]) -> T:
    return asyncio.run(coro)


def _engine(url: URL) -> AsyncEngine:
    return create_async_engine(url, poolclass=NullPool)


async def _query_scalars(url: URL, sql: str) -> list[Any]:
    engine = _engine(url)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text(sql))
            return list(result.scalars().all())
    finally:
        await engine.dispose()


def _table_names(url: URL) -> set[str]:
    return set(
        _run(
            _query_scalars(
                url,
                "SELECT table_name FROM information_schema.tables " "WHERE table_schema = 'public'",
            )
        )
    )


def _postgis_installed(url: URL) -> bool:
    rows = _run(_query_scalars(url, "SELECT extname FROM pg_extension WHERE extname = 'postgis'"))
    return bool(rows)


@pytest.fixture
def db_url() -> Iterator[URL]:
    raw = os.environ.get("TEST_DATABASE_URL")
    if not raw:
        pytest.skip("TEST_DATABASE_URL tanımlı değil; entegrasyon testleri atlandı")
    url = make_url(raw)
    config = _alembic_config(url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield url
    command.downgrade(config, "base")


def test_upgrade_creates_postgis_schema_and_tables(db_url: URL) -> None:
    assert _postgis_installed(db_url)
    assert EXPECTED_TABLES <= _table_names(db_url)


def test_migrations_are_reversible(db_url: URL) -> None:
    config = _alembic_config(db_url)

    command.downgrade(config, "base")
    assert not (EXPECTED_TABLES & _table_names(db_url))
    assert not _postgis_installed(db_url)

    command.upgrade(config, "head")
    assert EXPECTED_TABLES <= _table_names(db_url)


def _with_session_factory(url: URL, action: Callable[[Any], Coroutine[Any, Any, T]]) -> T:
    async def runner() -> T:
        engine = _engine(url)
        try:
            factory = create_session_factory(engine)
            return await action(factory)
        finally:
            await engine.dispose()

    return _run(runner())


def test_seed_is_idempotent_and_readable_through_services(db_url: URL) -> None:
    async def seed_twice(factory: Any) -> tuple[tuple[int, int], tuple[int, int]]:
        async with factory() as session:
            first = await seed_demo_data(session)
            await session.commit()
        async with factory() as session:
            second = await seed_demo_data(session)
            await session.commit()
        return first, second

    first, second = _with_session_factory(db_url, seed_twice)

    assert first == (len(SEED_POIS), 1)
    assert second == (0, 0)

    async def read_back(factory: Any) -> None:
        async with factory() as session:
            poi_service = PoiService(PoiRepository(session))
            pois = await poi_service.list_pois(PoiListQuery(locale="en", limit=100))
            assert len(pois) == len(SEED_POIS)
            assert {poi.locale for poi in pois} == {"en"}
            assert any(poi.name == "Basilica Cistern" for poi in pois)

            historic = await poi_service.list_pois(
                PoiListQuery(category=PoiCategory.HISTORIC_SITE, locale="tr", limit=100)
            )
            assert historic
            assert all(poi.category is PoiCategory.HISTORIC_SITE for poi in historic)
            assert all(poi.locale == "tr" for poi in historic)

            route_repository = RouteRepository(session)
            demo = await route_repository.get_by_name(DEMO_ROUTE_NAME)
            assert demo is not None
            route = await RouteService(route_repository).get_route(demo.id)
            assert [stop.sequence for stop in route.stops] == [0, 1, 2, 3]
            # Koordinat sırası: API'de lat, lng; veritabanında (lng, lat).
            assert route.path[0].lat == pytest.approx(41.0054)
            assert route.path[0].lng == pytest.approx(28.9768)

            with pytest.raises(NotFoundError):
                await RouteService(route_repository).get_route(999_999)

            listed = await RouteService(route_repository).list_routes(PageParams())
            assert [r.name for r in listed] == [DEMO_ROUTE_NAME]

    _with_session_factory(db_url, read_back)


def test_spatial_queries_use_gist_index(db_url: URL) -> None:
    """Kabul kriteri: EXPLAIN ANALYZE ile GIST indeksinin kullanıldığı doğrulanır.

    Küçük veri setinde planlayıcı seq scan seçebilir; bu nedenle bu testte seq scan
    yasaklanarak indeksin kullanılabilir olduğu kanıtlanır. Gerçek veri hacmindeki
    plan için bkz. docs/faz-2.md.
    """

    async def explain(url: URL) -> str:
        await _seed_for(url)
        engine = _engine(url)
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SET enable_seqscan = off"))
                result = await connection.execute(
                    text(
                        "EXPLAIN ANALYZE SELECT id FROM pois "
                        "WHERE ST_DWithin(location, "
                        "CAST(ST_SetSRID(ST_MakePoint(:lng, :lat), 4326) AS geography), 500)"
                    ),
                    {"lng": 28.9768, "lat": 41.0054},
                )
                return "\n".join(str(row[0]) for row in result.all())
        finally:
            await engine.dispose()

    plan = _run(explain(db_url))

    assert "ix_pois_location" in plan, plan


async def _seed_for(url: URL) -> None:
    engine = _engine(url)
    try:
        factory = create_session_factory(engine)
        async with factory() as session:
            await seed_demo_data(session)
            await session.commit()
    finally:
        await engine.dispose()
