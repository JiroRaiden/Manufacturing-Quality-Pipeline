-- Join both feeds and add the engineering measures.
with joined as (
    select
        p.*,
        s.air_temperature_k,
        s.process_temperature_k,
        s.rotational_speed_rpm,
        s.torque_nm,
        s.tool_wear_min,
        lag(s.tool_wear_min) over (order by p.unit_id) as previous_tool_wear_min
    from {{ ref('stg_production_records') }} as p
    inner join {{ ref('stg_sensor_readings') }} as s on s.unit_id = p.unit_id
)

select
    *,
    -- The source has no tool id. Wear only grows on one tool, so a drop means a new tool.
    1 + sum(case when tool_wear_min < previous_tool_wear_min then 1 else 0 end)
        over (order by unit_id rows unbounded preceding) as tool_number,
    process_temperature_k - air_temperature_k as temperature_difference_k,
    round((torque_nm * rotational_speed_rpm * 2 * pi() / 60)::numeric, 1) as power_w,
    tool_wear_min * torque_nm as strain_min_nm,
    has_tool_wear_failure::int + has_heat_dissipation_failure::int + has_power_failure::int
        + has_overstrain_failure::int + has_random_failure::int as failure_mode_count
from joined
