from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audio_guide import AudioGuide, AudioGuideStatus


class AudioGuideRepository:
    """`audio_guides` tablosu için asenkron veri erişim katmanı."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, guide_id: int) -> AudioGuide | None:
        return await self._session.get(AudioGuide, guide_id)

    async def get_by_poi_and_locale(self, poi_id: int, locale: str) -> AudioGuide | None:
        stmt = select(AudioGuide).where(
            AudioGuide.poi_id == poi_id,
            AudioGuide.locale == locale,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_poi(self, poi_id: int) -> Sequence[AudioGuide]:
        stmt = (
            select(AudioGuide)
            .where(AudioGuide.poi_id == poi_id)
            .order_by(AudioGuide.locale.asc())
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def upsert_pending(
        self,
        *,
        poi_id: int,
        locale: str,
        voice: str,
        provider: str,
        content_hash: str,
    ) -> AudioGuide:
        existing = await self.get_by_poi_and_locale(poi_id, locale)
        if existing is None:
            guide = AudioGuide(
                poi_id=poi_id,
                locale=locale,
                status=AudioGuideStatus.PENDING,
                voice=voice,
                provider=provider,
                content_hash=content_hash,
                error_message=None,
            )
            self._session.add(guide)
            await self._session.flush()
            return guide

        existing.status = AudioGuideStatus.PENDING
        existing.voice = voice
        existing.provider = provider
        existing.content_hash = content_hash
        existing.error_message = None
        await self._session.flush()
        return existing

    async def mark_processing(self, guide: AudioGuide) -> AudioGuide:
        guide.status = AudioGuideStatus.PROCESSING
        guide.attempts = (guide.attempts or 0) + 1
        guide.error_message = None
        await self._session.flush()
        return guide

    async def mark_done(
        self,
        guide: AudioGuide,
        *,
        storage_key: str,
        duration_seconds: int | None,
    ) -> AudioGuide:
        guide.status = AudioGuideStatus.DONE
        guide.storage_key = storage_key
        guide.duration_seconds = duration_seconds
        guide.error_message = None
        await self._session.flush()
        return guide

    async def mark_failed(self, guide: AudioGuide, *, error_code: str) -> AudioGuide:
        guide.status = AudioGuideStatus.FAILED
        guide.error_message = error_code[:255]
        await self._session.flush()
        return guide
