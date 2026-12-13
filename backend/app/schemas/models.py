"""Pydantic API request/response models."""

from typing import Any, Optional
from pydantic import BaseModel, Field


class FilterParams(BaseModel):
    year: Optional[int] = Field(None, ge=2000, le=2030)
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    severity: Optional[int] = Field(None, ge=1, le=3)
    region: Optional[str] = None
    police_force: Optional[str] = None
    weather: Optional[str] = None
    road_surface: Optional[str] = None
    urban_rural: Optional[str] = None
    vehicle_type: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    database_ready: bool
    parquet_ready: bool
    duckdb_version: str


class DatasetFileStatus(BaseModel):
    key: str
    filename: str
    found: bool
    size_mb: float
    raw_rows: Optional[int] = None
    raw_cols: Optional[int] = None
    clean_rows: Optional[int] = None
    clean_cols: Optional[int] = None


class DataStatusResponse(BaseModel):
    ready: bool
    processed: bool
    study_period: str
    datasets: list[DatasetFileStatus]
    last_processed_at: Optional[str] = None
    pipeline_duration_sec: Optional[float] = None
    filter_options: dict[str, list[Any]] = Field(default_factory=dict)


class IngestResponse(BaseModel):
    status: str
    duration_sec: float
    message: str
    datasets: list[DatasetFileStatus]
    warnings: list[str] = Field(default_factory=list)


class ExplorerResponse(BaseModel):
    dataset: str
    grain: str
    total_matching: int
    page: int
    page_size: int
    columns: list[str]
    rows: list[dict[str, Any]]
