# SPDX-License-Identifier: Apache-2.0
"""Check the generated M and its compressed text rows without Power BI Desktop."""
import base64
import json
import os
import re
import sqlite3
import tempfile
import unittest
import zlib

from your_layer import _embedded

MODEL = """table Flags
\tcolumn active
\t\tdataType: boolean
\t\tsourceColumn: active

\tcolumn label
\t\tdataType: string
\t\tsourceColumn: label

\tpartition Flags = m
\t\tmode: import
\t\tsource =
\t\t\t\tPostgreSQL.Database("demo", "demo")
"""


class Embedded(unittest.TestCase):
    def embed(self, values):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "flags.db")
            db = sqlite3.connect(path)
            try:
                db.execute("CREATE TABLE Flags(active, label TEXT)")
                db.executemany("INSERT INTO Flags VALUES (?, '0')", [(v,) for v in values])
                db.commit()
            finally:
                db.close()
            return _embedded(MODEL, None, path)

    def test_logical_values_and_null(self):
        result = self.embed([1, 0, None, "TRUE", "false"])
        self.assertIn('{"active", type logical}', result)
        blob = re.search(r'Binary.FromText\("([^"]+)"', result).group(1)
        rows = json.loads(zlib.decompress(base64.b64decode(blob), -15))
        self.assertEqual(rows, [[v, "0"] for v in ("true", "false", None, "true", "false")])

    def test_invalid_boolean(self):
        for value in ("", "maybe", 2):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "active"):
                self.embed([value])


if __name__ == "__main__":
    unittest.main()
