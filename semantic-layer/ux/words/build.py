# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build "From words to metal": one bill at a time through Derpish's plain-English steps, the C they lower to, and
that C running live as WebAssembly in the tab, checked against the interpreter's answer.

    python semantic-layer/ux/words/build.py [--out _build/words/index.html] [--check]

Everything comes from rows. The programs, their steps and the planted busters are the bills dashboard's rows
(modules/derpish/findings/browser: programs.csv, steps.csv, busters.csv); the C comes from ../metal (to_lang.py with
backends.csv); the bills are the first bill of each buster from the same invented million (docs/33). This folder's
rows say which nudges a visitor can make (nudges.csv) and how answers look (answers.csv). For every bill, program and
nudge value the interpreter's step-by-step trace is recorded here at build time; the tab runs the compiled program
on the same nudged bill and shows whether the two agree. --check fails if a program has no lowered C or a nudge names
a column no program reads."""
import argparse
import base64
import csv
import fractions
import datetime as dt
import math
from collections import Counter
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BROWSER = os.path.join(REPO, "modules", "derpish", "findings", "browser")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pagekit"))
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("bills_build", os.path.join(BROWSER, "build.py"))
B = importlib.util.module_from_spec(_spec)   # the bills dashboard's build: programs, lowering, the invented bills
_spec.loader.exec_module(B)
import derpish as dl  # noqa: E402
import pagekit  # noqa: E402
import to_lang  # noqa: E402

NOTE = {1: "", 2: "late fee", 3: "paid in person"}


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lane_row(data, tag, i):
    """one bill as lanes: {column: [int32 value, known]} plus the scenario lanes. A missing value is lane 0 and not
    known, which the lowered code reads as missing (a held value is not known with a value): rows/lowering.csv."""
    r = {c: [int(data[c][0][i]) if data[c][1][i] else 0, bool(data[c][1][i])] for c in B.COLUMNS}
    for k, v in B.SCENARIO.items():
        r[k] = [int(v), True]
    return r


def as_interp(lanes, spaces=False):
    r = {}
    for c, (v, k) in lanes.items():
        r[c] = None if not k else (B.lower.EPOCH + dt.timedelta(days=v) if c in ("due", "paid") else NOTE[v] if c == "note" else v)
    if spaces and lanes["note"][1]:
        r["note"] = "   "
    return r


def show(v):
    if isinstance(v, dl.Held) or v == "held":
        return ["held", ""]
    if isinstance(v, bool):
        return ["yes" if v else "no", ""]
    if isinstance(v, dt.date):
        return ["value", v.isoformat()]
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return ["value", str(v)]


def trace(T, p, lanes, spaces):
    tr = []
    try:
        v = dl.run(T, p, B.SCOPE, {"bill": as_interp(lanes, spaces)}, trace=tr)
    except (TypeError, KeyError, AttributeError):
        v = "held"
    steps, edge = {}, ""
    for _, name, out in tr:   # the first step that passes a lane's edge is where the compiled program stops (C53-F9)
        steps[name] = show(out)
        if isinstance(out, (int, float, fractions.Fraction)) and not isinstance(out, bool) and not edge:
            if isinstance(out, float) and not math.isfinite(out):
                edge = "wide"
            elif out != int(out):
                edge = "fraction"
            elif not -2147483648 <= out <= 2147483647:
                edge = "wide"
    return {"answer": show(v), "steps": steps, "edge": edge}


def data():
    T = B.language()
    progs = B.lowered(T)
    src = B.wasm_source(progs)
    with tempfile.TemporaryDirectory() as tmp:
        c = os.path.join(tmp, "w.c")
        open(c, "w", encoding="utf-8").write(src)
        w = os.path.join(tmp, "w.wasm")
        exports = [B.slug(p) for p in progs] + ["grab"]
        subprocess.run(["clang", "--target=wasm32", "-O2", "-nostdlib", "-ffreestanding", "-Wl,--no-entry",
                        "-Wl,--initial-memory=1048576", "-Wl,--max-memory=16777216"] + ["-Wl,--export=" + e for e in exports] +
                       ["-o", w, c], check=True, capture_output=True)
        wasm = base64.b64encode(open(w, "rb").read()).decode()
    busters = B.rows_of("busters.csv")
    dataset, tag = B.bills(20000)
    nudges = rows("nudges.csv")
    cast = []
    for b in [{"id": "B0", "buster": "a plain bill", "stresses": "", "what the dashboard should do": "Nothing special: on time, a month, a cost."}] + busters:
        k = int(b["id"][1:])
        hit = [i for i in range(len(tag)) if tag[i] == k]
        if not hit:
            continue
        i = hit[0]
        base = lane_row(dataset, tag, i)
        runs = {}
        for n in nudges:
            lo, hi, st = int(n["lo"]), int(n["hi"]), int(n["step"])
            if st <= 0 or hi < lo:
                continue  # check() reports the bad bounds
            col = n["column"]
            for d in range(lo, hi + 1, st):
                lanes = {c: list(v) for c, v in base.items()}
                if col in ("raise", "big line"):
                    lanes[col][0] = d
                elif lanes[col][1]:
                    lanes[col][0] += d
                key = n["nudge"] + ":" + str(d)
                runs[key] = {"lanes": lanes, "progs": {p: trace(T, p, lanes, k == 10) for p in progs}}
        cast.append({"spaces": k == 10, "id": b["id"], "buster": b["buster"], "row": i, "should": b["what the dashboard should do"], "lanes": base, "runs": runs})
    shows = {r["word"]: r["shows"] for r in rows("shows.csv")}
    programs = []
    for p, prog in progs.items():
        c_src = to_lang.Writer(prog, B.slug(p), "c").source()
        programs.append({"program": p, "export": B.slug(p), "inputs": prog.inputs, "gives": prog.answer,
                         "kind": [x for x in prog.steps if x["name"] == prog.answer][0]["kind"],
                         "shows": shows.get([x for x in prog.steps if x["name"] == prog.answer][0]["word"], "number"),
                         "says": T.programs[(p, B.SCOPE)]["says"], "about": T.programs[(p, B.SCOPE)]["about"],
                         "steps": [{"name": r["name"], "word": r["word"], "args": r["args"]} for r in T.steps[(p, B.SCOPE)]],
                         "c": c_src[c_src.index("\nvoid ") + 1:]})
    with open(os.path.join(BROWSER, "..", "metal", "backends.csv"), encoding="utf-8", newline="") as f:
        counts = Counter(row["lang"] for row in csv.DictReader(f))
    return {"programs": programs, "cast": cast, "nudges": nudges, "answers": rows("answers.csv"), "edges": rows("edges.csv"), "wasm": wasm,
            "columns": B.COLUMNS + list(B.SCENARIO), "note": NOTE, "epoch": B.lower.EPOCH.isoformat(),
            "backends": sum(counts.values()), "backends_by_lang": counts}


def check(d):
    reads = {i for p in d["programs"] for i in p["inputs"]}
    bad = ["program %r has no lowered C" % p["program"] for p in d["programs"] if "/* " not in p["c"]]
    bad += ["nudge %r names column %r, which no program reads" % (n["nudge"], n["column"]) for n in d["nudges"] if n["column"] not in reads]
    bad += ["unknown format " + p["shows"] for p in d["programs"] if p["shows"] not in ("number", "month")]
    expected = {"paid:0"}
    for n in d["nudges"]:
        lo, hi, step = (int(n[k]) for k in ("lo", "hi", "step"))
        if step <= 0 or hi < lo:
            bad.append("invalid bounds for " + n["nudge"])
        else:
            expected.update(n["nudge"] + ":" + str(i) for i in range(lo, hi + 1, step))
    for c in d["cast"]:
        for key in sorted(expected - c["runs"].keys()):
            bad.append("bill %s missing run %s" % (c["id"], key))
    bad += ["program %r gives a step the interpreter never traced" % p["program"] for p in d["programs"]
            if any(p["program"] not in r["progs"] or p["gives"] not in r["progs"][p["program"]]["steps"] and r["progs"][p["program"]]["answer"][0] != "held"
                   for c in d["cast"] for r in c["runs"].values())]
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "_build", "words", "index.html"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    d = data()
    problems = check(d)
    if problems:
        sys.exit("\n".join(problems))
    if a.check:
        print("words rows OK: %d programs, %d bills, %d nudged runs each" % (len(d["programs"]), len(d["cast"]), len(d["cast"][0]["runs"])))
        sys.exit(0)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    pagekit.write_data(os.path.join(HERE, "words.html"), a.out, d)
    print("wrote", a.out)
