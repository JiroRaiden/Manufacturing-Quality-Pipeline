import pytest

from quality_pipeline.validate import validate

SENSOR = {
    "unit_id": "1", "air_temperature_k": "298.1", "process_temperature_k": "308.6",
    "rotational_speed_rpm": "1551", "torque_nm": "42.8", "tool_wear_min": "0",
}
PRODUCTION = {
    "unit_id": "1", "product_id": "M14860", "product_grade": "M", "machine_failure": "0",
    "twf": "0", "hdf": "0", "pwf": "0", "osf": "0", "rnf": "0",
}


def test_good_unit_passes_with_real_types():
    result = validate([SENSOR], [PRODUCTION])
    assert result.rejected == []
    assert result.sensors[0]["rotational_speed_rpm"] == 1551
    assert result.production[0]["product_id"] == "M14860"


@pytest.mark.parametrize(
    ("column", "value", "reason"),
    [
        ("torque_nm", "", "torque_nm: missing"),
        ("torque_nm", "abc", "torque_nm: not a valid float"),
        ("torque_nm", "nan", "torque_nm: outside 0 to 100"),
        ("air_temperature_k", "25.0", "air_temperature_k: outside 290 to 310"),
        ("tool_wear_min", "-1", "tool_wear_min: outside 0 to 300"),
    ],
)
def test_bad_sensor_value_is_rejected(column, value, reason):
    result = validate([{**SENSOR, column: value}], [PRODUCTION])
    assert result.sensors == [] and result.production == []
    assert result.rejected[0].reasons == [reason]


@pytest.mark.parametrize(
    ("column", "value", "reason"),
    [
        ("product_grade", "X", "product_grade: not L, M or H"),
        ("product_grade", "L", "product_id: prefix does not match product_grade"),
        ("machine_failure", "2", "machine_failure: not 0 or 1"),
    ],
)
def test_bad_production_value_is_rejected(column, value, reason):
    result = validate([SENSOR], [{**PRODUCTION, column: value}])
    assert result.production == []
    assert result.rejected[0].reasons == [reason]


def test_duplicate_keeps_the_first_row():
    result = validate([SENSOR, {**SENSOR, "torque_nm": "50"}], [PRODUCTION])
    assert [s["torque_nm"] for s in result.sensors] == [42.8]
    assert result.rejected[0].reasons == ["unit_id: duplicate in feed"]


def test_unit_missing_from_one_feed_is_rejected():
    result = validate([SENSOR, {**SENSOR, "unit_id": "2"}], [PRODUCTION])
    assert len(result.sensors) == 1
    assert result.rejected[0].unit_id == "2"
    assert result.reject_rate == 0.5
