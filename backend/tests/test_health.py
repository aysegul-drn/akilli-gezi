from fastapi.testclient import TestClient

from app.main import create_app


def test_health_returns_ok() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["environment"] in {"development", "test", "production"}


def test_docs_disabled_in_production(monkeypatch) -> None:
    from app.core import config

    monkeypatch.setenv("APP_ENV", "production")
    # Üretim ayarları güçlü JWT anahtarı ve güvenli çerez ister (bkz. Settings).
    monkeypatch.setenv("JWT_SECRET", "uretim-testi-anahtari-" + "k" * 32)
    config.get_settings.cache_clear()
    try:
        client = TestClient(create_app())
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404
    finally:
        config.get_settings.cache_clear()
