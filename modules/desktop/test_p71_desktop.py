import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen


class DesktopBounds(unittest.TestCase):
    def test_desk_01(self):
        for kind, value in (("menu", "view:team/C:\\test"), ("menu", "open:work/\\test"),
                            ("menu", "url:https://example.invalid/a b"), ("menu", 'url:https://example.invalid/a"b'),
                            ("menu", "go://example.invalid"), ("menu", "go:/bad path"),
                            ("save", "/tmp/test"), ("allow", "share"), ("allow", "agents --install"),
                            ("allow", "ask"), ("allow", "voices --pull")):
            with self.subTest(value=value):
                rows = gen.merged("derpy")
                next(r for r in rows if r["kind"] == kind)["value"] = value
                with self.assertRaises(ValueError):
                    gen.build(rows, "derpy")
        self.assertTrue(gen.build(gen.merged("derpy"), "derpy")[0]["app"]["security"]["csp"])


if __name__ == "__main__":
    unittest.main()
