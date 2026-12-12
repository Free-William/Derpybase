-- one row per recorded exception; a student with no row that day was present
select
    school_id,
    student_id,
    cast(calendar_date as date) as calendar_date,
    attendance_code,
    status,
    attendance_code = 'A' as is_absent
from {{ ref('raw_attendance') }}
