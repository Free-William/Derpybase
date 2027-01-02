"""Does the hand-off from a person or big model to plain Derpish get smoother when High Derpish speaks their way?

Will (2026-12-19): High Derpish is the side that faces people and big models. This scores a set of everyday asks,
written blind by someone who never saw rows/phrasings.csv, each with the High word its author meant (or "none"):

  landed   the middleman reads the ask as exactly the meant word (and opens it into core steps)
  asked    more than one word fits, so the middleman asks instead of guessing (not wrong, but not smooth)
  missed   nothing fits, so a person or big model has to rephrase
  wrong    one word fits, and it is not the meant one (the bad case: never vague means this stays at zero)

Three readers, same asks:
  baseline   only the High words' own Derpish sentences (words.csv 'says'): the hand-off without phrasings
  phrasings  rows/phrasings.csv (meet)
  pathway    phrasings plus rows/signals.csv: a slot hiding a filter, grouping, second measure or field is asked about
             (the settling question), and the work is laid out in stages before it opens into plain Derpish

  python3 findings/handoff.py findings/handoff/asks-<who>.csv [--out findings/handoff/score-<who>.csv]
"""

import argparse
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import derpish as dl  # noqa: E402


def _baseline(T):
    """The High words' own Derpish sentences used as the only phrasings."""
    high = dl.tiers(T)
    return [{"word": r["word"], "phrasing": r["says"]} for r in dl._csv("words.csv", T.rows) if r["word"] in high]


def read(T, text, rows):
    said = re.sub(r"\s+", " ", text.strip().lower()).rstrip("?.! ")
    found = []
    for r in rows:
        if dl._phrase_re(r["phrasing"]).match(said):
            found.append((len(re.sub(r"\{\d\}", "", r["phrasing"])), r["word"]))
    if not found:
        return set()
    top = max(f for f, _ in found)
    return {w for f, w in found if f == top}


def verdict(got, want):
    if not got:
        return "missed" if want != "none" else "landed"
    if len(got) > 1:
        return "asked"
    return "landed" if got == {want} else "wrong"


def score(path, out=None):
    T = dl.Language()
    with open(path, encoding="utf-8", newline="") as f:
        asks = list(csv.DictReader(f))
    base_rows = _baseline(T)
    rows, tally = [], {k: {} for k in ("baseline", "phrasings", "pathway")}
    for a in asks:
        rec = {"id": a["id"], "ask": a["ask"], "expect": a["expect"]}
        v_base = verdict(read(T, a["ask"], base_rows), a["expect"])
        rec["baseline"] = v_base
        tally["baseline"][v_base] = tally["baseline"].get(v_base, 0) + 1
        p = dl.pathway(T, a["ask"])
        v_ph = verdict({w for w, _, _ in p["reading"]}, a["expect"])
        rec["phrasings"] = v_ph
        tally["phrasings"][v_ph] = tally["phrasings"].get(v_ph, 0) + 1
        # pathway: the same reading, but any slot hiding a filter, grouping, second measure, field, vague cue, or
        # multi-parse split is asked about instead of passed on as if it were one plain High step
        v = v_ph
        if v in ("landed", "wrong") and p["reading"] and p["unclear"]:
            v = "asked"
        rec["pathway"], rec["unclear"] = v, " / ".join(p["unclear"])
        tally["pathway"][v] = tally["pathway"].get(v, 0) + 1
        rows.append(rec)
    if out:
        fields = list(rows[0]) if rows else ["id", "ask", "expect", "baseline", "phrasings", "pathway", "unclear"]
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    n = len(asks)
    for k in tally:
        t = tally[k]
        print("%-9s landed %d/%d, asked %d, missed %d, wrong %d" % (k, t.get("landed", 0), n, t.get("asked", 0),
                                                                   t.get("missed", 0), t.get("wrong", 0)))
    return tally


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("asks")
    ap.add_argument("--out")
    a = ap.parse_args()
    score(a.asks, a.out)
