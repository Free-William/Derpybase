# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness tests for kernel/derpybase_cli.py (B13, OPENAI-HH-01, GEMINI-HH-01)."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import derpybase_cli as cli  # noqa: E402

EXAMPLES = os.path.join(HERE, "examples")


class DerpybaseCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = os.path.join(self.tmp.name, "store.sqlite")

    def tearDown(self):
        self.tmp.cleanup()

    def invoke(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.run(["--store", self.store, *argv])
        return rc, out.getvalue(), err.getvalue()

    def write_csv(self, name, text):
        p = os.path.join(self.tmp.name, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p

    def test_b13_short_and_malformed_csv_rows_refuse_with_exit_2(self):
        short = self.write_csv(
            "short.csv",
            "source_row,entity,attr,value,source,origin,valid_from,valid_to\n1,cust:a\n",
        )
        rc, out, err = self.invoke("stage", "b1", short)
        self.assertEqual(rc, 2)
        self.assertIn("REFUSED", err)

        extra = self.write_csv(
            "extra.csv",
            "source_row,entity,attr,value,source,origin,valid_from,valid_to\n"
            "1,cust:a,status,OPEN,crm,observed,2026-01-01,2026-12-31,EXTRA_CELL\n",
        )
        rc2, _out2, err2 = self.invoke("stage", "b2", extra)
        self.assertEqual(rc2, 2)
        self.assertIn("REFUSED", err2)

        blank_req = self.write_csv(
            "blank_req.csv",
            "source_row,entity,attr,value,source,origin,valid_from,valid_to\n"
            "1,cust:a,,OPEN,crm,observed,,\n",
        )
        rc3, _out3, err3 = self.invoke("stage", "b3", blank_req)
        self.assertEqual(rc3, 2)
        self.assertIn("REFUSED", err3)

    def test_openai_hh_01_valid_on_without_at_refuses_with_exit_2(self):
        self.assertEqual(self.invoke("stage", "d1", os.path.join(EXAMPLES, "dictionary.csv"))[0], 0)
        self.assertEqual(self.invoke("admit", "d1", "2026-01-01T00:00Z")[0], 0)
        feb = self.write_csv(
            "feb.csv",
            "source_row,entity,attr,value,source,origin,valid_from,valid_to\n"
            "1,cust:a,status,OPEN,crm,observed,2026-02-01,2026-02-28\n",
        )
        self.assertEqual(self.invoke("stage", "b1", feb)[0], 0)
        self.assertEqual(self.invoke("admit", "b1", "2026-01-02T00:00Z")[0], 0)

        rc, out, err = self.invoke("show", "--valid-on", "2026-03-01")
        self.assertEqual(rc, 2)
        self.assertIn("REFUSED --valid-on requires --at", err)
        self.assertEqual(out, "")

        # With --at, two-clock filtering applies properly
        rc_out, out_mar, _ = self.invoke("show", "--at", "2026-01-02T00:00Z", "--valid-on", "2026-03-01")
        self.assertEqual(rc_out, 0)
        self.assertNotIn("cust:a", out_mar)
        rc_in, out_feb, _ = self.invoke("show", "--at", "2026-01-02T00:00Z", "--valid-on", "2026-02-15")
        self.assertEqual(rc_in, 0)
        self.assertIn("cust:a\tstatus\tOPEN", out_feb)

    def test_gemini_hh_01_show_approved_with_at_refuses_proposed_rows(self):
        self.assertEqual(self.invoke("stage", "d1", os.path.join(EXAMPLES, "dictionary.csv"))[0], 0)
        self.assertEqual(self.invoke("admit", "d1", "2026-01-01T00:00Z")[0], 0)
        self.assertEqual(self.invoke("stage", "b1", os.path.join(EXAMPLES, "customers.csv"))[0], 0)
        self.assertEqual(self.invoke("admit", "b1", "2026-01-02T00:00Z")[0], 0)

        # Both show --approved and show --approved --at <T> must refuse proposed cust:birch.customer_name
        rc1, _, err1 = self.invoke("show", "--approved")
        self.assertEqual(rc1, 2)
        self.assertIn("REFUSED cust:birch.customer_name is proposed", err1)

        rc2, out2, err2 = self.invoke("show", "--approved", "--at", "2026-01-02T00:00Z")
        self.assertEqual(rc2, 2)
        self.assertIn("REFUSED cust:birch.customer_name is proposed", err2)
        self.assertNotIn("Birch & Co", out2)

        # Approve at 2026-01-03T00:00Z: --at 01-02 still refuses; --at 01-03 succeeds with approved rows only
        self.assertEqual(
            self.invoke("approve", "cust:birch", "--by", "owner", "--decision", "D-1", "--at", "2026-01-03T00:00Z")[0],
            0,
        )
        rc_before, _, err_before = self.invoke("show", "--approved", "--at", "2026-01-02T00:00Z")
        self.assertEqual(rc_before, 2)
        self.assertIn("REFUSED cust:birch.customer_name is proposed", err_before)

        rc_after, out_after, err_after = self.invoke("show", "--approved", "--at", "2026-01-03T00:00Z")
        self.assertEqual(rc_after, 0, err_after)
        self.assertIn("cust:birch\tcustomer_name\tBirch & Co\tapproved", out_after)
        self.assertNotIn("\tproposed\t", out_after)

    def test_c1_utf8_bom_csv_stages_and_admits(self):
        """C1 (P37): Excel's 'CSV UTF-8' carries a leading UTF-8 BOM (EF BB BF) and must stage cleanly."""
        dict_bom = os.path.join(self.tmp.name, "dictionary_bom.csv")
        with open(os.path.join(EXAMPLES, "dictionary.csv"), "rb") as src, open(dict_bom, "wb") as dst:
            dst.write(b"\xef\xbb\xbf" + src.read())
        rc_d, out_d, err_d = self.invoke("stage", "d1", dict_bom)
        self.assertEqual(rc_d, 0, err_d)
        self.assertIn("staged", out_d)
        self.assertEqual(self.invoke("admit", "d1", "2026-01-01T00:00Z")[0], 0)

        data_bom = os.path.join(self.tmp.name, "customers_bom.csv")
        with open(os.path.join(EXAMPLES, "customers.csv"), "rb") as src, open(data_bom, "wb") as dst:
            dst.write(b"\xef\xbb\xbf" + src.read())
        rc_b, out_b, err_b = self.invoke("stage", "b1", data_bom)
        self.assertEqual(rc_b, 0, err_b)
        self.assertIn("staged", out_b)
        rc_a, out_a, err_a = self.invoke("admit", "b1", "2026-01-02T00:00Z")
        self.assertEqual(rc_a, 0, err_a)
        self.assertIn("3 admitted, 1 held", out_a)


if __name__ == "__main__":
    unittest.main()
