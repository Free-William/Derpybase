#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the Accounts Game-HUD (modules/accounts/hud.py, hud_template.html, rows/hud-looks.csv)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "..", "rights"), os.path.join(HERE, "..", "..", "kernel")):
    if p not in sys.path:
        sys.path.insert(0, p)

import accounts as ac  # noqa: E402
import derpybase_mini as k  # noqa: E402
import hud  # noqa: E402


class TestAccountsHud(unittest.TestCase):
    def setUp(self):
        self.conn, self.asker, self.at, self.on = hud.demo_hud_world()

    def tearDown(self):
        self.conn.close()

    def test_hud_data_matches_accounts_rows_and_leaks_zero_values(self):
        data = hud.collect_hud_data(self.conn, self.asker, self.at, self.on)
        live_roles = ac.role_admin(self.conn, self.at, self.on)
        live_audit = ac.rights_audit(self.conn, self.asker, self.at)

        self.assertEqual(data["role_admin"], live_roles)
        self.assertEqual(data["rights_audit"]["changes"], live_audit["changes"])
        self.assertEqual(data["rights_audit"]["sign_ins"], live_audit["sign_ins"])

        # All three role_admin states are represented in the demo HUD
        states = {m["state"] for ms in data["role_admin"].values() for m in ms}
        self.assertEqual(states, {"approved", "waiting to be added", "waiting to end"})

        # Both pass and refused sign-ins appear in the ticker
        si_results = {s["result"] for s in data["rights_audit"]["sign_ins"]}
        self.assertEqual(si_results, {"pass", "refused"})

        # Every What-If result matches accounts.what_if contract: written=False, receipt present, no claim values
        bob_east = data["what_if"]["user:bob"]["join:grp:east-analysts"]
        self.assertFalse(bob_east["written"])
        self.assertTrue(bob_east["receipt"].startswith("whatif:"))
        self.assertGreater(len(bob_east["rows_gained"]), 0)
        # Ensure zero claim diagnosis / amount values leaked into what_if payload
        whatif_blob = json.dumps(data["what_if"])
        self.assertNotIn("claim.dx", whatif_blob.replace('"claim.dx"', ""))
        for forbidden_val in ("E11.9", "I50.9", "J44.1"):
            self.assertNotIn(forbidden_val, whatif_blob)

    def test_known_bad_unauthorized_asker_refused(self):
        # user:alice holds neither audit_rights nor set_rights -> MUST be refused
        with self.assertRaises(k.Refusal):
            hud.collect_hud_data(self.conn, "user:alice", self.at, self.on)

    def test_p44_two_heavily_varied_looks_in_rows(self):
        looks = hud.read_looks()
        self.assertGreaterEqual(len(looks), 2)
        a, b = looks[0], looks[1]
        self.assertEqual(a["look_id"], "tactical-command")
        self.assertEqual(b["look_id"], "atelier-ledger")
        # Genuinely varied across theme, layout, right-hand tool chrome, canvas color, and display font
        for col in ("theme_mode", "layout_mode", "tool_chrome", "bg_canvas", "font_display"):
            self.assertNotEqual(a[col], b[col], "P44 looks must heavily vary on %s" % col)

    def test_html_build_u4_markers_xss_safety_and_js_syntax(self):
        data = hud.collect_hud_data(self.conn, self.asker, self.at, self.on)
        # Inject an adversarial XSS probe into a principal label to verify safe JSON escaping
        data["principals"][0]["label"] = "</script><script>alert('xss')</script>"
        html_text = hud.build_hud_html(data, default_look="tactical-command")

        # Embedded script JSON must never contain raw </script>
        m_json = re.search(r'<script id="hud-data" type="application/json">(.*?)</script>', html_text, re.S)
        self.assertIsNotNone(m_json)
        self.assertNotIn("</script>", m_json.group(1))
        parsed = json.loads(m_json.group(1))
        self.assertEqual(parsed["principals"][0]["label"], "</script><script>alert('xss')</script>")

        # U4 gamer check & P44 markers present
        for marker in (
            "derpy_accounts_hud_muted",
            "AudioContext",
            "prefers-reduced-motion",
            "aria-live",
            "tool-rail",
            "conduit-sim-gain",
            "atelier-ledger",
            "tactical-command",
        ):
            self.assertIn(marker, html_text, "missing U4/P44 marker: %s" % marker)

        # Zero innerHTML usage anywhere in the HUD script
        scripts = re.findall(r"<script>(.*?)</script>", html_text, re.S)
        self.assertEqual(len(scripts), 1)
        self.assertNotIn("innerHTML", scripts[0])

        # Verify JavaScript syntax with node --check if node is available
        if shutil.which("node"):
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                tf.write(scripts[0])
                js_path = tf.name
            try:
                r = subprocess.run(["node", "--check", js_path], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, "node --check failed: " + r.stderr)
            finally:
                os.unlink(js_path)

    def test_cli_builds_both_p44_looks(self):
        with tempfile.TemporaryDirectory() as td:
            rc = hud.main(["--both", "--out-dir", td])
            self.assertEqual(rc, 0)
            p1 = os.path.join(td, "accounts-hud-tactical-command.html")
            p2 = os.path.join(td, "accounts-hud-atelier-ledger.html")
            self.assertTrue(os.path.exists(p1))
            self.assertTrue(os.path.exists(p2))
            with open(p1, encoding="utf-8") as f1, open(p2, encoding="utf-8") as f2:
                self.assertIn('"default_look":"tactical-command"', f1.read())
                self.assertIn('"default_look":"atelier-ledger"', f2.read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
