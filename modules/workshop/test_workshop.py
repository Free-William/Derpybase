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
from checks import built, check, done, own_holds, pages  # noqa: E402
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
    ("mapping:names-match", "fit", "a new record can't start with fit 'clean'"),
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
check(all(s["shown_by"] in held for s in stages if s["shown_by"]) and [s["stage"] for s in stages if s["shown_by"]] == ["Read", "Map", "Prove"],
      "each built stage's refusal is shown by a planted row that is held (Read, Map and Prove; Design and Build aren't built)")

# ---- Prove: the numbers Habitat 345 ran, from check rows, each with the trap it must catch
c = {i[6:]: e for i, e in ents.items() if e.get("kind") == "check"}
check({k: (v["got"], v["break_got"], v["result"]) for k, v in c.items() if k != "no-break"} == {
    "member-months": ("5; 5; 6", "7", "passed"), "ed-visits": ("7", "21", "passed"), "ed-by-month": ("3; 2; 2", "1; 3; 3; 1", "passed"),
    "quarter": ("437.5", "444.4", "passed"), "reconcile": ("8", "7", "passed"), "region": ("3; 4", "2; 5", "passed")},
      "six checks pass and each catches its trap: 7 visits not 21, the quarter 437.5 not 444.4, service months not paid months, "
      "service-month region not latest region, and every ED claim counted or listed")
check(own_holds(data, "check:") == [
    ("check:born-passed", "result", "a new record can't start with result 'passed'"),
    ("check:no-break", "result", "a check passes only when it gives the expected value and its break was shown to give a different one")],
      "a check born passed is held, and so is one called passed with no break shown, even by a person")
check(c["no-break"]["result"] == "not run", "the check with no break stays not run")
check(ents["statement:req-01"]["proved"] == 2 and ents["statement:req-03"]["checks"] == 2 and ents["statement:req-03"]["proved"] == 1,
      "each requirement says how many of its checks have passed")
db = prove.tables(os.path.join(HERE, "samples", "sunny-hollow", "data"))
check(prove.answer(db, "DELETE FROM claims").startswith("could not run") and prove.answer(db, "SELECT COUNT(*) FROM claims") == "13",
      "the prover can only read: a check whose query tries to change the tables gives an error, and the tables are untouched")

got = pages([("sunny-hollow", out, [], [("mapping:ed-visits", "fit", "clean"), ("mapping:quarter-rate", "fit", "clean")])])
if got:
    g = got["sunny-hollow"]
    check(not g["errs"] and g["rows"] > 0, "the page runs with no errors")
    check([x.get("code") for x in g["gates"]] == ["HOLD-TRANSITION"] * 2, "the page's gate refuses to call either held field clean")
done()
