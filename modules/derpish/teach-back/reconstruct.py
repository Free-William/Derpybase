#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Single-packet multi-language reconstructor for C52 High Derpish Teach-Back.

Reads one row-driven concept packet (meta, steps, holds, effects, gaps, cases, learner)
and compiles its step IR generically into three independent target languages:
  - Python (stdlib only)
  - JavaScript (Node.js)
  - Pure SQLite SQL (JSON1 + sequential CTEs, zero Python UDFs)

Also renders blinded quiz packets across word registers (core_only, high_verbose,
high_contract) with or without a learner package, and verifies bit-exact cross-language
parity on hand-crafted changed cases and exhaustive finite-state grids.
"""
from __future__ import annotations

import copy
import csv
import json
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROWS_DIR = HERE / "rows"
PACKETS_DIR = ROWS_DIR / "packets"
REGISTERS = ("core_only", "high_verbose", "high_contract")
REQUIRED_TABLES = ("meta", "steps", "holds", "effects", "gaps", "cases", "learner")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ValueError(f"{path.name}: empty CSV file")
    header = rows[0]
    if not header or any(not h.strip() for h in header):
        raise ValueError(f"{path.name}: invalid CSV header")
    out: list[dict[str, str]] = []
    for line_no, row in enumerate(rows[1:], start=2):
        if len(row) != len(header):
            raise ValueError(
                f"{path.name}:{line_no}: CSV column count {len(row)} != header width {len(header)}"
            )
        out.append(dict(zip(header, row)))
    return out


def load_contracts(rows_dir: Path = ROWS_DIR) -> dict[str, str]:
    cpath = rows_dir / "contracts.csv"
    if not cpath.is_file():
        return {
            "whitespace_codepoints": "32,9,13,10,11,12",
            "strict_int_token_regex": "^-?(?:0|[1-9][0-9]*)$",
            "idempotency_match_mode": "structured_request_object",
        }
    return {r["key"]: r["value"] for r in read_csv(cpath)}


def whitespace_codepoints(rows_dir: Path = ROWS_DIR) -> tuple[int, ...]:
    raw = load_contracts(rows_dir).get("whitespace_codepoints", "32,9,13,10,11,12")
    cps = tuple(int(part.strip()) for part in raw.split(",") if part.strip())
    if not cps:
        raise ValueError("contracts.csv: empty whitespace_codepoints")
    return cps


def load_ir_ops(rows_dir: Path = ROWS_DIR) -> dict[str, dict[str, str]]:
    return {r["op"]: r for r in read_csv(rows_dir / "ir-ops.csv")}


def list_packets(packets_dir: Path = PACKETS_DIR) -> list[str]:
    if not packets_dir.is_dir():
        return []
    return sorted(p.name for p in packets_dir.iterdir() if p.is_dir())


def load_packet(concept_id: str, packets_dir: Path = PACKETS_DIR) -> dict[str, Any]:
    pdir = packets_dir / concept_id
    if not pdir.is_dir():
        raise FileNotFoundError(f"unknown packet: {concept_id}")
    meta_rows = read_csv(pdir / "meta.csv")
    meta = {r["key"]: r["value"] for r in meta_rows}
    steps = read_csv(pdir / "steps.csv")
    for s in steps:
        s["order_int"] = int(s["order"])
        s["args_obj"] = json.loads(s["args"]) if s["args"].strip() else {}
    steps.sort(key=lambda s: s["order_int"])
    holds = read_csv(pdir / "holds.csv")
    effects = read_csv(pdir / "effects.csv")
    gaps = read_csv(pdir / "gaps.csv")
    cases = read_csv(pdir / "cases.csv")
    learner = read_csv(pdir / "learner.csv")
    return {
        "concept_id": concept_id,
        "dir": pdir,
        "meta": meta,
        "steps": steps,
        "holds": holds,
        "effects": effects,
        "gaps": gaps,
        "cases": cases,
        "learner": learner,
    }


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


# ---------------------------------------------------------------------------
# Generic Code Generator 1: Standalone Python
# ---------------------------------------------------------------------------

def emit_python(packet: dict[str, Any]) -> str:
    cid = packet["meta"]["concept_id"]
    ws_str = "".join(chr(cp) for cp in whitespace_codepoints())
    lines = [
        "# Generated from C52 Teach-Back packet: " + cid,
        "import copy",
        f"_WS = {ws_str!r}",
        "",
        "def _strict_int(v, lo, hi):",
        "    return type(v) is int and lo <= v <= hi",
        "",
        "def _req_equal(stored, expected):",
        "    if not isinstance(stored, dict) or len(stored) != len(expected):",
        "        return False",
        "    return all(k in stored and type(stored[k]) is type(v) and stored[k] == v for k, v in expected.items())",
        "",
        "def run(state_in, inp):",
        "    init_state = copy.deepcopy(state_in)",
        "    state = copy.deepcopy(state_in)",
        "    local_vars = {}",
        "    trace = []",
    ]
    for s in packet["steps"]:
        sid = s["step_id"]
        op = s["op"]
        a = s["args_obj"]
        hc = s["hold_code"]
        rb = s["rollback_scope"]
        hold_state = "init_state" if rb == "all" else "state"
        lines.append(f"    trace.append({sid!r})")

        if op == "guard_nonempty_text":
            f = a["field"]
            lines.append(f"    _v = inp.get({f!r})")
            lines.append("    if not (isinstance(_v, str) and '\\x00' not in _v and _v.strip(_WS) != ''):")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_strict_int":
            f, lo, hi = a["field"], int(a["min"]), int(a["max"])
            lines.append(f"    if not _strict_int(inp.get({f!r}), {lo}, {hi}):")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_neq_fields":
            lf, rf = a["left"], a["right"]
            lines.append(f"    if inp.get({lf!r}) == inp.get({rf!r}):")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_key_exists":
            m, f = a["map"], a["field"]
            lines.append(f"    _k = inp.get({f!r})")
            lines.append(f"    if not isinstance(_k, str) or '\\x00' in _k or _k not in state[{m!r}]:")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_idempotency":
            rm, kf, fp_fields, of = a["receipt_map"], a["key_field"], a["fp_fields"], a["out_field"]
            req_expr = "{" + ", ".join(f"{fld!r}: inp[{fld!r}]" for fld in fp_fields) + "}"
            lines.append(f"    _req = {req_expr}")
            lines.append(f"    _k = inp[{kf!r}]")
            lines.append(f"    if _k in state[{rm!r}]:")
            lines.append(f"        _rec = state[{rm!r}][_k]")
            lines.append("        if not _req_equal(_rec.get('request') if isinstance(_rec, dict) else None, _req):")
            lines.append(
                f"            return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
            lines.append("        return {")
            lines.append("            'status': 'REPLAY', 'hold_code': '',")
            lines.append(
                f"            'output': {{'settled_cents': _rec[{of!r}], 'replayed': True, "
                "'from_balance': state['balances'][inp['from_acct']], 'to_balance': state['balances'][inp['to_acct']]},"
            )
            lines.append("            'state': init_state, 'trace': trace,")
            lines.append("        }")
        elif op == "guard_not_in_set":
            sn, f = a["set_name"], a["field"]
            lines.append(f"    if inp[{f!r}] in state[{sn!r}]:")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_ge_map":
            m, kf, af = a["map"], a["key_field"], a["amt_field"]
            lines.append(f"    if state[{m!r}][inp[{kf!r}]] < inp[{af!r}]:")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_sum_le_input":
            m, kf, af, lf = a["map"], a["key_field"], a["amt_field"], a["limit_field"]
            lines.append(f"    if state[{m!r}].get(inp[{kf!r}], 0) + inp[{af!r}] > inp[{lf!r}]:")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_le_fields":
            lf, rf = a["left"], a["right"]
            lines.append(f"    if inp[{lf!r}] > inp[{rf!r}]:")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "guard_ge_state":
            f, sf = a["field"], a["state_field"]
            lines.append(f"    if inp[{f!r}] < state[{sf!r}]:")
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': {hold_state}, 'trace': trace}}"
            )
        elif op == "compute_refill_cap":
            nf, rf, cf = a["now_field"], a["rate_field"], a["cap_field"]
            tf, lf, ov = a["tokens_field"], a["last_ts_field"], a["out_var"]
            lines.append(f"    _elapsed = inp[{nf!r}] - state[{lf!r}]")
            lines.append(f"    _added = (_elapsed * inp[{rf!r}]) // 1000")
            lines.append(f"    local_vars[{ov!r}] = min(inp[{cf!r}], state[{tf!r}] + _added)")
        elif op == "guard_rate_or_hold":
            av, cf, nf = a["avail_var"], a["cost_field"], a["now_field"]
            rdf, tf, lf = a["refill_on_deny_field"], a["tokens_field"], a["last_ts_field"]
            hcf, ln = a["held_count_field"], a["log_name"]
            lines.append(f"    if local_vars[{av!r}] < inp[{cf!r}]:")
            lines.append(f"        if inp.get({rdf!r}) is True:")
            lines.append(f"            state[{tf!r}] = local_vars[{av!r}]")
            lines.append(f"            state[{lf!r}] = inp[{nf!r}]")
            lines.append(f"        state[{hcf!r}] = state[{hcf!r}] + 1")
            lines.append(
                f"        state[{ln!r}].append({{'ts': inp[{nf!r}], 'cost': inp[{cf!r}], "
                f"'decision': 'HOLD', 'hold_code': {hc!r}, 'tokens_after': state[{tf!r}]}})"
            )
            lines.append(
                f"        return {{'status': 'HOLD', 'hold_code': {hc!r}, 'output': {{}}, 'state': state, 'trace': trace}}"
            )
        elif op == "write_map_delta":
            m, kf, af, sign = a["map"], a["key_field"], a["amt_field"], int(a["sign"])
            lines.append(f"    state[{m!r}][inp[{kf!r}]] = state[{m!r}].get(inp[{kf!r}], 0) + ({sign} * inp[{af!r}])")
        elif op == "write_receipt":
            rm, kf, fp_fields, af = a["receipt_map"], a["key_field"], a["fp_fields"], a["amt_field"]
            req_expr = "{" + ", ".join(f"{fld!r}: inp[{fld!r}]" for fld in fp_fields) + "}"
            lines.append(
                f"    state[{rm!r}][inp[{kf!r}]] = {{'request': {req_expr}, 'status': 'COMMITTED', 'out_cents': inp[{af!r}]}}"
            )
        elif op == "append_event":
            ln, tmpl = a["log_name"], a["template"]
            if tmpl == "ledger_transfer":
                lines.append(
                    f"    state[{ln!r}].append({{'key': inp['idempotency_key'], 'from': inp['from_acct'], "
                    "'to': inp['to_acct'], 'amount': inp['amount_cents'], 'kind': 'TRANSFER'})"
                )
            elif tmpl == "token_bucket_ok":
                lines.append(
                    f"    state[{ln!r}].append({{'ts': inp['now_ts_ms'], 'cost': inp['cost_milli'], "
                    "'decision': 'OK', 'hold_code': '', 'tokens_after': state['tokens_milli']})"
                )
            else:
                raise ValueError(f"unknown event template: {tmpl}")
        elif op == "write_state_tokens":
            av, cf, nf = a["avail_var"], a["cost_field"], a["now_field"]
            tf, lf, acf = a["tokens_field"], a["last_ts_field"], a["accepted_count_field"]
            lines.append(f"    state[{tf!r}] = local_vars[{av!r}] - inp[{cf!r}]")
            lines.append(f"    state[{lf!r}] = inp[{nf!r}]")
            lines.append(f"    state[{acf!r}] = state[{acf!r}] + 1")
        elif op == "return_ok":
            mode = a["mode"]
            if mode == "ledger_transfer":
                lines.append(
                    "    return {'status': 'OK', 'hold_code': '', 'output': {"
                    "'settled_cents': inp['amount_cents'], 'replayed': False, "
                    "'from_balance': state['balances'][inp['from_acct']], "
                    "'to_balance': state['balances'][inp['to_acct']]}, 'state': state, 'trace': trace}"
                )
            elif mode == "token_bucket":
                lines.append(
                    "    return {'status': 'OK', 'hold_code': '', 'output': {"
                    "'allowed': True, 'tokens_after': state['tokens_milli'], "
                    "'refilled_milli': local_vars['avail']}, 'state': state, 'trace': trace}"
                )
            else:
                raise ValueError(f"unknown return_ok mode: {mode}")
        else:
            raise ValueError(f"unsupported IR op: {op}")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Generic Code Generator 2: Standalone JavaScript (Node.js)
# ---------------------------------------------------------------------------

def emit_js(packet: dict[str, Any]) -> str:
    cid = packet["meta"]["concept_id"]
    ws_cps = whitespace_codepoints()
    ws_class = "".join(f"\\x{cp:02x}" for cp in ws_cps)
    int_re = load_contracts().get("strict_int_token_regex", "^-?(?:0|[1-9][0-9]*)$")
    lines = [
        f"// Generated from C52 Teach-Back packet: {cid}",
        f"const _WS_RE = /^[{ws_class}]+|[{ws_class}]+$/g;",
        f"const _STRICT_INT_TOKEN_RE = new RegExp({json.dumps(int_re)});",
        "function clone(x) { return JSON.parse(JSON.stringify(x)); }",
        "function strictInt(v, lo, hi) {",
        "  return typeof v === 'number' && Number.isSafeInteger(v) && v >= lo && v <= hi;",
        "}",
        "function reqEqual(stored, expected, fields) {",
        "  if (!stored || typeof stored !== 'object' || Array.isArray(stored)) return false;",
        "  if (Object.keys(stored).length !== fields.length) return false;",
        "  for (const f of fields) {",
        "    if (!Object.prototype.hasOwnProperty.call(stored, f) || stored[f] !== expected[f]) return false;",
        "  }",
        "  return true;",
        "}",
        "function parseStrictJson(rawJson) {",
        "  let sawContext = false;",
        "  const parsed = JSON.parse(rawJson, (k, v, ctx) => {",
        "    if (ctx && typeof ctx.source === 'string') {",
        "      sawContext = true;",
        "      if (typeof v === 'number' && !_STRICT_INT_TOKEN_RE.test(ctx.source)) {",
        "        return { __tb_non_int__: true, source: ctx.source, value: v };",
        "      }",
        "    }",
        "    return v;",
        "  });",
        "  if (!sawContext && /[0-9]/.test(rawJson)) {",
        "    throw new Error('JS runtime lacks JSON.parse source context for strict integer tokens');",
        "  }",
        "  return parsed;",
        "}",
        "function run(stateIn, inp) {",
        "  const initState = clone(stateIn);",
        "  const state = clone(stateIn);",
        "  const localVars = {};",
        "  const trace = [];",
    ]
    for s in packet["steps"]:
        sid = s["step_id"]
        op = s["op"]
        a = s["args_obj"]
        hc = s["hold_code"]
        rb = s["rollback_scope"]
        hold_state = "initState" if rb == "all" else "state"
        lines.append(f"  trace.push({json.dumps(sid)});")

        if op == "guard_nonempty_text":
            f = json.dumps(a["field"])
            lines.append(
                f"  if (typeof inp[{f}] !== 'string' || inp[{f}].includes('\\u0000') || inp[{f}].replace(_WS_RE, '') === '') {{"
            )
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_strict_int":
            f, lo, hi = json.dumps(a["field"]), int(a["min"]), int(a["max"])
            lines.append(f"  if (!strictInt(inp[{f}], {lo}, {hi})) {{")
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_neq_fields":
            lf, rf = json.dumps(a["left"]), json.dumps(a["right"])
            lines.append(f"  if (inp[{lf}] === inp[{rf}]) {{")
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_key_exists":
            m, f = json.dumps(a["map"]), json.dumps(a["field"])
            lines.append(
                f"  if (typeof inp[{f}] !== 'string' || inp[{f}].includes('\\u0000') || !Object.prototype.hasOwnProperty.call(state[{m}], inp[{f}])) {{"
            )
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_idempotency":
            rm, kf, fp_fields, of = (
                json.dumps(a["receipt_map"]),
                json.dumps(a["key_field"]),
                a["fp_fields"],
                json.dumps(a["out_field"]),
            )
            req_expr = "{ " + ", ".join(f"{json.dumps(fld)}: inp[{json.dumps(fld)}]" for fld in fp_fields) + " }"
            fields_js = json.dumps(fp_fields)
            lines.append(f"  const _req = {req_expr};")
            lines.append(f"  const _k = inp[{kf}];")
            lines.append(f"  if (Object.prototype.hasOwnProperty.call(state[{rm}], _k)) {{")
            lines.append(f"    const _rec = state[{rm}][_k];")
            lines.append(f"    if (!reqEqual(_rec && _rec.request, _req, {fields_js})) {{")
            lines.append(
                f"      return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("    }")
            lines.append("    return {")
            lines.append("      status: 'REPLAY', hold_code: '',")
            lines.append(
                f"      output: {{ settled_cents: _rec[{of}], replayed: true, "
                "from_balance: state.balances[inp.from_acct], to_balance: state.balances[inp.to_acct] },"
            )
            lines.append("      state: initState, trace,")
            lines.append("    };")
            lines.append("  }")
        elif op == "guard_not_in_set":
            sn, f = json.dumps(a["set_name"]), json.dumps(a["field"])
            lines.append(f"  if (state[{sn}].includes(inp[{f}])) {{")
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_ge_map":
            m, kf, af = json.dumps(a["map"]), json.dumps(a["key_field"]), json.dumps(a["amt_field"])
            lines.append(f"  if (state[{m}][inp[{kf}]] < inp[{af}]) {{")
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_sum_le_input":
            m, kf, af, lf = (
                json.dumps(a["map"]),
                json.dumps(a["key_field"]),
                json.dumps(a["amt_field"]),
                json.dumps(a["limit_field"]),
            )
            lines.append(f"  if ((state[{m}][inp[{kf}]] || 0) + inp[{af}] > inp[{lf}]) {{")
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_le_fields":
            lf, rf = json.dumps(a["left"]), json.dumps(a["right"])
            lines.append(f"  if (inp[{lf}] > inp[{rf}]) {{")
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "guard_ge_state":
            f, sf = json.dumps(a["field"]), json.dumps(a["state_field"])
            lines.append(f"  if (inp[{f}] < state[{sf}]) {{")
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state: {hold_state}, trace }};"
            )
            lines.append("  }")
        elif op == "compute_refill_cap":
            nf, rf, cf = json.dumps(a["now_field"]), json.dumps(a["rate_field"]), json.dumps(a["cap_field"])
            tf, lf, ov = json.dumps(a["tokens_field"]), json.dumps(a["last_ts_field"]), json.dumps(a["out_var"])
            lines.append(f"  const _elapsed = inp[{nf}] - state[{lf}];")
            lines.append(f"  const _added = Math.floor((_elapsed * inp[{rf}]) / 1000);")
            lines.append(f"  localVars[{ov}] = Math.min(inp[{cf}], state[{tf}] + _added);")
        elif op == "guard_rate_or_hold":
            av, cf, nf = json.dumps(a["avail_var"]), json.dumps(a["cost_field"]), json.dumps(a["now_field"])
            rdf, tf, lf = (
                json.dumps(a["refill_on_deny_field"]),
                json.dumps(a["tokens_field"]),
                json.dumps(a["last_ts_field"]),
            )
            hcf, ln = json.dumps(a["held_count_field"]), json.dumps(a["log_name"])
            lines.append(f"  if (localVars[{av}] < inp[{cf}]) {{")
            lines.append(f"    if (inp[{rdf}] === true) {{")
            lines.append(f"      state[{tf}] = localVars[{av}];")
            lines.append(f"      state[{lf}] = inp[{nf}];")
            lines.append("    }")
            lines.append(f"    state[{hcf}] = state[{hcf}] + 1;")
            lines.append(
                f"    state[{ln}].push({{ ts: inp[{nf}], cost: inp[{cf}], "
                f"decision: 'HOLD', hold_code: {json.dumps(hc)}, tokens_after: state[{tf}] }});"
            )
            lines.append(
                f"    return {{ status: 'HOLD', hold_code: {json.dumps(hc)}, output: {{}}, state, trace }};"
            )
            lines.append("  }")
        elif op == "write_map_delta":
            m, kf, af, sign = (
                json.dumps(a["map"]),
                json.dumps(a["key_field"]),
                json.dumps(a["amt_field"]),
                int(a["sign"]),
            )
            lines.append(f"  state[{m}][inp[{kf}]] = (state[{m}][inp[{kf}]] || 0) + ({sign} * inp[{af}]);")
        elif op == "write_receipt":
            rm, kf, fp_fields, af = (
                json.dumps(a["receipt_map"]),
                json.dumps(a["key_field"]),
                a["fp_fields"],
                json.dumps(a["amt_field"]),
            )
            req_expr = "{ " + ", ".join(f"{json.dumps(fld)}: inp[{json.dumps(fld)}]" for fld in fp_fields) + " }"
            lines.append(
                f"  state[{rm}][inp[{kf}]] = {{ request: {req_expr}, status: 'COMMITTED', out_cents: inp[{af}] }};"
            )
        elif op == "append_event":
            ln, tmpl = json.dumps(a["log_name"]), a["template"]
            if tmpl == "ledger_transfer":
                lines.append(
                    f"  state[{ln}].push({{ key: inp.idempotency_key, from: inp.from_acct, "
                    "to: inp.to_acct, amount: inp.amount_cents, kind: 'TRANSFER' });"
                )
            elif tmpl == "token_bucket_ok":
                lines.append(
                    f"  state[{ln}].push({{ ts: inp.now_ts_ms, cost: inp.cost_milli, "
                    "decision: 'OK', hold_code: '', tokens_after: state.tokens_milli });"
                )
            else:
                raise ValueError(f"unknown event template: {tmpl}")
        elif op == "write_state_tokens":
            av, cf, nf = json.dumps(a["avail_var"]), json.dumps(a["cost_field"]), json.dumps(a["now_field"])
            tf, lf, acf = (
                json.dumps(a["tokens_field"]),
                json.dumps(a["last_ts_field"]),
                json.dumps(a["accepted_count_field"]),
            )
            lines.append(f"  state[{tf}] = localVars[{av}] - inp[{cf}];")
            lines.append(f"  state[{lf}] = inp[{nf}];")
            lines.append(f"  state[{acf}] = state[{acf}] + 1;")
        elif op == "return_ok":
            mode = a["mode"]
            if mode == "ledger_transfer":
                lines.append(
                    "  return { status: 'OK', hold_code: '', output: {"
                    " settled_cents: inp.amount_cents, replayed: false,"
                    " from_balance: state.balances[inp.from_acct],"
                    " to_balance: state.balances[inp.to_acct] }, state, trace };"
                )
            elif mode == "token_bucket":
                lines.append(
                    "  return { status: 'OK', hold_code: '', output: {"
                    " allowed: true, tokens_after: state.tokens_milli,"
                    " refilled_milli: localVars.avail }, state, trace };"
                )
            else:
                raise ValueError(f"unknown return_ok mode: {mode}")
        else:
            raise ValueError(f"unsupported IR op: {op}")

    lines.append("}")
    lines.append("function runJson(stateJson, inpJson) { return run(JSON.parse(stateJson), parseStrictJson(inpJson)); }")
    lines.append("if (typeof module !== 'undefined') module.exports = { run, parseStrictJson, runJson };")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Generic Code Generator 3: Pure SQLite SQL (JSON1 + Sequential CTEs)
# ---------------------------------------------------------------------------

def _sql_str(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def _sql_norm_bs(expr: str = "inp") -> str:
    """Normalize paired JSON backslashes (\\\\) to \\u005c without changing decoded text.

    Left-to-right non-overlapping replacement of \\\\ -> \\u005c preserves every JSON
    string boundary and every decoded character identically (both \\\\ and \\u005c decode
    to U+005C), while leaving only real odd-backslash \\u0000 escapes eligible for
    pre-decode twin substitution.
    """
    return f"replace({expr}, char(92,92), char(92) || 'u005c')"


def _sql_nul_twins(expr: str = "inp") -> tuple[str, str]:
    """Return twin NUL-free SQL expressions mapping real \\u0000 -> \\u0001 vs \\u0002."""
    norm = _sql_norm_bs(expr)
    inp_1 = f"replace({norm}, char(92) || 'u0000', char(92) || 'u0001')"
    inp_2 = f"replace({norm}, char(92) || 'u0000', char(92) || 'u0002')"
    return inp_1, inp_2


def _sql_field_has_nul(field: str) -> str:
    """Detect decoded U+0000 in inp.<field> before lossy SQLite JSON decoding.

    In RFC 8259 JSON, U+0000 can only appear as \\u0000 preceded by an even number
    of backslashes (raw 0x00 bytes are malformed JSON). Normalizing paired backslashes
    to \\u005c preserves all decoded characters and string boundaries; twin substitutions
    (\\u0001 vs \\u0002) detect real U+0000 with zero sentinel collisions, zero key-name
    collisions, and zero false positives on literal '\\\\u0000' or sibling fields.
    """
    inp_1, inp_2 = _sql_nul_twins()
    return (
        f"(json_type({inp_1}, '$.{field}') = 'text' "
        f"AND json_extract({inp_1}, '$.{field}') != json_extract({inp_2}, '$.{field}'))"
    )


def _sql_fields_equal(left: str, right: str) -> str:
    """NUL-safe decoded JSON field equality across SQLite 3.40.1+ (escape-spelling invariant).

    Normalizing paired backslashes to \\u005c preserves decoded equality across mixed
    escape spellings (e.g. '\\u005c\\u0000', '\\u005C\\u0000', and '\\\\\\u0000'), while
    twin substitutions (\\u0001 and \\u0002) are injective on all strings (including those
    containing literal U+0001 or U+0002).
    """
    inp_1, inp_2 = _sql_nul_twins()
    return (
        f"(json_type({inp_1}, '$.{left}') IS json_type({inp_1}, '$.{right}') "
        f"AND json_extract({inp_1}, '$.{left}') IS json_extract({inp_1}, '$.{right}') "
        f"AND json_extract({inp_2}, '$.{left}') IS json_extract({inp_2}, '$.{right}'))"
    )


def _sql_map_has(map_name: str, key_expr: str) -> str:
    """Exact decoded-key membership check on cur_state.<map_name> via json_each (no dynamic JSON paths)."""
    return (
        f"(json_type(cur_state, '$.{map_name}') = 'object' "
        f"AND EXISTS (SELECT 1 FROM json_each(cur_state, '$.{map_name}') AS e WHERE e.key = ({key_expr})))"
    )


def _sql_map_get(map_name: str, key_expr: str) -> str:
    """Exact decoded-key value lookup on cur_state.<map_name> via json_each (no dynamic JSON paths)."""
    return (
        f"(SELECT e.value FROM json_each(cur_state, '$.{map_name}') AS e "
        f"WHERE json_type(cur_state, '$.{map_name}') = 'object' AND e.key = ({key_expr}) LIMIT 1)"
    )


def _sql_map_set(map_name: str, key_expr: str, val_expr: str) -> str:
    """Set cur_state.<map_name>[key] = val using data-key JSON functions (SQLite 3.40.1+ safe).

    Never interpolates data keys into JSON path strings. Strips any existing entry matching
    the decoded key via json_each/json_group_object before merging json_object(key, val)
    with json_patch so nested objects are replaced cleanly and Unicode-escaped keys never duplicate.
    """
    existing_without_key = (
        "COALESCE(("
        "SELECT json_group_object("
        "e.key, "
        "json(CASE e.type "
        "WHEN 'object' THEN e.value "
        "WHEN 'array' THEN e.value "
        "WHEN 'true' THEN 'true' "
        "WHEN 'false' THEN 'false' "
        "WHEN 'null' THEN 'null' "
        "ELSE json_quote(e.value) END)"
        f") FROM json_each(cur_state, '$.{map_name}') AS e "
        f"WHERE e.key != ({key_expr})"
        "), '{}')"
    )
    return (
        f"json_set(cur_state, '$.{map_name}', "
        f"json(json_patch({existing_without_key}, json_object(({key_expr}), {val_expr}))))"
    )


def emit_sql(packet: dict[str, Any]) -> str:
    """Emit a pure SQLite SQL query operating on table `_tb_cases(case_id, state_json, inp_json)`."""
    cid = packet["meta"]["concept_id"]
    ws_sql = "char(" + ",".join(str(cp) for cp in whitespace_codepoints()) + ")"
    ctes = [
        f"-- Generated from C52 Teach-Back packet: {cid}",
        "WITH s0 AS MATERIALIZED (",
        "  SELECT case_id, state_json AS init_state, state_json AS cur_state, inp_json AS inp,",
        "         0 AS halted, '' AS status, '' AS hold_code, '{}' AS out_json, '{}' AS vars_json",
        "  FROM _tb_cases",
        ")",
    ]
    prev = "s0"
    for s in packet["steps"]:
        cur = f"s{s['order_int']}"
        op = s["op"]
        a = s["args_obj"]
        hc = _sql_str(s["hold_code"])
        rb_state = "init_state" if s["rollback_scope"] == "all" else "cur_state"

        if op == "guard_nonempty_text":
            f = a["field"]
            fail = (
                f"(json_type(inp, '$.{f}') IS NOT 'text' "
                f"OR {_sql_field_has_nul(f)} "
                f"OR trim(json_extract(inp, '$.{f}'), {ws_sql}) = '')"
            )
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_strict_int":
            f, lo, hi = a["field"], int(a["min"]), int(a["max"])
            fail = (
                f"(json_type(inp, '$.{f}') IS NOT 'integer' "
                f"OR json_extract(inp, '$.{f}') < {lo} OR json_extract(inp, '$.{f}') > {hi})"
            )
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_neq_fields":
            lf, rf = a["left"], a["right"]
            fail = _sql_fields_equal(lf, rf)
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_key_exists":
            m, f = a["map"], a["field"]
            key_expr = f"json_extract(inp, '$.{f}')"
            fail = (
                f"(json_type(inp, '$.{f}') IS NOT 'text' "
                f"OR {_sql_field_has_nul(f)} "
                f"OR NOT {_sql_map_has(m, key_expr)})"
            )
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_idempotency":
            rm, kf, fp_fields, of = a["receipt_map"], a["key_field"], a["fp_fields"], a["out_field"]
            key_expr = f"json_extract(inp, '$.{kf}')"
            has_rec = f"(json_type(inp, '$.{kf}') = 'text' AND {_sql_map_has(rm, key_expr)})"
            field_checks = " AND ".join(
                f"(json_type(r.value, '$.request.{fld}') = json_type(inp, '$.{fld}') "
                f"AND json_extract(r.value, '$.request.{fld}') IS json_extract(inp, '$.{fld}'))"
                for fld in fp_fields
            )
            req_match = (
                f"(json_type(inp, '$.{kf}') = 'text' AND json_type(cur_state, '$.{rm}') = 'object' "
                f"AND EXISTS (SELECT 1 FROM json_each(cur_state, '$.{rm}') AS r "
                f"WHERE r.key = ({key_expr}) "
                f"AND r.type = 'object' "
                f"AND json_type(r.value, '$.request') = 'object' "
                f"AND (SELECT count(*) FROM json_each(r.value, '$.request')) = {len(fp_fields)} "
                f"AND {field_checks}))"
            )
            settled_expr = (
                f"(SELECT json_extract(r.value, '$.{of}') FROM json_each(cur_state, '$.{rm}') AS r "
                f"WHERE json_type(cur_state, '$.{rm}') = 'object' AND r.key = ({key_expr}) AND r.type = 'object' LIMIT 1)"
            )
            from_bal = _sql_map_get("balances", "json_extract(inp, '$.from_acct')")
            to_bal = _sql_map_get("balances", "json_extract(inp, '$.to_acct')")
            replay_out = (
                f"json_object('settled_cents', {settled_expr}, "
                f"'replayed', json('true'), "
                f"'from_balance', {from_bal}, "
                f"'to_balance', {to_bal})"
            )
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {has_rec} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {has_rec} AND NOT {req_match} THEN 'HOLD' WHEN {has_rec} THEN 'REPLAY' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {has_rec} AND NOT {req_match} THEN {hc} WHEN {has_rec} THEN '' ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {has_rec} AND NOT {req_match} THEN '{{}}' WHEN {has_rec} THEN {replay_out} ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {has_rec} THEN init_state ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_not_in_set":
            sn, f = a["set_name"], a["field"]
            fail = f"EXISTS (SELECT 1 FROM json_each(cur_state, '$.{sn}') WHERE type = json_type(inp, '$.{f}') AND value = json_extract(inp, '$.{f}'))"
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_ge_map":
            m, kf, af = a["map"], a["key_field"], a["amt_field"]
            bal_expr = _sql_map_get(m, f"json_extract(inp, '$.{kf}')")
            fail = f"({bal_expr} < json_extract(inp, '$.{af}'))"
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_sum_le_input":
            m, kf, af, lf = a["map"], a["key_field"], a["amt_field"], a["limit_field"]
            spent_expr = _sql_map_get(m, f"json_extract(inp, '$.{kf}')")
            fail = f"(COALESCE({spent_expr}, 0) + json_extract(inp, '$.{af}') > json_extract(inp, '$.{lf}'))"
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_le_fields":
            lf, rf = a["left"], a["right"]
            fail = f"(json_extract(inp, '$.{lf}') > json_extract(inp, '$.{rf}'))"
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "guard_ge_state":
            f, sf = a["field"], a["state_field"]
            fail = f"(json_extract(inp, '$.{f}') < json_extract(cur_state, '$.{sf}'))"
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {rb_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "compute_refill_cap":
            nf, rf, cf = a["now_field"], a["rate_field"], a["cap_field"]
            tf, lf, ov = a["tokens_field"], a["last_ts_field"], a["out_var"]
            avail_expr = (
                f"min(json_extract(inp, '$.{cf}'), "
                f"json_extract(cur_state, '$.{tf}') + "
                f"((json_extract(inp, '$.{nf}') - json_extract(cur_state, '$.{lf}')) * json_extract(inp, '$.{rf}')) / 1000)"
            )
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, halted, status, hold_code, out_json, cur_state,
    CASE WHEN halted = 1 THEN vars_json ELSE json_set(vars_json, '$.{ov}', {avail_expr}) END AS vars_json
  FROM {prev}
)"""
        elif op == "guard_rate_or_hold":
            av, cf, nf = a["avail_var"], a["cost_field"], a["now_field"]
            rdf, tf, lf = a["refill_on_deny_field"], a["tokens_field"], a["last_ts_field"]
            hcf, ln = a["held_count_field"], a["log_name"]
            fail = f"(json_extract(vars_json, '$.{av}') < json_extract(inp, '$.{cf}'))"
            is_refill = f"(json_type(inp, '$.{rdf}') = 'true')"
            new_tok = f"CASE WHEN {is_refill} THEN json_extract(vars_json, '$.{av}') ELSE json_extract(cur_state, '$.{tf}') END"
            new_ts = f"CASE WHEN {is_refill} THEN json_extract(inp, '$.{nf}') ELSE json_extract(cur_state, '$.{lf}') END"
            ev = (
                f"json_object('ts', json_extract(inp, '$.{nf}'), 'cost', json_extract(inp, '$.{cf}'), "
                f"'decision', 'HOLD', 'hold_code', {hc}, 'tokens_after', ({new_tok}))"
            )
            updated_state = (
                f"json_set(cur_state, '$.{tf}', ({new_tok}), '$.{lf}', ({new_ts}), "
                f"'$.{hcf}', json_extract(cur_state, '$.{hcf}') + 1, "
                f"'$.{ln}', json_insert(json_extract(cur_state, '$.{ln}'), '$[#]', json({ev})))"
            )
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    CASE WHEN halted = 1 THEN 1 WHEN {fail} THEN 1 ELSE 0 END AS halted,
    CASE WHEN halted = 1 THEN status WHEN {fail} THEN 'HOLD' ELSE status END AS status,
    CASE WHEN halted = 1 THEN hold_code WHEN {fail} THEN {hc} ELSE hold_code END AS hold_code,
    CASE WHEN halted = 1 THEN out_json WHEN {fail} THEN '{{}}' ELSE out_json END AS out_json,
    CASE WHEN halted = 1 THEN cur_state WHEN {fail} THEN {updated_state} ELSE cur_state END AS cur_state
  FROM {prev}
)"""
        elif op == "write_map_delta":
            m, kf, af, sign = a["map"], a["key_field"], a["amt_field"], int(a["sign"])
            key_expr = f"json_extract(inp, '$.{kf}')"
            new_val = f"COALESCE({_sql_map_get(m, key_expr)}, 0) + ({sign} * json_extract(inp, '$.{af}'))"
            updated = _sql_map_set(m, key_expr, new_val)
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json, halted, status, hold_code, out_json,
    CASE WHEN halted = 1 THEN cur_state ELSE {updated} END AS cur_state
  FROM {prev}
)"""
        elif op == "write_receipt":
            rm, kf, fp_fields, af = a["receipt_map"], a["key_field"], a["fp_fields"], a["amt_field"]
            key_expr = f"json_extract(inp, '$.{kf}')"
            req_sql = "json_object(" + ", ".join(f"'{fld}', json_extract(inp, '$.{fld}')" for fld in fp_fields) + ")"
            rec_obj = f"json_object('request', json({req_sql}), 'status', 'COMMITTED', 'out_cents', json_extract(inp, '$.{af}'))"
            updated = _sql_map_set(rm, key_expr, f"json({rec_obj})")
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json, halted, status, hold_code, out_json,
    CASE WHEN halted = 1 THEN cur_state ELSE {updated} END AS cur_state
  FROM {prev}
)"""
        elif op == "append_event":
            ln, tmpl = a["log_name"], a["template"]
            if tmpl == "ledger_transfer":
                ev = (
                    "json_object('key', json_extract(inp, '$.idempotency_key'), "
                    "'from', json_extract(inp, '$.from_acct'), 'to', json_extract(inp, '$.to_acct'), "
                    "'amount', json_extract(inp, '$.amount_cents'), 'kind', 'TRANSFER')"
                )
            elif tmpl == "token_bucket_ok":
                ev = (
                    "json_object('ts', json_extract(inp, '$.now_ts_ms'), 'cost', json_extract(inp, '$.cost_milli'), "
                    "'decision', 'OK', 'hold_code', '', 'tokens_after', json_extract(cur_state, '$.tokens_milli'))"
                )
            else:
                raise ValueError(f"unknown event template: {tmpl}")
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json, halted, status, hold_code, out_json,
    CASE WHEN halted = 1 THEN cur_state ELSE json_set(cur_state, '$.{ln}', json_insert(json_extract(cur_state, '$.{ln}'), '$[#]', json({ev}))) END AS cur_state
  FROM {prev}
)"""
        elif op == "write_state_tokens":
            av, cf, nf = a["avail_var"], a["cost_field"], a["now_field"]
            tf, lf, acf = a["tokens_field"], a["last_ts_field"], a["accepted_count_field"]
            upd = (
                f"json_set(cur_state, '$.{tf}', json_extract(vars_json, '$.{av}') - json_extract(inp, '$.{cf}'), "
                f"'$.{lf}', json_extract(inp, '$.{nf}'), "
                f"'$.{acf}', json_extract(cur_state, '$.{acf}') + 1)"
            )
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json, halted, status, hold_code, out_json,
    CASE WHEN halted = 1 THEN cur_state ELSE {upd} END AS cur_state
  FROM {prev}
)"""
        elif op == "return_ok":
            mode = a["mode"]
            if mode == "ledger_transfer":
                from_bal = _sql_map_get("balances", "json_extract(inp, '$.from_acct')")
                to_bal = _sql_map_get("balances", "json_extract(inp, '$.to_acct')")
                out_expr = (
                    f"json_object('settled_cents', json_extract(inp, '$.amount_cents'), 'replayed', json('false'), "
                    f"'from_balance', {from_bal}, 'to_balance', {to_bal})"
                )
            elif mode == "token_bucket":
                out_expr = (
                    "json_object('allowed', json('true'), 'tokens_after', json_extract(cur_state, '$.tokens_milli'), "
                    "'refilled_milli', json_extract(vars_json, '$.avail'))"
                )
            else:
                raise ValueError(f"unknown return_ok mode: {mode}")
            body = f"""{cur} AS (
  SELECT case_id, init_state, inp, vars_json,
    1 AS halted,
    CASE WHEN halted = 1 THEN status ELSE 'OK' END AS status,
    CASE WHEN halted = 1 THEN hold_code ELSE '' END AS hold_code,
    CASE WHEN halted = 1 THEN out_json ELSE {out_expr} END AS out_json,
    cur_state
  FROM {prev}
)"""
        else:
            raise ValueError(f"unsupported IR op: {op}")

        ctes.append(", " + body.replace(f"{cur} AS (", f"{cur} AS MATERIALIZED (", 1))
        prev = cur

    ctes.append(f"SELECT case_id, status, hold_code, out_json, cur_state FROM {prev} ORDER BY case_id;")
    return "\n".join(ctes) + "\n"


# ---------------------------------------------------------------------------
# Batch Execution Across All Three Compiled Languages
# ---------------------------------------------------------------------------

def _norm_result(res: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": res["status"],
        "hold_code": res["hold_code"],
        "output": res["output"],
        "state": res["state"],
    }


def run_python_batch(packet: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    src = emit_python(packet)
    ns: dict[str, Any] = {}
    exec(compile(src, f"<tb:{packet['concept_id']}:py>", "exec"), ns)
    fn = ns["run"]
    out: dict[str, dict[str, Any]] = {}
    for c in cases:
        res = fn(c["state_before"], c["input"])
        out[c["case_id"]] = _norm_result(res)
    return out


def run_js_batch(packet: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    src = emit_js(packet)
    harness = (
        src
        + "\nconst fs = require('fs');\n"
        + "const items = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));\n"
        + "const out = {};\n"
        + "for (const c of items) {\n"
        + "  const r = run(c.state_before, parseStrictJson(c.input_json));\n"
        + "  out[c.case_id] = { status: r.status, hold_code: r.hold_code, output: r.output, state: r.state };\n"
        + "}\n"
        + "process.stdout.write(JSON.stringify(out));\n"
    )
    payload = [
        {
            "case_id": c["case_id"],
            "state_before": c["state_before"],
            "input_json": json.dumps(c["input"]),
        }
        for c in cases
    ]
    with tempfile.TemporaryDirectory(prefix="tb_js_") as td:
        js_path = Path(td) / "runner.js"
        in_path = Path(td) / "cases.json"
        js_path.write_text(harness, encoding="utf-8", newline="\n")
        in_path.write_text(json.dumps(payload), encoding="utf-8", newline="\n")
        proc = subprocess.run(
            ["node", str(js_path), str(in_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"node execution failed ({proc.returncode}): {proc.stderr}")
        return json.loads(proc.stdout)


def run_sql_batch(packet: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    sql = emit_sql(packet)
    con = sqlite3.connect(":memory:")
    try:
        con.execute("CREATE TABLE _tb_cases (case_id TEXT PRIMARY KEY, state_json TEXT, inp_json TEXT)")
        con.executemany(
            "INSERT INTO _tb_cases (case_id, state_json, inp_json) VALUES (?, ?, ?)",
            [(c["case_id"], json.dumps(c["state_before"]), json.dumps(c["input"])) for c in cases],
        )
        rows = con.execute(sql).fetchall()
    finally:
        con.close()
    out: dict[str, dict[str, Any]] = {}
    for case_id, status, hold_code, out_json, state_json in rows:
        out[case_id] = {
            "status": status,
            "hold_code": hold_code,
            "output": json.loads(out_json),
            "state": json.loads(state_json),
        }
    return out


def packet_cases_parsed(packet: dict[str, Any]) -> list[dict[str, Any]]:
    parsed = []
    for r in packet["cases"]:
        parsed.append(
            {
                "case_id": r["case_id"],
                "split": r["split"],
                "title": r["title"],
                "input": json.loads(r["input_json"]),
                "state_before": json.loads(r["state_before_json"]),
                "expected_status": r["expected_status"],
                "expected_hold_code": r["expected_hold_code"],
                "expected_output": json.loads(r["expected_output_json"]),
                "expected_state_after": json.loads(r["expected_state_after_json"]),
                "trap_tag": r["trap_tag"],
                "why_tricky": r["why_tricky"],
            }
        )
    return parsed


def verify_packet_parity(packet: dict[str, Any]) -> dict[str, Any]:
    cases = packet_cases_parsed(packet)
    py_res = run_python_batch(packet, cases)
    js_res = run_js_batch(packet, cases)
    sql_res = run_sql_batch(packet, cases)

    mismatches = []
    for c in cases:
        cid = c["case_id"]
        exp = {
            "status": c["expected_status"],
            "hold_code": c["expected_hold_code"],
            "output": c["expected_output"],
            "state": c["expected_state_after"],
        }
        for lang, res_map in (("python", py_res), ("js", js_res), ("sql", sql_res)):
            got = res_map[cid]
            if canonical_json(got) != canonical_json(exp):
                mismatches.append({"case_id": cid, "lang": lang, "expected": exp, "got": got})
        if canonical_json(py_res[cid]) != canonical_json(js_res[cid]) or canonical_json(py_res[cid]) != canonical_json(sql_res[cid]):
            mismatches.append({"case_id": cid, "lang": "cross_lang", "py": py_res[cid], "js": js_res[cid], "sql": sql_res[cid]})
    return {
        "concept_id": packet["concept_id"],
        "n_cases": len(cases),
        "mismatches": mismatches,
        "ok": len(mismatches) == 0,
    }


def exhaustive_grid(concept_id: str) -> list[dict[str, Any]]:
    """Generate deterministic exhaustive finite-state grid cases (>=2,592 per concept)."""
    cases: list[dict[str, Any]] = []
    idx = 0
    if concept_id == "ledger_transfer":
        balances_a = [0, 100, 500]
        amounts = [0, 50, 100, 300]  # includes invalid 0
        limits = [0, 150, 500]
        spents = [0, 100, 200]
        frozens = [[], ["A"], ["B"]]
        key_modes = ["fresh", "replay", "conflict", "blank"]
        # 3 * 4 * 3 * 3 * 3 * 4 = 1,296 x 2 (to_acct B vs A/Z) = 2,592 states
        for bal_a in balances_a:
            for amt in amounts:
                for lim in limits:
                    for sp in spents:
                        for frz in frozens:
                            for km in key_modes:
                                for to_acct in ("B", "A"):
                                    idx += 1
                                    receipts = {}
                                    key = f"g{idx}"
                                    if km == "blank":
                                        key = "\t" if idx % 2 == 0 else " "
                                    elif km == "replay":
                                        receipts[key] = {
                                            "request": {"from_acct": "A", "to_acct": to_acct, "amount_cents": amt},
                                            "status": "COMMITTED",
                                            "out_cents": amt,
                                        }
                                    elif km == "conflict":
                                        receipts[key] = {
                                            "request": {"from_acct": "A", "to_acct": to_acct, "amount_cents": amt + 1},
                                            "status": "COMMITTED",
                                            "out_cents": amt + 1,
                                        }
                                    cases.append(
                                        {
                                            "case_id": f"G-LT-{idx:04d}",
                                            "input": {
                                                "from_acct": "A",
                                                "to_acct": to_acct,
                                                "amount_cents": amt,
                                                "idempotency_key": key,
                                                "daily_limit_cents": lim,
                                            },
                                            "state_before": {
                                                "balances": {"A": bal_a, "B": 200},
                                                "frozen": list(frz),
                                                "daily_spent": {"A": sp, "B": 0},
                                                "receipts": receipts,
                                                "journal": [],
                                            },
                                        }
                                    )
    elif concept_id == "token_bucket":
        tokens_vals = [0, 250, 1000]
        now_vals = [900, 1000, 1003, 1500, 5000]  # includes regression 900, fractional 1003, cap 5000
        cost_vals = [0, 100, 500, 1200]  # includes invalid 0 and >cap 1200
        cap_vals = [500, 1000]
        rate_vals = [0, 333, 1000]
        deny_flags = [False, True]
        # 3 * 5 * 4 * 2 * 3 * 2 = 720; expand tokens & now slightly to 2,592
        tokens_vals = [0, 250, 500, 1000]
        now_vals = [900, 1000, 1003, 1250, 1500, 5000]
        rate_vals = [0, 333, 1000]
        cap_vals = [500, 1000, 2000]
        # 4 * 6 * 4 * 3 * 3 * 2 = 1,728; add 3 cost variants -> 4*6*4*3*3*3? Keep 2,592 exact:
        # 4 tokens * 6 now * 4 cost * 3 cap * 3 rate * 2 deny = 1,728; use 6 tokens * 6 now * 4 cost * 3 cap * 3 rate * 2? No: 2,592 = 6 * 6 * 4 * 3 * 3 * 2 / 2 -> 6 * 6 * 3 * 4 * 3 * 2 = 2592!
        tokens_vals = [0, 100, 250, 500, 750, 1000]
        now_vals = [900, 1000, 1002, 1333, 1500, 5000]
        cost_vals = [0, 250, 750, 1500]
        cap_vals = [500, 1000, 2000]
        rate_vals = [0, 333, 1000]
        deny_flags = [False, True]
        # 6 * 6 * 4 * 3 * 3 * 2 = 2,592 states!
        for tok in tokens_vals:
            for now in now_vals:
                for cost in cost_vals:
                    for cap in cap_vals:
                        for rate in rate_vals:
                            for rod in deny_flags:
                                idx += 1
                                cases.append(
                                    {
                                        "case_id": f"G-TB-{idx:04d}",
                                        "input": {
                                            "now_ts_ms": now,
                                            "cost_milli": cost,
                                            "capacity_milli": cap,
                                            "refill_per_sec_milli": rate,
                                            "refill_on_deny": rod,
                                        },
                                        "state_before": {
                                            "tokens_milli": tok,
                                            "last_ts_ms": 1000,
                                            "accepted_count": 0,
                                            "held_count": 0,
                                            "audit_log": [],
                                        },
                                    }
                                )
    else:
        raise ValueError(f"no grid generator for {concept_id}")
    return cases


def verify_grid_parity(packet: dict[str, Any]) -> dict[str, Any]:
    cases = exhaustive_grid(packet["concept_id"])
    py_res = run_python_batch(packet, cases)
    js_res = run_js_batch(packet, cases)
    sql_res = run_sql_batch(packet, cases)
    mismatches = []
    status_counts: dict[str, int] = {}
    for c in cases:
        cid = c["case_id"]
        st = py_res[cid]["status"] + (":" + py_res[cid]["hold_code"] if py_res[cid]["hold_code"] else "")
        status_counts[st] = status_counts.get(st, 0) + 1
        p_j = canonical_json(py_res[cid])
        if p_j != canonical_json(js_res[cid]) or p_j != canonical_json(sql_res[cid]):
            mismatches.append({"case_id": cid, "py": py_res[cid], "js": js_res[cid], "sql": sql_res[cid]})
    return {
        "concept_id": packet["concept_id"],
        "n_states": len(cases),
        "n_executions": len(cases) * 3,
        "status_counts": status_counts,
        "mismatches": mismatches,
        "ok": len(mismatches) == 0,
    }


# ---------------------------------------------------------------------------
# Blinded Quiz Packet Renderer (3 Word Registers x 2 Learner Settings)
# ---------------------------------------------------------------------------

def render_quiz_packet(
    packet: dict[str, Any],
    register: str,
    with_learner: bool = False,
    case_ids: list[str] | None = None,
) -> dict[str, Any]:
    if register not in REGISTERS:
        raise ValueError(f"unknown register: {register}")
    col_map = {
        "core_only": "core_text",
        "high_verbose": "high_verbose",
        "high_contract": "high_contract",
    }
    col = col_map[register]
    steps_rendered = [
        {"order": s["order_int"], "step_id": s["step_id"], "text": s[col]}
        for s in packet["steps"]
    ]
    selected = packet["cases"]
    if case_ids is not None:
        wanted = set(case_ids)
        selected = [c for c in selected if c["case_id"] in wanted]
    blind_cases = [
        {
            "case_id": c["case_id"],
            "input": json.loads(c["input_json"]),
            "state_before": json.loads(c["state_before_json"]),
        }
        for c in selected
    ]
    out: dict[str, Any] = {
        "concept_id": packet["meta"]["concept_id"],
        "title": packet["meta"]["title"],
        "register": register,
        "with_learner": bool(with_learner),
        "steps": steps_rendered,
        "cases": blind_cases,
    }
    if register == "high_contract":
        out["holds"] = [
            {
                "hold_code": h["hold_code"],
                "priority": int(h["priority"]),
                "rollback_required": h["rollback_required"],
                "state_effect": h["state_effect"],
            }
            for h in packet["holds"]
        ]
        out["effects"] = [
            {
                "step_id": e["step_id"],
                "target_store": e["target_store"],
                "when_runs": e["when_runs"],
                "rolled_back_on_hold": e["rolled_back_on_hold"],
            }
            for e in packet["effects"]
        ]
    elif register == "high_verbose":
        out["notes"] = packet["meta"]["summary"]
    if with_learner:
        out["learner_package"] = [
            {"card_id": c["card_id"], "kind": c["kind"], "title": c["title"], "body": c["body"]}
            for c in packet["learner"]
        ]
    return out
