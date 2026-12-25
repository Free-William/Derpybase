# SPDX-License-Identifier: Apache-2.0
"""Two relatives point to the same stay. Two different stays have equal paid amounts."""
import csv
from pathlib import Path
import unittest
from unittest.mock import patch

import test_relationships as r
import semantic_layer as sl

PATH = '~kin_member/relative_key/~guest/link_stay{admit_date within 30 days}'


class PathAmounts(unittest.TestCase):
    def setUp(self):
        extra = [('guest', 'visit', 'text', 'internal'), ('link_stay', 'visit', 'text', 'internal'),
                 ('paid', 'stay', 'decimal', 'internal')]
        kin = [k for k in r.KIN if k[0] != 'K5'] + [('K8', 'M1', 'M4', 'sibling', '2020-01-01', None),
                       ('K9', 'M3', 'M2', 'sibling', '2020-01-01', None)]
        # M1 and M3 both reach S1 twice. Only M1 reaches S2 via M8.
        kin.append(('K10', 'M1', 'M8', 'sibling', '2020-01-01', None))
        with patch.object(r, 'ATTRS', r.ATTRS + extra), patch.object(r, 'KIN', kin), \
                patch.object(r, 'JOINS', r.JOINS + [('guest', 'visit', 'guest')]):
            self.db = r.world()
        self.addCleanup(self.db.close)
        edge = [('from', 'kind:visit'), ('kind', sl.P + 'joins'), ('to', 'kind:stay'),
                ('rule', 'link_stay names a stay'), ('join_from', 'link_stay'), ('cardinality', 'many_to_one')]
        sl.admit_rows(self.db, 'edge', [('edge:stay-link', a, v) for a, v in edge], r.T_LATER)
        rows = [('stay:' + s, 'paid', n) for s, n in [('S1', '60'), ('S2', '60'), ('S5', '900')]]
        for i, (member, stay) in enumerate([('M2', 'S1'), ('M4', 'S1'), ('M8', 'S2'), ('M4', 'S5'), ('M5', 'S2')]):
            rows.extend([('visit:' + str(i), 'guest', 'member:' + member),
                         ('visit:' + str(i), 'link_stay', 'stay:' + stay)])
        sl.admit_rows(self.db, 'visits', rows, r.T_LATER2, origin='observed')

    def test_cases(self):
        with Path(__file__).with_name('path_cases.csv').open() as f:
            for atom, comparison, expected in list(csv.reader(f))[1:]:
                expr = atom + '(' + PATH + ('' if atom == 'count_via' else '/paid') + ') ' + comparison
                with self.subTest(expr=expr):
                    result = sl.keyset(self.db, expr, 'member', valid_on=r.AS_OF)
                    self.assertEqual(r.keys(self.db, result), expected.split('|') if expected else [])

    def test_exact_money(self):
        # Claude, review of PR 1204: amounts add exactly, as every money answer does (C78), never as SQLite REAL
        sl.admit_rows(self.db, 'cents', [('stay:S1', 'paid', '0.1'), ('stay:S2', 'paid', '0.2')],
                      '2026-06-03T00:00:00Z', origin='observed')
        result = sl.keyset(self.db, 'sum_via(' + PATH + '/paid) = 0.3', 'member', valid_on=r.AS_OF)
        self.assertEqual(r.keys(self.db, result), ['member:M1'])

    def test_intermediate_self(self):
        with Path(__file__).with_name('path_self.csv').open() as f:
            for expr, excluded in list(csv.reader(f))[1:]:
                result = sl.keyset(self.db, expr, 'member', valid_on=r.AS_OF)
                self.assertEqual(result['status'], 'ok')
                self.assertNotIn(excluded, r.keys(self.db, result))
                self.assertIn('member:M1', r.keys(self.db, result))

    def test_refusals(self):
        expr = 'sum_via(' + PATH + '/paid) > 100'
        for q, audience in [(expr, 'public'), (expr.replace('paid', 'admit_date'), 'internal'),
                            (expr.replace('100', 'bad'), 'internal')]:
            self.assertNotEqual(sl.keyset(self.db, q, 'member', valid_on=r.AS_OF, audience=audience)['status'], 'ok')
