"""Run with the path to a translator-nesting checkout. No model or sealed asks needed."""
import collections
import functools
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "modules/pocket-kin/train/runs/nesting"))
import nesting
import translator
import pairing

pairing.language = functools.lru_cache(None)(pairing.language)


def rows(name):
    return [json.loads(line) for line in (here / (name + ".jsonl")).read_text(encoding="utf8").splitlines()]


def expected(r):
    # Interpret the request separately from Pip's Derpish reading.
    plain = {"Remove duplicates in first occurrence order": "without repeats",
             "Take the first item": "first of", "Take the last item": "last of",
             "Count the remaining items": "count", "Count the different items": "count different"}
    src = r["source"]
    prefix = "Use the " + src + ". "
    assert r["ask"].startswith(prefix)
    result, cols = [], []
    for sentence in r["ask"][len(prefix):-1].split(". "):
        arg = ""
        if sentence.startswith("Keep entries matching '"):
            word, arg = "keep", sentence.split("'")[1]
            cols.append([arg, "yes/no"])
        elif sentence.startswith("Sort by "):
            word, arg = "in order of", sentence[8:-10]
            cols.append([arg, "sortable"])
        elif sentence.startswith("Read the "):
            word, arg = "each", sentence[9:-14]
            cols.append([arg, "value"])
        elif sentence in plain:
            word = plain[sentence]
        else:
            word, arg = "your way", sentence[0].lower() + sentence[1:]
        result.append((word, src + ("|" + arg if arg else "")))
        src = "#" + str(len(result) - 1)
    assert sorted(cols) == sorted(r["columns"]), (cols, r)
    return result


flat = rows("steps")
nested = {r["pattern"]: r["groups"] for r in rows("nested")}
assert collections.Counter(len(r["steps"]) for r in flat) == {n: 15 for n in range(4, 13)}
assert len({r["ask"] for r in flat}) == len({r["pattern"] for r in flat}) == 135
assert len(nested) == len(rows("nested")) == 105
jobs = 0
shapes = collections.Counter()
answers = {}
for r in flat:
    key = r["pattern"]
    want = expected(r)
    shapes[tuple(w for w, _ in want)] += 1
    jobs += want[-1][0] == "your way"
    got = translator.steps_of("\n".join(r["steps"]))
    assert got == want and len(got) == len(r["steps"]), (key, got, want)
    if len(got) >= 6:
        texts, asks = [], []
        for k, group in enumerate(nested[key], 1):
            assert group["name"] == f"group {k}" and 1 <= len(group["steps"]) <= 3
            src = r["source"] if k == 1 else f"group {k-1} result"
            prefix = "Use the " + src + ". "
            assert group["ask"].startswith(prefix)
            asks.append(group["ask"][len(prefix):])
            texts.append("\n".join(group["steps"]))
            assert len(translator.steps_of(texts[-1])) == len(group["steps"])
        assert "Use the " + r["source"] + ". " + " ".join(asks) == r["ask"]
        joined = translator.steps_of(nesting.join(texts))
        assert joined == want, key
    else:
        joined = got
    assert nesting.right(joined, want), key
    answers[key] = nesting.value(got, 0)
assert jobs <= len(flat) // 5 and max(shapes.values()) <= 3
path = here / "answers.json"
if "--record" in sys.argv:
    path.write_text(json.dumps(answers, indent=2) + "\n", encoding="utf8")
assert answers == json.loads(path.read_text(encoding="utf8"))
print(len(flat), "flat,", len(nested), "nested,", jobs, "your way,", len(shapes), "operation sequences, 40 seeds each")
