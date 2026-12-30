# SPDX-License-Identifier: Apache-2.0
"""C55-N1. Both Python entry points follow rows/program-gate.csv."""
import unittest

import compile as cp
import derpish as dl


def program(t, name, takes, word, args, approval="approved"):
    key = name, ""
    t.programs[key] = dict(program=name, scope="", takes=takes, gives="answer",
                           about=name, says=name, approval=approval)
    t.steps[key] = [dict(program=name, scope="", step="1", name="answer", word=word, args=args)]


class PythonGate(unittest.TestCase):
    def setUp(self):
        self.t = t = dl.Language()
        program(t, "blocked", "x", "plus", "x|100", "rejected")
        program(t, "wrapper", "x", "blocked", "x")
        program(t, "pending", "x", "at least", "x|1", "proposed")
        program(t, "filtered", "xs", "keep", "xs|pending")
        program(t, "judge", "x", "at least", "x|1")
        program(t, "choices", "opts|x", "try each", "opts|x|judge")

    def test_static(self):
        for name in ("blocked", "wrapper", "filtered"):
            for emit in (cp.to_python, cp.load_python):
                with self.subTest(name=name, emit=emit), self.assertRaises(cp.ProgramGateError):
                    emit(self.t, name, "")

    def test_dynamic(self):
        for name in ("blocked", "wrapper", "pending"):
            with self.subTest(name=name), self.assertRaises(PermissionError):
                cp.load_python(self.t, "choices", "")([name], 5)

    def test_allowed(self):
        self.assertEqual(cp.load_python(self.t, "filtered", "", data="proposed")([0, 1]), [1])
        fn = cp.load_python(self.t, "choices", "", data="sandbox")
        self.assertEqual(fn(["blocked"], 5)["blocked"]["result"], 105)
        ns = {}
        exec(cp.to_python(self.t, "choices", "", data="approved"), ns)
        self.assertTrue(ns["answer"](["judge"], 5)["judge"]["result"])
        with self.assertRaisesRegex(PermissionError, "rejected"):
            ns["answer"](["blocked"], 5)

    def test_matrix(self):
        for (approval, data), row in self.t.program_gate.items():
            self.t.programs["blocked", ""]["approval"] = approval
            with self.subTest(approval=approval, data=data):
                if row["runs"] == "yes":
                    self.assertEqual(cp.load_python(self.t, "blocked", "", data=data)(5), 105)
                else:
                    with self.assertRaises(cp.ProgramGateError) as caught:
                        cp.to_python(self.t, "blocked", "", data=data)
                    self.assertIn(row["why"], caught.exception.waits.note)
