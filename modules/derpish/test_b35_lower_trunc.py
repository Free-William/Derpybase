# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""B35 / C53: lower.py must resolve @ctx field names without truncating them, and every
lowered shipped pack program (77 across 18 packs) must agree row-by-row with Python's
checked interpreter on metal (both the exact lowered-tree lane evaluator and, when a C
compiler + numpy are installed, compiled C via to_c.CWriter)."""
import ast
import datetime as dt
import os
import shutil
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
METAL_DIR = os.path.join(HERE, "findings", "metal")
FINDINGS_DIR = os.path.join(HERE, "findings")
for _p in (HERE, FINDINGS_DIR, METAL_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bits  # noqa: E402
import derpish as dl  # noqa: E402
import lower  # noqa: E402
import to_c  # noqa: E402

I32_MIN = -(1 << 31)
I32_MAX = (1 << 31) - 1


def _all_packs():
    packs_dir = os.path.join(HERE, "packs")
    return sorted(
        os.path.join(packs_dir, d)
        for d in os.listdir(packs_dir)
        if os.path.isdir(os.path.join(packs_dir, d))
    )


def _i32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x & 0x80000000 else x


def _civil_ym(z):
    """Exact mirror of backends.csv civil_ym for day -> (year, month 1..12)."""
    z = z + 719468
    era = (z if z >= 0 else z - 146096) // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    m = mp + (3 if mp < 10 else -9)
    y += 1 if m <= 2 else 0
    return y, m


def eval_lowered_metal(prog, rows):
    """Exact 32-bit lane + bit-plane evaluator of a lowered lower.Program tree (zero native deps).
    Mirrors to_c.py's primitive semantics directly on prog.encode(rows) and prog.decode(...)."""
    enc = prog.encode(rows)
    n = len(rows)
    all_mask = (1 << n) - 1
    in_vals = {c: enc[c][0] for c in prog.inputs}
    in_valid = {
        c: sum((1 << i) for i, ok in enumerate(enc[c][1]) if ok)
        for c in prog.inputs
    }
    in_missing = {
        c: sum((1 << i) for i, (v, ok) in enumerate(zip(enc[c][0], enc[c][1])) if not ok and v == 0)
        for c in prog.inputs
    }
    step_yes, step_known, step_val = {}, {}, {}

    def as_lanes(v):
        return v if isinstance(v, list) else [v] * n

    def eval_leaf(leaf):
        if leaf is None:
            return 0
        tag = leaf[0]
        if tag == "const":
            return leaf[1]
        if tag == "list":
            return leaf[1]
        if tag == "all":
            return all_mask
        if tag == "input":
            return list(in_vals[leaf[1]])
        if tag == "valid":
            return in_valid[leaf[1]]
        if tag == "missing":
            return in_missing[leaf[1]]
        if tag == "lane":
            return list(step_val[leaf[1]])
        if tag == "known":
            return step_known[leaf[1]]
        if tag == "yes":
            return step_yes[leaf[1]]
        if tag == "tree":
            return eval_ast(leaf[1], leaf[2])
        raise ValueError("unknown leaf: %r" % (leaf,))

    def eval_ast(node, leaves):
        if isinstance(node, ast.Name):
            if node.id == "all":
                return all_mask
            return eval_leaf(leaves[node.id])
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return (~eval_ast(node.operand, leaves)) & all_mask
        if isinstance(node, ast.BinOp):
            a = eval_ast(node.left, leaves)
            b = eval_ast(node.right, leaves)
            if isinstance(node.op, ast.BitAnd):
                return a & b
            if isinstance(node.op, ast.BitOr):
                return a | b
            raise ValueError("unsupported op: %r" % (node.op,))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = node.func.id
            args = [eval_ast(a, leaves) for a in node.args]
            if fn == "cmp_eq":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if la[i] == lb[i])
            if fn == "cmp_ge":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if la[i] >= lb[i])
            if fn == "cmp_gt":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if la[i] > lb[i])
            if fn == "cmp_le":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if la[i] <= lb[i])
            if fn == "cmp_lt":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if la[i] < lb[i])
            if fn == "member":
                la, pool = as_lanes(args[0]), set(args[1])
                return sum((1 << i) for i in range(n) if la[i] in pool)
            if fn == "blank":
                la = as_lanes(args[0])
                return sum((1 << i) for i in range(n) if la[i] <= lower.Words.BLANK)
            if fn == "add":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return [_i32(la[i] + lb[i]) for i in range(n)]
            if fn == "sub":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return [_i32(la[i] - lb[i]) for i in range(n)]
            if fn == "mul":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return [_i32(la[i] * lb[i]) for i in range(n)]
            if fn == "div":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return [la[i] // lb[i] if lb[i] != 0 else 0 for i in range(n)]
            if fn == "fits_add":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if I32_MIN <= la[i] + lb[i] <= I32_MAX)
            if fn == "fits_sub":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if I32_MIN <= la[i] - lb[i] <= I32_MAX)
            if fn == "fits_mul":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n) if I32_MIN <= la[i] * lb[i] <= I32_MAX)
            if fn == "fits_div":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return sum((1 << i) for i in range(n)
                           if lb[i] != 0 and la[i] % lb[i] == 0 and I32_MIN <= la[i] // lb[i] <= I32_MAX)
            if fn == "min":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return [la[i] if la[i] < lb[i] else lb[i] for i in range(n)]
            if fn == "max":
                la, lb = as_lanes(args[0]), as_lanes(args[1])
                return [la[i] if la[i] > lb[i] else lb[i] for i in range(n)]
            if fn == "select":
                mask, la, lb = args[0], as_lanes(args[1]), as_lanes(args[2])
                return [la[i] if (mask >> i) & 1 else lb[i] for i in range(n)]
            if fn == "day_week":
                la = as_lanes(args[0])
                return [la[i] - ((la[i] + 3) % 7) for i in range(n)]
            if fn == "day_month":
                la = as_lanes(args[0])
                out = []
                for x in la:
                    y, m = _civil_ym(x)
                    out.append(y * 12 + m - 1)
                return out
            if fn == "day_quarter":
                la = as_lanes(args[0])
                out = []
                for x in la:
                    y, m = _civil_ym(x)
                    out.append(y * 4 + (m - 1) // 3)
                return out
            if fn == "day_year":
                la = as_lanes(args[0])
                return [_civil_ym(x)[0] for x in la]
        raise ValueError("unsupported AST: %s" % ast.dump(node))

    for st in prog.steps:
        nm = st["name"]
        if st["word"] == "field":
            step_known[nm] = in_valid[st["col"]]
            step_val[nm] = list(in_vals[st["col"]])
            continue
        leaves = st["leaves"]
        step_known[nm] = eval_ast(st["known"], leaves)
        if st["kind"] == "bits":
            step_yes[nm] = eval_ast(st["yes"], leaves)
        else:
            step_val[nm] = as_lanes(eval_ast(st["value"], leaves))

    ans_step = next(s for s in prog.steps if s["name"] == prog.answer)
    kind = ans_step["kind"]
    ys = step_yes.get(prog.answer, 0)
    ks = step_known[prog.answer]
    vs = step_val.get(prog.answer, [0] * n)
    return [prog.decode(kind, (ys >> i) & 1, (ks >> i) & 1, vs[i]) for i in range(n)]


def sample_rows_for_program(T, prog_name, scope, arg):
    """Build deterministic domain test rows from the program's own steps and @ctx definitions
    (independent of lower.Program.inputs so column-name bugs cannot hide)."""
    steps = T.steps[(prog_name, scope)]
    field_cols = []
    step_to_col = {}
    uses_days = False
    uses_numbers = False
    uses_text = False
    col_hints = {}   # col -> set of sample values

    def add_hint(col, val):
        col_hints.setdefault(col, []).append(val)

    for st in steps:
        args = st["args"].split("|") if st["args"] else []
        w = st["word"]
        if w in ("field", "whole number field") and len(args) == 2:
            if w == "whole number field":
                add_hint(args[1][1:-1], 1)
            fk = dl.arg_kind(args[1])
            if fk == "text":
                col = args[1][1:-1]
            elif fk == "ctx":
                col = dl.ctx_value(T.ctx(args[1][1:], scope))
            else:
                continue
            if col not in field_cols:
                field_cols.append(col)
            step_to_col[st["name"]] = col
        if w in ("day before", "week of", "month of", "quarter of", "year of"):
            uses_days = True
            for a in args:
                if a in step_to_col:
                    add_hint(step_to_col[a], dt.date(2024, 1, 15))
                    add_hint(step_to_col[a], dt.date(2024, 2, 29))
        if w in ("plus", "minus", "times", "divided by", "out of", "at least", "smaller of", "larger of"):
            uses_numbers = True
        if w == "is empty":
            uses_text = True
        # Collect concrete literals / @ctx targets compared against inputs
        resolved = []
        for a in args:
            k = dl.arg_kind(a)
            if k == "text":
                resolved.append(a[1:-1])
            elif k == "number":
                resolved.append(int(a))
            elif k == "ctx":
                v = dl.ctx_value(T.ctx(a[1:], scope))
                if isinstance(v, list):
                    resolved.extend(v)
                else:
                    resolved.append(v)
        for a in args:
            target_col = step_to_col.get(a, arg if a == arg else None)
            if target_col is None:
                continue
            for rv in resolved:
                if isinstance(rv, (int, str, dt.date)) and not isinstance(rv, bool):
                    add_hint(target_col, rv)

    def domain_pool(col):
        hints = [v for v in col_hints.get(col, []) if v is not None]
        if any(isinstance(v, dt.date) for v in hints) or uses_days:
            vals = [dt.date(2024, 1, 15), dt.date(2024, 2, 29), dt.date(1970, 1, 1), None]
        elif any(isinstance(v, str) for v in hints) or uses_text:
            vals = list(dict.fromkeys(hints + ["", " ", "other-value"])) + [None]
        elif any(isinstance(v, int) for v in hints) or uses_numbers:
            vals = list(dict.fromkeys(hints + [0, 1, 3, 6, 10, 50, 300, -1])) + [None]
        else:
            vals = ["alpha", "beta", "", None]
        return vals

    if not field_cols:
        # Scalar-input program (uses arg directly)
        return domain_pool(arg)

    pools = {c: domain_pool(c) for c in field_cols}
    n_rows = max(len(v) for v in pools.values())
    rows = []
    for i in range(n_rows):
        rows.append({c: pools[c][i % len(pools[c])] for c in field_cols})
    # Also include an all-None row and a mixed-missing row
    rows.append({c: None for c in field_cols})
    return rows


def _can_run_c():
    try:
        import metal  # noqa: F401
    except ImportError:
        return False
    return bool(shutil.which("clang") or shutil.which("gcc"))


def _interp_answer(T, prog_name, scope, arg, row):
    """Python's checked interpreter reference answer (missing/None and Held map to 'held', matching fuzz.answer)."""
    try:
        v = dl.run(T, prog_name, scope, {arg: row})
    except (TypeError, KeyError, AttributeError, ValueError, OverflowError):
        return "held"
    return "held" if isinstance(v, dl.Held) or v is None else v


def check_all_lowered_programs(run_c=None):
    """Lower every lowerable shipped pack program across all 18 packs and diff metal vs Python interpreter."""
    T = dl.Language(packs=_all_packs())
    use_c = _can_run_c() if run_c is None else run_c
    metal_mod = None
    cc = None
    if use_c:
        import metal as metal_mod
        cc = "clang" if shutil.which("clang") else "gcc"

    lowered = []
    diffs = []
    for (prog_name, scope), p in sorted(T.programs.items()):
        takes = p["takes"].split("|") if p["takes"] else []
        arg = takes[0] if takes else "row"
        try:
            lp = lower.Program(T, prog_name, scope, arg)
        except (NotImplementedError, KeyError, TypeError, ValueError):
            continue
        lowered.append((prog_name, scope, arg, lp))
        rows = sample_rows_for_program(T, prog_name, scope, arg)
        want = [_interp_answer(T, prog_name, scope, arg, r) for r in rows]
        got_tree = eval_lowered_metal(lp, rows)
        for idx, (g, w) in enumerate(zip(got_tree, want)):
            if g != w or type(g) is not type(w):
                diffs.append((scope, prog_name, "metal-tree", idx, rows[idx], g, w))
                break
        if use_c:
            src = to_c.CWriter(lp, "derpish").source()
            lib, d = metal_mod.build(src, metal_mod.slug(prog_name), cc=cc, flags=("-O1",))
            try:
                yes, known, val, _ = metal_mod.run_c(lib.derpish, lp, rows)
                kind = next(s["kind"] for s in lp.steps if s["name"] == lp.answer)
                got_c = [
                    lp.decode(kind, metal_mod.bit(yes, i), metal_mod.bit(known, i), int(val[i]))
                    for i in range(len(rows))
                ]
            finally:
                shutil.rmtree(d, ignore_errors=True)
            for idx, (g, w) in enumerate(zip(got_c, want)):
                if g != w or type(g) is not type(w):
                    diffs.append((scope, prog_name, "c", idx, rows[idx], g, w))
                    break
    return lowered, diffs


class LowerFieldTruncationTest(unittest.TestCase):
    def test_ctx_field_names_are_resolved_not_truncated(self):
        T = dl.Language(packs=_all_packs())
        cases = [
            ("counts as cover", "healthcare/east calder/eligibility", "it", ["status"]),
            ("is high risk", "healthcare/population health", "year", ["risk_tier"]),
            ("is frail", "healthcare/population health", "year", ["hfrs_band"]),
            ("came through the er", "healthcare/population health", "stay", ["via_ed"]),
            ("could have been prevented", "healthcare/population health", "stay", ["pqi"]),
            ("is a hospital stay", "healthcare/gearwell/stays", "stay", ["clm_type_cd"]),
            ("is a nursing home stay", "healthcare/gearwell/stays", "stay", ["clm_type_cd"]),
            ("moved to another hospital", "healthcare/gearwell/stays", "stay", ["bene_ptnt_stus_cd"]),
            ("went on to a nursing home", "healthcare/gearwell/stays", "stay", ["bene_ptnt_stus_cd"]),
            ("is ended", "healthcare/gearwell/roster", "it", ["maintenance_type"]),
            ("is the picked one", "studio/suite", "row", ["{f}"]),
            ("next level of", "studio/suite", "row", ["{n}"]),
            ("slice of", "tables", "row", ["kind"]),
        ]
        for prog_name, scope, arg, expected_inputs in cases:
            lp = lower.Program(T, prog_name, scope, arg)
            self.assertEqual(lp.inputs, expected_inputs, "%s :: %s" % (scope, prog_name))

    def test_dynamic_or_unset_field_names_are_refused(self):
        T = dl.Language()
        key = ("dyn field", "test")
        T.programs[key] = {"program": "dyn field", "scope": "test", "takes": "row", "gives": "v"}
        T.steps[key] = [
            {"name": "k", "word": "field", "args": 'row|"col"'},
            {"name": "v", "word": "field", "args": "row|k"},
        ]
        with self.assertRaises(NotImplementedError):
            lower.Program(T, "dyn field", "test", "row")

        key2 = ("unset ctx field", "test")
        T.programs[key2] = {"program": "unset ctx field", "scope": "test", "takes": "row", "gives": "v"}
        T.steps[key2] = [{"name": "v", "word": "field", "args": "row|@missing field"}]
        with self.assertRaises(NotImplementedError):
            lower.Program(T, "unset ctx field", "test", "row")

    def test_all_lowered_pack_programs_match_interpreter(self):
        lowered, diffs = check_all_lowered_programs()
        self.assertEqual(len(lowered), 77, "expected 77 lowerable pack programs across 18 packs")
        self.assertEqual(diffs, [], "metal vs interpreter diffs: %r" % (diffs[:5],))


if __name__ == "__main__":
    unittest.main()
