select
    tool_number::int as tool_key,
    min(production_date) as first_used_date,
    max(production_date) as last_used_date,
    count(*)::int as units_produced,
    max(tool_wear_min) as max_wear_min
from {{ ref('int_units') }}
group by tool_number
