from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.route import Route, Stop
from app.repositories.route_repository import RouteRepository
from app.schemas.common import Coordinate, PageParams
from app.schemas.route import RouteResponse, StopInput, StopResponse
from app.services.errors import NotFoundError, RouteNotFoundError
from app.services.geo import line_geometry, point_geometry, to_coordinate, to_coordinates
from app.services.route_planner import RoutePlanner


def to_route_response(route: Route) -> RouteResponse:
    return RouteResponse(
        id=route.id,
        name=route.name,
        path=to_coordinates(route.path),
        stops=[
            StopResponse(
                sequence=stop.sequence,
                name=stop.name,
                location=to_coordinate(stop.location),
            )
            for stop in route.stops
        ],
    )


class RouteService:
    def __init__(
        self,
        repository: RouteRepository,
        session: AsyncSession,
        planner: RoutePlanner,
    ) -> None:
        self._repository = repository
        self._session = session
        self._planner = planner

    async def list_routes(self, page: PageParams) -> list[RouteResponse]:
        routes = await self._repository.list_routes(limit=page.limit, offset=page.offset)
        return [to_route_response(route) for route in routes]

    async def get_route(self, route_id: int) -> RouteResponse:
        route = await self._repository.get_by_id(route_id)
        if route is None:
            raise NotFoundError
        return to_route_response(route)

    async def create_route(
        self,
        owner_id: int,
        name: str,
        stops: Sequence[StopInput],
    ) -> RouteResponse:
        """Rotayı OSRM'den yeniden hesaplayıp LineString olarak kaydeder.

        Geometri istemciden alınmaz: kaydedilen yol her zaman sunucunun hesapladığı yoldur.
        """
        planned = await self._planner.plan(stops)
        if len(planned.path) < 2:
            raise RouteNotFoundError

        route = Route(owner_id=owner_id, name=name, path=line_geometry(planned.path))
        route.stops = [
            Stop(sequence=index, name=stop.name, location=point_geometry(stop))
            for index, stop in enumerate(stops)
        ]
        await self._repository.add(route)
        await self._session.commit()

        return RouteResponse(
            id=route.id,
            name=route.name,
            path=[Coordinate(lat=lat, lng=lng) for lng, lat in planned.path],
            stops=[
                StopResponse(
                    sequence=index,
                    name=stop.name,
                    location=Coordinate(lat=stop.lat, lng=stop.lng),
                )
                for index, stop in enumerate(stops)
            ],
        )
