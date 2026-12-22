-- Grain: one row per unit and failure mode, because a unit can have several modes.
with flagged as (
    select u.unit_id, u.production_date, u.is_failed, m.mode_code
    from {{ ref('int_units') }} as u
    cross join lateral (values
        ('TWF', u.has_tool_wear_failure),
        ('HDF', u.has_heat_dissipation_failure),
        ('PWF', u.has_power_failure),
        ('OSF', u.has_overstrain_failure),
        ('RNF', u.has_random_failure),
        ('NONE', u.is_failed and u.failure_mode_count = 0)
    ) as m (mode_code, is_flagged)
    where m.is_flagged
)

select
    f.unit_id,
    d.failure_mode_key,
    to_char(f.production_date, 'YYYYMMDD')::int as date_key,
    f.is_failed as is_unit_failed
from flagged as f
inner join {{ ref('dim_failure_mode') }} as d on d.mode_code = f.mode_code
