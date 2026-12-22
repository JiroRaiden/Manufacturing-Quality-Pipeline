-- The published dataset has 27 units whose failure flag and failure modes disagree.
-- Show them as a warning, and fail if there are ever more than that.
{{ config(severity='error', warn_if='>0', error_if='>27') }}

select unit_id, label_status
from {{ ref('fact_production') }}
where label_status <> 'consistent'
