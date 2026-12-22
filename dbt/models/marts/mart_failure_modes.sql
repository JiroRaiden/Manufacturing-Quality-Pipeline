select
    m.mode_code,
    m.mode_name as failure_mode,
    count(*)::int as failed_units,
    round(100.0 * count(*) / (select count(*) from {{ ref('fact_production') }} where is_failed), 1)
        as pct_of_failed_units
from {{ ref('fact_unit_failure') }} as f
inner join {{ ref('dim_failure_mode') }} as m on m.failure_mode_key = f.failure_mode_key
where f.is_unit_failed
group by m.mode_code, m.mode_name
