// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Snap pieces in a real browser, on the real draft store, with real drag and drop:
//  - the picture is the rule: for every measure and dimension, "every tab finds a socket" agrees with Studio's dimOK(),
//    and a deliberately broken tooth is caught (known-bad);
//  - a piece that fits snaps in where it was dropped; one that doesn't is refused with the store's reason and a fix,
//    and the board is left exactly as it was;
//  - the swap fix, double-click, Delete, Alt+arrow, dragging a piece off the board, the chart piece, "fits next",
//    the replay (which must hand back the same sentence), and the classic shelves.
// Run: node test_snap.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(PAGE) + '#build'); await p.waitForFunction(() => window.SNAP && window.DViz);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  // The field list shows the project set (picker/), which starts as the examples' pieces; these checks drag fields from
  // across the whole layer (Plan, Sex, Allowed…), so they start from the whole layer.
  await p.evaluate(() => window.PICKER && PICKER.all());
  const board = () => p.evaluate(() => ({rows: state.rows.slice(), vals: state.vals.slice(), filters: state.filters.slice(), viz: state.viz}));
  const setB = o => p.evaluate(o => { Object.assign(state, {rows: [], vals: [], filters: [], viz: 'table'}, o); renderAll(); }, o);
  const reveal = id => p.evaluate(id => { state.q = ''; state.open = {}; renderTree(); const el = document.querySelector(`#tree .obj[data-id="${id}"]`); el && el.scrollIntoView({block: 'center'}); return !!el; }, id);

  check('snap mode is on by default', await p.evaluate(() => SNAP.on && document.body.classList.contains('snap')));
  check('the wiring lane starts folded under snap pieces, and its toggle agrees', await p.evaluate(() => state.wiring === false && !document.getElementById('wiretoggle').classList.contains('on')));

  // 1. the picture is the rule
  const agree = await p.evaluate(() => {
    const bad = [];
    for (const m of Object.keys(MEAS)) for (const d of Object.keys(DIM)) {
      const tabs = SNAP.teethOf(m), sockets = new Set(SNAP.teethOf(d));
      const fits = tabs.every(f => sockets.has(f));
      if (fits !== !!dimOK(d, m)) bad.push([m, d, fits]);
    }
    return {pairs: Object.keys(MEAS).length * Object.keys(DIM).length, bad};
  });
  check('teeth agree with dimOK for every measure x dimension', agree.bad.length === 0 && agree.pairs > 100, agree);
  const caught = await p.evaluate(() => { // known-bad: a dimension drawn with a socket it doesn't have must be noticed
    const save = DIM.provider.member_month; DIM.provider.member_month = ['native', r => 'x'];
    const pictured = SNAP.teethOf('provider').includes('member_month');
    delete DIM.provider.member_month; if (save) DIM.provider.member_month = save;
    const real = SNAP.teethOf('provider').includes('member_month');
    return pictured && !real;
  });
  check('known-bad: a faked socket changes the picture (teeth are read from DIM, not drawn by hand)', caught);
  const drawn = await p.evaluate(() => { setTimeout(() => {}, 0); Object.assign(state, {rows: ['payer'], vals: ['pmpm'], filters: []}); renderAll();
    const c = document.querySelector('#sh-vals .chip[data-id="pmpm"]'), d = document.querySelector('#sh-rows .chip[data-id="payer"]');
    return {tabs: [...c.querySelectorAll('.teeth .t.need')].map(x => x.dataset.f), lock: c.querySelectorAll('.teeth .t.lock').length, sockets: [...d.querySelectorAll('.teeth .s.reach')].map(x => x.dataset.f), plug: d.querySelectorAll('.teeth .s.plug').length,
      plate: [...document.querySelectorAll('#snapplate .pr')].map(r => r.dataset.f + ':' + r.className.replace('pr ', ''))}; });
  check('PMPM is drawn with tabs for member months and claims', drawn.tabs.join() === 'member_month,claim_event', drawn);
  check('both PMPM tabs lock when Payer reaches both facts', drawn.lock === 2, drawn);
  check('Payer is drawn with sockets for all four facts, two plugged', drawn.sockets.length === 4 && drawn.plug === 2, drawn);
  check('the plate locks members and claims and idles the rest', drawn.plate.join() === 'member_month:lock,claim_event:lock,claim_held:idle,intake:idle', drawn);

  // 2. a piece that fits snaps in where it's dropped
  await setB({rows: ['payer', 'month'], vals: ['paid'], viz: 'table'});
  await reveal('plan');
  await p.dragAndDrop('#tree .obj[data-id="plan"]', '#sh-rows .chip[data-id="month"]', {targetPosition: {x: 4, y: 10}});
  let s = await board();
  check('Plan snaps in before Month, where it was dropped', s.rows.join() === 'payer,plan,month', s);
  check('the new piece plays its snap', await p.evaluate(() => !!document.querySelector('#sh-rows .chip[data-id="plan"].snapin')));
  check('no refusal is shown for a fit', await p.evaluate(() => !document.querySelector('.snappop')));

  // 3. a piece that doesn't fit is refused with the store's reason, and the board is untouched
  await setB({rows: ['payer'], vals: ['mm_any', 'paid'], viz: 'table'});
  await reveal('provider');
  const before = await board();
  await p.dragAndDrop('#tree .obj[data-id="provider"]', '#sh-rows');
  await p.waitForSelector('.snappop [data-snapswap]', {timeout: 8000}).catch(() => null);   // the refusal can land a frame or two after the drop under load
  s = await board();
  const pop = await p.evaluate(() => { const e = document.querySelector('.snappop'); return e && {text: e.textContent, swap: !!e.querySelector('[data-snapswap]')}; });
  check('Provider is refused while Member months is on the board', JSON.stringify(s) === JSON.stringify(before), s);
  check('the refusal gives the chasm-trap reason', pop && /member months/i.test(pop.text) && /chasm trap/i.test(pop.text), pop);
  check('the refusal offers a swap', pop && pop.swap, pop);
  await p.click('.snappop [data-snapswap]');
  s = await board();
  check('swap takes out Member months and snaps in Provider', s.rows.join() === 'payer,provider' && s.vals.join() === 'paid', s);

  // the other direction: a measure dropped onto dimensions it can't reach
  await setB({rows: ['provider'], vals: ['paid'], viz: 'table'});
  await reveal('mm_any');
  await p.dragAndDrop('#tree .obj[data-id="mm_any"]', '#sh-vals');
  s = await board();
  check('Member months is refused while Provider is on the board', s.vals.join() === 'paid', s);
  check('the clashing piece is named in the refusal', await p.evaluate(() => /won.t fit with Billing provider/.test((document.querySelector('.snappop') || {}).textContent || '')));
  await p.keyboard.press('Escape');
  check('Escape closes the refusal', await p.evaluate(() => !document.querySelector('.snappop')));
  check('known-bad: a refusal with no ratio offers no all-member denominator', !(pop && /all member months as the denominator/i.test(pop.text)), pop);

  // PMPM by Specialty: refused as a chasm trap, with a second, explicit fix: the all-member denominator
  await setB({rows: ['specialty'], vals: [], viz: 'table'});
  await reveal('pmpm');
  await p.dragAndDrop('#tree .obj[data-id="pmpm"]', '#sh-vals');
  const ap = await p.evaluate(() => { const e = document.querySelector('.snappop'); return e && {text: e.textContent, swap: !!e.querySelector('[data-snapswap]'), all: (e.querySelector('[data-snapallden]') || {}).textContent || ''}; });
  check('PMPM by Specialty is still refused as a chasm trap', (await board()).vals.length === 0 && ap && /chasm trap/.test(ap.text), ap);
  check('the refusal offers a second fix: all member months as the denominator, by its full name', ap && ap.swap && /Use all member months as the denominator: PMPM contribution \(all-member denominator\)/.test(ap.all), ap);
  await p.click('.snappop [data-snapallden]');
  const ad = await p.evaluate(() => { const Q = runQuery(), parts = Q.rows.map(r => val(Q, 'pmpm_allmm', r.k)).filter(v => v != null);
    const sv = {rows: state.rows, vals: state.vals}; state.rows = []; state.vals = ['pmpm']; const Q0 = runQuery(), all = val(Q0, 'pmpm', '[]'); Object.assign(state, sv);
    state.viz = 'crosstab'; renderBuild(); const X = window.__lastViz.xt, g = X.get(X.grand, X.colE.find(c => c.kind === 'grand'), 'pmpm_allmm');
    const rc = receiptHTML(specOf(), Q, plan(Q)); state.viz = 'table'; renderBuild();
    return {rows: state.rows.slice(), vals: state.vals.slice(), n: parts.length, sum: parts.reduce((a, b) => a + b, 0), all, grand: g.v, name: FB.pmpm_allmm.name, unit: FB.pmpm_allmm.unit, meaning: FB.pmpm_allmm.meaning, rc: /<dt>Denominator<\/dt><dd>[^<]*NOT split by Specialty/.test(rc), lines: receiptLines().join(' | ')}; });
  check('the fix builds the separately named measure, PMPM itself stays off the board', ad.rows.join() === 'specialty' && ad.vals.join() === 'pmpm_allmm', ad);
  check('it is labelled as a contribution with an all-member denominator, not a per-specialty-member rate', /contribution/.test(ad.name) && /all-member denominator/.test(ad.name) && /all members in scope/.test(ad.unit) && /not a rate for the group's own members/.test(ad.meaning), ad);
  check('its parts by specialty add up to the overall PMPM, to the cent', ad.n > 3 && Math.abs(ad.sum - ad.all) < 1e-6, {sum: ad.sum, all: ad.all, n: ad.n});
  check('the crosstab total is the overall PMPM (known-bad: the shared denominator counted once per specialty)', Math.abs(ad.grand - ad.all) < 1e-6 && Math.abs(ad.grand - ad.all / ad.n) > 1, {grand: ad.grand, all: ad.all});
  check('the receipt and the export footer say the denominator scope', ad.rc && /Denominator scope for PMPM contribution \(all-member denominator\).*NOT split by Specialty/.test(ad.lines), ad.lines.slice(0, 400));
  // the other direction: Specialty dropped onto PMPM
  await setB({rows: ['payer'], vals: ['pmpm'], viz: 'table'});
  await reveal('specialty');
  await p.dragAndDrop('#tree .obj[data-id="specialty"]', '#sh-rows');
  check('Specialty dropped onto PMPM offers the same second fix', await p.evaluate(() => !!document.querySelector('.snappop [data-snapallden]')));
  await p.click('.snappop [data-snapallden]');
  check('and it swaps PMPM for the contribution measure and snaps Specialty in', JSON.stringify(await board()).includes('"rows":["payer","specialty"],"vals":["pmpm_allmm"]'), await board());
  // the classic shelves offer it too
  const cls = await p.evaluate(() => { Object.assign(state, {rows: ['specialty'], vals: ['pmpm'], filters: [], viz: 'table'}); renderBuild(); const b = document.querySelector('#warns [data-act="swap:pmpm:pmpm_allmm"]'); return {b: b && b.textContent, rm: !!document.querySelector('#warns [data-act="rm:rows:specialty"]')}; });
  check('the classic shelves offer "Use all member months as the denominator" beside Remove', cls.b === 'Use all member months as the denominator' && cls.rm, cls);
  await setB({rows: ['payer'], vals: ['paid'], viz: 'table'});

  // a retired field offers its successor
  const dep = await p.evaluate(() => { const f = FIELDS.find(f => f.status === 'deprecated' && f.deprecated_by && FB[f.deprecated_by]); if (!f) return null; Object.assign(state, {rows: [], vals: [], filters: []}); renderAll(); addToCanvas(f.id); const e = document.querySelector('.snappop'); return {id: f.id, by: f.deprecated_by, on: state.vals.includes(f.id), use: e && e.querySelector('[data-snapuse]') && e.querySelector('[data-snapuse]').dataset.snapuse}; });
  if (dep) { check('a retired field is refused and offers its successor', !dep.on && dep.use === dep.by, dep); await p.click('.snappop [data-snapuse]'); check('using the successor snaps it in', (await board()).vals.includes(dep.by)); }

  // 4. double-click goes through the same fit check
  await setB({rows: ['provider'], vals: ['paid']});
  await reveal('mm_any');
  await p.dblclick('#tree .obj[data-id="mm_any"]');
  check('double-click on a piece that won\'t fit refuses it', (await board()).vals.join() === 'paid' && await p.evaluate(() => !!document.querySelector('.snappop')));
  await p.keyboard.press('Escape');
  await reveal('allowed');
  await p.dblclick('#tree .obj[data-id="allowed"]');
  check('double-click on a piece that fits snaps it in', (await board()).vals.join() === 'paid,allowed');

  // 5. keyboard: Alt+arrow moves, Delete takes out
  await setB({rows: ['payer', 'month'], vals: ['paid']});
  await p.focus('#sh-rows .chip[data-id="month"]'); await p.keyboard.press('Alt+ArrowLeft');
  check('Alt+Left moves Month before Payer', (await board()).rows.join() === 'month,payer');
  check('focus stays on the moved piece', await p.evaluate(() => document.activeElement && document.activeElement.dataset.id === 'month'));
  await p.keyboard.press('Delete');
  check('Delete takes the focused piece out', (await board()).rows.join() === 'payer');
  check('every piece has an accessible name with its teeth', await p.evaluate(() => [...document.querySelectorAll('#buildpane .shelves .chip')].every(c => /reaches|needs|applies to/.test(c.getAttribute('aria-label') || ''))));

  // 6. dragging a piece off the board takes it out; dragging within its rail reorders it
  await setB({rows: ['payer', 'month'], vals: ['paid']});
  await p.dragAndDrop('#sh-rows .chip[data-id="month"]', '#sh-rows .chip[data-id="payer"]', {targetPosition: {x: 4, y: 10}});
  check('dragging Month before Payer reorders the rail', (await board()).rows.join() === 'month,payer');
  await p.dragAndDrop('#sh-rows .chip[data-id="payer"]', '#tree');
  check('dropping a piece off the board takes it out', (await board()).rows.join() === 'month');

  // 7. fits next only suggests pieces that fit, and clicking one snaps it in
  await setB({rows: ['provider'], vals: ['paid']});
  const nx = await p.evaluate(() => [...document.querySelectorAll('[data-snapadd]')].map(b => b.dataset.snapadd));
  check('fits next offers something', nx.length > 0, nx);
  check('every "fits next" suggestion passes the fit rule', await p.evaluate(ids => ids.every(id => SNAP.fit(id).ok), nx), nx);
  check('Member months is never suggested beside Provider', !nx.includes('mm_any'), nx);
  await p.click(`[data-snapadd="${nx[0]}"]`);
  check('clicking a suggestion snaps it in', await p.evaluate(id => [...state.rows, ...state.vals, ...state.filters].includes(id), nx[0]));

  // 8. the chart piece: dragging a view card that would mislead is refused with the picker's reason
  await setB({rows: ['payer', 'month'], vals: ['paid'], viz: 'table'});
  check('the chart piece names the view', await p.evaluate(() => /Table/.test(document.querySelector('#sh-viz .vpiece').textContent)));
  const dis = await p.evaluate(() => (document.querySelector('#vizbar .vcard[aria-disabled="true"]') || {}).dataset?.viz);
  if (dis) { await p.dragAndDrop(`#vizbar .vcard[data-viz="${dis}"]`, '#snapas'); check(`a greyed view (${dis}) is refused at the chart piece`, (await board()).viz === 'table' && await p.evaluate(() => !!document.querySelector('.snappop'))); await p.keyboard.press('Escape'); }
  await p.dragAndDrop('#vizbar .vcard[data-viz="line"]', '#snapas');
  check('dragging Line onto the chart piece shows it as a line', (await board()).viz === 'line');

  // 9. the replay builds the same sentence from empty
  await setB({rows: ['payer', 'month'], vals: ['paid', 'mm_any', 'pmpm'], filters: ['f_mature'], viz: 'bars'});
  const want = await board();
  await p.emulateMedia({reducedMotion: 'reduce'});
  await p.click('#snapreplay');
  await p.waitForFunction(() => !SNAP.busy, null, {timeout: 20000});
  check('the replay hands back the same sentence and view', JSON.stringify(await board()) === JSON.stringify(want), await board());

  // 10. classic shelves are one click away, and come back as they were
  await p.click('#snapmode');
  const cl = await p.evaluate(() => ({on: SNAP.on, body: document.body.classList.contains('snap'), teeth: document.querySelectorAll('.chip .teeth').length, plate: getComputedStyle(document.getElementById('snapplate')).display, rows: getComputedStyle(document.querySelector('.shelves')).display}));
  check('classic shelves bring the wiring lane back', await p.evaluate(() => state.wiring === true && document.getElementById('wiretoggle').classList.contains('on')));
  check('classic shelves turn the pieces off', !cl.on && !cl.body && cl.teeth === 0 && cl.plate === 'none' && cl.rows === 'grid', cl);
  await reveal('sex');
  await p.dragAndDrop('#tree .obj[data-id="sex"]', '.shelf[data-shelf="rows"]');
  check('classic shelves still take a drop', (await board()).rows.includes('sex'));
  await p.click('#snapmode');
  check('snap pieces come back', await p.evaluate(() => SNAP.on && document.querySelectorAll('.chip .teeth').length > 0));

  // 11. native Tableau or Power BI fidelity shows only what the tool does, so it gets the classic shelves
  const nat = await p.evaluate(() => { const b = document.querySelector('#vizbar [data-vztool="tableau"]'); if (!b) return null; b.click(); const r = {on: SNAP.on, dis: document.getElementById('snapmode').disabled}; document.querySelector('#vizbar [data-vztool="advanced"]').click(); return Object.assign(r, {back: SNAP.on}); });
  if (nat) { check('native Tableau fidelity switches to the classic shelves', nat.on === false && nat.dis === true, nat); check('Advanced brings the snap pieces back', nat.back === true, nat); }
  else check('the fidelity picker is on the page', false);
  // 12. from the fresh code review
  await setB({rows: ['payer'], vals: ['paid', 'allowed']});
  const dep2 = await p.evaluate(() => { const f = FIELDS.find(f => f.status === 'deprecated' && MEAS[f.id]); if (!f) return null; state.vals = [f.id, 'paid', 'allowed']; renderAll(); return f.id; });
  if (dep2) { await p.dragAndDrop(`#sh-vals .chip[data-id="${dep2}"]`, '#sh-vals .chip[data-id="allowed"]', {targetPosition: {x: 4, y: 10}});
    const r = await board(); check('a retired piece already on the board can still be reordered, with no refusal', r.vals.join() === `paid,${dep2},allowed` && await p.evaluate(() => !document.querySelector('.snappop')), r); }
  await setB({rows: ['payer'], vals: ['paid', 'allowed']});
  await p.focus('#sh-vals .chip[data-id="allowed"] .x'); await p.keyboard.press('Enter');
  check('Enter on a piece\'s x button removes it (the piece doesn\'t swallow the key)', (await board()).vals.join() === 'paid');
  check('pieces are groups, not buttons wrapping buttons', await p.evaluate(() => [...document.querySelectorAll('#buildpane .shelves .chip')].every(c => c.getAttribute('role') !== 'button')));
  check('reading order follows the sentence: Show, the plate, by, only, as', await p.evaluate(() => [...document.querySelector('.shelves').children].filter(e => e.matches('.shelf,.snapplate')).map(e => e.id === 'snapplate' ? 'plate' : e.dataset.shelf).join() === 'vals,plate,rows,filters,viz'));
  await setB({rows: ['provider'], vals: ['paid']});
  const away = await p.evaluate(() => { switchTab('map'); addToCanvas('mm_any'); const pop = document.querySelector('.snappop'), r = pop && pop.getBoundingClientRect(), sh = document.querySelector('.shelves').getBoundingClientRect(); return {tab: state.tab, pop: !!pop, near: r && r.top > sh.top && r.top < sh.bottom + 200, focus: document.activeElement && document.activeElement.closest('.snappop') !== null}; });
  check('a refusal raised from another tab opens Build and sits by the board, with focus', away.tab === 'build' && away.pop && away.near && away.focus, away);
  await p.keyboard.press('Escape');
  const plain = await p.evaluate(() => { addToCanvas('mm_any'); const e = document.querySelector('.snappop p'); const t = e && e.textContent; document.querySelector('.snappop [data-snapclose]').click(); return t; });
  check('the refusal leads with a plain sentence, with no jargon in it', plain && /don't record a billing provider/i.test(plain) && !/chasm/i.test(plain), plain);
  const fid = await p.evaluate(() => { const t = document.querySelector('#vizbar [data-vztool="tableau"]'); t.click(); const a = state.wiring; document.querySelector('#vizbar [data-vztool="advanced"]').click(); return {classic: a, snap: state.wiring}; });
  check('switching fidelity to native brings the wiring back, and Advanced folds it again', fid.classic === true && fid.snap === false, fid);
  await setB({rows: ['payer'], vals: ['paid'], viz: 'bars'});
  const h0 = await p.evaluate(() => { snapshot(); return HIST.i; });
  await p.click('#snapreplay'); await p.waitForFunction(() => !SNAP.busy, null, {timeout: 20000});
  const h1 = await p.evaluate(() => HIST.i);
  check('the replay adds at most one undo step', h1 - h0 <= 1, {h0, h1});
  await setB({rows: ['payer'], vals: ['paid'], viz: 'pie'});
  await reveal('month'); await p.dblclick('#tree .obj[data-id="month"]');
  const wv = await p.evaluate(() => ({viz: state.viz, ghost: (document.querySelector('#sh-viz .waiting') || {}).textContent || ''}));
  check('when a snap knocks the chart back, the chosen view waits beside it with its reason', wv.viz !== 'pie' && /Donut/.test(wv.ghost) && /dimension/.test(wv.ghost), wv);
  await p.focus('#sh-rows .chip[data-id="month"]'); await p.keyboard.press('Delete');
  check('taking the extra piece out offers the waiting view back', await p.evaluate(() => !!document.querySelector('#sh-viz [data-snapviz-try="pie"]')));
  // 13. from the usability walkthroughs
  await setB({rows: ['payer'], vals: ['paid']});
  await p.fill('#q', 'allowed'); await p.focus('#q'); await p.keyboard.press('Enter');
  check('Enter in the field search snaps in the top match', (await board()).vals.join() === 'paid,allowed');
  await p.fill('#q', 'sex'); await p.focus('#q'); await p.keyboard.press('ArrowDown');
  const fo = await p.evaluate(() => document.activeElement && document.activeElement.dataset.id);
  await p.keyboard.press('Enter');
  check('ArrowDown from search reaches the list, and Enter on a field snaps it in', fo === 'sex' && (await board()).rows.includes('sex'), fo);
  await p.fill('#q', ''); await p.evaluate(() => { state.q = ''; renderTree(); });
  await p.click('#snapmode'); await setB({rows: ['payer'], vals: ['mm_any', 'paid']}); await p.evaluate(() => addToCanvas('provider')); await p.click('#snapmode');
  const fx = await p.evaluate(() => { const b = document.querySelector('#snapplate [data-snapout]'); return b && b.dataset.snapout; });
  check('a clashing board built in classic shelves shows the clash on the plate with a fix', fx === 'provider', fx);
  if (fx) { await p.click('#snapplate [data-snapout]'); check('the plate\'s fix takes the clashing piece out', !(await board()).rows.includes('provider')); }
  await setB({rows: ['payer', 'month'], vals: ['paid'], filters: ['f_mature'], viz: 'bars'});
  const before2 = await board();
  await p.emulateMedia({reducedMotion: 'no-preference'});
  await p.click('#snapreplay'); await p.waitForTimeout(500);
  check('while it runs, the replay button says Stop', /Stop/.test(await p.textContent('#snapreplay')));
  const t0 = Date.now(); await p.click('#snapreplay');
  const quick = await p.waitForFunction(() => !SNAP.busy, null, {timeout: 1500}).then(() => true, () => false);
  await p.waitForFunction(() => !SNAP.busy, null, {timeout: 20000});
  check('Stop ends the replay at once (within the current piece)', quick, Date.now() - t0);
  check('after Stop the sentence is as it was', JSON.stringify(await board()) === JSON.stringify(before2), await board());
  await p.emulateMedia({reducedMotion: 'reduce'});
  await setB({rows: ['payer'], vals: ['paid']}); await reveal('sex');
  await p.hover('#tree .obj[data-id="sex"]'); await p.waitForTimeout(700);
  const tipBefore = await p.evaluate(() => document.getElementById('tip').classList.contains('on'));
  await p.dragAndDrop('#tree .obj[data-id="sex"]', '#sh-rows');
  check('the hover card closes when a piece is picked up', await p.evaluate(() => !document.getElementById('tip').classList.contains('on')), {tipBefore});
  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} snap checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
