# SPDX-License-Identifier: Apache-2.0
"""Q1 measure: every agent step in a gated task leaves a read/wrote/checked row, and the finish gate counts a
missing one as a failure. A planted task in a scratch git repo: two steps with receipts pass, a step without one
fails, and the rule rows are load-bearing (remove the missing-step row and the failure goes unseen)."""
import io
import os
import re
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
        pending = receipts._read(receipts.files(self.repo)[1], receipts.LOG_HEAD)
        self.assertEqual(pending, [])  # spent calls are cleared from the step log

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

    def test_no_begin_mark_fails_closed(self):
        """Finding 4: a branch with no begin mark fails the finish gate (R18) and says how to set one."""
        os.remove(receipts.files(self.repo)[0])
        _commit(self.repo, "a.txt", "a\n")
        note, fails = receipts.finish_failures(cwd=self.repo)
        self.assertIn("no begin mark for branch", note)
        self.assertEqual([f[0] for f in fails], ["R18"])
        self.assertIn("receipts.py begin", fails[0][1])
        buf = io.StringIO()
        with mock.patch.object(gates, "run_check", return_value=("ok", "stubbed")):
            self.assertEqual(gates.run_gate("finish", task="no mark", do_run=True, out=buf, cwd=self.repo), 1)
        self.assertIn("fail R18 no begin mark", buf.getvalue())
        rows = [dict(r, value="pass") if r["id"] == "R18" else r for r in receipts.rule_rows()]
        self.assertEqual(receipts.finish_failures(cwd=self.repo, rows=rows)[1], [])  # the rows can say otherwise
        self.assertEqual(receipts.problems(rows), [])
        rows = [r for r in receipts.rule_rows() if r["id"] != "R18"]
        self.assertTrue(any("begin,missing" in b for b in receipts.problems(rows)))

    def test_each_branch_counts_from_its_own_mark(self):
        _git(self.repo, "checkout", "-q", "-b", "old-work")
        _commit(self.repo, "old.txt", "made before the hook was on\n")
        self.assertEqual(receipts.begin_mark(cwd=self.repo), "")  # this branch has no mark yet
        self.agent_step("a.txt")  # the first tool call marks it, so old.txt is not a step of this task
        self.assertEqual(receipts.finish_failures(cwd=self.repo)[1], [])
        self.assertEqual(len(receipts.steps(cwd=self.repo)), 1)

    def test_check_counts_only_for_the_step_it_ran_in(self):
        """Finding 1: commit 1 made with no check, then a check, then commit 2. The check is commit 2's alone;
        commit 1 keeps an empty checked and fails R14."""
        _commit(self.repo, "a.txt", "a\n")  # step 1, hook saw nothing
        first = _tool(self.repo, "Bash", command="python -m unittest test_x.py")  # runs after step 1
        self.assertEqual([x["checked"] for x in first], [""])
        _commit(self.repo, "b.txt", "b\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m b")
        self.assertEqual(row["checked"], receipts.label("python -m unittest test_x.py"))
        fails = receipts.finish_failures(cwd=self.repo)[1]
        self.assertEqual(len(fails), 1)
        self.assertIn("no checked", fails[0][1])
        sha1 = receipts.steps(cwd=self.repo)[0]
        self.assertTrue(fails[0][1].startswith("step %s" % sha1[:9]))

    def test_two_unsettled_steps_split_their_calls(self):
        """Finding 1, both steps settled at once: the check before commit 1 is commit 1's; commit 2 gets none."""
        _tool(self.repo, "Bash", command="python -m unittest test_x.py")
        _commit(self.repo, "a.txt", "a\n")
        _tool(self.repo, "Read", file_path="a.txt")
        _commit(self.repo, "b.txt", "b\n")
        r1, r2 = _tool(self.repo, "Bash", command="git log")
        self.assertEqual((r1["read"], r1["checked"]), ("", receipts.label("python -m unittest test_x.py")))
        self.assertEqual((r2["read"], r2["checked"]), ("a.txt", ""))

    def test_check_and_commit_in_one_command_counts_for_that_commit(self):
        _tool(self.repo, "Bash", command="git status")  # the hook has seen HEAD
        _commit(self.repo, "a.txt", "a\n")
        (row,) = _tool(self.repo, "Bash", command="python -m unittest t.py && git commit -m a")
        self.assertEqual(row["checked"], receipts.label("python -m unittest t.py && git commit -m a"))

    def test_failed_comment_and_noop_commands_are_not_checks(self):
        """Finding 2: a non-zero exit, an error, a comment-only or no-op command checks nothing (R17-R21)."""
        for resp in ({"exit_code": 1}, {"exitCode": 2}, {"returncode": "1"}, {"error": "boom"},
                     {"is_error": True}, {"interrupted": True}):
            receipts.note({"tool_name": "Bash", "tool_input": {"command": "python -m unittest t.py"},
                           "tool_response": resp}, cwd=self.repo)
        for cmd in ("# not a check", "  # python -m unittest t.py", ":", "true", "true && :", "exit 0",
                    "echo hi\n# python t.py", "cd x # && python t.py"):
            _tool(self.repo, "Bash", command=cmd)
            self.assertEqual(receipts.label(cmd), "", cmd)
        _commit(self.repo, "a.txt", "a\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m a")
        self.assertEqual(row["checked"], "")
        ok = {"stdout": "OK", "stderr": "", "interrupted": False, "isImage": False, "exit_code": 0}
        receipts.note({"tool_name": "Bash", "tool_input": {"command": "python -m unittest t.py # run"},
                       "tool_response": ok}, cwd=self.repo)
        self.assertTrue(receipts.label("echo x\npython t.py").startswith("python sha:"))  # a line is a part
        _commit(self.repo, "b.txt", "b\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m b")
        self.assertTrue(row["checked"].startswith("python sha:"))

    def test_concurrent_writers_lose_no_rows(self):
        """Finding 5: a hook run that settles (read, then rewrite the step log) while another logs a call must
        not drop the other's row. The settle is slowed inside its read-rewrite window."""
        import threading
        import time
        _tool(self.repo, "Bash", command="git status")
        _commit(self.repo, "a.txt", "a\n")
        real_read = receipts._read
        started = threading.Event()

        def slow_read(path, head=receipts.HEAD):
            rows = real_read(path, head)
            if head == receipts.LOG_HEAD:
                started.set()
                time.sleep(0.4)
            return rows

        out = {}
        with mock.patch.object(receipts, "_read", side_effect=slow_read):
            t = threading.Thread(target=lambda: out.setdefault("r", _tool(self.repo, "Bash", command="git log")))
            t.start()
            started.wait(5)
            _tool(self.repo, "Read", file_path="late.md")  # logged under HEAD while the settle is running
            t.join(10)
        self.assertEqual(len(out["r"]), 1)
        log = receipts._read(receipts.files(self.repo)[1], receipts.LOG_HEAD)
        self.assertIn("late.md", [e["what"] for e in log])
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(receipts.files(self.repo)[0]),
                                                     "derpy-receipts.lock")))
        procs = [subprocess.Popen([sys.executable, "-c", (
            "import sys; sys.path.insert(0, %r); import receipts\n"
            "for i in range(15): receipts.note({'tool_name': 'Read', 'tool_input': {'file_path': 'p%%d-%%d' %% (%d, i)}}, cwd=%r)"
        ) % (os.path.dirname(os.path.abspath(receipts.__file__)), n, self.repo)]) for n in range(3)]
        self.assertEqual([p.wait(60) for p in procs], [0, 0, 0])
        log = receipts._read(receipts.files(self.repo)[1], receipts.LOG_HEAD)
        self.assertEqual(len([e for e in log if e["what"].startswith("p")]), 45)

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

    def test_round4_quotes_parens_and_heredocs(self):
        """Round 4 (antigravity at 88d382d): a # or << inside quotes is a word, $(...)/$((...))/NAME=(...) never
        name a command, <<\\EOF bodies are cut, and arithmetic is not a check."""
        L = receipts.label
        self.assertEqual(L('git commit -m "Fixes #123"'), "")
        self.assertEqual(L("python t.py # note").split()[0], "python")
        self.assertEqual(L('echo "a <<EOF"\npython t.py').split()[0], "python")
        for cmd in ("cat <<\\EOF\nSECRETWORD run\nEOF\npython t.py", "TOKEN=(SECRETWORD) python t.py",
                    "echo $((SECRETWORD + 1))", "(( SECRETWORD ))", "x=$(SECRETWORD f) python t.py"):
            self.assertNotIn("SECRETWORD", L(cmd), cmd)
        for cmd in ("echo $((1+1))", "(( 1 ))"):
            self.assertEqual(L(cmd), "", cmd)

    def test_check_after_unhooked_commit_counts_for_the_next_step(self):
        """Round 4 B2: step 2 commits with no hook call; step 3's check must not be credited to step 2."""
        self.agent_step("a.txt")
        _commit(self.repo, "b.txt", "b\n")  # no hook saw this commit
        got = _tool(self.repo, "Edit", file_path="c.txt") + _tool(self.repo, "Bash", command="python test_c.py")
        _commit(self.repo, "c.txt", "c\n")
        got = {x["wrote"]: x["checked"] for x in got + _tool(self.repo, "Bash", command="git commit -m step")}
        self.assertEqual(got.get("b.txt"), "")
        self.assertEqual(got.get("c.txt"), receipts.label("python test_c.py"))

    def test_first_step_test_and_commit_counts_for_that_step(self):
        """Round 4 B2: `check && git commit` as the very first command counts for the commit it made."""
        _tool(self.repo, "Read", file_path="README.md")
        _tool(self.repo, "Edit", file_path="a.txt")
        _commit(self.repo, "a.txt", "a\n")  # the commit the command below made
        got = _tool(self.repo, "Bash", command="python -m unittest t.py && git commit -m a")
        self.assertEqual([(x["wrote"], x["checked"]) for x in got],
                         [("a.txt", receipts.label("python -m unittest t.py && git commit -m a"))])
        self.assertTrue(receipts.checks_then_commits("pytest && git -C x commit -m a"))
        self.assertFalse(receipts.checks_then_commits("git status"))

    def test_round5_substitutions_comments_and_heredocs(self):
        """Round 5 (codex beast + antigravity at 942fafe): a command substitution is never read, so it neither leaks
        nor certifies (R23); a real # after a quoted one is still a comment; a here-document body with an apostrophe
        or a # is cut before comments are looked for."""
        L = receipts.label
        for cmd in ('python check.py $(printf "a"; SECRETWORD b)', 'git commit -m "$(printf a; SECRETWORD b)"',
                    "python x `SECRETWORD`", 'git commit -m "Fixes #123"; # python SECRETWORD.py'):
            self.assertEqual(L(cmd), "", cmd)
        self.assertEqual(L("cat <<EOF\ndon't # x\nEOF\npython t.py").split()[0], "cat+python")
        self.assertEqual(L("python test_a.py # don't skip").split()[0], "python")
        self.assertEqual(L("git commit -m 'Fixes #1' && python t.py").split()[0], "python")
        self.assertEqual(L('python t.py "$(SECRETWORD)"'), "")

    def test_round5_r22_borrows_only_for_check_then_commit(self):
        """Round 5 R22: a commented-out commit, git pull, or commit --dry-run never moves a check back, and an
        unhooked commit in between (H1 -> H2 -> H3) credits the check to the commit it made (H3), not H2."""
        C = receipts.checks_then_commits
        for cmd in ("# git commit -m a", "git pull && python test_c.py", "git commit --dry-run && python t",
                    "python t # && git commit -m a"):
            self.assertFalse(C(cmd), cmd)
        self.assertTrue(C("python t # note\ngit commit -m a"))
        self.assertFalse(C("python t && git commit --dry-run"))
        self.assertFalse(C("git commit -m a && python t"))
        self.agent_step("a.txt")
        _commit(self.repo, "b.txt", "b\n")  # no hook saw this commit (H2)
        got = _tool(self.repo, "Edit", file_path="c.txt")
        _commit(self.repo, "c.txt", "c\n")  # the commit the command below made (H3)
        got += _tool(self.repo, "Bash", command="python test_c.py && git commit -m c")
        got = {x["wrote"]: x["checked"] for x in got}
        self.assertEqual(got.get("b.txt"), "")
        self.assertEqual(got.get("c.txt"), receipts.label("python test_c.py && git commit -m c"))

    def test_round5_commented_commit_does_not_credit_the_unchecked_step(self):
        self.agent_step("a.txt")
        _commit(self.repo, "b.txt", "b\n")  # unchecked, unhooked
        got = _tool(self.repo, "Bash", command="python t.py # git commit -m b")
        self.assertEqual([(x["wrote"], x["checked"]) for x in got], [("b.txt", "")])

    def test_round6_or_flags_and_exact_heredoc_end(self):
        """Round 6 (codex beast at 8c0c5b1): || makes a command unreadable as a check or a commit (R24); --short and
        friends make no commit (R25); a here-document ends only on its exact word, trailing spaces included; $((a);b)
        is a substitution."""
        L, C = receipts.label, receipts.checks_then_commits
        for cmd in ("python t || git commit -m a", "git commit -m a || python t", "true || python t.py",
                    "python t.py || echo x", 'echo "$((a);SECRETWORD)"'):
            self.assertEqual((L(cmd), C(cmd)), ("", False), cmd)
        for cmd in ("python t && git commit --short", "python t && git commit --porcelain",
                    "python t && git merge --no-commit x"):
            self.assertFalse(C(cmd), cmd)
        self.assertTrue(C("python t && git commit -n -m a"))  # -n is --no-verify: it still commits
        self.assertEqual(L("cat <<EOF\nEOF \npython fake\nEOF\n").split()[0], "cat")
        self.assertEqual(L("cat <<END/1\nSECRETWORD\nEND/1\npython t").split()[0], "cat+python")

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

    def test_planted_secret_in_every_shape_never_lands_on_disk(self):
        """A secret planted inside quotes, assignments, env, bash -c, python -c, subshells, pipes, redirects,
        here-documents, newlines, an open quote, a search pattern, an argument passed as a read path, and a hand
        receipt's check and note: neither file holds the secret or any 4+ character piece of it. Names are kept
        only when they are the real executable."""
        s = "Qx7Zr-Vk9Wp"
        shapes = [
            '"my %s" foo' % s, "'a %s' c" % s, 'FOO="x %s z" python t.py' % s, "env API_KEY=%s python t.py" % s,
            'bash -c "python t.py; %s --x"' % s, "python -c 'x = 1\n%s()'" % s,
            "(cd sub && python t.py --k %s)" % s, "printf %s | python t.py" % s, "python t.py 'a||%s z'" % s,
            "python - <<EOF\n%s = 1\nprint(%s)\nEOF\npytest -q" % (s, s), "cat <<-'END'\n\t%s\n\tEND" % s,
            'python t.py --msg "one\n%s two"' % s, "python t.py > %s.log 2>&1" % s, "diff <(python a.py) %s" % s,
            "find . -exec cat {} \\; %s" % s, 'python t.py "%s' % s, "cat <<<%s" % s, "`%s` t.py" % s, ">%s.log python t.py" % s,
            "python t.py # %s\necho ok" % s, "X=$(printf %s) python t.py" % s, "python t.py\nTOKEN='%s' make" % s,
        ]
        for cmd in shapes:
            _tool(self.repo, "Bash", command=cmd)
        _tool(self.repo, "Grep", pattern="password=%s" % s, path="src")
        _tool(self.repo, "Glob", pattern="**/*%s*" % s)
        _tool(self.repo, "Read", file_path="--token=%s" % s)
        _tool(self.repo, "Read", file_path="cat %s" % s)
        _tool(self.repo, "Edit", file_path="https://example.com/?k=%s" % s)
        _commit(self.repo, "a.txt", "a\n")
        (row,) = _tool(self.repo, "Bash", command="git commit -m a")
        names = set(re.sub(r" sha:[0-9a-f]{10}$", "", c) for c in row["checked"].split("|"))
        self.assertEqual(set("+".join(names).split("+")), {"cmd", "python", "bash", "pytest", "cat", "printf",
                                                            "diff", "find", "make"})
        self.assertEqual(row["read"].split("|")[0], "src")
        _commit(self.repo, "b.txt", "b\n")
        receipts.receipt(read="README.md|--key %s" % s, checked="python t.py --token %s|none: %s" % (s, s),
                         cwd=self.repo)
        pieces = {s[i:j] for i in range(len(s)) for j in range(i + 4, len(s) + 1)}
        folder = os.path.dirname(receipts.files(self.repo)[0])
        seen = [os.path.join(folder, f) for f in os.listdir(folder) if f.startswith("derpy-")]
        self.assertTrue(set(receipts.files(self.repo)) <= set(seen))
        for path in seen:
            text = open(path, encoding="utf-8").read()
            self.assertEqual([p for p in pieces if p in text], [], path)
        self.assertEqual(receipts.finish_failures(cwd=self.repo)[1], [])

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
