from datetime import datetime
from enum import StrEnum

from geoalchemy2 import Geography, WKBElement, WKTElement
from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PoiCategory(StrEnum):
    CAFE = "cafe"
    RESTAURANT = "restaurant"
    HISTORIC_SITE = "historic_site"
    HOTEL = "hotel"
    CAMP_SITE = "camp_site"
    WATER_SOURCE = "water_source"
    REST_AREA = "rest_area"


def _enum_values(enum_cls: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_cls]


class Poi(Base):
    """İlgi noktası (kafe, tarihi alan, otel vb.). Metinler `PoiTranslation` tablosundadır."""

    __tablename__ = "pois"
    __table_args__ = (Index("ix_pois_location", "location", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[PoiCategory] = mapped_column(
        Enum(
            PoiCategory,
            native_enum=False,
            length=32,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        index=True,
    )
    # geography kullanımı: ST_DWithin metrik (metre) olarak çalışır.
    location: Mapped[WKBElement | WKTElement] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    translations: Mapped[list["PoiTranslation"]] = relationship(
        back_populates="poi",
        cascade="all, delete-orphan",
        order_by="PoiTranslation.locale",
        lazy="raise",
    )


class PoiTranslation(Base):
    __tablename__ = "poi_translations"

    poi_id: Mapped[int] = mapped_column(ForeignKey("pois.id", ondelete="CASCADE"), primary_key=True)
    locale: Mapped[str] = mapped_column(String(8), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)

    poi: Mapped[Poi] = relationship(back_populates="translations", lazy="raise")
