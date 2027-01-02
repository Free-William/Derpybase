#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""CLI and U6 invariant checker for C52 High Derpish Teach-Back."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from build_workbench import check_workbench_html, render_workbench_html
from reconstruct import (
    PACKETS_DIR,
    REGISTERS,
    REQUIRED_TABLES,
    ROWS_DIR,
    canonical_json,
    emit_js,
    emit_python,
    emit_sql,
    list_packets,
    load_contracts,
    load_ir_ops,
    load_packet,
    packet_cases_parsed,
    read_csv,
    render_quiz_packet,
    verify_grid_parity,
    verify_packet_parity,
)
from score_trials import (
    default_manifest_for,
    expected_answer_key,
    load_predictions_csv,
    load_wave_manifest,
    score_predictions,
)

LEAK_KEYS = ("expected_status", "expected_hold_code", "expected_output", "expected_state_after", "trap_tag", "why_tricky")
SQL_DYNAMIC_PATH_RE = re.compile(r"'\$\.[a-z_]+\.\"'|\|\|\s*'\"'")


def check_sql_map_keys(sql_src: str, concept_id: str, ops_used: set[str]) -> list[str]:
    problems: list[str] = []
    if SQL_DYNAMIC_PATH_RE.search(sql_src):
        problems.append(f"TB15:{concept_id}: emitted SQL interpolates data keys into quoted JSON path labels")
    if ops_used & {"guard_key_exists", "guard_idempotency", "guard_ge_map", "guard_sum_le_input"}:
        if "json_each(cur_state," not in sql_src:
            problems.append(f"TB15:{concept_id}: map reads must compare decoded keys via json_each")
    if ops_used & {"write_map_delta", "write_receipt"}:
        if "json_group_object(" not in sql_src or "json_object(" not in sql_src:
            problems.append(f"TB15:{concept_id}: map writes must use json_group_object + json_object data keys")
    return problems


def check_text_nul_domain(
    py_src: str,
    js_src: str,
    sql_src: str,
    concept_id: str,
    ops_used: set[str],
    rows_dir: Path = ROWS_DIR,
) -> list[str]:
    problems: list[str] = []
    policy = load_contracts(rows_dir).get("text_nul_policy", "")
    if policy != "forbid_embedded_nul_u0000":
        problems.append(f"TB16:{concept_id}: contracts.csv missing text_nul_policy=forbid_embedded_nul_u0000")
    if ops_used & {"guard_nonempty_text", "guard_key_exists", "guard_neq_fields"}:
        if "'\\x00'" not in py_src:
            problems.append(f"TB16:{concept_id}: emitted Python missing embedded NUL guard")
        if ".includes('\\u0000')" not in js_src:
            problems.append(f"TB16:{concept_id}: emitted JS missing embedded NUL guard")
        if "replace(inp, char(92,92), char(92) || 'u005c')" not in sql_src or "char(92) || 'u0000'" not in sql_src:
            problems.append(f"TB16:{concept_id}: emitted SQL missing pre-decode NUL guard")
    return problems


def _balanced_delims(text: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for ch in text:
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
    return not stack


def check_csv_widths(rows_dir: Path = ROWS_DIR) -> list[str]:
    problems: list[str] = []
    for csv_path in sorted(rows_dir.rglob("*.csv")):
        try:
            read_csv(csv_path)
        except ValueError as exc:
            problems.append(f"TB13:{csv_path.relative_to(rows_dir)}: {exc}")
    return problems


def check_all(run_grids: bool = True, packets_dir: Path = PACKETS_DIR, rows_dir: Path = ROWS_DIR) -> list[str]:
    problems: list[str] = []
    problems.extend(check_csv_widths(rows_dir))
    if problems:
        return problems
    inv_path = rows_dir / "invariants.csv"
    if not inv_path.is_file():
        return ["missing rows/invariants.csv"]
    invs = read_csv(inv_path)
    if len(invs) < 16:
        problems.append(f"expected >=16 invariants in rows/invariants.csv, found {len(invs)}")

    ops = load_ir_ops(rows_dir)
    packets = list_packets(packets_dir)
    if not packets:
        return ["TB01: no concept packets found"]

    total_grid_states = 0
    for cid in packets:
        pdir = packets_dir / cid
        for tbl in REQUIRED_TABLES:
            if not (pdir / f"{tbl}.csv").is_file():
                problems.append(f"TB01:{cid}: missing {tbl}.csv")
        if any(p.startswith(f"TB01:{cid}:") for p in problems):
            continue

        pkt = load_packet(cid, packets_dir)
        steps = pkt["steps"]
        step_ids = [s["step_id"] for s in steps]
        orders = [s["order_int"] for s in steps]
        if len(set(step_ids)) != len(step_ids):
            problems.append(f"TB02:{cid}: duplicate step_id")
        if orders != list(range(1, len(steps) + 1)):
            problems.append(f"TB02:{cid}: step orders must be 1..{len(steps)}, got {orders}")
        for s in steps:
            if s["op"] not in ops:
                problems.append(f"TB02:{cid}:{s['step_id']}: unknown op {s['op']!r}")

        hold_map = {h["hold_code"]: h for h in pkt["holds"]}
        gap_map = {g["gap_id"]: g for g in pkt["gaps"]}
        case_ids = {c["case_id"] for c in pkt["cases"]}

        for s in steps:
            hc = s["hold_code"].strip()
            if hc and hc not in hold_map:
                problems.append(f"TB03:{cid}:{s['step_id']}: hold_code {hc!r} missing from holds.csv")
            if s["core_lowering"] != "lowered":
                gid = s["gap_id"].strip()
                if not gid or gid not in gap_map:
                    problems.append(f"TB04:{cid}:{s['step_id']}: unlowered step missing valid gap_id {gid!r}")

        for g in pkt["gaps"]:
            if g["witness_case_id"] not in case_ids:
                problems.append(f"TB04:{cid}:{g['gap_id']}: witness_case_id {g['witness_case_id']!r} not in cases.csv")

        for e in pkt["effects"]:
            if e["step_id"] not in set(step_ids):
                problems.append(f"TB05:{cid}:{e['effect_id']}: unknown step_id {e['step_id']!r}")
            if e["rolled_back_on_hold"] not in ("yes", "no", "conditional"):
                problems.append(f"TB05:{cid}:{e['effect_id']}: invalid rolled_back_on_hold")

        parsed = packet_cases_parsed(pkt)
        witnessed_holds = {c["expected_hold_code"] for c in parsed if c["expected_status"] == "HOLD"}
        for hc in hold_map:
            if hc not in witnessed_holds:
                problems.append(f"TB03:{cid}: hold_code {hc!r} has no witness case in cases.csv")

        for c in parsed:
            if c["expected_status"] not in ("OK", "HOLD", "REPLAY"):
                problems.append(f"TB06:{cid}:{c['case_id']}: invalid expected_status {c['expected_status']!r}")
            if c["expected_status"] == "HOLD":
                hrow = hold_map.get(c["expected_hold_code"])
                if not hrow:
                    problems.append(f"TB06:{cid}:{c['case_id']}: unknown hold_code {c['expected_hold_code']!r}")
                elif hrow["rollback_required"] == "yes":
                    if canonical_json(c["expected_state_after"]) != canonical_json(c["state_before"]):
                        problems.append(f"TB07:{cid}:{c['case_id']}: HOLD mutated state despite rollback_required=yes")

        parity = verify_packet_parity(pkt)
        if not parity["ok"]:
            problems.append(f"TB08:{cid}: {len(parity['mismatches'])} cross-language mismatch(es)")

        ops_used = {s["op"] for s in steps}
        sql_src = emit_sql(pkt)
        problems.extend(check_sql_map_keys(sql_src, cid, ops_used))
        problems.extend(check_text_nul_domain(emit_python(pkt), emit_js(pkt), sql_src, cid, ops_used, rows_dir))

        if run_grids:
            grid = verify_grid_parity(pkt)
            total_grid_states += grid["n_states"]
            if not grid["ok"]:
                problems.append(f"TB09:{cid}: {len(grid['mismatches'])} grid parity mismatch(es)")

        for reg in REGISTERS:
            for wl in (False, True):
                q = render_quiz_packet(pkt, reg, with_learner=wl)
                if len(q["steps"]) != len(steps):
                    problems.append(f"TB10:{cid}:{reg}: step count mismatch")
                for stp in q["steps"]:
                    txt = stp["text"].strip()
                    if not txt or not _balanced_delims(txt):
                        problems.append(f"TB13:{cid}:{reg}:{stp['step_id']}: empty or unbalanced step text {txt!r}")
                    if reg == "high_contract" and not txt.startswith(f"[{stp['order']} "):
                        problems.append(f"TB13:{cid}:{reg}:{stp['step_id']}: shifted/unnumbered high_contract text")
                    if reg == "high_verbose" and txt.startswith(f"[{stp['order']} "):
                        problems.append(f"TB13:{cid}:{reg}:{stp['step_id']}: contract leaked into high_verbose")
                    if reg == "core_only" and txt.startswith(f"[{stp['order']} "):
                        problems.append(f"TB13:{cid}:{reg}:{stp['step_id']}: contract leaked into core_only")
                blob = json.dumps(q)
                for lk in LEAK_KEYS:
                    if lk in blob:
                        problems.append(f"TB10:{cid}:{reg}: leaked key {lk} in blind quiz")

    if run_grids and total_grid_states < 5000:
        problems.append(f"TB09: expected >=5000 total grid states, got {total_grid_states}")

    html = render_workbench_html(packets_dir)
    problems.extend(check_workbench_html(html))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="C52 High Derpish Teach-Back CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check", help="Run U6 invariants TB01..TB16")
    p_chk.add_argument("--no-grid", action="store_true", help="Skip exhaustive 5,184-state grid")

    p_emit = sub.add_parser("emit", help="Emit standalone code from one packet")
    p_emit.add_argument("concept")
    p_emit.add_argument("--lang", choices=("python", "js", "sql"), required=True)

    p_quiz = sub.add_parser("quiz", help="Render blinded quiz packet")
    p_quiz.add_argument("concept")
    p_quiz.add_argument("--register", choices=REGISTERS, required=True)
    p_quiz.add_argument("--learner", action="store_true")

    p_wb = sub.add_parser("workbench", help="Generate interactive workbench HTML")
    p_wb.add_argument("--out", required=True)

    p_sc = sub.add_parser("score", help="Score a 2x2 predictions CSV against a preregistered wave manifest")
    p_sc.add_argument("predictions_csv")
    p_sc.add_argument("--manifest", help="Preregistered wave manifest CSV (defaults to sibling *-manifest.csv)")
    p_sc.add_argument(
        "--allow-partial",
        action="store_true",
        help="Allow exploratory scoring without complete manifest coverage (explicitly labeled exploratory_partial)",
    )

    args = ap.parse_args(argv)
    if args.cmd == "check":
        probs = check_all(run_grids=not args.no_grid)
        if probs:
            for p in probs:
                print("PROBLEM:", p)
            return 1
        print("OK: all C52 teach-back invariants passed (0 problems)")
        return 0
    if args.cmd == "emit":
        pkt = load_packet(args.concept)
        fn = {"python": emit_python, "js": emit_js, "sql": emit_sql}[args.lang]
        sys.stdout.write(fn(pkt))
        return 0
    if args.cmd == "quiz":
        pkt = load_packet(args.concept)
        print(json.dumps(render_quiz_packet(pkt, args.register, with_learner=args.learner), indent=2))
        return 0
    if args.cmd == "workbench":
        html = render_workbench_html()
        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(html, encoding="utf-8", newline="\n")
        print(f"Wrote {outp} ({len(html)} bytes)")
        return 0
    if args.cmd == "score":
        pred_path = Path(args.predictions_csv)
        manifest_path = Path(args.manifest) if args.manifest else default_manifest_for(pred_path)
        if manifest_path is None and not args.allow_partial:
            print(
                "ERROR: complete-wave scoring requires --manifest (or sibling *-manifest.csv); "
                "pass --allow-partial to emit an exploratory partial score.",
                file=sys.stderr,
            )
            return 2
        try:
            expected_keys = load_wave_manifest(manifest_path) if manifest_path is not None else None
            rows = load_predictions_csv(pred_path)
            key = expected_answer_key(list_packets())
            res = score_predictions(rows, key, expected_keys=expected_keys, allow_partial=args.allow_partial)
        except (ValueError, FileNotFoundError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        out = {
            "score_mode": res["score_mode"],
            "complete_wave": res["complete_wave"],
            "observed_count": res["observed_count"],
            "expected_count": res["expected_count"],
            "missing_count": res["missing_count"],
            "extra_count": res["extra_count"],
            "summary": res["summary"],
        }
        if "warning" in res:
            out["warning"] = res["warning"]
        print(json.dumps(out, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
