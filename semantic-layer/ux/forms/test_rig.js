// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the rig family (forms/rig.js): rig=none mounts nothing; each rig mounts the pieces its rows name and no
// others; the outline lists what is in play under the rig's own words; the drawer's story goes back a step; a dealt
// card adds its field; an action-bar slot and Alt+its number press the page's own Undo; the codex adds a field and
// Esc steps back to the list; no room paints over the sentence; pasta turns the bars into pasta sheets with legend swatches to match; googly eyes sit
// on every chip; reduced motion keeps the wiring still; no page errors. Run: node forms/test_rig.js [studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const URL = 'file://' + path.resolve(process.argv[2] || path.join(__dirname, '..', 'studio.html'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (cond) console.log('ok  ', name); else { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };
(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  async function open(q, opts){
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message));
    await p.goto(URL + '?adaptlevel=off' + q + '#build'); await p.waitForFunction(() => window.FORMS && FORMS.rig && document.querySelector('#tree .obj'));
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); state.vals = ['paid']; state.rows = ['payer']; state.viz = 'bars'; renderAll(); });
    await p.waitForTimeout(300); return p;
  }
  const mounted = p => p.evaluate(() => ({outline: !!document.querySelector('#rg-outline:not([hidden])'), drawer: !!document.querySelector('#rg-drawer:not([hidden])'), hand: !!document.querySelector('#rg-hand:not([hidden])'), hotbar: !!document.querySelector('#rg-hotbar:not([hidden])'), codex: !!document.querySelector('#rg-codexbtn'), wires: !!document.querySelector('#rg-wires'), bench: document.body.classList.contains('rig-bench'), googly: !!document.querySelector('.rg-eyes')}));
  const want = (p, rig) => p.evaluate(rig => FORMS.ROWS.rig_pieces.filter(r => r.rig === rig).map(r => r.piece), rig);

  let p = await open('');
  const none = await mounted(p);
  check('rig=none mounts no piece', Object.values(none).every(v => !v), none);
  await p.context().close();

  const KEY = {angelhair: 'wires', rivers: 'wires', pastabars: null};
  for (const rig of ['storybook', 'pilot', 'fieldguide', 'workshop', 'pasta', 'bonkers']){
    p = await open('&form.rig=' + rig);
    const m = await mounted(p), w = await want(p, rig), keys = new Set(w.map(k => k in KEY ? KEY[k] : k).filter(Boolean));
    const extra = Object.entries(m).filter(([k, v]) => v && !keys.has(k)).map(([k]) => k), missing = [...keys].filter(k => !m[k]);
    check(`${rig}: mounts exactly the pieces its rows name`, !extra.length && !missing.length, {extra, missing});
    // the snap wiring overlay covers the whole sentence: a room that paints it hides every chip (workshop once did)
    const ov = await p.evaluate(() => { const w = document.querySelector('#snapwires'); if (!w) return 'none'; const c = getComputedStyle(w); return c.backgroundColor + ' ' + c.backgroundImage; });
    // the usability floor: a room takes no page row and no list row of its own (the field list keeps its height)
    const rows = await p.evaluate(() => ({app: getComputedStyle(document.querySelector('.app')).gridTemplateRows.split(' ').length, tree: Math.round(document.getElementById('tree').getBoundingClientRect().top), dbar: document.getElementById('dbar').getBoundingClientRect().height}));
    check(`${rig}: no extra page row, and the list's toolbar stays one line`, rows.app === 2 && rows.dbar < 40, rows);
    check(`${rig}: the sentence's wiring overlay stays see-through`, ov === 'none' || ov === 'rgba(0, 0, 0, 0) none', ov);
    await p.context().close();
  }

  p = await open('&form.rig=storybook');
  const ol = await p.evaluate(() => [...document.querySelectorAll('#rg-outline .rg-og h5')].map(h => h.firstChild.textContent));
  check('the outline speaks in the rig\'s own words', ol[0] === 'Chapter 1 · The hero' && ol[1] === 'Chapter 2 · The cast', ol);
  const card = await p.evaluate(() => { const d = FORMS.rig.deal(); return d.findIndex(c => c.k === 'f'); });
  const before = await p.evaluate(() => [...state.vals, ...state.rows, ...state.filters].length);
  await p.evaluate(i => { const c = document.querySelector(`#rg-hand [data-rgplay="${i}"]`); c.dispatchEvent(new MouseEvent('click', {bubbles: true})); }, card);
  await p.waitForTimeout(400);
  const after = await p.evaluate(() => [...state.vals, ...state.rows, ...state.filters].length);
  check('playing a dealt card adds its field', after === before + 1, {before, after});
  await p.evaluate(() => FORMS.rig.drawer('story', 1)); await p.waitForTimeout(100);
  await p.click('#rg-drawer .rg-dl.now + .rg-dl'); await p.waitForTimeout(300);
  const back = await p.evaluate(() => [...state.vals, ...state.rows, ...state.filters].length);
  check('a line in the drawer\'s story goes back to that step', back === before, {back, before});
  await p.click('#rg-codexbtn'); await p.waitForTimeout(200);
  const add = await p.evaluate(() => { const b = document.querySelector('#rg-codex [data-rgadd]:not([disabled])'); const id = b.dataset.rgadd; b.click(); return id; });
  await p.waitForTimeout(250);
  check('the codex adds a field from its card', await p.evaluate(id => [...state.vals, ...state.rows, ...state.filters].includes(id), add), add);
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  check('Esc steps back from the codex to the list', await p.evaluate(() => document.getElementById('rg-codex').hidden && document.activeElement && document.activeElement.id === 'rg-codexbtn'));
  await p.context().close();

  p = await open('&form.rig=pilot');
  await p.evaluate(() => addToCanvas('age_band')); await p.waitForTimeout(200);
  await p.click('#rg-hotbar [data-rgslot="1"]'); await p.waitForTimeout(250);
  check('the action bar\'s slot 1 presses the page\'s own Undo', await p.evaluate(() => !state.rows.includes('age_band')));
  await p.evaluate(() => addToCanvas('age_band')); await p.waitForTimeout(200);
  await p.mouse.click(700, 500); await p.keyboard.press('Alt+1'); await p.waitForTimeout(250);
  check('Alt and a slot\'s number press it too', await p.evaluate(() => !state.rows.includes('age_band')));
  await p.context().close();

  p = await open('&form.rig=pasta');
  await p.evaluate(() => { state.rows = ['payer', 'age_band']; renderAll(); }); await p.waitForTimeout(300);
  const pz = await p.evaluate(() => ({bars: document.querySelectorAll('#vizbox rect.dv-bar').length, sheets: document.querySelectorAll('#vizbox rect.rg-sheet').length, shades: new Set([...document.querySelectorAll('#vizbox rect.rg-sheet')].map(r => r.getAttribute('fill'))).size, sw: [...document.querySelectorAll('#vizbox .dv-sw')].every(s => /repeating-linear-gradient/.test(s.style.background))}));
  check('pasta: every bar is a pasta sheet, in more than one shade', pz.bars > 0 && pz.sheets === pz.bars && pz.shades > 1, pz);
  check('pasta: the legend swatches match the sheets', pz.sw, pz);
  check('pasta: angel hair runs from the list to each chip', await p.evaluate(() => document.querySelectorAll('#rg-wires .rg-hair').length >= 4 * document.querySelectorAll('#buildpane .shelves .chip[data-id]').length));
  await p.context().close();

  p = await open('&form.rig=bonkers');
  check('bonkers: googly eyes on every chip', await p.evaluate(() => { const c = document.querySelectorAll('#buildpane .shelves .chip[data-id]'); return c.length > 0 && [...c].every(x => x.querySelector('.rg-eyes')); }));
  await p.context().close();

  p = await open('&form.rig=pasta', {reducedMotion: 'reduce'});
  check('reduced motion: the wiring holds still', await p.evaluate(() => document.querySelectorAll('#rg-wires animate, #rg-wires animateTransform').length === 0 && document.querySelectorAll('#rg-wires .rg-hair').length > 0));
  await p.context().close();

  check('no page errors', errs.length === 0, errs);
  // audit3 AG-P2-3: no eval, so the page can run under a strict CSP (script-src without 'unsafe-eval')
  check('rig.js reads the page\'s names without eval', !/\beval\s*\(|new Function\s*\(/.test(require('fs').readFileSync(path.join(__dirname, 'rig.js'), 'utf8')));
  await b.close();
  console.log(`\nrig: ${n - failed.length}/${n} passed`); process.exit(failed.length ? 1 : 0);
})();
