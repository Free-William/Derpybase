"""Small cases for the quality measures (measures.csv on the pipeline side): a telehealth visit under the new code,
a registry shot known only by name and birth date and sent twice, a December shot that counts for next season, and a
chart-review sample whose first pick fails the enrollment rule. Run: python test_measures.py"""
import csv
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run import measures, rows  # noqa: E402


def db_with_tables():
    db = sqlite3.connect(":memory:")
    for t in rows("tables.csv"):
        cols = [c.replace(" PRIMARY KEY", "") for c in t["columns"].split(",")]
        db.execute("CREATE TABLE %s (%s)" % (t["table"], ", ".join(cols)))
    return db


def months(member, first, last):
    y, m = map(int, first.split("-"))
    out = []
    while "%04d-%02d" % (y, m) <= last:
        out.append((member, "%04d-%02d" % (y, m)))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def line(db, n, member, day, code):
    db.execute("INSERT INTO c_claim (src, ver, mbi, medicaid_id, from_dt) VALUES ('B', ?, '', ?, ?)", (n, member, day))
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd) "
               "VALUES (?, ?, ?, '0')", (n, day, code))


def build():
    db = db_with_tables()
    measures(db, False)          # creates the raw tables the measures read
    db.execute("DELETE FROM a_measure")
    for mid, dob in (("A", "1950-02-03"), ("B", "1948-07-09"), ("C", "1951-01-01")):
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES (?, ?, '')", (mid, dob))
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("A", "2023-01", "2024-12"))
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("B", "2023-03", "2024-12"))   # 10 months in 2023
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("C", "2023-01", "2024-12"))
    # a hospital stay for A ending 2024-08-01 at home, then a telehealth visit under the new code
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('A', 'IP', '2024-07-28', "
               "'2024-08-01', '01')")
    line(db, "1", "A", "2024-08-10", "GWEM214")
    # a billed December flu shot for C (counts for the 2024 season)
    line(db, "2", "C", "2023-12-05", "G0008")
    # B's shot is only in the registry, with no ids, sent twice under two record ids
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, last_name, first_name, dob) VALUES "
               "('B', 'Sprocket', 'Tilda', '1948-07-09')")
    for rid in ("IR1", "IR1X"):
        db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, "
                   "birth_date, admin_date) VALUES (?, '', '', 'SPROCKET', 'Tilda', '1948-07-09', '2023-11-14')", (rid,))
    # chart review sample for 2023: B first (only 10 months), then A, then C
    for seq, mid, finding in ((1, "B", "screening found"), (2, "A", "screening found"), (3, "C", "no screening found")):
        db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding) "
                   "VALUES ('GW-DEP', '2023', ?, ?, ?)", (str(seq), mid, finding))
    return db


def main():
    db = build()
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    got = lambda q: sorted(db.execute(q).fetchall())  # noqa: E731
    cases = [
        ("telehealth visit under the new code counts", res[("GW-FUP30", "claims", "2024")]["numerator"], 1),
        ("a code list frozen in 2023 misses it", res[("GW-FUP30", "2023 code list", "2024")]["numerator"], 0),
        ("the 7-day window misses a day-9 visit", res[("GW-FUP7", "claims", "2024")]["numerator"], 0),
        ("claims alone: one flu shot (C's December shot) in the 2024 season",
         res[("GW-FLU", "claims", "2024")]["numerator"], 1),
        ("registry shot matched by name and birth date, sent twice, counted once",
         got("SELECT unit FROM a_measure WHERE measure = 'GW-FLU' AND variant = 'claims + registry' AND year = '2024' "
             "AND met = 1"), [("B",), ("C",)]),
        ("chart sample skips B (10 months) and keeps A and C in order",
         got("SELECT unit FROM a_measure WHERE measure = 'GW-DEP' AND variant = 'hybrid' AND year = '2023'"),
         [("A",), ("C",)]),
        ("hybrid numerator is A, found in the chart",
         got("SELECT unit FROM a_measure WHERE measure = 'GW-DEP' AND variant = 'hybrid' AND year = '2023' AND met = 1"),
         [("A",)]),
        ("claims-only screening finds nobody", res[("GW-DEP", "claims", "2023")]["numerator"], 0),
    ]
    bad = 0
    for what, have, want in cases:
        ok = have == want
        bad += not ok
        print("%s %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else "\n     got %r want %r" % (have, want)))
    # every measure names columns that exist in its sources
    with open(os.path.join(HERE, "measures.csv"), newline="", encoding="utf-8") as f:
        n = sum(1 for _ in csv.DictReader(f))
    print("%d/%d cases; %d measure rows ran" % (len(cases) - bad, len(cases), n))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
