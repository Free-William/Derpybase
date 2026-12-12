select
    student_id,
    first_name || ' ' || last_name as student_name,
    grade_level,
    status
from {{ ref('raw_students') }}
