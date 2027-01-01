# SPDX-License-Identifier: Apache-2.0
"""The shared mutation runner: strict verdicts, a mirrored temp tree every time, stale rows named.

    python tools/mutate/test_run.py
"""
import ast
import io
import os
import re
import shutil
import stat
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402

LIB = "import os, sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shared'))\nimport base\n\n\ndef half(n):\n    return base.floor(n, 2)\n"
BASE = "def floor(n, d):\n    return n // d\n"
TEST = ("import unittest\nimport lib\n\n\nclass T(unittest.TestCase):\n    def test_half(self):\n"
        "        self.assertEqual(lib.half(10), 5)\n        self.assertEqual(lib.half(7), 3)\n")


class Runner(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.put("pkg/lib.py", LIB)
        self.put("pkg/test_lib.py", TEST)
        self.put("shared/base.py", BASE)
        self.pkg = os.path.join(self.root, "pkg")

    def tearDown(self):
        shutil.rmtree(self.root)

    def put(self, name, text):
        p = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)

    def text(self, name):
        with open(os.path.join(self.root, name), encoding="utf-8") as f:
            return f.read()

    def one(self, old, new, file="lib.py"):
        m = {"file": file, "old": old, "new": new, "why": "x"}
        return run.run_one(self.pkg, m, "python -m unittest", 60, root=self.root)[0]

    def main(self, *args):
        with mock.patch.object(run, "repo_root", lambda folder: self.root):
            return run.main([self.pkg] + list(args))

    def test_a_failed_check_is_caught(self):
        self.assertEqual(self.one("base.floor(n, 2)", "base.floor(n, 3)"), "caught")

    def test_a_syntax_error_is_a_crash_not_a_catch(self):
        self.assertEqual(self.one("return base.floor(n, 2)", "return base.floor(n,"), "crash")

    def test_an_exception_from_the_mutated_code_is_an_error_and_counts(self):
        self.assertEqual(self.one("return base.floor(n, 2)", "return base.flor(n, 2)"), "error")

    def test_an_unchanged_result_survives(self):
        self.assertEqual(self.one("base.floor(n, 2)", "int(n / 2)"), "survived")

    def test_a_neighbour_file_can_be_mutated_and_is_found_by_import(self):
        self.assertEqual(self.one("n // d", "n / d", file="../shared/base.py"), "caught")
        self.assertEqual(self.text("shared/base.py"), BASE)

    def test_a_row_can_name_its_own_suite(self):
        """A row's suite runs instead of the folder's: here only test_other.py, which can't see the break."""
        self.put("pkg/test_other.py", "import unittest\n\n\nclass O(unittest.TestCase):\n    def test_ok(self):\n        pass\n")
        self.put("pkg/mutants.csv", "file,old,new,why,suite\n"
                 "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",seen by lib tests,python -m unittest test_lib\n"
                 "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",unseen by other tests,python -m unittest test_other\n")
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(self.main(), 1)
        self.assertIn("1 of 2 mutants caught", out.getvalue())
        self.assertRegex(out.getvalue(), r"SURVIVED\s+unseen by other tests")

    def test_every_module_mutation_runner_uses_the_shared_runner(self):
        """A runner that edits the real source in place can leave a mutant behind when it is killed, or hand one to a
        commit staged while it runs (PR 170 shipped rule R24's mutant to master that way; PR 186 put it back).
        Every modules/*/mutate.py must be a shim over this runner, which only ever edits a temporary copy."""
        repo = os.path.dirname(os.path.dirname(HERE))
        mods = os.path.join(repo, "modules")
        inplace = [n for n in sorted(os.listdir(mods))
                   if os.path.isfile(os.path.join(mods, n, "mutate.py"))
                   and not re.search(r'"tools",\s*"mutate"', open(os.path.join(mods, n, "mutate.py"), encoding="utf-8").read())]
        self.assertEqual(inplace, [], "these mutate.py files edit the real source; move their mutants to mutants.csv rows")

    def test_links_no_makes_a_real_copy_and_still_leaves_the_source_alone(self):
        """A suite that refuses paths resolving outside the repository (process-log's docs check) needs real copies."""
        self.put("pkg/test_nolinks.py", "import os, unittest\n\n\nclass N(unittest.TestCase):\n"
                 "    def test_no_links(self):\n        up = os.path.dirname(os.path.abspath('.'))\n"
                 "        self.assertFalse(os.path.islink(os.path.join(up, 'shared')))\n")
        self.put("pkg/mutants.csv", "file,old,new,why\nlib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor\n")
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(self.main(), 2)   # with links, the suite's own check fails
        self.put("pkg/mutate.csv", "key,value\nlinks,no\n")
        out = io.StringIO()
        try:
            with mock.patch("sys.stdout", out):
                self.assertEqual(self.main(), 0, out.getvalue())
        finally:
            run.COPY_ONLY = False
        self.assertIn("1 of 1 mutants caught", out.getvalue())
        self.assertEqual(self.text("pkg/lib.py"), LIB)

    def test_old_text_must_occur_exactly_once(self):
        self.assertEqual(self.one("not there", "x"), "stale")
        self.put("pkg/lib.py", LIB + "\n\ndef again(n):\n    return base.floor(n, 2)\n")
        self.assertEqual(self.one("return base.floor(n, 2)", "return 0"), "stale")

    def test_an_absolute_or_escaping_file_is_refused_and_nothing_outside_changes(self):
        outside = tempfile.mkdtemp()
        try:
            target = os.path.join(outside, "harmless.py")
            with open(target, "w", encoding="utf-8") as f:
                f.write("value = 1\n")
            self.assertEqual(self.one("value = 1", "value = 2", file=target), "stale")
            self.assertEqual(self.one("value = 1", "value = 2", file=os.path.relpath(target, self.pkg)), "stale")
            linked = os.path.join(self.pkg, "link")
            created_link = False
            try:
                os.symlink(outside, linked)
                created_link = True
            except OSError:
                try:
                    import _winapi
                    _winapi.CreateJunction(outside, linked)
                    created_link = True
                except (ImportError, AttributeError, OSError):
                    pass
            if created_link:
                self.assertEqual(self.one("value = 1", "value = 2", file="link/harmless.py"), "stale")
            else:
                real = os.path.realpath
                with mock.patch("os.path.realpath", side_effect=lambda p: target if str(p).endswith("harmless.py") else real(p)):
                    self.assertEqual(self.one("value = 1", "value = 2", file="link/harmless.py"), "stale")
            with open(target, encoding="utf-8") as f:
                self.assertEqual(f.read(), "value = 1\n")
        finally:
            if created_link and run.is_link(linked):
                run.unlink(linked)
            shutil.rmtree(outside)

    def test_the_real_source_is_never_touched(self):
        self.one("base.floor(n, 2)", "base.floor(n, 3)")
        self.assertEqual(self.text("pkg/lib.py"), LIB)

    def test_rows_need_file_old_and_why_and_spell_newlines(self):
        self.put("m.csv", "file,old,new,why\nlib.py,return n // 2\\n,,deleted line\n")
        self.assertEqual(run.load(os.path.join(self.root, "m.csv"))[0]["old"], "return n // 2\n")
        self.put("m.csv", "file,old,new,why\nlib.py,return n // 2,,\n")
        with self.assertRaises(ValueError):
            run.load(os.path.join(self.root, "m.csv"))

    def test_settings_rows_set_the_suite(self):
        self.put("pkg/mutate.csv", "key,value\nsuite,python test_lib.py\ntimeout,30\n")
        s = run.settings(self.pkg)
        self.assertEqual((s["suite"], s["timeout"]), ("python test_lib.py", "30"))

    def test_exit_code_is_zero_only_when_every_mutant_is_caught(self):
        self.put("pkg/mutants.csv", "file,old,new,why\nlib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor\n")
        self.assertEqual(self.main(), 0)
        self.put("pkg/mutants.csv", "file,old,new,why\nlib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor\n"
                                    "lib.py,\"base.floor(n, 2)\",int(n / 2),same answer\n")
        self.assertEqual(self.main(), 1)
        self.assertEqual(self.main("--only", "wrong"), 0)

    def test_a_failing_unmutated_suite_stops_the_run(self):
        self.put("shared/base.py", "def floor(n, d):\n    return 0\n")
        self.put("pkg/mutants.csv", "file,old,new,why\nlib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor\n")
        self.assertEqual(self.main(), 2)

    def test_a_zero_test_unmutated_suite_stops_the_run(self):
        self.put("pkg/mutants.csv", "file,old,new,why\nlib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor\n")
        for line in ("Ran 0 tests in 0.000s\n\nOK\n", "=== no tests ran in 0.01s ===\n", "collected 0 items\n"):
            cmd = 'python -c "import sys; sys.stderr.write(%r)"' % line
            self.assertEqual(self.main("--suite", cmd), 2, line)

    def test_repo_root_falls_back_to_runner_parent_outside_git(self):
        with tempfile.TemporaryDirectory() as d:
            runner = os.path.join(d, "tools", "mutate", "run.py")
            mod = os.path.join(d, "modules", "sample")
            os.makedirs(os.path.dirname(runner), exist_ok=True)
            os.makedirs(mod, exist_ok=True)
            with mock.patch.object(run, "__file__", runner):
                self.assertEqual(os.path.realpath(run.repo_root(mod)), os.path.realpath(d))

    def test_a_skipped_test_stops_the_run_unless_allowed_and_then_it_is_partial(self):
        self.put("pkg/test_live.py", "import unittest\n\n\nclass L(unittest.TestCase):\n"
                                     "    @unittest.skip('no Postgres')\n    def test_live(self):\n        pass\n")
        self.put("pkg/mutants.csv", "file,old,new,why\nlib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor\n")
        self.assertEqual(self.main(), 3)
        self.assertEqual(self.main("--allow-skips"), 1)

    def test_skip_counts_read_unittest_and_pytest(self):
        self.assertEqual(run.skipped("Ran 9 tests\n\nOK (skipped=3)"), 3)
        self.assertEqual(run.skipped("FAILED (failures=1, skipped=2)"), 2)
        self.assertEqual(run.skipped("== 5 passed, 4 skipped in 0.1s =="), 4)
        self.assertEqual(run.skipped("Ran 9 tests\n\nOK"), 0)


class NoSymlinks(unittest.TestCase):
    """Windows without the symlink privilege (WinError 1314): files are copied, and cleanup never reaches the source."""
    def test_file_falls_back_to_a_copy(self):
        d = tempfile.mkdtemp()
        src, dst = os.path.join(d, "a.txt"), os.path.join(d, "b.txt")
        with open(src, "w") as f:
            f.write("x")
        with mock.patch("os.symlink", side_effect=OSError(1314, "A required privilege is not held by the client")):
            run.link(src, dst)
        self.assertFalse(os.path.islink(dst))
        with open(dst) as f:
            self.assertEqual(f.read(), "x")
        shutil.rmtree(d)

    def test_cleanup_removes_links_without_following_them(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "keep", "deep"))
        os.makedirs(os.path.join(root, "mod"))
        with open(os.path.join(root, "keep", "deep", "f.txt"), "w") as f:
            f.write("still here")
        with open(os.path.join(root, "mod", "m.py"), "w") as f:
            f.write("")
        with run.mirror(root, "mod", []) as tmp:
            kept = os.path.join(tmp, "keep")
            self.assertTrue(os.path.exists(os.path.join(kept, "deep", "f.txt")))
            if run._can_link_dir(root):
                self.assertTrue(run.is_link(kept))
        self.assertFalse(os.path.exists(tmp))
        self.assertTrue(os.path.exists(os.path.join(root, "keep", "deep", "f.txt")))
        shutil.rmtree(root)

    def test_dir_falls_back_to_junction_then_copy_when_symlink_denied(self):
        d = tempfile.mkdtemp()
        try:
            src = os.path.join(d, "src")
            os.makedirs(src)
            with open(os.path.join(src, "x.txt"), "w", encoding="utf-8") as f:
                f.write("ok")
            calls = []
            fake_winapi = types.SimpleNamespace(CreateJunction=lambda s, dst: calls.append((s, dst)))
            with mock.patch("os.symlink", side_effect=OSError(1314, "no symlink privilege")), \
                    mock.patch.dict(sys.modules, {"_winapi": fake_winapi}):
                run.link(src, os.path.join(d, "junc"))
            self.assertEqual(calls, [(src, os.path.join(d, "junc"))])

            def fail_leaving_empty_dir(s, target):
                os.mkdir(target)
                raise PermissionError(13, "denied")

            bad_winapi = types.SimpleNamespace(CreateJunction=fail_leaving_empty_dir)
            dst = os.path.join(d, "copied")
            with mock.patch("os.symlink", side_effect=OSError(1314, "no symlink privilege")), \
                    mock.patch.dict(sys.modules, {"_winapi": bad_winapi}):
                run.link(src, dst)
            self.assertTrue(os.path.isdir(dst) and not run.is_link(dst))
            with open(os.path.join(dst, "x.txt"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "ok")
        finally:
            shutil.rmtree(d)

    def test_junction_unlink_uses_rmdir_not_rmtree(self):
        with mock.patch("os.path.islink", return_value=False), \
                mock.patch("os.path.isdir", return_value=True), \
                mock.patch("os.rmdir") as rmdir, \
                mock.patch("os.unlink") as unlink:
            run.unlink("fake-junction")
            rmdir.assert_called_once_with("fake-junction")
            unlink.assert_not_called()

    def test_copy_mode_isolates_baseline_and_mutants_across_all_writable_paths(self):
        root = tempfile.mkdtemp()
        obs_dir = tempfile.mkdtemp()
        obs_file = os.path.join(obs_dir, "obs.txt")
        try:
            def put(rel, text):
                p = os.path.join(root, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)

            put("pkg/lib.py", LIB)
            put("shared/base.py", BASE)
            put("sibling/state.txt", "clean")
            put("top.txt", "clean")
            put("extra_keep/keep.txt", "keep")
            put("pkg/mutants.csv",
                "file,old,new,why\n"
                "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor 3\n"
                "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 4)\",wrong divisor 4\n")
            put("pkg/test_lib.py", (
                "import os, shutil, unittest\nimport lib\n\n"
                "ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))\n"
                "OBS = %r\n\n"
                "class T(unittest.TestCase):\n"
                "    def test_isolated_writes(self):\n"
                "        sib = os.path.join(ROOT, 'sibling', 'state.txt')\n"
                "        top = os.path.join(ROOT, 'top.txt')\n"
                "        leaked = os.path.join(ROOT, 'sibling', 'leaked.txt')\n"
                "        keep = os.path.join(ROOT, 'extra_keep', 'keep.txt')\n"
                "        seen = (open(sib).read(), open(top).read(), os.path.exists(leaked), os.path.exists(keep))\n"
                "        with open(OBS, 'a', encoding='utf-8') as fh:\n"
                "            fh.write(repr(seen) + '\\n')\n"
                "        # Dirty sibling (same byte length), top-level file, new files/dirs, and delete an existing dir\n"
                "        open(sib, 'w', encoding='utf-8').write('dirty')\n"
                "        open(top, 'w', encoding='utf-8').write('changed')\n"
                "        open(leaked, 'w', encoding='utf-8').write('leak')\n"
                "        os.makedirs(os.path.join(ROOT, 'new_dir'), exist_ok=True)\n"
                "        open(os.path.join(ROOT, 'new_dir', 'junk.txt'), 'w', encoding='utf-8').write('x')\n"
                "        shutil.rmtree(os.path.join(ROOT, 'extra_keep'))\n"
                "        self.assertEqual(seen, ('clean', 'clean', False, True))\n"
                "        self.assertEqual(lib.half(10), 5)\n"
                "        self.assertEqual(lib.half(7), 3)\n"
            ) % obs_file)

            def deny_junction(s, dst):
                raise PermissionError(13, "denied")

            bad_winapi = types.SimpleNamespace(CreateJunction=deny_junction)
            pkg = os.path.join(root, "pkg")
            with mock.patch("os.symlink", side_effect=OSError(1314, "no symlink privilege")), \
                    mock.patch.dict(sys.modules, {"_winapi": bad_winapi}), \
                    mock.patch.object(run, "repo_root", lambda folder: root):
                rc = run.main([pkg])
            self.assertEqual(rc, 0)
            with open(obs_file, encoding="utf-8") as fh:
                seen_runs = [ln.strip() for ln in fh if ln.strip()]
            # Baseline + 2 mutants = 3 runs; every single run must observe clean state
            self.assertEqual(seen_runs, ["('clean', 'clean', False, True)"] * 3)
            # Real source tree must remain untouched
            def read_rel(rel):
                with open(os.path.join(root, rel), encoding="utf-8") as fh:
                    return fh.read()
            self.assertEqual(read_rel("sibling/state.txt"), "clean")
            self.assertEqual(read_rel("top.txt"), "clean")
            self.assertFalse(os.path.exists(os.path.join(root, "sibling", "leaked.txt")))
            self.assertFalse(os.path.exists(os.path.join(root, "new_dir")))
            self.assertEqual(read_rel("extra_keep/keep.txt"), "keep")
        finally:
            shutil.rmtree(root, ignore_errors=True)
            shutil.rmtree(obs_dir, ignore_errors=True)

    def test_copy_mode_resets_permission_only_changes_on_files_and_dirs(self):
        root = tempfile.mkdtemp()
        obs_dir = tempfile.mkdtemp()
        obs_file = os.path.join(obs_dir, "obs_modes.txt")
        try:
            def put(rel, text):
                p = os.path.join(root, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)

            put("pkg/lib.py", LIB)
            put("shared/base.py", BASE)
            put("sibling/mode_only.txt", "clean")
            sib_dir = os.path.join(root, "sibling")
            mode_file = os.path.join(sib_dir, "mode_only.txt")
            if os.name != "nt":
                os.chmod(mode_file, 0o644)
                os.chmod(sib_dir, 0o755)
            init_file_mode = stat.S_IMODE(os.lstat(mode_file).st_mode)
            init_dir_mode = stat.S_IMODE(os.lstat(sib_dir).st_mode)
            put("pkg/mutants.csv",
                "file,old,new,why\n"
                "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor 3\n"
                "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 4)\",wrong divisor 4\n")
            put("pkg/test_lib.py", (
                "import os, stat, unittest\nimport lib\n\n"
                "ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))\n"
                "OBS = %r\n"
                "INIT_FILE_MODE = %r\n"
                "INIT_DIR_MODE = %r\n\n"
                "class T(unittest.TestCase):\n"
                "    def test_permission_only_isolation(self):\n"
                "        sib_dir = os.path.join(ROOT, 'sibling')\n"
                "        f = os.path.join(sib_dir, 'mode_only.txt')\n"
                "        seen = (stat.S_IMODE(os.lstat(f).st_mode), stat.S_IMODE(os.lstat(sib_dir).st_mode))\n"
                "        with open(OBS, 'a', encoding='utf-8') as fh:\n"
                "            fh.write(repr(seen) + '\\n')\n"
                "        # Permission-only change (content, size, and mtime untouched)\n"
                "        if os.name != 'nt':\n"
                "            os.chmod(f, 0o755)\n"
                "            os.chmod(sib_dir, 0o555)\n"
                "        else:\n"
                "            os.chmod(f, 0o444)\n"
                "        self.assertEqual(seen, (INIT_FILE_MODE, INIT_DIR_MODE))\n"
                "        self.assertEqual(lib.half(10), 5)\n"
                "        self.assertEqual(lib.half(7), 3)\n"
            ) % (obs_file, init_file_mode, init_dir_mode))

            def deny_junction(s, dst):
                raise PermissionError(13, "denied")

            bad_winapi = types.SimpleNamespace(CreateJunction=deny_junction)
            pkg = os.path.join(root, "pkg")
            with mock.patch("os.symlink", side_effect=OSError(1314, "no symlink privilege")), \
                    mock.patch.dict(sys.modules, {"_winapi": bad_winapi}), \
                    mock.patch.object(run, "repo_root", lambda folder: root):
                rc = run.main([pkg])
            self.assertEqual(rc, 0)
            with open(obs_file, encoding="utf-8") as fh:
                seen_runs = [ln.strip() for ln in fh if ln.strip()]
            self.assertEqual(seen_runs, [repr((init_file_mode, init_dir_mode))] * 3)
            self.assertEqual(stat.S_IMODE(os.lstat(mode_file).st_mode), init_file_mode)
            self.assertEqual(stat.S_IMODE(os.lstat(sib_dir).st_mode), init_dir_mode)
        finally:
            if os.name != "nt" and os.path.isdir(os.path.join(root, "sibling")):
                os.chmod(os.path.join(root, "sibling"), 0o755)
            shutil.rmtree(root, ignore_errors=True)
            shutil.rmtree(obs_dir, ignore_errors=True)

    def test_reset_tree_restores_file_when_only_mode_or_uid_differs(self):
        root = tempfile.mkdtemp()
        tmp = tempfile.mkdtemp()
        try:
            src_dir = os.path.join(root, "sibling")
            tmp_dir = os.path.join(tmp, "sibling")
            os.makedirs(src_dir)
            os.makedirs(tmp_dir)
            src_file = os.path.join(src_dir, "state.txt")
            tmp_file = os.path.join(tmp_dir, "state.txt")
            with open(src_file, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("clean")
            shutil.copy2(src_file, tmp_file)
            snap = run._snapshot_tree(tmp)
            rel = os.path.join("sibling", "state.txt")
            orig = snap["files"][rel]
            sz, mt, ct, mode, uid, gid, ino = orig
            # Simulate a mutant changing only the executable bit (0644 -> 0755) or uid (orig -> 0/uid+1)
            real_meta = run._file_meta
            for drifted in ((sz, mt, ct, mode ^ 0o111, uid, gid, ino),
                            (sz, mt, ct, mode, uid + 1, gid, ino)):
                first = [True]

                def fake_meta(st, drifted=drifted, first=first):
                    if first[0]:
                        first[0] = False
                        return drifted
                    return real_meta(st)

                with mock.patch.object(run, "_file_meta", side_effect=fake_meta), \
                        mock.patch.object(run, "_restore_file", wraps=run._restore_file) as spy:
                    run._reset_tree(root, tmp, snap)
                spy.assert_called_once()
                self.assertEqual(spy.call_args.kwargs["exp_uid"], uid)
                self.assertEqual(spy.call_args.kwargs["exp_gid"], gid)
                self.assertEqual(os.lstat(tmp_file).st_uid, uid)
        finally:
            shutil.rmtree(root, ignore_errors=True)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_copy_mode_resets_directory_mtimes_after_child_cleanup(self):
        root = tempfile.mkdtemp()
        obs_dir = tempfile.mkdtemp()
        obs_file = os.path.join(obs_dir, "obs_mtimes.txt")
        try:
            def put(rel, text):
                p = os.path.join(root, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)

            put("pkg/lib.py", LIB)
            put("shared/base.py", BASE)
            put("sibling/state.txt", "clean")
            put("pkg/mutate.csv", "key,value\nsuite,python test_lib.py\n")
            put("pkg/mutants.csv",
                "file,old,new,why\n"
                "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 3)\",wrong divisor 3\n"
                "lib.py,\"base.floor(n, 2)\",\"base.floor(n, 4)\",wrong divisor 4\n")
            pkg_dir = os.path.join(root, "pkg")
            sib_dir = os.path.join(root, "sibling")
            known_pkg_ns = 1_600_000_000_000_000_000
            known_sib_ns = 1_600_000_100_000_000_000
            put("pkg/test_lib.py", (
                "import os\n"
                "PKG = os.path.dirname(os.path.abspath(__file__))\n"
                "ROOT = os.path.abspath(os.path.join(PKG, '..'))\n"
                "SIB = os.path.join(ROOT, 'sibling')\n"
                "ENTRY = (\n"
                "    (os.lstat(ROOT).st_atime_ns, os.lstat(ROOT).st_mtime_ns),\n"
                "    (os.lstat(SIB).st_atime_ns, os.lstat(SIB).st_mtime_ns),\n"
                "    (os.lstat(PKG).st_atime_ns, os.lstat(PKG).st_mtime_ns),\n"
                ")\n"
                "import unittest\nimport lib\n\n"
                "OBS = %r\n"
                "EXP_PKG = %r\n"
                "EXP_SIB = %r\n\n"
                "class T(unittest.TestCase):\n"
                "    def test_dir_mtime_isolation(self):\n"
                "        with open(OBS, 'a', encoding='utf-8') as fh:\n"
                "            fh.write(repr(ENTRY) + '\\n')\n"
                "        # Baseline and each mutant list dirs, create scratch files, and shift atime/mtime\n"
                "        for d in (PKG, SIB, ROOT):\n"
                "            with os.scandir(d) as it:\n"
                "                list(it)\n"
                "        with open(os.path.join(PKG, 'scratch.tmp'), 'w', encoding='utf-8') as fh:\n"
                "            fh.write('scratch')\n"
                "        with open(os.path.join(ROOT, 'root_scratch.tmp'), 'w', encoding='utf-8') as fh:\n"
                "            fh.write('scratch')\n"
                "        for d in (PKG, SIB, ROOT):\n"
                "            st = os.lstat(d)\n"
                "            os.utime(d, ns=(st.st_atime_ns + 5_000_000_000, st.st_mtime_ns + 10_000_000_000))\n"
                "        self.assertEqual(ENTRY[2][1], EXP_PKG)\n"
                "        self.assertEqual(ENTRY[1][1], EXP_SIB)\n"
                "        self.assertEqual(lib.half(10), 5)\n"
                "        self.assertEqual(lib.half(7), 3)\n\n"
                "if __name__ == '__main__':\n"
                "    unittest.main()\n"
            ) % (obs_file, known_pkg_ns, known_sib_ns))
            os.utime(pkg_dir, ns=(known_pkg_ns, known_pkg_ns))
            orig_pkg_ns = os.lstat(pkg_dir).st_mtime_ns
            os.utime(sib_dir, ns=(known_sib_ns, known_sib_ns))
            orig_sib_ns = os.lstat(sib_dir).st_mtime_ns

            def deny_junction(s, dst):
                raise PermissionError(13, "denied")

            bad_winapi = types.SimpleNamespace(CreateJunction=deny_junction)
            with mock.patch("os.symlink", side_effect=OSError(1314, "no symlink privilege")), \
                    mock.patch.dict(sys.modules, {"_winapi": bad_winapi}), \
                    mock.patch.object(run, "repo_root", lambda folder: root):
                rc = run.main([pkg_dir])
            self.assertEqual(rc, 0)
            with open(obs_file, encoding="utf-8") as fh:
                seen_runs = [ast.literal_eval(ln.strip()) for ln in fh if ln.strip()]
            # Baseline + 2 mutants = 3 runs
            self.assertEqual(len(seen_runs), 3)
            # Every OS: mtime on root/sib/pkg and atime on untouched sibling must match across all runs.
            # On POSIX, launching cwd=pkg/test_lib.py does not advance root/pkg atime, so all 6 timestamps match.
            for entry in seen_runs[1:]:
                if os.name != "nt":
                    self.assertEqual(entry, seen_runs[0])
                else:
                    self.assertEqual((entry[0][1], entry[1], entry[2][1]),
                                     (seen_runs[0][0][1], seen_runs[0][1], seen_runs[0][2][1]))
            self.assertEqual(seen_runs[0][2][1], orig_pkg_ns)
            self.assertEqual(seen_runs[0][1][1], orig_sib_ns)
            self.assertFalse(os.path.exists(os.path.join(pkg_dir, "scratch.tmp")))
            self.assertFalse(os.path.exists(os.path.join(root, "root_scratch.tmp")))
        finally:
            shutil.rmtree(root, ignore_errors=True)
            shutil.rmtree(obs_dir, ignore_errors=True)

    def test_reset_tree_restores_dir_mtimes_including_root(self):
        root = tempfile.mkdtemp()
        tmp = tempfile.mkdtemp()
        try:
            for base in (root, tmp):
                os.makedirs(os.path.join(base, "pkg"))
                os.makedirs(os.path.join(base, "sibling"))
                with open(os.path.join(base, "pkg", "lib.py"), "w", encoding="utf-8", newline="\n") as fh:
                    fh.write("x = 1\n")
            pkg_tmp = os.path.join(tmp, "pkg")
            sib_tmp = os.path.join(tmp, "sibling")
            t_pkg = (1_500_000_000_000_000_000, 1_600_000_000_000_000_000)
            t_sib = (1_500_000_100_000_000_000, 1_600_000_100_000_000_000)
            t_root = (1_500_000_200_000_000_000, 1_600_000_200_000_000_000)
            os.utime(pkg_tmp, ns=t_pkg)
            exp_pkg = (os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns)
            os.utime(sib_tmp, ns=t_sib)
            exp_sib = (os.lstat(sib_tmp).st_atime_ns, os.lstat(sib_tmp).st_mtime_ns)
            os.utime(tmp, ns=t_root)
            exp_root = (os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns)
            snap = run._snapshot_tree(tmp)

            # Immediately after snapshot (before baseline), live atime and mtime must already match snap
            # (stat parent before children so Windows NTFS child-lookup atime updates do not skew tmp)
            self.assertEqual((os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns), exp_root)
            self.assertEqual((os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns), exp_pkg)
            self.assertEqual((os.lstat(sib_tmp).st_atime_ns, os.lstat(sib_tmp).st_mtime_ns), exp_sib)

            # Mutate via scratch files in pkg and scratch root, plus timestamp-only shift on sibling
            with open(os.path.join(pkg_tmp, "scratch.tmp"), "w", encoding="utf-8") as fh:
                fh.write("tmp")
            with open(os.path.join(tmp, "root_scratch.tmp"), "w", encoding="utf-8") as fh:
                fh.write("tmp")
            os.utime(sib_tmp, ns=(exp_sib[0] + 5_000_000_000, exp_sib[1] + 10_000_000_000))
            self.assertNotEqual(os.lstat(tmp).st_mtime_ns, exp_root[1])
            self.assertNotEqual(os.lstat(pkg_tmp).st_mtime_ns, exp_pkg[1])
            self.assertNotEqual(os.lstat(sib_tmp).st_mtime_ns, exp_sib[1])

            run._reset_tree(root, tmp, snap, force=(os.path.join("pkg", "lib.py"),))
            self.assertEqual((os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns), exp_root)
            self.assertEqual((os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns), exp_pkg)
            self.assertEqual((os.lstat(sib_tmp).st_atime_ns, os.lstat(sib_tmp).st_mtime_ns), exp_sib)
            self.assertFalse(os.path.exists(os.path.join(pkg_tmp, "scratch.tmp")))
            self.assertFalse(os.path.exists(os.path.join(tmp, "root_scratch.tmp")))
        finally:
            shutil.rmtree(root, ignore_errors=True)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_snapshot_tree_resets_scan_atime_before_baseline(self):
        root = tempfile.mkdtemp()
        tmp = tempfile.mkdtemp()
        try:
            for base in (root, tmp):
                os.makedirs(os.path.join(base, "pkg"))
                with open(os.path.join(base, "pkg", "lib.py"), "w", encoding="utf-8", newline="\n") as fh:
                    fh.write("x = 1\n")
            pkg_tmp = os.path.join(tmp, "pkg")
            old_root = (1_500_000_000_000_000_000, 1_600_000_000_000_000_000)
            old_pkg = (1_500_000_100_000_000_000, 1_600_000_100_000_000_000)
            os.utime(pkg_tmp, ns=old_pkg)
            exp_pkg = (os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns)
            os.utime(tmp, ns=old_root)
            exp_root = (os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns)

            # Simulate kernel relatime advancing directory atime when os.scandir reads it
            real_scandir = os.scandir

            def advancing_scandir(path):
                it = real_scandir(path)
                st = os.lstat(path)
                os.utime(path, ns=(1_700_000_000_000_000_000, st.st_mtime_ns))
                return it

            with mock.patch("os.scandir", side_effect=advancing_scandir):
                snap = run._snapshot_tree(tmp)

            self.assertEqual((os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns), exp_root)
            self.assertEqual((os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns), exp_pkg)
            self.assertEqual(snap["root_meta"][3:5], exp_root)
            self.assertEqual(snap["dirs"]["pkg"][3:5], exp_pkg)

            with mock.patch("os.scandir", side_effect=advancing_scandir):
                run._reset_tree(root, tmp, snap)
            self.assertEqual((os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns), exp_root)
            self.assertEqual((os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns), exp_pkg)
        finally:
            shutil.rmtree(root, ignore_errors=True)
            shutil.rmtree(tmp, ignore_errors=True)

    def test_snapshot_tree_preserves_exact_subsecond_timestamps(self):
        tmp = tempfile.mkdtemp()
        try:
            pkg_tmp = os.path.join(tmp, "pkg")
            os.makedirs(pkg_tmp)
            with open(os.path.join(pkg_tmp, "lib.py"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write("x = 1\n")
            sub_a = 1_600_000_000_123_456_700
            sub_m = 1_600_000_100_234_567_800
            os.utime(pkg_tmp, ns=(sub_a, sub_m))
            native_pkg = (os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns)
            os.utime(tmp, ns=(sub_a, sub_m))
            native_root = (os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns)
            snap_native = run._snapshot_tree(tmp)
            self.assertEqual((os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns), native_root)
            self.assertEqual((os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns), native_pkg)
            self.assertEqual(snap_native["root_meta"][3:5], native_root)
            self.assertEqual(snap_native["dirs"]["pkg"][3:5], native_pkg)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_snapshot_tree_establishes_representable_utime_on_rounding_fs(self):
        root = tempfile.mkdtemp()
        tmp = tempfile.mkdtemp()
        try:
            for base in (root, tmp):
                os.makedirs(os.path.join(base, "pkg"))
                with open(os.path.join(base, "pkg", "lib.py"), "w", encoding="utf-8", newline="\n") as fh:
                    fh.write("x = 1\n")
            pkg_tmp = os.path.join(tmp, "pkg")
            if os.lstat(pkg_tmp).st_mtime_ns % 1_000_000_000 == 0:
                os.utime(pkg_tmp, ns=(1_600_000_000_318_884_500, 1_600_000_100_318_884_500))
            if os.lstat(tmp).st_mtime_ns % 1_000_000_000 == 0:
                os.utime(tmp, ns=(1_600_000_000_318_884_500, 1_600_000_100_318_884_500))
            real_utime = os.utime

            def rounding_utime(path, times=None, *, ns=None, **kw):
                if ns is not None:
                    ns = ((ns[0] // 1_000_000_000) * 1_000_000_000,
                          (ns[1] // 1_000_000_000) * 1_000_000_000)
                return real_utime(path, times, ns=ns, **kw)

            with mock.patch("os.utime", side_effect=rounding_utime):
                snap = run._snapshot_tree(tmp)
                pre_baseline = (
                    os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns,
                    os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns,
                )
                self.assertEqual(pre_baseline, snap["root_meta"][3:5] + snap["dirs"]["pkg"][3:5])
                for t in pre_baseline:
                    self.assertEqual(t % 1_000_000_000, 0)
                with open(os.path.join(tmp, "root_scratch.tmp"), "w", encoding="utf-8") as fh:
                    fh.write("x")
                with open(os.path.join(pkg_tmp, "scratch.tmp"), "w", encoding="utf-8") as fh:
                    fh.write("x")
                real_utime(pkg_tmp, ns=(pre_baseline[2] + 5_000_000_000, pre_baseline[3] + 10_000_000_000))
                real_utime(tmp, ns=(pre_baseline[0] + 5_000_000_000, pre_baseline[1] + 10_000_000_000))
                run._reset_tree(root, tmp, snap)
                after_reset = (
                    os.lstat(tmp).st_atime_ns, os.lstat(tmp).st_mtime_ns,
                    os.lstat(pkg_tmp).st_atime_ns, os.lstat(pkg_tmp).st_mtime_ns,
                )
                self.assertEqual(after_reset, pre_baseline)
        finally:
            shutil.rmtree(root, ignore_errors=True)
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
