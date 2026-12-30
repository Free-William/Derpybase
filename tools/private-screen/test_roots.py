import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roots  # noqa: E402


class T(unittest.TestCase):
    def test_verdicts(self):
        self.assertEqual(roots.verdict({'a'}, ['a']), 'ok')
        self.assertEqual(roots.verdict({'a', 'b'}, ['a']), 'unrelated')
        self.assertEqual(roots.verdict({'b'}, ['a']), 'unrelated')
        self.assertEqual(roots.verdict(set(), ['a']), 'unrelated')

    def test_rows_hold_one_root(self):
        self.assertEqual(len(roots.roots()), 1)

    def test_ref_roots_reads_a_real_repository(self):
        d = tempfile.mkdtemp()
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@t')
        for cmd in (['git', 'init', '-q'], ['git', 'commit', '-q', '--allow-empty', '-m', 'root']):
            subprocess.run(cmd, cwd=d, check=True, env=env)
        sha = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=d, capture_output=True, text=True).stdout.strip()
        self.assertEqual(roots.ref_roots('HEAD', cwd=d), {sha})
        absent = "a" * 40
        self.assertFalse(roots.holds_replaced("HEAD", d, [absent]))
        self.assertTrue(roots.holds_replaced("HEAD", d, [absent, sha]))
        for bad in ("0" * 40, "HEAD", sha[:8], "g" * 40, ""):
            with self.assertRaises(ValueError):
                roots.holds_replaced("HEAD", d, [sha, bad])
        with self.assertRaises(subprocess.CalledProcessError):
            roots.holds_replaced("missing-ref", d, [absent])
        with self.assertRaises(ValueError):
            roots.ref_roots("--all", d)
        with open(os.path.join(d, ".git", "shallow"), "w") as f:
            f.write(sha + "\n")
        with self.assertRaises(ValueError):
            roots.ref_roots("HEAD", d)
        with self.assertRaises(ValueError):
            roots.holds_replaced("HEAD", d, [absent])

    def test_unreadable_ancestry_stops_classification(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t',
                       GIT_COMMITTER_EMAIL='t@t')
            def git(*args):
                return subprocess.run(['git', *args], cwd=d, check=True, env=env,
                                      capture_output=True, text=True).stdout.strip()
            git('init', '-q')
            git('commit', '--allow-empty', '-m', 'parent')
            parent = git('rev-parse', 'HEAD')
            git('commit', '--allow-empty', '-m', 'tip')
            obj = os.path.join(d, '.git', 'objects', parent[:2], parent[2:])
            os.rename(obj, obj + '.hidden')
            with self.assertRaises(subprocess.CalledProcessError):
                roots.holds_replaced('HEAD', d, ['a' * 40])

    def test_sweep_lists_unrelated_branches_but_never_a_protected_one(self):
        import sweep
        d = tempfile.mkdtemp()
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@t')
        run = lambda *c: subprocess.run(['git'] + list(c), cwd=d, check=True, env=env, capture_output=True, text=True).stdout.strip()
        run('init', '-q')
        run('commit', '-q', '--allow-empty', '-m', 'first'); good = run('rev-parse', 'HEAD')
        run('checkout', '-q', '--orphan', 'x'); run('commit', '-q', '--allow-empty', '-m', 'other root'); old = run('rev-parse', 'HEAD')
        run('checkout', '-q', '--orphan', 'y'); run('commit', '-q', '--allow-empty', '-m', 'other'); other = run('rev-parse', 'HEAD')
        run('checkout', '-q', '-B', 'z', good); run('commit', '-q', '--allow-empty', '-m', 'gone'); gone = run('rev-parse', 'HEAD')
        run('commit', '-q', '--allow-empty', '-m', 'on top'); on_top = run('rev-parse', 'HEAD')
        for name, sha in (('master', old), ('fine', good), ('stale', old), ('stranger', other), ('merged-old', on_top),
                          ('open-old', on_top)):
            run('update-ref', 'refs/remotes/origin/' + name, sha)
        real = (roots.roots, sweep.protected)
        roots.roots = lambda: [good]
        sweep.protected = lambda: {'master'}
        try:
            gone_list, report = sweep.to_delete(cwd=d, open_prs={'open-old'}, shas=["a" * 40, gone])
            self.assertEqual(sorted(gone_list), ['merged-old', 'stale', 'stranger'])
            self.assertEqual(report, ['open-old'])
            self.assertEqual((gone_list, report), sweep.to_delete("refs/remotes/origin", d, {"open-old"}, [gone]))
            self.assertTrue(roots.holds_replaced('refs/remotes/origin/merged-old', d, [gone]))
            self.assertFalse(roots.holds_replaced('refs/remotes/origin/fine', d, [gone]))
        finally:
            roots.roots, sweep.protected = real

    def test_replaced_rows_are_full_shas(self):
        for sha in roots.replaced():
            self.assertRegex(sha, r'^[0-9a-f]{40}$')

    def test_missing_pr_list_stops_before_classification(self):
        with tempfile.TemporaryDirectory() as d:
            result = subprocess.run([sys.executable, os.path.join(HERE, "sweep.py"), os.path.join(d, "none")],
                                    cwd=d, capture_output=True)
            self.assertNotEqual(0, result.returncode)
            self.assertFalse(result.stdout)
            self.assertIn(b"FileNotFoundError", result.stderr)

    def test_master_is_protected(self):
        import sweep
        self.assertIn('master', sweep.protected())


if __name__ == '__main__':
    unittest.main()
