#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY (Antigravity / Gemini P35 fork), 2026-12-15.
"""Zero-Leakage Slice & Decision-Twin Builder (beating PR 362 slices.py & scenarios.py).

Compares three slice policies head-to-head on the exact same program corpus:
  - baseline_pr362:          hashes input independently for read vs write (inverse leakage + inherited dupes)
  - fork_a_canonical_pair:   hashes canonical unordered (line, row) pair + own-only (0% inverse leak, but step leak)
  - fork_b_program_and_twins: hashes program group + own-only + held-out scenario + held-out rule family
                              + 6-kind decision twins + matched English controls

Works standalone against master's modules/common-tongue OR directly against PR 362's modules/derpish
when --derpish-dir is passed. Also verifies the non-commutative plan deduplication hazard in scenarios.py.
"""

import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ROWS = HERE / "rows"


def _hash_bucket(key, mod=5):
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest(), 16) % mod


def _load_language(lang_dir):
    lang_dir = Path(lang_dir).resolve()
    sys.path.insert(0, str(lang_dir))
    if (lang_dir / "derpish.py").exists():
        import derpish as mod  # type: ignore
    else:
        import common_tongue as mod  # type: ignore
    cls = getattr(mod, "Language", None) or getattr(mod, "Tongue")
    return mod, cls()


def collect_corpus(lang_dir=None):
    """Collect raw (scope, program, line, row, own) step items + scenarios from a Derpish/Common-Tongue dir."""
    if lang_dir is None:
        derpish = REPO / "modules" / "derpish"
        lang_dir = derpish if derpish.exists() else (REPO / "modules" / "common-tongue")
    lang_dir = Path(lang_dir).resolve()
    mod, T = _load_language(lang_dir)

    items = []
    for scope in sorted(T.scopes):
        up = scope.rsplit("/", 1)[0] if "/" in scope else ""
        above = set()
        if up:
            for (n, s) in T.programs:
                if T.program(n, up) is T.programs[(n, s)] and s in T.chain(up):
                    above |= set(mod.render_steps(T, n, up))
        for (n, s) in sorted(T.programs):
            if T.program(n, scope) is not T.programs[(n, s)] or s not in T.chain(scope):
                continue
            for line, row in zip(mod.render_steps(T, n, scope), T.steps.get((n, s), [])):
                r_txt = f"{row['name']} = {row['word']}({row['args']})"
                items.append({
                    "scope": scope,
                    "def_scope": s,
                    "program": n,
                    "line": line,
                    "row": r_txt,
                    "own": line not in above,
                })

    plans = []
    if (lang_dir / "scenarios.py").exists():
        import scenarios as scn  # type: ignore
        for name, sc in scn.scenarios(T).items():
            res = scn.explore(T, name)
            if res["plans"]:
                plans.append({
                    "scope": sc["scope"],
                    "program": name,
                    "says": sc["says"],
                    "input": "%s Start: %s." % (sc["says"], ", ".join("%s %s" % kv for kv in sorted(res["start"].items()))),
                    "output": scn.say_plan(T, name, res["plans"][0], res["start"]),
                })
    else:
        # Fallback minimal plan fixtures when running standalone on master (pre-PR-362)
        plans = [
            {"scope": "business/food pantry", "program": "saturday at the pantry", "says": "Serve every family waiting on Saturday, spending as little money as we can.",
             "input": "Serve every family waiting on Saturday. Start: boxes 20, helpers 4, hours 2, money 300.",
             "output": "1. Buy boxes (x2). 2. Open another hour (x2). Cost 100."},
            {"scope": "games/rain jars", "program": "measure the rain", "says": "Get exactly the rain wanted into the big jar, in as few moves as we can.",
             "input": "Get exactly 4 into the 5 jar using a 3 jar. Start: big 0, small 0.",
             "output": "6 moves: fill big, pour big->small, empty small, pour big->small, fill big, pour big->small."},
        ]
    return items, plans


def load_decision_twins(rows_dir=ROWS):
    with open(Path(rows_dir) / "decision_twins.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_policy(items, plans, policy_id, twins=None):
    """Build training/test pairs under one of the three split policies."""
    twins = twins if twins is not None else load_decision_twins()
    pairs = []

    if policy_id == "baseline_pr362":
        for it in items:
            s_read = "test" if _hash_bucket(it["line"]) == 0 else "train"
            s_write = "test" if _hash_bucket(it["row"]) == 0 else "train"
            pairs.append({"scope": it["scope"], "program": it["program"], "task": "read",
                          "input": it["line"], "output": it["row"], "own": it["own"], "split": s_read})
            pairs.append({"scope": it["scope"], "program": it["program"], "task": "write",
                          "input": it["row"], "output": it["line"], "own": it["own"], "split": s_write})
        for pl in plans:
            s_plan = "test" if _hash_bucket(pl["says"]) == 0 else "train"
            pairs.append({"scope": pl["scope"], "program": pl["program"], "task": "plan",
                          "input": pl["input"], "output": pl["output"], "own": True, "split": s_plan})
        return pairs

    if policy_id == "fork_a_canonical_pair":
        seen = set()
        for it in items:
            if not it["own"]:
                continue
            key = (it["line"], it["row"])
            if key in seen:
                continue
            seen.add(key)
            canon = "|".join(sorted([it["line"], it["row"]]))
            sp = "test" if _hash_bucket(canon) == 0 else "train"
            pairs.append({"scope": it["scope"], "program": it["program"], "task": "read",
                          "input": it["line"], "output": it["row"], "own": True, "split": sp})
            pairs.append({"scope": it["scope"], "program": it["program"], "task": "write",
                          "input": it["row"], "output": it["line"], "own": True, "split": sp})
        for pl in plans:
            sp = "test" if pl["scope"] == "games/rain jars" else "train"
            pairs.append({"scope": pl["scope"], "program": pl["program"], "task": "plan",
                          "input": pl["input"], "output": pl["output"], "own": True, "split": sp})
        return pairs

    if policy_id == "fork_b_program_and_twins":
        has_named_holdouts = any(
            it["scope"].startswith("healthcare/returns") or it["scope"].startswith("games/rain jars")
            for it in items
        )
        seen = set()
        for it in items:
            if not it["own"]:
                continue
            key = (it["line"], it["row"])
            if key in seen:
                continue
            seen.add(key)
            # Hold out entire unseen scenario (games/rain jars) AND entire rule family (healthcare/returns)
            # wholesale so neither inverse pairs nor sibling steps leak; fallback to program-group hash on master.
            if has_named_holdouts:
                sp = (
                    "test"
                    if (it["scope"].startswith("healthcare/returns") or it["scope"].startswith("games/rain jars"))
                    else "train"
                )
            else:
                sp = "test" if _hash_bucket(f"prog::{it['program']}") == 0 else "train"
            pairs.append({"scope": it["scope"], "program": it["program"], "task": "read",
                          "input": it["line"], "output": it["row"], "own": True, "split": sp})
            pairs.append({"scope": it["scope"], "program": it["program"], "task": "write",
                          "input": it["row"], "output": it["line"], "own": True, "split": sp})
        for pl in plans:
            sp = "test" if pl["scope"] == "games/rain jars" else "train"
            pairs.append({"scope": pl["scope"], "program": pl["program"], "task": "plan",
                          "input": pl["input"], "output": pl["output"], "own": True, "split": sp})
        # Add 6-kind executable decision twins + matched English controls (held out)
        for tw in twins:
            out_txt = f"{tw['expected_status']} | gate={tw['expected_gate']} | {tw['expected_answer_or_branch']} | witness={tw['discriminating_witness']}"
            pairs.append({"scope": tw["domain"], "program": tw["twin_id"], "task": "decision_twin_derpish",
                          "input": tw["derpish_input"], "output": out_txt, "own": True, "split": "test"})
            pairs.append({"scope": tw["domain"], "program": tw["twin_id"], "task": "decision_twin_english_ctrl",
                          "input": tw["english_control_input"], "output": out_txt, "own": True, "split": "test"})
        return pairs

    raise ValueError(f"Unknown policy: {policy_id}")


def audit_split(pairs):
    """Measure leakage, duplication, holdout coverage, and twin/control balance."""
    train = [p for p in pairs if p["split"] == "train"]
    test = [p for p in pairs if p["split"] == "test"]
    train_io = {(p["input"], p["output"]) for p in train}
    train_progs = {p["program"] for p in train}

    rev_hits = [p for p in test if (p["output"], p["input"]) in train_io]
    distinct_test = {(p["task"], p["input"], p["output"]) for p in test}
    distinct_rev = {(p["task"], p["input"], p["output"]) for p in rev_hits}
    prog_overlap_rows = [p for p in test if p["program"] in train_progs]

    plans_test = sum(1 for p in test if p["task"] == "plan")
    plans_total = sum(1 for p in pairs if p["task"] == "plan")
    twins_derpish = sum(1 for p in pairs if p["task"] == "decision_twin_derpish")
    twins_english = sum(1 for p in pairs if p["task"] == "decision_twin_english_ctrl")
    inherited_dupes = sum(1 for p in pairs if not p["own"])

    return {
        "total_rows": len(pairs),
        "train_rows": len(train),
        "test_rows": len(test),
        "inherited_dupes": inherited_dupes,
        "rev_leak_rows": len(rev_hits),
        "rev_leak_row_pct": round(100.0 * len(rev_hits) / len(test), 1) if test else 0.0,
        "rev_leak_distinct": len(distinct_rev),
        "test_distinct": len(distinct_test),
        "rev_leak_distinct_pct": round(100.0 * len(distinct_rev) / len(distinct_test), 1) if distinct_test else 0.0,
        "same_program_leak_rows": len(prog_overlap_rows),
        "plans_in_test": f"{plans_test}/{plans_total}",
        "twins_derpish": twins_derpish,
        "twins_english_ctrl": twins_english,
    }


def check_non_commutative_dedup():
    """Counterexample proving scenarios.py Counter(moves) dedup drops valid distinct non-commutative plans."""
    # Two genuinely distinct state-machine plans using the SAME multiset of moves in different order:
    # State (x, y) starting at (0, 0). Moves: 'add1' -> (x+1, y); 'double_x' -> (2*x, y); 'copy' -> (x, x).
    # Plan 1: add1 -> double_x -> copy reaches (2, 2)
    # Plan 2: add1 -> copy -> double_x reaches (2, 1)  (different outcome, SAME move multiset!)
    # If goal is "x >= 2", both reach the goal with different final states (2,2) vs (2,1) and different side effects.
    plans = [
        {"moves": ["add1", "double_x", "copy"], "state": {"x": 2, "y": 2}, "cost": 3},
        {"moves": ["add1", "copy", "double_x"], "state": {"x": 2, "y": 1}, "cost": 3},
    ]

    # PR 362 scenarios.distinct() (bag dedup):
    kept_bag, bags = [], []
    for p in plans:
        bag = Counter(p["moves"])
        if any(b == bag or all(bag[k] >= v for k, v in b.items()) for b in bags):
            continue
        kept_bag.append(p)
        bags.append(bag)

    # Row-flagged distinct(plans, commutative=False):
    kept_ordered, seen_seq = [], set()
    for p in plans:
        seq = tuple(p["moves"])
        if seq in seen_seq:
            continue
        seen_seq.add(seq)
        kept_ordered.append(p)

    return {
        "distinct_final_states": len({tuple(sorted(p["state"].items())) for p in plans}),
        "pr362_bag_dedup_kept": len(kept_bag),
        "row_flagged_non_commutative_kept": len(kept_ordered),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--derpish-dir", default=None, help="Path to modules/derpish (PR 362) or modules/common-tongue")
    a = ap.parse_args(argv)
    items, plans = collect_corpus(a.derpish_dir)
    for pid in ("baseline_pr362", "fork_a_canonical_pair", "fork_b_program_and_twins"):
        m = audit_split(build_policy(items, plans, pid))
        print(f"{pid:26s} {json.dumps(m)}")
    print("non_commutative_counterexample:", check_non_commutative_dedup())


if __name__ == "__main__":
    main()
