import base64
import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.passwords import (
    dummy_password_hash,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.core.sanitize import sanitize_plain_text
from app.core.tokens import (
    TokenConfigurationError,
    TokenError,
    create_access_token,
    decode_access_token,
)
from tests.unit.conftest import TEST_JWT_SECRET

# --- Argon2id ---------------------------------------------------------------------------


def test_hash_is_argon2id_and_verifies() -> None:
    digest = hash_password("Guvenli-1234")

    assert digest.startswith("$argon2id$")
    assert verify_password(digest, "Guvenli-1234")


def test_hash_uses_unique_salt() -> None:
    assert hash_password("Guvenli-1234") != hash_password("Guvenli-1234")


def test_wrong_password_does_not_verify() -> None:
    assert not verify_password(hash_password("Guvenli-1234"), "Baska-12345")


@pytest.mark.parametrize("broken_hash", ["", "duz-metin", "$argon2id$bozuk"])
def test_malformed_hash_returns_false_instead_of_raising(broken_hash: str) -> None:
    assert verify_password(broken_hash, "Guvenli-1234") is False


def test_malformed_hash_needs_rehash() -> None:
    assert password_needs_rehash("duz-metin") is True


def test_dummy_hash_never_matches_real_passwords() -> None:
    assert not verify_password(dummy_password_hash(), "Guvenli-1234")


# --- JWT --------------------------------------------------------------------------------


@pytest.fixture
def settings() -> Settings:
    return Settings(app_env="test", jwt_secret=SecretStr(TEST_JWT_SECRET))


def test_token_roundtrip_carries_user_id(settings: Settings) -> None:
    token = create_access_token(42, settings)

    decoded = decode_access_token(token.value, settings)

    assert decoded.user_id == 42
    assert decoded.jti == token.jti


def test_token_expires(settings: Settings) -> None:
    long_ago = datetime.now(UTC) - timedelta(days=2)
    token = create_access_token(1, settings, now=long_ago)

    with pytest.raises(TokenError):
        decode_access_token(token.value, settings)


def test_token_signed_with_other_secret_is_rejected(settings: Settings) -> None:
    token = create_access_token(1, settings)
    other = settings.model_copy(update={"jwt_secret": SecretStr("baska-anahtar-" + "y" * 32)})

    with pytest.raises(TokenError):
        decode_access_token(token.value, other)


def test_token_of_other_type_is_rejected(settings: Settings) -> None:
    now = datetime.now(UTC)
    payload = {
        "sub": "1",
        "jti": "abc",
        "typ": "refresh",
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    forged = jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")

    with pytest.raises(TokenError):
        decode_access_token(forged, settings)


def test_unsigned_alg_none_token_is_rejected(settings: Settings) -> None:
    def b64(data: dict[str, object]) -> str:
        raw = json.dumps(data).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    now = int(datetime.now(UTC).timestamp())
    unsigned = (
        f"{b64({'alg': 'none', 'typ': 'JWT'})}."
        f"{b64({'sub': '1', 'jti': 'x', 'typ': 'access', 'iat': now, 'exp': now + 300})}."
    )

    with pytest.raises(TokenError):
        decode_access_token(unsigned, settings)


def test_token_without_required_claims_is_rejected(settings: Settings) -> None:
    forged = jwt.encode({"sub": "1"}, TEST_JWT_SECRET, algorithm="HS256")

    with pytest.raises(TokenError):
        decode_access_token(forged, settings)


def test_short_secret_refuses_to_issue_tokens() -> None:
    weak = Settings(app_env="test", jwt_secret=SecretStr("kisa"))

    with pytest.raises(TokenConfigurationError):
        create_access_token(1, weak)


# --- XSS temizleme ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("<script>alert(1)</script>Ayşe", "alert(1)Ayşe"),
        ("<img src=x onerror=alert(1)>Mehmet", "Mehmet"),
        ("  Ali   Veli  ", "Ali Veli"),
        ("Zeynep\x00\x07Kaya", "Zeynep Kaya"),
        ("<b></b>", ""),
    ],
)
def test_sanitize_plain_text_removes_markup_and_controls(raw: str, expected: str) -> None:
    assert sanitize_plain_text(raw) == expected
