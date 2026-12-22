"""HTTP katmanı: çerez bayrakları, CSRF, tek biçimli hatalar ve hız sınırı.

Testler `https://` taban adresi kullanır; Secure çerezler yalnızca HTTPS'te gönderilir.
"""

from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.cookies import ACCESS_COOKIE_NAME, CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.api.deps import get_auth_service
from app.main import create_app
from app.services.auth_service import AuthService

PASSWORD = "Guvenli-1234"
SIGNUP = {"email": "ayse@example.com", "password": PASSWORD, "display_name": "Ayşe"}


@pytest.fixture
def client(auth_service: AuthService) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client


def _csrf(client: TestClient) -> str:
    """Tarayıcı akışını taklit eder: önce CSRF çerezi alınır, değeri başlığa kopyalanır."""
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 204
    token = client.cookies.get(CSRF_COOKIE_NAME)
    assert token
    return token


def _post(client: TestClient, path: str, body: dict[str, object]) -> httpx.Response:
    token = client.cookies.get(CSRF_COOKIE_NAME) or _csrf(client)
    return client.post(path, json=body, headers={CSRF_HEADER_NAME: token})


def _set_cookie_headers(response: object) -> list[str]:
    return response.headers.get_list("set-cookie")  # type: ignore[attr-defined]


def _cookie_header(headers: list[str], name: str) -> str:
    matches = [header for header in headers if header.startswith(f"{name}=")]
    assert matches, f"{name} çerezi gönderilmedi"
    return matches[0]


def test_csrf_endpoint_sets_readable_csrf_cookie(client: TestClient) -> None:
    response = client.get("/api/v1/auth/csrf")

    header = _cookie_header(_set_cookie_headers(response), CSRF_COOKIE_NAME)
    assert "HttpOnly" not in header
    assert "Secure" in header
    assert "SameSite=lax" in header


def test_post_without_csrf_header_is_rejected(client: TestClient) -> None:
    _csrf(client)

    response = client.post("/api/v1/auth/register", json=SIGNUP)

    assert response.status_code == 403
    assert response.json() == {"error": {"code": "csrf_failed"}}


def test_post_with_mismatched_csrf_header_is_rejected(client: TestClient) -> None:
    _csrf(client)

    response = client.post(
        "/api/v1/auth/register", json=SIGNUP, headers={CSRF_HEADER_NAME: "yanlis-deger"}
    )

    assert response.status_code == 403


def test_register_sets_httponly_secure_session_cookie(client: TestClient) -> None:
    response = _post(client, "/api/v1/auth/register", SIGNUP)

    assert response.status_code == 201
    headers = _set_cookie_headers(response)
    access = _cookie_header(headers, ACCESS_COOKIE_NAME)
    assert "HttpOnly" in access
    assert "Secure" in access
    assert "SameSite=lax" in access
    assert "Path=/" in access


def test_register_response_hides_password_and_hash(client: TestClient) -> None:
    response = _post(client, "/api/v1/auth/register", SIGNUP)

    body = response.json()
    assert set(body) == {"id", "email", "display_name", "created_at"}
    assert PASSWORD not in response.text
    assert "password" not in response.text.lower()
    assert response.headers["cache-control"] == "no-store"


def test_validation_error_does_not_echo_password(client: TestClient) -> None:
    response = _post(
        client,
        "/api/v1/auth/register",
        {"email": "ayse@example.com", "password": "sadece-harf", "display_name": "Ayşe"},
    )

    assert response.status_code == 422
    body = response.json()
    assert body == {"error": {"code": "validation_error", "fields": {"password": "password_weak"}}}
    assert "sadece-harf" not in response.text


def test_duplicate_registration_gives_generic_error(client: TestClient) -> None:
    _post(client, "/api/v1/auth/register", SIGNUP)

    response = _post(client, "/api/v1/auth/register", SIGNUP)

    assert response.status_code == 400
    assert response.json() == {"error": {"code": "registration_failed"}}


def test_login_with_wrong_password_returns_generic_401(client: TestClient) -> None:
    _post(client, "/api/v1/auth/register", SIGNUP)

    response = _post(
        client,
        "/api/v1/auth/login",
        {"email": SIGNUP["email"], "password": "Yanlis-1234"},
    )

    assert response.status_code == 401
    assert response.json() == {"error": {"code": "invalid_credentials"}}


def test_login_is_rate_limited_after_repeated_failures(client: TestClient) -> None:
    _post(client, "/api/v1/auth/register", SIGNUP)
    wrong = {"email": SIGNUP["email"], "password": "Yanlis-1234"}

    statuses = [_post(client, "/api/v1/auth/login", wrong).status_code for _ in range(3)]
    blocked = _post(client, "/api/v1/auth/login", {"email": SIGNUP["email"], "password": PASSWORD})

    assert statuses == [401, 401, 401]
    assert blocked.status_code == 429
    assert blocked.json() == {"error": {"code": "too_many_attempts"}}


def test_login_then_me_returns_current_user(client: TestClient) -> None:
    _post(client, "/api/v1/auth/register", SIGNUP)
    client.cookies.clear()

    login = _post(client, "/api/v1/auth/login", {"email": SIGNUP["email"], "password": PASSWORD})
    me = client.get("/api/v1/auth/me")

    assert login.status_code == 200
    assert me.status_code == 200
    assert me.json()["email"] == SIGNUP["email"]


def test_me_without_cookie_is_unauthorized(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json() == {"error": {"code": "not_authenticated"}}


def test_logout_clears_cookies_and_revokes_token(client: TestClient) -> None:
    _post(client, "/api/v1/auth/register", SIGNUP)
    stolen_token = client.cookies.get(ACCESS_COOKIE_NAME)
    assert stolen_token

    logout = _post(client, "/api/v1/auth/logout", {})

    assert logout.status_code == 204
    cleared = _cookie_header(_set_cookie_headers(logout), ACCESS_COOKIE_NAME)
    assert "Max-Age=0" in cleared or "expires=" in cleared.lower()

    # Çalınmış eski token de iptal listesi nedeniyle artık geçersizdir.
    client.cookies.set(ACCESS_COOKIE_NAME, stolen_token)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_logout_requires_csrf(client: TestClient) -> None:
    _post(client, "/api/v1/auth/register", SIGNUP)

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 403
