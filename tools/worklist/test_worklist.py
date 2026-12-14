# SPDX-License-Identifier: Apache-2.0
"""Exercise transitions across sessions and the two input formats."""
import tempfile
import unittest
from pathlib import Path

import worklist as w


class Session(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        (self.root / 'CHALLENGES.csv').write_text(
            'id,pri,target,beat_it_by,mode,status,taken_by,result\n'
            'C02,1,Map,"Count visits, then replay",open,open,,\n'
            'C03,1,Hidden,No reveal,blind,open,,\n', encoding='utf8')
        (self.root / 'BOUNTIES.md').write_text(
            '| B17 | Preserve a\\|b | Run twice | example | open (suits: codex (GPU)) |\n', encoding='utf8')
        self.rows = w.keyed(w.sources(self.root))
        self.rules = {k: dict(decision='ready', rank='1', brief=w.brief_hash(r)) for k,r in self.rows.items()}

    def test_change_after_first_session(self):
        picks, _ = w.candidates(self.rows, self.rules, {}, 1)
        self.assertEqual(picks[0][2], 'C02')
        seen = {'C02': dict(stamp=picks[0][3])}
        self.assertEqual(w.candidates(self.rows, self.rules, seen)[0][0][2], 'B17')
        self.assertIn('a|b', w.card(self.rows['B17']))
        self.rows['C02']['pri'] = '2'
        self.assertEqual(w.candidates(self.rows, self.rules, seen)[0][0][2], 'C02')
        self.rows['C02']['beat_it_by'] = 'Now needs another reader'
        picks, issues = w.candidates(self.rows, self.rules, seen)
        self.assertEqual([r[2] for r in picks], ['B17'])
        self.assertEqual(issues[0][0], 'C02')

    def test_closed_claimed_and_blind_stay_out(self):
        for change in (dict(taken_by='a'), dict(status='in round'), dict(result='merged'),
                       dict(status='open pending approval'), dict(mode='blind')):
            rows = dict(self.rows, C02=dict(self.rows['C02'], **change))
            rows['B17']['status'] = 'done: PR 17'
            self.assertEqual(w.candidates(rows, self.rules, {})[0], [])
        self.assertFalse(w.candidates(self.rows, {}, {})[0])

    def test_ambiguous_input_is_not_a_choice(self):
        with self.assertRaises(ValueError):
            w.keyed(list(self.rows.values()) * 2)
        (self.root / 'BOUNTIES.md').write_text('| B17 | incomplete | open |\n', encoding='utf8')
        with self.assertRaises(ValueError):
            list(w.sources(self.root))


if __name__ == '__main__':
    unittest.main()
