"""Tests for tries/rowmerge.py: 3-way key+field CSV merge, holds, dual digests, and real git merge driver."""
import csv
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rowmerge  # noqa: E402

BASE = (
    "id,name,qty,note\n"
    "1,apple,3,crisp\n"
    "2,pear,5,sweet\n"
    "3,plum,7,tart\n"
)


class RowMergeUnitTests(unittest.TestCase):
    def test_disjoint_cell_edits_on_same_row_merge_cleanly(self):
        ours = BASE.replace("2,pear,5,sweet", "2,pear,8,sweet")
        theirs = BASE.replace("2,pear,5,sweet", "2,pear,5,ripe")
        res = rowmerge.merge_tables(BASE, ours, theirs)
        self.assertTrue(res["ok"])
        by_id = {r["id"]: r for r in res["rows"]}
        self.assertEqual(by_id["2"]["qty"], "8")
        self.assertEqual(by_id["2"]["note"], "ripe")
        self.assertEqual(res["stats"]["cell_merges"], 2)

    def test_row_and_column_reordering_produce_zero_conflicts(self):
        ours = (
            "note,id,qty,name\n"
            "tart,3,7,plum\n"
            "crisp,1,10,apple\n"
            "sweet,2,5,pear\n"
        )
        theirs = (
            "id,name,qty,note\n"
            "2,pear,5,juicy\n"
            "3,plum,7,tart\n"
            "1,apple,3,crisp\n"
        )
        res = rowmerge.merge_tables(BASE, ours, theirs, key="id")
        self.assertTrue(res["ok"])
        by_id = {r["id"]: r for r in res["rows"]}
        self.assertEqual(by_id["1"]["qty"], "10")
        self.assertEqual(by_id["2"]["note"], "juicy")

    def test_convergent_edits_and_disjoint_adds_deletes(self):
        ours = (
            "id,name,qty,note\n"
            "1,apple,9,crisp\n"
            "2,pear,5,sweet\n"
            "4,fig,2,fresh\n"
        )  # deleted 3, added 4, set 1.qty=9
        theirs = (
            "id,name,qty,note\n"
            "1,apple,9,crisp\n"
            "2,pear,5,sweet\n"
            "3,plum,7,tart\n"
            "5,quince,1,late\n"
        )  # kept 3 unchanged, added 5, set 1.qty=9
        res = rowmerge.merge_tables(BASE, ours, theirs)
        self.assertTrue(res["ok"])
        by_id = {r["id"]: r for r in res["rows"]}
        self.assertEqual(sorted(by_id.keys()), ["1", "2", "4", "5"])
        self.assertEqual(by_id["1"]["qty"], "9")
        self.assertEqual(res["stats"]["convergent"], 1)
        self.assertEqual(res["stats"]["removed"], 1)
        self.assertEqual(res["stats"]["added"], 2)

    def test_column_add_and_clean_drop_merge(self):
        ours = (
            "id,name,qty,note,origin\n"
            "1,apple,3,crisp,orchard\n"
            "2,pear,5,sweet,orchard\n"
            "3,plum,7,tart,hill\n"
        )
        theirs = (
            "id,name,qty,organic\n"
            "1,apple,3,yes\n"
            "2,pear,5,yes\n"
            "3,plum,7,no\n"
        )  # dropped untouched 'note', added 'organic'
        res = rowmerge.merge_tables(BASE, ours, theirs)
        self.assertTrue(res["ok"])
        self.assertNotIn("note", res["cols"])
        self.assertIn("origin", res["cols"])
        self.assertIn("organic", res["cols"])
        by_id = {r["id"]: r for r in res["rows"]}
        self.assertEqual(by_id["1"]["origin"], "orchard")
        self.assertEqual(by_id["1"]["organic"], "yes")

    def test_column_modify_vs_drop_is_held(self):
        ours = BASE.replace("crisp", "honeycrisp")
        theirs = "id,name,qty\n1,apple,3\n2,pear,5\n3,plum,7\n"
        res = rowmerge.merge_tables(BASE, ours, theirs)
        self.assertFalse(res["ok"])
        self.assertTrue(any(h["kind"] == "column-modify-delete" and h["column"] == "note" for h in res["holds"]))

    def test_same_cell_divergent_edit_is_held(self):
        ours = BASE.replace("pear,5", "pear,8")
        theirs = BASE.replace("pear,5", "pear,9")
        res = rowmerge.merge_tables(BASE, ours, theirs)
        self.assertFalse(res["ok"])
        self.assertEqual(len(res["holds"]), 1)
        h = res["holds"][0]
        self.assertEqual((h["kind"], h["row_key"], h["column"]), ("cell-conflict", "2", "qty"))
        self.assertEqual((h["base_value"], h["ours_value"], h["theirs_value"]), ("5", "8", "9"))

    def test_modify_delete_and_add_add_conflicts_held(self):
        ours = (
            "id,name,qty,note\n"
            "1,apple,3,crisp\n"
            "2,pear,5,sweet\n"
            "4,fig,1,early\n"
        )  # deleted 3, added 4
        theirs = (
            "id,name,qty,note\n"
            "1,apple,3,crisp\n"
            "2,pear,5,sweet\n"
            "3,plum,9,tart\n"
            "4,fig,2,early\n"
        )  # edited 3, added 4 with different qty
        res = rowmerge.merge_tables(BASE, ours, theirs)
        self.assertFalse(res["ok"])
        kinds = {h["kind"] for h in res["holds"]}
        self.assertEqual(kinds, {"modify-delete-conflict", "add-add-conflict"})

    def test_duplicate_header_held_and_preserved_positionally_cxb07_cxd09(self):
        bad_csv = "a,a\n1,2\n"
        cols, recs, dups = rowmerge.read_positional(bad_csv)
        self.assertEqual(cols, ["a", "a"])
        self.assertEqual(dups, ["a"])
        self.assertEqual(recs[0], [(0, "a", "1"), (1, "a", "2")])

        res = rowmerge.merge_tables(BASE, bad_csv, BASE)
        self.assertFalse(res["ok"])
        self.assertEqual(res["holds"][0]["kind"], "duplicate-header")

    def test_duplicate_key_and_missing_unique_key_held(self):
        dup_key = "id,v\n1,a\n1,b\n"
        res = rowmerge.merge_tables(dup_key, dup_key, dup_key)
        self.assertFalse(res["ok"])
        self.assertEqual(res["holds"][0]["kind"], "no-unique-key")

        res2 = rowmerge.merge_tables(BASE, BASE + "2,pear,9,dup\n", BASE, key="id")
        self.assertFalse(res2["ok"])
        self.assertEqual(res2["holds"][0]["kind"], "duplicate-key")

    def test_dual_digest_distinguishes_lf_crlf_outside_vs_inside_quotes_cxb09_cxd13_cxb16(self):
        lf_outside = b'id,note\n1,"line1\nline2"\n2,plain\n'
        crlf_outside = b'id,note\r\n1,"line1\nline2"\r\n2,plain\r\n'
        crlf_inside = b'id,note\n1,"line1\r\nline2"\n2,plain\n'
        reordered = b'id,note\n2,plain\n1,"line1\nline2"\n'

        self.assertEqual(rowmerge.compare_digests(lf_outside, lf_outside)["status"], "identical-bytes")
        c_drift = rowmerge.compare_digests(lf_outside, crlf_outside)
        self.assertEqual(c_drift["status"], "transport-drift-only")
        self.assertNotEqual(c_drift["left"]["byte_sha256"], c_drift["right"]["byte_sha256"])
        self.assertEqual(c_drift["left"]["record_sha256"], c_drift["right"]["record_sha256"])

        c_inside = rowmerge.compare_digests(lf_outside, crlf_inside)
        self.assertEqual(c_inside["status"], "content-changed")
        self.assertNotEqual(c_inside["left"]["record_sha256"], c_inside["right"]["record_sha256"])

        c_reord = rowmerge.compare_digests(lf_outside, reordered)
        self.assertEqual(c_reord["status"], "reordered-same-records")

    def test_strict_vs_superposition_modes_cli(self):
        ours = BASE.replace("1,apple,3", "1,apple,10").replace("2,pear,5", "2,pear,8")
        theirs = BASE.replace("2,pear,5", "2,pear,9").replace("3,plum,7", "3,plum,11")
        with tempfile.TemporaryDirectory() as td:
            bp, op, tp = [os.path.join(td, n) for n in ("b.csv", "o.csv", "t.csv")]
            for p, txt in ((bp, BASE), (op, ours), (tp, theirs)):
                with open(p, "w", encoding="utf-8", newline="") as fh:
                    fh.write(txt)
            strict_out = os.path.join(td, "strict.csv")
            strict_holds = os.path.join(td, "strict_holds.csv")
            rc1 = rowmerge.main(["merge", bp, op, tp, "--out", strict_out, "--holds-out", strict_holds, "--mode", "strict"])
            self.assertEqual(rc1, 1)
            self.assertFalse(os.path.exists(strict_out))
            self.assertTrue(os.path.exists(strict_holds))

            sup_out = os.path.join(td, "sup.csv")
            sup_holds = os.path.join(td, "sup_holds.csv")
            rc2 = rowmerge.main(["merge", bp, op, tp, "--out", sup_out, "--holds-out", sup_holds, "--mode", "superposition"])
            self.assertEqual(rc2, 1)
            self.assertTrue(os.path.exists(sup_out))
            with open(sup_out, encoding="utf-8", newline="") as fh:
                merged = {r["id"]: r for r in csv.DictReader(fh)}
            # Clean merges applied, disputed cell held at base, CSV remains 100% parseable (no <<<<<<<)
            self.assertEqual(merged["1"]["qty"], "10")
            self.assertEqual(merged["2"]["qty"], "5")
            self.assertEqual(merged["3"]["qty"], "11")
            with open(sup_holds, encoding="utf-8", newline="") as fh:
                hrows = list(csv.DictReader(fh))
            self.assertEqual(len(hrows), 1)
            self.assertEqual(hrows[0]["row_key"], "2")
            self.assertEqual(hrows[0]["column"], "qty")

    def test_git_merge_file_fails_while_rowmerge_driver_merges_cleanly(self):
        ours_txt = "id,name,qty,note\n3,plum,7,tart\n2,pear,8,sweet\n1,apple,3,crisp\n"
        theirs_txt = BASE.replace("2,pear,5,sweet", "2,pear,5,ripe").replace("\n", "\r\n") + "4,fig,2,new\r\n"
        with tempfile.TemporaryDirectory() as td:
            bp = os.path.join(td, "base.csv")
            op_stock = os.path.join(td, "ours_stock.csv")
            op_rows = os.path.join(td, "ours_rows.csv")
            tp = os.path.join(td, "theirs.csv")
            for p, txt in ((bp, BASE), (op_stock, ours_txt), (op_rows, ours_txt), (tp, theirs_txt)):
                with open(p, "w", encoding="utf-8", newline="") as fh:
                    fh.write(txt)

            # 1) Stock git merge-file fails with line-level conflicts
            stock = subprocess.run(["git", "merge-file", op_stock, bp, tp], capture_output=True, text=True)
            self.assertNotEqual(stock.returncode, 0)
            with open(op_stock, encoding="utf-8") as fh:
                self.assertIn("<<<<<<<", fh.read())

            # 2) rowmerge --git-driver merges cleanly in place (%O %A %B)
            rc = rowmerge.main(["--git-driver", bp, op_rows, tp])
            self.assertEqual(rc, 0)
            with open(op_rows, encoding="utf-8", newline="") as fh:
                rows = {r["id"]: r for r in csv.DictReader(fh)}
            self.assertEqual(rows["2"]["qty"], "8")
            self.assertEqual(rows["2"]["note"], "ripe")
            self.assertEqual(rows["4"]["name"], "fig")

    def test_real_git_merge_driver_end_to_end(self):
        script = os.path.abspath(rowmerge.__file__).replace("\\", "/")
        py = sys.executable.replace("\\", "/")
        with tempfile.TemporaryDirectory() as td:
            def run_git(*args, check=True):
                return subprocess.run(["git", *args], cwd=td, capture_output=True, text=True, check=check)

            run_git("init", "-b", "main")
            run_git("config", "user.email", "test@example.com")
            run_git("config", "user.name", "Test")
            csv_path = os.path.join(td, "rows.csv")
            with open(csv_path, "w", encoding="utf-8", newline="") as fh:
                fh.write(BASE)
            run_git("add", "rows.csv")
            run_git("commit", "-m", "base")

            run_git("checkout", "-b", "branch-b")
            with open(csv_path, "w", encoding="utf-8", newline="") as fh:
                fh.write(BASE.replace("2,pear,5,sweet", "2,pear,5,ripe").replace("\n", "\r\n") + "4,fig,2,new\r\n")
            run_git("commit", "-am", "branch b edits")

            run_git("checkout", "main")
            with open(csv_path, "w", encoding="utf-8", newline="") as fh:
                fh.write("id,name,qty,note\n3,plum,7,tart\n2,pear,8,sweet\n1,apple,3,crisp\n")
            run_git("commit", "-am", "main edits")

            stock = run_git("merge", "--no-edit", "branch-b", check=False)
            self.assertNotEqual(stock.returncode, 0)
            run_git("merge", "--abort")

            run_git("config", "merge.rows.driver", f'"{py}" "{script}" --git-driver %O %A %B')
            attr_path = os.path.join(td, ".git", "info", "attributes")
            with open(attr_path, "w", encoding="utf-8") as fh:
                fh.write("*.csv merge=rows\n")

            merged = run_git("merge", "--no-edit", "branch-b", check=False)
            if "NtCreateDirectoryObject" in merged.stderr:
                self.skipTest("MSYS2 sh.exe blocked in restricted Windows sandbox")
            self.assertEqual(merged.returncode, 0, msg=merged.stdout + merged.stderr)
            with open(csv_path, encoding="utf-8", newline="") as fh:
                rows = {r["id"]: r for r in csv.DictReader(fh)}
            self.assertEqual(rows["2"]["qty"], "8")
            self.assertEqual(rows["2"]["note"], "ripe")
            self.assertEqual(rows["4"]["name"], "fig")

    def test_cli_digest_and_compare_digest(self):
        with tempfile.TemporaryDirectory() as td:
            pa = os.path.join(td, "a.csv")
            pb = os.path.join(td, "b.csv")
            pc = os.path.join(td, "c.csv")
            with open(pa, "wb") as fh:
                fh.write(b'id,note\n1,"x\ny"\n')
            with open(pb, "wb") as fh:
                fh.write(b'id,note\r\n1,"x\ny"\r\n')
            with open(pc, "wb") as fh:
                fh.write(b'id,note\n1,"x\r\ny"\n')
            self.assertEqual(rowmerge.main(["digest", pa]), 0)
            self.assertEqual(rowmerge.main(["compare-digest", pa, pb]), 0)
            self.assertEqual(rowmerge.main(["compare-digest", pa, pc]), 1)

    def test_overflow_and_short_rows_held_without_silent_loss(self):
        base = "id,x\n1,a\n"
        # Two-sided conflicting overflow cells (Codex PR 851 finding)
        res_both = rowmerge.merge_tables(base, "id,x\n1,a,LEFT\n", "id,x\n1,a,RIGHT\n", key="id")
        self.assertFalse(res_both["ok"])
        self.assertEqual(len(res_both["holds"]), 2)
        self.assertTrue(all(h["kind"] == "row-width-mismatch" for h in res_both["holds"]))
        self.assertEqual({h["row_key"] for h in res_both["holds"]}, {"ours:record#1", "theirs:record#1"})
        self.assertEqual(res_both["holds"][0]["ours_value"], "1,a,LEFT")
        self.assertEqual(res_both["holds"][1]["theirs_value"], "1,a,RIGHT")

        # One-sided overflow cell
        res_one = rowmerge.merge_tables(base, "id,x\n1,a,EXTRA\n", base, key="id")
        self.assertFalse(res_one["ok"])
        self.assertEqual(len(res_one["holds"]), 1)
        self.assertEqual(res_one["holds"][0]["kind"], "row-width-mismatch")
        self.assertEqual(res_one["holds"][0]["row_key"], "ours:record#1")

        # Short row (fewer cells than header)
        res_short = rowmerge.merge_tables(base, base, "id,x\n1\n", key="id")
        self.assertFalse(res_short["ok"])
        self.assertEqual(len(res_short["holds"]), 1)
        self.assertEqual(res_short["holds"][0]["kind"], "row-width-mismatch")
        self.assertEqual(res_short["holds"][0]["row_key"], "theirs:record#1")

        # Quoted cell with embedded comma stays quoted in hold report (3 cells, not 4)
        res_quoted = rowmerge.merge_tables(base, 'id,x\n1,"line1\nline2"\n3,"a,b",extra\n', base, key="id")
        self.assertFalse(res_quoted["ok"])
        self.assertEqual(len(res_quoted["holds"]), 1)
        self.assertEqual(res_quoted["holds"][0]["row_key"], "ours:record#2")
        self.assertEqual(res_quoted["holds"][0]["column"], "width:3!=header:2")
        self.assertEqual(res_quoted["holds"][0]["ours_value"], '3,"a,b",extra')

        for newline in ("\n", "\r", "\r\n"):
            record = '3,"a' + newline + 'b",extra'
            result = rowmerge.merge_tables(base, 'id,x\n' + record + '\n', base, key="id")
            self.assertEqual(result["holds"][0]["ours_value"], record)

    def test_strict_git_driver_failure_on_overflow_leaves_ours_intact(self):
        with tempfile.TemporaryDirectory() as td:
            pb = os.path.join(td, "base.csv")
            po = os.path.join(td, "ours.csv")
            pt = os.path.join(td, "theirs.csv")
            ours_bytes = b"id,x\n1,a,LEFT\n"
            with open(pb, "wb") as fh:
                fh.write(b"id,x\n1,a\n")
            with open(po, "wb") as fh:
                fh.write(ours_bytes)
            with open(pt, "wb") as fh:
                fh.write(b"id,x\n1,a,RIGHT\n")
            rc = rowmerge.main(["--git-driver", pb, po, pt, "--key", "id"])
            self.assertEqual(rc, 1)
            with open(po, "rb") as fh:
                self.assertEqual(fh.read(), ours_bytes)


if __name__ == "__main__":
    unittest.main()
