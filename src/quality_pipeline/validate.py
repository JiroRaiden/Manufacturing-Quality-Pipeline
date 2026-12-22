"""Row-level checks. A unit is loaded only if it passes in both feeds."""

from dataclasses import dataclass, field

# Wide physical limits that catch broken sensors, not unusual production.
SENSOR_LIMITS = {
    "air_temperature_k": (float, 290, 310),
    "process_temperature_k": (float, 300, 320),
    "rotational_speed_rpm": (int, 1000, 3000),
    "torque_nm": (float, 0, 100),
    "tool_wear_min": (int, 0, 300),
}
FLAGS = ("machine_failure", "twf", "hdf", "pwf", "osf", "rnf")
GRADES = {"L", "M", "H"}


@dataclass
class Rejected:
    feed: str
    unit_id: str
    reasons: list[str]
    row: dict


@dataclass
class Result:
    sensors: list[dict] = field(default_factory=list)
    production: list[dict] = field(default_factory=list)
    rejected: list[Rejected] = field(default_factory=list)
    units_seen: int = 0

    @property
    def reject_rate(self) -> float:
        if not self.units_seen:
            return 0.0
        return 1 - len(self.sensors) / self.units_seen


def _parse(row: dict, column: str, kind: type, reasons: list[str]):
    text = (row.get(column) or "").strip()
    if not text:
        reasons.append(f"{column}: missing")
        return None
    try:
        return kind(text)
    except ValueError:
        reasons.append(f"{column}: not a valid {kind.__name__}")
        return None


def check_sensor(row: dict) -> tuple[dict, list[str]]:
    reasons: list[str] = []
    clean = {"unit_id": _parse(row, "unit_id", int, reasons)}
    for column, (kind, low, high) in SENSOR_LIMITS.items():
        value = clean[column] = _parse(row, column, kind, reasons)
        # "not (low <= value <= high)" also rejects NaN.
        if value is not None and not (low <= value <= high):
            reasons.append(f"{column}: outside {low} to {high}")
    return clean, reasons


def check_production(row: dict) -> tuple[dict, list[str]]:
    reasons: list[str] = []
    clean = {"unit_id": _parse(row, "unit_id", int, reasons)}
    clean["product_id"] = _parse(row, "product_id", str, reasons)
    grade = clean["product_grade"] = _parse(row, "product_grade", str, reasons)
    if grade is not None and grade not in GRADES:
        reasons.append("product_grade: not L, M or H")
    elif grade and clean["product_id"] and not clean["product_id"].startswith(grade):
        reasons.append("product_id: prefix does not match product_grade")
    for column in FLAGS:
        value = clean[column] = _parse(row, column, int, reasons)
        if value is not None and value not in (0, 1):
            reasons.append(f"{column}: not 0 or 1")
    return clean, reasons


def _check_feed(feed: str, rows: list[dict], check, rejected: list[Rejected]) -> dict[int, dict]:
    good: dict[int, dict] = {}
    seen: set[int] = set()
    for row in rows:
        clean, reasons = check(row)
        unit_id = clean["unit_id"]
        if unit_id is not None:
            if unit_id in seen:
                reasons.append("unit_id: duplicate in feed")
            seen.add(unit_id)
        if reasons:
            rejected.append(Rejected(feed, str(row.get("unit_id") or ""), reasons, row))
        else:
            good[unit_id] = clean
    return good


def validate(sensor_rows: list[dict], production_rows: list[dict]) -> Result:
    result = Result()
    sensors = _check_feed("sensor_readings", sensor_rows, check_sensor, result.rejected)
    production = _check_feed("production_records", production_rows, check_production, result.rejected)
    for feed, good, other in (
        ("sensor_readings", sensors, production),
        ("production_records", production, sensors),
    ):
        for unit_id in sorted(good.keys() - other.keys()):
            reason = "unit_id: no valid row in the other feed"
            result.rejected.append(Rejected(feed, str(unit_id), [reason], good[unit_id]))
    both = sorted(sensors.keys() & production.keys())
    result.sensors = [sensors[u] for u in both]
    result.production = [production[u] for u in both]
    result.units_seen = len({str(r.get("unit_id")) for r in (*sensor_rows, *production_rows)})
    return result
