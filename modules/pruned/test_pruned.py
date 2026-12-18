"""Tests for pruned.py: the seed rows pass, and a planted bad row trips each check."""
import contextlib
import copy
import io
import shutil
import tempfile
from unittest.mock import patch
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pruned  # noqa: E402

DATA = pruned.load()


def first(verdict):
    return next(r for r in DATA["prunings"] if r["verdict"] == verdict)


def trip(mutate, verdict="reopened"):
    d = copy.deepcopy(DATA)
    row = next(r for r in d["prunings"] if r["verdict"] == verdict)
    mutate(row, d)
    return {c for c, _, _ in pruned.check(d)}


class Pruned(unittest.TestCase):
    def test_seed_rows_pass(self):
        self.assertEqual(pruned.check(DATA), [])

    def test_pf1_unknown_reason(self):
        self.assertIn("PF1", trip(lambda r, d: r.update(reason="vibes")))

    def test_pf2_missing_context(self):
        self.assertIn("PF2", trip(lambda r, d: r.update(how_it_happened="")))

    def test_pf3_reopened_without_evidence(self):
        self.assertIn("PF3", trip(lambda r, d: r.update(evidence="")))

    def test_pf4_opening_without_unlocks(self):
        self.assertIn("PF4", trip(lambda r, d: r.update(unlocks=""), "try"))

    def test_pf5_fence_without_reason(self):
        self.assertIn("PF5", trip(lambda r, d: r.update(revisit_if=""), "keep-closed"))

    def test_pf6_uranium_reopened(self):
        self.assertIn("PF6", trip(lambda r, d: r.update(verdict="try", unlocks="glow"), "keep-closed"))

    def test_pf7_reopen_without_change(self):
        self.assertIn("PF7", trip(lambda r, d: r.update(constraint_now="Unchanged"), "try"))

    def test_pf8_duplicate_id(self):
        self.assertIn("PF8", trip(lambda r, d: r.update(id=first("keep-closed")["id"])))

    def test_blind_commands_without_answers(self):
        with tempfile.TemporaryDirectory() as kit:
            for table in ("realms", "reasons", "verdicts", "prompts", "hunt"):
                shutil.copy(os.path.join(pruned.ROWS, table + ".csv"), kit)
            with patch.object(pruned, "ROWS", kit):
                for args, expected in [(["packet"], pruned.packet(DATA)),
                                       (["hunt", "test"], pruned.hunt_sheet(DATA, "test"))]:
                    with contextlib.redirect_stdout(io.StringIO()) as output:
                        self.assertEqual(pruned.main(args), 0)
                    self.assertEqual(output.getvalue(), expected)
                with self.assertRaises(FileNotFoundError) as err:
                    pruned.main(["check"])
                self.assertEqual(os.path.basename(err.exception.filename), "prunings.csv")

    def test_packet_is_blind(self):
        text = pruned.packet(DATA)
        for r in DATA["prunings"]:
            self.assertNotIn(r["closed_off"], text)

    def test_views_fresh(self):
        with open(pruned.DOC, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), pruned.draw_doc(DATA), "PRUNED.md is stale: run pruned.py build")
        with open(pruned.PAGE, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), pruned.draw_page(DATA), "index.html is stale: run pruned.py build")


if __name__ == "__main__":
    unittest.main()
