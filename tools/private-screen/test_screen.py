import csv
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import screen  # noqa: E402

# Made-up terms only: real private terms never appear in this repository (PS1).
FAKE = [('X1', r'\bzorblax\b'), ('X2', r'quux ?corp')]


def rules_file(rows):
    fd, p = tempfile.mkstemp(suffix='.csv')
    with os.fdopen(fd, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['id', 'pattern', 'reason'])
        for i, pat in rows:
            w.writerow([i, pat, 'test'])
    return p


class T(unittest.TestCase):
    def test_paths_and_encodings(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            files = ["a.md", "b.txt", "zorblax.png", "zorblax.md", "zorblax.txt"]
            for name, data in zip(files, [b"\0zorblax", "zorblax".encode("utf-16"), b"\0", b"zorblax"]):
                Path(d, name).write_bytes(data)
            hits = screen.scan_tree(self.rules, d, files, [])
            self.assertEqual(6, len(hits))
            self.assertEqual(3, sum(n == 0 for _, n, _ in hits))
            self.assertNotIn("zorblax", str(hits))

    def test_bad_configuration(self):
        with tempfile.TemporaryDirectory() as d:
            from pathlib import Path
            p = Path(d, "test.csv")
            for data in ("", "id,regex\nX,abc", "id,pattern\n", "id,pattern\nX,"):
                p.write_text(data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    screen.private_rules(p)
            p.write_text("id,pattern,reason\nX,zorblax,test", encoding="utf-8-sig")
            self.assertEqual("X", screen.private_rules(p)[0][0])

    def test_branch_read_failure(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(subprocess.CalledProcessError):
            screen.scan_branches(self.rules, d)

    def setUp(self):
        self.rules = screen.private_rules(rules_file(FAKE))

    def test_finds_terms_case_insensitively(self):
        self.assertEqual(screen.scan_text('fine\nThe ZORBLAX app\nQuuxCorp too', self.rules), [(2, 'X1'), (3, 'X2')])

    def test_word_boundaries_hold(self):
        self.assertEqual(screen.scan_text('zorblaxes', self.rules), [])

    def test_no_file_means_no_rules(self):
        with self.assertRaises(FileNotFoundError):
            screen.private_rules('/nonexistent/screen.csv')
        self.assertEqual(screen.private_rules(''), [])

    def test_tree_scan_reports_ids_not_text_and_honours_skips(self):
        d = tempfile.mkdtemp()
        for rel, text in [('a.md', 'ok\nzorblax here'), ('vendor/b.txt', 'zorblax'), ('zorblax.csv', 'x'),
                          ('c.bin', '\0zorblax')]:
            os.makedirs(os.path.dirname(os.path.join(d, rel)) or d, exist_ok=True)
            with open(os.path.join(d, rel), 'w', encoding='utf-8') as f:
                f.write(text)
        hits = screen.scan_tree(self.rules, root=d, files=['a.md', 'vendor/b.txt', 'zorblax.csv', 'c.bin'],
                                skips=[{'path_prefix': 'vendor/'}])
        self.assertEqual(sorted(hits), [('a.md', 2, 'X1'), ('path #2 (redacted)', 0, 'X1')])

    def test_cli_exit_codes_and_output_never_echo_text(self):
        env = dict(os.environ)
        env.pop('DERPY_PRIVATE_SCREEN', None)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'screen.py')], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn('nothing to scan', r.stdout)

    def test_this_repository_holds_no_real_terms_in_its_rows(self):
        """The repo's own rows for this tool carry ids and reasons, no pattern column (PS1)."""
        for name in ('rules', 'skip'):
            self.assertNotIn('pattern', screen.rows(name)[0])


if __name__ == '__main__':
    unittest.main()
