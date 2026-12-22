import asyncio

import httpx
import pytest

from app.core.config import Settings
from app.services.errors import TtsProviderError, UnsupportedVoiceError
from app.services.tts import (
    EdgeTtsAdapter,
    OpenAiTtsAdapter,
    compute_content_hash,
    create_tts_adapter,
    resolve_voice,
)


def test_resolve_voice_defaults_and_validation() -> None:
    assert resolve_voice("edge", "tr", None) == "tr-TR-EmelNeural"
    assert resolve_voice("edge", "en", "en-US-GuyNeural") == "en-US-GuyNeural"
    assert resolve_voice("openai", "tr", "nova") == "nova"

    with pytest.raises(UnsupportedVoiceError):
        resolve_voice("edge", "tr", "unknown-voice")


def test_compute_content_hash_normalizes_whitespace_and_detects_changes() -> None:
    h1 = compute_content_hash("Ayasofya   Camii", "tr", "tr-TR-EmelNeural", "edge")
    h2 = compute_content_hash("Ayasofya Camii", "tr", "tr-TR-EmelNeural", "edge")
    h3 = compute_content_hash("Ayasofya Camii (yeni)", "tr", "tr-TR-EmelNeural", "edge")
    h4 = compute_content_hash("Ayasofya Camii", "en", "en-US-JennyNeural", "edge")

    assert h1 == h2
    assert h1 != h3
    assert h1 != h4


def test_openai_tts_adapter_synthesizes_audio() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-key"
        return httpx.Response(200, content=b"ID3-fake-mp3-bytes" * 100)

    async def _run() -> None:
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            adapter = OpenAiTtsAdapter(api_key="test-key", client=client)
            result = await adapter.synthesize("Merhaba İstanbul", locale="tr", voice="alloy")
        assert result.audio_bytes.startswith(b"ID3-fake-mp3-bytes")
        assert result.content_type == "audio/mpeg"
        assert result.duration_seconds is not None and result.duration_seconds >= 1

    asyncio.run(_run())


def test_openai_tts_adapter_requires_api_key() -> None:
    adapter = OpenAiTtsAdapter(api_key="")
    with pytest.raises(TtsProviderError):
        asyncio.run(adapter.synthesize("Test", locale="tr"))


def test_create_tts_adapter_selects_configured_provider() -> None:
    edge_settings = Settings(tts_provider="edge")
    assert isinstance(create_tts_adapter(edge_settings), EdgeTtsAdapter)

    openai_settings = Settings(tts_provider="openai", openai_api_key="sk-test")
    assert isinstance(create_tts_adapter(openai_settings), OpenAiTtsAdapter)
