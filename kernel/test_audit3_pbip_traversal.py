# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""audit3 AG-P1-12d: write_pbip's folder mode never writes outside its output folder.

Antigravity (on 1abf99e1) found write_pbip joined a table's unvalidated source file name onto out_dir/data. Every data
file name now goes through _with_data_files -> _file_names -> _safe_file (NB71d round 2), which replaces path
separators. This witnesses that for traversal-shaped names on both path conventions.
Run: python3 test_audit3_pbip_traversal.py
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "fixtures", "bi"))
import bi_roundtrip as b  # noqa: E402
import make_fixtures as mf  # noqa: E402

NAMES = ("../escape.csv", "../../escape.csv", "..\\..\\escape.csv", "/tmp/escape-abs.csv", "C:\\escape\\x.csv",
         "data/../../escape.csv", "..", ".")


class PbipTraversal(unittest.TestCase):
    def test_source_file_names_stay_inside_the_output_folder(self):
        for name in NAMES:
            root = tempfile.mkdtemp()
            try:
                out = os.path.join(root, "nest", "pbi")
                ir = mf.three_state()
                fact = [t for t in ir["tables"] if t.get("rows")][0]
                fact["source"] = dict(fact.get("source") or {}, file=name)
                b.write_pbip(dict(ir, pbi_data_folder="C:/data"), out)
                outside = [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs
                           if not os.path.realpath(os.path.join(d, f)).startswith(os.path.realpath(out) + os.sep)]
                self.assertEqual(outside, [], name)
                data = os.listdir(os.path.join(out, "data"))
                self.assertTrue(all(os.sep not in f and f not in (".", "..") for f in data), (name, data))
                self.assertEqual(len(data), len([t for t in ir["tables"] if t.get("rows") is not None]), (name, data))
                self.assertFalse(os.path.exists("/tmp/escape-abs.csv"))
            finally:
                shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
