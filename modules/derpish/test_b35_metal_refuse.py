# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""B35 / C53: ONNX (to_onnx.py) and WGSL (to_wgsl.py) must refuse by name with
NotImplementedError any program they cannot lower exactly — never emit invalid
code, never return a silent wrong answer, and never crash with ValueError/KeyError."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
METAL_DIR = os.path.join(HERE, "findings", "metal")
FINDINGS_DIR = os.path.join(HERE, "findings")
for _p in (HERE, FINDINGS_DIR, METAL_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import derpish as dl  # noqa: E402
import lower  # noqa: E402
import to_onnx  # noqa: E402
import to_wgsl  # noqa: E402


def _all_packs():
    packs_dir = os.path.join(HERE, "packs")
    return sorted(
        os.path.join(packs_dir, d)
        for d in os.listdir(packs_dir)
        if os.path.isdir(os.path.join(packs_dir, d))
    )


def _install(T, name, steps, gives, takes="row"):
    key = (name, "test/refuse")
    T.programs[key] = {"program": name, "scope": "test/refuse", "takes": takes, "gives": gives}
    T.steps[key] = [dict(s, program=name, scope="test/refuse", step=str(i)) for i, s in enumerate(steps, 1)]
    return lower.Program(T, name, "test/refuse", takes.split("|")[0] if takes else "row")


class MetalRefuseByNameTest(unittest.TestCase):
    def test_all_68_pack_programs_either_lower_cleanly_or_refuse_by_name(self):
        T = dl.Language(packs=_all_packs())
        lowered_count = 0
        for (prog_name, scope), p in sorted(T.programs.items()):
            arg = p["takes"].split("|")[0] if p["takes"] else "row"
            try:
                lp = lower.Program(T, prog_name, scope, arg)
            except (NotImplementedError, KeyError, TypeError, ValueError):
                continue
            lowered_count += 1
            # WGSL: all 3 variants must either emit valid WGSL or raise named NotImplementedError
            for variant in to_wgsl.VARIANTS:
                try:
                    src = to_wgsl.WGSLWriter(lp, variant).source()
                    self.assertIn("fn main(", src)
                    self.assertNotIn("-2147483648i", src)
                    self.assertNotIn("select(0u, 1u, )", src)
                except NotImplementedError as e:
                    msg = str(e)
                    self.assertIn("WGSL", msg, "WGSL refusal must name backend: %r" % msg)
                    self.assertIn(variant, msg, "WGSL refusal must name variant: %r" % msg)
                except Exception as e:
                    self.fail("WGSL (%s) crashed with %s on %s::%s: %s" % (variant, type(e).__name__, scope, prog_name, e))

            # ONNX: must either emit valid ONNX bytes or raise named NotImplementedError
            try:
                ir = to_onnx.TensorGraphBuilder(lp, prog_name).build_ir()
                raw = to_onnx.ir_to_onnx_bytes(ir)
                self.assertTrue(len(raw) > 0)
            except NotImplementedError as e:
                msg = str(e)
                self.assertIn("ONNX", msg, "ONNX refusal must name backend: %r" % msg)
                self.assertIn(prog_name, msg, "ONNX refusal must name program: %r" % msg)
            except Exception as e:
                self.fail("ONNX crashed with %s on %s::%s: %s" % (type(e).__name__, scope, prog_name, e))

        self.assertEqual(lowered_count, 68)

    def test_onnx_refuses_zero_inputs_out_of_int8_constants_and_missing_leaves(self):
        T = dl.Language(packs=_all_packs())

        # 1. Zero-input program (previously emitted invalid ONNX referencing nonexistent valid_0)
        lp_zero = _install(T, "zero_in", [{"name": "a", "word": "always", "args": ""}], "a", takes="")
        with self.assertRaises(NotImplementedError) as cm:
            to_onnx.TensorGraphBuilder(lp_zero, "zero_in").build_ir()
        self.assertIn("ONNX", str(cm.exception))
        self.assertIn("zero_in", str(cm.exception))

        # 2. Constant outside int8 [-128, 127] (previously silently compared int8 input against 300)
        lp_big = _install(T, "big_const", [
            {"name": "x", "word": "field", "args": 'row|"x"'},
            {"name": "a", "word": "at least", "args": "x|300"},
        ], "a")
        with self.assertRaises(NotImplementedError) as cm:
            to_onnx.TensorGraphBuilder(lp_big, "big_const").build_ir()
        self.assertIn("ONNX", str(cm.exception))
        self.assertIn("300", str(cm.exception))

        # 3. Missing leaf (flagship is risky — previously crashed with raw ValueError)
        lp_risk = lower.Program(T, "is risky", "games/river bank", "place")
        with self.assertRaises(NotImplementedError) as cm:
            to_onnx.TensorGraphBuilder(lp_risk, "is risky").build_ir()
        self.assertIn("ONNX", str(cm.exception))
        self.assertIn("missing", str(cm.exception))

        # 4. Unsupported primitive fits_add (flagship action roll)
        lp_roll = lower.Program(T, "action roll", "games/ironsworn", "roll")
        with self.assertRaises(NotImplementedError) as cm:
            to_onnx.TensorGraphBuilder(lp_roll, "action roll").build_ir()
        self.assertIn("ONNX", str(cm.exception))
        self.assertIn("fits_add", str(cm.exception))

    def test_wgsl_refuses_int32_min_empty_member_zero_inputs_and_unsupported_ops(self):
        T = dl.Language(packs=_all_packs())

        # 1. INT32_MIN (-2147483648) would emit invalid WGSL literal -2147483648i
        lp_min = _install(T, "int32_min", [
            {"name": "x", "word": "field", "args": 'row|"x"'},
            {"name": "a", "word": "at least", "args": "x|-2147483648"},
        ], "a")
        for variant in to_wgsl.VARIANTS:
            with self.assertRaises(NotImplementedError) as cm:
                to_wgsl.WGSLWriter(lp_min, variant).source()
            self.assertIn("WGSL", str(cm.exception))
            self.assertIn("-2147483648", str(cm.exception))

        # 2. Empty member list [] would emit broken WGSL select(0u, 1u, )
        lp_mem = _install(T, "empty_mem", [
            {"name": "x", "word": "field", "args": 'row|"x"'},
            {"name": "a", "word": "is", "args": 'x|"ok"'},
        ], "a")
        lp_mem.steps[-1]["leaves"]["x2"] = ("list", [])
        lp_mem.steps[-1]["yes"] = lower.parse("member(x1; x2)")
        for variant in to_wgsl.VARIANTS:
            with self.assertRaises(NotImplementedError) as cm:
                to_wgsl.WGSLWriter(lp_mem, variant).source()
            self.assertIn("WGSL", str(cm.exception))
            self.assertIn("member", str(cm.exception))

        # 3. Zero-input program
        lp_zero = _install(T, "zero_in_wgsl", [{"name": "a", "word": "always", "args": ""}], "a", takes="")
        for variant in to_wgsl.VARIANTS:
            with self.assertRaises(NotImplementedError) as cm:
                to_wgsl.WGSLWriter(lp_zero, variant).source()
            self.assertIn("WGSL", str(cm.exception))

        # 4. Inline ast.Constant (day before = sub(x1; 1))
        T.context["test/refuse", "cutoff"] = {"kind": "day", "value": "2024-02-29"}
        lp_day = _install(T, "day_prev", [
            {"name": "d", "word": "field", "args": 'row|"d"'},
            {"name": "a", "word": "day before", "args": "d"},
        ], "a")
        for variant in to_wgsl.VARIANTS:
            with self.assertRaises(NotImplementedError) as cm:
                to_wgsl.WGSLWriter(lp_day, variant).source()
            self.assertIn("WGSL", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
