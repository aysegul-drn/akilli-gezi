"""Oturum ve CSRF çerezleri.

- `access_token`: JWT. HttpOnly (JS okuyamaz), Secure (yalnızca HTTPS), SameSite=Lax.
- `csrf_token`: double-submit CSRF belirteci. JS'in okuyup `X-CSRF-Token` başlığına
  koyabilmesi için HttpOnly DEĞİLDİR; değeri tek başına bir yetki taşımaz.
"""

import secrets

from starlette.responses import Response

from app.core.config import Settings
from app.core.tokens import AccessToken

ACCESS_COOKIE_NAME = "access_token"
CSRF_COOKIE_NAME = "csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
_SAME_SITE = "lax"


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def _csrf_max_age(settings: Settings) -> int:
    return settings.access_token_expire_minutes * 60


def set_csrf_cookie(response: Response, csrf_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=_csrf_max_age(settings),
        path="/",
        secure=settings.cookie_secure,
        httponly=False,
        samesite=_SAME_SITE,
    )


def set_session_cookies(
    response: Response, access: AccessToken, csrf_token: str, settings: Settings
) -> None:
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access.value,
        max_age=_csrf_max_age(settings),
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite=_SAME_SITE,
    )
    set_csrf_cookie(response, csrf_token, settings)


def clear_session_cookies(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite=_SAME_SITE,
    )
    response.delete_cookie(
        key=CSRF_COOKIE_NAME,
        path="/",
        secure=settings.cookie_secure,
        httponly=False,
        samesite=_SAME_SITE,
    )
