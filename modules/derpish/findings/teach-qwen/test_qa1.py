# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the QA1 harness, on the public dev family (library loans). Run: python test_qa1.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "cloud-trials", "conditions"))
import qa1  # noqa: E402

S = qa1.Set(os.path.join(HERE, "dev"))
ok = 0


def check(name, cond):
    global ok
    if not cond:
        raise SystemExit("FAIL " + name)
    ok += 1


def reply(item, decision="run", programs=None, extra=""):
    text = "Decision: %s\n%s" % (decision, extra)
    for p in programs if programs is not None else S.gold.get(item, []):
        text += "Program: %s (takes %s)\n%s\n" % (p["program"], ", ".join(p["takes"]), "\n".join(p["lines"]))
    return {"item": item, "raw": text}


def swap(item, old, new):
    out = []
    for p in S.gold[item]:
        out.append(dict(p, lines=[l.replace(old, new) for l in p["lines"]]))
    return out


# 1. every gold bundle in the dev set runs, equals expect, and Python agrees
rep = qa1.check_set(S)
check("dev gold all right", not [r for r in rep if any(str(v).startswith(("WRONG", "DISAGREES")) for v in r.values())])
check("python lowers every run item", all(r.get("python") == "agrees" for r in rep if r["decision"] == "run"))

# 2. gold as a reply scores right; asks and holds right when the decision is right
gold_replies = [reply(i, S.items[i]["decision"]) for i in sorted(S.items)]
res = qa1.score(S, gold_replies)
check("gold replies all right", all(r["right"] for r in res))
check("subsets counted", all(r["subsets"] == "%d/%d" % (qa1.SUBSETS + 2, qa1.SUBSETS + 2) for r in res if r["want"] == "run"))

# 3. wrong readings are caught
wrong = [
    ("on due day counts as late", "lib1", swap("lib1", "*due* is before *back*", "*back* is before *due*")),
    ("loans not members", "lib2", [dict(S.gold["lib2"][0], lines=[S.gold["lib2"][0]["lines"][0],
                                   "2. *answer* is how many there are in *out now*."])] + S.gold["lib2"][1:]),
    ("cents not dollars", "lib3", [dict(S.gold["lib3"][0], lines=S.gold["lib3"][0]["lines"][:2] +
                                   ["3. *answer* is *cents* all added up."])] + S.gold["lib3"][1:]),
    ("books not dvds", "lib4", swap("lib4", '"dvd"', '"book"')),
]
for name, item, progs in wrong:
    r = qa1.score(S, [reply(item, programs=progs)])[0]
    check("caught: " + name, r["read"] == "yes" and not r["right"])

# 4. decisions: run where ask is wanted is wrong, and so is ask where run is wanted
check("run on an ask item is wrong", not qa1.score(S, [reply("lib6", "run", S.gold["lib1"])])[0]["right"])
check("ask on a run item is wrong", not qa1.score(S, [reply("lib1", "ask", [], "Question: which?\n")])[0]["right"])
check("hold right", qa1.score(S, [reply("lib7", "hold", [], "Missing: renewals\n")])[0]["right"])

# 5. a line Pip can't read is reported, not guessed
bad = swap("lib1", "is how many there are in", "is the count of")
r = qa1.score(S, [reply("lib1", programs=bad)])[0]
check("unread line reported", r["read"] != "yes" and not r["right"])

# 6. a chatty wrapper (think block, code fence, bold labels) still parses
raw = "<think>hmm</think>\n```\n**Decision:** run\n" + reply("lib1")["raw"].split("\n", 1)[1] + "```"
check("wrapped reply parses", qa1.score(S, [{"item": "lib1", "raw": raw}])[0]["right"])

# 7. the card holds the request, the columns, and no expected answer
sysm, user = qa1.card_text(S, "lib3")
check("card has request", "Eastside branch collect" in user and '"fine_cents"' in user)
check("card leaks no expect or note", "900 cents" not in sysm + user)

# 7b. the Q09 widen rows (W4-W7) turn BE1's near-miss shapes into core lines that compute the gold answers
cols = [c["column"] for c in S.columns]
near = {"lib3": [{"program": "eastside fines", "takes": ["loans"], "lines": [
            '1. *east* is those of *loans* for which *branch* is "Eastside".',
            "2. *cents* is the *fine_cents* of each of *east*.", "3. *total* is all the *cents* added up.",
            "4. *answer* is *total* divided by 100."]}],
        "lib4": [{"program": "dvds by branch", "takes": ["loans"], "lines": [
            '1. *dvds* is those of *loans* for which *kind* is "dvd".',
            "2. *answer* is how many times each of *branch* appears in *dvds*."]}]}
for item, progs in near.items():
    wide, used = qa1.widen(progs, cols)
    r = qa1.score(S, [reply(item, programs=progs)], widened=True)[0]
    check("widen %s reads and is right (%s)" % (item, ",".join(used)), r["read"] == "yes" and r["right"])

# 8. the flowchart that runs: the natural "came back early" sends the 4 still-out loans down the blank lane
import csv, runflow, tempfile  # noqa: E401,E402
out = tempfile.mkdtemp()
runflow.main(["--set", os.path.join(HERE, "dev"), "--family", "library",
              "--bundle", "naive|" + os.path.join(HERE, "dev", "early-naive.txt"),
              "--bundle", "guarded|" + os.path.join(HERE, "dev", "early-guarded.txt"), "--out", out])
P = list(csv.DictReader(open(os.path.join(out, "passes.csv"))))
yes = lambda f: sorted(r["row"] for r in P if r["flow"] == f and r["step"] == "answer" and r["value"] == "yes")
blank = sorted(r["row"] for r in P if r["flow"] == "F1" and r["step"] == "back" and r["value"] == "blank")
check("flow: blank lane rows say yes when unguarded", set(blank) <= set(yes("F1")) and len(yes("F1")) == 6)
check("flow: guarded says yes only for loans back early", yes("F2") == ["L01", "L12"])
check("flow: step rows in the process-flows shape", list(csv.DictReader(open(os.path.join(out, "steps.csv"))))[0].keys()
      >= {"flow", "step", "kind", "label", "doer", "freedom", "level", "enforced_by", "evidence"})

print("test_qa1: %d checks ok" % ok)
