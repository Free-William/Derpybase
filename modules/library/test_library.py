#!/usr/bin/env python3
"""Tests for the dataset library. Every gate gets a known-bad row it must refuse (spec 15.1). The fixtures are
invented and tiny; the real-data checks at the end run only when .cache/ holds the fetched files (library.py build)."""
import copy, csv, io, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as L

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

    def test_pinned_hashes_match(self):
        lib = L.Lib()
        for d in ('mdd', 'portal-species', 'portal-surveys'):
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


if __name__ == '__main__':
    unittest.main(verbosity=1)
