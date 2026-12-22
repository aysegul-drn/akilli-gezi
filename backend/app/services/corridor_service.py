"""Rota koridoru POI servisi: sahiplik kontrolü, `ST_DWithin` sorgusu ve Redis önbelleği.

Kurallar (bkz. docs/faz-5.md):
- Sahiplik her istekte veritabanında doğrulanır; rota yoksa veya başkasına aitse 404 döner
  (rota varlığı sızdırılmaz). Önbellek bu kontrolü atlamaz.
- Anahtar: `poi:corridor:<sürüm>:<rota_id>:<mesafe>:<kategoriler|all>:<dil>:<limit>:<offset>`.
- TTL: `poi_cache_ttl_seconds`. Yalnızca başarılı sorgu sonuçları yazılır.
- Invalidation: POI verisi değişince `poi_cache_version` artırılır. Rota yolu oluşturulduktan
  sonra değişmez (güncelleme ucu yok); bu nedenle rota kimliği anahtarda yeterlidir.
- Önbellek arızası (Redis erişilemez / bozuk girdi) isteği engellemez: sorguya düşülür.
"""

import logging
from dataclasses import dataclass

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import Settings
from app.models.poi import PoiCategory
from app.repositories.poi_repository import CorridorRow, PoiRepository
from app.repositories.route_repository import RouteRepository
from app.schemas.poi import CorridorPoiPage, CorridorPoiResponse
from app.services.errors import NotFoundError
from app.services.geo import to_coordinate
from app.services.poi_service import pick_translation

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CorridorQuery:
    route_id: int
    distance_m: int
    categories: tuple[PoiCategory, ...]  # boş: tüm kategoriler
    locale: str
    limit: int
    offset: int


@dataclass(frozen=True)
class CorridorResult:
    page: CorridorPoiPage
    from_cache: bool


def to_corridor_response(row: CorridorRow, locale: str) -> CorridorPoiResponse | None:
    translation = pick_translation(row.poi.translations, locale)
    if translation is None:
        # Çevirisiz POI yayınlanmaz (bkz. poi_service).
        return None
    return CorridorPoiResponse(
        id=row.poi.id,
        category=row.poi.category,
        location=to_coordinate(row.poi.location),
        locale=translation.locale,
        name=translation.name,
        description=translation.description,
        distance_m=round(max(row.distance_m, 0.0), 1),
        position=min(max(row.position, 0.0), 1.0),
    )


class CorridorPoiService:
    def __init__(
        self,
        routes: RouteRepository,
        pois: PoiRepository,
        redis: Redis,
        settings: Settings,
    ) -> None:
        self._routes = routes
        self._pois = pois
        self._redis = redis
        self._ttl = settings.poi_cache_ttl_seconds
        self._version = settings.poi_cache_version

    async def list_for_owner(self, owner_id: int, query: CorridorQuery) -> CorridorResult:
        if not await self._routes.exists_for_owner(query.route_id, owner_id):
            raise NotFoundError

        key = self.cache_key(query)
        cached = await self._read_cache(key)
        if cached is not None:
            return CorridorResult(page=cached, from_cache=True)

        # Bir fazla satır istenir: sonrasında kayıt olup olmadığı (has_more) anlaşılır.
        rows = await self._pois.list_corridor_pois(
            route_id=query.route_id,
            distance_m=query.distance_m,
            categories=query.categories,
            limit=query.limit + 1,
            offset=query.offset,
        )
        has_more = len(rows) > query.limit
        items = [
            item
            for row in rows[: query.limit]
            if (item := to_corridor_response(row, query.locale)) is not None
        ]
        page = CorridorPoiPage(
            items=items,
            limit=query.limit,
            offset=query.offset,
            has_more=has_more,
        )
        await self._write_cache(key, page)
        return CorridorResult(page=page, from_cache=False)

    def cache_key(self, query: CorridorQuery) -> str:
        categories = ",".join(sorted({category.value for category in query.categories})) or "all"
        return (
            f"poi:corridor:{self._version}:{query.route_id}:{query.distance_m}:"
            f"{categories}:{query.locale}:{query.limit}:{query.offset}"
        )

    async def _read_cache(self, key: str) -> CorridorPoiPage | None:
        try:
            raw = await self._redis.get(key)
        except RedisError:
            logger.warning("Koridor POI önbelleği okunamadı; veritabanına düşülüyor")
            return None
        if raw is None:
            return None
        try:
            return CorridorPoiPage.model_validate_json(raw)
        except ValueError:
            # Bozuk girdi kayıp sayılır; yeniden hesaplanır (hata fırlatılmaz).
            logger.warning("Bozuk koridor önbellek girdisi atlandı")
            return None

    async def _write_cache(self, key: str, page: CorridorPoiPage) -> None:
        try:
            await self._redis.set(key, page.model_dump_json(), ex=self._ttl)
        except RedisError:
            logger.warning("Koridor POI önbelleğe yazılamadı")
