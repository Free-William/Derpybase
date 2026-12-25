# SPDX-License-Identifier: Apache-2.0
"""Q1 measure: every agent step in a gated task leaves a read/wrote/checked row, and the finish gate counts a
missing one as a failure. A planted task in a scratch git repo: two steps with receipts pass, a step without one
fails, and the rule rows are load-bearing (remove the missing-step row and the failure goes unseen)."""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gates  # noqa: E402
import receipts  # noqa: E402


def _git(repo, *args):
    subprocess.run(["git"] + list(args), cwd=repo, check=True, capture_output=True)


def _commit(repo, name, text):
    with open(os.path.join(repo, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    _git(repo, "add", name)
    _git(repo, "commit", "-q", "-m", "step " + name)


def _tool(repo, name, **inp):
    return receipts.note({"tool_name": name, "tool_input": inp}, cwd=repo)


class PlantedTask(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        if subprocess.run(["git", "init", "-q", self.repo]).returncode:
            raise unittest.SkipTest("no git")
        for k, v in (("user.name", "Test"), ("user.email", "test@example.com"), ("core.autocrlf", "false")):
            _git(self.repo, "config", k, v)
        _commit(self.repo, "README.md", "hello\n")
        receipts.begin(cwd=self.repo)

    def agent_step(self, name, check="python -m unittest test_x.py"):
        """One step as Claude Code would do it with the hook on: read, edit, test, commit."""
        _tool(self.repo, "Read", file_path="README.md")
        _tool(self.repo, "Edit", file_path=name)
        _tool(self.repo, "Bash", command=check)
        _commit(self.repo, name, name + "\n")
        return _tool(self.repo, "Bash", command="git commit -m step")

    def test_two_steps_with_receipts_pass(self):
        r1 = self.agent_step("a.txt")
        r2 = self.agent_step("b.txt", check="python gates.py check")
        L = receipts.label
        self.assertEqual([(x["read"], x["wrote"], x["checked"]) for x in r1 + r2],
                         [("README.md", "a.txt", L("python -m unittest test_x.py")),
                          ("README.md", "b.txt", L("python gates.py check"))])
        self.assertRegex(r1[0]["checked"], r"^python sha:[0-9a-f]{10}$")
        note, fails = receipts.finish_failures(cwd=self.repo)
        self.assertEqual(fails, [])
        self.assertIn("2 step(s) since the begin mark, 0 without", note)

    def test_step_without_receipt_fails_the_finish_gate(self):
        self.agent_step("a.txt")
        self.agent_step("b.txt")
        _commit(self.repo, "c.txt", "made with the hook off\n")
        note, fails = receipts.finish_failures(cwd=self.repo)
        self.assertEqual(len(fails), 1)
        self.assertEqual(fails[0][0], "R14")
        self.assertIn("no receipt", fails[0][1])
        self.assertIn("3 step(s) since the begin mark, 1 without", note)

    def test_hand_receipt_completes_the_step(self):
        _commit(self.repo, "c.txt", "made by an agent with no hook\n")
        self.assertEqual(len(receipts.finish_failures(cwd=self.repo)[1]), 1)
        row = receipts.receipt(read="README.md", checked="python check.py", cwd=self.repo)
        self.assertEqual(row["wrote"], "c.txt")  # from git, not from the agent
        self.assertEqual(receipts.finish_failures(cwd=self.repo)[1], [])

    def test_receipt_with_no_check_is_not_whole(self):
        _tool(self.repo, "Read", file_path="README.md")
        _commit(self.repo, "a.txt", "a\n")
        _tool(self.repo, "Bash", command="git commit -m a")
        fails = receipts.finish_failures(cwd=self.repo)[1]
        self.assertEqual(len(fails), 1)
        self.assertIn("no checked", fails[0][1])

    def test_git_and_unlisted_tools_check_nothing(self):
        _tool(self.repo, "Bash", command="git status")
        _tool(self.repo, "Bash", command="cd /tmp && ls")
        _tool(self.repo, "WebFetch", url="https://example.com")
        _commit(self.repo, "a.txt", "a\n")
        (row,) = _tool(self.repo, "Bash", command="git log")
        self.assertEqual((row["read"], row["checked"]), ("", ""))
        _tool(self.repo, "Bash", command="cd sub && python -m unittest t.py")
        _commit(self.repo, "b.txt", "b\n")
        (row,) = _tool(self.repo, "Bash", command="git log")
        self.assertEqual(row["checked"], receipts.label("cd sub && python -m unittest t.py"))
        self.assertTrue(row["checked"].startswith("python sha:"))

    def test_no_begin_mark_means_not_gated(self):
        os.remove(receipts.files(self.repo)[0])
        _commit(self.repo, "a.txt", "a\n")
        note, fails = receipts.finish_failures(cwd=self.repo)
        self.assertEqual(fails, [])
        self.assertIn("no begin mark", note)

    def test_each_branch_counts_from_its_own_mark(self):
        _git(self.repo, "checkout", "-q", "-b", "old-work")
        _commit(self.repo, "old.txt", "made before the hook was on\n")
        self.assertEqual(receipts.begin_mark(cwd=self.repo), "")  # this branch has no mark yet
        self.agent_step("a.txt")  # the first tool call marks it, so old.txt is not a step of this task
        self.assertEqual(receipts.finish_failures(cwd=self.repo)[1], [])
        self.assertEqual(len(receipts.steps(cwd=self.repo)), 1)

    def test_pending_check_does_not_cross_branches(self):
        """The reviewer's case: a check run on branch A, then a switch to branch B and a commit with no check.
        B's step must fail R14, not borrow A's check."""
        _git(self.repo, "checkout", "-q", "-b", "task-a")
        _tool(self.repo, "Bash", command="python -m unittest test_x.py")  # pending on A, no commit yet
        _git(self.repo, "checkout", "-q", "-b", "task-b")
        _tool(self.repo, "Read", file_path="README.md")  # marks B
        _commit(self.repo, "b.txt", "b\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m b")
        self.assertEqual((row["task"], row["checked"]), ("task-b", ""))
        fails = receipts.finish_failures(cwd=self.repo)[1]
        self.assertEqual([f[0] for f in fails], ["R14"])
        self.assertIn("no checked", fails[0][1])
        _git(self.repo, "checkout", "-q", "task-a")  # A's pending check is still A's
        _commit(self.repo, "a.txt", "a\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m a")
        self.assertEqual(row["checked"], receipts.label("python -m unittest test_x.py"))
        self.assertEqual(receipts.finish_failures(cwd=self.repo)[1], [])

    def test_new_begin_mark_drops_pending_calls(self):
        _tool(self.repo, "Bash", command="python -m unittest test_x.py")
        receipts.begin(cwd=self.repo, force=True)
        _commit(self.repo, "a.txt", "a\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m a")
        self.assertEqual(row["checked"], "")
        self.assertEqual([f[0] for f in receipts.finish_failures(cwd=self.repo)[1]], ["R14"])

    def test_receipt_from_another_task_does_not_count(self):
        _git(self.repo, "checkout", "-q", "-b", "task-a")
        self.agent_step("a.txt")  # receipt for this commit, written under task-a
        _git(self.repo, "checkout", "-q", "-b", "task-b", "HEAD~1")
        receipts.begin(cwd=self.repo)
        _git(self.repo, "merge", "-q", "--ff-only", "task-a")  # task-a's commit is now a step of task-b
        fails = receipts.finish_failures(cwd=self.repo)[1]
        self.assertEqual(len(fails), 1)
        self.assertIn("no receipt", fails[0][1])

    def test_secret_arguments_never_land_on_disk(self):
        secret = "sk-live-9f8e7d6c5b4a"
        _tool(self.repo, "Bash", command="API_TOKEN=%s python deploy.py --password hunter2-%s" % (secret, secret))
        _tool(self.repo, "Grep", pattern="password=%s" % secret)
        _tool(self.repo, "Read", file_path="README.md")
        pending = open(receipts.files(self.repo)[1], encoding="utf-8").read()
        self.assertNotIn(secret, pending)
        _commit(self.repo, "a.txt", "a\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m a")
        self.assertRegex(row["checked"], r"^python sha:[0-9a-f]{10}$")
        self.assertRegex(row["read"], r"^search sha:[0-9a-f]{10}\|README.md$")
        for path in receipts.files(self.repo):
            self.assertNotIn(secret, open(path, encoding="utf-8").read())
            self.assertNotIn("API_TOKEN", open(path, encoding="utf-8").read())

    def test_hook_fast_path_and_fails_open(self):
        _tool(self.repo, "WebFetch", url="https://example.com")
        self.assertFalse(os.path.exists(receipts.files(self.repo)[1]))  # unlisted tool: nothing written
        _tool(self.repo, "Bash", command="python t.py")
        with mock.patch.object(receipts, "settle", side_effect=AssertionError("settled")):
            self.assertEqual(_tool(self.repo, "Bash", command="python t.py"), [])  # HEAD unchanged: no settle
        err = io.StringIO()
        with mock.patch.object(receipts, "note", side_effect=RuntimeError("boom secret-arg")), \
                mock.patch.object(sys, "stdin", io.StringIO("{}")), mock.patch.object(sys, "stderr", err), \
                mock.patch.dict(os.environ, {"DERPY_GATES": "on"}):
            self.assertEqual(receipts.main(["hook"]), 0)
        self.assertIn("receipts hook: skipped this call (RuntimeError)", err.getvalue())
        self.assertNotIn("secret-arg", err.getvalue())

    def test_rule_row_removed_is_caught(self):
        """The mutant: without the missing-step row the gate goes blind, and the row check says so."""
        _commit(self.repo, "c.txt", "no receipt\n")
        rows = [r for r in receipts.rule_rows() if r["kind"] != "missing"]
        self.assertEqual(receipts.finish_failures(cwd=self.repo, rows=rows)[1], [])
        self.assertTrue(any("missing,step,fail" in b for b in receipts.problems(rows)))
        self.assertEqual(receipts.problems(), [])

    def test_finish_gate_holds_on_a_missing_receipt(self):
        _commit(self.repo, "c.txt", "no receipt\n")
        buf = io.StringIO()
        with mock.patch.object(gates, "run_check", return_value=("ok", "stubbed")):
            rc = gates.run_gate("finish", task="planted", do_run=True, out=buf, cwd=self.repo)
        self.assertEqual(rc, 1)
        self.assertIn("fail R14 step", buf.getvalue())
        receipts.receipt(checked="python check.py", cwd=self.repo)
        buf = io.StringIO()
        with mock.patch.object(gates, "run_check", return_value=("ok", "stubbed")):
            rc = gates.run_gate("finish", task="planted", do_run=True, out=buf, cwd=self.repo)
        self.assertEqual(rc, 0, buf.getvalue())


if __name__ == "__main__":
    unittest.main()
