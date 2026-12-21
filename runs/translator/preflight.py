"""Run from the repo root after translator.py build. No models or weights needed."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "modules/pocket-kin/train"))
import translator


def audit(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    prompts = defaultdict(set)
    for row in rows:
        prompts[row["messages"][1]["content"]].add(row["messages"][-1]["content"])
    return rows, prompts


if __name__ == "__main__":
    train, a = audit(root / "data/train.jsonl")
    held_path = root / "data/held.jsonl"
    held, b = audit(held_path)
    result = {"shared_prompts": len(a.keys() & b.keys())}
    for name, rows, prompts in [("train", train, a), ("held", held, b)]:
        result[name] = dict(rows=len(rows), distinct_prompts=len(prompts),
                            multiple_raw_targets=sum(len(x) > 1 for x in prompts.values()))
    # Greedy decoding can produce only one answer for each identical prompt.
    targets = defaultdict(Counter)
    for row in held:
        if row["check"] == "same steps":
            target = translator.steps_of(row["messages"][-1]["content"])
            assert target is not None
            targets[row["messages"][1]["content"]][tuple(target)] += 1
    result["english_to_steps"] = dict(
        prompts=len(targets), conflicting_prompts=sum(len(c) > 1 for c in targets.values()),
        greedy_ceiling=sum(max(c.values()) for c in targets.values()),
        rows=sum(sum(c.values()) for c in targets.values()))
    with TemporaryDirectory(dir=root) as tmp:
        answers = Path(tmp) / "answers.jsonl"
        for label in ("gold", "blank"):
            with answers.open("w", encoding="utf8") as out:
                for row in held:
                    answer = row["messages"][-1]["content"] if label == "gold" else ""
                    print(json.dumps({"answer": answer}), file=out)
            result[label] = translator.check(held_path, answers)
    print(json.dumps(result, indent=2))
