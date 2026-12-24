"""B35. Missing members are counted separately from the numeric answer."""
import unittest

import compile as cp
import derpish as dl


def paths(lang, key):
    ns = {}
    exec(cp.to_python(lang, *key), ns)
    yield 'run', lambda **kw: dl.run(lang, *key, kw), dl.Held
    yield 'loaded', cp.load_python(lang, *key), dl.Held
    yield 'standalone', ns['answer'], ns['Held']


class Totals(unittest.TestCase):
    def test_packs(self):
        for pack, scope in dl.dialect_packs().items():
            needs = dl.pack_info(pack).get('needs', '').split('|')
            lang = dl.Language(packs=[p for p in needs if p] + [pack])
            for name, word, args in [('read member', 'field', 'item|"amount"'),
                                     ('sum piles', 'add up each', 'item|read member'),
                                     ('sum map', 'total of', 'item'),
                                     ('mean list', 'average of', 'item')]:
                key = name, scope
                lang.programs[key] = dict(program=name, scope=scope, takes='item', gives='result',
                                          says=name + ' {1}', about='test', source='B35')
                lang.steps[key] = [dict(program=name, scope=scope, step='1', name='result', word=word, args=args)]
                if word == 'field':
                    continue
                for path, call, held in paths(lang, key):
                    with self.subTest(pack=pack, word=word, path=path):
                        def check(values, expected):
                            if word == 'add up each':
                                piles = {'A': [dict(amount=v) for v in values], 'B': [dict(amount=9)]}
                                self.assertEqual(call(item=piles), {'A': expected, 'B': 9})
                            else:
                                item = dict(enumerate(values)) if word == 'total of' else values
                                self.assertEqual(call(item=item), expected)
                        mean = word == 'average of'
                        check([0, 6], 3 if mean else 6)
                        check([None, 0, held('bad'), 6], dict(value=3 if mean else 6, held=2))
                        check([None, held('bad')], dict(value=held('divided by zero') if mean else 0, held=2))
                        check([], held('divided by zero') if mean else 0)
                        if word == 'add up each':
                            self.assertEqual(call(item={'A': [None, held('row'), dict(amount=7)]}),
                                             {'A': dict(value=7, held=2)})
                        self.assertEqual(call(item=held('source')), held('source'))
                        self.assertIsInstance(call(item=None), held)

    def test_total_of_partial_groups(self):
        lang = dl.Language()
        key = 'all groups', 'tables'
        lang.programs[key] = dict(program=key[0], scope=key[1], takes='piles', gives='answer',
                                  says='total {1}', about='test', source='B35')
        lang.steps[key] = [
            dict(program=key[0], scope=key[1], step='1', name='parts', word='add up each',
                 args='piles|amount of row'),
            dict(program=key[0], scope=key[1], step='2', name='answer', word='total of', args='parts')]
        for path, call, held in paths(lang, key):
            with self.subTest(path=path):
                piles = {'a': [None, held('bad')], 'b': [dict(amount='0.04'), None], 'c': [dict(amount='0.07')]}
                self.assertEqual(call(piles=piles), dict(value=11, held=3))

    def test_missing_maps_and_empty_subtotals(self):
        lang = dl.Language()
        for word, takes, steps in [
                ('divide each', 'a|b', [('answer', 'divide each', 'a|b')]),
                ('average of', 'a', [('parts', 'add up each', 'a|amount of row'),
                                     ('values', 'values of', 'parts'),
                                     ('answer', 'average of', 'values')])]:
            key = 'check ' + word, 'tables'
            lang.programs[key] = dict(program=key[0], scope=key[1], takes=takes, gives='answer',
                                      says='check {1}', about='test', source='B35')
            lang.steps[key] = [dict(program=key[0], scope=key[1], step=str(i), name=name,
                                    word=op, args=args)
                               for i, (name, op, args) in enumerate(steps, 1)]
            for path, call, held in paths(lang, key):
                with self.subTest(path=path, word=word):
                    if word == 'divide each':
                        for other in ({}, None):
                            self.assertEqual(call(a=held('bad'), b=other), held('bad'))
                            self.assertEqual(call(a=other, b=held('bad')), held('bad'))
                        for a, b in ((None, {}), ({}, None), (None, None)):
                            self.assertEqual(call(a=a, b=b).kind, 'missing')
                    else:
                        piles = {'x': [None, held('bad')]}
                        self.assertEqual(call(a=piles), dict(value=held('divided by zero'), held=2))
                        piles['y'] = [dict(amount='0.06')]
                        self.assertEqual(call(a=piles), dict(value=6, held=2))
                        piles['x'].append(dict(amount='0.00'))
                        self.assertEqual(call(a=piles), dict(value=3, held=2))

    def test_paired_samples(self):
        lang = dl.Language(packs=['bi'])
        key = 'site approximate means', 'business/reporting'
        for path, call, held in paths(lang, key):
            for column in ('mean', 'n'):
                for bad in (None, True, '3', 1.5, held('bad'), ...):
                    row = dict(site='A', mean=70, n=100)
                    if bad is ...:
                        del row[column]
                    else:
                        row[column] = bad
                    with self.subTest(path=path, column=column, bad=bad):
                        rows = [row, dict(site='A', mean=4, n=2), dict(site='B', mean=8, n=1)]
                        self.assertEqual(call(rows=rows), {'A': dict(value=4, held=1), 'B': 8})
                        self.assertEqual(call(rows=[row])['A'], dict(value=held('divided by zero'), held=1))


if __name__ == '__main__':
    unittest.main()
