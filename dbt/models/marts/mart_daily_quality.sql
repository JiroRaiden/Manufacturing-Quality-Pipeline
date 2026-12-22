with daily as (
    select
        d.full_date as production_date,
        count(*)::int as units_produced,
        count(*) filter (where f.is_failed)::int as units_failed,
        round(avg(f.torque_nm), 2) as avg_torque_nm,
        round(avg(f.power_w), 1) as avg_power_w
    from {{ ref('fact_production') }} as f
    inner join {{ ref('dim_date') }} as d on d.date_key = f.date_key
    group by d.full_date
)

select
    daily.*,
    round(100.0 * units_failed / units_produced, 2) as failure_rate_pct,
    round(100.0 * sum(units_failed) over last_7_days / sum(units_produced) over last_7_days, 2)
        as failure_rate_7d_pct,
    b.units_seen - b.units_loaded as units_quarantined
from daily
left join {{ source('ops', 'batch_log') }} as b on b.batch_date = daily.production_date
window last_7_days as (
    order by production_date range between interval '6 days' preceding and current row
)
