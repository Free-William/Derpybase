# SPDX-License-Identifier: Apache-2.0
"""Score matched hint benchmark rows without rerunning the models."""
import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

GATE_PATH = Path(__file__).with_name("hint_promotion_gate.csv")


def gate_rule():
    with GATE_PATH.open(encoding="utf-8", newline="") as stream:
        return next(csv.DictReader(stream))


def score(rows, rule):
    arms = {name: {} for name in (rule["baseline"], rule["with_hint"])}
    outside_comparison = set()
    for row in rows:
        key = (row["task"], row["set"], row["id"])
        if row["task"] != "tiles":
            outside_comparison.add(key)
            continue
        if row["support"] not in arms:
            continue
        cases = arms[row["support"]]
        if any(not part for part in key) or key in cases:
            raise ValueError(f"missing or duplicate case key: {row['support']} {key}")
        if row["ok"] not in ("0", "1", 0, 1):
            raise ValueError(f"invalid verdict for {key}")
        try:
            seconds = Decimal(str(row["seconds"]))
        except InvalidOperation as error:
            raise ValueError(f"missing or invalid cost for {key}") from error
        if not seconds.is_finite() or seconds < 0:
            raise ValueError(f"invalid cost for {key}")
        cases[key] = (int(row["ok"]), seconds)

    baseline, with_hint = arms.values()
    if not baseline or baseline.keys() != with_hint.keys():
        raise ValueError("both arms must cover the same nonempty set of cases")
    repairs = regressions = both_pass = both_fail = 0
    for key, (before, _) in baseline.items():
        after, _ = with_hint[key]
        repairs += before == 0 and after == 1
        regressions += before == 1 and after == 0
        both_pass += before == 1 and after == 1
        both_fail += before == 0 and after == 0

    base_cost, hint_cost = [sum(cost for _, cost in arm.values()) for arm in arms.values()]
    return {
        "repairs": repairs,
        "regressions": regressions,
        "untouched_tasks": both_pass + both_fail,
        "both_pass": both_pass,
        "both_fail": both_fail,
        "outside_comparison_tasks": len(outside_comparison),
        "paired_tasks": len(baseline),
        "baseline_cost_seconds": str(base_cost),
        "with_hint_cost_seconds": str(hint_cost),
        "total_cost_seconds": str(base_cost + hint_cost),
    }


def evaluate(rows):
    rule = gate_rule()
    try:
        evidence = score(rows, rule)
        required = rule["required_metrics"].split("|")
        missing = [field for field in required if evidence.get(field) in (None, "")]
        if missing:
            raise ValueError("missing metrics: " + ", ".join(missing))
    except (ValueError, KeyError) as error:
        return {"gate_id": rule["gate_id"], "status": rule["status_if_incomplete"], "reason": str(error)}
    return {"gate_id": rule["gate_id"], "status": rule["status_if_complete"], **evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path, help="bench-*.csv with both support levels")
    args = parser.parse_args()
    with args.ledger.open(encoding="utf-8-sig", newline="") as stream:
        result = evaluate(csv.DictReader(stream))
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == gate_rule()["status_if_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
