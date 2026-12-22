select
    unit_id,
    batch_date as production_date,
    air_temperature_k,
    process_temperature_k,
    rotational_speed_rpm,
    torque_nm,
    tool_wear_min
from {{ source('raw', 'sensor_readings') }}
