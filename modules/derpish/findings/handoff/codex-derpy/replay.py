"""Run from modules/derpish. Candidate rows remain local to this process."""
import csv
import sys
from pathlib import Path
from collections import Counter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parents[1])]
import handoff
import derpish as dl


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


original = dl._csv
extra = {name: rows(HERE / name) for name in ("opens.csv", "signals.csv", "phrasings.csv")}


def candidate(name, directory):
    base = original(name, directory)
    if name == "phrasings.csv":
        # Leave "are there" visible in the slot so that the scope question fires.
        base = [r for r in base if r["phrasing"] != "how many different {1} are there"]
    return base + extra.get(name, [])


def workflow():
    lang = dl.Language()
    run = dl.Run(lang, "")
    stages = [dict(name="free", word="check both", args="starts|free a|free b"),
              dict(name="pick", word="next choice", args='free|"no common start"'),
              dict(name="packet", word="pass to", args='pick|"scheduler"')]
    steps = dl.open_steps(lang, stages)
    assert len(steps) == 10 and all(s["word"] in lang.words for s in steps)
    for test, diary in [("free a", "a"), ("free b", "b")]:
        lang.programs[test, ""] = dict(program=test, scope="", takes="start", gives="ok")
        lang.steps[test, ""] = [dict(name="ok", word="is one of", args="start|" + diary)]
    for starts, a, b, want in [
        ([], [], [], None), ([0], [0], [0], 0), ([0, 30], [0], [30], None),
        ([0, 30, 60], [30, 60], [0, 60], 60), ([60, 30], [30, 60], [30, 60], 60)
    ]:
        env = dl.Env(run, dict(program="trial", scope=""), "", dict(starts=starts, a=a, b=b))
        env.pending = {s["name"]: s for s in steps}
        result = env.get("packet")
        if want is not None:
            assert result == {"for": "scheduler", "choice": want}, result
        else:
            assert isinstance(result, dl.Held) and result.note == "no common start", result
    print("workflow passed")


if __name__ == "__main__":
    for variant in (original, candidate):
        dl._csv = variant
        for path in [*sorted(HERE.parent.glob("*-codex-derpy.csv")), HERE / "playlist.csv",
                     HERE.parent / "asks-spider-dev.csv", *map(Path, sys.argv[1:])]:
            print(variant.__name__, path.name)
            handoff.score(path)
            lang = dl.Language()
            tally = Counter()
            for row in rows(path):
                p = dl.pathway(lang, row["ask"])
                if len(p["reading"]) == 1 and not p["unclear"]:
                    if p["reading"][0][0] != row["expect"]:
                        print("wrong", row["id"], row["ask"])
                    else:
                        tally["positive"] += 1
            print(tally)
    workflow()
