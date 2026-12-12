"""Tests for pages/build.py: the real rows pass, and each known-bad row is caught.

  python pages/test_build.py
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


class RealTree(unittest.TestCase):
    def test_rows_clean_and_blocks_fresh(self):
        pages, things, members = build.load()
        self.assertEqual(build.problems(pages, things, members), [])
        self.assertEqual(build.main(['--check']), 0)

    def test_menu_marks_the_current_page(self):
        pages, _, _ = build.load()
        bar = build.menu(pages, 'pages/ai.md')
        self.assertIn('**AI improvement**', bar)
        self.assertIn('[Home](../README.md)', bar)
        self.assertNotIn('(ai.md)', bar)

    def test_map_joins_shared_parts(self):
        pages, things, members = build.load()
        svg = build.module_map(pages, things, members)
        self.assertIn('class="link"', svg)
        self.assertIn('prefers-reduced-motion', svg)
        self.assertIn('prefers-color-scheme: dark', svg)


class KnownBad(unittest.TestCase):
    """Copy the tree's rows and pages, break one thing, and expect a named problem."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for sub in ('pages', 'modules'):
            os.makedirs(os.path.join(self.tmp, sub))
        shutil.copytree(build.ROWS, os.path.join(self.tmp, 'pages', 'rows'))
        pages, things, _ = build.load()
        for path in [p['path'] for p in pages] + [t['path'].split('#')[0] for t in things]:
            full = os.path.join(self.tmp, path)
            if path.endswith('/'):
                os.makedirs(full, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(full), exist_ok=True)
                open(full, 'w').close()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def append(self, name, line):
        with open(os.path.join(self.tmp, 'pages', 'rows', name), 'a', encoding='utf-8') as f:
            f.write(line + '\n')

    def problems(self):
        return build.problems(*build.load(self.tmp), root=self.tmp)

    def test_clean_copy_is_clean(self):
        self.assertEqual(self.problems(), [])

    def test_unknown_part(self):
        self.append('members.csv', 'studio,no-such-part')
        self.assertTrue(any('unknown part' in p for p in self.problems()))

    def test_unknown_page(self):
        self.append('members.csv', 'nowhere,kernel')
        self.assertTrue(any('unknown page' in p for p in self.problems()))

    def test_part_listed_twice(self):
        self.append('things.csv', 'kernel,Again,kernel/README.md,dup')
        self.assertTrue(any('listed twice' in p for p in self.problems()))

    def test_part_on_no_page(self):
        self.append('things.csv', 'orphan,Orphan,kernel/README.md,placed nowhere')
        self.assertTrue(any('orphan sits on no page' in p for p in self.problems()))

    def test_missing_path(self):
        self.append('things.csv', 'ghost,Ghost,nowhere/README.md,gone')
        self.append('members.csv', 'core,ghost')
        self.assertTrue(any('path not found' in p for p in self.problems()))

    def test_new_module_must_be_placed(self):
        os.makedirs(os.path.join(self.tmp, 'modules', 'brand-new'))
        open(os.path.join(self.tmp, 'modules', 'brand-new', 'module.csv'), 'w').close()
        self.assertTrue(any('module brand-new has no row' in p for p in self.problems()))

    def test_repeated_membership(self):
        self.append('members.csv', 'core,kernel')
        self.assertTrue(any('repeats' in p for p in self.problems()))

    def test_page_without_block_is_refused(self):
        with self.assertRaises(ValueError):
            build.replace_block('no markers here', 'menu', 'x')


if __name__ == '__main__':
    unittest.main()
