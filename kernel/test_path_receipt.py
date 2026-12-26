import unittest
import semantic_demo
import semantic_layer as sl


class Receipt(unittest.TestCase):
    def test_subjects(self):
        conn, _ = semantic_demo.build()
        self.addCleanup(conn.close)
        expr = 'via(~member_key/provider_key/specialty) = Cardiology'
        result = sl.key_filter(conn, 'member', expr, record=False)
        hops = result['atoms'][0]['hops']
        self.assertEqual([h['rule'] for h in hops], ['~member_key', 'provider_key', 'specialty = Cardiology'])
        previous = result['of']
        for h, path in zip(hops, ['via(~member_key)', 'via(~member_key/provider_key)', expr]):
            ref = sl.keyset(conn, path, 'member', _use='tall')
            self.assertEqual((h['in'], h['out']), (previous, ref['count']))
            previous = h['out']
        self.assertEqual(previous, len(result['keys']))
        # Independent S0 join, including the naive fact count that would fan out.
        joined = conn.execute("""
            WITH live AS (SELECT * FROM store WHERE approval='approved' AND superseded_at IS NULL)
            SELECT m.value FROM live m JOIN live p ON m.entity=p.entity
            JOIN live s ON s.entity=p.value
            WHERE m.entity LIKE 'hwclm:%' AND m.attr='member_key' AND p.attr='provider_key'
              AND s.attr='specialty' AND s.value='Cardiology'
        """).fetchall()
        self.assertEqual(sorted({r[0] for r in joined}), result['keys'])
        raw = conn.execute("""SELECT COUNT(*) FROM store WHERE attr='member_key'
            AND entity LIKE 'hwclm:%' AND approval='approved' AND superseded_at IS NULL""").fetchone()[0]
        self.assertGreater(raw, hops[0]['out'])
        self.assertEqual(sum(h['dropped'] for h in hops), result['of'] - previous)
        compound = sl.keyset(conn, expr + ' or ' + expr, 'member')
        self.assertEqual([a['hops'] for a in compound['atoms']], [hops, hops])
        self.assertGreater(hops[0]['out'], previous)
        denied = sl.key_filter(conn, 'hwclm', 'via(member_key/birth_date) < 1950-01-01', record=False)
        self.assertNotIn('atoms', denied)
