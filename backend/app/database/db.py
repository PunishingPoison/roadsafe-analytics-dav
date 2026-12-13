"""Thread-safe DuckDB read connection manager and validated filter SQL builder."""

from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from typing import Any, Generator, Optional

import duckdb

from app.config import Settings, settings
from app.schemas.models import FilterParams


@contextmanager
def get_connection(cfg: Settings = settings) -> Generator[duckdb.DuckDBPyConnection, None, None]:
    """Open a read-only DuckDB connection to the processed analytical database."""
    if not cfg.duckdb_path.exists():
        raise FileNotFoundError("Processed DuckDB database does not exist yet. Run /api/data/process first.")
    con = duckdb.connect(str(cfg.duckdb_path), read_only=True)
    try:
        yield con
    finally:
        con.close()


def build_collision_where(filters: FilterParams, alias: str = "c") -> tuple[str, list[Any]]:
    """Build parameterized WHERE clause targeting the collisions table (or aliased c)."""
    clauses: list[str] = ["1=1"]
    params: list[Any] = []
    prefix = f"{alias}." if alias else ""

    if filters.year is not None:
        clauses.append(f"{prefix}year = ?")
        params.append(filters.year)
    if filters.date_from:
        clauses.append(f"{prefix}collision_date >= TRY_CAST(? AS DATE)")
        params.append(filters.date_from)
    if filters.date_to:
        clauses.append(f"{prefix}collision_date <= TRY_CAST(? AS DATE)")
        params.append(filters.date_to)
    if filters.severity is not None:
        clauses.append(f"{prefix}collision_severity = ?")
        params.append(filters.severity)
    if filters.region:
        clauses.append(f"{prefix}region = ?")
        params.append(filters.region)
    if filters.police_force:
        clauses.append(f"{prefix}police_force_name = ?")
        params.append(filters.police_force)
    if filters.weather:
        clauses.append(f"{prefix}weather_label = ?")
        params.append(filters.weather)
    if filters.road_surface:
        clauses.append(f"{prefix}road_surface_label = ?")
        params.append(filters.road_surface)
    if filters.urban_rural:
        clauses.append(f"{prefix}urban_rural_label = ?")
        params.append(filters.urban_rural)
    if filters.vehicle_type:
        clauses.append(
            f"EXISTS (SELECT 1 FROM vehicles vf WHERE vf.collision_index = {prefix}collision_index AND vf.vehicle_type_label = ?)"
        )
        params.append(filters.vehicle_type)

    return " AND ".join(clauses), params


def get_filter_options(cfg: Settings = settings) -> dict[str, list[Any]]:
    """Fetch distinct filter dropdown values from DuckDB."""
    if not cfg.duckdb_path.exists():
        return {}
    with get_connection(cfg) as con:
        years = [r[0] for r in con.execute("SELECT DISTINCT year FROM collisions WHERE year IS NOT NULL ORDER BY 1").fetchall()]
        regions = [r[0] for r in con.execute("SELECT DISTINCT region FROM collisions WHERE region != 'Unknown Force' ORDER BY 1").fetchall()]
        forces = [r[0] for r in con.execute("SELECT DISTINCT police_force_name FROM collisions WHERE police_force_name != 'Unknown Force' ORDER BY 1").fetchall()]
        weathers = [r[0] for r in con.execute("SELECT DISTINCT weather_label FROM collisions ORDER BY 1").fetchall()]
        surfaces = [r[0] for r in con.execute("SELECT DISTINCT road_surface_label FROM collisions ORDER BY 1").fetchall()]
        urban_rural = [r[0] for r in con.execute("SELECT DISTINCT urban_rural_label FROM collisions ORDER BY 1").fetchall()]
        veh_types = [r[0] for r in con.execute("SELECT vehicle_type_label FROM vehicles GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT 18").fetchall()]
    return {
        "years": years,
        "regions": regions,
        "police_forces": forces,
        "weathers": weathers,
        "road_surfaces": surfaces,
        "urban_rural": urban_rural,
        "vehicle_types": veh_types,
    }
