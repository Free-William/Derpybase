import contextlib
import io
import csv, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import archetypes as A

HERE = Path(__file__).resolve().parent


class T(unittest.TestCase):
    def test_rows_pass(self):
        self.assertEqual(A.check(), 0)

    def test_card_has_no_host(self):
        for r in A.rows("archetypes.csv"):
            self.assertIsNone(A.HOST_WORDS.search(A.card(r["archetype"])))

    def test_duo_counts(self):
        self.assertEqual(len(A.duos("five")), 20)
        self.assertEqual(len(A.duos("seven")), 42)
        self.assertTrue(set(A.duos("five")) <= set(A.duos("seven")))

    def test_host_tags_caught(self):
        for tag in ("gemma4:26b", "qwen3.5", "gpt4o", "Llama3.3", "deepseek-r1"):
            self.assertIsNotNone(A.HOST_WORDS.search("runs on " + tag), tag)

    def test_annotate_never_says_replace(self):
        text = A.chain_packet(["ember", "bramble", "wick"], "TASK", annotate=True)
        turns = text.split("TURN ")[2:]
        for t in turns:
            do = t.split("Do:")[1].split("\n")[0]
            self.assertNotIn("replaces up to", do)
            self.assertIn("never replaces or deletes" if "Final" not in t.split(".")[0] else "Saved options", do)
        self.assertIn("at most 6 points", A.chain_packet(["ember", "bramble"], "T", True, cap=6))

    def test_chain_cli_flag_anywhere(self):
        task = str(HERE / "trials" / "friction-1" / "artifact.md")
        for argv in (["--annotate", "ember", "bramble", task], ["ember", "bramble", task, "--annotate"],
                     ["ember", "--cap", "6", "bramble", task, "--annotate"]):
            r = subprocess.run([sys.executable, str(HERE / "archetypes.py"), "chain", *argv], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Saved options", r.stdout)

    def test_small_and_repeated_sets(self):
        old = A.rows
        def fake(name, members):
            return lambda n: [{"set": "x", "members": members, "source": ""}] if n == "sets.csv" else old(n)
        try:
            A.rows = fake("sets.csv", "wick rivet")
            _, _, arm_rows = A.arms("x")
            self.assertTrue(all(a == "duo" for a, _ in arm_rows))
            self.assertTrue(all(set(n) <= {"wick", "rivet"} for _, n in arm_rows))
            A.rows = fake("sets.csv", "wick wick rivet")
            with self.assertRaises(ValueError):
                A.duos("x")
        finally:
            A.rows = old

    def test_three_member_set_has_one_triple(self):
        old = A.rows
        A.rows = lambda n: [{"set": "x", "members": "wick rivet patch", "source": ""}] if n == "sets.csv" else old(n)
        try:
            _, _, arm_rows = A.arms("x")
        finally:
            A.rows = old
        triples = [frozenset(n) for a, n in arm_rows if a.endswith("triple")]
        self.assertEqual(len(triples), 1)

    def test_lock_rows_refused_when_wrong(self):
        old = A.rows
        cases = {
            "archetypes.csv": lambda r: r + [dict(r[0])],
            "lock.csv": lambda r: [dict(x, status="zombie") if x["archetype"] == "chorus" else x for x in r],
            "folds.csv": lambda r: [dict(x, status="proposed") for x in r],
        }
        for name, bend in cases.items():
            A.rows = lambda n, name=name, bend=bend: bend(old(n)) if n == name else old(n)
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    rc = A.check()
            finally:
                A.rows = old
            self.assertEqual(rc, 1, name)
            self.assertIn("A11", out.getvalue(), name)

    def test_idle_has_only_locked(self):
        live = {a["archetype"] for a in A.locked()}
        for r in A.rows("idle.csv"):
            for col in ("in_field", "joker_off_field", "validator_off_field"):
                self.assertLessEqual({x.strip() for x in r[col].split(",") if x.strip()}, live, r["task_kind"])

    def _broken(self, edit):
        tmp = Path(tempfile.mkdtemp())
        shutil.copytree(A.ROWS, tmp / "rows")
        p = tmp / "rows" / "archetypes.csv"
        rs = list(csv.DictReader(open(p)))
        edit(rs)
        with open(p, "w", newline="") as f:
            w = csv.DictWriter(f, rs[0].keys()); w.writeheader(); w.writerows(rs)
        old = A.ROWS
        A.ROWS = tmp / "rows"
        try:
            return A.check()
        finally:
            A.ROWS = old

    def test_host_name_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[0].update(role="runs on llama")), 1)

    def test_shared_lens_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[1].update(lens=rs[0]["lens"])), 1)

    def test_unknown_home_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[0].update(home="nowhere")), 1)

    def test_move_not_question_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[0].update(off_field_move="Look around.")), 1)


if __name__ == "__main__":
    unittest.main()


def test_three_pass_rows_and_packets():
    import archetypes as a
    passes = a.rows("three-pass.csv")
    assert [p["pass"] for p in passes] == ["1", "2", "3"]
    locked = {r["archetype"] for r in a.rows("lock.csv") if r["status"] == "locked"}
    for c in a.rows("three-pass-casts.csv"):
        kins = [c[k] for k in ("pass1", "pass2", "pass3") if c[k] not in ("-", "plain")]
        assert all(k in locked for k in kins), c
        assert len(kins) == len(set(kins)), c  # passes 2 and 3 are different kin
    p3 = a.pass_packet(3, "rivet", "TASK BODY")
    assert "not the work logs" in p3 and "ticket workflow" in p3 and "TASK BODY" in p3 and "Rivet" in p3
    assert "careful, experienced reviewer" in a.pass_packet(2, "plain", "x")


def test_human_side_rows_reach_packets():
    import archetypes as a
    kinds = [r for r in a.rows("human-side.csv")]
    assert {r["gets_human_side"] for r in kinds} <= {"yes", "no"}
    p = a.pass_packet(1, "plain", "x")
    for r in kinds:
        assert (r["step_kind"] + " (") in p if r["gets_human_side"] == "yes" else (r["step_kind"] + " (") not in p
    assert "human_side" in p and "{kinds}" not in p
