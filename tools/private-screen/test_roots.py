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
        for name, sha in (('master', old), ('fine', good), ('stale', old), ('stranger', other)):
            run('update-ref', 'refs/remotes/origin/' + name, sha)
        real = (roots.roots, sweep.protected)
        roots.roots = lambda: [good]
        sweep.protected = lambda: {'master'}
        try:
            self.assertEqual(sorted(sweep.to_delete(cwd=d)), ['stale', 'stranger'])
        finally:
            roots.roots, sweep.protected = real

    def test_master_is_protected(self):
        import sweep
        self.assertIn('master', sweep.protected())


if __name__ == '__main__':
    unittest.main()
