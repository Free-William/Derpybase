import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import derpybase_mini as k
import semantic_layer as sl

T_MODEL = '2019-01-01T00:00:00Z'
# (who, value, learned_at): person:old is first seen in 2020 and replaced on 2024-03-12 (its first row superseded then)
ADMISSIONS = [('old', 'o1', '2020-01-01'), ('outside', 'x1', '2024-03-01'), ('edge', 'e1', '2024-03-02'),
              ('old', 'o2', '2024-03-12'), ('now', 'n1', '2024-03-31'), ('later', 'l1', '2024-04-01')]


class Window(unittest.TestCase):
    def setUp(self):
        # A real store: keyset reads the audience gate (field rows, the current view), so no hand-built tables
        self.db = k.connect(real_clock=False)
        sl.install(self.db, T_MODEL)
        sl.admit_rows(self.db, 'dict', [('term:id', 'meaning', 'person identifier'), ('term:id', 'type', 'text'),
                                        ('term:id', 'owner', 'first_seen test')], T_MODEL)
        f = 'field:id'
        sl.admit_rows(self.db, 'model', [(f, 'label', 'id'), (f, 'role', 'dimension'), (f, 'entity_kind', 'person'),
                                         (f, 'source_attr', 'id'), (f, 'transform', 'none'),
                                         (f, 'sensitivity', 'internal')], T_MODEL)
        for i, (who, value, day) in enumerate(ADMISSIONS):
            sl.admit_rows(self.db, 'people-%d' % i, [('person:' + who, 'id', value)], day + 'T00:00:00Z',
                          origin='observed')
        rows = self.db.execute("select entity, learned_at, superseded_at from store"
                               " where attr = 'id' and entity glob 'person:*' order by learned_at").fetchall()
        assert [(r[0], r[1][:10], r[2] and r[2][:10]) for r in rows] == [
            ('person:old', '2020-01-01', '2024-03-12'), ('person:outside', '2024-03-01', None),
            ('person:edge', '2024-03-02', None), ('person:old', '2024-03-12', None),
            ('person:now', '2024-03-31', None), ('person:later', '2024-04-01', None)], rows

    def query(self, window='new', cutoff='2024-04-30T23:59Z', audience='internal'):
        return sl.keyset(self.db, f'first_seen(id,{window})', 'person', cutoff,
                         audience, '2024-03-31', _use='tall')

    def test_s0(self):
        answer = self.query()
        self.assertEqual(answer['status'], 'ok', answer)
        first = {}
        for who, day in self.db.execute("select entity, substr(learned_at,1,10) from store"
                                        " where attr = 'id' and entity glob 'person:*' order by learned_at"):
            first.setdefault(who, day)
        expected = sorted(k for k, v in first.items() if '2024-03-02' <= v <= '2024-03-31')
        self.assertEqual(answer['sample'], expected)
        self.assertEqual(answer['atoms'][0]['count'], len(expected))
        self.assertIn('2024-03-02', answer['atoms'][0]['atom'])
        self.assertEqual(self.query(cutoff='2024-03-20T23:59Z')['sample'], ['person:edge'])
        self.assertEqual(self.query('year')['count'], 3)
        self.assertEqual(answer['data_pairs'], [('person','id')])

    def test_refuse(self):
        self.assertNotEqual(self.query('unknown')['status'], 'ok')
        self.assertNotEqual(self.query(audience='public')['status'], 'ok')

    def test_calendar_and_scope(self):
        self.assertEqual(sl._first_window('year', '2024-02-29'), ('2023-03-01', '2024-02-29'))
        answer = sl.keyset(self.db, 'first_seen(id,new) and first_seen(id,year)',
                           'person', '2024-04-30T23:59Z', 'internal', '2024-03-31')
        self.assertEqual(answer['count'], 2)
        self.assertEqual([a['count'] for a in answer['atoms']], [2, 3])
        private = sl.keyset(self.db, 'first_seen(private,new)', 'person', '2024-04-30T23:59Z', 'internal', '2024-03-31')
        self.assertNotEqual(private['status'], 'ok')
        # refused as an unknown field; NB63 round 8: an unknown attribute and an unreadable one read the same
        self.assertEqual(private['status'], "(an attribute not readable by 'internal'): deny by default")
