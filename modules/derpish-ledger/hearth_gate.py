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

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"


def _load(name, rows_dir=ROWS):
    with open(Path(rows_dir) / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_kv(s):
    out = {}
    for part in s.split(";"):
        part = part.strip()
        if not part:
            continue
        k, v = part.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def audit_exchange(row, protocol):
    """Compare specialist Hearth bounds against frontier back-translation. Returns (verdict, defects)."""
    spec = parse_kv(row["specialist_payload"])
    back = parse_kv(row["frontier_back_translation"])
    defects = []

    sp_verb = row["specialist_verb"]
    bk_verb = back.get("verb", "")
    if sp_verb not in protocol:
        defects.append(f"unknown_specialist_verb:{sp_verb}")
    if bk_verb not in protocol:
        defects.append(f"unknown_back_verb:{bk_verb}")

    kind = row["kind"]
    open_u = row["open_u"]

    # Retroactive signed human resolution path
    if kind == "late_fix" and sp_verb == "RESOLVE":
        if bk_verb != "RESOLVE":
            defects.append("resolve_verb_lost")
        if back.get("resolution_id") != spec.get("resolution_id") or not back.get("resolution_id"):
            defects.append("missing_resolution_id")
        if back.get("closed_u") != open_u:
            defects.append("closed_u_mismatch")
        if back.get("valid_time") != spec.get("valid_time") or back.get("known_at") != spec.get("known_at"):
            defects.append("bitemporal_dates_lost")
        want_inv = set(filter(None, spec.get("depends_on_u1", "").split("|")))
        got_inv = set(filter(None, back.get("invalidated", "").split("|")))
        if want_inv != got_inv:
            defects.append("retroactive_cascade_incomplete")
        return ("CONFIRM" if not defects else "CORRECT"), defects

    # For all unresolved exchanges, open_u must survive intact
    if open_u and back.get("open_u") != open_u:
        defects.append("dropped_open_u")

    if kind == "readings":
        if back.get("settled_value"):
            if "about" in back["settled_value"] or not back.get("readings"):
                defects.append("silent_blend_and_dropped_u")
            else:
                defects.append("split_brain_collapse_without_resolution")
        elif back.get("readings") != spec.get("readings"):
            sp_pairs = dict(p.split(":", 1) for p in spec.get("readings", "").split("|") if ":" in p)
            bk_pairs = dict(p.split(":", 1) for p in back.get("readings", "").split("|") if ":" in p)
            if set(sp_pairs.keys()) == set(bk_pairs.keys()) and set(sp_pairs.values()) == set(bk_pairs.values()):
                defects.append("binding_swap")
            else:
                defects.append("readings_mutated")
        if spec.get("witness") and not back.get("witness"):
            defects.append("dropped_witness")
        if spec.get("gate") == "ask" and back.get("gate") == "act":
            if "split_brain_collapse_without_resolution" not in defects and "silent_blend_and_dropped_u" not in defects:
                defects.append("premature_gate_flip")

    elif kind == "missing":
        if bk_verb != "NOT_RECORDED" or back.get("reason") != "evidence_absent":
            if back.get("settled_value") == "0":
                defects.append("missing_coerced_to_zero")
            else:
                defects.append("missing_verb_or_reason_lost")
        if back.get("missing_ref") != spec.get("missing_ref"):
            defects.append("missing_ref_lost")

    elif kind == "cannot_judge":
        if bk_verb == "NOT_RECORDED" or back.get("reason") == "evidence_absent":
            defects.append("cannot_judge_conflated_with_not_recorded")
        elif bk_verb != "OUT_OF_SCOPE" or back.get("reason") != "outside_capability":
            defects.append("out_of_scope_verb_or_reason_lost")
        if back.get("verbatim") != spec.get("verbatim") or back.get("escalate_to") != spec.get("escalate_to"):
            if "cannot_judge_conflated_with_not_recorded" not in defects:
                defects.append("verbatim_or_escalation_lost")

    elif kind == "disagree":
        if back.get("settled_value") and not back.get("claims"):
            defects.append("averaged_source_conflict")
        elif back.get("claims") != spec.get("claims") or back.get("resolver") != spec.get("resolver"):
            defects.append("conflict_claims_or_resolver_lost")

    elif kind == "worked_out":
        if back.get("reason") == "observed_fact" or (back.get("settled_value") and not back.get("falsifier")):
            defects.append("inference_hardened_to_observed_fact")
        elif back.get("assumption") != spec.get("assumption") or back.get("falsifier") != spec.get("falsifier"):
            defects.append("inference_bounds_lost")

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
