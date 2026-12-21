# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pure-row English -> Derpish translator (CPU, no model, frozen 611 f0b15816 words).

Reads phrase rules strictly from phrases.csv (data first, code last): zero hardcoded Derpish words in code.
Supports two tiers:
  - strict: conservative operator rules induced solely from train items (zero wildcard/open-verb guessing)
  - fork_open_verb: experimental fork adding train-derived imperative `your way` verb rules and generalized
    noun slots (kept as data to measure precision/coverage trade-off honestly).

Every emitted plan is verified by Pip (unsure.understand) before coverage is claimed; any ask containing an
unmatched or Pip-refused sentence is left uncovered and routed to fallback_held.jsonl for the hybrid model arm.
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRAIN_DIR = os.path.dirname(HERE)
sys.path.insert(0, TRAIN_DIR)

PHRASES_CSV = os.path.join(HERE, "phrases.csv")
SLOTS = {
    "{arg}": r"(?P<arg>.+?)",
    "{noun}": r"(?P<noun>[A-Za-z0-9][A-Za-z0-9 _-]*)",
    "{rest}": r"(?P<rest>.+?)",
}


def compile_pattern(pat):
    parts = re.split(r"(\{(?:arg|noun|rest)\})", pat)
    rx = "".join(SLOTS[p] if p in SLOTS else re.escape(p) for p in parts)
    return re.compile("^" + rx + "$")


def load_rules(csv_path=PHRASES_CSV, tier="strict"):
    allowed = {"strict"} if tier == "strict" else {"strict", "fork_open_verb"}
    leads, pairs, steps = [], [], []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["tier"] not in allowed:
                continue
            if r["scope"] == "lead":
                leads.append((r["id"], compile_pattern(r["pattern"]), r["emit"]))
            elif r["scope"] == "pair":
                p1, p2 = [x.strip() for x in r["pattern"].split("||", 1)]
                pairs.append((r["id"], compile_pattern(p1), compile_pattern(p2), r["emit"]))
            elif r["scope"] == "step":
                steps.append((r["id"], compile_pattern(r["pattern"]), r["emit"]))
    return {"lead": leads, "pair": pairs, "step": steps}


def split_sentences(ask):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", (ask or "").strip()) if s.strip()]


def _lower_first(sent):
    bare = sent.rstrip(".")
    return (bare[0].lower() + bare[1:]) if bare else bare


def _emit_steps(emit_spec, prev, groups, sent, out_steps):
    for chunk in emit_spec.split(";"):
        word, args_tpl = chunk.split(":", 1)
        args = []
        for a in args_tpl.split("|"):
            val = a.replace("{prev}", prev)
            val = val.replace("{lower_sentence}", _lower_first(sent))
            for k, v in groups.items():
                if v is not None:
                    val = val.replace("{" + k + "}", v.strip())
            args.append(val)
        step_name = f"step {len(out_steps) + 1}"
        out_steps.append({"name": step_name, "word": word, "args": args})
        prev = step_name
    return prev


def translate_ask(ask, rules, verify_pip=True):
    """Return dict with covered, steps, lines, rule_ids, matched_sentences, total_sentences, unmatched."""
    sents = split_sentences(ask)
    if len(sents) < 2:
        return {"covered": False, "steps": None, "lines": None, "rule_ids": [],
                "matched_sentences": 0, "total_sentences": len(sents), "unmatched": sents}

    prev, rule_ids = None, []
    for rid, rx, emit in rules["lead"]:
        m = rx.match(sents[0])
        if m:
            prev = m.group("arg").strip()
            rule_ids.append(rid)
            break
    if prev is None:
        return {"covered": False, "steps": None, "lines": None, "rule_ids": [],
                "matched_sentences": 0, "total_sentences": len(sents), "unmatched": sents}

    steps, unmatched, matched = [], [], 1
    i = 1
    while i < len(sents):
        hit = False
        if i + 1 < len(sents):
            for rid, rx1, rx2, emit in rules["pair"]:
                m1 = rx1.match(sents[i])
                m2 = rx2.match(sents[i + 1]) if m1 else None
                if m1 and m2:
                    grp = dict(m1.groupdict())
                    grp.update({k: v for k, v in m2.groupdict().items() if v is not None})
                    prev = _emit_steps(emit, prev, grp, sents[i], steps)
                    rule_ids.append(rid)
                    matched += 2
                    i += 2
                    hit = True
                    break
        if hit:
            continue
        for rid, rx, emit in rules["step"]:
            m = rx.match(sents[i])
            if m:
                prev = _emit_steps(emit, prev, m.groupdict(), sents[i], steps)
                rule_ids.append(rid)
                matched += 1
                i += 1
                hit = True
                break
        if not hit:
            unmatched.append(sents[i])
            i += 1

    if unmatched or not steps:
        return {"covered": False, "steps": None, "lines": None, "rule_ids": rule_ids,
                "matched_sentences": matched, "total_sentences": len(sents), "unmatched": unmatched}

    steps[-1]["name"] = "answer"
    import pairing as P
    lines = P.lines_of(steps)
    if verify_pip:
        import translator as TR
        if TR.steps_of("\n".join(lines)) is None:
            return {"covered": False, "steps": None, "lines": None, "rule_ids": rule_ids,
                    "matched_sentences": matched, "total_sentences": len(sents),
                    "unmatched": ["<pip-refused>"]}
    return {"covered": True, "steps": steps, "lines": lines, "rule_ids": rule_ids,
            "matched_sentences": matched, "total_sentences": len(sents), "unmatched": []}


def to_pathway(ask, plain_lines):
    """Also raise pure-row plain steps to a full High Derpish pathway (Unclear, High, Derpish)."""
    import derpish as dl
    import translator as TR
    T = dl.Language()
    raw = TR._steps(plain_lines)
    if not raw:
        return None
    plain = dl.open_steps(T, raw)
    high = dl.raise_steps(T, plain)
    hl, pl = TR._lines(high), TR._lines(plain)
    unclear = TR.unclear_of(T, ask, plain)
    return "Unclear:\n%s\nHigh:\n%s\nDerpish:\n%s" % ("\n".join(unclear) or "nothing", "\n".join(hl), "\n".join(pl))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tier", choices=("strict", "fork_open_verb"), default="strict")
    ap.add_argument("--ask", required=True)
    a = ap.parse_args(argv)
    res = translate_ask(a.ask, load_rules(tier=a.tier))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
