// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft's arrangement and browser, checked in a real browser on a page built with only those two views. Each
// check has its known-bad case beside it: a move that must write one edit sits next to an overlapping move that must
// write none. Run: node modules/groovy/loft/views/test_arrange.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const BUILD = path.join(__dirname, '..', 'build.py'), DIR = fs.mkdtempSync(path.join(os.tmpdir(), 'arrange-test-')), PAGE = path.join(DIR, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_VIEWS: 'arrange,browser', LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes a page with the two views', built.stdout + built.stderr);
  const browser = await chromium.launch(), errs = [];
  const open = async (w, h, opts) => { const ctx = await browser.newContext(Object.assign({viewport: {width: w, height: h}}, opts || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + PAGE); await p.waitForFunction(() => window.LOFT && document.querySelector('.ar-clip')); return p; };
  const p = await open(1440, 900);
  await p.evaluate(() => { document.querySelector('.lf-app').style.setProperty('--dock-h', '170px'); LOFT.emit('resize'); });
  const ev = (f, a) => p.evaluate(f, a);
  const clip = id => ev(id => LOFT.find('clips', {clip: id}), id);
  const idOf = (track, bar) => ev(([t, b]) => (LOFT.R.clips.find(c => c.track === t && +c.bar === b) || {}).clip, [track, bar]);
  const head = () => ev(() => LOFT.history.head);
  const box = async id => { const el = p.locator(`.ar-clip[data-clip="${id}"]`); await el.evaluate(e => { e.closest('.ar-lane').scrollIntoView({block: 'center', inline: 'nearest'}); document.querySelector('.ar-scroll').scrollLeft = 0; }); return el.boundingBox(); };
  const ppb = () => ev(() => LOFT.arrange.state.ppb);
  const toast = () => ev(() => { const t = document.querySelector('.lf-toast'); return t.hidden ? '' : t.textContent; });
  const reset = () => ev(() => { LOFT.reset(); LOFT.seek(0); document.querySelector('.lf-toast').hidden = true; });
  async function drag(id, dx, dy, o){ o = o || {}; const b = await box(id), x = o.edge === 'r' ? b.x + b.width - 3 : o.edge === 'l' ? b.x + 3 : b.x + Math.min(20, b.width / 2), y = b.y + b.height / 2;
    await p.mouse.move(x, y); if (o.mod) await p.keyboard.down(o.mod); await p.mouse.down(); await p.mouse.move(x + dx / 2, y + (dy || 0) / 2, {steps: 3}); await p.mouse.move(x + dx, y + (dy || 0), {steps: 3}); if (o.mid) await o.mid(); await p.mouse.up(); if (o.mod) await p.keyboard.up(o.mod); }

  // ---- 1. drawn from rows
  const drawn = await ev(() => { const pp = LOFT.arrange.state.ppb; return {n: document.querySelectorAll('.ar-clip').length, rows: LOFT.R.clips.length, lanes: document.querySelectorAll('.ar-lane').length, tracks: LOFT.R.tracks.length,
    wrong: LOFT.R.clips.filter(c => { const el = document.querySelector(`.ar-clip[data-clip="${c.clip}"]`); return !el || el.closest('.ar-lane').dataset.track !== c.track || Math.abs(parseFloat(el.style.left) - ((c.bar - 1) * pp + 1)) > .5 || Math.abs(parseFloat(el.style.width) - (c.bars * pp - 2)) > .5; }).map(c => c.clip),
    colour: (() => { const c = LOFT.R.clips[0], el = document.querySelector(`.ar-clip[data-clip="${c.clip}"]`); return [getComputedStyle(el).getPropertyValue('--pc').trim(), LOFT.find('patterns', {pattern: c.pattern}).color]; })(),
    labels: [...document.querySelectorAll('.ar-clip')].every(e => e.getAttribute('aria-label') && e.getAttribute('role') === 'button'), tabstops: document.querySelectorAll('.ar-clip[tabindex="0"]').length,
    notePaths: [...document.querySelectorAll('.ar-clip:not(.ar-empty) .ar-notes path')].filter(x => !x.getAttribute('d')).length}; });
  ok(drawn.n === drawn.rows && drawn.n === 47, 'one clip is drawn per clips row', drawn);
  ok(drawn.lanes === drawn.tracks, 'one lane per tracks row', drawn);
  ok(!drawn.wrong.length, 'every clip sits on its row\'s track, bar and length', drawn.wrong);
  ok(drawn.colour[0] === drawn.colour[1], 'a clip wears its pattern\'s colour', drawn.colour);
  ok(drawn.labels && drawn.tabstops === 1, 'clips are named buttons and the lanes are one tab stop', drawn);
  ok(drawn.notePaths === 0, 'a clip with notes draws them', drawn.notePaths);

  // ---- 2. move: one gesture, one edit; an overlap is refused and nothing changes
  const P = await ppb(); let id = await idOf('kick', 13), h0 = await head();
  await drag(id, 2 * P, 0);
  ok((await clip(id)).bar === '15' && (await head()) === h0 + 1, 'dragging a clip two bars right moves its row and writes one edit', [await clip(id), await head()]);
  ok(/Move Lift on Kick to bars 15 to 18/.test(await ev(() => LOFT.history.groups[LOFT.history.head - 1].label)), 'the edit says what moved where', await ev(() => LOFT.history.groups[LOFT.history.head - 1].label));
  const before = await ev(() => JSON.stringify(LOFT.R.clips)); id = await idOf('kick', 1); h0 = await head();
  await drag(id, 2 * P, 0, {mid: async () => { ok(await ev(id => document.querySelector(`.ar-clip[data-clip="${id}"]`).classList.contains('ar-bad'), id), 'while it hangs over another clip it is marked'); }});
  ok((await ev(() => JSON.stringify(LOFT.R.clips))) === before && (await head()) === h0, 'known-bad: a move onto another clip is refused and no row changes', await clip(id));
  ok(/overlap/.test(await toast()), 'and the refusal says why in words', await toast());
  ok((await ev(() => document.querySelectorAll('.ar-clip').length)) === 47, 'and the lanes are redrawn from the rows');
  id = await idOf('lead', 13); await drag(id, 0, -3 * 36);   // three lanes up: lead -> shaker (free at 13..16)
  ok((await clip(id)).track !== 'lead', 'dragging a clip up moves it to another track', await clip(id));
  await reset();

  // ---- 3. stretch, from either edge
  id = await idOf('snare', 13); h0 = await head(); await drag(id, 2 * P, 0, {edge: 'r'});
  ok((await clip(id)).bars === '6' && (await clip(id)).bar === '13' && (await head()) === h0 + 1, 'dragging the right edge makes the clip longer', await clip(id));
  id = await idOf('snare', 5); await drag(id, -2 * P, 0, {edge: 'l'});
  ok((await clip(id)).bar === '3' && (await clip(id)).bars === '10', 'dragging the left edge moves the start and keeps the end', await clip(id));
  id = await idOf('kick', 5); const b4 = await ev(() => JSON.stringify(LOFT.R.clips)); await drag(id, 3 * P, 0, {edge: 'r'});
  ok((await ev(() => JSON.stringify(LOFT.R.clips))) === b4, 'known-bad: stretching into the next clip is refused');
  await reset();

  // ---- 4. copy with Ctrl-drag; split at the playhead
  id = await idOf('lead', 13); await drag(id, -8 * P, 0, {mod: 'Control'});
  const copies = await ev(() => LOFT.R.clips.filter(c => c.track === 'lead').map(c => [c.bar, c.bars, c.pattern]));
  ok(copies.length === 4 && copies.some(c => c[0] === '5' && c[2] === 'lift') && copies.some(c => c[0] === '13'), 'Ctrl-drag leaves the clip where it was and adds a copy', copies);
  ok((await ev(() => LOFT.R.clips.length)) === 48 && (await ev(() => LOFT.problems(LOFT.R).length)) === 0, 'the copy is a new, valid clips row');
  await reset();
  id = await idOf('kick', 5); await ev(() => LOFT.seek(8 * 16)); await p.locator(`.ar-clip[data-clip="${id}"]`).focus(); await p.keyboard.press('s');
  const parts = await ev(() => LOFT.R.clips.filter(c => c.track === 'kick' && c.pattern === 'groove').map(c => [c.bar, c.bars]));
  ok(parts.length === 2 && parts.some(c => c[0] === '5' && c[1] === '4') && parts.some(c => c[0] === '9' && c[1] === '4'), 'S splits the clip at the playhead into two rows', parts);
  await ev(() => LOFT.seek(0)); h0 = await head(); await p.locator(`.ar-clip[data-clip="${id}"]`).focus(); await p.keyboard.press('s');
  ok((await head()) === h0 && /playhead/.test(await toast()), 'known-bad: a split with the playhead outside the clip is refused in words', await toast());
  await reset();

  // ---- 5. keyboard: roving focus, move, stretch, mute, delete, menu
  id = await idOf('kick', 1); await p.locator(`.ar-clip[data-clip="${id}"]`).focus(); await p.keyboard.press('ArrowRight');
  ok((await ev(() => document.activeElement.dataset.clip)) === await idOf('kick', 5), 'Right moves focus to the next clip on the track');
  await p.keyboard.press('ArrowDown');
  ok((await ev(() => (LOFT.find('clips', {clip: document.activeElement.dataset.clip}) || {}).track)) === 'snare', 'Down moves focus to the nearest clip on the next track');
  id = await idOf('kick', 13); await p.locator(`.ar-clip[data-clip="${id}"]`).focus(); h0 = await head(); await p.keyboard.press('Alt+ArrowRight');
  ok((await clip(id)).bar === '14' && (await head()) === h0 + 1 && (await ev(() => document.activeElement.dataset.clip)) === id, 'Alt+Right moves the clip a bar and keeps focus on it', await clip(id));
  await p.keyboard.press('Shift+ArrowRight'); ok((await clip(id)).bars === '5', 'Shift+Right makes it a bar longer', await clip(id));
  await p.keyboard.press('Shift+ArrowLeft'); await p.keyboard.press('Shift+ArrowLeft'); ok((await clip(id)).bars === '3', 'Shift+Left makes it shorter', await clip(id));
  await p.keyboard.press('m'); ok((await clip(id)).mute === '1' && await ev(id => document.querySelector(`.ar-clip[data-clip="${id}"]`).classList.contains('ar-muted'), id), 'M mutes the clip (the row and the look)');
  ok((await ev(() => LOFT.notesAt(14 * 16).filter(n => n.channel === 'kick').length)) === 0, 'and a muted clip plays nothing');
  await p.keyboard.press('m'); ok((await ev(() => LOFT.notesAt(14 * 16).filter(n => n.channel === 'kick').length)) > 0, 'known-bad: unmuted, the same step plays the kick');
  await p.keyboard.press('Shift+F10');
  const menu = await ev(() => [...document.querySelectorAll('.lf-menu button')].map(b => b.textContent));
  ok(menu.some(t => /Mute/.test(t)) && menu.some(t => /Split/.test(t)) && menu.some(t => /Delete/.test(t)) && menu.filter(t => /^(✓ )?Play /.test(t)).length === 6, 'Shift+F10 opens the clip menu: mute, copy, split, a pattern list, delete', menu);
  await p.keyboard.press('Escape'); ok((await ev(() => !document.querySelector('.lf-menu') && document.activeElement.dataset.clip)) === id, 'Esc closes it and gives focus back');
  const n0 = await ev(() => LOFT.R.clips.length); await p.keyboard.press('Delete');
  ok((await ev(() => LOFT.R.clips.length)) === n0 - 1 && !(await clip(id)) && (await ev(() => !!document.activeElement.dataset.clip)), 'Delete removes the row and focus lands on a neighbour');
  ok((await ev(() => LOFT.notesAt(14 * 16).filter(n => n.channel === 'kick').length)) === 0, 'and the song no longer plays it');

  // ---- 6. undo walks every edit back to the shipped rows
  await ev(() => { while (LOFT.history.head) LOFT.undo(); });
  ok(await ev(() => { const norm = rows => JSON.stringify(rows.map(r => LOFT.COLS.clips.map(c => r[c]).join('|')).sort()); return norm(LOFT.R.clips) === norm(LOFT.SHIPPED.clips); }), 'undo restores the shipped clips, row for row');
  ok((await ev(() => document.querySelectorAll('.ar-clip').length)) === 47, 'and the lanes show them');
  await reset();

  // ---- 7. new clips: double-click, and a pattern dropped from the browser
  const lane = async (t, bar) => { const l = p.locator(`.ar-lane[data-track="${t}"]`); await l.evaluate(e => { e.scrollIntoView({block: 'center', inline: 'start'}); document.querySelector('.ar-scroll').scrollLeft = 0; }); const b = await l.boundingBox(); return {x: b.x + (bar - .5) * P, y: b.y + b.height / 2, lx: (bar - .5) * P, ly: b.height / 2}; };
  let at = await lane('ohat', 1); await p.mouse.dblclick(at.x, at.y);
  let made = await ev(() => LOFT.R.clips.filter(c => c.track === 'ohat' && c.bar === '1')[0]);
  ok(made && made.bars === '4' && (await ev(() => LOFT.R.clips.length)) === 48, 'a double-click on an empty lane adds a clip row there', made);
  await reset();
  ok((await ev(() => document.querySelectorAll('.br-item').length)) > 0 && (await ev(() => document.querySelectorAll('.br-folder').length)) === 5, 'the browser has a folder per table');
  at = await lane('ohat', 5);
  await p.dragAndDrop('.br-item[data-table="patterns"][data-key="break"]', '.ar-lane[data-track="ohat"]', {targetPosition: {x: at.lx, y: at.ly}});
  made = await ev(() => LOFT.R.clips.filter(c => c.track === 'ohat' && c.bar === '5')[0]);
  ok(made && made.pattern === 'break' && made.bars === '4', 'a pattern dragged from the browser onto a lane makes a clips row at that bar', made);
  at = await lane('kick', 6); h0 = await head();
  await p.dragAndDrop('.br-item[data-table="patterns"][data-key="break"]', '.ar-lane[data-track="kick"]', {targetPosition: {x: at.lx, y: at.ly}});
  ok((await head()) === h0 && /one clip at a time/.test(await toast()), 'known-bad: a pattern dropped on a taken bar is refused in words', await toast());
  await reset();
  await ev(() => { LOFT.select('track', 'ohat'); LOFT.seek(0); }); await p.locator('.br-item[data-table="patterns"][data-key="outro"]').focus(); await p.keyboard.press('Enter');
  made = await ev(() => LOFT.R.clips.filter(c => c.track === 'ohat' && c.bar === '1')[0]);
  ok(made && made.pattern === 'outro', 'the keyboard path: Enter on a pattern adds it to the selected track at the playhead', made);
  await p.locator('.br-item[data-table="patterns"][data-key="outro"]').focus(); await p.keyboard.press('ArrowDown');
  ok((await ev(() => document.activeElement.getAttribute('role'))) === 'treeitem' && (await ev(() => document.querySelectorAll('.br-tree [tabindex="0"]').length)) === 1, 'the tree is one tab stop with a roving focus');
  await p.locator('.br-folder[data-folder="sounds"]').focus(); await p.keyboard.press('ArrowRight');
  ok((await ev(() => document.querySelectorAll('.br-item[data-table="sounds"]').length)) === await ev(() => LOFT.R.sounds.length), 'Right opens a folder: one item per sounds row');
  await p.fill('.br-search', 'kick'); ok((await ev(() => [...document.querySelectorAll('.br-item')].every(i => /kick|tom|conga/i.test(i.textContent)))) && (await ev(() => document.querySelectorAll('.br-item').length)) >= 2, 'search narrows the tree', await ev(() => [...document.querySelectorAll('.br-item b')].map(b => b.textContent)));
  await p.fill('.br-search', '');
  ok(await ev(() => LOFT.arrange.setSound('kick', 'kick_deep')) && (await ev(() => LOFT.find('channels', {channel: 'kick'}).sound)) === 'kick_deep', 'a sound of the same kind can be put on a track (channels.sound)');
  h0 = await head(); ok(!(await ev(() => LOFT.arrange.setSound('kick', 'bass_buzz'))) && (await head()) === h0 && /bass sound/.test(await toast()), 'known-bad: a bass sound on a drum track is refused in words', await toast());
  ok(!(await ev(() => LOFT.arrange.setSound('keys', 'lead_blip'))) && /instrument/.test(await toast()), 'known-bad: a sound on an instrument track is refused', await toast());
  await reset();

  // ---- 8. the ruler: seek, and drag out a loop
  const rb = await p.locator('.ar-ruler').boundingBox();
  await p.mouse.click(rb.x + 6.5 * P, rb.y + 10); ok((await ev(() => LOFT.pos())) === 6 * 16, 'a click on the ruler moves the playhead to that bar', await ev(() => LOFT.pos()));
  h0 = await head(); await p.mouse.move(rb.x + 8.5 * P, rb.y + 10); await p.mouse.down(); await p.mouse.move(rb.x + 10 * P, rb.y + 10, {steps: 3}); await p.mouse.move(rb.x + 11.5 * P, rb.y + 10, {steps: 3}); await p.mouse.up();
  const loop = await ev(() => [LOFT.val('song', 'loop_from'), LOFT.val('song', 'loop_to'), LOFT.val('song', 'loop')]);
  ok(loop[0] === 9 && loop[1] === 12 && loop[2] === 1 && (await head()) === h0 + 1, 'a drag on the ruler sets the loop range in params and turns the loop on, as one edit', loop);
  ok(JSON.stringify(await ev(() => LOFT.songRange())) === '[128,192]', 'and the song plays that range', await ev(() => LOFT.songRange()));
  await p.locator('.ar-ruler').focus(); await p.keyboard.press('Home'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('[');
  ok((await ev(() => LOFT.val('song', 'loop_from'))) === 3, 'on the ruler, arrows move the playhead and [ starts the loop there', await ev(() => LOFT.val('song', 'loop_from')));
  await ev(() => { const i = document.querySelector('.ar-len input'); i.value = '12'; i.dispatchEvent(new Event('change')); });
  ok((await ev(() => LOFT.val('song', 'bars'))) === 32 && /can't end before/.test(await toast()), 'known-bad: the song can\'t be made shorter than its last clip', await toast());
  await ev(() => { const i = document.querySelector('.ar-len input'); i.value = '40'; i.dispatchEvent(new Event('change')); });
  ok((await ev(() => LOFT.val('song', 'bars'))) === 40 && (await ev(() => document.querySelector('.ar-lane').style.width)) === 40 * P + 'px', 'a longer song makes the lanes longer', await ev(() => document.querySelector('.ar-lane').style.width));
  await reset();

  // ---- 9. track heads: mute and solo are strips rows
  await p.locator('.ar-head[data-track="bass"] .ar-ms').first().click();
  ok((await ev(() => LOFT.find('strips', {strip: 'bass'}).mute)) === '1' && (await p.locator('.ar-head[data-track="bass"] .ar-ms').first().getAttribute('aria-pressed')) === 'true', 'the M button writes strips.mute and shows it');
  await p.locator('.ar-head[data-track="hat"] .ar-solo').click();
  ok((await ev(() => LOFT.find('strips', {strip: 'hat'}).solo)) === '1' && (await ev(() => document.querySelector('.ar-head[data-track="kick"]').classList.contains('ar-quiet'))), 'S writes strips.solo and the other tracks show as silenced');
  await reset();

  // ---- 10. an automation lane: the points are automation rows
  await p.locator('.ar-head[data-track="bass"] .ar-autob').click();
  const pts = await ev(() => [document.querySelectorAll('.ar-auto[data-track="bass"] .ar-pt').length, LOFT.R.automation.filter(a => a.owner === 'bass#1').length]);
  ok(pts[0] === pts[1] && pts[0] === 6, 'the lane shows one point per automation row', pts);
  const ab = await p.locator('.ar-auto[data-track="bass"]').boundingBox(); h0 = await head();
  await p.mouse.dblclick(ab.x + 9 * P, ab.y + 12);
  ok((await ev(() => LOFT.R.automation.filter(a => a.owner === 'bass#1').length)) === 7 && (await head()) === h0 + 1 && !!(await ev(() => LOFT.find('automation', {owner: 'bass#1', param: 'cutoff', bar: '10'}))), 'a double-click adds a point (a row) at that bar', await ev(() => LOFT.R.automation.filter(a => a.owner === 'bass#1')));
  const v0 = +(await ev(() => LOFT.find('automation', {owner: 'bass#1', param: 'cutoff', bar: '10'}).value)), pb = await p.locator('.ar-auto[data-track="bass"] .ar-pt[data-bar="10"]').boundingBox();
  await p.mouse.move(pb.x + 7, pb.y + 7); await p.mouse.down(); await p.mouse.move(pb.x + 7, pb.y + 20, {steps: 3}); await p.mouse.move(pb.x + 7, pb.y + 30, {steps: 3}); await p.mouse.up();
  const v1 = +(await ev(() => LOFT.find('automation', {owner: 'bass#1', param: 'cutoff', bar: '10'}).value));
  ok(v1 < v0 && (await head()) === h0 + 2, 'dragging a point down lowers its value, as one edit', [v0, v1]);
  ok(Math.abs((await ev(() => LOFT.autoAt(10)['bass#1|cutoff'])) - v1) < 1e-6, 'and the engine reads the new value at that bar');
  await p.locator('.ar-auto[data-track="bass"] .ar-pt[data-bar="10"]').focus(); await p.keyboard.press('Delete');
  ok((await ev(() => LOFT.R.automation.filter(a => a.owner === 'bass#1').length)) === 6, 'Delete on a point removes its row');
  await p.locator('.ar-auto[data-track="bass"] .ar-pt[data-bar="5"]').focus(); h0 = await head(); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft');
  ok(!!(await ev(() => LOFT.find('automation', {owner: 'bass#1', param: 'cutoff', bar: '4'}))), 'arrows move a point a quarter bar at a time');
  await p.locator('.ar-auto[data-track="bass"] .ar-pt[data-bar="4"]').focus(); for (let i = 0; i < 12; i++) await p.keyboard.press('ArrowLeft');
  ok((await ev(() => LOFT.R.automation.filter(a => a.owner === 'bass#1' && a.bar === '1').length)) === 1 && (await ev(() => LOFT.problems(LOFT.R).length)) === 0, 'known-bad: a point can\'t land on another point\'s bar (the key rule refuses it)', await ev(() => LOFT.R.automation.filter(a => a.owner === 'bass#1').map(a => a.bar)));
  await reset();

  // ---- 11. the map above the ruler is Studio's chart engine
  const mini = await ev(() => ({cells: document.querySelectorAll('.ar-minichart svg rect.dv-cell, .ar-minichart svg [class*=dv-cell]').length, refused: !!document.querySelector('.ar-minichart .lf-refused'), n: LOFT.refusals.length}));
  ok(!mini.refused && mini.cells > 100, 'the whole-song map is a heat mark drawn by Studio\'s chart engine', mini);
  const cells0 = mini.cells; await ev(() => LOFT.edit('test', R => { R.clips = R.clips.filter(c => c.track !== 'hat'); })); await p.waitForTimeout(50);
  ok((await ev(() => document.querySelectorAll('.ar-minichart svg [class*=dv-cell]').length)) < cells0, 'and it is redrawn when the rows change');
  const no = await ev(() => { const el = document.createElement('div'); const r = LOFT.chart(el, [{track: 'a', bar: '1', bars: 4}], {dims: ['track', 'bar'], meas: ['bars']}, {mark: 'interval', y: ['bars']}); return [r.refused, LOFT.refusals.length]; });
  ok(!!no[0] && no[1] === mini.n + 1, 'known-bad: asked for an interval mark, the engine says no in words and the Loft keeps the refusal', no);
  await reset();
  const vb = await p.locator('.ar-miniwrap').boundingBox(); await ev(() => LOFT.arrange.zoom(80)); await p.mouse.click(vb.x + vb.width * .8, vb.y + 20);
  ok((await ev(() => document.querySelector('.ar-scroll').scrollLeft)) > 500 && Math.abs((await ev(() => LOFT.pos())) / 16 - 25) <= 1, 'a click on the map scrolls the lanes there and moves the playhead', [await ev(() => document.querySelector('.ar-scroll').scrollLeft), await ev(() => LOFT.pos())]);
  await ev(() => LOFT.arrange.zoom(36)); await reset();

  // ---- 12. playing: the playhead moves; with less motion nothing pulses
  await ev(() => LOFT.play(0)); await p.waitForTimeout(700);
  const run = await ev(() => ({pos: LOFT.pos(), x: document.querySelector('.ar-playhead').style.transform, hit: document.querySelectorAll('.ar-clip.ar-hit').length}));
  ok(run.pos > 1 && /translateX\((?!166\.0px)/.test(run.x) && run.hit > 0, 'while the song plays the playhead moves and sounding clips pulse', run);
  await ev(() => LOFT.stop());
  const calm = await open(1440, 900, {reducedMotion: 'reduce'}); await calm.evaluate(() => LOFT.play(0)); await calm.waitForTimeout(600);
  const still = await calm.evaluate(() => ({calm: LOFT.calm(), hit: document.querySelectorAll('.ar-clip.ar-hit').length, x: document.querySelector('.ar-playhead').style.transform, tr: getComputedStyle(document.querySelector('.ar-clip')).transitionDuration}));
  ok(still.calm && still.hit === 0 && /^0s/.test(still.tr), 'with reduced motion no clip pulses or eases', still);
  await calm.evaluate(() => LOFT.stop()); await calm.close();

  // ---- 13. a phone: no sideways page scroll, and the lanes scroll inside themselves
  const ph = await open(390, 800), phone = await ph.evaluate(() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, inner: document.querySelector('.ar-scroll').scrollWidth > document.querySelector('.ar-scroll').clientWidth, names: [...document.querySelectorAll('.ar-nm b')].every(b => b.scrollWidth <= b.clientWidth + 1)}));
  ok(phone.sw <= phone.cw, 'at 390 px the page has no sideways scroll', phone); ok(phone.inner && phone.names, 'the lanes scroll inside the panel and track names fit', phone);
  await ph.close();
  ok(!errs.length, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(DIR, {recursive: true, force: true});
  console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
})().catch(e => { console.log('CRASH ' + (e.stack || e)); process.exit(1); });
