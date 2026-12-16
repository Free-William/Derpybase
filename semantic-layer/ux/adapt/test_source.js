// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for adapt/source.js: start from a source, and Build shapes itself around it.
//  - the sources are the dictionary's tables with built fields; each says what it would start with before you pick it;
//    a table nothing can draw is listed, says why, and refuses;
//  - picking one makes a first view from its own fields that the page accepts (no refusal), groups the field list by
//    table, turns on Focus, and offers next fields that fit; a next field adds itself and the offer moves on;
//  - the rule engine then adapts the strip to that view; a table of dimensions starts from a measure that can be cut
//    by it; a start never draws by a person key;
//  - one ledger entry undoes the whole start; Build's own Undo also steps back; Reset clears it;
//  - the picker is a dialog: opens from the Tools bar and the welcome card, traps Tab, arrows move, Esc closes and
//    returns focus; ?source= starts directly; another module can add a source with its own key kinds as signals.
// Run: node adapt/test_source.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE);
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  const fresh = async (query, keepWelcome) => {
    const ctx = await b.newContext({viewport: {width: 1440, height: 900}}), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL + (query || '') + '#build'); await p.waitForFunction(() => window.DOCK && window.ADAPT && ADAPT.source);
    await p.evaluate(k => { const w = document.getElementById('welcome'); !k && w && w.remove(); ADAPT.resting.wait = 1e7; }, !!keepWelcome);
    await p.waitForTimeout(150);
    return {ctx, p};
  };
  let {ctx, p} = await fresh('', true);
  const vis = s => p.evaluate(s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }, s);
  const refusals = () => p.evaluate(() => document.querySelectorAll('#warns .warn.refuse').length);

  // ---- 1. the sources are rows read from the dictionary
  const L = await p.evaluate(() => ADAPT.source.list().map(s => ({id: s.source, title: s.title, m: s.measures.length, d: s.dims.length, first: s.first, why: s.why})));
  check('the store\'s tables with built fields are the sources', L.length >= 8 && L.some(s => s.id === 'claim_event') && L.some(s => s.id === 'member_month') && L.some(s => s.id === 'provider'), L.map(s => s.id));
  check('every source that can start names a measure and a dimension the page has', await p.evaluate(() => ADAPT.source.list().filter(s => s.first).every(s => FB[s.first.m] && MEAS[s.first.m] && s.first.d && DIM[s.first.d] && dimOK(s.first.d, s.first.m))));
  check('no start draws by a person key or a restricted field', await p.evaluate(() => ADAPT.source.list().filter(s => s.first).every(s => FB[s.first.d].datatype !== 'key' && FB[s.first.d].sensitivity !== 'restricted')), L.map(s => s.first && s.first.d));
  const off = L.find(s => !s.first);
  check('a table nothing can draw is still listed and says why', !!off && /No built measure/.test(off.why), off);
  check('nothing has changed yet: no source, the workspace as shipped', await p.evaluate(() => ADAPT.source.current() === null && ADAPT.S.ws === 'classic' && !document.getElementById('adnext')));

  // ---- 2. the picker
  check('the welcome card offers the start', await vis('#welcome [data-adsrcopen]'));
  await p.click('#welcome [data-adsrcopen]'); await p.waitForTimeout(150);
  check('it opens a dialog with one card per source, each saying what it would start with', await p.evaluate(n => { const d = document.getElementById('adsrc'); return !d.hidden && d.getAttribute('role') === 'dialog' && d.querySelectorAll('.adscard').length === n && [...d.querySelectorAll('.adscard:not(.adsoff)')].filter(c => !ADAPT.source.list().find(s => s.source === c.dataset.adsrc).extra).every(c => /^Starts with .+ by .+/.test(c.querySelector('.adsfirst').textContent)); }, L.length));
  check('focus is on the first card', await p.evaluate(() => document.activeElement.classList.contains('adscard')));
  await p.keyboard.press('ArrowRight'); const second = await p.evaluate(() => document.activeElement.dataset.adsrc);
  check('arrow keys move between cards', second === L[1].id, second);
  await p.keyboard.press('Shift+Tab'); await p.keyboard.press('Shift+Tab'); await p.keyboard.press('Shift+Tab');
  check('Tab stays inside the dialog', await p.evaluate(() => document.getElementById('adsrc').contains(document.activeElement)));
  if (off){ await p.click(`#adsrc [data-adsrc="${off.id}"]`, {force: true}); await p.waitForTimeout(100);
    check('the card that cannot start refuses, says why, and changes nothing', await p.evaluate(() => ADAPT.source.current() === null && /Not started/.test(ADAPT.S.said) && !document.getElementById('adsrc').hidden)); }
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  check('Esc closes the dialog and focus goes back to where it came from', await p.evaluate(() => document.getElementById('adsrc').hidden && !!document.activeElement.closest('#welcome')));
  await p.evaluate(() => document.getElementById('welcome').remove());

  // ---- 3. starting from Claim event
  const before = await p.evaluate(() => JSON.stringify([state.rows, state.vals, state.lens]));
  await p.keyboard.press('Control+.'); await p.waitForTimeout(120);
  check('the Tools bar offers the start at its top', await vis('#adbar .adsrcbtn'));
  await p.click('#adbar .adsrcbtn'); await p.waitForTimeout(150);
  await p.click('#adsrc [data-adsrc="claim_event"]'); await p.waitForTimeout(500);
  const st = await p.evaluate(() => ({vals: state.vals, rows: state.rows, lens: state.lens, ws: ADAPT.S.ws, src: ADAPT.source.current(), dlg: document.getElementById('adsrc').hidden, said: ADAPT.S.said}));
  check('the first view is the source\'s own measure by month', st.vals.join() === 'paid' && st.rows.join() === 'month' && st.src === 'claim_event' && st.dlg, st);
  check('the page accepts the view: nothing refused, a chart is drawn', await refusals() === 0 && await vis('#vizbox .vchart'));
  check('the field list is grouped by table', st.lens === 'tables' && await p.evaluate(() => /Claim event \(settled\)/.test(document.querySelector('.pane.left').innerText)));
  check('the Focus workspace is on, and the start is announced with how to undo', st.ws === 'focus' && /Started from Claim event/.test(st.said) && /Undo/.test(st.said));
  const nx = await p.evaluate(() => [...document.querySelectorAll('#adnext [data-adnext]')].map(c => [c.dataset.adnext, c.dataset.adshelf, c.textContent, c.title.length > 10]));
  check('next fields from the same source are offered beside the chart, at most four, each with its meaning', nx.length >= 2 && nx.length <= 4 && nx.every(c => c[3]) && await p.evaluate(() => { const a = document.getElementById('adnext'), v = document.getElementById('vizbox'); return a.nextElementSibling === v && a.getBoundingClientRect().width > 0; }), nx);
  check('they include a way to cut it and something more to show', nx.some(c => c[1] === 'rows') && nx.some(c => c[1] === 'vals'), nx);
  check('every offer fits the view (the page\'s own rule)', await p.evaluate(() => ADAPT.source.nexts().every(x => x.shelf === 'vals' ? state.rows.every(d => dimOK(d, x.id)) : state.vals.every(m => dimOK(x.id, m)))));
  const dimChip = nx.find(c => c[1] === 'rows');
  await p.click(`#adnext [data-adnext="${dimChip[0]}"]`); await p.waitForTimeout(400);
  check('pressing an offer adds the field, and the offer moves on', await p.evaluate(id => state.rows.includes(id) && !document.querySelector(`#adnext [data-adnext="${id}"]`), dimChip[0]) && await refusals() === 0);
  await p.evaluate(() => ADAPT.think()); await p.waitForTimeout(200);
  check('the rule engine adapts the strip to the view the start made', (await p.evaluate(() => ADAPT.onStrip())).includes('calc'));
  check('the signals table carries the source', await p.evaluate(() => { ADAPT.signals(); return ADAPT.S.signals.find(s => s.signal === 'source').value; }) === 'claim_event');

  // ---- 4. undo: one entry puts back the view, the field list and the workspace
  const entry = await p.evaluate(() => { const e = ADAPT.S.ledger.find(l => l.source === 'claim_event'); return e && {id: e.id, reason: e.reason, status: e.status}; });
  check('the start is one entry in the ledger, in words', !!entry && /Started from Claim event \(settled\): Paid amount/.test(entry.reason), entry);
  await p.evaluate(id => ADAPT.undo(id), entry.id); await p.waitForTimeout(400);
  check('undoing it puts back the view, the field list, the workspace and ends the source', await p.evaluate(() => JSON.stringify([state.rows, state.vals, state.lens])) === before && await p.evaluate(() => ADAPT.S.ws === 'classic' && ADAPT.source.current() === null && !document.getElementById('adnext')));
  await ctx.close();

  // ---- 5. a table of dimensions, Build's own Undo, leaving, Reset
  ({ctx, p} = await fresh());
  const b0 = await p.evaluate(() => JSON.stringify([state.rows, state.vals]));
  const r = await p.evaluate(() => ADAPT.source.start('provider')); await p.waitForTimeout(400);
  check('Provider has no measure of its own, so it starts from one that can be cut by provider', r.ok && await p.evaluate(() => DIM[state.rows[0]] && FB[state.rows[0]].entity === 'provider' && dimOK(state.rows[0], state.vals[0])) && (await p.evaluate(() => document.querySelectorAll('#warns .warn.refuse').length)) === 0, r);
  await p.click('#undo'); await p.waitForTimeout(300);
  check('Build\'s own Undo steps the view back too', await p.evaluate(() => JSON.stringify([state.rows, state.vals])) === b0);
  await p.click('#redo'); await p.waitForTimeout(300);
  await p.click('#adnext [data-adsrcleave]'); await p.waitForTimeout(150);
  check('× stops the offers and keeps the view', await p.evaluate(() => ADAPT.source.current() === null && !document.getElementById('adnext') && FB[state.rows[0]].entity === 'provider'));
  await p.evaluate(() => ADAPT.source.start('member_month')); await p.waitForTimeout(300);
  await p.click('#adnext [data-adsrcopen]'); await p.waitForTimeout(150);
  check('Change source opens the picker with the current one marked', await p.evaluate(() => document.querySelector('#adsrc .adscard.on').dataset.adsrc) === 'member_month');
  await p.keyboard.press('Escape');
  // another module's source, with key kinds as signals
  const added = await p.evaluate(() => { window.__lib = 0; const ok = ADAPT.source.add({source: 'lib:portal', title: 'Portal rodents', grain: 'one capture', about: 'From the dataset library', kinds: ['taxon'], start(){ window.__lib++; return true; }}); const dup = ADAPT.source.add({source: 'lib:portal', title: 'x', start(){}}); const r = ADAPT.source.start('lib:portal'); ADAPT.signals(); return {ok, dup, r, n: window.__lib, taxon: (ADAPT.S.signals.find(s => s.signal === 'taxon') || {}).value, listed: ADAPT.source.list().some(s => s.source === 'lib:portal')}; });
  check('another module can add a source: its own start runs and its key kinds become signals a rule can read', added.ok && !added.dup && added.r.ok && added.n === 1 && added.taxon === 1 && added.listed, added);
  const roundTrip = await p.evaluate(() => {
    const A = ADAPT, S = A.S, n = S.ledger.length;
    const capture = () => JSON.stringify([S.ws, S.source, S.sourceKinds, state.rows, state.vals,
      state.filters, state.keyset, state.sel, state.lens, [...document.querySelectorAll('#lens .on')].map(b => b.dataset.l)]);
    const prior = capture(), target = S.ws === 'classic' ? 'focus' : 'classic';
    A.source.add({source: 'test:external', title: 'External', kinds: ['other'], start(){
      A.setWorkspace(target);
      state.rows.length = 0; state.vals.length = 0; state.keyset = []; state.sel = null;
      state.lens = state.lens === 'layers' ? 'folders' : 'layers';
      return true;
    }});
    const started = A.source.start('test:external').ok && S.ws === target && S.ledger.length === n + 1 &&
      document.querySelector('#lens .on').dataset.l === state.lens;
    const undone = A.undo(S.ledger.at(-1).id);
    A.signals();
    return {started, undone, restored: prior === capture(), signal: S.signals.some(x => x.signal === 'taxon' && x.value === 1)};
  });
  check('one Undo restores registered source, signals, workspace, view and highlighted lens', Object.values(roundTrip).every(Boolean), roundTrip);
  await p.evaluate(() => ADAPT.reset()); await p.waitForTimeout(300);
  check('Reset still goes back to how Studio ships', await p.evaluate(() => ADAPT.S.ws === 'classic'));
  await ctx.close();

  // ---- 6. straight from a link
  ({ctx, p} = await fresh('?source=member_month'));
  check('?source= starts from that source on load', await p.evaluate(() => ADAPT.source.current() === 'member_month' && FB[state.vals[0]].entity === 'member_month' && ADAPT.S.ws === 'focus'));
  await ctx.close();
  ({ctx, p} = await fresh('?source=pick'));
  check('?source=pick opens the picker', await p.evaluate(() => !document.getElementById('adsrc').hidden));
  await ctx.close();

  check('no page errors', errs.length === 0, errs.slice(0, 4));
  await b.close();
  console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})();
