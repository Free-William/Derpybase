# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Which long plans train the translator: kept.csv, one row per plan.

Gemini's cross-batch audit (LP-F1, 2026-12-20): the two Codex batches share 53 operation sequences and Codex is two
thirds of the set. A plan's shape is its step lines with every *name* blanked; at most 3 plans keep each shape, taken
Gemini first, then Codex on DERPY, then Codex on BEAST, so the smaller voice is not crowded out. The held-out cut is by
shape too (sha256 % 5 == 0), so no shape straddles train and test.

    python keep.py          # writes kept.csv
"""
import csv
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
BATCHES = ("gemini", "codex", "codex-beast")
CAP = 3


def shape(steps):
    return " / ".join(re.sub(r"\*[^*]*\*", "X", re.sub(r"^\s*\d+\.\s*", "", s)) for s in steps)


WORDS_CSV = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "..", "..", "derpish", "rows", "words.csv"))
_STEP_PATS = None


def _step_patterns():
    """Compile Derpish step matchers straight from derpish/rows/words.csv (data first, no hardcoded phrasing)."""
    global _STEP_PATS
    if _STEP_PATS is not None:
        return _STEP_PATS
    pats = []
    with open(WORDS_CSV, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            op, says = r["word"].strip(), r["says"].strip()
            if not op or "{1}" not in says:
                continue
            variants = [says]
            short = re.sub(r"\s*\([^)]*\)", "", says)
            if short != says:
                variants.append(short)
            for v in variants:
                parts = re.split(r"(\{\d\})", v)
                rx = "".join(r'((?:\*[^*]+\*|"[^"]+"|[^*"\s]+))' if re.fullmatch(r"\{\d\}", p) else re.escape(p)
                             for p in parts)
                slots = [int(p[1]) for p in parts if re.fullmatch(r"\{\d\}", p)]
                lit_len = sum(len(p) for p in parts if not re.fullmatch(r"\{\d\}", p))
                pats.append((lit_len, op, re.compile("^" + rx + "$"), slots))
    pats.sort(key=lambda x: -x[0])
    _STEP_PATS = [(op, rx, slots) for _, op, rx, slots in pats]
    return _STEP_PATS


def _parse_step(line):
    """Parse one LP Derpish step line into (name, word, src, arg) using derpish/rows/words.csv."""
    m = re.match(r"^\s*\d+\.\s*\*([^*]+)\*\s+is\s+(.*)\.\s*$", line)
    if not m:
        return None
    name, body = m.group(1), m.group(2)
    for op, rx, slots in _step_patterns():
        mm = rx.match(body)
        if mm:
            by_slot = {slot: mm.group(i + 1).strip().strip('*"') for i, slot in enumerate(slots)}
            return name, op, by_slot.get(1, ""), by_slot.get(2, "")
    return name, "other", "", body


def stream_issue(steps):
    """Return a refusal reason if a plan applies a row-column op after 'each'/scalar/number (LP-F4)
    or repeats the exact same predicate on already-filtered rows; empty string if relationally sound."""
    kinds = {}   # step_name -> 'rows' | 'scalars' | 'single_row' | 'single_scalar' | 'number' | 'your_way'
    preds = {}   # step_name -> frozenset of row predicates applied
    for idx, line in enumerate(steps, 1):
        parsed = _parse_step(line)
        if not parsed:
            return "LP-F4: unparsed step %d" % idx
        name, word, src, arg = parsed
        st = kinds.get(src, "rows")
        sp = preds.get(src, frozenset())
        if word in ("keep", "count where"):
            if st != "rows":
                return "LP-F4: step %d %s on %s (record columns lost)" % (idx, word, st)
            if arg in sp:
                return "LP-F4: step %d repeats predicate '%s'" % (idx, arg)
            kinds[name] = "rows" if word == "keep" else "number"
            preds[name] = sp | {arg}
        elif word == "in order of":
            if st != "rows":
                return "LP-F4: step %d in order of on %s (record columns lost)" % (idx, st)
            kinds[name], preds[name] = "rows", sp
        elif word == "each":
            if st != "rows":
                return "LP-F4: step %d each on %s (not rows)" % (idx, st)
            kinds[name], preds[name] = "scalars", frozenset()
        elif word == "without repeats":
            if st not in ("rows", "scalars"):
                return "LP-F4: step %d without repeats on %s" % (idx, st)
            kinds[name], preds[name] = st, sp
        elif word in ("first of", "last of"):
            if st not in ("rows", "scalars"):
                return "LP-F4: step %d %s on %s" % (idx, word, st)
            kinds[name] = "single_row" if st == "rows" else "single_scalar"
            preds[name] = frozenset()
        elif word in ("count", "count different"):
            if st not in ("rows", "scalars"):
                return "LP-F4: step %d %s on %s" % (idx, word, st)
            kinds[name], preds[name] = "number", frozenset()
        elif word == "your way":
            kinds[name], preds[name] = "your_way", frozenset()
        else:
            kinds[name], preds[name] = "other", frozenset()
    return ""


def rows():
    by = {}
    for b in BATCHES:
        for line in open(os.path.join(HERE, b, "steps.jsonl"), encoding="utf-8"):
            r = json.loads(line)
            rid = r.get("id") or r["pattern"]
            by.setdefault(shape(r["steps"]), []).append((b, rid, r["pattern"], len(r["steps"]), stream_issue(r["steps"])))
    out = []
    for sh, plans in by.items():
        h = hashlib.sha256(sh.encode()).hexdigest()
        split = "test" if int(h, 16) % 5 == 0 else "train"
        kept_n = 0
        for b, rid, p, n, issue in plans:
            if issue:
                kept_flag, why = "no", issue
            elif kept_n < CAP:
                kept_flag, why = "yes", ""
                kept_n += 1
            else:
                kept_flag, why = "no", "shape already has %d plans" % CAP
            out.append({"batch": b, "id": rid, "pattern": p, "steps": n, "shape": h[:12], "split": split,
                        "kept": kept_flag, "why": why})
    return sorted(out, key=lambda r: (BATCHES.index(r["batch"]), r["pattern"], r["id"]))


if __name__ == "__main__":
    rs = rows()
    with open(os.path.join(HERE, "kept.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rs[0]))
        w.writeheader()
        w.writerows(rs)
    print(sum(r["kept"] == "yes" for r in rs), "kept of", len(rs), "|", len({r["shape"] for r in rs}), "shapes |",
          sum(r["kept"] == "yes" and r["split"] == "test" for r in rs), "held out")
