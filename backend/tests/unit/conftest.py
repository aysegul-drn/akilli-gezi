"""Birim testleri için bellek içi sahteler (veritabanı ve Redis gerektirmez)."""

from datetime import UTC, datetime

import pytest
from pydantic import SecretStr
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.models.user import User
from app.services.auth_service import AuthService

TEST_JWT_SECRET = "unit-test-secret-" + "x" * 32


class InMemoryAuthStore:
    """`AuthStore` protokolünü uygular. TTL'ler yalnızca kaydedilir (süre testte ilerlemez)."""

    def __init__(self) -> None:
        self.counters: dict[str, int] = {}
        self.ttls: dict[str, int] = {}
        self.flags: set[str] = set()

    async def increment(self, key: str, ttl_seconds: int) -> int:
        if key not in self.counters:
            self.counters[key] = 0
            self.ttls[key] = ttl_seconds
        self.counters[key] += 1
        return self.counters[key]

    async def get_int(self, key: str) -> int:
        return self.counters.get(key, 0)

    async def delete(self, key: str) -> None:
        self.counters.pop(key, None)

    async def set_flag(self, key: str, ttl_seconds: int) -> None:
        self.flags.add(key)
        self.ttls[key] = ttl_seconds

    async def has_flag(self, key: str) -> bool:
        return key in self.flags


class InMemoryUserRepository:
    """`UserRepository` arayüzünü taklit eder; `add` benzersiz e-posta kısıtını simüle eder."""

    def __init__(self) -> None:
        self.users: dict[int, User] = {}
        self._next_id = 1

    async def get_by_id(self, user_id: int) -> User | None:
        return self.users.get(user_id)

    async def get_by_email(self, email: str) -> User | None:
        return next((user for user in self.users.values() if user.email == email), None)

    async def add(self, user: User) -> User:
        if await self.get_by_email(user.email) is not None:
            raise IntegrityError("INSERT", {}, Exception("uq_users_email"))
        user.id = self._next_id
        user.created_at = datetime.now(UTC)
        self._next_id += 1
        self.users[user.id] = user
        return user


class FakeSession:
    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


@pytest.fixture
def settings() -> Settings:
    return Settings(
        app_env="test",
        jwt_secret=SecretStr(TEST_JWT_SECRET),
        login_max_failures=3,
        login_ip_limit=100,
        register_ip_limit=100,
    )


@pytest.fixture
def store() -> InMemoryAuthStore:
    return InMemoryAuthStore()


@pytest.fixture
def users() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def session() -> FakeSession:
    return FakeSession()


@pytest.fixture
def auth_service(
    users: InMemoryUserRepository,
    session: FakeSession,
    store: InMemoryAuthStore,
    settings: Settings,
) -> AuthService:
    # Sahteler protokolleri yapısal olarak karşılar (duck typing).
    return AuthService(users=users, session=session, store=store, settings=settings)
