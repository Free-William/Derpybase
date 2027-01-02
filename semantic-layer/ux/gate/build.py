# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build "The gate at work": Gearwell's 60 monthly drops pouring through the kernel's gate, row by held row.

    python semantic-layer/ux/gate/build.py [--out _build/gate/index.html] [--check]

What is drawn is rows. This folder's rows/ hold what one recorded load did (extract.py copies them from a run of
data/examples/gearwell/pipeline/run.py): drops.csv, held.csv, timing.csv, witness.csv and run.csv. They are joined
with that pipeline's own checks.csv, stages.csv and witness.csv, plus codes.csv here (each hold code's label, colour
and what releasing it would do). --check fails if a held row's code or check has no row, or the counts disagree."""
import argparse
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PIPE = os.path.join(REPO, "data", "examples", "gearwell", "pipeline")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pagekit"))
import pagekit  # noqa: E402


def rows(*p):
    with open(os.path.join(*p), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def data():
    source = rows(HERE, "rows", "drops.csv")
    errors = []
    drops = sorted({r["drop"] for r in source})
    per = {d: {"drop": d, "staged": 0, "held": 0, "noted": 0, "feeds": {}} for d in drops}
    for r in source:
        p = per[r["drop"]]
        if r["feed"] in p["feeds"]:
            errors.append("duplicate drop/feed %s/%s" % (r["drop"], r["feed"]))
        for k in ("staged", "held", "noted"):
            p[k] += int(r[k])
        p["feeds"][r["feed"]] = int(r["staged"])
    for r in rows(HERE, "rows", "timing.csv"):
        if r["drop_month"] in per:
            per[r["drop_month"]].setdefault("stages", {})[r["stage"]] = [float(r["seconds"]), int(r["rows"])]
    tol = {r["witness"]: float(r["tolerance"]) for r in rows(PIPE, "witness.csv")}
    witness = [dict(r, tolerance=tol.get(r["witness"])) for r in rows(HERE, "rows", "witness.csv")]
    held = [dict(r, line=int(r["line"]), paid=float(r["paid"]) if r["paid"] else None) for r in rows(HERE, "rows", "held.csv")]
    return {"errors": errors, "drops": [per[d] for d in drops], "held": held, "checks": rows(PIPE, "checks.csv"),
            "stages": [{k: r[k] for k in ("stage", "order", "does")} for r in rows(PIPE, "stages.csv")],
            "codes": rows(HERE, "rows", "codes.csv"), "witness": witness, "run": {r["what"]: r["value"] for r in rows(HERE, "rows", "run.csv")},
            "feeds": sorted({f for d in per.values() for f in d["feeds"]})}


def check(d):
    codes = {c["code"] for c in d["codes"]}
    checks = {(c["check"], c["code"]) for c in d["checks"]}
    bad = ["held %s line %s: code %s has no row in gate/rows/codes.csv" % (h["file"], h["line"], h["code"]) for h in d["held"] if h["code"] not in codes]
    bad += ["held %s line %s: check %s with code %s is not in pipeline/checks.csv" % (h["file"], h["line"], h["check"], h["code"]) for h in d["held"] if (h["check"], h["code"]) not in checks]
    bad.extend(d["errors"])
    by_drop = {p["drop"]: p for p in d["drops"]}
    for h in d["held"]:
        if h["feed"] not in by_drop.get(h["drop"], {}).get("feeds", {}):
            bad.append("unknown drop/feed %s/%s" % (h["drop"], h["feed"]))
    for w in d["witness"]:
        t = w["tolerance"]
        if t is None or not math.isfinite(t) or t < 0:
            bad.append("invalid tolerance for " + w["witness"])
    totals = {"staged": sum(p["staged"] for p in d["drops"]), "drops": len(by_drop), "feeds": len(d["feeds"])}
    for name, total in totals.items():
        if d["run"].get(name) != str(total):
            bad.append("run.csv %s disagrees with drops.csv (%s)" % (name, total))
    for p in d["drops"]:
        notes = sum(h["drop"] == p["drop"] and h["level"] == "note" for h in d["held"])
        if notes != p["noted"]:
            bad.append("drop %s: expected %d notes, found %d" % (p["drop"], p["noted"], notes))
        n = sum(1 for h in d["held"] if h["drop"] == p["drop"] and h["level"] != "note")
        if n != p["held"]:
            bad.append("drop %s: drops.csv says %d held rows, held.csv lists %d" % (p["drop"], p["held"], n))
    if not any(w["witness"] == "W02" for w in d["witness"]):
        bad.append("witness.csv has no W02 (the paid total that releasing a hold changes)")
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "_build", "gate", "index.html"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    d = data()
    problems = check(d)
    if problems:
        sys.exit("\n".join(problems))
    if a.check:
        print("gate rows OK: %d drops, %d staged rows, %d held or noted" % (len(d["drops"]), sum(p["staged"] for p in d["drops"]), len(d["held"])))
        sys.exit(0)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    pagekit.write_data(os.path.join(HERE, "gate.html"), a.out, d)
    print("wrote", a.out)
