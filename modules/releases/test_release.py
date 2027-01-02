#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the release rows: they hang together (every workflow has a suite row), the Python and JavaScript
readers of rows/gates.csv agree on every case and with its expected verdict, deliberate breaks of the gate rows are
caught by the cases, an unknown signal never passes, CI tallies count what they should, and the ledger writer keeps
the file's shape. Run: python test_release.py"""
import copy
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import release as REL  # noqa: E402

passed = failed = 0


def ok(c, what):
    global passed, failed
    if c:
        passed += 1
    else:
        failed += 1
        print("FAIL", what)


def signals(s):
    return {k: float(v) for k, _, v in (kv.partition("=") for kv in s.split(";") if kv)}


def js_verdicts(R, cases):
    prog = ("const C=require(%s);const D=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(D.cases.map(c=>{try{return C.decide(D.R,c.step,c.s).verdict}"
            "catch(e){return 'error'}})))"
            % json.dumps(os.path.join(HERE, "release.js")))
    data = {"R": {"gates": R["gates"], "policy": R["policy"]},
            "cases": [{"step": c["step"], "s": signals(c["signals"])} for c in cases]}
    out = subprocess.run(["node", "-e", prog], input=json.dumps(data), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def verdict(R, step, sig):
    try:
        return REL.decide(R, step, sig)["verdict"]
    except ValueError:
        return "error"  # a step left with no gates refuses to decide


def verdicts(R, cases):
    return [verdict(R, c["step"], signals(c["signals"])) for c in cases]


R = REL.rows()
cases = R["cases"]

# 1. the rows hang together (including: every workflow file has a suite row)
for b in REL.check(R):
    ok(False, "rows: " + b)
ok(not REL.check(R), "release.py check is clean")

# 2. the twin: both readers, every case
py = verdicts(R, cases)
js = js_verdicts(R, cases)
for c, p, j in zip(cases, py, js):
    ok(p == j, "%s: Python says %s, JavaScript says %s" % (c["id"], p, j))
    ok(p == c["expect"], "%s: expected %s, got %s (%s)" % (c["id"], c["expect"], p, c["why"]))
ok({c["step"] for c in cases} == {g["step"] for g in R["gates"]}, "every step with gates has at least one case")
for g in R["gates"]:
    ok(any(g["id"] in c["expect"].split(":")[-1].split("+") for c in cases), "gate %s is held by some case" % g["id"])

# 3. deliberate breaks of the rows: each must change some case's verdict in both readers
breaks = []
for g in R["gates"]:
    B = copy.deepcopy(R)
    B["gates"] = [x for x in B["gates"] if x["id"] != g["id"]]
    breaks.append(("drop gate " + g["id"], B))
    B = copy.deepcopy(R)
    x = next(y for y in B["gates"] if y["id"] == g["id"])
    x["need"] = x["need"].replace(">=", "<").replace("<=", ">") if (">=" in x["need"] or "<=" in x["need"]) \
        else x["need"].replace(">", "<=")
    breaks.append(("flip gate " + g["id"], B))
for p in R["policy"]:
    if p["id"] in ("soak_hours_min", "human_go_required", "max_candidate_days", "hotfix_soak_hours_min"):
        B = copy.deepcopy(R)
        next(y for y in B["policy"] if y["id"] == p["id"])["value"] = "1000" if p["id"] != "human_go_required" else "0"
        breaks.append(("policy %s changed" % p["id"], B))
caught = 0
for name, B in breaks:
    pb, jb = verdicts(B, cases), js_verdicts(B, cases)
    ok(pb == jb, "break '%s': the readers disagree" % name)
    if pb != py:
        caught += 1
    else:
        ok(False, "break '%s' was not caught by any case" % name)
ok(caught == len(breaks), "%d of %d deliberate breaks caught" % (caught, len(breaks)))

# 4. unknown signals never pass, in either reader
for step in sorted({g["step"] for g in R["gates"]}):
    pv = REL.decide(R, step, {})
    ok(not pv["go"], "step %s with no signals holds (Python)" % step)
    jv = js_verdicts(R, [{"step": step, "signals": ""}])[0]
    ok(jv == pv["verdict"], "step %s with no signals: readers agree" % step)

# 5. CI tallies from workflow runs
suite = [r["workflow"] for r in R["suite"] if r["dispatch"] == "1"]
green = {w: {"status": "completed", "conclusion": "success"} for w in suite}
ok(REL.ci_tally(R, green) == (0, 0, 0), "all suites green: nothing red, pending or missing")
t = dict(green)
t[suite[0]] = {"status": "completed", "conclusion": "failure"}
t[suite[1]] = {"status": "in_progress", "conclusion": None}
del t[suite[2]]
t["release"] = {"status": "in_progress", "conclusion": None}
ok(REL.ci_tally(R, t) == (1, 1, 1), "one red, one running, one missing; the release run itself doesn't count")
t = dict(green)
t[suite[0]] = {"status": "completed", "conclusion": "cancelled"}
ok(REL.ci_tally(R, t)[0] == 1, "a cancelled suite is not a pass")

# 6. the ledger writer keeps the shape, updates in place, refuses unknown columns
tmp = tempfile.mkdtemp()
try:
    real = REL.ROWS
    shutil.copytree(real, os.path.join(tmp, "rows"))
    REL.ROWS = os.path.join(tmp, "rows")
    REL.ledger("v2027.01.0", {"channel": "candidate", "commit": "abc", "cut_at": "2027-01-02T00:00Z",
                              "status": "soaking"})
    REL.ledger("v2027.01.0", {"go_by": "our human", "status": "soaking"})
    rows = REL.read("releases.csv")
    ok(len(rows) == 1 and rows[0]["go_by"] == "our human" and rows[0]["commit"] == "abc", "ledger updates in place")
    with open(os.path.join(REL.ROWS, "releases.csv"), newline="") as f:
        ok(next(csv.reader(f)) == REL.LEDGER_FIELDS, "ledger header unchanged")
    try:
        REL.ledger("v2027.01.0", {"color": "blue"})
        ok(False, "ledger accepted an unknown column")
    except ValueError:
        ok(True, "")
    R2 = REL.rows()
    ok(not REL.check(R2), "a written ledger row passes check")
    REL.ledger("2027-jan", {"channel": "stable"})
    ok(any("not vYYYY.MM.N" in b for b in REL.check(REL.rows())), "check refuses a badly named version")
    REL.ledger("2027-jan", {"channel": "nightly"})
    ok(any("unknown channel" in b for b in REL.check(REL.rows())), "check refuses an unknown channel")
finally:
    REL.ROWS = real
    shutil.rmtree(tmp)

# 7. the printed pieces
m = REL.manifest(R)
ok(set(m) == {p["id"] for p in R["parts"]} and all(v not in ("missing", "not found") for v in m.values()),
   "manifest reads every part: %s" % m)
text = REL.notes(R, "v2027.01.0")
ok(text.startswith("# DERPYBase v2027.01.0") and "## What it carries" in text, "notes have a title and parts")
cmds = REL.cut_commands("v2027.01.0", "deadbeef")
ok(cmds[0] == "git switch -c release/v2027.01.0 deadbeef" and "v2027.01.0-rc.1" in cmds[1], "cut commands")
ok(REL.VERSION_RE.match("v2027.01.0") and not REL.VERSION_RE.match("v2027.13.0"), "version pattern")

print("release: %d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
