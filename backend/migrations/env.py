"""Alembic ortamı (async). Bağlantı URL'i şu sırayla belirlenir:

1. `config.attributes["database_url"]` (testler ve programatik çağrılar için)
2. Ortam ayarları (`app.core.config.get_settings()`)
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from geoalchemy2 import alembic_helpers
from sqlalchemy import Connection, pool
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import create_async_engine

import app.models  # noqa: F401  (modelleri metadata'ya kaydeder)
from app.core.config import get_settings
from app.db.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> URL:
    url: URL | None = config.attributes.get("database_url")
    return url if url is not None else get_settings().database_url


def _migration_options() -> dict[str, object]:
    return {
        "target_metadata": target_metadata,
        "compare_type": True,
        # PostGIS'in kendi tabloları (spatial_ref_sys vb.) autogenerate'te yok sayılır.
        "include_object": alembic_helpers.include_object,
        "render_item": alembic_helpers.render_item,
        "process_revision_directives": alembic_helpers.writer,
    }


def run_migrations_offline() -> None:
    """Veritabanına bağlanmadan SQL çıktısı üretir (`alembic upgrade head --sql`)."""
    context.configure(
        url=_database_url().render_as_string(hide_password=False),
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        **_migration_options(),
    )
    with context.begin_transaction():
        context.run_migrations()


def _do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, **_migration_options())
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    # NullPool: migrasyon bittiğinde bağlantı hemen kapanır, havuzda asılı kalmaz.
    engine = create_async_engine(_database_url(), poolclass=pool.NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(_do_run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_async_migrations())
