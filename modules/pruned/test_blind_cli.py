"""Run independently in a checkout containing only the public prompt tables."""
import io
import shutil
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pruned


class BlindCLI(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=pruned.HERE)
        self.addCleanup(temp.cleanup)
        self.rows = Path(temp.name)
        for name in ("realms", "reasons", "verdicts", "prompts", "hunt"):
            shutil.copy(Path(pruned.ROWS) / (name + ".csv"), self.rows)
        override = patch.object(pruned, "ROWS", temp.name)
        override.start()
        self.addCleanup(override.stop)

    def render(self, *args):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(pruned.main(args), 0)
        return output.getvalue()

    def test_packet_without_answers(self):
        self.assertIn(",".join(pruned.COLUMNS["prunings"]), self.render("packet"))

    def test_sheet_with_only_prompts(self):
        for path in self.rows.glob("*.csv"):
            if path.name != "prompts.csv":
                path.unlink()
        self.assertIn("trial layer", self.render("hunt", "trial layer"))

    def test_bad_public_schema_still_fails(self):
        (self.rows / "prompts.csv").write_text("wrong\n", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "prompts.csv"):
            self.render("packet")

    def test_full_commands_still_require_answers(self):
        for cmd in ("check", "build"):
            with self.assertRaisesRegex(FileNotFoundError, "prunings.csv"):
                self.render(cmd)


if __name__ == "__main__":
    unittest.main()
