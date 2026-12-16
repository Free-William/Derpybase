# Grand Bend ISD: a made-up school district

Grand Bend ISD is the fictional district that ships with the [Ed-Fi Data Standard](https://github.com/Ed-Fi-Alliance-OSS/Ed-Fi-Standard),
the data standard many US school districts use to move student records between systems. The Ed-Fi Alliance invented
every student, grade and absence in it. Apache License 2.0. It is Studio's school example, in place of the health plan
example (which now belongs with the enterprise demo).

| | |
|---|---|
| Year | 2021-22, Aug 23 to May 27 |
| Schools | 3: elementary (400 students), middle (240), high (320) |
| Students | 960 |
| Facts | enrollment (960), attendance events (1,917), six-week grades (40,320), program spells (223), test results (60) |
| Dimensions | school, course (84), section (520), grading period (18), student, school-year calendar |
| Holds | 26, all in the published data: 3 absences on a Sunday, 19 test dates from before the year, 4 test results for students who aren't in the district |
| Source | 14 XML files from `Samples/Sample XML`, Ed-Fi-Standard commit caae95c, gzipped in `raw/` with sha256 in `raw/MANIFEST.csv` |

Run `python build.py` (standard library only, about 5 seconds). `fact_grade.csv` (5 MB) isn't committed; the build
makes it.

## What's left out on purpose

Student names, birth dates (birth year kept), addresses, phone numbers and the few demographic records; health and
discipline files; and the real organisations the sample mentions (a university, a nonprofit, Austin addresses). The
digital-access answers (device away from school, home internet and why not) are kept: they are the district's own
questions, and they make a good non-sensitive dimension.

## Synthetic depth, said plainly

The sample gives each student one grade per class per semester and repeats it in all three six-week periods, so a
grade line over the year is flat. `fact_grade.grade_with_depth` adds, with a fixed seed (1216): a trend per student,
a small wobble per period, a district-wide dip before winter break and in late winter, and 1.2 points off for each
day the student was absent in that period. `numeric_grade` keeps the published value. Any chart that uses
`grade_with_depth` (or the measure `avg_grade_depth`) must say it includes synthetic depth.

## Good for

- Attendance by week and month, by school, excused against unexcused (absences follow a real school calendar).
- Grade trends across six-week periods with the synthetic depth, and failing share by subject and school.
- Joins with a role: a school is both where a student is and where they go next year (`next_year_school_id`).
- Several facts on one student key: enrollment, attendance, grades, programs, tests.
- Holds a person can check in seconds: an absence on a Sunday, a test from before the student enrolled.
- Ed-Fi compatibility: the column `source_field` in `semantic/dictionary.csv` names the Ed-Fi element each field comes from.
