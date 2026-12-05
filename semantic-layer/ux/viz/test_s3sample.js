// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The time-layered Sankey's sample rows (US energy, EIA, every other year 2001-2025) in a real browser: the rows
// conserve every published source and sector total, the trend is really in them, the Data switch swaps the layers in
// and out without touching the shelves, a pinned tile keeps the sample, Studio's own formats come back after drawing,
// and the AI walkthrough ends on the energy layers.
// Run: node test_s3sample.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 300) : ''); } };
const safe = async (f, d) => { try { return await f(); } catch (e) { console.log('ERROR', e.message.split('\n')[0]); return d; } };

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve(PAGE) + '#build'); await p.waitForFunction(() => typeof renderBuild === 'function');
  await p.evaluate(() => { const w = document.querySelector('#welcome'); if (w) w.remove(); });

  // 1. the rows: every other year, and nothing invented or lost on the way through electric power
  const R = await safe(() => p.evaluate(() => {
    const L = window.FLOW_SECTORS_LONG, E = energyS3Rows(), lab = Object.fromEntries(L.nodes.map(x => [x.id, x.label]));
    const sum = f => E.rows.filter(f).reduce((a, r) => a + r.v, 0), raw = f => L.rows.filter(f).reduce((a, r) => a + r.quads, 0);
    let worstSrc = 0, worstUse = 0;
    for (const y of L.years) {
      for (const x of L.nodes.filter(x => x.col === 0)) worstSrc = Math.max(worstSrc, Math.abs(sum(r => r.kv[0] === String(y) && r.kv[1] === x.label) - raw(r => r.year === y && r.from === x.id)));
      for (const x of L.nodes.filter(x => x.col === 2)) worstUse = Math.max(worstUse, Math.abs(sum(r => r.kv[0] === String(y) && r.kv[3] === x.label) - raw(r => r.year === y && r.to === x.id)));
    }
    const coalPower = y => sum(r => r.kv[0] === String(y) && r.kv[1] === 'Coal' && r.kv[2] === lab.power);
    const src = (y, s) => sum(r => r.kv[0] === String(y) && r.kv[1] === s);
    return {years: L.years, dims: E.dims, worstSrc, worstUse, coal: [coalPower(2001), coalPower(2025)], gas: [src(2001, 'Natural gas'), src(2025, 'Natural gas')],
      ws: [src(2001, 'Wind') + src(2001, 'Solar'), src(2025, 'Wind') + src(2025, 'Solar')], neg: E.rows.filter(r => !(r.v >= 0)).length,
      down: L.years.slice(1).filter((y, i) => coalPower(y) < coalPower(L.years[i])).length};
  }), {});
  check('sample: every other year from 2001 to 2025', JSON.stringify(R.years) === JSON.stringify([2001, 2003, 2005, 2007, 2009, 2011, 2013, 2015, 2017, 2019, 2021, 2023, 2025]), R.years);
  check('sample: year is the first dim, then source, route, end use', JSON.stringify(R.dims) === JSON.stringify(['year', 'e_source', 'e_route', 'e_use']), R.dims);
  check('sample: every source total is the EIA total (power split conserves it, within the build check of 1 trillion Btu)', R.worstSrc < 1e-3, R.worstSrc);
  check('sample: every end-use total is the EIA total', R.worstUse < 1e-6, R.worstUse);
  check('sample: no negative or missing band', R.neg === 0, R.neg);
  check('trend: coal for electric power more than halves, 2001 to 2025', R.coal && R.coal[1] < R.coal[0] / 2, R.coal);
  check('trend: coal for electric power falls in more than half the steps', R.down >= 7, R.down);
  check('trend: natural gas grows by over a third', R.gas && R.gas[1] > R.gas[0] * 1.33, R.gas);
  check('trend: wind and solar grow more than tenfold', R.ws && R.ws[1] > R.ws[0] * 10, R.ws);

  // 2. the Data switch on a time-layered Sankey of the model's rows
  await p.evaluate(() => { Object.assign(state, {rows: ['payer', 'bill_kind', 'specialty', 'year'], vals: ['paid'], filters: [], keyset: [], viz: 'sankey', s3scale: 'shared', s3cur: null, s3data: null}); renderBuild(); });
  const before = await p.evaluate(() => ({n: document.querySelectorAll('#vizbox .s3l').length, sw: !!document.querySelector('#vizbox select[data-s3data]'), sample: !!document.querySelector('#vizbox .s3sample')}));
  check('model rows: the layers are the model\'s years and no sample banner', before.n === 2 && !before.sample, before);
  check('model rows: the Data switch is in the bar', before.sw, before);
  await safe(() => p.selectOption('#vizbox select[data-s3data]', 'energy'));
  await p.waitForTimeout(300);
  const on = await p.evaluate(() => {
    const el = document.querySelector('#vizbox .s3d'), Ls = [...el.querySelectorAll('.s3l')].map(x => x.dataset.p);
    const coal = [...el.querySelectorAll('.s3l')].pop().querySelector('rect title'), titles = [...el.querySelectorAll('.s3l:last-child rect title')].map(t => t.textContent);
    return {layers: Ls, now: el.querySelector('.s3now').textContent, banner: (document.querySelector('#vizbox .s3sample') || {}).textContent || '',
      cf: document.querySelectorAll('#vizbox .s3d [data-cfd]').length, rows: state.rows.slice(), ruler: el.querySelector('.s3t span').title,
      vs: titles.find(t => /^Coal:/.test(t)) || '', sel: el.querySelector('select[data-s3data]').value, link: (document.querySelector('#vizbox a[href*="eia.gov"]') || {}).href || ''};
  });
  check('energy: thirteen layers, oldest at the back, newest in front', on.layers.length === 13 && on.layers[0] === '2001' && on.layers[12] === '2025' && on.now === '2025', on.layers);
  check('energy: the banner names the sample and its source', /Sample rows: US energy flow/.test(on.banner) && /Energy Information Administration/.test(on.banner), on.banner);
  check('energy: the shelves are kept', JSON.stringify(on.rows) === JSON.stringify(['payer', 'bill_kind', 'specialty', 'year']), on.rows);
  check('energy: no cross-filter hooks on sample nodes (they are not model fields)', on.cf === 0, on.cf);
  check('energy: the time ruler reads in quads', /2001: 9\d\.\d quads/.test(on.ruler), on.ruler);
  check('energy: a node says its change since the previous layer, in quads', /^Coal: \d+\.\d+ quads · [+−]\d+\.\d+ quads vs previous/.test(on.vs), on.vs);
  check('energy: the switch shows the sample is on', on.sel === 'energy', on.sel);
  check('energy: the source link goes to EIA', /eia\.gov/.test(on.link), on.link);
  const nest = await p.evaluate(() => {
    const Ls = [...document.querySelectorAll('#vizbox .s3l')], last = Ls[Ls.length - 1];
    const node = [...last.querySelectorAll('rect[data-cfv], rect:not(.base3)')].find(r => /^Coal:/.test((r.querySelector('title') || {}).textContent || ''));
    const out = [...last.querySelectorAll('rect.base3')].find(r => /^Coal in 2001:/.test(r.querySelector('title').textContent));
    return {first: Ls[0].querySelectorAll('rect.base3').length, h: node ? +node.getAttribute('height') : 0, bh: out ? +out.getAttribute('height') : 0, t: out ? out.querySelector('title').textContent : ''};
  });
  check('nested nodes: the front layer outlines coal at its 2001 size, over twice its 2025 bar', nest.h > 0 && nest.bh > nest.h * 2 && /21\.9 quads/.test(nest.t), nest);
  check('nested nodes: the first layer has no outline of itself', nest.first === 0, nest);
  const fmts = await p.evaluate(() => ({paid: fmt('paid', 1234500), lab: lab('payer', 'HW'), col: colorFor('payer', 'HW', 0)}));
  check('Studio\'s own formats come back after drawing the sample', fmts.paid === '$12,345' && fmts.lab !== 'HW' && /^#/.test(fmts.col || ''), fmts);
  await safe(() => p.selectOption('#vizbox select[data-s3data]', ''));
  await p.waitForTimeout(300);
  const off = await p.evaluate(() => ({n: document.querySelectorAll('#vizbox .s3l').length, sample: !!document.querySelector('#vizbox .s3sample'), d: state.s3data}));
  check('back to this model: the model\'s layers return', off.n === 2 && !off.sample && !off.d, off);

  // 3. a pinned tile keeps the sample, without the switch
  const tile = await safe(() => p.evaluate(() => {
    state.s3data = 'energy'; const sp = specOf(); state.s3data = null; sp.title = 'energy'; sp.id = 1; state.dash = [sp]; switchTab('dash');
    const t = document.querySelector('#tiles .tile'); const sw = t && t.querySelector('select[data-s3data]');
    return {spec: sp.s3data, sample: !!(t && t.querySelector('.s3sample')), layers: t ? t.querySelectorAll('.s3l').length : 0, swShown: sw ? getComputedStyle(sw).display !== 'none' : false, after: state.s3data};
  }), {});
  check('pin: the spec carries the sample', tile.spec === 'energy', tile);
  check('pin: the tile draws the energy layers', tile.sample && tile.layers === 13, tile);
  check('pin: the tile hides the switch', tile.swShown === false, tile);
  check('pin: drawing the tile leaves the Build tab on the model', !tile.after, tile);

  // 4. the AI walkthrough: the health plan first, then the energy layers, pinned; a later tile starts clean
  const st = await safe(() => p.evaluate(() => agentSteps(agentPlan('cost by category sankey over time')).map(s => s.op + (s.data ? ':' + s.data : '') + (s.op === 'pin' ? ':' + s.title : ''))), []);
  const iE = st.indexOf('set_s3data:energy'), pins = st.filter(s => s.startsWith('pin:'));
  check('AI walkthrough: switches to the energy sample after pinning the health plan', iE > st.indexOf('pin:Cost by category over time') && st.indexOf('pin:Cost by category over time') >= 0, st.slice(-6));
  check('AI walkthrough: scrolls through the energy years and pins them', pins.length === 2 && /US energy/.test(pins[1]) && st.slice(iE).filter(s => s === 'scroll').length >= 20, pins);
  const clean = await safe(() => p.evaluate(async () => {
    switchTab('build'); state.dash = []; state.s3data = 'energy'; AG.speed = 60;
    await runAgent('cost and utilization overview'); await new Promise(r => setTimeout(r, 300));
    const sk = state.dash.filter(t => t.viz === 'sankey');
    return {n: sk.length, d: sk.map(t => t.s3data || null), now: state.s3data || null};
  }), {err: 1});
  check('AI walkthrough: a new tile clears the sample', clean.n >= 1 && clean.d.every(x => x === null) && clean.now === null, clean);

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} sample-rows checks passed`);
  process.exit(failed.length ? 1 : 0);
})();
