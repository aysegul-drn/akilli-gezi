import asyncio
import functools
from collections.abc import Callable, Coroutine
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.core.passwords import verify_password
from app.core.tokens import decode_access_token
from app.schemas.user import LoginRequest, UserCreate
from app.services.auth_service import AuthService
from app.services.errors import (
    InvalidCredentialsError,
    NotAuthenticatedError,
    RateLimitedError,
    RegistrationFailedError,
)
from app.services.rate_limit import RateLimiter
from tests.unit.conftest import FakeSession, InMemoryAuthStore, InMemoryUserRepository

PASSWORD = "Guvenli-1234"
IP = "203.0.113.7"


def aio(test: Callable[..., Coroutine[Any, Any, None]]) -> Callable[..., None]:
    """Async test fonksiyonunu senkron pytest çalıştırıcısına uyarlar (pytest-asyncio gerekmez)."""

    @functools.wraps(test)
    def wrapper(*args: Any, **kwargs: Any) -> None:
        asyncio.run(test(*args, **kwargs))

    return wrapper


def _signup(email: str = "Ayse@Example.com", password: str = PASSWORD) -> UserCreate:
    return UserCreate(email=email, password=password, display_name="Ayşe")


def _login(email: str = "ayse@example.com", password: str = PASSWORD) -> LoginRequest:
    return LoginRequest(email=email, password=password)


@aio
async def test_register_stores_argon2id_hash_not_plaintext(
    auth_service: AuthService, users: InMemoryUserRepository
) -> None:
    result = await auth_service.register(_signup(), IP)

    stored = users.users[result.user.id]
    assert stored.email == "ayse@example.com"
    assert stored.password_hash.startswith("$argon2id$")
    assert PASSWORD not in stored.password_hash
    assert verify_password(stored.password_hash, PASSWORD)


@aio
async def test_register_returns_token_for_new_user(
    auth_service: AuthService, settings: Settings
) -> None:
    result = await auth_service.register(_signup(), IP)

    decoded = decode_access_token(result.access_token.value, settings)
    assert decoded.user_id == result.user.id


@aio
async def test_register_duplicate_email_returns_generic_error(auth_service: AuthService) -> None:
    await auth_service.register(_signup(), IP)

    with pytest.raises(RegistrationFailedError):
        await auth_service.register(_signup(), "198.51.100.1")


@aio
async def test_register_unique_violation_is_rolled_back_and_generic(
    auth_service: AuthService, session: FakeSession, users: InMemoryUserRepository
) -> None:
    async def conflicting_add(user: object) -> None:
        raise IntegrityError("INSERT", {}, Exception("uq_users_email"))

    users.add = conflicting_add  # type: ignore[method-assign]

    with pytest.raises(RegistrationFailedError):
        await auth_service.register(_signup(), IP)
    assert session.rollbacks == 1


@aio
async def test_concurrent_registrations_for_same_email_yield_one_account(
    auth_service: AuthService, users: InMemoryUserRepository
) -> None:
    outcomes = await asyncio.gather(
        auth_service.register(_signup(), "192.0.2.1"),
        auth_service.register(_signup(), "192.0.2.2"),
        return_exceptions=True,
    )

    successes = [o for o in outcomes if not isinstance(o, BaseException)]
    failures = [o for o in outcomes if isinstance(o, RegistrationFailedError)]
    assert len(successes) == 1
    assert len(failures) == 1
    assert len(users.users) == 1


@aio
async def test_login_succeeds_with_correct_password(auth_service: AuthService) -> None:
    await auth_service.register(_signup(), IP)

    result = await auth_service.login(_login(), IP)

    assert result.user.email == "ayse@example.com"


@aio
async def test_login_wrong_password_and_unknown_email_share_one_error(
    auth_service: AuthService,
) -> None:
    await auth_service.register(_signup(), IP)

    with pytest.raises(InvalidCredentialsError):
        await auth_service.login(_login(password="Yanlis-1234"), IP)
    with pytest.raises(InvalidCredentialsError):
        await auth_service.login(_login(email="yok@example.com"), IP)


@aio
async def test_repeated_failures_lock_account_even_with_correct_password(
    auth_service: AuthService, settings: Settings
) -> None:
    await auth_service.register(_signup(), IP)

    for _ in range(settings.login_max_failures):
        with pytest.raises(InvalidCredentialsError):
            await auth_service.login(_login(password="Yanlis-1234"), IP)

    with pytest.raises(RateLimitedError):
        await auth_service.login(_login(), IP)


@aio
async def test_successful_login_resets_failure_counter(
    auth_service: AuthService, store: InMemoryAuthStore
) -> None:
    await auth_service.register(_signup(), IP)
    with pytest.raises(InvalidCredentialsError):
        await auth_service.login(_login(password="Yanlis-1234"), IP)

    await auth_service.login(_login(), IP)

    assert not any(key.startswith("rl:login:fail:") for key in store.counters)


@aio
async def test_login_ip_limit_applies_across_accounts(settings: Settings) -> None:
    limited = settings.model_copy(update={"login_ip_limit": 2})
    service = AuthService(InMemoryUserRepository(), FakeSession(), InMemoryAuthStore(), limited)

    for _ in range(2):
        with pytest.raises(InvalidCredentialsError):
            await service.login(_login(email="a@example.com"), IP)
    with pytest.raises(RateLimitedError):
        await service.login(_login(email="b@example.com"), IP)


@aio
async def test_register_ip_limit_blocks_mass_signup(settings: Settings) -> None:
    limited = settings.model_copy(update={"register_ip_limit": 1})
    service = AuthService(InMemoryUserRepository(), FakeSession(), InMemoryAuthStore(), limited)

    await service.register(_signup(email="bir@example.com"), IP)
    with pytest.raises(RateLimitedError):
        await service.register(_signup(email="iki@example.com"), IP)


@aio
async def test_logout_revokes_token(auth_service: AuthService, store: InMemoryAuthStore) -> None:
    result = await auth_service.register(_signup(), IP)
    token = result.access_token.value

    await auth_service.logout(token)

    assert store.flags
    with pytest.raises(NotAuthenticatedError):
        await auth_service.get_current_user(token)


@aio
async def test_current_user_accepts_valid_token(auth_service: AuthService) -> None:
    result = await auth_service.register(_signup(), IP)

    user = await auth_service.get_current_user(result.access_token.value)

    assert user.id == result.user.id


@aio
@pytest.mark.parametrize("token", [None, "", "gecersiz.token.degeri"])
async def test_current_user_rejects_missing_or_malformed_token(
    auth_service: AuthService, token: str | None
) -> None:
    with pytest.raises(NotAuthenticatedError):
        await auth_service.get_current_user(token)


@aio
async def test_logout_with_garbage_token_is_silent(auth_service: AuthService) -> None:
    await auth_service.logout("gecersiz")
    await auth_service.logout(None)


@aio
async def test_rate_limiter_allows_up_to_limit_then_blocks() -> None:
    limiter = RateLimiter(InMemoryAuthStore())

    results = [await limiter.hit("k", limit=2, window_seconds=60) for _ in range(3)]

    assert results == [True, True, False]
