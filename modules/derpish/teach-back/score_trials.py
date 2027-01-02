#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Strict calibration & first-prediction scorer for C52 2x2 teach-back trials.

Measures whether extra words improve accurate first predictions without raising
confident errors, with and without a learner package. Refuses malformed, missing,
unknown, or duplicate prediction rows instead of silently dropping them.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from reconstruct import REGISTERS, canonical_json, load_packet, packet_cases_parsed, read_csv

CONF_PROB = {"low": 0.45, "med": 0.70, "high": 0.95}
VALID_STATUS = {"OK", "HOLD", "REPLAY", "SCHEMA_ERROR"}


def _parse_bool(raw: Any, context: str) -> bool:
    if isinstance(raw, bool):
        return raw
    s = str(raw).strip().lower()
    if s in ("true", "yes", "1"):
        return True
    if s in ("false", "no", "0"):
        return False
    raise ValueError(f"{context}: invalid with_learner={raw!r}")


def load_wave_manifest(path: Path) -> set[tuple[str, str, bool, str]]:
    """Load a preregistered wave manifest CSV into exact (trial_id, register, with_learner, case_id) keys."""
    rows = read_csv(path)
    if not rows:
        raise ValueError(f"{path.name}: empty wave manifest")
    expected: set[tuple[str, str, bool, str]] = set()
    for idx, r in enumerate(rows, start=1):
        tid = str(r.get("trial_id", "")).strip()
        reg = str(r.get("register", "")).strip()
        wl = _parse_bool(r.get("with_learner"), f"{path.name}:{idx}")
        cid = str(r.get("case_id", "")).strip()
        if not tid or reg not in REGISTERS or not cid:
            raise ValueError(f"{path.name}:{idx}: invalid manifest row {r!r}")
        key = (tid, reg, wl, cid)
        if key in expected:
            raise ValueError(f"{path.name}:{idx}: duplicate manifest key {key}")
        expected.add(key)
    return expected


def default_manifest_for(predictions_csv: Path) -> Path | None:
    """Resolve sibling *-manifest.csv matching *-predictions.csv if present."""
    name = predictions_csv.name
    if name.endswith("-predictions.csv"):
        cand = predictions_csv.with_name(name[: -len("-predictions.csv")] + "-manifest.csv")
        if cand.is_file():
            return cand
    return None


def _state_signature(concept_id: str, state: dict[str, Any]) -> dict[str, Any]:
    if concept_id == "ledger_transfer":
        return {
            "balances": state["balances"],
            "daily_spent": state["daily_spent"],
            "journal_len": len(state["journal"]),
            "receipt_keys": sorted(state["receipts"].keys()),
        }
    if concept_id == "token_bucket":
        return {
            "tokens_milli": state["tokens_milli"],
            "last_ts_ms": state["last_ts_ms"],
            "accepted_count": state["accepted_count"],
            "held_count": state["held_count"],
            "audit_len": len(state["audit_log"]),
        }
    return state


def expected_answer_key(concept_ids: list[str], packets_dir: Path | None = None) -> dict[str, dict[str, Any]]:
    key: dict[str, dict[str, Any]] = {}
    for cid in concept_ids:
        pkt = load_packet(cid) if packets_dir is None else load_packet(cid, packets_dir)
        for c in packet_cases_parsed(pkt):
            key[c["case_id"]] = {
                "concept_id": cid,
                "status": c["expected_status"],
                "hold_code": c["expected_hold_code"],
                "state_sig": _state_signature(cid, c["expected_state_after"]),
                "trap_tag": c["trap_tag"],
            }
    return key


def score_predictions(
    rows: list[dict[str, Any]],
    answer_key: dict[str, dict[str, Any]],
    expected_cells: list[tuple[str, str, bool]] | None = None,
    expected_case_ids: list[str] | None = None,
    expected_keys: set[tuple[str, str, bool, str]] | None = None,
    allow_partial: bool = False,
) -> dict[str, Any]:
    """Score predictions strictly. Raises ValueError on malformed, duplicate, unknown, or missing/extra rows."""
    if not rows:
        raise ValueError("empty predictions list")

    seen: set[tuple[str, str, bool, str]] = set()
    by_arm: dict[tuple[str, bool], list[dict[str, Any]]] = {}
    scored_rows: list[dict[str, Any]] = []

    for idx, r in enumerate(rows, start=1):
        trial_id = str(r.get("trial_id", "")).strip()
        register = str(r.get("register", "")).strip()
        with_learner = _parse_bool(r.get("with_learner"), f"row {idx}")

        case_id = str(r.get("case_id", "")).strip()
        pred_status = str(r.get("pred_status", "")).strip()
        pred_hold = str(r.get("pred_hold_code", "")).strip()
        conf = str(r.get("confidence", "")).strip().lower()

        if not trial_id:
            raise ValueError(f"row {idx}: missing trial_id")
        if register not in REGISTERS:
            raise ValueError(f"row {idx}: unknown register {register!r}")
        if case_id not in answer_key:
            raise ValueError(f"row {idx}: unknown case_id {case_id!r}")
        if pred_status not in VALID_STATUS:
            raise ValueError(f"row {idx}: invalid pred_status {pred_status!r}")
        if pred_status == "HOLD" and not pred_hold:
            raise ValueError(f"row {idx}: HOLD prediction requires pred_hold_code")
        if pred_status != "HOLD" and pred_hold:
            raise ValueError(f"row {idx}: non-HOLD prediction must have empty pred_hold_code")
        if conf not in CONF_PROB:
            raise ValueError(f"row {idx}: invalid confidence {conf!r} (expected low|med|high)")

        sig_raw = r.get("pred_state_sig")
        if isinstance(sig_raw, str):
            try:
                pred_sig = json.loads(sig_raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"row {idx}: malformed pred_state_sig JSON") from exc
        elif isinstance(sig_raw, dict):
            pred_sig = sig_raw
        else:
            raise ValueError(f"row {idx}: missing pred_state_sig")

        dedupe_key = (trial_id, register, with_learner, case_id)
        if dedupe_key in seen:
            raise ValueError(f"row {idx}: duplicate prediction key {dedupe_key}")
        seen.add(dedupe_key)

        gold = answer_key[case_id]
        if pred_status == "SCHEMA_ERROR":
            status_ok = False
            hold_ok = False
            state_ok = False
            exact_ok = False
        else:
            status_ok = pred_status == gold["status"]
            hold_ok = pred_hold == gold["hold_code"]
            state_ok = canonical_json(pred_sig) == canonical_json(gold["state_sig"])
            exact_ok = status_ok and hold_ok and state_ok

        p = CONF_PROB[conf]
        y = 1.0 if exact_ok else 0.0
        brier = (p - y) ** 2
        confident_error = (not exact_ok) and (conf == "high")
        hedged_error = (not exact_ok) and (conf != "high")
        confident_correct = exact_ok and (conf == "high")

        rec = {
            "trial_id": trial_id,
            "register": register,
            "with_learner": with_learner,
            "case_id": case_id,
            "concept_id": gold["concept_id"],
            "trap_tag": gold["trap_tag"],
            "pred_status": pred_status,
            "pred_hold_code": pred_hold,
            "confidence": conf,
            "status_ok": status_ok,
            "hold_ok": hold_ok,
            "state_ok": state_ok,
            "exact_ok": exact_ok,
            "confident_error": confident_error,
            "hedged_error": hedged_error,
            "confident_correct": confident_correct,
            "brier": round(brier, 6),
        }
        scored_rows.append(rec)
        by_arm.setdefault((register, with_learner), []).append(rec)

    target_keys: set[tuple[str, str, bool, str]] | None = None
    if expected_keys is not None:
        target_keys = set(expected_keys)
    elif expected_cells is not None and expected_case_ids is not None:
        target_keys = {
            (tid, reg, wl, cid)
            for tid, reg, wl in expected_cells
            for cid in expected_case_ids
        }

    missing: list[tuple[str, str, bool, str]] = []
    extra: list[tuple[str, str, bool, str]] = []
    if target_keys is not None:
        missing = sorted(target_keys - seen)
        extra = sorted(seen - target_keys)
        if not allow_partial:
            if missing:
                raise ValueError(f"incomplete wave: missing {len(missing)} expected prediction(s), first={missing[0]}")
            if extra:
                raise ValueError(f"unexpected wave rows: {len(extra)} extra prediction(s) not in manifest, first={extra[0]}")

    complete_wave = target_keys is not None and len(missing) == 0 and len(extra) == 0
    score_mode = "complete_wave" if complete_wave else "exploratory_partial"

    summary = []
    for reg in REGISTERS:
        for wl in (False, True):
            grp = by_arm.get((reg, wl))
            if not grp:
                continue
            n = len(grp)
            n_ok = sum(1 for g in grp if g["exact_ok"])
            n_ce = sum(1 for g in grp if g["confident_error"])
            n_he = sum(1 for g in grp if g["hedged_error"])
            n_cc = sum(1 for g in grp if g["confident_correct"])
            mean_brier = sum(g["brier"] for g in grp) / n
            acc = n_ok / n
            ce_rate = n_ce / n
            summary.append(
                {
                    "register": reg,
                    "with_learner": wl,
                    "n_cases": n,
                    "n_correct": n_ok,
                    "first_pred_accuracy": round(acc, 4),
                    "confident_errors": n_ce,
                    "confident_error_rate": round(ce_rate, 4),
                    "hedged_errors": n_he,
                    "confident_correct": n_cc,
                    "brier_score": round(mean_brier, 4),
                    "net_skill": round(acc - ce_rate, 4),
                }
            )
    result: dict[str, Any] = {
        "score_mode": score_mode,
        "complete_wave": complete_wave,
        "observed_count": len(seen),
        "expected_count": len(target_keys) if target_keys is not None else None,
        "missing_count": len(missing),
        "extra_count": len(extra),
        "summary": summary,
        "rows": scored_rows,
    }
    if not complete_wave:
        result["warning"] = "EXPLORATORY PARTIAL SCORE — NOT A COMPLETE PREREGISTERED WAVE"
    return result


def load_predictions_csv(path: Path) -> list[dict[str, Any]]:
    return read_csv(path)
