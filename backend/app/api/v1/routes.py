"""Rota uçları: önizleme (OSRM) ve kaydetme.

Güvenlik:
- Her POST CSRF doğrulamasından geçer (double-submit).
- Önizleme herkese açıktır; IP başına hız sınırı uygulanır (Redis, fail-closed).
- Kaydetme giriş gerektirir; kullanıcı başına hız sınırı uygulanır.
- Girdi Pydantic ile doğrulanır; geometri istemciden alınmaz, sunucu yeniden hesaplar.

Önbellek: önizleme yanıtları `X-Cache: HIT|MISS` başlığı ile işaretlenir.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.deps import (
    RateLimiterDep,
    RoutePlannerDep,
    RouteServiceDep,
    get_client_ip,
    get_current_user,
    require_csrf,
)
from app.core.config import get_settings
from app.models.user import User
from app.schemas.common import Coordinate
from app.schemas.route import CreateRouteRequest, PlanRouteRequest, PlanRouteResponse, RouteResponse
from app.services.errors import RateLimitedError

router = APIRouter(prefix="/api/v1/routes", tags=["rotalar"])

CurrentUser = Annotated[User, Depends(get_current_user)]


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


@router.post(
    "/plan",
    response_model=PlanRouteResponse,
    dependencies=[Depends(require_csrf)],
)
async def plan_route(
    payload: PlanRouteRequest,
    request: Request,
    response: Response,
    planner: RoutePlannerDep,
    limiter: RateLimiterDep,
) -> PlanRouteResponse:
    settings = get_settings()
    allowed = await limiter.hit(
        f"rl:route-plan:ip:{get_client_ip(request)}",
        settings.route_plan_ip_limit,
        settings.route_plan_window_seconds,
    )
    if not allowed:
        raise RateLimitedError

    planned = await planner.plan(payload.points)
    response.headers["X-Cache"] = "HIT" if planned.from_cache else "MISS"
    return PlanRouteResponse(
        path=[Coordinate(lat=lat, lng=lng) for lng, lat in planned.path],
        distance_m=planned.distance_m,
        duration_s=planned.duration_s,
    )


@router.post(
    "",
    response_model=RouteResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
)
async def create_route(
    payload: CreateRouteRequest,
    response: Response,
    user: CurrentUser,
    service: RouteServiceDep,
    limiter: RateLimiterDep,
) -> RouteResponse:
    settings = get_settings()
    allowed = await limiter.hit(
        f"rl:route-save:user:{user.id}",
        settings.route_save_user_limit,
        settings.route_save_window_seconds,
    )
    if not allowed:
        raise RateLimitedError

    _no_store(response)
    return await service.create_route(user.id, payload.name, payload.stops)
