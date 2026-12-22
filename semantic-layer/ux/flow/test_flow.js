// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The Flows tab in a real browser, on the built studio.html and the real draft store. Every check has a known-bad case
// it must reject:
//  - each snap of a field draws the mode the grammar says, and the drawing is the rows (bands = the core's links,
//    a return flows into the "back to" copy, the alluvial's 1st column holds every member);
//  - a pick in the flow is the dashboard's cross-filter: the linked charts give exactly what Build gives with the same
//    key-set term, and exactly the sums over the store rows for those members (known-bad: the unfiltered sums);
//  - a pick anywhere else filters the flow to the same members; a flow pinned to the dashboard cross-filters both ways;
//    the dashboard's slicers reach it, or it says it can't use one;
//  - node edits (drag to merge, undo, rename, hide, move a value) change the drawing and the pick's meaning;
//  - refusals leave the board as it was; dots sit at the node of each member's latest claim; keyboard and Esc work.
// Run: node test_flow.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond){ failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 900}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.emulateMedia({reducedMotion: 'reduce'});   // morphs finish at once, so the DOM can be read right away
  await p.goto('file://' + path.resolve(PAGE) + '#flows'); await p.waitForFunction(() => window.FLOWS && window.FlowCore && document.querySelector('.fl-mode'));
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  const mode = m => p.evaluate(m => { document.querySelector(`[data-flmode="${m}"]`).click(); return FLOWS.last.mode; }, m);

  // ---------------------------------------------------------------- the grammar
  check('tab opens on a Sankey (nodes + links + weight)', await p.evaluate(() => FLOWS.last.mode) === 'sankey');
  const nodeCount = () => p.locator('.fl-rowlist > li').count();
  const initial = await nodeCount();
  await p.click('[data-flpair]');
  check('preview has two visits and leaves nodes alone', await p.locator('.fl-pair li').count() === 2 && await nodeCount() === initial);
  await p.selectOption('[data-flinto]', 'office');
  check('changing target cancels pending merge', await p.locator('[data-flmerge]').isHidden());
  await p.click('[data-flpair]');
  check('refuse self merge', await p.locator('.fl-pair [role=status]').innerText() === 'Choose two different nodes.');
  await p.selectOption('[data-flinto]', 'ed');
  await p.click('[data-flpair]');
  await p.click('[data-flkeep]');
  check('keep original nodes', await nodeCount() === initial);
  await p.press('[data-flpair]', 'Enter');
  await p.keyboard.press('Escape');
  check('Escape cancels preview and returns focus', await p.locator('[data-flmerge]').isHidden() && await p.evaluate(() => document.activeElement.matches('[data-flpair]')));
  await p.keyboard.press('Enter');
  await p.keyboard.press('Tab');
  check('Tab reaches Keep separate outside live region', await p.evaluate(() => document.activeElement.matches('[data-flkeep]') && !document.activeElement.closest('[role=status]')));
  await p.keyboard.press('Tab');
  await p.keyboard.press('Enter');
  check('confirmed keyboard merge', await nodeCount() === initial - 1);
  await p.keyboard.press('Enter');
  check('Undo returns focus to preview', await p.evaluate(() => document.activeElement.matches('[data-flpair]')));
  check('undo restores nodes', await nodeCount() === initial);
  const pickNode = async id => {
    await p.evaluate(id => DASH.focusMembers('care_node', 'bill_kind|' + id, {label: id, src: 'elsewhere'}), id);
    await mode('sankey');
  };
  await pickNode('ed');
  await p.click('[data-flpreview]');
  check('shortcut focuses source', await p.evaluate(() => document.activeElement.matches('[data-flfrom]')));
  await p.selectOption('[data-flfrom]', 'ed');
  await p.selectOption('[data-flinto]', 'office');
  await mode('map');
  check('mode switch preserves choice', await p.inputValue('[data-flfrom]') === 'ed');
  await p.click('[data-flpair]');
  const impact = () => p.locator('.fl-pair [role=status]').innerText();
  const counts = () => p.evaluate(() => [FLOWS.last.members, FLOWS.last.moves].join('/'));
  check('preview warns of lost pick without clearing it', /40 moves.*clears the flow filter.*26 → 152/s.test(await impact()) && await counts() === '26/42', await impact());
  await p.click('[data-flmerge]');
  check('post-merge counts match warning', await counts() === '152/43');
  await p.keyboard.press('Enter');
  check('undo restores external pick', await counts() === '26/42' && await p.evaluate(() => state.dashFocus.label === 'ed'));
  await pickNode('office');
  await p.selectOption('[data-flfrom]', 'ed');
  await p.selectOption('[data-flinto]', 'office');
  await p.click('[data-flpair]');
  check('destination pick can expand', /results change/.test(await impact()), await impact());
  await p.click('[data-flmerge]');
  await pickNode('inpt');
  await p.locator('[data-flundo]').first().click();
  check('new pick survives undo', await p.evaluate(() => state.dashFocus.value === 'bill_kind|inpt'));
  await p.evaluate(() => FLOWS.clear());
  const flowPick = id => p.evaluate(id => FLOWS.pick('care_node', 'bill_kind|' + id), id);
  const linkedCount = () => p.evaluate(() => atomSet(state.dashFocus).size);
  await flowPick('obs');
  await p.selectOption('[data-flfrom]', 'ed');
  await p.selectOption('[data-flinto]', 'obs');
  await p.click('[data-flpair]');
  check('linked destination expands independently of flow', /Linked chart filter.*1 → 27 members/.test(await impact()) && await linkedCount() === 1, await impact());
  await p.evaluate(() => document.activeElement.blur());
  await p.keyboard.press('Escape');
  check('body Escape keeps pick and cancels decision', await p.locator('[data-flmerge]').isHidden() && await linkedCount() === 1);
  await p.click('[data-flpair]');
  await p.click('[data-flmerge]');
  check('linked count matches forecast', await linkedCount() === 27);
  await p.click('.fl-legend [data-flundo]');
  check('legend Undo stays near chart', await p.evaluate(() => document.activeElement.closest('.fl-legend') && document.querySelector('.fl-canvas').getBoundingClientRect().bottom > 0));
  check('linked Undo restores pick', await linkedCount() === 1);
  await flowPick('ed');
  await p.selectOption('[data-flfrom]', 'ed');
  await p.selectOption('[data-flinto]', 'obs');
  await p.click('[data-flpair]');
  check('clear forecasts no universal chart count', /clears the flow filter.*own slicers/s.test(await impact()) && !(await impact()).includes('→ 152 members'), await impact());
  // The cost chart includes coverage even for members with no non-void claim.
  const coverage = selected => p.evaluate(selected => {
    const ed = new Set(factRows('claim_event').filter(r => r.status !== 'void' &&
      ['ED', 'ED-PROF'].includes(r.bill_kind)).map(r => r.member_key));
    const expected = new Map();
    for (const r of factRows('member_month')) {
      if (selected && !ed.has(r.member_key)) continue;
      expected.set(r.age_band, (expected.get(r.age_band) || 0) + r.mm_any);
    }
    DASH.lastQ = null;
    tileBody(Object.assign(specOf(), {id: 'flk-age', rows: ['age_band'], vals: ['pmpm'], filters: [], keyset: [], viz: 'bars'}));
    const q = DASH.lastQ;
    let total = 0;
    for (const r of q.rows) {
      const months = ratioAB(q, 'pmpm', r.k)[1] || 0;
      if (months !== (expected.get(r.kv[0]) || 0)) return -1;
      expected.delete(r.kv[0]);
      total += months;
    }
    return expected.size ? -1 : total;
  }, selected);
  check('preview preserves Emergency coverage by age', await coverage(true) === 432);
  await p.click('[data-flmerge]');
  check('clear restores all coverage by age', await coverage(false) === 2646 && await p.evaluate(() => !state.dashFocus));
  await p.click('.fl-legend [data-flundo]');
  check('Undo restores Emergency coverage by age', await coverage(true) === 432 && await linkedCount() === 26);
  await p.evaluate(() => FLOWS.clear());
  await p.fill('li[data-row="outpt"] .fl-name', 'Office');
  await p.press('li[data-row="outpt"] .fl-name', 'Enter');
  await p.click('[data-flhide="outpt"]');
  await p.selectOption('[data-flfrom]', 'office');
  await p.selectOption('[data-flinto]', 'ed');
  await p.click('[data-flpair]');
  check('hidden duplicate does not qualify preview label', (await impact()).includes('at Office?'), await impact());
  await p.click('.fl-rows [data-flundo]');
  await p.click('.fl-rows [data-flundo]');
  await p.locator('[data-flmovers="1"]').first().click();
  await p.selectOption('[data-flfrom]', 'office');
  await p.selectOption('[data-flinto]', 'ed');
  await p.click('[data-flpair]');
  check('movers preview counts newly hidden members', /41 → 18.*23 leave/.test(await impact()), await impact());
  await p.locator('[data-flmovers="0"]').first().click();
  for (const m of ['map', 'bubbles', 'network', 'sankey', 'alluvial', 'dots']) check(`mode chip ${m} draws ${m}`, await mode(m) === m);
  const drawn = await p.evaluate(() => { const svg = document.querySelector('.fl-canvas svg'); return {cls: svg.getAttribute('class'), nodes: svg.querySelectorAll('rect.fl-node').length}; });
  check('dots: a soft node per visible node', drawn.cls.includes('fl-dots') && drawn.nodes === 6, drawn);
  // snapping one field at a time through the board walks the grammar
  const walk = await p.evaluate(() => { const B = document.querySelector('.fl-board'), out = [];
    const tray = id => B.querySelector(`.skit-tray .chip[data-id="${id}"]`);
    FLOWS_set({nodes: ['n_setting']}); out.push(FLOWS.last.mode);
    tray('w_members').click(); out.push(FLOWS.last.mode);
    tray('l_next').click(); out.push(FLOWS.last.mode);
    tray('o_visit').click(); out.push(FLOWS.last.mode);
    return out;
    function FLOWS_set(st){ document.querySelector('[data-flmode="map"]').click(); } });
  check('snapping weight, links, order walks map → bubbles → sankey → alluvial', JSON.stringify(walk) === JSON.stringify(['map', 'bubbles', 'sankey', 'alluvial']), walk);

  // ---------------------------------------------------------------- the drawing is the rows
  await mode('sankey');
  const sk = await p.evaluate(() => { const ctx = FLOWS.compute(FLOWS.board, 'flows'); const keys = Object.keys(ctx.G.links).sort();
    const bands = [...document.querySelectorAll('.fl-canvas path.fl-link')].map(x => x.dataset.cfv.split('|')[1]).sort();
    const ghosts = [...document.querySelectorAll('.fl-canvas rect.fl-node.ghost')].map(x => x.dataset.cfv.split('|')[1]);
    const backTargets = [...new Set([...document.querySelectorAll('.fl-canvas path.fl-link.back')].map(x => x.dataset.cfv.split('>')[1]))].sort();
    return {keys, bands, ghosts: ghosts.sort(), backTargets, back: document.querySelectorAll('.fl-canvas path.fl-link.back').length}; });
  check('Sankey: one band per move in the rows', JSON.stringify(sk.keys) === JSON.stringify(sk.bands), sk);
  check('Sankey: returns flow into a "back to" copy of exactly their targets', sk.back > 0 && JSON.stringify(sk.ghosts) === JSON.stringify(sk.backTargets), sk);
  const widths = await p.evaluate(() => { const L = FLOWS.layout(FLOWS.compute(FLOWS.board, 'flows'), 900, 500); const a = L.links.find(l => l.a === 'office' && l.b === 'ed'), c = L.links.find(l => l.a === 'inpt' && l.b === 'snf');
    return {r: (a.w0 * 2) / (c.w0 * 2), want: a.data.w / c.data.w}; });
  check('Sankey: band widths are proportional to the weight', Math.abs(widths.r - widths.want) < 1e-6, widths);
  await mode('alluvial');
  const al = await p.evaluate(() => { const ctx = FLOWS.compute(FLOWS.board, 'flows'); const first = [...document.querySelectorAll('.fl-canvas rect.fl-node')].filter(r => r.dataset.key.endsWith('@0'));
    return {cols: ctx.S.K, heads: document.querySelectorAll('.fl-canvas .fl-head').length, firstSum: Object.values(ctx.S.cols[0]).reduce((s, x) => s + x.w, 0), members: Object.keys(ctx.V.byMember).length, firstRects: first.length, firstNodes: Object.keys(ctx.S.cols[0]).length}; });
  check('alluvial: a column per step, 1st column = every member', al.heads === al.cols && al.firstSum === al.members && al.firstRects === al.firstNodes, al);
  const movers = await p.evaluate(() => { document.querySelector('.fl-note [data-flmovers="1"]').click(); const a = FLOWS.last.members; const ctx = FLOWS.compute(FLOWS.board, 'flows');
    const ok = Object.values(ctx.V.byMember).every(vs => vs.length > 1); document.querySelector('[data-flmovers="0"]').click(); return {a, b: FLOWS.last.members, ok}; });
  check('only members who moved: drops one-visit members, Everyone restores them', movers.ok && movers.a < movers.b && movers.b === 152, movers);

  // the core, recomputed in the page by a different route (straight from the claim rows)
  const indep = await p.evaluate(() => {
    const rows = factRows('claim_event'), live = rows.filter(r => r.status !== 'void' && r.member_key), node = {OFFICE: 'office', OUTPT: 'outpt', ED: 'ed', 'ED-PROF': 'ed', OBS: 'obs', INPT: 'inpt', 'INPT-PROF': 'inpt', SNF: 'snf', 'SNF-PROF': 'snf'};
    const seq = {}; live.slice().sort((a, b) => a.svc < b.svc ? -1 : a.svc > b.svc ? 1 : String(a.chain).localeCompare(String(b.chain))).forEach(r => (seq[r.member_key] = seq[r.member_key] || []).push([node[r.bill_kind], r.svc]));
    const runs = Object.fromEntries(Object.entries(seq).map(([m, s]) => [m, s.filter((x, i) => !i || s[i - 1][0] !== x[0])]));
    const onMove = new Set(Object.entries(runs).filter(([m, r]) => r.some((x, i) => i && r[i - 1][0] === 'inpt' && x[0] === 'office')).map(([m]) => m));
    const atEd = new Set(live.filter(r => node[r.bill_kind] === 'ed').map(r => r.member_key));
    const ctx = FLOWS.compute({nodes: ['n_setting'], links: ['l_next'], weight: ['w_members']}, 'indep');
    const T = FlowCore.t('2024-10-01'), latest = {}; for (const [m, s] of Object.entries(seq)){ const past = s.filter(x => FlowCore.t(x[1]) <= T); if (past.length) latest[m] = past[past.length - 1][0]; }
    const lastCount = {}; Object.values(latest).forEach(n => lastCount[n] = (lastCount[n] || 0) + 1);
    return {claims: ctx.V.claims, live: live.length, edW: ctx.G.nodes.ed.w, atEd: atEd.size, moveSet: atomSet({attr: 'care_path', value: 'bill_kind|inpt>office'}).size, onMove: onMove.size, lastCount}; });
  check('page: a void claim is never a visit', indep.claims === indep.live, indep);
  check('page: Members at a node = distinct members with a claim there', indep.edW === indep.atEd, indep);
  check('page: a band pick = members whose next visit after a hospital stay was the office (other ways into Office don’t count)', indep.moveSet === indep.onMove, indep);
  // ---------------------------------------------------------------- a pick is the dashboard's cross-filter
  await mode('network');
  await p.click('.fl-canvas rect[data-node="ed"]');
  const pick = await p.evaluate(() => state.dashFocus);
  check('clicking a node picks it as a key-set term', pick && pick.attr === 'care_node' && pick.value === 'bill_kind|ed' && pick.src === 'flows', pick);
  const lk = await p.evaluate(() => {
    // the linked "Paid by payer" chart, against Build with the same key-set term, against the store rows
    const spec = Object.assign(specOf(), {rows: ['payer'], vals: ['paid'], filters: [], viz: 'table', keyset: [], id: 'flk-payer'});
    DASH.lastQ = null; tileBody(spec); const TQ = DASH.lastQ || {rows: []}, got = Object.fromEntries(TQ.rows.map(r => [r.kv[0], val(TQ, 'paid', r.k)]));
    const save = specOf(), pv = state.preview, F = state.dashFocus; state.dashFocus = null;
    Object.assign(state, {rows: ['payer'], vals: ['paid'], filters: [], keyset: [{op: 'AND', attr: 'care_node', value: 'bill_kind|ed'}], preview: 'live'});
    const Q = runQuery(), build = Object.fromEntries(Q.rows.map(r => [r.kv[0], val(Q, 'paid', r.k)])); Object.assign(state, save); state.preview = pv; state.dashFocus = F;
    const ms = new Set(), rows = factRows('claim_event'); rows.forEach(r => { if (r.status !== 'void' && (r.bill_kind === 'ED' || r.bill_kind === 'ED-PROF')) ms.add(r.member_key); });
    const store = {}; rows.forEach(r => { if (ms.has(r.member_key)) store[r.payer] = (store[r.payer] || 0) + r.paid; });
    const all = {}; rows.forEach(r => { all[r.payer] = (all[r.payer] || 0) + r.paid; });
    return {got, build, store, all, members: ms.size, set: atomSet({attr: 'care_node', value: 'bill_kind|ed'}).size}; });
  check('a node pick = members who visited it (key set)', lk.set === lk.members && lk.members > 0, lk);
  check('linked chart = Build with the same key-set term', JSON.stringify(lk.got) === JSON.stringify(lk.build), lk);
  check('linked chart = sums over the store rows for those members', Object.keys(lk.store).every(k => Math.abs((lk.got[k] || 0) - lk.store[k]) < 1) && Object.keys(lk.got).length === Object.keys(lk.store).length, lk);
  check('known-bad: the unfiltered sums differ', JSON.stringify(lk.got) !== JSON.stringify(lk.all));
  const lit = await p.evaluate(() => ({lit: document.querySelectorAll('.fl-canvas .fl-lit').length, dim: document.querySelectorAll('.fl-canvas .fl-dim').length, note: document.querySelector('.fl-note').textContent}));
  check('the flow highlights its own pick and isn’t filtered by it', lit.lit > 0 && lit.dim > 0 && /highlights it/.test(lit.note), lit);
  check('the pick is announced', /Flow node = Emergency/.test(await p.evaluate(() => FLOWS.said)));
  // Ctrl-click adds (OR); clicking the only pick again clears
  await p.click('.fl-canvas rect[data-node="inpt"]', {modifiers: ['Control']});
  const or = await p.evaluate(() => ({v: state.dashFocus.values, n: atomSet({attr: 'care_node', value: 'bill_kind|ed'}).size + atomSet({attr: 'care_node', value: 'bill_kind|inpt'}).size}));
  check('Ctrl-click adds a second node (OR)', JSON.stringify(or.v) === JSON.stringify(['bill_kind|ed', 'bill_kind|inpt']), or);
  await p.keyboard.press('Escape');
  check('Esc clears the cross-filter', await p.evaluate(() => state.dashFocus) === null);
  // a band pick: members who made that move
  const band = await p.evaluate(() => { const el = document.querySelector('.fl-canvas path.fl-link[data-cfv="bill_kind|office>ed"]'); el.dispatchEvent(new MouseEvent('click', {bubbles: true})); const F = state.dashFocus; const s = atomSet({attr: F.attr, value: F.value}).size; const ctx = FLOWS.compute(FLOWS.board, 'other'); return {F, s, want: ctx.G.links['office>ed'].members}; });
  check('a band pick = members who made that move', band.F.attr === 'care_path' && band.s === band.want, band);
  await p.evaluate(() => FLOWS.clear());

  // a pick elsewhere filters the flow: a payer bar in the linked strip
  const back = await p.evaluate(() => { const bar = document.querySelector('.fl-ltile[data-flk="flk-payer"] [data-cfd="payer"][data-cfv="HW"]'); if (!bar) return null; bar.dispatchEvent(new MouseEvent('click', {bubbles: true}));
    // row-level, like a bar on the dashboard: the flow keeps the Heronwood claims (known-bad: every claim of members who ever had Heronwood)
    const ctx = FLOWS.compute(FLOWS.board, 'flows'), hwRows = factRows('claim_event').filter(r => r.status !== 'void' && r.member_key && r.payer === 'HW');
    const r = {F: state.dashFocus, members: Object.keys(ctx.V.byMember).sort(), want: [...new Set(hwRows.map(r => r.member_key))].sort(), claims: ctx.V.claims, wantClaims: hwRows.length,
      onlyHW: Object.values(ctx.V.byMember).flat().every(v => v.payer === 'HW'), note: document.querySelector('.fl-note').textContent, src: !!document.querySelector('.fl-ltile.dsl-src')}; FLOWS.clear(); return r; });
  check('a linked bar exists to click', !!back);
  // a member set put on the dashboard by another caller (DASH.focusMembers) filters the flow to exactly those members
  const ms = await p.evaluate(() => { DASH.focusMembers('care_node', 'bill_kind|ed', {label: 'members who went to Emergency', src: 'elsewhere'});
    const got = Object.keys(FLOWS.compute(FLOWS.board, 'flows').V.byMember).sort(), want = [...FLOWS.memberSet('care_node', 'bill_kind|ed')].sort(); state.dashFocus = null; return {got, want}; });
  check('a member set from DASH.focusMembers filters the flow to exactly those members', ms.got.length > 0 && ms.got.length < 152 && JSON.stringify(ms.got) === JSON.stringify(ms.want), {g: ms.got.length, w: ms.want.length});
  check('a payer bar filters the flow to exactly that payer’s claims (row-level, as on the dashboard)', back && JSON.stringify(back.members) === JSON.stringify(back.want) && back.claims === back.wantClaims && back.onlyHW && back.members.length < 152, back && {n: back.members.length, w: back.want.length, c: back.claims, wc: back.wantClaims});
  check('the source chart highlights, the note says the flow is filtered', back && back.src && /this flow, the linked charts/.test(back.note), back && back.note);

  // ---------------------------------------------------------------- pinned to the dashboard
  await mode('sankey');
  const dash = await p.evaluate(() => { const spec = FLOWS.pin(); switchTab('dash'); const i = state.dash.indexOf(spec), el = document.querySelector(`#tiles .tile[data-ti="${i}"]`);
    return {i, id: spec.id, svg: !!el.querySelector('.fl-tilebox svg'), bands: el.querySelectorAll('path.fl-link').length}; });
  check('pin puts the flow on the dashboard as a tile', dash.svg && dash.bands > 0, dash);
  const fmeta = await p.evaluate(i => document.querySelector(`#tiles .tile[data-ti="${i}"] .meta`).textContent, dash.i);
  check('the pinned flow names its export level in words for both tools, never "undefined"', /Power BI: (needs an add-on visual|drawn only by DERPYBase|direct equivalent)/.test(fmeta) && !/undefined/.test(fmeta), fmeta);
  const dpick = await p.evaluate(i => { const el = document.querySelector(`#tiles .tile[data-ti="${i}"] rect[data-cfv="bill_kind|inpt"]`); el.dispatchEvent(new MouseEvent('click', {bubbles: true}));
    const F = state.dashFocus, others = [...document.querySelectorAll('#tiles .tile')].filter(t => +t.dataset.ti !== i).map(t => t.textContent.includes('Flow node')), src = document.querySelector(`#tiles .tile[data-ti="${i}"]`).classList.contains('dsl-src'); return {F, others, src}; }, dash.i);
  check('a node in the pinned flow cross-filters the other tiles', dpick.F && dpick.F.src === dash.id && dpick.others.every(Boolean), dpick);
  check('the pinned flow is the source and highlights', dpick.src);
  const dfil = await p.evaluate(i => { DASH.clear(); const bar = document.querySelector('#tiles [data-cfd="payer"][data-cfv="EC"]'); bar.dispatchEvent(new MouseEvent('click', {bubbles: true}));
    const el = document.querySelector(`#tiles .tile[data-ti="${i}"]`); const r = {meta: el.querySelector('.meta').textContent, badge: el.textContent.includes('Cross-filtered')}; DASH.clear(); return r; }, dash.i);
  check('a payer bar on the dashboard filters the pinned flow', dfil.badge && /\d+ members/.test(dfil.meta) && !/152 members/.test(dfil.meta), dfil);
  const sl = await p.evaluate(i => { DASH.addSlicer('payer', {values: ['HW']}); const el = document.querySelector(`#tiles .tile[data-ti="${i}"]`); const m1 = el.querySelector('.meta').textContent;
    DASH.removeSlicer('payer');
    // a slicer the flow can't use must be refused; if applying it throws, that is a failed check, not a crashed suite
    try { DASH.addSlicer('dual', {values: ['multiple payers']}); const el2 = document.querySelector(`#tiles .tile[data-ti="${i}"]`); return {m1, badge2: el2.textContent.includes('Not filtered by Coverage overlap'), m2: el2.querySelector('.meta').textContent}; }
    catch (e) { return {m1, err: String(e.message || e).slice(0, 120)}; }
    finally { try { DASH.removeSlicer('dual'); } catch (e) {} } }, dash.i);
  check('a Payer slicer reaches the pinned flow', !/152 members/.test(sl.m1), sl);
  check('a slicer claims don’t carry is refused with a badge, numbers unchanged', !sl.err && sl.badge2 && /152 members/.test(sl.m2), sl);
  const edit = await p.evaluate(i => { document.querySelector(`#tiles .tile[data-ti="${i}"] [data-tedit]`).click(); return {tab: state.tab, mode: FLOWS.last.mode}; }, dash.i);
  check('Edit on a pinned flow opens it in Flows', edit.tab === 'flows' && edit.mode === 'sankey', edit);

  // ---------------------------------------------------------------- node edits
  await mode('network');
  const box = async id => { await p.evaluate(() => document.querySelector('.fl-canvas').scrollIntoView({block: 'center'})); return (await p.$(`.fl-canvas rect[data-node="${id}"]`)).boundingBox(); };
  const a = await box('snf'), t = await box('inpt');
  await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await p.mouse.down(); await p.mouse.move(a.x + 30, a.y - 20, {steps: 4}); await p.mouse.move(t.x + t.width / 2, t.y + t.height / 2, {steps: 8}); await p.mouse.up();
  const mg = await p.evaluate(() => ({nodes: FLOWS.nodes.bill_kind.length, inpt: FLOWS.nodes.bill_kind.find(n => n.id === 'inpt').values, moves: FLOWS.last.moves, rects: document.querySelectorAll('.fl-canvas rect[data-node]').length}));
  check('drag a node onto another merges them', mg.nodes === 5 && mg.inpt.includes('SNF') && mg.rects === 5, mg);
  check('merging folds the moves between them', mg.moves < 83, mg);
  await p.click('[data-flundo]');
  check('Undo node edit splits them again', await p.evaluate(() => FLOWS.nodes.bill_kind.length === 6 && FLOWS.last.moves === 83));
  const o = await box('obs'); await p.mouse.move(o.x + o.width / 2, o.y + o.height / 2); await p.mouse.down(); await p.mouse.move(o.x + 80, o.y - 60, {steps: 6}); await p.mouse.up();
  const mvd = await p.evaluate(() => { const n = FLOWS.nodes.bill_kind.find(x => x.id === 'obs'); return {x: n.x, y: n.y, len: FLOWS.nodes.bill_kind.length, said: FLOWS.said}; });
  check('drag to empty space moves the node', mvd.x !== .58 && mvd.y !== .60 && mvd.len === 6, mvd);
  await p.fill('li[data-row="ed"] .fl-name', 'ER'); await p.press('li[data-row="ed"] .fl-name', 'Enter');
  check('rename shows on the chart and in a pick label', await p.evaluate(() => [...document.querySelectorAll('.fl-canvas .fl-lab')].some(t => t.textContent.startsWith('ER')) && lab('care_node', 'bill_kind|ed') === 'ER'));
  await p.click('[data-flhide="office"]');
  const hd = await p.evaluate(() => ({rects: document.querySelectorAll('.fl-canvas rect[data-node]').length, members: FLOWS.last.members, rc: document.querySelector('.fl-receipt').textContent}));
  check('hiding a node drops it and its claims, and the receipt says so', hd.rects === 5 && hd.members < 152 && /at hidden nodes left out/.test(hd.rc), hd);
  await p.click('[data-flhide="office"]');
  await p.click('li[data-row="obs"] [data-flval="OBS"]'); await p.click('.fl-menu [data-flmove="ed"]');
  check('moving a value: OBS joins ER and its empty node goes', await p.evaluate(() => FLOWS.nodes.bill_kind.find(n => n.id === 'ed').values.includes('OBS') && !FLOWS.nodes.bill_kind.find(n => n.id === 'obs')));
  const csv = await p.evaluate(() => FlowCore.toCSV(FLOWS.nodes.bill_kind, 'bill_kind'));
  check('the node rows download says what the map says', /bill_kind,OBS,ER,/.test(csv) && /bill_kind,ED-PROF,ER,/.test(csv), csv);
  await p.click('[data-flreset]');
  check('Reset nodes restores the starting set', await p.evaluate(() => FLOWS.nodes.bill_kind.length === 6 && FLOWS.nodes.bill_kind[2].label === 'Emergency'));

  // ---------------------------------------------------------------- refusals
  const rf = await p.evaluate(() => { document.querySelector('[data-flmode="network"]').click(); document.querySelector('.fl-board .chip[data-id="l_next"] [data-out]').click();
    const before = JSON.stringify(FLOWS.board); document.querySelector('.fl-board .skit-tray .chip[data-id="o_visit"]').click();
    return {pop: !!document.querySelector('.fl-board .snappop'), text: (document.querySelector('.fl-board .snappop') || {}).textContent || '', same: before === JSON.stringify(FLOWS.board)}; });
  check('Visit order without links is refused, board unchanged, fix offered', rf.pop && rf.same && /Snap in Next visit/.test(rf.text), rf);
  const fx = await p.evaluate(() => { document.querySelector('.fl-board .snappop [data-fix]').click(); return FLOWS.last.mode; });
  check('the fix snaps both in and draws the alluvial', fx === 'alluvial');
  const rf2 = await p.evaluate(() => { document.querySelector('.fl-board .skit-tray .chip[data-id="f_member"]').click(); return {pop: !!document.querySelector('.fl-board .snappop'), mode: FLOWS.last.mode}; });
  check('dots and visit order conflict: refused with a choice', rf2.pop && rf2.mode === 'alluvial', rf2);
  await p.keyboard.press('Escape');
  const cascade = await p.evaluate(() => { document.querySelector('.fl-board .chip[data-id="l_next"] [data-out]').click(); return FLOWS.board; });
  check('taking links out takes visit order out too', !(cascade.order || []).length && !(cascade.links || []).length, cascade);

  // ---------------------------------------------------------------- dots and time
  await mode('dots');
  const dots = await p.evaluate(() => { FLOWS.playing = false; const ctx = FLOWS.compute(FLOWS.board, 'flows'), T = FlowCore.t('2024-10-01');
    FLOWS.T = T; const want = {}; for (const [m, vs] of Object.entries(ctx.V.byMember)){ const w = FlowCore.whereAt(vs, T, 6); if (w && w.at) want[w.at] = (want[w.at] || 0) + 1; }
    return new Promise(res => setTimeout(() => { const got = {}; document.querySelectorAll('.fl-canvas .fl-labels text[data-for]').forEach(t => got[t.dataset.for] = parseInt(t.lastChild.textContent, 10) || 0); res({want, got}); }, 250)); });
  check('dots: each node counts the members whose latest claim is there', Object.entries(dots.want).every(([k, v]) => dots.got[k] === v), dots);
  check('dots: those counts match the claim rows directly (none travelling on that day aside)', Object.entries(indep.lastCount).every(([k, v]) => (dots.got[k] || 0) <= v && v - (dots.got[k] || 0) <= 3) && Object.values(dots.got).reduce((a, x) => a + x, 0) >= Object.values(indep.lastCount).reduce((a, x) => a + x, 0) - 3, {got: dots.got, rows: indep.lastCount});
  const dpk = await p.evaluate(() => { const d = document.querySelector('.fl-canvas circle.fl-dot'); d.dispatchEvent(new MouseEvent('click', {bubbles: true})); const F = state.dashFocus; const r = {F, s: atomSet({attr: F.attr, value: F.value}).size}; FLOWS.clear(); return r; });
  check('a dot picks its member', dpk.F.attr === 'flow_member' && dpk.s === 1, dpk);
  const still = await p.evaluate(() => { document.querySelector('.fl-board .chip[data-id="f_date"] [data-out]').click(); return {mode: FLOWS.last.mode, time: document.querySelector('.fl-time').textContent}; });
  check('Member without a date: still dots, last seen, no clock', still.mode === 'dots' && /Last seen/.test(still.time), still);

  // ---------------------------------------------------------------- keyboard, target, specialty nodes
  await mode('network');
  const kb = await p.evaluate(() => { const r = document.querySelector('.fl-canvas rect[data-node="ed"]'); r.focus(); const x0 = FLOWS.nodes.bill_kind.find(n => n.id === 'ed').x;
    r.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})); const x1 = FLOWS.nodes.bill_kind.find(n => n.id === 'ed').x;
    const r2 = document.querySelector('.fl-canvas rect[data-node="ed"]'); r2.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true}));
    const r3 = {dx: +(x1 - x0).toFixed(3), F: state.dashFocus, focus: document.activeElement && document.activeElement.dataset.node}; FLOWS.clear(); return r3; });
  check('arrow keys move a focused node; Enter picks it; focus stays', kb.dx === .02 && kb.F && kb.F.value === 'bill_kind|ed' && kb.focus === 'ed', kb);
  const tg = await p.evaluate(() => { state.vz.tool = 'powerbi'; document.querySelector('[data-flmode="sankey"]').click(); const r = {note: document.querySelector('.fl-note').textContent, badge: document.querySelector('.fl-mode.on .lvl').textContent}; state.vz.tool = 'advanced'; FLOWS.draw(false); return r; });
  check('target Power BI: the Sankey says it is an add-on there', /add-on/.test(tg.note) && tg.badge === 'add-on', tg);
  const spc = await p.evaluate(() => { document.querySelector('.fl-board .skit-tray .chip[data-id="n_specialty"]').click(); const r = {rows: document.querySelector('.fl-rows h4').textContent, n: document.querySelectorAll('.fl-canvas rect[data-node]').length, mode: FLOWS.last.mode}; return r; });
  check('Specialty group swaps the nodes and keeps the fields', /Specialty group/.test(spc.rows) && spc.n === 7 && spc.mode === 'sankey', spc);

  // ---------------------------------------------------------------- fixes from the fresh-context reviews
  await mode('alluvial');
  const step = await p.evaluate(() => { const r = [...document.querySelectorAll('.fl-canvas rect.fl-node')].find(x => x.dataset.key.endsWith('@2')); const ctx = FLOWS.compute(FLOWS.board, 'x'); const [id] = r.dataset.key.slice(2).split('@');
    r.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, button: 0, clientX: 5, clientY: 5})); document.querySelector('.fl-canvas svg').dispatchEvent(new PointerEvent('pointerup', {bubbles: true, clientX: 5, clientY: 5})); const F = state.dashFocus, got = atomSet({attr: F.attr, value: F.value}).size, ever = FlowCore.membersAt(FLOWS.allVisits('specialty'), id).size; FLOWS.clear();
    return {v: F.value, got, shown: ctx.S.cols[2][id].members, ever}; });
  check('an alluvial node pick = the members drawn there (that step), not everyone who ever visited', step.got === step.shown && /@2$/.test(step.v), step);
  const und = await p.evaluate(() => { document.querySelector('[data-flmode="network"]').click(); const sp = document.querySelector('[data-flsplit]'); const id = sp.dataset.flsplit; sp.click();
    const child = FLOWS.nodes.specialty.find(n => n.id.startsWith(id + '-')); document.querySelector(`.fl-canvas rect[data-node="${child.id}"]`).dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, button: 0, clientX: 5, clientY: 5}));
    document.querySelector('.fl-canvas svg').dispatchEvent(new PointerEvent('pointerup', {bubbles: true, clientX: 5, clientY: 5})); const before = state.dashFocus && state.dashFocus.value;
    document.querySelector('[data-flundo]').click(); return {before, after: state.dashFocus}; });
  check('undoing a split drops a pick on the node that no longer exists', und.before && und.after === null, und);
  const esc = await p.evaluate(() => { document.querySelector('.fl-canvas rect[data-node]').dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, button: 0, clientX: 5, clientY: 5})); document.querySelector('.fl-canvas svg').dispatchEvent(new PointerEvent('pointerup', {bubbles: true, clientX: 5, clientY: 5}));
    const a = !!state.dashFocus; document.body.focus(); document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); return {a, b: state.dashFocus}; });
  check('Esc from anywhere on the tab clears the pick', esc.a && esc.b === null, esc);
  const cut = await p.evaluate(() => { document.querySelector('.fl-board .skit-tray .chip[data-id="n_setting"]') && document.querySelector('.fl-board .skit-tray .chip[data-id="n_setting"]').click(); document.querySelector('[data-flmode="sankey"]').click();
    state.cutoff = 'CUT-FINAL'; const spec = FLOWS.pin(); const want = Object.keys(FLOWS.compute(spec.flow, 'z', {cutoff: 'CUT-FINAL'}).V.byMember).length;
    state.cutoff = 'CUT-2024-YE'; const other = Object.keys(FLOWS.compute(spec.flow, 'z').V.byMember).length; switchTab('dash'); const i = state.dash.indexOf(spec);
    const meta = document.querySelector(`#tiles .tile[data-ti="${i}"] .meta`).textContent; state.cutoff = 'CUT-2025-H1'; switchTab('flows'); return {want, other, meta}; });
  check('a pinned flow stays on the cutoff it was pinned at', cut.want !== cut.other && cut.meta.includes(cut.want + ' members'), cut);
  const pb = await b.newPage({viewport: {width: 1440, height: 900}});
  await pb.goto('file://' + path.resolve(PAGE) + '#flows'); await pb.waitForFunction(() => window.FLOWS && document.querySelector('.fl-mode'));
  const leak = await pb.evaluate(async () => { for (const m of ['alluvial', 'map', 'network', 'sankey', 'alluvial', 'network']){ document.querySelector(`[data-flmode="${m}"]`).click(); await new Promise(r => setTimeout(r, 90)); }
    await new Promise(r => setTimeout(r, 1500)); return {rects: document.querySelectorAll('.fl-canvas rect.fl-node').length, faded: [...document.querySelectorAll('.fl-canvas .fl-links path, .fl-canvas rect.fl-node')].filter(e => e.style.opacity !== '').length}; });
  check('rapid mode switches leave exactly the last view (no leftover shapes)', leak.rects === 6 && leak.faded === 0, leak);
  const idle = await pb.evaluate(async () => { document.querySelector('[data-flmode="dots"]').click(); FLOWS.playing = false; await new Promise(r => setTimeout(r, 2500));
    let n = 0; const o = new MutationObserver(ms => n += ms.length); o.observe(document.querySelector('.fl-canvas svg'), {attributes: true, subtree: true}); await new Promise(r => setTimeout(r, 600)); o.disconnect(); return n; });
  check('paused dots stop redrawing once settled', idle === 0, idle);
  await pb.close();

  // ---------------------------------------------------------------- hybrids: nodes drawn as charts, dots + journey strip
  await p.evaluate(() => { FLOWS.clear(); FLOWS.movers = false; document.querySelector('[data-flmode="sankey"]').click(); });
  const hy1 = await p.evaluate(() => { const before = JSON.stringify(FLOWS.board); document.querySelector('.fl-board .skit-tray .chip[data-id="g_payer"]').click();
    return {pop: (document.querySelector('.fl-board .snappop') || {}).textContent || '', same: before === JSON.stringify(FLOWS.board)}; });
  check('a chart inside a Sankey node is refused, board unchanged', /can’t sit inside/.test(hy1.pop) && hy1.same, hy1);
  const hy2 = await p.evaluate(() => { document.querySelector('.fl-board .snappop [data-fix]').click();
    const ctx = FLOWS.compute(FLOWS.board, 'flows'), glyphs = [...document.querySelectorAll('.fl-canvas .fl-glyph')];
    const sums = glyphs.map(g => ({id: g.dataset.for, bars: [...g.querySelectorAll('.fl-gbar')].map(b => ({p: b.dataset.payer, paid: +b.dataset.paidCents, h: +b.getAttribute('height')}))}));
    return {mode: FLOWS.last.mode, cards: document.querySelectorAll('.fl-canvas rect.fl-node.card').length, sums, node: Object.fromEntries(Object.entries(ctx.G.nodes).map(([k, v]) => [k, v.paid]))}; });
  check('the fix draws a network of charts, one card per node', hy2.mode === 'network' && hy2.cards === 6 && hy2.sums.length === 6, hy2.cards);
  check('each card’s bars sum to the node’s paid', hy2.sums.every(g => Math.abs(g.bars.reduce((s, b) => s + b.paid, 0) - hy2.node[g.id]) < .01), hy2);
  const bars = hy2.sums.flatMap(g => g.bars).filter(b => b.paid > 0), big = bars.reduce((a, b) => b.paid > a.paid ? b : a), small = bars.find(b => b.paid > big.paid * .05 && b !== big);
  check('one scale for every card: bar heights are proportional to paid across nodes', Math.abs(small.h / big.h - small.paid / big.paid) < .02, {big, small});
  const fitIn = await p.evaluate(() => [...document.querySelectorAll('.fl-canvas .fl-glyph')].every(g => { const card = document.querySelector(`.fl-canvas rect.card[data-node="${CSS.escape(g.dataset.for)}"]`), cb = card.getBBox(); return [...g.querySelectorAll('.fl-gbar')].every(b => { const bb = b.getBBox(); return bb.y >= cb.y - .5 && bb.y + bb.height <= cb.y + cb.height + .5; }); }));
  check('every bar fits inside its card', fitIn);
  // a payer bar is a picked mark, row-level as on the dashboard: every card is redrawn from that payer's claims only
  const hy3 = await p.evaluate(() => { const tot = () => [...document.querySelectorAll('.fl-canvas .fl-gbar')].reduce((s, b) => s + +b.dataset.paidCents, 0), all = tot();
    const bar = document.querySelector('.fl-ltile[data-flk="flk-payer"] [data-cfd]'); bar.dispatchEvent(new MouseEvent('click', {bubbles: true}));
    const payer = bar.dataset.cfv, want = factRows('claim_event').filter(r => r.status !== 'void' && r.member_key && r.payer === payer).reduce((s, r) => s + r.paid, 0), got = tot();
    const nz = [...new Set([...document.querySelectorAll('.fl-canvas .fl-gbar')].filter(b => +b.dataset.paidCents > 0).map(b => b.dataset.payer))]; FLOWS.clear(); return {all, got, want, payer, nz}; });
  check('a payer bar in a linked chart redraws every card from exactly that payer’s claims', Math.abs(hy3.got - hy3.want) < .01 && hy3.got < hy3.all && hy3.nz.length === 1 && hy3.nz[0] === hy3.payer, hy3);
  const hy4 = await p.evaluate(() => { const spec = FLOWS.pin(); switchTab('dash'); const i = state.dash.indexOf(spec), t = document.querySelector(`#tiles .tile[data-ti="${i}"]`); const n = t.querySelectorAll('.fl-gbar').length; state.dash.splice(i, 1); switchTab('flows'); return n; });
  check('a pinned network of charts keeps its charts on the dashboard', hy4 >= 12, hy4);
  const hy5 = await p.evaluate(() => { document.querySelector('.fl-board .skit-tray .chip[data-id="w_paid"]').click(); return {mode: FLOWS.last.mode, as: FLOWS.board.as, said: FLOWS.said, glyphs: document.querySelectorAll('.fl-canvas .fl-glyph').length}; });
  check('adding a weight makes a Sankey and takes the charts off, saying so', hy5.mode === 'sankey' && !(hy5.as || []).length && /came off/.test(hy5.said) && hy5.glyphs === 0, hy5);
  const hy6 = await p.evaluate(() => { const before = JSON.stringify(FLOWS.board); document.querySelector('.fl-board .skit-tray .chip[data-id="g_strip"]').click();
    const pop = (document.querySelector('.fl-board .snappop') || {}).textContent || '', same = before === JSON.stringify(FLOWS.board); document.querySelector('.fl-board .snappop [data-fix]').click();
    const ctx = FLOWS.compute(FLOWS.board, 'flows'); return {pop, same, mode: FLOWS.last.mode, rows: document.querySelectorAll('.fl-ssvg .fl-srow').length, vis: document.querySelectorAll('.fl-ssvg .fl-svis').length, members: Object.keys(ctx.V.byMember).length, visits: ctx.V.nVisits}; });
  check('the strip without members is refused; its fix draws dots + strip', /needs members/.test(hy6.pop) && hy6.same && hy6.mode === 'dots', hy6);
  check('strip: one row per member and one bar per visit', hy6.rows === hy6.members && hy6.vis === hy6.visits && hy6.rows === 152, hy6);
  const hy7 = await p.evaluate(() => { document.querySelector('[data-flmovers="1"]').click(); const r = document.querySelectorAll('.fl-ssvg .fl-srow').length; document.querySelector('[data-flmovers="0"]').click(); return r; });
  check('strip follows “only members who moved” (41 rows)', hy7 === 41, hy7);
  const hy8 = await p.evaluate(() => { const row = document.querySelectorAll('.fl-ssvg .fl-srow')[30], m = row.dataset.cfv; row.querySelector('.fl-shit').dispatchEvent(new MouseEvent('click', {bubbles: true}));
    const lit = [...document.querySelectorAll('.fl-ssvg .fl-srow.fl-lit')].map(r => r.dataset.cfv), dots = [...document.querySelectorAll('.fl-dot.fl-lit')].length, chip = (document.querySelector('.fl-ltile[data-flk="flk-payer"] .dsl-badge') || {}).textContent || '';
    FLOWS.clear(); return {m, f: state.dashFocus, lit, dots, chip}; });
  check('a strip row is a member pick: its row and its dot light, linked charts filter', hy8.lit.length === 1 && hy8.lit[0] === hy8.m && hy8.dots === 1 && /Cross-filtered/.test(hy8.chip), hy8);
  const hy9 = await p.evaluate(() => { FLOWS.pick('care_node', 'bill_kind|ed', false); const lit = [...document.querySelectorAll('.fl-ssvg .fl-srow.fl-lit')].map(r => r.dataset.cfv).sort(); const want = [...FLOWS.memberSet('care_node', 'bill_kind|ed')].sort(); FLOWS.clear(); return {lit, want}; });
  check('a node pick lights exactly the strip rows of members who visited it', hy9.lit.length > 0 && JSON.stringify(hy9.lit) === JSON.stringify(hy9.want), hy9);
  const hy10 = await p.evaluate(() => { const s = document.querySelector('.fl-scrub'), c = () => +document.querySelector('.fl-ssvg .fl-scur').getAttribute('x1'); s.value = 10; s.dispatchEvent(new Event('input', {bubbles: true})); const a = c(); s.value = s.max; s.dispatchEvent(new Event('input', {bubbles: true})); return {a, b: c()}; });
  check('the strip’s date line follows the dots’ clock', hy10.b > hy10.a + 300, hy10);
  // fixes from the review of the hybrids
  const hy11 = await p.evaluate(() => { const rows = [...document.querySelectorAll('.fl-ssvg .fl-srow')].map(r => r.dataset.cfv), ctx = FLOWS.compute(FLOWS.board, 'flows'), firstStay = rows.findIndex(m => ctx.V.byMember[m].length < 2);
    return {moversFirst: rows.slice(0, firstStay).every(m => ctx.V.byMember[m].length > 1) && rows.slice(firstStay).every(m => ctx.V.byMember[m].length < 2), sep: (document.querySelector('.fl-ssep') || {}).textContent || '', yr: [...document.querySelectorAll('.fl-stick.yr')].map(t => t.textContent),
      h: +document.querySelector('.fl-ssvg .fl-shit').getAttribute('height')}; });
  check('strip: movers first, then a labelled block of members who never moved', hy11.moversFirst && /111 members with one visit/.test(hy11.sep), hy11);
  check('strip: January ticks carry the year; rows are at least 6 px to click', hy11.yr.length >= 1 && hy11.yr.every(t => /^20\d\d$/.test(t)) && hy11.h >= 6, hy11);
  const hy12 = await p.evaluate(() => { document.querySelector('[data-flmode="network"]').click(); document.querySelector('.fl-board .skit-tray .chip[data-id="g_payer"]').click();
    const vals = [...document.querySelectorAll('.fl-canvas .fl-gval')].map(t => t.textContent); document.querySelector('[data-flmode="alluvial"]').click();
    const note = (document.querySelector('.fl-note .fl-hyoff') || {}).textContent || ''; document.querySelector('.fl-board .skit-tray .chip[data-id="g_payer"]').click(); const pop = (document.querySelector('.fl-board .snappop') || {}).textContent || '';
    document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); return {vals, note, pop}; });
  check('each card prints its tallest bar’s value', hy12.vals.length >= 5 && hy12.vals.every(v => /^\$[\d.]+[kM]?$/.test(v)), hy12.vals);
  check('a mode switch that drops a hybrid says so in the note', /Paid by payer came off: it doesn’t fit an alluvial/.test(hy12.note), hy12.note);
  check('the refusal says “An alluvial”, not “A Alluvial”', /An alluvial node is a bar/.test(hy12.pop), hy12.pop.slice(0, 120));

  // the prompt hook: a recipe becomes the board (and can be undone); an unfit recipe is refused and changes nothing
  const ap = await p.evaluate(() => { const r1 = FLOWS.apply({nodes: {by: 'kind'}, links: {via: 'member', seq: 'next'}, place: {layout: 'map'}, draw: {mark: 'card'}, with: [{chart: 'bars', by: 'payer', of: 'paid', join: 'inside'}]});
    const drawn = {mode: FLOWS.last.mode, cards: document.querySelectorAll('.fl-canvas .fl-glyph').length, back: JSON.stringify(FLOWS.recipe())};
    const before = JSON.stringify(FLOWS.board), r2 = FLOWS.apply({nodes: {by: 'provider'}}), same = before === JSON.stringify(FLOWS.board); return {r1, drawn, r2, same}; });
  check('FLOWS.apply draws a recipe through the board (network of charts)', ap.r1.mode === 'network' && ap.r1.hybrid === 'payer' && ap.drawn.mode === 'network' && ap.drawn.cards === 6 && /"join":"inside"/.test(ap.drawn.back), ap);
  check('FLOWS.apply refuses an unfit recipe with a fix and leaves the board', !ap.r2.board && ap.r2.fix && ap.same, ap.r2);

  // ---------------------------------------------------------------- Journeys: the dot flow from the board's pieces
  const TRI = {nodes: {by: 'triage'}, draw: {mark: 'journey'}, window: {by: 'week'}, encode: {color: 'esi', size: 'cost'}, with: [{chart: 'kpis'}, {chart: 'heat', join: 'finale'}]};
  const chip = id => p.evaluate(id => { const c = document.querySelector(`.fl-board .skit-tray .chip[data-id="${id}"]`); c.click(); return !!c; }, id);
  const jv = () => p.evaluate(() => { const j = FLOWS.journeys(); if (!j) return null; const S = j.ctl.state;
    return {source: j.source, color: S.color, size: S.size, clock: S.clockMode, playing: S.playing, items: j.ctl.items.length, zones: j.ctl.zones.map(z => z.label), kpis: document.querySelectorAll('.fl-journeys .dfv-kpi').length,
      finale: !!(S.clockMode === 'wall' ? j.ctl.cfg.wall.finale : j.ctl.cfg.finale), sig: j.sig, mounted: document.querySelectorAll('.fl-journeys .dfv').length, mode: FLOWS.last.mode, canvas: getComputedStyle(document.querySelector('.fl-canvas')).display, tips: document.querySelectorAll('.dfv-tip').length}; });
  const tab0 = await p.evaluate(() => document.querySelectorAll('.dfv-tip').length);
  const j1 = await p.evaluate(rc => { const r = FLOWS.apply(JSON.parse(rc)); return {r, back: JSON.stringify(FLOWS.recipe())}; }, JSON.stringify(TRI)); const j1s = await jv();
  check('FLOWS.apply draws the triage recipe as journeys, through the board', j1.r.mode === 'journeys' && j1s && j1s.mode === 'journeys' && j1s.source === 'triage' && j1s.mounted === 1 && j1s.canvas === 'none', [j1.r, j1s]);
  check('triage: zones are the preset’s node rows, one patient per journeys item', j1s.zones.length === 15 && j1s.zones.includes('Door and triage') && j1s.zones.includes('Treatment bays') && j1s.items === 2772, [j1s.zones.length, j1s.items]);
  check('triage: the pieces are the engine’s state (acuity, cost, calendar week, tiles and finale on)', j1s.color === 'esi' && j1s.size === 'cost' && j1s.clock === 'wall' && j1s.kpis === 5 && j1s.finale === true, j1s);
  check('FLOWS.recipe reads the journeys board back as the same words', JSON.stringify(JSON.parse(j1.back)) === JSON.stringify(JSON.parse(await p.evaluate(() => JSON.stringify(FLOWS.recipe())))) && /"window":\{"by":"week"\}/.test(j1.back) && /"color":"esi"/.test(j1.back) && /"chart":"heat"/.test(j1.back), j1.back);
  check('reduced motion: the journeys start paused', j1s.playing === false, j1s.playing);
  // changing a piece redraws, in place: one engine, not a fresh one
  await p.evaluate(() => { window.__jv0 = FLOWS.journeys().ctl; });
  await chip('k_channel'); const j2 = await jv();
  check('snapping Way in recolours the dots in place', j2.color === 'channel' && await p.evaluate(() => window.__jv0 === FLOWS.journeys().ctl), j2);
  await chip('c_aligned'); const j3 = await jv();
  check('snapping From first contact moves the engine to the first-contact clock (1414 patients; the lead-in week is background)', j3.clock === 'aligned' && j3.items === 1414 && j3.color === 'channel', j3);
  await chip('s_none'); check('snapping Same size changes the size', (await jv()).size === 'none');
  const un = await p.evaluate(() => { document.querySelector('.fl-board .skit-rail[data-rail="show"] .chip[data-id="p_kpis"] .x, .fl-board .chip[data-id="p_kpis"] [data-x], .fl-board .chip[data-id="p_kpis"] button').click(); return null; }).catch(() => 'noX');
  const j4 = await jv();
  check('taking KPI tiles off takes the tiles away (a fresh engine without them)', j4.kpis === 0 && j4.mode === 'journeys', [j4, un]);
  await chip('p_kpis'); const j5 = await jv();
  check('snapping KPI tiles back puts the five tiles back', j5.kpis === 5, j5);
  // the engine's own side panel is a board change too
  const j6 = await p.evaluate(async () => { document.querySelector('.fl-journeys .dfv-opt[data-k="color"][data-v="payer"]').click(); await new Promise(r => setTimeout(r, 60)); return {board: FLOWS.board.colour, sent: document.querySelector('.fl-sent').textContent}; });
  check('choosing a colour on the engine’s side panel updates the board and its sentence', j6.board[0] === 'k_payer' && /coloured by payer/.test(j6.sent), j6);
  // leaving journeys tears the engine down
  await mode('sankey'); const j7 = await p.evaluate(() => ({mounted: document.querySelectorAll('.fl-journeys .dfv').length, hidden: document.querySelector('.fl-journeys').hidden, canvas: getComputedStyle(document.querySelector('.fl-canvas')).display, tips: document.querySelectorAll('.dfv-tip').length, jv: FLOWS.journeys(), mode: FLOWS.last.mode}));
  check('leaving journeys unmounts the engine (no tooltip left behind) and brings the canvas back', j7.mounted === 0 && j7.hidden && j7.canvas !== 'none' && j7.tips === tab0 && j7.jv === null && j7.mode === 'sankey', [j7, tab0]);
  // the mode button builds journeys from whatever board is there, and the same pieces build a claims journey
  await mode('journeys'); const c1 = await jv();
  check('the Journeys mode button draws claims journeys on the care settings', c1.mode === 'journeys' && c1.source === 'claims' && c1.zones.includes('Emergency') && c1.zones.includes('Not yet seen') && c1.kpis === 4 && c1.color === 'payer', c1);
  await p.click('[data-flpair]');
  await p.click('[data-flmerge]');
  check('Claims Journeys refreshes rows and enables Undo', await nodeCount() === initial - 1 && await p.locator('.fl-rows [data-flundo]').isEnabled());
  await p.keyboard.press('Enter');
  check('Claims Journeys undo restores rows and zones', await nodeCount() === initial && (await jv()).zones.includes('Emergency'));
  const c2 = await p.evaluate(() => { const ctx = FLOWS.compute(FLOWS.board, 'flows', {movers: false}), ctl = FLOWS.journeys().ctl, big = 1e9;
    const paid = ctl.items.reduce((s, it) => s + DotFlow.linAt(it.s.allowed, big), 0), visits = ctl.items.reduce((s, it) => s + DotFlow.linAt(it.s.visits, big), 0);
    return {items: ctl.items.length, members: Object.keys(ctx.V.byMember).length, paid: Math.round(paid * 100), want: Object.values(ctx.V.byMember).flat().reduce((s, v) => s + v.paid, 0), visits: Math.round(visits), wantV: ctx.V.nVisits, zones: ctl.zones.length, nodes: ctx.nodes.length}; });
  check('claims journeys: one dot per member, paid and visits are the store’s', c2.items === c2.members && c2.members === 152 && c2.paid === c2.want && c2.visits === c2.wantV && c2.zones === c2.nodes + 1, c2);
  const seats = await p.evaluate(() => { const ctl = FLOWS.journeys().ctl; ctl.set({color: 'here', size: 'visits'}); ctl.seek(1); ctl.render(); ctl.pause();
    const T = 1e9, here = {}; ctl.items.forEach(it => { const z = DotFlow.stepAt(it.s.here, T); here[z] = (here[z] || 0) + 1; });
    const ctx = FLOWS.compute(FLOWS.board, 'flows', {movers: false}), last = {}; Object.values(ctx.V.byMember).forEach(vs => { const z = vs[vs.length - 1].node; last[z] = (last[z] || 0) + 1; });
    return {here, last}; });
  check('claims journeys: where each member ends up is the node of their last visit', JSON.stringify(Object.entries(seats.here).sort()) === JSON.stringify(Object.entries(seats.last).sort()), seats);
  const c4 = await p.evaluate(() => { const out = {}, ap = w => { FLOWS.apply({nodes: {by: 'kind'}, draw: {mark: 'journey'}, window: {by: 'first_contact'}, encode: {color: 'payer', size: 'cost'}, with: w}); const c = FLOWS.journeys().ctl; return {kpis: document.querySelectorAll('.fl-journeys .dfv-kpi').length, finale: !!c.cfg.finale, wallFinale: !!c.cfg.wall.finale}; };
    out.bare = ap([]); out.both = ap([{chart: 'kpis'}, {chart: 'heat', join: 'finale'}]); FLOWS.journeys().ctl.set({clock: 'wall'}); const c = FLOWS.journeys().ctl; c.seek(1); c.render(); out.card = (document.querySelector('.fl-journeys .dfv-fin') || {}).textContent || ''; return out; });
  check('claims journeys: KPI tiles and the finale are the board’s pieces (off: none; on: four tiles and a heat strip by setting)', c4.bare.kpis === 0 && !c4.bare.finale && !c4.bare.wallFinale && c4.both.kpis === 4 && c4.both.finale && c4.both.wallFinale && /Visits starting in each twelfth/.test(c4.card), c4);
  // node edits and slicers reach it: hiding a node takes its zone away
  const c3 = await p.evaluate(() => { const before = FLOWS.journeys().ctl.zones.length; document.querySelector('[data-flhide="snf"]').click(); return {before, after: FLOWS.journeys().ctl.zones.length, items: FLOWS.journeys().ctl.items.length}; });
  check('hiding a node removes its zone from the journeys', c3.after === c3.before - 1, c3);
  await p.evaluate(() => { document.querySelector('[data-flhide="snf"]').click(); });
  // refusals with fixes
  const r1 = await p.evaluate(() => { const before = JSON.stringify(FLOWS.board); document.querySelector('.fl-board .skit-tray .chip[data-id="k_esi"]').click(); const pop = (document.querySelector('.fl-board .snappop') || {}).textContent || ''; return {pop, same: before === JSON.stringify(FLOWS.board), fixes: [...document.querySelectorAll('.fl-board .snappop button')].map(b => b.textContent)}; });
  check('Acuity on claims is refused (claims carry no acuity), board unchanged, with fixes', /carry no esi/.test(r1.pop) && r1.same && r1.fixes.some(f => /Switch to the ER triage zones/.test(f)), r1);
  const r2 = await p.evaluate(() => { const b = [...document.querySelectorAll('.fl-board .snappop button')].find(x => /Switch to the ER triage zones/.test(x.textContent)); b.click(); return {nodes: FLOWS.board.nodes[0], colour: FLOWS.board.colour[0], src: FLOWS.journeys().source}; });
  check('its fix switches the nodes to the triage zones and applies the colour', r2.nodes === 'n_triage' && r2.colour === 'k_esi' && r2.src === 'triage', r2);
  const r3 = await p.evaluate(() => { const before = JSON.stringify(FLOWS.board); document.querySelector('.fl-board .skit-tray .chip[data-id="l_next"]').click(); const pop = (document.querySelector('.fl-board .snappop') || {}).textContent || ''; return {pop, same: before === JSON.stringify(FLOWS.board), mode: FLOWS.last.mode}; });
  check('links on a journeys board are refused (journeys carry their own path), board unchanged', /follow each member on a clock/.test(r3.pop) && r3.same && r3.mode === 'journeys', r3);
  const r4 = await p.evaluate(() => { [...document.querySelectorAll('.fl-board .snappop button')].find(x => /Take the journey off/.test(x.textContent)).click(); return {mode: FLOWS.last.mode, nodes: FLOWS.board.nodes[0], clock: FLOWS.board.clock.length, colour: FLOWS.board.colour.length}; });
  check('its fix takes the journey off and draws a network of care settings', r4.mode === 'network' && r4.nodes === 'n_setting' && !r4.clock && !r4.colour, r4);
  const r5 = await p.evaluate(() => { const before = JSON.stringify(FLOWS.board); document.querySelector('.fl-board .skit-tray .chip[data-id="k_payer"]').click(); const pop = (document.querySelector('.fl-board .snappop') || {}).textContent || ''; const b = [...document.querySelectorAll('.fl-board .snappop button')].find(x => /Draw journeys/.test(x.textContent)); const fx = !!b; b && b.click(); return {pop, same: before !== null, fx, mode: FLOWS.last.mode, clock: FLOWS.board.clock[0], colour: FLOWS.board.colour[0], links: FLOWS.board.links.length}; });
  check('a colour onto a network is refused (journeys carry their own path); its fix draws journeys with a clock', /have nothing to add/.test(r5.pop) && r5.fx && r5.mode === 'journeys' && r5.clock === 'c_aligned' && r5.colour === 'k_payer' && !r5.links, r5);
  const r5b = await p.evaluate(() => { document.querySelector('[data-flmode="map"]').click(); const before = JSON.stringify(FLOWS.board); document.querySelector('.fl-board .skit-tray .chip[data-id="k_payer"]').click(); const pop = (document.querySelector('.fl-board .snappop') || {}).textContent || ''; const same = before === JSON.stringify(FLOWS.board); const b = [...document.querySelectorAll('.fl-board .snappop button')].find(x => /Snap in From first contact/.test(x.textContent)); b && b.click(); return {pop, same, mode: FLOWS.last.mode, clock: FLOWS.board.clock[0], colour: FLOWS.board.colour[0]}; });
  check('a colour with no clock on the board is refused; its fix snaps in the clock too', /needs a clock/.test(r5b.pop) && r5b.same && r5b.mode === 'journeys' && r5b.clock === 'c_aligned' && r5b.colour === 'k_payer', r5b);
  const r6 = await p.evaluate(() => { FLOWS.apply({nodes: {by: 'triage'}, draw: {mark: 'journey'}, window: {by: 'week'}, encode: {color: 'esi', size: 'cost'}}); document.querySelector('.fl-board .chip[data-id="n_setting"], .fl-board .skit-tray .chip[data-id="n_setting"]').click(); return {colour: FLOWS.board.colour, nodes: FLOWS.board.nodes[0], note: (document.querySelector('.fl-note') || {}).textContent || '', mode: FLOWS.last.mode}; });
  check('swapping the nodes to care settings drops the acuity colour (claims lack it) and says so', r6.mode === 'journeys' && !r6.colour.length && /Acuity \(ESI\) came off/.test(r6.note), r6);
  const r7 = await p.evaluate(() => { const before = JSON.stringify(FLOWS.board), a = FLOWS.apply({nodes: {by: 'kind'}, draw: {mark: 'journey'}, encode: {color: 'esi'}}); return {a, same: before === JSON.stringify(FLOWS.board)}; });
  check('FLOWS.apply refuses acuity on claims with a fix, and leaves the board', !r7.a.board && /carry no esi/.test(r7.a.why) && r7.a.fix.value === 'payer' && r7.same, r7);
  // pinning a journey is refused plainly: it is a moving picture with a clock of its own
  const pn = await p.evaluate(() => { FLOWS.apply({nodes: {by: 'kind'}, draw: {mark: 'journey'}, window: {by: 'first_contact'}, encode: {color: 'payer', size: 'cost'}}); const n = state.dash.length, r = FLOWS.pin(); return {r, same: state.dash.length === n}; });
  check('Pin to dashboard on journeys is refused and pins nothing', pn.r === null && pn.same, pn);

  check('no page errors', !errs.length, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('ERROR', e.message); process.exit(1); });
