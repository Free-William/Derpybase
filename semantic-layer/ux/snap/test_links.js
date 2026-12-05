// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Parameter pieces and hierarchy stacks (snap/links.js) in a real browser, on the real draft store:
//  - popping "Medicare Advantage only" out into ◆ Payer pick gives the same numbers, then one pick drives the linked
//    filter, the linked calculation and every pinned sheet; a filter with its value baked in does not follow (known-bad);
//  - wires join each parameter to exactly the pieces it drives; undo, take-out and the replay keep them;
//  - stacks follow the declared roll-ups; each level's sockets are its own (from DIM); drilling to a level the view's
//    measures can't reach is refused and leaves the board as it was; roll up and roll-up-to work;
//  - native Tableau or Power BI fidelity shows the tool's own control (parameter control, or a slicer) and +/− drill.
// Run: node test_links.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(PAGE) + '#build'); await p.waitForFunction(() => window.SNAP && window.LINKS && window.DViz);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  const st = () => p.evaluate(() => ({rows: state.rows.slice(), vals: state.vals.slice(), filters: state.filters.slice(), links: state.links.slice(), params: Object.assign({}, state.params)}));
  const setB = o => p.evaluate(o => { Object.assign(state, {rows: [], vals: [], filters: [], viz: 'table', links: [], params: {p_payer: 'HW'}}, o); renderAll(); }, o);
  // every row value of the view, as text, so two boards can be compared number for number
  const numbers = () => p.evaluate(() => { const Q = runQuery(); return JSON.stringify(Q.rows.map(r => [r.k, ...state.vals.map(m => val(Q, m, r.k))])); });

  // 1. parameters: pop the baked value out, same numbers
  await setB({rows: ['month'], vals: ['paid', 'pmpm'], filters: ['f_hw']});
  const baked = await numbers();
  check('a board with a baked filter offers to pop its value out', await p.isVisible('[data-mkparam="p_payer"][data-from="f_hw"]'));
  await p.click('[data-mkparam="p_payer"]');
  let s = await st();
  check('popping it out swaps the filter for Payer = ◆ and adds the parameter, set to the baked value', s.filters.join() === 'pf_payer' && s.links.join() === 'p_payer' && s.params.p_payer === 'HW', s);
  check('the linked filter gives exactly the numbers the baked one did', await numbers() === baked);
  check('the parameter piece is on the board with its value', await p.evaluate(() => document.querySelector('#snapwith .ppiece select').value === 'HW'));
  check('the linked filter shows a filled ◆ socket', await p.evaluate(() => !!document.querySelector('#sh-filters .chip[data-id="pf_payer"] .psock.on')));

  // 2. it plugs into a calculation too, and one pick drives both
  await p.click('[data-lkadd="pm_pmpm_sel"]');
  s = await st();
  check('"plugs into" adds the linked calculation', s.vals.includes('pm_pmpm_sel'), s);
  await p.waitForTimeout(100);
  check('one wire per piece the parameter drives', await p.evaluate(() => document.querySelectorAll('#snapwires path').length) === 2);
  await setB({rows: ['payer'], vals: ['pmpm', 'pm_pmpm_sel'], links: ['p_payer']});
  const pick = v => p.evaluate(v => { const s = document.querySelector('#snapwith select[data-pval]'); s.value = v; s.dispatchEvent(new Event('change', {bubbles: true})); }, v);
  await pick('BB');
  const calc = await p.evaluate(() => { const Q = runQuery(); return Object.fromEntries(Q.rows.map(r => [r.kv[0], [val(Q, 'pmpm', r.k), val(Q, 'pm_pmpm_sel', r.k)]])); });
  check('the linked calculation follows the pick: PMPM for the picked payer, blank for the others', calc.BB && Math.abs(calc.BB[0] - calc.BB[1]) < 1e-9 && calc.HW[1] === null && calc.EC[1] === null, calc);
  const byMonth = await p.evaluate(() => { const sv = {rows: state.rows, vals: state.vals, filters: state.filters}; state.rows = ['month']; state.params = {p_payer: 'HW'};
    state.vals = ['pm_pmpm_sel']; state.filters = []; let Q = runQuery(); const a = Q.rows.map(r => val(Q, 'pm_pmpm_sel', r.k));
    state.vals = ['pmpm']; state.filters = ['f_hw']; Q = runQuery(); const b = Q.rows.map(r => val(Q, 'pmpm', r.k));
    Object.assign(state, sv, {params: {p_payer: 'BB'}}); return {a, b}; });
  check('PMPM, ◆ payer by month is exactly PMPM for the picked payer (numerator and denominator both follow the pick)', byMonth.a.length > 6 && byMonth.a.every((v, i) => v !== null && Math.abs(v - byMonth.b[i]) < 1e-9), byMonth);
  await p.evaluate(() => { state.filters = ['pf_payer']; renderAll(); });
  check('the linked filter follows the pick: only the picked payer is left', await p.evaluate(() => runQuery().rows.map(r => r.kv[0]).join()) === 'BB');
  check('known-bad: a filter with its value baked in does not follow the pick', await p.evaluate(() => { state.filters = ['f_hw']; const r = runQuery().rows.map(r => r.kv[0]).join(); state.filters = ['pf_payer']; renderAll(); return r; }) === 'HW');
  check('the parameter says how much it drives', await p.evaluate(() => /drives 2 pieces/.test(document.querySelector('#snapwith .drv').textContent)));

  // 3. undo, take-out
  await pick('EC');
  await p.click('#undo');
  check('undo puts the previous pick back', (await st()).params.p_payer === 'BB');
  await p.click('[data-unparam="p_payer"]');
  s = await st();
  check('taking the parameter out takes the pieces it drives with it', !s.links.length && !s.filters.includes('pf_payer') && !s.vals.includes('pm_pmpm_sel'), s);
  await p.click('#undo');
  s = await st();
  check('one undo brings the parameter and its pieces back', s.links.join() === 'p_payer' && s.filters.includes('pf_payer') && s.vals.includes('pm_pmpm_sel'), s);
  await setB({rows: ['month'], vals: ['paid']});
  await p.evaluate(() => addToCanvas('pf_payer'));
  s = await st();
  check('adding a linked piece brings its parameter', s.filters.includes('pf_payer') && s.links.join() === 'p_payer', s);

  // 4. pinned sheets follow the same pick
  await p.evaluate(() => { state.dash = []; Object.assign(state, {rows: ['month'], vals: ['paid'], filters: ['pf_payer'], links: ['p_payer'], params: {p_payer: 'HW'}, viz: 'table'}); renderAll(); pin('A'); state.vals = ['mm_any']; renderAll(); pin('B'); switchTab('dash'); });
  const t0 = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile')].map(t => t.textContent));
  check('the dashboard shows the parameter once for its pinned sheets', await p.evaluate(() => document.querySelectorAll('#dashfocus .dashparam select[data-pval]').length === 1 && /drives 2 pinned sheets/.test(document.querySelector('.dashparam').textContent)));
  await p.selectOption('#dashfocus select[data-pval]', 'EC');
  const t1 = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile')].map(t => t.textContent));
  check('one pick on the dashboard changes every pinned sheet that plugs into it', t0.length === 2 && t1.length === 2 && t0[0] !== t1[0] && t0[1] !== t1[1]);
  await p.evaluate(() => switchTab('build'));
  await p.click('[data-unparam="p_payer"]');
  check('a parameter that still drives pinned sheets stays on the board', (await st()).links.join() === 'p_payer');
  await p.evaluate(() => { state.rows = []; state.vals = []; state.filters = []; state.links = []; renderAll(); switchTab('dash'); });
  await p.click('#tiles [data-tedit="0"]');
  check('editing a pinned sheet brings its parameter back with its wires', await p.evaluate(() => state.links.join() === 'p_payer' && !!document.querySelector('#sh-filters .chip[data-id="pf_payer"] .psock.on')));
  await p.evaluate(() => { state.dash = []; switchTab('build'); });
  // review fixes: keyboard focus survives a pick and a drill; picks wait for the replay
  await setB({rows: ['payer'], vals: ['paid'], filters: ['pf_payer'], links: ['p_payer']});
  await p.focus('#snapwith select[data-pval]'); await p.evaluate(() => { const s = document.activeElement; s.value = 'BB'; s.dispatchEvent(new Event('change', {bubbles: true})); });
  check('focus stays on the parameter after a pick', await p.evaluate(() => document.activeElement && document.activeElement.matches('select[data-pval="p_payer"]') && state.params.p_payer === 'BB'));
  await p.focus('[data-drill="plan"]'); await p.keyboard.press('Enter');
  check('a keyboard drill moves focus to the new level', await p.evaluate(() => document.activeElement && document.activeElement.dataset.id === 'plan'));
  await p.evaluate(() => { SNAP.busy = true; LINKS.setParam('p_payer', 'EC'); SNAP.busy = false; });
  check('a pick during the replay is held off', (await st()).params.p_payer === 'BB');

  // 5. replay: the parameter snaps in after the rails, and the board comes back the same
  await setB({rows: ['payer'], vals: ['pmpm', 'pm_pmpm_sel'], filters: ['pf_payer'], links: ['p_payer'], params: {p_payer: 'BB'}});
  const before = await st();
  await p.evaluate(() => { window.__seen = []; const r = renderAll; window.__ra = r; renderAll = function(){ if (SNAP.busy) __seen.push(state.links.length + ':' + state.filters.length); return r.apply(this, arguments); }; SNAP.replay(); });
  await p.waitForFunction(() => !SNAP.busy, null, {timeout: 20000});
  const seen = await p.evaluate(() => { renderAll = window.__ra; return __seen; });
  check('the replay snaps the parameter in as its own step, after the pieces that wait for it', seen.includes('0:1') && seen.includes('1:1') && seen.indexOf('0:1') < seen.indexOf('1:1'), seen);
  check('the replay hands back the same board, parameter included', JSON.stringify(await st()) === JSON.stringify(before), await st());
  check('after the replay the wires are back', await p.evaluate(() => document.querySelectorAll('#snapwires path').length) === 2);

  // 6. hierarchy stacks
  await setB({rows: ['payer'], vals: ['pmpm']});
  const ctl = await p.evaluate(() => [...document.querySelectorAll('#sh-rows .snapctl button[data-drill]')].map(b => b.dataset.drill + (b.classList.contains('locked') ? ':locked' : '')));
  check('Payer offers to drill to both of its declared children', ctl.includes('plan') && ctl.some(x => x.startsWith('settle_rule')), ctl);
  check('a child the view\'s measures can\'t reach is locked (Settlement rule has no member months for PMPM)', ctl.includes('settle_rule:locked') && ctl.includes('plan'), ctl);
  await p.click('[data-drill="settle_rule"]');
  check('drilling to a locked level is refused and leaves the board as it was', (await st()).rows.join() === 'payer' && await p.isVisible('.snappop'));
  await p.keyboard.press('Escape');
  await p.click('[data-drill="plan"]');
  check('drilling down puts the child under its parent', (await st()).rows.join() === 'payer,plan');
  const stk = await p.evaluate(() => { const s = document.querySelector('#sh-rows .snapstack.multi'); return s && {ids: [...s.querySelectorAll('.chip')].map(c => c.dataset.id), dashed: !!s.querySelector('.elbow.proposed'), narrow: (s.querySelector('.narrow') || {}).textContent, prop: !!s.querySelector('.proptag')}; });
  check('the two levels share one stack', stk && stk.ids.join() === 'payer,plan', stk);
  check('a proposed roll-up is drawn dashed and says so', stk && stk.dashed && stk.prop, stk);
  check('the stack shows reach narrowing: Plan reaches 2 of Payer\'s 4 facts', stk && stk.narrow === 'reaches 2 of 4 facts', stk);
  const lv = await p.evaluate(() => ['payer', 'plan'].map(id => [...document.querySelectorAll(`#sh-rows .chip[data-id="${id}"] .teeth .s.reach`)].map(x => x.dataset.f).sort().join() === Object.keys(DIM[id]).sort().join()));
  check('each level keeps its own sockets, read from DIM', lv.every(Boolean), lv);
  await p.click('[data-rollup="plan"]');
  check('roll up takes the deepest level off', (await st()).rows.join() === 'payer');
  await setB({rows: ['month'], vals: ['paid']});
  await p.click('[data-rollto="year"]');
  check('roll up from a lone child replaces it with its parent', (await st()).rows.join() === 'year');
  await setB({rows: ['year', 'month'], vals: ['paid']});
  check('approved roll-ups stack with a solid elbow', await p.evaluate(() => !!document.querySelector('#sh-rows .snapstack.multi .elbow:not(.proposed)')));
  await p.focus('#sh-rows .chip[data-id="month"]'); await p.keyboard.press('Alt+ArrowLeft');
  check('keyboard moves still work inside a stack, and focus stays on the piece', (await st()).rows.join() === 'month,year' && await p.evaluate(() => document.activeElement.dataset.id === 'month'));

  // 7. native fidelity: the tool's own control and drill
  await setB({rows: ['payer'], vals: ['paid'], filters: ['pf_payer'], links: ['p_payer']});
  const nat = await p.evaluate(() => {
    const out = {};
    for (const t of ['tableau', 'powerbi']){ document.querySelector(`#vizbar [data-vztool="${t}"]`).click(); const w = document.getElementById('snapwith');
      out[t] = {on: SNAP.on, stacks: document.querySelectorAll('.snapstack').length, plus: !!document.querySelector('#sh-rows .chip .cdrill'), label: w && !w.hidden ? w.querySelector('h4').textContent : '', wires: document.querySelectorAll('#snapwires path').length}; }
    document.querySelector('#vizbar [data-vztool="advanced"]').click(); return out; });
  check('native Tableau shows a parameter control and + drill, no stacks or wires', !nat.tableau.on && nat.tableau.stacks === 0 && nat.tableau.plus && /^Parameter/.test(nat.tableau.label) && nat.tableau.wires === 0, nat.tableau);
  check('native Power BI shows a slicer on a disconnected table, not a parameter it doesn\'t have', /Slicer on a disconnected table/.test(nat.powerbi.label), nat.powerbi);
  check('the support table marks per-level reach checks as drawn by DERPYBase in both tools', await p.evaluate(() => DViz.native('feature', 'hier_reach', 'tableau').level === 'drawn' && DViz.native('feature', 'hier_reach', 'powerbi').level === 'drawn' && DViz.native('feature', 'param', 'tableau').level === 'native'));
  check('Advanced brings the stacks back', await p.evaluate(() => SNAP.on && document.querySelectorAll('.snapstack').length > 0));

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} link checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
