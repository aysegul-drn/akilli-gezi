from app.models.route import Route
from app.repositories.route_repository import RouteRepository
from app.schemas.common import PageParams
from app.schemas.route import RouteResponse, StopResponse
from app.services.errors import NotFoundError
from app.services.geo import to_coordinate, to_coordinates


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
    def __init__(self, repository: RouteRepository) -> None:
        self._repository = repository

    async def list_routes(self, page: PageParams) -> list[RouteResponse]:
        routes = await self._repository.list_routes(limit=page.limit, offset=page.offset)
        return [to_route_response(route) for route in routes]

    async def get_route(self, route_id: int) -> RouteResponse:
        route = await self._repository.get_by_id(route_id)
        if route is None:
            raise NotFoundError
        return to_route_response(route)
