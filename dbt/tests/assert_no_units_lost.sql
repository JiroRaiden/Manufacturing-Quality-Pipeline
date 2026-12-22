-- Every unit logged as loaded must reach the fact table on the same day.
select b.batch_date, b.units_loaded, count(f.unit_id) as units_in_fact
from {{ source('ops', 'batch_log') }} as b
left join {{ ref('fact_production') }} as f
    on f.date_key = to_char(b.batch_date, 'YYYYMMDD')::int
where b.status = 'loaded'
group by b.batch_date, b.units_loaded
having count(f.unit_id) <> b.units_loaded
