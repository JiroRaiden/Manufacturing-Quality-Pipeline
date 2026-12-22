-- Grain: one row per produced unit.
select
    u.unit_id,
    to_char(u.production_date, 'YYYYMMDD')::int as date_key,
    g.product_grade_key,
    u.tool_number::int as tool_key,
    u.product_id,
    u.air_temperature_k,
    u.process_temperature_k,
    u.temperature_difference_k,
    u.rotational_speed_rpm,
    u.torque_nm,
    u.power_w,
    u.tool_wear_min,
    u.strain_min_nm,
    u.is_failed,
    u.failure_mode_count,
    case
        when u.is_failed and u.failure_mode_count = 0 then 'failed_without_mode'
        when not u.is_failed and u.failure_mode_count > 0 then 'mode_without_failure'
        else 'consistent'
    end as label_status
from {{ ref('int_units') }} as u
inner join {{ ref('dim_product_grade') }} as g on g.grade_code = u.product_grade
