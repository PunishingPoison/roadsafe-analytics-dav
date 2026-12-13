"""DuckDB analytical queries with strict grain isolation (collision vs casualty vs vehicle)."""

from __future__ import annotations

from typing import Any, Optional

from app.config import Settings, settings
from app.database.db import build_collision_where, get_connection
from app.schemas.models import FilterParams


def get_overview_kpis(filters: FilterParams, cfg: Settings = settings) -> dict[str, Any]:
    where_sql, params = build_collision_where(filters, alias="c")

    with get_connection(cfg) as con:
        # 1. Collision-grain KPIs using 1:1 collision_agg join (never 1:N inflation)
        kpi_row = con.execute(
            f"""
            SELECT
                COUNT(*) AS total_collisions,
                COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal_collisions,
                COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious_collisions,
                COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight_collisions,
                COALESCE(SUM(a.cas_count), 0) AS total_casualties,
                COALESCE(SUM(a.cas_fatal), 0) AS fatal_casualties,
                COALESCE(SUM(a.cas_serious), 0) AS serious_casualties,
                COALESCE(SUM(a.cas_slight), 0) AS slight_casualties,
                COALESCE(SUM(a.veh_count), 0) AS total_vehicles
            FROM collisions c
            JOIN collision_agg a ON c.collision_index = a.collision_index
            WHERE {where_sql}
            """,
            params,
        ).fetchone()

        total_col = int(kpi_row[0] or 0)
        fatal_col = int(kpi_row[1] or 0)
        serious_col = int(kpi_row[2] or 0)
        slight_col = int(kpi_row[3] or 0)
        total_cas = int(kpi_row[4] or 0)
        fatal_cas = int(kpi_row[5] or 0)
        serious_cas = int(kpi_row[6] or 0)
        slight_cas = int(kpi_row[7] or 0)
        total_veh = int(kpi_row[8] or 0)

        avg_cas_per_col = round(total_cas / total_col, 3) if total_col else 0.0
        fatal_col_pct = round(fatal_col / total_col * 100.0, 2) if total_col else 0.0
        ksi_col_pct = round((fatal_col + serious_col) / total_col * 100.0, 2) if total_col else 0.0

        # 2. Yearly trend + YoY delta
        yearly_rows = con.execute(
            f"""
            SELECT
                c.year,
                COUNT(*) AS collisions,
                COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight,
                COALESCE(SUM(a.cas_count), 0) AS casualties
            FROM collisions c
            JOIN collision_agg a ON c.collision_index = a.collision_index
            WHERE {where_sql} AND c.year IS NOT NULL
            GROUP BY c.year
            ORDER BY c.year
            """,
            params,
        ).fetchall()

        yearly_trend = []
        prev_col = None
        for r in yearly_rows:
            cnt = int(r[1])
            yoy = round((cnt - prev_col) / prev_col * 100.0, 2) if prev_col else None
            prev_col = cnt
            yearly_trend.append(
                {
                    "year": int(r[0]),
                    "collisions": cnt,
                    "fatal": int(r[2]),
                    "serious": int(r[3]),
                    "slight": int(r[4]),
                    "casualties": int(r[5]),
                    "yoy_change_pct": yoy,
                }
            )

        # 3. Monthly distribution (1..12)
        monthly_rows = con.execute(
            f"""
            SELECT
                c.month,
                ANY_VALUE(c.month_name) AS month_name,
                COUNT(*) AS collisions,
                COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal
            FROM collisions c
            WHERE {where_sql} AND c.month IS NOT NULL
            GROUP BY c.month
            ORDER BY c.month
            """,
            params,
        ).fetchall()
        monthly_distribution = [
            {"month": int(r[0]), "month_name": r[1], "collisions": int(r[2]), "fatal": int(r[3])}
            for r in monthly_rows
        ]

        # 4. Top regions & police forces
        region_rows = con.execute(
            f"""
            SELECT c.region, COUNT(*) AS collisions,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal
            FROM collisions c
            WHERE {where_sql}
            GROUP BY c.region
            ORDER BY collisions DESC
            LIMIT 12
            """,
            params,
        ).fetchall()
        top_regions = [
            {"region": r[0], "collisions": int(r[1]), "fatal": int(r[2])}
            for r in region_rows
        ]

        # 5. Most frequent conditions
        weather_top = con.execute(
            f"SELECT c.weather_label, COUNT(*) AS cnt FROM collisions c WHERE {where_sql} GROUP BY 1 ORDER BY 2 DESC LIMIT 5",
            params,
        ).fetchall()
        surface_top = con.execute(
            f"SELECT c.road_surface_label, COUNT(*) AS cnt FROM collisions c WHERE {where_sql} GROUP BY 1 ORDER BY 2 DESC LIMIT 5",
            params,
        ).fetchall()
        light_top = con.execute(
            f"SELECT c.light_label, COUNT(*) AS cnt FROM collisions c WHERE {where_sql} GROUP BY 1 ORDER BY 2 DESC LIMIT 5",
            params,
        ).fetchall()

        # 6. Hotspot preview grid (binned lat/lon)
        hotspot_rows = con.execute(
            f"""
            SELECT
                ROUND(c.latitude, 1) AS lat,
                ROUND(c.longitude, 1) AS lng,
                COUNT(*) AS collisions,
                COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal
            FROM collisions c
            WHERE {where_sql} AND c.has_valid_coords = TRUE
            GROUP BY 1, 2
            ORDER BY collisions DESC
            LIMIT 450
            """,
            params,
        ).fetchall()
        hotspot_preview = [
            {"lat": float(r[0]), "lng": float(r[1]), "collisions": int(r[2]), "fatal": int(r[3])}
            for r in hotspot_rows
        ]

    # Dynamically generated observations strictly from actual numbers
    observations: list[str] = []
    if total_col > 0:
        observations.append(
            f"Across the active selection, {total_col:,} unique collisions produced {total_cas:,} casualties "
            f"(an average of {avg_cas_per_col:.2f} casualties per collision) and involved {total_veh:,} vehicles."
        )
        observations.append(
            f"Fatal collisions account for {fatal_col_pct:.2f}% ({fatal_col:,} of {total_col:,} collisions), "
            f"while combined Killed or Seriously Injured (KSI) collisions make up {ksi_col_pct:.2f}%."
        )
    if len(yearly_trend) >= 2:
        peak_yr = max(yearly_trend, key=lambda x: x["collisions"])
        low_yr = min(yearly_trend, key=lambda x: x["collisions"])
        observations.append(
            f"Annual collision volume peaked in {peak_yr['year']} ({peak_yr['collisions']:,} collisions) "
            f"and was lowest in {low_yr['year']} ({low_yr['collisions']:,} collisions)."
        )
    if weather_top and total_col > 0:
        w0 = weather_top[0]
        observations.append(
            f"'{w0[0]}' is the most frequent weather condition ({w0[1]:,} collisions, {w0[1]/total_col*100:.1f}% of total), "
            "reflecting higher traffic exposure in clear conditions rather than lower per-trip risk."
        )
    if top_regions and total_col > 0:
        r0 = top_regions[0]
        observations.append(
            f"'{r0['region']}' records the highest regional collision count ({r0['collisions']:,} collisions, {r0['collisions']/total_col*100:.1f}%)."
        )

    return {
        "grain": "collision (with 1:1 aggregated casualty & vehicle counts)",
        "kpis": {
            "total_collisions": total_col,
            "fatal_collisions": fatal_col,
            "serious_collisions": serious_col,
            "slight_collisions": slight_col,
            "fatal_collision_pct": fatal_col_pct,
            "ksi_collision_pct": ksi_col_pct,
            "total_casualties": total_cas,
            "fatal_casualties": fatal_cas,
            "serious_casualties": serious_cas,
            "slight_casualties": slight_cas,
            "avg_casualties_per_collision": avg_cas_per_col,
            "total_vehicles": total_veh,
        },
        "yearly_trend": yearly_trend,
        "monthly_distribution": monthly_distribution,
        "top_regions": top_regions,
        "frequent_conditions": {
            "weather": [{"label": r[0], "count": int(r[1])} for r in weather_top],
            "road_surface": [{"label": r[0], "count": int(r[1])} for r in surface_top],
            "lighting": [{"label": r[0], "count": int(r[1])} for r in light_top],
        },
        "hotspot_preview": hotspot_preview,
        "key_observations": observations,
    }


def get_temporal_analysis(filters: FilterParams, cfg: Settings = settings) -> dict[str, Any]:
    where_sql, params = build_collision_where(filters, alias="c")

    with get_connection(cfg) as con:
        yearly = con.execute(
            f"""
            SELECT c.year,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {where_sql} AND c.year IS NOT NULL
            GROUP BY 1 ORDER BY 1
            """,
            params,
        ).fetchall()

        monthly_series = con.execute(
            f"""
            SELECT STRFTIME(c.collision_date, '%Y-%m') AS ym,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {where_sql} AND c.collision_date IS NOT NULL
            GROUP BY 1 ORDER BY 1
            """,
            params,
        ).fetchall()

        monthly_agg = con.execute(
            f"""
            SELECT c.month, ANY_VALUE(c.month_name),
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {where_sql} AND c.month IS NOT NULL
            GROUP BY 1 ORDER BY 1
            """,
            params,
        ).fetchall()

        # Reorder Monday (2) -> Sunday (1)
        dow = con.execute(
            f"""
            SELECT c.day_of_week, c.day_of_week_name,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {where_sql} AND c.day_of_week BETWEEN 1 AND 7
            GROUP BY 1, 2
            ORDER BY CASE WHEN c.day_of_week = 1 THEN 8 ELSE c.day_of_week END
            """,
            params,
        ).fetchall()

        hourly = con.execute(
            f"""
            SELECT c.hour,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {where_sql} AND c.hour IS NOT NULL
            GROUP BY 1 ORDER BY 1
            """,
            params,
        ).fetchall()

        weekend_cmp = con.execute(
            f"""
            SELECT c.is_weekend,
                   COUNT(*) AS collisions,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COALESCE(SUM(a.cas_count), 0) AS casualties
            FROM collisions c
            JOIN collision_agg a ON c.collision_index = a.collision_index
            WHERE {where_sql}
            GROUP BY 1
            ORDER BY 1
            """,
            params,
        ).fetchall()

        seasonal = con.execute(
            f"""
            SELECT c.season,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {where_sql} AND c.season != 'Unknown'
            GROUP BY 1
            ORDER BY CASE c.season WHEN 'Spring' THEN 1 WHEN 'Summer' THEN 2 WHEN 'Autumn' THEN 3 ELSE 4 END
            """,
            params,
        ).fetchall()

        heatmap = con.execute(
            f"""
            SELECT
                CASE WHEN c.day_of_week = 1 THEN 6 ELSE c.day_of_week - 2 END AS dow_idx,
                c.hour,
                COUNT(*) AS cnt
            FROM collisions c
            WHERE {where_sql} AND c.day_of_week BETWEEN 1 AND 7 AND c.hour IS NOT NULL
            GROUP BY 1, 2
            ORDER BY 1, 2
            """,
            params,
        ).fetchall()

    return {
        "grain": "collision",
        "yearly": [{"year": int(r[0]), "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])} for r in yearly],
        "monthly_series": [{"period": r[0], "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])} for r in monthly_series],
        "monthly_calendar": [{"month": int(r[0]), "month_name": r[1], "total": int(r[2]), "fatal": int(r[3]), "serious": int(r[4]), "slight": int(r[5])} for r in monthly_agg],
        "day_of_week": [{"day": r[1], "total": int(r[2]), "fatal": int(r[3]), "serious": int(r[4]), "slight": int(r[5])} for r in dow],
        "hourly": [{"hour": int(r[0]), "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])} for r in hourly],
        "weekday_vs_weekend": [
            {
                "group": "Weekend" if r[0] else "Weekday",
                "collisions": int(r[1]),
                "fatal": int(r[2]),
                "serious": int(r[3]),
                "casualties": int(r[4]),
                "fatal_pct": round(int(r[2]) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
                "per_day_norm": round(int(r[1]) / (2.0 if r[0] else 5.0), 1),
            }
            for r in weekend_cmp
        ],
        "seasonal": [{"season": r[0], "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])} for r in seasonal],
        "weekday_hour_heatmap": {
            "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "hours": list(range(24)),
            "cells": [[int(r[1]), int(r[0]), int(r[2])] for r in heatmap],
        },
    }


def get_severity_and_casualties(filters: FilterParams, cfg: Settings = settings) -> dict[str, Any]:
    where_sql, params = build_collision_where(filters, alias="c")

    with get_connection(cfg) as con:
        col_sev = con.execute(
            f"SELECT c.severity_label, COUNT(*) AS cnt FROM collisions c WHERE {where_sql} GROUP BY 1",
            params,
        ).fetchall()

        cas_sev = con.execute(
            f"""
            SELECT cas.casualty_severity_label, COUNT(*) AS cnt
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql}
            GROUP BY 1
            """,
            params,
        ).fetchall()

        cas_per_col = con.execute(
            f"""
            SELECT
                CASE WHEN a.cas_count >= 5 THEN '5+' ELSE CAST(a.cas_count AS VARCHAR) END AS bucket,
                COUNT(*) AS collisions
            FROM collisions c
            JOIN collision_agg a ON c.collision_index = a.collision_index
            WHERE {where_sql}
            GROUP BY 1
            ORDER BY CASE WHEN bucket = '5+' THEN 5 ELSE CAST(bucket AS INTEGER) END
            """,
            params,
        ).fetchall()

        age_hist = con.execute(
            f"""
            SELECT
                FLOOR(cas.age_clean / 5) * 5 AS bin_start,
                COUNT(*) AS count
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql} AND cas.age_clean IS NOT NULL
            GROUP BY 1
            ORDER BY 1
            """,
            params,
        ).fetchall()

        age_group_sev = con.execute(
            f"""
            SELECT cas.age_group,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 3) AS slight
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql}
            GROUP BY 1
            ORDER BY CASE cas.age_group
                WHEN '0-15' THEN 1 WHEN '16-24' THEN 2 WHEN '25-34' THEN 3
                WHEN '35-49' THEN 4 WHEN '50-64' THEN 5 WHEN '65+' THEN 6 ELSE 7 END
            """,
            params,
        ).fetchall()

        age_boxplot_sev = con.execute(
            f"""
            SELECT cas.casualty_severity_label,
                   MIN(cas.age_clean),
                   QUANTILE_CONT(cas.age_clean, 0.25),
                   MEDIAN(cas.age_clean),
                   QUANTILE_CONT(cas.age_clean, 0.75),
                   MAX(cas.age_clean),
                   COUNT(cas.age_clean)
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql} AND cas.age_clean IS NOT NULL
            GROUP BY 1
            ORDER BY CASE cas.casualty_severity_label WHEN 'Fatal' THEN 1 WHEN 'Serious' THEN 2 ELSE 3 END
            """,
            params,
        ).fetchall()

        cas_class = con.execute(
            f"""
            SELECT cas.casualty_class_label,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 3) AS slight
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql}
            GROUP BY 1 ORDER BY 2 DESC
            """,
            params,
        ).fetchall()

        cas_type = con.execute(
            f"""
            SELECT cas.casualty_type_label,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 3) AS slight
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql}
            GROUP BY 1 ORDER BY 2 DESC LIMIT 10
            """,
            params,
        ).fetchall()

        cas_sex = con.execute(
            f"""
            SELECT cas.casualty_sex_label,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE cas.casualty_severity = 3) AS slight
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql}
            GROUP BY 1 ORDER BY 2 DESC
            """,
            params,
        ).fetchall()

    return {
        "collision_severity": [{"label": r[0], "count": int(r[1])} for r in col_sev],
        "casualty_severity": [{"label": r[0], "count": int(r[1])} for r in cas_sev],
        "casualties_per_collision": [{"bucket": r[0], "collisions": int(r[1])} for r in cas_per_col],
        "age_histogram": [
            {
                "bin_start": int(r[0]),
                "bin_label": f"{int(r[0])}-{int(r[0])+4}",
                "midpoint": int(r[0]) + 2.5,
                "count": int(r[1]),
            }
            for r in age_hist
        ],
        "age_groups": [
            {"age_group": r[0], "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])}
            for r in age_group_sev
        ],
        "age_boxplot_by_severity": [
            {
                "category": r[0],
                "min": float(r[1]),
                "q1": float(r[2]),
                "median": float(r[3]),
                "q3": float(r[4]),
                "max": float(r[5]),
                "n": int(r[6]),
            }
            for r in age_boxplot_sev
        ],
        "casualty_class": [
            {"label": r[0], "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])}
            for r in cas_class
        ],
        "casualty_type": [
            {"label": r[0], "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])}
            for r in cas_type
        ],
        "casualty_sex": [
            {"label": r[0], "total": int(r[1]), "fatal": int(r[2]), "serious": int(r[3]), "slight": int(r[4])}
            for r in cas_sex
        ],
    }


def _grouped_severity_query(
    con: Any, col_expr: str, where_sql: str, params: list[Any], limit: int = 12
) -> list[dict[str, Any]]:
    rows = con.execute(
        f"""
        SELECT {col_expr} AS label,
               COUNT(*) AS total,
               COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
               COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
               COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
        FROM collisions c
        WHERE {where_sql}
        GROUP BY 1
        ORDER BY 2 DESC
        LIMIT {limit}
        """,
        params,
    ).fetchall()
    return [
        {
            "label": str(r[0]),
            "total": int(r[1]),
            "fatal": int(r[2]),
            "serious": int(r[3]),
            "slight": int(r[4]),
            "fatal_pct": round(int(r[2]) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
            "ksi_pct": round((int(r[2]) + int(r[3])) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
        }
        for r in rows
    ]


def get_environmental_and_vehicles(filters: FilterParams, cfg: Settings = settings) -> dict[str, Any]:
    where_sql, params = build_collision_where(filters, alias="c")

    with get_connection(cfg) as con:
        weather = _grouped_severity_query(con, "c.weather_label", where_sql, params, limit=10)
        road_surface = _grouped_severity_query(con, "c.road_surface_label", where_sql, params, limit=10)
        lighting = _grouped_severity_query(con, "c.light_label", where_sql, params, limit=10)
        road_type = _grouped_severity_query(con, "c.road_type_label", where_sql, params, limit=10)
        junction = _grouped_severity_query(con, "c.junction_label", where_sql, params, limit=10)

        speed_rows = con.execute(
            f"""
            SELECT COALESCE(CAST(c.speed_limit_clean AS VARCHAR) || ' mph', 'Unknown') AS label,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {where_sql}
            GROUP BY 1, c.speed_limit_clean
            ORDER BY COALESCE(c.speed_limit_clean, 999)
            """,
            params,
        ).fetchall()
        speed_limit = [
            {
                "label": r[0],
                "total": int(r[1]),
                "fatal": int(r[2]),
                "serious": int(r[3]),
                "slight": int(r[4]),
                "fatal_pct": round(int(r[2]) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
                "ksi_pct": round((int(r[2]) + int(r[3])) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
            }
            for r in speed_rows
        ]

        # Vehicle-grain queries
        veh_type = con.execute(
            f"""
            SELECT v.vehicle_type_label,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS in_fatal_col,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS in_serious_col,
                   COUNT(*) FILTER (WHERE c.collision_severity = 3) AS in_slight_col
            FROM vehicles v
            JOIN collisions c ON v.collision_index = c.collision_index
            WHERE {where_sql}
            GROUP BY 1 ORDER BY 2 DESC LIMIT 12
            """,
            params,
        ).fetchall()

        veh_manoeuvre = con.execute(
            f"""
            SELECT v.vehicle_manoeuvre_label,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS in_fatal_col
            FROM vehicles v
            JOIN collisions c ON v.collision_index = c.collision_index
            WHERE {where_sql}
            GROUP BY 1 ORDER BY 2 DESC LIMIT 12
            """,
            params,
        ).fetchall()

        veh_age_hist = con.execute(
            f"""
            SELECT FLOOR(v.vehicle_age_clean / 2) * 2 AS bin_start,
                   COUNT(*) AS count
            FROM vehicles v
            JOIN collisions c ON v.collision_index = c.collision_index
            WHERE {where_sql} AND v.vehicle_age_clean IS NOT NULL AND v.vehicle_age_clean <= 30
            GROUP BY 1 ORDER BY 1
            """,
            params,
        ).fetchall()

        veh_age_box = con.execute(
            f"""
            SELECT c.severity_label,
                   MIN(v.vehicle_age_clean),
                   QUANTILE_CONT(v.vehicle_age_clean, 0.25),
                   MEDIAN(v.vehicle_age_clean),
                   QUANTILE_CONT(v.vehicle_age_clean, 0.75),
                   MAX(v.vehicle_age_clean),
                   COUNT(v.vehicle_age_clean)
            FROM vehicles v
            JOIN collisions c ON v.collision_index = c.collision_index
            WHERE {where_sql} AND v.vehicle_age_clean IS NOT NULL
            GROUP BY 1
            ORDER BY CASE c.severity_label WHEN 'Fatal' THEN 1 WHEN 'Serious' THEN 2 ELSE 3 END
            """,
            params,
        ).fetchall()

        # Weather x Road Surface cross-tab heatmap (top 6 weather x top 5 surface)
        wx_surf = con.execute(
            f"""
            SELECT c.weather_label, c.road_surface_label, COUNT(*) AS cnt
            FROM collisions c
            WHERE {where_sql}
              AND c.weather_label IN ('Fine no high winds', 'Raining no high winds', 'Fine + high winds', 'Raining + high winds', 'Fog or mist', 'Other')
              AND c.road_surface_label IN ('Dry', 'Wet or damp', 'Frost or ice', 'Snow', 'Flood over 3cm deep')
            GROUP BY 1, 2
            """,
            params,
        ).fetchall()

    return {
        "weather": weather,
        "road_surface": road_surface,
        "lighting": lighting,
        "road_type": road_type,
        "speed_limit": speed_limit,
        "junction": junction,
        "vehicle_type": [
            {
                "label": r[0],
                "total": int(r[1]),
                "fatal": int(r[2]),
                "serious": int(r[3]),
                "slight": int(r[4]),
                "fatal_pct": round(int(r[2]) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
            }
            for r in veh_type
        ],
        "vehicle_manoeuvre": [
            {
                "label": r[0],
                "total": int(r[1]),
                "fatal": int(r[2]),
                "fatal_pct": round(int(r[2]) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
            }
            for r in veh_manoeuvre
        ],
        "vehicle_age_histogram": [
            {"bin_label": f"{int(r[0])}-{int(r[0])+1}y", "count": int(r[1])}
            for r in veh_age_hist
        ],
        "vehicle_age_boxplot": [
            {
                "category": r[0],
                "min": float(r[1]),
                "q1": float(r[2]),
                "median": float(r[3]),
                "q3": float(r[4]),
                "max": float(r[5]),
                "n": int(r[6]),
            }
            for r in veh_age_box
        ],
        "weather_surface_crosstab": [
            {"weather": r[0], "road_surface": r[1], "count": int(r[2])}
            for r in wx_surf
        ],
    }


def get_geographic_intelligence(
    filters: FilterParams,
    min_lat: Optional[float] = None,
    max_lat: Optional[float] = None,
    min_lng: Optional[float] = None,
    max_lng: Optional[float] = None,
    zoom: int = 6,
    marker_limit: int = 600,
    cfg: Settings = settings,
) -> dict[str, Any]:
    where_sql, params = build_collision_where(filters, alias="c")
    bbox_clauses = ["c.has_valid_coords = TRUE"]
    bbox_params: list[Any] = list(params)

    if min_lat is not None and max_lat is not None and min_lng is not None and max_lng is not None:
        bbox_clauses.append("c.latitude BETWEEN ? AND ?")
        bbox_clauses.append("c.longitude BETWEEN ? AND ?")
        bbox_params.extend([min_lat, max_lat, min_lng, max_lng])

    full_bbox_where = f"{where_sql} AND " + " AND ".join(bbox_clauses)

    # Adaptive grid precision by zoom level
    precision = 1 if zoom <= 6 else (2 if zoom <= 10 else 3)

    with get_connection(cfg) as con:
        coord_summary = con.execute(
            f"""
            SELECT
                COUNT(*) AS total_filtered,
                COUNT(*) FILTER (WHERE c.has_valid_coords = TRUE) AS mapped_valid,
                COUNT(*) FILTER (WHERE c.has_valid_coords = FALSE) AS invalid_coords
            FROM collisions c
            WHERE {where_sql}
            """,
            params,
        ).fetchone()

        regions = con.execute(
            f"""
            SELECT c.region,
                   COUNT(*) AS collisions,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious
            FROM collisions c
            WHERE {where_sql}
            GROUP BY 1 ORDER BY 2 DESC
            """,
            params,
        ).fetchall()

        forces = con.execute(
            f"""
            SELECT c.police_force_name, c.region,
                   COUNT(*) AS collisions,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                   COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious
            FROM collisions c
            WHERE {where_sql}
            GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 15
            """,
            params,
        ).fetchall()

        la_districts = con.execute(
            f"""
            SELECT c.la_ons_code, ANY_VALUE(c.police_force_name) AS force_name,
                   COUNT(*) AS collisions,
                   COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal
            FROM collisions c
            WHERE {where_sql} AND c.la_ons_code != 'Unknown'
            GROUP BY 1 ORDER BY 3 DESC LIMIT 15
            """,
            params,
        ).fetchall()

        clusters = con.execute(
            f"""
            SELECT
                ROUND(c.latitude, {precision}) AS lat_bin,
                ROUND(c.longitude, {precision}) AS lng_bin,
                AVG(c.latitude) AS lat,
                AVG(c.longitude) AS lng,
                COUNT(*) AS count,
                COUNT(*) FILTER (WHERE c.collision_severity = 1) AS fatal,
                COUNT(*) FILTER (WHERE c.collision_severity = 2) AS serious,
                COUNT(*) FILTER (WHERE c.collision_severity = 3) AS slight
            FROM collisions c
            WHERE {full_bbox_where}
            GROUP BY 1, 2
            ORDER BY count DESC
            LIMIT 1200
            """,
            bbox_params,
        ).fetchall()

        # Bounded clickable collision markers (prioritizing higher severity, then deterministic sample)
        markers = con.execute(
            f"""
            SELECT
                c.collision_index,
                CAST(c.collision_date AS VARCHAR) AS date,
                CAST(c.time AS VARCHAR) AS time,
                c.collision_severity,
                c.severity_label,
                c.number_of_vehicles,
                c.number_of_casualties,
                c.latitude,
                c.longitude,
                c.police_force_name,
                c.region,
                c.weather_label,
                c.road_surface_label,
                c.speed_limit_clean
            FROM collisions c
            WHERE {full_bbox_where}
            ORDER BY c.collision_severity ASC, HASH(c.collision_index)
            LIMIT ?
            """,
            [*bbox_params, marker_limit],
        ).fetchall()

    return {
        "grain": "collision (bounded valid WGS84 coordinates)",
        "coordinate_summary": {
            "total_filtered": int(coord_summary[0]),
            "valid_mapped": int(coord_summary[1]),
            "excluded_invalid_coords": int(coord_summary[2]),
        },
        "regions": [
            {
                "region": r[0],
                "collisions": int(r[1]),
                "fatal": int(r[2]),
                "serious": int(r[3]),
                "fatal_pct": round(int(r[2]) / int(r[1]) * 100.0, 2) if r[1] else 0.0,
            }
            for r in regions
        ],
        "top_police_forces": [
            {
                "police_force": r[0],
                "region": r[1],
                "collisions": int(r[2]),
                "fatal": int(r[3]),
                "serious": int(r[4]),
            }
            for r in forces
        ],
        "top_local_authorities": [
            {"la_ons_code": r[0], "police_force": r[1], "collisions": int(r[2]), "fatal": int(r[3])}
            for r in la_districts
        ],
        "clusters": [
            {
                "lat": float(r[2]),
                "lng": float(r[3]),
                "count": int(r[4]),
                "fatal": int(r[5]),
                "serious": int(r[6]),
                "slight": int(r[7]),
            }
            for r in clusters
        ],
        "markers": [
            {
                "collision_index": r[0],
                "date": r[1],
                "time": r[2],
                "severity": int(r[3]),
                "severity_label": r[4],
                "number_of_vehicles": int(r[5]),
                "number_of_casualties": int(r[6]),
                "lat": float(r[7]),
                "lng": float(r[8]),
                "police_force": r[9],
                "region": r[10],
                "weather": r[11],
                "road_surface": r[12],
                "speed_limit": int(r[13]) if r[13] is not None else None,
            }
            for r in markers
        ],
    }


def get_explorer_records(
    dataset: str,
    page: int,
    page_size: int,
    search: Optional[str],
    sort_by: Optional[str],
    sort_dir: str,
    filters: FilterParams,
    cfg: Settings = settings,
) -> dict[str, Any]:
    where_sql, params = build_collision_where(filters, alias="c")

    dataset_configs = {
        "collisions": {
            "grain": "collision (1 row per collision_index)",
            "from": "collisions c",
            "cols": [
                "collision_index", "year", "collision_date", "time", "severity_label",
                "number_of_vehicles", "number_of_casualties", "police_force_name", "region",
                "speed_limit_clean", "weather_label", "road_surface_label", "light_label",
                "urban_rural_label", "latitude", "longitude",
            ],
            "search_cols": ["c.collision_index", "c.police_force_name", "c.region", "c.weather_label"],
            "prefix": "c.",
        },
        "casualties": {
            "grain": "casualty (1 row per casualty within collision)",
            "from": "casualties cas JOIN collisions c ON cas.collision_index = c.collision_index",
            "cols": [
                "collision_index", "casualty_reference", "vehicle_reference", "casualty_severity_label",
                "casualty_class_label", "casualty_type_label", "casualty_sex_label", "age_clean", "age_group",
            ],
            "search_cols": ["cas.collision_index", "cas.casualty_type_label", "cas.casualty_class_label"],
            "prefix": "cas.",
        },
        "vehicles": {
            "grain": "vehicle (1 row per vehicle within collision)",
            "from": "vehicles v JOIN collisions c ON v.collision_index = c.collision_index",
            "cols": [
                "collision_index", "vehicle_reference", "vehicle_type_label", "vehicle_manoeuvre_label",
                "vehicle_age_clean", "driver_age_clean", "driver_sex_label", "engine_capacity_cc",
            ],
            "search_cols": ["v.collision_index", "v.vehicle_type_label", "v.vehicle_manoeuvre_label"],
            "prefix": "v.",
        },
    }

    if dataset not in dataset_configs:
        raise ValueError(f"Unsupported dataset: {dataset}")

    dcfg = dataset_configs[dataset]
    prefix = dcfg["prefix"]
    cols = dcfg["cols"]
    select_sql = ", ".join(f"{prefix}{col}" if col != "collision_date" else f"CAST({prefix}{col} AS VARCHAR) AS {col}" for col in cols)

    extra_where = ""
    extra_params = list(params)
    if search and search.strip():
        like = f"%{search.strip()}%"
        or_parts = [f"CAST({sc} AS VARCHAR) ILIKE ?" for sc in dcfg["search_cols"]]
        extra_where = " AND (" + " OR ".join(or_parts) + ")"
        extra_params.extend([like] * len(dcfg["search_cols"]))

    safe_sort = sort_by if sort_by in cols else cols[0]
    safe_dir = "DESC" if sort_dir.lower() == "desc" else "ASC"
    offset = (page - 1) * page_size

    with get_connection(cfg) as con:
        total = con.execute(
            f"SELECT COUNT(*) FROM {dcfg['from']} WHERE {where_sql}{extra_where}",
            extra_params,
        ).fetchone()[0]

        rows_raw = con.execute(
            f"""
            SELECT {select_sql}
            FROM {dcfg['from']}
            WHERE {where_sql}{extra_where}
            ORDER BY {prefix}{safe_sort} {safe_dir} NULLS LAST
            LIMIT ? OFFSET ?
            """,
            [*extra_params, page_size, offset],
        ).fetchall()

    rows = [dict(zip(cols, r)) for r in rows_raw]
    return {
        "dataset": dataset,
        "grain": dcfg["grain"],
        "total_matching": int(total),
        "page": page,
        "page_size": page_size,
        "columns": cols,
        "rows": rows,
    }
