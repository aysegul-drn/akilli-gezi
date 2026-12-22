from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.route import Route


class RouteRepository:
    """Rota veri erişimi. Duraklar `selectinload` ile tek ek sorguda yüklenir (N+1 yok)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_routes(self, *, limit: int, offset: int) -> list[Route]:
        stmt = (
            select(Route)
            .options(selectinload(Route.stops))
            .order_by(Route.id)
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_by_id(self, route_id: int) -> Route | None:
        stmt = select(Route).options(selectinload(Route.stops)).where(Route.id == route_id)
        return await self._session.scalar(stmt)

    async def get_by_name(self, name: str) -> Route | None:
        return await self._session.scalar(select(Route).where(Route.name == name))

    async def exists_for_owner(self, route_id: int, owner_id: int) -> bool:
        """Rota var ve bu kullanıcıya ait mi? Yalnızca kimlik sorgusu (duraklar yüklenmez)."""
        stmt = select(Route.id).where(Route.id == route_id, Route.owner_id == owner_id)
        return await self._session.scalar(stmt) is not None

    async def add(self, route: Route) -> Route:
        """Rotayı oturuma ekler ve id'sini almak için flush eder. Commit servistedir."""
        self._session.add(route)
        await self._session.flush()
        return route

    async def count(self) -> int:
        return int(await self._session.scalar(select(func.count(Route.id))) or 0)
