"""Integration tests against real Postgres and the real source file."""

import csv
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

import pytest

from quality_pipeline.__main__ import pending_dates
from quality_pipeline.config import Settings
from quality_pipeline.extract import available_dates, read_source, write_landing_files
from quality_pipeline.load import BatchRejected, load_batch

DAY = date(2026, 10, 1)
FAR_FUTURE = date(2099, 1, 1)


@dataclass(frozen=True)
class TempSettings(Settings):
    landing: Path | None = None

    @property
    def landing_dir(self):
        return self.landing


@pytest.fixture
def settings(tmp_path):
    return TempSettings(start_date=DAY, units_per_day=100, landing=tmp_path)


@pytest.fixture
def rows(settings):
    return read_source(settings.source_file)


def count(conn, table):
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def corrupt(folder, how_many):
    path = folder / "sensor_readings.csv"
    with path.open(newline="") as f:
        data = list(csv.reader(f))
    for row in data[1 : how_many + 1]:
        row[1] = "-999"
    with path.open("w", newline="") as f:
        csv.writer(f).writerows(data)


def test_batches_cover_every_unit(rows, settings):
    days = available_dates(len(rows), settings, FAR_FUTURE)
    assert len(days) == 100
    assert available_dates(len(rows), settings, DAY + timedelta(days=2)) == days[:3]


def test_last_partial_day_is_not_dropped(rows, settings):
    assert len(available_dates(len(rows), replace(settings, units_per_day=300), FAR_FUTURE)) == 34


def test_loading_twice_does_not_duplicate(conn, rows, settings):
    folder = write_landing_files(rows, DAY, settings)
    load_batch(conn, folder, DAY, 0.05)
    load_batch(conn, folder, DAY, 0.05)
    assert count(conn, "raw.sensor_readings") == 100
    assert count(conn, "raw.production_records") == 100
    assert count(conn, "ops.batch_log") == 1


def test_few_bad_rows_are_quarantined(conn, rows, settings):
    folder = write_landing_files(rows, DAY, settings)
    corrupt(folder, 3)
    load_batch(conn, folder, DAY, 0.05)
    assert count(conn, "raw.sensor_readings") == 97
    # Three bad sensor rows, plus their three production rows with no partner.
    assert count(conn, "ops.quarantine") == 6


def test_many_bad_rows_stop_the_batch_and_it_stays_pending(conn, rows, settings):
    folder = write_landing_files(rows, DAY, settings)
    corrupt(folder, 10)
    with pytest.raises(BatchRejected):
        load_batch(conn, folder, DAY, 0.05)
    assert count(conn, "raw.sensor_readings") == 0
    assert conn.execute("SELECT status FROM ops.batch_log").fetchone() == ("rejected",)
    assert pending_dates(conn, len(rows), settings, DAY, None) == [DAY]


def test_only_missing_days_are_pending(conn, rows, settings):
    load_batch(conn, write_landing_files(rows, DAY, settings), DAY, 0.05)
    through = DAY + timedelta(days=2)
    assert pending_dates(conn, len(rows), settings, through, None) == [DAY + timedelta(days=1), through]
    assert pending_dates(conn, len(rows), settings, through, DAY)[0] == DAY
