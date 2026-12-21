import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rowdiff  # noqa: E402

A = "id,name,qty\n1,apple,3\n2,pear,5\n3,plum,7\n"


def run(ta, tb, key=None):
    ca, ra = rowdiff.read_text(ta)
    cb, rb = rowdiff.read_text(tb)
    return rowdiff.diff(ca, ra, cb, rb, rowdiff.pick_key(ca, ra, cb, rb, key))


class RowDiff(unittest.TestCase):
    def test_reorder_only_is_no_change(self):
        r = run(A, "id,name,qty\n3,plum,7\n1,apple,3\n2,pear,5\n")
        self.assertEqual((r["added"], r["removed"], r["changed"]), ([], [], []))
        self.assertTrue(r["reordered"])

    def test_field_change_named(self):
        r = run(A, A.replace("pear,5", "pear,6"))
        self.assertEqual(r["changed"], [(("2",), "qty", "5", "6")])

    def test_add_remove_by_key(self):
        r = run(A, "id,name,qty\n1,apple,3\n3,plum,7\n4,fig,1\n")
        self.assertEqual([x["id"] for x in r["added"]], ["4"])
        self.assertEqual([x["id"] for x in r["removed"]], ["2"])

    def test_column_reorder_is_no_change(self):
        r = run(A, "qty,id,name\n3,1,apple\n5,2,pear\n7,3,plum\n", key="id")
        self.assertEqual((r["added"], r["removed"], r["changed"], r["cols_added"]), ([], [], [], []))

    def test_column_added(self):
        r = run(A, "id,name,qty,colour\n1,apple,3,red\n2,pear,5,green\n3,plum,7,purple\n")
        self.assertEqual(r["cols_added"], ["colour"])
        self.assertEqual(r["changed"], [])

    def test_duplicate_first_column_falls_back_to_whole_row(self):
        t = "k,v\na,1\na,2\n"
        r = run(t, "k,v\na,2\na,1\na,3\n")
        self.assertIsNone(r["key"])
        self.assertEqual(r["added"], [{"k": "a", "v": "3"}])

    def test_new_file_keys_on_first_column(self):
        r = run("", A)
        self.assertEqual(r["key"], ["id"])
        self.assertEqual(len(r["added"]), 3)

    def test_textconv_ignores_order(self):
        b = "id,name,qty\n3,plum,7\n1,apple,3\n2,pear,5\n"
        self.assertEqual(rowdiff.textconv(A), rowdiff.textconv(b))
        self.assertIn("2 . qty = 5", rowdiff.textconv(A))

    def test_duplicate_header_raises_instead_of_silent_overwrite(self):
        with self.assertRaises(ValueError):
            rowdiff.read_text("a,a\n1,2\n")


if __name__ == "__main__":
    unittest.main()
