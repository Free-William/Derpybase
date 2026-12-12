-- DERPYBase check C5 (policy AP-4 4.1): every recorded exception falls on an instructional day the student was enrolled.
select a.student_id, a.calendar_date
from {{ ref('stg_attendance') }} a
where not exists (
    select 1
    from {{ ref('stg_enrollments') }} e
    join {{ ref('stg_calendar') }} c on c.school_id = e.school_id
    where e.student_id = a.student_id
      and c.calendar_date = a.calendar_date
      and c.calendar_date >= e.entry_date
      and (e.exit_date is null or c.calendar_date <= e.exit_date)
)
