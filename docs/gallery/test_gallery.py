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
        probs = ' | '.join(g.validate(bad))
        for want in ('used twice', 'unknown area', 'status must be', 'over 24 characters'):
            self.assertIn(want, probs)

    def test_in_review_rows_say_so_on_both_pages(self):
        for r in (r for r in ROWS if g.pr_of(r)):
            self.assertIn(f'in review, PR {g.pr_of(r)}', g.readme_block(ROWS))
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
            self.assertIn('not 240x150', probs)
            self.assertIn('bytes, over', probs)

    def test_read_next_targets_exist(self):
        self.assertEqual(g.check_read_next(ROWS), [])
        bad = copy.deepcopy(ROWS[:2])
        bad[0]['read_next'] = 'docs/no-such-doc.md'
        bad[1]['read_next'] = bad[1]['read_next'].split('#')[0] + '#no-such-heading'
        probs = ' | '.join(g.check_read_next(bad))
        self.assertIn("doesn't exist", probs)
        self.assertIn('no heading for #no-such-heading', probs)


class Links(unittest.TestCase):
    def test_every_readme_thumbnail_lands_on_a_gallery_heading(self):
        self.assertEqual(g.check_links(FRONT, PAGE), [])
        block = FRONT[FRONT.index(g.START):FRONT.index(g.END)]
        self.assertEqual(block.count('href="docs/gallery/README.md#'), len(ROWS))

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
        edited = copy.deepcopy(ROWS); edited[0]['caption'] = 'Something else'
        probs = ' | '.join(g.check_fresh(edited, FRONT, PAGE))
        self.assertIn('README gallery block is out of date', probs)
        self.assertIn('docs/gallery/README.md is out of date', probs)
        self.assertIn('no <!-- gallery:start -->', ' '.join(g.check_fresh(ROWS, 'no markers here', PAGE)))

    def test_grid_is_even(self):
        def even(block):
            rows = block.split('<tr>')[1:]
            sized = block.count(f'width="{g.SHOW_W}" height="{g.SHOW_W * g.TH // g.TW}"')
            return bool(rows) and all(r.count('<td') == g.PER_ROW for r in rows) and sized == block.count('<img')
        self.assertTrue(even(g.readme_block(ROWS)))
        self.assertTrue(even(g.readme_block(ROWS[:5])))  # a short last row is padded
        # known-bad: a last row left short, and a thumbnail at its own size
        self.assertFalse(even(g.readme_block(ROWS).replace(f'<td width="{100 // g.PER_ROW}%"></td>', '')))
        self.assertFalse(even(g.readme_block(ROWS).replace('width="176" height="110"', 'width="200"', 1)))


if __name__ == '__main__':
    unittest.main(verbosity=2)
