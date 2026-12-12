select
    enrollment_id,
    student_id,
    school_id,
    cast(entry_date as date) as entry_date,
    cast(nullif(cast(exit_date as varchar), '') as date) as exit_date
from {{ ref('raw_enrollments') }}
