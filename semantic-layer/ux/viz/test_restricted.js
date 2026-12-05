// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// ZIP3 is restricted. These checks read it through every path drawn outside the chart engine, in a real browser on the
// built studio.html and the real draft store, and look for what the small-cell rule must hide: a value of a cell with
// fewer than 11 members, member rows, or a held count that could be attributed to a suppressed cell.
//  - one rule for the Table, the Crosstab and the Map: areas are named alike (the map places them anyway), small cells
//    are suppressed, and every total that holds a suppressed cell is withheld, the map's "All areas" too;
//  - the Build table (rows = ZIP3): small cells read "suppressed", the total is withheld;
//  - a pinned ZIP3 tile, drawn as a table and as a refused chart that falls back to a table;
//  - the drill behind a ZIP3 cell is refused, and its header masks the label;
//  - the receipt, the steps and the tile meta under key set plan = ABD at CUT-2025-H1 (one ZIP3 cell, suppressed);
//  - the key set's own member counts (its size, each step, the receipt, each value's count) read "<11" under 11 members.
// Every check has a known-bad case: the same detector run with the rule switched off in the page must find the leak.
// Suppression here is presentation-level (the whole store ships in the page); a real deployment enforces it in the
// server's read layer.
// Run: node test_restricted.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(PAGE)); await p.waitForFunction(() => window.DViz && typeof renderBuild === 'function' && window.DASH);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); });

  // Page-side helpers: the ground truth (small cells and their values, straight from the query), the detectors, and a
  // switch that turns the rule off (the known-bad), always restored.
  await p.evaluate(() => {
    window.__T = {
      ask(o){ Object.assign(state, {rows: [], vals: [], filters: [], keyset: [], viz: 'table', compare: null}, o); state.vz = Object.assign({}, state.vz, {calc: '', topN: 0}); renderBuild(); return window.__lastQ; },
      // values a viewer must not see: every measure of every cell with fewer than 11 members behind it
      small(Q){ const out = []; Q.rows.forEach(r => { const pop = Q.pop[r.k] || 0; const valued = Q.meas.some(m => val(Q, m, r.k) != null);
        if ((valued || pop > 0) && pop < 11) Q.meas.forEach(m => { const v = val(Q, m, r.k); if (v != null) out.push(fmt(m, v)); }); }); return out; },
      zips(){ return [...new Set(Object.values(M.member_zip3).filter(z => /^\d{3}$/.test(z)))]; },
      // texts of table cells (or any elements) that show a small cell's value
      leaks(els, small){ return [...els].map(e => e.textContent.trim()).filter(t => small.some(v => t === v || t.startsWith(v + 'partial') || t.startsWith(v + 'confirmed'))); },
      off(fn){ const save = window.supOf; window.supOf = () => null; try { return fn(); } finally { window.supOf = save; } },
      unrestrict(fn){ const save = FB.zip3.sensitivity; FB.zip3.sensitivity = 'internal'; try { return fn(); } finally { FB.zip3.sensitivity = save; } },
      heldCounts(t){ return (String(t).match(/\d+ held chain|⏸ ?\d+ held|Held, not in totals \(\d+|\d+ held chains excluded|×\d+/g) || []); },
    };
  });

  // 1. the Build table
  const bt = await p.evaluate(() => { const Q = __T.ask({rows: ['zip3'], vals: ['paid', 'pmpm']}), small = __T.small(Q);
    const tds = document.querySelectorAll('#res tbody td');
    return {small: small.length, smallCells: Q.rows.filter(r => (Q.pop[r.k] || 0) < 11).length, leaks: __T.leaks(tds, small), sup: document.querySelectorAll('#res td .stsup').length,
      labels: [...document.querySelectorAll('#res tbody tr:not(.tot):not(.heldrow)')].map(tr => tr.children[0].textContent), want: Q.rows.slice(0, 400).map(r => String(r.kv[0])),
      tot: [...document.querySelectorAll('#res tr.tot td.n')].map(t => t.textContent), drillable: [...document.querySelectorAll('#res td .stsup')].filter(s => s.closest('td').dataset.k).length}; });
  check('Build table: the real store has ZIP3 cells under 11 members for this question', bt.small >= 2 && bt.smallCells >= 2, bt);
  check('Build table: no small cell\'s value appears; small cells read "suppressed"', bt.leaks.length === 0 && bt.sup === bt.smallCells * 2, bt);
  check('Build table: areas are named as the Crosstab and the Map name them, in the query\'s order (one rule, no "•••")', bt.labels.join() === bt.want.join() && bt.labels.some(l => /^\d{3}$/.test(l)), bt);
  check('Build table: a suppressed cell carries no drill key', bt.drillable === 0, bt);
  check('Build table: the total is withheld, so the hidden cells can\'t be had by subtraction', bt.tot.length === 2 && bt.tot.every(t => t === 'withheld'), bt);
  const btBad = await p.evaluate(() => __T.off(() => { const Q = __T.ask({rows: ['zip3'], vals: ['paid', 'pmpm']}); const tds = document.querySelectorAll('#res tbody td');
    const tot = Q.sums.paid.__tot, shown = Q.rows.filter(r => (Q.pop[r.k] || 0) >= 11).reduce((a, r) => a + val(Q, 'paid', r.k), 0);
    return {leaks: __T.leaks(tds, __T.small(Q)).length, tot: document.querySelector('#res tr.tot td.n').textContent, hidden: fmt('paid', tot - shown), hiddenOwn: fmt('paid', Q.rows.filter(r => (Q.pop[r.k] || 0) < 11).reduce((a, r) => a + (val(Q, 'paid', r.k) || 0), 0))}; }));
  check('known-bad: with the rule off, the same detector finds the small cells in the table', btBad.leaks >= 2, btBad);
  check('known-bad: with the rule off, the total minus the visible cells is exactly the hidden cells', /^\$[\d,]+$/.test(btBad.tot) && btBad.hidden === btBad.hiddenOwn, btBad);

  // 2. the drill behind a ZIP3 cell
  const dr = await p.evaluate(() => { __T.ask({rows: ['zip3'], vals: ['paid']}); const td = document.querySelector('#res td.n[data-m]:not([data-k="__tot"])'); td.click();
    const w = document.getElementById('wiki'); const t = w.textContent; drill('__tot', 'paid'); const tt = w.textContent;
    return {refused: !!w.querySelector('[data-drill-refused]'), why: /ZIP3 is restricted: no drill to member rows/.test(t), rows: /Settled claim chains|Member months ·/.test(t + tt), zips: __T.zips().filter(z => t.includes(z)), totRefused: /no drill to member rows/.test(tt)}; });
  check('drill: a ZIP3 cell refuses to open its member rows and says why', dr.refused && dr.why && !dr.rows, dr);
  check('drill: the refusal masks the ZIP3 in its header, and the total refuses too', dr.zips.length === 0 && dr.totRefused, dr);
  const drBad = await p.evaluate(() => __T.unrestrict(() => { const Q = __T.ask({rows: ['zip3'], vals: ['paid']}); drill(Q.rows.find(r => /^\d{3}$/.test(r.kv[0])).k, 'paid'); const t = document.getElementById('wiki').textContent; return {rows: /Settled claim chains/.test(t), zips: __T.zips().filter(z => t.includes('ZIP3 = ' + z)).length}; }));
  check('known-bad: were ZIP3 not restricted, the drill would list member claim chains under "ZIP3 = …"', drBad.rows && drBad.zips === 1, drBad);

  // 3. a pinned ZIP3 tile, as a table and as a chart that is refused and falls back to a table
  const tile = await p.evaluate(() => { state.dash = []; state.slicers = []; state.dashFocus = null;
    const Q = __T.ask({rows: ['zip3'], vals: ['paid', 'mm_any']}); const small = __T.small(Q); pin('zip3 table'); state.viz = 'bars'; pin('zip3 bars'); switchTab('dash');
    const ts = [...document.querySelectorAll('#tiles .tile')]; const out = ts.map(t => ({leaks: __T.leaks(t.querySelectorAll('td'), small), sup: t.querySelectorAll('td .stsup').length, cfd: t.querySelectorAll('td[data-cfd="zip3"]').length, rows: t.querySelectorAll('tr').length, note: !!t.querySelector('[data-sup-note]')}));
    switchTab('build'); return {out, smallShown: Q.rows.slice(0, 12).filter(r => (Q.pop[r.k] || 0) < 11).length}; });
  check('tile: a pinned ZIP3 table shows no small cell; small cells read "suppressed"; no ZIP3 cross-filters', tile.out[0].rows > 3 && tile.out[0].leaks.length === 0 && tile.out[0].sup === tile.smallShown * 2 && tile.out[0].note && !tile.out[0].cfd, tile);
  check('tile: a ZIP3 chart tile falls back to the same suppressed table', tile.out[1].rows > 3 && tile.out[1].leaks.length === 0 && tile.out[1].sup === tile.smallShown * 2, tile);
  const tileBad = await p.evaluate(() => { const Q = __T.ask({rows: ['zip3'], vals: ['paid', 'mm_any']}), small = __T.small(Q);
    const run = () => { switchTab('dash'); const t = document.querySelector('#tiles .tile'); const r = __T.leaks(t.querySelectorAll('td'), small); switchTab('build'); return r; };
    return {values: __T.off(run).length}; });
  check('known-bad: with suppression off the tile shows small cells', tileBad.values >= 2, tileBad);

  // 3b. one rule across the Table, the Crosstab and the Map: with a suppressed area, every total is withheld
  const one = await p.evaluate(() => { const Q = __T.ask({rows: ['zip3'], vals: ['mm_any']}); const tbl = (document.querySelector('#res tr.tot td.n') || {}).textContent;
    state.viz = 'crosstab'; renderBuild(); const X = window.__lastViz.xt, xg = X.get(X.grand, X.colE.find(c => c.kind === 'grand') || X.colE[0], 'mm_any');
    state.viz = 'map'; renderBuild(); const side = document.querySelector('#vizbox').textContent.replace(/\s+/g, ' '), mt = window.__lastViz.marks.find(k => /^All areas/.test(k.lines[0]));
    const shown = window.__lastViz.frame.cells.filter(c => DViz.hasVal(c.st.mm_any)).reduce((a, c) => a + c.v.mm_any, 0);
    return {tbl, xt: xg.st, map: (side.match(/All areas.{0,30}/) || [''])[0], mapTotal: mt ? mt.lines[0] : null, shown, all: Q.sums.mm_any.__tot}; });
  check('one rule: the Table, the Crosstab and the Map all withhold the ZIP3 total', one.tbl === 'withheld' && one.xt === 'refused' && /All areas\s*withheld/.test(one.map) && one.mapTotal === null, one);
  const oneBad = await p.evaluate(() => { const save = DViz.suppress; DViz.suppress = (F, o) => save(F, Object.assign({}, o, {complementary: true}));
    try { __T.ask({rows: ['zip3'], vals: ['mm_any'], viz: 'map'}); const mt = window.__lastViz.marks.find(k => /^All areas/.test(k.lines[0])); return {mapTotal: mt ? mt.lines[0] : null}; } finally { DViz.suppress = save; } });
  check('known-bad: under the old map rule (complementary suppression) the map prints a total, and total minus the visible areas gives the hidden block', /All areas · .*: [\d,]+$/.test(oneBad.mapTotal || ''), oneBad);

  // 4. held counts: receipt, steps, tile meta, the table's held row and footer, under plan = ABD at CUT-2025-H1
  const ABD = {rows: ['zip3'], vals: ['paid'], keyset: [{op: 'AND', attr: 'plan', value: 'ABD'}]};
  const held = await p.evaluate(o => { const save = state.cutoff; state.cutoff = 'CUT-2025-H1';
    try { const Q = __T.ask(Object.assign({}, o, {viz: 'crosstab'})); const F = window.__lastViz.frame;
      const rec = receiptLines().join(' '), html = receiptHTML(specOf(), Q, plan(Q)), steps = Q.steps.join(' ');
      state.viz = 'table'; renderBuild(); const table = document.getElementById('res').textContent + ' ' + document.getElementById('foot').textContent;
      state.dash = []; state.slicers = []; state.viz = 'crosstab'; pin('abd'); switchTab('dash'); const meta = document.querySelector('#tiles .tile .meta').textContent; switchTab('build');
      const visHeld = F.cells.filter(c => DViz.hasVal(c.st.paid)).reduce((a, c) => a + (c.held.paid || 0), 0);
      return {held: Q.held.length, visHeld, sup: F.suppression.primary, cells: F.cells.length, counts: __T.heldCounts([rec, html, steps, table, meta].join(' | ')), withheld: /count withheld/.test(rec) && /count withheld/.test(html) && /held count withheld/.test(meta),
        sizes: (steps.match(/\d+ after filters|give \d+ member keys/g) || []), total: Q.held.length - visHeld}; } finally { state.cutoff = save; } }, ABD);
  check('held: the repro holds (a suppressed cell has held chains the visible cells don\'t)', held.sup >= 1 && held.held > held.visHeld, held);
  check('held: no receipt, step, table row, footer or tile meta gives a held count that the suppressed cell could be worked out from', held.counts.length === 0 && held.withheld, held);
  check('held: the steps don\'t give the suppressed cell\'s size away as a row or member count', held.sizes.length === 0, held);
  const heldBad = await p.evaluate(o => __T.off(() => { const save = state.cutoff, saveK = window.kCount; state.cutoff = 'CUT-2025-H1'; window.kCount = n => String(n);
    try { const Q = __T.ask(o); const rec = receiptLines().join(' '); state.dash = []; pin('abd'); switchTab('dash'); const meta = document.querySelector('#tiles .tile .meta').textContent; switchTab('build');
      return {counts: __T.heldCounts(rec + ' | ' + meta + ' | ' + Q.steps.join(' ')), sizes: (Q.steps.join(' ').match(/\d+ after filters|give \d+ member keys/g) || []).length}; } finally { state.cutoff = save; window.kCount = saveK; } }), ABD);
  check('known-bad: with the rule off, the receipt and the tile meta give the held count and the steps the cell\'s size', heldBad.counts.length >= 2 && heldBad.sizes >= 2, heldBad);
  const notRestricted = await p.evaluate(() => { const save = state.cutoff; state.cutoff = 'CUT-2025-H1'; try { const Q = __T.ask({rows: ['payer'], vals: ['paid'], keyset: [{op: 'AND', attr: 'plan', value: 'ABD'}]}); return {counts: __T.heldCounts(receiptLines().join(' ')), held: Q.held.length}; } finally { state.cutoff = save; } });
  check('known-bad: a question without a restricted dimension still gives its held count', notRestricted.held >= 1 && notRestricted.counts.length === 1, notRestricted);

  // 4b. the key set's own member counts: under plan = ABD the key set is a handful of members, all in one suppressed ZIP3
  // cell, so printing its size (or a step's, or a value's) beside a ZIP3 crosstab gives the suppressed cell's size away
  const ksLeak = fn => p.evaluate(([o, bad]) => { const save = state.cutoff, saveK = window.kCount; state.cutoff = 'CUT-2025-H1'; if (bad) window.kCount = n => String(n);
    try { const Q = __T.ask(Object.assign({}, o, {viz: 'crosstab'})); renderKeyset(); const n = evalKeyset().size;
      const t = [document.getElementById('keyset').textContent, ksReceipt(state.keyset), Q.steps.join(' ')].join(' | ');
      const nums = []; for (const re of [/(?:^|[^<\d])(\d+) of \d+ members/g, /\[(\d+)\]/g, /→ (\d+)/g, /give (\d+) member keys/g, / · (\d+)\b/g, /combine left to right: ([\d →]+)/g])
        for (const m of t.matchAll(re)) m[1].split(/\D+/).filter(Boolean).forEach(x => nums.push(+x));
      return {n, small: nums.filter(x => x > 0 && x < 11), masked: (t.match(/<11/g) || []).length, keys: /fewer than 11 members: keys not listed/.test(t)}; }
    finally { state.cutoff = save; window.kCount = saveK; } }, [ABD, fn]);
  const ks = await ksLeak(false), ksBad = await ksLeak(true);
  check('key set: the repro holds (plan = ABD at CUT-2025-H1 is fewer than 11 members)', ks.n > 0 && ks.n < 11, ks);
  check('key set: no member count under 11 is printed (size, steps, receipt, value counts); they read "<11" and the keys are not listed', ks.small.length === 0 && ks.masked >= 3 && ks.keys, ks);
  check('known-bad: printing counts as they are shows the key set\'s size', ksBad.small.includes(ks.n), ksBad);

  // 5. the map's text matches the store once ZIPs are five digits: nothing outside New England but the held members
  const outside = () => p.evaluate(() => { __T.ask({rows: ['zip3'], vals: ['mm_any'], viz: 'map'}); return {outside: (document.querySelector('#vizbox').textContent.match(/\d{3} \(outside New England\)/g) || []).length, zips: __T.zips()}; });
  const off = await outside();
  check('map: every member ZIP3 is a New England tile (no ZIP lost its leading zero)', off.outside === 0 && off.zips.length > 5 && off.zips.every(z => /^0[0-6]\d$/.test(z)), off);
  const offBad = await p.evaluate(() => { const k = Object.keys(M.member_zip3).find(x => M.member_zip3[x] === '016'); window.__T.saveZ = [k, M.member_zip3[k]]; M.member_zip3[k] = '162'; return k; });
  const off2 = await outside();
  await p.evaluate(() => { const [k, z] = window.__T.saveZ; M.member_zip3[k] = z; });
  check('known-bad: a member whose ZIP lost its leading zero (01625 read as 1625, ZIP3 162) is listed outside New England', offBad && off2.outside === 1, off2);

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} restricted-field checks passed`);
  process.exit(failed.length || !n ? 1 : 0);
})().catch(e => { console.log('ERROR', e.message.split('\n')[0]); process.exit(1); });
