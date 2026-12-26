# SPDX-License-Identifier: Apache-2.0
import unittest
from unittest.mock import mock_open, patch
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import compile as cp
import derpish as dl


class Rounding(unittest.TestCase):
    def test_exact_in_all_python_paths(self):
        t = dl.Language()
        for word, cases in [
            ("rounded to places", [(F(1, 3), 2, F(33, 100)), (F(-125, 100), 1, F(-13, 10)),
                                   (F(15), -1, F(20)), (D("123456789.555"), 2, D("123456789.56"))]),
            ("rounded up to places", [(F(-1, 3), 2, F(-33, 100))]),
            ("rounded down to places", [(D("-1.235"), 2, D("-1.24"))]),
            ("rounded to nearest", [(F(1, 2) - F(1, 10**60), 1, 0),
                                    (D("-0.15"), D("0.1"), D("-0.2")), (F(1, 2), F(1, 3), F(2, 3))]),
        ]:
            key = ("try rounding", "tables")
            t.programs[key] = dict(program=key[0], scope=key[1], takes="a|b", gives="r", says="try {1}", about="", source="test")
            t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="r", word=word, args="a|b")]
            ns = {}
            exec(cp.to_python(t, *key), ns)
            for fn in (lambda a, b: dl.run(t, *key, dict(a=a, b=b)), cp.load_python(t, *key), ns["answer"]):
                for a, b, expected in cases:
                    with self.subTest(word=word, a=a, b=b), localcontext() as ctx:
                        ctx.prec = 3
                        self.assertEqual(fn(a, b), expected)

    def test_k29_nearest_around_half_step(self):
        # C69 batches, codex-derpy. Construct exact inputs before any context rounding.
        for precision in (28, 40):
            for step in (1, 3):
                half = step * 10**29 // 2
                for sign in (1, -1):
                    for delta in (-1, 0, 1):
                        x = D(f"{sign * (half + delta)}e-29")
                        with self.subTest(precision=precision, step=step, x=x), localcontext() as ctx:
                            ctx.prec = precision
                            expected = 0 if delta < 0 else sign * step
                            self.assertEqual(dl.multiple(x, step, "nearest"), expected)

    def test_boolean_value_or_step_is_held(self):
        for way in ("up", "down", "nearest"):
            for x, step in ((True, 1), (False, 1), (1.5, True), (1.5, False)):
                with self.subTest(way=way, x=x, step=step):
                    result = dl.multiple(x, step, way)
                    self.assertIsInstance(result, dl.Held)
                    self.assertEqual(result.kind, "cannot judge")

    def test_bad_policy_fails_closed(self):
        for data in ("mode\n", "mode\nhalf even\n", "mode\nhalf away from zero\nhalf away from zero\n"):
            with patch("builtins.open", mock_open(read_data=data)), self.assertRaises(ValueError):
                dl._round_mode()

    def test_policy(self):
        self.assertEqual(dl.ROUND_MODE, "half away from zero")
        self.assertEqual(dl.rounded_to(-2.5, 0), -3)
        self.assertEqual(dl.multiple(2.5, 1, "nearest"), 3)
