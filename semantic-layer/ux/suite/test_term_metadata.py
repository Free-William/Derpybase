import unittest

import objects_lib as L


class TermMetadata(unittest.TestCase):
    def test_pack_policy(self):
        rows = [r for r in L.read_tall('rows/objects.csv')
                if r[0] in ('kind:kind', 'kind:term', 'kind:rel', 'term:label', 'term:meaning', 'term:type')
                and r[1] in ('label', 'meaning', 'type')]
        rows += [['rel:in', 'meaning', 'container', ''], ['term:num', 'meaning', 'count', ''],
                 ['term:num', 'type', 'integer', ''], ['term:type', 'owner', 'Example', 'inferred'],
                 ['term:label', 'in', 'kind:term', 'inferred'], ['term:label', 'num', '42', 'inferred']]
        obj = L.Objects(rows)
        self.assertEqual([], L.gate(obj, ()))
        conn, receipt = L.kernel_admit(obj)
        self.assertEqual(0, receipt['objects']['held'])
        self.assertEqual([r + ['proposed'] for r in rows[-3:]], L.readback(conn, obj)[-3:])
        conn.close()
        bad = L.Objects(rows[:-1] + [['term:label', 'num', 'oops', '']])
        from derpybase_mini import Refusal
        with self.assertRaisesRegex(Refusal, 'not a valid integer'):
            L.kernel_admit(bad)
        with self.assertRaisesRegex(Refusal, 'only proposed'):
            L.kernel_admit(L.Objects(rows + [['term:label', 'owner', 'Example', 'inferred']]))
