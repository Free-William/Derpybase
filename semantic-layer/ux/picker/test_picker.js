// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The piece picker in a real browser, on the real draft store:
//  - first open shows the project set as "N of M", with M read from dictionary.json and N the examples' own pieces;
//  - the field tree, snap pieces' "fits next" and the command palette offer exactly the project set;
//  - search covers the whole layer (names, meanings and caveats) through the field list's own search box;
//  - ticking by mouse, Space and group select-all changes the set, saved in localStorage and back after a reload;
//  - a piece on the shelves is never dropped: unticking it keeps it and says why;
//  - "All" and "Starter" work, a broken saved value falls back to the starter set;
//  - the snap replay and the AI build show the pieces found and ticked before they snap in (an AI build adds the ones
//    it needs; a replay only borrows them);
//  - feedback on every action, a remembered mute with a caption per sound, / to search, Escape to close, and
//    prefers-reduced-motion respected.
// Most checks have a known-bad twin. Run: node picker/test_picker.js [path/to/studio.html]
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
// the dictionary's own layer: the example workspace (dock/layers.js, checked in dock/test_dock.js) stays out of these counts
const URL = 'file://' + path.resolve(PAGE) + '?workspace=small#build';
const DICT = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'dictionary.json'), 'utf8'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

(async () => {
  const b = await chromium.launch();
  const errs = [];
  const fresh = async (o) => {
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 1000}}, o || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL); await p.waitForFunction(() => window.PICKER && window.SNAP && window.DViz);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
    return {ctx, p};
  };
  let {ctx, p} = await fresh();
  const treeIds = () => p.evaluate(() => [...new Set([...document.querySelectorAll('#tree .obj')].map(o => o.dataset.id))].sort());
  const head = () => p.evaluate(() => document.getElementById('pickhead').innerText.replace(/\s+/g, ' '));

  // 1. first open: a project set chosen from a bigger layer, with honest numbers
  const M = DICT.sem_fields.length;
  const first = await p.evaluate(() => {
    const ex = new Set([...state.rows, ...state.vals, ...state.filters]);
    PRESETS.forEach(q => [...q.rows, ...q.vals, ...q.filters].forEach(id => ex.add(id)));
    state.dash.forEach(sp => [...sp.rows, ...sp.vals, ...sp.filters].forEach(id => ex.add(id)));
    return {loaded: PICKER.loaded, starter: PICKER.STARTER.slice().sort(), ex: [...ex].filter(id => FB[id] && FIELDS.some(f => f.id === id)).sort(), fields: FIELDS.length, use: PICKER.inUse().slice().sort(), shelves: [...state.rows, ...state.vals, ...state.filters]};
  });
  const h1 = await head();
  check('first open loads the starter set (nothing saved yet)', first.loaded === 'starter', first.loaded);
  check(`the header reads "Project pieces: N of M" with M = the dictionary's ${M} fields`, h1.includes(`Project pieces: ${first.use.length} of ${M}`) && first.fields === M, h1);
  check('known-bad: the project is a subset, not the whole layer', first.use.length < M && first.use.length >= 6, first.use.length);
  check('the starter set is exactly the pieces the examples use (opening board, presets, starter dashboard)', first.starter.join() === first.ex.join(), first);
  check('the header says how many tables the project touches, from the dictionary', /\d+ of 12 tables/.test(h1) && new Set(DICT.sem_fields.map(f => f.entity)).size === 12, h1);
  const t1 = await treeIds();
  check('the field tree lists exactly the project set', t1.join() === first.use.join(), {t1, use: first.use});
  check('known-bad: a field outside the project (Skilled nursing days) is not in the tree', !t1.includes('snf_days') && !first.use.includes('snf_days'));
  check('every piece on the shelves is in the tree', first.shelves.every(id => t1.includes(id)), first.shelves);

  // 2. search the whole layer with the field list's own box
  const word = 'employer group';
  const nm = await p.evaluate(() => (FB.member_key.name + ' ' + FB.member_key.meaning).toLowerCase());
  check('the search word is in a caveat, not the name or meaning (so caveats are searched)', !nm.includes('employer'), nm);
  await p.fill('#q', word);
  const closedHit = await p.evaluate(() => ({obj: !!document.querySelector('#tree .obj[data-id="member_key"]'), more: (document.querySelector('#tree [data-pkfind]') || {}).textContent || ''}));
  check('known-bad: with the picker closed, a field outside the project stays out of the tree', !closedHit.obj, closedHit);
  check('…and the tree says there are matches in the full layer', /1 more match in the full layer/.test(closedHit.more), closedHit);
  await p.click('#tree [data-pkfind]');
  const openHit = await p.evaluate(() => ({open: PICKER.isOpen, rows: [...document.querySelectorAll('#tree .pkrow')].map(r => r.dataset.id), q: document.getElementById('q').value, ph: document.getElementById('q').placeholder}));
  check('"show them" opens the picker with the same search over the whole layer', openHit.open && openHit.rows.includes('member_key') && openHit.q === word, openHit);
  check('the search box says it searches the whole layer while picking', /Search all 38 fields/.test(openHit.ph), openHit.ph);
  await p.fill('#q', ''); await p.dispatchEvent('#q', 'input');
  const allRows = await p.evaluate(() => [...new Set([...document.querySelectorAll('#tree .pkrow')].map(r => r.dataset.id))].length);
  check('an empty search lists every field in the layer', allRows === M, allRows);
  const grp = await p.evaluate(() => [...document.querySelectorAll('#tree .pkgh .pkn')].length);
  check('the layer is grouped by folder, each group with its count', grp >= 10, grp);
  await p.click('#pickhead [data-pklens="tables"]');
  const tg = await p.evaluate(() => ({g: [...document.querySelectorAll('#tree .pkgrp')].map(g => g.dataset.g), lens: state.lens}));
  check('Tables groups the layer by store table', tg.g.length === 12 && tg.lens === 'tables', tg);
  await p.click('#pickhead [data-pklens="folders"]');

  // 3. ticking: keyboard (search, ArrowDown, Space), saved
  await p.focus('#q'); await p.fill('#q', 'covered nights'); await p.keyboard.press('ArrowDown');
  const foc = await p.evaluate(() => document.activeElement && document.activeElement.dataset.pk);
  check('ArrowDown from the search goes to the first match\'s tick box', foc === 'nights', foc);
  await p.keyboard.press('Space');
  const tk = await p.evaluate(() => ({on: PICKER.inSet('nights'), msg: PICKER.last, saved: JSON.parse(localStorage.getItem(PICKER.KEY) || '{}'), head: document.getElementById('pkcount').textContent}));
  check('Space ticks it into the project', tk.on, tk);
  check('the tick is answered in words', /Added Covered nights/.test(tk.msg) && tk.head === `${first.use.length + 1} of ${M}`, tk);
  check('the choice is saved in localStorage', Array.isArray(tk.saved.ids) && tk.saved.ids.includes('nights'), tk.saved);
  await p.keyboard.press('Space');
  check('Space again unticks it', await p.evaluate(() => !PICKER.inSet('nights') && /Took out Covered nights/.test(PICKER.last)));
  await p.keyboard.press('Space');
  await p.fill('#q', 'stays'); await p.keyboard.press('Enter');
  check('Enter in the search ticks the first match', await p.evaluate(() => PICKER.inSet(document.querySelector('#tree .pkrow').dataset.id)));

  // 4. select-all per group, with its count
  await p.fill('#q', ''); await p.dispatchEvent('#q', 'input');
  const gsel = '#tree .pkgrp[data-g="Utilization / Stays"]';
  await p.evaluate(() => PICKER.setMany(['stays', 'nights', 'snf_days'], false));
  const g0 = await p.evaluate(s => document.querySelector(s + ' .pkn').textContent, gsel);
  await p.click(gsel + ' input[data-pkgroup]');
  const g1 = await p.evaluate(s => ({n: document.querySelector(s + ' .pkn').textContent, all: ['stays', 'nights', 'snf_days'].every(id => PICKER.inSet(id)), rows: [...document.querySelectorAll(s + ' .pkrow input')].every(i => i.checked), msg: PICKER.last}), gsel);
  check('known-bad: the Stays group starts unticked', g0 === '0 of 3', g0);
  check('select-all ticks every field in the group and the count says 3 of 3', g1.n === '3 of 3' && g1.all && g1.rows, g1);
  check('select-all is answered in words', /Ticked 3 pieces in Utilization \/ Stays/.test(g1.msg), g1.msg);
  const half = await p.evaluate(s => { document.querySelector(s + ' .pkrow[data-id="nights"] input').click(); const i = document.querySelector(s + ' input[data-pkgroup]'); return {n: document.querySelector(s + ' .pkn').textContent, ind: i.indeterminate, chk: i.checked}; }, gsel);
  check('a part-ticked group shows a mixed box and 2 of 3', half.n === '2 of 3' && half.ind && !half.chk, half);

  // 5. never drop a piece that's on the shelves
  const board0 = await p.evaluate(() => JSON.stringify([state.rows, state.vals, state.filters]));
  await p.fill('#q', 'paid amount settled');
  await p.click('#tree .pkrow[data-id="paid"] input');
  const kept = await p.evaluate(() => ({on: PICKER.shows('paid'), inSet: PICKER.inSet('paid'), box: document.querySelector('#tree .pkrow[data-id="paid"] input').checked, msg: PICKER.last, tag: (document.querySelector('#tree .pkrow[data-id="paid"] .pktag') || {}).textContent, board: JSON.stringify([state.rows, state.vals, state.filters])}));
  check('unticking a piece on the shelves keeps it, ticked', kept.on && kept.inSet && kept.box, kept);
  check('…and says why', /Kept Paid amount \(settled\): it's on the shelves/.test(kept.msg) && kept.tag === 'on shelves', kept);
  check('…and the board is untouched', kept.board === board0);
  await p.fill('#q', ''); await p.dispatchEvent('#q', 'input');
  const cg = await p.evaluate(() => { const g = document.querySelector('#tree .pkgrp[data-g="Cost / Paid"] input[data-pkgroup]'); if (!g.checked) g.click(); g.click(); return {msg: PICKER.last, paid: PICKER.shows('paid')}; });
  check('unticking a whole group keeps its shelf pieces and names them', cg.paid && /Kept Paid amount \(settled\): on the shelves/.test(cg.msg), cg);
  const offShelf = await p.evaluate(() => { state.vals = state.vals.filter(x => x !== 'pmpm'); renderAll(); const r = PICKER.toggle('pmpm', false); return {r, shows: PICKER.shows('pmpm')}; });
  check('once off the shelves, the same piece can be unticked', offShelf.r.ok && !offShelf.shows, offShelf);
  await p.evaluate(() => { PICKER.toggle('pmpm', true, true); state.vals.push('pmpm'); renderAll(); });

  const outside = await p.evaluate(() => {
    PICKER.close(true); const was = PICKER.inSet('sex'); state.rows.push('sex'); renderAll();
    const r = {was, tree: !!document.querySelector('#tree .obj[data-id="sex"]'), shows: PICKER.shows('sex'), inSet: PICKER.inSet('sex'), n: PICKER.counts().n, use: PICKER.inUse().includes('sex')};
    state.rows = state.rows.filter(x => x !== 'sex'); renderAll(); r.after = !!document.querySelector('#tree .obj[data-id="sex"]'); PICKER.open(true); return r;
  });
  check('a piece put on the shelves from outside the project (a preset, a tile) is listed while it is there', !outside.was && !outside.inSet && outside.shows && outside.tree && outside.use, outside);
  check('…and leaves the list when it comes off, since it was never ticked', !outside.after, outside);

  // 6. keyboard: / searches while picking (the palette otherwise), Escape is Done
  await p.click('#pickhead .pkbtn[data-pkrole="measure"]');
  await p.evaluate(() => document.querySelector('#tree .pkrow input').focus());
  await p.keyboard.press('/');
  const sl = await p.evaluate(() => ({focus: document.activeElement.id, cmd: document.getElementById('cmdk').classList.contains('on')}));
  check('/ while picking focuses the layer search, not the palette', sl.focus === 'q' && !sl.cmd, sl);
  const onlyMeas = await p.evaluate(() => [...document.querySelectorAll('#tree .pkrow')].every(r => r.dataset.role === 'measure'));
  check('the Measures filter shows only measures', onlyMeas);
  await p.fill('#q', 'zzqx'); await p.dispatchEvent('#q', 'input');
  const em = await p.evaluate(() => { const e = document.querySelector('#tree .pkempty'); return e && {text: e.textContent, clear: !!e.querySelector('[data-pkclearq]'), whole: !!e.querySelector('[data-pkwhole]')}; });
  check('a search with no match says so, suggests a meaning, and offers to clear it and drop the filters', em && /No field in the layer matches “zzqx” with these filters/.test(em.text) && /Try a meaning/.test(em.text) && em.clear && em.whole, em);
  await p.click('#tree [data-pkwhole]');
  const wh = await p.evaluate(() => ({role: document.querySelector('#pickhead .pkbtn[data-pkrole="all"]').classList.contains('on') || document.querySelector('#pickhead .pkbtn[data-pkrole="all"]').getAttribute('aria-pressed'), whole: !!document.querySelector('#tree [data-pkwhole]'), clear: !!document.querySelector('#tree [data-pkclearq]'), open: PICKER.isOpen}));
  check('"Show the whole layer" drops the filters and keeps the search and the picker', wh.open && !wh.whole && wh.clear, wh);
  await p.focus('#q'); await p.keyboard.press('Escape');
  const escq = await p.evaluate(() => ({open: PICKER.isOpen, q: document.getElementById('q').value, rows: document.querySelectorAll('#tree .pkrow').length, msg: PICKER.last}));
  check('the first Escape clears the search and keeps the picker open', escq.open && escq.q === '' && escq.rows > 0 && /Search cleared/.test(escq.msg), escq);
  await p.click('#pickhead .pkbtn[data-pkrole="all"]');
  await p.keyboard.press('Escape');
  const esc1 = await p.evaluate(() => ({open: PICKER.isOpen, body: document.body.classList.contains('picking'), msg: PICKER.last}));
  check('Escape closes the picker and says what Build now offers', !esc1.open && !esc1.body && /fields in this project\. Build offers these pieces/.test(esc1.msg), esc1);
  await p.evaluate(() => document.body.focus());
  await p.keyboard.press('/');
  check('known-bad: with the picker closed, / still opens the command palette as before', await p.evaluate(() => document.getElementById('cmdk').classList.contains('on')));
  await p.keyboard.press('Escape');
  const t2 = await treeIds();
  check('the tree now has the ticked Stays pieces', ['stays', 'snf_days'].every(id => t2.includes(id)) && !t2.includes('nights'), t2);

  // 7. remembered across a reload; a broken saved value falls back
  const before = await p.evaluate(() => PICKER.chosen.slice().sort().join());
  await p.reload(); await p.waitForFunction(() => window.PICKER && window.SNAP);
  const after = await p.evaluate(() => ({loaded: PICKER.loaded, chosen: PICKER.chosen.slice().sort().join(), tree: [...document.querySelectorAll('#tree .obj')].some(o => o.dataset.id === 'snf_days')}));
  check('the project set comes back after a reload', after.loaded === 'saved' && after.chosen === before && after.tree, {before, after});
  await p.evaluate(() => localStorage.setItem(PICKER.KEY, '{not json'));
  await p.reload(); await p.waitForFunction(() => window.PICKER && window.SNAP);
  check('a broken saved value falls back to the starter set', await p.evaluate(() => PICKER.loaded === 'starter' && PICKER.chosen.length === PICKER.STARTER.length));
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });

  // 8. All and Starter
  await p.click('#pkopen'); await p.click('#pickhead [data-pkall]');
  const all = await p.evaluate(() => ({head: document.getElementById('pkcount').textContent, chosen: PICKER.chosen, saved: localStorage.getItem(PICKER.KEY)}));
  check('All puts the whole layer in the project, and saves it', all.head === `${M} of ${M}` && all.chosen === null && /"all":true/.test(all.saved), all);
  await p.keyboard.press('Escape');
  check('…and the tree lists every field', (await treeIds()).length === M);
  await p.click('#pkopen'); await p.click('#pickhead [data-pkstarter]'); await p.keyboard.press('Escape');
  check('Starter goes back to the examples\' pieces', (await treeIds()).join() === first.use.join());

  // 9. the command palette offers the project; the rest of the layer is one Enter away
  const pal = async q => { await p.evaluate(() => openCmd()); await p.fill('#cmdq', q); await p.dispatchEvent('#cmdq', 'input'); return p.evaluate(() => CMD.items.map(c => c.k + ': ' + c.t)); };
  const a1 = await pal('skilled nursing');
  check('the palette does not offer Add for a field outside the project', !a1.some(t => /^Add: Skilled nursing/.test(t)) && !a1.some(t => /^Open: Skilled nursing/.test(t)), a1);
  check('…it offers to add it to the project instead', a1.includes('Pick: Add Skilled nursing days to the project'), a1);
  const a2 = await pal('paid amount');
  check('known-bad: a project field is offered as Add', a2.some(t => /^Add: Paid amount/.test(t)), a2);
  const a3 = await pal('skilled nursing');
  await p.evaluate(() => { const i = CMD.items.findIndex(c => c.t === 'Add Skilled nursing days to the project'); runCmd(i); });
  check('running it adds the field to the project and the tree', await p.evaluate(() => PICKER.inSet('snf_days') && !!document.querySelector('#tree .obj[data-id="snf_days"]')));
  const a4 = await pal('choose project');
  check('the palette can open the picker', a4.includes('Pick: Choose project pieces…'), a4);
  await p.keyboard.press('Escape');

  // 10. snap pieces: "fits next" offers only project pieces
  const fits = await p.evaluate(() => {
    const offers = () => [...document.querySelectorAll('[data-snapadd]')].map(b => b.dataset.snapadd);
    PICKER.all(); Object.assign(state, {rows: [], vals: ['paid'], filters: []}); renderAll();
    const wide = offers();
    PICKER.setMany(wide, false); renderAll();
    const narrow = offers(), inProject = narrow.every(id => PICKER.shows(id));
    PICKER.starter(); state.vals = ['paid', 'mm_any', 'pmpm']; state.rows = ['payer', 'month']; state.filters = ['f_mature']; renderAll();
    return {wide, narrow, inProject};
  });
  check('known-bad: with the whole layer, fits next offers pieces', fits.wide.length > 0, fits);
  check('fits next never offers a piece taken out of the project', !fits.narrow.some(id => fits.wide.includes(id)) && fits.inProject, fits);

  const pull = await p.evaluate(async () => {
    PICKER.starter(); PICKER.toggle('member_key', true, true); Object.assign(state, {rows: ['month'], vals: ['mm_any'], filters: []}); renderAll();
    const o = document.querySelector('#tree .obj[data-id="member_key"]'), dt = new DataTransfer();
    o.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: dt})); await new Promise(r => setTimeout(r, 60));
    const held = (PULL.targets || []).map(a => a.id), wide = PULL.assoc('member_key').map(a => a.id);
    o.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt})); PULL.clearPull();
    PICKER.toggle('member_key', false, true); state.vals = ['paid', 'mm_any', 'pmpm']; state.rows = ['payer', 'month']; state.filters = ['f_mature']; renderAll();
    return {held, wide, outside: wide.filter(id => !PICKER.shows(id) && !['month', 'mm_any'].includes(id)), ok: held.every(id => PICKER.shows(id) || state.rows.includes(id))};
  });
  check('known-bad: Member\'s partners in the whole layer include pieces outside the project', pull.outside.length > 0, pull);
  check('a held piece pulls only toward project pieces', pull.held.length > 0 && pull.ok && !pull.held.some(id => pull.outside.includes(id)), pull);

  // 11. sound: optional, remembered, captioned
  await p.evaluate(() => localStorage.setItem('derpy-snap-sound', 'off')); await p.reload(); await p.waitForFunction(() => window.PICKER && window.SNAP);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  await p.click('#pkopen');
  const mute = await p.evaluate(() => { const c0 = PICKER.lastCaption; PICKER.toggle('dual', true); return {c0, c1: PICKER.lastCaption, cap: document.getElementById('pkcap').textContent}; });
  check('known-bad: muted, a tick plays no sound and shows no caption', mute.c1 === '' && mute.cap === '', mute);
  await p.click('#pickhead [data-pksound]');
  const snd = await p.evaluate(() => { PICKER.toggle('dual', false); return {store: localStorage.getItem('derpy-snap-sound'), cap: document.getElementById('pkcap').textContent, snap: SNAP.sound, pressed: document.querySelector('#pickhead [data-pksound]').getAttribute('aria-pressed')}; });
  check('the sound switch turns sound on, shared with the snap sound, and saves it', snd.store === 'on' && snd.snap === true && snd.pressed === 'true', snd);
  check('each sound shows its caption', snd.cap === '♪ piece unticked', snd);
  await p.reload(); await p.waitForFunction(() => window.PICKER && window.SNAP);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  check('the sound setting is remembered after a reload', await p.evaluate(() => { PICKER.open(); return document.querySelector('#pickhead [data-pksound]').getAttribute('aria-pressed') === 'true'; }));
  const rf = await p.evaluate(() => { PICKER.toggle('paid', false); return PICKER.lastCaption; });
  check('a kept piece has its own sound and caption', rf === 'kept: it is on the shelves', rf);
  await p.evaluate(() => { PICKER.setSound(false); PICKER.close(); });

  // 12. replays show the search-and-tick step before the pieces snap in
  const rep = await p.evaluate(async () => {
    PICKER.starter(); Object.assign(state, {rows: ['payer', 'month'], vals: ['paid', 'pmpm', 'allowed'], filters: ['f_mature'], viz: 'bars'}); renderAll(); // Allowed is outside the starter set: the replay borrows it
    const hot = [], seen = {rehearse: false, picking: false};
    const mo = new MutationObserver(() => { if (document.body.classList.contains('pk-rehearse')) seen.rehearse = true; if (document.body.classList.contains('picking')) seen.picking = true; document.querySelectorAll('#tree .pkrow.pk-hot').forEach(r => { if (!hot.includes(r.dataset.id)) hot.push(r.dataset.id); }); });
    mo.observe(document.body, {subtree: true, attributes: true, childList: true, attributeFilter: ['class']});
    const b0 = JSON.stringify([state.rows, state.vals, state.filters, state.viz]), set0 = PICKER.chosen.slice().sort().join();
    let firstPiece = null; const ra = renderAll; renderAll = function(){ if (SNAP.busy && firstPiece === null && state.vals.length) firstPiece = hot.length; return ra.apply(this, arguments); };
    await SNAP.replay(); renderAll = ra; mo.disconnect();
    return {hot, seen, firstPiece, same: JSON.stringify([state.rows, state.vals, state.filters, state.viz]) === b0, set: PICKER.chosen.slice().sort().join() === set0, open: PICKER.isOpen, held: PICKER.held, allowedInSet: PICKER.inSet('allowed')};
  });
  check('the snap replay opens the picker and shows each piece found and ticked', rep.seen.rehearse && rep.seen.picking && ['paid', 'pmpm', 'allowed', 'payer', 'month', 'f_mature'].every(id => rep.hot.includes(id)), rep);
  check('…before the first piece snaps in', rep.firstPiece === 6, rep);
  check('…and hands back the same board and the same project set, picker closed', rep.same && rep.set && !rep.open && rep.held.length === 0 && !rep.allowedInSet, rep);
  const ai = await p.evaluate(async () => {
    PICKER.starter(); const had = ['bill_kind', 'year'].map(id => PICKER.inSet(id));
    const hot = []; const mo = new MutationObserver(() => document.querySelectorAll('#tree .pkrow.pk-hot').forEach(r => { if (!hot.includes(r.dataset.id)) hot.push(r.dataset.id); }));
    mo.observe(document.body, {subtree: true, attributes: true, childList: true, attributeFilter: ['class']});
    AG.speed = 8; await runAgent('cost by category sankey over time'); AG.speed = 1; mo.disconnect();
    return {had, now: ['bill_kind', 'year'].map(id => PICKER.inSet(id)), hot, msg: PICKER.last, saved: JSON.parse(localStorage.getItem(PICKER.KEY)).ids};
  });
  check('known-bad: the AI build\'s Bill kind and Year start outside the starter set', ai.had.join() === 'false,false', ai);
  check('the AI build picks the pieces it needs into the project, shown ticked first', ai.now.join() === 'true,true' && ['bill_kind', 'year', 'payer', 'paid'].every(id => ai.hot.includes(id)) && ai.saved.includes('bill_kind'), ai);
  check('…and says which it picked', /Picked .*Bill kind.*from the full layer/.test(ai.msg) || /Bill kind/.test(ai.msg), ai.msg);

  // 13. prefers-reduced-motion
  const pulseName = await p.evaluate(async () => { PICKER.open(); PICKER.toggle('dual', true); const r = document.querySelector('#tree .pkrow.pk-pulse'); const a = r ? getComputedStyle(r).animationName : 'no row'; PICKER.close(); return a; });
  check('known-bad: with full motion a tick pulses', pulseName === 'pkpulse', pulseName);
  const tFull = await p.evaluate(async () => { switchTab('build'); PICKER.starter(); const t = performance.now(); await PICKER.rehearse(['nights', 'stays', 'dual', 'plan'], {keep: false}); PICKER.release(); return performance.now() - t; });
  await ctx.close();
  ({ctx, p} = await fresh({reducedMotion: 'reduce'}));
  const rm = await p.evaluate(async () => {
    PICKER.open(); PICKER.toggle('dual', true); const r = document.querySelector('#tree .pkrow.pk-pulse'); const a = r ? getComputedStyle(r).animationName : 'no row'; PICKER.close();
    const t = performance.now(); await PICKER.rehearse(['nights', 'stays', 'dual', 'plan'], {keep: false}); const dt = performance.now() - t; PICKER.release();
    return {a, dt};
  });
  check('reduced motion: a tick does not pulse', rm.a === 'none', rm);
  check('reduced motion: the replay\'s pick step skips the typing and is short', rm.dt < 900 && tFull > 1500 && rm.dt < tFull / 2, {rm, tFull});
  await ctx.close();

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} picker checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('ERROR', e && e.stack || e); process.exit(2); });
