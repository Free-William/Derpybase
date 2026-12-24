"""Pass the modules/derpish directory from 832c8ac0 as the first argument."""
import csv
import sys
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "findings"))
import handoff as h

T = h.dl.Language()
high = h.dl.tiers(T)
lines = [{"word": r["word"], "phrasing": r["says"]}
         for r in h.dl._csv("voices.csv", T.rows)
         if r["voice"] == "butler" and r["word"] in high]
assert len(lines) == len(high) == 27 and {r["word"] for r in lines} == set(high)
for line in lines:
    sample = line["phrasing"].format("zero", "one", "two", "three")
    assert h.read(T, sample, lines) == {line["word"]}, line

for name, source in [("fresh", here / "asks.csv"),
                     ("repeat", here.parent.parent / "asks-codex-beast.csv")]:
    target = here / (name + ".csv")
    print(name)
    h.score(source, target)
    with target.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len({r["id"] for r in rows}) == len(rows)
    for r in rows:
        got = h.read(T, r["ask"], lines)
        r["butler"] = h.verdict(got, r["expect"])
        r["matched"] = "|".join(sorted(got))
    print("butler", Counter(r["butler"] for r in rows))
    with target.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

# Isolate the generic deadline rule without editing the project's rows.
from unittest.mock import patch

original = h.dl.phrasings(T)
filtered = [r for r in original if (r["word"], r["phrasing"]) != ("by", "{1} by {2}")]
assert len(filtered) == len(original) - 1
with patch.object(h.dl, "phrasings", return_value=filtered):
    for source in (here / "asks.csv", here.parent.parent / "asks-codex-beast.csv"):
        print("Without generic deadline", source.name)
        h.score(source)
