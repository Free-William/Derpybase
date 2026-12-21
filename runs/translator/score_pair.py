"""Score two complete, ordered answer files against the pinned translator split."""
import hashlib
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "modules/pocket-kin/train"))
import translator


def verify(path, count):
    lines = path.read_text(encoding="utf8").splitlines()
    if len(lines) != count:
        raise ValueError(f"{path} has {len(lines)} answers, expected {count}")
    for i, line in enumerate(lines, 1):
        if not isinstance(json.loads(line).get("answer"), str):
            raise ValueError(f"{path} line {i} needs a string answer")


def coverage(held, answers):
    groups = {}
    for line, reply in zip(held.read_text(encoding="utf8").splitlines(),
                           answers.read_text(encoding="utf8").splitlines(), strict=True):
        row = json.loads(line)
        if row["check"] != "same steps":
            continue
        key = row["messages"][1]["content"]
        # Use the first prediction only, even if repeated generations differ.
        if key not in groups:
            groups[key] = (translator.steps_of(json.loads(reply)["answer"]), [])
        groups[key][1].append(translator.steps_of(row["messages"][-1]["content"]))
    return sum(got is not None and got in refs for got, refs in groups.values()), len(groups)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python score_pair.py BASE.jsonl TUNED.jsonl")
    held = root / "data/held.jsonl"
    receipt = json.loads((root / "receipt.json").read_text())
    if hashlib.sha256(held.read_bytes()).hexdigest() != receipt["sha256"]["held"]:
        sys.exit("Held file differs from the pinned receipt")
    base, tuned = map(Path, sys.argv[1:])
    for path in (base, tuned):
        verify(path, receipt["held"])
    before, after = (translator.check(held, path) for path in (base, tuned))
    print("part\tbase\ttuned\tof")
    for kind, row in before.items():
        print(kind, row["right"], after[kind]["right"], row["of"], sep="\t")
    left, total = coverage(held, base)
    right, _ = coverage(held, tuned)
    print("english to steps, first answer matches any reference per prompt", left, right, total, sep="\t")
