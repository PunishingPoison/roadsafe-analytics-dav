"""Statistical analysis: descriptive statistics, correlations, Chi-square + Cramer's V, scatter, and outliers."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from app.config import Settings, settings
from app.database.db import build_collision_where, get_connection
from app.schemas.models import FilterParams


def _safe_float(v: Any, digits: int = 4) -> Any:
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return round(float(v), digits)


def _describe_series(s: pd.Series, name: str, unit: str, grain: str) -> dict[str, Any]:
    clean = pd.to_numeric(s, errors="coerce").dropna()
    if clean.empty:
        return {"variable": name, "unit": unit, "grain": grain, "n": 0}
    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    mode_vals = clean.mode()
    mode_val = float(mode_vals.iloc[0]) if not mode_vals.empty else None
    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr
    outliers = int(((clean < lower_fence) | (clean > upper_fence)).sum())

    return {
        "variable": name,
        "unit": unit,
        "grain": grain,
        "n": int(clean.shape[0]),
        "mean": _safe_float(clean.mean(), 3),
        "median": _safe_float(clean.median(), 3),
        "mode": _safe_float(mode_val, 3),
        "std": _safe_float(clean.std(ddof=1), 3),
        "variance": _safe_float(clean.var(ddof=1), 3),
        "q1": _safe_float(q1, 3),
        "q3": _safe_float(q3, 3),
        "iqr": _safe_float(iqr, 3),
        "min": _safe_float(clean.min(), 3),
        "max": _safe_float(clean.max(), 3),
        "skewness": _safe_float(stats.skew(clean), 3) if clean.shape[0] > 2 else None,
        "iqr_outlier_count": outliers,
        "iqr_outlier_pct": _safe_float(outliers / clean.shape[0] * 100.0, 2),
        "upper_fence": _safe_float(upper_fence, 2),
    }


def _chi_square_test(
    df: pd.DataFrame, col_a: str, col_b: str, title: str
) -> dict[str, Any]:
    sub = df[[col_a, col_b]].dropna()
    sub = sub[(sub[col_a] != "Unknown") & (sub[col_b] != "Unknown")]
    ct = pd.crosstab(sub[col_a], sub[col_b])
    if ct.shape[0] < 2 or ct.shape[1] < 2:
        return {"test": title, "valid": False, "reason": "Insufficient category levels in current filter."}

    chi2, p_val, dof, expected = stats.chi2_contingency(ct)
    n = float(ct.values.sum())
    min_dim = min(ct.shape[0] - 1, ct.shape[1] - 1)
    cramers_v = math.sqrt(chi2 / (n * min_dim)) if (n > 0 and min_dim > 0) else 0.0
    low_expected_cells = int((expected < 5).sum())
    total_cells = int(expected.size)

    if cramers_v < 0.05:
        strength = "Negligible"
    elif cramers_v < 0.15:
        strength = "Weak"
    elif cramers_v < 0.25:
        strength = "Moderate"
    else:
        strength = "Strong"

    sig_text = (
        f"Reject H0 (p < 0.001): statistically significant association ({strength.lower()} effect size, V = {cramers_v:.4f})."
        if p_val < 0.001
        else (
            f"Reject H0 (p = {p_val:.4f}): statistically significant association (V = {cramers_v:.4f})."
            if p_val < 0.05
            else f"Fail to reject H0 (p = {p_val:.4f}): no statistically significant association."
        )
    )

    return {
        "test": title,
        "valid": True,
        "n": int(n),
        "chi2_statistic": round(float(chi2), 2),
        "degrees_of_freedom": int(dof),
        "p_value": float(p_val),
        "p_value_display": "< 0.0001" if p_val < 0.0001 else f"{p_val:.4f}",
        "cramers_v": round(cramers_v, 4),
        "effect_strength": strength,
        "min_expected_freq": round(float(expected.min()), 2),
        "cells_below_5_expected": f"{low_expected_cells}/{total_cells}",
        "null_hypothesis": f"{col_a} and {col_b} are statistically independent.",
        "alternative_hypothesis": f"{col_a} and {col_b} are associated.",
        "interpretation": sig_text + " Note: with large sample sizes, small effect sizes can yield very small p-values; Cramér's V quantifies practical magnitude.",
    }


def get_statistical_analysis(filters: FilterParams, cfg: Settings = settings) -> dict[str, Any]:
    where_sql, params = build_collision_where(filters, alias="c")

    with get_connection(cfg) as con:
        # Collision-grain analytical sample/frame (1 row per collision_index; all numeric & test columns)
        col_df = con.execute(
            f"""
            SELECT
                c.collision_severity,
                c.severity_label,
                c.number_of_vehicles,
                c.number_of_casualties,
                c.speed_limit_clean,
                c.hour,
                a.avg_casualty_age,
                a.avg_vehicle_age,
                a.avg_driver_age,
                c.urban_rural_label,
                c.light_label,
                c.weather_label,
                c.road_surface_label,
                CASE WHEN c.is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type
            FROM collisions c
            JOIN collision_agg a ON c.collision_index = a.collision_index
            WHERE {where_sql}
            """,
            params,
        ).fetchdf()

        cas_ages = con.execute(
            f"""
            SELECT cas.age_clean
            FROM casualties cas
            JOIN collisions c ON cas.collision_index = c.collision_index
            WHERE {where_sql} AND cas.age_clean IS NOT NULL
            """,
            params,
        ).fetchdf()["age_clean"]

        veh_ages = con.execute(
            f"""
            SELECT v.vehicle_age_clean
            FROM vehicles v
            JOIN collisions c ON v.collision_index = c.collision_index
            WHERE {where_sql} AND v.vehicle_age_clean IS NOT NULL
            """,
            params,
        ).fetchdf()["vehicle_age_clean"]

    if col_df.empty:
        return {"empty": True, "descriptive": [], "correlation": {}, "chi_square": [], "scatter_pairs": {}}

    # 1. Descriptive Statistics
    descriptive = [
        _describe_series(col_df["number_of_vehicles"], "Vehicles per collision", "vehicles", "collision"),
        _describe_series(col_df["number_of_casualties"], "Casualties per collision", "casualties", "collision"),
        _describe_series(col_df["speed_limit_clean"], "Posted speed limit", "mph", "collision"),
        _describe_series(col_df["hour"], "Collision hour", "hour (0-23)", "collision"),
        _describe_series(cas_ages, "Casualty age", "years", "casualty"),
        _describe_series(veh_ages, "Vehicle age", "years", "vehicle"),
        _describe_series(col_df["avg_driver_age"], "Mean driver age per collision", "years", "collision (1:1 agg)"),
    ]

    # 2. Pearson & Spearman Correlation Matrices on genuine continuous/ordinal-count collision-grain metrics
    corr_cols = {
        "number_of_vehicles": "Vehicles Involved",
        "number_of_casualties": "Casualties",
        "speed_limit_clean": "Speed Limit (mph)",
        "hour": "Hour of Day",
        "avg_casualty_age": "Mean Casualty Age",
        "avg_driver_age": "Mean Driver Age",
        "avg_vehicle_age": "Mean Vehicle Age",
    }
    num_df = col_df[list(corr_cols.keys())].rename(columns=corr_cols)
    pearson_df = num_df.corr(method="pearson")
    spearman_df = num_df.corr(method="spearman")

    labels = list(corr_cols.values())
    pearson_cells = [
        [j, i, _safe_float(pearson_df.iloc[i, j], 3)]
        for i in range(len(labels))
        for j in range(len(labels))
    ]
    spearman_cells = [
        [j, i, _safe_float(spearman_df.iloc[i, j], 3)]
        for i in range(len(labels))
        for j in range(len(labels))
    ]

    # 3. Scatter Plots (deterministic sample <= 1500 points + exact linear fit & Pearson r over full filtered data)
    scatter_pairs: dict[str, Any] = {}
    pair_specs = [
        ("driver_vs_vehicle_age", "avg_driver_age", "avg_vehicle_age", "Mean Driver Age (years)", "Mean Vehicle Age (years)"),
        ("speed_vs_casualties", "speed_limit_clean", "number_of_casualties", "Posted Speed Limit (mph)", "Casualties per Collision"),
    ]
    for key, x_col, y_col, x_label, y_label in pair_specs:
        pair_df = col_df[[x_col, y_col, "severity_label"]].dropna()
        if len(pair_df) >= 10:
            r_val, p_val = stats.pearsonr(pair_df[x_col], pair_df[y_col])
            rho_val, rho_p = stats.spearmanr(pair_df[x_col], pair_df[y_col])
            slope, intercept = np.polyfit(pair_df[x_col], pair_df[y_col], 1)
            sample = pair_df.sample(n=min(1200, len(pair_df)), random_state=42)
            # For discrete x like speed_limit, add tiny deterministic jitter for visibility only in scatter display? No, keep true values + point opacity or binned stats!
            x_min, x_max = float(pair_df[x_col].min()), float(pair_df[x_col].max())
            scatter_pairs[key] = {
                "x_label": x_label,
                "y_label": y_label,
                "n": int(len(pair_df)),
                "pearson_r": round(float(r_val), 4),
                "pearson_p": float(p_val),
                "spearman_rho": round(float(rho_val), 4),
                "trendline": [
                    [round(x_min, 2), round(float(slope * x_min + intercept), 3)],
                    [round(x_max, 2), round(float(slope * x_max + intercept), 3)],
                ],
                "points": [
                    [round(float(row[0]), 2), round(float(row[1]), 2), row[2]]
                    for row in sample.itertuples(index=False, name=None)
                ],
            }

    # 4. Chi-square categorical association tests (collision grain)
    col_df["speed_band"] = col_df["speed_limit_clean"].apply(lambda v: f"{int(v)} mph" if pd.notna(v) else "Unknown")
    chi_tests = [
        _chi_square_test(col_df, "severity_label", "urban_rural_label", "Collision Severity vs Urban/Rural Area"),
        _chi_square_test(col_df, "severity_label", "light_label", "Collision Severity vs Lighting Condition"),
        _chi_square_test(col_df, "severity_label", "speed_band", "Collision Severity vs Speed Limit"),
        _chi_square_test(col_df, "severity_label", "weather_label", "Collision Severity vs Weather Condition"),
        _chi_square_test(col_df, "severity_label", "road_surface_label", "Collision Severity vs Road Surface"),
        _chi_square_test(col_df, "severity_label", "day_type", "Collision Severity vs Weekday/Weekend"),
    ]

    return {
        "empty": False,
        "grain": "collision (with 1:1 aggregated casualty/vehicle metrics) + table-specific ages",
        "descriptive": descriptive,
        "correlation": {
            "labels": labels,
            "pearson_cells": pearson_cells,
            "spearman_cells": spearman_cells,
            "note": "Correlations are computed exclusively on continuous/count variables at collision grain; nominal categories are evaluated via Chi-square & Cramér's V instead of arbitrary numeric encoding.",
        },
        "scatter_pairs": scatter_pairs,
        "chi_square": chi_tests,
    }
