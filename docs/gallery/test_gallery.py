# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the features gallery. Each check runs on the real files, then on a known-bad copy it must catch.

    python3 docs/gallery/test_gallery.py
"""
import copy, os, shutil, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_gallery as g

ROWS = g.load()
FRONT, PAGES = g.read(g.FRONT), g.read_pages()
PAGE, ALL = PAGES['README.md'], '\n'.join(PAGES.values())
# The front page may go without a gallery slot while the README is rebuilt piece by piece (Studio + gallery come
# back in a later round). The block's own checks then run on a stand-in page that carries only the block.
GRID = FRONT if g.START in FRONT else '# Stand-in front page\n\n' + g.readme_block(ROWS) + '\n'


class Rows(unittest.TestCase):
    def test_csv_is_valid(self):
        self.assertEqual(g.validate(ROWS), [])

    def test_bad_rows_are_caught(self):
        bad = copy.deepcopy(ROWS)
        bad[1]['id'] = bad[0]['id']              # duplicate id
        bad[2]['area'] = 'Marketing'             # unknown area
        bad[3]['status'] = 'shipped'             # neither "on master" nor "in review, PR N"
        bad[4]['caption'] = 'x' * 40             # would wrap and break the even grid
        bad[5]['kind'] = 'still'; bad[5]['animation'] = 'docs/images/a-picture.png'   # a still is not a feature clip
        bad[6]['built_with'] = ''                # every feature says which tool builds it
        probs = ' | '.join(g.validate(bad))
        for want in ('used twice', 'unknown area', 'status must be', 'over 24 characters', 'a still is not accepted',
                     'built_with is empty'):
            self.assertIn(want, probs)

    def test_in_review_rows_say_so_on_both_pages(self):
        # Every feature may be on master (as on 2026-12-06), so mark one front-page row in review on a copy.
        rows = copy.deepcopy(ROWS)
        front = {r['id'] for r in g.front_rows(rows)}   # the README shows the best once the grid is full
        r = next(x for x in rows if x['id'] in front)
        r['status'] = 'in review, PR 999'
        self.assertEqual(g.pr_of(r), '999')
        self.assertIn(f'{r["title"]} (in review, PR 999)', g.readme_block(rows).replace('&quot;', '"').replace('&#x27;', "'"))
        self.assertIn(f'(in review, <a href="{g.REPO}/pull/999">PR 999</a>)', g.gallery_page(rows))
        self.assertIn('**In review, [PR 999]', g.area_pages(rows)[g.AREA_FILE[r['area']]])
        # known-bad: the same row marked on master gets no note
        r['status'] = 'on master'
        self.assertNotIn('**In review', ''.join(g.area_pages([r]).values())); self.assertNotIn('in review', g.gallery_page([r]))


class Files(unittest.TestCase):
    def test_every_animation_and_thumbnail_exists(self):
        self.assertEqual(g.check_files(ROWS), [])

    def test_missing_files_are_caught(self):
        with tempfile.TemporaryDirectory() as d:
            gal = os.path.join(d, 'gallery'); os.makedirs(os.path.join(gal, 'thumbs'))
            r0, r1 = copy.deepcopy(ROWS[0]), copy.deepcopy(ROWS[1])
            shutil.copy(os.path.join(g.HERE, g.thumb_rel(r1)), os.path.join(gal, g.thumb_rel(r1)))
            r1['animation'] = 'docs/images/no-such-clip.gif'
            probs = ' | '.join(g.check_files([r0, r1], root=g.ROOT, gal=gal))
            self.assertIn(f'{r0["id"]}: no thumbnail', probs)
            self.assertIn('no file docs/images/no-such-clip.gif', probs)

    def test_wrong_size_thumbnail_is_caught(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'thumbs'))
            r = copy.deepcopy(next(r for r in ROWS if r['kind'] == 'animation'))
            shutil.copy(os.path.join(g.ROOT, r['animation']), os.path.join(d, g.thumb_rel(r)))  # the full clip
            probs = ' | '.join(g.check_files([r], gal=d))
            self.assertIn(f'not {g.TW}x{g.TH}', probs)
            self.assertIn('bytes, over', probs)

    def test_read_next_targets_exist(self):
        self.assertEqual(g.check_read_next(ROWS), [])
        bad = copy.deepcopy([r for r in ROWS if not r['read_next'].startswith('http')][:2])
        bad[0]['read_next'] = 'docs/no-such-doc.md'
        bad[1]['read_next'] = bad[1]['read_next'].split('#')[0] + '#no-such-heading'
        probs = ' | '.join(g.check_read_next(bad))
        self.assertIn("doesn't exist", probs)
        self.assertIn('no heading for #no-such-heading', probs)


class Links(unittest.TestCase):
    def test_every_readme_thumbnail_lands_on_a_gallery_heading(self):
        self.assertEqual(g.check_links(FRONT, PAGES), [])
        self.assertEqual(g.check_links(GRID, PAGES), [])
        block = GRID[GRID.index(g.START):GRID.index(g.END)]
        self.assertEqual(len(__import__('re').findall(r'href="docs/gallery/[\w-]+\.md#', block)), len(g.front_rows(ROWS)))
        self.assertIn('href="docs/gallery/README.md">Browse the whole gallery', block)

    def test_a_broken_anchor_is_caught(self):
        r = g.front_rows(ROWS)[0]   # a row the front page shows, whichever is first among the best
        f = g.AREA_FILE[r['area']]
        broken = dict(PAGES, **{f: PAGES[f].replace(f'## {r["title"]}\n', '## Renamed heading\n', 1)})
        probs = g.check_links(GRID, broken)
        self.assertTrue(any(p.startswith('README links') and g.slug(r['title']) in p for p in probs))   # the front page's grid
        self.assertTrue(any(p.startswith('README.md links') and g.slug(r['title']) in p for p in probs))  # the gallery index

    def test_anchor_rules_match_github(self):
        self.assertEqual(g.slug('Tableau T1b: your data source, improved'), 'tableau-t1b-your-data-source-improved')
        self.assertEqual(g.slug("Pull lines and Member's attributes"), 'pull-lines-and-members-attributes')
        self.assertEqual(g.anchors('## Team & AI\n## Team & AI\n'), {'team--ai', 'team--ai-1'})


class Fresh(unittest.TestCase):
    def test_pages_are_up_to_date_with_the_csv(self):
        self.assertEqual(g.check_fresh(ROWS, FRONT, PAGES), [])
        self.assertEqual(g.splice(FRONT, g.readme_block(ROWS)), FRONT)  # rebuilding changes nothing

    def test_a_stale_block_or_page_is_caught(self):
        edited = copy.deepcopy(ROWS)
        next(r for r in edited if r['id'] == g.front_rows(ROWS)[0]['id'])['title'] = 'Something else'   # a front-page row
        probs = ' | '.join(g.check_fresh(edited, GRID, PAGES))
        self.assertIn('README gallery block is out of date', probs)
        self.assertIn('docs/gallery/README.md is out of date', probs)
        self.assertIn(f'docs/gallery/{g.AREA_FILE[edited[0]["area"]]} is out of date', probs)
        self.assertEqual(g.splice('no markers here', g.readme_block(ROWS)), 'no markers here')   # no slot: nothing drawn, nothing broken

    def test_the_index_and_the_area_pages_hold_every_feature(self):
        self.assertEqual(PAGE.count('<tr><td'), len(ROWS))                     # one index row per feature
        self.assertEqual(sum(t.count('\n## ') for f, t in PAGES.items() if f != 'README.md'), len(ROWS))
        self.assertNotIn('docs/images/', PAGE.replace('../images/', 'docs/images/'))   # the index shows thumbnails only


class FrontPage(unittest.TestCase):
    def test_grid_fits_half_a_screen(self):
        self.assertEqual(g.check_front_fits(ROWS), [])
        block = g.readme_block(ROWS)
        self.assertEqual(block.count('<img'), block.count(f'width="{g.FRONT_W}" height="{g.FRONT_H}"'))
        self.assertNotIn('<table', block)

    def test_past_the_limit_only_the_best_are_shown(self):
        many = [dict(copy.deepcopy(ROWS[i % len(ROWS)]), id=f'f{i}', title=f'Feature {i}', best='y' if i % 3 else '')
                for i in range(g.README_MAX + 30)]
        shown = g.front_rows(many)
        self.assertTrue(all(r['best'] == 'y' for r in shown))
        self.assertLessEqual(len(shown), g.README_MAX)
        self.assertEqual(g.check_front_fits(many), [])
        self.assertIn(f'The best {len(shown)} of {len(many)}', g.readme_block(many))
        self.assertEqual(g.gallery_page(ROWS).count('<tr><td'), len(ROWS))   # the gallery keeps every one

    def test_a_grid_too_tall_is_caught(self):
        old = g.README_MAX
        try:
            g.README_MAX = 500
            many = [dict(copy.deepcopy(ROWS[0]), id=f'f{i}', title=f'Feature {i}') for i in range(120)]
            self.assertTrue(any('over half a screen' in p for p in g.check_front_fits(many)))
        finally:
            g.README_MAX = old

    def test_every_front_page_image_moves_except_the_header(self):
        self.assertEqual(g.check_no_stills(FRONT), [])
        bad = FRONT + '\n![A chart](docs/images/some-chart.png)\n<img align="right" src="docs/images/shot.svg">\n'
        probs = ' | '.join(g.check_no_stills(bad))
        self.assertIn('some-chart.png', probs); self.assertIn('shot.svg', probs)


if __name__ == '__main__':
    unittest.main(verbosity=2)
