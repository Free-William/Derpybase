-- per student: days absent and the absence rate for the term
with days as (
    select school_id, count(*) as school_days from {{ ref('stg_calendar') }} group by school_id
),
absences as (
    select student_id, sum(case when is_absent then 1 else 0 end) as days_absent
    from {{ ref('stg_attendance') }}
    where status = 'posted'
    group by student_id
)
select
    e.student_id,
    e.school_id,
    d.school_days,
    coalesce(a.days_absent, 0) as days_absent,
    coalesce(a.days_absent, 0) / d.school_days as absence_rate,
    coalesce(a.days_absent, 0) / d.school_days >= 0.10 as is_chronically_absent
from {{ ref('stg_enrollments') }} e
join days d on d.school_id = e.school_id
left join absences a on a.student_id = e.student_id
