#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY (Antigravity / Gemini P35 Voice Addendum Fork), 2026-12-16.
"""Evaluation & blind charm pack generator for the Common Tongue (Derpish) voice addendum."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import voice_engine as ve


def score_step_predictions(gt_targets: list[dict[str, Any]], pred: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    gt_map = {f"{t['program']} @ {t['scope']}": t["steps"] for t in gt_targets}
    total = 0
    exact = 0
    exact_progs = 0
    word_ok = 0
    name_ok = 0
    losses: list[dict[str, Any]] = []
    for key, gt_steps in gt_map.items():
        p_steps = pred.get(key, [])
        prog_all_ok = len(p_steps) == len(gt_steps)
        for i, gt in enumerate(gt_steps):
            total += 1
            pr = p_steps[i] if i < len(p_steps) else {}
            n_match = pr.get("name") == gt["name"]
            w_match = pr.get("word") == gt["word"]
            a_match = pr.get("args") == gt["args"]
            if n_match:
                name_ok += 1
            if w_match:
                word_ok += 1
            if n_match and w_match and a_match:
                exact += 1
            else:
                prog_all_ok = False
                reasons = []
                if not n_match:
                    reasons.append(f"name:{pr.get('name')!r}!={gt['name']!r}")
                if not w_match:
                    reasons.append(f"word:{pr.get('word')!r}!={gt['word']!r}")
                if not a_match:
                    kind = "ctx_args" if "@" in gt["args"] else "args"
                    reasons.append(f"{kind}:{pr.get('args')!r}!={gt['args']!r}")
                losses.append({"program": key, "step": gt["step"], "reasons": reasons})
        if prog_all_ok:
            exact_progs += 1
    return {
        "exact_steps": exact,
        "total_steps": total,
        "step_rate": round(100.0 * exact / total, 1) if total else 100.0,
        "exact_programs": exact_progs,
        "total_programs": len(gt_map),
        "word_ok": word_ok,
        "name_ok": name_ok,
        "losses": losses,
    }


def score_hard_case_predictions(vp: ve.VoicePack, pred: dict[str, dict[str, Any]]) -> dict[str, Any]:
    total_cases = len(vp.hard_cases)
    exact_cases = 0
    total_fields = 0
    exact_fields = 0
    losses: list[dict[str, Any]] = []
    for hc in vp.hard_cases:
        cid = hc["case_id"]
        act = hc["act_kind"]
        row_meta = vp.speech_acts[("derpling", act)]
        gt_fields = json.loads(hc["fields_json"])
        pr = pred.get(cid, {})
        pr_fields = pr.get("fields", {})
        meta_ok = (
            pr.get("act_kind") == act
            and pr.get("status_code") == row_meta["status_code"]
            and pr.get("reason_code") == row_meta["reason_code"]
            and pr.get("gate") == row_meta["gate"]
        )
        case_ok = meta_ok
        for k, v in gt_fields.items():
            total_fields += 1
            if str(pr_fields.get(k, "")) == str(v):
                exact_fields += 1
            else:
                case_ok = False
                losses.append({"case_id": cid, "field": k, "got": pr_fields.get(k), "want": v})
        if not meta_ok:
            losses.append(
                {
                    "case_id": cid,
                    "field": "@meta",
                    "got": {k: pr.get(k) for k in ("act_kind", "status_code", "reason_code", "gate")},
                    "want": {
                        "act_kind": act,
                        "status_code": row_meta["status_code"],
                        "reason_code": row_meta["reason_code"],
                        "gate": row_meta["gate"],
                    },
                }
            )
        if case_ok:
            exact_cases += 1
    return {
        "exact_cases": exact_cases,
        "total_cases": total_cases,
        "exact_fields": exact_fields,
        "total_fields": total_fields,
        "field_rate": round(100.0 * exact_fields / total_fields, 1) if total_fields else 100.0,
        "losses": losses,
    }


def build_voice_summary(derpish_dir: Path | None = None) -> dict[str, Any]:
    vp = ve.VoicePack()
    out: dict[str, Any] = {
        "uniqueness": {v: vp.check_uniqueness(v) for v in vp.voices},
        "monotonic": {v: vp.monotonic_order_stats(v) for v in vp.voices},
        "builtin_roundtrip": {
            "derpling": vp.round_trip_builtin("derpling"),
            "derpling_mochi": vp.round_trip_builtin("derpling", "mochi"),
            "derpling_pip_safe": vp.round_trip_builtin("derpling", "pip_safe"),
            "blunt_plain": vp.round_trip_builtin("blunt_plain"),
        },
        "hard_cases_deterministic": {v: vp.round_trip_hard_cases(v) for v in vp.voices},
        "skin_collision": ve.test_skin_literal_collision(derpish_dir),
    }
    if derpish_dir is not None:
        out["pr362_roundtrip"] = {
            "derpling": vp.round_trip_pr362(derpish_dir, "derpling"),
            "derpling_mochi": vp.round_trip_pr362(derpish_dir, "derpling", "mochi"),
            "derpling_pip_safe": vp.round_trip_pr362(derpish_dir, "derpling", "pip_safe"),
            "derpling_clank": vp.round_trip_pr362(derpish_dir, "derpling", "clank"),
            "derpling_sprout": vp.round_trip_pr362(derpish_dir, "derpling", "sprout"),
            "blunt_plain": vp.round_trip_pr362(derpish_dir, "blunt_plain"),
        }
    return out


def seal_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    derpish_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    summary = build_voice_summary(derpish_path)
    print(json.dumps({k: v for k, v in summary.items() if k != "hard_cases_deterministic"}, indent=2, default=str))
    for v, hc in summary["hard_cases_deterministic"].items():
        print(f"Hard cases ({v}): {hc['exact']}/{hc['total']}")
