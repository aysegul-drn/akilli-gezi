from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # E-posta her zaman küçük harfe çevrilerek saklanır (servis katmanında).
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str] = mapped_column(String(100))
    # Argon2id hash'i (`$argon2id$...`). Düz metin şifre asla saklanmaz ve yanıtlarda dönmez.
    password_hash: Mapped[str] = mapped_column(String(255))
    # E.164 biçimi (en fazla 15 rakam + "+"). İsteğe bağlıdır.
    phone_number: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
