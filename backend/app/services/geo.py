from geoalchemy2 import WKBElement, WKTElement
from geoalchemy2.shape import to_shape

from app.schemas.common import Coordinate


def to_coordinate(geom: WKBElement | WKTElement) -> Coordinate:
    """Tek noktalı geometriyi (PostGIS Point) API koordinatına çevirir."""
    point = to_shape(geom)
    return Coordinate(lat=point.y, lng=point.x)


def to_coordinates(geom: WKBElement | WKTElement) -> list[Coordinate]:
    """LineString geometrisini sıralı koordinat listesine çevirir."""
    line = to_shape(geom)
    return [Coordinate(lat=lat, lng=lng) for lng, lat in line.coords]
