"""Parent facts and explicit clears must survive wide intake."""
import os
import unittest

from objects_lib import HERE, Objects, gate, read_tall, resolver, spinoffs


class TransposeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Objects(read_tall(os.path.join(HERE, 'rows', 'objects.csv')))
        cls.sp = spinoffs(cls.base)

    def tall(self, name, rows):
        return self.sp[name].transpose(rows, 'supplied', resolver(self.base.by))

    def test_late_parent_and_repeated_reference(self):
        s = self.sp['groups']
        rows = s.project(self.base)[:2]
        expected = [dict(r) for r in rows]
        rows[0]['label'] = ''
        self.assertEqual(s.project(Objects(self.tall('groups', rows))), expected)

    def test_conflict_reaches_gate(self):
        rows = self.sp['groups'].project(self.base)[:2]
        for row in rows:
            row['id'] = 'test_conflict'
        rows[1]['label'] = 'different'
        errors = gate(Objects(self.base.rows + self.tall('groups', rows)))
        self.assertTrue(any('test_conflict.label has two values' in e for e in errors), errors)

    def test_first_only(self):
        s = self.sp['security']
        rows = s.project(self.base)[:2]
        rows[1]['about'], rows[0]['about'] = 'Late', ''
        back = s.project(Objects(self.tall('security', rows)))
        self.assertEqual([r['about'] for r in back], ['Late', ''])

    def test_clear_among_populated_rows(self):
        s = self.sp['field_meta']
        rows = s.project(self.base)[:2]
        rows[1] = {k: v if k in ('dataset', 'field') else '' for k, v in rows[1].items()}
        self.assertEqual(s.project(Objects(self.tall('field_meta', rows))), rows)
