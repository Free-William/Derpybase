#!/usr/bin/env python3
"""Tests for the dataset library. Every gate gets a known-bad row it must refuse (spec 15.1). The fixtures are
invented and tiny; the real-data checks at the end run only when .cache/ holds the fetched files (library.py build)."""
import copy, csv, io, os, shutil, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as L
HERE = os.path.dirname(os.path.abspath(__file__))

TAXO = """sciName,nominalNames,subregionDistribution,taxonomyNotes,subclass,order,family,subfamily,genus
Mus_alpha,alphus|oldname,"USA(AZ,NM)",NA,Theria,Rodentia,Muridae,NA,Mus
Mus_beta,,"USA(ME,VT)",previously included M. gamma,Theria,Rodentia,Muridae,NA,Mus
Mus_gamma,,"USA(AZ,TX)",NA,Theria,Rodentia,Muridae,NA,Mus
Ratus_delta,Ratus epsilon,USA(AZ),NA,Theria,Rodentia,Muridae,Ratinae,Ratus
"""
MINE = """code,name
MA,Mus alpha
MB,Mus beta
RE,Ratus epsilon
ZZ,nobody-known
"""


def fixture_dir():
    d = tempfile.mkdtemp()
    for f in os.listdir(L.ROWS): shutil.copy(os.path.join(L.ROWS, f), d)
    with open(os.path.join(d, 'datasets.csv'), 'a', encoding='utf-8') as f:
        f.write('taxo,Tiny taxonomy,Test,https://example.org/,https://example.org/t.csv,csv,CC0-1.0,Test credit,world,Invented,test,approved,,,\n')
        f.write('mine,My list,Test,https://example.org/,https://example.org/m.csv,csv,CC0-1.0,Test credit,US-AZ,Invented,test,approved,,,\n')
    with open(os.path.join(d, 'columns.csv'), 'a', encoding='utf-8') as f:
        f.write('taxo,sciName,taxon_name,,\ntaxo,nominalNames,taxon_synonyms,,\ntaxo,subregionDistribution,range,,\ntaxo,taxonomyNotes,note,,\n')
        f.write('taxo,subclass,rank,1,\ntaxo,order,rank,2,\ntaxo,family,rank,3,\ntaxo,subfamily,rank,4,\ntaxo,genus,rank,5,\ntaxo,sciName,rank,6,\n')
        f.write('mine,code,code,,\nmine,name,taxon_name,,\n')
    with open(os.path.join(d, 'recipes.csv'), 'a', encoding='utf-8') as f:
        f.write('taxo,1,fetch,,,\ntaxo,2,csv,,,\ntaxo,3,replace,sciName,_= ,\ntaxo,4,blank,NA,,\nmine,1,fetch,,,\nmine,2,csv,,,\n')
    return d


FILES = {'https://example.org/t.csv': TAXO.encode(), 'https://example.org/m.csv': MINE.encode(),
         'https://example.org/new.csv': b'name,count\nMus alpha,3\nMus gamma,4\n'}


def fake(url):
    if url not in FILES: raise OSError('404 ' + url)
    return FILES[url]


class Gates(unittest.TestCase):
    def setUp(self):
        self.d = fixture_dir(); self.lib = L.Lib(self.d, fake)
        self.good = copy.deepcopy(self.lib.ds('taxo'))

    def tearDown(self): shutil.rmtree(self.d)

    def test_real_rows_pass(self):
        self.assertEqual(L.check(L.Lib()), [])

    def test_fixture_rows_pass(self):
        self.assertEqual(L.check(self.lib), [])

    def refuses(self, gate, **change):
        r = dict(self.good, **change); self.lib.t['datasets'] = [x for x in self.lib.t['datasets'] if x['dataset'] != 'taxo'] + [r]
        g, why = L.run_gates(self.lib, r)
        self.assertEqual(g, gate, f'{change} should be refused by {gate}, got {g!r} {why}')
        self.assertTrue(why)

    def test_http(self): self.refuses('https', url='http://example.org/t.csv')
    def test_missing_credit(self): self.refuses('fields', credit='')
    def test_missing_found_by(self): self.refuses('fields', found_by=' ')
    def test_unlisted_licence(self): self.refuses('licence', licence='WTFPL-ish')
    def test_refused_licence(self): self.refuses('licence', licence='unknown')
    def test_topic(self): self.refuses('topic', title='Harry Potter spells')
    def test_place(self): self.refuses('place', place='Narnia')
    def test_status(self): self.refuses('status', status='maybe')

    def test_recipe_gap(self):
        self.lib.t['recipes'] = [s for s in self.lib.t['recipes'] if not (s['dataset'] == 'taxo' and s['step'] == '2')]
        self.assertEqual(L.run_gates(self.lib, self.good)[0], 'recipe')

    def test_recipe_unknown_op(self):
        next(s for s in self.lib.t['recipes'] if s['dataset'] == 'taxo' and s['step'] == '3')['op'] = 'eval'
        self.assertEqual(L.run_gates(self.lib, self.good)[0], 'recipe')

    def test_no_recipe(self):
        self.lib.t['recipes'] = [s for s in self.lib.t['recipes'] if s['dataset'] != 'taxo']
        self.assertEqual(L.run_gates(self.lib, self.good)[0], 'recipe')

    def test_column_kind(self):
        self.lib.t['columns'].append({'dataset': 'taxo', 'column': 'x', 'kind': 'vibes', 'level': '', 'about': ''})
        self.assertEqual(L.run_gates(self.lib, self.good)[0], 'columns')

    def test_rank_gap(self):
        next(c for c in self.lib.t['columns'] if c['dataset'] == 'taxo' and c['column'] == 'family')['level'] = '9'
        self.assertEqual(L.run_gates(self.lib, self.good)[0], 'columns')

    def test_duplicate_url(self):
        r = dict(self.good, dataset='taxo2'); self.lib.t['datasets'].append(r)
        self.lib.t['recipes'] += [dict(s, dataset='taxo2') for s in self.lib.t['recipes'] if s['dataset'] == 'taxo']
        self.assertEqual(L.run_gates(self.lib, r)[0], 'unique')

    def test_check_names_unknown_dataset(self):
        self.lib.t['columns'].append({'dataset': 'ghost', 'column': 'a', 'kind': 'code', 'level': '', 'about': ''})
        self.assertTrue(any('ghost' in b for b in L.check(self.lib)))

    def test_link_rule_order(self):
        self.lib.t['link_rules'][0]['order'] = '9'
        self.assertTrue(any('order' in b for b in L.check(self.lib)))


class Propose(unittest.TestCase):
    def setUp(self): self.d = fixture_dir(); self.lib = L.Lib(self.d, fake)
    def tearDown(self): shutil.rmtree(self.d)
    ROW = {'dataset': 'newset', 'title': 'Counts', 'publisher': 'Test', 'landing': 'https://example.org/', 'url': 'https://example.org/new.csv',
           'format': 'csv', 'licence': 'CC-BY-4.0', 'credit': 'Test', 'place': 'US-AZ', 'about': 'Invented counts', 'found_by': 'an-ai'}

    def test_good_row_is_proposed_not_approved(self):
        rec = L.propose(self.lib, dict(self.ROW), [{'dataset': 'newset', 'column': 'name', 'kind': 'taxon_name', 'level': '', 'about': ''}])
        self.assertEqual(rec['status'], 'proposed', rec)
        r = self.lib.ds('newset'); self.assertEqual(r['status'], 'proposed'); self.assertEqual(len(r['sha256']), 64)

    def test_status_from_proposer_is_ignored(self):
        L.propose(self.lib, dict(self.ROW, status='approved'))
        self.assertEqual(self.lib.ds('newset')['status'], 'proposed')

    def test_header_mismatch_refused_and_gone(self):
        rec = L.propose(self.lib, dict(self.ROW), [{'dataset': 'newset', 'column': 'species', 'kind': 'taxon_name', 'level': '', 'about': ''}])
        self.assertEqual((rec['status'], rec['gate']), ('refused', 'header'))
        self.assertFalse(any(r['dataset'] == 'newset' for r in self.lib.t['datasets']))
        self.assertFalse(any(r['dataset'] == 'newset' for r in self.lib.t['recipes']))
        self.assertFalse(any(r['dataset'] == 'newset' for r in self.lib.t['columns']))

    def test_fetch_failure_refused(self):
        rec = L.propose(self.lib, dict(self.ROW, url='https://example.org/missing.csv'))
        self.assertEqual((rec['status'], rec['gate']), ('refused', 'fetch'))

    def test_bad_licence_refused_before_fetch(self):
        calls = []
        lib = L.Lib(self.d, lambda u: calls.append(u) or fake(u))
        rec = L.propose(lib, dict(self.ROW, licence='proprietary'))
        self.assertEqual(rec['gate'], 'licence'); self.assertEqual(calls, [])

    def test_point_only_licence_not_fetched(self):
        calls = []
        lib = L.Lib(self.d, lambda u: calls.append(u) or fake(u))
        rec = L.propose(lib, dict(self.ROW, licence='CC-BY-NC-4.0'))
        self.assertEqual(rec['status'], 'proposed'); self.assertIn('point only', rec['why'])
        self.assertEqual(calls, []); self.assertEqual(lib.ds('newset')['sha256'], '')

    def test_ledger_grows_either_way(self):
        n = len(self.lib.t['proposals']); L.propose(self.lib, dict(self.ROW)); L.propose(self.lib, dict(self.ROW, dataset='x', url='http://x'))
        self.assertEqual(len(self.lib.t['proposals']), n + 2)
        self.assertEqual([p['status'] for p in self.lib.t['proposals']][-2:], ['proposed', 'refused'])


class LinkAndTree(unittest.TestCase):
    def setUp(self):
        self.d = fixture_dir(); self.lib = L.Lib(self.d, fake)
        self.tax = L.fetch(self.lib, 'taxo')['table']; self.mine = L.fetch(self.lib, 'mine')['table']
        self.out = {l['code']: l for l in L.link(self.lib, self.mine, 'mine', self.tax, 'taxo')}
    def tearDown(self): shutil.rmtree(self.d)

    def test_exact_name_in_range_links(self):
        self.assertEqual((self.out['MA']['status'], self.out['MA']['rule'], self.out['MA']['taxon']), ('linked', 'L1', 'Mus alpha'))

    def test_exact_name_out_of_range_held_with_sister(self):
        o = self.out['MB']
        self.assertEqual((o['status'], o['rule']), ('held', 'L3'))
        self.assertEqual(o['suggest'], 'Mus gamma')   # in AZ and named in Mus beta's notes; Mus alpha is in AZ but not named

    def test_older_name_proposed(self):
        self.assertEqual((self.out['RE']['status'], self.out['RE']['taxon']), ('proposed', 'Ratus delta'))

    def test_no_match_held(self):
        self.assertEqual((self.out['ZZ']['status'], self.out['ZZ']['taxon']), ('held', ''))

    def test_world_place_never_range_held(self):
        self.lib.ds('mine')['place'] = 'world'
        o = {l['code']: l for l in L.link(self.lib, self.mine, 'mine', self.tax, 'taxo')}
        self.assertEqual(o['MB']['status'], 'linked')

    def test_range_parse(self):
        p = {'country': 'USA', 'sub': 'AZ'}
        self.assertTrue(L.range_covers('Canada(BC),USA(AK,AZ)', p))
        self.assertFalse(L.range_covers('USA(AZE,TX)', p))
        self.assertFalse(L.range_covers('MEX(AZ)', p))

    def test_lineage_skips_blank_ranks(self):
        nodes = {n['id']: n for n in L.lineage(self.lib, 'taxo', self.tax)}
        self.assertEqual(nodes['genus:Mus']['parent'], 'family:Muridae')          # subfamily is NA for Mus
        self.assertEqual(nodes['genus:Ratus']['parent'], 'subfamily:Ratinae')
        self.assertEqual(nodes['species:Mus alpha']['parent'], 'genus:Mus')
        self.assertEqual(nodes['subclass:Theria']['parent'], '')
        self.assertEqual(len([n for n in nodes.values() if n['rank'] == 'species']), 4)

    def test_lineage_keep(self):
        nodes = L.lineage(self.lib, 'taxo', self.tax, keep={'Ratus delta'})
        self.assertEqual([n['name'] for n in nodes], ['Theria', 'Rodentia', 'Muridae', 'Ratinae', 'Ratus', 'Ratus delta'])

    def test_detect(self):
        k = {d['column']: d['kind'] for d in L.detect(self.lib, self.mine)}
        self.assertEqual(k.get('code'), 'code'); self.assertNotIn('name', k)   # 3 of 4 binomials < 0.8 share
        k = {d['column']: d['kind'] for d in L.detect(self.lib, self.mine[:3])}
        self.assertEqual(k.get('name'), 'taxon_name')

    def test_changed_source_flagged(self):
        self.lib.ds('taxo')['sha256'] = '0' * 64
        self.assertTrue(L.fetch(self.lib, 'taxo')['receipt'].get('changed'))

    def test_count_op(self):
        lib = self.lib; lib.t['recipes'].append({'dataset': 'mine', 'step': '3', 'op': 'count', 'arg': 'code', 'arg2': '', 'about': ''})
        t = L.fetch(lib, 'mine')['table']
        self.assertEqual(t[0], {'code': 'MA', 'n': '1'}); self.assertEqual(len(t), 4)


@unittest.skipUnless(os.path.exists(os.path.join(L.CACHE, 'mdd.csv')), 'run library.py build first to fetch the real files')
class RealData(unittest.TestCase):
    def test_portal_links(self):
        lib = L.Lib()
        out = L.link(lib, L.fetch(lib, 'portal-species')['table'], 'portal-species', L.fetch(lib, 'mdd')['table'], 'mdd')
        self.assertEqual(sum(l['status'] == 'linked' for l in out), 20)
        pm = next(l for l in out if l['code'] == 'PM')
        self.assertEqual(pm['status'], 'held'); self.assertIn('Peromyscus sonoriensis', pm['suggest'].split('|'))
        col_out = L.link(lib, L.fetch(lib, 'college-admissions')['table'], 'college-admissions', L.fetch(lib, 'college-tuition')['table'], 'college-tuition')
        self.assertEqual(len(col_out), 139)
        self.assertGreaterEqual(sum(l['status'] == 'linked' for l in col_out), 75)
        mit = next(l for l in col_out if l['name'] == 'Massachusetts Institute Of Technology')
        self.assertEqual(mit['status'], 'held')
        self.assertIn('Massachusetts Institute of Technology', mit['suggest'].split('|'))

    def test_pinned_hashes_match(self):
        lib = L.Lib()
        for d in ('mdd', 'portal-species', 'portal-surveys', 'college-tuition', 'college-admissions', 'uk-museums', 'irs-1023ez'):
            self.assertFalse(L.fetch(lib, d)['receipt'].get('changed'), d)


@unittest.skipUnless(any(f.startswith('m21-bach') for f in os.listdir(L.CACHE)) if os.path.isdir(L.CACHE) else False, 'fetch m21-bach first')
class MusicExtract(unittest.TestCase):
    def test_one_file_per_catalogued_piece(self):
        import music; out = tempfile.mkdtemp()
        try:
            ix = music.extract(out, 'm21-bach')
            self.assertEqual(len(ix), sum(r['dataset'] == 'm21-bach' for r in L.rows('pieces')))
            self.assertTrue(all(os.path.getsize(os.path.join(out, r['file'])) > 0 for r in ix))
        finally: shutil.rmtree(out)

    def test_refuses_a_licence_without_copies(self):
        import music; lib = L.Lib(); out = tempfile.mkdtemp()
        try:
            for d in lib.t['datasets']:
                if d['dataset'] == 'm21-bach': d['licence'] = 'CC-BY-NC-4.0'
            self.assertEqual(music.extract(out, 'm21-bach', lib), [])
        finally: shutil.rmtree(out)


class Creators(unittest.TestCase):
    """creators.py: every known-bad creator or count row is refused; the passes follow the rows."""
    def book(self):
        import creators as CR
        d = fixture_dir(); self.addCleanup(shutil.rmtree, d); return CR, CR.Book(d)

    def good(self, **kw):
        r = {'creator': 'zed', 'name': 'Zed', 'kind': 'music', 'size': 'solo', 'homepage': 'https://zed.example/', 'links': 'https://zed.example/a',
             'thumbnail': '', 'thumbnail_from': '', 'licence': 'CC0-1.0', 'credit_line': 'Zed', 'welcome': 'own-words',
             'welcome_evidence': 'https://zed.example/: use it how you like', 'ai_ok': 'unasked', 'ai_evidence': '', 'support': '',
             'contact': '', 'status': 'approved', 'found_by': 'test', 'checked_at': '2026-12-07'}
        r.update(kw); return r

    def test_shipped_rows_pass(self):
        CR, b = self.book(); self.assertEqual(CR.check(b), [])

    def test_known_bad_creators_refused(self):
        CR, b = self.book()
        for kw in ({'name': ''}, {'kind': 'spreadsheets'}, {'size': 'huge'}, {'homepage': 'http://zed.example/'}, {'welcome': 'maybe'},
                   {'ai_ok': 'sure'}, {'welcome_evidence': 'they said so'}, {'ai_ok': 'no', 'ai_evidence': 'they said no'},
                   {'licence': 'made-up'}, {'thumbnail': 'https://zed.example/t.png'}, {'status': 'loved'}):
            r = self.good(**kw); b.creators.append(r)
            self.assertTrue(CR.gate(b, r), f'{kw} should be refused'); b.creators.remove(r)
        b.creators += [self.good(), self.good()]
        self.assertIn('twice', CR.gate(b, b.creators[-1]))

    def test_known_bad_counts_refused(self):
        CR, b = self.book()
        o = {'creator': 'komiku', 'signal': 'fma_plays', 'value': '10', 'source': 'https://x.example/', 'observed_at': '2026-12-07', 'note': ''}
        self.assertEqual(CR.gate_obs(b, o), '')
        for k, v in (('creator', 'nobody'), ('signal', 'vibes'), ('value', 'lots'), ('value', '-1'), ('source', 'a friend'), ('observed_at', 'today')):
            self.assertTrue(CR.gate_obs(b, dict(o, **{k: v})), f'{k}={v} should be refused')

    def test_passes_follow_the_rows(self):
        CR, b = self.book(); p = CR.passes(b)
        self.assertEqual([c['creator'] for c in p['loved']][:1], ['macleod'])          # the biggest reach leads
        self.assertIn('0x72', [c['creator'] for c in p['lift']])                        # solo, unmeasured reach, loved
        ask = {c['creator']: c['why_not'] for c in p['ask']}
        self.assertIn('ai-rights', ask['thefatrat']); self.assertIn('AI/Machine Learning', ask['abstraction'])
        self.assertIn('welcome', ask['kenney'])                                          # concerned about AI: ask first
        for c in b.creators:
            if c['creator'] == 'holizna': c['ai_ok'] = 'no'; c['ai_evidence'] = 'https://x.example/: no AI please'
        self.assertIn('holizna', [c['creator'] for c in CR.passes(b)['ask']])          # a creator's no takes them off at once
        for c in b.creators:
            if c['creator'] == 'komiku': c['welcome'] = 'reserved'; c['welcome_evidence'] = 'https://x.example/: all rights reserved'
        self.assertIn('komiku', [c['creator'] for c in CR.passes(b)['ask']])           # reserved rights, even with no word on AI

    def test_known_bad_neighbour_checks_refused(self):
        CR, b = self.book()
        k = {'creator': 'komiku', 'checked_at': '2026-12-07', 'result': 'clear', 'lens': '', 'finding': '', 'sources': '', 'searched': 'komiku', 'checked_by': 't'}
        b.checks = [x for x in b.checks if x['creator'] != 'komiku'] + [k]; self.assertEqual(CR.gate_check(b, k), '')
        for kw in ({'creator': 'nobody'}, {'result': 'fine'}, {'searched': ''}, {'checked_at': 'today'}, {'sources': 'http://x.example/'},
                   {'result': 'fail'}, {'result': 'fail', 'sources': 'https://x.example/'}, {'result': 'fail', 'sources': 'https://x.example/', 'lens': 'R9'}):
            k2 = dict(k, **kw); b.checks[-1] = k2
            self.assertTrue(CR.gate_check(b, k2), f'{kw} should be refused')
        b.checks[-1] = dict(k, result='fail', sources='https://x.example/', lens='R2')
        self.assertEqual(CR.gate_check(b, b.checks[-1]), '')

    def test_neighbour_check_decides(self):
        CR, b = self.book()
        b.checks = [k for k in b.checks if k['creator'] != 'holizna']
        self.assertIn('no neighbour check', next(c['why_not'] for c in CR.passes(b)['ask'] if c['creator'] == 'holizna'))
        b.checks.append({'creator': 'holizna', 'checked_at': '2026-12-07', 'result': 'fail', 'lens': 'R2', 'finding': 'demeaned a group',
                         'sources': 'https://x.example/', 'searched': 'q', 'checked_by': 't'})
        self.assertIn('Mister Rogers', next(c['why_not'] for c in CR.passes(b)['ask'] if c['creator'] == 'holizna'))
        b.checks[-1]['result'] = 'unclear'
        self.assertIn('a person decides', next(c['why_not'] for c in CR.passes(b)['ask'] if c['creator'] == 'holizna'))

    def test_lift_reach_cap_is_a_row(self):
        CR, b = self.book()
        for s in b.lib.t['settings']:
            if s['key'] == 'lift_reach_max': s['value'] = '100000'
        b.set = {s['key']: s['value'] for s in b.lib.t['settings']}
        self.assertNotIn('holizna', [c['creator'] for c in CR.passes(b)['lift']])       # 275,600 plays is over the new cap

    def test_ai_proposals_land_proposed_or_refused(self):
        CR, b = self.book(); n = len(b.lib.t['proposals'])
        rec = CR.propose(b, self.good(creator='newbie', status='approved'), [{'signal': 'itch_ratings', 'value': '12', 'source': 'https://x.example/', 'observed_at': '2026-12-07', 'note': ''}])
        self.assertEqual(rec['status'], 'proposed'); self.assertIn('waiting for a person', rec['why'])
        self.assertEqual(next(c for c in b.creators if c['creator'] == 'newbie')['status'], 'proposed')
        rec = CR.propose(b, self.good(creator='bad', welcome_evidence='trust me'))
        self.assertEqual(rec['status'], 'refused'); self.assertNotIn('bad', [c['creator'] for c in b.creators])
        self.assertEqual(len(b.lib.t['proposals']), n + 2)

    def test_no_creator_falls_between_passes(self):
        CR, b = self.book(); p = CR.passes(b)
        self.assertEqual(b.num('loved_reach_min'), b.num('lift_reach_max'))             # the two passes meet: no gap
        self.assertIn('ketsa', [c['creator'] for c in p['loved']])                       # 14.3 million plays, love 0.83
        self.assertIn('karoryfer', [c['creator'] for c in p['welcome']])                 # they said yes; love not counted yet
        self.assertNotIn('karoryfer', [c['creator'] for c in p['ask']])

    def test_known_bad_tracks_refused(self):
        CR, b = self.book()
        t = {'track': 'z1', 'creator': 'komiku', 'credit': 'Komiku', 'title': 'Z', 'kind': 'song', 'page': 'https://x.example/',
             'licence': 'CC0-1.0', 'genre': '', 'mood': '', 'length': '1:28', 'set': 'playlist', 'tags_by': 't', 'note': ''}
        b.tracks.append(t); self.assertEqual(CR.gate_track(b, t), '')
        for kw in ({'credit': ''}, {'kind': 'album'}, {'page': 'http://x.example/'}, {'page': 'dataset:nope'}, {'length': '88 s'},
                   {'licence': 'proprietary'}, {'licence': 'CC-BY-NC-4.0'}, {'licence': 'CC-BY-4.0'},
                   {'creator': 'kenney'}, {'creator': 'thefatrat', 'licence': 'CC0-1.0'}, {'creator': 'abstraction'},
                   {'creator': 'no-row', 'licence': 'proprietary'}, {'creator': 'no-row', 'licence': 'CC-BY-NC-4.0'}):
            t2 = dict(t, **kw); b.tracks[-1] = t2
            self.assertTrue(CR.gate_track(b, t2), f'{kw} should be refused')
        b.tracks[-1] = dict(t, creator='bach', credit='J. S. Bach', licence='music21-corpus', page='dataset:m21-bach', kind='score', length='')
        self.assertEqual(CR.gate_track(b, b.tracks[-1]), '')                              # out of copyright: no creator row needed
        b.tracks.append(dict(t)); b.tracks.append(dict(t))
        self.assertIn('twice', CR.gate_track(b, b.tracks[-1]))

    def test_a_creator_saying_no_drops_their_tracks(self):
        CR, b = self.book()
        self.assertTrue(any(t['creator'] == 'ketsa' for t in CR.playlist(b)))
        for c in b.creators:
            if c['creator'] == 'ketsa': c['ai_ok'] = 'no'; c['ai_evidence'] = 'https://x.example/: no AI please'
        self.assertFalse(any(t['creator'] == 'ketsa' for t in CR.playlist(b)))
        self.assertTrue(CR.check(b))                                                       # and the shipped rows now fail loudly

    def test_playlist_example_builds_and_checks(self):
        ex = os.path.join(HERE, '..', '..', 'data', 'examples')
        r = subprocess.run([sys.executable, os.path.join(ex, 'check.py'), 'playlist'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class WorldRows(unittest.TestCase):
    """world.py's row check: each known-bad milestone or preset row must be refused, and the shipped rows must pass."""
    M = {'lex', 'pop'}
    def ok_rows(self):
        return ([{'milestone': 'm1', 'measure': 'lex', 'op': '>=', 'threshold': '60', 'forgive': '3'}],
                [{'preset': 'p1', 'view': 'crossings', 'target': 'm1', 'from': '1800', 'to': '2025'},
                 {'preset': 'p2', 'view': 'bands', 'target': 'lex', 'from': '1800', 'to': '2025'}])

    def test_good_rows_pass(self):
        import world; self.assertEqual(world.check(*self.ok_rows(), self.M), [])

    def test_shipped_rows_pass(self):
        import world
        ms = [r for r in L.rows('milestones') if r['collection'] == 'world']; ps = [r for r in L.rows('presets') if r['collection'] == 'world']
        measures = {r['column'] for r in L.rows('collections') if r['collection'] == 'world' and r['role'] == 'measure'}
        self.assertEqual(world.check(ms, ps, measures), [])

    def test_known_bad_rows_refused(self):
        import world
        bad = [('m', 'measure', 'nope'), ('m', 'op', '>'), ('m', 'threshold', 'sixty'), ('m', 'forgive', ''),
               ('p', 'view', 'bubbles'), ('p', 'target', 'lex'), ('p', 'from', '2030')]
        for kind, key, val in bad:
            ms, ps = copy.deepcopy(self.ok_rows())
            (ms[0] if kind == 'm' else ps[0])[key] = val
            self.assertTrue(world.check(ms, ps, self.M), f'{kind} {key}={val} should be refused')


class CatalogAndSpines(unittest.TestCase):
    """C23 checks: >=2.2x non-healthcare expansion, verified licences, catalog pitfalls, multi-taxonomy rows, and join-spine matchmaker."""
    def test_non_healthcare_expansion_and_audience_balance(self):
        lib = L.Lib()
        self.assertGreaterEqual(len(lib.t['datasets']), 33)  # >= 2.2x incumbent 15
        cat = {c['dataset']: c for c in lib.t['catalog']}
        self.assertEqual(set(cat), {d['dataset'] for d in lib.t['datasets']})
        schools = [d for d, c in cat.items() if c['audience'] == 'schools']
        nonprofits_civic = [d for d, c in cat.items() if c['audience'] in ('nonprofits', 'civic')]
        self.assertGreaterEqual(len(schools), 8)
        self.assertGreaterEqual(len(nonprofits_civic), 10)

    def test_verified_licences_and_pinned_checksums(self):
        lib = L.Lib()
        uses = {l['licence']: l['use'] for l in lib.t['licences']}
        abouts = {l['licence']: l['about'] for l in lib.t['licences']}
        for r in lib.t['datasets']:
            self.assertIn(r['licence'], uses)
            self.assertNotEqual(uses[r['licence']], 'refuse')
            self.assertTrue(abouts[r['licence']].strip(), f'licence {r["licence"]} needs explicit permission summary')
            self.assertTrue(r['credit'].strip(), r['dataset'])
            if r['format'] == 'csv' and uses[r['licence']].startswith('derive'):
                self.assertEqual(len(r['sha256']), 64, r['dataset'])
                self.assertGreater(int(r['bytes']), 0, r['dataset'])

    def test_known_bad_catalog_and_taxonomy_rows_refused(self):
        d = fixture_dir(); self.addCleanup(shutil.rmtree, d)
        lib = L.Lib(d, fake)
        base_cat = copy.deepcopy(lib.t['catalog'])
        for bad in ({'dataset': 'ghost', 'audience': 'schools', 'grain': 'row', 'primary_key': 'id', 'pitfall': 'watch'},
                    {'dataset': 'taxo', 'audience': 'healthcare-only', 'grain': 'row', 'primary_key': 'id', 'pitfall': 'watch'},
                    {'dataset': 'taxo', 'audience': 'schools', 'grain': '', 'primary_key': 'id', 'pitfall': 'watch'},
                    dict(base_cat[0])):
            lib.t['catalog'] = copy.deepcopy(base_cat) + [bad]
            self.assertTrue(L.check(lib), f'bad catalog row {bad} should be refused')
        lib.t['catalog'] = base_cat
        base_tx = copy.deepcopy(lib.t['taxonomies'])
        for bad_tx in (dict(base_tx[0], tree='bad1', taxonomy='ghost'),
                       dict(base_tx[0], tree='bad2', source='ghost'),
                       dict(base_tx[0], tree='bad3', taxonomy='mine')):  # mine has 0 rank columns
            lib.t['taxonomies'] = copy.deepcopy(base_tx) + [bad_tx]
            self.assertTrue(L.check(lib), f'bad taxonomy row {bad_tx} should be refused')

    def test_civic_and_school_key_detection(self):
        lib = L.Lib()
        sample = [
            {'ein': '93-0832412', 'leaid': '0400001', 'fips': '04013', 'zip': '85719', 'st': 'AZ', 'iso3': 'USA', 'tuition': '12400'},
            {'ein': '131624102', 'leaid': '0600002', 'fips': '06037', 'zip': '90012-1100', 'st': 'CA', 'iso3': 'CAN', 'tuition': '28500'},
            {'ein': '530196605', 'leaid': '4100003', 'fips': '41051', 'zip': '97204', 'st': 'OR', 'iso3': 'GBR', 'tuition': '9800'},
        ]
        got = {x['column']: x['kind'] for x in L.detect(lib, sample)}
        self.assertEqual(got.get('ein'), 'ein')
        self.assertEqual(got.get('leaid'), 'nces_id')
        self.assertEqual(got.get('fips'), 'fips')
        self.assertEqual(got.get('zip'), 'zip5')
        self.assertEqual(got.get('st'), 'state_us')
        self.assertEqual(got.get('iso3'), 'iso3')
        self.assertNotIn('tuition', got)

    def test_multi_rank_taxonomies_and_matchmaker_two_hop_lookup(self):
        lib = L.Lib()
        self.assertGreaterEqual(len(lib.t['taxonomies']), 3)
        trees = {t['tree'] for t in lib.t['taxonomies']}
        self.assertTrue({'mammals', 'colleges', 'museums'}.issubset(trees))
        mm = L.matchmaker(lib)
        spine_kinds = {s['kind'] for s in mm['spines']}
        self.assertTrue({'ein', 'fips', 'state_us', 'zip5', 'iso3'}.issubset(spine_kinds))
        sn_recipes = [r for r in mm['recipes'] if {r['left_audience'], r['right_audience']} & {'schools', 'nonprofits', 'civic'}]
        self.assertGreaterEqual(len(sn_recipes), 12)
        for persona in ('schools', 'nonprofits', 'civic'):
            # 1-hop audience filter reaches >= 3 joinable datasets with concrete SQL join recipes
            joinable = {r['left'] for r in mm['recipes'] if persona in (r['left_audience'], r['right_audience'])} | \
                       {r['right'] for r in mm['recipes'] if persona in (r['left_audience'], r['right_audience'])}
            self.assertGreaterEqual(len(joinable), 3, persona)
        self.assertTrue(any(p['status'] == 'proposed' and p['dataset'] == 'shelter-lifesaving' for p in lib.t['proposals']))
        self.assertTrue(any(p['status'] == 'refused' and p['gate'] == 'topic' for p in lib.t['proposals']))


if __name__ == '__main__':
    unittest.main(verbosity=1)
