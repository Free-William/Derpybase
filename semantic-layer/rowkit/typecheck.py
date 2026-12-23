#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Every type that changes on a round trip through two maps, and every pair of maps whose composition disagrees with
a direct map between the same systems. Known ones are rows in typemap_losses.csv (accepted or open, with why); a new
one makes this exit 1.   python typecheck.py [--all]"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def findings():
    idx = {r["map"]: r for r in read("typemap_index.csv")}
    M = {}
    for r in read("typemaps.csv"):
        M.setdefault(r["map"], {})[r["from_type"]] = r["to_type"]
    out = []
    for a in M:
        for b in M:
            A, B = idx[a], idx[b]
            if A["to_system"] != B["from_system"] or a == b:
                continue
            if A["from_system"] == B["to_system"]:
                for k, v in M[a].items():
                    if v in M[b] and M[b][v] != k:
                        out.append(("round_trip", a, b, k, M[b][v], ""))
            for c in M:
                C = idx[c]
                if c in (a, b) or C["from_system"] != A["from_system"] or C["to_system"] != B["to_system"]:
                    continue
                for k in M[a] | M[c]:
                    v = M[a].get(k, A["fallback"] or None)
                    if v is None:
                        continue
                    composed = M[b].get(v, B["fallback"] or None)
                    direct = M[c].get(k, C["fallback"] or None)
                    if composed is not None and direct is not None and composed != direct:
                        out.append(("disagree", a + "+" + b, c, k, composed, direct))
    return out


def _format(f):
    kind, first, second, typ, becomes, direct = f
    if kind == "disagree":
        return "%s %s vs %s: %s -> %s (direct %s)" % (kind, first, second, typ, becomes, direct)
    return "%s %s then %s: %s -> %s" % (kind, first, second, typ, becomes)


def main(argv):
    known = {(r["kind"], r["first"], r["second"], r["type"], r["becomes"], r["direct"]): r
             for r in read("typemap_losses.csv")}
    new = 0
    for f in findings():
        r = known.get(f)
        if r is None:
            new += 1
            print("NEW  %s" % _format(f))
        elif "--all" in argv:
            print("%-9s%s (%s)" % (r["status"], _format(f), r["why"]))
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
