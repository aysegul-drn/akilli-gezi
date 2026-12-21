import asyncio
import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.passwords import (
    dummy_password_hash,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.core.tokens import AccessToken, TokenError, create_access_token, decode_access_token
from app.models.user import User
from app.repositories.auth_store import AuthStore
from app.repositories.user_repository import UserRepository
from app.schemas.user import LoginRequest, UserCreate
from app.services.errors import (
    InvalidCredentialsError,
    NotAuthenticatedError,
    RateLimitedError,
    RegistrationFailedError,
)
from app.services.rate_limit import RateLimiter


@dataclass(frozen=True)
class AuthResult:
    user: User
    access_token: AccessToken


def _email_digest(email: str) -> str:
    """Rate limit anahtarlarında e-posta açık metin olarak tutulmaz (kişisel veri)."""
    return hashlib.sha256(email.encode("utf-8")).hexdigest()


def _revoked_key(jti: str) -> str:
    return f"auth:revoked:{jti}"


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        session: AsyncSession,
        store: AuthStore,
        settings: Settings,
    ) -> None:
        self._users = users
        self._session = session
        self._store = store
        self._limiter = RateLimiter(store)
        self._settings = settings

    async def register(self, payload: UserCreate, client_ip: str) -> AuthResult:
        await self._enforce_ip_limit(
            f"rl:register:ip:{client_ip}",
            self._settings.register_ip_limit,
            self._settings.register_window_seconds,
        )

        # Aynı e-posta için ayrı bir hata dönülmez: yanıt, kaydın nedenini ifşa etmez.
        if await self._users.get_by_email(payload.email) is not None:
            raise RegistrationFailedError

        password_hash = await asyncio.to_thread(hash_password, payload.password)
        user = User(
            email=payload.email,
            display_name=payload.display_name,
            password_hash=password_hash,
            phone_number=payload.phone_number,
        )
        try:
            await self._users.add(user)
            await self._session.commit()
        except IntegrityError as exc:
            # Eşzamanlı kayıtta benzersiz kısıt ihlali: aynı genel hata.
            await self._session.rollback()
            raise RegistrationFailedError from exc
        return self._issue(user)

    async def login(self, payload: LoginRequest, client_ip: str) -> AuthResult:
        settings = self._settings
        await self._enforce_ip_limit(
            f"rl:login:ip:{client_ip}", settings.login_ip_limit, settings.login_window_seconds
        )

        failure_key = f"rl:login:fail:{_email_digest(payload.email)}"
        if await self._limiter.count(failure_key) >= settings.login_max_failures:
            raise RateLimitedError

        user = await self._users.get_by_email(payload.email)
        # Kullanıcı yoksa da Argon2 doğrulaması yapılır; yanıt süresi varlığı ele vermez.
        stored_hash = user.password_hash if user is not None else dummy_password_hash()
        matches = await asyncio.to_thread(verify_password, stored_hash, payload.password)

        if user is None or not matches:
            await self._limiter.record(failure_key, settings.login_window_seconds)
            raise InvalidCredentialsError

        if await asyncio.to_thread(password_needs_rehash, user.password_hash):
            user.password_hash = await asyncio.to_thread(hash_password, payload.password)
            await self._session.commit()

        await self._limiter.reset(failure_key)
        return self._issue(user)

    async def logout(self, token: str | None) -> None:
        """Token'ı kalan ömrü kadar iptal listesine alır. Geçersiz token sessizce yok sayılır."""
        if not token:
            return
        try:
            decoded = decode_access_token(token, self._settings)
        except TokenError:
            return
        remaining = int((decoded.expires_at - datetime.now(UTC)).total_seconds())
        await self._store.set_flag(_revoked_key(decoded.jti), max(remaining, 1))

    async def get_current_user(self, token: str | None) -> User:
        if not token:
            raise NotAuthenticatedError
        try:
            decoded = decode_access_token(token, self._settings)
        except TokenError as exc:
            raise NotAuthenticatedError from exc

        if await self._store.has_flag(_revoked_key(decoded.jti)):
            raise NotAuthenticatedError
        user = await self._users.get_by_id(decoded.user_id)
        if user is None:
            raise NotAuthenticatedError
        return user

    async def _enforce_ip_limit(self, key: str, limit: int, window_seconds: int) -> None:
        if not await self._limiter.hit(key, limit, window_seconds):
            raise RateLimitedError

    def _issue(self, user: User) -> AuthResult:
        token = create_access_token(user.id, self._settings)
        return AuthResult(user=user, access_token=token)
