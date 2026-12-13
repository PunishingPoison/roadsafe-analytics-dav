"""Automated tests for ingestion, cleaning, 1:N grain integrity, statistics, exports, and FastAPI endpoints."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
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
from app.config import Settings
from app.main import app
from app.processing.pipeline import run_pipeline
from app.schemas.models import FilterParams
from app.services.exports import export_filtered_dataset, generate_exports


@pytest.fixture()
def isolated_env(tmp_path: Path):
    """Build an isolated synthetic STATS19 dataset (completely separate from real project CSVs)."""
    data_dir = tmp_path / "data"
    raw_dir = data_dir / "raw"
    raw_dir.mkdir(parents=True)

    # 10 unique collisions + 1 intentional exact duplicate row to verify deduplication
    col_rows = [
        {"collision_index": "C001", "collision_year": 2023, "date": "15/03/2023", "time": "08:30", "day_of_week": 4, "collision_severity": 1, "number_of_vehicles": 2, "number_of_casualties": 3, "latitude": 51.5074, "longitude": -0.1278, "police_force": 1, "weather_conditions": 1, "road_surface_conditions": 1, "light_conditions": 1, "road_type": 6, "speed_limit": 30, "urban_or_rural_area": 1, "junction_detail": 3, "local_authority_ons_district": "E09000001"},
        {"collision_index": "C001", "collision_year": 2023, "date": "15/03/2023", "time": "08:30", "day_of_week": 4, "collision_severity": 1, "number_of_vehicles": 2, "number_of_casualties": 3, "latitude": 51.5074, "longitude": -0.1278, "police_force": 1, "weather_conditions": 1, "road_surface_conditions": 1, "light_conditions": 1, "road_type": 6, "speed_limit": 30, "urban_or_rural_area": 1, "junction_detail": 3, "local_authority_ons_district": "E09000001"},
        {"collision_index": "C002", "collision_year": 2023, "date": "20/07/2023", "time": "17:45", "day_of_week": 5, "collision_severity": 2, "number_of_vehicles": 1, "number_of_casualties": 1, "latitude": 53.4808, "longitude": -2.2426, "police_force": 6, "weather_conditions": 2, "road_surface_conditions": 2, "light_conditions": 1, "road_type": 3, "speed_limit": 60, "urban_or_rural_area": 2, "junction_detail": 0, "local_authority_ons_district": "E08000003"},
        {"collision_index": "C003", "collision_year": 2024, "date": "10/11/2024", "time": "22:15", "day_of_week": 1, "collision_severity": 3, "number_of_vehicles": 2, "number_of_casualties": 2, "latitude": None, "longitude": None, "police_force": 99, "weather_conditions": -1, "road_surface_conditions": -1, "light_conditions": 6, "road_type": 6, "speed_limit": -1, "urban_or_rural_area": 2, "junction_detail": 0, "local_authority_ons_district": "S12000036"},
        {"collision_index": "C004", "collision_year": 2024, "date": "05/01/2024", "time": "12:10", "day_of_week": 6, "collision_severity": 3, "number_of_vehicles": 2, "number_of_casualties": 1, "latitude": 12.0, "longitude": 77.0, "police_force": 20, "weather_conditions": 1, "road_surface_conditions": 1, "light_conditions": 1, "road_type": 1, "speed_limit": 30, "urban_or_rural_area": 1, "junction_detail": 1, "local_authority_ons_district": "E08000025"},
        {"collision_index": "C005", "collision_year": 2025, "date": "14/02/2025", "time": "18:05", "day_of_week": 6, "collision_severity": 2, "number_of_vehicles": 3, "number_of_casualties": 2, "latitude": 55.9533, "longitude": -3.1883, "police_force": 99, "weather_conditions": 2, "road_surface_conditions": 2, "light_conditions": 4, "road_type": 3, "speed_limit": 70, "urban_or_rural_area": 2, "junction_detail": 5, "local_authority_ons_district": "S12000036"},
        {"collision_index": "C006", "collision_year": 2025, "date": "18/06/2025", "time": "09:20", "day_of_week": 4, "collision_severity": 3, "number_of_vehicles": 2, "number_of_casualties": 1, "latitude": 51.4816, "longitude": -3.1791, "police_force": 62, "weather_conditions": 1, "road_surface_conditions": 1, "light_conditions": 1, "road_type": 6, "speed_limit": 20, "urban_or_rural_area": 1, "junction_detail": 6, "local_authority_ons_district": "W06000015"},
        {"collision_index": "C007", "collision_year": 2022, "date": "01/09/2022", "time": "14:00", "day_of_week": 5, "collision_severity": 3, "number_of_vehicles": 1, "number_of_casualties": 1, "latitude": 52.4862, "longitude": -1.8904, "police_force": 20, "weather_conditions": 1, "road_surface_conditions": 1, "light_conditions": 1, "road_type": 6, "speed_limit": 30, "urban_or_rural_area": 1, "junction_detail": 3, "local_authority_ons_district": "E08000025"},
        {"collision_index": "C008", "collision_year": 2021, "date": "25/12/2021", "time": "23:40", "day_of_week": 7, "collision_severity": 1, "number_of_vehicles": 2, "number_of_casualties": 2, "latitude": 53.8008, "longitude": -1.5491, "police_force": 13, "weather_conditions": 7, "road_surface_conditions": 4, "light_conditions": 6, "road_type": 3, "speed_limit": 70, "urban_or_rural_area": 2, "junction_detail": 0, "local_authority_ons_district": "E08000035"},
        {"collision_index": "C009", "collision_year": 2023, "date": "08/04/2023", "time": "11:15", "day_of_week": 7, "collision_severity": 3, "number_of_vehicles": 2, "number_of_casualties": 1, "latitude": 51.4545, "longitude": -2.5879, "police_force": 52, "weather_conditions": 1, "road_surface_conditions": 1, "light_conditions": 1, "road_type": 6, "speed_limit": 30, "urban_or_rural_area": 1, "junction_detail": 3, "local_authority_ons_district": "E06000023"},
        {"collision_index": "C010", "collision_year": 2024, "date": "19/08/2024", "time": "16:30", "day_of_week": 2, "collision_severity": 2, "number_of_vehicles": 2, "number_of_casualties": 2, "latitude": 54.9783, "longitude": -1.6178, "police_force": 10, "weather_conditions": 2, "road_surface_conditions": 2, "light_conditions": 1, "road_type": 6, "speed_limit": 40, "urban_or_rural_area": 1, "junction_detail": 3, "local_authority_ons_district": "E08000021"},
    ]

    # 16 casualties across 10 unique collisions (testing 1:N grain!)
    cas_rows = [
        {"collision_index": "C001", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 32, "casualty_severity": 1, "casualty_type": 9},
        {"collision_index": "C001", "vehicle_reference": 1, "casualty_reference": 2, "casualty_class": 2, "sex_of_casualty": 2, "age_of_casualty": 29, "casualty_severity": 2, "casualty_type": 9},
        {"collision_index": "C001", "vehicle_reference": 2, "casualty_reference": 3, "casualty_class": 3, "sex_of_casualty": 1, "age_of_casualty": -1, "casualty_severity": 3, "casualty_type": 0},
        {"collision_index": "C002", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 41, "casualty_severity": 2, "casualty_type": 5},
        {"collision_index": "C003", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 2, "age_of_casualty": 50, "casualty_severity": 3, "casualty_type": 9},
        {"collision_index": "C003", "vehicle_reference": 2, "casualty_reference": 2, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 22, "casualty_severity": 3, "casualty_type": 1},
        {"collision_index": "C004", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 37, "casualty_severity": 3, "casualty_type": 9},
        {"collision_index": "C005", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 45, "casualty_severity": 2, "casualty_type": 9},
        {"collision_index": "C005", "vehicle_reference": 2, "casualty_reference": 2, "casualty_class": 2, "sex_of_casualty": 2, "age_of_casualty": 43, "casualty_severity": 3, "casualty_type": 9},
        {"collision_index": "C006", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 3, "sex_of_casualty": 2, "age_of_casualty": 18, "casualty_severity": 3, "casualty_type": 0},
        {"collision_index": "C007", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 68, "casualty_severity": 3, "casualty_type": 9},
        {"collision_index": "C008", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 55, "casualty_severity": 1, "casualty_type": 9},
        {"collision_index": "C008", "vehicle_reference": 2, "casualty_reference": 2, "casualty_class": 1, "sex_of_casualty": 2, "age_of_casualty": 52, "casualty_severity": 1, "casualty_type": 9},
        {"collision_index": "C009", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 27, "casualty_severity": 3, "casualty_type": 1},
        {"collision_index": "C010", "vehicle_reference": 1, "casualty_reference": 1, "casualty_class": 1, "sex_of_casualty": 2, "age_of_casualty": 34, "casualty_severity": 2, "casualty_type": 9},
        {"collision_index": "C010", "vehicle_reference": 2, "casualty_reference": 2, "casualty_class": 1, "sex_of_casualty": 1, "age_of_casualty": 39, "casualty_severity": 3, "casualty_type": 19},
    ]

    # 19 vehicles across 10 unique collisions (with corrupted age 2023 and -1 sentinel)
    veh_rows = [
        {"collision_index": "C001", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 19, "sex_of_driver": 1, "age_of_driver": 32, "age_of_vehicle": 6, "engine_capacity_cc": 1598},
        {"collision_index": "C001", "vehicle_reference": 2, "vehicle_type": 19, "vehicle_manoeuvre": 9, "sex_of_driver": 1, "age_of_driver": 44, "age_of_vehicle": 2023, "engine_capacity_cc": 1995},
        {"collision_index": "C002", "vehicle_reference": 1, "vehicle_type": 5, "vehicle_manoeuvre": 16, "sex_of_driver": 1, "age_of_driver": 41, "age_of_vehicle": 4, "engine_capacity_cc": 650},
        {"collision_index": "C003", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 19, "sex_of_driver": 2, "age_of_driver": 50, "age_of_vehicle": -1, "engine_capacity_cc": 1400},
        {"collision_index": "C003", "vehicle_reference": 2, "vehicle_type": 1, "vehicle_manoeuvre": 19, "sex_of_driver": 1, "age_of_driver": 22, "age_of_vehicle": -1, "engine_capacity_cc": -1},
        {"collision_index": "C004", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 4, "sex_of_driver": 1, "age_of_driver": 37, "age_of_vehicle": 8, "engine_capacity_cc": 1800},
        {"collision_index": "C004", "vehicle_reference": 2, "vehicle_type": 9, "vehicle_manoeuvre": 2, "sex_of_driver": -1, "age_of_driver": -1, "age_of_vehicle": 12, "engine_capacity_cc": 1200},
        {"collision_index": "C005", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 19, "sex_of_driver": 1, "age_of_driver": 45, "age_of_vehicle": 5, "engine_capacity_cc": 2000},
        {"collision_index": "C005", "vehicle_reference": 2, "vehicle_type": 21, "vehicle_manoeuvre": 19, "sex_of_driver": 1, "age_of_driver": 51, "age_of_vehicle": 7, "engine_capacity_cc": 12800},
        {"collision_index": "C005", "vehicle_reference": 3, "vehicle_type": 9, "vehicle_manoeuvre": 4, "sex_of_driver": 2, "age_of_driver": 28, "age_of_vehicle": 3, "engine_capacity_cc": 1500},
        {"collision_index": "C006", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 7, "sex_of_driver": 1, "age_of_driver": 30, "age_of_vehicle": 9, "engine_capacity_cc": 1600},
        {"collision_index": "C006", "vehicle_reference": 2, "vehicle_type": 9, "vehicle_manoeuvre": 3, "sex_of_driver": 2, "age_of_driver": 40, "age_of_vehicle": 10, "engine_capacity_cc": 1400},
        {"collision_index": "C007", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 19, "sex_of_driver": 1, "age_of_driver": 68, "age_of_vehicle": 11, "engine_capacity_cc": 1600},
        {"collision_index": "C008", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 19, "sex_of_driver": 1, "age_of_driver": 55, "age_of_vehicle": 14, "engine_capacity_cc": 2200},
        {"collision_index": "C008", "vehicle_reference": 2, "vehicle_type": 9, "vehicle_manoeuvre": 19, "sex_of_driver": 2, "age_of_driver": 52, "age_of_vehicle": 6, "engine_capacity_cc": 1800},
        {"collision_index": "C009", "vehicle_reference": 1, "vehicle_type": 1, "vehicle_manoeuvre": 19, "sex_of_driver": 1, "age_of_driver": 27, "age_of_vehicle": 2, "engine_capacity_cc": -1},
        {"collision_index": "C009", "vehicle_reference": 2, "vehicle_type": 9, "vehicle_manoeuvre": 9, "sex_of_driver": 2, "age_of_driver": 33, "age_of_vehicle": 8, "engine_capacity_cc": 1600},
        {"collision_index": "C010", "vehicle_reference": 1, "vehicle_type": 9, "vehicle_manoeuvre": 19, "sex_of_driver": 2, "age_of_driver": 34, "age_of_vehicle": 4, "engine_capacity_cc": 1500},
        {"collision_index": "C010", "vehicle_reference": 2, "vehicle_type": 19, "vehicle_manoeuvre": 5, "sex_of_driver": 1, "age_of_driver": 39, "age_of_vehicle": 7, "engine_capacity_cc": 2000},
    ]

    pd.DataFrame(col_rows).to_csv(raw_dir / "collisions.csv", index=False)
    pd.DataFrame(cas_rows).to_csv(raw_dir / "casualties.csv", index=False)
    pd.DataFrame(veh_rows).to_csv(raw_dir / "vehicles.csv", index=False)

    cfg = Settings(
        data_dir=data_dir,
        collisions_file="collisions.csv",
        casualties_file="casualties.csv",
        vehicles_file="vehicles.csv",
    )
    report = run_pipeline(cfg)
    return cfg, report


def test_pipeline_grain_cleaning_and_coordinates(isolated_env):
    cfg, report = isolated_env

    # Duplicate C001 removed -> 10 unique collisions, 16 casualties, 19 vehicles
    assert report["integrity"]["unique_collision_index"] == 10
    assert report["integrity"]["duplicate_collision_index"] == 1
    assert report["clean_profiles"]["collisions"]["row_count"] == 10
    assert report["clean_profiles"]["casualties"]["row_count"] == 16
    assert report["clean_profiles"]["vehicles"]["row_count"] == 19
    assert report["integrity"]["collision_agg_rows"] == 10
    assert report["integrity"]["orphan_casualties"] == 0
    assert report["integrity"]["orphan_vehicles"] == 0

    # Coordinate checks on raw_collisions (11 rows including duplicate C001): C003 is null, C004 is out of GB bounds -> 9 valid raw
    coords = report["integrity"]["coordinates"]
    assert coords["total"] == 11
    assert coords["valid"] == 9
    assert coords["null"] == 1
    assert coords["out_of_bounds"] == 1

    # Verify Parquet files generated
    for pf in ("collisions_clean.parquet", "casualties_clean.parquet", "vehicles_clean.parquet", "collision_agg.parquet"):
        assert (cfg.processed_dir / pf).exists()


def test_analytical_queries_no_join_inflation(isolated_env):
    cfg, _ = isolated_env
    ov = get_overview_kpis(FilterParams(), cfg)

    # Must match unique collision count (10), NOT 16 casualties or 19 vehicles
    assert ov["kpis"]["total_collisions"] == 10
    assert ov["kpis"]["fatal_collisions"] == 2
    assert ov["kpis"]["total_casualties"] == 16
    assert ov["kpis"]["fatal_casualties"] == 3
    assert ov["kpis"]["total_vehicles"] == 19

    # Filtering by year=2023 -> C001, C002, C009 (3 collisions, 5 casualties)
    ov_2023 = get_overview_kpis(FilterParams(year=2023), cfg)
    assert ov_2023["kpis"]["total_collisions"] == 3
    assert ov_2023["kpis"]["total_casualties"] == 5

    temp = get_temporal_analysis(FilterParams(), cfg)
    assert sum(y["total"] for y in temp["yearly"]) == 10

    sev = get_severity_and_casualties(FilterParams(), cfg)
    assert sum(x["count"] for x in sev["collision_severity"]) == 10
    assert sum(x["count"] for x in sev["casualty_severity"]) == 16

    env = get_environmental_and_vehicles(FilterParams(), cfg)
    assert sum(v["total"] for v in env["vehicle_type"]) == 19

    geo = get_geographic_intelligence(FilterParams(), cfg=cfg)
    assert geo["coordinate_summary"]["valid_mapped"] == 8
    assert geo["coordinate_summary"]["excluded_invalid_coords"] == 2

    exp = get_explorer_records("collisions", 1, 5, None, None, "asc", FilterParams(), cfg)
    assert exp["total_matching"] == 10
    assert len(exp["rows"]) == 5


def test_statistics_and_exports(isolated_env):
    cfg, _ = isolated_env
    st = get_statistical_analysis(FilterParams(), cfg)
    assert st["empty"] is False
    # Corrupted vehicle age 2023 and -1 must be cleaned -> max vehicle age <= 14 in synthetic data
    veh_desc = next(d for d in st["descriptive"] if d["variable"] == "Vehicle age")
    assert veh_desc["max"] <= 14.0

    # Generate Power BI export package
    res = generate_exports(cfg)
    assert any(e["filename"] == "roadsafe_powerbi_package.zip" and e["exists"] for e in res["exports"])
    filtered_pq = export_filtered_dataset("collisions", "parquet", FilterParams(year=2023), cfg)
    assert filtered_pq.exists()
    df_pq = pd.read_parquet(filtered_pq)
    assert len(df_pq) == 3


def test_live_fastapi_endpoints():
    client = TestClient(app)
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    st = client.get("/api/data/status")
    assert st.status_code == 200
    body = st.json()
    assert len(body["datasets"]) == 3
