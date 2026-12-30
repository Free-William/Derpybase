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

print("test_qa1: %d checks ok" % ok)
