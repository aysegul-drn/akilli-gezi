from app.repositories.auth_store import AuthStore


class RateLimiter:
    """Redis tabanlı sabit pencere sayacı. Limit aşılırsa `hit` False döner."""

    def __init__(self, store: AuthStore) -> None:
        self._store = store

    async def hit(self, key: str, limit: int, window_seconds: int) -> bool:
        """Bir deneme kaydeder. Pencere içindeki deneme sayısı `limit`'i aşmadıysa True."""
        return await self._store.increment(key, window_seconds) <= limit

    async def count(self, key: str) -> int:
        return await self._store.get_int(key)

    async def record(self, key: str, window_seconds: int) -> None:
        await self._store.increment(key, window_seconds)

    async def reset(self, key: str) -> None:
        await self._store.delete(key)
