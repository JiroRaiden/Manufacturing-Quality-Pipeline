select
    unit_id,
    batch_date as production_date,
    product_id,
    product_grade,
    machine_failure = 1 as is_failed,
    twf = 1 as has_tool_wear_failure,
    hdf = 1 as has_heat_dissipation_failure,
    pwf = 1 as has_power_failure,
    osf = 1 as has_overstrain_failure,
    rnf = 1 as has_random_failure
from {{ source('raw', 'production_records') }}
