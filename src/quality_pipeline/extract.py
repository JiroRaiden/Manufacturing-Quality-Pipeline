"""Simulate two plant systems dropping one file each per production day.

AI4I 2020 is a single static file with no timestamps. Units are assigned to
production days in their original order, and each day's columns are split into
a sensor feed and a production feed. No values are changed or invented.
"""

import csv
import hashlib
from datetime import date, timedelta
from pathlib import Path

from .config import SOURCE_SHA256, Settings

SENSOR_COLUMNS = {
    "UDI": "unit_id",
    "Air temperature [K]": "air_temperature_k",
    "Process temperature [K]": "process_temperature_k",
    "Rotational speed [rpm]": "rotational_speed_rpm",
    "Torque [Nm]": "torque_nm",
    "Tool wear [min]": "tool_wear_min",
}
PRODUCTION_COLUMNS = {
    "UDI": "unit_id",
    "Product ID": "product_id",
    "Type": "product_grade",
    "Machine failure": "machine_failure",
    "TWF": "twf",
    "HDF": "hdf",
    "PWF": "pwf",
    "OSF": "osf",
    "RNF": "rnf",
}
FEEDS = {"sensor_readings": SENSOR_COLUMNS, "production_records": PRODUCTION_COLUMNS}


def read_source(path: Path) -> list[dict]:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        raise ValueError(f"{path} is not the expected AI4I 2020 file (sha256 {digest})")
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def available_dates(row_count: int, settings: Settings, through: date) -> list[date]:
    """Production days that have source data, up to and including `through`."""
    total_days = -(-row_count // settings.units_per_day)
    days = (settings.start_date + timedelta(days=i) for i in range(total_days))
    return [d for d in days if d <= through]


def write_landing_files(rows: list[dict], batch_date: date, settings: Settings) -> Path:
    first = (batch_date - settings.start_date).days * settings.units_per_day
    batch = rows[first : first + settings.units_per_day]
    folder = settings.landing_dir / batch_date.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    for feed, columns in FEEDS.items():
        # Write then rename, so a reader never sees a half-written file.
        tmp = folder / f"{feed}.csv.tmp"
        with tmp.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(columns.values())
            writer.writerows([row[source] for source in columns] for row in batch)
        tmp.replace(folder / f"{feed}.csv")
    return folder
