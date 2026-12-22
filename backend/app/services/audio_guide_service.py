"""Sesli rehber üretim ve sorgulama iş mantığı.

- Aynı metin + dil + ses + sağlayıcı (content_hash) için zaten `done` kayıt varsa
  tekrar üretim yapılmaz (Performans ilkesi).
- İçerik değiştiğinde `content_hash` farklılaşır ve yeniden üretim kuyruğa alınır.
- Metin uzunluk sınırı (`tts_max_text_length`) güvenlik amacıyla doğrulanır.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.audio_guide import AudioGuide, AudioGuideStatus
from app.models.poi import Poi
from app.repositories.audio_guide_repository import AudioGuideRepository
from app.repositories.poi_repository import PoiRepository
from app.services.errors import (
    AudioTextEmptyError,
    AudioTextTooLongError,
    NotFoundError,
)
from app.services.storage import AudioStorage
from app.services.tts import TtsAdapter, compute_content_hash, resolve_voice

logger = logging.getLogger(__name__)

TaskDispatcher = Callable[[int], None]


@dataclass(frozen=True)
class AudioGuideView:
    id: int
    poi_id: int
    locale: str
    status: AudioGuideStatus
    voice: str | None
    provider: str | None
    duration_seconds: int | None
    attempts: int
    audio_url: str | None
    reused: bool = False


def build_poi_narration_text(poi: Poi, locale: str) -> str:
    """POI'nin seçilen dildeki (yoksa ilk mevcut) metnini anlatım için birleştirir."""
    translation = next((t for t in poi.translations if t.locale == locale), None)
    if translation is None and poi.translations:
        translation = poi.translations[0]
    if translation is None:
        return ""
    parts = [translation.name.strip()]
    if translation.description and translation.description.strip():
        parts.append(translation.description.strip())
    return ". ".join(part for part in parts if part)


def build_storage_key(poi_id: int, locale: str, content_hash: str) -> str:
    return f"audio/{poi_id}/{locale}/{content_hash[:16]}.mp3"


class AudioGuideService:
    def __init__(
        self,
        *,
        guides: AudioGuideRepository,
        pois: PoiRepository,
        session: AsyncSession,
        storage: AudioStorage,
        settings: Settings,
        tts: TtsAdapter | None = None,
    ) -> None:
        self._guides = guides
        self._pois = pois
        self._session = session
        self._storage = storage
        self._settings = settings
        self._tts = tts

    async def _to_view(self, guide: AudioGuide, *, reused: bool = False) -> AudioGuideView:
        audio_url: str | None = None
        if guide.status == AudioGuideStatus.DONE and guide.storage_key:
            audio_url = await self._storage.generate_presigned_url(guide.storage_key)
        return AudioGuideView(
            id=guide.id,
            poi_id=guide.poi_id,
            locale=guide.locale,
            status=guide.status,
            voice=guide.voice,
            provider=guide.provider,
            duration_seconds=guide.duration_seconds,
            attempts=guide.attempts,
            audio_url=audio_url,
            reused=reused,
        )

    async def get_guide(self, poi_id: int, locale: str) -> AudioGuideView:
        guide = await self._guides.get_by_poi_and_locale(poi_id, locale)
        if guide is None:
            raise NotFoundError
        return await self._to_view(guide)

    async def list_guides(self, poi_id: int) -> list[AudioGuideView]:
        poi = await self._pois.get_by_id(poi_id)
        if poi is None:
            raise NotFoundError
        guides = await self._guides.list_by_poi(poi_id)
        return [await self._to_view(g) for g in guides]

    async def request_generation(
        self,
        *,
        poi_id: int,
        locale: str,
        voice: str | None,
        dispatcher: TaskDispatcher,
    ) -> AudioGuideView:
        poi = await self._pois.get_by_id(poi_id)
        if poi is None:
            raise NotFoundError

        provider = self._settings.tts_provider
        selected_voice = resolve_voice(provider, locale, voice)
        text = build_poi_narration_text(poi, locale)
        if not text:
            raise AudioTextEmptyError
        if len(text) > self._settings.tts_max_text_length:
            raise AudioTextTooLongError

        content_hash = compute_content_hash(text, locale, selected_voice, provider)
        existing = await self._guides.get_by_poi_and_locale(poi_id, locale)

        if existing is not None and existing.content_hash == content_hash:
            if existing.status == AudioGuideStatus.DONE and existing.storage_key:
                # Aynı içerik zaten üretilmiş: tekrar üretim yok.
                return await self._to_view(existing, reused=True)
            if existing.status in (AudioGuideStatus.PENDING, AudioGuideStatus.PROCESSING):
                # Aynı içerik zaten kuyrukta veya işleniyor.
                return await self._to_view(existing, reused=True)

        guide = await self._guides.upsert_pending(
            poi_id=poi_id,
            locale=locale,
            voice=selected_voice,
            provider=provider,
            content_hash=content_hash,
        )
        await self._session.commit()
        dispatcher(guide.id)
        return await self._to_view(guide, reused=False)

    async def generate_audio_guide(self, guide_id: int) -> AudioGuideView:
        """Celery worker tarafından çağrılır: TTS sentezler ve MinIO/S3'e yükler."""
        if self._tts is None:
            raise RuntimeError("TTS adaptörü yapılandırılmadı")

        guide = await self._guides.get_by_id(guide_id)
        if guide is None:
            raise NotFoundError

        poi = await self._pois.get_by_id(guide.poi_id)
        if poi is None:
            await self._guides.mark_failed(guide, error_code="poi_not_found")
            await self._session.commit()
            raise NotFoundError

        text = build_poi_narration_text(poi, guide.locale)
        if not text:
            await self._guides.mark_failed(guide, error_code="audio_text_empty")
            await self._session.commit()
            raise AudioTextEmptyError
        if len(text) > self._settings.tts_max_text_length:
            await self._guides.mark_failed(guide, error_code="audio_text_too_long")
            await self._session.commit()
            raise AudioTextTooLongError

        await self._guides.mark_processing(guide)
        await self._session.commit()

        try:
            tts_result = await self._tts.synthesize(
                text=text,
                locale=guide.locale,
                voice=guide.voice,
            )
            key = build_storage_key(
                guide.poi_id,
                guide.locale,
                guide.content_hash or "default",
            )
            await self._storage.upload_audio(
                key=key,
                data=tts_result.audio_bytes,
                content_type=tts_result.content_type,
            )
            await self._guides.mark_done(
                guide,
                storage_key=key,
                duration_seconds=tts_result.duration_seconds,
            )
            await self._session.commit()
            logger.info(
                "audio_guide_generated guide_id=%s poi_id=%s locale=%s provider=%s",
                guide.id,
                guide.poi_id,
                guide.locale,
                guide.provider,
            )
            return await self._to_view(guide)
        except Exception as exc:
            error_code = getattr(exc, "code", "generation_failed")
            await self._guides.mark_failed(guide, error_code=error_code)
            await self._session.commit()
            logger.warning(
                "audio_guide_generation_failed guide_id=%s attempts=%s error_code=%s",
                guide.id,
                guide.attempts,
                error_code,
            )
            raise
