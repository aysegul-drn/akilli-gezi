from pydantic import BaseModel, Field


class Coordinate(BaseModel):
    """WGS84 koordinat. API'de enlem/boylam sırası kullanılır (GeoJSON'un tersi)."""

    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class PageParams(BaseModel):
    """Liste uç noktaları için zorunlu sayfalama (performans kuralı)."""

    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=100_000)
