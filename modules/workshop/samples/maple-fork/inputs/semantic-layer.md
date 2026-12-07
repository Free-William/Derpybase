# Maple Fork semantic layer (invented for DERPYBase)

## Fields

- Enrollment[Student Months] = COUNTROWS(v_student_month)
- Enrollment[Grade Band] = v_student_month.grade_band
- Attendance[Chronic Students] = COUNTROWS(FILTER(v_absence_month, v_absence_month.days_absent >= 0.1 * RELATED(v_student_month.days_enrolled)))
- Attendance[Chronic Absence Rate] = [Chronic Students] / [Student Months]
- Attendance[District Term Rate] = AVERAGEX(VALUES(v_student_month.school), [Chronic Absence Rate])
