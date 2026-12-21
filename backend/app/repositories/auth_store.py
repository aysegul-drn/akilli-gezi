"""Kimlik doğrulama için anahtar-değer deposu (Redis). Rate limit sayaçları ve iptal listesi."""

from typing import Protocol

from redis.asyncio import Redis


class AuthStore(Protocol):
    async def increment(self, key: str, ttl_seconds: int) -> int:
        """Sayacı artırır. Anahtar ilk oluşturulduğunda TTL atanır (pencere başlangıcı)."""

    async def get_int(self, key: str) -> int: ...

    async def delete(self, key: str) -> None: ...

    async def set_flag(self, key: str, ttl_seconds: int) -> None: ...

    async def has_flag(self, key: str) -> bool: ...


class RedisAuthStore:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def increment(self, key: str, ttl_seconds: int) -> int:
        # INCR ve EXPIRE NX tek işlemde: TTL yalnızca yeni anahtara verilir, sabit pencere oluşur.
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.incr(key)
            pipe.expire(key, ttl_seconds, nx=True)
            count, _ = await pipe.execute()
        return int(count)

    async def get_int(self, key: str) -> int:
        value = await self._redis.get(key)
        return int(value) if value is not None else 0

    async def delete(self, key: str) -> None:
        await self._redis.delete(key)

    async def set_flag(self, key: str, ttl_seconds: int) -> None:
        await self._redis.set(key, "1", ex=ttl_seconds)

    async def has_flag(self, key: str) -> bool:
        return bool(await self._redis.exists(key))
