import io
import json
import os
import shutil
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


def _make_template_repo():
    d = tempfile.mkdtemp()
    if subprocess.run(["git", "init", "-q", d]).returncode:
        shutil.rmtree(d, ignore_errors=True)
        raise unittest.SkipTest("no git")
    for k, v in (("user.name", "Test"), ("user.email", "test@example.com"), ("core.autocrlf", "false")):
        subprocess.run(["git", "config", k, v], cwd=d, check=True)
    with open(os.path.join(d, ".gitignore"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("__pycache__/\n*.pyc\n")
    with open(os.path.join(d, "README.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("hello\n")
    subprocess.run(["git", "add", ".gitignore", "README.md"], cwd=d, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=d, check=True)
    import receipts  # the finish gate fails a branch with no begin mark (receipt rule R18)
    receipts.begin(cwd=d)
    return d


class FailClosedGit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._template = _make_template_repo()
        cls.addClassCleanup(shutil.rmtree, cls._template, ignore_errors=True)

    def _repo(self):
        parent = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, parent, ignore_errors=True)
        dst = os.path.join(parent, "repo")
        shutil.copytree(self._template, dst)
        return dst

    def test_timed_out_diff_on_staged_test_change_withholds_receipt_and_names_command(self):
        repo = self._repo()
        mod = os.path.join(repo, "modules", "demo")
        os.makedirs(mod, exist_ok=True)
        tfile = os.path.join(mod, "test_demo.py")
        with open(tfile, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("import unittest\nclass T(unittest.TestCase):\n    def test_bad(self): self.fail('boom')\n")
        subprocess.run(["git", "add", "modules/demo/test_demo.py"], cwd=repo, check=True)

        real_run = subprocess.run

        def fake_run(cmd, *args, **kwargs):
            if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git" and "diff" in cmd:
                raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 30))
            return real_run(cmd, *args, **kwargs)

        buf = io.StringIO()
        with mock.patch("subprocess.run", side_effect=fake_run):
            rc = gates.run_gate("finish", task="staged test change", do_run=True, out=buf, cwd=repo)
        self.assertEqual(rc, 1)
        out = buf.getvalue()
        self.assertIn("diff", out)
        self.assertIn("timed out", out.lower())
        rpath = gates.receipts_path(repo)
        self.assertFalse(os.path.exists(rpath))

    def test_empty_successful_diff_passes_and_records_receipt(self):
        repo = self._repo()
        buf = io.StringIO()
        rc = gates.run_gate("finish", task="clean tree", do_run=True, out=buf, cwd=repo)
        self.assertEqual(rc, 0)
        self.assertIn("0 changed file", buf.getvalue())
        self.assertTrue(gates.has_receipt(gates.state(repo), gates.receipts_path(repo)))

    def test_staged_test_change_blocks_until_fixed(self):
        repo = self._repo()
        mod = os.path.join(repo, "modules", "demo")
        os.makedirs(mod, exist_ok=True)
        tfile = os.path.join(mod, "test_demo.py")
        with open(tfile, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("import unittest\nclass T(unittest.TestCase):\n    def test_bad(self): self.fail('boom')\n")
        subprocess.run(["git", "add", "modules/demo/test_demo.py"], cwd=repo, check=True)

        buf1 = io.StringIO()
        rc1 = gates.run_gate("finish", task="broken test", do_run=True, out=buf1, cwd=repo)
        self.assertEqual(rc1, 1)
        self.assertFalse(gates.has_receipt(gates.state(repo), gates.receipts_path(repo)))

        with open(tfile, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n")
        subprocess.run(["git", "add", "modules/demo/test_demo.py"], cwd=repo, check=True)

        buf2 = io.StringIO()
        rc2 = gates.run_gate("finish", task="fixed test", do_run=True, out=buf2, cwd=repo)
        self.assertEqual(rc2, 0)
        self.assertIn("1 changed file", buf2.getvalue())
        self.assertTrue(gates.has_receipt(gates.state(repo), gates.receipts_path(repo)))

    def test_git_failures_raise_in_changed_files_and_state(self):
        repo = self._repo()
        real_run = subprocess.run

        def fail_on(subcmd, exc=None, code=128):
            def _run(cmd, *args, **kwargs):
                if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git" and subcmd in cmd:
                    if exc is not None:
                        raise exc(cmd, kwargs.get("timeout", 30))
                    return subprocess.CompletedProcess(cmd, code, "", "fatal: boom\n")
                return real_run(cmd, *args, **kwargs)
            return _run

        with mock.patch("subprocess.run", side_effect=fail_on("diff", subprocess.TimeoutExpired)):
            with self.assertRaises(gates.GitError) as cm:
                gates.changed_files(repo)
            self.assertIn("diff", str(cm.exception))

        with mock.patch("subprocess.run", side_effect=fail_on("ls-files", code=2)):
            with self.assertRaises(gates.GitError) as cm:
                gates.changed_files(repo)
            self.assertIn("ls-files", str(cm.exception))

        with mock.patch("subprocess.run", side_effect=fail_on("rev-parse", subprocess.TimeoutExpired)):
            with self.assertRaises(gates.GitError):
                gates.state(repo)

        with mock.patch("subprocess.run", side_effect=fail_on("diff", subprocess.TimeoutExpired)):
            with self.assertRaises(gates.GitError):
                gates.state(repo)

        with mock.patch("subprocess.run", side_effect=fail_on("rev-parse", subprocess.TimeoutExpired)):
            with self.assertRaises(gates.GitError):
                gates.receipts_path(repo)

        nonrepo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, nonrepo, ignore_errors=True)
        self.assertTrue(gates.receipts_path(nonrepo).endswith(os.path.join(".derpybase", "gates.csv")))
        with self.assertRaises(gates.GitError):
            gates.changed_files(nonrepo)
        with mock.patch("subprocess.run", side_effect=fail_on("rev-parse", code=2)):
            with self.assertRaises(gates.GitError):
                gates.receipts_path(repo)

    def test_state_failure_during_finish_withholds_receipt(self):
        repo = self._repo()
        buf = io.StringIO()
        with mock.patch.object(gates, "state", side_effect=gates.GitError(["diff", "HEAD"], "timed out after 120s")):
            rc = gates.run_gate("finish", task="state timeout", do_run=True, out=buf, cwd=repo)
        self.assertEqual(rc, 1)
        self.assertIn("diff HEAD", buf.getvalue())
        self.assertFalse(os.path.exists(gates.receipts_path(repo)))

    def test_transient_changed_files_error_stops_before_checks_and_withholds_receipt(self):
        repo = self._repo()
        buf = io.StringIO()
        err = gates.GitError(["diff", "--name-only", "-z", "HEAD"], "timed out after 120s")
        with mock.patch.object(gates, "changed_files", side_effect=err):
            rc = gates.run_gate("finish", task="transient timeout", do_run=True, out=buf, cwd=repo)
        self.assertEqual(rc, 1)
        self.assertIn("diff --name-only", buf.getvalue())
        self.assertNotIn("Running checks:", buf.getvalue())
        self.assertFalse(os.path.exists(gates.receipts_path(repo)))

    def test_optional_merge_base_raises_on_fatal_git_error(self):
        nonrepo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, nonrepo, ignore_errors=True)
        with self.assertRaises(gates.GitError) as cm:
            gates._optional_merge_base(nonrepo)
        self.assertIn("rev-parse", str(cm.exception))

    def test_optional_missing_base_ref_and_mirror_master(self):
        repo = self._repo()
        subprocess.run(["git", "checkout", "-q", "-b", "feat"], cwd=repo, check=True)
        for ref in ("master", "main"):
            subprocess.run(["git", "branch", "-D", ref], cwd=repo, capture_output=True)
        self.assertEqual(gates.changed_files(repo), [])

        # Set mirror/master at initial commit, then add a new commit on feat
        head0 = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(["git", "update-ref", "refs/remotes/mirror/master", head0], cwd=repo, check=True)
        with open(os.path.join(repo, "committed.py"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("x = 1\n")
        subprocess.run(["git", "add", "committed.py"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "add file"], cwd=repo, check=True)
        self.assertEqual(gates.changed_files(repo), ["committed.py"])

    def test_staged_only_change_detected_even_if_working_tree_matches_head(self):
        repo = self._repo()
        s0 = gates.state(repo)
        readme = os.path.join(repo, "README.md")
        with open(readme, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("staged change\n")
        subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
        with open(readme, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("hello\n")
        self.assertEqual(gates.changed_files(repo), ["README.md"])
        self.assertNotEqual(gates.state(repo), s0)

    def test_untracked_file_content_edit_invalidates_state(self):
        repo = self._repo()
        p = os.path.join(repo, "draft.py")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("v = 1\n")
        s1 = gates.state(repo)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("v = 2\n")
        s2 = gates.state(repo)
        self.assertNotEqual(s1, s2)

    def test_unicode_and_spaced_filenames_survive_and_run_tests(self):
        repo = self._repo()
        mod = os.path.join(repo, "modules", "my mod")
        os.makedirs(mod, exist_ok=True)
        spaced_test = os.path.join(mod, "test_space.py")
        uni_file = os.path.join(mod, "caf\u00e9.py")
        with open(spaced_test, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("import unittest\nclass S(unittest.TestCase):\n    def test_unicode_out(self):\n        print('ok \u00b7 \u2014 \u2713')\n        self.assertTrue(True)\n")
        with open(uni_file, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("x = '\u00b7 \u2014'\n")
        subprocess.run(["git", "add", "modules/my mod/caf\u00e9.py"], cwd=repo, check=True)

        files = gates.changed_files(repo)
        self.assertIn("modules/my mod/test_space.py", files)
        self.assertIn("modules/my mod/caf\u00e9.py", files)
        res, detail = gates.run_check("run:tests", files, cwd=repo)
        self.assertEqual(res, "ok", detail)
        # UTF-8 diff content in state() works cleanly across Windows/Linux locales
        self.assertEqual(len(gates.state(repo)), 16)

    def test_status_carry_and_stop_hook_fail_closed_on_git_error(self):
        err_exc = gates.GitError(["diff", "--name-only", "-z", "HEAD"], "timed out after 120s")
        with mock.patch.object(gates, "changed_files", side_effect=err_exc), \
                mock.patch("sys.stdout", new=io.StringIO()) as out:
            rc = gates.main(["status"])
            self.assertEqual(rc, 1)
            self.assertNotIn("clean", out.getvalue())
            self.assertIn("diff", out.getvalue())

        with mock.patch.object(gates, "changed_files", side_effect=err_exc), \
                mock.patch("sys.stderr", new=io.StringIO()) as err:
            rc = gates.main(["carry"])
            self.assertEqual(rc, 1)
            self.assertIn("diff", err.getvalue())

        with mock.patch.object(gates, "changed_files", side_effect=err_exc), \
                mock.patch("sys.stderr", new=io.StringIO()) as err:
            self.assertEqual(gates.hook("stop", "{}"), 2)
            self.assertIn("diff", err.getvalue())
            self.assertEqual(gates.hook("stop", json.dumps({"stop_hook_active": True})), 0)

    def test_git_timeout_configuration_and_validation(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DERPY_GATES_GIT_TIMEOUT", None)
            self.assertEqual(gates.git_timeout(), gates.DEFAULT_GIT_TIMEOUT)
            self.assertGreaterEqual(gates.git_timeout(), 60.0)
            self.assertEqual(gates.git_timeout(180), 180.0)
        with mock.patch.dict(os.environ, {"DERPY_GATES_GIT_TIMEOUT": "240"}):
            self.assertEqual(gates.git_timeout(), 240.0)
        for bad in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                gates.git_timeout(bad)
        with mock.patch.dict(os.environ, {"DERPY_GATES_GIT_TIMEOUT": "nope"}):
            with self.assertRaises(ValueError):
                gates.git_timeout()
            with mock.patch("sys.stderr", new=io.StringIO()) as err:
                self.assertEqual(gates.main(["status"]), 1)
                self.assertIn("timeout", err.getvalue().lower())
        with mock.patch("sys.stderr", new=io.StringIO()) as err:
            self.assertEqual(gates.main(["status", "--git-timeout", "0"]), 1)
            self.assertIn("timeout", err.getvalue().lower())

    def test_unreadable_untracked_file_raises_git_error(self):
        repo = self._repo()
        p = os.path.join(repo, "locked.txt")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("secret\n")
        real_open = open

        def deny_locked(path, *args, **kwargs):
            if os.path.abspath(str(path)) == os.path.abspath(p):
                raise PermissionError("access denied")
            return real_open(path, *args, **kwargs)

        with mock.patch("builtins.open", side_effect=deny_locked):
            with self.assertRaises(gates.GitError) as cm:
                gates.state(repo)
        self.assertIn("locked.txt", str(cm.exception))

    def test_cli_git_timeout_reaches_subprocess(self):
        seen = []

        def fake_run(cmd, *args, **kwargs):
            if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "git":
                seen.append(kwargs.get("timeout"))
                if "rev-parse" in cmd:
                    return subprocess.CompletedProcess(cmd, 1, "", "")
                return subprocess.CompletedProcess(cmd, 0, "", "")
            raise AssertionError("unexpected cmd: %r" % (cmd,))

        with mock.patch("subprocess.run", side_effect=fake_run), \
                mock.patch("sys.stdout", new=io.StringIO()):
            rc = gates.main(["status", "--git-timeout", "180"])
        self.assertEqual(rc, 0)
        self.assertTrue(seen and all(t == 180.0 for t in seen))



class C57GateFixes(unittest.TestCase):
    def test_authoring_with_screenshot_keeps_floor_but_capture_alone_does_not(self):
        live = gates.live_situations((), "Build a new Studio menu and capture a screenshot", ())
        self.assertIn("G17", [g["id"] for g in gates.plan("finish", live)["items"]])
        self.assertNotIn("ux", gates.live_situations((), "Capture a screenshot of the menu", ()))

    def test_png_alongside_ux_html_does_not_bypass_g17(self):
        live = gates.live_situations((), "", ["apps/studio/index.html", "apps/studio/screenshot.png"])
        self.assertIn("ux", live)
        p = gates.plan("finish", live)
        self.assertIn("G17", [g["id"] for g in p["items"]])

    def test_g13_does_not_contradict_p75(self):
        g13 = [g for g in gates.gate_rows() if g["id"] == "G13"][0]
        self.assertNotIn("run python tools/regen_bundles.py", g13["item"].lower())
        self.assertIn("P75", g13["item"])

    def test_live_situations_normalizes_for_ids(self):
        live = gates.live_situations((" UX ",), "", ())
        self.assertIn("ux", live)


if __name__ == "__main__":
    unittest.main()
