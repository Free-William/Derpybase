# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pinny Corkwell, the portfolio jay: signs finished art into the portfolio, or says why not.

A piece is a row: piece, title, brief, character (the Self credited), makers (member ids, | separated, in the
order they worked), critics (member ids, |), scores (rubric scores 0-5 per critic, |, same order), source (the
editable SVG or code file), destination (public or play). The roster (communities/rows/roster.csv) says each
maker's family and licence lane.

Pinny refuses to sign a piece when:
  - its brief or its credited character is missing;
  - any maker or critic isn't on the roster;
  - a public piece has a maker whose licence lane is play (non-commercial weights stay in play);
  - fewer than two critics scored it, or its critics all come from one maker (so one model's blind spot passes);
  - its median score is under PASS (3 of 5);
  - it has no editable source.
Standard library only.

  python modules/pinboard/pinboard.py check portfolio.csv --roster modules/switchboard/communities/rows/roster.csv
"""
import argparse
import csv
import json
import statistics
import sys

PASS = 3.0


def load_roster(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["id"]: r for r in csv.DictReader(fh)}


def problems(piece, roster):
    out = []
    if not piece.get("brief", "").strip():
        out.append("no brief")
    if not piece.get("character", "").strip():
        out.append("no character credited")
    makers = [m for m in piece.get("makers", "").split("|") if m]
    critics = [c for c in piece.get("critics", "").split("|") if c]
    for m in makers + critics:
        if m not in roster:
            out.append("%s isn't on the roster" % m)
    if not makers:
        out.append("no makers")
    if piece.get("destination") == "public":
        for m in makers:
            if roster.get(m, {}).get("lane") == "play":
                out.append("%s's licence keeps it in play, so this piece can't go public" % m)
    makers_of = {roster[c]["maker"] for c in critics if c in roster}
    if len(critics) < 2:
        out.append("needs two critics, has %d" % len(critics))
    elif len(makers_of) < 2:
        out.append("its critics all come from one maker")
    try:
        scores = [float(s) for s in piece.get("scores", "").split("|") if s != ""]
    except ValueError:
        scores = []
        out.append("scores are numbers")
    if len(scores) != len(critics):
        out.append("one score per critic")
    elif scores and statistics.median(scores) < PASS:
        out.append("median score %.1f is under %.1f" % (statistics.median(scores), PASS))
    if not piece.get("source", "").strip():
        out.append("no editable source")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check every piece")
    c.add_argument("file")
    c.add_argument("--roster", required=True)
    a = ap.parse_args(argv)
    roster = load_roster(a.roster)
    with open(a.file, newline="", encoding="utf-8") as fh:
        res = {p["piece"]: problems(p, roster) for p in csv.DictReader(fh)}
    print(json.dumps(res, indent=1))
    return 1 if any(res.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
