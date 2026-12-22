"""Load validated batches into Postgres. Loading a day twice gives the same result."""

import csv
from datetime import date
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from .extract import FEEDS
from .validate import Result, validate


class BatchRejected(Exception):
    """Too many bad rows, so none of the batch was loaded."""


def create_tables(conn: psycopg.Connection) -> None:
    conn.execute(Path(__file__).with_name("schema.sql").read_text())


def loaded_dates(conn: psycopg.Connection) -> set[date]:
    return {d for (d,) in conn.execute("SELECT batch_date FROM ops.batch_log WHERE status = 'loaded'")}


def read_feed(folder: Path, feed: str) -> list[dict]:
    path = folder / f"{feed}.csv"
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = set(FEEDS[feed].values()) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} is missing columns: {sorted(missing)}")
        return list(reader)


def _copy(conn: psycopg.Connection, table: str, batch_date: date, rows: list[dict]) -> None:
    if not rows:
        return
    columns = list(rows[0])
    with conn.cursor().copy(f"COPY raw.{table} (batch_date, {', '.join(columns)}) FROM STDIN") as copy:
        for row in rows:
            copy.write_row([batch_date, *(row[c] for c in columns)])


def load_batch(conn: psycopg.Connection, folder: Path, batch_date: date, max_reject_rate: float) -> Result:
    result = validate(read_feed(folder, "sensor_readings"), read_feed(folder, "production_records"))
    if not result.units_seen:
        raise ValueError(f"{folder} contains no rows")
    accepted = result.reject_rate <= max_reject_rate

    # One transaction per day: either the whole batch is replaced or nothing changes.
    with conn.transaction():
        conn.execute("DELETE FROM ops.quarantine WHERE batch_date = %s", [batch_date])
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO ops.quarantine (batch_date, feed, unit_id, reasons, row_data)"
                " VALUES (%s, %s, %s, %s, %s)",
                [(batch_date, r.feed, r.unit_id, r.reasons, Jsonb(r.row)) for r in result.rejected],
            )
        for table in FEEDS:
            conn.execute(f"DELETE FROM raw.{table} WHERE batch_date = %s", [batch_date])
        if accepted:
            _copy(conn, "sensor_readings", batch_date, result.sensors)
            _copy(conn, "production_records", batch_date, result.production)
        conn.execute(
            "INSERT INTO ops.batch_log (batch_date, status, units_seen, units_loaded, rows_rejected)"
            " VALUES (%s, %s, %s, %s, %s)"
            " ON CONFLICT (batch_date) DO UPDATE SET status = EXCLUDED.status,"
            " units_seen = EXCLUDED.units_seen, units_loaded = EXCLUDED.units_loaded,"
            " rows_rejected = EXCLUDED.rows_rejected, finished_at = now()",
            [
                batch_date,
                "loaded" if accepted else "rejected",
                result.units_seen,
                len(result.sensors) if accepted else 0,
                len(result.rejected),
            ],
        )
    if not accepted:
        raise BatchRejected(
            f"{batch_date}: {result.reject_rate:.1%} of units failed validation"
            f" (limit {max_reject_rate:.0%}). See ops.quarantine."
        )
    return result
