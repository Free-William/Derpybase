#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Grand Bend ISD: raw Ed-Fi XML -> tables/ + holds.csv. Run: python build.py   (standard library only)

Grand Bend ISD is the fictional school district that ships with the Ed-Fi Data Standard, the data standard many
US districts use to move student records between systems. Every student, grade and absence in it is invented by
the Ed-Fi Alliance. Apache License 2.0. One school year (2021-22), three schools, 960 students.

What is left out on purpose: names, addresses, phone numbers and demographic details of students (we keep only an
id, birth year and the digital-access answers), health and discipline records, and the few real organisations the
sample mentions (a university, a nonprofit). The tables keep what a school leader would chart: who is enrolled
where, absences by day, grades by six-week period, programs and test scores."""
import datetime as dt
import gzip
import random
import hashlib
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

RAWDIR = os.path.join(HERE, "raw")
NS = "{http://ed-fi.org/6.2.0}"
SCHOOL_YEAR = ("2021-08-23", "2022-05-27")   # first and last instructional day in the sample's calendar
LEVEL = {"High School": "High", "Middle School": "Middle", "Elementary School": "Elementary"}
GRADE_ORDER = ["Kindergarten", "First grade", "Second grade", "Third grade", "Fourth grade", "Fifth grade",
               "Sixth grade", "Seventh grade", "Eighth grade", "Ninth grade", "Tenth grade", "Eleventh grade",
               "Twelfth grade"]
PERIODS = ["First Six Weeks", "Second Six Weeks", "Third Six Weeks", "Fourth Six Weeks", "Fifth Six Weeks",
           "Sixth Six Weeks"]
DEPTH_SEED = 1216          # synthetic depth (see depth_grades); change it and every depth value changes
SEASON_DIP = {1: 0.0, 2: -0.5, 3: -1.5, 4: 0.5, 5: -1.0, 6: 1.0}   # points: pre-holiday and late-winter slumps
GRADE_FILES = ["StudentGrade-%sSixWeeks" % s for s in ("1st", "2nd", "3rd", "4th", "5th", "6th")]


def manifest():
    with open(os.path.join(RAWDIR, "MANIFEST.csv"), newline="", encoding="utf-8") as f:
        import csv
        return {r["file"].split("-fetched-")[0]: r for r in csv.DictReader(f)}


MAN = manifest()


def load(name):
    """Parse one raw file after checking its sha256 against MANIFEST.csv."""
    m = MAN[name]
    data = gzip.open(os.path.join(RAWDIR, m["file"]), "rb").read()
    got = hashlib.sha256(data).hexdigest()
    if got != m["sha256"]:
        raise SystemExit("%s: sha256 %s, expected %s; not the file this set was built from" % (m["file"], got, m["sha256"]))
    return ET.fromstring(data)


def t(e, path):
    """Text at a slash path (no namespaces needed), or ''."""
    x = e.find("/".join(NS + p for p in path.split("/")))
    return (x.text or "").strip() if x is not None else ""


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("desc()", "code/fork/data/examples/grand-bend/build")
def desc(v):
    """uri://ed-fi.org/GradeLevelDescriptor#Fifth grade -> Fifth grade"""
    return v.split("#", 1)[1] if "#" in v else v


def kids(root, tag):
    return root.findall(NS + tag)


def depth_grades(grades, absent, periods):
    """SYNTHETIC DEPTH, not from Ed-Fi. The sample repeats each student's section grade in all three six-week
    periods of a semester, so every grade line over time is flat. grade_with_depth adds, with a fixed seed: a
    per-student trend across the year, a small per-period wobble, a district-wide seasonal dip, and 1.2 points off
    for each day the student was absent in that period. numeric_grade keeps the published value untouched."""
    rng = random.Random(DEPTH_SEED)
    trend = {}
    span = {p["grading_period_key"]: (p["begin_date"], p["end_date"]) for p in periods.values()}
    missed = {}
    for a in absent:
        if a["date"] and a["days"] and a["category"] != "Tardy":
            missed[(a["student_id"], a["date"])] = missed.get((a["student_id"], a["date"]), 0) + int(a["days"])
    by_student = {}
    for (sid, day), n in missed.items():
        by_student.setdefault(sid, []).append((day, n))
    for r in sorted(grades, key=lambda r: r["grade_id"]):
        sid, pk = r["student_id"], r["grading_period_key"]
        if sid not in trend:
            trend[sid] = rng.gauss(0, 1.6)
        if r["numeric_grade"] == "" or pk not in span:
            r["grade_with_depth"] = ""
            continue
        no = int(pk.split(":")[1])
        b, e = span[pk]
        days = sum(n for d, n in by_student.get(sid, []) if b <= d <= e)
        v = float(r["numeric_grade"]) + trend[sid] * (no - 3.5) + rng.gauss(0, 2.0) + SEASON_DIP[no] - 1.2 * days
        r["grade_with_depth"] = "%.1f" % min(100.0, max(0.0, v))


def main():
    H = exlib.Holds()
    T = os.path.join(HERE, "tables")
    lo, hi = (dt.date.fromisoformat(d) for d in SCHOOL_YEAR)

    # schools and courses
    eo = load("EducationOrganization")
    schools = {}
    for s in kids(eo, "School"):
        sid = t(s, "SchoolId")
        grades = sorted({desc(g.text) for g in s.findall(NS + "GradeLevel")}, key=GRADE_ORDER.index)
        schools[sid] = {"school_id": sid, "name": t(s, "NameOfInstitution"), "short_name": t(s, "ShortNameOfInstitution"),
                        "level": LEVEL.get(desc(t(s, "SchoolCategory")), desc(t(s, "SchoolCategory"))),
                        "lowest_grade": grades[0] if grades else "", "highest_grade": grades[-1] if grades else ""}
    courses = {}
    for c in kids(eo, "Course"):
        key = (t(c, "EducationOrganizationReference/EducationOrganizationIdentity/EducationOrganizationId"), t(c, "CourseCode"))
        if key[0] in schools:
            courses[key] = {"course_key": "%s:%s" % key, "school_id": key[0], "course_code": key[1],
                            "title": t(c, "CourseTitle"), "subject": desc(t(c, "AcademicSubject")),
                            "core": int(desc(t(c, "CourseLevelCharacteristic")) == "Core Subject")}

    # sections: section -> course offering (school, local course code, session)
    sections = {}
    for s in kids(load("MasterSchedule"), "Section"):
        ref = "CourseOfferingReference/CourseOfferingIdentity/"
        school, code = t(s, ref + "SchoolReference/SchoolIdentity/SchoolId"), t(s, ref + "LocalCourseCode")
        sections[t(s, "SectionIdentifier")] = {"section_id": t(s, "SectionIdentifier"), "school_id": school,
                                               "course_key": "%s:%s" % (school, code) if (school, code) in courses else "",
                                               "session": t(s, ref + "SessionReference/SessionIdentity/SessionName")}

    # grading periods and calendar
    cal = load("EducationOrgCalendar")
    periods = {}
    for g in kids(cal, "GradingPeriod"):
        sid, name = t(g, "SchoolReference/SchoolIdentity/SchoolId"), desc(t(g, "GradingPeriod"))
        periods[(sid, name)] = {"grading_period_key": "%s:%d" % (sid, PERIODS.index(name) + 1), "school_id": sid,
                                "period_no": PERIODS.index(name) + 1, "name": name,
                                "begin_date": t(g, "BeginDate"), "end_date": t(g, "EndDate"),
                                "instructional_days": t(g, "TotalInstructionalDays")}

    # students: id, birth year, and the district's digital-access answers
    students = {}
    for s in kids(load("Student"), "Student"):
        sid = t(s, "StudentUniqueId")
        students[sid] = {"student_id": sid, "birth_year": t(s, "BirthData/BirthDate")[:4]}
    en = load("StudentEnrollment")
    for a in kids(en, "StudentEducationOrganizationAssociation"):
        sid = t(a, "StudentReference/StudentIdentity/StudentUniqueId")
        if sid in students:
            st = students[sid]
            st["device_away_from_school"] = desc(t(a, "PrimaryLearningDeviceAwayFromSchool"))
            st["device_access"] = desc(t(a, "PrimaryLearningDeviceAccess"))
            st["internet_at_home"] = {"true": "1", "false": "0"}.get(t(a, "InternetAccessInResidence"), "")
            st["internet_barrier"] = desc(t(a, "BarrierToInternetAccessInResidence"))

    enrol = []
    for a in kids(en, "StudentSchoolAssociation"):
        sid, school = t(a, "StudentReference/StudentIdentity/StudentUniqueId"), t(a, "SchoolReference/SchoolIdentity/SchoolId")
        key = "%s:%s" % (sid, school)
        row = {"enrollment_id": key, "student_id": sid, "school_id": school, "entry_date": t(a, "EntryDate"),
               "grade_level": desc(t(a, "EntryGradeLevel")), "grade_no": "", "exit_date": t(a, "ExitWithdrawDate"),
               "exit_type": desc(t(a, "ExitWithdrawType")),
               "next_year_school_id": t(a, "NextYearSchoolReference/SchoolIdentity/SchoolId")}
        if row["grade_level"] in GRADE_ORDER:
            row["grade_no"] = GRADE_ORDER.index(row["grade_level"])
        if row["exit_date"] and row["exit_date"] < row["entry_date"]:
            row["exit_date"] = H.hold("fact_enrollment", key, "exit_date", row["exit_date"], "HOLD-ORDER", "exit before entry")
        enrol.append(row)
        if sid in students:
            students[sid].setdefault("school_id", school)
    enrolled = {(r["student_id"], r["school_id"]) for r in enrol}

    # absences and tardies at school level
    absent, seen = [], {}
    for a in kids(load("StudentSchoolAttendance"), "StudentSchoolAttendanceEvent"):
        sid, school = t(a, "StudentReference/StudentIdentity/StudentUniqueId"), t(a, "SchoolReference/SchoolIdentity/SchoolId")
        day = t(a, "AttendanceEvent/EventDate")
        n = seen[(sid, day)] = seen.get((sid, day), 0) + 1
        key = "%s:%s" % (sid, day) + ("" if n == 1 else ":%d" % n)
        row = {"event_id": key, "student_id": sid, "school_id": school, "date": day,
               "category": desc(t(a, "AttendanceEvent/AttendanceEventCategory")),
               "reason": t(a, "AttendanceEvent/AttendanceEventReason"), "days": t(a, "AttendanceEvent/EventDuration")}
        cat, n_days = row["category"], int(row["days"] or 0)
        row["excused_days"] = n_days if cat == "Excused Absence" else 0
        row["unexcused_days"] = n_days if cat == "Unexcused Absence" else 0
        row["tardies"] = int(cat == "Tardy")
        d = dt.date.fromisoformat(day)
        if not lo <= d <= hi:
            row["date"] = H.hold("fact_attendance", key, "date", day, "HOLD-RANGE", "outside the 2021-22 school year")
        elif d.weekday() >= 5:
            row["date"] = H.hold("fact_attendance", key, "date", day, "HOLD-CALENDAR", "a %s, when school isn't in session" % d.strftime("%A"))
        if (sid, school) not in enrolled:
            H.hold("fact_attendance", key, "school_id", school, "HOLD-NO-ENROLLMENT", "no enrollment for this student at this school")
            row["school_id"] = ""
        absent.append(row)

    # grades, one row per student x section x six-week period
    grades = []
    for f in GRADE_FILES:
        for g in kids(load(f), "Grade"):
            ref = "StudentSectionAssociationReference/StudentSectionAssociationIdentity/"
            sid = t(g, ref + "StudentReference/StudentIdentity/StudentUniqueId")
            sec = t(g, ref + "SectionReference/SectionIdentity/SectionIdentifier")
            school = t(g, "GradingPeriodReference/GradingPeriodIdentity/SchoolReference/SchoolIdentity/SchoolId")
            pname = desc(t(g, "GradingPeriodReference/GradingPeriodIdentity/GradingPeriod"))
            pkey = periods.get((school, pname), {}).get("grading_period_key", "")
            key = "%s:%s:%s" % (sid, sec, PERIODS.index(pname) + 1)
            row = {"grade_id": key, "student_id": sid, "section_id": sec, "grading_period_key": pkey,
                   "course_key": sections.get(sec, {}).get("course_key", ""), "school_id": school,
                   "numeric_grade": t(g, "NumericGradeEarned")}
            v = float(row["numeric_grade"] or "nan")
            if not 0 <= v <= 100:
                row["numeric_grade"] = H.hold("fact_grade", key, "numeric_grade", row["numeric_grade"], "HOLD-RANGE", "a grade outside 0 to 100")
            if sec not in sections:
                row["section_id"] = H.hold("fact_grade", key, "section_id", sec, "HOLD-NO-SECTION", "section not in the master schedule")
            grades.append(row)

    depth_grades(grades, absent, periods)

    # per-student measures on the enrollment row, so a student table has numbers to explore
    absent_days, gsum, gdep = {}, {}, {}
    for a in absent:
        if a["days"] and a["category"] != "Tardy":
            absent_days[a["student_id"]] = absent_days.get(a["student_id"], 0) + int(a["days"])
    for g in grades:
        if g["numeric_grade"]:
            gsum.setdefault(g["student_id"], []).append(float(g["numeric_grade"]))
        if g.get("grade_with_depth"):
            gdep.setdefault(g["student_id"], []).append(float(g["grade_with_depth"]))
    for r in enrol:
        sid = r["student_id"]
        r["days_absent"] = absent_days.get(sid, 0)
        r["avg_grade"] = "%.1f" % (sum(gsum[sid]) / len(gsum[sid])) if sid in gsum else ""
        r["avg_grade_with_depth"] = "%.1f" % (sum(gdep[sid]) / len(gdep[sid])) if sid in gdep else ""
        r["failing_grades"] = sum(1 for v in gdep.get(sid, []) if v < 70)

    # programs (bilingual, special education ...), dates only
    prog = []
    pr = load("StudentProgram")
    for tag in ("StudentProgramAssociation", "StudentSpecialEducationProgramAssociation"):
        for a in kids(pr, tag):
            sid = t(a, "StudentReference/StudentIdentity/StudentUniqueId")
            name = t(a, "ProgramReference/ProgramIdentity/ProgramName")
            begin = t(a, "BeginDate")
            end = t(a, "EndDate") or t(a, "SpecialEducationExitDate")
            key = "%s:%s:%s" % (sid, name, begin)
            row = {"participation_id": key, "student_id": sid, "program": name, "begin_date": begin, "end_date": end,
                   "exit_reason": desc(t(a, "ReasonExited") or t(a, "SpecialEducationExitReason"))}
            if end and end < begin:
                row["end_date"] = H.hold("fact_program", key, "end_date", end, "HOLD-ORDER", "ends before it begins")
            prog.append(row)

    # test scores: one row per student assessment, its first score
    tests = []
    for a in kids(load("StudentAssessmentSample"), "StudentAssessment"):
        key = t(a, "StudentAssessmentIdentifier")
        when = t(a, "AdministrationDate")[:10]
        row = {"assessment_result_id": key, "student_id": t(a, "StudentReference/StudentIdentity/StudentUniqueId"),
               "assessment": t(a, "AssessmentReference/AssessmentIdentity/AssessmentIdentifier"), "date": when,
               "score": t(a, "ScoreResult/Result"), "score_method": desc(t(a, "ScoreResult/AssessmentReportingMethod")),
               "performance_level": desc(t(a, "PerformanceLevel/PerformanceLevel")),
               "not_tested_reason": desc(t(a, "ReasonNotTested"))}
        if when and not lo <= dt.date.fromisoformat(when) <= hi + dt.timedelta(35):
            row["date"] = H.hold("fact_assessment", key, "date", when, "HOLD-RANGE", "outside the 2021-22 school year")
        if row["student_id"] not in students:
            row["student_id"] = H.hold("fact_assessment", key, "student_id", row["student_id"], "HOLD-NO-STUDENT", "no such student")
        tests.append(row)

    # school-year calendar
    days, d = [], lo
    while d <= hi:
        days.append([d.isoformat(), "%d-%02d" % (d.year, d.month), "%d-W%02d" % d.isocalendar()[:2], d.strftime("%A"),
                     int(d.weekday() >= 5), "Fall" if d.month >= 8 else "Spring"])
        d += dt.timedelta(1)

    exlib.write(os.path.join(T, "dim_school.csv"), ["school_id", "name", "short_name", "level", "lowest_grade", "highest_grade"], sorted(schools.values(), key=lambda r: r["school_id"]))
    exlib.write(os.path.join(T, "dim_course.csv"), ["course_key", "school_id", "course_code", "title", "subject", "core"], sorted(courses.values(), key=lambda r: r["course_key"]))
    exlib.write(os.path.join(T, "dim_section.csv"), ["section_id", "school_id", "course_key", "session"], sorted(sections.values(), key=lambda r: r["section_id"]))
    exlib.write(os.path.join(T, "dim_grading_period.csv"), ["grading_period_key", "school_id", "period_no", "name", "begin_date", "end_date", "instructional_days"], sorted(periods.values(), key=lambda r: r["grading_period_key"]))
    exlib.write(os.path.join(T, "dim_student.csv"), ["student_id", "school_id", "birth_year", "device_away_from_school", "device_access", "internet_at_home", "internet_barrier"], sorted(students.values(), key=lambda r: r["student_id"]))
    exlib.write(os.path.join(T, "dim_date.csv"), ["date", "month", "iso_week", "weekday", "is_weekend", "semester"], days)
    exlib.write(os.path.join(T, "fact_enrollment.csv"), list(enrol[0]), enrol)
    exlib.write(os.path.join(T, "fact_attendance.csv"), list(absent[0]), absent)
    exlib.write(os.path.join(T, "fact_grade.csv"), list(grades[0]), grades)
    exlib.write(os.path.join(T, "fact_program.csv"), list(prog[0]), prog)
    exlib.write(os.path.join(T, "fact_assessment.csv"), list(tests[0]), tests)
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d students, %d schools, %d enrollments, %d attendance events, %d grades, %d program spells, %d test results, %d holds"
          % (len(students), len(schools), len(enrol), len(absent), len(grades), len(prog), len(tests), len(H.rows)))


if __name__ == "__main__":
    main()
