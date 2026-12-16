# SPDX-License-Identifier: Apache-2.0
"""A count alone cannot tell a harmless reordering from a substitution."""
import tempfile
import unittest
from pathlib import Path

from replay import compare, keyed


class Controls(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'origins.csv'
        self.first = self.view('pr,17,Open\nmerge,17,Land\n')

    def view(self, rows):
        self.path.write_text('kind,ref,title\n' + rows, encoding='utf-8')
        return {self.path.name: keyed(self.path)}

    def test_order_is_irrelevant(self):
        self.assertEqual(compare(self.first, self.view('merge,17,Land\npr,17,Open\n')), {})

    def test_same_count_wrong_payload(self):
        result = compare(self.first, self.view('pr,17,Land\nmerge,17,Open\n'))
        self.assertEqual(result['origins.csv'], dict(added=0, removed=0, changed=2, schema=False))

    def test_same_count_wrong_key(self):
        result = compare(self.first, self.view('pr,17,Open\nmerge,18,Land\n'))
        self.assertEqual(result['origins.csv'], dict(added=1, removed=1, changed=0, schema=False))

    def test_double_count_is_refused(self):
        with self.assertRaises(ValueError):
            self.view('pr,17,Open\npr,17,Open\n')


if __name__ == '__main__':
    unittest.main()
