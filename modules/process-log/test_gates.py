import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gates  # noqa: E402

TREE = {
    "any": {"id": "any", "parent": "", "cues": "", "paths": "", "instead_of": ""},
    "build": {"id": "build", "parent": "any", "cues": "build*|add", "paths": "*.py|modules/*", "instead_of": ""},
    "ux": {"id": "ux", "parent": "build", "cues": "panel*", "paths": "*.html", "instead_of": ""},
    "write": {"id": "write", "parent": "any", "cues": "post*", "paths": "*.md", "instead_of": ""},
}
CROWS = [
    {"rule": "S1", "tier": "spine", "phase": "carry", "when": "any", "check": ""},
    {"rule": "B1", "tier": "consult", "phase": "begin", "when": "build", "check": ""},
    {"rule": "X1", "tier": "consult", "phase": "finish", "when": "ux", "check": "run:python x.py"},
    {"rule": "C1", "tier": "consult", "phase": "carry|finish", "when": "write", "check": "ask:another family"},
]
TEXT = {r: {"rule": r + " rule.", "how": r + " how."} for r in ("S1", "B1", "X1", "C1")}
GROWS = [
    {"id": "G1", "gate": "begin", "when": "any", "for": "anyone", "kind": "look", "item": "Words then reading.",
     "check": "", "blocks": "no", "why": "the reading drifted when nobody wrote it down"},
    {"id": "G2", "gate": "finish", "when": "build", "for": "team", "kind": "run", "item": "Tests pass.",
     "check": "run:tests", "blocks": "yes", "why": "broken neighbours were the most common cleanup"},
    {"id": "G3", "gate": "finish", "when": "ux", "for": "team", "kind": "run", "item": "Floor passes.",
     "check": "run:python x.py", "blocks": "yes", "why": "pages passed with basic usability gaps before"},
]


class Situations(unittest.TestCase):
    def test_changed_paths_pick_situations_without_task_words(self):
        self.assertEqual(gates.path_situations(["semantic-layer/ux/studio.html"], TREE), ["ux"])
        self.assertEqual(sorted(gates.path_situations(["modules/a/b.py", "README.md"], TREE)), ["build", "write"])

    def test_task_and_paths_combine_with_ancestors(self):
        live = gates.live_situations((), "post a note", ["x.html"], TREE)
        self.assertEqual(set(live), {"write", "ux", "build", "any"})

    def test_nothing_matched_is_any(self):
        self.assertEqual(gates.live_situations((), "hello", (), TREE), ["any"])

    def test_unknown_situation_is_refused(self):
        with self.assertRaises(ValueError):
            gates.live_situations(("nope",), "", (), TREE)


class Plans(unittest.TestCase):
    def plan(self, gate, live):
        return gates.plan(gate, live, GROWS, CROWS, TEXT)

    def test_carry_holds_only_spine_and_carry_rules(self):
        p = self.plan("carry", ["write", "any"])
        self.assertEqual(p["rules"], ["S1", "C1"])
        self.assertEqual(p["checks"], [])  # carry never runs anything
        self.assertEqual(p["items"], [])

    def test_begin_pulls_begin_rules_and_items(self):
        p = self.plan("begin", ["ux", "build", "any"])
        self.assertEqual(p["rules"], ["B1"])
        self.assertEqual([g["id"] for g in p["items"]], ["G1"])

    def test_finish_pulls_validation_and_dedupes_commands(self):
        p = self.plan("finish", ["ux", "build", "any"])
        self.assertEqual(p["rules"], ["X1"])
        self.assertEqual([g["id"] for g in p["items"]], ["G2", "G3"])
        self.assertEqual([c for _, c in p["checks"]], ["run:python x.py", "run:tests"])

    def test_finish_on_a_plain_task_is_small(self):
        p = self.plan("finish", ["any"])
        self.assertEqual((p["rules"], p["items"]), ([], []))

    def test_render_ends_with_consulted_line(self):
        text = gates.render(self.plan("finish", ["ux", "build", "any"]))
        self.assertIn("Consulted: finish gate(build, ux) -> G2, G3, X1", text)
        self.assertIn("[G2 run, blocks]", text)

    def test_carry_card_shows_spine_titles_only(self):
        p = self.plan("carry", ["write", "any"])
        p["spine"] = ["S1"]
        text = gates.render(p)
        self.assertIn("- S1 S1 rule.\n", text)
        self.assertIn("C1 rule. C1 how.", text)


class Rows(unittest.TestCase):
    def test_step_rows_ride_on_the_carry_card_only(self):
        step = {"id": "G4", "gate": "step", "when": "build", "for": "anyone", "kind": "look", "output": "notes",
                "item": "Check the step before the next.", "check": "", "blocks": "no",
                "why": "misses closed when each step was checked", "trial": "wc"}
        carry = gates.plan("carry", ["build", "any"], GROWS + [step], CROWS, TEXT)
        self.assertEqual([g["id"] for g in carry["items"]], ["G4"])
        self.assertIn("G4", gates.render(carry))
        for gate in ("begin", "finish"):
            items = gates.plan(gate, ["build", "any"], GROWS + [step], CROWS, TEXT)["items"]
            self.assertNotIn("G4", [g["id"] for g in items])
        self.assertEqual(gates.plan("carry", ["write", "any"], GROWS + [step], CROWS, TEXT)["items"], [])
        loud = dict(step, id="G5", output="answer")
        self.assertIn("G5 is a step check", " | ".join(gates.problems(GROWS + [loud], CROWS, TREE)))

    def test_committed_rows_are_clean(self):
        self.assertEqual(gates.problems(), [])

    def test_problems_catch_bad_rows(self):
        bad = dict(GROWS[1], id="G9", gate="middle", kind="poke", when="nowhere", blocks="maybe", why="short",
                   check="ask:x")
        bad["for"] = "someone"
        crows = CROWS + [{"rule": "Z1", "tier": "spine", "phase": "finish", "when": "any", "check": ""}]
        msgs = " | ".join(gates.problems(GROWS + [bad, GROWS[0]], crows, TREE))
        for word in ("G9 gate", "G9 kind", "unknown situation 'nowhere'", "G9 for", "G9 blocks", "G9 needs a why",
                     "G1 repeats", "Z1 is spine"):
            self.assertIn(word, msgs)

    def test_every_consult_rule_has_a_phase_and_finish_has_validation(self):
        p = gates.plan("finish", gates.live_situations((), "add a hover menu to the Studio panel", ()))
        self.assertIn("U5", p["rules"])  # the usability floor waits for the finish gate
        c = gates.plan("carry", gates.live_situations((), "add a hover menu to the Studio panel", ()))
        self.assertNotIn("U5", c["rules"])

    def test_carry_is_smaller_than_todays_brief(self):
        rows = gates.measure(["Will asks: add a compare button to Studio's semantic layer panel and open a PR."])
        self.assertLess(rows[0]["carry"] * 2, rows[0]["today_carried"])


class Running(unittest.TestCase):
    def test_tests_found_next_to_changed_files(self):
        cmds = gates.test_commands(["modules/process-log/rows/gates.csv"])
        self.assertIn("python -m unittest modules/process-log/test_gates.py", cmds)

    def test_script_style_checks_run_as_scripts(self):
        # The box agents' finding: these two ran zero tests under `python -m unittest` and still passed.
        cmds = gates.test_commands(["modules/derpish/findings/metal/metal.py"])
        self.assertIn("python modules/derpish/findings/metal/test_m38.py", cmds)
        self.assertIn("python modules/derpish/findings/metal/test_metal.py", cmds)

    def test_styles_and_zero_test_suites(self):
        with tempfile.TemporaryDirectory(dir=gates.REPO) as d:
            def write(name, text):
                path = os.path.join(d, name)
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
                return os.path.relpath(path, gates.REPO).replace(os.sep, "/")
            empty = write("test_empty.py", "import unittest\n# a TestCase was planned here\n")
            script = write("test_script.py", "import sys\nprint('1/1 ok')\nsys.exit(0)\n")
            main = write("test_main.py", "def main():\n    pass\n\nif __name__ == '__main__':\n    main()\n")
            idle = write("test_idle.py", "def helper():\n    return 1\n")
            self.assertEqual([gates.test_style(p) for p in (empty, script, main, idle)],
                             ["unittest", "script", "script", "none"])
            res, detail = gates.run_check("run:python -m unittest " + empty, [])
            self.assertEqual(res, "fail")
            self.assertIn("zero tests", detail)
            self.assertEqual(gates.run_check("run:python " + script, [])[0], "ok")
            with mock.patch.object(gates, "test_commands", return_value=[gates.test_command(idle)]):
                res, detail = gates.run_check("run:tests", ["x.py"])
            self.assertEqual(res, "fail")
            self.assertIn("runs nothing", detail)

    def test_every_tracked_test_file_runs_something(self):
        files = subprocess.run(["git", "ls-files", "*test_*.py"], cwd=gates.REPO, capture_output=True,
                               text=True).stdout.split()
        idle = [f for f in files if os.path.basename(f).startswith("test_") and gates.test_style(f) == "none"]
        self.assertEqual(idle, [])

    def test_ask_checks_are_listed_never_faked(self):
        self.assertEqual(gates.run_check("ask:another family", []), ("ask", "another family"))


class Receipts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "r.csv")

    def test_receipt_matches_state_and_pass_only(self):
        gates.record([{"at": "t", "gate": "finish", "state": "abc", "situations": "any", "item": "gate",
                       "result": "fail", "task": ""}], self.path)
        self.assertFalse(gates.has_receipt("abc", self.path))
        gates.record([{"at": "t", "gate": "finish", "state": "abc", "situations": "any", "item": "gate",
                       "result": "pass", "task": ""}], self.path)
        self.assertTrue(gates.has_receipt("abc", self.path))
        self.assertFalse(gates.has_receipt("abd", self.path))

    def test_stop_hook_blocks_once_then_lets_go(self):
        with mock.patch.object(gates, "changed_files", return_value=["a.py"]), \
                mock.patch.object(gates, "has_receipt", return_value=False), \
                mock.patch.object(gates, "state", return_value="s"), \
                mock.patch("sys.stderr", new=io.StringIO()) as err:
            self.assertEqual(gates.hook("stop", "{}"), 2)
            self.assertIn("finish", err.getvalue())
            self.assertEqual(gates.hook("stop", json.dumps({"stop_hook_active": True})), 0)

    def test_stop_hook_quiet_when_clean_or_receipted_or_off(self):
        with mock.patch.object(gates, "changed_files", return_value=[]):
            self.assertEqual(gates.hook("stop", "{}"), 0)
        with mock.patch.object(gates, "changed_files", return_value=["a.py"]), \
                mock.patch.object(gates, "has_receipt", return_value=True), \
                mock.patch.object(gates, "state", return_value="s"):
            self.assertEqual(gates.hook("stop", "{}"), 0)
        with mock.patch.dict(os.environ, {"DERPY_GATES": "off"}):
            self.assertEqual(gates.hook("stop", "{}"), 0)

    def test_receipts_live_inside_git_dir(self):
        d = tempfile.mkdtemp()
        if subprocess.run(["git", "init", "-q", d]).returncode:
            self.skipTest("no git")
        self.assertTrue(gates.receipts_path(d).startswith(os.path.realpath(os.path.join(d, ".git"))) or
                        ".git" in gates.receipts_path(d))


class Packet(unittest.TestCase):
    def test_packet_has_three_pasteable_sections(self):
        text = gates.packet()
        self.assertEqual([l for l in text.splitlines() if l.startswith("===")][0][:9], "=== BEGIN")
        self.assertIn("=== CORE", text)
        self.assertIn("=== FINISH", text)
        self.assertNotIn("Check at both ends", text)  # the core is the habits, not the gate habit itself
        self.assertIn("Step check: ", text.split("=== CORE")[1].split("=== FINISH")[0])


class ClaudeHooks(unittest.TestCase):
    def test_repo_settings_fire_both_gates(self):
        with open(os.path.join(gates.REPO, ".claude", "settings.json"), encoding="utf-8") as fh:
            hooks = json.load(fh)["hooks"]
        self.assertIn("hook start", hooks["SessionStart"][0]["hooks"][0]["command"])
        self.assertIn("hook stop", hooks["Stop"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
