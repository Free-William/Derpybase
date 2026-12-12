# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write the Alder Valley twin's seeds: an invented school district, one autumn term, every value made up.

Deterministic (seeded), so the same seeds come out on every machine and the checks' expected numbers stay put.
python make_seeds.py [SEEDS_DIR]
"""
import csv
import datetime
import os
import random
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "alder_valley", "seeds")
rng = random.Random(20261212)
FIRST = ["Ada", "Bo", "Cy", "Dee", "Eli", "Fay", "Gus", "Hal", "Ivy", "Jo", "Kai", "Lu", "Mo", "Nia", "Oz", "Pia",
         "Quin", "Rae", "Sol", "Tai", "Uma", "Vic", "Wren", "Xan", "Yara", "Zed"]
LAST = ["Alder", "Birch", "Cedar", "Dogwood", "Elm", "Fir", "Ginkgo", "Hazel", "Ivybridge", "Juniper", "Larch",
        "Maple", "Oakes", "Pine", "Rowan", "Spruce", "Tamarack", "Willow"]
SCHOOLS = [("AV-E1", "Fernhill Elementary", "elementary"), ("AV-M1", "Ridgeview Middle", "middle")]

# school days: weekdays 2026-08-24 .. 2026-11-20, minus two closures
days, d = [], datetime.date(2026, 8, 24)
while d <= datetime.date(2026, 11, 20):
    if d.weekday() < 5 and d not in (datetime.date(2026, 9, 7), datetime.date(2026, 10, 12)):
        days.append(d)
    d += datetime.timedelta(days=1)

students, enrollments, attendance = [], [], []
for i in range(1, 181):
    sid = "S%04d" % i
    school = SCHOOLS[0] if i <= 100 else SCHOOLS[1]
    grade = rng.randint(0, 5) if school[2] == "elementary" else rng.randint(6, 8)
    students.append({"student_id": sid, "first_name": rng.choice(FIRST), "last_name": rng.choice(LAST),
                     "grade_level": grade, "status": "withdrawn" if i % 37 == 0 else "active"})
    # most enrol on day one; one in eight joins late; withdrawn students leave mid-term
    start = days[0] if i % 8 else days[rng.randint(10, 30)]
    end = days[rng.randint(35, 50)] if i % 37 == 0 else None
    enrollments.append({"enrollment_id": "E%04d" % i, "student_id": sid, "school_id": school[0],
                        "entry_date": start.isoformat(), "exit_date": end.isoformat() if end else ""})
    lean = rng.random()
    for day in days:
        if day < start or (end and day > end):
            continue
        r = rng.random()
        if lean > 0.86:           # a few students who miss a lot
            code = "A" if r < 0.10 else "E" if r < 0.16 else "H" if r < 0.20 else "T" if r < 0.24 else None
        else:
            code = "A" if r < 0.012 else "E" if r < 0.03 else "H" if r < 0.035 else "T" if r < 0.06 else None
        if code:  # the source system only records exceptions; a missing row means present
            attendance.append({"school_id": school[0], "student_id": sid, "calendar_date": day.isoformat(),
                               "attendance_code": code, "status": "posted" if rng.random() > 0.02 else "pending"})

calendar = [{"calendar_date": x.isoformat(), "school_id": s[0], "is_instructional": "true"} for s in SCHOOLS for x in days]
codes = [{"attendance_code": "A", "label": "Absent, unexcused"}, {"attendance_code": "E", "label": "Absent, excused"},
         {"attendance_code": "H", "label": "Half day"}, {"attendance_code": "T", "label": "Tardy"}]
schools = [{"school_id": a, "school_name": b, "level": c} for a, b, c in SCHOOLS]

os.makedirs(OUT, exist_ok=True)
for name, rows in (("raw_students", students), ("raw_enrollments", enrollments), ("raw_attendance", attendance),
                   ("raw_calendar", calendar), ("raw_attendance_codes", codes), ("raw_schools", schools)):
    with open(os.path.join(OUT, name + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("%-22s %6d rows" % (name, len(rows)))
