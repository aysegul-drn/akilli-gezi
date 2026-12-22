from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.poi import Poi, PoiCategory


class PoiRepository:
    """POI veri erişimi. Çeviriler `selectinload` ile tek ek sorguda yüklenir (N+1 yok)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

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

    async def get_by_id(self, poi_id: int) -> Poi | None:
        stmt = select(Poi).options(selectinload(Poi.translations)).where(Poi.id == poi_id)
        return await self._session.scalar(stmt)

    async def count(self) -> int:
        return int(await self._session.scalar(select(func.count(Poi.id))) or 0)
