# SPDX-License-Identifier: Apache-2.0
"""Only a failed check witnesses a mutation. A test crashing cannot do that."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mutations as M


class Accounting(unittest.TestCase):
    def test_only_the_runner_crash_marker_counts(self):
        out = ("  PASS a crashed transaction rolls back\n"
               "  FAIL test_bad crashed -- ValueError('x')\n"
               "  FAIL wrong result -- got 2\n2 tests, 3 checks, 2 failed\n")
        with patch.object(M.subprocess, "run", return_value=SimpleNamespace(stdout=out, returncode=1)):
            self.assertEqual(M.run_suite("."), (2, 3, 2, 1, 1))

    def test_a_crash_alone_cannot_kill_a_mutation(self):
        self.assertFalse(M.killed(1, 1, 1))
        self.assertFalse(M.killed(-1, 0, 1))
        self.assertFalse(M.killed(1, 0, 0))
        self.assertTrue(M.killed(2, 1, 1))
