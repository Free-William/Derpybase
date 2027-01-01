// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Dashboard slicers and click-to-cross-filter, in a real browser on the built studio.html and the real draft store.
// Every check has a known-bad case it must reject, so a check that can't fail doesn't count:
//  - a Payer slicer changes a tile's numbers to exactly what the store rows give, and to what the same view built in
//    Build with the Medicare Advantage filter gives (known-bad: the unfiltered numbers and another payer's don't match);
//  - a tile the slicer can't reach shows the badge and keeps its numbers (known-bad: a tile it can reach changes);
//  - cells with no eligible result after filtering are never drawn as zero, and a tile left with no rows says so;
//  - a month range keeps exactly the months in range, both ends included;
//  - a cross-filter from a chart mark equals the one from a table cell, and gives exactly the numbers of a slicer on the
//    same values, row-level (known-bad: the old member-level key-set result); a (payer, month) bar filters by both;
//    a tile the picked dimensions don't fully reach is untouched and says why; the source tile keeps its numbers and
//    dims the other marks; Ctrl-click widens with OR; Esc clears;
//  - donut slices and icicle blocks carry the member their own tooltip names;
//  - the keyboard path (Tab, arrows, Space, Enter, Escape) and the live region; slicers survive re-renders and replays.
// Run: node test_dash.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 900}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(PAGE)); await p.waitForFunction(() => window.DASH && window.DViz);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });

  // A known dashboard. Tiles get ids the way pin() gives them.
  const TILES = [
    {title: 'T0 paid, member months and PMPM by year', rows: ['year'], vals: ['paid', 'mm_any', 'pmpm'], filters: [], viz: 'table'},
    {title: 'T1 claims by payer', rows: ['payer'], vals: ['claim_events'], filters: [], viz: 'table'},
    {title: 'T2 paid by payer (bars)', rows: ['payer'], vals: ['paid'], filters: [], viz: 'bars'},
    {title: 'T3 member months by payer', rows: ['payer'], vals: ['mm_any'], filters: [], viz: 'table'},
    {title: 'T4 claims by specialty', rows: ['specialty'], vals: ['claim_events', 'paid'], filters: [], viz: 'table'},
    {title: 'T5 PMPM by month (bars)', rows: ['month'], vals: ['pmpm'], filters: [], viz: 'bars'},
    {title: 'T6 paid by payer (donut)', rows: ['payer'], vals: ['paid'], filters: [], viz: 'pie'},
    {title: 'T7 claims by specialty and provider (icicle)', rows: ['specialty', 'provider'], vals: ['claim_events'], filters: [], viz: 'tree'},
    {title: 'T8 claims per 1,000 by payer', rows: ['payer'], vals: ['per_1000', 'claim_events', 'mm_any'], filters: [], viz: 'table'},
    {title: 'T9 PMPM by month and payer (bars)', rows: ['month', 'payer'], vals: ['pmpm'], filters: [], viz: 'bars'},
  ];
  const reset = () => p.evaluate(T => { state.dash = T.map((t, i) => Object.assign(JSON.parse(JSON.stringify(t)), {vz: JSON.parse(JSON.stringify(state.vz)), cutoff: state.cutoff, keyset: [], id: 1000 + i}));
    state.slicers = []; state.dashFocus = null; DASH.closePop(); switchTab('dash'); }, TILES);
  await reset();
  // a table tile as {row label: [cell, ...]}; a cell is its number, "no eligible result" or "refused"
  const table = i => p.evaluate(i => { const el = document.querySelector(`#tiles .tile[data-ti="${i}"]`); const out = {};
    el.querySelectorAll('table tr').forEach((tr, j) => { if (!j) return; const td = [...tr.children]; out[td[0].textContent.trim()] = td.slice(1).map(c => { const t = c.textContent.trim(); const m = t.match(/^[−$\d.,]+/); return m ? m[0] : t; }); });
    return out; }, i);
  const marks = i => p.evaluate(i => [...document.querySelectorAll(`#tiles .tile[data-ti="${i}"] [data-dv]`)].map(x => x.getAttribute('aria-label')), i);
  const badges = i => p.evaluate(i => [...document.querySelectorAll(`#tiles .tile[data-ti="${i}"] .dsl-badge`)].map(x => ({cls: x.className.replace('dsl-badge ', ''), text: x.textContent})), i);
  // the same view built in Build, with the page's own engine; formatted like a tile's table
  const build = o => p.evaluate(o => { const save = {rows: state.rows, vals: state.vals, filters: state.filters, keyset: state.keyset};
    Object.assign(state, {rows: o.rows, vals: o.vals, filters: o.filters || [], keyset: o.keyset || []}); const Q = runQuery(); Object.assign(state, save);
    const out = {}; Q.rows.slice(0, 12).forEach(r => { out[r.kv.map((v, i) => Q.dims[i] === 'payer' ? SRC_NAME[v] : v).join(' ')] = Q.meas.map(m => { const v = val(Q, m, r.k); return v == null ? 'no eligible result' : fmt(m, v).match(/^[−$\d.,]+/)[0]; }); });
    return out; }, o);

  // a real mouse click at a point inside the shape's fill (a donut's box centre is its hole)
  // a person clicks a shape once it is in view and has stopped moving, at a spot where it is the thing under the
  // pointer. So: scroll instantly (a smooth scroll moves the shape after the point is taken), let the page's finite
  // transitions settle, hover the point, settle again (hover can raise a tooltip or lift the slice), and click only
  // where the shape is still on top. A late re-render could also scroll the slice back out of view (12-14: BEAST missed it every run, cloud 1 in 8).
  const settle = () => p.evaluate(() => Promise.race([Promise.all(document.getAnimations()
    .filter(a => { const t = a.effect && a.effect.getComputedTiming(); return t && isFinite(t.endTime); })
    .map(a => a.finished.catch(() => null))), new Promise(r => setTimeout(r, 2000))]))
    .then(() => p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))));
  const clickShape = async sel => {
    for (let tries = 0; tries < 5; tries++){   // a late re-render can put the page back where it was, so look again
      await p.evaluate(sel => document.querySelector(sel).scrollIntoView({block: 'center', behavior: 'instant'}), sel);
      await settle();
      const pts = await p.evaluate(sel => { const el = document.querySelector(sel); const bb = el.getBBox(), m = el.getScreenCTM(), out = [];
        for (let i = 1; i < 12; i++) for (let j = 1; j < 12; j++){ const q = new DOMPoint(bb.x + bb.width * i / 12, bb.y + bb.height * j / 12);
          if (el.isPointInFill(q)){ const s = q.matrixTransform(m); if (document.elementFromPoint(s.x, s.y) === el) out.push({x: s.x, y: s.y}); } }
        const c = out.reduce((a, q) => ({x: a.x + q.x / out.length, y: a.y + q.y / out.length}), {x: 0, y: 0});
        return out.sort((a, b) => Math.hypot(a.x - c.x, a.y - c.y) - Math.hypot(b.x - c.x, b.y - c.y)); }, sel);
      for (const pt of pts){
        await p.mouse.move(pt.x, pt.y); await settle();
        const top = await p.evaluate(([sel, x, y]) => document.elementFromPoint(x, y) === document.querySelector(sel), [sel, pt.x, pt.y]);
        if (top){ await p.mouse.down(); await p.mouse.up(); return; } } }
    throw new Error('no clickable point in ' + sel); };
  const base0 = await table(0), base1 = await table(1), base4 = await table(4);
  check('the dashboard draws: T0 has both years', Object.keys(base0).length === 2, base0);

  // 1. a Payer slicer gives exactly the store's numbers
  await p.evaluate(() => DASH.addSlicer('payer', {values: ['HW']}));
  const hw0 = await table(0);
  const store = await p.evaluate(() => { const out = {};
    for (const y of ['2024', '2025']){ const paid = factRows('claim_event').filter(r => r.payer === 'HW' && r.svc_month.startsWith(y)).reduce((a, r) => a + r.paid, 0);
      const mm = factRows('member_month').filter(r => r.payer === 'HW' && r.month.startsWith(y)).reduce((a, r) => a + r.mm_any, 0);
      out[y] = [fmt('paid', paid), fmt('mm_any', mm), fmt('pmpm', paid / mm)].map(s => s.match(/^[−$\d.,]+/)[0]); }
    return out; });
  check('Payer = Heronwood: T0 equals sums over the store rows (paid, member months, PMPM per year)', same(hw0, store), {hw0, store});
  check('known-bad: the unfiltered T0 differs from the store rows for Heronwood', !same(base0, store), base0);
  const viaBuild = await build({rows: ['year'], vals: ['paid', 'mm_any', 'pmpm'], filters: ['f_hw']});
  check('Payer = Heronwood: T0 equals the same view built in Build with "Medicare Advantage only"', same(hw0, viaBuild), {hw0, viaBuild});
  const ecBuild = await build({rows: ['year'], vals: ['paid', 'mm_any', 'pmpm'], filters: [], keyset: []});
  check('known-bad: Build without the filter does not match the sliced tile', !same(hw0, ecBuild));
  const t1 = await table(1);
  check('T1 by payer keeps only the Heronwood row under the slicer', same(Object.keys(t1), ['Heronwood Advantage']) && same(t1['Heronwood Advantage'], base1['Heronwood Advantage']), t1);
  check('every tile the slicer reaches says it is filtered, and none says it is not', (await p.evaluate(() => [...document.querySelectorAll('#tiles .tile')].every(t => t.querySelector('.dsl-badge.yes') && !t.querySelector('.dsl-badge.no')))));
  check('the receipt names the slicer', await p.evaluate(() => /Payer in \{Heronwood Advantage\}/.test(tileBody(state.dash[0]).receipt)));

  // 2. a tile the slicer can't reach keeps its numbers and says why
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('specialty', {values: ['Family medicine']}); });
  const sp0 = await table(0), bd0 = await badges(0);
  check('Specialty slicer: T0 (member months) keeps every number', same(sp0, base0), {sp0, base0});
  check('Specialty slicer: T0 shows "not filtered by Specialty: member months don’t carry it"', bd0.some(x => x.cls === 'no' && /Not filtered by Specialty: member months don’t carry it/.test(x.text)), bd0);
  const sp4 = await table(4);
  check('known-bad: T4 (claims) is reached, changes, and has no "not filtered" badge', !same(sp4, base4) && Object.keys(sp4).join() === 'Family medicine' && !(await badges(4)).some(x => x.cls === 'no'), sp4);
  check('the strip counts the tile that can’t use it', await p.evaluate(() => /can’t use Specialty/.test(document.querySelector('#dashslicers').textContent)));
  const reachAll = await p.evaluate(() => state.dash.map(t => [t.title, DASH.reach(t, 'specialty').ok, DASH.factsOf(t).every(f => DIM.specialty[f])]));
  check('badges follow DIM for every tile: reach agrees with the join graph', reachAll.every(r => r[1] === r[2]), reachAll);

  // 3. no-result cells are never drawn as zero; a tile with no rows says so
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('plan', {values: ['PREG']}); });
  // a month with member months and no paid claim is a real 0 (the denominator exists); "no eligible result" is kept for
  // a cell with no denominator, and a month with no fact at all has no mark
  const nulls = await p.evaluate(() => { const spec = state.dash[5]; let Q; withSpec(spec, () => { Q = runQuery(); }); return Q.rows.map(r => { const [A, B] = ratioAB(Q, 'pmpm', r.k); return [r.kv[0], val(Q, 'pmpm', r.k), A ?? null, B ?? null]; }); });
  const t5 = await marks(5), zeroMonths = nulls.filter(x => x[1] === 0).map(x => x[0]), valMonths = nulls.filter(x => x[1] > 0).map(x => x[0]);
  const labOf = mo => t5.filter(a => a && a.includes(mo));
  check('Plan = PREG leaves months with member months but no paid claims, and their PMPM is a real 0', zeroMonths.length >= 3 && valMonths.length >= 1 && nulls.filter(x => x[1] === 0).every(x => x[2] == null && x[3] > 0), nulls);
  check('known-bad: no month here lacks a denominator, so none reads "no eligible result"', nulls.every(x => x[1] != null && x[3] > 0), nulls);
  check('those months are drawn as $0 in the PMPM chart, never as no result', zeroMonths.every(mo => labOf(mo).some(a => /\$0(\.00)?\b/.test(a)) && labOf(mo).every(a => !a.includes('no eligible'))), zeroMonths.map(labOf));
  check('a month with paid claims shows its amount', valMonths.every(mo => labOf(mo).some(a => /\$[\d,.]+/.test(a) && !a.includes('no eligible'))), valMonths.map(labOf));
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('payer', {values: ['HW']}); DASH.addSlicer('specialty', {values: ['Neonatology']}); });
  const empty = await p.evaluate(() => { let Q; withSpec(state.dash[7], () => { Q = runQuery(); }); const el = document.querySelector('#tiles .tile[data-ti="7"]'); return {rows: Q.rows.length, none: !!el.querySelector('[data-dslnone-tile]'), zero: /All · 0/.test(el.textContent), svg: !!el.querySelector('svg')}; });
  check('a tile the slicers leave with no rows says "no eligible result" and draws no "All · 0"', empty.rows === 0 && empty.none && !empty.zero && !empty.svg, empty);
  check('known-bad: a tile with rows under the same slicers draws normally', await p.evaluate(() => !document.querySelector('#tiles .tile[data-ti="3"] [data-dslnone-tile]') && !!document.querySelector('#tiles .tile[data-ti="3"] table')));

  // 4. a month range keeps exactly the months in range, both ends included
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('month'); });
  await p.click('#dashslicers [data-dsl="month"]');
  await p.selectOption('#dslpop [data-dslhi]', '2024-06'); await p.selectOption('#dslpop [data-dsllo]', '2024-03');
  check('the range popover shows the span it keeps', await p.evaluate(() => document.querySelectorAll('#dslpop .dsl-track i.on').length === 4 && /4 of 18 months/.test(document.getElementById('dslpop').textContent)));
  check('the Month chip reads the range', await p.evaluate(() => document.querySelector('#dashslicers [data-dsl="month"] .v').textContent === '2024-03 to 2024-06'));
  await p.keyboard.press('Escape');
  const rng = await p.evaluate(() => { let Q; withSpec(state.dash[5], () => { Q = runQuery(); }); return Q.rows.map(r => r.kv[0]); });
  check('Month 2024-03 to 2024-06 keeps exactly four months, ends included', same(rng, ['2024-03', '2024-04', '2024-05', '2024-06']), rng);
  const rng0 = await table(0), rngStore = await p.evaluate(() => { const paid = factRows('claim_event').filter(r => r.svc_month >= '2024-03' && r.svc_month <= '2024-06').reduce((a, r) => a + r.paid, 0); return fmt('paid', paid).match(/^[−$\d.,]+/)[0]; });
  check('T0 under the range equals the store’s paid for those months', Object.keys(rng0).join() === '2024' && rng0['2024'][0] === rngStore, {rng0, rngStore});
  check('known-bad: the range is not the whole of 2024', rng0['2024'][0] !== base0['2024'][0]);

  // 5. click to cross-filter: chart mark = table cell = a slicer on the same values (row-level, not member-level)
  await reset();
  const obs = async () => ({t0: await table(0), t4: await table(4), t8: await table(8)});
  const before = await obs();
  // the numbers a slicer gives, for comparison (the slicer reaches T0, T4 and T8 as fully as the click does)
  const sliced = async o => { await p.evaluate(o => { state.dashFocus = null; state.slicers = []; Object.entries(o).forEach(([d, v]) => DASH.addSlicer(d, Array.isArray(v) ? {values: v} : {lo: v, hi: v})); }, o);
    const r = await obs(); await p.evaluate(() => { state.slicers = []; renderDash(); }); return r; };
  const icicleAll = () => p.evaluate(() => { const r = [...document.querySelectorAll('#tiles .tile[data-ti="7"] rect title')].map(t => t.textContent).find(t => /^All\b/.test(t)); return r || null; });
  const hwSlicer = await sliced({payer: ['HW']});
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('payer', {values: ['HW']}); }); const iceSlicer = await icicleAll(); await p.evaluate(() => { state.slicers = []; renderDash(); });
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]');
  const fromMark = await obs(), focusMark = await p.evaluate(() => state.dashFocus);
  const srcState = await p.evaluate(() => { const el = document.querySelector('#tiles .tile[data-ti="2"]'); const ms = [...el.querySelectorAll('[data-cfd="payer"]')];
    return {src: el.classList.contains('dsl-src'), sel: ms.filter(x => x.classList.contains('dsl-sel')).map(x => x.dataset.cfv), dim: ms.filter(x => x.classList.contains('dsl-dim')).map(x => x.dataset.cfv).sort(), n: el.querySelectorAll('[data-dv]').length}; });
  check('clicking the Heronwood bar sets the cross-filter from that tile', focusMark && same(focusMark.picks, [{payer: 'HW'}]) && focusMark.src === 1002, focusMark);
  check('a click on the Heronwood bar gives exactly the numbers of a Payer = Heronwood slicer (T0, T4, and claims per 1,000 in T8)', same(fromMark, hwSlicer), {fromMark, hwSlicer});
  check('claims per 1,000 keeps the Heronwood row only, as the slicer does', same(Object.keys(fromMark.t8), ['Heronwood Advantage']), fromMark.t8);
  const iceMark = await icicleAll();
  check('the icicle’s total under the click equals its total under the slicer', iceMark && iceMark === iceSlicer, {iceMark, iceSlicer});
  const memberLevel = await build({rows: ['payer'], vals: ['per_1000', 'claim_events', 'mm_any'], keyset: [{op: 'AND', attr: 'payer', value: 'HW'}]});
  check('known-bad: the old member-level cross-filter (key set payer = HW) keeps other payers’ rows and differs', Object.keys(memberLevel).length > 1 && !same(memberLevel, fromMark.t8), memberLevel);
  check('the source tile highlights Heronwood and dims the other payers', srcState.src && same(srcState.sel, ['HW']) && same(srcState.dim, ['BB', 'EC']), srcState);
  check('known-bad: a tile that isn’t the source dims nothing', await p.evaluate(() => !document.querySelector('#tiles .tile[data-ti="6"] .dsl-dim, #tiles .tile[data-ti="1"] .dsl-dim')));
  check('the source tile is not filtered by its own pick (all three payers still drawn)', srcState.n === 3, srcState);
  check('the other tiles change', !same(fromMark, before));
  await p.keyboard.press('Escape');
  check('Esc clears the cross-filter and every tile is back', (await p.evaluate(() => state.dashFocus)) === null && same(await obs(), before));
  check('known-bad: Esc with nothing selected changes nothing', same(await obs(), before));
  await p.click('#tiles .tile[data-ti="3"] td[data-cfd="payer"][data-cfv="HW"]');
  const fromCell = await obs();
  check('the cross-filter from the Heronwood table cell equals the one from the Heronwood bar', same(fromCell, fromMark), {fromCell, fromMark});
  const rowBuild = await build({rows: ['specialty'], vals: ['claim_events', 'paid'], filters: ['f_hw']});
  check('and both equal Build with the row-level filter "Medicare Advantage only"', same(fromCell.t4, rowBuild), {t4: fromCell.t4, rowBuild});
  const ksBuild = await build({rows: ['specialty'], vals: ['claim_events', 'paid'], keyset: [{op: 'AND', attr: 'payer', value: 'HW'}]});
  check('known-bad: Build with the member-level key-set term payer = HW gives other numbers', !same(fromCell.t4, ksBuild), ksBuild);
  check('the table source dims the other payer rows', await p.evaluate(() => { const el = document.querySelector('#tiles .tile[data-ti="3"]'); const rows = [...el.querySelectorAll('tr')].slice(1); return el.classList.contains('dsl-src') && rows.filter(r => r.classList.contains('dsl-dim')).length === 2 && !!el.querySelector('td.dsl-sel[data-cfv="HW"]'); }));
  await p.click('#dashfocus [data-cfclear]');
  check('Clear resets', (await p.evaluate(() => state.dashFocus)) === null && same(await obs(), before));
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="EC"]');
  check('known-bad: East Calder gives different numbers from Heronwood', !same(await obs(), fromMark));
  // Ctrl-click widens with OR
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]', {modifiers: ['Control']});
  const both = await obs(), fb = await p.evaluate(() => state.dashFocus);
  const fbPicks = fb && fb.picks;
  await p.keyboard.press('Escape');
  const orSlicer = await sliced({payer: ['EC', 'HW']});
  const orKs = await build({rows: ['specialty'], vals: ['claim_events', 'paid'], keyset: [{op: 'AND', attr: 'payer', value: 'EC'}, {op: 'OR', attr: 'payer', value: 'HW'}]});
  check('Ctrl-click adds Heronwood to East Calder', same(fbPicks, [{payer: 'EC'}, {payer: 'HW'}]), fb);
  check('the two-mark cross-filter equals a Payer slicer on East Calder and Heronwood', same(both, orSlicer), {both, orSlicer});
  check('known-bad: the member-level OR (key set) gives other numbers', !same(both.t4, orKs));
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="EC"]');
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]', {modifiers: ['Control']});
  check('known-bad: two values are not the same as one', !same(both.t4, fromMark.t4));
  check('both picked bars are highlighted', await p.evaluate(() => [...document.querySelectorAll('#tiles .tile[data-ti="2"] .dsl-sel')].map(x => x.dataset.cfv).sort().join() === 'EC,HW'));
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]', {modifiers: ['Control']});
  check('Ctrl-click on a picked value takes it out again', same((await p.evaluate(() => state.dashFocus)).picks, [{payer: 'EC'}]));
  await p.keyboard.press('Escape');
  // the donut slice and the icicle block cross-filter like the bar
  await clickShape('#tiles .tile[data-ti="6"] path[data-cfd="payer"][data-cfv="HW"]');
  check('a donut slice cross-filters exactly like the bar', same(await obs(), fromMark));
  await p.keyboard.press('Escape');
  const labels = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile[data-ti="6"] path[data-cfd], #tiles .tile[data-ti="7"] rect[data-cfd]')].map(x => [lab(x.dataset.cfd, x.dataset.cfv), (x.querySelector('title') || {}).textContent || '']));
  const matches = ls => ls.every(([l, t]) => t.startsWith(l + ': ') || t.startsWith(l + ' '));
  check('every donut slice and icicle block carries the member its tooltip names', labels.length > 10 && matches(labels), labels.filter(([l, t]) => !t.startsWith(l)).slice(0, 4));
  check('known-bad: shifted members would be caught by the same comparison', !matches(labels.map((x, i) => [labels[(i + 1) % labels.length][0], x[1]])));
  await clickShape('#tiles .tile[data-ti="7"] rect[data-cfd="specialty"][data-cfv="Psychiatry"]');
  const ice = await p.evaluate(() => { const el = document.querySelector('#tiles .tile[data-ti="7"]'); const prov = [...el.querySelectorAll('rect[data-cfd="provider"]')];
    return {f: state.dashFocus && JSON.stringify(state.dashFocus.picks), lit: prov.filter(x => x.classList.contains('dsl-sel')).length, dim: prov.filter(x => x.classList.contains('dsl-dim')).length, under: prov.filter(x => JSON.parse(x.dataset.dslpath).some(q => q[1] === 'Psychiatry')).length}; });
  check('an icicle block cross-filters by its specialty, and its providers stay lit', ice.f === '[{"specialty":"Psychiatry"}]' && ice.lit === ice.under && ice.lit > 0 && ice.dim > 0, ice);
  await p.keyboard.press('Escape');

  // 5b. a bar for one payer in one month filters by both, as Tableau and Power BI do
  const pm = await p.evaluate(() => { const el = [...document.querySelectorAll('#tiles .tile[data-ti="9"] [data-dv][data-cfk]')].find(x => { const k = JSON.parse(x.dataset.cfk); return k.payer === 'HW' && k.month === '2024-03'; });
    return el ? JSON.parse(el.dataset.cfk) : null; });
  const PM = `#tiles .tile[data-ti="9"] [data-dv][data-cfk='${JSON.stringify(pm)}']`;
  check('a (month, payer) bar carries both of its dimension values', pm && pm.payer === 'HW' && pm.month === '2024-03', pm);
  await p.click(PM);
  const pmF = await p.evaluate(() => state.dashFocus && state.dashFocus.picks), pmObs = await obs();
  await p.keyboard.press('Escape');
  const pmSlicer = await sliced({payer: ['HW'], month: '2024-03'});
  check('clicking the Heronwood bar for 2024-03 picks Payer = Heronwood AND Month = 2024-03', pmF && pmF.length === 1 && pmF[0].payer === 'HW' && pmF[0].month === '2024-03' && Object.keys(pmF[0]).length === 2, pmF);
  check('and gives exactly the numbers of a Payer = Heronwood slicer with Month 2024-03 to 2024-03', same(pmObs, pmSlicer), {pmObs, pmSlicer});
  const pmStore = await p.evaluate(() => ({claims: factRows('claim_event').filter(r => r.payer === 'HW' && r.svc_month === '2024-03' && r.status !== 'void').length, mm: factRows('member_month').filter(r => r.payer === 'HW' && r.month === '2024-03').reduce((a, r) => a + r.mm_any, 0)}));
  check('T8 under the (payer, month) click equals the store rows for Heronwood in 2024-03', same(Object.keys(pmObs.t8), ['Heronwood Advantage']) && pmObs.t8['Heronwood Advantage'][1] === String(pmStore.claims) && pmObs.t8['Heronwood Advantage'][2] === String(pmStore.mm), {t8: pmObs.t8, pmStore});
  check('known-bad: filtering by the payer alone (the month ignored) gives other numbers', !same(pmObs, hwSlicer));
  await p.click(PM);
  check('the source highlights only that one bar, not every Heronwood bar', await p.evaluate(k => { const el = document.querySelector('#tiles .tile[data-ti="9"]'); return el.querySelectorAll('.dsl-sel').length === 1 && el.querySelector('.dsl-sel').dataset.cfk === k && el.querySelectorAll('.dsl-dim').length > 10; }, JSON.stringify(pm)));
  await p.keyboard.press('Escape');

  // 6. the keyboard path and the live region
  await reset();
  await p.focus('#dashslicers [data-dsladd]'); await p.keyboard.press('Enter');
  check('Enter on "+ Slicer" opens the dimension list with focus in it', await p.evaluate(() => document.getElementById('dslpop').classList.contains('on') && document.activeElement.classList.contains('dsl-list')));
  await p.keyboard.press('Home'); await p.keyboard.press('Enter');
  check('Enter picks Payer and opens its values with focus in the search box', await p.evaluate(() => !!DASH.find('payer') && document.activeElement.classList.contains('dsl-q')));
  await p.keyboard.type('heron'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('Space');
  check('typing filters the list; ArrowDown and Space pick Heronwood', same(await p.evaluate(() => DASH.find('payer').values), ['HW']));
  // the announcement is written after the redraw settles; wait for it (up to 3 s) instead of a fixed 80 ms, which a loaded
  // machine can miss (the full evidence run did, twice)
  await p.waitForFunction(() => /10 tiles filtered/.test(document.getElementById('dsllive').textContent), null, {timeout: 3000}).catch(() => {});
  const live = await p.evaluate(() => document.getElementById('dsllive').textContent);
  check('the live region announces the slicer and how many tiles it filters', /Payer slicer: Heronwood Advantage\. 10 tiles filtered/.test(live), live);
  await p.keyboard.press('a');
  check('known-bad: a letter key in the list picks nothing', same(await p.evaluate(() => DASH.find('payer').values), ['HW']));
  await p.keyboard.press('Escape');
  check('Escape closes the popover and returns focus to the Payer chip, keeping the slicer', await p.evaluate(() => !document.getElementById('dslpop').classList.contains('on') && document.activeElement.dataset.dsl === 'payer' && DASH.find('payer').values.join() === 'HW'));
  await p.keyboard.press('Tab'); await p.keyboard.press('Tab');
  check('Tab walks the strip: chip, its remove button, then "+ Slicer"', await p.evaluate(() => document.activeElement.hasAttribute('data-dsladd')));
  await p.evaluate(() => { state.slicers = []; renderDash(); });
  await p.focus('#tiles .tile[data-ti="3"] td[data-cfd="payer"][data-cfv="HW"]'); await p.keyboard.press('Enter');
  const kb = await obs();
  check('Enter on a focused table cell cross-filters like a click', same(kb, fromMark), kb);
  check('focus stays on that cell after the tiles redraw', await p.evaluate(() => document.activeElement && document.activeElement.dataset.cfv === 'HW' && document.activeElement.matches('td')));
  await p.waitForFunction(() => /Escape clears/.test(document.getElementById('dsllive').textContent), null, {timeout: 3000}).catch(() => {});
  check('the live region announces the cross-filter and how to clear it', /Cross-filter: Payer = Heronwood Advantage.*Escape clears/.test(await p.evaluate(() => document.getElementById('dsllive').textContent)));
  await p.keyboard.press('Escape');
  await p.focus('#tiles .tile[data-ti="2"] svg.dv-svg');
  let tries = 0; while (tries++ < 4 && !(await p.evaluate(() => { const f = document.querySelector('#tiles .tile[data-ti="2"] .dv-focus'); return f && f.dataset.cfv === 'HW'; }))) await p.keyboard.press('ArrowRight');
  await p.keyboard.press('Enter');
  check('arrows walk the chart’s marks and Enter on the Heronwood bar cross-filters like a click', same(await obs(), fromMark));
  await p.keyboard.press('Escape');
  check('Escape from the chart clears it', (await p.evaluate(() => state.dashFocus)) === null);
  check('and keeps focus on that chart, so Tab and the arrows carry on from it', await p.evaluate(() => { const a = document.activeElement; return !!a && a.matches('svg.dv-svg') && a.closest('.tile').dataset.ti === '2'; }));

  // 7. slicers survive re-renders, a trip to Build and a tile replay
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('payer', {values: ['HW']}); });
  const kept = await table(0);
  const trip = await p.evaluate(() => { const f0 = JSON.stringify(state.filters), out = {};
    try { switchTab('build'); renderAll(); out.ok = true; } catch (e) { out.err = String(e.message || e).slice(0, 120); }
    out.same = JSON.stringify(state.filters) === f0;
    try { switchTab('dash'); renderDash(); } catch (e) { out.err2 = String(e.message || e).slice(0, 120); }
    return out; });
  check('a trip to Build with a slicer on leaves the Build filters as they were, and renders', trip.ok && trip.same && !trip.err2, trip);
  check('the slicer survives re-renders and a trip to Build', same(await table(0), kept) && same(kept, store));
  check('the Build tab is not filtered by a dashboard slicer', same(await build({rows: ['year'], vals: ['paid', 'mm_any', 'pmpm']}), base0));
  await p.evaluate(() => { state.dash = []; seedDash(); state.dash.forEach((t, i) => t.id = 2000 + i); AG.speed = 8; switchTab('dash'); });
  const seedBefore = await p.evaluate(() => document.querySelector('#tiles').textContent);
  await p.evaluate(() => { const t = state.dash[2]; runAgent('replay', {title: 'Replay: ' + t.title, steps: t.steps}); });
  await p.waitForFunction(() => !AG.running && state.tab === 'dash', null, {timeout: 120000});
  check('after a tile replay the slicer is still on and every tile still filtered', await p.evaluate(() => DASH.find('payer').values.join() === 'HW' && [...document.querySelectorAll('#tiles .tile')].every(t => t.querySelector('.dsl-badge.yes'))));
  check('and the tiles read the same as before the replay', (await p.evaluate(() => document.querySelector('#tiles').textContent)) === seedBefore);
  await p.evaluate(() => DASH.removeSlicer('payer'));
  check('known-bad: removing the slicer changes the tiles', (await p.evaluate(() => document.querySelector('#tiles').textContent)) !== seedBefore);

  // 8. a tile is either fully filtered or untouched
  // 8a. a slicer that reaches the claims but not the held chains (Plan): the held count and partial flags are not shown
  await reset();
  const heldOf = i => p.evaluate(i => { const el = document.querySelector(`#tiles .tile[data-ti="${i}"]`); return {meta: el.querySelector('.meta').textContent, part: el.querySelectorAll('.stpart').length,
    badge: [...el.querySelectorAll('.dsl-badge.part')].map(x => x.textContent), receipt: tileBody(state.dash[i]).receipt}; }, i);
  const h0 = await heldOf(1);
  await p.evaluate(() => DASH.addSlicer('plan', {values: ['ABD']}));
  const hPlan = await heldOf(1), tPlan = await table(1);
  check('Plan slicer: the claims tile is filtered', !same(tPlan, base1), tPlan);
  check('Plan slicer: the tile shows no held count and no partial flag, and says why', !/⏸ ?\d+ held/.test(hPlan.meta) && hPlan.part === 0 && hPlan.badge.some(t => /held count not shown: held chains don’t carry Plan/.test(t)) && /held count withheld/.test(hPlan.meta) && !/\d+ held chain/.test(hPlan.receipt), hPlan);
  check('known-bad: unsliced, the same tile shows its held count and partial flags', /⏸ \d+ held/.test(h0.meta) && h0.part > 0, h0);
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('payer', {values: ['HW']}); });
  const hPay = await heldOf(1);
  check('known-bad: a slicer that reaches the held chains (Payer) keeps the filtered held count', /⏸ \d+ held/.test(hPay.meta) && !hPay.badge.length, hPay);
  // 8b. the cross-filter follows the slicer reach rule: a tile the picked dimensions don't fully reach is untouched
  await p.evaluate(() => { state.slicers = []; state.dash.push(Object.assign(JSON.parse(JSON.stringify(state.dash[1])), {title: 'T10 paid and raw paid by year', rows: ['year'], vals: ['paid', 'raw_paid'], viz: 'table', id: 1010})); renderDash(); });
  const mixed0 = await table(10), t0b = await table(0), t4b = await table(4);
  await clickShape('#tiles .tile[data-ti="7"] rect[data-cfd="specialty"][data-cfv="Psychiatry"]');
  const mixed = await table(10), mb = await badges(10), mPlan = await p.evaluate(() => DASH.plan(state.dash[10])), m0 = await table(0), b0 = await badges(0);
  check('cross-filter by Specialty: a tile with paid and raw paid keeps every number (intake rows don’t carry Specialty)', same(mixed, mixed0) && mPlan.cf === null, {mixed, mixed0});
  check('and its badge says it isn’t cross-filtered and why', mb.some(x => x.cls === 'no' && /Not cross-filtered: intake rows don’t carry Specialty/.test(x.text)) && !mb.some(x => x.cls === 'cf'), mb);
  check('a member-months tile is untouched too, and says member months don’t carry Specialty', same(m0, t0b) && b0.some(x => /Not cross-filtered: member months don’t carry Specialty/.test(x.text)), {m0, b0});
  check('known-bad: the claims-by-specialty tile is cross-filtered to Psychiatry', same(Object.keys(await table(4)), ['Psychiatry']) && !same(await table(4), t4b));
  await p.keyboard.press('Escape');
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]');
  const mixedHW = await table(10); await p.keyboard.press('Escape');
  await p.evaluate(() => DASH.addSlicer('payer', {values: ['HW']})); const mixedSl = await table(10); await p.evaluate(() => { state.slicers = []; renderDash(); });
  check('a Payer click reaches intake rows too (they carry the payer), and equals the Payer slicer there', !same(mixedHW, mixed0) && same(mixedHW, mixedSl), {mixedHW, mixedSl});
  // 8b'. a member set (the Flows tab's "members who made this move", or any DASH.focusMembers call) stays member-level
  await p.evaluate(() => DASH.focusMembers('payer', ['HW'], {label: 'members who ever had Heronwood'}));
  const ms8 = await table(8), ms10 = await table(10), msb10 = await badges(10), msb8 = await badges(8);
  const ms8Build = await build({rows: ['payer'], vals: ['per_1000', 'claim_events', 'mm_any'], keyset: [{op: 'AND', attr: 'payer', value: 'HW'}]});
  check('a member-set focus equals Build with the key-set term payer = HW (member-level, other payers’ rows kept)', same(ms8, ms8Build) && Object.keys(ms8).length > 1, {ms8, ms8Build});
  check('known-bad: the member set is not the row-level Payer slicer', !same(ms8, hwSlicer.t8));
  check('a member set leaves a tile that reads intake rows untouched and says they carry no member key', same(ms10, mixed0) && msb10.some(x => x.cls === 'no' && /intake rows carry no member key/.test(x.text)), {ms10, msb10});
  check('the member-set badge and the strip chip use its label', msb8.some(x => x.cls === 'cf' && /members who ever had Heronwood/.test(x.text)) && await p.evaluate(() => /members who ever had Heronwood/.test(document.querySelector('#dashfocus').textContent)), msb8);
  await p.evaluate(() => { state.dashFocus = {attr: 'payer', value: 'HW'}; renderDash(); });
  check('a focus written the old way ({attr, value}) is a member set too', same(await table(8), ms8Build));
  await p.keyboard.press('Escape');
  check('Esc clears a member-set focus', (await p.evaluate(() => state.dashFocus)) === null);
  // 8c. a tile with no usable measure: the badge says so instead of an empty list
  await p.evaluate(() => { state.dash.push(Object.assign(JSON.parse(JSON.stringify(state.dash[1])), {title: 'T11 payers, no measure', rows: ['payer'], vals: [], viz: 'table', id: 1011})); DASH.addSlicer('specialty', {values: ['Family medicine']}); });
  const nb = await badges(11), nb0 = await badges(0);
  check('a tile with no measure says it has nothing to filter, not “: don’t carry it”', nb.some(x => x.cls === 'no' && /Not filtered by Specialty: it has no measure to filter/.test(x.text)) && !nb.some(x => /:\s+don’t carry it/.test(x.text)), nb);
  check('known-bad: a tile with a measure the slicer misses names its facts', nb0.some(x => /member months don’t carry it/.test(x.text)), nb0);
  // 8d. a slicer is active by the tile's own cutoff: a range over every month a 2024 tile knows filters nothing there
  await reset();
  await p.evaluate(() => { state.dash[0].cutoff = 'CUT-2024-YE'; state.dash[1].cutoff = 'CUT-FINAL'; DASH.addSlicer('month', {lo: '2024-01', hi: '2024-12'}); });
  const cb0 = await badges(0), cb1 = await badges(1);
  check('Month 2024-01 to 2024-12 leaves a CUT-2024-YE tile untouched: no “Filtered by” badge', !cb0.some(x => x.cls === 'yes'), cb0);
  check('known-bad: the same range filters a CUT-FINAL tile', cb1.some(x => x.cls === 'yes' && /Month/.test(x.text)), cb1);

  // 9. the calm first screen: a tile's provenance line waits for hover or focus; the filter badges never hide
  await p.evaluate(() => switchTab('dash')); await p.mouse.move(2, 2); await p.waitForTimeout(500);
  const calm = await p.evaluate(() => { const t = document.querySelector('#tiles .tile[data-ti="1"]'), m = t.querySelector(':scope > .meta'), y = t.querySelector('.dsl-badge.yes');
    const vis = e => !!e && getComputedStyle(e).display !== 'none' && +getComputedStyle(e).opacity > .9 && e.getBoundingClientRect().height > 0;
    return {metaHidden: !!m && +getComputedStyle(m).opacity < .1, chipInTabOrder: !!m && m.querySelector('.rchip').tabIndex >= 0 && getComputedStyle(m).display !== 'none', badge: vis(y)}; });
  check('a tile\'s provenance line is hidden until hover or focus, and its receipt chip stays in the tab order', calm.metaHidden && calm.chipInTabOrder, calm);
  check('the "Filtered by" badge stays visible without hover', calm.badge, calm);
  await p.focus('#tiles .tile[data-ti="1"] .rchip'); await p.waitForTimeout(450);
  const shown = await p.evaluate(() => +getComputedStyle(document.querySelector('#tiles .tile[data-ti="1"] > .meta')).opacity);
  check('keyboard focus on the receipt chip shows the provenance line', shown > .9, shown);
  await p.evaluate(() => document.activeElement.blur());
  // 10. no chart label renders under 11px: it is enlarged when it fits, hidden when it doesn't (never shrunk)
  await p.waitForTimeout(400);
  const tiny = await p.evaluate(() => [...document.querySelectorAll('#v-dash svg text')].filter(t => t.getAttribute('visibility') !== 'hidden' && t.textContent.trim() && t.getBoundingClientRect().width > 0)
    .map(t => { const m = t.getCTM(); return [t.textContent.trim().slice(0, 24), +(parseFloat(getComputedStyle(t).fontSize) * (m ? Math.hypot(m.a, m.b) : 1)).toFixed(2)]; }).filter(x => x[1] < 10.95));
  const anyLabels = await p.evaluate(() => [...document.querySelectorAll('#v-dash svg text')].filter(t => t.getAttribute('visibility') !== 'hidden' && t.textContent.trim()).length);
  check('no visible chart label on the dashboard renders under 11px, and labels are still drawn', !tiny.length && anyLabels > 20, {tiny: tiny.slice(0, 6), anyLabels});

  // 11. a donut's legend names every slice: in a dashboard tile the legend was scaled down, enlarged to 11px, and the
  // enlarged rows overlapped, so every other name (East Calder Medicaid) was hidden while its swatch stayed
  const donut = await p.evaluate(async () => {
    state.dash.push(Object.assign(specOf(), {title: 'Donut legend check', rows: ['payer'], vals: ['paid'], filters: [], viz: 'pie'})); renderDash();
    await new Promise(r => setTimeout(r, 500));
    const t = [...document.querySelectorAll('#tiles .tile')].pop();
    const seen = el => el.getBoundingClientRect().width > 0 && el.getAttribute('visibility') !== 'hidden' && getComputedStyle(el).visibility !== 'hidden';
    const shown = [...t.querySelectorAll('svg text, .pie-leg *')].filter(seen).map(e => e.textContent.trim());
    const out = ['Bluebonnet Mutual', 'Heronwood Advantage', 'East Calder Medicaid'].filter(nm => !shown.some(x => x === nm));
    t.querySelectorAll('.pie-leg span').forEach(e => { if (e.scrollWidth > e.clientWidth + 1) out.push('cut off: ' + e.textContent); });
    state.dash.pop(); renderDash(); return out;
  });
  check("a donut tile's legend shows every slice's name", donut.length === 0, donut);
  // a donut with many slices names every one of them (no cap), and its numbers keep 4.5:1 contrast on the tile
  const many = await p.evaluate(async () => {
    state.dash.push(Object.assign(specOf(), {title: 'Many slices', rows: ['dx'], vals: ['claim_events'], filters: [], viz: 'pie'})); renderDash();
    await new Promise(r => setTimeout(r, 500));
    const t = [...document.querySelectorAll('#tiles .tile')].pop();
    const slices = t.querySelectorAll('.pie-wrap svg path').length, names = [...t.querySelectorAll('.pie-leg li span')].filter(e => e.getBoundingClientRect().width > 0).length;
    const rgb = c => (c.match(/[\d.]+/g) || []).slice(0, 3).map(Number), lum = c => { const [r, g, b] = rgb(c).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
    const ratioOf = (el, prop) => { const tile = [...document.querySelectorAll('#tiles .tile')].pop(); let b = 'rgb(255,255,255)';
      for (let e = tile; e; e = e.parentElement){ const c = getComputedStyle(e).backgroundColor; if (c && !/rgba\(.*,\s*0\)|transparent/.test(c)){ b = c; break; } }
      const L1 = lum(getComputedStyle(el)[prop]), L2 = lum(b); return (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05); };
    // every look (theme): the legend's numbers, the ring's total and its subtitle keep 4.5:1 on the tile
    const was = window.FEEL && FEEL.theme, low = [];
    for (const th of (window.FEEL_ROWS ? FEEL_ROWS.themes.map(x => x.theme) : [null])){
      if (th) FEEL.setTheme(th); renderDash(); await new Promise(r => setTimeout(r, 60));
      const tt = [...document.querySelectorAll('#tiles .tile')].pop();
      [['.pie-leg b', 'color'], ['.pie-tot', 'fill'], ['.pie-sub', 'fill']].forEach(([sel, prop]) => { const el = tt.querySelector(sel); if (!el){ low.push([th, sel, 'missing']); return; } const r = ratioOf(el, prop); if (r < 4.5) low.push([th, sel, +r.toFixed(2)]); });
    }
    if (was) FEEL.setTheme(was);
    state.dash.pop(); renderDash(); return {slices, names, low: low.slice(0, 8), lowN: low.length};
  });
  check('a donut with more than 12 slices names every slice, and in every look its numbers, total and subtitle keep 4.5:1 contrast', many.slices > 12 && many.names === many.slices && many.lowN === 0, many);

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} dashboard checks passed`);
  if (failed.length) process.exitCode = 1;
})().catch(e => { console.log('ERROR', e.message.split('\n').slice(0,8).join(' | ')); process.exit(1); });
