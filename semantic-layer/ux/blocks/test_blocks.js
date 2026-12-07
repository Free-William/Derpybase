// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The shared blocks, checked in a real browser on the demo page (a house's heating as rows; nothing about music).
// Every block is worked by pointer and by keyboard, and each has a known-bad case beside it: a change the rule rows
// refuse must leave the row as it was and say so. Run: node semantic-layer/ux/blocks/test_blocks.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'blocks-test-')), PAGE = path.join(TMP, 'demo.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(HERE, 'build_demo.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {BLOCKS_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the demo page builds from its rows', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const src = fs.readFileSync(path.join(HERE, 'blocks.js'), 'utf-8');
  ok(!/innerHTML|insertAdjacentHTML|document\.write|fetch\(|XMLHttpRequest/.test(src), 'blocks.js writes no HTML strings and fetches nothing');
  ok(!/\b(note|midi|tempo|song|clip|mixer|pitch|octave)\b/i.test(src.replace(/\/\/.*$/gm, '')), 'blocks.js has no word of music in its code');
  const browser = await chromium.launch(), errs = [];
  const open = async o => { const c = await browser.newContext(o || {viewport: {width: 1200, height: 900}}), p = await c.newPage(); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); await p.goto('file://' + PAGE); await p.waitForFunction(() => window.DEMO); return p; };
  let p = await open(); const E = (f, a) => p.evaluate(f, a);
  const room = (r, c) => E(([r, c]) => DEMO.R.rooms.find(x => x.room === r)[c], [r, c]);
  const edit = () => E(() => ({text: document.querySelector('#edit').textContent, state: document.querySelector('#edit').dataset.state, n: DEMO.H.length}));
  const sel = (r, param) => `[data-room="${r}"] [data-param="${param}"]`;

  // ---- drawn from rows, and each block says what it is
  const drawn = await E(() => ({dial: document.querySelectorAll('.bk-dial').length, slider: document.querySelectorAll('.bk-slider').length, select: document.querySelectorAll('.bk-select').length, toggle: document.querySelectorAll('.bk-toggle').length, number: document.querySelectorAll('.bk-number').length, cell: document.querySelectorAll('.bk-cell').length, meter: document.querySelectorAll('.bk-meter').length, rooms: DEMO.R.rooms.length, hours: DEMO.R.hours.length}));
  ok(drawn.dial === drawn.rooms && drawn.slider === drawn.rooms && drawn.select === drawn.rooms && drawn.toggle === drawn.rooms && drawn.number === drawn.rooms && drawn.cell === drawn.hours && drawn.meter === 1, 'one block per control row per room, one cell per hours row', drawn);
  const aria = await E(() => { const d = document.querySelector('[data-room=living] .bk-dial'), t = document.querySelector('[data-room=living] .bk-toggle'), c = document.querySelector('[data-room=living] .bk-cell'), m = document.querySelector('.bk-meter'), g = document.querySelector('[data-room=living] .bk-cells');
    return {d: [d.getAttribute('role'), d.getAttribute('aria-label'), d.getAttribute('aria-valuemin'), d.getAttribute('aria-valuemax'), d.getAttribute('aria-valuenow'), d.getAttribute('aria-valuetext'), d.tabIndex], t: [t.getAttribute('role'), t.getAttribute('aria-checked'), t.getAttribute('aria-label')], c: [c.getAttribute('role'), c.getAttribute('aria-pressed'), c.getAttribute('aria-label')], m: [m.getAttribute('role'), m.getAttribute('aria-valuenow'), m.getAttribute('aria-valuetext')], stops: g.querySelectorAll('[tabindex="0"]').length, glabel: g.getAttribute('aria-label')}; });
  ok(aria.d.join('|') === 'slider|Living room target|10|26|21|21 °C|0', 'a dial is a slider to assistive tech, with its range, value and value in words', aria.d);
  ok(aria.t.join('|') === 'switch|true|Living room frost guard' && aria.c.join('|') === 'button|false|Living room heat at 0:00' && aria.m.join('|') === 'meter|24|24 of 40', 'a toggle is a switch, a cell is a pressable button, a meter is a meter', aria);
  ok(aria.stops === 1 && /heating hours/.test(aria.glabel), 'a run of cells is one tab stop with a name', aria);

  // ---- dial: drag shows the row changing live, release makes one edit
  const box = await p.locator(sel('living', 'target')).boundingBox(), cx = box.x + box.width / 2, cy = box.y + 20;
  await p.mouse.move(cx, cy); await p.mouse.down(); await p.mouse.move(cx, cy - 30, {steps: 6});
  const mid = await edit(), midVal = +(await room('living', 'target'));
  ok(mid.state === 'live' && /^rooms · living: target 21 → /.test(mid.text) && midVal > 21 && mid.n === 0, 'while a dial is dragged the bar shows the row and column it is changing, and it is not an edit yet', mid);
  await p.mouse.up(); const done = await edit();
  ok(done.state === 'done' && done.n === 1 && new RegExp('^Living room target ' + midVal + ' °C {2}= {2}rooms · living: target 21 → ' + midVal + '$').test(done.text) && await E(() => document.querySelector('#rows td.hit').textContent) === String(midVal), 'let go, it is one edit, named, and the row shown has the new value marked', done);
  await p.mouse.move(cx, cy); await p.mouse.down(); await p.mouse.up();
  ok((await edit()).n === 1, 'a press with no drag is not an edit');
  // dial: keyboard
  await p.locator(sel('kitchen', 'target')).focus(); await p.keyboard.press('ArrowUp');
  ok(await room('kitchen', 'target') === '19.5', 'Arrow Up steps a dial by its step', await room('kitchen', 'target'));
  await p.keyboard.press('End'); const hi = await room('kitchen', 'target'); await p.keyboard.press('Home'); const lo = await room('kitchen', 'target'); await p.keyboard.press('PageUp'); const pg = await room('kitchen', 'target'); await p.keyboard.press('Delete');
  ok(hi === '26' && lo === '10' && +pg > 11 && +pg < 13 && await room('kitchen', 'target') === '19', 'End, Home and Page Up go to the ends and a tenth; Delete puts the shipped value back', [hi, lo, pg]);
  // known-bad: the Away room may not go above 16
  const n0 = (await edit()).n; await p.locator(sel('bedroom', 'target')).focus(); await p.keyboard.press('End'); const no = await edit();
  ok(await room('bedroom', 'target') === '15' && no.state === 'no' && /^Refused, nothing changed: A room that is Away/.test(no.text) && no.n === n0 && await E(() => document.querySelector('[data-room=bedroom] .bk-dial').getAttribute('aria-valuenow')) === '15', 'a dial turned past what a rule row allows is refused: the row and the dial stay, and the bar says why', no);
  ok(await E(() => document.querySelector('[data-room=bedroom] .bk-dial').classList.contains('bk-no')), 'the refused dial shakes its head');

  // ---- slider
  await p.locator(sel('living', 'fan')).focus(); await p.keyboard.press('ArrowUp');
  ok(await room('living', 'fan') === '45', 'Arrow Up steps a slider by its step');
  await p.locator(sel('kitchen', 'fan')).hover(); await p.mouse.wheel(0, -200);
  ok(await room('kitchen', 'fan') === '60', 'the wheel does nothing to a slider that does not have focus (the page scrolls instead)');
  await p.locator(sel('kitchen', 'fan')).focus(); await p.locator(sel('kitchen', 'fan')).hover(); await p.mouse.wheel(0, -100); await p.waitForTimeout(50);
  ok(+(await room('kitchen', 'fan')) > 60, 'with focus, the wheel moves it', await room('kitchen', 'fan'));
  const sb = await p.locator(sel('study', 'fan')).boundingBox(); await p.mouse.move(sb.x + sb.width / 2, sb.y + 40); await p.mouse.down(); await p.mouse.move(sb.x + sb.width / 2, sb.y + 400, {steps: 5}); await p.mouse.up();
  ok(await room('study', 'fan') === '0', 'a slider dragged far past its end stops at its end', await room('study', 'fan'));

  // ---- select, with its known-bad case
  await p.locator(sel('study', 'mode') + ' select').selectOption('1');
  ok(await room('study', 'mode') === '1' && /Study mode Comfort/.test((await edit()).text), 'a select writes the option picked, and the edit names it in words');
  await p.locator(sel('living', 'mode') + ' select').selectOption('2'); const sno = await edit();
  ok(await room('living', 'mode') === '1' && sno.state === 'no' && await E(() => document.querySelector('[data-room=living] .bk-select select').value) === '1', 'a select set to something a rule refuses goes back to what it was', sno);

  // ---- toggle
  await p.locator(sel('living', 'frost')).click();
  ok(await room('living', 'frost') === '0' && await E(() => document.querySelector('[data-room=living] .bk-toggle').getAttribute('aria-checked')) === 'false', 'a toggle pressed writes off and says so');
  await p.locator(sel('living', 'frost')).focus(); await p.keyboard.press('Space');
  ok(await room('living', 'frost') === '1', 'Space works a toggle');

  // ---- number
  await p.locator(sel('living', 'boost') + ' input').fill('500'); await p.keyboard.press('Tab');
  ok(await room('living', 'boost') === '120' && await E(() => document.querySelector('[data-room=living] .bk-number input').value) === '120', 'a number typed past its range is held to the range', await room('living', 'boost'));

  // ---- cells: press, keys, glide, and the known-bad case
  const heat = () => E(() => DEMO.R.hours.filter(x => +x.heat).length), cellSel = (r, hr) => `[data-room="${r}"] .bk-cell[data-hour="${hr}"]`;
  const h0 = await heat(); await p.locator(cellSel('living', 3)).click();
  ok(await heat() === h0 + 1 && await E(() => document.querySelector('[data-room=living] .bk-cell[data-hour="3"]').getAttribute('aria-pressed')) === 'true' && /hours · living 3:00: heat 0 → 1/.test((await edit()).text), 'a cell pressed turns on, and the edit names its row');
  await p.keyboard.press('ArrowRight'); await p.keyboard.press('Enter');
  ok(await E(() => document.activeElement.dataset.hour) === '4' && await heat() === h0 + 2 && await E(() => document.querySelectorAll('[data-room=living] .bk-cell[tabindex="0"]').length) === 1, 'arrows move along the cells, Enter presses, and there is still one tab stop');
  await p.keyboard.press('End'); const endH = await E(() => document.activeElement.dataset.hour); await p.keyboard.press('Home');
  ok(endH === '23' && await E(() => document.activeElement.dataset.hour) === '0', 'Home and End go to the ends of the run');
  const a = await p.locator(cellSel('study', 1)).boundingBox(), z = await p.locator(cellSel('study', 4)).boundingBox(); await p.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await p.mouse.down(); await p.mouse.move(z.x + z.width / 2, z.y + z.height / 2, {steps: 12}); await p.mouse.up();
  ok(await E(() => [1, 2, 3, 4].every(hr => DEMO.R.hours.find(x => x.room === 'study' && +x.hour === hr).heat === '1')), 'a press dragged across cells sets each one it crosses');
  const filled = await E(() => { let n = 0; for (const el of document.querySelectorAll('[data-room=kitchen] .bk-cell[aria-pressed=false]')){ if (DEMO.R.hours.filter(x => +x.heat).length >= 40) break; el.bkPress(null); n++; } return {n, total: DEMO.R.hours.filter(x => +x.heat).length}; });
  const before = await edit(), offCell = await E(() => { const el = document.querySelector('[data-room=bedroom] .bk-cell[aria-pressed=false]'); el.bkPress(null); return {pressed: el.getAttribute('aria-pressed'), no: el.classList.contains('bk-no')}; }), after = await edit();
  ok(filled.total === 40 && await heat() === 40 && offCell.pressed === 'false' && offCell.no && after.state === 'no' && /at most 40 room-hours/.test(after.text) && after.n === before.n, 'a cell that would break a rule that spans rows is refused and stays off', {filled, offCell, after});
  ok(await E(() => { const m = document.querySelector('.bk-meter'); return m.getAttribute('aria-valuenow') === '40' && m.classList.contains('bk-over'); }), 'the meter follows the rows and marks its warning level');

  // ---- undo repaints the blocks from the rows
  const un = await E(() => { const n = DEMO.H.length; while (DEMO.H.length) DEMO.undo(); const d = document.querySelector('[data-room=living] .bk-dial'); return {n, now: d.getAttribute('aria-valuenow'), row: DEMO.R.rooms[0].target, cells: document.querySelectorAll('.bk-cell[aria-pressed=true]').length, on: DEMO.R.hours.filter(x => +x.heat).length}; });
  ok(un.n > 10 && un.now === '21' && un.row === '21' && un.cells === un.on && un.on === 24, 'Undo walks every edit back and the blocks repaint from the rows', un);

  // ---- the protocol: cues go to a feel layer when there is one, and nothing breaks when there is not
  const cues = await E(() => { const log = []; window.FEEL = {play: n => log.push(n)}; const t = document.querySelector('[data-room=kitchen] .bk-toggle'); t.click(); t.click(); delete window.FEEL; t.click(); t.click(); return log; });
  ok(cues.join() === 'toggle,toggle', 'a block plays its cue through window.FEEL when the page has one, and is silent when it does not', cues);
  const unit = await E(() => { const B = window.BLOCKS, c = {lo: 20, hi: 20000, step: 1, unit: 'Hz', curve: 'log'}; let bad = null; try { B.make({kind: 'wheel'}, {get: () => 0}); } catch (e) { bad = e.message; }
    return {mid: B.fromNorm(c, .5), back: +B.toNorm(c, B.fromNorm(c, .5)).toFixed(2), ends: [B.fromNorm(c, -1), B.fromNorm(c, 2)], words: [B.fmt(c, 440), B.fmt(c, 2500), B.fmt({step: .01, unit: 's'}, .25), B.fmt({kind: 'select', options: 'a|b|c'}, 1)], bad, kinds: B.kinds}; });
  ok(Math.abs(unit.mid - 632) < 2 && unit.back === .5 && unit.ends.join() === '20,20000' && unit.words.join('|') === '440 Hz|2.50 kHz|250 ms|b', 'a log curve puts the middle of the dial at the geometric middle, holds the ends, and values read in words', unit);
  ok(/no block of kind "wheel"/.test(unit.bad || '') && /dial/.test(unit.bad), 'asking for a kind of block that does not exist is refused, naming the kinds there are', unit.bad);

  // ---- less motion
  await p.context().close(); p = await open({viewport: {width: 1200, height: 900}, reducedMotion: 'reduce'});
  const calm = await p.evaluate(() => { const d = document.querySelector('[data-room=bedroom] .bk-dial'); d.focus(); d.dispatchEvent(new KeyboardEvent('keydown', {key: 'End', bubbles: true})); return {no: d.classList.contains('bk-no'), anim: getComputedStyle(d).animationName, svg: getComputedStyle(d.querySelector('svg')).transitionDuration, knob: getComputedStyle(document.querySelector('.bk-track b')).transitionDuration}; });
  ok(calm.no && calm.anim === 'none' && /^0s/.test(calm.svg) && /^0s/.test(calm.knob), 'with less motion asked for nothing eases or shakes; the refusal is still said in words', calm);
  await p.context().close(); p = await open({viewport: {width: 390, height: 800}});
  ok(await p.evaluate(() => document.documentElement.scrollWidth) <= 392, 'at phone width the demo does not scroll sideways', await p.evaluate(() => document.documentElement.scrollWidth));
  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.error('CRASH', e); process.exit(1); });
