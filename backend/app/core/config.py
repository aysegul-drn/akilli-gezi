from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Uygulama ayarları. Değerler ortam değişkenlerinden / .env dosyasından okunur.

    Secret'lar koda yazılmaz; yalnızca `.env` içinde tutulur (bkz. `.env.example`).
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "Akıllı Gezi API"

    # --- PostgreSQL (PostGIS) ---
    postgres_host: str = "127.0.0.1"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = "akilli_gezi"
    postgres_user: str = "akilli_gezi"
    postgres_password: SecretStr = SecretStr("")

    # --- Bağlantı havuzu (performans) ---
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_pool_recycle_seconds: int = Field(default=1800, ge=60)
    db_echo: bool = False

    @property
    def database_url(self) -> URL:
        """Parametreli URL nesnesi; şifre string'e birleştirilmez (sızıntı riski yok)."""
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value() or None,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
