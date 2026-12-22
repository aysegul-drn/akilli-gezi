from pydantic import BaseModel, ConfigDict, Field

from app.core.i18n import Locale
from app.models.poi import PoiCategory
from app.schemas.common import Coordinate, PageParams

# Koridor mesafesi (tampon, metre): üst sınır sorgu maliyetini ve yanıt büyüklüğünü sınırlar.
MIN_CORRIDOR_DISTANCE_M = 10
MAX_CORRIDOR_DISTANCE_M = 2000
DEFAULT_CORRIDOR_DISTANCE_M = 300
# Koridor sayfası: istemciye tek seferde en fazla bu kadar POI döner.
MAX_CORRIDOR_LIMIT = 200
DEFAULT_CORRIDOR_LIMIT = 100
MAX_CORRIDOR_OFFSET = 100_000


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


class CorridorPoiResponse(BaseModel):
    """Rota koridorundaki POI. `position`: rota üzerindeki konum (0 başlangıç, 1 bitiş)."""

    id: int
    category: PoiCategory
    location: Coordinate
    locale: str
    name: str
    description: str | None
    distance_m: float = Field(ge=0)
    position: float = Field(ge=0, le=1)


class CorridorPoiPage(BaseModel):
    """Koridor POI sayfası. Sıralama rota boyunca (`position`) yapılır."""

    items: list[CorridorPoiResponse]
    limit: int
    offset: int
    has_more: bool
