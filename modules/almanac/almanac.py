# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Almanac Sprout, the seed-counting mole: the forecast ledger.

Every forecast is a row: id, made (date), due (date), claim, p (the odds it comes true, 0 to 1), by (who made it),
outcome (yes, no, or blank while it's open). A forecast with no due date or no odds isn't a forecast, and is refused.
Resolved forecasts are scored with the Brier score (mean of (p - outcome)^2; 0 is perfect, 0.25 is always
saying 50%). The bar is to beat 0.25 once at least MIN_RESOLVED have resolved. Standard library only.

  python modules/almanac/almanac.py score forecasts.csv
"""
import argparse
import csv
import datetime as dt
import json
import sys

MIN_RESOLVED = 20
BASELINE = 0.25


def problems(row):
    """Why a forecast row can't go in the ledger, or None."""
    for k in ("id", "made", "due", "claim", "p"):
        if not (row.get(k) or "").strip():
            return "a forecast needs %s" % k
    try:
        made, due = dt.date.fromisoformat(row["made"]), dt.date.fromisoformat(row["due"])
    except ValueError:
        return "made and due are dates (YYYY-MM-DD)"
    if due <= made:
        return "due comes after made"
    try:
        p = float(row["p"])
    except ValueError:
        return "p is a number"
    if not 0 <= p <= 1:
        return "p is between 0 and 1"
    if (row.get("outcome") or "") not in ("", "yes", "no"):
        return "outcome is yes, no or blank"
    return None


def score(rows, by=None):
    """Brier score over resolved forecasts (optionally one forecaster's), with the count and whether it beats
    always-50% once enough have resolved. Refused rows are listed, never scored."""
    refused, done = [], []
    for r in rows:
        why = problems(r)
        if why:
            refused.append({"id": r.get("id", ""), "why": why})
        elif r.get("outcome") and (by is None or r.get("by") == by):
            done.append((float(r["p"]), 1.0 if r["outcome"] == "yes" else 0.0))
    brier = sum((p - o) ** 2 for p, o in done) / len(done) if done else None
    return {"resolved": len(done), "brier": None if brier is None else round(brier, 4),
            "beats_baseline": None if len(done) < MIN_RESOLVED else brier < BASELINE, "refused": refused}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score", help="score the ledger")
    s.add_argument("file")
    s.add_argument("--by", help="only this forecaster")
    a = ap.parse_args(argv)
    with open(a.file, newline="", encoding="utf-8") as fh:
        out = score(list(csv.DictReader(fh)), a.by)
    print(json.dumps(out, indent=1))
    return 1 if out["refused"] else 0


if __name__ == "__main__":
    sys.exit(main())
