from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.api.cookies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.api.deps import (
    get_audio_guide_service,
    get_audio_task_dispatcher,
    get_current_user,
    get_rate_limiter,
)
from app.main import create_app
from app.models.audio_guide import AudioGuideStatus
from app.services.audio_guide_service import AudioGuideView


def _make_client() -> tuple[TestClient, AsyncMock, list[int]]:
    app = create_app()
    fake_service = AsyncMock()
    fake_limiter = AsyncMock()
    dispatched: list[int] = []

    app.dependency_overrides[get_audio_guide_service] = lambda: fake_service
    app.dependency_overrides[get_audio_task_dispatcher] = lambda: dispatched.append
    app.dependency_overrides[get_rate_limiter] = lambda: fake_limiter
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=42)
    return TestClient(app), fake_service, dispatched


def test_list_voices_returns_provider_catalog() -> None:
    client, _, _ = _make_client()
    response = client.get("/api/v1/audio-guides/voices")
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] in ("edge", "openai")
    assert "tr" in body["voices"]
    assert "en" in body["voices"]


def test_post_generate_requires_csrf() -> None:
    client, _, _ = _make_client()
    response = client.post("/api/v1/pois/1/audio-guides", json={"locale": "tr"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_post_generate_returns_202_with_valid_csrf() -> None:
    client, fake_service, _ = _make_client()
    fake_service.request_generation.return_value = AudioGuideView(
        id=1,
        poi_id=1,
        locale="tr",
        status=AudioGuideStatus.PENDING,
        voice="tr-TR-EmelNeural",
        provider="edge",
        duration_seconds=None,
        attempts=0,
        audio_url=None,
        reused=False,
    )

    client.cookies.set(CSRF_COOKIE_NAME, "csrf-token-123")
    response = client.post(
        "/api/v1/pois/1/audio-guides",
        json={"locale": "tr"},
        headers={CSRF_HEADER_NAME: "csrf-token-123"},
    )
    assert response.status_code == 202
    assert response.json()["status"] == "pending"
    assert response.json()["poi_id"] == 1


def test_get_poi_audio_guide_returns_status_and_presigned_url() -> None:
    client, fake_service, _ = _make_client()
    fake_service.get_guide.return_value = AudioGuideView(
        id=1,
        poi_id=1,
        locale="tr",
        status=AudioGuideStatus.DONE,
        voice="tr-TR-EmelNeural",
        provider="edge",
        duration_seconds=24,
        attempts=1,
        audio_url="https://minio.local/audio-guides/audio/1/tr/abc.mp3?signed=1",
    )

    response = client.get("/api/v1/pois/1/audio-guides/tr")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["duration_seconds"] == 24
    assert body["audio_url"].startswith("https://")
