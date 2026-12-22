from pydantic import BaseModel, ConfigDict

from app.core.i18n import Locale
from app.models.poi import PoiCategory
from app.schemas.common import Coordinate, PageParams


class PoiListQuery(PageParams):
    """İstek şeması: POI listeleme filtreleri."""

    model_config = ConfigDict(extra="forbid")

    category: PoiCategory | None = None
    locale: Locale = "tr"


class PoiResponse(BaseModel):
    """Yanıt şeması: seçili dilde metin (bulunamazsa varsayılan dile düşer)."""

    id: int
    category: PoiCategory
    location: Coordinate
    locale: str
    name: str
    description: str | None
