# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The break-it round's findings as rows (breakit/cases.csv, from Codex and Antigravity's blind rounds on PR 538),
run on every back end against the interpreter. 'agree' means every row gives the interpreter's answer (or a hold
at a lane edge); 'refused' means the program isn't lowered at all, which is honest, never a guessed answer.
Writes breakit/results.csv."""
import ast
import csv
import datetime  # noqa: F401  (the rows column writes datetime.date)
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fuzz  # noqa: E402
import modern  # noqa: E402

STEP = re.compile(r"\s*(\w+)=([^(]+)\((.*)\)\s*$")


def cases():
    return list(csv.DictReader(open(os.path.join(HERE, "breakit", "cases.csv"), encoding="utf-8")))


def steps_of(text, data):
    cols = sorted({c for r in data for c in r})
    st = [{"name": "f_" + c, "word": "field", "args": 'row|"%s"' % c} for c in cols]
    last = None
    for part in text.split(";"):
        m = STEP.match(part)
        st.append({"name": m.group(1), "word": m.group(2).strip(), "args": m.group(3)})
        last = m.group(1)
    return st, last


def main(targets=("c",) + tuple(modern.TARGETS)):
    T = fuzz.dl.Language()
    out, d = [], tempfile.mkdtemp()
    for c in cases():
        data = eval(c["rows"], {"datetime": datetime})   # noqa: S307 (our own rows)
        for item in filter(None, (c.get("context") or "").split(";")):   # key=kind:value, a context row of the case's own
            key, kv = item.split("=", 1)
            kind, value = kv.split(":", 1)
            T.context[(fuzz.SCOPE, key.strip())] = {"scope": fuzz.SCOPE, "key": key.strip(), "kind": kind, "value": value}
        st, last = steps_of(c["steps"], data)
        name = "breakit " + c["id"]
        fuzz.install(T, name, st, last)
        try:
            res = list(fuzz.compare(T, name, data, targets, d))
        except NotImplementedError as e:
            out.append({"id": c["id"], "target": "all", "got": "refused", "expect": c["expect"], "ok": c["expect"] == "refused", "detail": str(e)})
            continue
        for t, bad, edges, rows_bad in res:
            got = "agree" if not bad else "wrong"
            out.append({"id": c["id"], "target": t, "got": got, "expect": c["expect"], "ok": got == c["expect"],
                        "detail": "; ".join("%r: interpreter %r, back end %r" % (r, w, g) for r, w, g in rows_bad[:3])})
    with open(os.path.join(HERE, "breakit", "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    return out


if __name__ == "__main__":
    res = main()
    for r in res:
        if not r["ok"]:
            print(r)
    print("%d/%d break-it results as expected" % (sum(r["ok"] for r in res), len(res)))
