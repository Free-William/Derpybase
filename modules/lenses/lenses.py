#!/usr/bin/env python3
"""Review lenses: which review prompts find bugs others miss, and which invent them.

Everything that decides behaviour is a row in rows/:
  lenses.csv   one review prompt per row, built from axis values
  parts.csv    the words each axis value adds to a prompt
  axes.csv     the axes, their values and the hypothesis each tests
  metrics.csv  how a lens is scored, as filters over claims (see FILTERS)
  verdicts.csv what a claim can turn out to be
  targets.csv  what gets reviewed, pinned at a commit, with its known bugs
  runs.csv     one reader running one lens on one target
  claims.csv   every claim a run made, with its verdict once checked
  bugs.csv     the real bugs, one row each, so overlap between lenses is countable
  checks.csv   the checks below, with why

This file only assembles prompts, applies the metric filters and checks the
rows. FILTERS: terms joined by ';' must all hold; 'col=a|b' matches any of the
values, 'col!=a' excludes, 'col~P' matches a prefix.

  python modules/lenses/lenses.py prompt L05 [--target T01]
  python modules/lenses/lenses.py check
  python modules/lenses/lenses.py score      # check, then draw SCOREBOARD.md
  python modules/lenses/lenses.py next [N]   # lenses and axis values not yet run
"""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")


def load(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def by(rows, key):
    return {r[key]: r for r in rows}


# ---------------------------------------------------------------- prompts

def prompt(lens_id, target_id=None):
    lens = by(load("lenses.csv"), "id")[lens_id]
    parts = by(load("parts.csv"), "id")
    pieces = [parts["preamble"]["text"], lens["perspective"]]
    for axis in ("stance", "evidence", "nothing_ok", "output"):
        pieces.append(parts[f"{axis}:{lens[axis]}"]["text"])
    pieces.append(parts["format"]["text"])
    if target_id:
        t = by(load("targets.csv"), "id")[target_id]
        pieces.insert(1, f"The folder holds: {t['what']}.")
    return "\n\n".join(p for p in pieces if p.strip())


# ---------------------------------------------------------------- filters

def match(row, expr):
    for term in filter(None, (t.strip() for t in expr.split(";"))):
        if "!=" in term:
            col, val = term.split("!=", 1)
            if row.get(col, "") in val.split("|"):
                return False
        elif "~" in term:
            col, val = term.split("~", 1)
            if not row.get(col, "").startswith(val):
                return False
        else:
            col, val = term.split("=", 1)
            if row.get(col, "") not in val.split("|"):
                return False
    return True


def score_rows():
    runs = load("runs.csv")
    claims = load("claims.csv")
    targets = by(load("targets.csv"), "id")
    metrics = load("metrics.csv")
    known = defaultdict(set)
    for b in load("bugs.csv"):
        if b["bug"] in known_ids(targets.get(b["target"], {}).get("known_bugs", "")):
            known[b["target"]].add(b["bug"])
    per_run = defaultdict(list)
    for c in claims:
        per_run[c["run"]].append(c)
    round_runs = defaultdict(list)
    for r in runs:
        round_runs[r["round"]].append(r["run"])

    def bugs_of(run, expr):
        return {c["bug"] for c in per_run[run] if c["bug"] and match(c, expr)}

    out = []
    for r in runs:
        cs = per_run[r["run"]]
        tgt_known = set().union(*(known[t] for t in r["target"].split(";")))
        vals = {}
        for m in metrics:
            kind, _, expr = m["count"].partition(":")
            if m["count"] == "run_claims":
                vals[m["id"]] = len(cs)
            elif kind == "unique":
                peers = [k for k in round_runs[r["round"]] if k != r["run"]]
                others = set().union(set(), *(bugs_of(k, expr) for k in peers))
                vals[m["id"]] = len(bugs_of(r["run"], expr) - others) if peers else ""
            elif kind == "new":
                vals[m["id"]] = len(bugs_of(r["run"], expr) - tgt_known)
            elif m["over"] == "known_bugs":
                hit = bugs_of(r["run"], m["count"])
                vals[m["id"]] = f"{len(hit & tgt_known)}/{len(tgt_known)}" if tgt_known else ""
            else:
                num = [c for c in cs if match(c, m["count"])]
                if m["over"]:
                    den = [c for c in cs if match(c, m["over"])]
                    vals[m["id"]] = f"{len(num)}/{len(den)}" if den else ""
                else:
                    vals[m["id"]] = len(num)
        out.append((r, vals))
    return out, metrics


def known_ids(spec):
    """'KCR-01..KCR-10' or 'A;B' -> set of ids."""
    ids = set()
    for part in filter(None, spec.split(";")):
        if ".." in part:
            a, b = part.split("..")
            stem = a.rstrip("0123456789")
            width = len(a) - len(stem)
            for n in range(int(a[len(stem):]), int(b[len(stem):]) + 1):
                ids.add(f"{stem}{n:0{width}d}")
        else:
            ids.add(part)
    return ids


REALISH = set()


def _init():
    REALISH.update(v["verdict"] for v in load("verdicts.csv") if v["counts_as_real"] in ("yes", "part"))


# ---------------------------------------------------------------- checks

def check():
    problems = []
    lenses, axes = load("lenses.csv"), load("axes.csv")
    parts = by(load("parts.csv"), "id")
    values = defaultdict(set)
    for a in axes:
        values[a["axis"]].add(a["value"])
    for l in lenses:
        for axis in ("stance", "evidence", "nothing_ok", "output"):
            if l[axis] not in values[axis]:
                problems.append(f"LN1 {l['id']}: {axis}={l[axis]} is not in axes.csv")
            if f"{axis}:{l[axis]}" not in parts:
                problems.append(f"LN2 {l['id']}: no words for {axis}:{l[axis]} in parts.csv")
        if len(l["why"].split()) < 3:
            problems.append(f"LN3 {l['id']}: say why the lens exists")
    lens_ids = {l["id"] for l in lenses} | {"unrecorded"}
    runs = load("runs.csv")
    run_ids = {r["run"] for r in runs}
    targets = {t["id"] for t in load("targets.csv")}
    verdicts = {v["verdict"] for v in load("verdicts.csv")}
    bugs = by(load("bugs.csv"), "bug")
    for r in runs:
        if r["lens"] not in lens_ids:
            problems.append(f"LN4 {r['run']}: lens {r['lens']} is not in lenses.csv")
        for t in r["target"].split(";"):
            if t not in targets:
                problems.append(f"LN5 {r['run']}: target {t} is not in targets.csv")
    claims = load("claims.csv")
    counts = defaultdict(int)
    for c in claims:
        counts[c["run"]] += 1
        if c["run"] not in run_ids:
            problems.append(f"LN6 {c['claim']}: run {c['run']} is not in runs.csv")
        if c["verdict"] not in verdicts:
            problems.append(f"LN7 {c['claim']}: verdict {c['verdict']} is not in verdicts.csv")
        if c["verdict"] in REALISH and c["bug"] not in bugs:
            problems.append(f"LN8 {c['claim']}: a {c['verdict']} claim must name a bug row")
        if c["verdict"] not in ("open", "shown") and not c["verified_by"].strip():
            problems.append(f"LN9 {c['claim']}: a checked claim names who checked it")
    for r in runs:
        if r["claims"].isdigit() and int(r["claims"]) != counts[r["run"]]:
            problems.append(f"LN10 {r['run']}: runs.csv says {r['claims']} claims, claims.csv has {counts[r['run']]}")
    return problems


# ---------------------------------------------------------------- views

def scoreboard(write=True):
    rows, metrics = score_rows()
    lenses = by(load("lenses.csv"), "id")
    head = ["run", "round", "lens", "family", "model", "target"] + [m["name"] for m in metrics]
    lines = [
        "# Review lens scoreboard",
        "",
        "Drawn from `rows/` by `python modules/lenses/lenses.py score`. Do not edit by hand.",
        "",
        "A lens earns its keep by **unique real** bugs (found by no other lens in its round) at a low **phantom rate**. "
        "Known recall is out of the target's known bugs; new real bugs join `rows/bugs.csv` only after someone else reproduces them.",
        "",
        "| " + " | ".join(head) + " |",
        "|" + "---|" * len(head),
    ]
    for r, vals in rows:
        name = lenses.get(r["lens"], {}).get("name", r["lens"])
        cells = [r["run"], r["round"], f"{r['lens']} {name}".strip(), r["family"], r["model"], r["target"]]
        cells += [str(vals[m["id"]]) for m in metrics]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## Metrics", ""]
    lines += [f"- **{m['name']}** ({m['id']}): {m['meaning']}." for m in metrics]
    text = "\n".join(lines) + "\n"
    if write:
        with open(os.path.join(HERE, "SCOREBOARD.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return rows, text


def next_up(n=6):
    ran = {r["lens"] for r in load("runs.csv")}
    lenses = load("lenses.csv")
    fresh = [l for l in lenses if l["id"] not in ran]
    tried = defaultdict(set)
    for l in lenses:
        if l["id"] in ran:
            for axis in ("stance", "evidence", "nothing_ok", "output"):
                tried[axis].add(l[axis])
    untried = [(a["axis"], a["value"]) for a in load("axes.csv")
               if a["axis"] != "perspective" and a["value"] not in tried[a["axis"]]]
    return fresh[:n], untried


def main(argv):
    _init()
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "prompt":
        tgt = argv[argv.index("--target") + 1] if "--target" in argv else None
        print(prompt(argv[2], tgt))
        return 0
    problems = check()
    for p in problems:
        print(p)
    if cmd == "check":
        print(f"{len(problems)} problems")
        return 1 if problems else 0
    if problems:
        return 1
    if cmd == "score":
        rows, _ = scoreboard()
        print(f"SCOREBOARD.md: {len(rows)} runs")
        return 0
    if cmd == "next":
        fresh, untried = next_up(int(argv[2]) if len(argv) > 2 else 6)
        for l in fresh:
            print(f"lens {l['id']} {l['name']} (never run)")
        for axis, value in untried:
            print(f"axis {axis}={value} (no lens that ran uses it)")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
