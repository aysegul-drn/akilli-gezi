from datetime import datetime

from geoalchemy2 import Geography, WKBElement, WKTElement
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Route(Base):
    __tablename__ = "routes"
    __table_args__ = (Index("ix_routes_path", "path", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    path: Mapped[WKBElement | WKTElement] = mapped_column(
        Geography(geometry_type="LINESTRING", srid=4326, spatial_index=False), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    stops: Mapped[list["Stop"]] = relationship(
        back_populates="route",
        cascade="all, delete-orphan",
        order_by="Stop.sequence",
        lazy="raise",
    )


class Stop(Base):
    """Rota üzerindeki durak. `sequence` rota içindeki sırayı belirtir."""

    __tablename__ = "stops"
    __table_args__ = (
        UniqueConstraint("route_id", "sequence", name="uq_stops_route_id_sequence"),
        Index("ix_stops_location", "location", postgresql_using="gist"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"))
    sequence: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(200))
    location: Mapped[WKBElement | WKTElement] = mapped_column(
        Geography(geometry_type="POINT", srid=4326, spatial_index=False), nullable=False
    )

    route: Mapped[Route] = relationship(back_populates="stops", lazy="raise")
