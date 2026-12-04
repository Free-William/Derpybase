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
//  - a cross-filter from a chart mark equals the one from a table cell for the same member, and equals Build with that
//    key-set term; the source tile keeps its numbers and dims the other marks; Ctrl-click widens with OR; Esc clears;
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
  const clickShape = async sel => { const pt = await p.evaluate(sel => { const el = document.querySelector(sel); el.scrollIntoView({block: 'center'}); const bb = el.getBBox(), m = el.getScreenCTM();
      for (let i = 1; i < 12; i++) for (let j = 1; j < 12; j++){ const x = bb.x + bb.width * i / 12, y = bb.y + bb.height * j / 12; const q = new DOMPoint(x, y);
        if (el.isPointInFill(q)){ const s = q.matrixTransform(m); if (document.elementFromPoint(s.x, s.y) === el) return {x: s.x, y: s.y}; } } return null; }, sel);
    if (!pt) throw new Error('no clickable point in ' + sel); await p.mouse.click(pt.x, pt.y); };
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
  const nulls = await p.evaluate(() => { const spec = state.dash[5]; let Q; withSpec(spec, () => { Q = runQuery(); }); return Q.rows.map(r => [r.kv[0], val(Q, 'pmpm', r.k)]); });
  const t5 = await marks(5), noneMonths = nulls.filter(x => x[1] == null).map(x => x[0]), valMonths = nulls.filter(x => x[1] != null).map(x => x[0]);
  const labOf = mo => t5.filter(a => a && a.includes(mo));
  check('Plan = PREG leaves months with member months but no paid claims', noneMonths.length >= 3 && valMonths.length >= 1, nulls);
  check('those months are not drawn as $0 in the PMPM chart', noneMonths.every(mo => labOf(mo).every(a => !/\$0(\.00)?\b/.test(a))), noneMonths.map(labOf));
  check('those months carry the no-result state on their mark', await p.evaluate(ms => { const els = [...document.querySelectorAll('#tiles .tile[data-ti="5"] [data-dv]')]; return ms.every(mo => els.some(e => (e.getAttribute('aria-label') || '').includes(mo) && (e.getAttribute('aria-label') || '').includes(DViz.STATES.none))); }, noneMonths));
  check('known-bad: a month with paid claims shows its amount, not the no-result state', valMonths.every(mo => labOf(mo).some(a => /\$[\d,.]+/.test(a) && !a.includes('no eligible'))), valMonths.map(labOf));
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

  // 5. click to cross-filter: chart mark = table cell = Build with the key-set term
  await reset();
  const obs = async () => ({t0: await table(0), t4: await table(4)});
  const before = await obs();
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]');
  const fromMark = await obs(), focusMark = await p.evaluate(() => state.dashFocus);
  const srcState = await p.evaluate(() => { const el = document.querySelector('#tiles .tile[data-ti="2"]'); const ms = [...el.querySelectorAll('[data-cfd="payer"]')];
    return {src: el.classList.contains('dsl-src'), sel: ms.filter(x => x.classList.contains('dsl-sel')).map(x => x.dataset.cfv), dim: ms.filter(x => x.classList.contains('dsl-dim')).map(x => x.dataset.cfv).sort(), n: el.querySelectorAll('[data-dv]').length}; });
  check('clicking the Heronwood bar sets the cross-filter from that tile', focusMark && focusMark.attr === 'payer' && same(focusMark.values, ['HW']) && focusMark.src === 1002, focusMark);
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
  const ksBuild = await build({rows: ['specialty'], vals: ['claim_events', 'paid'], keyset: [{op: 'AND', attr: 'payer', value: 'HW'}]});
  check('and both equal Build with the key-set term payer = HW', same(fromCell.t4, ksBuild), {t4: fromCell.t4, ksBuild});
  check('the table source dims the other payer rows', await p.evaluate(() => { const el = document.querySelector('#tiles .tile[data-ti="3"]'); const rows = [...el.querySelectorAll('tr')].slice(1); return el.classList.contains('dsl-src') && rows.filter(r => r.classList.contains('dsl-dim')).length === 2 && !!el.querySelector('td.dsl-sel[data-cfv="HW"]'); }));
  await p.click('#dashfocus [data-cfclear]');
  check('Clear resets', (await p.evaluate(() => state.dashFocus)) === null && same(await obs(), before));
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="EC"]');
  check('known-bad: East Calder gives different numbers from Heronwood', !same(await obs(), fromMark));
  // Ctrl-click widens with OR
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]', {modifiers: ['Control']});
  const both = await obs(), fb = await p.evaluate(() => state.dashFocus);
  const orBuild = await build({rows: ['specialty'], vals: ['claim_events', 'paid'], keyset: [{op: 'AND', attr: 'payer', value: 'EC'}, {op: 'OR', attr: 'payer', value: 'HW'}]});
  check('Ctrl-click adds Heronwood to East Calder', fb && same(fb.values, ['EC', 'HW']), fb);
  check('the two-value cross-filter equals Build with payer = EC or payer = HW', same(both.t4, orBuild), {t4: both.t4, orBuild});
  check('known-bad: two values are not the same as one', !same(both.t4, fromMark.t4));
  check('both picked bars are highlighted', await p.evaluate(() => [...document.querySelectorAll('#tiles .tile[data-ti="2"] .dsl-sel')].map(x => x.dataset.cfv).sort().join() === 'EC,HW'));
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]', {modifiers: ['Control']});
  check('Ctrl-click on a picked value takes it out again', same((await p.evaluate(() => state.dashFocus)).values, ['EC']));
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
    return {f: state.dashFocus && state.dashFocus.attr + '=' + state.dashFocus.values, lit: prov.filter(x => x.classList.contains('dsl-sel')).length, dim: prov.filter(x => x.classList.contains('dsl-dim')).length, under: prov.filter(x => JSON.parse(x.dataset.dslpath).some(q => q[1] === 'Psychiatry')).length}; });
  check('an icicle block cross-filters by its specialty, and its providers stay lit', ice.f === 'specialty=Psychiatry' && ice.lit === ice.under && ice.lit > 0 && ice.dim > 0, ice);
  await p.keyboard.press('Escape');

  // 6. the keyboard path and the live region
  await reset();
  await p.focus('#dashslicers [data-dsladd]'); await p.keyboard.press('Enter');
  check('Enter on "+ Slicer" opens the dimension list with focus in it', await p.evaluate(() => document.getElementById('dslpop').classList.contains('on') && document.activeElement.classList.contains('dsl-list')));
  await p.keyboard.press('Home'); await p.keyboard.press('Enter');
  check('Enter picks Payer and opens its values with focus in the search box', await p.evaluate(() => !!DASH.find('payer') && document.activeElement.classList.contains('dsl-q')));
  await p.keyboard.type('heron'); await p.keyboard.press('ArrowDown'); await p.keyboard.press('Space');
  check('typing filters the list; ArrowDown and Space pick Heronwood', same(await p.evaluate(() => DASH.find('payer').values), ['HW']));
  await p.waitForTimeout(80);
  const live = await p.evaluate(() => document.getElementById('dsllive').textContent);
  check('the live region announces the slicer and how many tiles it filters', /Payer slicer: Heronwood Advantage\. 8 tiles filtered/.test(live), live);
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
  await p.waitForTimeout(80);
  check('the live region announces the cross-filter and how to clear it', /Cross-filter: Payer = Heronwood Advantage.*Escape clears/.test(await p.evaluate(() => document.getElementById('dsllive').textContent)));
  await p.keyboard.press('Escape');
  await p.focus('#tiles .tile[data-ti="2"] svg.dv-svg');
  let tries = 0; while (tries++ < 4 && !(await p.evaluate(() => { const f = document.querySelector('#tiles .tile[data-ti="2"] .dv-focus'); return f && f.dataset.cfv === 'HW'; }))) await p.keyboard.press('ArrowRight');
  await p.keyboard.press('Enter');
  check('arrows walk the chart’s marks and Enter on the Heronwood bar cross-filters like a click', same(await obs(), fromMark));
  await p.keyboard.press('Escape');
  check('Escape from the chart clears it', (await p.evaluate(() => state.dashFocus)) === null);

  // 7. slicers survive re-renders, a trip to Build and a tile replay
  await p.evaluate(() => { state.slicers = []; DASH.addSlicer('payer', {values: ['HW']}); });
  const kept = await table(0);
  await p.evaluate(() => { switchTab('build'); renderAll(); switchTab('dash'); renderDash(); });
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
  // 8b. a tile that reads intake rows isn't cross-filtered at all, not on its other measures either
  await p.evaluate(() => { state.slicers = []; state.dash.push(Object.assign(JSON.parse(JSON.stringify(state.dash[1])), {title: 'T8 paid and raw paid by year', rows: ['year'], vals: ['paid', 'raw_paid'], viz: 'table', id: 1008})); renderDash(); });
  const mixed0 = await table(8);
  await p.click('#tiles .tile[data-ti="2"] [data-dv][data-cfd="payer"][data-cfv="HW"]');
  const mixed = await table(8), mb = await badges(8), mPlan = await p.evaluate(() => DASH.plan(state.dash[8]));
  check('cross-filter: a tile with paid and raw paid keeps every number (it reads intake rows)', same(mixed, mixed0) && mPlan.cf === null, {mixed, mixed0});
  check('cross-filter: and its badge says intake rows aren’t cross-filtered, so the tile isn’t', mb.some(x => x.cls === 'no' && /Intake rows aren’t cross-filtered: they carry no member key, so this tile isn’t cross-filtered/.test(x.text)) && !mb.some(x => x.cls === 'cf'), mb);
  check('known-bad: a tile without intake rows is cross-filtered', !same(await table(0), base0));
  await p.keyboard.press('Escape');
  // 8c. a tile with no usable measure: the badge says so instead of an empty list
  await p.evaluate(() => { state.dash.push(Object.assign(JSON.parse(JSON.stringify(state.dash[1])), {title: 'T9 payers, no measure', rows: ['payer'], vals: [], viz: 'table', id: 1009})); DASH.addSlicer('specialty', {values: ['Family medicine']}); });
  const nb = await badges(9), nb0 = await badges(0);
  check('a tile with no measure says it has nothing to filter, not “: don’t carry it”', nb.some(x => x.cls === 'no' && /Not filtered by Specialty: it has no measure to filter/.test(x.text)) && !nb.some(x => /:\s+don’t carry it/.test(x.text)), nb);
  check('known-bad: a tile with a measure the slicer misses names its facts', nb0.some(x => /member months don’t carry it/.test(x.text)), nb0);
  // 8d. a slicer is active by the tile's own cutoff: a range over every month a 2024 tile knows filters nothing there
  await reset();
  await p.evaluate(() => { state.dash[0].cutoff = 'CUT-2024-YE'; state.dash[1].cutoff = 'CUT-FINAL'; DASH.addSlicer('month', {lo: '2024-01', hi: '2024-12'}); });
  const cb0 = await badges(0), cb1 = await badges(1);
  check('Month 2024-01 to 2024-12 leaves a CUT-2024-YE tile untouched: no “Filtered by” badge', !cb0.some(x => x.cls === 'yes'), cb0);
  check('known-bad: the same range filters a CUT-FINAL tile', cb1.some(x => x.cls === 'yes' && /Month/.test(x.text)), cb1);

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} dashboard checks passed`);
  if (failed.length) process.exitCode = 1;
})().catch(e => { console.log('ERROR', e.message.split('\n')[0]); process.exit(1); });
