"""Clashes between Dialect packs loaded together (Will 2026-12-29: be clear where packages contradict each other).

Three arms, kept as data:
  declared   what the packs themselves say about each other (rows/declared-clashes.csv; empty until packs carry it)
  spotted    Savant flags every name two packs both bring (a verb, a setting or a term)
  checked    each spotted name is compared row for row: same steps or value = agreement, else a clash row, proposed
The checked rows are what a pack would declare, so the packages-only arm learns from Savant's output after approval.

    python clash.py      -> out/clashes.csv and a one-line count per arm
"""
import collections
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.join(HERE, "..", "..", "derpish", "packs")


def rows(pack, name):
    p = os.path.join(PACKS, pack, name)
    return list(csv.DictReader(open(p, newline="", encoding="utf-8"))) if os.path.exists(p) else []


def definitions():
    """{(name, kind): {pack: definition}}: a verb's steps without its scope, a setting's value, a term's meaning."""
    out = collections.defaultdict(dict)
    for pack in sorted(os.listdir(PACKS)):
        if not os.path.isdir(os.path.join(PACKS, pack)) or pack.startswith("_"):
            continue
        steps = collections.defaultdict(list)
        for r in rows(pack, "steps.csv"):
            steps[r["program"]].append((int(r["step"]), r["name"], r["word"], r["args"]))
        for r in rows(pack, "programs.csv"):
            out[(r["program"], "verb")][pack] = tuple(sorted(steps[r["program"]]))
        for r in rows(pack, "context.csv"):
            out[(r["key"], "setting")][pack] = (r["kind"], r["value"])
        for r in rows(pack, "terms.csv"):
            out[(r["term"], "term")][pack] = r["means"].strip().lower()
    return out


def main():
    path = os.path.join(HERE, "rows", "declared-clashes.csv")
    declared = list(csv.DictReader(open(path))) if os.path.exists(path) else []
    out = []
    for (name, kind), by in sorted(definitions().items()):
        if len(by) < 2:
            continue
        packs = sorted(by)
        distinct = len(set(by.values()))
        out.append({"name": name, "kind": kind, "packs": " ".join(packs), "spotted": "yes",
                    "checked": "clash" if distinct > 1 else "agree",
                    "declared": "yes" if any(d["name"] == name for d in declared) else "no",
                    "origin": "savant", "status": "proposed" if distinct > 1 else "noted"})
    with open(os.path.join(HERE, "out", "clashes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    clashes = sum(r["checked"] == "clash" for r in out)
    print("declared by packs: %d | spotted by name: %d | checked clashes: %d (the rest agree)" %
          (len(declared), len(out), clashes))


if __name__ == "__main__":
    main()
