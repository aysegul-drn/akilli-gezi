from geoalchemy2 import Geography

import app.models  # noqa: F401  (tüm tabloların metadata'ya kaydedilmesi için)
from app.db.base import Base


def _gist_indexed_columns(table_name: str) -> set[str]:
    table = Base.metadata.tables[table_name]
    columns: set[str] = set()
    for index in table.indexes:
        if index.dialect_options["postgresql"].get("using") == "gist":
            columns.update(column.name for column in index.columns)
    return columns


def test_every_spatial_column_has_gist_index() -> None:
    """Performans kuralı: mekansal kolonlarda GIST indeksi zorunlu."""
    spatial_columns = [
        (table.name, column.name)
        for table in Base.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, Geography)
    ]

    assert spatial_columns, "Test anlamlı olmak için en az bir mekansal kolon bekler"
    for table_name, column_name in spatial_columns:
        assert column_name in _gist_indexed_columns(
            table_name
        ), f"{table_name}.{column_name} için GIST indeks yok"


def test_geography_columns_use_wgs84() -> None:
    for table in Base.metadata.tables.values():
        for column in table.columns:
            if isinstance(column.type, Geography):
                assert column.type.srid == 4326, f"{table.name}.{column.name} SRID 4326 değil"


def test_expected_tables_exist() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "routes",
        "stops",
        "pois",
        "poi_translations",
        "audio_guides",
    }


def test_stop_sequence_is_unique_per_route() -> None:
    stops = Base.metadata.tables["stops"]
    unique_columns = {
        tuple(column.name for column in constraint.columns)
        for constraint in stops.constraints
        if constraint.__class__.__name__ == "UniqueConstraint"
    }

    assert ("route_id", "sequence") in unique_columns
