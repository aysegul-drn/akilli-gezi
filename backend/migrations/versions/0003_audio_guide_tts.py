"""AudioGuide TTS alanları (voice, provider, content_hash, attempts, error_message, updated_at).

Revision ID: 0003_audio_guide_tts
Revises: 0002_auth_users
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_audio_guide_tts"
down_revision: str | None = "0002_auth_users"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("audio_guides", sa.Column("voice", sa.String(length=64), nullable=True))
    op.add_column("audio_guides", sa.Column("provider", sa.String(length=32), nullable=True))
    op.add_column("audio_guides", sa.Column("content_hash", sa.String(length=64), nullable=True))
    op.add_column(
        "audio_guides",
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("audio_guides", sa.Column("error_message", sa.String(length=255), nullable=True))
    op.add_column(
        "audio_guides",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_audio_guides_content_hash", "audio_guides", ["content_hash"])
    # Eski "ready" kayıtları varsa yeni "done" durumuna taşı.
    op.execute("UPDATE audio_guides SET status = 'done' WHERE status = 'ready'")


def downgrade() -> None:
    op.execute("UPDATE audio_guides SET status = 'ready' WHERE status = 'done'")
    op.drop_index("ix_audio_guides_content_hash", table_name="audio_guides")
    op.drop_column("audio_guides", "updated_at")
    op.drop_column("audio_guides", "error_message")
    op.drop_column("audio_guides", "attempts")
    op.drop_column("audio_guides", "content_hash")
    op.drop_column("audio_guides", "provider")
    op.drop_column("audio_guides", "voice")
