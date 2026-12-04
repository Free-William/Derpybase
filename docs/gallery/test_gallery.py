# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the features gallery. Each check runs on the real files, then on a known-bad copy it must catch.

    python3 docs/gallery/test_gallery.py
"""
import copy, os, shutil, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_gallery as g

ROWS = g.load()
FRONT, PAGE = g.read(g.FRONT), g.read(g.PAGE)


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
        for r in (r for r in ROWS if g.pr_of(r)):
            self.assertIn(f'{r["title"]} (in review, PR {g.pr_of(r)})'.replace("'", "'"), g.readme_block(ROWS).replace('&quot;', '"'))
            self.assertIn(g.esc(f'{r["area"]}, preview'), PAGE)
            self.assertIn(f'**In review, [PR {g.pr_of(r)}]', PAGE)
        # known-bad: the same row marked on master gets no note
        r = copy.deepcopy(next(r for r in ROWS if g.pr_of(r))); r['status'] = 'on master'
        self.assertNotIn('**In review', g.gallery_page([r]))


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
        self.assertEqual(g.check_links(FRONT, PAGE), [])
        block = FRONT[FRONT.index(g.START):FRONT.index(g.END)]
        self.assertEqual(block.count('href="docs/gallery/README.md#'), len(g.front_rows(ROWS)))

    def test_a_broken_anchor_is_caught(self):
        r = ROWS[0]
        page = PAGE.replace(f'### {r["title"]}\n', '### Renamed heading\n', 1)
        self.assertTrue(any(g.slug(r['title']) in p for p in g.check_links(FRONT, page)))

    def test_anchor_rules_match_github(self):
        self.assertEqual(g.slug('Tableau T1b: your data source, improved'), 'tableau-t1b-your-data-source-improved')
        self.assertEqual(g.slug("Pull lines and Member's attributes"), 'pull-lines-and-members-attributes')
        self.assertEqual(g.anchors('## Team & AI\n## Team & AI\n'), {'team--ai', 'team--ai-1'})


class Fresh(unittest.TestCase):
    def test_pages_are_up_to_date_with_the_csv(self):
        self.assertEqual(g.check_fresh(ROWS, FRONT, PAGE), [])
        self.assertEqual(g.splice(FRONT, g.readme_block(ROWS)), FRONT)  # rebuilding changes nothing

    def test_a_stale_block_or_page_is_caught(self):
        edited = copy.deepcopy(ROWS); edited[0]['title'] = 'Something else'
        probs = ' | '.join(g.check_fresh(edited, FRONT, PAGE))
        self.assertIn('README gallery block is out of date', probs)
        self.assertIn('docs/gallery/README.md is out of date', probs)
        self.assertIn('no <!-- gallery:start -->', ' '.join(g.check_fresh(ROWS, 'no markers here', PAGE)))

    def test_gallery_page_grid_is_even(self):
        def even(block):
            rows = block.split('<tr>')[1:]
            sized = block.count(f'width="{g.SHOW_W}" height="{g.SHOW_W * g.TH // g.TW}"')
            return bool(rows) and all(r.count('<td') == g.PER_ROW for r in rows) and sized == block.count('<img')
        grid = lambda rows: g.grid(rows, lambda r: '#x', g.thumb_rel)
        self.assertTrue(even(grid(ROWS)))
        self.assertTrue(even(grid(ROWS[:5])))  # a short last row is padded
        # known-bad: a last row left short, and a thumbnail at its own size
        self.assertFalse(even(grid(ROWS[:5]).replace(f'<td width="{100 // g.PER_ROW}%"></td>', '')))
        self.assertFalse(even(grid(ROWS).replace(f'width="{g.SHOW_W}" height', 'width="200" height', 1)))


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
        self.assertEqual(g.gallery_page(ROWS).count('\n### '), len(ROWS))   # the gallery page keeps every one

    def test_a_grid_too_tall_is_caught(self):
        old = g.README_MAX
        try:
            g.README_MAX = 500
            many = [dict(copy.deepcopy(ROWS[0]), id=f'f{i}', title=f'Feature {i}') for i in range(120)]
            self.assertTrue(any('over half a screen' in p for p in g.check_front_fits(many)))
        finally:
            g.README_MAX = old

    def test_every_front_page_image_moves_except_the_memes(self):
        self.assertEqual(g.check_no_stills(FRONT), [])
        bad = FRONT + '\n![A chart](docs/images/some-chart.png)\n<img align="right" src="docs/images/shot.svg">\n'
        probs = ' | '.join(g.check_no_stills(bad))
        self.assertIn('some-chart.png', probs); self.assertIn('shot.svg', probs)


if __name__ == '__main__':
    unittest.main(verbosity=2)
