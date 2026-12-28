"""B35 paired-holds and cross-field probes, including correction boundaries."""
from itertools import permutations, product
import sqlite3
import unittest

import compile as cp
import derpish as dl
from test_counted_totals import paths


PACKS = [
    ('bi', 'site pooled means', 'business/reporting', 'site', 'n', 'mean'),
    ('receipt-replay', 'receipt report', 'tables/replay', 'id', 'rev', 'units'),
    ('receipt-scope', 'group receipts', 'business/receipt scope', 'order', 'revision', 'units'),
    ('order-disputes', 'invoice batch', 'business/order disputes', 'order', 'revision', 'units'),
]


def program(lang, name, takes, steps):
    key = name, 'tables'
    lang.programs[key] = dict(program=name, scope='tables', takes=takes, gives='answer',
                              says='probe {1}', about='test', source='B35')
    lang.steps[key] = [dict(program=name, scope='tables', step=str(i), name=n, word=w, args=a)
                       for i, (n, w, a) in enumerate(steps, 1)]
    return key


def eager_date(name='day'):
    # ISO errors now travel as holds. Keep an eager failure on the bad rows
    # by selecting a non-ISO format that SQLite must reject explicitly.
    return [('ok', 'is', 'x|"2026-01-01"'), ('fmt', 'either', 'ok|"iso"|"us"'),
            (name, 'read date', 'x|fmt')]


class AllHolds(unittest.TestCase):
    def test_same_note_different_kinds(self):
        for pair in permutations([dl.Held('same', 'missing'), dl.Held('same', 'cannot judge')]):
            self.assertEqual(dl.Held.join(pair), dl.Held('same', 'cannot judge'))

    def test_whole_number_sql(self):
        lang = dl.Language()
        key = 'whole probe', 'tables'
        lang.programs[key] = dict(program=key[0], scope=key[1], takes='row', gives='answer',
                                  says='probe {1}', about='test', source='B35')
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(x)')
        db.executemany('INSERT INTO cases VALUES (?)', [(1,), (0,), (1.0,), (None,)])

        def probe(steps, arg):
            body = [('x', 'field', 'row|"x"')] + steps + [('answer', 'is whole number', arg)]
            lang.steps[key] = [dict(program=key[0], scope=key[1], step=str(i), name=n, word=w, args=a)
                               for i, (n, w, a) in enumerate(body, 1)]
            return db.execute(cp.to_sql(lang, *key, 'cases')).fetchall()

        self.assertEqual(probe([], 'x'), [(1,), (1,), (0,), (0,)])
        checks = [('flag', 'is', 'x|1')]
        self.assertEqual(probe(checks, 'flag'), [(0,)] * 4)
        self.assertEqual(probe(checks + [('choice', 'either', 'flag|flag|x')], 'choice'),
                         [(0,), (1,), (0,), (0,)])
        self.assertEqual(probe([('flag', 'is whole number', 'x')], 'flag'), [(0,)] * 4)
        db.execute('DELETE FROM cases')
        db.executemany('INSERT INTO cases VALUES (?)', [('2026-01-01',), ('bad',), (None,)])
        date = [('day', 'read date', 'x|"iso"')]
        # Invalid ISO dates are ordinary holds. A type predicate can resolve them.
        expected = [(0,)] * 3
        self.assertEqual(probe(date, 'day'), expected)
        self.assertEqual(probe(date + [('flag', 'is', 'day|day')], 'flag'), expected)

    def test_aggregate_predicate_errors(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x)')

        valid = '2026-01-01'
        for op in ('count where', 'any where', 'every where'):
            key = program(lang, 'date batch', 'rows', [('answer', op, 'rows|date probe')])
            for reader, expected in [
                    ([('x', 'field', 'row|"x"'), *eager_date('v')],
                     (None, "SQL cannot read date form us")),
                    ([('v', 'whole number field', 'row|"x"')], (0,))]:
                program(lang, 'date probe', 'row', reader + [('answer', 'is whole number', 'v')])
                db.execute('DELETE FROM cases')
                db.execute("INSERT INTO cases VALUES (1, 'bad')")
                sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
                self.assertEqual(db.execute(sql).fetchone(), expected, op)

            # A valid day settles any or every before the later error.
            steps = [('x', 'field', 'row|"x"'), *eager_date(),
                     ('whole', 'is whole number', 'day'),
                     ('answer', 'is', 'whole|whole' if op == 'any where' else 'whole|1')]
            program(lang, 'date probe', 'row', steps)
            sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
            engines = list(paths(lang, key))
            for values in [[], [valid], ['bad'], [valid, 'bad', 'later']]:
                db.execute('DELETE FROM cases')
                db.executemany('INSERT INTO cases VALUES (?, ?)', reversed(list(enumerate(values))))
                rows = [dict(x=x) for x in values]
                for mode, call, _ in engines:
                    with self.subTest(op=op, mode=mode, values=values):
                        if 'bad' in values:
                            with self.assertRaisesRegex(ValueError, "'bad'"):
                                call(rows=rows)
                            expected = (None, "SQL cannot read date form us")
                        else:
                            expected = (call(rows=rows), None)
                        self.assertEqual(db.execute(sql).fetchone(), expected)

    def test_list_eager_errors(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x)')
        program(lang, 'day probe', 'row', [('x', 'field', 'row|"x"'),
                *eager_date(), ('answer', 'is whole number', 'day')])
        for op, count in [('keep', 'count'), ('in order of', 'count'),
                          ('each', 'count'), ('each', 'count different')]:
            key = program(lang, 'day batch', 'rows', [('items', op, 'rows|day probe'),
                          ('answer', count, 'items')])
            sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
            for values in [[], ['2026-01-01'], ['2026-01-01', 'bad', 'later']]:
                db.execute('DELETE FROM cases')
                db.executemany('INSERT INTO cases VALUES (?, ?)', reversed(list(enumerate(values))))
                rows = [dict(x=x) for x in values]
                for mode, call, _ in paths(lang, key):
                    with self.subTest(op=op, count=count, mode=mode, values=values):
                        if 'bad' in values:
                            with self.assertRaisesRegex(ValueError, "'bad'"):
                                call(rows=rows)
                            expected = (None, "SQL cannot read date form us")
                        else:
                            expected = (call(rows=rows), None)
                        self.assertEqual(db.execute(sql).fetchone(), expected)

    def test_group_eager_error_isolation(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x, g)')
        db.executemany('INSERT INTO cases VALUES (?, ?, ?)',
                       [(3, 'later', 1), (2, 'bad', 1), (1, '2026-01-01', 2)])
        program(lang, 'by g', 'row', [('answer', 'field', 'row|"g"')])
        program(lang, 'day probe', 'row', [('x', 'field', 'row|"x"'),
                *eager_date(), ('answer', 'is whole number', 'day')])
        key = program(lang, 'group probe', 'rows', [('parts', 'group', 'rows|by g'),
                      ('answer', 'each pile', 'parts|batch probe')])
        for op in ('each', 'keep', 'in order of', 'count where', 'any where', 'every where'):
            steps = ([('answer', op, 'rows|day probe')] if op.endswith(' where') else
                     [('items', op, 'rows|day probe'), ('answer', 'count', 'items')])
            program(lang, 'batch probe', 'rows', steps)
            sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
            clean = int(op in ('each', 'in order of'))
            self.assertEqual(db.execute(sql).fetchall(), [
                (1, None, None, "SQL cannot read date form us"), (2, None, clean, None)], op)

    def test_errors_before_grouping(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x, g)')
        db.executemany('INSERT INTO cases VALUES (?, ?, ?)',
                       [(3, 'later', 1), (2, 'bad', 1), (1, '2026-01-01', 2)])
        program(lang, 'by g', 'row', [('answer', 'field', 'row|"g"')])
        program(lang, 'day probe', 'row', [('x', 'field', 'row|"x"'),
                *eager_date(), ('answer', 'is whole number', 'day')])
        program(lang, 'size', 'rows', [('answer', 'count', 'rows')])
        reason = "SQL cannot read date form us"
        for op in ('keep', 'in order of', 'each', 'group'):
            steps = ([('parts', 'group', 'rows|day probe')] if op == 'group' else
                     [('items', op, 'rows|day probe'),
                      ('parts', 'group', 'items|not' if op == 'each' else 'items|by g')])
            for tail, expected in [
                    ([('answer', 'each pile', 'parts|size')], (None, None, None, reason)),
                    ([('ks', 'keys of', 'parts'), ('answer', 'count', 'ks')], (None, reason))]:
                key = program(lang, 'group probe', 'rows', steps + tail)
                sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
                self.assertEqual(db.execute(sql).fetchall(), [expected], (op, tail))

    def test_either_boolean_provenance(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x)')
        db.executemany('INSERT INTO cases VALUES (?, ?)', enumerate(['abc', '0', '', 0, 1]))
        key = program(lang, 'choose', 'row', [('x', 'field', 'row|"x"'),
                      ('flag', 'is', '1|1'), ('chosen', 'either', 'x|flag|1'),
                      ('answer', 'is whole number', 'chosen')])
        sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
        self.assertEqual([r[0] for r in db.execute(sql)], [0, 0, 1, 1, 0])

    def test_boolean_selectors(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x)')
        for op in ('smaller of', 'larger of', 'earlier of', 'later of'):
            for args in ('flag|flag', 'flag|x', 'x|flag', 'x|2', '2|x'):
                row = program(lang, 'selector', 'row', [('x', 'field', 'row|"x"'),
                              ('flag', 'is', 'x|1'), ('selected', op, args),
                              ('answer', 'is whole number', 'selected')])
                batch = program(lang, 'selection', 'rows', [('items', 'each', 'rows|selector'),
                                ('answer', 'first of', 'items')])
                for x in (-1, 0, 1, 2, -0.0, 0.0, 1.0, 2.0):
                    db.execute('DELETE FROM cases')
                    db.execute('INSERT INTO cases VALUES (1, ?)', (x,))
                    expected = dl.run(lang, *row, {'row': dict(x=x)})
                    for key in (row, batch):
                        sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
                        self.assertEqual(db.execute(sql).fetchone()[0], expected, (op, args, x, key))

    def test_boolean_list_sql(self):
        lang = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE cases(ord, x)')
        db.executemany('INSERT INTO cases VALUES (?, ?)', [(1, 1), (2, 0)])

        program(lang, 'flag probe', 'row', [('x', 'field', 'row|"x"'), ('answer', 'is', 'x|1')])
        for steps in [
                [('one', 'first of', 'flags'), ('answer', 'is whole number', 'one')],
                [('checks', 'each', 'flags|is whole number'), ('answer', 'first of', 'checks')],
                [('answer', 'count where', 'flags|is whole number')]]:
            key = program(lang, 'list probe', 'rows', [('flags', 'each', 'rows|flag probe')] + steps)
            sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
            self.assertEqual(db.execute(sql).fetchone()[0], 0, steps)

        program(lang, 'flag probe', 'row', [('x', 'field', 'row|"x"'), ('flag', 'is', 'x|1'),
                                      ('answer', 'either', 'flag|flag|x')])
        for steps, expected in [
                ([('one', 'first of', 'flags'), ('answer', 'is whole number', 'one')], 0),
                ([('checks', 'each', 'flags|is whole number'), ('answer', 'first of', 'checks')], 0),
                ([('answer', 'count where', 'flags|is whole number')], 1)]:
            key = program(lang, 'list probe', 'rows', [('flags', 'each', 'rows|flag probe')] + steps)
            sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
            self.assertEqual(db.execute(sql).fetchone()[0], expected, steps)

    def test_python(self):
        for pack, name, scope, key, first, second in PACKS:
            lang = dl.Language(packs=[pack])
            clean = {key: 1, first: 2, second: 7}
            invoice = pack == 'order-disputes'
            if key == 'order':
                clean['receipt'] = 8
            neighbor = dict(clean, **{key: 3})

            def bad(field, value):
                row = clean.copy()
                if value is None:
                    del row[field]
                else:
                    row[field] = value
                return row

            def read(result, group):
                value = result[group]
                if pack == 'receipt-scope':
                    return value[8]
                if invoice:
                    self.assertEqual(value['total'], value['receipts'][8])
                    return value['total']
                return value

            for mode, call, held in paths(lang, (name, scope)):
                def check(batch, errors):
                    for order in permutations(batch + [neighbor]):
                        result = call(rows=list(order))
                        self.assertEqual(read(result, 3), 7)
                        got = read(result, 1)
                        if not errors:
                            self.assertEqual(got, 7)
                        else:
                            self.assertIsInstance(got, held)
                            self.assertEqual(got.note, '; '.join(sorted(errors)))

                with self.subTest(pack=pack, mode=mode):
                    for field in (first, second):
                        a, b = bad(field, None), bad(field, True)
                        check([a, b], [field + ' is blank', field + ' True is not a whole number'])
                        check([a, a], [field + ' is blank'])
                    for left, right in product((None, True), repeat=2):
                        a, b = bad(first, left), bad(second, right)
                        x = read(call(rows=[a]), 1)
                        y = read(call(rows=[b]), 1)
                        check([a, b], [x.note, y.note])
                        single = {key: 1, first: left, second: right, 'receipt': 8}
                        check([single], [x.note, y.note])
                        for order in permutations([a, dict(b, **{key: 2}), neighbor]):
                            result = call(rows=list(order))
                            self.assertEqual((read(result, 1), read(result, 2), read(result, 3)), (x, y, 7))
                        if pack != 'bi':
                            newer = dict(clean, **{first: 3})
                            check([b, newer], [])
                            check([a, b, newer], [x.note])

    def test_add_up(self):
        lang = dl.Language(packs=['receipt-replay'])
        key = 'sum units', 'tables/replay'
        lang.programs[key] = dict(program=key[0], scope=key[1], takes='rows', gives='answer',
                                  says='sum {1}', about='test', source='B35')
        lang.steps[key] = [
            dict(program=key[0], scope=key[1], step='1', name='amounts', word='each',
                 args='rows|receipt units'),
            dict(program=key[0], scope=key[1], step='2', name='answer', word='add up', args='amounts')]
        sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
        db = sqlite3.connect(':memory:')
        db.execute('CREATE TABLE cases(ord, units)')
        engines = list(paths(lang, key))
        for order in permutations([None, 'a; b', None]):
            expected = "; ".join("line %d: %s" % (n, "units is blank" if x is None else
                                 "units 'a; b' is not a whole number") for n, x in enumerate(order, 1))
            db.execute('DELETE FROM cases')
            db.executemany('INSERT INTO cases VALUES (?, ?)', enumerate(order))
            self.assertEqual(db.execute(sql).fetchone(), (None, expected))
            for mode, call, held in engines:
                got = call(rows=[dict(units=value) for value in order])
                self.assertEqual(got, held(expected, 'cannot judge'), mode)
        db.close()

    def test_empty_pile_has_one_cause(self):
        lang = dl.Language(packs=['bi'])
        for mode, call, held in paths(lang, ('pooled mean', 'business/reporting')):
            self.assertEqual(call(pile=[]), held('nothing to take the smallest of'), mode)

    def test_sql_sample_validation(self):
        # Exercise the pooled-mean guard independently of exact fraction SQL.
        lang = dl.Language(packs=['bi'])
        key = 'pooled mean', 'business/reporting'
        lang.programs[key]['gives'] = 'ready'
        db = sqlite3.connect(':memory:')
        db.execute('CREATE TABLE cases(ord, n, mean)')
        sql = cp.to_sql(lang, *key, 'cases', order_col='ord')
        for order in permutations([(None, 'bad'), ('bad', None), (3, 7)]):
            db.execute('DELETE FROM cases')
            db.executemany('INSERT INTO cases VALUES (?, ?, ?)',
                           [(i, n, m) for i, (n, m) in enumerate(order)])
            rows = [dict(n=n, mean=m) for n, m in order]
            expected = dl.run(lang, *key, {'pile': rows})
            self.assertEqual(db.execute(sql).fetchone(), (None, expected.note))
        db.close()

    def test_sql(self):
        # SQLite stores Python booleans as integers. Use text as the second
        # invalid type. Test the invoice's scalar resolver below its row wrapper.
        for pack, name, scope, key, first, second in PACKS[1:]:
            grouped = pack == 'receipt-replay'
            lang = dl.Language(packs=[pack])
            program = {'receipt-scope': 'latest units', 'order-disputes': 'agreed units'}.get(pack, name)
            sql = cp.to_sql(lang, program, scope, 'cases', order_col='ord')
            db = sqlite3.connect(':memory:')
            db.execute(f'CREATE TABLE cases(ord, id, {first}, units)')
            for batch in [[(None, 7), ('bad', 7)], [(2, None), (2, 'bad')],
                          [(None, 'bad')], [('bad', 7), (2, None)],
                          [(2, None), (3, 7)], [(None, 7), (2, None), (3, 7)]]:
                for order in permutations(batch):
                    rows = [{first: r, second: u} for r, u in order]
                    expected = dl.run(lang, 'resolve receipt' if grouped else program, scope, {'rows': rows})
                    db.execute('DELETE FROM cases')
                    db.executemany('INSERT INTO cases VALUES (?, 1, ?, ?)',
                                   [(i, r, u) for i, (r, u) in enumerate(order)])
                    if grouped:
                        db.execute('INSERT INTO cases VALUES (99, 2, 1, 7)')
                    results = db.execute(sql).fetchall()
                    if grouped:
                        self.assertEqual(results[1], (2, None, 7, None))
                    pair = (None, expected.note) if isinstance(expected, dl.Held) else (expected, None)
                    self.assertEqual(results[0][-2:], pair, (pack, order))
            db.close()


if __name__ == '__main__':
    unittest.main()
