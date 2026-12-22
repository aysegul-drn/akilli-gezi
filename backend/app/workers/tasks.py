"""Asenkron sesli rehber üretim görevleri (Celery)."""

from __future__ import annotations

import asyncio
import logging

from app.core.config import get_settings
from app.db.session import create_engine, create_session_factory
from app.repositories.audio_guide_repository import AudioGuideRepository
from app.repositories.poi_repository import PoiRepository
from app.services.audio_guide_service import AudioGuideService
from app.services.errors import AudioTextEmptyError, AudioTextTooLongError, NotFoundError
from app.services.storage import S3AudioStorage
from app.services.tts import create_tts_adapter
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# İş mantığı hataları tekrar denemekle düzelmez; sadece geçici/harici hatalar yeniden denenir.
NON_RETRYABLE_ERRORS = (NotFoundError, AudioTextEmptyError, AudioTextTooLongError)


async def _run_generate_audio_guide(guide_id: int) -> dict[str, object]:
    settings = get_settings()
    engine = create_engine(settings)
    session_factory = create_session_factory(engine)
    storage = S3AudioStorage(settings)
    tts = create_tts_adapter(settings)
    try:
        async with session_factory() as session:
            service = AudioGuideService(
                guides=AudioGuideRepository(session),
                pois=PoiRepository(session),
                session=session,
                storage=storage,
                settings=settings,
                tts=tts,
            )
            view = await service.generate_audio_guide(guide_id)
            return {
                "id": view.id,
                "poi_id": view.poi_id,
                "locale": view.locale,
                "status": view.status.value,
                "duration_seconds": view.duration_seconds,
            }
    finally:
        await engine.dispose()


@celery_app.task(
    name="app.workers.tasks.generate_audio_guide",
    bind=True,
    max_retries=3,
    default_retry_delay=5,
)
def generate_audio_guide_task(self, guide_id: int) -> dict[str, object]:
    """Durak metninden asenkron ses üretir; geçici hatalarda üstel bekleme ile tekrar dener."""
    settings = get_settings()
    try:
        return asyncio.run(_run_generate_audio_guide(guide_id))
    except NON_RETRYABLE_ERRORS:
        logger.error("audio_guide_task_non_retryable guide_id=%s", guide_id)
        raise
    except Exception as exc:
        retries = self.request.retries
        max_retries = settings.celery_task_max_retries
        if retries >= max_retries:
            logger.exception(
                "audio_guide_task_exhausted guide_id=%s retries=%s",
                guide_id,
                retries,
            )
            raise
        countdown = settings.celery_task_retry_backoff_seconds * (2**retries)
        logger.warning(
            "audio_guide_task_retry guide_id=%s retry=%s countdown=%s",
            guide_id,
            retries + 1,
            countdown,
        )
        raise self.retry(exc=exc, countdown=countdown, max_retries=max_retries)


def dispatch_audio_generation(guide_id: int) -> None:
    """API katmanının Celery görevini kuyruğa atması için ince yardımcı."""
    generate_audio_guide_task.delay(guide_id)
