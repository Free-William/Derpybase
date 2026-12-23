# SPDX-License-Identifier: Apache-2.0
"""Failing-before / passing-after probe tests for C81 BI head-to-head findings F1-F9.

Runs with Python standard library (plus Node for JS round6/grid verification when available).
Each test_f1..test_f9 reproduces its root cause on master before the C81 fixes and passes after.
"""
import csv
import datetime
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

TL = Path(__file__).resolve().parent
BS = TL / 'bi_studio'
ROWS = TL / 'rows'

sys.path.insert(0, str(TL))
sys.path.insert(0, str(BS))

import bi_reference
import bi_score
import bi_studio_score
import ladder
import pbi_model
import tableau_ui
import ui_rows


def _has_node():
    return shutil.which('node') is not None


class TestC81Fixes(unittest.TestCase):
    # ------------------------------------------------------------------
    # F1: I7 As-Of Slider Reference & Desktop Timing Flaws
    # ------------------------------------------------------------------
    def test_f1_gearwell_asof_days_and_ps1_timing(self):
        # 1. Gearwell I7 dates must land in 5 distinct calendar months and end on 19523.
        self.assertTrue(hasattr(bi_reference, 'GEARWELL_ASOF_DAYS'),
                        'bi_reference must export GEARWELL_ASOF_DAYS')
        days = list(bi_reference.GEARWELL_ASOF_DAYS)
        self.assertEqual(len(days), 5)
        self.assertEqual(days[-1], 19523)
        months = {(datetime.date(1970, 1, 1) + datetime.timedelta(days=d)).strftime('%Y-%m')
                  for d in days}
        self.assertEqual(len(months), 5, f'expected 5 distinct calendar months, got {months}')

        # All producers/models agree on the exact same 5 Gearwell as-of days.
        self.assertEqual(list(pbi_model.DAYS), days)
        self.assertEqual(list(tableau_ui.DAYS), days)
        for name in ('bridge.py', 'hyper_moves.py', 'pbi_engine.py'):
            src = (BS / name).read_text(encoding='utf8')
            self.assertNotIn('range(19523 - 4 * 14, 19524, 14)', src,
                             f'{name} still uses duplicate-month 14-day I7 range')

        # 2. Desktop PS1 harnesses time all 5 days, use arithmetic median, and fix PBI -or race.
        tab_ps1 = (BS / 'tableau_ui_moves.ps1').read_text(encoding='utf8')
        pbi_ps1 = (BS / 'pbi_ui_moves.ps1').read_text(encoding='utf8')
        self.assertIn('function Get-Median', tab_ps1)
        self.assertIn('function Get-Median', pbi_ps1)
        self.assertNotIn('$ms[[int][Math]::Floor($ms.Count / 2)]', tab_ps1)
        self.assertNotIn('$mss[[int][Math]::Floor($mss.Count / 2)]', pbi_ps1)
        self.assertNotIn('((Get-Held) -ne $h0 -or (Get-AsofSig) -ne $sig0)', pbi_ps1)
        # PBI I7 must not silently drop null timeouts while reporting agree=yes.
        i7_block = pbi_ps1.split("'I7' {")[1].split("'I8' {")[0]
        self.assertNotIn('Where-Object { $_ -ne $null }', i7_block)
        self.assertIn('Test-AsofMatches', i7_block)
        # Both harnesses must step through all 5 days (including the last day).
        self.assertIn('($frames.Count - 1)', tab_ps1.split("'I7' {")[1].split("'I8' {")[0])
        self.assertIn('($frames.Count - 1)', i7_block)

    # ------------------------------------------------------------------
    # F2: Cross-Tool Workload & Measurement Asymmetries
    # ------------------------------------------------------------------
    def test_f2_cross_tool_parity_and_pbi_model_bloat(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / 'g20'
            (d / 'bi').mkdir(parents=True)
            out_ui = Path(td) / 'pbi_ui'
            pbi_model.write(d, out_ui, visuals='ui')
            tables_dir = out_ui / f'{pbi_model.NAME}.SemanticModel' / 'definition' / 'tables'
            # UI build must not import the unused dead `tall` table.
            self.assertFalse((tables_dir / 'tall.tmdl').exists(),
                             'pbi_model UI build must drop unused dead `tall` table')
            # `tall.parquet` must be read at most once across all TMDL tables (only in spans).
            tall_reads = sum(
                p.read_text(encoding='utf8').count('tall.parquet')
                for p in tables_dir.glob('*.tmdl')
            )
            self.assertEqual(tall_reads, 1, f'expected 1 tall.parquet read in UI model, got {tall_reads}')
            # Top visual must carry a Top-10 filter.
            top_v = json.loads((out_ui / f'{pbi_model.NAME}.Report' / 'definition' / 'pages' / 'p1'
                                / 'visuals' / 'top' / 'visual.json').read_text(encoding='utf8'))
            self.assertIn('filterConfig', top_v, 'PBI Top visual must carry Top-10 filterConfig')
            # Report-page tooltip with Trend sparkline must exist and attach to Area visual.
            pages = json.loads((out_ui / f'{pbi_model.NAME}.Report' / 'definition' / 'pages'
                                / 'pages.json').read_text(encoding='utf8'))
            self.assertIn('p_tip', pages['pageOrder'], 'PBI UI report must define sparkline tooltip page p_tip')
            area_v = json.loads((out_ui / f'{pbi_model.NAME}.Report' / 'definition' / 'pages' / 'p1'
                                 / 'visuals' / 'area' / 'visual.json').read_text(encoding='utf8'))
            self.assertIn('tooltip', area_v['visual'].get('objects', {}))

        # Power BI UI harness must wait for all tiles on I2/I5/I8, not just single KPI card.
        pbi_ps1 = (BS / 'pbi_ui_moves.ps1').read_text(encoding='utf8')
        self.assertIn('Test-TilesSettled', pbi_ps1)
        self.assertNotIn('Invoke-Move { Send-Mouse $it } { (Get-Kpi) -eq $want }', pbi_ps1)
        self.assertNotIn('Invoke-Move { Send-Mouse $refresh } { (Get-Kpi) -eq $a8 }', pbi_ps1)
        self.assertGreaterEqual(pbi_ps1.count('Test-TilesSettled {'), 6)

        # Studio I3 must not overwrite Trend with highlighted-only series; must keep totals & highlight Top.
        studio_html = (BS / 'studio_bi.html').read_text(encoding='utf8')
        i3_block = studio_html.split('// I3:')[1].split('// I4:')[0]
        self.assertNotIn('drawArea(S.totals, b.k); drawTrend(hi.trend);', i3_block)
        self.assertIn('drawTop', i3_block)

        # Studio I4 must preserve back_ms in drive.py instead of discarding H.back_ms.
        drive_src = (BS / 'drive.py').read_text(encoding='utf8')
        self.assertIn('back_ms', drive_src)

        # Tableau UI workbook must include Top-10 filter and produce well-formed XML.
        import xml.etree.ElementTree as ET
        twb_xml = tableau_ui.twb(Path('/tmp/g20-ui.hyper'))
        ET.fromstring(twb_xml)
        self.assertIn("count='10'", twb_xml)

        # Studio I8 must land late file on disk (staged file), not just flip an in-memory boolean.
        bridge_src = (BS / 'bridge.py').read_text(encoding='utf8')
        self.assertIn('late_landed.parquet', bridge_src)
        self.assertIn('shutil.copyfile', bridge_src)

    # ------------------------------------------------------------------
    # F3: Desktop UI Agreement Checks
    # ------------------------------------------------------------------
    def test_f3_desktop_agreement_precision_and_completeness(self):
        tab_ps1 = (BS / 'tableau_ui_moves.ps1').read_text(encoding='utf8')
        pbi_ps1 = (BS / 'pbi_ui_moves.ps1').read_text(encoding='utf8')
        pbi_model_src = (BS / 'pbi_model.py').read_text(encoding='utf8')

        # Tableau I3 must include kpi_total_kept in agree.
        i3_block = tab_ps1.split("'I3' {")[1].split("'I4' {")[0]
        self.assertIn('$v -eq $total', i3_block)
        self.assertIn('-and $kpiKept', i3_block)
        self.assertNotIn("agree = ($t -contains ('{0:N0}' -f $want));", tab_ps1)

        # Both desktop harnesses must enforce 1e-6 on I5 (not +-0.5).
        self.assertNotIn('-lt 0.5', tab_ps1)
        self.assertNotIn('-lt 0.5', pbi_ps1)
        self.assertIn('1e-6', tab_ps1)
        self.assertIn('1e-6', pbi_ps1)

        # Power BI KPI card must show 6 decimal places for I5 PMPM readback.
        self.assertIn('"6L"', pbi_model_src)

    # ------------------------------------------------------------------
    # F4: fill.py Sorted Ladder Digests, Ref Verification & -shared Notes
    # ------------------------------------------------------------------
    def test_f4_fill_sorted_digests_and_shared_notes(self):
        fill_src = (BS / 'fill.py').read_text(encoding='utf8')
        self.assertNotIn("json.dumps(answer, separators=(',', ':'))", fill_src)
        self.assertIn('sort_keys=True', fill_src)
        self.assertIn('shared identical queries', fill_src)

        # Canonical digest must match regardless of dict key order (Studio vs Hyper).
        a1 = {'area': [[1, 10]], 'trend': [[202301, 10]], 'top': [[1, 10]], 'kpi': [10]}
        a2 = {'kpi': [10], 'area': [[1, 10]], 'trend': [[202301, 10]], 'top': [[1, 10]]}
        d1 = hashlib.sha256(json.dumps(a1, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]
        d2 = hashlib.sha256(json.dumps(a2, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]
        self.assertEqual(d1, d2)

        # ladder.judge must record canonical ref_sha256 for downstream verification by fill.py.
        ladder_src = (BS / 'ladder.py').read_text(encoding='utf8')
        self.assertIn('ref_sha256', ladder_src)
        self.assertIn('ref_sha256', fill_src)

        # Existing results.csv -shared rows must carry the corrected engine_note.
        with (ROWS / 'results.csv').open(newline='', encoding='utf8') as f:
            res_rows = list(csv.DictReader(f))
        shared = [r for r in res_rows if '-shared' in r['scale']]
        self.assertEqual(len(shared), 12)
        for r in shared:
            self.assertIn('engine_note=shared identical queries', r['note'])
            self.assertNotIn('engine_note=each sheet runs its own query', r['note'])

    # ------------------------------------------------------------------
    # F5: ui_rows.py reps=5 Enforcement, results.csv Dedup & BI.md Sync
    # ------------------------------------------------------------------
    def test_f5_ui_rows_reps_and_results_bi_md_consistency(self):
        # 0-run and 1-run inputs must NEVER be marked agree=yes or usable.
        empty_doc = {'moves': {'I2': {'median_ms': 100.0, 'best_ms': 100.0, 'agree': True, 'runs': []}}}
        one_doc = {'moves': {'I2': {'median_ms': 100.0, 'best_ms': 100.0, 'agree': True,
                                    'runs': [{'ms': 100.0, 'agree': True}]}}}
        partial_timeout = {'moves': {'I2': {'median_ms': 100.0, 'best_ms': 100.0, 'agree': True,
                                            'runs': [{'ms': 100.0, 'agree': True}] * 4 + [{'ms': None, 'agree': True}]}}}
        for doc in (empty_doc, one_doc, partial_timeout):
            row = ui_rows.rows('pbi', 20, doc, '2026-12-23T00:00Z')[0]
            self.assertEqual(row[9], 'no', f'incomplete/timed-out doc must not agree=yes: {row}')
            self.assertIn('UNUSABLE:', row[11])

        # Positive control: 5 complete agreeing runs inside budget is usable + agree=yes.
        ok_doc = {'moves': {'I2': {'median_ms': 999.0, 'best_ms': 999.0, 'agree': True,
                                   'runs': [{'ms': t, 'agree': True} for t in (110, 120, 130, 140, 150)]}}}
        ok_row = ui_rows.rows('pbi', 20, ok_doc, '2026-12-23T00:00Z')[0]
        self.assertEqual(ok_row[7:10], [110.0, 130.0, 'yes'])
        self.assertIn('usable', ok_row[11])
        self.assertNotIn('UNUSABLE', ok_row[11])

        # results.csv must have zero duplicate active BI keys.
        with (ROWS / 'interactions.csv').open(newline='', encoding='utf8') as f:
            bi_moves = {r['id'] for r in csv.DictReader(f)} | {'extract-build', 'refresh'}
        with (ROWS / 'results.csv').open(newline='', encoding='utf8') as f:
            res_rows = list(csv.DictReader(f))
        seen = {}
        for r in res_rows:
            if r['workload'] in bi_moves:
                k = (r['machine'], r['scale'], r['workload'], r['engine'])
                seen[k] = seen.get(k, 0) + 1
        dups = {k: v for k, v in seen.items() if v > 1}
        self.assertEqual(dups, {}, f'duplicate BI keys in results.csv: {dups}')

        # BI.md must reflect PR 979 unloaded pbi-import-engine g20 numbers and include Open column on Dec 23 table.
        bi_md = (TL / 'BI.md').read_text(encoding='utf8')
        self.assertNotIn('| Gearwell 20 | pbi-import-engine | 41.8 |', bi_md)
        self.assertIn('| Gearwell 20 | pbi-import-engine | 37.3 | 24.1 | 22.3 | 5.2 | 35.0 | 21.1 | 127.8 | 9562.0 |', bi_md)
        self.assertIn('| Scale | Engine | Open | Filter | Highlight | Drill | Swap | Tooltip | Slider | Refresh |',
                      bi_md.split('### All eight moves clicked')[1])

    # ------------------------------------------------------------------
    # F6: Power BI Model & Engine Semantic / Scaling Bugs
    # ------------------------------------------------------------------
    def test_f6_pbi_model_and_engine_semantics(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / 'g20'
            (d / 'bi').mkdir(parents=True)
            out_gw = Path(td) / 'out_gw'
            pbi_model.write(d, out_gw, visuals='ui')

            # 1. `days` visual must bind `claims.paid` (not `claims.value`) so non-month days stay BLANK.
            days_v = json.loads((out_gw / f'{pbi_model.NAME}.Report' / 'definition' / 'pages' / 'p1'
                                 / 'visuals' / 'days' / 'visual.json').read_text(encoding='utf8'))
            y_proj = days_v['visual']['query']['queryState']['Y']['projections'][0]
            self.assertEqual(y_proj['queryRef'], 'claims.paid')
            pbi_ps1 = (BS / 'pbi_ui_moves.ps1').read_text(encoding='utf8')
            self.assertNotIn("$_.Current.Name -ne '0'", pbi_ps1)

            # 2. Gearwell `period` table must include `late_current.parquet`.
            period_tmdl = (out_gw / f'{pbi_model.NAME}.SemanticModel' / 'definition' / 'tables'
                           / 'period.tmdl').read_text(encoding='utf8')
            self.assertIn('late_current.parquet', period_tmdl)

            # 3. NYC `area` and `period` must read `late_current.parquet`, not `bi/late.parquet`.
            dn = Path(td) / 'nyc'
            (dn / 'bi').mkdir(parents=True)
            (dn / 'bi' / 'requests.parquet').write_bytes(b'')
            out_nyc = Path(td) / 'out_nyc'
            pbi_model.write(dn, out_nyc)
            for tname in ('area.tmdl', 'period.tmdl'):
                txt = (out_nyc / f'{pbi_model.NAME}.SemanticModel' / 'definition' / 'tables'
                       / tname).read_text(encoding='utf8')
                self.assertIn('late_current.parquet', txt, f'NYC {tname} must read late_current.parquet')
                self.assertNotIn('bi\\late.parquet', txt)
                self.assertNotIn('bi/late.parquet', txt)

        # 4. pbi_engine.py must not pack/wrap rowno with MOD(..., 100000000).
        pbi_eng_src = (BS / 'pbi_engine.py').read_text(encoding='utf8')
        self.assertNotIn('MOD([mk], 100000000)', pbi_eng_src)
        self.assertNotIn('100000000', pbi_eng_src)

    # ------------------------------------------------------------------
    # F7: bridge.py & studio_bi.html Correctness, Rounding & Performance
    # ------------------------------------------------------------------
    def test_f7_bridge_and_studio_html(self):
        bridge_src = (BS / 'bridge.py').read_text(encoding='utf8')
        # 1. late_delta() must not full-scan `mm` via workload('W1') and must not drop net-zero keys.
        delta_block = bridge_src.split('def late_delta(')[1].split('def serve(')[0]
        self.assertNotIn("workload('W1')", delta_block)
        self.assertNotIn('WHERE amount<>0', delta_block)
        # 2. drill() must switch to facts_after when self.landed is True.
        drill_block = bridge_src.split('def drill(')[1].split('def asof_days(')[0]
        self.assertIn('self.landed', drill_block)
        self.assertIn('self.facts_after', drill_block)

        # 3. studio_bi.html: half-away-from-zero round6, I6 uses S.measure, signed bars, single monotonic clock.
        studio_html = (BS / 'studio_bi.html').read_text(encoding='utf8')
        self.assertNotIn("const t = await tiles(b.k, 'amount');", studio_html)
        self.assertIn('await tiles(b.k, S.measure)', studio_html)
        self.assertNotIn('Date.now() - w.at - (performance.now() - t1)', studio_html)
        self.assertNotIn('Math.max(0.002, b.y)', studio_html)

        # Execute the actual round6 expression from studio_bi.html and load.html in Node V8.
        if _has_node():
            for fname in ('studio_bi.html', 'load.html'):
                html = (BS / fname).read_text(encoding='utf8')
                m = re.search(r'const round6\s*=\s*([^\n]+)', html)
                self.assertIsNotNone(m, f'{fname} missing round6 definition')
                js = (
                    f"const round6 = {m.group(1)}\n"
                    "const cases = [\n"
                    "  [-1 / 2000000, -0.000001],\n"
                    "  [-3 / 2000000, -0.000002],\n"
                    "  [1 / 2000000, 0.000001],\n"
                    "  [0, 0],\n"
                    "  [542232775926 / 2910491, 186302.852655]\n"
                    "];\n"
                    "for (const [x, want] of cases) {\n"
                    "  const got = round6(x);\n"
                    "  if (!Object.is(got, want)) { console.error(x, got, want); process.exit(1); }\n"
                    "}\n"
                    "console.log('OK');\n"
                )
                p = subprocess.run(['node', '-e', js], capture_output=True, text=True, check=False)
                self.assertEqual(p.returncode, 0, f'{fname} round6 failed: {p.stderr}')

    # ------------------------------------------------------------------
    # F8: load.html & load_drive.py Marks Precision & Hover Grid
    # ------------------------------------------------------------------
    def test_f8_load_marks_grid_and_precision(self):
        load_html = (BS / 'load.html').read_text(encoding='utf8')
        load_drive_src = (BS / 'load_drive.py').read_text(encoding='utf8')
        bridge_src = (BS / 'bridge.py').read_text(encoding='utf8')

        # 1. Hover grid must respect M.lin and M.f and rebuild on I2 filter and I5 swap.
        self.assertIn('function rebuildGrid', load_html)
        i2_i5_sec = load_html.split('drawMarks();', 1)[1]
        self.assertGreaterEqual(i2_i5_sec.count('rebuildGrid()'), 2,
                                'load.html must rebuild hover grid on both I2 filter and I5 linear swap')
        self.assertIn('M.lin ?', load_html.split('function cell(')[1].split('function drawMarks(')[0])
        # I2/I3 must verify rendered marks (lit_pixels / filtered scan) rather than blindly echoing M.counts.
        self.assertNotIn("record('I2', t0, { category: M.f, shown: M.counts[M.f], plotted: M.n })", load_html)

        # 2. load_drive.py must not use circular H.cellOwner() and must not truncate paid_cents to float32.
        self.assertNotIn('H.cellOwner(', load_drive_src)
        self.assertNotIn('np.float32(p)', load_drive_src)
        # bridge.py /marks must send float64 paid_cents so >$167,772.16 stays exact.
        self.assertIn("t['paid_cents'].astype(np.float64)", bridge_src)
        self.assertIn('Float64Array', load_html)

    # ------------------------------------------------------------------
    # F9: Scorer Type Strictness & Cross-Box Hardware WebGL2 Support
    # ------------------------------------------------------------------
    def test_f9_strict_equality_and_cross_box_gpu(self):
        # 1. bi_score.score and ladder.diff must reject bool == int collisions.
        cap_bool = dict(at='2026-12-23T00:00Z', machine='fixture', scale=20, engine='studio-live',
                        source='fixture', dataset='gearwell-bonkers', move='I2',
                        runs=[dict(ms=10.0, answer={'select_area': True, 'kpi': [False]}) for _ in range(5)])
        expected_int = {'select_area': 1, 'kpi': [0]}
        row = bi_score.score(cap_bool, expected_int)
        self.assertEqual(row[9], 'no', 'bi_score must reject True == 1 / False == 0')
        self.assertIn('mismatch_runs=1|2|3|4|5', row[-1])
        self.assertTrue(ladder.diff(cap_bool['runs'][0]['answer'], expected_int),
                        'ladder.diff must treat True != 1 and False != 0')

        # Positive control: exact matching ints still pass.
        cap_int = dict(cap_bool, runs=[dict(ms=10.0, answer={'select_area': 1, 'kpi': [0]}) for _ in range(5)])
        self.assertEqual(bi_score.score(cap_int, expected_int)[9], 'yes')
        self.assertFalse(ladder.diff({'select_area': 1, 'kpi': [0]}, expected_int))

        # 2. bi_studio_score.observed must accept DERPY hardware WebGL2 (AMD Radeon) by default,
        #    reject software renderers, and support explicit renderer pinning when requested.
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'gearwell-bonkers-5000-studio-rolled-I1.json'
            ans_str = '{"kpi":[1]}'
            refs = {('gearwell-bonkers', '5000', 'I1'): {
                'answer_json': ans_str,
                'sha256': hashlib.sha256(ans_str.encode()).hexdigest(),
            }}
            cap = dict(
                at='2026-12-23T00:00Z', dataset='gearwell-bonkers', scale=5000,
                engine='studio-rolled', machine='derpy', move='I1', source='test',
                adapter=dict(webgl2=True, software=False,
                             renderer='ANGLE (AMD, AMD Radeon(TM) 8060S Graphics, D3D11)'),
                runs=[dict(ms=100.0, first_ms=50.0, answer={'kpi': [1]}) for _ in range(5)],
            )
            p.write_text(json.dumps(cap), encoding='utf8')
            row_derpy = bi_studio_score.observed(p, refs)
            self.assertEqual(row_derpy[9], 'yes')
            # Explicit renderer pin still enforces exact machine GPU when passed.
            with self.assertRaisesRegex(ValueError, 'RTX 5060'):
                bi_studio_score.observed(p, refs, renderer='RTX 5060')
            # Missing hardware fields and recognized software renderers must fail closed.
            for bad in (
                dict(webgl2=True, renderer='SwiftShader'),
                dict(webgl2=True, renderer='AMD Radeon(TM) 8060S Graphics'),
                dict(webgl2=True, software=False, renderer='SwiftShader'),
            ):
                p.write_text(json.dumps(dict(cap, adapter=bad)), encoding='utf8')
                with self.assertRaisesRegex(ValueError, 'WebGL2'):
                    bi_studio_score.observed(p, refs)


if __name__ == '__main__':
    unittest.main()
