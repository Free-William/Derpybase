# SPDX-License-Identifier: Apache-2.0
import csv
from pathlib import Path
import unittest

import semantic_layer as sl
import test_relationships as r


class Closure(unittest.TestCase):
    def test_rollup(self):
        db = r.world()
        self.addCleanup(db.close)
        sl.admit_rows(db, 'more', [('chain:n%d' % i, 'parent', 'chain:n%d' % (i-1)) for i in range(1, 65)]
                      + [('bad:A', 'parent', 'bad:B'), ('bad:B', 'parent', 'bad:A')], r.T_LATER)
        with Path(__file__).with_name('tree_cases.csv').open() as f:
            for case, tree, root, expected in list(csv.reader(f))[1:]:
                with self.subTest(case=case):
                    if case == 'cycle':
                        with self.assertRaisesRegex(ValueError, expected):
                            sl.tree_closure(db, tree)
                        continue
                    surface = sl.tree_closure(db, tree, valid_on=r.AS_OF)
                    ancestor = tree + ':' + root
                    if case == 'deep':
                        self.assertEqual(db.execute('SELECT max(depth) FROM ' + surface +
                                                    ' WHERE ancestor=?', (ancestor,)).fetchone()[0], int(expected))
                        self.assertEqual(sl.keyset(db, 'under(dx_code, chain:n0)', 'clm')['status'], 'ok')
                        continue
                    got = [x[0] for x in db.execute(
                        "SELECT DISTINCT entity FROM current JOIN " + surface +
                        " ON descendant='icd10:' || value WHERE attr='dx_code' AND ancestor=? ORDER BY entity", (ancestor,))]
                    # Independent upward walk from each raw fact.
                    witness = []
                    for claim, _, code, _ in r.CLAIMS:
                        while code and code != root:
                            code = dict(r.TREE).get(code)
                        if code:
                            witness.append('clm:' + claim)
                    self.assertEqual(got, sorted(witness))
                    self.assertEqual(len(got), int(expected))
                    self.assertEqual(got, r.keys(db, sl.keyset(db, 'under(dx_code, ' + ancestor + ')', 'clm')))

    def test_dates(self):
        db = r.world()
        self.addCleanup(db.close)
        sl.admit_rows(db, 'move', [('org:A', 'parent', 'org:B', '2025-01-01', '2025-12-31'),
                                   ('org:A', 'parent', 'org:C', '2026-01-01', None)], r.T_LATER)
        for day, parent in [('2025-12-31', 'org:B'), ('2026-01-01', 'org:C')]:
            table = sl.tree_closure(db, 'org', valid_on=day)
            self.assertEqual(db.execute('SELECT ancestor FROM ' + table + ' WHERE depth=1').fetchall(), [(parent,)])
        with self.assertRaisesRegex(ValueError, 'two parents'):
            sl.tree_closure(db, 'org')

    def test_every_node(self):
        # Break-it B2 (Antigravity, second pass): a lone root and a node whose parent link ended stay in the closure
        db = r.world()
        self.addCleanup(db.close)
        sl.admit_rows(db, 'lone', [('icd10:Z99', 'parent', 'icd10:Z99X', '2020-01-01', '2020-12-31'),
                                   ('org:A', 'parent', 'org:B', '2020-01-01', '2025-12-31')], r.T_LATER)
        for tree, node in (('icd10', 'icd10:Z99'), ('org', 'org:A'), ('icd10', 'icd10:J45')):
            table = sl.tree_closure(db, tree, valid_on=r.AS_OF)
            self.assertEqual(db.execute('SELECT depth FROM ' + table + ' WHERE ancestor=? AND descendant=?',
                                        (node, node)).fetchall(), [(0,)])
