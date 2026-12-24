"""Reality checks on a tiny hand-made load: each rule fires on its case, flag ids hold still across runs, a flag
whose evidence goes away is kept as "evidence changed" (never deleted), and a Studio extract round-trips.

Standard library only:  python test_reality.py"""
import csv
import gzip
import os
import sqlite3
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reality  # noqa: E402
import export  # noqa: E402

bad = 0


def ok(cond, what):
    global bad
    if not cond:
        bad += 1
    print(("ok   " if cond else "FAIL ") + what)


def load():
    db = sqlite3.connect(":memory:", isolation_level=None)
    for t in csv.DictReader(open(os.path.join(HERE, "..", "tables.csv"), encoding="utf-8")):
        db.execute("CREATE TABLE %s (%s)" % (t["table"], ", ".join(t["columns"].split(","))))
    cols = {}
    for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "spec", "layouts.csv"), encoding="utf-8")):
        cols.setdefault(r["feed"], []).append(r["column"])
    for feed, cs in cols.items():   # the raw tables as the stage stage makes them: every column as text
        db.execute("CREATE TABLE raw_%s (%s, _drop, _file, _line INTEGER, _held)" % (feed, ", ".join(cs)))
    members = [("G1", "1960-05-01", "1", ""), ("G2", "1955-02-01", "1", ""), ("G3", "1950-01-01", "2", "2025-03-01"),
               ("G4", "1970-07-01", "2", "")]
    db.executemany("INSERT INTO c_member (medicaid_id, dob, sex, death) VALUES (?,?,?,?)", members)
    db.executemany("INSERT INTO raw_MCD_ROSTER (medicaid_id, sex, _drop, _file, _line) VALUES (?,?,'2025-01','r.csv',1)",
                   [(m[0], m[2]) for m in members])
    claims = [  # chain, member, src, type, from, thru, status
        ("A1", "G1", "A", "60", "2025-01-05", "2025-01-09", "01"),   # arm taken off
        ("A2", "G1", "A", "60", "2025-02-10", "2025-02-12", "01"),   # surgery on the same hand
        ("A3", "G2", "A", "60", "2025-04-01", "2025-04-03", "01"),   # uterus removed, recorded male
        ("B1", "G3", "B", "71", "2025-03-20", "2025-04-01", ""),     # seen after death
        ("B2", "G4", "B", "71", "2025-05-01", "2025-05-01", ""),     # ordinary visit, nothing to flag
    ]
    for chain, m, src, typ, f, t, st in claims:
        db.execute("INSERT INTO c_claim (chain, src, ver, medicaid_id, mbi, type_cd, from_dt, thru_dt, status, paid, drop_month) "
                   "VALUES (?,?,?,?,'',?,?,?,?,100,'2025-06')", (chain, src, chain + "v", m, typ, f, t, st))
        db.execute("INSERT INTO c_ver (chain, ver, src, drop_month) VALUES (?,?,?,'2025-06')", (chain, chain + "v", src))
    db.executemany("INSERT INTO c_px VALUES (?,?,?)", [("A1v", "0X6F0Z2", "2025-01-05"), ("A2v", "0PSQ04Z", "2025-02-10"),
                                                       ("A3v", "0UT94ZZ", "2025-04-01")])
    db.executemany("INSERT INTO c_dx VALUES (?,?)", [("A1v", "S58112A"), ("A2v", "S6292XA"), ("B2v", "I10")])
    return db


def flags(db):
    return {f: (rule, status) for f, rule, status in db.execute("SELECT flag, rule, status FROM r_flag")}


ok(reality.check() == [], "rows refer to each other (parts, body map, fixes, rules)")

db = load()
counts = reality.run(db, "run1")
first = flags(db)
by_rule = {}
for rule, _s in first.values():
    by_rule[rule] = by_rule.get(rule, 0) + 1
ok(by_rule.get("R01") == 1, "R01: surgery on a hand after the arm was taken off (got %s)" % by_rule.get("R01"))
ok(by_rule.get("R02") == 1, "R02: uterus procedure on a robot every roster records as male (got %s)" % by_rule.get("R02"))
ok(by_rule.get("R03") == 1, "R03: care after death (got %s)" % by_rule.get("R03"))
ok(not any(r in by_rule for r in ("R04", "R05", "R06", "R07")), "no other rule fires on clean rows: %s" % by_rule)
ok(all(s == "open" for _r, s in first.values()), "every new flag is open")
r01 = [f for f, (r, _s) in first.items() if r == "R01"][0]
ok(r01 == reality.flag_id("R01", "G1", "A1", "A2"), "flag id is the rule plus a hash of robot and both claims")

reality.run(db, "run2")
ok(flags(db) == first, "a second run gives the same flags, same ids, same status")

db.execute("DELETE FROM c_claim WHERE chain = 'A2'")          # the hand surgery was cancelled
reality.run(db, "run3")
now = flags(db)
ok(r01 in now and now[r01][1] == "evidence changed", "cancelled evidence: the flag stays, marked evidence changed")
ok(db.execute("SELECT count(*) FROM r_flag_log WHERE flag = ? AND status = 'evidence changed'", (r01,)).fetchone()[0] == 1,
   "r_flag_log says when the evidence changed")

db.execute("INSERT INTO c_claim (chain, src, ver, medicaid_id, mbi, type_cd, from_dt, thru_dt, status, paid, drop_month) "
           "VALUES ('A2','A','A2v','G1','','60','2025-02-10','2025-02-12','01',100,'2025-07')")
reality.run(db, "run4")
ok(flags(db)[r01][1] == "open", "evidence back: the same flag opens again")

out = reality.trace(db, per_rule=5)
one = out["traces"].get(r01)
ok(one is not None and len(one["steps"]) >= 5, "trace: the R01 flag has a step-by-step trace")

with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "t.dsx")
    export.extract(path, {"semantic/rows/datasets.csv": "id\nx\n", "semantic/data/x.csv": "a,b\n1,2\n"}, "test")
    head = export.open_extract(path)
    ok(head["format"] == "derpybase-studio-extract" and len(head["parts"]) == 2, "extract round-trips with checksums")
    with zipfile.ZipFile(path) as z:
        ok(z.namelist()[0] == "extract.json" and all(i.compress_type == zipfile.ZIP_STORED for i in z.infolist()),
           "extract.json comes first and every part is stored, so a browser can read it without a library")
        bytes1 = open(path, "rb").read()
    export.extract(path, {"semantic/rows/datasets.csv": "id\nx\n", "semantic/data/x.csv": "a,b\n1,2\n"}, "test")
    ok(open(path, "rb").read() == bytes1, "the same parts give a byte-identical extract")
    with zipfile.ZipFile(path, "a") as z:
        z.writestr("stray.csv", "x")
    try:
        export.open_extract(path)
        ok(False, "an extra file in the zip is refused")
    except SystemExit:
        ok(True, "an extra file in the zip is refused")

# Independent round. Match both sides and reject plausible neighbouring cases.
probe = load()
def pair(key, second="2025-06-15", ccn="222222", dx=("J189", "J189"), px=("", ""), member=None):
    for i, day in enumerate(("2025-06-01", second)):
        chain = key + str(i)
        probe.execute("INSERT INTO c_claim (chain,src,ver,medicaid_id,type_cd,from_dt,thru_dt,ccn,pdx,drop_month) "
                      "VALUES (?,'A',?,?,'60',?,date(?,'+4 days'),?,?,'2025-08')",
                      (chain, chain, member or key, day, day, ccn if i else "111111", dx[i]))
        probe.execute("INSERT INTO c_dx VALUES (?,?)", (chain, dx[i]))
        if px[i]:
            probe.execute("INSERT INTO c_px VALUES (?,?,?)", (chain, px[i], day))


pair("beds", "2025-06-03")
pair("oneNight", "2025-06-04")
pair("transfer", "2025-06-05")
pair("sameFacility", "2025-06-03", "111111")
pair("weeks", dx=("Z3A34", "Z3A12"))
pair("revision", dx=("Z3A34", "Z3A32"))
pair("unspecified", dx=("Z3A34", "Z3A00"))
pair("later", "2025-09-01", dx=("Z3A34", "Z3A12"))
pair("birth", dx=("O80", "O80"), member="birth")
probe.execute("INSERT INTO c_member (medicaid_id,dob) VALUES ('birth','1945-06-01')")
pair("separate", "2026-06-01", dx=("O80", "O80"))
pair("kidney", px=("0TT00ZZ", "0TT00ZZ"))
pair("opposite", px=("0TT00ZZ", "0TT10ZZ"))
pair("knee", px=("0Y6D0Z1", ""), dx=("I739", "S82002A"))
pair("below", px=("0Y6J0Z1", ""), dx=("I739", "S82002A"))
pair("heel", dx=("Z89512", "S92002A"))
pair("otherFoot", dx=("Z89511", "S92002A"))
reality.run(probe)
actual = set(probe.execute("SELECT rule,a_chain,b_chain FROM r_flag WHERE member NOT IN ('G1','G2','G3','G4')"))
expected = {(rule, key + "0", key + "1") for rule, key in
            [("R08", "beds"), ("R09", "weeks"), ("R10", "birth"), ("R11", "kidney"),
             ("R01", "knee"), ("R01", "heel")]} | {("R12", "", "birth0"), ("R12", "", "birth1")}
ok(actual == expected, "blind pairs and near misses, difference %s" % (actual ^ expected))

with tempfile.TemporaryDirectory() as tmp:
    with gzip.open(os.path.join(tmp, "reality_planted.csv.gz"), "wt") as ledger:
        ledger.write("scenario,claims\nCB01,CB011 CB012\n")
    with gzip.open(os.path.join(tmp, "claim_versions.csv.gz"), "wt") as versions:
        versions.write("claim_id,cur_clm_uniq_id\nCB012,b\nRother,unused\nCB011,a\n")
    ok(reality.planted(tmp)[0]["files_ids"] == "a b", "trace follows the ledger in order for any claim prefix")

print("%d failed" % bad)
sys.exit(1 if bad else 0)
