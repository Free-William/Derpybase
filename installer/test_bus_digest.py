import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import bus_digest as d
import connect


class Digest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.path = self.home / 'routes.csv'
        self.path.write_text('thread,owner,job,branch,pr\na,amy,work:cloud/1,box/amy/topic,12\nb,bob,C2,,13\n')

    def test_tokens(self):
        index, _ = d.routes(self.path)
        self.assertFalse(d.matches('PR 123 work:cloud/11 box/amy/topic2 C20', index))
        for s in ['PR #12', 'work:cloud/1.', 'box/amy/topic/sub', 'repo/pull/12']:
            self.assertEqual(d.matches(s, index), {'a'})

    def test_groups(self):
        text = d.render(self.path, {'work:cloud/1': {'owner': 'member:ann', 'title': 'Read'}},
                        [('t', 'm1', 'PR12 #12 C2'), ('t', 'm2', 'misc')])
        self.assertEqual(text.count('m1'), 2)
        self.assertIn('open, ann', text)
        self.assertIn('## Unrouted\n- t m2 misc', text)

    def test_conflict(self):
        with self.path.open('a') as f:
            f.write('b,bob,,,12\n')
        with self.assertRaises(ValueError):
            d.routes(self.path)

    def test_preview(self):
        cfg = dict(link_path=str(self.home), link_writer='cloud')
        (self.home / 'link-state.json').write_text('{"cloud":[41,"sha",62]}')
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            d.main(connect, cfg, self.home, ['--routes', str(self.path), '--draft', 'blind',
                                            'work:cloud/1', 'Compare', 'out.csv'])
        self.assertIn('cloud.000042 seen=63', stream.getvalue())
        self.assertIn('return a', stream.getvalue())
        self.assertFalse(list(self.home.glob('cloud.*.csv')))
        with self.assertRaises(ValueError):
            d.draft(self.path, 'blind', 'missing', 'Compare', 'out', 'cloud', 1, 2)

    def test_folded_digest(self):
        cfg = dict(link_path=str(self.home), link_writer='cloud')
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            d.main(connect, cfg, self.home, ['--routes', str(self.path)])
        self.assertEqual(stream.getvalue(), '## a · amy\n## b · bob\n')
