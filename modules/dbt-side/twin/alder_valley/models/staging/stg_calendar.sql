select
    school_id,
    cast(calendar_date as date) as calendar_date
from {{ ref('raw_calendar') }}
where is_instructional
