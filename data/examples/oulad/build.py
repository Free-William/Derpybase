#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Open University Learning Analytics (OULAD): raw CSVs -> tables/ + holds.csv. Run: python build.py

Real, anonymised data from The Open University (UK): 22 module presentations in 2013-2014, 32,593 student
registrations, 173,912 assessment results and weekly clicks in the online learning environment. CC BY 4.0,
Kuzilek, Hlosta and Zdrahal (2017). Students are ids only. Days in the source count from each module's start
(negative = before it); we keep that clock and add the week."""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import exlib  # noqa: E402

RAW = os.path.join(HERE, "raw")
MAN = {r["file"].split("-fetched-")[0]: r for r in csv.DictReader(open(os.path.join(RAW, "MANIFEST.csv"), encoding="utf-8"))}
START = {"B": ("February", 2), "J": ("October", 10)}   # OULAD: B presentations start in February, J in October
RESULT_ORDER = {"Distinction": 4, "Pass": 3, "Fail": 2, "Withdrawn": 1}


def raw(name):
    m = MAN[name]
    return exlib.read_raw(os.path.join(RAW, m["file"]), m["sha256"])


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("q()", "code/fork/data/examples/oulad/build")
def q(v):
    return "" if v == "?" else v


def main():
    H = exlib.Holds()
    T = os.path.join(HERE, "tables")
    mods = []
    for r in raw("courses"):
        mp = r["code_module"] + "-" + r["code_presentation"]
        month, mno = START[r["code_presentation"][-1]]
        mods.append({"module_presentation": mp, "module": r["code_module"], "presentation": r["code_presentation"],
                     "year": r["code_presentation"][:4], "start_month": month, "start": "%s-%02d" % (r["code_presentation"][:4], mno),
                     "length_days": r["module_presentation_length"]})
    assess = []
    for r in raw("assessments"):
        assess.append({"id_assessment": r["id_assessment"], "module_presentation": r["code_module"] + "-" + r["code_presentation"],
                       "assessment_type": r["assessment_type"], "due_day": q(r["date"]), "weight": r["weight"]})
    due = {a["id_assessment"]: a for a in assess}
    reg = {(r["code_module"], r["code_presentation"], r["id_student"]): r for r in raw("studentRegistration")}

    # weekly activity first: registrations get totals from it
    weekly, clicks, weeks = [], defaultdict(int), defaultdict(int)
    info = raw("studentInfo")
    unreg = {}
    for r in info:
        g = reg[(r["code_module"], r["code_presentation"], r["id_student"])]
        unreg["%s-%s:%s" % (r["code_module"], r["code_presentation"], r["id_student"])] = q(g["date_unregistration"])
    for r in raw("studentvle-weekly"):
        key = "%s-%s:%s" % (r["code_module"], r["code_presentation"], r["id_student"])
        wk = "%s:%s" % (key, r["week"])
        row = {"activity_id": wk, "registration": key, "week": r["week"], "clicks": r["sum_click"], "days_active": r["days_active"]}
        u = unreg.get(key)
        if u and int(r["week"]) * 7 > int(u) + 7:
            row["clicks"] = H.hold("fact_weekly_activity", wk, "clicks", r["sum_click"], "HOLD-AFTER-EXIT",
                                   "clicks in week %s, more than a week after the student unregistered (day %s)" % (r["week"], u))
        else:
            clicks[key] += int(r["sum_click"])
            weeks[key] += 1
        weekly.append(row)

    results, scores, late = [], defaultdict(list), defaultdict(int)
    mp_of = {}
    for r in info:
        mp_of.setdefault(r["id_student"], set()).add(r["code_module"] + "-" + r["code_presentation"])
    for r in raw("studentAssessment"):
        a = due[r["id_assessment"]]
        key = "%s:%s" % (a["module_presentation"], r["id_student"])
        rid = "%s:%s" % (r["id_assessment"], r["id_student"])
        days_late = int(r["date_submitted"]) - int(a["due_day"]) if a["due_day"] else ""
        row = {"result_id": rid, "id_assessment": r["id_assessment"], "registration": key, "submitted_day": r["date_submitted"],
               "days_late": days_late, "banked": r["is_banked"], "score": r["score"], "passed": ""}
        if r["score"] == "?":
            row["score"] = H.hold("fact_result", rid, "score", "?", "HOLD-MISSING", "submitted, but no score recorded")
        else:
            row["passed"] = int(float(r["score"]) >= 40)
            if a["assessment_type"] != "Exam":
                scores[key].append(float(r["score"]))
        if days_late != "" and days_late > 0:
            late[key] += 1
        results.append(row)

    regs = []
    for r in info:
        mp = r["code_module"] + "-" + r["code_presentation"]
        key = "%s:%s" % (mp, r["id_student"])
        g = reg[(r["code_module"], r["code_presentation"], r["id_student"])]
        imd = q(r["imd_band"])
        row = {"registration": key, "module_presentation": mp, "id_student": r["id_student"], "gender": r["gender"],
               "region": r["region"], "highest_education": r["highest_education"],
               "imd_band": imd + "%" if imd and not imd.endswith("%") else imd,   # the source writes one band as "10-20"
               "age_band": {"55<=": "55+"}.get(r["age_band"], r["age_band"]), "previous_attempts": r["num_of_prev_attempts"],
               "studied_credits": r["studied_credits"], "disability": int(r["disability"] == "Y"),
               "final_result": r["final_result"], "result_rank": RESULT_ORDER[r["final_result"]],
               "registered_day": q(g["date_registration"]), "unregistered_day": q(g["date_unregistration"]),
               "withdrew": int(r["final_result"] == "Withdrawn"), "passed": int(r["final_result"] in ("Pass", "Distinction")),
               "total_clicks": clicks.get(key, 0), "active_weeks": weeks.get(key, 0),
               "avg_score": "%.1f" % (sum(scores[key]) / len(scores[key])) if scores[key] else "",
               "late_submissions": late.get(key, 0)}
        if g["date_registration"] == "?":
            H.hold("fact_registration", key, "registered_day", "?", "HOLD-MISSING", "no registration date recorded")
        if r["final_result"] == "Withdrawn" and not row["unregistered_day"]:
            H.hold("fact_registration", key, "unregistered_day", "?", "HOLD-CONFLICT", "marked Withdrawn, but no unregistration date")
        if r["final_result"] != "Withdrawn" and row["unregistered_day"]:
            row["unregistered_day"] = H.hold("fact_registration", key, "unregistered_day", g["date_unregistration"], "HOLD-CONFLICT",
                                             "an unregistration date, but the result is %s" % r["final_result"])
        regs.append(row)

    exlib.write(os.path.join(T, "dim_module.csv"), list(mods[0]), mods)
    exlib.write(os.path.join(T, "dim_assessment.csv"), list(assess[0]), assess)
    exlib.write(os.path.join(T, "fact_registration.csv"), list(regs[0]), regs)
    exlib.write(os.path.join(T, "fact_result.csv"), list(results[0]), results)
    exlib.write(os.path.join(T, "fact_weekly_activity.csv"), list(weekly[0]), weekly)
    exlib.write(os.path.join(HERE, "holds.csv"), exlib.HOLD_COLS, H.rows)
    print("%d module presentations, %d registrations, %d results, %d student-weeks, %d holds"
          % (len(mods), len(regs), len(results), len(weekly), len(H.rows)))


if __name__ == "__main__":
    main()
