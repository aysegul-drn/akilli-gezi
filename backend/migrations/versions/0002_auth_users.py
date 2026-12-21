"""Kimlik doğrulama: users tablosuna şifre hash'i ve telefon numarası.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-21

`password_hash` mevcut satırlar için geçici olarak boş gelir; boş hash hiçbir şifreyle
eşleşmez (`verify_password` False döner), dolayısıyla bu kullanıcılar giriş yapamaz.
`downgrade` iki kolonu da kaldırır.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("password_hash", sa.String(length=255), nullable=False, server_default=""),
    )
    # Varsayılan yalnızca mevcut satırları doldurmak içindir; yeni satırları uygulama yazar.
    op.alter_column("users", "password_hash", server_default=None)
    op.add_column("users", sa.Column("phone_number", sa.String(length=16), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "phone_number")
    op.drop_column("users", "password_hash")
