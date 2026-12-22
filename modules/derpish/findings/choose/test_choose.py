# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the on-the-fly chooser: the rows decide, receipts move the choice, a wrong rung is barred.
Run: python3 test_choose.py"""
import csv
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import choose as C

FAILS = []


def check(name, ok, detail=""):
    print("%s %s %s" % ("ok  " if ok else "FAIL", name, detail))
    if not ok:
        FAILS.append(name)


def spec(cols):                      # the "interpreter": is the value over 10
    return [v > 10 for v in cols["v"]]


def wrong(cols):                     # a fast rung with an off-by-one
    return [v >= 10 for v in cols["v"]]


def make(tmp, runners, rungs=None, rules=None):
    """A Chooser over copies of the rows, so a test can change a row."""
    d = os.path.join(tmp, "rows%d" % len(os.listdir(tmp)))
    os.makedirs(d)
    for f in ("rungs.csv", "rules.csv"):
        shutil.copy(os.path.join(HERE, f), d)
    for f, edit in (("rungs.csv", rungs), ("rules.csv", rules)):
        if edit:
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                r = list(csv.DictReader(fh))
            r = edit(r)
            with open(os.path.join(d, f), "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, list(r[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(r)
    old = C.HERE
    C.HERE = d
    try:
        ch = C.Chooser(runners, lambda r: True, os.path.join(d, "m.csv"))
    finally:
        C.HERE = old
    ch._needs = {k: True for k in ("python", "cmd:clang", "py:duckdb")}
    return ch


def cols(n):
    return {"v": [i % 23 for i in range(n)]}


def main():
    FAILS.clear()
    tmp = tempfile.mkdtemp()
    fast = {"interpret": spec, "c": spec, "duckdb": spec}

    # c1: small batches stay on the interpreter (no build worth paying); big ones go to C after a shadow run
    # (from the seeds: the toy spec here is far faster than the real interpreter, so its timings would win)
    ch = make(tmp, fast)
    r_small = ch.choose("p", 10)[0]["rung"]
    _, r_big, why = ch.run("p", cols(500000), spec)
    check("c1 small runs on the interpreter, big on c", r_small == "interpret" and r_big == "c", "%s %s" % (r_small, r_big))
    check("c2 a new rung earns trust first", any("earned trust" in w for w in why))

    # c3: a rung that disagrees is barred, the answer is still the spec's, and the bar is a receipt that sticks
    ch = make(tmp, {"interpret": spec, "c": wrong, "duckdb": spec},
              rungs=lambda r: [x for x in r if x["rung"] != "duckdb"])
    out, r, why = ch.run("p", cols(500000), spec)
    check("c3 a wrong rung is barred and the spec answers", r == "interpret" and out == spec(cols(500000)), r)
    _, why2, _ = ch.choose("p", 500000)
    check("c4 the bar sticks on this machine", any("barred" in w for w in why2))

    # c5: change a seed row and the choice changes (the rows decide, not the code)
    ch = make(tmp, fast, rungs=lambda r: [dict(x, **({"build ms": "0"} if x["rung"] == "c" else {})) for x in r])
    pick, _, _ = ch.choose("p", 10)
    check("c5 a cheaper seed row moves the choice", pick["rung"] == "c", pick["rung"])

    # c6: drop the 'agrees here' rule row and no shadow run happens (the rule is only its row)
    ch = make(tmp, fast, rules=lambda r: [x for x in r if x["rule"] != "agrees here"])
    _, _, why = ch.run("p", cols(500000), spec)
    check("c6 removing a rule row removes the rule", not any("trust" in w for w in why))

    # c7: measurements beat seeds: a receipt saying c is slow here moves big batches off c
    ch = make(tmp, fast, rungs=lambda r: [x for x in r if x["rung"] != "duckdb"])
    ch.keep(subject="p", option="c", size=100000, ms="900000", answers="not_checked")
    ch.keep(subject="p", option="c", size=2000, ms="1", answers="witnessed_equal")
    pick, why, _ = ch.choose("p", 100000)
    check("c7 a slow receipt moves the choice", pick["rung"] == "interpret", "; ".join(why))

    # c8: receipts never cross machines
    ch.machine = "elsewhere/x/0"
    pick, _, _ = ch.choose("p", 100000)
    check("c8 another machine starts from the seeds", pick["rung"] == "c", pick["rung"])

    # c9: every receipt has the shared shape
    with open(ch.path, encoding="utf-8") as fh:
        hdr = next(csv.reader(fh))
    check("c9 receipts use the shared shape", hdr == C.FIELDS, ",".join(hdr))

    # c10: empty batch (n=0) never writes a 0/0 trust receipt and never trusts a broken rung (C66 CH-01)
    ch = make(tmp, {"interpret": spec, "c": lambda x: [] if not x["v"] else [True]},
              rungs=lambda r: [dict(x, **({"build ms": "0", "call ms": "0.01"} if x["rung"] == "c" else {})) for x in r])
    ch.built.add("c")
    out0, r0, _ = ch.run("p10", {"v": []}, spec)
    rec0 = ch.receipts("p10")
    out1, r1, _ = ch.run("p10", {"v": [1, 20, 30]}, spec)
    check("c10 empty batch never grants 0/0 trust",
          out0 == [] and r0 == "interpret" and rec0 == [] and r1 == "interpret" and out1 == [False, True, True])

    # c11: extra-length runner is barred by strict length equality (C66 CH-02)
    ch = make(tmp, {"interpret": spec, "c": lambda x: spec(x) + [True]},
              rungs=lambda r: [dict(x, **({"build ms": "0", "call ms": "0.01"} if x["rung"] == "c" else {})) for x in r])
    ch.built.add("c")
    out, r, _ = ch.run("p11", {"v": [1, 20, 30]}, spec)
    check("c11 length-mismatch runner is barred", r == "interpret" and out == [False, True, True])

    # c12: type mismatch (1 vs True) fails strict shadow equality (C66 CH-02b)
    ch = make(tmp, {"interpret": spec, "c": lambda x: [1 if v > 10 else 0 for v in x["v"]]},
              rungs=lambda r: [dict(x, **({"build ms": "0", "call ms": "0.01"} if x["rung"] == "c" else {})) for x in r])
    ch.built.add("c")
    out, r, _ = ch.run("p12", {"v": [1, 20, 30]}, spec)
    check("c12 bool/int type mismatch is barred", r == "interpret" and out == [False, True, True])

    # c13: undersized 1-row warm batch does not grant permanent unchecked trust (C66 CH-03)
    ch = make(tmp, {"interpret": spec, "c": lambda x: [False] * len(x["v"])},
              rungs=lambda r: [dict(x, **({"build ms": "0", "call ms": "0.01"} if x["rung"] == "c" else {})) for x in r])
    ch.built.add("c")
    ch.run("p13", {"v": [5]}, spec)   # row 0 happens to agree (False == False), but 1 < TRUST_MIN
    out, r, _ = ch.run("p13", {"v": [20, 30, 40]}, spec)
    check("c13 1-row lucky match does not grant permanent trust", r == "interpret" and out == [True, True, True])

    # c14: noisy small>big call overhead never clamps per-row cost to 0.0 (C66 CH-04)
    ch = make(tmp, fast)
    ch.built.add("c")
    ch.keep(subject="p14", option="c", size=2000, ms="1.0", answers="witnessed_equal")
    ch.keep(subject="p14", option="duckdb", size=2000, ms="1.0", answers="witnessed_equal")
    ch.keep(subject="p14", option="duckdb", size=10, ms="420.0", answers="not_checked")
    ch.keep(subject="p14", option="duckdb", size=1000, ms="410.0", answers="not_checked")
    ch.keep(subject="p14", option="c", size=10, ms="1.0", answers="not_checked")
    ch.keep(subject="p14", option="c", size=1000, ms="2.2", answers="not_checked")
    pick, why, _ = ch.choose("p14", 1_000_000)
    check("c14 noisy small>big falls back to seed instead of 0 ms/M", pick["rung"] == "c" and any("noise floor" in w for w in why), pick["rung"])

    # c15: n <= SAMPLE shadow run reuses got without calling runner twice (C66 CH-06)
    seen = {"spec": 0, "c": 0}
    def c_spec(x): seen["spec"] += 1; return spec(x)
    def c_fast(x): seen["c"] += 1; return spec(x)
    ch = make(tmp, {"interpret": c_spec, "c": c_fast})
    ch.built.add("c")
    out, r, _ = ch.run("p15", cols(1500), c_spec)
    check("c15 n<=SAMPLE shadow run avoids redundant double execution", r == "c" and seen["c"] == 1 and out == spec(cols(1500)), str(seen))

    # c16: shadow disagreement or crash bars top rung and falls back to next-best rung (C66 CH-07)
    ch = make(tmp, {"interpret": spec, "c": wrong, "duckdb": spec})
    out, r, _ = ch.run("p16", cols(50000), spec)
    check("c16 shadow failure re-chooses next best rung (duckdb)", r == "duckdb" and out == spec(cols(50000)), r)
    def boom(x): raise RuntimeError("clang abi mismatch")
    ch = make(tmp, {"interpret": spec, "c": boom, "duckdb": spec})
    out, r, _ = ch.run("p16b", cols(50000), spec)
    check("c16b shadow crash bars rung and falls back cleanly", r == "duckdb" and out == spec(cols(50000)), r)

    # c17: empty live rungs raises clear RuntimeError instead of ValueError (C66 CH-09)
    ch = make(tmp, {})
    try:
        ch.choose("p17", 10)
        ok17 = False
    except RuntimeError as e:
        ok17 = "no rung available" in str(e)
    check("c17 empty live rungs raises descriptive RuntimeError", ok17)

    # c18: Fork B (rules_amortized.csv) amortizes cold build across repeated 1k batches + counter_receipt (C66 Fork B)
    d18 = os.path.join(tmp, "fork_b")
    os.makedirs(d18)
    ch_a = C.Chooser(fast, lambda r: True, os.path.join(d18, "a.csv"), rules_file="rules.csv")
    ch_b = C.Chooser(fast, lambda r: True, os.path.join(d18, "b.csv"), rules_file="rules_amortized.csv")
    for x in (ch_a, ch_b):
        x._needs = {"python": True, "cmd:clang": True, "py:duckdb": True}
    # Simulate 5 calls of 1,000 rows on cold machine (using seed costs, recording synthetic real-like interpret timings)
    picks_a, picks_b = [], []
    for _ in range(5):
        pa = ch_a.choose("p18", 1000)[0]["rung"]
        picks_a.append(pa)
        ch_a.keep(subject="p18", option=pa, size=1000, ms="120.0" if pa == "interpret" else "2.2", answers="not_checked")
        pb = ch_b.choose("p18", 1000)[0]["rung"]
        picks_b.append(pb)
        if pb == "c":
            ch_b.built.add("c")
        ch_b.keep(subject="p18", option=pb, size=1000, ms="120.0" if pb == "interpret" else "2.2", answers="not_checked")
    cr = ch_a.counter_receipt("p18", 1000)
    be_c = next((x["break_even_rows"] for x in cr if x["alternative"] == "c"), None)
    check("c18 Fork B amortizes build on repeated 1k calls + counter_receipt",
          picks_a == ["interpret"] * 5 and picks_b[:2] == ["interpret", "interpret"] and picks_b[2:] == ["c"] * 3
          and isinstance(be_c, int) and be_c > 1000,
          "A=%s B=%s be_c=%r" % (picks_a, picks_b, be_c))

    # c19: receipt cache reflects external edits to measured.csv immediately (C66 CH-05)
    ch = make(tmp, fast, rungs=lambda r: [x for x in r if x["rung"] != "duckdb"])
    ch.keep(subject="p19", option="c", size=2000, ms="1.0", answers="witnessed_equal")
    p_before = ch.choose("p19", 100000)[0]["rung"]
    # External append barring c
    with open(ch.path, "a", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerow(
            ["gate", "p19", "c", ch.machine, "2000", "1.0", "1", "2026-12-22T00:00:00Z", "witnessed_different", "ext"])
    p_after = ch.choose("p19", 100000)[0]["rung"]
    check("c19 receipt cache invalidates on external file edit", p_before == "c" and p_after == "interpret", "%s->%s" % (p_before, p_after))

    # c20: P62 cross-field transfer — clinical lab assay routing on zero domain code
    d20 = os.path.join(tmp, "clinical")
    os.makedirs(d20)
    rungs_clin = os.path.join(d20, "rungs_clinical.csv")
    with open(rungs_clin, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["rung", "runner", "needs", "where", "build ms", "call ms", "ms per million rows", "agreement check", "why"])
        w.writerow(["interpret", "reference_lcms", "python", "reference lab", "0", "180", "120000", "gold standard", "LC-MS reference assay"])
        w.writerow(["bench_analyzer", "bench_analyzer", "python", "core lab", "0", "25", "5000", "split-sample check", "Core chemistry analyzer"])
        w.writerow(["poc_rapid", "poc_rapid", "python", "bedside", "0", "3", "1000", "split-sample check", "Point-of-care rapid strip"])
    ref_assay = lambda x: [round(v * 1.0, 2) for v in x["k"]]
    bad_lot = lambda x: [round(v + 0.8, 2) for v in x["k"]]
    # Clean adult specimen -> poc_rapid wins after split-sample agreement
    ch_ok = C.Chooser({"reference_lcms": ref_assay, "bench_analyzer": ref_assay, "poc_rapid": ref_assay},
                      lambda r: True, os.path.join(d20, "m1.csv"), chooser="lab_assay", rungs_file=rungs_clin)
    _, pick_clean, _ = ch_ok.run("serum_k_adult", {"k": [4.1] * 80}, ref_assay)
    # Hemolyzed specimen -> can_lower disqualifies poc_rapid; routes to bench_analyzer
    ch_hem = C.Chooser({"reference_lcms": ref_assay, "bench_analyzer": ref_assay, "poc_rapid": ref_assay},
                       lambda r: "hemolysis interferes with POC strip" if r == "poc_rapid" else True,
                       os.path.join(d20, "m2.csv"), chooser="lab_assay", rungs_file=rungs_clin)
    _, pick_hem, why_hem = ch_hem.run("serum_k_hemolyzed", {"k": [4.1] * 80}, ref_assay)
    # Defective POC strip lot -> shadow disagreement bars poc_rapid and falls back to bench_analyzer (not 180-min reference!)
    ch_lot = C.Chooser({"reference_lcms": ref_assay, "bench_analyzer": ref_assay, "poc_rapid": bad_lot},
                       lambda r: True, os.path.join(d20, "m3.csv"), chooser="lab_assay", rungs_file=rungs_clin)
    out_lot, pick_lot, _ = ch_lot.run("serum_k_lot42", {"k": [4.1] * 80}, ref_assay)
    check("c20 P62 clinical lab transfer (zero domain code)",
          pick_clean == "poc_rapid" and pick_hem == "bench_analyzer" and any("hemolysis" in w for w in why_hem)
          and pick_lot == "bench_analyzer" and out_lot == [4.1] * 80,
          "%s/%s/%s" % (pick_clean, pick_hem, pick_lot))

    shutil.rmtree(tmp)
    print("%d failed" % len(FAILS))
    return list(FAILS)


class TestChoose(unittest.TestCase):
    def test_all(self):
        self.assertEqual(main(), [])


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
