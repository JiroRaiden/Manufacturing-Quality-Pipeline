select
    g.grade_name as product_grade,
    count(*)::int as units_produced,
    count(*) filter (where f.is_failed)::int as units_failed,
    round(100.0 * count(*) filter (where f.is_failed) / count(*), 2) as failure_rate_pct,
    round(avg(f.tool_wear_min) filter (where f.is_failed), 1) as avg_wear_at_failure_min
from {{ ref('fact_production') }} as f
inner join {{ ref('dim_product_grade') }} as g on g.product_grade_key = f.product_grade_key
group by g.grade_name
