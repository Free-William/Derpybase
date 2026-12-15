# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for the BI parity scorecard: the real rows pass, every kind of bad row is caught, the counts only
count what counts, and the written scorecard is current.

  python -m unittest modules/bi-parity/test_parity.py
"""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parity as P  # noqa: E402


class Rows(unittest.TestCase):
    def setUp(self):
        self.f, self.s, self.a = P.load()

    def bad(self, i, **kw):
        f = copy.deepcopy(self.f)
        f[i].update(kw)
        return P.check(f, self.s, self.a)

    def row(self, status):
        return next(i for i, r in enumerate(self.f) if r['status'] == status)

    def test_the_real_rows_pass(self):
        self.assertEqual(P.check(self.f, self.s, self.a), [])

    def test_a_claim_needs_a_proof(self):
        self.assertTrue(any('needs a proof' in e for e in self.bad(self.row('meets'), proof='')))

    def test_a_proof_must_exist(self):
        self.assertTrue(any('does not exist' in e for e in self.bad(self.row('beyond'), proof='nowhere/at/all.js')))

    def test_a_needle_must_still_be_there(self):
        self.assertTrue(any('no longer contains' in e for e in self.bad(self.row('meets'), proof='LICENSE.md::this text is not in the licence')))

    def test_a_proof_cannot_leave_the_repository(self):
        self.assertTrue(any('outside' in e for e in self.bad(self.row('meets'), proof='../../etc/hostname')))
        sib = '../' + os.path.basename(os.path.normpath(P.ROOT)) + '-sibling/x'
        self.assertTrue(any('outside' in e for e in self.bad(self.row('meets'), proof=sib)))

    def test_open_rows_need_no_proof(self):
        self.assertEqual(self.bad(self.row('open'), proof=''), [])

    def test_unknown_status_area_and_duplicates(self):
        self.assertTrue(any('unknown status' in e for e in self.bad(0, status='nearly')))
        self.assertTrue(any('unknown area' in e for e in self.bad(0, area='vibes')))
        self.assertTrue(any('duplicate' in e for e in self.bad(1, id=self.f[0]['id'])))

    def test_sources_are_https(self):
        self.assertTrue(any('https' in e for e in self.bad(0, src_tableau='http://example.com')))

    def test_only_beyond_meets_and_plugin_count_as_parity(self):
        c, par = P.counts(self.f, self.s)
        self.assertEqual(par, c.get('beyond', 0) + c.get('meets', 0) + c.get('plugin', 0))
        self.assertLess(par, len(self.f))

    def test_the_written_scorecard_is_current(self):
        md = P.render_md(self.f, self.s, self.a) + '\n'
        with open(os.path.join(P.HERE, 'SCORECARD.md'), encoding='utf-8') as fh:
            self.assertEqual(fh.read(), md, 'run python modules/bi-parity/parity.py')
        with open(os.path.join(P.HERE, 'scorecard.svg'), encoding='utf-8') as fh:
            self.assertEqual(fh.read(), P.render_svg(self.f, self.s, self.a))


    def test_the_front_page_quotes_the_current_counts(self):
        c, par = P.counts(self.f, self.s)
        with open(os.path.join(P.HERE, '..', '..', 'README.md'), encoding='utf-8') as fh:
            page = fh.read()
        self.assertIn('%d capabilities' % len(self.f), page)
        self.assertIn('%d are at parity or beyond, and the %d that aren\'t' % (par, len(self.f) - par), page)


if __name__ == '__main__':
    unittest.main()
