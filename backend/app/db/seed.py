"""Örnek (seed) veri: Tarihi Yarımada rotası ve POI'ler.

Çalıştırma (migrasyonlar uygulandıktan sonra, backend dizininde):
    python -m app.db.seed

İdempotenttir: POI'ler yalnızca tablo boşken, demo rota ise yalnızca adı yoksa eklenir.
Koordinatlar yaklaşık değerlerdir ve yalnızca geliştirme/demo içindir.
"""

import asyncio
import logging
from dataclasses import dataclass

from geoalchemy2 import WKTElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import create_engine, create_session_factory
from app.models.poi import Poi, PoiCategory, PoiTranslation
from app.models.route import Route, Stop
from app.repositories.poi_repository import PoiRepository
from app.repositories.route_repository import RouteRepository

logger = logging.getLogger(__name__)

DEMO_ROUTE_NAME = "Tarihi Yarımada Yürüyüşü"


@dataclass(frozen=True)
class SeedPoi:
    category: PoiCategory
    lng: float
    lat: float
    tr_name: str
    tr_description: str
    en_name: str
    en_description: str


@dataclass(frozen=True)
class SeedStop:
    name: str
    lng: float
    lat: float


SEED_POIS: tuple[SeedPoi, ...] = (
    SeedPoi(
        PoiCategory.HISTORIC_SITE,
        28.9768,
        41.0054,
        "Sultanahmet Camii",
        "Mavi Cami olarak bilinen, 17. yüzyılda inşa edilmiş imparatorluk camisi.",
        "Sultanahmet Mosque",
        "Known as the Blue Mosque, an imperial mosque built in the 17th century.",
    ),
    SeedPoi(
        PoiCategory.HISTORIC_SITE,
        28.9800,
        41.0086,
        "Ayasofya",
        "Bizans döneminde kilise, sonra cami olarak kullanılmış tarihi yapı.",
        "Hagia Sophia",
        "A historic building that served first as a Byzantine church, then as a mosque.",
    ),
    SeedPoi(
        PoiCategory.HISTORIC_SITE,
        28.9778,
        41.0084,
        "Yerebatan Sarnıcı",
        "Bizans döneminden kalma, sütunlarıyla ünlü yeraltı su sarnıcı.",
        "Basilica Cistern",
        "A Byzantine underground water cistern known for its columns.",
    ),
    SeedPoi(
        PoiCategory.HISTORIC_SITE,
        28.9834,
        41.0115,
        "Topkapı Sarayı",
        "Osmanlı padişahlarının yüzyıllar boyunca yaşadığı ve yönettiği saray kompleksi.",
        "Topkapı Palace",
        "The palace complex where Ottoman sultans lived and governed for centuries.",
    ),
    SeedPoi(
        PoiCategory.HISTORIC_SITE,
        28.9703,
        41.0165,
        "Mısır Çarşısı",
        "Baharat ve kuru gıda satan, asırlardır süren kapalı çarşı.",
        "Spice Bazaar",
        "A centuries-old covered market famous for spices and dried foods.",
    ),
    SeedPoi(
        PoiCategory.HISTORIC_SITE,
        28.9744,
        41.0256,
        "Galata Kulesi",
        "Galata semtinin simgesi; şehir manzarası sunan kule.",
        "Galata Tower",
        "A landmark tower offering panoramic views of the city.",
    ),
    SeedPoi(
        PoiCategory.CAFE,
        28.9756,
        41.0068,
        "Örnek Çay Bahçesi (Sultanahmet)",
        "Örnek veri: tarihi yarımadada dinlenme noktası.",
        "Sample Tea Garden (Sultanahmet)",
        "Sample data: a resting spot on the historic peninsula.",
    ),
    SeedPoi(
        PoiCategory.RESTAURANT,
        28.9738,
        41.0251,
        "Örnek Lokanta (Galata)",
        "Örnek veri: yerel mutfak sunan lokanta.",
        "Sample Restaurant (Galata)",
        "Sample data: a restaurant serving local cuisine.",
    ),
    SeedPoi(
        PoiCategory.HOTEL,
        28.9790,
        41.0100,
        "Örnek Butik Otel (Sultanahmet)",
        "Örnek veri: tarihi yarımadada konaklama.",
        "Sample Boutique Hotel (Sultanahmet)",
        "Sample data: accommodation on the historic peninsula.",
    ),
    SeedPoi(
        PoiCategory.WATER_SOURCE,
        28.9722,
        41.0175,
        "Eminönü Çeşmesi",
        "Örnek veri: ücretsiz içme suyu noktası.",
        "Eminönü Fountain",
        "Sample data: a free drinking water point.",
    ),
    SeedPoi(
        PoiCategory.REST_AREA,
        28.9535,
        41.0040,
        "Yenikapı Dinlenme Alanı",
        "Örnek veri: banklı dinlenme alanı.",
        "Yenikapı Rest Area",
        "Sample data: a rest area with benches.",
    ),
)

# Rota koordinatları (lng, lat) sırasıyla; duraklar yolun üzerindedir.
DEMO_PATH: tuple[tuple[float, float], ...] = (
    (28.9768, 41.0054),
    (28.9812, 41.0126),
    (28.9722, 41.0172),
    (28.9747, 41.0236),
    (28.9744, 41.0256),
)

DEMO_STOPS: tuple[SeedStop, ...] = (
    SeedStop("Sultanahmet Durağı", 28.9768, 41.0054),
    SeedStop("Gülhane Durağı", 28.9812, 41.0126),
    SeedStop("Eminönü Durağı", 28.9722, 41.0172),
    SeedStop("Karaköy Durağı", 28.9747, 41.0236),
)


def _point(lng: float, lat: float) -> WKTElement:
    return WKTElement(f"POINT({lng} {lat})", srid=4326)


def _linestring(points: tuple[tuple[float, float], ...]) -> WKTElement:
    coords = ", ".join(f"{lng} {lat}" for lng, lat in points)
    return WKTElement(f"LINESTRING({coords})", srid=4326)


async def seed_demo_data(session: AsyncSession) -> tuple[int, int]:
    """Demo veriyi ekler. Dönen değer: (eklenen POI sayısı, eklenen rota sayısı)."""
    poi_repository = PoiRepository(session)
    route_repository = RouteRepository(session)

    pois_added = 0
    if await poi_repository.count() == 0:
        for item in SEED_POIS:
            poi = Poi(category=item.category, location=_point(item.lng, item.lat))
            poi.translations = [
                PoiTranslation(locale="tr", name=item.tr_name, description=item.tr_description),
                PoiTranslation(locale="en", name=item.en_name, description=item.en_description),
            ]
            session.add(poi)
            pois_added += 1

    routes_added = 0
    if await route_repository.get_by_name(DEMO_ROUTE_NAME) is None:
        route = Route(name=DEMO_ROUTE_NAME, path=_linestring(DEMO_PATH))
        route.stops = [
            Stop(sequence=index, name=stop.name, location=_point(stop.lng, stop.lat))
            for index, stop in enumerate(DEMO_STOPS)
        ]
        session.add(route)
        routes_added = 1

    await session.flush()
    return pois_added, routes_added


async def _run() -> None:
    settings = get_settings()
    engine = create_engine(settings)
    try:
        session_factory = create_session_factory(engine)
        async with session_factory() as session:
            pois_added, routes_added = await seed_demo_data(session)
            await session.commit()
    finally:
        await engine.dispose()
    logger.info("Seed tamamlandı: %d POI, %d rota eklendi.", pois_added, routes_added)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    asyncio.run(_run())
