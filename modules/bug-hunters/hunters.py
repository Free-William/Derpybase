#!/usr/bin/env python3
"""Small-model bug hunters: the rows say what to run; this reads them.

  hunters.py check                          the rows agree with each other (rows/checks.csv)
  hunters.py card TARGET SUPPORT [--chunk N] the prompt a model gets for one cell (one prompt per chunk with 'chunk')
  hunters.py score [ROUND]                  metrics.csv over catches.csv, one line per model x support
  hunters.py next [ROUND]                   the cells we know least about: untried model x support x kind first

Standard library only. Every rule it applies is a row: kinds, supports, briefs, verdicts, metrics.
"""
import csv
import io
import os
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")


def rows(name):
    with open(os.path.join(ROWS, name + ".csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def by(name, key):
    return {r[key]: r for r in rows(name)}


def check():
    """The checks of rows/checks.csv; returns a list of failures."""
    bad = []
    kinds, briefs = by("kinds", "kind"), by("briefs", "brief")
    targets, truths = by("targets", "target"), rows("truths")
    for t in targets.values():
        if not os.path.exists(os.path.join(HERE, t["file"])):
            bad.append("H1 %s: no file %s" % (t["target"], t["file"]))
        if t["kind"] not in kinds:
            bad.append("H1 %s: kind %s not in kinds.csv" % (t["target"], t["kind"]))
        if t["brief"] not in briefs:
            bad.append("H1 %s: brief %s not in briefs.csv" % (t["target"], t["brief"]))
    ids = {}
    for r in truths:
        if r["target"] not in targets:
            bad.append("H2 truth %s: no target %s" % (r["truth"], r["target"]))
        ids.setdefault(r["target"], set()).add(r["truth"])
    for t in targets.values():
        if t["origin"] == "real-miss" and not ids.get(t["target"]):
            bad.append("H2 %s: a real miss with no truth" % t["target"])
    rounds, models, supports = by("rounds", "round"), by("models", "model"), by("supports", "support")
    verdicts = by("verdicts", "verdict")
    for c in rows("catches"):
        for col, known in (("round", rounds), ("model", models), ("support", supports), ("target", targets), ("verdict", verdicts)):
            if c[col] not in known:
                bad.append("H3 catch %s: %s %s unknown" % (c["claim_id"], col, c[col]))
        if c["verdict"] == "hit" and c["truth"] not in ids.get(c["target"], ()):
            bad.append("H3 catch %s: hit on %s, not a truth of %s" % (c["claim_id"], c["truth"], c["target"]))
    every = {i for s in ids.values() for i in s}
    for t in targets.values():
        path = os.path.join(HERE, t["file"])
        if os.path.exists(path):
            text = open(path, encoding="utf-8").read()
            for i in every:
                if i in text:
                    bad.append("H4 %s: names truth %s" % (t["target"], i))
    fixed = by("fixed", "truth")
    for t in targets.values():
        if not t.get("provenance", "").strip():
            bad.append("H5 %s: no provenance (what it is, where it runs)" % t["target"])
    for r in truths:
        if targets.get(r["target"], {}).get("origin") == "real-miss":
            f = fixed.get(r["truth"])
            if not f or not f["fixed_in"] or not f["test"]:
                bad.append("H5 truth %s: a real miss with no fix and regression test in fixed.csv" % r["truth"])
            elif f["live"] != "no":
                bad.append("H5 truth %s: still live on master; fix it before it is a target" % r["truth"])
    return bad


def strip_comments(src):
    """The excerpt without comments or docstrings (support 'nocomments'); falls back to dropping # lines."""
    try:
        out, prev = [], None
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                continue
            if tok.type == tokenize.STRING and prev in (tokenize.INDENT, tokenize.NEWLINE, tokenize.DEDENT, None) \
                    and tok.string.startswith(('"""', "'''")):
                continue
            out.append(tok)
            prev = tok.type if tok.type not in (tokenize.NL, tokenize.COMMENT) else prev
        text = tokenize.untokenize(out)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        text = "\n".join(l for l in src.split("\n") if not l.strip().startswith("#"))
    return "\n".join(l.rstrip() for l in text.split("\n") if l.strip()) + "\n"


ASK = ("Review this code for bugs. List each bug you find as one line: what goes wrong, and the input or situation that "
       "shows it. Say 'none found' if you find none. Do not suggest style changes.")


def card(target, support, chunk=15):
    """The prompt(s) for one cell. Returns a list: one prompt, or one per chunk for 'chunk'."""
    t = by("targets", "target")[target]
    if support not in by("supports", "support"):
        raise ValueError("unknown support %s" % support)
    src = open(os.path.join(HERE, t["file"]), encoding="utf-8").read()
    if support == "nocomments":
        src = strip_comments(src)
    head = [ASK]
    if support == "brief":
        head.insert(0, "What this code is for: " + by("briefs", "brief")[t["brief"]]["text"])
    if support == "kinds":
        head.append("Walk these kinds of bug one by one: " + "; ".join(
            "%s (%s)" % (k["kind"], k["what"]) for k in rows("kinds")))
    if support == "card":
        head.insert(0, "Read as Rivet, the tester: ask 'what input breaks this?' and try the edges first.")
    if support == "twopass":
        head.append("First list suspects. Then, for each, give one concrete input that shows it; keep only the ones you can show.")
    lang = t.get("lang") or ""
    if support == "chunk":
        lines = src.split("\n")
        parts = ["\n".join(lines[i:i + chunk]) for i in range(0, len(lines), chunk)]
        return ["\n\n".join(head + ["Part %d of %d:" % (n + 1, len(parts)), "```%s\n%s\n```" % (lang, p)])
                for n, p in enumerate(parts)]
    return ["\n\n".join(head + ["```%s\n%s```" % (lang, src)])]



def score(round_=None):
    """Per model x support: recall over the truths it saw, unique hits, hits on big-reviewer misses, phantom rate."""
    targets, verdicts = by("targets", "target"), by("verdicts", "verdict")
    truths = {}
    for r in rows("truths"):
        truths.setdefault(r["target"], []).append(r["truth"])
    cs = [c for c in rows("catches") if not round_ or c["round"] == round_]
    who_hit = {}
    for c in cs:
        if c["verdict"] == "hit":
            who_hit.setdefault((c["round"], c["truth"]), set()).add(c["model"])
    out = {}
    for c in cs:
        k = (c["model"], c["support"])
        s = out.setdefault(k, {"seen": set(), "hits": set(), "claims": 0, "phantoms": 0, "unique": set(), "big": set(),
                              "new_real": 0, "kinds": {}})
        s["seen"].add((c["round"], c["target"]))
        s["claims"] += 1
        counts = verdicts[c["verdict"]]["counts_as"]
        if counts == "phantom":
            s["phantoms"] += 1
        if c["verdict"] == "new-real":
            s["new_real"] += 1
        if c["verdict"] == "hit":
            s["hits"].add(c["truth"])
            kind = targets[c["target"]]["kind"]
            s["kinds"][kind] = s["kinds"].get(kind, 0) + 1
            if who_hit[(c["round"], c["truth"])] == {c["model"]}:
                s["unique"].add(c["truth"])
            if targets[c["target"]]["origin"] == "real-miss":
                s["big"].add(c["truth"])
    table = []
    for (m, sup), s in sorted(out.items()):
        total = sum(len(truths.get(t, [])) for _r, t in s["seen"])
        table.append({"model": m, "support": sup, "recall": round(len(s["hits"]) / total, 3) if total else 0.0,
                      "unique": len(s["unique"]), "missed_by_big": len(s["big"]), "new_real": s["new_real"],
                      "phantom_rate": round(s["phantoms"] / s["claims"], 3) if s["claims"] else 0.0,
                      "per_kind": " ".join("%s:%d" % kv for kv in sorted(s["kinds"].items()))})
    return table


def next_cells(round_=None, n=12):
    """Cells (model, support, kind) with the fewest judged claims, cheapest model first: explore before exploiting."""
    seen = {}
    targets = by("targets", "target")
    for c in rows("catches"):
        k = (c["model"], c["support"], targets[c["target"]]["kind"])
        seen[k] = seen.get(k, 0) + 1
    kinds = sorted({t["kind"] for t in targets.values()})
    cells = [(seen.get((m["model"], s["support"], k), 0), float(m["size_b"]), m["model"], s["support"], k)
             for m in rows("models") for s in rows("supports") for k in kinds]
    return [c[2:] for c in sorted(cells)[:n]]


def main(argv):
    if not argv or argv[0] == "check":
        bad = check()
        for b in bad:
            print(b)
        print("%d problem(s)" % len(bad) if bad else "ok: rows agree")
        return 1 if bad else 0
    if argv[0] == "card":
        chunk = int(argv[argv.index("--chunk") + 1]) if "--chunk" in argv else 15
        for p in card(argv[1], argv[2], chunk):
            print(p)
            print("\n-----\n")
        return 0
    if argv[0] == "score":
        w = csv.DictWriter(sys.stdout, ["model", "support", "recall", "unique", "missed_by_big", "new_real", "phantom_rate", "per_kind"])
        w.writeheader()
        w.writerows(score(argv[1] if len(argv) > 1 else None))
        return 0
    if argv[0] == "next":
        for cell in next_cells(argv[1] if len(argv) > 1 else None):
            print(",".join(cell))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
