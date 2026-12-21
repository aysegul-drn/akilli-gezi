from collections.abc import Sequence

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


def point_geometry(coordinate: Coordinate) -> WKTElement:
    """API koordinatını SRID 4326 PostGIS Point'e çevirir (WKT: boylam enlem)."""
    return WKTElement(f"POINT({coordinate.lng} {coordinate.lat})", srid=4326)


def line_geometry(path: Sequence[tuple[float, float]]) -> WKTElement:
    """(boylam, enlem) çiftlerinden SRID 4326 PostGIS LineString üretir."""
    coords = ", ".join(f"{lng} {lat}" for lng, lat in path)
    return WKTElement(f"LINESTRING({coords})", srid=4326)
