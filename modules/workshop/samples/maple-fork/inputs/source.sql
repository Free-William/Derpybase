-- enrollment: one row per student per school per enrolled month, with the days enrolled and the grade band that month
CREATE VIEW v_student_month AS
SELECT e.student_id, e.school, e.month, e.grade_band, e.days_enrolled
FROM enrollment e;

-- absences per student per month, at the student's school
CREATE VIEW v_absence_month AS
SELECT a.student_id, e.school, substr(a.recorded_date, 1, 7) AS month, COUNT(*) AS days_absent
FROM absences a
JOIN enrollment e ON e.student_id = a.student_id
WHERE a.excused = 0
GROUP BY a.student_id, e.school, substr(a.recorded_date, 1, 7);
