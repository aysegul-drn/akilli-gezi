"""Rota önbelleği: ikinci istek cache'ten gelir; hatalar yazılmaz, Redis arızası engellemez."""

import asyncio
import json
from typing import Any

import httpx
import pytest
from fakeredis import FakeAsyncRedis
from redis.exceptions import RedisError

from app.core.config import Settings
from app.schemas.common import Coordinate
from app.services.errors import RouteNotFoundError, RoutingUnavailableError
from app.services.osrm import OsrmClient
from app.services.route_planner import RoutePlanner

BASE_URL = "http://osrm.test:5000"
POINTS = [Coordinate(lat=41.0054, lng=28.9768), Coordinate(lat=41.0256, lng=28.9744)]
OK_PAYLOAD = {
    "code": "Ok",
    "routes": [
        {
            "distance": 500.0,
            "duration": 360.0,
            "geometry": {"coordinates": [[28.9768, 41.0054], [28.9744, 41.0256]]},
        }
    ],
}


class CountingOsrm:
    """OSRM taklidi: kaç kez çağrıldığını sayar."""

    def __init__(self, status: int = 200, payload: dict[str, Any] | None = None) -> None:
        self.calls = 0
        self._status = status
        self._payload = payload if payload is not None else OK_PAYLOAD

    def client(self) -> OsrmClient:
        def handler(request: httpx.Request) -> httpx.Response:
            self.calls += 1
            return httpx.Response(self._status, json=self._payload)

        http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        return OsrmClient(http, BASE_URL)


class BrokenReadRedis(FakeAsyncRedis):
    async def get(self, *args: Any, **kwargs: Any) -> Any:
        raise RedisError("bağlantı yok")


def _planner(osrm: CountingOsrm, redis: FakeAsyncRedis) -> RoutePlanner:
    return RoutePlanner(
        osrm=osrm.client(),
        redis=redis,
        settings=Settings(app_env="test", route_cache_ttl_seconds=3600),
    )


def test_second_identical_request_is_served_from_cache() -> None:
    osrm = CountingOsrm()
    planner = _planner(osrm, FakeAsyncRedis(decode_responses=True))

    async def scenario() -> tuple[Any, Any]:
        return await planner.plan(POINTS), await planner.plan(POINTS)

    first, second = asyncio.run(scenario())

    assert osrm.calls == 1
    assert first.from_cache is False
    assert second.from_cache is True
    assert second.path == first.path
    assert second.distance_m == pytest.approx(500.0)
    assert second.duration_s == pytest.approx(360.0)


def test_cache_entry_is_written_with_ttl() -> None:
    redis = FakeAsyncRedis(decode_responses=True)
    planner = _planner(CountingOsrm(), redis)

    async def scenario() -> int:
        await planner.plan(POINTS)
        return int(await redis.ttl(planner.cache_key(POINTS)))

    assert 0 < asyncio.run(scenario()) <= 3600


def test_coordinates_below_precision_share_one_cache_key() -> None:
    planner = _planner(CountingOsrm(), FakeAsyncRedis(decode_responses=True))
    jittered = [Coordinate(lat=POINTS[0].lat + 1e-9, lng=POINTS[0].lng), POINTS[1]]

    assert planner.cache_key(POINTS) == planner.cache_key(jittered)


def test_point_order_changes_the_cache_key() -> None:
    planner = _planner(CountingOsrm(), FakeAsyncRedis(decode_responses=True))

    assert planner.cache_key(POINTS) != planner.cache_key(list(reversed(POINTS)))


def test_cache_key_contains_version_for_invalidation() -> None:
    planner = RoutePlanner(
        osrm=CountingOsrm().client(),
        redis=FakeAsyncRedis(decode_responses=True),
        settings=Settings(app_env="test", route_cache_version="v9"),
    )

    assert planner.cache_key(POINTS).startswith("route:plan:v9:foot:")


def test_failed_osrm_call_is_not_cached() -> None:
    osrm = CountingOsrm(status=500, payload={"code": "Error"})
    redis = FakeAsyncRedis(decode_responses=True)
    planner = _planner(osrm, redis)

    async def scenario() -> int:
        with pytest.raises(RoutingUnavailableError):
            await planner.plan(POINTS)
        return int(await redis.exists(planner.cache_key(POINTS)))

    assert asyncio.run(scenario()) == 0


def test_no_route_is_not_cached_and_propagates() -> None:
    osrm = CountingOsrm(status=400, payload={"code": "NoRoute"})
    redis = FakeAsyncRedis(decode_responses=True)
    planner = _planner(osrm, redis)

    async def scenario() -> int:
        with pytest.raises(RouteNotFoundError):
            await planner.plan(POINTS)
        return int(await redis.exists(planner.cache_key(POINTS)))

    assert asyncio.run(scenario()) == 0


def test_redis_read_failure_falls_back_to_osrm() -> None:
    osrm = CountingOsrm()
    planner = _planner(osrm, BrokenReadRedis(decode_responses=True))

    planned = asyncio.run(planner.plan(POINTS))

    assert osrm.calls == 1
    assert planned.from_cache is False


def test_corrupted_cache_entry_is_recomputed_and_overwritten() -> None:
    osrm = CountingOsrm()
    redis = FakeAsyncRedis(decode_responses=True)
    planner = _planner(osrm, redis)

    async def scenario() -> tuple[Any, str | None]:
        key = planner.cache_key(POINTS)
        await redis.set(key, "bozuk-veri")
        planned = await planner.plan(POINTS)
        return planned, await redis.get(key)

    planned, stored_raw = asyncio.run(scenario())

    assert osrm.calls == 1
    assert planned.from_cache is False
    assert json.loads(stored_raw or "{}")["distance_m"] == pytest.approx(500.0)
