// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Benchmark for C21 (Adaptive Workspace): 5 pre-registered blind held-out tasks (H1-H5).
// Measures BOTH 1-rest convergence (realistic user pause) AND settled steady-state (6 forced think() calls):
//   - wrong tools/panels shown (false positives)
//   - missing needed tools/panels (false negatives)
// Run: node adapt/bench_c21.js [path/to/studio.html]    (CHROME=/path/to/chrome to choose the browser)
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }

const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE);
const REST = +(process.env.C21_REST || 120);

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const fresh = async (query) => {
    const ctx = await b.newContext({viewport: {width: 1440, height: 900}});
    const p = await ctx.newPage();
    const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    await p.goto(URL + (query || '?adapt=focus&adaptrest=' + REST) + '#build');
    await p.waitForFunction(() => window.ADAPT && typeof state !== 'undefined');
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); });
    await p.waitForTimeout(80);
    return {ctx, p, errs};
  };

  // Wait one realistic user rest cycle (REST + follow-up chain budget)
  const waitOneRest = async (p) => { await p.waitForTimeout(REST + 260); };

  const results = [];
  const score = (id, name, got, settled, expected, forbidden, extra) => {
    const evalSet = arr => {
      const s = new Set(arr);
      return {
        missing: expected.filter(x => !s.has(x)),
        wrong: arr.filter(x => forbidden.includes(x) || !expected.includes(x))
      };
    };
    const r1 = evalSet(got), rs = evalSet(settled);
    results.push({id, name, got, settled, expected, wrong1: r1.wrong, missing1: r1.missing, wrongS: rs.wrong, missingS: rs.missing, extra});
  };

  // ---- H1: Small-cardinality category slice (sex=3 values, mm_any plain measure, no date, no ratio, no holds)
  {
    const {ctx, p, errs} = await fresh();
    await p.evaluate(() => {
      state.rows = ['sex']; state.vals = ['mm_any']; state.filters = ['f_mature']; renderBuild();
    });
    await waitOneRest(p);
    const s1 = await p.evaluate(() => ({strip: ADAPT.onStrip(), sigs: ADAPT.signals()}));
    const settled = await p.evaluate(() => { for (let i = 0; i < 6; i++) ADAPT.think(); return ADAPT.onStrip(); });
    score('H1', 'Small-cardinality category (sex, 3 vals, mm_any)', s1.strip, settled, [], ['topn', 'calc', 'compare', 'wiring', 'sources', 'replay'], {errs: errs.length, cat_values: s1.sigs.cat_values});
    await ctx.close();
  }

  // ---- H2: Long-tail category triage (plan=12 vals, mm_any) + ordinary analytical ask ("Show member months by plan")
  {
    const {ctx, p, errs} = await fresh();
    await p.evaluate(() => {
      state.rows = ['plan']; state.vals = ['mm_any']; state.filters = ['f_mature']; renderBuild();
      ADAPT.seed({asks: ['Show member months by plan']});
    });
    await waitOneRest(p);
    const s1 = await p.evaluate(() => ({strip: ADAPT.onStrip(), sigs: ADAPT.signals()}));
    const settled = await p.evaluate(() => { for (let i = 0; i < 6; i++) ADAPT.think(); return ADAPT.onStrip(); });
    score('H2', 'Long-tail category (plan, 12 vals) + "Show ..." ask', s1.strip, settled, ['topn'], ['calc', 'compare', 'wiring', 'sources', 'replay'], {ask_share: s1.sigs.ask_share, cat_values: s1.sigs.cat_values, errs: errs.length});
    await ctx.close();
  }

  // ---- H3: Ratio + held-chain provenance audit (pmpm ratio by sex=3 vals)
  {
    const {ctx, p, errs} = await fresh();
    await p.evaluate(() => {
      state.rows = ['sex']; state.vals = ['pmpm']; state.filters = ['f_mature']; renderBuild();
    });
    await waitOneRest(p);
    const s1 = await p.evaluate(() => ({strip: ADAPT.onStrip(), sigs: ADAPT.signals()}));
    const settled = await p.evaluate(() => { for (let i = 0; i < 6; i++) ADAPT.think(); return ADAPT.onStrip(); });
    score('H3', 'Ratio + held-chain provenance audit (pmpm by sex)', s1.strip, settled, ['wiring', 'sources'], ['topn', 'calc', 'compare', 'replay'], {held: s1.sigs.held, ratio: s1.sigs.ratio, cat_values: s1.sigs.cat_values, errs: errs.length});
    await ctx.close();
  }

  // ---- H4: Time-series comparison + real executive share ask (mm_any by month + "get this ready for my slide deck")
  {
    const {ctx, p, errs} = await fresh();
    await p.evaluate(() => {
      state.rows = ['month']; state.vals = ['mm_any']; state.filters = ['f_mature']; renderBuild();
      ADAPT.seed({asks: ['get this ready for my slide deck']});
    });
    await waitOneRest(p);
    const s1 = await p.evaluate(() => ({strip: ADAPT.onStrip(), sigs: ADAPT.signals()}));
    const settled = await p.evaluate(() => { for (let i = 0; i < 6; i++) ADAPT.think(); return ADAPT.onStrip(); });
    score('H4', 'Time-series + share ask (mm_any by month + slide deck)', s1.strip, settled, ['calc', 'compare', 'replay'], ['topn', 'wiring', 'sources'], {ask_share: s1.sigs.ask_share, errs: errs.length});
    await ctx.close();
  }

  // ---- H5a: Mid-session Build task switch (Ratio+Time+used_from_bar+share -> Clear -> fresh long-tail plan/mm_any)
  {
    const {ctx, p, errs} = await fresh();
    await p.evaluate(() => {
      state.rows = ['payer', 'month']; state.vals = ['paid', 'pmpm']; state.filters = ['f_mature']; renderBuild();
      ADAPT.seed({asks: ['get this ready for my slide deck'], uses: {synth: {bar: 2}}});
      for (let i = 0; i < 6; i++) ADAPT.think();
    });
    const phaseA = await p.evaluate(() => ADAPT.onStrip());
    await p.click('#clear');
    await p.waitForTimeout(30);
    await p.evaluate(() => {
      state.rows = ['plan']; state.vals = ['mm_any']; state.filters = ['f_mature']; state.viz = 'bars'; renderBuild();
    });
    await waitOneRest(p);
    const s1 = await p.evaluate(() => ({strip: ADAPT.onStrip(), sigs: ADAPT.signals()}));
    const settled = await p.evaluate(() => { for (let i = 0; i < 6; i++) ADAPT.think(); return ADAPT.onStrip(); });
    score('H5a', 'Build task switch (Clear -> plan/mm_any)', s1.strip, settled, ['topn'], ['calc', 'compare', 'wiring', 'sources', 'synth', 'replay'], {phaseA, errs: errs.length});
    await ctx.close();
  }

  // ---- H5b: Multi-panel Kit task switch (4 panels: overview[default], detail, audit, export)
  {
    const {ctx, p, errs} = await fresh('?adapt=classic&adaptrest=' + REST);
    await p.evaluate(() => {
      window.BK = {audit: 1, detail: 1, share: 0};
      ADAPT.kit({
        kit: 'benchkit',
        workspaces: [{workspace: 'bk', title: 'Bench Kit', about: '4-panel task switch bench', main: 'overview', tuck: 1}],
        panels: [
          {panel: 'overview', title: 'Overview', area: 'main', order: 1, shown: 1},
          {panel: 'audit', title: 'Audit', area: 'dock', order: 1},
          {panel: 'detail', title: 'Detail', area: 'dock', order: 2},
          {panel: 'export', title: 'Export', area: 'dock', order: 3}
        ],
        tools: [
          {tool: 'bk_trace', title: 'Trace', kind: 'action', about: 'Trace provenance'},
          {tool: 'bk_pack', title: 'Pack', kind: 'action', about: 'Pack export'}
        ],
        rules: [
          {rule: 'BK-AUDIT-P', when: 'audit>=1', op: 'show', tools: 'audit', place: 'surface', reason: 'Audit mode active', weight: 3},
          {rule: 'BK-DETAIL-P', when: 'detail>=1', op: 'show', tools: 'detail', place: 'surface', reason: 'Detail drill active', weight: 2},
          {rule: 'BK-EXPORT-P', when: 'share>=1', op: 'show', tools: 'export', place: 'surface', reason: 'Export mode active', weight: 3},
          {rule: 'BK-AUDIT-T', when: 'audit>=1', op: 'add', tools: 'bk_trace', place: 'strip', reason: 'Trace for audit', weight: 2},
          {rule: 'BK-EXPORT-T', when: 'share>=1', op: 'add', tools: 'bk_pack', place: 'strip', reason: 'Pack for export', weight: 2}
        ]
      }, {
        mount: (el, pn) => { el.textContent = pn.title; },
        signals: () => ({audit: BK.audit, detail: BK.detail, share: BK.share})
      });
      ADAPT.workspace('bk');
      for (let i = 0; i < 6; i++) ADAPT.think();
    });
    const phaseA = await p.evaluate(() => ({
      panels: ['overview', 'audit', 'detail', 'export'].filter(x => ADAPT.shown(x)),
      strip: ADAPT.onStrip()
    }));
    await p.evaluate(() => { BK.audit = 0; BK.detail = 0; BK.share = 1; ADAPT.rest(); });
    await waitOneRest(p);
    const snap = () => p.evaluate(() => ({
      panels: ['overview', 'audit', 'detail', 'export'].filter(x => ADAPT.shown(x)),
      strip: ADAPT.onStrip()
    }));
    const s1 = await snap();
    await p.evaluate(() => { for (let i = 0; i < 6; i++) ADAPT.think(); });
    const ss = await snap();
    const got1 = [...s1.panels.map(x => 'panel:' + x), ...s1.strip];
    const gotS = [...ss.panels.map(x => 'panel:' + x), ...ss.strip];
    score('H5b', 'Kit 4-panel task switch (audit+detail -> export)', got1, gotS, ['panel:overview', 'panel:export', 'bk_pack'], ['panel:audit', 'panel:detail', 'bk_trace'], {phaseA, errs: errs.length});
    await ctx.close();
  }

  let w1 = 0, m1 = 0, wS = 0, mS = 0;
  for (const r of results) {
    w1 += r.wrong1.length; m1 += r.missing1.length; wS += r.wrongS.length; mS += r.missingS.length;
    console.log(`${r.id} | 1-rest: wrong=${r.wrong1.length}(${r.wrong1.join(',')||'-'}) miss=${r.missing1.length}(${r.missing1.join(',')||'-'}) [${r.got.join(',')}] | settled: wrong=${r.wrongS.length}(${r.wrongS.join(',')||'-'}) miss=${r.missingS.length}(${r.missingS.join(',')||'-'}) [${r.settled.join(',')}]`);
  }
  console.log(`TOTAL | 1-rest: wrong=${w1} miss=${m1} err=${w1+m1} | settled: wrong=${wS} miss=${mS} err=${wS+mS}`);
  await b.close();
  process.exit(w1 + m1 + wS + mS ? 1 : 0);
})();
