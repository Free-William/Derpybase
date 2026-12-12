# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the Report Workshop, a pack of CSV stacked on Trace: Sunny Hollow's requirements, source SQL, semantic
layer and mockup.     python modules/workshop/test_workshop.py        (browser checks need node with Playwright)"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "paper-trail"))
sys.path.insert(0, os.path.join(HERE, "..", "trace"))
from checks import built, check, done, own_holds, pages, pt, refused, rowapp  # noqa: E402
import prove  # noqa: E402

PACK = os.path.join(HERE, "pack")
out, data, ents = built(os.path.join(HERE, "samples", "sunny-hollow"), PACK, commands={"prove": prove.main})
m = {i[8:]: e for i, e in ents.items() if e.get("kind") == "mapping"}

check(not [n for n in os.listdir(HERE) if n.endswith(".py") and n != "test_workshop.py"], "the Report Workshop is rows: no code of its own beside this test")
check(sorted(k for k, v in m.items() if v["fit"] == "clean") == ["member-months", "region"] and len(m) == 8,
      "two of eight mappings are clean: member months and region")
check(m["member-months"]["properties"] == m["region"]["properties"] == 5, "each clean mapping has approved evidence on all five properties")
check({k: v["hold_reason"] for k, v in m.items() if v["fit"] == "held"} == {
    "ed-visits": "grain mismatch", "ed-rate": "built on a held field", "quarter-rate": "definition mismatch",
    "region-filter": "same name different meaning", "care-gap-list": "nothing built", "care-gap-enrolled": "nothing built"},
      "the six held mappings each name their reason: the join on member alone, the rate built on it, the averaged quarter, "
      "County against region, and the care gap list nobody built")
check(m["ed-visits"]["against"] == 2, "ED visits carries two quoted lines that differ: the join and the paid date")
check(own_holds(data, "mapping:") + own_holds(data, "evidence:") == [
    ("mapping:ed-rate", "fit", "a report mapping is clean only with approved, quoted evidence on meaning, grain, unit, period anchor and filters"),
    ("mapping:ed-visits", "fit", "a mapping with approved evidence that differs can't be clean: a hold is never a pass"),
    ("mapping:names-match", "fit", "a record can't start with fit 'clean'"),
    ("evidence:invented", "says", "evidence must be quoted word for word from the passage it names")],
      "the four planted bad changes are each held for their own reason, and no other mapping or evidence is")
check(ents["question:region-or-county"]["standing"] == "open" and ents["statement:req-02"]["questions"] == 1, "region or county is an open question on REQ-02, not a guess")
check(ents["dataset:v_ed_visits"]["source"] == "dataset:claims" and ents["dataset:v_member_month"]["columns"] == 3
      and ents["target:quarter-rate"]["dataset"] == "dataset:v_ed_visits", "the SQL is datasets, columns and what feeds what")
check(ents["statement:req-01"]["cover"] == "held or open" and ents["statement:member-month"]["cover"] == "clean"
      and ents["statement:req-04"]["cover"] == "held or open", "every requirement says whether it is covered")

held = {h["entity"] for h in data["holds"]}
with open(os.path.join(PACK, "stages.csv"), newline="", encoding="utf-8") as f:
    stages = list(csv.DictReader(f))
with open(os.path.join(PACK, "lanes.csv"), newline="", encoding="utf-8") as f:
    lanes = list(csv.DictReader(f))
check([s["stage"] for s in stages] == ["Read", "Map", "Design", "Build", "Prove"] and {x["stage"] for x in lanes} <= {s["stage"] for s in stages},
      "five stages as rows, and every lane is an ordered list of them")
check(all(s["shown_by"] in held for s in stages if s["stage"] != "Build") and all(s["shown_by"] for s in stages),
      "each stage's refusal is shown by a row: a planted one that is held for Read, Map, Design and Prove")

# ---- Prove: the numbers Habitat 345 ran, from check rows, each with the trap it must catch
c = {i[6:]: e for i, e in ents.items() if e.get("kind") == "check"}
check({k: (v["got"], v["break_got"], v["result"]) for k, v in c.items() if k != "no-break"} == {
    "member-months": ("2026-07 | 5; 2026-08 | 5; 2026-09 | 6", "7", "passed"), "ed-visits": ("7", "21", "passed"),
    "ed-by-month": ("2026-07 | 3; 2026-08 | 2; 2026-09 | 2", "2026-07 | 1; 2026-08 | 3; 2026-09 | 3; 2026-10 | 1", "passed"),
    "monthly-rate": ("2026-07 | 600.0; 2026-08 | 400.0; 2026-09 | 333.3", "2026-07 | 200.0; 2026-08 | 600.0; 2026-09 | 333.3", "passed"),
    "member-months-region": ("2026-07 | North | 3; 2026-07 | South | 2; 2026-08 | North | 2; 2026-08 | South | 3; 2026-09 | North | 3; 2026-09 | South | 3", c["member-months"]["got"], "passed"),
    "quarter": ("437.5", "444.4", "passed"), "reconcile": ("8", "7", "passed"), "region": ("North | 3; South | 4", "North | 2; South | 5", "passed")},
      "eight checks pass and each catches its trap: 7 visits not 21, the quarter 437.5 not 444.4, service months not paid months, "
      "service-month region not latest region, and every ED claim counted or listed")
check(own_holds(data, "check:") == [
    ("check:born-passed", "result", "a record can't start with result 'passed'"),
    ("check:no-break", "result", "a check passes only when it gives the expected value and its break ran and gave a different one")],
      "a check born passed is held, and so is one called passed with no break shown, even by a person")
check(c["no-break"]["result"] == "not run", "the check with no break stays not run")
check(ents["statement:req-01"]["proved"] == 3 and ents["statement:req-03"]["checks"] == 2 and ents["statement:req-03"]["proved"] == 1,
      "each requirement says how many of its checks have passed")
db = prove.tables(os.path.join(HERE, "samples", "sunny-hollow", "data"))
check(prove.answer(db, "DELETE FROM claims").startswith("could not run") and prove.answer(db, "SELECT COUNT(*) FROM claims") == "13",
      "the prover can only read: a check whose query tries to change the tables gives an error, and the tables are untouched")

# ---- Design and Build: two designs as rows, and a dashboard that draws only what is proved
t = {i[5:]: e for i, e in ents.items() if e.get("kind") == "tile"}
check(ents["design:a"]["sealed"] == "sealed" and ents["design:a"]["tiles"] == 6 and ents["design:b"]["tiles"] == 4
      and ents["design:b"]["follows"] == "design:a", "the design from the requirements is sealed with six tiles, and the mockup's design, four tiles, follows it")
check(own_holds(data, "design:") + own_holds(data, "tile:") == [
    ("design:too-early", "sealed", "a design from the mockup starts only after the design from requirements is sealed"),
    ("tile:a-late", "mark", "a tile joins a design that is still open: a sealed design takes no new tiles")],
      "a design from the mockup started before the first was sealed is held, and so is a tile added to the sealed design")
check({k: v["shown"] for k, v in t.items() if v["certified"] == "yes"} == {
    "a-mm": "2026-07 | 5; 2026-08 | 5; 2026-09 | 6", "a-region": "North | 3; South | 4",
    "a-mm-region": c["member-months-region"]["got"]},
      "the dashboard draws three tiles, including the member-month line by month and region, each from what its passed check gave")
check(all(v["shown"] == "" and v["why_held"].startswith("Not drawn: its mapping is held (") for v in t.values() if v["certified"] == "no")
      and t["a-rate"]["check"] == "check:monthly-rate" and t["a-rate"]["why_held"] == "Not drawn: its mapping is held (built on a held field)" and ents["design:b"]["drawn"] == 0,
      "every other tile draws nothing and says why; nothing on the mockup's design may be drawn yet")
check(t["a-quarter"]["check"] == "check:quarter" and ents["check:quarter"]["result"] == "passed" and t["a-quarter"]["certified"] == "no",
      "a passed check is not enough: the quarter tile's number is proved, but the field built for it averages months, so it isn't drawn")
check(sorted(i for i, e in ents.items() if e.get("kind") == "question" and e.get("subject", "").startswith("tile:")) ==
      ["question:denominator", "question:list-or-link", "question:total-or-rate"] and t["b-total"]["questions"] == 1,
      "each difference between the two designs is an open question on a tile")

# ---- the appendices, written from approved rows by docs.csv
docs = data["docs"]
s2t = [x["text"] for x in docs["s2t"]["subjects"]["design:a"]]
ask = docs["ask"]["subjects"]
check(sum(t.startswith("Requirement: ") for t in s2t) == 6 and sum(t.endswith("(drawn)") for t in s2t) == 3
      and any("Expected 437.5, gave 437.5. Average the three monthly rates gives 444.4" in t for t in s2t),
      "source to target: every tile with its requirement, its field, its quoted evidence and its check")
check([k for k, v in ask.items() if v] == ["dataset:v_ed_visits"]
      and any(t.startswith("Differs on grain: “JOIN eligibility e ON e.member_id = c.member_id”") for t in (x["text"] for x in ask["dataset:v_ed_visits"]))
      and any("gives 7; Join claims to eligibility on the member alone gives 21" in x["text"] for x in ask["dataset:v_ed_visits"]),
      "the request to the owner is written only for the view with held fields: the quoted join, and 7 against 21")

got = pages([("sunny-hollow", out, [], [("mapping:ed-visits", "fit", "clean"), ("mapping:quarter-rate", "fit", "clean")])])
if got:
    g = got["sunny-hollow"]
    check(not g["errs"] and g["rows"] > 0, "the page runs with no errors")
    check({k: [g["state"]["tile:" + k][f] for f in ("shown", "why_held")] for k in t} == {k: [v["shown"], v["why_held"]] for k, v in t.items()},
          "the page agrees, tile by tile, on what the dashboard may draw and why the others aren't drawn")
    check([x.get("code") for x in g["gates"]] == ["HOLD-TRANSITION"] * 2, "the page's gate refuses to call either held field clean")

# ---- a second example outside healthcare, whose rows another model wrote cold from the READMEs and the first sample
mf_out, mf_data, mf = built(os.path.join(HERE, "samples", "maple-fork"), PACK, commands={"prove": prove.main})
mm = {i[8:]: e for i, e in mf.items() if e.get("kind") == "mapping"}
check(sorted(k for k, v in mm.items() if v["fit"] == "clean") == ["grade-band", "student-months"] and len(mm) == 7 and not mf_data["holds"],
      "Maple Fork (school attendance): two of seven mappings clean, and the door held none of the cold reader's rows")
check({k: v["hold_reason"] for k, v in mm.items() if v["fit"] == "held"} == {
    "chronic-students": "grain mismatch", "chronic-rate": "built on a held field", "district-rate": "definition mismatch",
    "grade-filter": "same name different meaning", "student-list": "nothing built"} and mm["chronic-students"]["against"] == 3,
      "the cold reader found each mismatch: unexcused only, the join on the student alone, the recorded date, and the averaged district rate")
mc = {i[6:]: e for i, e in mf.items() if e.get("kind") == "check"}
check(len(mc) == 8 and all(v["result"] == "passed" for v in mc.values()) and mc["district"]["got"] == "45.5" and mc["district"]["break_got"] == "45.0"
      and mc["rate-school-month"]["got"] == "Alder | 2026-09 | 66.7; Alder | 2026-10 | 0.0; Birch | 2026-09 | 50.0; Birch | 2026-10 | 50.0",
      "its eight checks pass and each break gives something else: the builder's own hand numbers (66.7, 0, 50, 50 and 45.5), reached independently")
check(sorted(i for i, e in mf.items() if e.get("kind") == "tile" and e["certified"] == "yes") == ["tile:a-grade", "tile:a-sm"]
      and mf["design:a"]["sealed"] == "sealed" and mf["design:b"]["drawn"] == 0, "its dashboard draws two tiles of five, and none of the mockup's four")
briefs = {n: open(pt.brief(PACK, mf_out, n), encoding="utf-8").read() for n in ("read", "map", "prove", "design")}
check("You are reading documents" in briefs["read"] and "REPORTS." in briefs["map"] and briefs["map"].index("You are mapping") < briefs["map"].index("REPORTS.")
      and "[statement:req-01]" in briefs["map"] and "expects must be written exactly" in briefs["prove"] and "Do not look at any mockup" in briefs["design"],
      "the briefs stack like the packs: read from Paper Trail, map and prove from Trace with the Workshop's lines after, design from the Workshop")
check("no brief called" in refused(pt.brief, PACK, mf_out, "nope"), "a brief nobody wrote is refused by name")

# ---- what the fresh review found (Sonnet, 7 December): each bypass tried for real, after the page checks
def do(*args):
    return pt.main(list(args) + ["--dir", out, "--pack", PACK, "--source", "someone trying it on"])


def holds_on(entity):
    return [h["reason"] for h in rowapp.build(PACK, out)[1]["holds"] if h["entity"] == entity and "waits with" not in h["reason"]]


for ent, bare, late, why in [
        ("mapping:sly", ["kind=mapping", "name=x"], "fit=clean", "a record can't start with fit 'clean'"),
        ("check:sly", ["kind=check", "name=x"], "result=passed", "a record can't start with result 'passed'"),
        ("design:sly", ["kind=design", "name=x", "basis=mockup"], "sealed=open", "a design from the mockup starts only after the design from requirements is sealed")]:
    do("set", ent, *bare)
    do("set", ent, late)
    check(holds_on(ent) == [why], "made bare and given its state a batch later, %s is held just the same" % ent.split(":")[0])
do("set", "tile:sly", "kind=tile", "name=x")
do("link", "tile:sly", "part_of", "design:a")
do("set", "tile:sly", "mark=bar")
check(holds_on("tile:sly") == ["a tile joins a design that is still open: a sealed design takes no new tiles"], "and so is a tile slipped into the sealed design in three steps")
do("set", "check:broken", "kind=check", "name=A check whose break can't run", "expects=13", "query=SELECT COUNT(*) FROM claims",
   "break_query=SELECT nope FROM claims", "result=not run")
prove.main([os.path.join(HERE, "samples", "sunny-hollow", "data"), "--dir", out, "--pack", PACK])
broken = rowapp.state(rowapp.build(PACK, out)[0])[0]["check:broken"]
do("set", "check:broken", "result=passed")
check(broken["got"] == "13" and broken["break_got"].startswith("could not run") and broken["result"] == "failed"
      and holds_on("check:broken") == ["a check passes only when it gives the expected value and its break ran and gave a different one"],
      "a break that can't run is not a break: the check fails, and nobody can call it passed")
do("set", "check:member-months", "got=2026-07 | 9; 2026-08 | 5; 2026-09 | 6")
check(holds_on("check:member-months") == ["what a passed check gave isn't retyped: run it again"], "what a passed check gave can't be typed over by hand")
do("set", "check:quarter", "expects=999")
do("set", "check:quarter", "query=SELECT 999")
do("set", "statement:req-01", "quote=invented words")
do("set", "design:b", "basis=requirements")
now = rowapp.state(rowapp.build(PACK, out)[0])[0]
check(now["check:quarter"]["expects"] == "437.5" and now["check:quarter"]["query"].startswith("SELECT round") and len(holds_on("check:quarter")) == 2
      and now["statement:req-01"]["quote"].startswith("Show emergency") and now["design:b"]["basis"] == "mockup",
      "a check that has run keeps its query and expected value, a quote never changes, and a design keeps its basis")
check(prove.answer(db, "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n").startswith("could not run: it ran past its budget")
      and prove.answer(db, "SELECT length(zeroblob(900000000))").startswith("could not run")
      and prove.answer(db, "SELECT COUNT(*) FROM claims") == "13", "a query that never ends or asks for a huge value is stopped, and the next one still runs")
done()
