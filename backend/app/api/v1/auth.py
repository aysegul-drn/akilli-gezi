"""Kimlik doğrulama uçları: CSRF belirteci, kayıt, giriş, çıkış ve oturumdaki kullanıcı.

Durum değiştiren uçlar (POST) CSRF doğrulamasından geçer. Tüm kimlik yanıtları
`Cache-Control: no-store` ile gönderilir (ara önbellekte kişisel veri kalmaz).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.cookies import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    clear_session_cookies,
    new_csrf_token,
    set_csrf_cookie,
    set_session_cookies,
)
from app.api.deps import AuthServiceDep, get_client_ip, get_current_user, require_csrf
from app.core.config import get_settings
from app.models.user import User
from app.schemas.user import LoginRequest, UserCreate, UserResponse
from app.services.auth_service import AuthResult

router = APIRouter(prefix="/api/v1/auth", tags=["kimlik-doğrulama"])

CurrentUser = Annotated[User, Depends(get_current_user)]


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def _apply_session(response: Response, result: AuthResult) -> None:
    # Oturum açılınca CSRF belirteci de yenilenir (oturum sabitleme riskine karşı).
    set_session_cookies(
        response,
        access=result.access_token,
        csrf_token=new_csrf_token(),
        settings=get_settings(),
    )
    _no_store(response)


@router.get("/csrf", status_code=status.HTTP_204_NO_CONTENT)
async def issue_csrf_token(request: Request) -> Response:
    """İstemci, POST öncesi bu uçtan CSRF çerezini alır. Mevcut geçerli belirteç korunur."""
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    token = request.cookies.get(CSRF_COOKIE_NAME) or new_csrf_token()
    set_csrf_cookie(response, token, get_settings())
    _no_store(response)
    return response


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
)
async def register(
    payload: UserCreate,
    request: Request,
    response: Response,
    service: AuthServiceDep,
) -> UserResponse:
    result = await service.register(payload, get_client_ip(request))
    _apply_session(response, result)
    return UserResponse.model_validate(result.user)


@router.post("/login", response_model=UserResponse, dependencies=[Depends(require_csrf)])
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: AuthServiceDep,
) -> UserResponse:
    result = await service.login(payload, get_client_ip(request))
    _apply_session(response, result)
    return UserResponse.model_validate(result.user)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)],
)
async def logout(request: Request, service: AuthServiceDep) -> Response:
    await service.logout(request.cookies.get(ACCESS_COOKIE_NAME))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookies(response, get_settings())
    _no_store(response)
    return response


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser, response: Response) -> UserResponse:
    _no_store(response)
    return UserResponse.model_validate(user)
