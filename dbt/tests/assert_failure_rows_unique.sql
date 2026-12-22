select unit_id, failure_mode_key
from {{ ref('fact_unit_failure') }}
group by unit_id, failure_mode_key
having count(*) > 1
