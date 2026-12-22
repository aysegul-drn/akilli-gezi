"""TTS adaptör arayüzü ve uygulamaları (Edge-TTS, OpenAI TTS).

Kurallar:
- API anahtarları yalnızca `Settings` (`.env`) üzerinden okunur; koda veya log'a yazılmaz.
- Tüm I/O async/await ile yürütülür; event loop bloklanmaz.
- Metin uzunluk sınırı servis katmanında ve adaptörde doğrulanır.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings
from app.services.errors import TtsProviderError, UnsupportedVoiceError

# Sağlayıcı ve dil bazlı desteklenen ses profilleri.
AVAILABLE_VOICES: dict[str, dict[str, tuple[str, ...]]] = {
    "edge": {
        "tr": ("tr-TR-EmelNeural", "tr-TR-AhmetNeural"),
        "en": ("en-US-JennyNeural", "en-US-GuyNeural"),
    },
    "openai": {
        "tr": ("alloy", "nova", "onyx", "shimmer"),
        "en": ("alloy", "nova", "onyx", "shimmer"),
    },
}


def get_default_voice(provider: str, locale: str) -> str:
    voices = AVAILABLE_VOICES.get(provider, {}).get(locale)
    if not voices:
        raise UnsupportedVoiceError
    return voices[0]


def resolve_voice(provider: str, locale: str, voice: str | None) -> str:
    voices = AVAILABLE_VOICES.get(provider, {}).get(locale)
    if not voices:
        raise UnsupportedVoiceError
    if voice is None:
        return voices[0]
    if voice not in voices:
        raise UnsupportedVoiceError
    return voice


def compute_content_hash(text: str, locale: str, voice: str, provider: str) -> str:
    """Metin + dil + ses + sağlayıcı kombinasyonu için kararlı SHA-256 özeti."""
    normalized = " ".join(text.split())
    payload = f"{provider}|{locale}|{voice}|{normalized}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def estimate_mp3_duration_seconds(audio_bytes: bytes, bitrate_kbps: int = 128) -> int:
    """MP3 bayt uzunluğundan yaklaşık süre (saniye). Boş olmayan ses için en az 1 sn."""
    if not audio_bytes:
        return 0
    bytes_per_second = (bitrate_kbps * 1000) / 8
    return max(1, round(len(audio_bytes) / bytes_per_second))


@dataclass(frozen=True)
class TtsResult:
    audio_bytes: bytes
    content_type: str = "audio/mpeg"
    duration_seconds: int | None = None


class TtsAdapter(Protocol):
    """Tüm TTS sağlayıcılarının uyguladığı ortak asenkron arayüz."""

    provider_name: str

    async def synthesize(self, text: str, locale: str, voice: str | None = None) -> TtsResult: ...


class EdgeTtsAdapter:
    """Ücretsiz Microsoft Edge-TTS adaptörü (edge-tts paketi)."""

    provider_name = "edge"

    async def synthesize(self, text: str, locale: str, voice: str | None = None) -> TtsResult:
        selected_voice = resolve_voice(self.provider_name, locale, voice)
        try:
            import edge_tts  # type: ignore[import-untyped]

            communicate = edge_tts.Communicate(text=text, voice=selected_voice)
            chunks: list[bytes] = []
            async for chunk in communicate.stream():
                if chunk.get("type") == "audio":
                    data = chunk.get("data")
                    if isinstance(data, bytes):
                        chunks.append(data)
        except UnsupportedVoiceError:
            raise
        except Exception as exc:
            raise TtsProviderError from exc

        audio = b"".join(chunks)
        if not audio:
            raise TtsProviderError
        return TtsResult(
            audio_bytes=audio,
            content_type="audio/mpeg",
            duration_seconds=estimate_mp3_duration_seconds(audio, bitrate_kbps=48),
        )


class OpenAiTtsAdapter:
    """OpenAI `/v1/audio/speech` adaptörü (httpx async)."""

    provider_name = "openai"
    endpoint = "https://api.openai.com/v1/audio/speech"

    def __init__(
        self,
        api_key: str,
        model: str = "tts-1",
        timeout_seconds: float = 30.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._client = client

    async def synthesize(self, text: str, locale: str, voice: str | None = None) -> TtsResult:
        if not self._api_key:
            raise TtsProviderError
        selected_voice = resolve_voice(self.provider_name, locale, voice)
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._model,
            "input": text,
            "voice": selected_voice,
            "response_format": "mp3",
        }
        try:
            if self._client is not None:
                response = await self._client.post(
                    self.endpoint, json=payload, headers=headers
                )
            else:
                async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
                    response = await client.post(
                        self.endpoint, json=payload, headers=headers
                    )
            response.raise_for_status()
            audio = response.content
        except httpx.HTTPError as exc:
            raise TtsProviderError from exc

        if not audio:
            raise TtsProviderError
        return TtsResult(
            audio_bytes=audio,
            content_type="audio/mpeg",
            duration_seconds=estimate_mp3_duration_seconds(audio, bitrate_kbps=128),
        )


def create_tts_adapter(settings: Settings) -> TtsAdapter:
    """Ayarlara göre uygun TTS adaptörünü üretir."""
    if settings.tts_provider == "openai":
        return OpenAiTtsAdapter(
            api_key=settings.openai_api_key.get_secret_value(),
            model=settings.openai_tts_model,
            timeout_seconds=settings.tts_timeout_seconds,
        )
    return EdgeTtsAdapter()
