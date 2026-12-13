"""Generate static JSON snapshots from the processed DuckDB database for Netlify static hosting.

Exports real computed STATS19 metrics into frontend/public/static-api/ so the Next.js
frontend works seamlessly both locally (against FastAPI) and statically on Netlify.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.analytics.queries import (
    get_environmental_and_vehicles,
    get_explorer_records,
    get_geographic_intelligence,
    get_overview_kpis,
    get_severity_and_casualties,
    get_temporal_analysis,
)
from app.analytics.statistics import get_statistical_analysis
from app.config import settings
from app.database.db import get_filter_options
from app.processing.pipeline import load_pipeline_report
from app.schemas.models import FilterParams

OUT_DIR = ROOT_DIR / "frontend" / "public" / "static-api"


def _write_json(rel_path: str, payload: Any) -> None:
    target = OUT_DIR / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, separators=(",", ":"), default=str), encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = load_pipeline_report(settings)
    if not report or not settings.duckdb_path.exists():
        raise RuntimeError("Processed DuckDB not found. Run backend pipeline first.")

    # 1. Data status & quality report
    datasets = []
    for key in ("collisions", "casualties", "vehicles"):
        raw_p = report["raw_profiles"][key]
        cln_p = report["clean_profiles"][key]
        src = report["source_files"][key]
        datasets.append(
            {
                "key": key,
                "filename": src["filename"],
                "found": True,
                "size_mb": src["size_mb"],
                "raw_rows": raw_p["row_count"],
                "raw_cols": raw_p["column_count"],
                "clean_rows": cln_p["row_count"],
                "clean_cols": cln_p["column_count"],
            }
        )

    _write_json(
        "data-status.json",
        {
            "ready": True,
            "processed": True,
            "study_period": report["study_period"],
            "datasets": datasets,
            "last_processed_at": report["processed_at"],
            "pipeline_duration_sec": report["duration_sec"],
            "filter_options": get_filter_options(settings),
        },
    )
    _write_json("data-quality.json", report)

    # 2. All-years + per-year analytical endpoints
    scopes: list[tuple[str, FilterParams]] = [("all", FilterParams())] + [
        (str(y), FilterParams(year=y)) for y in report.get("years", [2021, 2022, 2023, 2024, 2025])
    ]

    for tag, flt in scopes:
        _write_json(f"overview-{tag}.json", get_overview_kpis(flt, settings))
        _write_json(f"temporal-{tag}.json", get_temporal_analysis(flt, settings))
        _write_json(f"severity-{tag}.json", get_severity_and_casualties(flt, settings))
        _write_json(f"environment-{tag}.json", get_environmental_and_vehicles(flt, settings))
        _write_json(f"geographic-{tag}.json", get_geographic_intelligence(flt, zoom=6, marker_limit=500, cfg=settings))
        _write_json(f"statistics-{tag}.json", get_statistical_analysis(flt, settings))

    # 3. Representative real explorer samples (250 rows each) for static preview
    for ds in ("collisions", "casualties", "vehicles"):
        _write_json(
            f"explorer-{ds}.json",
            get_explorer_records(ds, page=1, page_size=100, search=None, sort_by=None, sort_dir="asc", filters=FilterParams(), cfg=settings),
        )

    _write_json("exports-list.json", {"exports": [], "parquet_files": []})
    total_kb = sum(p.stat().st_size for p in OUT_DIR.rglob("*.json")) / 1024.0
    print(f"Generated static API snapshots in {OUT_DIR} ({total_kb:.1f} KB total)")


if __name__ == "__main__":
    main()
