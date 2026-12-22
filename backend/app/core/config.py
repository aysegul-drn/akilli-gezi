from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# HS256 için önerilen minimum anahtar uzunluğu (karakter).
MIN_JWT_SECRET_LENGTH = 32
# .env.example'daki yer tutucu değerler üretimde kabul edilmez.
PLACEHOLDER_PREFIX = "change-me"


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

    # --- Redis (rate limiting ve token iptal listesi) ---
    redis_host: str = "127.0.0.1"
    redis_port: int = Field(default=6379, ge=1, le=65535)
    redis_db: int = Field(default=0, ge=0, le=15)
    redis_password: SecretStr = SecretStr("")

    # --- Kimlik doğrulama (Faz 3) ---
    jwt_secret: SecretStr = SecretStr("")
    access_token_expire_minutes: int = Field(default=60, ge=5, le=1440)
    # Çerezler yalnızca HTTPS üzerinden gönderilir. Yerel HTTP geliştirmede false yapılabilir.
    cookie_secure: bool = True
    # Tarayıcıdan API'ye çağrıya izin verilen frontend kaynakları (JSON listesi).
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    login_max_failures: int = Field(default=5, ge=1, le=50)
    login_window_seconds: int = Field(default=900, ge=60)
    login_ip_limit: int = Field(default=30, ge=1)
    register_ip_limit: int = Field(default=5, ge=1)
    register_window_seconds: int = Field(default=3600, ge=60)

    # --- Rota motoru (Faz 4) ---
    # OSRM (yürüyüş profili) taban adresi. Compose içinde servis adıyla bağlanılır.
    osrm_base_url: str = "http://127.0.0.1:5000"
    osrm_timeout_seconds: float = Field(default=5.0, gt=0, le=30)
    # Rota sonuçları Redis'te önbelleğe alınır. Anahtar sürümü, OSRM verisi değişince artırılır.
    route_cache_ttl_seconds: int = Field(default=86400, ge=60)
    route_cache_version: str = Field(default="v1", min_length=1, max_length=16)
    route_plan_ip_limit: int = Field(default=30, ge=1)
    route_plan_window_seconds: int = Field(default=60, ge=10)
    route_save_user_limit: int = Field(default=20, ge=1)
    route_save_window_seconds: int = Field(default=3600, ge=60)

    # --- Koridor POI servisi (Faz 5) ---
    # Koridor sonuçları Redis'te önbelleğe alınır.
    # POI verisi değişince `poi_cache_version` artırılır.
    poi_cache_ttl_seconds: int = Field(default=900, ge=60)
    poi_cache_version: str = Field(default="v1", min_length=1, max_length=16)
    corridor_user_limit: int = Field(default=120, ge=1)
    corridor_window_seconds: int = Field(default=60, ge=10)

    # --- Sesli rehber / TTS, Celery ve MinIO/S3 (Faz 6) ---
    tts_provider: Literal["edge", "openai"] = "edge"
    openai_api_key: SecretStr = SecretStr("")
    openai_tts_model: str = "tts-1"
    tts_max_text_length: int = Field(default=4000, ge=100, le=10000)
    tts_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    s3_endpoint_url: str = "http://127.0.0.1:9000"
    s3_access_key: SecretStr = SecretStr("")
    s3_secret_key: SecretStr = SecretStr("")
    s3_bucket: str = "audio-guides"
    s3_region: str = "us-east-1"
    s3_presigned_expire_seconds: int = Field(default=3600, ge=60, le=86400)
    celery_task_max_retries: int = Field(default=3, ge=0, le=10)
    celery_task_retry_backoff_seconds: int = Field(default=5, ge=1, le=300)
    audio_generate_user_limit: int = Field(default=20, ge=1)
    audio_generate_window_seconds: int = Field(default=3600, ge=60)

    @model_validator(mode="after")
    def _require_strong_secrets_in_production(self) -> "Settings":
        if self.app_env != "production":
            return self
        secret = self.jwt_secret.get_secret_value()
        if len(secret) < MIN_JWT_SECRET_LENGTH or secret.startswith(PLACEHOLDER_PREFIX):
            raise ValueError(
                f"Üretimde JWT_SECRET en az {MIN_JWT_SECRET_LENGTH} karakter olmalı "
                "ve yer tutucu değer içermemeli"
            )
        if not self.cookie_secure:
            raise ValueError("Üretimde COOKIE_SECURE=true olmalı")
        return self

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

    @property
    def redis_url(self) -> str:
        """Celery broker/backend için Redis bağlantı adresi."""
        password = self.redis_password.get_secret_value()
        auth = f":{password}@" if password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
