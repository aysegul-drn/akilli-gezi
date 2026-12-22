"""Rota planlama: OSRM çağrısı + Redis önbelleği.

Önbellek kuralları (bkz. docs/faz-4.md):
- Anahtar: `route:plan:<sürüm>:foot:<sha256(normalize(noktalar))>`. Koordinatlar 6 ondalığa
  (~0,1 m) yuvarlanır; böylece kayan nokta gürültüsü farklı anahtar üretmez.
- TTL: `route_cache_ttl_seconds`. Yalnızca başarılı OSRM yanıtları yazılır.
- Invalidation: OSRM verisi (harita) değişince `route_cache_version` artırılır; eski anahtarlar
  TTL ile kendiliğinden düşer.
- Önbellek arızası (Redis erişilemez) rota hesabını engellemez: ön bellek atlanır, OSRM'e düşülür.
"""

import hashlib
import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import Settings
from app.schemas.common import Coordinate
from app.services.osrm import OsrmClient

logger = logging.getLogger(__name__)

COORDINATE_DECIMALS = 6


@dataclass(frozen=True)
class PlannedRoute:
    path: tuple[tuple[float, float], ...]  # (boylam, enlem)
    distance_m: float
    duration_s: float
    from_cache: bool = False


class RoutePlanner:
    def __init__(self, osrm: OsrmClient, redis: Redis, settings: Settings) -> None:
        self._osrm = osrm
        self._redis = redis
        self._ttl = settings.route_cache_ttl_seconds
        self._version = settings.route_cache_version

    async def plan(self, points: Sequence[Coordinate]) -> PlannedRoute:
        key = self.cache_key(points)
        cached = await self._read_cache(key)
        if cached is not None:
            return cached

        osrm_route = await self._osrm.route(points)
        planned = PlannedRoute(
            path=osrm_route.path,
            distance_m=osrm_route.distance_m,
            duration_s=osrm_route.duration_s,
        )
        await self._write_cache(key, planned)
        return planned

    def cache_key(self, points: Sequence[Coordinate]) -> str:
        normalized = [
            [round(point.lat, COORDINATE_DECIMALS), round(point.lng, COORDINATE_DECIMALS)]
            for point in points
        ]
        encoded = json.dumps(normalized, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(encoded).hexdigest()
        return f"route:plan:{self._version}:foot:{digest}"

    async def _read_cache(self, key: str) -> PlannedRoute | None:
        try:
            raw = await self._redis.get(key)
        except RedisError:
            logger.warning("Rota önbelleği okunamadı; OSRM'e düşülüyor")
            return None
        if raw is None:
            return None
        return _decode(raw)

    async def _write_cache(self, key: str, planned: PlannedRoute) -> None:
        payload = json.dumps(
            {
                "path": [[lng, lat] for lng, lat in planned.path],
                "distance_m": planned.distance_m,
                "duration_s": planned.duration_s,
            },
            separators=(",", ":"),
        )
        try:
            await self._redis.set(key, payload, ex=self._ttl)
        except RedisError:
            logger.warning("Rota önbelleğe yazılamadı")


def _decode(raw: str) -> PlannedRoute | None:
    """Bozuk önbellek girdisi kayıp sayılır (yeniden hesaplanır); hata fırlatılmaz."""
    try:
        data = json.loads(raw)
        path = tuple((float(lng), float(lat)) for lng, lat in data["path"])
        return PlannedRoute(
            path=path,
            distance_m=float(data["distance_m"]),
            duration_s=float(data["duration_s"]),
            from_cache=True,
        )
    except (ValueError, KeyError, TypeError):
        logger.warning("Bozuk rota önbellek girdisi atlandı")
        return None
