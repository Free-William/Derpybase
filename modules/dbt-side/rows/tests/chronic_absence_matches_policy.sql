-- DERPYBase check C1 (policy AP-4 4.1-4.3, 4.5): chronic absence recomputed by policy.
-- Returns every student whose is_chronically_absent disagrees with the policy. No rows = agreement.
with enrolled as (
    select e.student_id, count(*) as enrolled_days
    from {{ ref('stg_enrollments') }} e
    join {{ ref('stg_calendar') }} c
      on c.school_id = e.school_id
     and c.calendar_date >= e.entry_date
     and (e.exit_date is null or c.calendar_date <= e.exit_date)
    group by e.student_id
),
missed as (
    select student_id,
           sum(case attendance_code when 'A' then 1 when 'E' then 1 when 'H' then 0.5 else 0 end) as days_missed
    from {{ ref('stg_attendance') }}
    where status = 'posted'
    group by student_id
),
policy as (
    select en.student_id, coalesce(m.days_missed, 0) / en.enrolled_days >= 0.10 as chronic_by_policy
    from enrolled en
    left join missed m on m.student_id = en.student_id
)
select f.student_id, f.is_chronically_absent as reported, p.chronic_by_policy
from {{ ref('fct_student_attendance') }} f
join policy p on p.student_id = f.student_id
where f.is_chronically_absent <> p.chronic_by_policy
