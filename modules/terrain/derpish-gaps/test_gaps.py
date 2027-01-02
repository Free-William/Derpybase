"""Checks for the Derpish gap speedrun: seals, reply splitting, aliases, lint, context, and scorer."""
import csv
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gaps  # noqa: E402


class TestGaps(unittest.TestCase):
    def test_seal_holds(self):
        gaps.check_seal()

    def test_every_element_has_a_node_and_category(self):
        nodes = {r["node"] for r in gaps.rows("tree.csv")}
        cats = {r["cat"] for r in gaps.rows("categories.csv")}
        for e in gaps.rows("elements.csv"):
            self.assertIn(e["node"], nodes)
            self.assertIn(e["cat"], cats)
            self.assertIn(e["predict"], ("K", "L"))

    def test_split_reply(self):
        s, m, o = gaps.split_reply("1. count(#1)\nmissing: who does it\nhello")
        self.assertEqual(s, ["1. count(#1)"])
        self.assertEqual(m, ["who does it"])
        self.assertEqual(o, ["hello"])

    def test_aliases_rows_are_valid_and_disjoint_from_words(self):
        known = {w for w, _ in gaps.words()}
        rows = gaps.alias_rows()
        self.assertGreaterEqual(len(rows), 12)
        seen = set()
        for r in rows:
            a, w = r["alias"].strip().lower(), r["word"].strip().lower()
            self.assertNotIn(a, seen, "duplicate alias %r" % a)
            seen.add(a)
            self.assertNotIn(a, known, "alias %r is already a core word" % a)
            self.assertIn(w, known, "alias %r targets unknown word %r" % (a, w))

    def test_lint_reply_catches_aliases_invented_and_bad_refs(self):
        known = {w for w, _ in gaps.words()}
        reply = "\n".join([
            "#1 = is at least(x; 5)",
            "#2 = once(#1)",
            "#3 = bogus word(#9)",
            "#4 = count(#4)",
            "#5 = ask(user; \"which?\")",
        ])
        res = gaps.lint_reply(reply, known)
        self.assertEqual(res["aliases"], [("is at least", "at least"), ("once", "without repeats")])
        self.assertEqual(res["invented"], ["bogus word"])
        self.assertEqual(res["bad_refs"], [(3, "#9"), (4, "#4")])
        self.assertEqual(res["asks"], 1)

    def test_parent_chain_and_context_opt_in(self):
        tree = {
            "n1": {"node": "n1", "parent": "", "ask": "Find the stags still carrying both antlers."},
            "n2": {"node": "n2", "parent": "n1", "ask": "Which lost the left one first?"},
        }
        self.assertEqual(gaps.parent_chain(tree, "n1"), [])
        self.assertEqual(gaps.parent_chain(tree, "n2"), ["Find the stags still carrying both antlers."])
        p_plain = gaps.forward_prompt(tree["n2"]["ask"], [("count", "how many")])
        p_ctx = gaps.forward_prompt(tree["n2"]["ask"], [("count", "how many")],
                                    context=gaps.parent_chain(tree, "n2"))
        self.assertNotIn("Prior context:", p_plain)
        self.assertIn("Prior context: Find the stags still carrying both antlers.", p_ctx)

    def test_score_handles_empty_judge_and_reports_unjudged_without_leaks(self):
        tree = {r["node"]: r for r in gaps.rows("tree.csv")}
        els = {}
        for e in gaps.rows("elements.csv"):
            els.setdefault(e["node"], []).append(e)
        node = next(iter(tree))
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "forward.csv"), "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["model", "node", "reply"])
                w.writerow(["m1", node, "1. count(xs)"])
            with open(os.path.join(td, "judge.csv"), "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["model", "node", "reply"])
                w.writerow(["m1", node, ""])
            buf = io.StringIO()
            with redirect_stdout(buf):
                gaps.score(td, tree, els)
            self.assertIn("unjudged", buf.getvalue().lower())
            # Now judge only e1 so remaining elements are unjudged, and ensure clean file close
            with open(os.path.join(td, "judge.csv"), "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["model", "node", "reply"])
                w.writerow(["m1", node, "e1: kept"])
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                gaps.score(td, tree, els)
            self.assertTrue(os.path.exists(os.path.join(td, "results.csv")))
            if len(els[node]) > 1:
                self.assertIn("unjudged", buf2.getvalue().lower())


if __name__ == "__main__":
    unittest.main()
