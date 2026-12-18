"""Equivalent workbook encodings should preserve every sheet and finding."""
from pathlib import Path
import tempfile
import unittest
import zipfile

import lint
import team_workbook


class Encodings(unittest.TestCase):
    def test_workbook_matrix(self):
        xml = team_workbook.workbook()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "team.twb"
            path.write_bytes(xml.encode())
            control = lint.lint(str(path))
            self.assertTrue(control["findings"])
            for namespace in ("", ' xmlns="urn:fixture:workbook"'):
                for packed in (True, False):
                    with self.subTest(namespace=namespace, packed=packed):
                        body = xml.replace("<workbook ", "<workbook" + namespace + " ", 1)
                        body = body.replace("</workbook>", '<worksheet xmlns="urn:extension" name="ignore"/></workbook>')
                        data = body.replace("\n", "\r\n").encode("utf-8-sig")
                        if packed:
                            target = path.with_suffix(".twbx")
                            with zipfile.ZipFile(target, "w") as archive:
                                archive.writestr(path.name, data)
                        else:
                            target = path
                            target.write_bytes(data)
                        self.assertEqual(lint.lint(str(target)), control)


if __name__ == "__main__":
    unittest.main()
