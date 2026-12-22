from pydantic import BaseModel

from app.schemas.common import Coordinate


class StopResponse(BaseModel):
    sequence: int
    name: str
    location: Coordinate


class RouteResponse(BaseModel):
    id: int
    name: str
    path: list[Coordinate]
    stops: list[StopResponse]
