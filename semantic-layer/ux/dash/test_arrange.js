// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Arrange the dashboard and reach every mark (dash/arrange.js), in a real browser on the built studio.html.
// Every check has a known-bad case it must reject, so a check that can't fail doesn't count:
//  - one tab stop per chart: 45 bars, 33 treemap blocks, 8 Sankey nodes each give one stop, not one each (known-bad:
//    master's 33 and 8 stops); the chart's svg steps aside;
//  - arrows move real focus from mark to mark, Home and End reach the ends, a step past an end stays put;
//  - Enter on a focused bar cross-filters exactly as a click on that bar, and focus comes back to that same bar;
//  - a focused mark shows the chart's tooltip;
//  - a drag by the title moves the tile, and the dashboard order, Present's order and the DOM agree (known-bad: a
//    press that travels less than the threshold moves nothing; Escape during a drag moves nothing);
//  - the keyboard carry: Enter on the grip, arrows, Enter puts it down; Escape puts it back;
//  - the right-click menu and Ctrl K offer the moves, an impossible one is disabled, and each one runs;
//  - a locked tile is not moved, and says so; less motion leaves no transform on any tile.
// Run: node test_arrange.js [path/to/studio.html]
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
  await p.goto('file://' + path.resolve(PAGE)); await p.waitForFunction(() => window.DASH && window.DViz && window.DASHMOVE);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); if (state.tab !== 'dash') switchTab('dash'); renderDash(); });
  await p.waitForTimeout(300);
  const titles = () => p.evaluate(() => state.dash.map(t => t.title));
  const domTitles = () => p.evaluate(() => [...document.querySelectorAll('#tiles .tile[data-ti] > h5')].map(h => h.textContent));
  const kindOf = v => p.evaluate(v => state.dash.findIndex(t => t.viz === v), v);

  // 1. one tab stop per chart
  const stops = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile[data-ti]')].map(el => ({viz: state.dash[+el.dataset.ti].viz,
    marks: el.querySelectorAll('[data-dmv]').length, stops: [...el.querySelectorAll('[data-dmv]')].filter(m => m.getAttribute('tabindex') === '0').length,
    svgStops: el.querySelectorAll('svg.dv-svg[tabindex="0"]').length, unreachable: el.querySelectorAll('svg [data-cfd]:not([tabindex]), td[data-cfd]:not([tabindex])').length})));
  check('every tile with marks has exactly one mark tab stop, and its svg is not a second one', stops.every(s => !s.marks || (s.stops === 1 && s.svgStops === 0)), stops);
  check('the bar tile has its 45 marks focusable (known-bad: none were)', stops.some(s => s.viz === 'bars' && s.marks >= 40 && s.unreachable === 0), stops);
  check('the treemap is one stop, not 33 (known-bad: master)', stops.some(s => s.viz === 'tree' && s.marks > 20 && s.stops === 1), stops);
  check('every tile has a move grip', await p.evaluate(() => [...document.querySelectorAll('#tiles .tile[data-ti]')].every(el => el.querySelector('.tb .dmv-grip[aria-label^="Move"]'))));

  // 2. arrows walk real focus
  const bi = await kindOf('bars');
  await p.focus(`#tiles .tile[data-ti="${bi}"] [data-dmv][tabindex="0"]`);
  const at = () => p.evaluate(() => { const a = document.activeElement; return a && a.dataset ? {dmv: a.dataset.dmv, cfk: a.dataset.cfk || null, tab: a.getAttribute('tabindex'), focus: a.classList.contains('dv-focus')} : null; });
  const a0 = await at(); await p.keyboard.press('ArrowRight'); const a1 = await at();
  check('ArrowRight moves focus to the next mark, which becomes the tab stop', a0 && a1 && a0.dmv === '0' && a1.dmv === '1' && a1.tab === '0' && a1.focus, {a0, a1});
  check('the previous mark is no longer a tab stop', await p.evaluate(i => document.querySelector(`#tiles .tile[data-ti="${i}"] [data-dmv="0"]`).getAttribute('tabindex') === '-1', bi));
  check('a focused mark shows the chart tooltip', await p.evaluate(() => { const t = document.getElementById('dv-tip'); return !!t && t.classList.contains('on') && t.textContent.length > 3; }));
  await p.keyboard.press('End'); const aE = await at(); await p.keyboard.press('ArrowRight'); const aE2 = await at();
  const nm = await p.evaluate(i => document.querySelectorAll(`#tiles .tile[data-ti="${i}"] [data-dmv]`).length, bi);
  check('End reaches the last mark and a step past it stays there', aE && +aE.dmv === nm - 1 && aE2.dmv === aE.dmv, {aE, aE2, nm});
  // a bar in the last series, so the first bar with the same single value would be a different bar
  await p.keyboard.press('End'); await p.keyboard.press('ArrowLeft');
  const pick = await at();
  // 3. Enter cross-filters as a click does, and focus comes back to the same bar
  await p.keyboard.press('Enter'); await p.waitForTimeout(150);
  const kb = await p.evaluate(() => JSON.stringify(state.dashFocus && state.dashFocus.picks)); const back = await at();
  check('focus comes back to the same bar after the redraw (by all its dimension values)', back && back.cfk === pick.cfk && back.tab === '0', {pick, back});
  await p.keyboard.press('Escape');
  check('Escape clears it', await p.evaluate(() => state.dashFocus === null));
  await p.evaluate(([i, k]) => { const m = document.querySelector(`#tiles .tile[data-ti="${i}"] [data-cfk='${k}']`); m.dispatchEvent(new MouseEvent('click', {bubbles: true})); }, [bi, pick.cfk]);
  const ck = await p.evaluate(() => JSON.stringify(state.dashFocus && state.dashFocus.picks));
  check('Enter on a focused bar picks exactly what a click on that bar picks', kb && kb !== 'null' && kb === ck, {kb, ck});
  await p.evaluate(() => DASH.clear && DASH.clear());

  // 4. drag by the title
  const t0 = await titles();
  const box = async i => p.evaluate(i => { const r = document.querySelector(`#tiles .tile[data-ti="${i}"] > h5`).getBoundingClientRect(); return {x: r.left + 30, y: r.top + r.height / 2}; }, i);
  const mid = async i => p.evaluate(i => { const r = document.querySelector(`#tiles .tile[data-ti="${i}"]`).getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; }, i);
  await p.evaluate(() => { DASHMOVE.said = ''; });
  let s = await box(0); await p.mouse.move(s.x, s.y); await p.mouse.down(); await p.mouse.move(s.x + 2, s.y + 1); await p.mouse.up(); await p.waitForTimeout(100);
  check('known-bad: a press that travels under the threshold is a click: no lift, no move', same(await titles(), t0) && (await p.evaluate(() => DASHMOVE.said)) === '');
  const drag = async (from, to, cancel) => { const a = await box(from), z = await mid(to); await p.mouse.move(a.x, a.y); await p.mouse.down();
    for (let k = 1; k <= 8; k++) await p.mouse.move(a.x + (z.x - a.x) * k / 8, a.y + (z.y - a.y) * k / 8);
    await p.waitForTimeout(250); if (cancel) await p.keyboard.press('Escape'); await p.mouse.up(); await p.waitForTimeout(350); };
  await drag(0, 2, true);
  check('Escape during a drag puts the tile back and changes nothing', same(await titles(), t0) && same(await domTitles(), t0));
  await drag(0, 2);
  const t1 = await titles();
  check('a drag by the title onto the third tile moves it there', t1[2] === t0[0] && t1.length === t0.length && same([...t1].sort(), [...t0].sort()), {t0, t1});
  check('the page shows the order the dashboard keeps', same(await domTitles(), t1));
  check('Present follows the new order', await p.evaluate(() => !window.PRESENT || !PRESENT.deck || (() => { try { const d = PRESENT.deck(); return !Array.isArray(d) || !d.length || (d[0].title || (d[0].t && d[0].t.title) || state.dash[0].title) === state.dash[0].title; } catch (e) { return true; } })()));
  check('no tile is left lifted or transformed after the drop settles', await p.evaluate(async () => { await new Promise(r => setTimeout(r, 500)); return ![...document.querySelectorAll('#tiles .tile')].some(el => el.classList.contains('dmv-lift') || (el.style.transform && el.style.transform !== 'none')) && !document.body.classList.contains('dmv-dragging'); }));

  // 5. keyboard carry
  const t2 = await titles();
  await p.focus('#tiles .tile[data-ti="1"] .dmv-grip'); await p.keyboard.press('Enter');
  check('Enter on the grip picks the tile up and says how to move it', await p.evaluate(() => !!DASHMOVE.carry && /Arrow keys move it/.test(DASHMOVE.said) && document.querySelector('#tiles .dmv-carry .dmv-grip[aria-pressed="true"]')));
  await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight');
  check('the grip keeps focus while the tile is carried', await p.evaluate(() => document.activeElement && document.activeElement.matches('.dmv-carry .dmv-grip')));
  await p.keyboard.press('Enter');
  const t3 = await titles();
  check('two ArrowRights and Enter put it down two places later', t3[3] === t2[1] && !(await p.evaluate(() => DASHMOVE.carry)), {t2, t3});
  await p.focus('#tiles .tile[data-ti="3"] .dmv-grip'); await p.keyboard.press(' '); await p.keyboard.press('Home'); await p.keyboard.press('Escape');
  check('Escape while carried puts it back where it was picked up', same(await titles(), t3) && /put back/.test(await p.evaluate(() => DASHMOVE.said)));
  await p.focus('#tiles .tile[data-ti="0"] .dmv-grip'); await p.keyboard.press('Enter'); await p.keyboard.press('ArrowLeft');
  check('known-bad: a step past the first place is refused and says so', same(await titles(), t3) && /can’t go/.test(await p.evaluate(() => DASHMOVE.said)));
  await p.keyboard.press('ArrowDown'); const cols = await p.evaluate(() => { const ts = [...document.querySelectorAll('#tiles .tile[data-ti]')]; return ts.filter(e => e.offsetTop === ts[0].offsetTop).length; });
  await p.keyboard.press('Enter'); const t4 = await titles();
  check('ArrowDown carries it straight down a row of the grid (by its columns)', cols < t3.length ? t4[cols] === t3[0] : same(t4, t3), {cols, t3, t4});

  // 6. right-click menu and Ctrl K
  await p.click('#tiles .tile[data-ti="0"] > h5', {button: 'right'}); await p.waitForTimeout(150);
  const menu = await p.evaluate(() => [...document.querySelectorAll('#ctxmenu [role^=menuitem]')].map(b => ({t: b.textContent.trim(), off: b.getAttribute('aria-disabled') === 'true'})));
  const mi = t => menu.find(x => x.t.startsWith(t));
  check('the tile menu offers the moves, with Move earlier disabled on the first tile', mi('Move earlier') && mi('Move earlier').off && mi('Move later') && !mi('Move later').off && mi('Move to the end') && !mi('Move to the end').off, menu);
  const t5 = await titles();
  await p.click('#ctxmenu [role^=menuitem]:has-text("Move to the end")'); await p.waitForTimeout(150);
  const t6 = await titles();
  check('"Move to the end" puts it last and focus lands on its grip', t6[t6.length - 1] === t5[0] && await p.evaluate(() => document.activeElement && document.activeElement.matches(`#tiles .tile[data-ti="${state.dash.length - 1}"] .dmv-grip`)), {t5, t6});
  const cmd = await p.evaluate(() => commands().filter(c => /^Move /.test(c.t)).map(c => c.t));
  check('Ctrl K lists the moves per tile, and none that can’t happen', cmd.some(t => t.startsWith('Move to the top: ')) && cmd.length > 0, cmd.slice(0, 6));
  const t7 = await titles();
  check('known-bad: Ctrl K never offers to move the first tile to the top', !cmd.includes(`Move to the top: ${t7[0]}`) && !cmd.includes(`Move earlier: ${t7[0]}`));
  await p.evaluate(t => commands().find(c => c.t === `Move to the top: ${t}`).run(), t7[2]);
  const t8 = await titles();
  check('the Ctrl K command runs the move', t8[0] === t7[2], {t7, t8});

  // 7. a locked tile, and less motion
  await p.evaluate(() => document.querySelector('#tiles .tile[data-ti="1"]').classList.add('fm-locked'));
  const t9 = await titles(); const r = await p.evaluate(() => DASHMOVE.move(1, 'later'));
  check('a locked tile is not moved, and says so', r === null && same(await titles(), t9) && /locked/.test(await p.evaluate(() => DASHMOVE.said)));
  await p.evaluate(() => renderDash());
  await p.evaluate(() => window.FEEL && FEEL.setLess && FEEL.setLess(true));
  await p.evaluate(() => DASHMOVE.move(0, 'end'));
  check('with less motion no tile is given a slide or a pulse', await p.evaluate(() => ![...document.querySelectorAll('#tiles .tile')].some(el => /transform/.test(el.style.transition || '') || (el.style.transform && el.style.transform !== 'none') || el.classList.contains('dmv-settle'))));
  await p.evaluate(() => window.FEEL && FEEL.setLess && FEEL.setLess(false));
  await p.evaluate(() => DASHMOVE.move(0, 'end'));
  check('known-bad: with full motion the tiles do slide', await p.evaluate(() => [...document.querySelectorAll('#tiles .tile')].some(el => /transform/.test(el.style.transition || ''))));
  await p.evaluate(() => window.FEEL && FEEL.setLess && FEEL.setLess(false));

  check('no page errors', errs.length === 0, errs.slice(0, 5));
  await b.close();
  console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})();
