"""audit3 follow-up: write_xlsx must store a text value that starts with '=' as text, never as a formula
(a cell like =HYPERLINK(...) or =cmd|... would run when the workbook opens)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None

import send_out


class T:
    def __init__(self, name, names, rows):
        self.name, self.names, self.rows = name, names, rows
        self.meanings, self.entity_id = {}, "id"


@unittest.skipIf(openpyxl is None, "openpyxl isn't installed: write_xlsx refuses without it")
class XlsxFormula(unittest.TestCase):
    def test_equals_text_stays_text(self):
        evil = '=HYPERLINK("http://example.invalid","x")'
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "out.xlsx")
            send_out.write_xlsx([T("t", ["id", "note"], [{"id": "1", "note": evil}])], path)
            ws = openpyxl.load_workbook(path)["t"]
            cell = ws.cell(row=2, column=2)
            self.assertEqual(cell.value, evil)
            self.assertNotEqual(cell.data_type, "f")


if __name__ == "__main__":
    unittest.main()
