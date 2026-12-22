"""OSRM istemcisi: URL biçimi, yanıt ayrıştırma ve hata eşlemesi (ağ çağrısı taklit edilir)."""

import asyncio
from collections.abc import Callable

import httpx
import pytest

from app.schemas.common import Coordinate
from app.services.errors import RouteNotFoundError, RoutingUnavailableError
from app.services.osrm import OsrmClient, OsrmRoute

BASE_URL = "http://osrm.test:5000"
START = Coordinate(lat=41.0054, lng=28.9768)
END = Coordinate(lat=41.0256, lng=28.9744)

OK_PAYLOAD = {
    "code": "Ok",
    "routes": [
        {
            "distance": 1234.5,
            "duration": 900.25,
            "geometry": {
                "type": "LineString",
                "coordinates": [[28.9768, 41.0054], [28.9800, 41.0100], [28.9744, 41.0256]],
            },
        }
    ],
}


def _client(handler: Callable[[httpx.Request], httpx.Response]) -> OsrmClient:
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return OsrmClient(http, BASE_URL)


def _run(client: OsrmClient) -> OsrmRoute:
    return asyncio.run(client.route([START, END]))


def test_request_uses_foot_profile_and_lng_lat_order() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=OK_PAYLOAD)

    _run(_client(handler))

    assert seen[0].url.path == "/route/v1/foot/28.976800,41.005400;28.974400,41.025600"
    assert seen[0].url.params["geometries"] == "geojson"
    assert seen[0].url.params["overview"] == "full"


def test_successful_response_is_parsed_into_path_distance_and_duration() -> None:
    route = _run(_client(lambda _: httpx.Response(200, json=OK_PAYLOAD)))

    assert route.path == ((28.9768, 41.0054), (28.98, 41.01), (28.9744, 41.0256))
    assert route.distance_m == pytest.approx(1234.5)
    assert route.duration_s == pytest.approx(900.25)


@pytest.mark.parametrize("code", ["NoRoute", "NoSegment"])
def test_no_route_codes_map_to_route_not_found(code: str) -> None:
    handler = lambda _: httpx.Response(400, json={"code": code})  # noqa: E731

    with pytest.raises(RouteNotFoundError):
        _run(_client(handler))


def test_server_error_maps_to_routing_unavailable() -> None:
    handler = lambda _: httpx.Response(500, text="iç hata ayrıntısı")  # noqa: E731

    with pytest.raises(RoutingUnavailableError):
        _run(_client(handler))


def test_timeout_maps_to_routing_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("zaman aşımı", request=request)

    with pytest.raises(RoutingUnavailableError):
        _run(_client(handler))


def test_connection_error_maps_to_routing_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("bağlantı yok", request=request)

    with pytest.raises(RoutingUnavailableError):
        _run(_client(handler))


def test_non_json_body_maps_to_routing_unavailable() -> None:
    handler = lambda _: httpx.Response(200, text="<html>proxy</html>")  # noqa: E731

    with pytest.raises(RoutingUnavailableError):
        _run(_client(handler))


@pytest.mark.parametrize(
    "payload",
    [
        {"code": "Ok", "routes": []},
        {"code": "Ok", "routes": [{"distance": 1, "duration": 1}]},
        {
            "code": "Ok",
            "routes": [{"geometry": {"coordinates": [[1, 2]]}, "distance": 1, "duration": 1}],
        },
        {"code": "InvalidQuery"},
    ],
)
def test_unexpected_payload_maps_to_routing_unavailable(payload: dict[str, object]) -> None:
    with pytest.raises(RoutingUnavailableError):
        _run(_client(lambda _: httpx.Response(200, json=payload)))
