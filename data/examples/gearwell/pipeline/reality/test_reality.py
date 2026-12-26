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
    export.extract(path, {"semantic/rows/datasets.csv": "id\nx\n", "semantic/data/x.csv": "a,b\n1,2\n"}, "test")
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with zipfile.ZipFile(path, "a") as z:
            z.writestr("semantic/data/x.csv", "a,b\n9,9\n")
    try:
        export.open_extract(path)
        ok(False, "a part written twice is refused")
    except SystemExit:
        ok(True, "a part written twice is refused")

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
# Codex on DERPY: a missing part, then a code that needs it (and a control on the other side)
pair("foot", dx=("Z89431", "S92351A"))
pair("toe", dx=("Z89512", "S92512A"))
pair("sideways", dx=("Z89431", "S92512A"))
pair("womb", dx=("Z90710", "D250"), member="womb")
pair("spleen", dx=("Z9081", "D735"))
pair("ovary", dx=("Z90722", "N8311"), member="ovary")
probe.executemany("INSERT INTO c_member (medicaid_id,dob,sex) VALUES (?,?,'2')", [("womb", "1960-01-01"), ("ovary", "1960-01-01")])
# Two same-day lines from one doctor with one code share a claim chain; only the originals show both blood types
probe.execute("INSERT INTO c_claim (chain,src,ver,medicaid_id,type_cd,from_dt,thru_dt,pdx,drop_month) "
              "VALUES ('blood0','B','bloodB','blood','71','2025-06-01','2025-06-01','Z6741','2025-08')")
for ver, dx in (("bloodA", "Z6741"), ("bloodB", "Z6730")):
    probe.execute("INSERT INTO c_ver (chain,ver,src,adj,from_dt,drop_month) VALUES ('blood0',?,'B','0','2025-06-01','2025-08')", (ver,))
    probe.execute("INSERT INTO c_dx VALUES (?,?)", (ver, dx))
reality.run(probe)
AGE_BIRTH = set(probe.execute("SELECT rule,a_chain,b_chain FROM r_flag WHERE rule = 'R06' AND member = 'birth'"))
ok(len(AGE_BIRTH) == 2, "a delivery at 80 is flagged on both claims (R06)")
actual = set(probe.execute("SELECT rule,a_chain,b_chain FROM r_flag WHERE member NOT IN ('G1','G2','G3','G4')"))
expected = {(rule, key + "0", key + "1") for rule, key in
            [("R08", "beds"), ("R10", "weeks"), ("R09", "birth"), ("R01", "kidney"),
             ("R01", "knee"), ("R01", "heel"), ("R01", "foot"), ("R01", "toe"), ("R01", "womb"),
             ("R01", "spleen"), ("R01", "ovary")]} | AGE_BIRTH | {("R13", "blood0", "blood0")}
ok(actual == expected, "blind pairs and near misses, difference %s" % (actual ^ expected))

with tempfile.TemporaryDirectory() as tmp:
    with gzip.open(os.path.join(tmp, "reality_planted.csv.gz"), "wt") as ledger:
        ledger.write("scenario,claims\nCB01,CB011 CB012\n")
    with gzip.open(os.path.join(tmp, "claim_versions.csv.gz"), "wt") as versions:
        versions.write("claim_id,cur_clm_uniq_id\nCB012,b\nRother,unused\nCB011,a\n")
    ok(reality.planted(tmp)[0]["files_ids"] == "a b", "trace follows the ledger in order for any claim prefix")

# Blind-round rule coverage (R01 lower-leg/eye, R02 M/F normalization, R05 non-face-to-face exclusion, R06 O80, R08, R11, R12)
db2 = load()
db2.executemany(
    "INSERT INTO c_member (medicaid_id, dob, sex, death) VALUES (?,?,?,?)",
    [("G5", "1940-01-01", "2", ""), ("G6", "1952-03-01", "1", ""), ("G7", "1955-06-01", "2", ""),
     ("G8", "1950-08-01", "1", ""), ("G9", "1962-09-01", "2", ""), ("G10", "1960-10-01", "2", "")],
)
db2.executemany(
    "INSERT INTO raw_MCD_ROSTER (medicaid_id, sex, _drop, _file, _line) VALUES (?,?,'2025-01','r.csv',1)",
    [("G5", "F"), ("G6", "M"), ("G7", "F"), ("G7", "M"), ("G8", "M"), ("G9", "F"), ("G10", "F")],
)
extra_claims = [
    # G5: O80 delivery at age 85 (R06), plus bilateral enucleation -> lens replacement (R01)
    ("E1", "G5", "A", "60", "2025-02-01", "2025-02-03", "01", "360001"),
    ("E2", "G5", "A", "60", "2025-03-01", "2025-03-03", "01", "360001"),
    ("E3", "G5", "A", "40", "2025-06-01", "2025-06-01", "01", "360001"),
    # G6: simultaneous acute IP stays at two hospitals (R08) + G0506 during stay (NOT R05) + GWEM213 during stay (R05)
    ("E4", "G6", "A", "60", "2025-04-01", "2025-04-08", "01", "360001"),
    ("E5", "G6", "A", "60", "2025-04-03", "2025-04-06", "01", "360002"),
    ("B|G6|2025-04-04|2025-04-04|1234567893|G0506|", "G6", "B", "71", "2025-04-04", "2025-04-04", "", ""),
    ("B|G6|2025-04-05|2025-04-05|1234567893|GWEM213|", "G6", "B", "71", "2025-04-05", "2025-04-05", "", ""),
    # G7: conflicting M/F roster rows -> R02 must NOT fire on prostate resection
    ("E8", "G7", "A", "60", "2025-05-01", "2025-05-03", "01", "360001"),
    # G8: repeated initial-encounter S72001A at routine POS-11 visit 180d after IP (R11)
    ("E9", "G8", "A", "60", "2025-01-10", "2025-01-14", "01", "360001"),
    ("B|G8|2025-07-15|2025-07-15|1234567893|GWEM213|", "G8", "B", "71", "2025-07-15", "2025-07-15", "", ""),
    # G9: kidney transplant -> dialysis 120d later with NO T861* (R12 fires)
    ("E11", "G9", "A", "60", "2025-02-01", "2025-02-06", "01", "360001"),
    ("E12", "G9", "A", "40", "2025-06-10", "2025-06-10", "30", "362301"),
    # G10: kidney transplant -> T8611 rejection -> dialysis 120d later (R12 suppressed)
    ("E13", "G10", "A", "60", "2025-02-01", "2025-02-06", "01", "360001"),
    ("E14", "G10", "A", "60", "2025-04-10", "2025-04-12", "01", "360001"),
    ("E15", "G10", "A", "40", "2025-06-10", "2025-06-10", "30", "362301"),
]
for chain, m, src, typ, f, t, st, ccn in extra_claims:
    db2.execute(
        "INSERT INTO c_claim (chain, src, ver, medicaid_id, mbi, type_cd, from_dt, thru_dt, status, paid, ccn, drop_month) "
        "VALUES (?,?,?,?,'',?,?,?,?,100,?,'2025-08')",
        (chain, src, chain + "v", m, typ, f, t, st, ccn),
    )
    db2.execute("INSERT INTO c_ver (chain, ver, src, drop_month) VALUES (?,?,?,'2025-08')", (chain, chain + "v", src))
db2.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, claims, transfers, status, paid, via_ed) "
            "VALUES ('G6','IP','2025-04-01','2025-04-08','360001',1,0,'01',100,0)")
db2.executemany(
    "INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_pos_cd, clm_line_hcpcs_cd, rndrg_prvdr_npi_num, _drop, _file, _line) VALUES (?,?,?,'1234567893','2025-08','c5.csv',1)",
    [("B|G6|2025-04-04|2025-04-04|1234567893|G0506|v", "11", "G0506"), ("B|G6|2025-04-05|2025-04-05|1234567893|GWEM213|v", "11", "GWEM213"), ("B|G8|2025-07-15|2025-07-15|1234567893|GWEM213|v", "11", "GWEM213")],
)
db2.executemany(
    "INSERT INTO c_px VALUES (?,?,?)",
    [("E2v", "08T0XZZ", "2025-03-01"), ("E2v", "08T1XZZ", "2025-03-01"), ("E3v", "08RJ3JZ", "2025-06-01"),
     ("E8v", "0VT08ZZ", "2025-05-01"), ("E11v", "0TY00Z0", "2025-02-01"), ("E13v", "0TY00Z0", "2025-02-01")],
)
db2.executemany(
    "INSERT INTO c_dx VALUES (?,?)",
    [("E1v", "O80"), ("E3v", "H2511"), ("E9v", "S72001A"), ("B|G8|2025-07-15|2025-07-15|1234567893|GWEM213|v", "S72001A"),
     ("E12v", "Z992"), ("E14v", "T8611"), ("E15v", "Z992")],
)
c2 = reality.run(db2, "blind-test")
f2 = flags(db2)
ok(any(r == "R01" for f, (r, _) in f2.items() if f == reality.flag_id("R01", "G5", "E2", "E3")),
   "R01: right lens replacement after bilateral enucleation")
ok(not any(r == "R02" and "G7" in detail for r, detail in db2.execute("SELECT rule, member FROM r_flag WHERE rule='R02'")),
   "R02: conflicting M/F rows in raw_MCD_ROSTER suppress R02 (normalized M/F vs 1/2)")
ok(c2.get("R05") == 1 and db2.execute("SELECT b_chain FROM r_flag WHERE rule='R05'").fetchone()[0] == "B|G6|2025-04-05|2025-04-05|1234567893|GWEM213|",
   "R05: flags GWEM213 at POS 11 during stay and excludes non-face-to-face G0506")
ok(c2.get("R06") >= 1 and db2.execute("SELECT b_chain FROM r_flag WHERE rule='R06'").fetchone()[0] == "E1",
   "R06: flags O80 delivery on 85-year-old robot")
ok(c2.get("R08") == 1 and db2.execute("SELECT a_chain, b_chain FROM r_flag WHERE rule='R08'").fetchone() == ("E4", "E5"),
   "R08: flags simultaneous non-transfer IP stays at two hospitals")
ok(c2.get("R11") == 1 and db2.execute("SELECT a_chain, b_chain FROM r_flag WHERE rule='R11'").fetchone() == ("E9", "B|G8|2025-07-15|2025-07-15|1234567893|GWEM213|"),
   "R11: flags repeated initial-encounter S72001A at routine office visit 180d after IP")
ok(c2.get("R12") == 1 and db2.execute("SELECT member, b_chain FROM r_flag WHERE rule='R12'").fetchone() == ("G9", "E12"),
   "R12: flags dialysis after kidney transplant without rejection and suppresses when T8611 is present")

# C84 review (Antigravity on DERPY, Codex on DERPY): false flags on clean rows, and contradictions that slipped past
c84 = load()


def claim(chain, member, src, typ, f, t, st="01", ccn="", dx=(), px=(), ver=None, adj="0"):
    ver = ver or chain + "v"
    c84.execute("INSERT INTO c_claim (chain, src, ver, medicaid_id, mbi, type_cd, from_dt, thru_dt, status, paid, ccn, drop_month) "
                "VALUES (?,?,?,?,'',?,?,?,?,100,?,'2025-08')", (chain, src, ver, member, typ, f, t, st, ccn))
    c84.execute("INSERT INTO c_ver (chain, ver, src, adj, from_dt, drop_month) VALUES (?,?,?,?,?,'2025-08')", (chain, ver, src, adj, f))
    c84.executemany("INSERT INTO c_dx VALUES (?,?)", [(ver, d) for d in dx])
    c84.executemany("INSERT INTO c_px VALUES (?,?,?)", [(ver, x, f) for x in px])


people = [("N0", "2025-01-01", "2"), ("N1", "1980-01-01", "2"), ("T10", "2012-06-01", "2"), ("T9", "2012-06-02", "2"),
          ("PB", "2025-03-01", "1"), ("HD", "1950-01-01", "1"), ("HS", "1950-01-01", "1"), ("MD", "1960-01-01", "2"),
          ("BT", "1960-01-01", "2"), ("BL", "1960-01-01", "2"), ("ED", "1950-01-01", "1"), ("WK", "1990-01-01", "2"),
          ("WC", "1990-01-01", "2"), ("KK", "1960-01-01", "1"), ("MM", "1990-01-01", "1"), ("SN", "1950-01-01", "1"),
          ("EX", "1940-01-01", "1")]
c84.executemany("INSERT INTO c_member (medicaid_id, dob, sex) VALUES (?,?,?)", people)
c84.executemany("INSERT INTO raw_MCD_ROSTER (medicaid_id, sex, _drop, _file, _line) VALUES (?,?,'2025-01','r.csv',1)",
                [(m, "M" if sx == "1" else "F") for m, _d, sx in people])
claim("n0", "N0", "A", "60", "2025-01-01", "2025-01-03", dx=("Z3800",))          # a newborn's own birth: clean
claim("n1", "N1", "B", "71", "2025-03-01", "2025-03-01", dx=("P0739",))          # perinatal code on an adult: a question
claim("t10", "T10", "A", "60", "2022-06-01", "2022-06-03", dx=("O80",))          # delivery on the 10th birthday: clean
claim("t9", "T9", "A", "60", "2022-06-01", "2022-06-03", dx=("O80",))            # the day before the 10th birthday
claim("pb", "PB", "B", "71", "2020-01-01", "2020-01-01", dx=("I10",))            # care before birth
# HD: a held roster row says the robot died; HS: a held roster row says female (both must be ignored)
c84.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, sex, death_date, _drop, _file, _line, _held) VALUES ('HS','F','','2025-02','r.csv',2,'HOLD-BAD-DATE')")
claim("hs", "HS", "A", "60", "2025-04-01", "2025-04-03", px=("0UT94ZZ",))       # hysterectomy, recorded male
# MD: the contradiction sits only on the Medicaid claim's second code
claim("md", "MD", "M", "IP", "2025-02-01", "2025-02-03", ver="MCD1")
c84.execute("INSERT INTO raw_MCD_CLAIMS (claim_id, dx1, dx2, _drop, _file, _line) VALUES ('MCD1','I10','Z3800','2025-08','m.csv',1)")
# BT: a typo corrected by adjustment (now Z6710 everywhere): clean. BL: a conflict that arrives on an adjustment
claim("bt1", "BT", "B", "71", "2025-01-01", "2025-01-01", dx=("Z6741",), ver="bt1a")
claim("bt2", "BT", "B", "71", "2025-03-01", "2025-03-01", dx=("Z6710",))
c84.execute("DELETE FROM c_claim WHERE chain = 'bt1'")
claim("bt1", "BT", "B", "71", "2025-01-01", "2025-01-01", dx=("Z6710",), ver="bt1b", adj="2")
claim("bl1", "BL", "B", "71", "2025-01-01", "2025-01-01", dx=("Z6741",))
claim("bl2", "BL", "B", "71", "2025-03-01", "2025-03-01", dx=("Z6741",), ver="bl2a")
c84.execute("DELETE FROM c_claim WHERE chain = 'bl2'")
claim("bl2", "BL", "B", "71", "2025-03-01", "2025-03-01", dx=("Z6730",), ver="bl2b", adj="2")
# ED: an emergency visit (revenue 0451) 120 days after a hip fracture admission: not a stale initial encounter
claim("ed1", "ED", "A", "60", "2025-01-01", "2025-01-05", dx=("S72001A",))
claim("ed2", "ED", "A", "40", "2025-05-01", "2025-05-01", dx=("S72001A",))
c84.execute("INSERT INTO raw_CCLF2 (cur_clm_uniq_id, clm_line_prod_rev_ctr_cd, _drop, _file, _line) VALUES ('ed2v','0451','2025-08','c2.csv',1)")
claim("wk1", "WK", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A12",))        # 22 weeks in one day
claim("wk2", "WK", "B", "71", "2025-01-02", "2025-01-02", dx=("Z3A34",))
claim("wc1", "WC", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A30",))        # four weeks in 28 days: clean
claim("wc2", "WC", "B", "71", "2025-01-29", "2025-01-29", dx=("Z3A34",))
claim("kk1", "KK", "A", "60", "2025-01-01", "2025-01-05", px=("0TT20ZZ",))     # both kidneys out, twice
claim("kk2", "KK", "A", "60", "2025-04-01", "2025-04-05", px=("0TT20ZZ",))
claim("mm", "MM", "A", "60", "2025-04-01", "2025-04-03", dx=("O80",))           # a delivery, recorded male
claim("sn1", "SN", "A", "60", "2025-03-01", "2025-03-10", ccn="360001")          # hospital and nursing facility at once
claim("sn2", "SN", "A", "20", "2025-03-03", "2025-03-20", ccn="365001")
claim("ex1", "EX", "A", "60", "2025-06-01", "2025-06-05", st="20", ccn="360001")  # expired, while a SNF claim runs on
claim("ex2", "EX", "A", "20", "2025-05-20", "2025-06-15", ccn="365001")
reality.run(c84)
got = {}
for rule, member, kind in c84.execute("SELECT rule, member, kind FROM r_flag"):
    got.setdefault(member, set()).add((rule, kind))
ok("N0" not in got and "T10" not in got, "R06: a newborn's own birth code and a delivery on the 10th birthday are clean (%s)" % got.get("N0", got.get("T10")))
ok(got.get("N1") == {("R06", "question")}, "R06: a perinatal code on an adult is a question, not a verdict (%s)" % got.get("N1"))
ok(got.get("T9") == {("R06", "impossible")}, "R06: a delivery the day before the 10th birthday (%s)" % got.get("T9"))
ok(got.get("PB") == {("R14", "impossible")}, "R14: care before birth (%s)" % got.get("PB"))
ok(got.get("HS") == {("R02", "question")}, "R02: a held roster row does not hide the question (%s)" % got.get("HS"))
ok(("R06", "impossible") in got.get("MD", set()), "the Medicaid claim's second code is read (%s)" % got.get("MD"))
ok("BT" not in got, "R13: a blood type corrected by adjustment is clean (%s)" % got.get("BT"))
ok(got.get("BL") == {("R13", "question")}, "R13: a blood type conflict that arrives on an adjustment (%s)" % got.get("BL"))
ok("ED" not in got, "R11: an emergency visit (0451) is not a stale initial encounter (%s)" % got.get("ED"))
ok(got.get("WK") == {("R10", "question")} and "WC" not in got, "R10: 22 weeks in one day, not 4 weeks in 28 days (%s, %s)" % (got.get("WK"), got.get("WC")))
ok(("R01", "impossible") in got.get("KK", set()), "R01: both kidneys removed twice (%s)" % got.get("KK"))
ok(got.get("MM") == {("R02", "question")}, "R02: a delivery recorded male (%s)" % got.get("MM"))
ok(got.get("SN") == {("R08", "impossible")}, "R08: a hospital and a nursing facility at once (%s)" % got.get("SN"))
ok(("R04", "impossible") in got.get("EX", set()), "R04: a claim that runs on past an expired discharge (R08 too: the two stays overlap) (%s)" % got.get("EX"))

# A load without the Medicaid claims feed, and a Part B table made from fewer columns, still runs (antigravity re-run)
thin = load()
thin.execute("DROP TABLE raw_MCD_CLAIMS")
thin.execute("DROP TABLE raw_CCLF5")
thin.execute("CREATE TABLE raw_CCLF5 (cur_clm_uniq_id, clm_dgns_1_cd, _drop, _file, _line INTEGER, _held)")
try:
    reality.run(thin)
    ok(True, "a load missing a feed or columns still runs the checks")
except sqlite3.OperationalError as e:
    ok(False, "a load missing a feed or columns still runs the checks: %s" % e)

# Antigravity's deep audit (G1-G11): each with its clean control
dp = load()


def put(chain, member, src, typ, f, t, st="01", ccn="", dx=(), px=(), ver=None, adj="0", paid=100, mbi=""):
    ver = ver or chain + "v"
    dp.execute("DELETE FROM c_claim WHERE chain = ?", (chain,))
    dp.execute("INSERT INTO c_claim (chain, src, ver, medicaid_id, mbi, type_cd, from_dt, thru_dt, status, paid, ccn, drop_month) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,'2025-08')", (chain, src, ver, member, mbi, typ, f, t, st, paid, ccn))
    dp.execute("INSERT INTO c_ver (chain, ver, src, adj, from_dt, drop_month) VALUES (?,?,?,?,?,'2025-08')", (chain, ver, src, adj, f))
    dp.executemany("INSERT INTO c_dx VALUES (?,?)", [(ver, d) for d in dx])
    dp.executemany("INSERT INTO c_px VALUES (?,?,?)", [(ver, x, day or f) for x, day in ((x if isinstance(x, tuple) else (x, None)) for x in px)])


who = [("H1", "1950-01-01", "1", ""), ("H2", "1950-01-01", "1", ""), ("T1", "1960-01-01", "1", ""), ("T2", "1960-01-01", "1", ""),
       ("D1", "1940-01-01", "1", "2025-03-01"), ("E1", "1940-01-01", "1", ""), ("S1", "1940-01-01", "1", ""),
       ("W1", "1990-01-01", "2", ""), ("W2", "1990-01-01", "2", ""), ("W3", "1990-01-01", "2", ""), ("W4", "1990-01-01", "2", ""),
       ("W5", "1990-01-01", "2", ""), ("C1", "1990-01-01", "1", ""), ("C2", "1990-01-01", "2", ""), ("P1", "1960-01-01", "2", ""),
       ("P2", "1960-01-01", "2", ""), ("P3", "2025-01-01", "2", ""), ("K1", "1960-01-01", "1", ""), ("A1", "1990-01-01", "1", ""),
       ("B1", "1960-01-01", "2", "")]
dp.executemany("INSERT INTO c_member (medicaid_id, dob, sex, death) VALUES (?,?,?,?)", who)
dp.executemany("INSERT INTO raw_MCD_ROSTER (medicaid_id, sex, _drop, _file, _line) VALUES (?,?,'2025-01','r.csv',1)",
               [(m, "M" if sx == "1" else "F") for m, _d, sx, _x in who])
# G1: an ER follow-up whose only office line was held by the gate
put("h1a", "H1", "A", "60", "2025-01-01", "2025-01-05", dx=("S72001A",))
put("h1b", "H1", "B", "71", "2025-05-01", "2025-05-01", dx=("S72001A",))
dp.executemany("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_pos_cd, _drop, _file, _line, _held) VALUES (?,?,'2025-08','c5.csv',?,?)",
               [("h1bv", "23", 1, None), ("h1bv", "11", 2, "HOLD-NEGATIVE-PAID")])
# G2: a repeat transplant whose claim carries the old graft's failure, and a transplant done six weeks into a long stay
put("t1a", "T1", "A", "60", "2025-01-01", "2025-01-10", dx=("T8612",), px=("0TY00Z0",))
put("t1b", "T1", "A", "40", "2025-05-05", "2025-05-05", st="30", dx=("Z992",))
put("t2a", "T2", "A", "60", "2025-01-01", "2025-03-01", px=(("0TY00Z0", "2025-02-15"),))
put("t2b", "T2", "A", "40", "2025-03-05", "2025-03-05", st="30", dx=("Z992",))
# G3: a claim three months after death and an expired discharge, sent with a placeholder end date; three claims after expiry
put("d1a", "D1", "A", "60", "2025-02-20", "2025-03-01", st="20", ccn="360001")
put("d1b", "D1", "B", "71", "2025-06-01", None)
put("e1a", "E1", "A", "60", "2025-02-20", "2025-03-01", st="20", ccn="360001")
for i, f in enumerate(("2025-04-01", "2025-05-01", "2025-06-01")):
    put("e1x%d" % i, "E1", "B", "71", f, f)
# G4: two nursing facilities at once
put("s1a", "S1", "A", "20", "2025-03-01", "2025-03-20", ccn="365001")
put("s1b", "S1", "A", "20", "2025-03-05", "2025-03-25", ccn="365002")
# G5: weeks of pregnancy no pregnancy explains: same day, same claim, 39 days back, 40 days forward; control a new pregnancy 92 days on
put("w1a", "W1", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A10",)); put("w1b", "W1", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A38",))
put("w2a", "W2", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A10", "Z3A38"))
put("w3a", "W3", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A34",)); put("w3b", "W3", "B", "71", "2025-02-09", "2025-02-09", dx=("Z3A22",))
put("w4a", "W4", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A10",)); put("w4b", "W4", "B", "71", "2025-02-10", "2025-02-10", dx=("Z3A38",))
put("w5a", "W5", "B", "71", "2025-01-01", "2025-01-01", dx=("Z3A34",)); put("w5b", "W5", "B", "71", "2025-04-03", "2025-04-03", dx=("Z3A12",))
# G6: a caesarean recorded male; two delivery outcomes 35 days apart
put("c1", "C1", "A", "60", "2025-01-01", "2025-01-03", dx=("O82",))
put("c2a", "C2", "B", "71", "2025-01-01", "2025-01-01", dx=("Z370",)); put("c2b", "C2", "B", "71", "2025-02-05", "2025-02-05", dx=("Z370",))
# G7: an uncovered month that nets to zero; a stay running into an uncovered month
dp.executemany("INSERT INTO c_member_month (member, ym) VALUES (?,?)", [("P1", "2025-01"), ("P2", "2025-01")])
put("p1a", "P1", "M", "PB", "2025-03-01", "2025-03-01", paid=400); put("p1b", "P1", "M", "PB", "2025-03-02", "2025-03-02", paid=-400)
put("p2a", "P2", "M", "IP", "2025-01-25", "2025-02-20", paid=5000)
put("p3a", "P3", "M", "PB", "2024-06-01", "2024-06-01", paid=50)      # before birth: R14 only
# G8: a death only Medicare sent, and a Medicare-only robot; the admitting diagnosis
dp.execute("INSERT INTO c_mbi VALUES ('1AA0AA0AA01', 'K1')")
dp.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, bene_dob, bene_sex_cd, bene_death_dt, _drop, _file, _line) VALUES ('1AA0AA0AA01','1960-01-01','1','2025-02-01','2025-03','c8.csv',1)")
put("k1", "K1", "B", "71", "2025-04-01", "2025-04-01")
dp.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, bene_dob, bene_sex_cd, bene_death_dt, _drop, _file, _line) VALUES ('2BB0BB0BB02','1950-01-01','1','2025-02-01','2025-03','c8.csv',2)")
dp.execute("INSERT INTO c_mbi VALUES ('2BB0BB0BB02', 'mbi:2BB0BB0BB02')")   # conform points a CCLF8-only id at itself
put("mo", "", "B", "71", "2025-04-01", "2025-04-01", mbi="2BB0BB0BB02")
put("a1", "A1", "A", "60", "2025-01-01", "2025-01-03")
dp.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, admtg_dgns_cd, _drop, _file, _line) VALUES ('a1v','O80','2025-08','c1.csv',1)")
# G9: two same-day originals collide on blood type, then one gets a payment update
put("b1", "B1", "B", "71", "2025-01-01", "2025-01-01", dx=("Z6741",), ver="b1a")
dp.execute("INSERT INTO c_ver (chain, ver, src, adj, from_dt, drop_month) VALUES ('b1','b1b','B','0','2025-01-01','2025-08')")
dp.execute("INSERT INTO c_dx VALUES ('b1b','Z6730')")
put("b1", "B1", "B", "71", "2025-01-01", "2025-01-01", dx=("Z6730",), ver="b1c", adj="2")
# Re-review of PR 1240 (Codex and Antigravity on DERPY): office lines by their own date and place, sex 0, the trace's day
for m, start, visit in (("O_BEFORE", 5, 5), ("O_INSIDE", 10, 10), ("O_LATE", 10, 13), ("O_EARLY", 5, 10), ("O_ADMIT", 5, 8), ("O_DISCH", 10, 12)):
    dp.execute("INSERT INTO c_member (medicaid_id, dob, sex, death) VALUES (?, '1950-01-01', '1', '')", (m,))
    dp.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, claims, transfers, status, paid, via_ed) VALUES (?, 'IP', '2025-01-08', '2025-01-12', '360001', 1, 0, '01', 900, 0)", (m,))
    put("A" + m, m, "A", "60", "2025-01-08", "2025-01-12", ccn="360001")
    for j, (d, pos, code) in enumerate(((start, "02", "99214"), (visit, "11", "99213"), (14, "02", "99212")), 1):
        chain = "B|%s|2025-01-%02d|2025-01-14|1234567893|%s|" % (m, start, code)
        put(chain, m, "B", "71", "2025-01-%02d" % start, "2025-01-14", ver="B" + m)
        dp.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, clm_line_from_dt, clm_pos_cd, clm_line_hcpcs_cd, rndrg_prvdr_npi_num, _drop, _file, _line) "
                   "VALUES (?,?,?,?,?,'1234567893','2025-01','c5.csv',?)", ("B" + m, str(j), "2025-01-%02d" % d, pos, code, j))
# two doctors on one claim id with the same code: the office one in person, the other by telehealth (Codex on DERPY)
dp.execute("INSERT INTO c_member (medicaid_id, dob, sex, death) VALUES ('O_NPI', '1950-01-01', '1', '')")
dp.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, claims, transfers, status, paid, via_ed) VALUES ('O_NPI', 'IP', '2025-01-08', '2025-01-12', '360001', 1, 0, '01', 900, 0)")
for npi, pos in (("1111111111", "11"), ("2222222222", "02")):
    put("B|O_NPI|2025-01-10|2025-01-10|%s|99213|" % npi, "O_NPI", "B", "71", "2025-01-10", "2025-01-10", ver="BO_NPI")
    dp.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, clm_line_from_dt, clm_pos_cd, clm_line_hcpcs_cd, rndrg_prvdr_npi_num, _drop, _file, _line) "
               "VALUES ('BO_NPI','1','2025-01-10',?,'99213',?,'2025-01','c5.csv',9)", (pos, npi))
dp.execute("INSERT INTO c_member (medicaid_id, dob, sex, death) VALUES ('X1', '1990-01-01', '1', '')")
dp.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, sex, _drop, _file, _line) VALUES ('X1','M','2025-01','r.csv',1)")
dp.execute("INSERT INTO c_mbi VALUES ('3CC0CC0CC03', 'X1')")
dp.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, bene_dob, bene_sex_cd, bene_death_dt, _drop, _file, _line) VALUES ('3CC0CC0CC03','1990-01-01','2','','2025-03','c8.csv',3)")
put("x1", "X1", "A", "60", "2025-01-01", "2025-01-03", dx=("O80",))
dp.execute("INSERT INTO c_mbi VALUES ('4DD0DD0DD04', 'mbi:4DD0DD0DD04')")
dp.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, bene_dob, bene_sex_cd, bene_death_dt, _drop, _file, _line) VALUES ('4DD0DD0DD04','1990-01-01','0','','2025-03','c8.csv',4)")
put("x2", "", "A", "60", "2025-01-01", "2025-01-03", dx=("O80",), mbi="4DD0DD0DD04")
reality.run(dp)
hit = {}
for rule, member in dp.execute("SELECT rule, member FROM r_flag"):
    hit.setdefault(member, []).append(rule)
ok("H1" not in hit, "G1 R11: a held office line doesn't make an ER follow-up stale (%s)" % hit.get("H1"))
ok(hit.get("T1") == ["R12"], "G2 R12: a failure code on the repeat transplant's own claim explains nothing later (%s)" % hit.get("T1"))
ok("T2" not in hit, "G2 R12: dialysis 18 days after the transplant day is not 60 days on (%s)" % hit.get("T2"))
ok(sorted(hit.get("D1", [])) == ["R03", "R04"], "G3: a claim with a placeholder end date after death and expiry (%s)" % hit.get("D1"))
e1 = dp.execute("SELECT detail FROM r_flag WHERE member = 'E1' AND rule = 'R04'").fetchall()
ok(len(e1) == 1 and "3 later claims" in e1[0][0] and "paid 300.00" in e1[0][0], "G3 R04: one flag counts every claim after an expired discharge and what was paid (%s)" % e1)
ok(hit.get("S1") == ["R08"], "G4 R08: two nursing facilities at once (%s)" % hit.get("S1"))
ok(all(hit.get(m) == ["R10"] for m in ("W1", "W2", "W3", "W4")) and "W5" not in hit,
   "G5 R10: same day, same claim, 39 days back, 40 days on; a new pregnancy 92 days on is clean (%s)" % {m: hit.get(m) for m in ("W1", "W2", "W3", "W4", "W5")})
ok(hit.get("C1") == ["R02"] and hit.get("C2") == ["R09"], "G6: a caesarean recorded male (R02), two delivery outcomes 35 days apart (R09) (%s, %s)" % (hit.get("C1"), hit.get("C2")))
ok("P1" not in hit and hit.get("P2") == ["R07"] and hit.get("P3") == ["R14"],
   "G7 R07: a month that nets to zero is clean, a stay's uncovered tail is flagged, care before birth is R14's alone (%s, %s, %s)" % (hit.get("P1"), hit.get("P2"), hit.get("P3")))
ok(hit.get("K1") == ["R03"] and hit.get("mbi:2BB0BB0BB02") == ["R03"], "G8: deaths only Medicare sent count, for a member and a Medicare-only robot (%s, %s)" % (hit.get("K1"), hit.get("mbi:2BB0BB0BB02")))
ok(hit.get("A1") == ["R02"], "G8: the admitting diagnosis is read (a delivery recorded male) (%s)" % hit.get("A1"))
ok(hit.get("B1") == ["R13"], "G9 R13: a payment update on one line doesn't hide the collision (%s)" % hit.get("B1"))
frames = reality.rows("frames.csv")
step = [fr for fr in frames if "r_bodymap" in fr["sql"] and "'code'" in fr["sql"]][0]
fl = dp.execute("SELECT flag FROM r_flag WHERE member = 'C1'").fetchone()[0]
t = reality.trace_one(dp, fl, frames, reality.rows("fixes.csv"))
codes = [r for st in t["steps"] if st["caption"] == step["caption"] for r in st["rows"]]
ok(any("O82" in str(r) for r in codes), "G11 the trace shows the body-map row a code matched (%s)" % codes)
fl = dp.execute("SELECT flag FROM r_flag WHERE member = 'C2'").fetchone()[0]
fx = reality.trace_one(dp, fl, frames, reality.rows("fixes.csv"))["fixes"]
ok(any(r[0] == "event claims for this robot" and r[1] == 2 for x in fx for r in x["rows"]), "G11 R09's fix counts the event claims (%s)" % [x["rows"] for x in fx])

r05 = {m: dp.execute("SELECT day, b_chain FROM r_flag WHERE rule = 'R05' AND member = ?", (m,)).fetchall()
       for m in ("O_BEFORE", "O_INSIDE", "O_LATE", "O_EARLY", "O_ADMIT", "O_DISCH")}
ok({m: [(d, c.split("|")[5]) for d, c in v] for m, v in r05.items()} ==
   {"O_BEFORE": [], "O_INSIDE": [("2025-01-10", "99213")], "O_LATE": [], "O_EARLY": [("2025-01-10", "99213")], "O_ADMIT": [], "O_DISCH": []},
   "R05 reads each office line's own date and place: inside and early flag once, on the office line's chain; late, admit, discharge and before are clean (%s)" % r05)
npi = [c.split("|")[4] for (c,) in dp.execute("SELECT b_chain FROM r_flag WHERE rule = 'R05' AND member = 'O_NPI'")]
ok(npi == ["1111111111"], "R05: a telehealth doctor sharing the office line's claim id, code and modifier is not flagged (%s)" % npi)
ok("X1" not in hit and "mbi:4DD0DD0DD04" not in hit, "R02: Medicare's own sex counts as a second source, and CMS's 0 (unknown) is no verdict (%s, %s)" % (hit.get("X1"), hit.get("mbi:4DD0DD0DD04")))
d1 = dp.execute("SELECT flag, day FROM r_flag WHERE member = 'D1' AND rule = 'R03'").fetchone()
ok(d1 and d1[1] == "2025-06-01", "R03 keeps a day when no end date was sent (%s)" % (d1,))
fx = {x["fix"]: x["rows"] for x in reality.trace_one(dp, d1[0], frames, reality.rows("fixes.csv"))["fixes"]}
ok(["claims after the death date", 1] in [list(r) for r in fx.get("F2", [])], "R03's fix counts the claim with no end date (%s)" % fx.get("F2"))
e1 = dp.execute("SELECT flag FROM r_flag WHERE member = 'E1' AND rule = 'R04'").fetchone()[0]
fx = {x["fix"]: x["rows"] for x in reality.trace_one(dp, e1, frames, reality.rows("fixes.csv"))["fixes"]}
ok(["paid on the later claims", 300.0] in [list(r) for r in fx.get("F2", [])], "R04's fix sums every later claim, as the flag does (%s)" % fx.get("F2"))
mem = [r[0] for r in dp.execute([x for x in reality.rows("export.csv") if x["table"] == "members"][0]["sql"])]
ok("mbi:2BB0BB0BB02" in mem and "K1" in mem, "the export's members include robots only Medicare knows")

# G10: a first drop without the monthly Part B file: run.py makes its empty table with every layout column
import types
import run as pipeline_run
stub = types.SimpleNamespace(db=sqlite3.connect(":memory:"), raw_cols={})
pipeline_run.Run.ensure_raw(stub)
c5 = [r[1] for r in stub.db.execute("PRAGMA table_info(raw_CCLF5)")]
ok("hcpcs_1_mdfr_cd" in c5 and "clm_dgns_12_cd" in c5, "G10 an empty Part B table carries every layout column (%d columns)" % len(c5))

print("%d failed" % bad)
sys.exit(1 if bad else 0)
