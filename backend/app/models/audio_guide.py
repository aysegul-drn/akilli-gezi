from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AudioGuideStatus(StrEnum):
    PENDING = "pending"
    READY = "ready"
    FAILED = "failed"


def _enum_values(enum_cls: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_cls]


class AudioGuide(Base):
    """POI için dil bazlı sesli anlatım kaydı. Ses dosyası üretimi Faz 6'da (Celery) yapılır."""

    __tablename__ = "audio_guides"
    __table_args__ = (UniqueConstraint("poi_id", "locale", name="uq_audio_guides_poi_id_locale"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    poi_id: Mapped[int] = mapped_column(ForeignKey("pois.id", ondelete="CASCADE"), index=True)
    locale: Mapped[str] = mapped_column(String(8))
    status: Mapped[AudioGuideStatus] = mapped_column(
        Enum(
            AudioGuideStatus,
            native_enum=False,
            length=16,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        default=AudioGuideStatus.PENDING,
    )
    # MinIO / S3 nesne anahtarı; dosya hazır olana kadar boş.
    storage_key: Mapped[str | None] = mapped_column(String(512))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
