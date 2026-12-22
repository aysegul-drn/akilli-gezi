import secrets
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.cookies import ACCESS_COOKIE_NAME, CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.core.config import get_settings
from app.db.session import get_session
from app.models.user import User
from app.repositories.auth_store import RedisAuthStore
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.errors import CsrfError


def get_auth_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthService:
    return AuthService(
        users=UserRepository(session),
        session=session,
        store=RedisAuthStore(request.app.state.redis),
        settings=get_settings(),
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_client_ip(request: Request) -> str:
    # Ters vekil (Nginx) arkasında X-Forwarded-For güvenilir proxy listesiyle işlenecek (Faz 9).
    return request.client.host if request.client else "unknown"


def require_csrf(request: Request) -> None:
    """Double-submit doğrulaması: çerez ile `X-CSRF-Token` başlığı birebir eşleşmelidir."""
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    header_token = request.headers.get(CSRF_HEADER_NAME)
    if not cookie_token or not header_token:
        raise CsrfError
    # compare_digest için bayta çevrilir: başlıkta ASCII dışı karakter TypeError üretmez.
    if not secrets.compare_digest(cookie_token.encode(), header_token.encode()):
        raise CsrfError


async def get_current_user(request: Request, service: AuthServiceDep) -> User:
    return await service.get_current_user(request.cookies.get(ACCESS_COOKIE_NAME))
