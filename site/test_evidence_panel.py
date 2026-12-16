# SPDX-License-Identifier: Apache-2.0
"""Hosted, read-only exercise of the Pages fallback with invented receipts and real git history."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import build_site as site
import evidence


class Panel(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "site/evidence.json"
        self.log = self.root / "site/evidence/kernel-example-js.log"
        self.log.parent.mkdir(parents=True)
        self.log.write_text("$ (cd kernel && node example.js)\n# exit 0\n98765/98765\n")
        (self.root / "kernel").mkdir()
        self.git("init", "-q")
        self.commit("first")
        self.sha = self.git("rev-parse", "HEAD")
        suites = [("checks", str(Path(evidence.ROOT) / "kernel"), ["node", "example.js"])]
        for mock in (patch.object(site, "ROOT", tmp.name), patch.object(site, "scope", return_value=[]),
                     patch.object(evidence, "SUITES", suites)):
            mock.start()
            self.addCleanup(mock.stop)
        self.ev = dict(commit=self.sha, date="2026-12-01",
                       figures=evidence.figures(dict(checks=[98765, 98765], mutations=[0, 0], tests=[0, 0])),
                       runs=[dict(kind="checks", cwd="kernel", cmd="node example.js", exit=0,
                                  passed=98765, of=98765, log="site/evidence/kernel-example-js.log")])
        self.write()

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                                        *args], cwd=self.root, text=True).strip()

    def commit(self, text):
        (self.root / "kernel/example.js").write_text(text)
        self.git("add", "kernel")
        self.git("commit", "-qm", text)

    def write(self):
        self.file.write_text(json.dumps(self.ev))

    def hidden(self, state):
        panel = site.evidence_panel(True)
        self.assertIn(state, panel)
        self.assertNotIn("98765", panel)
        self.assertNotIn("figs", panel)
        self.assertNotIn("PRIVATE_MARKER", panel)
        with self.assertRaises(SystemExit):
            site.evidence_panel()
        return panel

    def test_current_then_stale(self):
        self.assertIn("98765", site.evidence_panel())
        self.commit("changed")
        panel = self.hidden("Evidence stale")
        self.assertIn("/commit/" + self.sha, panel)
        self.assertIn(self.ev["date"], panel)

    def test_missing_malformed_unknown(self):
        self.file.unlink()
        self.hidden("Evidence unavailable")
        for value in ("{", "null", "{}", "[]", "PRIVATE_MARKER"):
            self.file.write_text(value)
            self.hidden("Evidence unavailable")
        self.ev["commit"] = "0" * 40
        self.write()
        self.hidden("Evidence unavailable")

    def test_untrusted_fields(self):
        for key, value in (("date", "PRIVATE_MARKER"), ("commit", "--help"), ("runs", []),
                           ("figures", [{"label": "PRIVATE_MARKER", "value": 98765}])):
            with patch.dict(self.ev, {key: value}):
                self.write()
                self.hidden("Evidence unavailable")

    def test_log_disagreement_and_missing_log(self):
        self.log.write_text(self.log.read_text().replace("98765", "9"))
        self.hidden("Evidence unavailable")
        self.log.unlink()
        self.hidden("Evidence unavailable")


if __name__ == "__main__":
    unittest.main(verbosity=2)
