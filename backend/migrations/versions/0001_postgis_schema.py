"""PostGIS uzantısı, temel şema ve GIST mekansal indeksleri.

Revision ID: 0001
Revises:
Create Date: 2026-12-21

Bu migrasyon sıfır veritabanında çalışır ve `downgrade` ile tamamen geri alınabilir.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

POI_CATEGORIES = (
    "cafe",
    "restaurant",
    "historic_site",
    "hotel",
    "camp_site",
    "water_source",
    "rest_area",
)
AUDIO_GUIDE_STATUSES = ("pending", "ready", "failed")


def upgrade() -> None:
    # Mekansal tipler ve fonksiyonlar için önce uzantı etkinleştirilir.
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )

    op.create_table(
        "pois",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "category",
            sa.Enum(
                *POI_CATEGORIES,
                name="poicategory",
                native_enum=False,
                length=32,
                validate_strings=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "location",
            Geography(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pois")),
    )
    op.create_index(op.f("ix_pois_category"), "pois", ["category"], unique=False)
    op.create_index("ix_pois_location", "pois", ["location"], unique=False, postgresql_using="gist")

    op.create_table(
        "poi_translations",
        sa.Column("poi_id", sa.Integer(), nullable=False),
        sa.Column("locale", sa.String(length=8), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["poi_id"],
            ["pois.id"],
            name=op.f("fk_poi_translations_poi_id_pois"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("poi_id", "locale", name=op.f("pk_poi_translations")),
    )

    op.create_table(
        "routes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column(
            "path",
            Geography(geometry_type="LINESTRING", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name=op.f("fk_routes_owner_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_routes")),
    )
    op.create_index(op.f("ix_routes_owner_id"), "routes", ["owner_id"], unique=False)
    op.create_index("ix_routes_path", "routes", ["path"], unique=False, postgresql_using="gist")

    op.create_table(
        "stops",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("route_id", sa.Integer(), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column(
            "location",
            Geography(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["route_id"],
            ["routes.id"],
            name=op.f("fk_stops_route_id_routes"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stops")),
        sa.UniqueConstraint("route_id", "sequence", name="uq_stops_route_id_sequence"),
    )
    op.create_index(
        "ix_stops_location", "stops", ["location"], unique=False, postgresql_using="gist"
    )

    op.create_table(
        "audio_guides",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("poi_id", sa.Integer(), nullable=False),
        sa.Column("locale", sa.String(length=8), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                *AUDIO_GUIDE_STATUSES,
                name="audioguidestatus",
                native_enum=False,
                length=16,
                validate_strings=True,
            ),
            nullable=False,
        ),
        sa.Column("storage_key", sa.String(length=512), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["poi_id"],
            ["pois.id"],
            name=op.f("fk_audio_guides_poi_id_pois"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audio_guides")),
        sa.UniqueConstraint("poi_id", "locale", name="uq_audio_guides_poi_id_locale"),
    )
    op.create_index(op.f("ix_audio_guides_poi_id"), "audio_guides", ["poi_id"], unique=False)


def downgrade() -> None:
    # Tablolar bağımlılık sırasının tersine düşürülür; ardından uzantı kaldırılır.
    op.drop_index(op.f("ix_audio_guides_poi_id"), table_name="audio_guides")
    op.drop_table("audio_guides")

    op.drop_index("ix_stops_location", table_name="stops", postgresql_using="gist")
    op.drop_table("stops")

    op.drop_index("ix_routes_path", table_name="routes", postgresql_using="gist")
    op.drop_index(op.f("ix_routes_owner_id"), table_name="routes")
    op.drop_table("routes")

    op.drop_table("poi_translations")

    op.drop_index("ix_pois_location", table_name="pois", postgresql_using="gist")
    op.drop_index(op.f("ix_pois_category"), table_name="pois")
    op.drop_table("pois")

    op.drop_table("users")

    op.execute("DROP EXTENSION IF EXISTS postgis")
