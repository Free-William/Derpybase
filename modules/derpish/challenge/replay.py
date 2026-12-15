"""Run from any directory with Python 3. Optional argument points at Carry's trials/t5."""
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import unsure


def rows(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def lookup(train, test):
    # No test outputs during prediction. Abstain if reverse lookup is ambiguous.
    index = {}
    for r in train:
        index.setdefault((r["scope"], r["output"]), set()).add(r["input"])
    guesses = [index.get((r["scope"], r["input"]), set()) for r in test]
    print("scope lookup correct, wrong, held",
          sum(g == {r["output"]} for g, r in zip(guesses, test)),
          sum(len(g) == 1 and r["output"] not in g for g, r in zip(guesses, test)),
          sum(len(g) != 1 for g in guesses))


def split():
    data = [json.loads(line) for p in sorted((ROOT / "views/slices").glob("*.jsonl"))
            if p.name != "core.jsonl" for line in p.read_text(encoding="utf8").splitlines()]
    test = [r for r in data if r["split"] == "test"]
    train = [r for r in data if r["split"] == "train"]
    pairs = {(r["output"], r["input"]) for r in train}
    exposed = [r for r in test if (r["input"], r["output"]) in pairs]
    print("test, inverse exposed, distinct exposed", len(test), len(exposed),
          len({(r["input"], r["output"]) for r in exposed}))
    lookup(train, test)
    for mode in ("inverse", "program"):
        # Freeze the original test. Quarantine training rows, never move tests into training.
        ends = {r[k] for r in test for k in ("input", "output")}
        programs = {r["program"] for r in test}
        kept = [r for r in train if not ends.intersection([r["input"], r["output"]])
                and (mode == "inverse" or r["program"] not in programs)]
        print(mode, "train retained", len(kept), "of", len(train))
        assert all(r["input"] not in ends and r["output"] not in ends for r in kept)
        print("same-size control (hash order)")
        control = sorted(train, key=lambda r: hashlib.sha256(
            json.dumps(r, sort_keys=True).encode()).digest())[:len(kept)]
        lookup(control, test)
        print("quarantine")
        lookup(kept, test)
        yield mode, kept, test


def worlds():
    visits = rows(ROOT / "rows/returns.csv")
    returned = [v for v in visits if v["back on"]]
    desk = {v["person"] for v in returned if v["intake"] == "ambulance"}
    extra = sorted({v["person"] for v in returned if v["earlier leg"] == "ambulance"} - desk)
    for w in rows(HERE / "worlds.csv"):
        delta = extra[:int(w["extra"])]
        # Counterfactual cohorts omit the other earlier-leg-only returners.
        a, b = len(desk), len(desk.union(delta))
        ans = dict(readings=[dict(answer=a), dict(answer=b)], differ=delta, settled=a == b)
        action = {"intake": "Use intake.", "journey": "Use journey.",
                  "open": "Count earlier legs?" if delta else "Same count."}[w["decision"]]
        yield w, ans, dict(counts=(a, b), witness=str(len(delta)), action=action)


def render(packet):
    a, b = packet["counts"]
    return f"Intake {a}. Journey {b}. Earlier leg only {packet['witness']}. {packet['action']}"


def probes():
    for w, ans, key in worlds():
        seen = set()
        for edit in rows(HERE / "edits.csv"):
            p = key.copy()
            if edit["field"] == "counts":
                p["counts"] = p["counts"][::-1]
            elif edit["field"]:
                p[edit["field"]] = edit["value"]
            line = render(p)
            if line in seen:
                continue
            seen.add(line)
            yield [w["world"], edit["edit"], line, int(not unsure.kept(ans, line)),
                   int(line == render(key))]


def carry(path):
    for line in (path / "sealed.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((path / name).read_bytes()).hexdigest() == digest
    ans = unsure.returns_twin()
    for block in (path / "replies/all.md").read_text(encoding="utf8").strip().split("\n\n")[1:]:
        label, reply = block.split("\n", 1)
        print(label, unsure.kept(ans, reply) or "pass")


if __name__ == "__main__":
    for mode, train, test in split():
        if "--export" in sys.argv:
            for name, data in (("train", train), ("test", test)):
                with open(f"{mode}-{name}.jsonl", "x", encoding="utf8") as out:
                    for row in data:
                        print(json.dumps(row, sort_keys=True), file=out)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["world", "edit", "text", "kept", "canonical"])
    writer.writerows(probes())
    if len(sys.argv) > 1 and sys.argv[1] != "--export":
        carry(Path(sys.argv[1]))
