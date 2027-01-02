"""Run identical rows through the Studio and kernel profilers with Python and Node."""
import json
import subprocess
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import narrow_next as nn

STUDIO = nn.HERE.parents[1] / "semantic-layer/ux/suite/narrow.js"
JS = """
const {fields, data, limits, n} = JSON.parse(require('fs').readFileSync(0, 'utf8'));
global.location = {search:''};
global.window = {SUITE_APP:{st:{}}, SUITE_ACTIONS:{WHEN:{}, DO:{}}, addEventListener(){},
  SUITE:{D:{test:data}, R:{narrow_next:{limits}}, fieldsOf:()=>fields, fieldOf:()=>null,
    times:(rs,f)=>[...new Set(rs.map(r=>r[f]))].sort()}};
require(process.argv[1]);
const p = window.SUITE_NARROW.profile('test', {keys:Array.from({length:n}, (_,i)=>i)});
console.log(JSON.stringify(p.signals.map(s=>s.signal)));
"""


class Parity(unittest.TestCase):
    def compare(self, roles, selected, others, signal, expected):
        fields = [dict(field='f'+str(i), role=r, kind=r) for i, r in enumerate(roles)]
        data = selected + others
        profile = []

        def emit(name, field, fired, sql, **details):
            if fired:
                profile.append(name)

        nn.summarize([(i < len(selected), i, *row) for i, row in enumerate(data)], fields, '', emit)
        payload = dict(fields=fields, limits=nn.rows('limits'), n=len(selected),
                       data=[dict(zip([f['field'] for f in fields], row)) for row in data])
        studio = json.loads(subprocess.check_output(['node', '-e', JS, str(STUDIO)],
                                                     input=json.dumps(payload), text=True))
        self.assertEqual((signal in profile, signal in studio), (expected, expected), signal)

    def test_span(self):
        self.compare(['time'], [('2024-12',), ('2025-01',), ('2025-03',)]*12, [], 'time_span', True)
        for months, expected in [('123', False), ('14', False), ('124', True)]:
            with self.subTest(months=months):
                self.compare(['time'], [('2025-0'+m,) for m in months]*12, [], 'time_span', expected)

    def test_levels(self):
        self.compare(['level'], [('a',), ('b',)]*12, [], 'hierarchy', False)
        self.compare(['level']*2, [('a','x'), ('b','y')]*12, [], 'hierarchy', True)

    def test_geo(self):
        uniform = [(x,) for x in 'abcd']*12
        skew = [('a',)]*45 + [('b',), ('c',), ('d',)]
        for sample, rest, expected in [(uniform, [], False), (skew, skew, False), (skew, uniform*8, True)]:
            with self.subTest(expected=expected):
                self.compare(['geo'], sample, rest, 'geo_spread', expected)

    def test_pair(self):
        sample = [('a','x'), ('b','y')]*12
        self.compare(['dim']*2, sample, [('b','y')]*96, 'pairs', False)
        self.compare(['dim']*2, sample, [('a','y'), ('b','x')]*48, 'pairs', True)

    def test_strongest_pick(self):
        rows = [dict(signal='over_value', field='service', id=i, fired=True, lift=i, value=str(i))
                for i in (2, 5, 3)]
        self.assertEqual([p['profile_id'] for p in nn.picks(rows)], [5])


if __name__ == '__main__':
    unittest.main()
