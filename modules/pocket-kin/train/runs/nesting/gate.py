"""Would a gate have caught the bad plans before they ran?

  python gate.py selftest
  python gate.py score        gate.csv (one row a plan) and the table

Each plan from the `rows` arms becomes rows in the tasks module's own log shape (at, by, item, attr, value; a need is an
`after` row) and goes through modules/tasks check() and fold(). That is the gate as it stands. Beside it, `deps` is the
small check it lacks: every need is the table or what an earlier row gave. Both see the plan only, never the gold.
"""
import collections
import csv
import json
import os
import re
import sys

import nesting as N
sys.path.insert(0, os.path.join(N.MODS, "tasks"))
import tasks as K

ONE_SLOT = {"without repeats", "first of", "last of", "count", "count different", "add up", "count each"}


def plan_rows(text):
    """The model's rows as written: (step, does, needs, uses, gives). Nothing is dropped or mended."""
    out = []
    for row in csv.reader([x.strip().strip("`").strip("|") for x in (text or "").splitlines() if re.match(r"^\W*\d+\s*,", x)]):
        row = ([c.strip().strip("'\"*") for c in row] + [""] * 5)[:5]
        out.append(row)
    return out


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "none"


def log_rows(rows, source):
    out = []
    for i, (_, does, needs, uses, gives) in enumerate(rows):
        item = slug(gives)

        def say(attr, value):
            out.append({"at": "2026-12-20T%02d:%02d:%02dZ" % (i // 60, i % 60, len(out) % 60), "by": "beast-claude", "item": item, "attr": attr, "value": value})
        say("title", " ".join(x for x in (does, uses) if x))
        if slug(needs) != slug(source):
            say("after", slug(needs))
        say("status", "running")
        say("result", gives)
        say("status", "done")
    return out


TABLES = K.load()


def tasks_gate(rows, source):
    """What the tasks module says as it stands: problems in the rows, and moves it holds."""
    T = dict(TABLES, log=log_rows(rows, source))
    bad = K.check(T)
    return [b for b in bad if b.startswith("log")] + [h["why"] for h in K.fold(T)[1]]


def deps(rows, source):
    """What it lacks."""
    if not rows:
        return ["no rows"]
    why, given, used = [], set(), set()
    known = {w for w, _ in N.WORDS}
    all_given = {slug(r[4]) for r in rows}
    for _, does, needs, uses, gives in rows:
        n = slug(needs)
        if does.lower() not in known:
            why.append("unknown word")
        elif does.lower() not in ONE_SLOT and not uses:
            why.append("says nothing in uses")
        if n != slug(source) and n not in given:
            why.append("needs a later step" if n in all_given else "needs something nobody gives")
        used.add(n)
        if slug(gives) in given:
            why.append("two steps give the same name")
        given.add(slug(gives))
    if slug(rows[-1][4]) != "answer":
        why.append("last step doesn't give answer")
    why += ["a step nobody uses"] * len([r for r in rows[:-1] if slug(r[4]) not in used])
    return sorted(set(why))


def judge(said, source):
    gate, dep = [], []
    for k, text in enumerate(said):
        src = "group %d result" % k if k else source
        rows = plan_rows(text)
        gate += tasks_gate(rows, src)
        dep += deps(rows, src)
    return sorted(set(gate)), sorted(set(dep))


def score():
    import translator as X
    A = {r["id"]: r for r in N.asks()}
    out, by = [], collections.defaultdict(collections.Counter)
    with open(os.path.join(N.HERE, "replies.jsonl"), encoding="utf-8") as f:
        for r in map(json.loads, f):
            a = A[r["id"]]
            if not r["way"].startswith("rows") or not a["gold"]:
                continue
            gate, dep = judge(r["said"], a["source"])
            ok = N.right(X.steps_of(r["plan"]), X.steps_of(a["gold"]))
            out.append({"who": r["who"], "way": r["way"], "id": r["id"], "steps": a["steps"], "right_result": int(ok),
                        "tasks_gate": "; ".join(gate), "deps_check": "; ".join(dep)})
            c = by[r["who"], r["way"]]
            c["plans"] += 1
            c["wrong"] += not ok
            c["gate caught wrong"] += bool(gate) and not ok
            c["gate stopped right"] += bool(gate) and ok
            c["deps caught wrong"] += bool(dep) and not ok
            c["deps stopped right"] += bool(dep) and ok
            for d in dep:
                c["why: " + d] += 1
    with open(os.path.join(N.HERE, "gate.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, out[0], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for k, c in by.items():
        print(*k, dict(c))


def selftest():
    src = "bike club letters"
    good = [["1", "keep", src, "local only", "kept"], ["2", "in order of", "kept", "price", "sorted"], ["3", "count", "sorted", "", "answer"]]
    cases = {"good": good, "out of order": [good[1], good[0], good[2]], "missing step": [good[0], good[2]],
             "unknown word": [good[0][:1] + ["filter"] + good[0][2:]] + good[1:], "no uses": [good[0][:3] + ["", "kept"]] + good[1:],
             "never answers": good[:2], "same name twice": [good[0], ["2", "in order of", "kept", "price", "kept"], ["3", "count", "kept", "", "answer"]],
             "skips a filter": [good[0], ["2", "count", src, "", "answer"]]}
    for n, rows in cases.items():
        print(n.ljust(16), "tasks gate:", tasks_gate(rows, src) or "passes", "| deps:", deps(rows, src) or "passes")


if __name__ == "__main__":
    {"score": score, "selftest": selftest}[sys.argv[1]]()
