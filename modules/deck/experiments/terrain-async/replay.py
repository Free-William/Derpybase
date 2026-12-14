"""Replay the task batch and compare Deck scoring with exact-pair receipts."""
import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parents[2] / "tasks")]

import deck
import tasks

SITUATION = "next-steps"
PAIR = {"terrain-walk", "async-tasks"}
RECEIPT = "file:modules/deck/experiments/terrain-async/README.md"
SETUP = "Codex + Python 3 + git, headless"


def pair_receipts(data):
    return [
        trial
        for trial in data["trials"]
        if trial["situation"] == SITUATION
        and {trial["card"], *filter(None, trial["with"].split("+"))} == PAIR
    ]


def compare(data):
    hand = deck.deal(data, SITUATION, setup=SETUP)
    scores = {card: deck.score(data, card, SITUATION, SETUP) for card in sorted(PAIR)}
    return {
        "scores": {
            card: {"mean": round(score["mean"], 4), "evidence": score["evidence"]}
            for card, score in scores.items()
        },
        "deal_pair_receipts": [row for row in hand["together"] if set(row["cards"]) == PAIR],
        "exact_pair_receipts": [
            {key: row[key] for key in ("outcome", "origin", "setup", "evidence")}
            for row in pair_receipts(data)
        ],
    }


def main():
    batch = deck.read_csv(HERE / "tasks.csv")
    task_data = tasks.load()
    task_data["log"] = batch
    items, held = tasks.fold(task_data)
    assert not held, held
    assert items["deck-t08-trigger"]["status"] == "done"
    assert items["deck-t08-trigger"]["owner"] == "codex"
    assert items["deck-t08-guard"]["after"] == ["deck-t08-trigger"]
    print(f"{len(items)} tasks, {len(batch)} events, {len(held)} held")

    actual = deck.load()
    rows = [row for row in actual["trials"] if row["evidence"] == RECEIPT]
    assert len(rows) == 1
    trial = rows[0]
    before = copy.deepcopy(actual)
    before["trials"] = [row for row in before["trials"] if row["evidence"] != RECEIPT]
    swapped = copy.deepcopy(actual)
    swapped_trial = next(row for row in swapped["trials"] if row["evidence"] == RECEIPT)
    swapped_trial["card"], swapped_trial["with"] = trial["with"], trial["card"]
    without_joker = copy.deepcopy(actual)
    without_joker["set"]["joker_slots"] = 0
    comparisons = {
        "before": compare(before),
        "as_logged": compare(actual),
        "swapped": compare(swapped),
        "without_joker": compare(without_joker),
    }
    assert comparisons["as_logged"]["scores"] != comparisons["swapped"]["scores"]
    assert comparisons["as_logged"]["exact_pair_receipts"] == comparisons["swapped"]["exact_pair_receipts"]
    assert not comparisons["without_joker"]["deal_pair_receipts"]
    assert comparisons["as_logged"]["exact_pair_receipts"] == comparisons["without_joker"]["exact_pair_receipts"]
    print(json.dumps(comparisons, indent=2))


if __name__ == "__main__":
    main()
