"""Command line used by the Airflow tasks: python -m quality_pipeline <step>."""

import argparse
import os
from datetime import date

import psycopg

from .config import Settings, connection_args
from .extract import available_dates, read_source, write_landing_files
from .load import BatchRejected, create_tables, load_batch, loaded_dates
from .report import write_report


def pending_dates(conn, row_count: int, settings: Settings, through: date, reprocess_from: date | None):
    """Days not loaded yet, plus any the user asked to load again.

    Working from what is missing, not from the run date alone, means the next
    run catches up by itself after the computer has been off for a few days.
    """
    done = loaded_dates(conn)
    return [
        d
        for d in available_dates(row_count, settings, through)
        if d not in done or (reprocess_from and d >= reprocess_from)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(prog="quality_pipeline")
    parser.add_argument("step", choices=["extract", "load", "report"])
    step = parser.parse_args().step
    settings = Settings()

    with psycopg.connect(**connection_args(), autocommit=True) as conn:
        if step == "report":
            print(write_report(conn, settings.report_dir).read_text(encoding="utf-8"))
            return

        create_tables(conn)
        through = date.fromisoformat(os.environ["PROCESS_THROUGH"])
        reprocess = os.environ.get("REPROCESS_FROM")
        rows = read_source(settings.source_file)
        dates = pending_dates(
            conn, len(rows), settings, through, date.fromisoformat(reprocess) if reprocess else None
        )
        if not dates:
            print(f"Nothing new to {step} through {through}.")
            return

        if step == "extract":
            for d in dates:
                write_landing_files(rows, d, settings)
            print(f"Landed {len(dates)} day(s): {dates[0]} to {dates[-1]}")
            return

        problems = []
        for d in dates:
            try:
                result = load_batch(conn, settings.landing_dir / d.isoformat(), d, settings.max_reject_rate)
                print(f"{d}: loaded {len(result.sensors)} units, rejected {len(result.rejected)} rows")
            except BatchRejected as error:
                # Keep loading the other days, then fail the task at the end.
                problems.append(str(error))
        if problems:
            raise SystemExit("\n".join(problems))


if __name__ == "__main__":
    main()
