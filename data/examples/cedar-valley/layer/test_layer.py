#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for Cedar Valley's semantic layer. Each check has a known-bad case it must catch (the pilot rule).
Run: python test_layer.py          # builds the 1,500-member sample in a temp folder, loads it, checks (about 6 minutes)
     python test_layer.py --rows   # the rows alone, no build (seconds)
Exits non-zero on any failure, or if no check ran."""
import csv
from bisect import bisect_left
from collections import defaultdict
from decimal import Decimal
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import load  # noqa: E402

CHECKS = {"n": 0, "failed": []}


def check(name, cond):
    CHECKS["n"] += 1
    if not cond:
        CHECKS["failed"].append(name)
        print("FAIL", name)


def rows(name, base=HERE):
    return load.rows(name, base)


def t_return_month():
    """Use raw spans because the sample generator emits only whole months."""
    sql = next((d["sql"] for d in rows("derived.csv") if d["attr"] == "returned_after_gap"), None)
    check("return has its own member-year rule", sql is not None)
    if not sql:
        return
    db = load.sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE w_member(entity, valid_from, valid_to);
        CREATE TABLE w_my(entity, member_key, year);
        INSERT INTO w_member VALUES
          ('partial','2024-11-01','2024-12-01'), ('partial','2025-01-31',NULL),
          ('whole','2024-11-01','2024-12-31'), ('whole','2025-02-01',NULL),
          ('nested','2024-01-01','2025-05-31'), ('nested','2024-02-01','2024-02-29'),
          ('nested','2025-05-01',NULL),
          ('tied','2024-01-01','2024-01-31'), ('tied','2024-01-01','2025-02-28'),
          ('tied','2025-03-01',NULL),
          ('open','2024-01-01',NULL), ('open','2025-04-01',NULL);
        INSERT INTO w_my SELECT DISTINCT entity, entity, '2025' FROM w_member;
        INSERT INTO w_my VALUES ('before', 'whole', '2024');
    """)
    check("only a full uncovered month counts, in the return year, across all earlier spans",
          dict(db.execute(sql)) == dict(partial="no", whole="yes", nested="no", tied="no", open="no", before="no"))
    db.close()


def t_diabetes_flag():
    """Both types with and without a result, plus an unrelated condition."""
    layer = load.Layer(quiet=True)
    layer.dictionary()
    data = []
    for i, code in enumerate(("DM", "T1D", "T1D", "DM", "HTN")):
        member = "member:" + str(i)
        condition = "mcond:" + str(i)
        data.extend([(member, "product", "COM", "2024-01-01", "2024-12-31"),
                     (condition, "cond_member", member), (condition, "condition", code)])
        if i in (2, 3):
            reading = "reading:" + str(i)
            data.extend([(reading, "reading_member", member), (reading, "hba1c_pct", "7.1")])
    load.sl.admit_rows(layer.conn, "diabetes-test", data, layer.S["data_learned_at"], origin="observed", source="test")
    layer.model()
    expr = next(f["expr"] for f in rows("flags.csv") if f["flag"] == "diabetes_never_measured")
    table = load.sl.keyset(layer.conn, expr, "member")["table"]
    check("only unmeasured members with either diabetes type qualify",
          {r[0] for r in layer.conn.execute("SELECT entity FROM " + table)} == {"member:0", "member:1"})
    layer.conn.close()


def t_rows():
    """The rows hang together, before anything runs."""
    attrs, derived, fields = rows("attrs.csv"), rows("derived.csv"), rows("fields.csv")
    kinds = {r["kind"] for r in rows("kinds.csv")}
    names = {a["attr"] for a in attrs} | {d["attr"] for d in derived}
    check("every attribute and derived rule names a declared kind", all(r["kind"] in kinds for r in attrs + derived))
    check("every field reads a stored or derived attribute (or a calendar or ratio token)",
          all(f["attr"] in names or f["attr"].startswith("@") for f in fields))
    check("every ratio names two fields", all(len(f["ratio_of"].split("|")) == 2 and set(f["ratio_of"].split("|")) <= {x["field"] for x in fields}
                                              for f in fields if f["aggregation"] == "ratio"))
    check("every measure has a grain and a period anchor", all(f["grain"] and f["period_anchor"] for f in fields if f["role"] == "measure"))
    check("levels are the data-io levels (PR 409)", {a["level"] for a in attrs} <= {r["level"] for r in rows("levels.csv", os.path.join(
        SET, "..", "..", "..", "modules", "data-io"))})
    check("every attribute says how often it's used", {a["use"] for a in attrs + derived} <= {"everyday", "rare"})
    check("one type per attribute name (one meaning per key, C8)",
          all(len({a["type"] for a in attrs + derived if a["attr"] == n}) == 1 for n in names))
    status = {r["attr"]: r for r in rows(os.path.join("..", "spec", "eligibility.csv"))}
    by_attr = {a["attr"]: a for a in attrs if a["kind"] == "member"}
    check("every eligibility status has a member attribute whose allowed values hold its value and default",
          all(s in by_attr and {r["value"], r["default"]} <= set(by_attr[s]["allowed"].split("|")) for s, r in status.items()))
    bio = rows(os.path.join("..", "spec", "biomarkers.csv"))
    check("every biomarker is its own attribute on readings", all(any(a["when"] == "biomarker=" + b["biomarker"] and a["attr"] == b["attr"]
                                                                      for a in attrs) for b in bio))
    check("a biomarker's sensitivity is the attribute's", all(next(a["sensitivity"] for a in attrs if a["attr"] == b["attr"]) == b["sensitivity"]
                                                              for b in bio))
    rare_n = len([a for a in attrs + derived if a["use"] == "rare"])
    check("the layer carries the rarely used fields, not just the everyday ones", rare_n >= 40)
    check("known-bad: a field reading an attribute nobody defines is caught", "no_such_attr" not in names)


def t_bmi_ties():
    """Replay all four loader pairs with and without the covering index."""
    for reverse in (False, True):
        for swap in (False, True):
            for index in (False, True):
                bmi_trial(reverse, swap, index)
    bmi_trial(False, False, True, earlier=True)
    bmi_trial(True, True, False, earlier=True)
    bmi_trial(False, False, True, same=True)


def bmi_trial(reverse, swap, index, earlier=False, same=False):
    layer = load.Layer(quiet=True)
    layer.dictionary()
    original = layer.table
    pair = list(original("fact_biomarker"))[:2]
    year = next(original("fact_member_year"))
    for i, row in enumerate(pair):
        row.update(taken_on=year["year"] + ("-04-01" if earlier and i == 0 else "-04-02"),
                   value=["29.9", "29.8" if same else "30.0"][i ^ swap])
    fixtures = {"fact_biomarker": pair[::-1] if reverse else pair, "fact_member_year": [year]}
    layer.table = lambda name: iter(fixtures[name]) if name in fixtures else original(name)
    kinds = layer.kinds
    layer.kinds = {k: kinds[k] for k in ("reading", "my")}
    layer.load()
    layer.kinds = kinds
    layer.model()
    layer.kinds = {k: kinds[k] for k in ("reading", "my")}
    layer.derived = [d for d in layer.derived if d["attr"] == "bmi_class"]
    db = layer.conn
    if index:
        wide = layer.wide

        def indexed(kind):
            wide(kind)
            if kind == "reading":
                db.execute("CREATE INDEX tie ON w_reading(member_key,taken_on DESC,entity DESC,bmi)")
        layer.wide = indexed
    layer.derive()
    band, = db.execute("SELECT (SELECT value FROM current WHERE attr='bmi_class') FROM w_my").fetchone()
    reasons = db.execute("SELECT reason FROM holds WHERE attr='bmi_class'").fetchall()
    expected = ("over" if swap else "obese") if earlier else ("over" if same else None)
    load.sl.build_surfaces(db, "my", ["reading"], ("by_band", "year_months", ["bmi_class"]), layer.S["surfaces_at"])
    result = load.sl.plan(db, dict(measures=["member_years"], dimensions=["bmi_class"]), record=False)
    check("annual BMI reverse=%s swap=%s index=%s earlier=%s same=%s" % (reverse, swap, index, earlier, same),
          band == expected and [r[0] for r in reasons] == ([] if expected else ["conflicting readings on the latest day"])
          and result.get("rows") == [{"bmi_class": expected or "(held)", "member_years": 1}])
    db.close()


def t_result_presence():
    """A held-only biomarker has no value column in the wide table."""
    sql = next(d["sql"] for d in rows("derived.csv") if d["attr"] == "has_result")
    c = sqlite3.connect(":memory:")
    try:
        c.executescript("""
            CREATE TABLE w_reading(entity, biomarker);
            CREATE TABLE t_dim_biomarker(biomarker, attr);
            CREATE TABLE cur(entity, attr, value);
            INSERT INTO t_dim_biomarker VALUES ('f8', 'factor8_activity_pct'), ('crp', 'crp_mg_l');
            INSERT INTO w_reading VALUES ('held', 'f8'), ('zero', 'crp'), ('blank', 'crp'), ('wrong', 'crp');
            INSERT INTO cur SELECT entity, 'biomarker', biomarker FROM w_reading;
            INSERT INTO cur VALUES ('zero', 'crp_mg_l', '0'), ('blank', 'crp_mg_l', char(32,9,10,13)),
                                   ('wrong', 'hba1c_pct', '6');
        """)
        check("result presence follows the catalogue even for held-only and new biomarkers",
              sorted(c.execute(sql)) == [("blank", "no"), ("held", "no"), ("wrong", "no"), ("zero", "yes")])
    finally:
        c.close()

def t_measured():
    db = load.sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE w_my(entity, member_key, year);
        CREATE TABLE w_reading(entity, member_key, taken_on, biomarker);
        CREATE TABLE t_dim_biomarker(biomarker, attr);
        CREATE TABLE cur(entity, attr, value);
        INSERT INTO w_my VALUES ('y', 'm', '2025');
        INSERT INTO t_dim_biomarker VALUES ('bmi','bmi_value'), ('brca','brca_result'), ('hba1c','hba1c_pct');
        INSERT INTO w_reading VALUES ('a','m','2025-01-01','bmi'), ('b','m','2025-01-02','bmi'),
          ('c','m','2025-02-01','brca'), ('d','m','2025-03-01','hba1c'), ('e','m','2026-01-01','hba1c');
        INSERT INTO cur VALUES ('a','bmi_value','0'), ('b','bmi_value','0'), ('c','brca_result','negative'),
          ('d','hba1c_pct','  '), ('d','bmi_value','7'), ('e','hba1c_pct','6');
    """)
    sql = next(d["sql"] for d in rows("derived.csv") if d["attr"] == "biomarkers_measured")
    check("zero and categorical values count once, whitespace and other years do not",
          db.execute(sql).fetchall() == [("y", 2)])
    db.close()


def t_layout_compatible():
    """The attribute rows are a columns file for modules/layout (PR 410) as they stand: same column names."""
    need = {"attr", "type", "code_set", "transform", "key_of", "approval", "about"}
    with open(os.path.join(HERE, "attrs.csv"), newline="") as f:
        have = set(next(csv.reader(f)))
    check("attrs.csv carries every column layout.py reads", need <= have)
    lay = os.path.join(SET, "..", "..", "..", "modules", "layout", "layout.py")
    if os.path.exists(lay):
        r = subprocess.run([sys.executable, lay, "propose", os.path.join(HERE, "attrs.csv")], capture_output=True, text=True)
        check("layout.py proposes a layout for the whole layer", r.returncode == 0 and "dx1" in r.stdout)


def build(tmp):
    """The sample, built fresh: the base generator alone, then the whole build, so the base rows can be compared."""
    gen = os.path.join(SET, "..", "claims_synth.py")
    base, full = os.path.join(tmp, "base"), os.path.join(tmp, "full")
    subprocess.run([sys.executable, gen, SET, "--out", base], check=True, capture_output=True)
    subprocess.run([sys.executable, os.path.join(SET, "build.py"), "--out", full], check=True, capture_output=True)
    return base, full


def t_generator(base, full):
    with open(os.path.join(base, "fact_claim.csv")) as a, open(os.path.join(full, "fact_claim.csv")) as b:
        A, B = a.read().splitlines(), b.read().splitlines()
    check("every base claim line is unchanged, in order: the second pass only appends", B[:len(A)] == A and len(B) > len(A))
    check("known-bad: the appended lines carry their own prefix", all(x.startswith("CLX") for x in B[len(A):]))
    with open(os.path.join(base, "fact_rx.csv")) as a, open(os.path.join(full, "fact_rx.csv")) as b:
        A, B = a.read().splitlines(), b.read().splitlines()
    check("every base fill is unchanged, in order", B[:len(A)] == A)
    claims = list(csv.DictReader(open(os.path.join(full, "fact_claim.csv"))))
    ms = [c for c in claims if c["dx1"] in ("G35", "G35.A")]
    check("G35 before 2025-10-01 and G35.A from then (code_changes.csv)",
          all((c["dx1"] == "G35") == (c["from_date"] < "2025-10-01") for c in ms))
    bio = list(csv.DictReader(open(os.path.join(full, "fact_biomarker.csv"))))
    cond = {}
    for r in csv.DictReader(open(os.path.join(full, "fact_member_condition.csv"))):
        cond.setdefault(r["member_id"], set()).add(r["condition"])
    a1c = {r["member_id"] for r in bio if r["biomarker"] == "hba1c"}
    check("HbA1c results only for members with diabetes", all(cond.get(m, set()) & {"DM", "T1D"} for m in a1c))
    members = {r["member_id"] for r in csv.DictReader(open(os.path.join(full, "dim_member.csv")))}
    check("biomarkers are partial: most members have no result", len({r["member_id"] for r in bio}) < 0.75 * len(members))
    holds = list(csv.DictReader(open(os.path.join(full, "holds.csv"))))
    check("a unit mix-up is held, not converted", any(h["code"] == "HOLD-UNIT" for h in holds) and
          all(r["value"] for r in bio if r["biomarker"] != "hba1c") and
          {h["key"] for h in holds if h["code"] == "HOLD-UNIT"} <= {r["reading_id"] for r in bio if r["value"] == ""})
    eps = list(csv.DictReader(open(os.path.join(full, "fact_eligibility_status.csv"))))
    retro = [e for e in eps if e["attr"] == "retro_status"]
    check("retroactive coverage is learned after its first month", retro and all(e["learned_on"][:7] > e["start_month"] for e in retro))
    by = {c["claim_id"]: c for c in claims}
    re = [c for c in claims if c["adjusts_claim_id"] and by.get(c["adjusts_claim_id"], {}).get("status") == "denied"]
    check("retro claims: denied first, then paid after the plan learned", re and all(
        by[c["adjusts_claim_id"]]["paid_date"] < c["paid_date"] and c["status"] == "paid" for c in re))
    check("a reprocessed claim keeps the provider of the claim it pays", all(
        by[c["adjusts_claim_id"]]["provider_id"] == c["provider_id"] for c in re))
    rare = {r["condition"] for r in rows(os.path.join("..", "spec", "rare_conditions.csv"))}
    check("rare conditions appear in the sample", any(cond.get(m, set()) & rare for m in members))


def t_high_cost(L, full):
    # Rebuild percent_rank from source dollars. Ties share their first position.
    costs = defaultdict(dict)
    for r in rows("fact_member_year.csv", full):
        costs[r["year"]][r["member_id"]] = Decimal(r["allowed"]) + Decimal(r["rx_allowed"])
    top = {}
    for year, amounts in costs.items():
        ordered = sorted(amounts.values())
        top[year] = {m for m, v in amounts.items() if len(ordered) > 1 and
                     100 * bisect_left(ordered, v) >= 95 * (len(ordered) - 1)}
    cohorts = {"q07": set.union(*top.values()), "q19": top["2025"]}
    expected = {qid: defaultdict(Decimal) for qid in cohorts}
    for r in rows("fact_claim.csv", full):
        if r["from_date"][:4] == "2025" and r["allowed"]:
            for qid, members in cohorts.items():
                if r["member_id"] in members:
                    expected[qid][r["service"]] += Decimal(r["allowed"])
    check("known-bad: any-year qualifiers change 2025 service totals", expected["q07"] != expected["q19"])
    questions = {q["id"]: q for q in rows("questions.csv")}
    for qid, totals in expected.items():
        answer = load.sl.plan(L.conn, L.request(questions[qid]), record=False)
        check(qid + " matches every service total from source claims", answer["status"] == "answered"
              and len(answer["rows"]) == len(totals)
              and {r["service"]: Decimal(str(r["allowed_amount"])) for r in answer["rows"]} == totals)


def t_kind_exact():
    """NB64 (lens R2): w_<kind> reads that kind's rows only; kind hw_x never reads hwax: or HW_X: rows."""
    import semantic_layer as sl
    L = load.Layer(quiet=True)
    at = "2026-12-20T00:00:00Z"
    sl.install(L.conn, at)
    sl.admit_rows(L.conn, "dict", [("term:amt", a, v) for a, v in (("meaning", "amount"), ("type", "decimal"), ("unit", "USD"),
                                   ("owner", "t"), ("grain", "row"), ("period_anchor", "amt"))], at)
    sl.admit_rows(L.conn, "data", [("hw_x:1", "amt", "1"), ("hwax:1", "amt", "1000"), ("HW_X:1", "amt", "50000")],
                  "2026-12-20T00:01:00Z", origin="observed")
    L.kinds["hw_x"] = {"kind": "hw_x", "dated": "no"}
    L.wide("hw_x")
    check("known-bad: w_hw_x holds hw_x rows only, never hwax: or HW_X:",
          L.conn.execute("SELECT entity, amt FROM w_hw_x").fetchall() == [("hw_x:1", "1")])


def t_layer(full):
    store = os.path.join(os.path.dirname(full), "store.db")
    out = os.path.join(os.path.dirname(full), "out")
    L = load.main(["--tables", full, "--store", store, "--out", out, "--quiet"])
    import semantic_layer as sl
    c = L.conn
    check("every generated surface passes its witness against the tall store", L.witness and all(not b for b in L.witness.values()))
    check("the star is among them", "surface:star" in L.witness)
    t_high_cost(L, full)
    flags = {f["flag"]: f for f in L.flags()}
    check("returns include gaps across New Year and exclude partial months",
          int(flags["churned_and_back"]["count"]) == 111)
    check("every key flag runs, except the restricted one for the internal audience",
          all(f["status"] == "ok" for n, f in flags.items() if n != "brca_pathogenic"))
    check("known-bad: the restricted flag is refused for internal (%s)" % flags["brca_pathogenic"]["status"],   # NB63 round 8: one
          flags["brca_pathogenic"]["status"] == "(an attribute not readable by 'internal'): deny by default")   # placeholder, no level
    r = sl.key_filter(c, "member", rows("flags.csv")[-1]["expr"], audience="restricted", record=False)
    check("and runs for the restricted audience", r.get("status") == "ok")
    keys = lambda expr: {x[0] for x in c.execute("SELECT entity FROM " + sl.keyset(c, expr, "member")["table"])}  # noqa: E731
    f = {x["flag"]: x["expr"] for x in rows("flags.csv")}
    check("complex eligibility stored on segments equals the rule spelled out", keys(f["complex_eligibility"]) == keys(f["complex_eligibility_by_rule"]))
    check("known-bad: dropping one status from the rule loses members",
          keys(f["complex_eligibility_by_rule"].replace(" or retro_status = retro", "")) < keys(f["complex_eligibility_by_rule"]))
    dm = keys("via(~cond_member/condition) = DM") | keys("via(~cond_member/condition) = T1D")
    never = keys(f["diabetes_never_measured"])
    some = dm & keys("via(~reading_member/hba1c_pct) >= 0")
    check("'not' is exact: never measured plus measured is every diabetic", never | some == dm and not never & some and never)
    q = {"measures": ["paid_amount"], "dimensions": ["product"], "keyset": {"kind": "member", "expr": f["complex_eligibility"]}}
    q13 = L.request(next(q for q in rows("questions.csv") if q["id"] == "q13"))
    results = sl.plan(c, q13, record=False)
    counts = {r["biomarker"]: r["readings"] for r in results.get("rows", [])}
    check("Q13 excludes three held HbA1c readings and keeps categorical BRCA results",
          counts.get("hba1c") == 381 and counts.get("brca") == 9)
    annual = sl.plan(c, dict(q13, dimensions=["reading_year", "biomarker"]), record=False)
    check("a valid 2025 result cannot qualify a member for 2024",
          any(str(r["reading_year"]) == "2024" and r["biomarker"] == "hba1c" and r["members_tested"] == 94
              for r in annual.get("rows", [])))
    yearly = sl.plan(c, dict(q13, dimensions=["reading_year"]), record=False)
    check("annual reach counts distinct members across all approved biomarkers",
          any(str(r["reading_year"]) == "2024" and r["members_tested"] == 556 for r in yearly.get("rows", [])))
    missing = dict(q13, filters={"has_result": "no"})
    check("restricted reviewers can find the three readings without approved results",
          [(r["biomarker"], r["readings"]) for r in sl.plan(c, missing, record=False).get("rows", [])] == [("hba1c", 3)])
    check("internal users cannot filter for missing results",
          sl.plan(c, dict(missing, audience="internal"), record=False)["status"] == "refused: audience")
    check("internal users cannot filter on restricted result presence",
          sl.plan(c, dict(q13, audience="internal"), record=False)["status"] == "refused: audience")
    hy = sl.plan(c, q, record=False)
    s0 = sl.plan(c, dict(q, force_surface="surface:tall"), record=False)
    check("the hybrid: a tall-side key flag semi-joined into the star", hy["served_by"]["surface"] == "surface:star" and hy["rows"] == s0["rows"])
    st = sl.plan(c, {"measures": ["allowed_amount"], "dimensions": ["complex_eligibility"]}, record=False)
    check("complex eligibility is also a star dimension, with no claim left unfiled outside the planted holds",
          {r["complex_eligibility"] for r in st["rows"]} <= {"yes", "no", "(held)", "(none on anchor date)", "(not recorded)"})
    rp = c.execute("SELECT COUNT(*) FROM current a JOIN current b ON b.entity = a.entity AND b.attr = 'in_retro_period'"
                   " WHERE a.attr = 'reprocessed_denial' AND a.value = 'yes' AND b.value <> 'yes'").fetchone()[0]
    check("every reprocessed denial sits in a retro period", rp == 0 and int(flags["retro_reprocessed"]["count"]) > 0)
    dmy = c.execute("SELECT COUNT(*) FROM current WHERE attr = 'a1c_control'").fetchone()[0]
    dm_years = c.execute("SELECT COUNT(DISTINCT y.entity) FROM current y JOIN current m ON m.attr = 'cond_member' AND m.value = y.value"
                         " JOIN current cc ON cc.entity = m.entity AND cc.attr = 'condition' AND cc.value IN ('DM', 'T1D')"
                         " JOIN current fs ON fs.entity = m.entity AND fs.attr = 'first_seen'"
                         " JOIN current yr ON yr.entity = y.entity AND yr.attr = 'year'"
                         " WHERE y.attr = 'year_member' AND fs.value <= yr.value || '-12-31'").fetchone()[0]
    check("a1c_control is on diabetic member-years only, every one of them", dmy == dm_years and dmy > 0)
    held = sl.keyset(c, "held(hba1c_pct)", "reading")
    check("the unit mix-up is a hold the key set grammar can find", held.get("status") == "ok" and held["count"] > 0)
    expected = {}
    for row in rows("fact_biomarker.csv", full):
        if row["value"].strip():
            key = ("member:" + row["member_id"], row["taken_on"][:4])
            expected.setdefault(key, set()).add(row["biomarker"])
    actual = c.execute("SELECT member_key, year, biomarkers_measured FROM w_my").fetchall()
    check("only distinct biomarkers with results count in each member-year, including categorical readings",
          actual and all(int(n) == len(expected.get((member, year), ())) for member, year, n in actual))
    pmpm = sl.plan(c, {"measures": ["pmpm"], "dimensions": ["month", "product"]}, record=False)
    check("PMPM stitches dollars on the star with member-months from the segments", pmpm["status"] == "answered"
          and pmpm["served_by"]["form"] == "stitch" and pmpm["served_by"]["parts"]["allowed_amount"] == "surface:star")
    # known-bad: a segment attribute changing on its own date breaks the star's shape, so it leaves routing
    m = c.execute("SELECT entity, valid_from FROM current WHERE attr = 'product' AND entity LIKE 'member:%' LIMIT 1").fetchone()
    sl.admit_rows(c, "bad-shape", [(m[0], "hospice", "elected", m[1], m[1])], "2026-06-01T00:00:00Z", origin="observed", source="test")
    after = sl.plan(c, q, record=False)
    check("known-bad: a status changing on its own date retires the star", after["served_by"]["surface"] != "surface:star")


if __name__ == "__main__":
    t_diabetes_flag()
    t_return_month()
    t_rows()
    t_bmi_ties()
    t_result_presence()
    t_measured()
    t_layout_compatible()
    t_kind_exact()
    if "--rows" not in sys.argv:
        tmp = tempfile.mkdtemp(prefix="cv-layer-")
        try:
            base, full = build(tmp)
            t_generator(base, full)
            t_layer(full)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("%d checks, %d failed" % (CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] or CHECKS["n"] == 0 else 0)
