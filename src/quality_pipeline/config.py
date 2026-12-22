"""Settings, all read from environment variables."""

import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

SOURCE_SHA256 = "dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e"


@dataclass(frozen=True)
class Settings:
    project_dir: Path = field(default_factory=lambda: Path(os.environ.get("PROJECT_DIR", ".")))
    start_date: date = field(
        default_factory=lambda: date.fromisoformat(os.environ.get("PIPELINE_START_DATE", "2026-10-01"))
    )
    units_per_day: int = field(default_factory=lambda: int(os.environ.get("PIPELINE_UNITS_PER_DAY", "100")))
    max_reject_rate: float = 0.05

    @property
    def source_file(self) -> Path:
        return self.project_dir / "data" / "source" / "ai4i2020.csv"

    @property
    def landing_dir(self) -> Path:
        return self.project_dir / "data" / "landing"

    @property
    def report_dir(self) -> Path:
        return self.project_dir / "reports"


def connection_args() -> dict:
    return {
        "host": os.environ["WAREHOUSE_HOST"],
        "port": os.environ["WAREHOUSE_PORT"],
        "dbname": os.environ["WAREHOUSE_DB"],
        "user": os.environ["WAREHOUSE_USER"],
        "password": os.environ["WAREHOUSE_PASSWORD"],
    }
