# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Slices of Common Tongue as training pairs for small models (EXPERIMENT).

Each small model learns the shared core plus the slice for its own scopes, so models stay distinct but speak the
same tongue (and the same tongue as whichever model speaks for everyone, such as Hearth's). Every pair is exact,
because it comes from the round trip: the sentence parses back into the row, so a model's answer can be checked
the same way (did it write a sentence that reads back as the right row?).

  core.jsonl            every core word: its sentence pattern, its worked example
  <scope>.jsonl         for each program that runs at the scope: sentence -> step row (read) and row -> sentence
                        (write); for each scenario at the scope: situation -> best plan in words
  slices.csv            one row per slice: scope, pairs, words it uses outside the core

  python slices.py build      writes views/slices/
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common_tongue as ct  # noqa: E402
import scenarios as scn  # noqa: E402

OUT = os.path.join(HERE, "views", "slices")


def leaf_scopes(T):
    """Every scope that some program or scenario runs at: each is one slice."""
    return sorted(T.scopes)


def scope_pairs(T, scope):
    pairs = []
    for (n, s) in sorted(T.programs):
        if T.program(n, scope) is not T.programs[(n, s)] or s not in T.chain(scope):
            continue
        p = T.programs[(n, s)]
        for line, row in zip(ct.render_steps(T, n, scope), T.steps.get((n, s), [])):
            r = "%s = %s(%s)" % (row["name"], row["word"], row["args"])
            pairs.append({"scope": scope, "program": n, "task": "read", "input": line, "output": r})
            pairs.append({"scope": scope, "program": n, "task": "write", "input": r, "output": line})
    for name, sc in scn.scenarios(T).items():
        if sc["scope"] != scope:
            continue
        res = scn.explore(T, name)
        if res["plans"]:
            pairs.append({"scope": scope, "program": name, "task": "plan",
                          "input": "%s Start: %s." % (sc["says"], ", ".join("%s %s" % kv for kv in sorted(res["start"].items()))),
                          "output": scn.say_plan(T, name, res["plans"][0], res["start"])})
    return pairs


def build(T=None, out=OUT):
    T = T or ct.Tongue()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "core.jsonl"), "w", encoding="utf-8") as f:
        for w, r in sorted(T.words.items()):
            f.write(json.dumps({"scope": "", "program": w, "task": "word", "input": w,
                                "output": "%s | example: %s" % (r["says"], r["example"])}, sort_keys=True) + "\n")
    summary = []
    for scope in leaf_scopes(T):
        pairs = scope_pairs(T, scope)
        name = scope.replace("/", "--").replace(" ", "-") + ".jsonl"
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            for p in pairs:
                f.write(json.dumps(p, sort_keys=True) + "\n")
        terms = sorted({t for (s, t) in T.terms if s and s in T.chain(scope)})
        summary.append({"scope": scope, "file": name, "pairs": len(pairs), "terms": "|".join(terms)})
    with open(os.path.join(out, "slices.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["scope", "file", "pairs", "terms"], lineterminator="\n")
        w.writeheader()
        w.writerows(summary)
    return summary


if __name__ == "__main__":
    if sys.argv[1:] != ["build"]:
        print(__doc__)
        sys.exit(2)
    for s in build():
        print("%-45s %4d pairs" % (s["scope"], s["pairs"]))
