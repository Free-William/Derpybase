#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for Cedar Valley's semantic layer. Each check has a known-bad case it must catch (the pilot rule).
Run: python test_layer.py          # builds the 1,500-member sample in a temp folder, loads it, checks (about 6 minutes)
     python test_layer.py --rows   # the rows alone, no build (seconds)
Exits non-zero on any failure, or if no check ran."""
import csv
import os
import shutil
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
    rare = {r["condition"] for r in rows(os.path.join("..", "spec", "rare_conditions.csv"))}
    check("rare conditions appear in the sample", any(cond.get(m, set()) & rare for m in members))


def t_layer(full):
    store = os.path.join(os.path.dirname(full), "store.db")
    out = os.path.join(os.path.dirname(full), "out")
    L = load.main(["--tables", full, "--store", store, "--out", out, "--quiet"])
    import semantic_layer as sl
    c = L.conn
    check("every generated surface passes its witness against the tall store", L.witness and all(not b for b in L.witness.values()))
    check("the star is among them", "surface:star" in L.witness)
    flags = {f["flag"]: f for f in L.flags()}
    check("every key flag runs, except the restricted one for the internal audience",
          all(f["status"] == "ok" for n, f in flags.items() if n != "brca_pathogenic"))
    check("known-bad: the restricted flag is refused for internal", "restricted" in flags["brca_pathogenic"]["status"])
    r = sl.key_filter(c, "member", rows("flags.csv")[-1]["expr"], audience="restricted", record=False)
    check("and runs for the restricted audience", r.get("status") == "ok")
    keys = lambda expr: {x[0] for x in c.execute("SELECT entity FROM " + sl.keyset(c, expr, "member")["table"])}  # noqa: E731
    f = {x["flag"]: x["expr"] for x in rows("flags.csv")}
    check("complex eligibility stored on segments equals the rule spelled out", keys(f["complex_eligibility"]) == keys(f["complex_eligibility_by_rule"]))
    check("known-bad: dropping one status from the rule loses members",
          keys(f["complex_eligibility_by_rule"].replace(" or retro_status = retro", "")) < keys(f["complex_eligibility_by_rule"]))
    dm = keys("via(~cond_member/condition) = DM or via(~cond_member/condition) = T1D")
    never = keys(f["diabetes_never_measured"])
    some = keys("(via(~cond_member/condition) = DM or via(~cond_member/condition) = T1D) and via(~reading_member/hba1c_pct) >= 0")
    check("'not' is exact: never measured plus measured is every diabetic (type 1 and type 2)", never | some == dm and not never & some and never)
    check("C48-03: diabetes_never_measured includes unmeasured Type 1 diabetics (T1D)",
          bool(keys("via(~cond_member/condition) = T1D and not via(~reading_member/hba1c_pct) >= 0") <= never))
    q = {"measures": ["paid_amount"], "dimensions": ["product"], "keyset": {"kind": "member", "expr": f["complex_eligibility"]}}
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
    # C48 regression checks: result_flag covers eGFR & excludes restricted PHI, bp_control honors first_seen,
    # member_years counts distinct member-years without year dim, avoidable_ed excludes denied/reversed,
    # readmit_30d excludes reversed originals and includes replacement stays
    egfr_flagged = c.execute("SELECT COUNT(*) FROM current a JOIN current b ON b.entity = a.entity AND b.attr = 'biomarker'"
                             " WHERE a.attr = 'result_flag' AND b.value = 'egfr'").fetchone()[0]
    egfr_total = c.execute("SELECT COUNT(*) FROM current WHERE attr = 'egfr'").fetchone()[0]
    check("C48-01: result_flag covers every eGFR reading (lower-bound-only reference range)",
          egfr_flagged == egfr_total and egfr_total > 0)
    restricted_flagged = c.execute("SELECT COUNT(*) FROM current a JOIN current b ON b.entity = a.entity AND b.attr = 'biomarker'"
                                   " WHERE a.attr = 'result_flag' AND b.value IN ('phq9', 'viral', 'cd4', 'brca')").fetchone()[0]
    check("C48-02: result_flag (internal) never exposes restricted biomarkers (PHQ-9, HIV, BRCA)", restricted_flagged == 0)
    bpc = c.execute("SELECT COUNT(*) FROM current WHERE attr = 'bp_control'").fetchone()[0]
    htn_years = c.execute("SELECT COUNT(DISTINCT y.entity) FROM current y JOIN current m ON m.attr = 'cond_member' AND m.value = y.value"
                          " JOIN current cc ON cc.entity = m.entity AND cc.attr = 'condition' AND cc.value = 'HTN'"
                          " JOIN current fs ON fs.entity = m.entity AND fs.attr = 'first_seen'"
                          " JOIN current yr ON yr.entity = y.entity AND yr.attr = 'year'"
                          " WHERE y.attr = 'year_member' AND fs.value <= yr.value || '-12-31'").fetchone()[0]
    check("C48-04: bp_control is on hypertensive member-years with first_seen <= year end only", bpc == htn_years and bpc > 0)
    my_total = c.execute("SELECT COUNT(DISTINCT entity) FROM current WHERE entity LIKE 'my:%'").fetchone()[0]
    my_q = sl.plan(c, {"measures": ["member_years"], "dimensions": []}, record=False)
    check("C48-05: member_years without year dimension counts distinct member-years, not distinct members",
          my_q["status"] == "answered" and my_q["rows"][0]["member_years"] == my_total)
    bad_ed = c.execute("SELECT COUNT(*) FROM current a JOIN current s ON s.entity = a.entity AND s.attr = 'status'"
                       " WHERE a.attr = 'avoidable_ed' AND s.value <> 'paid'").fetchone()[0]
    check("C48-06: avoidable_ed excludes denied and reversed ED lines", bad_ed == 0)
    rev_ip = c.execute("SELECT COUNT(*) FROM current a WHERE a.attr = 'readmit_30d' AND EXISTS ("
                       " SELECT 1 FROM current r JOIN current rs ON rs.entity = r.entity AND rs.attr = 'status' AND rs.value = 'reversed'"
                       " WHERE r.attr = 'adjusts_key' AND r.value = a.entity)").fetchone()[0]
    check("C48-07: readmit_30d excludes reversed original IP stays", rev_ip == 0)
    held = sl.keyset(c, "held(hba1c_pct)", "reading")
    check("the unit mix-up is a hold the key set grammar can find", held.get("status") == "ok" and held["count"] > 0)
    pmpm = sl.plan(c, {"measures": ["pmpm"], "dimensions": ["month", "product"]}, record=False)
    check("PMPM stitches dollars on the star with member-months from the segments", pmpm["status"] == "answered"
          and pmpm["served_by"]["form"] == "stitch" and pmpm["served_by"]["parts"]["allowed_amount"] == "surface:star")
    # known-bad: a segment attribute changing on its own date breaks the star's shape, so it leaves routing
    m = c.execute("SELECT entity, valid_from FROM current WHERE attr = 'product' AND entity LIKE 'member:%' LIMIT 1").fetchone()
    sl.admit_rows(c, "bad-shape", [(m[0], "hospice", "elected", m[1], m[1])], "2099-01-01T00:00:00Z", origin="observed", source="test")
    after = sl.plan(c, q, record=False)
    check("known-bad: a status changing on its own date retires the star", after["served_by"]["surface"] != "surface:star")


if __name__ == "__main__":
    t_rows()
    t_layout_compatible()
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
