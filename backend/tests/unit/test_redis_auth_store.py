"""Redis deposu, gerçek Redis yerine `fakeredis` ile test edilir (protokol düzeyinde uyumlu)."""

import asyncio
import functools
from collections.abc import Callable, Coroutine
from typing import Any

from fakeredis import FakeAsyncRedis

from app.repositories.auth_store import RedisAuthStore


def aio(test: Callable[..., Coroutine[Any, Any, None]]) -> Callable[..., None]:
    @functools.wraps(test)
    def wrapper(*args: Any, **kwargs: Any) -> None:
        asyncio.run(test(*args, **kwargs))

    return wrapper


@aio
async def test_increment_counts_and_sets_ttl_once() -> None:
    redis = FakeAsyncRedis(decode_responses=True)
    store = RedisAuthStore(redis)

    first = await store.increment("rl:test", ttl_seconds=60)
    second = await store.increment("rl:test", ttl_seconds=600)

    assert (first, second) == (1, 2)
    ttl = await redis.ttl("rl:test")
    assert 0 < ttl <= 60, "TTL yalnızca ilk artışta atanmalı (sabit pencere)"


@aio
async def test_get_int_defaults_to_zero_and_reads_counter() -> None:
    store = RedisAuthStore(FakeAsyncRedis(decode_responses=True))

    assert await store.get_int("rl:none") == 0
    await store.increment("rl:some", ttl_seconds=60)
    assert await store.get_int("rl:some") == 1


@aio
async def test_delete_resets_counter() -> None:
    store = RedisAuthStore(FakeAsyncRedis(decode_responses=True))
    await store.increment("rl:reset", ttl_seconds=60)

    await store.delete("rl:reset")

    assert await store.get_int("rl:reset") == 0


@aio
async def test_flag_is_set_with_expiry_and_queryable() -> None:
    redis = FakeAsyncRedis(decode_responses=True)
    store = RedisAuthStore(redis)

    assert not await store.has_flag("auth:revoked:abc")
    await store.set_flag("auth:revoked:abc", ttl_seconds=120)

    assert await store.has_flag("auth:revoked:abc")
    assert 0 < await redis.ttl("auth:revoked:abc") <= 120
