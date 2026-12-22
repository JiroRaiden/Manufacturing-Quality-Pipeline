with bounds as (
    select min(production_date) as first_day, max(production_date) as last_day
    from {{ ref('int_units') }}
)

select
    to_char(day, 'YYYYMMDD')::int as date_key,
    day::date as full_date,
    extract(year from day)::int as year,
    extract(quarter from day)::int as quarter,
    extract(month from day)::int as month,
    to_char(day, 'FMMonth') as month_name,
    extract(week from day)::int as iso_week,
    extract(isodow from day)::int as iso_day_of_week,
    to_char(day, 'FMDay') as day_name,
    extract(isodow from day) >= 6 as is_weekend
from bounds, generate_series(first_day, last_day, interval '1 day') as day
