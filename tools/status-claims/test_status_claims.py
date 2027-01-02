#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""STATUS.md is hand-kept; these numbers in it are checked against the files they describe (audit3 AG-P1-15h), so
they can't go stale unseen. team/project/views/status.md is generated and checked by build_project.py --check
(kernel.yml); its header says the store date it was built from."""
import csv
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


class StatusClaims(unittest.TestCase):
    def setUp(self):
        self.status = read("STATUS.md")

    def test_cold_start_findings_count(self):
        with open(os.path.join(REPO, "testing", "cold-start", "results", "findings.csv"), newline="", encoding="utf-8") as f:
            n = sum(1 for _ in csv.DictReader(f))
        m = re.search(r"The AI stand-in run's (\d+) findings are rows", self.status)
        self.assertTrue(m)
        self.assertEqual(int(m.group(1)), n)

    def test_kernel_version_is_the_kernels(self):
        v = re.search(r"derpybase_mini (v\d+\.\d+\.\d+)", read("kernel/derpybase_mini.py")).group(1)
        row = next(l for l in self.status.splitlines() if l.startswith("| Reference kernel"))
        self.assertIn("%s," % v, row)

    def test_no_merged_or_landed_module_is_called_an_open_draft(self):
        line = next(l for l in self.status.splitlines() if l.startswith("- **Still open as"))
        opened = line.split(". ")[0]
        for path in ("modules/savant", "tools/mutate"):
            if os.path.isdir(os.path.join(REPO, path)):
                self.assertNotIn(path.split("/")[-1].replace("mutate", "mutation runner"), opened)


if __name__ == "__main__":
    unittest.main()
