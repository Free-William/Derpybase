#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run Groovy Loft history-cloning regression tests (test_history_clone.js) under Node."""
import pathlib
import subprocess
import unittest


class TestLoftHistoryClone(unittest.TestCase):
    def test_history_clone_js(self):
        script = pathlib.Path(__file__).with_name("test_history_clone.js")
        proc = subprocess.run(["node", str(script)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
