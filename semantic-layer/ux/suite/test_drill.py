"""Pair intake must never invent an edge between two paths."""
import json
import subprocess
import unittest

import objects_lib as L


class DrillTests(unittest.TestCase):
    def test_pairs_in_both_readers(self):
        catalog = L.Objects(L.read_tall('rows/objects.csv'))
        spec = L.spinoffs(catalog)['drill']
        shipped = spec.project(catalog)
        first, other = shipped[:2]
        second = dict(first, from_field='country', to_field='city')
        cases = [shipped, [first, other, second, first]]
        for a, b in [('decade', 'year'), ('region', 'city'), ('country', 'region'),
                     ('country', ''), ('country', 'city|town'), ('country', 'country')]:
            cases.append([first, dict(first, from_field=a, to_field=b)])
        expected = [shipped, [first, second, other]] + [None] * (len(cases) - 2)
        for rows, want in zip(cases, expected):
            if want is None:
                with self.assertRaisesRegex(ValueError, 'hierarchy:world/geo'):
                    spec.transpose(rows, 'supplied', L.resolver(catalog.by))
            else:
                tall = spec.transpose(rows, 'supplied', L.resolver(catalog.by))
                self.assertEqual(spec.project(L.Objects(tall)), want)

        script = """
global.window = global;
require('./rows.js');
require('./objects.js');
const o = SUITE_OBJ, s = o.SP.drill;
console.log(JSON.stringify(JSON.parse(process.argv[1]).map(rows => {
  try {
    const tall = s.transpose(rows, 'supplied', o.resolver(o.X));
    return s.project(o.Index(tall, o.X));
  } catch (e) {
    if (!e.message.includes('hierarchy:world/geo')) throw e;
    return null;
  }
})));
"""
        actual = subprocess.check_output(['node', '-e', script, json.dumps(cases)])
        self.assertEqual(json.loads(actual), expected)
