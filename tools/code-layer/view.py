#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Draw the code layer: every function as a dot, grouped by a cut; shared shapes as Mad Libs cards with their
fills pivoted (the EAV transpose, run on code) and the Python derived from them. Two looks (ledger, blueprint).

  python tools/code-layer/view.py [--root DIR] [--out FILE]
"""
import argparse
import os
import subprocess
import sys

import layer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CUTREAD = ("Folders keep calls apart well (few calls cross a folder line), but the same shapes are written again in "
           "many folders. Lifting each shared shape into one module removes every repeated line and costs some extra "
           "crossings, one per member that now calls the shared code. Communities by calls split finer than folders "
           "and still repeat shapes: call structure alone doesn't find the shared ideas.")


def build(root):
    r = layer.run(root, os.path.join(HERE, "out"), False)
    fns = r["fns"]
    index = {f["id"]: i for i, f in enumerate(fns)}
    assign = {c["cut"]: c["assign"] for c in r["cuts"]}
    owner = {}
    shapes = []
    text = {row[0]: (row[3], row[6]) for row in r["shapes"]}
    for fam in r["fams"] + r["phrases"]:
        phrase = fam["id"].startswith("P")
        mem = []
        for m, fl in zip(fam["members"], fam["fills"]):
            fid = m["fn"]["id"] if phrase else m["id"]
            mem.append({"id": fid + ("@%d" % m["at"] if phrase else ""), "fi": index.get(fid, -1),
                        "v": [fl[layer.MARK + str(i + 1)] for i in fam["varying"]]})
            owner.setdefault(fid, fam["id"])
        t, tested = text[fam["id"]]
        if not t:
            continue
        first = (fam["members"][0]["fn"]["id"] if phrase else fam["members"][0]["id"]).replace("py:", "")
        shapes.append({"id": fam["id"], "kind": "phrase inside functions" if phrase else "whole function", "text": t,
                       "kinds": [fam["kinds"][i] for i in fam["varying"]], "members": mem, "tested": tested,
                       "saved": (len(fam["members"]) - 1) * (fam["members"][0]["lines"]), "first": first})
    funcs = [{"id": f["id"].replace("py:", ""), "g": {c: assign[c][f["id"]] for c in assign}, "l": f["lines"],
              "t": 1 if f["test"] else 0, "s": owner.get(f["id"], "")} for f in fns]
    cuts = [{k: v for k, v in c.items() if k != "assign"} for c in r["cuts"]]
    idioms = [{"first_line": x["example"], "members": x["members"], "spellings": x["spellings"], "groups": x["groups"]}
              for x in r["idioms"][:60]]
    try:
        commit = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = "?"
    return {"functions": funcs, "shapes": shapes, "cuts": cuts, "idioms": idioms, "summary": r["report"],
            "commit": commit or "?", "cutread": CUTREAD}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.abspath(os.path.join(HERE, "..", "..")))
    ap.add_argument("--out", default=os.path.join(HERE, "out", "code-layer.html"))
    a = ap.parse_args()
    data = build(a.root)
    ux = os.path.join(a.root, "semantic-layer", "ux")
    page = pagekit.fill(pagekit.read(os.path.join(HERE, "page.html")), {
        "/*FEEL*/": pagekit.script(pagekit.read(os.path.join(ux, "feel", "feel.js"))),
        "/*KIT*/": pagekit.script(pagekit.read(os.path.join(ux, "hybrids", "kit.js"))),
        "/*DATA*/null": pagekit.js(data, separators=(",", ":"), ensure_ascii=False),
    }, "code-layer")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote %s (%d functions, %d shapes)" % (a.out, len(data["functions"]), len(data["shapes"])))


if __name__ == "__main__":
    main()
