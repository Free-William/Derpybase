"""Tests for pages/build.py: the real rows pass, and each known-bad row is caught.

  python pages/test_build.py
"""
import csv
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


class RealTree(unittest.TestCase):
    def test_rows_clean_and_blocks_fresh(self):
        pages, things, members = build.load()
        self.assertEqual(build.problems(pages, things, members), [])
        self.assertEqual(build.main(['--check']), 0)

    def test_menu_marks_the_current_page(self):
        pages, _, _ = build.load()
        bar = build.menu(pages, 'pages/mind-palace.md')
        self.assertIn('**Brain Carnival**', bar)
        self.assertIn('[Home](../README.md)', bar)
        self.assertNotIn('(mind-palace.md)', bar)

    def test_map_joins_shared_parts(self):
        pages, things, members = build.load()
        svg = build.module_map(pages, things, members)
        self.assertIn('class="link"', svg)
        self.assertIn('prefers-reduced-motion', svg)
        self.assertIn('prefers-color-scheme: dark', svg)


class KnownBad(unittest.TestCase):
    """Copy the tree's rows and pages, break one thing, and expect a named problem."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for sub in ('pages', 'modules'):
            os.makedirs(os.path.join(self.tmp, sub))
        shutil.copytree(build.ROWS, os.path.join(self.tmp, 'pages', 'rows'))
        pages, things, _ = build.load()
        for path in [p['path'] for p in pages] + [t['path'].split('#')[0] for t in things]:
            full = os.path.join(self.tmp, path)
            if path.endswith('/'):
                os.makedirs(full, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(full), exist_ok=True)
                open(full, 'w').close()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def append(self, name, line):
        with open(os.path.join(self.tmp, 'pages', 'rows', name), 'a', encoding='utf-8') as f:
            f.write(line + '\n')

    def problems(self):
        return build.problems(*build.load(self.tmp), root=self.tmp)

    def test_clean_copy_is_clean(self):
        self.assertEqual(self.problems(), [])

    def test_unknown_part(self):
        self.append('members.csv', 'studio,no-such-part')
        self.assertTrue(any('unknown part' in p for p in self.problems()))

    def test_unknown_page(self):
        self.append('members.csv', 'nowhere,kernel')
        self.assertTrue(any('unknown page' in p for p in self.problems()))

    def test_part_listed_twice(self):
        self.append('things.csv', 'kernel,Again,kernel/README.md,dup')
        self.assertTrue(any('listed twice' in p for p in self.problems()))

    def test_part_on_no_page(self):
        self.append('things.csv', 'orphan,Orphan,kernel/README.md,placed nowhere')
        self.assertTrue(any('orphan sits on no page' in p for p in self.problems()))

    def test_part_requires_a_path_before_any_fragment(self):
        pages, things, members = build.load(self.tmp)
        apps = next(t for t in things if t['id'] == 'rowapp-packs')
        for value in ('', '  ', '#section'):
            with self.subTest(value=value):
                apps['path'] = value
                self.assertIn('rowapp-packs: empty path', build.problems(pages, things, members, self.tmp))

    def test_apps_links_follow_the_destination_type(self):
        shutil.copytree(os.path.join(build.ROOT, 'pages', 'diagrams', 'rows'),
                        os.path.join(self.tmp, 'pages', 'diagrams', 'rows'))
        _, things, _ = build.load(self.tmp)
        apps = next(t for t in things if t['id'] == 'rowapp-packs')
        for path, route in (('apps/rowapp/packs/', 'tree'), ('apps/rowapp/packs', 'tree'),
                            ('apps/rowapp/packs/#section', 'tree'), ('README.md#section', 'blob')):
            with self.subTest(path=path):
                apps['path'] = path
                with open(os.path.join(self.tmp, 'pages', 'rows', 'things.csv'), 'w',
                          newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=list(apps))
                    writer.writeheader()
                    writer.writerows(things)
                self.assertEqual(self.problems(), [])
                files, bad = build.diagrams.render(self.tmp)
                self.assertEqual(bad, [])
                url = f'{build.diagrams.REPO}{route}/master/{path}'
                self.assertIn(f'href="{url}" target="_top"><title>Six row apps:', files['pages/diagrams/map.svg'])
                _, html = build.diagrams.tiles(self.tmp)
                self.assertIn(f'href="{path}"><img src="pages/diagrams/tiles/map-apps.svg"', html)

    def test_missing_path(self):
        self.append('things.csv', 'ghost,Ghost,nowhere/README.md,gone')
        self.append('members.csv', 'core,ghost')
        self.assertTrue(any('path not found' in p for p in self.problems()))

    def test_new_module_must_be_placed(self):
        os.makedirs(os.path.join(self.tmp, 'modules', 'brand-new'))
        open(os.path.join(self.tmp, 'modules', 'brand-new', 'module.csv'), 'w').close()
        self.assertTrue(any('module brand-new has no row' in p for p in self.problems()))

    def test_repeated_membership(self):
        self.append('members.csv', 'core,kernel')
        self.assertTrue(any('repeats' in p for p in self.problems()))

    def test_page_without_block_is_refused(self):
        with self.assertRaises(ValueError):
            build.replace_block('no markers here', 'menu', 'x')


class Diagrams(unittest.TestCase):
    """The approach diagrams and the clickable map, drawn from pages/diagrams/rows."""

    def test_rows_are_clean_and_every_picture_is_described(self):
        files, bad = build.diagrams.render(build.ROOT)
        self.assertEqual(bad, [])
        for path, svg in files.items():
            self.assertIn('<desc id="d">', svg, path)
            self.assertIn('prefers-reduced-motion', svg, path)
            self.assertIn('prefers-color-scheme: dark', svg, path)

    def test_map_boxes_link_to_real_parts(self):
        files, _ = build.diagrams.render(build.ROOT)
        svg = files['pages/diagrams/map.svg']
        self.assertGreaterEqual(svg.count('<a href="https://github.com/Free-William/Derpybase/'), 15)
        _, html = build.diagrams.tiles(build.ROOT)
        hrefs = [h for h in html.split('href="')[1:]]
        paths = {t['id']: t['path'] for t in build.read('things.csv')}
        nodes = build.diagrams.load(build.ROOT)['nodes']
        expected = [paths[n['link']] for n in nodes if n['diagram'] == 'map' and n.get('link')]
        self.assertCountEqual([h.split('"')[0] for h in hrefs], expected)
        for h in hrefs:
            self.assertTrue(os.path.exists(os.path.join(build.ROOT, h.split('"')[0])), h.split('"')[0])

    def test_tile_placements(self):
        rows = build.diagrams.load(build.ROOT)
        first, second = rows['tiles'][:2]
        for change, message in [
            (dict(line=first['line'], slot=first['slot']), 'shares'),
            (dict(node=first['node']), 'repeats'),
            (dict(node='nowhere'), 'unknown node'),
            (dict(slot='-1'), 'nonnegative'),
            (dict(line=''), 'nonnegative'),
        ]:
            with self.subTest(change=change):
                trial = [first, {**second, **change}, *rows['tiles'][2:]]
                errors = build.diagrams.problems(dict(rows, tiles=trial))
                self.assertTrue(any(message in e for e in errors), errors)
        for trial in (rows['tiles'][1:], []):
            errors = build.diagrams.problems(dict(rows, tiles=trial))
            self.assertIn('tiles.csv: missing placement for map/' + first['node'], errors)
        rows['tiles'].reverse()
        self.assertEqual(build.diagrams.problems(rows), [])

    def test_a_bad_row_is_named(self):
        rows = build.diagrams.load(build.ROOT)
        rows['edges'].append({'diagram': 'map', 'from': 'kernel', 'to': 'nowhere', 'label': '', 'step': '1', 'route': 'sideways'})
        bad = build.diagrams.problems(rows)
        self.assertTrue(any('unknown node nowhere' in b for b in bad))
        self.assertTrue(any('unknown route sideways' in b for b in bad))



class DerpishVizzes(unittest.TestCase):
    def test_the_derpish_vizzes_are_current_and_match_the_interpreter(self):
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        r = subprocess.run([sys.executable, os.path.join(here, 'derpish-viz', 'draw.py'), '--check'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_a_wrong_plane_is_caught(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('derpish_viz_draw', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'derpish-viz', 'draw.py'))
        draw = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(draw)
        rolls = draw.rows('rolls.csv')
        pl = draw.planes(rolls)
        pl['answer'][0][0] = not pl['answer'][0][0]      # roll A's answer flipped
        with self.assertRaises(SystemExit):
            draw.check_against_interpreter(rolls, pl)

if __name__ == '__main__':
    unittest.main()
