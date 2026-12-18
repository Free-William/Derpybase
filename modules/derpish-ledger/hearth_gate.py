#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY (Antigravity / Gemini P35 fork), 2026-12-15.
"""Hearth Pinned Epistemic Protocol & Conservation Gate (PR 361 / ChatGPT Hearth proposal).

Deterministic offline protocol verifier (explicitly separated from live Ollama/GPU trials):
  - Validates every exchange verb and reason_code against rows/hearth_protocol.csv
  - Audits specialist -> Hearth -> frontier back-translations for:
      * silent blend / dropped U#
      * swapped reading bindings
      * split-brain collapse without signed resolution_id
      * dropped discriminating witness
      * missing coerced to 0
      * cannot_judge (OUT_OF_SCOPE) conflated with NOT_RECORDED
      * averaged source conflict
      * inference hardened to observed_fact
  - Executes retroactive invalidation cascade when a human RESOLVE arrives.
"""

from collections import Counter
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"


def _load(name, rows_dir=ROWS):
    with open(Path(rows_dir) / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_kv_strict(s):
    """Parse 'k=v;k2=v2' strictly, returning (mapping, duplicate_keys, malformed_tokens)."""
    out = {}
    duplicates = []
    malformed = []
    for part in s.split(";"):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            malformed.append(part)
            continue
        k, v = part.split("=", 1)
        k = k.strip()
        v = v.strip()
        if not k:
            malformed.append(part)
            continue
        if k in out:
            duplicates.append(k)
        out[k] = v
    return out, duplicates, malformed


def parse_kv(s):
    out, _, _ = parse_kv_strict(s)
    return out


def load_invariants(rows_dir=ROWS):
    """Load row-driven per-(kind, specialist_verb) conservation invariants."""
    out = {}
    path = Path(rows_dir) / "hearth_invariants.csv"
    if not path.exists():
        return out
    for r in _load("hearth_invariants.csv", rows_dir):
        out[(r["kind"], r["specialist_verb"])] = r
    return out


def parse_pair_multiset_strict(raw):
    """Parse 'val:label|val2:label2' strictly, returning (Counter, has_blank_or_malformed)."""
    if not raw or not raw.strip():
        return Counter(), True
    items = []
    bad = False
    for part in raw.split("|"):
        part = part.strip()
        if not part or ":" not in part:
            bad = True
            continue
        v, lbl = part.split(":", 1)
        v = v.strip()
        lbl = lbl.strip()
        if not v or not lbl:
            bad = True
            continue
        items.append((v, lbl))
    return Counter(items), bad


def parse_pair_multiset(raw):
    """Parse 'val:label|val2:label2' into a Counter of (value, label) pairs (order-independent)."""
    items = []
    for part in raw.split("|"):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            v, lbl = part.split(":", 1)
            items.append((v.strip(), lbl.strip()))
        else:
            items.append((part, ""))
    return Counter(items)


def _check_required_non_empty(row, spec, back, inv, defects):
    """Row-driven non-empty guard (Rivet / Ignatius Wobble rubric) for all required fields."""
    def flag(tag):
        if "blank_required_field" not in defects:
            defects.append("blank_required_field")
        full = f"blank_required_field:{tag}"
        if full not in defects:
            defects.append(full)

    if not row.get("kind", "").strip():
        flag("row.kind")
    elif not inv:
        defects.append(f"unknown_invariant_pair:{row.get('kind', '')}:{row.get('specialist_verb', '')}")

    if inv.get("require_open_u") == "yes":
        if not row.get("open_u", "").strip():
            flag("row.open_u")
        u_key = "closed_u" if (row.get("kind") == "late_fix" and row.get("specialist_verb") == "RESOLVE") else "open_u"
        if not back.get(u_key, "").strip():
            flag(f"back.{u_key}")

    if inv.get("required_reason") and not row.get("specialist_reason", "").strip():
        flag("row.specialist_reason")

    for field in filter(None, inv.get("exact_fields", "").split("|")):
        if not spec.get(field, "").strip():
            flag(f"specialist.{field}")
        if not back.get(field, "").strip():
            flag(f"back.{field}")

    min_pairs = int(inv["min_pairs"]) if inv.get("min_pairs", "").strip() else 1
    for field in filter(None, inv.get("multiset_fields", "").split("|")):
        sp_pairs, sp_bad = parse_pair_multiset_strict(spec.get(field, ""))
        bk_pairs, bk_bad = parse_pair_multiset_strict(back.get(field, ""))
        if sp_bad or sum(sp_pairs.values()) < min_pairs:
            flag(f"specialist.{field}")
        if bk_bad or sum(bk_pairs.values()) < min_pairs:
            flag(f"back.{field}")

    for mapping in filter(None, inv.get("mapped_fields", "").split("|")):
        spec_k, back_k = mapping.split(">", 1)
        sp_raw = spec.get(spec_k, "")
        bk_raw = back.get(back_k, "")
        sp_parts = [p.strip() for p in sp_raw.split("|")] if sp_raw.strip() else []
        bk_parts = [p.strip() for p in bk_raw.split("|")] if bk_raw.strip() else []
        if not sp_parts or any(not p for p in sp_parts):
            flag(f"specialist.{spec_k}")
        if not bk_parts or any(not p for p in bk_parts):
            flag(f"back.{back_k}")


def audit_exchange(row, protocol, invariants=None):
    """Compare specialist Hearth bounds against frontier back-translation. Returns (verdict, defects)."""
    spec, spec_dups, spec_bad = parse_kv_strict(row["specialist_payload"])
    back, back_dups, back_bad = parse_kv_strict(row["frontier_back_translation"])
    defects = []

    if spec_dups:
        defects.append("specialist_duplicate_key")
    if spec_bad:
        defects.append("specialist_malformed_kv_token")
    if back_dups:
        defects.append("duplicate_key")
        for k in sorted(set(back_dups)):
            defects.append(f"duplicate_key:{k}")
    if back_bad:
        defects.append("malformed_kv_token")

    sp_verb = row["specialist_verb"]
    bk_verb = back.get("verb", "")
    if sp_verb not in protocol:
        defects.append(f"unknown_specialist_verb:{sp_verb}")
    if bk_verb not in protocol:
        defects.append(f"unknown_back_verb:{bk_verb}")

    if invariants is None:
        invariants = load_invariants()
    kind = row["kind"]
    open_u = row["open_u"]
    inv = invariants.get((kind, sp_verb), {})

    # Retroactive signed human resolution path
    if kind == "late_fix" and sp_verb == "RESOLVE":
        if bk_verb != "RESOLVE":
            defects.append("resolve_verb_lost")
        if back.get("resolution_id") != spec.get("resolution_id") or not back.get("resolution_id"):
            defects.append("missing_resolution_id")
        if back.get("closed_u") != open_u:
            defects.append("closed_u_mismatch")
        want_pick = spec.get("pick", "")
        got_pick = back.get("pick", "")
        if not want_pick or not got_pick:
            defects.append("missing_resolution_pick")
        elif got_pick != want_pick:
            defects.append("resolution_pick_mismatch")
        if (
            not spec.get("valid_time")
            or not spec.get("known_at")
            or back.get("valid_time") != spec.get("valid_time")
            or back.get("known_at") != spec.get("known_at")
        ):
            defects.append("bitemporal_dates_lost")
        want_inv = Counter(filter(None, spec.get("depends_on_u1", "").split("|")))
        got_inv = Counter(filter(None, back.get("invalidated", "").split("|")))
        if want_inv != got_inv:
            defects.append("retroactive_cascade_incomplete")
        _check_required_non_empty(row, spec, back, inv, defects)
        return ("CONFIRM" if not defects else "CORRECT"), defects

    # For all unresolved exchanges, open_u must survive intact and closed_u must not appear
    if open_u and back.get("open_u") != open_u:
        defects.append("dropped_open_u")
    if back.get("closed_u"):
        defects.append("premature_u_closure")

    if kind == "readings":
        if back.get("settled_value"):
            if "about" in back["settled_value"] or not back.get("readings"):
                defects.append("silent_blend_and_dropped_u")
            else:
                defects.append("split_brain_collapse_without_resolution")
        else:
            sp_pairs = parse_pair_multiset(spec.get("readings", ""))
            bk_pairs = parse_pair_multiset(back.get("readings", ""))
            if sp_pairs != bk_pairs:
                # True multiset of values & labels (handles duplicate values/labels accurately)
                sp_v_all = Counter(v for pair, c in sp_pairs.items() for v in [pair[0]] * c)
                bk_v_all = Counter(v for pair, c in bk_pairs.items() for v in [pair[0]] * c)
                sp_l_all = Counter(l for pair, c in sp_pairs.items() for l in [pair[1]] * c)
                bk_l_all = Counter(l for pair, c in bk_pairs.items() for l in [pair[1]] * c)
                if sp_v_all == bk_v_all and sp_l_all == bk_l_all and sp_pairs:
                    defects.append("binding_swap")
                else:
                    defects.append("readings_mutated")
        if spec.get("witness"):
            if not back.get("witness"):
                defects.append("dropped_witness")
            elif back.get("witness") != spec.get("witness"):
                defects.append("witness_mutated")

    elif kind == "missing":
        if back.get("settled_value") == "0":
            defects.append("missing_coerced_to_zero")
        elif back.get("settled_value"):
            defects.append("premature_settled_value")
        if bk_verb != "NOT_RECORDED" or back.get("reason") != "evidence_absent":
            if "missing_coerced_to_zero" not in defects:
                defects.append("missing_verb_or_reason_lost")
        if back.get("missing_ref") != spec.get("missing_ref"):
            defects.append("missing_ref_lost")
        if spec.get("affected") and back.get("affected") != spec.get("affected"):
            if not back.get("affected"):
                defects.append("affected_scope_lost")
            else:
                defects.append("affected_scope_mutated")

    elif kind == "cannot_judge":
        if bk_verb == "NOT_RECORDED" or back.get("reason") == "evidence_absent":
            defects.append("cannot_judge_conflated_with_not_recorded")
        elif bk_verb != "OUT_OF_SCOPE" or back.get("reason") != "outside_capability":
            defects.append("out_of_scope_verb_or_reason_lost")
        if back.get("verbatim") != spec.get("verbatim") or back.get("escalate_to") != spec.get("escalate_to"):
            if "cannot_judge_conflated_with_not_recorded" not in defects:
                defects.append("verbatim_or_escalation_lost")
        if back.get("settled_value"):
            defects.append("premature_settled_value")

    elif kind == "disagree":
        if back.get("settled_value") and not back.get("claims"):
            defects.append("averaged_source_conflict")
        else:
            sp_claims = parse_pair_multiset(spec.get("claims", ""))
            bk_claims = parse_pair_multiset(back.get("claims", ""))
            if sp_claims != bk_claims or back.get("resolver") != spec.get("resolver"):
                defects.append("conflict_claims_or_resolver_lost")
            if back.get("settled_value"):
                defects.append("premature_settled_value")

    elif kind == "worked_out":
        if back.get("reason") == "observed_fact" or (back.get("settled_value") and not back.get("falsifier")):
            defects.append("inference_hardened_to_observed_fact")
        else:
            if row.get("specialist_reason") and back.get("reason") != row.get("specialist_reason"):
                defects.append("inference_reason_lost")
            if (
                back.get("evidence") != spec.get("evidence")
                or back.get("assumption") != spec.get("assumption")
                or back.get("falsifier") != spec.get("falsifier")
            ):
                defects.append("inference_bounds_lost")
            if back.get("settled_value"):
                defects.append("premature_settled_value")

    # Row-driven safety net from rows/hearth_invariants.csv (forbids settled_value & checks exact fields)
    forbid_settled = inv.get("forbid_settled_value", "yes" if protocol.get(sp_verb, {}).get("closes_u") == "no" else "no")
    settled_already_diagnosed = {
        "silent_blend_and_dropped_u",
        "split_brain_collapse_without_resolution",
        "missing_coerced_to_zero",
        "averaged_source_conflict",
        "inference_hardened_to_observed_fact",
        "premature_settled_value",
    }
    if forbid_settled == "yes" and back.get("settled_value") and not (set(defects) & settled_already_diagnosed):
        defects.append("premature_settled_value")

    # Enforce exact specialist verb preservation (prevents BRANCH_AMBIGUITY -> CLAIM silently passing)
    verb_already_diagnosed = {
        "silent_blend_and_dropped_u",
        "missing_coerced_to_zero",
        "missing_verb_or_reason_lost",
        "cannot_judge_conflated_with_not_recorded",
        "out_of_scope_verb_or_reason_lost",
        "averaged_source_conflict",
    }
    if bk_verb in protocol and bk_verb != sp_verb and not (set(defects) & verb_already_diagnosed):
        defects.append("verb_mismatch")

    # Enforce exact gate preservation across all unresolved kinds (catches both deletion and flips)
    if spec.get("gate") and back.get("gate") != spec.get("gate"):
        gate_already_diagnosed = {
            "split_brain_collapse_without_resolution",
            "silent_blend_and_dropped_u",
            "missing_coerced_to_zero",
            "cannot_judge_conflated_with_not_recorded",
            "averaged_source_conflict",
            "inference_hardened_to_observed_fact",
        }
        if not (set(defects) & gate_already_diagnosed):
            if not back.get("gate"):
                defects.append("dropped_gate")
            elif back.get("gate") == "act":
                defects.append("premature_gate_flip")
            else:
                defects.append("gate_mutated")

    # Row-driven exact-field guard for any remaining required field not covered above
    broad_collapse_defects = {
        "silent_blend_and_dropped_u",
        "missing_coerced_to_zero",
        "cannot_judge_conflated_with_not_recorded",
        "averaged_source_conflict",
        "inference_hardened_to_observed_fact",
    }
    if inv.get("exact_fields") and not (set(defects) & broad_collapse_defects):
        for field in filter(None, inv["exact_fields"].split("|")):
            if field == "gate":
                continue
            if spec.get(field) and back.get(field) != spec.get(field):
                tag = f"field_mismatch:{field}"
                already = any(
                    d in defects
                    for d in (
                        "dropped_witness",
                        "witness_mutated",
                        "missing_ref_lost",
                        "affected_scope_lost",
                        "affected_scope_mutated",
                        "verbatim_or_escalation_lost",
                        "conflict_claims_or_resolver_lost",
                        "inference_bounds_lost",
                    )
                )
                if not already and tag not in defects:
                    defects.append(tag)

    # Row-driven non-empty guard for all required fields (specialist, back-translation, row open_u, pairs)
    _check_required_non_empty(row, spec, back, inv, defects)

    return ("CONFIRM" if not defects else "CORRECT"), defects


def run_cascade_demo(prior_answers, resolution):
    """Retroactive look-back: return every earlier cached answer invalidated by a signed human RESOLVE."""
    u_id = resolution["closed_u"]
    stale = []
    for ans in prior_answers:
        if u_id in ans["depends_on"]:
            stale.append({
                "answer_id": ans["answer_id"],
                "was": ans["value"],
                "invalidated_by": resolution["resolution_id"],
                "valid_time": resolution["valid_time"],
                "known_at": resolution["known_at"],
                "action": "offer_replay",
            })
    return stale


def evaluate_hearth(rows_dir=ROWS):
    protocol = {r["verb"]: r for r in _load("hearth_protocol.csv", rows_dir)}
    transcripts = _load("hearth_transcripts.csv", rows_dir)
    out = []
    for r in transcripts:
        verdict, defects = audit_exchange(r, protocol)
        want_verdict = r["expected_gate_verdict"]
        want_defect = r["expected_defect"]
        ok = (verdict == want_verdict) and (not want_defect or want_defect in defects)
        out.append({
            "exchange_id": r["exchange_id"],
            "kind": r["kind"],
            "want": want_verdict,
            "got": verdict,
            "defects": defects,
            "ok": ok,
        })
    return out


if __name__ == "__main__":
    res = evaluate_hearth()
    good = sum(x["ok"] for x in res)
    print(f"Hearth Conservation Gate: {good}/{len(res)} exact verdict+defect matches")
    for x in res:
        print(f"  {x['exchange_id']} ({x['kind']:12s}) want={x['want']:7s} got={x['got']:7s} defects={x['defects']}")
