# Architecture

- **Frontend (`frontend/`)**: Next.js 15 App Router + TypeScript + Tailwind CSS (light-first Swiss-editorial analytical design) + Apache ECharts + React-Leaflet.
- **Backend (`backend/`)**: FastAPI + DuckDB + PyArrow + Pandas + SciPy/Statsmodels.
- **Data Storage (`data/`)**: Local CSVs -> ZSTD Parquet (`data/processed/`) + `data/database/roadsafe.duckdb` + Power BI CSV/ZIP exports (`data/exports/`).
