from redis.asyncio import Redis

from app.core.config import Settings


def create_redis(settings: Settings) -> Redis:
    """Redis istemcisi. Bağlantı ilk komutta açılır (import / başlatma anında değil).

    Parola `Redis(...)` parametresi olarak verilir; URL string'ine birleştirilmez.
    Zaman aşımları kısa tutulur: Redis yavaşsa istek sonsuza kadar beklemez.
    """
    return Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        password=settings.redis_password.get_secret_value() or None,
        decode_responses=True,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
        health_check_interval=30,
    )
