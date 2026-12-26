# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""One fact in, every page and brief that depends on it out, and nothing else.

The fact is real: Habitat 416, BEAST-Claude ran the kernel's v0.3.1 suite on another machine (15 tests, 80 checks,
0 failed). It is batch 04, one evidence row. This demo builds the project twice from the same store, using its two
clocks: as believed at 19:40 UTC (before 416 was posted) and at 19:50 UTC (after). Then it checks three things:

  1. the dependency index recorded at 19:40 predicts which outputs the fact should touch;
  2. every output that actually changed was predicted (a hidden dependency would fail this);
  3. the blind reviewer's brief changes only in the pinned digests of documents that changed, and carries none of
     the fact's text (it is an allow-list brief: documents and questions only).

Run (from the repository root):  python team/project/demo_propagation.py      (writes nothing)
"""
import difflib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_project as bp   # noqa: E402

BEFORE, AFTER = "2026-11-30T19:40:00Z", "2026-11-30T19:50:00Z"


def run(verbose=True):
    say = print if verbose else (lambda *a, **k: None)
    batches = bp.read_batches()
    state_a, outs_a, man_a = bp.build(BEFORE, batches)
    state_b, outs_b, man_b = bp.build(AFTER, batches)
    tracked = sorted(man_a["outputs"])
    changed_rows, predicted = bp.impact(man_a, state_a, state_b)
    actual = [p for p in tracked if outs_a[p] != outs_b[p]]
    new = [b for b in batches if BEFORE < b["learned_at"] <= AFTER]

    say("The fact (%d batch, learned between %s and %s):" % (len(new), BEFORE, AFTER))
    for b in new:
        say("  %s: %s" % (b["id"], b["source"]))
        for r in b["rows"]:
            say("    %-14s %-11s %s" % (r["entity"], r["attr"], r["value"][:90]))
    say("\nRows that differ between the two clocks: %s" % ", ".join(changed_rows))
    say("\n%-46s %-10s %s" % ("output", "predicted", "changed"))
    for p in tracked:
        say("%-46s %-10s %s" % (p, "yes" if p in predicted else "-", "yes" if p in actual else "-"))
    hidden = [p for p in actual if p not in predicted]
    over = [p for p in predicted if p in tracked and p not in actual]
    say("\nCheck 1, every change was predicted: %s" % ("pass" if not hidden else "FAIL, hidden dependency in %s" % hidden))
    say("        predicted but unchanged (the index is conservative, never blind): %s" % (", ".join(over) or "none"))

    blind = "team/project/briefs/blind-reviewer.md"
    diff = [ln for ln in difflib.unified_diff(outs_a[blind].splitlines(), outs_b[blind].splitlines(), lineterm="", n=0)
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    only_digests = all(ln[1:].startswith("| `") for ln in diff)
    fact_text = [r["value"] for b in new for r in b["rows"] if len(r["value"]) >= 24]
    leaked = [t for t in fact_text if t in outs_b[blind]]
    say("Check 2, the blind brief changed only in pinned document digests: %s (%d lines)" % ("pass" if only_digests else "FAIL", len(diff)))
    say("Check 3, the blind brief carries none of the fact's text: %s" % ("pass" if not leaked else "FAIL"))
    for ln in diff:
        say("    " + ln)

    say("\nWhat changed, output by output:")
    for p in actual:
        if p == blind:
            continue
        say("\n--- %s" % p)
        for ln in difflib.unified_diff(outs_a[p].splitlines(), outs_b[p].splitlines(), lineterm="", n=0):
            if ln[:1] in "+-" and not ln.startswith(("+++", "---")):
                say("  " + (ln if len(ln) < 400 else ln[:400] + " …"))
    return {"predicted": predicted, "actual": actual, "hidden": hidden, "only_digests": only_digests, "leaked": leaked,
            "unchanged": [p for p in tracked if p not in actual]}


if __name__ == "__main__":
    res = run()
    sys.exit(1 if res["hidden"] or not res["only_digests"] or res["leaked"] else 0)
