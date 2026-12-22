from collections.abc import Sequence
from typing import NamedTuple

from geoalchemy2 import Geometry
from sqlalchemy import cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.poi import Poi, PoiCategory
from app.models.route import Route


class CorridorRow(NamedTuple):
    poi: Poi
    distance_m: float  # POI ile rota çizgisi arasındaki en kısa mesafe (metre, geography)
    position: float  # POI'nin rota üzerindeki konumu (0..1)


class PoiRepository:
    """POI veri erişimi. Çeviriler `selectinload` ile tek ek sorguda yüklenir (N+1 yok)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, poi_id: int) -> Poi | None:
        stmt = select(Poi).options(selectinload(Poi.translations)).where(Poi.id == poi_id)
        result = await self._session.scalars(stmt)
        return result.one_or_none()

    async def list_pois(
        self,
        *,
        category: PoiCategory | None,
        limit: int,
        offset: int,
    ) -> list[Poi]:
        stmt = select(Poi).options(selectinload(Poi.translations))
        if category is not None:
            stmt = stmt.where(Poi.category == category)
        # Sayfalama için sabit sıralama zorunlu.
        stmt = stmt.order_by(Poi.id).limit(limit).offset(offset)
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def list_corridor_pois(
        self,
        *,
        route_id: int,
        distance_m: float,
        categories: Sequence[PoiCategory],
        limit: int,
        offset: int,
    ) -> list[CorridorRow]:
        """Rota koridorundaki POI'ler, rota boyunca sıralı.

        - `ST_DWithin` geography üzerinde metre cinsinden çalışır; `pois.location` GIST
          indeksini kullanır.
        - `ST_LineLocatePoint` geometri üzerinde (boylam/enlem düzleminde) çalışır; rota boyunca
          sıralama için yeterlidir. Metrik mesafe için `distance_m` (geography) kullanılır.
        - Sıralama `(position, id)` ile sabittir; OFFSET sayfalaması tutarlı kalır.
        """
        route_line = cast(Route.path, Geometry)
        distance = func.ST_Distance(Poi.location, Route.path).label("distance_m")
        position = func.ST_LineLocatePoint(route_line, cast(Poi.location, Geometry)).label(
            "position"
        )

        stmt = (
            select(Poi, distance, position)
            .join(Route, Route.id == route_id)
            .where(func.ST_DWithin(Poi.location, Route.path, distance_m))
            .options(selectinload(Poi.translations))
        )
        if categories:
            stmt = stmt.where(Poi.category.in_(list(categories)))
        stmt = stmt.order_by(position, Poi.id).limit(limit).offset(offset)

        result = await self._session.execute(stmt)
        return [CorridorRow(poi, float(dist), float(pos)) for poi, dist, pos in result.all()]

    async def get_by_id(self, poi_id: int) -> Poi | None:
        stmt = select(Poi).options(selectinload(Poi.translations)).where(Poi.id == poi_id)
        return await self._session.scalar(stmt)

    async def count(self) -> int:
        return int(await self._session.scalar(select(func.count(Poi.id))) or 0)
