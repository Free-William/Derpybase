# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Do the places a sentence breaks (punctuation, joining words) match where the work breaks into steps? Fork
tongue-clauses (Will, 2026-12-17: "the clearer places to break up work also happen where the punctuation is").

A. Every Derpish program's own sentence (its `about`, written by people from the rules) split into pieces, against
   its steps: how many pieces, how many steps, and whether each piece is served by a step, in order.
B. Real conversations (Schema-Guided Dialogue, Google Research, CC BY-SA 4.0): do people's turns break into more,
   finer pieces as a conversation goes deeper?
C. The default tie (part 2): an ask's pieces become rows, the agreed reading is held with the unsure kind
   'readings', and every step points back to the piece it serves. A piece no step serves, or a step that serves no
   piece, is said out loud.

  python findings/clauses.py [--sgd dialogues_001.json]    writes findings/clauses.csv and findings/clauses-tie.csv"""
import argparse, csv, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import derpish as dl  # noqa: E402

JOINS = r"\b(and then|then|unless|otherwise|so that|so|but|or else|if not|if|when|and|or)\b"
STOP = set("a an the of to in on at is are be it its by for with from as this that each one any every all its".split())


def pieces(text):
    """Split at punctuation first, then at joining words; keep pieces of two words or more."""
    out = []
    for part in re.split(r"[.;:!?,()]+(?=\s|$)|\s[-–]\s", text):
        part = re.sub(r"(\d+) (and|or) (\d+)", r"\1_\2_\3", part)   # "3 and 8" is one value, not a break
        for sub in (x.replace("_and_", " and ").replace("_or_", " or ") if x else x for x in re.split(JOINS, part, flags=re.I)):
            sub = sub.strip()
            if sub and not re.fullmatch(JOINS, sub, flags=re.I) and len(sub.split()) >= 2:
                out.append(sub)
    return out


def words(text):
    return {w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 2}


def step_words(T, s):
    """What a step is about, in plain words: its name, its word and its arguments (literals and settings too)."""
    return words(" ".join([s["name"], s["word"], s["args"].replace("|", " ").replace("@", " ")]))


def tie(T, ask, program, scope):
    """Rows tying each step to the piece of the ask it serves (most words shared; a tie goes to the earlier piece)."""
    ps = pieces(ask) or [ask]
    steps = T.steps.get((program, T.program_scope(program, scope) if hasattr(T, "program_scope") else scope)) or \
        next((v for (n, s), v in T.steps.items() if n == program and s in T.chain(scope)), [])
    rows = []
    served = set()
    for s in steps:
        sw = step_words(T, s)
        best = max(range(len(ps)), key=lambda i: (len(sw & words(ps[i])), -i))
        hit = len(sw & words(ps[best]))
        rows.append({"step": s["name"], "serves": ("piece %d" % (best + 1)) if hit else "", "shared": hit})
        if hit:
            served.add(best)
    return ps, rows, [i for i in range(len(ps)) if i not in served]


def in_order(rows):
    seq = [int(r["serves"].split()[1]) for r in rows if r["serves"]]
    return all(a <= b for a, b in zip(seq, seq[1:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sgd")
    a = ap.parse_args()
    T = dl.Language()
    out = []
    for (n, s), p in sorted(T.programs.items()):
        st = T.steps.get((n, s), [])
        if len(st) < 2 or not p.get("about"):
            continue
        ps, rows, unserved = tie(T, p["about"], n, s)
        out.append({"program": n, "scope": s, "pieces": len(ps), "steps": len(st),
                    "steps tied": sum(1 for r in rows if r["serves"]), "pieces served": len(ps) - len(unserved),
                    "in order": "yes" if in_order(rows) else "no", "about": p["about"]})
    with open(os.path.join(HERE, "clauses.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    n = len(out)
    tied = sum(r["steps tied"] for r in out) / max(1, sum(r["steps"] for r in out))
    served = sum(r["pieces served"] for r in out) / max(1, sum(r["pieces"] for r in out))
    order = sum(r["in order"] == "yes" for r in out)
    ratio = statistics.median(r["steps"] / r["pieces"] for r in out)
    print("A. %d programs: %.0f%% of steps tie to a piece of their own sentence; %.0f%% of pieces are served; "
          "%d of %d in the sentence's order; median %.1f steps per piece" % (n, 100 * tied, 100 * served, order, n, ratio))
    # C. the default tie, on the Pip cases: the agreed reading of each ask, its pieces, and each step's piece
    sys.path.insert(0, HERE)
    import qwen_pip as qp
    TP = dl.Language(packs=["food-safety"])
    tie_rows = []
    for ask, prog, scope, _inp, _tab in qp.CASES:
        run_scope = scope if TP.program(prog, scope) else scope + "/any leg"
        ps, rows, unserved = tie(TP, ask, prog, run_scope)
        tie_rows.append({"ask": ask, "row": "reading", "kind": "readings", "text": "agreed: what *%s* says, at %s" % (prog, run_scope), "serves": ""})
        tie_rows += [{"ask": ask, "row": "piece %d" % (i + 1), "kind": "", "text": t, "serves": "" if i not in unserved else "no step serves it"}
                     for i, t in enumerate(ps)]
        tie_rows += [{"ask": ask, "row": "step", "kind": "", "text": r["step"], "serves": "the agreed reading" if r["step"] == "answer" else (r["serves"] or "serves no piece of the ask (it comes from the rules)")} for r in rows]
    with open(os.path.join(HERE, "clauses-tie.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["ask", "row", "kind", "text", "serves"], lineterminator="\n")
        w.writeheader()
        w.writerows(tie_rows)
    if a.sgd:
        d = json.load(open(a.sgd, encoding="utf-8"))
        by = {}
        for x in d:
            us = [t["utterance"] for t in x["turns"] if t["speaker"] == "USER"]
            for i, u in enumerate(us[:6]):
                by.setdefault(i + 1, []).append((len(pieces(u)), len(u.split())))
        print("B. user turn: mean pieces, mean words per piece (%d conversations)" % len(d))
        for k in sorted(by):
            pc = statistics.mean(p for p, _ in by[k])
            wp = statistics.mean(w / max(1, p) for p, w in by[k])
            print("   turn %d: %.2f pieces, %.1f words a piece (n=%d)" % (k, pc, wp, len(by[k])))
    return out


if __name__ == "__main__":
    main()
