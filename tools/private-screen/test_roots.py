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
        self.assertEqual(roots.verdict({'a'}, ['a'], ['b']), 'ok')
        self.assertEqual(roots.verdict({'a', 'b'}, ['a'], ['b']), 'retired')
        self.assertEqual(roots.verdict({'b'}, ['a'], ['b']), 'retired')
        self.assertEqual(roots.verdict({'c'}, ['a'], ['b']), 'unrelated')

    def test_rows_hold_one_current_and_one_retired_root(self):
        self.assertEqual(len(roots.roots('current')), 1)
        self.assertEqual(len(roots.roots('retired')), 1)
        self.assertNotEqual(roots.roots('current'), roots.roots('retired'))

    def test_ref_roots_reads_a_real_repository(self):
        d = tempfile.mkdtemp()
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@t')
        for cmd in (['git', 'init', '-q'], ['git', 'commit', '-q', '--allow-empty', '-m', 'root']):
            subprocess.run(cmd, cwd=d, check=True, env=env)
        sha = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=d, capture_output=True, text=True).stdout.strip()
        self.assertEqual(roots.ref_roots('HEAD', cwd=d), {sha})


if __name__ == '__main__':
    unittest.main()
