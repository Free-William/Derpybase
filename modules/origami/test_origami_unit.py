# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Fast Python + Node unit suite for modules/origami (also used by tools/mutate/run.py)."""
import copy
import json
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
import sys  # noqa: E402
sys.path.insert(0, HERE)
import build as origami_build  # noqa: E402


def run_node_gate(expr, payload):
    code = (
        "const G=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
        "const D=JSON.parse(s);process.stdout.write(JSON.stringify((" + expr + ")(G,D)))})"
    )
    r = subprocess.run(['node', '-e', code, os.path.join(HERE, 'gate.js')],
                       input=json.dumps(payload), capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        raise AssertionError('node gate.js failed: ' + r.stderr)
    return json.loads(r.stdout)


def load_rows():
    d = os.path.join(HERE, 'rows')
    return {t: origami_build.read_table(d, t) for t in origami_build.COLS}


class OrigamiUnitTests(unittest.TestCase):
    def test_shipped_rows_shape_and_gate_clean(self):
        T = load_rows()
        self.assertEqual(origami_build.shape(T), [])
        self.assertEqual(origami_build.problems(T), [])

    def test_shape_rejects_bad_coords_kind_fold_severity_and_duplicates(self):
        T = load_rows()
        bad_x = copy.deepcopy(T)
        bad_x['vertices'][0]['x'] = 'nanx'
        self.assertTrue(any('not a number' in m for m in origami_build.shape(bad_x)))

        bad_kind = copy.deepcopy(T)
        bad_kind['vertices'][0]['kind'] = 'floating'
        self.assertTrue(any('kind must be' in m for m in origami_build.shape(bad_kind)))

        bad_fold = copy.deepcopy(T)
        bad_fold['creases'][0]['fold'] = 'X'
        self.assertTrue(any('must be M, V or B' in m for m in origami_build.shape(bad_fold)))

        bad_sev = copy.deepcopy(T)
        bad_sev['checks'][0]['severity'] = 'warn'
        self.assertTrue(any('severity' in m for m in origami_build.shape(bad_sev)))

        bad_fd = copy.deepcopy(T)
        bad_fd['patterns'][0]['fold_default'] = '1.5'
        self.assertTrue(any('fold_default' in m for m in origami_build.shape(bad_fd)))

        dup_v = copy.deepcopy(T)
        dup_v['vertices'].append(dict(dup_v['vertices'][0]))
        self.assertTrue(any('duplicate vertex' in m for m in origami_build.shape(dup_v)))

    def test_every_check_kind_catches_its_known_bad_input(self):
        T = load_rows()

        # 1. Kawasaki
        t = copy.deepcopy(T)
        for v in t['vertices']:
            if v['pattern'] == 'miura_cell' and v['vertex'] == 'v0':
                v['x'] = '66'
        self.assertIn('kawasaki', [p[0] for p in origami_build.problems(t)])

        # 2. Maekawa
        t = copy.deepcopy(T)
        for c in t['creases']:
            if c['pattern'] == 'miura_cell' and c['a'] == 'v0' and c['b'] == 'e1':
                c['fold'] = 'V'
        self.assertIn('maekawa', [p[0] for p in origami_build.problems(t)])

        # 3. Big-Little-Big crimp (passes Kawasaki and Maekawa!)
        t = copy.deepcopy(T)
        for c in t['creases']:
            if c['pattern'] == 'kite_vertex' and c['a'] == 'v0' and c['b'] == 'e0':
                c['fold'] = 'M'
            elif c['pattern'] == 'kite_vertex' and c['a'] == 'v0' and c['b'] == 'e2':
                c['fold'] = 'V'
        checks = [p[0] for p in origami_build.problems(t)]
        self.assertEqual(checks, ['no_self_fold'])

        # 4. Even degree
        t = copy.deepcopy(T)
        t['creases'] = [c for c in t['creases'] if not (c['pattern'] == 'miura_cell' and c['a'] == 'v0' and c['b'] == 'e3')]
        self.assertIn('even_degree', [p[0] for p in origami_build.problems(t)])

        # 5. Known vertex
        t = copy.deepcopy(T)
        t['creases'].append({'pattern': 'miura_cell', 'a': 'v0', 'b': 'ghost_v', 'fold': 'M'})
        self.assertIn('known_vertex', [p[0] for p in origami_build.problems(t)])

        # 6. Crossing creases
        t = copy.deepcopy(T)
        t['creases'].append({'pattern': 'miura_cell', 'a': 'e0', 'b': 'c2', 'fold': 'M'})
        self.assertIn('no_crossing', [p[0] for p in origami_build.problems(t)])

        # 7. Zero-length / duplicate crease
        t = copy.deepcopy(T)
        t['creases'].append({'pattern': 'miura_cell', 'a': 'v0', 'b': 'e1', 'fold': 'M'})
        self.assertIn('no_zero_crease', [p[0] for p in origami_build.problems(t)])

        # 8. Out of bounds interior vertex
        t = copy.deepcopy(T)
        for v in t['vertices']:
            if v['pattern'] == 'miura_cell' and v['vertex'] == 'v0':
                v['x'] = '104'
        self.assertIn('inside_sheet', [p[0] for p in origami_build.problems(t)])

        # 9. Sharp sector flag (< 10 deg)
        t = copy.deepcopy(T)
        for v in t['vertices']:
            if v['pattern'] == 'miura_cell' and v['vertex'] == 'e1':
                v['x'], v['y'] = '58', '0'
            if v['pattern'] == 'miura_cell' and v['vertex'] == 'e3':
                v['x'], v['y'] = '42', '0'
        flagged = [p for p in origami_build.problems(t) if p[0] == 'sharp_sector']
        self.assertTrue(flagged and flagged[0][1] == 'flag')

        # 10. Unknown check kind produces hold
        t = copy.deepcopy(T)
        t['checks'].append({'check': 'mystery', 'kind': 'unknown_rule', 'param': '', 'severity': 'hold', 'message': 'x'})
        self.assertIn('mystery', [p[0] for p in origami_build.problems(t)])

    def test_3d_rigid_fold_lengths_and_seams_exact_across_all_patterns(self):
        T = load_rows()
        res = run_node_gate(
            "(G, T) => T.patterns.map(p => { let l=0, s=0, f0=G.fold(T, p.pattern, 0).faces.length;"
            "for (const t of [0, 0.3, 0.65, 1.0]) { const f=G.fold(T, p.pattern, t); l=Math.max(l,f.maxLenErr); s=Math.max(s,f.maxSeamErr); }"
            "return {id: p.pattern, faces: f0, len: l, seam: s}; })",
            T
        )
        self.assertEqual(len(res), 4)
        for row in res:
            self.assertGreaterEqual(row['faces'], 4)
            self.assertLess(row['len'], 1e-9, msg=row)
            self.assertLess(row['seam'], 1e-9, msg=row)

    def test_kawasaki_break_creates_real_3d_seam_tear(self):
        T = load_rows()
        for v in T['vertices']:
            if v['pattern'] == 'miura_cell' and v['vertex'] == 'v0':
                v['x'] = '66'
        res = run_node_gate("(G, T) => { const f=G.fold(T, 'miura_cell', 0.8); return {tears: f.tears.length, seam: f.maxSeamErr}; }", T)
        self.assertGreater(res['tears'], 0)
        self.assertGreater(res['seam'], 1.0)

    def test_miura_sheet_v11_local_pass_vs_rigid_preview_tear(self):
        # Regression (PR 230 review): v11 -> (32.04, 29.79) satisfies local flat-fold checks
        # while the multi-vertex 3D rigid preview tears at 50% (3 tears, ~0.381 units).
        T = load_rows()
        for v in T['vertices']:
            if v['pattern'] == 'miura_sheet' and v['vertex'] == 'v11':
                v['x'], v['y'] = '32.04', '29.79'
        res = run_node_gate(
            "(G, T) => ({probs: G.problems(T), f: G.fold(T, 'miura_sheet', 0.5)})",
            T,
        )
        self.assertEqual(res['probs'], [])
        self.assertEqual(len(res['f']['tears']), 3)
        self.assertAlmostEqual(res['f']['maxSeamErr'], 0.3805, places=3)

    def test_locus_and_snap_land_on_exact_kawasaki(self):
        T = load_rows()
        res = run_node_gate(
            "(G, T) => ({segs: G.locus(T, 'miura_cell', 'v0').length, snap: G.snap(T, 'miura_cell', 'v0', 51.5, 42, 4)})",
            T
        )
        self.assertGreater(res['segs'], 10)
        self.assertIsNotNone(res['snap'])
        self.assertAlmostEqual(res['snap']['x'], 50.0, places=2)
        self.assertLess(res['snap']['err'], 1e-3)

    def test_crimp_edge_cases_double_pinch_and_final_sign(self):
        # Degree-6 double-pinched vertex (passes Kawasaki 180/180 and Maekawa |2-4|=2) must be rejected by opposite-sign crimp
        res = run_node_gate(
            "(G) => ({dbl: G.crimpOk([30, 60, 90, 30, 60, 90], ['M', 'M', 'V', 'V', 'V', 'V']),"
            "mismatch2: G.crimpOk([60, 60, 120, 120], ['M', 'V', 'M', 'V']),"
            "ok6: G.crimpOk([45, 90, 45, 45, 90, 45], ['M', 'V', 'V', 'M', 'V', 'V'])})",
            {}
        )
        self.assertFalse(res['dbl'])
        self.assertFalse(res['mismatch2'])
        self.assertTrue(res['ok6'])

    def test_build_writes_valid_self_contained_html(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, 'origami.html')
            origami_build.build_page(os.path.join(HERE, 'rows'), out)
            with open(out, encoding='utf-8') as f:
                html = f.read()
            self.assertNotIn('/*ROWS*/', html)
            self.assertNotIn('/*GATE*/', html)
            self.assertIn('window.ORIGAMI_ROWS=', html)
            self.assertIn('window.FEEL_ROWS=', html)


if __name__ == '__main__':
    unittest.main()
