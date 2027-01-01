# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build "The walk": the Brain Carnival's terrain trees with every branch the agents walked, tabled or dropped.

    python semantic-layer/ux/walk/build.py [--out _build/walk/index.html] [--check]

Everything drawn comes from rows: modules/terrain/rows (nodes, calls, finds, walks, briefs, personas) and this
folder's rows (what each call and kind of find looks like, and each tree's name). This file only joins them and
writes them into walk.html. --check builds in memory and fails if a node's call or a find's kind has no row here."""
import argparse
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TERRAIN = os.path.join(REPO, "modules", "terrain", "rows")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pagekit"))
import pagekit  # noqa: E402


def rows(*p):
    with open(os.path.join(*p), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def data():
    trees = {r["tree"]: r for r in rows(HERE, "rows", "trees.csv")}
    calls = {r["node"]: r for r in rows(TERRAIN, "calls.csv")}
    terrain = rows(TERRAIN, "nodes.csv")
    ids = {r["id"] for r in terrain}
    errors = []
    if len(ids) != len(terrain):
        errors.append("duplicate node id")
    errors.extend("unknown call node " + key for key in sorted(calls.keys() - ids))
    walks = rows(TERRAIN, "walks.csv")
    for r in walks:
        if r["node"] not in ids:
            errors.append("unknown walk node " + r["node"])
    order = {r["node"]: i for i, r in enumerate(walks)}
    if len(order) != len(walks):
        errors.append("duplicate walk node")
    finds = {}
    for r in rows(TERRAIN, "finds.csv"):
        if r["node"] not in ids:
            errors.append("unknown find node " + r["node"])
        finds.setdefault(r["node"], []).append({"kind": r["kind"], "said": r["said"], "late": r["late"] == "yes"})
    source = rows(TERRAIN, "gems.csv")
    keys = set()
    for r in source:
        key = r["node"] or r["gem"]
        if not key.strip() or key in keys or (r["node"] and key not in ids):
            errors.append("duplicate or unknown gem key " + key)
        keys.add(key)
    gems = {r["node"]: {"gem": r["gem"], "from": r["from"], "reuses": r["reuses"], "scores": []} for r in source if r["node"]}
    for r in rows(TERRAIN, "gem_scores.csv"):
        if r["gem"] not in keys or r["build"] not in ("yes", "later", "no"):
            errors.append("invalid gem score %s: %s" % (r["gem"], r["build"]))
        if r["gem"] in gems:
            gems[r["gem"]]["scores"].append({"by": r["by"], "build": r["build"], "test": r["first_step"], "risk": r["risk"]})
    nodes = []
    for r in terrain:
        if r["tree"] not in trees:
            continue
        c = calls.get(r["id"], {})
        nodes.append({"id": r["id"], "parent": r["parent"], "tree": r["tree"], "depth": int(r["depth"] or 0),
                      "persona": r["persona"], "move": r["move"], "p": float(r["p"] or 0), "ask": r["ask"],
                      "call": c.get("call", "root" if not r["parent"] else "tabled"), "bubble": c.get("bubble", ""),
                      "why": c.get("why", ""), "instead": c.get("instead", ""), "origin": c.get("origin", ""),
                      "walk": order.get(r["id"], -1), "finds": finds.get(r["id"], []), "gem": gems.get(r["id"])})
    return {"errors": errors, "nodes": nodes, "trees": list(trees.values()), "calls": rows(HERE, "rows", "calls.csv"),
            "kinds": rows(HERE, "rows", "finds.csv"), "personas": rows(TERRAIN, "personas.csv")}


def check(d):
    calls = {c["call"] for c in d["calls"]} | {"root"}
    kinds = {k["kind"] for k in d["kinds"]}
    bad = ["node %s: call %r has no row in walk/rows/calls.csv" % (n["id"], n["call"]) for n in d["nodes"] if n["call"] not in calls]
    bad += ["node %s: find kind %r has no row in walk/rows/finds.csv" % (n["id"], f["kind"]) for n in d["nodes"] for f in n["finds"] if f["kind"] not in kinds]
    ids = {n["id"] for n in d["nodes"]}
    bad += ["gem on node %s has a score %r that is not yes, later or no" % (n["id"], s["build"]) for n in d["nodes"] if n["gem"] for s in n["gem"]["scores"] if s["build"] not in ("yes", "later", "no")]
    bad += ["node %s: parent %s is not a node" % (n["id"], n["parent"]) for n in d["nodes"] if n["parent"] and n["parent"] not in ids]
    return bad + d["errors"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "_build", "walk", "index.html"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    d = data()
    problems = check(d)
    if problems:
        sys.exit("\n".join(problems))
    if a.check:
        print("walk rows OK: %d nodes, %d walked" % (len(d["nodes"]), sum(n["call"] == "walked" for n in d["nodes"])))
        sys.exit(0)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    pagekit.write_data(os.path.join(HERE, "walk.html"), a.out, d)
    print("wrote", a.out)
