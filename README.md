# RoadSafe Analytics — UK STATS19 Road Accident Analysis & Risk Intelligence Platform

**Course:** Data Analysis and Visualization (`24AM5PCDAV`) — B.M.S. College of Engineering (Dept. of Machine Learning)  
**Study Period:** 2021–2025 (Official UK Department for Transport STATS19 Open Data)

## Overview
RoadSafe Analytics is a locally hosted, end-to-end data analytics and visualization web platform that guides analysts and academic evaluators cleanly through the full data lifecycle:
1. **Data Fetching & Quality Audit** (`/data-quality`)
2. **Preprocessing, Cleaning & Feature Engineering** (`/preprocessing`)
3. **Executive Overview** (`/overview`)
4. **Temporal Trends** (`/temporal`)
5. **Severity & Casualty Distributions** (`/severity`)
6. **Environmental & Vehicle Analysis** (`/environmental`)
7. **Geographic Intelligence (Leaflet GIS)** (`/geography`)
8. **Statistical Analysis (Descriptive, Correlation, Chi-Square)** (`/statistics`)
9. **Server-Side Data Explorer & Power BI Exports** (`/explorer`)
10. **Conclusion, Gestalt Principles & Academic AAT Compliance** (`/documentation`)

## Technology Stack
- **Frontend:** Next.js (App Router, TypeScript), Tailwind CSS, Apache ECharts, Leaflet + React-Leaflet, Lucide icons.
- **Backend:** Python, FastAPI, DuckDB, PyArrow (Parquet), Pandas, NumPy, SciPy, Statsmodels.
- **Storage:** Local CSVs -> cleaned ZSTD Parquet + `data/database/roadsafe.duckdb`.

## Critical Analytical Safeguards
- **One-to-Many Grain Isolation:** `collisions` (`513,801`), `casualties` (`652,821`), and `vehicles` (`937,265`) are never joined flat before counting incidents. A verified 1:1 `collision_agg` summary guarantees collision totals are never inflated.
- **Honest STATS19 `-1` Sentinel Handling:** Categorical `-1` codes are preserved as `Unknown`, while numeric `-1` sentinels and corrupted vehicle ages (`> 125`, e.g. `2023`) are mapped to `NULL` in `*_clean` fields without discarding valid collision rows.
- **Bounded GIS Rendering:** Out-of-bounds or null coordinates (`53` rows) are excluded from Leaflet maps, and spatial requests are viewport-bounded and zoom-clustered.

## Setup & Local Execution
1. Install backend packages:
   ```powershell
   cd backend
   pip install -r requirements.txt
   ```
2. Install frontend packages:
   ```powershell
   cd frontend
   npm install
   ```
3. Run the ingestion pipeline (optional — auto-triggered from UI Stage 01):
   ```powershell
   cd backend
   python -c "from app.processing.pipeline import run_pipeline; print(run_pipeline()['integrity'])"
   ```
4. Launch both servers via `start.bat` or manually:
   - Backend: `cd backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
   - Frontend: `cd frontend && npm run dev`
   - Open `http://localhost:3000` (API Docs at `http://127.0.0.1:8000/docs`).

## Testing
```powershell
python -m pytest tests/test_pipeline_and_api.py -v
```
