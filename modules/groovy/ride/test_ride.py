"""Checks for the Groovy ride (rows only; the browser checks are test_ride.js).
python -m unittest modules/groovy/ride/test_ride.py"""
import csv, os, pathlib, shutil, subprocess, sys, tempfile, unittest
HERE = pathlib.Path(__file__).resolve().parent
ROWS = HERE / 'rows'
rows = lambda p: list(csv.DictReader((ROWS / p).read_text(encoding='utf-8').splitlines()))


def build(where, *args):
    return subprocess.run([sys.executable, str(where / 'build.py'), *args], capture_output=True, text=True)


class Ride(unittest.TestCase):
    def test_rows_pass_the_build_check(self):
        r = build(HERE, '--check'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_committed_page_is_built_from_the_rows(self):
        with tempfile.TemporaryDirectory() as t:
            out = pathlib.Path(t) / 'p.html'; r = build(HERE, '--out', str(out)); self.assertEqual(r.returncode, 0, r.stdout)
            self.assertEqual(out.read_text(encoding='utf-8'), (HERE / 'groovy-daw.html').read_text(encoding='utf-8'), 'rebuild groovy-daw.html: python3 build.py')

    def test_low_bar_rows(self):
        """Antigravity's blind build is the low bar (our human, 01-02): lowbar.csv scores each of its 48 features for both builds."""
        import collections
        rows = list(csv.DictReader(open(HERE / 'rows' / 'lowbar.csv', encoding='utf-8')))
        feats = {r['feature'] for r in csv.DictReader(open(HERE / 'rows' / 'features.csv', encoding='utf-8'))}
        self.assertEqual([r['bar'] for r in rows], [f'F{i:02d}' for i in range(1, 49)])
        self.assertEqual(collections.Counter(r['antigravity'] for r in rows), {'built': 40, 'partial': 2, 'held': 6}, 'must match its scorecard')
        for r in rows:
            self.assertIn(r['ours'], ('built', 'partial', 'held'), r['bar'])
            for f in filter(None, r['our_feature'].split('|')): self.assertIn(f, feats, r['bar'])
            if r['ours'] != 'built' and r['ours'] != r['antigravity']: self.assertTrue(r['gap'], f"{r['bar']}: say what is missing")

    def test_bad_rows_are_refused(self):
        for table, find, put in [('song.csv', 'tempo,86', 'tempo,-60'), ('notes.csv', 'd1,0,1,36,110,1,1', 'd1,0,1,x,110,1,1'),
                                 ('tracks.csv', 'bass,Bass', 'bass,Bass, the low one')]:
            with tempfile.TemporaryDirectory() as t:
                dst = pathlib.Path(t) / 'modules' / 'groovy' / 'ride'; shutil.copytree(HERE, dst, ignore=shutil.ignore_patterns('pictures', 'rejects', '*.html'))
                shutil.copytree(HERE.parents[2] / 'semantic-layer' / 'ux' / 'pagekit', pathlib.Path(t) / 'semantic-layer' / 'ux' / 'pagekit')   # build.py fills the page with the shared pagekit
                p = dst / 'rows' / 'daw' / table; s = p.read_text(encoding='utf-8'); self.assertIn(find, s, table); p.write_text(s.replace(find, put, 1), encoding='utf-8')
                r = build(dst, '--check'); self.assertNotEqual(r.returncode, 0, f'{table}: {put} was accepted'); self.assertNotIn('Traceback', r.stdout + r.stderr)

    def test_step_rows_carry_a_human_side_where_people_zoom_in(self):
        want = {'endpoint', 'decision-fork', 'data-trap', 'definition', 'headline-number', 'route-change'}
        st = rows('steps.csv'); self.assertTrue(st)
        for k in ('step', 'step_kind', 'action', 'decision', 'alternatives_noted', 'data_used', 'left_open', 'human_side', 'visual'): self.assertIn(k, st[0])
        for s in st:
            self.assertIn(s['step_kind'], want | {'routine'}, s['step'])
            if s['step_kind'] in want: self.assertTrue(s['human_side'].strip(), s['step'] + ' has no human side')
            if s['visual']: self.assertTrue((HERE / s['visual']).exists(), s['visual'])
        for kind in ('endpoint',): self.assertTrue(all(s['visual'] for s in st if s['step_kind'] == kind), 'every endpoint has a picture or clip')

    def test_every_idea_has_a_verdict_and_a_reason(self):
        for i in rows('stage2/ideas.csv'):
            self.assertIn(i['verdict'], {'kept', 'held', 'rejected'}, i['idea']); self.assertTrue(len(i['reason'].split()) >= 6, i['idea'])
            if i['verdict'] == 'rejected': self.assertTrue(i['visual'].startswith('rejects:'), i['idea'])
            for f in (i['audio'], i['visual']):
                if f and not f.startswith('rejects:'): self.assertTrue((HERE / f).exists(), f)

    def test_kept_makers_have_a_consent_receipt_and_a_presence_check(self):
        cons, pres = rows('stage3/consent.csv'), rows('stage3/presence.csv')
        for a in rows('stage3/artists.csv'):
            if not a['verdict'].startswith('kept'): continue
            mine = [c for c in cons if c['artist'] == a['artist']]
            self.assertTrue(mine, a['name']); self.assertTrue(all(c['source'].startswith('https://') and c['checked_on'] for c in mine), a['name'])
            self.assertTrue(any(p['artist'] == a['artist'] and p['last_seen'] for p in pres), a['name'] + ' not seen active')
            self.assertEqual(a['tier'], 'ai-welcome', a['name'] + ': only makers who said AI is welcome are kept')

    def test_scorecard_values(self):
        for f in rows('features.csv'):
            self.assertIn(f['ours'], {'built', 'partial', 'held'}, f['feature'])
            if f['ours'] == 'built': self.assertTrue(f['step'], f['feature'] + ' built at no step')


if __name__ == '__main__':
    unittest.main()
