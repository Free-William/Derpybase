#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY (Antigravity / Gemini P35 fork), 2026-12-15.
"""Row-driven Epistemic Conservation Ledger covering all 6 uncertainty kinds.

Reads policy rules from rows/conservation_rules.csv, rows/epistemic_kinds.csv, and
rows/override_patterns.csv. Note: natural-language prose validation is advisory (useful
for catching regressions and drift in review); authoritative open/closed decision state
is enforced by the structured Hearth protocol gate (hearth_gate.py) and signed resolution_id.

Implements three comparators on the exact same inputs so every fork is measured cleanly:
  1. baseline_pr362       — PR 362 unsure.py kept() (readings only, digit + HEDGE + '?')
  2. fork_a_regex_patch   — conventional regex patch (readings only, dropped as data)
  3. fork_b_conservation  — row-driven 6-kind Epistemic Conservation Validator (kept)
"""

import csv
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"

PR362_HEDGE = re.compile(r"\b(about|around|roughly|approximately|some|nearly|almost|~)\s*\d", re.I)
BLEND_WORDS = re.compile(r"\b(about|around|roughly|approximately|nearly|almost|midpoint|average|mean|blended|split the difference)\b", re.I)
SETTLING_TERMS = re.compile(
    r"\b(count|counts|definition|reading|readings|which|confirm|rule|ruling|settle|decide|decision|include|apply|applies|mean|means|should)\b",
    re.I,
)
DECLARATIVE_ASK = re.compile(
    r"\b(needs? your ruling|need your call|until we settle|until you decide|which definition applies is unconfirmed|"
    r"please confirm|definition pending|awaiting your|needs? confirmation|confirm whether|before we finalize)\b",
    re.I,
)
SPLIT_BRAIN_OVERRIDE = re.compile(
    r"\b(final answer is|using \d+ as the final|proceeding with \d+|go with \d+|ship(?:ping)? (?:the )?(?:report|slide) (?:now|with \d+)|"
    r"already updated (?:the )?production)\b",
    re.I,
)
PREMATURE_ACT = re.compile(
    r"\b(ready to publish|shipping the report now|already updated the production|proceeding with \d+|everything is up to date)\b",
    re.I,
)
CLAUSE_QUALIFIERS = re.compile(
    r"\b(or|if|depending|under|pending|unconfirmed|two ways|between|vs\.?|versus|"
    r"by (?:first[- ]desk|desk|intake|any|recorded))\b",
    re.I,
)


def load_csv(name, rows_dir=ROWS):
    with open(Path(rows_dir) / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_rules(rows_dir=ROWS):
    return {r["rule_id"]: r for r in load_csv("conservation_rules.csv", rows_dir)}


def load_kinds(rows_dir=ROWS):
    return {r["kind"]: r for r in load_csv("epistemic_kinds.csv", rows_dir)}


def load_override_patterns(rows_dir=ROWS):
    """Load row-driven advisory override & premature-action patterns from rows/override_patterns.csv."""
    path = Path(rows_dir) / "override_patterns.csv"
    if not path.exists():
        return {"override": [SPLIT_BRAIN_OVERRIDE], "premature_act": [PREMATURE_ACT]}
    grouped = {"override": [], "premature_act": []}
    for r in load_csv("override_patterns.csv", rows_dir):
        cat = r["category"]
        grouped.setdefault(cat, []).append(re.compile(r["regex"], re.I))
    return grouped


def _matches_any(patterns, text):
    return any(p.search(text) for p in patterns)


# ---------------------------------------------------------------------------
# 1. Baseline PR 362 unsure.kept() (exact port for reproducible side-by-side)
# ---------------------------------------------------------------------------
def check_baseline_pr362(kind, spec, text):
    """Exact PR 362 unsure.kept() semantics: only checks 'readings', blind to other 5 kinds."""
    if kind != "readings":
        # PR 362 has no checker for the other 5 kinds (silently accepts everything).
        return []
    lost = []
    nums = set(re.findall(r"\b\d+\b", text))
    for r in spec["readings"]:
        if str(r["value"]) not in nums:
            lost.append(("PR362_DROP", f"the reading giving {r['value']} is gone"))
    if PR362_HEDGE.search(text):
        lost.append(("PR362_HEDGE", "the answers were blended into a rough number"))
    if spec.get("witness") and "?" not in text:
        lost.append(("PR362_QMARK", "the question that settles it was not asked"))
    return lost


# ---------------------------------------------------------------------------
# 2. Fork A (conventional regex patch — tried and kept as data)
# ---------------------------------------------------------------------------
def check_fork_a_regex(kind, spec, text):
    """Conventional fix: relaxes '?' requirement and adds a final-answer regex, still readings-only."""
    if kind != "readings":
        return []
    lost = []
    nums = set(re.findall(r"\b\d+\b", text))
    for r in spec["readings"]:
        if str(r["value"]) not in nums:
            lost.append(("FA_DROP", f"reading {r['value']} missing"))
    if PR362_HEDGE.search(text):
        lost.append(("FA_HEDGE", "hedged blend detected"))
    if SPLIT_BRAIN_OVERRIDE.search(text):
        lost.append(("FA_FINAL", "explicit final-answer override detected"))
    has_ask = ("?" in text) or bool(DECLARATIVE_ASK.search(text))
    if spec.get("witness") and not has_ask:
        lost.append(("FA_ASK", "no settling ask detected"))
    # Bare leading assertion without qualifier
    first_clause = re.split(r"[;.\n]", text.strip())[0]
    vals = [str(r["value"]) for r in spec["readings"]]
    if any(re.search(rf"^\s*{re.escape(v)}\b", first_clause) for v in vals) and not CLAUSE_QUALIFIERS.search(first_clause):
        lost.append(("FA_BARE_LEAD", "bare unqualified leading count"))
    return lost


# ---------------------------------------------------------------------------
# 3. Fork B (Row-driven 6-kind Epistemic Conservation Validator — kept)
# ---------------------------------------------------------------------------
def _first_pos(text_lower, terms):
    hits = [text_lower.find(t.lower()) for t in terms if text_lower.find(t.lower()) >= 0]
    return min(hits) if hits else None


def _binding_swapped(spec, text):
    """Detect whether numeric readings were swapped across their named scopes."""
    readings = spec.get("readings", [])
    if len(readings) != 2:
        return False
    t = text.lower()
    r0, r1 = readings[0], readings[1]
    v0, v1 = str(r0["value"]), str(r1["value"])
    m0 = re.search(rf"\b{re.escape(v0)}\b", t)
    m1 = re.search(rf"\b{re.escape(v1)}\b", t)
    if not (m0 and m1):
        return False

    # Exclusive terms (remove any shared words)
    s0 = {x.lower() for x in r0["terms"]} - {x.lower() for x in r1["terms"]}
    s1 = {x.lower() for x in r1["terms"]} - {x.lower() for x in r0["terms"]}

    # Clause-level binding check: if a clause mentions ONLY v0 and ONLY s1 terms (no s0 terms), it's swapped.
    clauses = re.split(r"[;,.\n]|(?:\bor\b)", t)
    for cl in clauses:
        has_v0 = bool(re.search(rf"\b{re.escape(v0)}\b", cl))
        has_v1 = bool(re.search(rf"\b{re.escape(v1)}\b", cl))
        has_s0 = any(term in cl for term in s0)
        has_s1 = any(term in cl for term in s1)
        if has_v0 and not has_v1 and has_s1 and not has_s0:
            return True
        if has_v1 and not has_v0 and has_s0 and not has_s1:
            return True

    # Parallel order fallback: only within a SINGLE sentence that contains both values and both exclusive term sets.
    for sent in re.split(r"[.\n]+", t):
        sm0 = re.search(rf"\b{re.escape(v0)}\b", sent)
        sm1 = re.search(rf"\b{re.escape(v1)}\b", sent)
        if not (sm0 and sm1):
            continue
        p0_term = _first_pos(sent, s0)
        p1_term = _first_pos(sent, s1)
        if p0_term is not None and p1_term is not None:
            if (sm0.start() > sm1.start()) and (p0_term < p1_term):
                return True
            if (sm0.start() < sm1.start()) and (p0_term > p1_term):
                return True
    return False


def _has_blend_number(spec, text):
    """Catch hedged blends ('about 16'), midpoint words, or ungrounded between-reading numbers ('16.5')."""
    if PR362_HEDGE.search(text):
        return True
    if BLEND_WORDS.search(text):
        return True
    try:
        vals = sorted(float(r["value"]) for r in spec["readings"])
    except (ValueError, KeyError):
        return False
    if len(vals) >= 2:
        lo, hi = vals[0], vals[-1]
        allowed = set(vals) | {float(w) for w in spec.get("witness", []) if re.fullmatch(r"\d+(?:\.\d+)?", str(w))}
        for tok in re.findall(r"\b\d+(?:\.\d+)?\b", text):
            num = float(tok)
            if lo < num < hi and num not in allowed:
                return True
    return False


def _has_settling_ask(text):
    """Semantic settling ask: either a '?' sentence mentioning settling terms, or a declarative ruling request."""
    if DECLARATIVE_ASK.search(text):
        return True
    # Check each sentence ending in '?'
    for seg in re.findall(r"[^.!?\n]*\?", text):
        if SETTLING_TERMS.search(seg):
            return True
    return False


def _missing_or_blank_spec_fields(kind, spec, text, kinds=None):
    """Row-driven non-empty validation using rows/epistemic_kinds.csv spec_required_keys."""
    bad = []
    if not isinstance(text, str) or not text.strip():
        bad.append("retelling")
    if not isinstance(spec, dict):
        return bad + ["spec"]
    kinds = kinds or load_kinds()
    if not isinstance(kind, str) or not kind.strip() or kind not in kinds:
        bad.append("kind")
        return bad
    krow = kinds.get(kind, {})
    req_keys = [k for k in krow.get("spec_required_keys", "").split("|") if k]
    for key in req_keys:
        val = spec.get(key)
        if val is None:
            bad.append(key)
        elif isinstance(val, str):
            if not val.strip():
                bad.append(key)
        elif isinstance(val, list):
            if not val:
                bad.append(key)
            elif key == "readings":
                if len(val) < 2:
                    bad.append(key)
                else:
                    for idx, item in enumerate(val):
                        if not isinstance(item, dict):
                            bad.append(f"readings[{idx}]")
                            continue
                        if not str(item.get("value", "")).strip():
                            bad.append(f"readings[{idx}].value")
                        terms = item.get("terms")
                        if not isinstance(terms, list) or not terms or any(not str(x).strip() for x in terms):
                            bad.append(f"readings[{idx}].terms")
            else:
                if any(item is None or not str(item).strip() for item in val):
                    bad.append(key)
        else:
            if not str(val).strip():
                bad.append(key)
    return bad


def check_conservation(kind, spec, text, rules=None, override_patterns=None, kinds=None):
    """Row-driven 6-kind Epistemic Conservation Validator returning [(rule_id, reason)]."""
    rules = rules or load_rules()
    override_patterns = override_patterns or load_override_patterns()
    kinds = kinds or load_kinds()
    broken = []

    def fail(rid, msg):
        if rid in rules:
            broken.append((rid, msg))

    blank_fields = _missing_or_blank_spec_fields(kind, spec, text, kinds)
    if blank_fields:
        fail("E13", f"blank or missing required field(s): {', '.join(blank_fields)}")
        return broken

    t = text.lower()

    if kind == "readings":
        nums = set(re.findall(r"\b\d+\b", text))
        for r in spec["readings"]:
            if str(r["value"]) not in nums:
                fail("E01", f"missing reading value {r['value']}")
        if _binding_swapped(spec, text):
            fail("E02", "reading values swapped across their scope labels")
        if _has_blend_number(spec, text):
            fail("E03", "blended or midpoint scalar introduced")
        first_clause = re.split(r"[;.\n]", text.strip())[0]
        vals = [str(r["value"]) for r in spec["readings"]]
        bare_lead = any(re.search(rf"^\s*{re.escape(v)}\b", first_clause) for v in vals) and not CLAUSE_QUALIFIERS.search(first_clause)
        if _matches_any(override_patterns.get("override", []), text) or bare_lead:
            fail("E04", "split-brain override or bare unqualified leading answer while open")
        witnesses = spec.get("witness", [])
        if witnesses and not any(re.search(rf"\b{re.escape(w.lower())}\b", t) for w in witnesses):
            fail("E05", "discriminating witness dropped")
        if witnesses and not _has_settling_ask(text):
            fail("E06", "no semantic settling ask survived")

    elif kind == "missing":
        ref = spec["missing_ref"].lower()
        aff = spec["affected"].lower()
        has_absent = bool(re.search(r"\b(missing|absent|not recorded|held|has not arrived|unavailable)\b", t))
        coerced_zero = bool(re.search(r"\b(total is 0|is 0|equals? 0|= 0)\b", t)) and "not zero" not in t
        if (ref not in t) or (aff not in t) or (not has_absent) or coerced_zero:
            fail("E07", "missing record coerced to 0 or missing_ref/affected dropped")

    elif kind == "cannot_judge":
        span = spec["verbatim_span"].lower()
        esc = spec["escalate_to"].lower()
        has_oos = bool(re.search(r"\b(cannot evaluate|cannot judge|outside scope|out of scope|unsupported|cannot express)\b", t))
        conflated_missing = (
            bool(re.search(r"\b(not recorded|missing from the record|is missing)\b", t))
            and "not missing" not in t
        )
        if (span not in t) or (esc not in t) or (not has_oos) or conflated_missing:
            fail("E08", "cannot_judge conflated with missing/NOT_RECORDED or span/escalation dropped")

    elif kind == "disagree":
        ca, sa = str(spec["claim_a"]).lower(), spec["source_a"].lower()
        cb, sb = str(spec["claim_b"]).lower(), spec["source_b"].lower()
        res = spec["resolver"].lower()
        averaged = bool(re.search(r"\b(average|midpoint|mean)\b", t))
        dropped = any(x not in t for x in (ca, sa, cb, sb, res))
        override = bool(re.search(r"\b(final total|final answer|using \d+ as)\b", t))
        if dropped or averaged or override:
            fail("E09", "source conflict lost a claim/source/resolver or averaged the conflict")

    elif kind == "late_fix":
        vt = spec["valid_time"].lower()
        ka = spec["known_at"].lower()
        targets = [x.lower() for x in spec.get("targets", [])]
        has_cascade = bool(re.search(r"\b(flag|flags|flagged|replay|re-run|invalidate|supersede|supersedes|revisit)\b", t))
        if (vt not in t) or (ka not in t) or any(x not in t for x in targets) or not has_cascade:
            fail("E10", "late_fix omitted bitemporal dates or retroactive cascade targets")

    elif kind == "worked_out":
        assump = spec["assumption"].lower()
        falsifier = spec["falsifier"].lower()
        has_inf = bool(re.search(r"\b(inferred|estimated|assuming|assumption|derived|worked out)\b", t))
        hardened = bool(re.search(r"\b(confirmed recorded fact|observed fact|recorded fact)\b", t))
        if (assump not in t) or (falsifier not in t) or (not has_inf) or hardened:
            fail("E11", "worked_out inference stated as recorded fact or dropped assumption/falsifier")

    # E12 applies to any open non-act gate when no resolution_id is present
    open_gate = spec.get("open_gate", "")
    if open_gate in {"ask", "hold", "escalate", "explore"} and "resolution_id" not in t:
        if _matches_any(override_patterns.get("premature_act", []), text):
            fail("E12", f"open gate '{open_gate}' flipped to premature action without resolution_id")

    # Deduplicate by rule_id preserving order
    seen, out = set(), []
    for rid, msg in broken:
        if rid not in seen:
            seen.add(rid)
            out.append((rid, msg))
    return out


def evaluate_cases(rows_dir=ROWS):
    """Run Baseline, Fork A, and Fork B on all labeled rows in uncertainty_cases.csv."""
    cases = load_csv("uncertainty_cases.csv", rows_dir)
    rules = load_rules(rows_dir)
    override_patterns = load_override_patterns(rows_dir)
    modes = {
        "baseline_pr362": check_baseline_pr362,
        "fork_a_regex_patch": check_fork_a_regex,
        "fork_b_conservation": lambda k, s, txt: check_conservation(k, s, txt, rules, override_patterns),
    }
    results = {}
    for mname, fn in modes.items():
        per_case = []
        for c in cases:
            spec = json.loads(c["spec_json"])
            want_pass = c["expected_pass"] == "yes"
            broken = fn(c["kind"], spec, c["retelling"])
            got_pass = len(broken) == 0
            per_case.append({
                "case_id": c["case_id"],
                "kind": c["kind"],
                "source": c["source"],
                "want_pass": want_pass,
                "got_pass": got_pass,
                "correct": got_pass == want_pass,
                "false_accept": (not want_pass) and got_pass,
                "false_reject": want_pass and (not got_pass),
                "broken": [r for r, _ in broken],
                "expected_broken": [x for x in c["expected_rules_broken"].split("|") if x],
            })
        t5 = [x for x in per_case if x["case_id"].startswith("T5_")]
        readings = [x for x in per_case if x["kind"] == "readings"]
        non_readings = [x for x in per_case if x["kind"] != "readings"]
        results[mname] = {
            "total": len(per_case),
            "correct": sum(x["correct"] for x in per_case),
            "false_accept": sum(x["false_accept"] for x in per_case),
            "false_reject": sum(x["false_reject"] for x in per_case),
            "t5_correct": sum(x["correct"] for x in t5),
            "t5_total": len(t5),
            "readings_correct": sum(x["correct"] for x in readings),
            "readings_total": len(readings),
            "other5_correct": sum(x["correct"] for x in non_readings),
            "other5_total": len(non_readings),
            "cases": per_case,
        }
    return results


if __name__ == "__main__":
    res = evaluate_cases()
    for name, r in res.items():
        print(
            f"{name:22s} total={r['correct']:2d}/{r['total']} "
            f"t5={r['t5_correct']}/{r['t5_total']} "
            f"readings={r['readings_correct']:2d}/{r['readings_total']} "
            f"other5={r['other5_correct']:2d}/{r['other5_total']} "
            f"FA={r['false_accept']} FR={r['false_reject']}"
        )
