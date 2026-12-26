import sys
import sqlite3
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import semantic_layer as sl


class Window(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
          create table sem_fields(entity_kind, field, source_attr, sensitivity, approval);
          insert into sem_fields values ('person','id','id','internal','approved');
          create table sem_edges(from_entity,to_entity,kind,approval);
          create table store(entity,attr,learned_at,superseded_at,approval,valid_from,valid_to);
        """)
        for who, day, until in [('old','2020-01-01','2024-03-12'),('old','2024-03-12',None),
                                ('edge','2024-03-02',None),('outside','2024-03-01',None),
                                ('now','2024-03-31',None),('later','2024-04-01',None)]:
            self.db.execute("insert into store values (?, 'id', ?, ?, 'approved', null, null)",
                            ('person:'+who, day, until))

    def query(self, window='new', cutoff='2024-04-30', audience='internal'):
        return sl.keyset(self.db, f'first_seen(id,{window})', 'person', cutoff,
                         audience, '2024-03-31', _use='tall')

    def test_s0(self):
        answer = self.query()
        self.assertEqual(answer['status'], 'ok', answer)
        first = {}
        for who, day in self.db.execute("select entity, learned_at from store order by learned_at"):
            first.setdefault(who, day)
        expected = sorted(k for k, v in first.items() if '2024-03-02' <= v <= '2024-03-31')
        self.assertEqual(answer['sample'], expected)
        self.assertEqual(answer['atoms'][0]['count'], len(expected))
        self.assertIn('2024-03-02', answer['atoms'][0]['atom'])
        self.assertEqual(self.query(cutoff='2024-03-20')['sample'], ['person:edge'])
        self.assertEqual(self.query('year')['count'], 3)
        self.assertEqual(answer['data_pairs'], [('person','id')])

    def test_refuse(self):
        self.assertNotEqual(self.query('unknown')['status'], 'ok')
        self.assertNotEqual(self.query(audience='public')['status'], 'ok')

    def test_calendar_and_scope(self):
        self.assertEqual(sl._first_window('year', '2024-02-29'), ('2023-03-01', '2024-02-29'))
        answer = sl.keyset(self.db, 'first_seen(id,new) and first_seen(id,year)',
                           'person', '2024-04-30', 'internal', '2024-03-31')
        self.assertEqual(answer['count'], 2)
        self.assertEqual([a['count'] for a in answer['atoms']], [2, 3])
        self.assertNotEqual(sl.keyset(self.db, 'first_seen(private,new)', 'person',
                                      '2024-04-30', 'internal', '2024-03-31')['status'], 'ok')
