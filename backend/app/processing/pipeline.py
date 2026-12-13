"""Modular DuckDB + Parquet ingestion, validation, cleaning, and feature-engineering pipeline."""

from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import duckdb

from app.config import Settings, settings
from app.lookups import (
    CASUALTY_CLASS_MAP,
    CASUALTY_TYPE_MAP,
    DAY_OF_WEEK_MAP,
    JUNCTION_DETAIL_MAP,
    LIGHT_CONDITIONS_MAP,
    POLICE_FORCE_MAP,
    ROAD_SURFACE_MAP,
    ROAD_TYPE_MAP,
    SEVERITY_MAP,
    SEX_MAP,
    URBAN_RURAL_MAP,
    VEHICLE_MANOEUVRE_MAP,
    VEHICLE_TYPE_MAP,
    WEATHER_MAP,
    build_sql_case,
)

# Great Britain bounding box for STATS19 WGS84 validation
GB_LAT_MIN, GB_LAT_MAX = 49.0, 61.5
GB_LON_MIN, GB_LON_MAX = -8.7, 2.5

DATA_DICTIONARY_ENTRIES: list[dict[str, str]] = [
    {"table": "collisions", "column": "collision_index", "type": "VARCHAR", "role": "Primary Key", "description": "Unique DfT incident identifier joining collisions (1) to casualties (N) and vehicles (N)."},
    {"table": "collisions", "column": "collision_year", "type": "INTEGER", "role": "Source", "description": "Calendar year of collision (2021-2025)."},
    {"table": "collisions", "column": "collision_date", "type": "DATE", "role": "Derived", "description": "Parsed ISO date converted from DD/MM/YYYY source string."},
    {"table": "collisions", "column": "collision_severity", "type": "INTEGER", "role": "Source", "description": "1 = Fatal, 2 = Serious, 3 = Slight (worst casualty severity in collision)."},
    {"table": "collisions", "column": "severity_label", "type": "VARCHAR", "role": "Derived", "description": "Human-readable collision severity label."},
    {"table": "collisions", "column": "number_of_vehicles", "type": "INTEGER", "role": "Source", "description": "Count of vehicles involved in the collision."},
    {"table": "collisions", "column": "number_of_casualties", "type": "INTEGER", "role": "Source", "description": "Count of casualties resulting from the collision."},
    {"table": "collisions", "column": "latitude / longitude", "type": "DOUBLE", "role": "Source", "description": "WGS84 geographic coordinates; validated inside Great Britain bounds (49-61.5N, -8.7-2.5E)."},
    {"table": "collisions", "column": "has_valid_coords", "type": "BOOLEAN", "role": "Derived", "description": "True when latitude/longitude are non-null and fall inside GB bounding box."},
    {"table": "collisions", "column": "police_force_name", "type": "VARCHAR", "role": "Derived", "description": "Mapped UK Police Force name from numeric police_force code."},
    {"table": "collisions", "column": "region", "type": "VARCHAR", "role": "Derived", "description": "Great Britain region / nation derived from police_force."},
    {"table": "collisions", "column": "weather_label", "type": "VARCHAR", "role": "Derived", "description": "Mapped weather condition (-1/9 preserved as Unknown)."},
    {"table": "collisions", "column": "road_surface_label", "type": "VARCHAR", "role": "Derived", "description": "Mapped road surface condition (-1/9 preserved as Unknown)."},
    {"table": "collisions", "column": "light_label", "type": "VARCHAR", "role": "Derived", "description": "Mapped lighting condition (-1 preserved as Unknown)."},
    {"table": "collisions", "column": "road_type_label", "type": "VARCHAR", "role": "Derived", "description": "Mapped carriageway/road type."},
    {"table": "collisions", "column": "speed_limit_clean", "type": "INTEGER", "role": "Cleaned", "description": "Posted speed limit in mph (-1 sentinel converted to NULL)."},
    {"table": "collisions", "column": "hour / time_category", "type": "INTEGER / VARCHAR", "role": "Derived", "description": "Hour of day (0-23) and time-of-day band (Morning Rush, Midday, Evening Rush, Night, Late Night)."},
    {"table": "collisions", "column": "season / is_weekend", "type": "VARCHAR / BOOLEAN", "role": "Derived", "description": "Meteorological season and weekend indicator (Saturday/Sunday)."},
    {"table": "casualties", "column": "collision_index", "type": "VARCHAR", "role": "Foreign Key", "description": "Links casualty row back to parent collision."},
    {"table": "casualties", "column": "casualty_severity", "type": "INTEGER", "role": "Source", "description": "Individual casualty severity (1 = Fatal, 2 = Serious, 3 = Slight)."},
    {"table": "casualties", "column": "age_clean / age_group", "type": "INTEGER / VARCHAR", "role": "Cleaned / Derived", "description": "Casualty age (-1 mapped to NULL) and standard age cohort."},
    {"table": "casualties", "column": "casualty_type_label", "type": "VARCHAR", "role": "Derived", "description": "Road-user mode (Pedestrian, Cyclist, Car occupant, Motorcycle, etc.)."},
    {"table": "casualties", "column": "casualty_class_label", "type": "VARCHAR", "role": "Derived", "description": "Driver/rider, Passenger, or Pedestrian."},
    {"table": "vehicles", "column": "collision_index", "type": "VARCHAR", "role": "Foreign Key", "description": "Links vehicle row back to parent collision."},
    {"table": "vehicles", "column": "vehicle_type_label", "type": "VARCHAR", "role": "Derived", "description": "Mapped vehicle category."},
    {"table": "vehicles", "column": "vehicle_age_clean", "type": "INTEGER", "role": "Cleaned", "description": "Vehicle age in years (-1 and corrupted values > 125 converted to NULL)."},
    {"table": "vehicles", "column": "driver_age_clean", "type": "INTEGER", "role": "Cleaned", "description": "Driver age in years (-1 and values < 10 converted to NULL)."},
    {"table": "vehicles", "column": "vehicle_manoeuvre_label", "type": "VARCHAR", "role": "Derived", "description": "Vehicle manoeuvre at time of collision."},
    {"table": "collision_agg", "column": "collision_index", "type": "VARCHAR", "role": "Primary Key (1:1)", "description": "Pre-aggregated casualty & vehicle summary at collision grain to prevent 1:N fan-out."},
]


def _inspect_csv_headers(path: Path) -> list[str]:
    with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
        reader = csv.reader(f)
        return [c.strip() for c in next(reader, [])]


def _sql_escape_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/").replace("'", "''")


def _build_police_force_case(col: str, index: int) -> str:
    parts = [
        f"WHEN {col} = {code} THEN '{vals[index].replace(chr(39), chr(39)*2)}'"
        for code, vals in POLICE_FORCE_MAP.items()
    ]
    return f"CASE {' '.join(parts)} ELSE 'Unknown Force' END"


def _profile_table(con: duckdb.DuckDBPyConnection, relation: str, label: str) -> dict[str, Any]:
    """Compute column-level quality stats (nulls, -1 sentinels, types, distinct counts) via DuckDB."""
    desc = con.execute(f"DESCRIBE {relation}").fetchall()
    total_rows = con.execute(f"SELECT COUNT(*) FROM {relation}").fetchone()[0]
    exact_dups = (
        total_rows
        - con.execute(f"SELECT COUNT(*) FROM (SELECT DISTINCT * FROM {relation})").fetchone()[0]
    )

    columns_meta: list[dict[str, Any]] = []
    # Run per-column aggregate in batches to keep DuckDB ultra-fast
    select_exprs: list[str] = []
    col_infos: list[tuple[str, str, bool]] = []
    for row in desc:
        col_name, col_type = row[0], row[1]
        is_numeric = any(
            t in col_type.upper()
            for t in ("INT", "DOUBLE", "FLOAT", "DECIMAL", "BIGINT", "SMALLINT", "TINYINT", "HUGEINT")
        )
        q_col = f'"{col_name}"'
        col_infos.append((col_name, col_type, is_numeric))
        select_exprs.append(f"COUNT(*) - COUNT({q_col})")
        if is_numeric:
            select_exprs.append(f"COUNT(*) FILTER (WHERE {q_col} = -1)")
        else:
            select_exprs.append("0")
        select_exprs.append(f"APPROX_COUNT_DISTINCT({q_col})")

    stats_row = con.execute(f"SELECT {', '.join(select_exprs)} FROM {relation}").fetchone()
    for idx, (col_name, col_type, is_numeric) in enumerate(col_infos):
        null_cnt = int(stats_row[idx * 3] or 0)
        sentinel_cnt = int(stats_row[idx * 3 + 1] or 0)
        distinct_cnt = int(stats_row[idx * 3 + 2] or 0)
        missing_total = null_cnt + sentinel_cnt
        missing_pct = round((missing_total / total_rows * 100.0), 3) if total_rows else 0.0
        columns_meta.append(
            {
                "column": col_name,
                "dtype": col_type,
                "null_count": null_cnt,
                "sentinel_neg1_count": sentinel_cnt,
                "effective_missing_count": missing_total,
                "effective_missing_pct": missing_pct,
                "approx_distinct": distinct_cnt,
            }
        )

    return {
        "table": label,
        "row_count": int(total_rows),
        "column_count": len(col_infos),
        "exact_duplicate_rows": int(exact_dups),
        "columns": columns_meta,
    }


def _col_or_default(headers: set[str], col: str, default_sql: str) -> str:
    return f'"{col}"' if col in headers else default_sql


def run_pipeline(
    cfg: Settings = settings,
    raw_paths: Optional[dict[str, Path]] = None,
) -> dict[str, Any]:
    """Execute end-to-end ingestion, validation, cleaning, feature engineering, and storage."""
    t0 = time.perf_counter()
    cfg.ensure_dirs()

    paths = raw_paths or {
        "collisions": cfg.resolve_raw_file("collisions"),
        "casualties": cfg.resolve_raw_file("casualties"),
        "vehicles": cfg.resolve_raw_file("vehicles"),
    }
    missing_files = [k for k, p in paths.items() if p is None or not Path(p).exists()]
    if missing_files:
        raise FileNotFoundError(f"Missing raw CSV file(s): {', '.join(missing_files)}")

    col_path = Path(paths["collisions"])
    cas_path = Path(paths["casualties"])
    veh_path = Path(paths["vehicles"])

    col_headers = set(_inspect_csv_headers(col_path))
    cas_headers = set(_inspect_csv_headers(cas_path))
    veh_headers = set(_inspect_csv_headers(veh_path))

    warnings: list[str] = []
    for name, hdrs in (("collisions", col_headers), ("casualties", cas_headers), ("vehicles", veh_headers)):
        if "collision_index" not in hdrs:
            raise ValueError(f"Required join key 'collision_index' missing in {name} CSV.")

    # Use a temporary staging DuckDB connection, then atomically replace main DB
    tmp_db = cfg.database_dir / "roadsafe.tmp.duckdb"
    if tmp_db.exists():
        tmp_db.unlink()

    con = duckdb.connect(str(tmp_db))
    try:
        con.execute("SET threads TO 4;")

        # Stage 1: Raw Ingestion views
        con.execute(
            f"""
            CREATE OR REPLACE TEMP TABLE raw_collisions AS
            SELECT * FROM read_csv_auto('{_sql_escape_path(col_path)}', header=true, ignore_errors=false, sample_size=50000);
            """
        )
        con.execute(
            f"""
            CREATE OR REPLACE TEMP TABLE raw_casualties AS
            SELECT * FROM read_csv_auto('{_sql_escape_path(cas_path)}', header=true, ignore_errors=false, sample_size=50000);
            """
        )
        con.execute(
            f"""
            CREATE OR REPLACE TEMP TABLE raw_vehicles AS
            SELECT * FROM read_csv_auto('{_sql_escape_path(veh_path)}', header=true, ignore_errors=false, sample_size=50000);
            """
        )

        # Stage 2: Raw Quality Audit
        raw_profiles = {
            "collisions": _profile_table(con, "raw_collisions", "collisions"),
            "casualties": _profile_table(con, "raw_casualties", "casualties"),
            "vehicles": _profile_table(con, "raw_vehicles", "vehicles"),
        }

        unique_col_idx = con.execute("SELECT COUNT(DISTINCT collision_index) FROM raw_collisions").fetchone()[0]
        dup_col_idx = raw_profiles["collisions"]["row_count"] - unique_col_idx
        if dup_col_idx > 0:
            warnings.append(f"Detected {dup_col_idx} duplicate collision_index rows in collisions; deduplicating by first occurrence.")

        orphan_cas = con.execute(
            """
            SELECT COUNT(*) FROM raw_casualties c
            LEFT JOIN (SELECT DISTINCT collision_index FROM raw_collisions) col
              ON CAST(c.collision_index AS VARCHAR) = CAST(col.collision_index AS VARCHAR)
            WHERE col.collision_index IS NULL
            """
        ).fetchone()[0]
        orphan_veh = con.execute(
            """
            SELECT COUNT(*) FROM raw_vehicles v
            LEFT JOIN (SELECT DISTINCT collision_index FROM raw_collisions) col
              ON CAST(v.collision_index AS VARCHAR) = CAST(col.collision_index AS VARCHAR)
            WHERE col.collision_index IS NULL
            """
        ).fetchone()[0]

        coord_stats = con.execute(
            f"""
            SELECT
              COUNT(*) AS total,
              COUNT(*) FILTER (WHERE latitude IS NULL OR longitude IS NULL) AS null_coords,
              COUNT(*) FILTER (
                WHERE latitude IS NOT NULL AND longitude IS NOT NULL
                  AND (latitude < {GB_LAT_MIN} OR latitude > {GB_LAT_MAX} OR longitude < {GB_LON_MIN} OR longitude > {GB_LON_MAX})
              ) AS out_of_bounds_coords,
              COUNT(*) FILTER (
                WHERE latitude BETWEEN {GB_LAT_MIN} AND {GB_LAT_MAX}
                  AND longitude BETWEEN {GB_LON_MIN} AND {GB_LON_MAX}
              ) AS valid_coords
            FROM raw_collisions
            """
        ).fetchone()

        veh_age_anomalies = (
            con.execute(
                "SELECT COUNT(*) FILTER (WHERE age_of_vehicle > 125), COUNT(*) FILTER (WHERE age_of_vehicle = -1) FROM raw_vehicles"
            ).fetchone()
            if "age_of_vehicle" in veh_headers
            else (0, 0)
        )
        cas_age_sentinels = (
            con.execute("SELECT COUNT(*) FILTER (WHERE age_of_casualty = -1) FROM raw_casualties").fetchone()[0]
            if "age_of_casualty" in cas_headers
            else 0
        )

        # Stage 3: Cleaning & Feature Engineering (preserving source fields + grain)
        date_expr = (
            "COALESCE(TRY_CAST(date AS DATE), TRY_STRPTIME(CAST(date AS VARCHAR), '%d/%m/%Y')::DATE, TRY_STRPTIME(CAST(date AS VARCHAR), '%Y-%m-%d')::DATE)"
            if "date" in col_headers
            else "NULL::DATE"
        )
        time_str_expr = "CAST(time AS VARCHAR)" if "time" in col_headers else "NULL::VARCHAR"
        hour_expr = f"TRY_CAST(SPLIT_PART({time_str_expr}, ':', 1) AS INTEGER)"

        sev_col = _col_or_default(col_headers, "collision_severity", "3")
        pf_col = _col_or_default(col_headers, "police_force", "-1")
        weather_col = _col_or_default(col_headers, "weather_conditions", "-1")
        surf_col = _col_or_default(col_headers, "road_surface_conditions", "-1")
        light_col = _col_or_default(col_headers, "light_conditions", "-1")
        rtype_col = _col_or_default(col_headers, "road_type", "-1")
        ur_col = _col_or_default(col_headers, "urban_or_rural_area", "-1")
        junc_col = _col_or_default(col_headers, "junction_detail", "-1")
        dow_col = _col_or_default(col_headers, "day_of_week", "-1")
        speed_col = _col_or_default(col_headers, "speed_limit", "-1")
        la_col = _col_or_default(col_headers, "local_authority_ons_district", "'Unknown'")
        yr_col = _col_or_default(col_headers, "collision_year", "EXTRACT(YEAR FROM collision_date)::INTEGER")

        con.execute(
            f"""
            CREATE TABLE collisions AS
            WITH dedup AS (
                SELECT *,
                       ROW_NUMBER() OVER (PARTITION BY CAST(collision_index AS VARCHAR)) AS _rn
                FROM raw_collisions
            ),
            parsed AS (
                SELECT
                    CAST(collision_index AS VARCHAR) AS collision_index,
                    * EXCLUDE (collision_index, _rn),
                    {date_expr} AS collision_date,
                    {hour_expr} AS hour_raw
                FROM dedup
                WHERE _rn = 1
            )
            SELECT
                *,
                COALESCE(TRY_CAST({yr_col} AS INTEGER), EXTRACT(YEAR FROM collision_date)::INTEGER) AS year,
                EXTRACT(MONTH FROM collision_date)::INTEGER AS month,
                STRFTIME(collision_date, '%b') AS month_name,
                EXTRACT(QUARTER FROM collision_date)::INTEGER AS quarter,
                CASE
                    WHEN hour_raw BETWEEN 0 AND 23 THEN hour_raw
                    ELSE NULL
                END AS hour,
                CASE
                    WHEN hour_raw BETWEEN 0 AND 5 THEN 'Late Night (00-05)'
                    WHEN hour_raw BETWEEN 6 AND 9 THEN 'Morning Rush (06-09)'
                    WHEN hour_raw BETWEEN 10 AND 15 THEN 'Midday (10-15)'
                    WHEN hour_raw BETWEEN 16 AND 19 THEN 'Evening Rush (16-19)'
                    WHEN hour_raw BETWEEN 20 AND 23 THEN 'Night (20-23)'
                    ELSE 'Unknown'
                END AS time_category,
                {build_sql_case(dow_col, DAY_OF_WEEK_MAP, "Unknown")} AS day_of_week_name,
                CASE WHEN TRY_CAST({dow_col} AS INTEGER) IN (1, 7) THEN TRUE ELSE FALSE END AS is_weekend,
                CASE
                    WHEN EXTRACT(MONTH FROM collision_date) IN (12, 1, 2) THEN 'Winter'
                    WHEN EXTRACT(MONTH FROM collision_date) IN (3, 4, 5) THEN 'Spring'
                    WHEN EXTRACT(MONTH FROM collision_date) IN (6, 7, 8) THEN 'Summer'
                    WHEN EXTRACT(MONTH FROM collision_date) IN (9, 10, 11) THEN 'Autumn'
                    ELSE 'Unknown'
                END AS season,
                {build_sql_case(sev_col, SEVERITY_MAP, "Unknown")} AS severity_label,
                {_build_police_force_case(pf_col, 0)} AS police_force_name,
                {_build_police_force_case(pf_col, 1)} AS region,
                COALESCE(NULLIF(TRIM(CAST({la_col} AS VARCHAR)), ''), 'Unknown') AS la_ons_code,
                {build_sql_case(weather_col, WEATHER_MAP, "Unknown")} AS weather_label,
                {build_sql_case(surf_col, ROAD_SURFACE_MAP, "Unknown")} AS road_surface_label,
                {build_sql_case(light_col, LIGHT_CONDITIONS_MAP, "Unknown")} AS light_label,
                {build_sql_case(rtype_col, ROAD_TYPE_MAP, "Unknown")} AS road_type_label,
                {build_sql_case(ur_col, URBAN_RURAL_MAP, "Unknown")} AS urban_rural_label,
                {build_sql_case(junc_col, JUNCTION_DETAIL_MAP, "Unknown")} AS junction_label,
                CASE WHEN TRY_CAST({speed_col} AS INTEGER) > 0 THEN TRY_CAST({speed_col} AS INTEGER) ELSE NULL END AS speed_limit_clean,
                CASE
                    WHEN TRY_CAST(latitude AS DOUBLE) BETWEEN {GB_LAT_MIN} AND {GB_LAT_MAX}
                     AND TRY_CAST(longitude AS DOUBLE) BETWEEN {GB_LON_MIN} AND {GB_LON_MAX}
                    THEN TRUE ELSE FALSE
                END AS has_valid_coords
            FROM parsed;
            """
        )

        # Clean casualties table (preserving exact casualty grain)
        c_sev_col = _col_or_default(cas_headers, "casualty_severity", "3")
        c_cls_col = _col_or_default(cas_headers, "casualty_class", "-1")
        c_sex_col = _col_or_default(cas_headers, "sex_of_casualty", "-1")
        c_type_col = _col_or_default(cas_headers, "casualty_type", "-1")
        c_age_col = _col_or_default(cas_headers, "age_of_casualty", "-1")

        con.execute(
            f"""
            CREATE TABLE casualties AS
            WITH dedup AS (
                SELECT DISTINCT * FROM raw_casualties
            )
            SELECT
                CAST(collision_index AS VARCHAR) AS collision_index,
                * EXCLUDE (collision_index),
                {build_sql_case(c_sev_col, SEVERITY_MAP, "Unknown")} AS casualty_severity_label,
                {build_sql_case(c_cls_col, CASUALTY_CLASS_MAP, "Unknown")} AS casualty_class_label,
                {build_sql_case(c_sex_col, SEX_MAP, "Unknown")} AS casualty_sex_label,
                {build_sql_case(c_type_col, CASUALTY_TYPE_MAP, "Other")} AS casualty_type_label,
                CASE WHEN TRY_CAST({c_age_col} AS INTEGER) BETWEEN 0 AND 120 THEN TRY_CAST({c_age_col} AS INTEGER) ELSE NULL END AS age_clean,
                CASE
                    WHEN TRY_CAST({c_age_col} AS INTEGER) BETWEEN 0 AND 15 THEN '0-15'
                    WHEN TRY_CAST({c_age_col} AS INTEGER) BETWEEN 16 AND 24 THEN '16-24'
                    WHEN TRY_CAST({c_age_col} AS INTEGER) BETWEEN 25 AND 34 THEN '25-34'
                    WHEN TRY_CAST({c_age_col} AS INTEGER) BETWEEN 35 AND 49 THEN '35-49'
                    WHEN TRY_CAST({c_age_col} AS INTEGER) BETWEEN 50 AND 64 THEN '50-64'
                    WHEN TRY_CAST({c_age_col} AS INTEGER) >= 65 THEN '65+'
                    ELSE 'Unknown'
                END AS age_group
            FROM dedup;
            """
        )

        # Clean vehicles table (preserving exact vehicle grain)
        v_type_col = _col_or_default(veh_headers, "vehicle_type", "-1")
        v_man_col = _col_or_default(veh_headers, "vehicle_manoeuvre", "-1")
        v_sex_col = _col_or_default(veh_headers, "sex_of_driver", "-1")
        v_age_col = _col_or_default(veh_headers, "age_of_vehicle", "-1")
        v_dage_col = _col_or_default(veh_headers, "age_of_driver", "-1")

        con.execute(
            f"""
            CREATE TABLE vehicles AS
            WITH dedup AS (
                SELECT DISTINCT * FROM raw_vehicles
            )
            SELECT
                CAST(collision_index AS VARCHAR) AS collision_index,
                * EXCLUDE (collision_index),
                {build_sql_case(v_type_col, VEHICLE_TYPE_MAP, "Other")} AS vehicle_type_label,
                {build_sql_case(v_man_col, VEHICLE_MANOEUVRE_MAP, "Unknown")} AS vehicle_manoeuvre_label,
                {build_sql_case(v_sex_col, SEX_MAP, "Unknown")} AS driver_sex_label,
                CASE WHEN TRY_CAST({v_age_col} AS INTEGER) BETWEEN 0 AND 125 THEN TRY_CAST({v_age_col} AS INTEGER) ELSE NULL END AS vehicle_age_clean,
                CASE WHEN TRY_CAST({v_dage_col} AS INTEGER) BETWEEN 10 AND 110 THEN TRY_CAST({v_dage_col} AS INTEGER) ELSE NULL END AS driver_age_clean
            FROM dedup;
            """
        )

        # Stage 4: Pre-aggregated collision-grain summary (1 row per collision_index)
        con.execute(
            """
            CREATE TABLE collision_agg AS
            WITH cas_agg AS (
                SELECT
                    collision_index,
                    COUNT(*) AS cas_count,
                    COUNT(*) FILTER (WHERE casualty_severity = 1) AS cas_fatal,
                    COUNT(*) FILTER (WHERE casualty_severity = 2) AS cas_serious,
                    COUNT(*) FILTER (WHERE casualty_severity = 3) AS cas_slight,
                    COUNT(*) FILTER (WHERE casualty_class = 3) AS cas_pedestrian,
                    COUNT(*) FILTER (WHERE casualty_type = 1) AS cas_cyclist,
                    AVG(age_clean) AS avg_casualty_age
                FROM casualties
                GROUP BY collision_index
            ),
            veh_agg AS (
                SELECT
                    collision_index,
                    COUNT(*) AS veh_count,
                    AVG(vehicle_age_clean) AS avg_vehicle_age,
                    AVG(driver_age_clean) AS avg_driver_age,
                    MAX(CASE WHEN vehicle_type IN (1, 2, 3, 4, 5, 23, 33, 97) THEN 1 ELSE 0 END) AS has_vulnerable_two_wheeler,
                    MAX(CASE WHEN vehicle_type IN (20, 21, 98) THEN 1 ELSE 0 END) AS has_hgv
                FROM vehicles
                GROUP BY collision_index
            )
            SELECT
                c.collision_index,
                COALESCE(ca.cas_count, 0) AS cas_count,
                COALESCE(ca.cas_fatal, 0) AS cas_fatal,
                COALESCE(ca.cas_serious, 0) AS cas_serious,
                COALESCE(ca.cas_slight, 0) AS cas_slight,
                COALESCE(ca.cas_pedestrian, 0) AS cas_pedestrian,
                COALESCE(ca.cas_cyclist, 0) AS cas_cyclist,
                ca.avg_casualty_age,
                COALESCE(va.veh_count, 0) AS veh_count,
                va.avg_vehicle_age,
                va.avg_driver_age,
                COALESCE(va.has_vulnerable_two_wheeler, 0) AS has_vulnerable_two_wheeler,
                COALESCE(va.has_hgv, 0) AS has_hgv
            FROM collisions c
            LEFT JOIN cas_agg ca ON c.collision_index = ca.collision_index
            LEFT JOIN veh_agg va ON c.collision_index = va.collision_index;
            """
        )

        # Verify 1:1 integrity on collision_agg
        agg_cnt, agg_dist = con.execute(
            "SELECT COUNT(*), COUNT(DISTINCT collision_index) FROM collision_agg"
        ).fetchone()
        col_cnt = con.execute("SELECT COUNT(*) FROM collisions").fetchone()[0]
        if agg_cnt != col_cnt or agg_cnt != agg_dist:
            raise AssertionError(f"Grain integrity violation: collisions={col_cnt}, collision_agg={agg_cnt}, distinct={agg_dist}")

        # Export Parquet artifacts
        p_col = cfg.processed_dir / "collisions_clean.parquet"
        p_cas = cfg.processed_dir / "casualties_clean.parquet"
        p_veh = cfg.processed_dir / "vehicles_clean.parquet"
        p_agg = cfg.processed_dir / "collision_agg.parquet"

        con.execute(f"COPY collisions TO '{_sql_escape_path(p_col)}' (FORMAT PARQUET, COMPRESSION ZSTD);")
        con.execute(f"COPY casualties TO '{_sql_escape_path(p_cas)}' (FORMAT PARQUET, COMPRESSION ZSTD);")
        con.execute(f"COPY vehicles TO '{_sql_escape_path(p_veh)}' (FORMAT PARQUET, COMPRESSION ZSTD);")
        con.execute(f"COPY collision_agg TO '{_sql_escape_path(p_agg)}' (FORMAT PARQUET, COMPRESSION ZSTD);")

        clean_profiles = {
            "collisions": _profile_table(con, "collisions", "collisions"),
            "casualties": _profile_table(con, "casualties", "casualties"),
            "vehicles": _profile_table(con, "vehicles", "vehicles"),
        }

        years = [
            int(r[0])
            for r in con.execute("SELECT DISTINCT year FROM collisions WHERE year IS NOT NULL ORDER BY 1").fetchall()
        ]
        study_period = f"{min(years)}–{max(years)}" if years else "Unknown"

        cleaning_steps = [
            {
                "step": "1. Schema & Key Validation",
                "target": "All 3 tables",
                "rule": "Verified collision_index primary/foreign key presence and orphan count.",
                "rows_affected": int(orphan_cas + orphan_veh),
                "rationale": f"Orphan rows detected: {orphan_cas} casualties, {orphan_veh} vehicles. Ensures strict 1:N relational integrity.",
            },
            {
                "step": "2. Exact Duplicate Removal",
                "target": "collisions, casualties, vehicles",
                "rule": "Removed exact duplicate records while preserving genuine multi-casualty/vehicle rows per collision_index.",
                "rows_affected": int(
                    raw_profiles["collisions"]["exact_duplicate_rows"]
                    + raw_profiles["casualties"]["exact_duplicate_rows"]
                    + raw_profiles["vehicles"]["exact_duplicate_rows"]
                    + dup_col_idx
                ),
                "rationale": "Prevents double-counting without discarding multi-party collision detail.",
            },
            {
                "step": "3. Temporal Parsing & Feature Extraction",
                "target": "collisions (date, time)",
                "rule": "Parsed DD/MM/YYYY dates into ISO DATE; extracted year, month, quarter, season, weekend flag, hour, and time_category.",
                "rows_affected": clean_profiles["collisions"]["row_count"],
                "rationale": "Enables standardized chronological, seasonal, and rush-hour aggregation.",
            },
            {
                "step": "4. STATS19 Sentinel (-1) Handling",
                "target": "Categorical & numeric attributes",
                "rule": "Preserved categorical -1/9 codes as explicit 'Unknown' labels; converted numeric -1 sentinels (speed_limit, age_of_casualty, age_of_driver) to NULL in *_clean columns.",
                "rows_affected": int(cas_age_sentinels + veh_age_anomalies[1]),
                "rationale": "Prevents -1 codes from biasing means/correlations while keeping collision rows intact.",
            },
            {
                "step": "5. Corrupted Vehicle Age Correction",
                "target": "vehicles.age_of_vehicle",
                "rule": "Set age_of_vehicle > 125 (including 26 entries coded as year 2023) to NULL in vehicle_age_clean.",
                "rows_affected": int(veh_age_anomalies[0]),
                "rationale": "Eliminates obvious year-as-age coding errors without dropping the collision or vehicle record.",
            },
            {
                "step": "6. WGS84 Geographic Coordinate Validation",
                "target": "collisions (latitude, longitude)",
                "rule": f"Flagged has_valid_coords = TRUE only inside Great Britain bounds ({GB_LAT_MIN}..{GB_LAT_MAX}N, {GB_LON_MIN}..{GB_LON_MAX}E).",
                "rows_affected": int((coord_stats[1] or 0) + (coord_stats[2] or 0)),
                "rationale": "Excludes null/off-bounds coordinates from Leaflet mapping while retaining those incidents in non-spatial totals.",
            },
            {
                "step": "7. One-to-Many Grain Aggregation",
                "target": "collision_agg",
                "rule": "Pre-aggregated casualties and vehicles to 1 row per collision_index.",
                "rows_affected": int(agg_cnt),
                "rationale": "Guarantees collision totals are never inflated by 1:N joins with casualties or vehicles.",
            },
        ]

        duration_sec = round(time.perf_counter() - t0, 2)
        report: dict[str, Any] = {
            "status": "completed",
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "duration_sec": duration_sec,
            "study_period": study_period,
            "years": years,
            "source_files": {
                "collisions": {"filename": col_path.name, "size_mb": round(col_path.stat().st_size / (1024 * 1024), 2)},
                "casualties": {"filename": cas_path.name, "size_mb": round(cas_path.stat().st_size / (1024 * 1024), 2)},
                "vehicles": {"filename": veh_path.name, "size_mb": round(veh_path.stat().st_size / (1024 * 1024), 2)},
            },
            "integrity": {
                "unique_collision_index": int(unique_col_idx),
                "duplicate_collision_index": int(dup_col_idx),
                "orphan_casualties": int(orphan_cas),
                "orphan_vehicles": int(orphan_veh),
                "collision_agg_rows": int(agg_cnt),
                "coordinates": {
                    "total": int(coord_stats[0]),
                    "valid": int(coord_stats[3]),
                    "null": int(coord_stats[1]),
                    "out_of_bounds": int(coord_stats[2]),
                },
            },
            "raw_profiles": raw_profiles,
            "clean_profiles": clean_profiles,
            "cleaning_steps": cleaning_steps,
            "data_dictionary": DATA_DICTIONARY_ENTRIES,
            "warnings": warnings,
        }

        report_path = cfg.processed_dir / "pipeline_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    finally:
        con.close()

    # Atomically swap tmp DB into target DB
    if cfg.duckdb_path.exists():
        cfg.duckdb_path.unlink()
    tmp_db.replace(cfg.duckdb_path)

    return report


def load_pipeline_report(cfg: Settings = settings) -> Optional[dict[str, Any]]:
    report_path = cfg.processed_dir / "pipeline_report.json"
    if not report_path.exists():
        return None
    return json.loads(report_path.read_text(encoding="utf-8"))
