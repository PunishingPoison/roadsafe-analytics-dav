"""Configuration and path discovery for RoadSafe Analytics."""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or defaults."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    frontend_port: int = 3000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    collisions_file: str = "dft-road-casualty-statistics-collision-last-5-years.csv"
    casualties_file: str = "dft-road-casualty-statistics-casualty-last-5-years.csv"
    vehicles_file: str = "dft-road-casualty-statistics-vehicle-last-5-years.csv"

    data_dir: Path = ROOT_DIR / "data"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def database_dir(self) -> Path:
        return self.data_dir / "database"

    @property
    def duckdb_path(self) -> Path:
        return self.database_dir / "roadsafe.duckdb"

    def ensure_dirs(self) -> None:
        for d in (self.raw_dir, self.processed_dir, self.exports_dir, self.database_dir):
            d.mkdir(parents=True, exist_ok=True)

    def resolve_raw_file(self, key: str) -> Optional[Path]:
        """Resolve raw CSV from data/raw/ first, then fallback to project root."""
        candidates_map = {
            "collisions": [self.collisions_file, "collisions.csv"],
            "casualties": [self.casualties_file, "casualties.csv"],
            "vehicles": [self.vehicles_file, "vehicles.csv"],
        }
        filenames = candidates_map[key]
        for base in (self.raw_dir, ROOT_DIR):
            for name in filenames:
                p = base / name
                if p.exists() and p.is_file():
                    return p
        return None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
settings.ensure_dirs()
