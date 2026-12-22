// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Pull lines and Member's tall-side drawer (snap/pull.js) in a real browser, on the real draft store:
//  - every suggestion comes from a named source (the dictionary's pairings, declared roll-ups, sheets used together,
//    the share of members carrying an attribute), never from an "avoid with" pairing, and always fits; a planted
//    pairing that wouldn't fit is not suggested (known-bad);
//  - while a piece is held: at most four lines, ghost pieces in the rails they'd land in, gone when it's let go;
//    a piece added without dragging gets them for a moment, and a ghost snaps its piece in;
//  - the drawer's counts are the key set's own index; "only these" narrows members by exactly that many; "by" adds the
//    attribute as a dimension;
//  - nothing of it in native Tableau or Power BI fidelity, and the support table says it's drawn by DERPYBase.
// Run: node test_pull.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(PAGE) + '#build'); await p.waitForFunction(() => window.PULL && window.DViz);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  const setB = o => p.evaluate(o => { PULL.clearPull(); Object.assign(state, {rows: [], vals: [], filters: [], viz: 'table', links: [], keyset: [], dash: []}, o); renderAll(); PULL.clearPull(); }, o);

  // Move Member before opening the drawer, so no earlier drawer action can restore focus for us.
  await setB({rows: ['age_band', 'member_key'], vals: ['mm_any']});
  await p.focus('#sh-rows .chip[data-id="member_key"]');
  await p.keyboard.press('Alt+ArrowLeft');
  check('moving Member with the drawer folded keeps focus on the wrapped chip', await p.evaluate(() =>
    state.rows.join() === 'member_key,age_band' && document.activeElement.matches('#sh-rows .snaptallwrap .chip[data-id="member_key"]')));

  // 1. sources
  await setB({});
  const src = await p.evaluate(() => {
    const avoid = new Set(PAIRS.filter(r => r.kind==='avoid_with').flatMap(r => [r.from + '>' + r.to, r.to + '>' + r.from]));
    const bad = [], unexplained = [], unfit = [];
    for (const id of Object.keys(FB)){ if (!(MEAS[id] || DIM[id] || FILT[id])) continue;
      for (const a of PULL.assoc(id)){ if (avoid.has(id + '>' + a.id)) bad.push(id + '>' + a.id); if (!a.why.length || !a.why.every(w => /^(needs it|use with|rolls up to|drills to|together in \d+ sheets?|on \d+% of members|PMPM spreads [\d.]+× across it)$/.test(w))) unexplained.push(id + '>' + a.id + ':' + a.why);
        const k1 = SNAP.kindOf(id), k2 = SNAP.kindOf(a.id); if ((k1==='dim' && k2==='meas' && !dimOK(id, a.id)) || (k1==='meas' && k2==='dim' && !dimOK(a.id, id))) unfit.push(id + '>' + a.id); } }
    return {bad, unexplained, unfit, pmpm: PULL.assoc('pmpm').map(a => a.id + ':' + a.why[0])};
  });
  check('no suggestion ever comes from an "avoid with" pairing', src.bad.length === 0, src.bad);
  check('every suggestion names its source', src.unexplained.length === 0, src.unexplained);
  check('no suggestion pairs a measure and a dimension that can\'t sit together', src.unfit.length === 0, src.unfit);
  check('PMPM pulls Month first, because the dictionary says it needs a period', src.pmpm[0] === 'month:needs it', src.pmpm);
  check('known-bad: a planted pairing that wouldn\'t fit is not suggested', await p.evaluate(() => { PAIRS.push({from: 'mm_any', kind: 'needs', to: 'dx', reason: 'planted'}); const s = PULL.assoc('mm_any').some(a => a.id==='dx'); PAIRS.pop(); return !s; }));
  check('sheets teach it: a pinned sheet makes its pieces partners', await p.evaluate(() => { state.dash = [{rows: ['bill_kind'], vals: ['allowed'], filters: []}]; const s = PULL.assoc('allowed').find(a => a.id==='bill_kind'); state.dash = []; return !!s && s.why.includes('together in 1 sheet'); }));
  const mem = await p.evaluate(() => { const SP = PULL.memberSpread(), A = PULL.attrShare(); return PULL.assoc('member_key').map(a => { const w = a.why.find(x => /PMPM spreads|members$/.test(x)); const want = SP[a.id] && SP[a.id].x >= 1.2 ? `PMPM spreads ${SP[a.id].x.toFixed(1)}× across it` : A[a.id] && A[a.id].share < .9 ? `on ${Math.round(100 * A[a.id].share)}% of members` : null; return {id: a.id, w, want, all: a.why}; }); });
  check('Member pulls the attributes that tell members apart, by PMPM spread from the data', mem.length > 0 && mem.filter(m => m.w).length > 0 && mem.every(m => !m.w || m.w === m.want), mem);
  check('coverage near 100% is never offered as a reason', mem.every(m => !m.all.some(w => /on (9\d|100)% of members/.test(w))), mem);

  // 2. while a piece is held
  await setB({rows: ['payer'], vals: ['mm_any']});
  const drag = await p.evaluate(async () => {
    const src = document.querySelector('#tree .obj[data-id="pmpm"]') || (state.q = '', renderTree(), document.querySelector('#tree .obj[data-id="pmpm"]'));
    const dt = new DataTransfer(); src.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: dt}));
    await new Promise(r => setTimeout(r, 30));
    const t = document.querySelector('#sh-vals'), r = t.getBoundingClientRect();
    t.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, clientX: r.left + 300, clientY: r.top + 10, dataTransfer: dt}));
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const out = {lines: document.querySelectorAll('#snappull .pl').length, ghosts: [...document.querySelectorAll('.snapghost')].map(g => [g.dataset.pullAdd, g.closest('.shelf').dataset.shelf, g.querySelector('.why').textContent]), pulled: [...document.querySelectorAll('.chip.pulled')].map(c => c.dataset.id)};
    src.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt}));
    await new Promise(r => setTimeout(r, 30));
    out.after = {lines: document.querySelectorAll('#snappull .pl').length, ghosts: document.querySelectorAll('.snapghost').length};
    return out; });
  check('a held piece draws at most four lines, one per partner', drag.lines >= 1 && drag.lines <= 4 && drag.lines === drag.ghosts.length + drag.pulled.length, drag);
  check('ghost pieces sit in the rail each partner would land in', drag.ghosts.every(([id, sh]) => ({month: 'rows', payer: 'rows', f_mature: 'filters', mm_any: 'vals'})[id] ? ({month: 'rows', payer: 'rows', f_mature: 'filters', mm_any: 'vals'})[id] === sh : true) && drag.ghosts.some(g => g[0] === 'month' && g[2] === 'needs it'), drag.ghosts);
  check('a partner already on the board is lit instead of ghosted', drag.pulled.includes('payer') || drag.pulled.includes('mm_any'), drag.pulled);
  check('letting go without a drop clears the lines', drag.after.lines === 0 && drag.after.ghosts === 0, drag.after);
  await setB({rows: [], vals: ['paid']});
  await p.evaluate(() => addToCanvas('pmpm'));
  // the lines are drawn on the next animation frame: wait for them rather than a fixed 150 ms (a busy box drew them
  // at 540-1037 ms, BEAST 12-15); on a timeout the check below reports what was there
  await p.waitForFunction(() => PULL.on === 'pmpm' && document.querySelectorAll('#snappull .pl').length > 0 && document.querySelector('.snapghost[data-pull-add="month"]'), null, {timeout: 8000}).catch(() => null);
  const after = await p.evaluate(() => ({on: PULL.on, ghosts: [...document.querySelectorAll('.snapghost')].map(g => g.dataset.pullAdd), lines: document.querySelectorAll('#snappull .pl').length}));
  check('a piece added without a drag gets its lines for a moment', after.on === 'pmpm' && after.lines > 0 && after.ghosts.includes('month'), after);
  await p.click('.snapghost[data-pull-add="month"]');
  check('a ghost piece snaps its partner in', await p.evaluate(() => state.rows.includes('month')));
  await p.waitForTimeout(3600); await p.mouse.move(5, 5); await p.waitForTimeout(2600);
  check('the lines fade on their own', await p.evaluate(() => !document.querySelectorAll('#snappull .pl').length && !document.querySelectorAll('.snapghost').length));

  // review fixes: cancelled drags, re-holds, board-level avoid, keyboard
  await setB({rows: ['month'], vals: ['pmpm']});
  const cancel = await p.evaluate(async () => { const c = document.querySelector('#sh-vals .chip[data-id="pmpm"]'), dt = new DataTransfer();
    c.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: dt})); await new Promise(r => setTimeout(r, 20));
    c.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt})); await new Promise(r => setTimeout(r, 150));
    return {on: PULL.on, lines: document.querySelectorAll('#snappull .pl').length}; });
  check('a cancelled drag of a board piece leaves no lines behind', !cancel.on && !cancel.lines, cancel);
  check('a held piece that won\'t fit draws no lines toward partners', await p.evaluate(async () => { state.q = ''; renderTree(); const o = document.querySelector('#tree .obj[data-id="provider"]'); if (!o) return 'no row'; const dt = new DataTransfer(); o.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: dt})); await new Promise(r => setTimeout(r, 30)); const n = document.querySelectorAll('#snappull .pl').length; o.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt})); return n === 0; }) === true);
  check('nothing on the board can be pulled toward its own "avoid with"', await p.evaluate(() => { PAIRS.push({from: 'pmpm', kind: 'avoid_with', to: 'payer', reason: 'planted'}); const s = PULL.assoc('month').some(a => a.id==='payer'); PAIRS.pop(); return !s && PULL.assoc('month').some(a => a.id==='payer'); }));
  await p.evaluate(() => { PULL.afterSnap('pmpm'); });
  const rehold = await p.evaluate(async () => { const c = document.querySelector('#sh-vals .chip[data-id="pmpm"]'), dt = new DataTransfer(); c.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: dt})); await new Promise(r => setTimeout(r, 3500)); const n = document.querySelectorAll('#snappull .pl').length; c.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt})); return n; });
  check('picking a piece up again keeps its lines while held (an old timer doesn\'t clear them)', rehold > 0, rehold);
  await p.focus('#sh-vals .chip[data-id="pmpm"]'); await p.keyboard.press('p');
  check('P on a focused piece shows its lines, and Tab reaches a ghost', await p.evaluate(() => PULL.on === 'pmpm' && !!document.querySelector('.snapghost')) && (await (async () => { for (let i = 0; i < 12; i++){ await p.keyboard.press('Tab'); if (await p.evaluate(() => !!(document.activeElement && document.activeElement.closest('.snapghost')))) return true; } return false; })()));
  await p.waitForTimeout(3600);
  check('a ghost with keyboard focus is not pulled out from under it', await p.evaluate(() => !!(document.activeElement && document.activeElement.closest('.snapghost'))));
  await p.evaluate(() => PULL.clearPull());
  await setB({rows: ['month'], vals: ['paid']}); await p.evaluate(() => addToCanvas('pmpm')); await p.evaluate(() => PULL.clearPull());
  await p.click('#undo'); await p.click('#redo'); await p.waitForTimeout(100);
  check('undo and redo don\'t throw pull lines', await p.evaluate(() => !document.querySelectorAll('#snappull .pl').length));

  // 3. Member's drawer
  await setB({rows: ['member_key'], vals: ['mm_any']});
  check('Member offers its attributes, folded until asked', await p.evaluate(() => !!document.querySelector('[data-talltoggle]') && !document.querySelector('.snaptall .talls')));
  await p.focus('[data-talltoggle]'); await p.keyboard.press('Enter');
  check('opening the drawer keeps keyboard focus on its button', await p.evaluate(() => document.activeElement && document.activeElement.matches('[data-talltoggle]') && !!document.querySelector('.snaptall .talls')));
  const groups = await p.evaluate(() => [...document.querySelectorAll('.snaptall .tg')].map(g => g.textContent));
  check('attributes are grouped by where each is recorded', groups.join('|') === 'Recorded on member months|Recorded on claims|Derived|Holds', groups);
  check('declared roll-ups nest one level deeper (Plan under Payer, Billing provider under Specialty)', await p.evaluate(() => { const d = a => getComputedStyle(document.querySelector(`.tattr[data-attr="${a}"]`)).getPropertyValue('--d').trim(); return d('plan') === '1' && d('provider') === '1' && d('payer') === '0'; }));
  await p.click('[data-tallopen="age_band"]');
  const vals = await p.evaluate(() => { const {idx} = keyIndex(); return [...document.querySelectorAll('.snaptall .tval')].map(v => { const t = v.querySelector('span').textContent, c = +v.querySelector('.tc').textContent.split(' ')[0]; return [t, c, (idx.age_band[t] || new Set()).size]; }); });
  check('each value\'s member count is the key set\'s own index', vals.length > 0 && vals.every(([, c, want]) => c === want), vals);
  const v0 = vals[0];
  await p.click(`.snaptall [data-tallonly="age_band"][data-v="${v0[0]}"]`);
  check('"only these" adds one key-set term and narrows to exactly that many members', await p.evaluate(v => state.keyset.length === 1 && state.keyset[0].attr === 'age_band' && state.keyset[0].value === v[0] && evalKeyset().size === v[2], v0));
  const v1 = vals[1];
  await p.click(`.snaptall [data-tallonly="age_band"][data-v="${v1[0]}"]`);
  check('a second value of the same attribute widens (OR), not intersects', await p.evaluate(v => state.keyset[1].op === 'OR' && evalKeyset().size === v[0][2] + v[1][2], [v0, v1]));
  await p.focus('.snaptall [data-tallby="age_band"]'); await p.keyboard.press('Enter');
  check('"by" puts the attribute on the board as a dimension, and focus follows it', await p.evaluate(() => state.rows.includes('age_band') && document.activeElement && document.activeElement.dataset.id === 'age_band'));
  await p.focus('#sh-rows .chip[data-id="age_band"]'); await p.keyboard.press('Alt+ArrowLeft');
  check('Alt+arrow next to the drawer keeps focus on the piece', await p.evaluate(() => state.rows.join() === 'age_band,member_key' && document.activeElement && document.activeElement.dataset.id === 'age_band'));
  await p.focus('#sh-rows .chip[data-id="member_key"]'); await p.keyboard.press('Alt+ArrowLeft');
  check('Alt+arrow on Member itself keeps focus', await p.evaluate(() => state.rows.join() === 'member_key,age_band' && document.activeElement && document.activeElement.dataset.id === 'member_key'));
  check('an attribute that can\'t sit with the measures says why instead of offering "by"', await p.evaluate(() => { const l = document.querySelector('.tattr[data-attr="dx"] .tlock'); return !!l && /don.t record a diagnosis|diagnosis/i.test(l.title) && !document.querySelector('[data-tallby="dx"]'); }));

  // 4. native fidelity, replay
  const nat = await p.evaluate(() => { document.querySelector('#vizbar [data-vztool="powerbi"]').click(); const r = {tall: document.querySelectorAll('.snaptall').length, ghosts: document.querySelectorAll('.snapghost').length}; PULL.showPull('pmpm', {x: 10, y: 10}); r.lines = document.querySelectorAll('#snappull .pl').length; document.querySelector('#vizbar [data-vztool="advanced"]').click(); return r; });
  check('native fidelity shows neither the drawer nor pull lines', nat.tall === 0 && nat.ghosts === 0 && nat.lines === 0, nat);
  check('the support table marks both as drawn by DERPYBase', await p.evaluate(() => ['pull', 'tall_attrs'].every(f => ['tableau', 'powerbi'].every(t => DViz.native('feature', f, t).level === 'drawn'))));
  await setB({rows: ['payer'], vals: ['pmpm']});
  const pre = await p.evaluate(() => ({on: SNAP.on, busy: SNAP.busy, tool: toolOf(state.vz)}));
  await p.evaluate(() => { SNAP.replay(); }); await p.waitForTimeout(900);
  const rp = await p.evaluate(() => { PULL.showPull('pmpm', {x: 10, y: 10}); return {busy: SNAP.busy, on: PULL.on, lines: document.querySelectorAll('#snappull .pl').length}; });
  check('no pull lines while the replay builds', rp.busy && !rp.lines, [rp, pre]);
  await p.waitForFunction(() => !SNAP.busy, null, {timeout: 20000});

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} pull checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
