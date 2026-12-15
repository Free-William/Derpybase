"""Compare the actual PR 329 readers with the proposed preflight on disposable copies."""
import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path
from time import perf_counter

from check import ROOT, checked, contracts


def load(path):
    spec = importlib.util.spec_from_file_location("reader", ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


READ = {
    "Core": load("semantic-layer/rowkit/rowkit.py")._read,
    "Mind Palace": lambda p: connect.runners(p, retired=True),
    "Studio": load("semantic-layer/ux/pagekit/pagekit.py").rows,
    "Enterprise": load("modules/dbt-side/dbt_side.py").rows,
}
connect = load("installer/connect.py")


class Contracts(unittest.TestCase):
    def test_readers(self):
        self.assertEqual({s["part"] for s in contracts()}, set(READ))
        for spec in contracts():
            part, fields = spec["part"], spec["fields"]
            read, path = READ[part], ROOT / spec["path"]
            with self.subTest(part=part), tempfile.TemporaryDirectory() as folder:
                start = perf_counter()
                original = read(path)
                middle = perf_counter()
                self.assertEqual(original, checked(path, fields))
                print(part, len(original), "reader/preflight ms",
                      round(1000*(middle-start), 3), round(1000*(perf_counter()-middle), 3))
                copy = Path(folder) / path.name
                header = list(original[0])
                row = list(original[0].values())

                def write(names, values):
                    with copy.open("w", encoding="utf-8", newline="") as out:
                        csv.writer(out).writerows([names, values])

                for value in ("", "café,東京\nsecond line"):
                    write(header[::-1], [*row[:-1], value][::-1])
                    self.assertEqual(read(copy), checked(copy, fields))
                    self.assertEqual(checked(copy, fields)[0][header[-1]], value)
                for label, names, values in (
                    ("duplicate", header + header[-1:], row + ["shadow"]),
                    ("short", header, row[:-1]),
                    ("extra", header, row + ["surplus"]),
                    ("renamed", header[:-1] + ["unknown"], row),
                ):
                    write(names, values)
                    try:
                        projected = read(copy)
                    except (ValueError, SystemExit, KeyError, csv.Error):
                        print(part, label, "reader rejected")
                    else:
                        print(part, label, "reader accepted")
                        if label == "duplicate":
                            self.assertEqual(projected[0][header[-1]], "shadow")
                        if label == "short":
                            self.assertIsNone(projected[0][header[-1]])
                    with self.assertRaises(ValueError):
                        checked(copy, fields)


if __name__ == "__main__":
    unittest.main()
