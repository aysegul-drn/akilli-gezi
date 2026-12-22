import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.core.config import Settings
from app.models.audio_guide import AudioGuide, AudioGuideStatus
from app.services.audio_guide_service import AudioGuideService
from app.services.errors import AudioTextEmptyError, AudioTextTooLongError, TtsProviderError
from app.services.tts import TtsResult, compute_content_hash


class _FakeStorage:
    def __init__(self) -> None:
        self.uploaded: dict[str, bytes] = {}

    async def ensure_bucket(self) -> None:
        return None

    async def upload_audio(
        self, key: str, data: bytes, content_type: str = "audio/mpeg"
    ) -> str:
        self.uploaded[key] = data
        return key

    async def generate_presigned_url(
        self, key: str, expires_in: int | None = None
    ) -> str:
        return f"https://minio.local/audio-guides/{key}?signed=1"


class _FakeTts:
    provider_name = "edge"

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail
        self.calls: list[tuple[str, str, str | None]] = []

    async def synthesize(
        self, text: str, locale: str, voice: str | None = None
    ) -> TtsResult:
        self.calls.append((text, locale, voice))
        if self.should_fail:
            raise TtsProviderError
        return TtsResult(audio_bytes=b"mp3-audio-data", duration_seconds=12)


def _fake_poi(poi_id: int, name: str, description: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(
        id=poi_id,
        translations=[SimpleNamespace(locale="tr", name=name, description=description)],
    )


def test_request_generation_reuses_existing_done_guide_when_hash_matches() -> None:
    settings = Settings(tts_provider="edge")
    poi = _fake_poi(1, "Galata Kulesi", "Tarihi kule")
    content_hash = compute_content_hash(
        "Galata Kulesi. Tarihi kule", "tr", "tr-TR-EmelNeural", "edge"
    )
    existing = AudioGuide(
        id=10,
        poi_id=1,
        locale="tr",
        status=AudioGuideStatus.DONE,
        voice="tr-TR-EmelNeural",
        provider="edge",
        content_hash=content_hash,
        storage_key="audio/1/tr/abc.mp3",
        duration_seconds=15,
        attempts=1,
    )

    guides_repo = AsyncMock()
    guides_repo.get_by_poi_and_locale.return_value = existing
    pois_repo = AsyncMock()
    pois_repo.get_by_id.return_value = poi
    session = AsyncMock()
    storage = _FakeStorage()
    dispatched: list[int] = []

    service = AudioGuideService(
        guides=guides_repo,
        pois=pois_repo,
        session=session,
        storage=storage,
        settings=settings,
    )

    view = asyncio.run(
        service.request_generation(
            poi_id=1, locale="tr", voice=None, dispatcher=dispatched.append
        )
    )

    assert view.reused is True
    assert view.status == AudioGuideStatus.DONE
    assert view.audio_url is not None and "signed=1" in view.audio_url
    assert dispatched == []


def test_request_generation_requeues_when_content_hash_changes() -> None:
    settings = Settings(tts_provider="edge")
    poi = _fake_poi(1, "Galata Kulesi", "Güncellenmiş açıklama")
    existing = AudioGuide(
        id=10,
        poi_id=1,
        locale="tr",
        status=AudioGuideStatus.DONE,
        voice="tr-TR-EmelNeural",
        provider="edge",
        content_hash="old-hash",
        storage_key="audio/1/tr/old.mp3",
        duration_seconds=15,
        attempts=1,
    )
    pending = AudioGuide(
        id=10,
        poi_id=1,
        locale="tr",
        status=AudioGuideStatus.PENDING,
        voice="tr-TR-EmelNeural",
        provider="edge",
        content_hash="new-hash",
        attempts=1,
    )

    guides_repo = AsyncMock()
    guides_repo.get_by_poi_and_locale.return_value = existing
    guides_repo.upsert_pending.return_value = pending
    pois_repo = AsyncMock()
    pois_repo.get_by_id.return_value = poi
    session = AsyncMock()
    dispatched: list[int] = []

    service = AudioGuideService(
        guides=guides_repo,
        pois=pois_repo,
        session=session,
        storage=_FakeStorage(),
        settings=settings,
    )

    view = asyncio.run(
        service.request_generation(
            poi_id=1, locale="tr", voice=None, dispatcher=dispatched.append
        )
    )

    assert view.reused is False
    assert view.status == AudioGuideStatus.PENDING
    assert dispatched == [10]


def test_request_generation_enforces_max_text_length_and_non_empty() -> None:
    settings = Settings(tts_provider="edge", tts_max_text_length=100)
    pois_repo = AsyncMock()
    guides_repo = AsyncMock()
    session = AsyncMock()

    service = AudioGuideService(
        guides=guides_repo,
        pois=pois_repo,
        session=session,
        storage=_FakeStorage(),
        settings=settings,
    )

    pois_repo.get_by_id.return_value = _fake_poi(1, "A" * 120)
    with pytest.raises(AudioTextTooLongError):
        asyncio.run(
            service.request_generation(
                poi_id=1, locale="tr", voice=None, dispatcher=lambda _: None
            )
        )

    pois_repo.get_by_id.return_value = SimpleNamespace(id=2, translations=[])
    with pytest.raises(AudioTextEmptyError):
        asyncio.run(
            service.request_generation(
                poi_id=2, locale="tr", voice=None, dispatcher=lambda _: None
            )
        )


def test_generate_audio_guide_uploads_and_marks_done() -> None:
    settings = Settings(tts_provider="edge")
    poi = _fake_poi(1, "Topkapı Sarayı", "Osmanlı sarayı")
    guide = AudioGuide(
        id=5,
        poi_id=1,
        locale="tr",
        status=AudioGuideStatus.PENDING,
        voice="tr-TR-EmelNeural",
        provider="edge",
        content_hash="abcdef1234567890fedcba",
        attempts=0,
    )

    async def mark_processing(g: AudioGuide) -> AudioGuide:
        g.status = AudioGuideStatus.PROCESSING
        g.attempts += 1
        return g

    async def mark_done(
        g: AudioGuide, *, storage_key: str, duration_seconds: int | None
    ) -> AudioGuide:
        g.status = AudioGuideStatus.DONE
        g.storage_key = storage_key
        g.duration_seconds = duration_seconds
        return g

    guides_repo = AsyncMock()
    guides_repo.get_by_id.return_value = guide
    guides_repo.mark_processing.side_effect = mark_processing
    guides_repo.mark_done.side_effect = mark_done
    pois_repo = AsyncMock()
    pois_repo.get_by_id.return_value = poi
    storage = _FakeStorage()
    tts = _FakeTts()

    service = AudioGuideService(
        guides=guides_repo,
        pois=pois_repo,
        session=AsyncMock(),
        storage=storage,
        settings=settings,
        tts=tts,
    )

    view = asyncio.run(service.generate_audio_guide(5))

    assert view.status == AudioGuideStatus.DONE
    assert view.duration_seconds == 12
    assert view.audio_url is not None
    assert "audio/1/tr/abcdef1234567890.mp3" in storage.uploaded


def test_generate_audio_guide_marks_failed_on_tts_error() -> None:
    settings = Settings(tts_provider="edge")
    poi = _fake_poi(1, "Topkapı Sarayı", "Osmanlı sarayı")
    guide = AudioGuide(
        id=6,
        poi_id=1,
        locale="tr",
        status=AudioGuideStatus.PENDING,
        voice="tr-TR-EmelNeural",
        provider="edge",
        content_hash="abcdef1234567890",
        attempts=0,
    )
    guides_repo = AsyncMock()
    guides_repo.get_by_id.return_value = guide
    pois_repo = AsyncMock()
    pois_repo.get_by_id.return_value = poi

    service = AudioGuideService(
        guides=guides_repo,
        pois=pois_repo,
        session=AsyncMock(),
        storage=_FakeStorage(),
        settings=settings,
        tts=_FakeTts(should_fail=True),
    )

    with pytest.raises(TtsProviderError):
        asyncio.run(service.generate_audio_guide(6))

    guides_repo.mark_failed.assert_awaited_once_with(guide, error_code="tts_unavailable")
