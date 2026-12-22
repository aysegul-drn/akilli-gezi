from collections.abc import Sequence

from app.core.i18n import DEFAULT_LOCALE
from app.models.poi import Poi, PoiTranslation
from app.repositories.poi_repository import PoiRepository
from app.schemas.poi import PoiListQuery, PoiResponse
from app.services.geo import to_coordinate


def pick_translation(translations: Sequence[PoiTranslation], locale: str) -> PoiTranslation | None:
    """İstenen dili seçer; yoksa varsayılan dile, o da yoksa ilk çeviriye düşer."""
    by_locale = {t.locale: t for t in translations}
    for candidate in (locale, DEFAULT_LOCALE):
        if candidate in by_locale:
            return by_locale[candidate]
    return next(iter(by_locale.values()), None)


def to_poi_response(poi: Poi, locale: str) -> PoiResponse | None:
    translation = pick_translation(poi.translations, locale)
    if translation is None:
        # Çevirisiz POI yayınlanmaz; veri bütünlüğü sorunu olarak atlanır.
        return None
    return PoiResponse(
        id=poi.id,
        category=poi.category,
        location=to_coordinate(poi.location),
        locale=translation.locale,
        name=translation.name,
        description=translation.description,
    )


class PoiService:
    def __init__(self, repository: PoiRepository) -> None:
        self._repository = repository

    async def list_pois(self, query: PoiListQuery) -> list[PoiResponse]:
        pois = await self._repository.list_pois(
            category=query.category, limit=query.limit, offset=query.offset
        )
        responses = (to_poi_response(poi, query.locale) for poi in pois)
        return [response for response in responses if response is not None]
