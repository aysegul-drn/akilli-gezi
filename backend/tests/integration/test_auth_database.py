"""Kimlik doğrulama akışı gerçek PostgreSQL üzerinde: kayıt, saklanan hash, giriş, oturum.

Çalıştırma: TEST_DATABASE_URL ortam değişkeni gerekir (bkz. test_database.py). Değişken
tanımlı değilse testler atlanır. Bu veritabanı sıfırlanır; yalnızca TEST veritabanı kullanın.
Redis yerine `fakeredis` kullanılır; Redis davranışı tests/unit/test_redis_auth_store.py'de.
"""

import asyncio
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fakeredis import FakeAsyncRedis
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.core.passwords import verify_password
from app.db.session import create_session_factory
from app.repositories.auth_store import RedisAuthStore
from app.repositories.user_repository import UserRepository
from app.schemas.user import LoginRequest, UserCreate
from app.services.auth_service import AuthService
from app.services.errors import InvalidCredentialsError, RegistrationFailedError

BACKEND_DIR = Path(__file__).resolve().parents[2]
PASSWORD = "Guvenli-1234"
IP = "203.0.113.5"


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


def test_register_login_and_session_against_real_database(db_url: URL) -> None:
    settings = Settings(app_env="test", jwt_secret=SecretStr("entegrasyon-anahtari-" + "q" * 32))

    async def scenario() -> None:
        engine = create_async_engine(db_url, poolclass=NullPool)
        factory = create_session_factory(engine)
        redis = FakeAsyncRedis(decode_responses=True)

        def service(session: object) -> AuthService:
            return AuthService(
                UserRepository(session),  # type: ignore[arg-type]
                session,  # type: ignore[arg-type]
                RedisAuthStore(redis),
                settings,
            )

        try:
            async with factory() as session:
                registered = await service(session).register(
                    UserCreate(
                        email="Ayse@Example.com",
                        password=PASSWORD,
                        display_name="Ayşe <b>Yılmaz</b>",
                        phone_number="+90 555 123 45 67",
                    ),
                    IP,
                )
            assert registered.user.id is not None
            assert registered.user.created_at is not None
            assert registered.user.display_name == "Ayşe Yılmaz"

            async with factory() as session:
                row = (
                    await session.execute(
                        text("SELECT password_hash, phone_number FROM users WHERE id = :id"),
                        {"id": registered.user.id},
                    )
                ).one()
            stored_hash, stored_phone = row.password_hash, row.phone_number
            assert stored_hash.startswith("$argon2id$")
            assert verify_password(stored_hash, PASSWORD)
            assert stored_phone == "+905551234567"

            async with factory() as session:
                with pytest.raises(RegistrationFailedError):
                    await service(session).register(
                        UserCreate(email="ayse@example.com", password=PASSWORD, display_name="X"),
                        "203.0.113.6",
                    )

            async with factory() as session:
                login = await service(session).login(
                    LoginRequest(email="ayse@example.com", password=PASSWORD), IP
                )
            async with factory() as session:
                current = await service(session).get_current_user(login.access_token.value)
            assert current.email == "ayse@example.com"

            async with factory() as session:
                with pytest.raises(InvalidCredentialsError):
                    await service(session).login(
                        LoginRequest(email="ayse@example.com", password="Yanlis-1234"), IP
                    )
        finally:
            await engine.dispose()

    asyncio.run(scenario())
