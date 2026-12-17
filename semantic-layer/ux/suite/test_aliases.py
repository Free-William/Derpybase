import json
import subprocess
import unittest

import objects_lib as L


class AliasTests(unittest.TestCase):
    def test_field_boundary(self):
        catalog = L.Objects(L.read_tall('rows/objects.csv'))
        spec = L.spinoffs(catalog)['aliases']
        wide = [dict(dataset='world', field=f, value=v, alias=a) for f, v, a in
                [('cost/day', 'high/low', 'A'), ('cost', 'day/high/low', 'B'),
                 ('cost%2Fday', 'high/low', 'C')]]
        rows = spec.transpose(wide, 'supplied', L.resolver({}))
        legacy = [['value:world/cost/day/high/low', 'in', 'field:world/cost/day', 'supplied'],
                  ['value:world/cost/day/high/low', 'alias', 'A', 'supplied']]
        for tall, expected in [(rows, wide), (legacy, wide[:1])]:
            self.assertEqual(spec.project(L.Objects(tall)), expected)
        script = """
global.window = global;
require('./rows.js');
require('./objects.js');
const o = SUITE_OBJ, s = o.SP.aliases, [wide, legacy] = JSON.parse(process.argv[1]);
const rows = s.transpose(wide, 'supplied', o.resolver(o.X));
const project = a => s.project(o.Index(a, o.X));
console.log(JSON.stringify([rows, project(rows), project(legacy)]));
"""
        actual = subprocess.check_output(['node', '-e', script, json.dumps([wide, legacy])])
        self.assertEqual(json.loads(actual), [rows, wide, wide[:1]])
