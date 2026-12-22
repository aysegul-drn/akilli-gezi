"""Sesli rehber üretim ve durum sorgulama API uçları (Faz 6).

Güvenlik:
- Üretim başlatma (`POST`) oturum + CSRF + kullanıcı bazlı rate limit gerektirir.
- Ses dosyası URL'si private MinIO/S3 bucket üzerinden süreli imzalı URL olarak döner.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from app.api.deps import (
    AudioGuideServiceDep,
    AudioTaskDispatcherDep,
    RateLimiterDep,
    get_current_user,
    require_csrf,
)
from app.core.config import get_settings
from app.core.i18n import Locale
from app.models.user import User
from app.schemas.audio_guide import (
    AudioGuideGenerateRequest,
    AudioGuideListResponse,
    AudioGuideResponse,
    VoiceCatalogResponse,
)
from app.services.audio_guide_service import AudioGuideView
from app.services.tts import AVAILABLE_VOICES

router = APIRouter(prefix="/api/v1", tags=["sesli-rehber"])


def _serialize(view: AudioGuideView) -> AudioGuideResponse:
    return AudioGuideResponse(
        id=view.id,
        poi_id=view.poi_id,
        locale=view.locale,
        status=view.status,
        voice=view.voice,
        provider=view.provider,
        duration_seconds=view.duration_seconds,
        attempts=view.attempts,
        audio_url=view.audio_url,
        reused=view.reused,
    )


@router.get("/audio-guides/voices", response_model=VoiceCatalogResponse)
async def list_voices() -> VoiceCatalogResponse:
    settings = get_settings()
    provider_voices = AVAILABLE_VOICES.get(settings.tts_provider, {})
    return VoiceCatalogResponse(
        provider=settings.tts_provider,
        voices={locale: list(voices) for locale, voices in provider_voices.items()},
    )


@router.get("/pois/{poi_id}/audio-guides", response_model=AudioGuideListResponse)
async def list_poi_audio_guides(
    poi_id: Annotated[int, Path(ge=1)],
    service: AudioGuideServiceDep,
) -> AudioGuideListResponse:
    views = await service.list_guides(poi_id)
    return AudioGuideListResponse(items=[_serialize(v) for v in views])


@router.get("/pois/{poi_id}/audio-guides/{locale}", response_model=AudioGuideResponse)
async def get_poi_audio_guide(
    poi_id: Annotated[int, Path(ge=1)],
    locale: Locale,
    service: AudioGuideServiceDep,
) -> AudioGuideResponse:
    view = await service.get_guide(poi_id, locale)
    return _serialize(view)


@router.post(
    "/pois/{poi_id}/audio-guides",
    response_model=AudioGuideResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_csrf)],
)
async def generate_poi_audio_guide(
    poi_id: Annotated[int, Path(ge=1)],
    payload: AudioGuideGenerateRequest,
    user: Annotated[User, Depends(get_current_user)],
    service: AudioGuideServiceDep,
    dispatcher: AudioTaskDispatcherDep,
    limiter: RateLimiterDep,
) -> AudioGuideResponse:
    settings = get_settings()
    await limiter.check(
        f"audio_generate:user:{user.id}",
        limit=settings.audio_generate_user_limit,
        window_seconds=settings.audio_generate_window_seconds,
    )
    view = await service.request_generation(
        poi_id=poi_id,
        locale=payload.locale,
        voice=payload.voice,
        dispatcher=dispatcher,
    )
    return _serialize(view)
