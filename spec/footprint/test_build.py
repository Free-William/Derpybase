"""Witnesses for spec/footprint/build.py: the rows are sound, every block is current, and the checks bite."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


def copy_root():
    tmp = tempfile.mkdtemp()
    d, stages, kinds, parts, targets = build.load()
    names = {t['file'] for t in targets} | {p['where'] for p in parts} | {c for p in parts for c in p['check'].split('|') if c}
    names |= {build.HERE + '/rows/' + n for n in os.listdir(os.path.join(build.ROOT, build.HERE, 'rows'))}
    names |= {r['evidence'] for r in d['_hosts'] + d['_own'] + d['_security'] + d['_switch'] if r['evidence']}
    for n in names:
        os.makedirs(os.path.join(tmp, os.path.dirname(n)), exist_ok=True)
        shutil.copy(os.path.join(build.ROOT, n), os.path.join(tmp, n))
    return tmp


def edit(root, name, old, new):
    p = os.path.join(root, build.HERE, 'rows', name)
    t = open(p, encoding='utf-8').read()
    assert old in t, old
    open(p, 'w', encoding='utf-8').write(t.replace(old, new, 1))


class Footprint(unittest.TestCase):
    def test_rows_sound_and_blocks_current(self):
        files, bad = build.render()
        self.assertEqual(bad, [])
        for name, text in files.items():
            self.assertEqual(open(os.path.join(build.ROOT, name), encoding='utf-8').read(), text, name)

    def test_every_stage_will_named_is_covered(self):
        _, stages, _, parts, _ = build.load()
        have = {s['id'] for s in stages}
        for s in ('inputs', 'outputs', 'etl', 'semantic'):
            self.assertIn(s, have)
            self.assertTrue(any(p['stage'] == s for p in parts), s)

    def test_identity_and_tagline_untouched(self):
        brief = open(os.path.join(build.ROOT, 'DERPYBASE-IN-BRIEF.md'), encoding='utf-8').read()
        self.assertIn('**For People and AI that make mistakes.**', brief)
        *_, targets = build.load()
        for t in targets:
            self.assertIn('Universal Data Curation System', open(os.path.join(build.ROOT, t['file']), encoding='utf-8').read(), t['file'])
        spec = open(os.path.join(build.ROOT, 'spec/DERPYbase-spec-draft-0.1-merge-5.md'), encoding='utf-8').read()
        self.assertIn('**DERPYBase is a Universal Data Curation System:', spec)

    def test_the_whole_scope_has_rows(self):
        _, _, _, parts, _ = build.load()
        ids = {p['id'] for p in parts}
        for need in ('holds', 'returns', 'drafts', 'outbound', 'derpish', 'rights', 'apps'):
            self.assertIn(need, ids)

    def test_every_target_shows_the_short_definition(self):
        d, *_ , targets = build.load()
        for t in targets:
            self.assertIn(d['short'], open(os.path.join(build.ROOT, t['file']), encoding='utf-8').read(), t['file'])

    def test_built_without_a_test_is_refused(self):
        root = copy_root()
        edit(root, 'parts.csv', 'modules/rights/README.md,modules/rights/test_rights.py,entitlement,', 'modules/rights/README.md,,entitlement,')
        self.assertTrue(any('rights: built needs a check' in b for b in build.render(root)[1]))

    def test_a_test_that_never_names_the_part_is_refused(self):
        root = copy_root()
        edit(root, 'parts.csv', 'modules/rights/test_rights.py,entitlement,', 'modules/rights/test_rights.py,no_such_name_anywhere,')
        self.assertTrue(any("probe 'no_such_name_anywhere' not found" in b for b in build.render(root)[1]))

    def test_every_part_says_what_its_tests_reach(self):
        _, _, _, parts, _ = build.load()
        for p in parts:
            self.assertTrue(p['reaches'].strip(), p['id'])

    def test_one_part_can_belong_three_ways(self):
        _, _, _, parts, _ = build.load()
        mixed = {p['id'] for p in parts if len(p['kept_as'].split('|')) == 3}
        self.assertIn('their-layers', mixed)
        self.assertIn('overlay', mixed)

    def test_missing_file_unknown_kind_and_stage_are_refused(self):
        root = copy_root()
        edit(root, 'parts.csv', 'kernel/bi_roundtrip.py,kernel/test_bi_roundtrip.py', 'kernel/no_such.py,kernel/test_bi_roundtrip.py')
        edit(root, 'parts.csv', 'intake,8,etl,Intake', 'intake,8,elt,Intake')
        edit(root, 'parts.csv', 'inside those tools,generated,adapter', 'inside those tools,borrowed,adapter')
        bad = build.render(root)[1]
        self.assertTrue(any('no_such.py does not exist' in b for b in bad), bad)
        self.assertTrue(any('unknown stage elt' in b for b in bad), bad)
        self.assertTrue(any('unknown kept_as borrowed' in b for b in bad), bad)

    def test_role_and_beyond_are_required(self):
        root = copy_root()
        edit(root, 'parts.csv', ',core,built,kernel/derpybase_mini.py,kernel/test_derpybase_mini.py,stage(', ',kernel,built,kernel/derpybase_mini.py,kernel/test_derpybase_mini.py,stage(')
        edit(root, 'parts.csv', 'Refused attempts get receipts too', '')
        bad = build.render(root)[1]
        self.assertTrue(any('unknown role kernel' in b for b in bad), bad)
        self.assertTrue(any('receipts: say how it goes beyond' in b for b in bad), bad)

    def test_the_store_is_one_part_not_the_definition(self):
        d, *_ = build.load()
        self.assertFalse(d['short'].startswith('A DERPYBase is one curated store'))
        self.assertIn('not the whole of it', d['long'])

    def test_ground_names_real_parts_sides_and_tries(self):
        root = copy_root()
        edit(root, 'ground.csv', 'host,deliveries|dashboards', 'bedrock,deliveries|dashboardz')
        bad = build.render(root)[1]
        self.assertTrue(any('unknown side bedrock' in b for b in bad), bad)
        self.assertTrue(any('unknown part dashboardz' in b for b in bad), bad)

    def test_every_role_says_if_open_from_scratch(self):
        d, *_ = build.load()
        for r in d['_roles']:
            self.assertTrue(r['from_scratch'].startswith('Open'), r)
        self.assertTrue(any(g['side'] == 'foundation' for g in d['_ground']))

    def test_a_hand_edit_inside_a_block_is_stale(self):
        root = copy_root()
        p = os.path.join(root, 'llms.txt')
        t = open(p, encoding='utf-8').read()
        open(p, 'w', encoding='utf-8').write(t.replace('What a DERPYBase holds', 'What a DERPYBase is, roughly', 1))
        files, _ = build.render(root)
        self.assertNotEqual(open(p, encoding='utf-8').read(), files['llms.txt'])

    def test_duckdb_is_the_one_default_host(self):
        d, *_ = build.load()
        self.assertEqual([h['id'] for h in d['_hosts'] if h['role'] == 'default'], ['duckdb'])
        self.assertIn('DuckDB by default', d['host'])
        root = copy_root()
        edit(root, 'hosts.csv', 'duckdb,DuckDB,default', 'duckdb,DuckDB,option')
        edit(root, 'hosts.csv', 'sqlite,SQLite,reference', 'sqlite,SQLite,default')
        bad = build.render(root)[1]
        self.assertTrue(any('exactly one default host, and it is DuckDB' in b for b in bad), bad)

    def test_own_engines_say_their_gap_and_verdict(self):
        root = copy_root()
        edit(root, 'own-engines.csv', 'gap-filler,"Dashboard moves at a billion rows"', 'gap-filler,""')
        edit(root, 'own-engines.csv', 'engine,built,gap-filler,"Arrow', 'engine,built,replace-duckdb,"Arrow')
        edit(root, 'own-engines.csv', 'warm-answers,Answers kept warm through an append,engine,proposed,research,""', 'warm-answers,Answers kept warm through an append,engine,proposed,gap-filler,"appends"')
        bad = build.render(root)[1]
        self.assertTrue(any('rollups: a gap-filler names the gap' in b for b in bad), bad)
        self.assertTrue(any('bitflag-planes: unknown verdict replace-duckdb' in b for b in bad), bad)
        self.assertTrue(any('warm-answers: a proposed engine is research' in b for b in bad), bad)
        d, *_ = build.load()
        v = {o['id']: o['verdict'] for o in d['_own']}
        self.assertEqual((v['holds'], v['two-clocks'], v['receipts']), ('guarantee',) * 3)

    def test_host_evidence_must_exist(self):
        root = copy_root()
        edit(root, 'hosts.csv', 'docs/20-data-in-and-out.md', 'docs/nope.md')
        bad = build.render(root)[1]
        self.assertTrue(any('host parquet: evidence docs/nope.md does not exist' in b for b in bad), bad)

    def test_security_goes_to_the_host_and_the_provider(self):
        d, *_ = build.load()
        v = {s['id']: s['verdict'] for s in d['_security']}
        self.assertEqual((v['row-rules'], v['column-rules'], v['read-log'], v['sign-in'], v['evaluator']), ('host', 'host', 'host', 'standard', 'reference'))
        self.assertEqual((v['column-masks'], v['governance-receipts']), ('gap-filler', 'gap-filler'))
        root = copy_root()
        edit(root, 'security.csv', 'row-rules,Row-level security,host', 'row-rules,Row-level security,ours')
        edit(root, 'security.csv', 'column-rules,Column security: show or hide,host', 'column-rules,Column security: show or hide,gap-filler')
        bad = build.render(root)[1]
        self.assertTrue(any('row-rules: unknown verdict ours' in b for b in bad), bad)
        self.assertTrue(any('go to the host, the way everyone does it' in b for b in bad), bad)


    def test_switch_over_reviews_come_from_another_family(self):
        d, *_ = build.load()
        self.assertTrue(all(s['build'].split('-')[0] != s['review'].split('-')[0] for s in d['_switch']))
        root = copy_root()
        edit(root, 'switch-over.csv', ',none,antigravity-derpy,codex-beast,"Full-table', ',none,codex-beast,codex-derpy,"Full-table')
        bad = build.render(root)[1]
        self.assertTrue(any('store-parquet: the review comes from another model family' in b for b in bad), bad)


if __name__ == '__main__':
    unittest.main()
