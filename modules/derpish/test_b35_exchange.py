"""Exchange raw groups between separate modules and retain eager SQL failures."""
import json
import sqlite3
import unittest

import compile as cp
import derpish as dl
from test_all_holds import program, eager_date
from test_b35_mixed_keys import _three_engines


class Exchange(unittest.TestCase):
    def test_disputed_arithmetic(self):
        rows = [dict(order=k, receipt=1, revision=1, units=n)
                for k, n in [(7, 10), (7, 11), (8, 20)]]
        for pack, task, scope, op, args in [
            ('receipt-scope', 'group receipts', 'business/receipt scope', 'look up', 'group|1'),
            ('order-disputes', 'invoice batch', 'business/order disputes', 'field', 'group|"total"'),
        ]:
            lang = dl.Language(packs=[pack])
            key = program(lang, 'increment probe', 'm|k', [
                ('group', 'look up', 'm|k'), ('qty', op, args), ('answer', 'plus', 'qty|1')])
            readers = _three_engines(lang, *key)
            for source, make, _ in _three_engines(lang, task, scope):
                for batch in (rows, rows[::-1]):
                    groups = make(batch)
                    for target, read, held in readers:
                        with self.subTest(pack=pack, source=source, target=target):
                            self.assertEqual(read(groups, 8), 21)
                            result = read(groups, 7)
                            self.assertIsInstance(result, held)
                            self.assertEqual((result.kind, result.note),
                                             ('disagree', 'receipt quantities differ'))

    def test_raw_maps(self):
        lang = dl.Language(packs=['receipt-replay'])
        lookup = program(lang, 'lookup probe', 'm|k', [('answer', 'look up', 'm|k')])
        readers = _three_engines(lang, *lookup)
        rows = [dict(id=1, rev=1, units=10), dict(id=True, rev=1, units=20)]
        maps = {name: produce(rows) for name, produce, _ in
                _three_engines(lang, 'receipt report', 'tables/replay')}
        for source, groups in maps.items():
            for target, read, _ in readers:
                with self.subTest(source=source, target=target):
                    self.assertEqual((read(groups, 1), read(groups, True)), (10, 20))
                    self.assertEqual(read(groups, 1.0).kind, 'missing')
            with self.subTest(source=source):
                self.assertEqual(json.dumps(dl._jsonable(groups)), '[[1, 10], [true, 20]]')
                for other in maps.values():
                    self.assertIs(dl.same_value(groups, other), True)
        self.assertIs(type(maps['loaded']), type(maps['interpreter']))

    def test_row_argument(self):
        lang = dl.Language()
        program(lang, 'row probe', 'r', [('answer', 'always', 'r')])
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(x)')
        db.executemany('INSERT INTO cases VALUES (?)', [('bad',), ('2026-01-01',)])
        for guarded in (False, True):
            steps = [('x', 'field', 'row|"x"')] + eager_date() + [
                ('inner', 'new row', '"day"|day'),
                ('flag' if guarded else 'answer', 'row probe', 'inner')]
            if guarded:
                steps += [('obj', 'new row', '"flag"|flag'),
                          ('guard', 'is whole number', 'x'),
                          ('answer', 'held when', 'guard|obj|"guard"')]
            key = program(lang, 'outer probe', 'row', steps)
            with self.subTest(guarded=guarded):
                with self.assertRaises(ValueError):
                    dl.run(lang, *key, {'row': {'x': 'bad'}})
                result = db.execute(cp.to_sql(lang, *key, 'cases')).fetchall()
                self.assertEqual(result, [(None, 'SQL cannot read date form us'),
                                          ('{"flag":true}' if guarded else 1, None)])

    def test_guard_without_field_hold_predicate(self):
        # Exercise both serializers independently of always's own NULL predicate.
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        compiler = cp._TableSQL(dl.Language(), 'tables', 'cases')
        compiler.depth = 1
        for reason, eager in [("'invalid'", None), (None, "'invalid'"), (None, 'NULL')]:
            field = ('1', None, reason, eager)
            row = cp._SqlRow('new', fields={'v': field + (None,)}, held='0')
            layers = cp._Layers()
            cp._serialize_row_json(row, {}, {}, layers, ('cases', None, []), 'probe')
            _, guard, note, _, limit = layers[0]
            self.assertIsNone(limit)
            table_row = cp._TRowVal('new', fields={'v': cp._TScalar(*field)}, held='0')
            scalar = compiler._trow_serialize_json(table_row, 'probe')
            result = db.execute('SELECT %s, %s, %s, %s' %
                                (guard, note, scalar.val, scalar.reason)).fetchone()
            expected = ((None, None, '{"v":1}', None) if eager == 'NULL'
                        else (1, 'invalid', None, 'invalid'))
            self.assertEqual(result, expected)

    def test_only_chosen_row_contributes_errors(self):
        lang = dl.Language()
        program(lang, 'row probe', 'r', [('answer', 'always', 'r')])
        key = program(lang, 'branch probe', 'row', [
            ('x', 'field', 'row|"x"'), ('skip', 'is', 'x|"skip"'),
            ('date', 'read date', 'x|"us"'), ('bad', 'new row', '"date"|date'),
            ('nested', 'new row', '"inner"|bad'), ('good', 'new row', '"flag"|skip'),
            ('chosen', 'either', 'skip|good|nested'), ('answer', 'row probe', 'chosen')])
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(x)')
        db.executemany('INSERT INTO cases VALUES (?)', [('skip',), ('bad',)])
        self.assertIs(dl.run(lang, *key, {'row': {'x': 'skip'}}), True)
        self.assertEqual(db.execute(cp.to_sql(lang, *key, 'cases')).fetchall(),
                         [(1, None), (None, 'SQL cannot read date form us')])

    def test_partial_export(self):
        lang = dl.Language()
        key = program(lang, 'sum probe', 'xs', [('answer', 'total of', 'xs')])
        ns = {}
        exec(cp.to_python(lang, *key), ns)
        other = {}
        exec(cp.to_python(lang, *key), other)
        for producer, reader in [(ns, vars(dl)), (vars(dl), ns), (ns, other)]:
            part = producer['Counted'](value=40, held=1)
            size = reader['Counted'](value=8, held=1)
            self.assertEqual(reader['counted_total']([part, 5]), dict(value=45, held=1))
            self.assertEqual(reader['divide_each']({'k': part}, {'k': size})['k'],
                             dict(value=5, held=1))
            self.assertNotIsInstance(dict(part), reader['Counted'])

    def test_overwritten_date(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(x)')
        db.executemany('INSERT INTO cases VALUES (?)', [('bad',), ('2026-01-01',)])
        program(lang, 'row probe', 'r', [('answer', 'always', 'r')])
        for op, args in [('new row', '"day"|day'), ('with', 'row|"day"|day')]:
            for end, arg in [('row probe', 'obj'), ('field', 'obj|"day"'), ('with', 'obj|"k"|2')]:
                if op == end == 'with':
                    continue  # the input table has no declared JSON shape
                with self.subTest(op=op, end=end):
                    key = program(lang, 'overwrite probe', 'row', [
                        ('x', 'field', 'row|"x"')] + eager_date() + [
                        ('old', op, args), ('updated', 'with', 'old|"day"|1'),
                        ('obj', 'with', 'updated|"k"|2'), ('answer', end, arg)])
                    with self.assertRaises(ValueError):
                        dl.run(lang, *key, {'row': {'x': 'bad'}})
                    self.assertEqual(db.execute(cp.to_sql(lang, *key, 'cases')).fetchall(),
                                     [(None, 'SQL cannot read date form us'),
                                      ('{"day":1,"k":2}' if end == 'with' else 1, None)])

    def test_projection(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x)')
        for op, args in [('new row', '"day"|day'), ('with', 'row|"day"|day')]:
            for field in ['day', 'other']:
                pred = program(lang, 'day probe', 'row', [
                    ('x', 'field', 'row|"x"'), *eager_date(),
                    ('old', op, args), ('updated', 'with', f'old|"{field}"|1'),
                    ('obj', 'with', 'updated|"extra"|2'),
                    ('v', 'field', f'obj|"{field}"'), ('answer', 'is whole number', 'v')])
                for mode in ['direct', 'count where']:
                    key = pred if mode == 'direct' else program(
                        lang, 'batch probe', 'rows', [('answer', mode, 'rows|day probe')])
                    engines = _three_engines(lang, *key)
                    sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
                    for x in ['2026-01-01', 'bad']:
                        with self.subTest(op=op, field=field, mode=mode, x=x):
                            db.execute('DELETE FROM cases')
                            db.execute('INSERT INTO cases VALUES (1, ?)', (x,))
                            arg = {'x': x} if mode == 'direct' else [{'x': x}]
                            for _, run, _ in engines:
                                if x == 'bad':
                                    self.assertRaises(ValueError, run, arg)
                                else:
                                    self.assertEqual(run(arg), 1)
                            expected = (None, 'SQL cannot read date form us') if x == 'bad' else (1, None)
                            self.assertEqual(db.execute(sql).fetchone(), expected)
