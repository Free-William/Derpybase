# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Slices of Derpish as training pairs for small models (EXPERIMENT).

Each small model learns the shared core plus the slice for its own scopes, so models stay distinct but speak the
same language (and the same language as whichever model speaks for everyone, such as Hearth's). Every pair is exact,
because it comes from the round trip: the sentence parses back into the row, so a model's answer can be checked
the same way (did it write a sentence that reads back as the right row?).

  core.jsonl            every core word: its sentence pattern, its worked example
  <scope>.jsonl         for each scope with a program or scenario (others get no file), for each program that runs at the scope: sentence -> step row (read) and row -> sentence
                        (write); for each scenario at the scope: situation -> best plan in words
  slices.csv            one row per slice: scope, pairs, own (pairs that read differently than one scope up), terms

Each pair carries split (train or test, by a hash of its input, so a repeated sentence never leaks across) and own
(true when it reads differently here than one scope up: the part of the slice that makes the area distinct).

  python slices.py build      writes views/slices/
"""
import csv
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import derpish as ct  # noqa: E402
import scenarios as scn  # noqa: E402

OUT = os.path.join(HERE, "views", "slices")


def leaf_scopes(T):
    """Every scope, in order. build() writes a slice only for a scope that some program or scenario runs at (one
    with pairs): a scope that is only a parent, or only holds terms, gets no file (audit3 AG-P1-15a)."""
    return sorted(T.scopes)


def split_of(text):
    """'test' for a fixed fifth of distinct inputs, by a hash of the input itself, so a sentence that appears in
    several programs or scopes always lands on the same side and never leaks from test into train."""
    return "test" if int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16) % 5 == 0 else "train"


def parent_of(T, scope):
    return scope.rsplit("/", 1)[0] if "/" in scope else ""


def scope_pairs(T, scope):
    """Pairs for one scope. 'own' says whether the pair reads differently here than at the scope above (a context
    value, a term or a program set here), so a slice can keep only what makes its area distinct."""
    up = parent_of(T, scope)
    above, above_little = set(), set()
    if up:
        for (n, s) in T.programs:
            if T.program(n, up) is T.programs[(n, s)] and s in T.chain(up):
                above |= set(ct.render_steps(T, n, up))
                above_little |= set(ct.render_steps(T, n, up, "little"))
    pairs = []
    for (n, s) in sorted(T.programs):
        if T.program(n, scope) is not T.programs[(n, s)] or s not in T.chain(scope):
            continue
        p = T.programs[(n, s)]
        for line, row in zip(ct.render_steps(T, n, scope), T.steps.get((n, s), [])):
            r = "%s = %s(%s)" % (row["name"], row["word"], row["args"])
            own = line not in above
            pairs.append({"scope": scope, "program": n, "task": "read", "input": line, "output": r, "own": own, "split": split_of(line)})
            pairs.append({"scope": scope, "program": n, "task": "write", "input": r, "output": line, "own": own, "split": split_of(r)})
        # the little voice (rows/voices.csv): how a tiny agent says the same step, simply and bluntly
        for line, row in zip(ct.render_steps(T, n, scope, "little"), T.steps.get((n, s), [])):
            r = "%s = %s(%s)" % (row["name"], row["word"], row["args"])
            pairs.append({"scope": scope, "program": n, "task": "say little", "input": r, "output": line, "own": line not in above_little, "split": split_of(r)})
    for name, sc in scn.scenarios(T).items():
        if sc["scope"] != scope:
            continue
        res = scn.explore(T, name)
        if res["plans"]:
            pairs.append({"scope": scope, "program": name, "task": "plan",
                          "input": "%s Start: %s." % (sc["says"], ", ".join("%s %s" % kv for kv in sorted(res["start"].items()))),
                          "output": scn.say_plan(T, name, res["plans"][0], res["start"]), "own": True,
                          "split": split_of(sc["says"])})
    return pairs


def build(T=None, out=OUT):
    T = T or ct.Language()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "core.jsonl"), "w", encoding="utf-8") as f:
        for w, r in sorted(T.words.items()):
            f.write(json.dumps({"scope": "", "program": w, "task": "word", "input": w,
                                "output": "%s | example: %s" % (r["says"], r["example"])}, sort_keys=True) + "\n")
    summary = []
    for scope in leaf_scopes(T):
        pairs = scope_pairs(T, scope)
        if not pairs:
            continue
        name = scope.replace("/", "--").replace(" ", "-") + ".jsonl"
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            for p in pairs:
                f.write(json.dumps(p, sort_keys=True) + "\n")
        terms = sorted({t for (s, t) in T.terms if s and s in T.chain(scope)})
        summary.append({"scope": scope, "file": name, "pairs": len(pairs), "own": sum(p["own"] for p in pairs),
                        "terms": "|".join(terms)})
    with open(os.path.join(out, "slices.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["scope", "file", "pairs", "own", "terms"], lineterminator="\n")
        w.writeheader()
        w.writerows(summary)
    return summary


if __name__ == "__main__":
    if sys.argv[1:] != ["build"]:
        print(__doc__)
        sys.exit(2)
    for s in build():
        print("%-45s %4d pairs" % (s["scope"], s["pairs"]))
