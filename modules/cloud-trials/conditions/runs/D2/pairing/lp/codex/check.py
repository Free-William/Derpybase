"""Run with Python 3 and a path to the BEAST checkout at ed4f949f."""
import json
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4]))
import conditions
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "modules/pocket-kin/train/runs/nesting"))
import nesting
import translator


def read(name):
    with (HERE / name).open(encoding="utf-8") as f:
        return list(map(json.loads, f))


def checked(row):
    lines = row["steps"]
    said = conditions.pip(lines)
    assert said[-1].startswith(f"Pip got all {len(lines)}."), (row["ask"], said)
    return "\n".join(lines)


plans = read("steps.jsonl")
groups = {r["pattern"]: r["groups"] for r in read("nested.jsonl")}
assert Counter(len(r["steps"]) for r in plans) == {i: 15 for i in range(4, 13)}
assert len({r["ask"] for r in plans}) == len({r["pattern"] for r in plans}) == 135
assert set(groups) == {r["pattern"] for r in plans if len(r["steps"]) >= 6}
patterns = Counter()
jobs = 0
for r in plans:
    gold = translator.steps_of(checked(r))
    assert gold and len(gold) == len(r["steps"])
    patterns[tuple(w for w, args in gold)] += 1
    jobs += gold[-1][0] == "your way"
    if r["pattern"] in groups:
        parts = groups[r["pattern"]]
        assert all(1 <= len(p["steps"]) <= 3 for p in parts)
        assert translator.steps_of(nesting.join([checked(p) for p in parts])) == gold
    assert [nesting.value(gold, seed) for seed in range(40)] == r["answers"]
    assert None not in r["answers"]
assert jobs <= 27 and max(patterns.values()) <= 3
print(len(plans), "flat,", len(groups), "nested,", jobs, "your way,", len(patterns), "operation patterns")
