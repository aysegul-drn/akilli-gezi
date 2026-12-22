"""OSRM rota motoru istemcisi (yürüyüş profili). Asenkron HTTP; zaman aşımı zorunludur.

OSRM koordinatları `boylam,enlem` sırasıyla bekler; bu modül dönüşümü tek yerde yapar.
Hata ayrıntıları (URL, iç mesaj) istemciye taşınmaz; yalnızca kararlı hata kodları döner.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass

import httpx

from app.schemas.common import Coordinate
from app.services.errors import RouteNotFoundError, RoutingUnavailableError

logger = logging.getLogger(__name__)

# OSRM'in "yol yok" yanıtları: nokta yol ağına yakın değil ya da noktalar birbirine ulaşamıyor.
_NO_ROUTE_CODES = frozenset({"NoRoute", "NoSegment"})
FOOT_PROFILE = "foot"


@dataclass(frozen=True)
class OsrmRoute:
    """OSRM yanıtının sade hali. `path` boylam-enlem çiftleridir (GeoJSON sırası)."""

    path: tuple[tuple[float, float], ...]
    distance_m: float
    duration_s: float


class OsrmClient:
    def __init__(self, http: httpx.AsyncClient, base_url: str) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")

    async def route(self, points: Sequence[Coordinate]) -> OsrmRoute:
        """Noktaları verilen sırayla dolaşan yürüyüş rotasını döndürür."""
        coordinates = ";".join(f"{point.lng:.6f},{point.lat:.6f}" for point in points)
        url = f"{self._base_url}/route/v1/{FOOT_PROFILE}/{coordinates}"
        try:
            response = await self._http.get(
                url,
                params={"overview": "full", "geometries": "geojson", "steps": "false"},
            )
        except httpx.HTTPError as exc:
            # Zaman aşımı ve bağlantı hataları aynı genel hataya indirgenir.
            logger.warning("OSRM isteği başarısız: %s", type(exc).__name__)
            raise RoutingUnavailableError from exc

        payload = _json_or_none(response)
        code = payload.get("code") if payload is not None else None
        if code in _NO_ROUTE_CODES:
            raise RouteNotFoundError
        if response.status_code >= 500 or payload is None or code != "Ok":
            logger.warning("OSRM beklenmeyen yanıt verdi: HTTP %s", response.status_code)
            raise RoutingUnavailableError
        return _parse_route(payload)


def _json_or_none(response: httpx.Response) -> dict[str, object] | None:
    try:
        payload = response.json()
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _parse_route(payload: dict[str, object]) -> OsrmRoute:
    try:
        route = payload["routes"][0]  # type: ignore[index]
        coordinates = route["geometry"]["coordinates"]  # type: ignore[index]
        path = tuple((float(lng), float(lat)) for lng, lat in coordinates)
        distance_m = float(route["distance"])  # type: ignore[index]
        duration_s = float(route["duration"])  # type: ignore[index]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("OSRM yanıtı ayrıştırılamadı")
        raise RoutingUnavailableError from exc

    if len(path) < 2:
        raise RoutingUnavailableError
    return OsrmRoute(path=path, distance_m=distance_m, duration_s=duration_s)
