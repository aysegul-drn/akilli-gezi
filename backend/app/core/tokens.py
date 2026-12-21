"""JWT erişim token'ları (HS256). Token yalnızca HttpOnly çerezde taşınır; JS erişemez."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import MIN_JWT_SECRET_LENGTH, Settings

ALGORITHM = "HS256"
EXPECTED_TYP = "access"
_LEEWAY_SECONDS = 5


class TokenError(Exception):
    """Token geçersiz, süresi dolmuş veya beklenen türde değil."""


class TokenConfigurationError(RuntimeError):
    """JWT anahtarı tanımlı değil veya çok kısa; token üretilmez."""


@dataclass(frozen=True)
class AccessToken:
    value: str
    jti: str
    expires_at: datetime


@dataclass(frozen=True)
class DecodedToken:
    user_id: int
    jti: str
    expires_at: datetime


def _secret(settings: Settings) -> str:
    secret = settings.jwt_secret.get_secret_value()
    if len(secret) < MIN_JWT_SECRET_LENGTH:
        raise TokenConfigurationError("JWT_SECRET en az 32 karakter olmalı")
    return secret


def create_access_token(
    user_id: int, settings: Settings, now: datetime | None = None
) -> AccessToken:
    issued_at = now or datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=settings.access_token_expire_minutes)
    jti = uuid.uuid4().hex
    payload = {
        "sub": str(user_id),
        "jti": jti,
        "typ": EXPECTED_TYP,
        "iat": issued_at,
        "exp": expires_at,
    }
    value = jwt.encode(payload, _secret(settings), algorithm=ALGORITHM)
    return AccessToken(value=value, jti=jti, expires_at=expires_at)


def decode_access_token(token: str, settings: Settings) -> DecodedToken:
    try:
        claims = jwt.decode(
            token,
            _secret(settings),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "jti", "typ", "iat", "exp"]},
            leeway=_LEEWAY_SECONDS,
        )
    except jwt.PyJWTError as exc:
        raise TokenError from exc

    if claims.get("typ") != EXPECTED_TYP:
        raise TokenError
    try:
        user_id = int(claims["sub"])
    except (TypeError, ValueError) as exc:
        raise TokenError from exc
    return DecodedToken(
        user_id=user_id,
        jti=str(claims["jti"]),
        expires_at=datetime.fromtimestamp(int(claims["exp"]), tz=UTC),
    )
