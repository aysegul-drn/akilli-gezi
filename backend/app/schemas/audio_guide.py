from pydantic import BaseModel, Field

from app.core.i18n import DEFAULT_LOCALE, Locale
from app.models.audio_guide import AudioGuideStatus


class AudioGuideGenerateRequest(BaseModel):
    locale: Locale = DEFAULT_LOCALE
    voice: str | None = Field(default=None, min_length=1, max_length=64)


class AudioGuideResponse(BaseModel):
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


class AudioGuideListResponse(BaseModel):
    items: list[AudioGuideResponse]


class VoiceCatalogResponse(BaseModel):
    provider: str
    voices: dict[str, list[str]]
