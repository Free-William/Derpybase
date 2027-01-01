# SPDX-License-Identifier: Apache-2.0
"""C112 fail-first regression tests for modules/enterprise (SG-10 + security-guards.csv)."""
import csv
import gzip
import hashlib
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (HERE, ROOT / "kernel", ROOT / "modules" / "rights", ROOT / "modules" / "accounts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import accounts as ac
import build as ent_build
import close
import derpybase_mini as k
import rights as rt


class C112EnterpriseHardening(unittest.TestCase):
    def _make_drop(self, roster, cap):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        folder = root / "staging" / "2025-01"
        folder.mkdir(parents=True)
        (root / "answer_key").mkdir()
        with gzip.open(root / "answer_key/busters_planted.csv.gz", "wt") as f:
            f.write("delivery_month,buster,feed,detail\n")
        with (folder.parent / "MANIFEST.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow("delivery_month feed file rows bytes sha256".split())
            for name, lines in (("MCD_ROSTER", roster), ("CAP_820", cap)):
                data = ("\n".join(lines) + "\n").encode()
                (folder / name).write_bytes(data)
                w.writerow(["2025-01", name, name, len(lines) - 1, len(data), hashlib.sha256(data).hexdigest()])
        return root

    def test_sg10_receive_refuses_duplicate_headers_and_ragged_short_rows(self):
        roster = ["medicaid_id,maintenance_type,eligibility_start,eligibility_end,rate_cell",
                  "M1,030,2024-01-01,9999-12-31,A"]
        cap_dup = ["remittance_id,medicaid_id,payment_month,coverage_month,rate_cell,capitation_amount,capitation_amount,adjustment_reason",
                   "r1,M1,2025-01,2025-01,A,10.00,999.00,"]
        root_dup = self._make_drop(roster, cap_dup)
        with self.assertRaisesRegex(ValueError, "duplicate column in CAP_820"):
            close.run(root_dup, "2025-01")

        cap_short = ["remittance_id,medicaid_id,payment_month,coverage_month,rate_cell,capitation_amount,adjustment_reason",
                     "r1,M1,2025-01,2025-01,A,10.00"]
        root_short = self._make_drop(roster, cap_short)
        with self.assertRaisesRegex(ValueError, r"missing columns in CAP_820 at line 2"):
            close.run(root_short, "2025-01")

    def test_sg10_project_refuses_inactive_principal(self):
        c = rt.demo()
        self.addCleanup(c.close)
        ac.install(c, "2026-12-02T09:00Z")
        rt.propose_and_approve(c, "sg10-r", [
            {"entity": "user:cog", "attr": "rights.kind", "value": "user"},
            {"entity": "rule:cog-t", "attr": "rights.principal", "value": "user:cog"},
            {"entity": "rule:cog-t", "attr": "rights.applies_to", "value": "ticket"},
            {"entity": "rule:cog-t", "attr": "rights.effect", "value": "allow"},
            {"entity": "rule:cog-t", "attr": "rights.attr", "value": "owner"},
            {"entity": "rule:cog-t", "attr": "rights.op", "value": "self"},
            {"entity": "col:cog-m", "attr": "rights.principal", "value": "user:cog"},
            {"entity": "col:cog-m", "attr": "rights.applies_to", "value": "ticket"},
            {"entity": "col:cog-m", "attr": "rights.attr", "value": "member"},
            {"entity": "col:cog-m", "attr": "rights.treatment", "value": "show"},
            {"entity": "col:cog-r", "attr": "rights.principal", "value": "user:cog"},
            {"entity": "col:cog-r", "attr": "rights.applies_to", "value": "ticket"},
            {"entity": "col:cog-r", "attr": "rights.attr", "value": "reason"},
            {"entity": "col:cog-r", "attr": "rights.treatment", "value": "show"},
        ], "2026-12-03T09:00Z", "user:pat", "user:sam", "2026-12-03T09:05Z")
        ac.propose(c, "sg10-a", [
            {"entity": "acct:cog", "attr": "acct.principal", "value": "user:cog"},
            {"entity": "acct:cog", "attr": "acct.status", "value": "suspended"},
        ], "2026-12-03T09:06Z", "user:pat")
        k.approve(c, "acct:cog", "user:sam", "d-sg10-cog", "2026-12-03T09:07Z")
        snap = rt.Rights(c, known_at="2026-12-12T06:00Z", on="2026-12-12")
        self.assertEqual(close.project([{"member": "M3", "reason": "rate cell mismatch", "held": ["834:8"]}],
                                       "user:cog", snap), {})

    def test_sg10_policy_preserves_agent_kind_and_signed_in_refuses_missing_store(self):
        real_cfg = close.config
        with mock.patch.object(close, "config", lambda n: [{"principal": "agent:lin", "why": "bot"}] if n == "signers" else real_cfg(n)):
            snap = close.policy()
            self.assertEqual(snap.kind("agent:lin"), "agent")
            self.assertTrue(snap.can("agent:lin", "sign_close", "close")["allowed"])
        with TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.db"
            with self.assertRaises(SystemExit):
                close.signed_in(missing, "https://idp", "sub", "2026-12-12T06:00Z")
            self.assertFalse(missing.exists())

    def test_sg10_build_cell_flattens_newlines_and_guards_rows_complete(self):
        self.assertNotIn("\n", ent_build._cell("line1\nline2|col"))
        self.assertNotIn("\r", ent_build._cell("line1\r\nline2"))
        guards = close.config("security-guards")
        ids = [g["id"] for g in guards]
        self.assertEqual(ids, ["SG-%02d" % i for i in range(1, 11)])
        for g in guards:
            for col in ("id", "module", "surface", "rule", "enforced_by", "fail_closed_behavior"):
                self.assertTrue(g[col].strip(), (g["id"], col))


if __name__ == "__main__":
    unittest.main()
