-- DERPYBase proposal for fct_student_attendance (policy AP-4 4.1-4.3, 4.5; assumptions A1-A3).
-- Same columns as the team's model; school_days becomes the days the student was enrolled.
-- One district row per student. A transfer has no single school.
with days as (
    select distinct e.student_id, e.school_id, c.calendar_date
    from {{ ref('stg_enrollments') }} e
    join {{ ref('stg_calendar') }} c
      on c.school_id = e.school_id
     and c.calendar_date >= e.entry_date
     and (e.exit_date is null or c.calendar_date <= e.exit_date)
), enrolled as (
    select student_id, case when count(distinct school_id) = 1 then min(school_id) end as school_id,
           count(distinct calendar_date) as school_days
    from days
    group by student_id
),
absences as (
    select student_id,
           sum(case attendance_code when 'A' then 1 when 'E' then 1 when 'H' then 0.5 else 0 end) as days_absent
    from {{ ref('stg_attendance') }}
    join days using (student_id, school_id, calendar_date)
    where status = 'posted'
    group by student_id
)
select
    en.student_id,
    en.school_id,
    en.school_days,
    coalesce(a.days_absent, 0) as days_absent,
    1.0 * coalesce(a.days_absent, 0) / en.school_days as absence_rate,
    1.0 * coalesce(a.days_absent, 0) / en.school_days >= 0.10 as is_chronically_absent
from enrolled en
left join absences a on a.student_id = en.student_id
