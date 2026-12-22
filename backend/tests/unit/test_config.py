import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings


def test_database_url_is_built_from_settings() -> None:
    settings = Settings(
        postgres_host="db",
        postgres_port=5433,
        postgres_db="gezi",
        postgres_user="gezi_app",
        postgres_password=SecretStr("s3cret-value"),
    )

    url = settings.database_url

    assert url.drivername == "postgresql+asyncpg"
    assert url.host == "db"
    assert url.port == 5433
    assert url.database == "gezi"
    assert url.username == "gezi_app"
    assert url.password == "s3cret-value"


def test_database_url_hides_password_when_rendered() -> None:
    settings = Settings(postgres_password=SecretStr("s3cret-value"))

    # Loglarda / hata mesajlarında şifre açık görünmemeli.
    assert "s3cret-value" not in settings.database_url.render_as_string()


def test_empty_password_is_not_set_on_url() -> None:
    settings = Settings(postgres_password=SecretStr(""))

    assert settings.database_url.password is None


def test_production_requires_strong_jwt_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret=SecretStr("kisa"))


def test_production_rejects_placeholder_secret() -> None:
    placeholder = "change-me-" + "x" * 40

    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret=SecretStr(placeholder))


def test_production_requires_secure_cookies() -> None:
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret=SecretStr("g" * 48),
            cookie_secure=False,
        )


def test_development_allows_missing_secret_for_local_tooling() -> None:
    settings = Settings(app_env="development", jwt_secret=SecretStr(""))

    assert settings.jwt_secret.get_secret_value() == ""
