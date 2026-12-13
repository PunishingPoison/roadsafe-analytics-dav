"""FastAPI entry point and REST endpoints for RoadSafe Analytics."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import duckdb
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, ORJSONResponse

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
from app.processing.pipeline import load_pipeline_report, run_pipeline
from app.schemas.models import (
    DataStatusResponse,
    DatasetFileStatus,
    FilterParams,
    HealthResponse,
    IngestResponse,
)
from app.services.exports import export_filtered_dataset, generate_exports, list_exports


app = FastAPI(
    title="RoadSafe Analytics API",
    description="Local analytical backend for UK DfT STATS19 Road Safety Data (2021-2025)",
    version="1.0.0",
    default_response_class=ORJSONResponse,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def parse_filters(
    year: Optional[int] = Query(None, ge=2000, le=2030),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    severity: Optional[int] = Query(None, ge=1, le=3),
    region: Optional[str] = Query(None),
    police_force: Optional[str] = Query(None),
    weather: Optional[str] = Query(None),
    road_surface: Optional[str] = Query(None),
    urban_rural: Optional[str] = Query(None),
    vehicle_type: Optional[str] = Query(None),
) -> FilterParams:
    return FilterParams(
        year=year,
        date_from=date_from,
        date_to=date_to,
        severity=severity,
        region=region,
        police_force=police_force,
        weather=weather,
        road_surface=road_surface,
        urban_rural=urban_rural,
        vehicle_type=vehicle_type,
    )


def _require_processed() -> None:
    if not settings.duckdb_path.exists():
        raise HTTPException(
            status_code=409,
            detail="Processed analytical database not built yet. Call POST /api/data/process first.",
        )


def _build_dataset_statuses(report: Optional[dict]) -> list[DatasetFileStatus]:
    statuses: list[DatasetFileStatus] = []
    for key in ("collisions", "casualties", "vehicles"):
        p = settings.resolve_raw_file(key)
        raw_prof = (report or {}).get("raw_profiles", {}).get(key, {})
        clean_prof = (report or {}).get("clean_profiles", {}).get(key, {})
        statuses.append(
            DatasetFileStatus(
                key=key,
                filename=p.name if p else getattr(settings, f"{key}_file"),
                found=bool(p and p.exists()),
                size_mb=round(p.stat().st_size / (1024 * 1024), 2) if p and p.exists() else 0.0,
                raw_rows=raw_prof.get("row_count"),
                raw_cols=raw_prof.get("column_count"),
                clean_rows=clean_prof.get("row_count"),
                clean_cols=clean_prof.get("column_count"),
            )
        )
    return statuses


@app.get("/api/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    parquet_ok = all(
        (settings.processed_dir / f).exists()
        for f in ("collisions_clean.parquet", "casualties_clean.parquet", "vehicles_clean.parquet")
    )
    return HealthResponse(
        status="ok",
        database_ready=settings.duckdb_path.exists(),
        parquet_ready=parquet_ok,
        duckdb_version=duckdb.__version__,
    )


@app.get("/api/data/status", response_model=DataStatusResponse)
def data_status() -> DataStatusResponse:
    report = load_pipeline_report(settings)
    datasets = _build_dataset_statuses(report)
    all_found = all(d.found for d in datasets)
    processed = bool(report and settings.duckdb_path.exists())
    return DataStatusResponse(
        ready=all_found,
        processed=processed,
        study_period=report.get("study_period", "2021-2025") if report else "2021-2025",
        datasets=datasets,
        last_processed_at=report.get("processed_at") if report else None,
        pipeline_duration_sec=report.get("duration_sec") if report else None,
        filter_options=get_filter_options(settings) if processed else {},
    )


@app.post("/api/data/ingest", response_model=IngestResponse)
@app.post("/api/data/process", response_model=IngestResponse)
def process_data() -> IngestResponse:
    try:
        report = run_pipeline(settings)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {exc}") from exc

    datasets = _build_dataset_statuses(report)
    return IngestResponse(
        status="completed",
        duration_sec=report["duration_sec"],
        message="Raw STATS19 CSVs ingested, validated, cleaned, and persisted to DuckDB + Parquet.",
        datasets=datasets,
        warnings=report.get("warnings", []),
    )


@app.get("/api/data/quality")
def data_quality_report():
    report = load_pipeline_report(settings)
    if not report:
        raise HTTPException(status_code=404, detail="Pipeline report not generated yet. Process datasets first.")
    return report


@app.get("/api/overview/kpis")
def overview_kpis(filters: FilterParams = Depends(parse_filters)):
    _require_processed()
    return get_overview_kpis(filters, settings)


@app.get("/api/analytics/temporal")
def analytics_temporal(filters: FilterParams = Depends(parse_filters)):
    _require_processed()
    return get_temporal_analysis(filters, settings)


@app.get("/api/analytics/severity")
@app.get("/api/analytics/casualties")
def analytics_severity(filters: FilterParams = Depends(parse_filters)):
    _require_processed()
    return get_severity_and_casualties(filters, settings)


@app.get("/api/analytics/environment")
@app.get("/api/analytics/vehicles")
def analytics_environment(filters: FilterParams = Depends(parse_filters)):
    _require_processed()
    return get_environmental_and_vehicles(filters, settings)


@app.get("/api/analytics/geographic")
def analytics_geographic(
    filters: FilterParams = Depends(parse_filters),
    min_lat: Optional[float] = Query(None),
    max_lat: Optional[float] = Query(None),
    min_lng: Optional[float] = Query(None),
    max_lng: Optional[float] = Query(None),
    zoom: int = Query(6, ge=1, le=18),
    limit: int = Query(600, ge=50, le=2000),
):
    _require_processed()
    return get_geographic_intelligence(
        filters=filters,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lng=min_lng,
        max_lng=max_lng,
        zoom=zoom,
        marker_limit=limit,
        cfg=settings,
    )


@app.get("/api/analytics/statistics")
@app.get("/api/analytics/correlation")
def analytics_statistics(filters: FilterParams = Depends(parse_filters)):
    _require_processed()
    return get_statistical_analysis(filters, settings)


@app.get("/api/explorer/records")
def explorer_records(
    dataset: str = Query("collisions", pattern="^(collisions|casualties|vehicles)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=5, le=100),
    search: Optional[str] = Query(None),
    sort_by: Optional[str] = Query(None),
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    filters: FilterParams = Depends(parse_filters),
):
    _require_processed()
    return get_explorer_records(dataset, page, page_size, search, sort_by, sort_dir, filters, settings)


@app.get("/api/exports/list")
def exports_list():
    return list_exports(settings)


@app.post("/api/exports/generate")
def exports_generate():
    _require_processed()
    return generate_exports(settings)


@app.get("/api/exports/filtered")
def download_filtered(
    dataset: str = Query("collisions", pattern="^(collisions|casualties|vehicles)$"),
    fmt: str = Query("csv", pattern="^(csv|parquet)$"),
    filters: FilterParams = Depends(parse_filters),
):
    _require_processed()
    out_path = export_filtered_dataset(dataset, fmt, filters, settings)
    media = "application/octet-stream" if fmt == "parquet" else "text/csv"
    return FileResponse(path=out_path, filename=out_path.name, media_type=media)


@app.get("/api/exports/download/{filename}")
def download_export(filename: str):
    safe_name = Path(filename).name
    for base in (settings.exports_dir, settings.processed_dir):
        candidate = base / safe_name
        if candidate.exists() and candidate.is_file():
            media = "application/zip" if safe_name.endswith(".zip") else (
                "application/octet-stream" if safe_name.endswith(".parquet") else "text/csv"
            )
            return FileResponse(path=candidate, filename=safe_name, media_type=media)
    raise HTTPException(status_code=404, detail=f"Export file '{safe_name}' not found. Generate exports first.")
