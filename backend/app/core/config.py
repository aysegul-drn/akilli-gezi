from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Uygulama ayarları. Değerler ortam değişkenlerinden / .env dosyasından okunur.

    Secret'lar koda yazılmaz; yalnızca `.env` içinde tutulur (bkz. `.env.example`).
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "Akıllı Gezi API"


@lru_cache
def get_settings() -> Settings:
    return Settings()
