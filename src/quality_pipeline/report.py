"""Write a short quality report from the marts."""

from pathlib import Path

import psycopg


def _table(cur: psycopg.Cursor) -> str:
    names = [c.name for c in cur.description]
    lines = ["| " + " | ".join(names) + " |", "|" + "---|" * len(names)]
    lines += ["| " + " | ".join("" if v is None else str(v) for v in row) + " |" for row in cur]
    return "\n".join(lines)


def write_report(conn: psycopg.Connection, folder: Path) -> Path:
    latest, units, failures, rate = conn.execute(
        "SELECT max(production_date), sum(units_produced), sum(units_failed),"
        " round(100.0 * sum(units_failed) / sum(units_produced), 2) FROM marts.mart_daily_quality"
    ).fetchone()
    if latest is None:
        raise ValueError("marts.mart_daily_quality is empty")
    sections = [
        f"# Quality report, production through {latest}",
        f"{units} units produced, {failures} failed ({rate}%).",
        "## Last 7 production days",
        _table(conn.execute(
            "SELECT production_date, units_produced, units_failed, failure_rate_pct,"
            " failure_rate_7d_pct, units_quarantined"
            " FROM marts.mart_daily_quality ORDER BY production_date DESC LIMIT 7"
        )),
        "## Failure modes",
        _table(conn.execute(
            "SELECT failure_mode, failed_units, pct_of_failed_units"
            " FROM marts.mart_failure_modes ORDER BY failed_units DESC, failure_mode"
        )),
        "A unit can fail in more than one mode, so percentages can add up to more than 100.",
        "## Product grades",
        _table(conn.execute(
            "SELECT product_grade, units_produced, units_failed, failure_rate_pct"
            " FROM marts.mart_grade_quality ORDER BY failure_rate_pct DESC"
        )),
    ]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "latest.md"
    path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    return path
