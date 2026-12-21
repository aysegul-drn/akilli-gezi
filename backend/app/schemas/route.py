from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.core.sanitize import sanitize_plain_text
from app.schemas.common import Coordinate

# Rota başına üst sınır: OSRM çağrısının süresini ve maliyetini sınırlar (DoS önleme).
MAX_ROUTE_POINTS = 10
MIN_ROUTE_POINTS = 2
ROUTE_NAME_MAX_LENGTH = 200
STOP_NAME_MAX_LENGTH = 200

RouteName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=ROUTE_NAME_MAX_LENGTH),
]
StopName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=STOP_NAME_MAX_LENGTH),
]


def _ensure_no_repeated_neighbours(points: list[Coordinate]) -> None:
    """Ardışık aynı nokta rota hesabında anlamsızdır; reddedilir."""
    for previous, current in zip(points, points[1:], strict=False):
        if previous.lat == current.lat and previous.lng == current.lng:
            raise PydanticCustomError("duplicate_points", "Ardışık noktalar aynı olamaz")


class StopResponse(BaseModel):
    sequence: int
    name: str
    location: Coordinate


class RouteResponse(BaseModel):
    id: int
    name: str
    path: list[Coordinate]
    stops: list[StopResponse]


class PlanRouteRequest(BaseModel):
    """Rota önizlemesi: kaydetmeden yalnızca OSRM'den yol ister."""

    model_config = ConfigDict(extra="forbid")

    points: list[Coordinate] = Field(min_length=MIN_ROUTE_POINTS, max_length=MAX_ROUTE_POINTS)

    @model_validator(mode="after")
    def _check_points(self) -> "PlanRouteRequest":
        _ensure_no_repeated_neighbours(self.points)
        return self


class PlanRouteResponse(BaseModel):
    path: list[Coordinate]
    distance_m: float
    duration_s: float


class StopInput(Coordinate):
    """Kaydedilecek durak: koordinat + kullanıcının verdiği ad (metin temizlenir)."""

    name: StopName

    @field_validator("name")
    @classmethod
    def sanitize_name(cls, value: str) -> str:
        cleaned = sanitize_plain_text(value)
        if not cleaned:
            raise PydanticCustomError("name_invalid", "Durak adı geçersiz")
        return cleaned


class CreateRouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RouteName
    stops: list[StopInput] = Field(min_length=MIN_ROUTE_POINTS, max_length=MAX_ROUTE_POINTS)

    @field_validator("name")
    @classmethod
    def sanitize_name(cls, value: str) -> str:
        cleaned = sanitize_plain_text(value)
        if not cleaned:
            raise PydanticCustomError("name_invalid", "Rota adı geçersiz")
        return cleaned

    @model_validator(mode="after")
    def _check_stops(self) -> "CreateRouteRequest":
        _ensure_no_repeated_neighbours(self.stops)
        return self
