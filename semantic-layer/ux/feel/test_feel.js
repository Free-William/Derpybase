// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The feel layer, in a real browser on the built studio.html: sound is off until asked for and never changes a
// number; the wave reaches exactly the tiles the filter reaches and refuses at the ones it can't; less motion draws
// nothing that moves; themes are rows and every one of them passes the contrast audit on three tabs; a tile can
// carry its own theme; the recording's soundtrack is the page's own log.
// Run: node test_feel.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const QUICK = process.env.FEEL_QUICK === '1'; // the mutation run skips the slow all-themes audit unless it is the target
const MUTED = .15; // an 8 kHz hiss's peak over a low note's, after the master low-pass
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); } };
(async () => {
  const browser = await chromium.launch();
  const open = async (o = {}) => { const ctx = await browser.newContext(Object.assign({viewport: {width: 1600, height: 1000}}, o)); const p = await ctx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message));
    await p.goto('file://' + path.resolve(PAGE) + '#dash'); await p.waitForFunction(() => window.FEEL && document.querySelectorAll('#tiles .tile').length > 0); await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); }); return p; };
  const tileText = p => p.evaluate(() => [...document.querySelectorAll('#tiles .tile')].map(t => [...t.querySelectorAll('td')].map(x => x.textContent).join('|') + [...t.querySelectorAll('svg text')].map(x => x.textContent).join('|')));
  const clickBlock = async p => { const e = await p.$('#tiles .tile[data-ti="1"] [data-cfd="specialty"]'), b = await e.boundingBox(); await p.mouse.click(b.x + b.width - 5, b.y + b.height / 2); }; // the right edge: clear of the block's label
  const hwBar = async p => { const bars = await p.$$('#tiles .tile[data-ti="0"] [data-dv][data-cfd="payer"][data-cfv="HW"]'); return bars[Math.floor(bars.length * .55)]; };

  // ---- 1. defaults: quiet, and the page is the page
  let p = await open();
  ok(await p.evaluate(() => FEEL.sound === false && FEEL.log.length === 0), 'sound is off by default');
  ok(await p.evaluate(() => document.getElementById('feelsound').getAttribute('aria-pressed') === 'false' && /Sound off/.test(document.getElementById('feelsound').textContent)), 'the sound button says it is off');
  ok(await p.evaluate(() => FEEL.theme === 'studio' && FEEL.varied), 'the default theme is Studio, with varied colours on');
  // less eggshell: each area and each chart has its own colour, from surfaces.csv; switched off, the page is as it was
  const V = await p.evaluate(() => { const bg = () => getComputedStyle(document.body).backgroundColor, out = {tabs: {}, tiles: [...document.querySelectorAll('#tiles .tile')].map(t => getComputedStyle(t).backgroundColor)};
    for (const t of ['dash', 'build', 'flows', 'hybrids']){ switchTab(t); out.tabs[t] = bg(); } switchTab('dash'); FEEL.setVaried(false); out.off = {bg: bg(), look: document.body.dataset.feelLook || '', tile: getComputedStyle(document.querySelector('#tiles .tile')).backgroundColor}; FEEL.setVaried(true); return out; });
  ok(new Set(Object.values(V.tabs)).size === 4 && new Set(V.tiles).size === 4, 'Build, Dashboard, Flows and Hybrids each have their own colour, and so does each of the four charts', V);
  ok(V.off.look === '' && V.off.bg === 'rgb(246, 245, 242)' && V.off.tile === 'rgb(255, 255, 255)', 'with Varied colours off the page and its tiles are the plain default', V.off);
  ok(await p.evaluate(() => { FEEL.setTheme('amber'); const one = new Set([...document.querySelectorAll('#tiles .tile')].map(t => getComputedStyle(t).backgroundColor)).size; FEEL.setTheme('studio'); return one === 1; }), 'a theme with its own colours wins over the varied ones');
  await p.waitForTimeout(700); const base = await tileText(p);
  await (await hwBar(p)).click(); await p.waitForTimeout(900);
  ok(await p.evaluate(() => FEEL.log.length === 0), 'with sound off a cross-filter logs and plays nothing');
  ok(await p.evaluate(() => typeof AudioContext === 'undefined' || !FEEL.log.length), 'no audio is started while sound is off');
  const W1 = await p.evaluate(() => ({w: FEEL.lastWave, plans: state.dash.map(DASH.plan).map(x => ({cf: !!x.cf, src: x.src, not: !!x.cfNot}))}));
  ok(W1.w && W1.w.hits === W1.plans.filter(x => x.cf).length && W1.w.hits === 3, 'the wave lands on exactly the tiles the cross-filter reaches', W1);
  ok(W1.w && W1.w.cant === 0, 'and refuses nowhere when every tile can use it', W1);
  ok(await p.evaluate(() => [...document.querySelectorAll('#tiles .tile')].every(t => !/feel-/.test(t.className)) && !document.querySelector('#tiles [class*="feel-"]')), 'the wave adds no class to the page’s tiles or badges');
  const filtered = await tileText(p);
  await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  ok(JSON.stringify(await tileText(p)) === JSON.stringify(base), 'after Escape every tile shows what it showed before (feel changes no number)');
  // the same pick with the layer switched to Quiet gives the same tiles
  await p.evaluate(() => FEEL.setTheme('quiet')); await (await hwBar(p)).click(); await p.waitForTimeout(500);
  ok(JSON.stringify(await tileText(p)) === JSON.stringify(filtered), 'the Quiet theme shows the same filtered numbers as Studio');
  ok(await p.evaluate(() => !document.querySelector('#feelfx .feel-line') && FEEL.lastWave.lines === 0), 'Quiet draws no wave lines', await p.evaluate(() => FEEL.lastWave));
  await p.keyboard.press('Escape'); await p.waitForTimeout(200); await p.evaluate(() => FEEL.setTheme('studio'));

  // ---- 1b. calm by default: with sound on, a filter is one cue (no note per tile), and presses, tabs and menus make none
  await p.evaluate(() => { FEEL.setSound(true); FEEL.log.length = 0; });
  await (await hwBar(p)).click(); await p.waitForTimeout(700);
  await p.evaluate(() => { switchTab('build'); switchTab('dash'); FEEL.openMenu(true); FEEL.openMenu(false); }); await p.waitForTimeout(300);
  const calm = await p.evaluate(() => FEEL.log.map(e => e.name));
  ok(calm.filter(n => n === 'wave').length === 1 && !calm.some(n => ['note', 'tap', 'tab', 'open', 'close', 'toggle', 'mark'].includes(n)), 'by default a cross-filter is one sound, and presses, tabs and menus are silent', calm);
  ok(await p.evaluate(() => FEEL.volume <= .15 && !FEEL.on('ui_sounds', null) && !FEEL.on('tile_notes', null) && !FEEL.on('press_ripple', null) && FEEL.on('wave_lines', null)), 'the default is calm: a low volume, no press ripples, the wave lines stay');
  await p.keyboard.press('Escape'); await p.waitForTimeout(400); await p.evaluate(() => FEEL.setTheme('studio')); // also clears the last wave's lines

  // ---- 2. a refusal is felt: Specialty can't reach member months (with "A note per tile" ticked)
  await p.evaluate(() => { FEEL.setTrick('tile_notes', true); FEEL.log.length = 0; });
  await clickBlock(p); await p.waitForTimeout(200);
  ok(await p.evaluate(() => document.querySelectorAll('#feelfx .feel-line.no').length) === 2, 'two grey lines stop short at the two tiles Specialty can’t reach');
  ok(await p.evaluate(() => document.querySelectorAll('#feelfx .feel-line:not(.no)').length) === 1, 'one line runs to the tile it reaches', await p.evaluate(() => [...document.querySelectorAll('#feelfx .feel-line')].map(e => e.getAttribute('class') + e.getAttribute('d'))));
  await p.waitForTimeout(900);
  const W2 = await p.evaluate(() => ({w: FEEL.lastWave, names: FEEL.log.map(e => e.name), not: state.dash.map(DASH.plan).filter(x => x.cfNot).length}));
  ok(W2.w.cant === W2.not && W2.not === 2 && W2.w.hits === 1, 'the wave counts the refusals DASH.plan reports', W2);
  ok(W2.names.filter(n => n === 'bonk').length === 2 && W2.names.filter(n => n === 'note').length === 1 && W2.names.includes('wave'), 'sound: one note for the tile reached, a knock for each tile refused', W2.names);
  ok(await p.evaluate(() => !!FEEL.last['feel-nod'] && FEEL.last['feel-nod'].matches('.dsl-badge.no')), 'the "not cross-filtered" badge nods');
  await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => FEEL.log[FEEL.log.length - 1].name === 'clear'), 'clearing plays the clear cue');

  // ---- 3. slicer: the wave starts at the chip
  await p.evaluate(() => { FEEL.log.length = 0; DASH.addSlicer('payer', {values: ['HW']}); }); await p.waitForTimeout(700);
  const W3 = await p.evaluate(() => ({w: FEEL.lastWave, on: state.dash.map(DASH.plan).filter(x => x.on.includes('payer')).length}));
  ok(W3.w.hits === W3.on && W3.on === 4, 'a Payer slicer lands on all four tiles', W3);
  await p.evaluate(() => DASH.removeSlicer('payer')); await p.waitForTimeout(300);

  // ---- 4. sound: the mute is remembered, packs are rows, the soundtrack is the log
  ok(await p.evaluate(() => localStorage.getItem('derpy-sound') === 'on'), 'turning sound on is remembered');
  ok(await p.evaluate(() => FEEL.rows.cues.filter(c => c.caption).every(c => FEEL.voices.includes(c.cue))) && await p.evaluate(() => FEEL.voices.filter(v => !FEEL.rows.cues.some(c => c.cue === v)).every(v => FEEL.rows.sound_packs.some(r => r.voice === v) || FEEL.rows.toy_pads.some(r => r.voice === v))), 'every cue with a caption has a voice, and every other voice is used by a pack or by a pad of the music toy');
  ok(await p.evaluate(() => FEEL.rows.sound_packs.every(r => r.voice === '=' || r.voice === 'none' || FEEL.voices.includes(r.voice))), 'every sound-pack row names a voice that exists');
  ok(await p.evaluate(() => FEEL.rows.themes.every(t => FEEL.rows.sound_packs.some(r => r.pack === t.sound_pack && r.cue === '*') && FEEL.rows.motion_sets.some(r => r.set === t.motion_set) && (!t.look || FEEL.rows.looks.some(r => r.look === t.look)))), 'every theme row points at a pack, a motion set and a look that exist');
  ok(await p.evaluate(() => FEEL.cueOf('mouth', 'snap').v === 'pew' && FEEL.cueOf('mouth', 'wave').v === 'zoom' && FEEL.cueOf('mouth', 'refuse').v === 'uhoh' && FEEL.cueOf('silent', 'snap') === null), 'the 8-bit pack maps snap, the filter wave and refuse to its mouth voices; the silent pack maps to nothing');
  const wav = await p.evaluate(async () => { FEEL.log.length = 0; const t = FEEL.now(); FEEL.play('snap'); FEEL.play('note', {i: 2, delay: .2}); const b = atob(await FEEL.wav(t - .05, t + 1)); let peak = 0; for (let i = 44; i < b.length; i += 2){ let v = b.charCodeAt(i) | (b.charCodeAt(i + 1) << 8); if (v > 32767) v -= 65536; peak = Math.max(peak, Math.abs(v)); } return {head: b.slice(0, 4) + b.slice(8, 12), bytes: b.length, peak}; });
  ok(wav.head === 'RIFFWAVE' && Math.abs(wav.bytes - (44 + 50400 * 4)) <= 8, 'FEEL.wav renders the log as a 48 kHz stereo WAV', wav);
  ok(wav.peak > 150 && wav.peak < 3300, 'the rendered soundtrack is there, and muted: at the default volume its loudest moment is under a tenth of full scale', wav);
  const BR = await p.evaluate(async () => { const pk = async f => { FEEL.log.length = 0; const t = FEEL.now(); f(); const b = atob(await FEEL.wav(t - .02, t + .4)); let m = 0; for (let i = 44; i < b.length; i += 2){ let v = b.charCodeAt(i) | (b.charCodeAt(i + 1) << 8); if (v > 32767) v -= 65536; m = Math.max(m, Math.abs(v)); } return m; };
    const bright = await pk(() => FEEL.note('hat', {f: 8000}, 1)), round = await pk(() => FEEL.note('pluck', {f: 110}, 1)); FEEL.log.length = 0; return {bright, round, ratio: bright / round}; });
  ok(BR.ratio < MUTED, 'every sound goes through the soft filter: a hiss at 8 kHz comes out far quieter than a low plucked note', BR);
  const silent = await p.evaluate(async () => { FEEL.setTheme('quiet'); FEEL.log.length = 0; const r = FEEL.play('snap'); FEEL.setTheme('studio'); FEEL.log.length = 0; return r; });
  ok(silent === false, 'the Quiet theme plays nothing even with sound on');
  // every pack tells a refusal from a success, and a refused tile from a refused piece (reviewers found packs where they were one sound)
  ok(await p.evaluate(() => [...new Set(FEEL.rows.sound_packs.map(r => r.pack))].filter(k => k !== 'silent').every(k => { const sig = n => { const c = FEEL.cueOf(k, n); return c && [c.v, c.m.k, c.m.d].join(); }; return sig('refuse') && sig('bonk') && sig('refuse') !== sig('bonk') && sig('refuse') !== sig('snap') && sig('wave') !== sig('refuse') && new Set(['tap', 'tab', 'snap', 'pin', 'note'].map(sig)).size === 5; })), 'in every pack refuse, bonk, snap and the wave differ, and tap, tab, snap, pin and note are five sounds');
  // ---- the music toy: its own rows of notes, played as a step mixer and drawn as a flow by FlowCore
  await p.evaluate(() => { switchTab('dash'); FEEL.setTheme('musictoy'); FEEL.log.length = 0; }); await p.waitForTimeout(300);
  const TY = await p.evaluate(() => { const T = FEEL.toy, R = FEEL_ROWS, rows = R.toy_notes.filter(r => r.pattern === T.pattern), per = {}, want = new Set();
    rows.forEach(r => (per[r.player] = per[r.player] || []).push(r));
    Object.values(per).forEach(l => { l.sort((a, b) => a.step - b.step); l.forEach((r, i) => { const nx = l[(i + 1) % l.length]; if (nx.pad !== r.pad) want.add(r.pad + '>' + nx.pad); }); });
    const got = [...document.querySelectorAll('#feeltoy .toy-link')].map(l => l.dataset.key).sort(), pent = [110, 130.81, 146.83, 164.81, 196];
    const inKey = R.toy_pads.filter(r => /pluck|chime/.test(r.voice)).every(r => pent.some(f => { const o = Math.log2(+r.hz / f); return Math.abs(o - Math.round(o)) < .002; }));
    return {open: T.open && !document.getElementById('feeltoy').hidden, rows: rows.length, on: document.querySelectorAll('#feeltoy .toy-cell[aria-pressed=true]').length, want: [...want].sort(), got, inKey, health: /payer|member|claim/i.test(JSON.stringify([R.toy_notes, R.toy_pads, R.toy_patterns])), inert: document.querySelectorAll('[inert]').length, table: document.querySelectorAll('#feeltoy .toy-table tbody tr').length, audit: FEEL.audit(document.getElementById('feeltoy')).slice(0, 3)}; });
  ok(TY.open && TY.rows > 10 && TY.on === TY.rows && TY.table === TY.rows && !TY.health, 'choosing Music toy opens the mixer on its own rows of notes: one lit cell and one table row per note, nothing from the health plan', TY);
  ok(TY.want.length > 5 && JSON.stringify(TY.want) === JSON.stringify(TY.got), 'the flow is the same rows: one link for each move a player makes between two pads, with the move back to the start of the bar', TY);
  ok(TY.inKey && TY.inert > 0 && TY.audit.length === 0, 'every bass and lead pad is a note of one pentatonic scale, the page behind the toy is inert, and the toy passes the contrast audit', TY);
  await p.click('#feelsound', {timeout: 3000}).catch(() => {}); const hdrOff = await p.evaluate(() => FEEL.sound); await p.click('#feelsound', {timeout: 3000}).catch(() => {});
  ok(hdrOff === false && await p.evaluate(() => FEEL.sound) === true, 'the header’s Sound button still works while the toy is open');
  await p.evaluate(() => { FEEL.log.length = 0; FEEL.toy.level.Bass = .5; }); await p.click('[data-toyplay]'); await p.waitForTimeout(1700);
  const PL = await p.evaluate(() => { const T = FEEL.toy, ev = FEEL.log.filter(e => e.name === 'pad'), rs = T.rows[T.pattern], exp = [];
    for (let k = 0; exp.length < ev.length && k < 400; k++) rs.filter(r => r.step === k % 16).forEach(r => exp.push(r));
    const seq = ev.every((e, i) => exp[i] && e.p.f === T.pads.find(q => q.pad === exp[i].pad).hz && Math.abs(e.m.g - exp[i].velocity * T.level[exp[i].player]) < 1e-9);
    const cl = []; ev.forEach(e => { const ms = e.t * 1000; if (!cl.length || ms - cl[cl.length - 1] > 30) cl.push(ms); });
    const gaps = cl.slice(1).map((c, i) => c - cl[i]), onGrid = gaps.every(g => { const n = Math.round(g / 125); return n >= 1 && Math.abs(g - n * 125) < 25; });
    return {n: ev.length, seq, bass: ev.filter(e => e.v === 'pluck').map(e => e.m.g), gaps: gaps.map(Math.round), onGrid, dots: [...document.querySelectorAll('.toy-dot')].filter(d => d.style.display !== 'none').length, now: document.querySelectorAll('.toy-cell.now').length, pressed: document.querySelector('[data-toyplay]').getAttribute('aria-pressed')}; });
  ok(PL.n >= 8 && PL.seq && PL.bass.length > 0 && PL.bass.every(g => g < .45), 'Play sounds each row at its step, in order, at its pad’s pitch, at its velocity times its player’s level', PL);
  ok(PL.onGrid && PL.gaps.length >= 4, 'the notes land on the tempo’s grid (sixteenth notes at 120 beats a minute)', PL);
  ok(PL.dots === 4 && PL.now > 0 && PL.pressed === 'true', 'while it plays each player is a dot on the flow and the grid marks the step', PL);
  const MU = await p.evaluate(async () => { const T = FEEL.toy, w = ms => new Promise(r => setTimeout(r, ms)), dots = () => [...document.querySelectorAll('.toy-dot')].filter(d => d.style.display !== 'none');
    document.querySelector('[data-toymute="Lead"]').click(); await w(250); FEEL.log.length = 0; await w(1100);
    const lead = FEEL.log.filter(e => e.name === 'pad' && e.v === 'chime').length, other = FEEL.log.filter(e => e.name === 'pad').length, leadDot = dots().some(d => d.dataset.player === 'Lead'); document.querySelector('[data-toymute="Lead"]').click();
    let moving = 0; for (let i = 0; i < 25; i++){ await w(40); moving += dots().filter(d => !d.dataset.at).length; }
    FEEL.setSound(false); await w(200); const f0 = T.fired; FEEL.log.length = 0; await w(700); const silent = {fired: T.fired - f0, log: FEEL.log.length, hint: !document.querySelector('.toy-quiet').hidden};
    FEEL.setSound(true); FEEL.setLess(true); await w(300); let still = 0; for (let i = 0; i < 25; i++){ await w(40); still += dots().filter(d => !d.dataset.at).length; } FEEL.setLess(false);
    return {lead, other, leadDot, moving, silent, still}; });
  ok(MU.lead === 0 && MU.other > 0 && !MU.leadDot, 'a muted player makes no sound and has no dot, while the others play on', MU);
  ok(MU.silent.fired > 0 && MU.silent.log === 0 && MU.silent.hint, 'with sound off the beat still runs, silently, and the toy says so', MU);
  ok(MU.moving > 0 && MU.still === 0, 'dots travel between pads, and with less motion a dot sits at its pad and does not travel', MU);
  await p.click('[data-toyplay]');
  const ED = await p.evaluate(() => { const T = FEEL.toy, n0 = T.rows[T.pattern].length, cell = (pad, s) => document.querySelector(`.toy-cell[data-pad="${pad}"][data-step="${s}"]`);
    cell('snare', 2).click(); const added = T.rows[T.pattern].length - n0, link = !!document.querySelector('.toy-link[data-key="kick>snare"]');
    cell('snare', 0).click(); // the Beat player already hits the kick at step 0: the note moves, it doesn't double
    const at0 = T.rows[T.pattern].filter(r => r.player === 'Beat' && r.step === 0).map(r => r.pad), kickOff = cell('kick', 0).getAttribute('aria-pressed');
    document.querySelector('[data-toyreset]').click();
    const back = JSON.stringify(T.rows[T.pattern].map(r => [r.pad, r.step])) === JSON.stringify(FEEL_ROWS.toy_notes.filter(r => r.pattern === T.pattern).map(r => [r.pad, +r.step]));
    const sel = document.querySelector('[data-toypat]'); sel.value = 'waltz'; sel.dispatchEvent(new Event('change', {bubbles: true}));
    const waltz = {cells: document.querySelector('.toy-row').querySelectorAll('.toy-cell').length, bpm: T.bpm, on: document.querySelectorAll('.toy-cell[aria-pressed=true]').length, rows: FEEL_ROWS.toy_notes.filter(r => r.pattern === 'waltz').length};
    sel.value = 'four'; sel.dispatchEvent(new Event('change', {bubbles: true})); return {playing: T.playing, added, link, at0, kickOff, back, waltz}; });
  ok(!ED.playing && ED.added === 1 && ED.link, 'clicking a cell adds a row, and the flow gains the link that note makes', ED);
  ok(ED.at0.join() === 'snare' && ED.kickOff === 'false', 'a player is at one pad at a step: a second note at the same step moves it', ED);
  ok(ED.back && ED.waltz.cells === 12 && ED.waltz.bpm === 96 && ED.waltz.on === ED.waltz.rows, 'Reset puts the shipped rows back, and another beat brings its own length, tempo and notes', ED);
  await p.click('[data-toyplay]'); await p.waitForTimeout(300); await p.keyboard.press('Escape');
  const CL = await p.evaluate(() => ({hidden: document.getElementById('feeltoy').hidden, inert: document.querySelectorAll('[inert]').length, playing: FEEL.toy.playing}));
  ok(CL.hidden && CL.inert === 0 && !CL.playing, 'Escape closes the toy, stops the beat and gives the page back', CL);
  await p.evaluate(() => { FEEL.setTheme('studio'); FEEL.log.length = 0; }); await p.waitForTimeout(700);
  ok(await p.evaluate(() => FEEL.log.filter(e => e.name === 'pad').length === 0 && document.getElementById('feeltoy').hidden && getComputedStyle(document.getElementById('feeltoybtn')).display === 'none'), 'in the default theme there is no mixer and nothing plays');
  // captions
  await p.click('#feelopen'); await p.check('#feelmenu [data-feelcap]'); await p.evaluate(() => FEEL.openMenu(false));
  await p.evaluate(() => FEEL.play('refuse')); ok(await p.evaluate(() => document.getElementById('feelcap').classList.contains('on') && /won.t fit/.test(document.getElementById('feelcap').textContent)), 'with captions on a sound shows its caption');
  await p.evaluate(() => { FEEL.setSound(false); FEEL.play('snap'); }); ok(await p.evaluate(() => /piece snaps in/.test(document.getElementById('feelcap').textContent) && FEEL.log.every(e => e.name !== 'snap' || e.t < FEEL.now() - 1)), 'captions also work with the sound off');
  await p.evaluate(() => FEEL.setSound(true));

  // ---- 5. Build: a snap rings and sounds through the one master; the old snap sound button is gone
  await p.evaluate(() => { FEEL.log.length = 0; switchTab('build'); }); await p.waitForTimeout(500);
  ok(await p.evaluate(() => (() => { const s = document.getElementById('snapsound'); return !s || getComputedStyle(s).display === 'none'; })() && document.querySelectorAll('#feelsound').length === 1), 'there is one sound button, in the header');
  await p.click('.snapnext button'); await p.waitForTimeout(300);
  ok(await p.evaluate(() => FEEL.log.some(e => e.name === 'snap')), 'snapping a piece in plays the snap cue', await p.evaluate(() => FEEL.log.map(e => e.name)));
  ok(await p.evaluate(() => { const t = document.querySelector('#tabs button.on'), q = document.querySelector('.feel-pill').getBoundingClientRect(), r = t.getBoundingClientRect(); return Math.abs(q.left - r.left) < 2 && Math.abs(q.width - r.width) < 2; }) || await p.waitForTimeout(400).then(() => p.evaluate(() => { const t = document.querySelector('#tabs button.on'), q = document.querySelector('.feel-pill').getBoundingClientRect(), r = t.getBoundingClientRect(); return Math.abs(q.left - r.left) < 2 && Math.abs(q.width - r.width) < 2; })), 'the tab marker sits on the open tab');

  // ---- 6. Flows: streams run along the bands, the way members move
  await p.evaluate(() => { FEEL.setTrick('stream_auto', true); FEEL.log.length = 0; switchTab('flows'); }); await p.waitForTimeout(1500);
  const S = await p.evaluate(() => { const links = [...document.querySelectorAll('.fl-canvas g.fl-links > path.fl-link')].filter(l => !l.style.pointerEvents), st = [...document.querySelectorAll('.fl-canvas .feel-stream.once')];
    const first = links[0], c = FEEL.centre(first.getAttribute('d')), n = first.getAttribute('d').match(/-?\d+(?:\.\d+)?/g).map(Number), m = c.d.match(/-?\d+(?:\.\d+)?/g).map(Number);
    return {links: links.length, streams: st.length, startX: m[0], endX: m[6], bandStartX: (n[0] + n[14]) / 2, bandEndX: (n[6] + n[8]) / 2, hidden: document.querySelector('.feel-streams').getAttribute('aria-hidden')}; });
  ok(S.streams > 0 && S.streams <= S.links, 'a stream is drawn for the flow bands after a redraw', S);
  ok(Math.abs(S.startX - S.bandStartX) < .2 && Math.abs(S.endX - S.bandEndX) < .2, 'a stream starts where its band starts and ends where it ends (same direction)', S);
  ok(S.hidden === 'true' && await p.evaluate(() => getComputedStyle(document.querySelector('.feel-streams')).pointerEvents === 'none'), 'streams are decoration: hidden from assistive tech and from the pointer');
  await p.click('[data-flmode="network"]'); await p.waitForTimeout(400);
  ok(await p.evaluate(() => FEEL.log.some(e => e.name === 'morph')), 'changing the flow chart’s mode plays the morph cue', await p.evaluate(() => FEEL.log.map(e => e.name)));

  // ---- 7. less motion: nothing that moves
  await p.evaluate(() => { switchTab('dash'); }); await p.waitForTimeout(400);
  await p.evaluate(() => { FEEL.setLess(true); FEEL.ran = 0; FEEL.lastWave = null; });
  await (await hwBar(p)).click(); await p.waitForTimeout(500);
  ok(await p.evaluate(() => !document.querySelector('#feelfx .feel-line,#feelfx .feel-ring,#feelfx .feel-dot,.feel-rip') && FEEL.ran === 0), 'less motion: no lines, rings, ripples or pulses on a cross-filter', await p.evaluate(() => FEEL.ran));
  ok(await p.evaluate(() => matchMedia('(prefers-reduced-motion: reduce)').matches && document.body.classList.contains('feel-calm')), 'less motion answers every module’s reduced-motion question');
  ok(await p.evaluate(() => FEEL.lastWave && FEEL.lastWave.hits === 3 && FEEL.log.some(e => e.name === 'wave')), 'less motion keeps the sound cues (they are not motion)');
  await p.keyboard.press('Escape'); await p.evaluate(() => { switchTab('flows'); }); await p.waitForTimeout(1300);
  await (await p.$('.fl-nodes rect.fl-node[data-node]')).click(); await p.waitForTimeout(1400);
  const LM = await p.evaluate(() => ({lit: document.querySelectorAll('.fl-canvas path.fl-link.fl-lit').length, streams: document.querySelectorAll('.feel-stream').length}));
  await p.evaluate(() => FLOWS.clear()); await p.waitForTimeout(300);
  ok(LM.lit > 0 && LM.streams === 0, 'less motion: no flow streams, even on the bands a picked node lights', LM);
  await p.evaluate(() => FEEL.setLess(false));
  ok(p.errs.length === 0, 'no page errors', p.errs);
  await p.context().close();
  // the system setting does the same without the button
  p = await open({reducedMotion: 'reduce'});
  await (await hwBar(p)).click(); await p.waitForTimeout(400);
  ok(await p.evaluate(() => !document.querySelector('#feelfx .feel-line,.feel-rip') && document.body.classList.contains('feel-calm') && /less motion/i.test(document.getElementById('feelopen').textContent)), 'the system’s reduced-motion setting turns motion off and the header says so');
  await p.context().close();

  // ---- 8. themes
  p = await open();
  const T = await p.evaluate(() => ({n: FEEL.rows.themes.length, pro: FEEL.rows.themes.filter(t => t.kind === 'pro').length, fun: FEEL.rows.themes.filter(t => t.kind === 'fun').length, ids: FEEL.rows.themes.map(t => t.theme)}));
  ok(T.n >= 12 && T.pro >= 3 && T.fun >= 6 && T.ids.includes('quiet'), 'a dozen or more themes: at least three professional, and one that is quiet', T);
  await p.click('#feelopen');
  ok(await p.evaluate(() => document.querySelectorAll('#feelmenu input[name=feeltheme]').length === FEEL.rows.themes.length && document.querySelectorAll('#feelmenu [data-feeltrick]').length === FEEL.rows.tricks.length && document.querySelectorAll('#feelmenu [data-feelpack] option').length === new Set(FEEL.rows.sound_packs.map(r => r.pack)).size), 'the Feel menu lists every theme, every interaction and every sound pack from the rows');
  const FOLD = await p.evaluate(() => { const d = document.querySelector('#feelmenu details.feel-fun'), vis = [...document.querySelectorAll('#feelmenu input[name=feeltheme]')].filter(i => i.closest('label').checkVisibility()).map(i => i.value); return {open: d.open, vis, pro: FEEL.rows.themes.filter(t => t.kind !== 'fun').map(t => t.theme), sum: d.querySelector('summary').textContent}; });
  ok(!FOLD.open && JSON.stringify(FOLD.vis) === JSON.stringify(FOLD.pro) && /Fun themes/.test(FOLD.sum), 'the menu opens on the professional themes; the fun ones are one line until asked for', FOLD);
  if (!FOLD.open) await p.click('#feelmenu details.feel-fun summary');
  await p.check('#feelmenu input[name=feeltheme][value=eightbit]'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => { FEEL.funOpen = false; FEEL.openMenu(false); FEEL.openMenu(true); return document.querySelector('#feelmenu details.feel-fun').open; }), 'while a fun theme is on, the menu shows the fun themes so the choice is in view');
  ok(await p.evaluate(() => document.body.dataset.feelLook === 'eightbit' && document.body.dataset.feelDark === '1' && FEEL.packAt(null) === 'mouth' && (JSON.parse(localStorage.getItem('derpy-feel') || '{}')).theme === 'eightbit'), 'picking 8-bit puts its look on the page, its mouth pack on the sounds, and is remembered');
  await p.click('#feelmenu details.feel-more summary'); await p.uncheck('#feelmenu [data-feeltrick=wave_lines]'); await p.evaluate(() => FEEL.openMenu(false));
  await (await hwBar(p)).click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => !document.querySelector('#feelfx .feel-line') && FEEL.lastWave.hits === 3), 'unticking Wave lines removes the lines and keeps the rest', await p.evaluate(() => FEEL.lastWave));
  await p.keyboard.press('Escape');
  await p.evaluate(() => FEEL.setTheme('studio'));
  // a tile's own theme
  await p.click('#tiles .tile[data-ti="1"] [data-feeltile]'); await p.click('#feeltile [data-feelpick="amber"]'); await p.waitForTimeout(200);
  const own = await p.evaluate(() => { const t = document.querySelector('#tiles .tile[data-ti="1"]'), o = document.querySelector('#tiles .tile[data-ti="0"]'); return {look: t.dataset.feelLook, bg: getComputedStyle(t).backgroundColor, other: getComputedStyle(o).backgroundColor, pack: FEEL.packAt(t.querySelector('h5')), otherPack: FEEL.packAt(o), spec: state.dash[1].feelTheme}; });
  ok(own.look === 'amber' && own.bg !== own.other && own.other === 'rgb(238, 246, 255)' && own.pack === 'relay' && own.otherPack === 'mallets' && own.spec === 'amber', 'a tile can carry its own theme: its look and its sound pack, and only its own', own);
  ok(await p.evaluate(() => FEEL.audit(document.querySelector('#tiles')).length) === 0, 'a dark tile on a light dashboard still passes the contrast audit', await p.evaluate(() => FEEL.audit(document.querySelector('#tiles')).slice(0, 3)));
  const heard = await p.evaluate(async () => { FEEL.log.length = 0; const n = await FEEL.hear(document.querySelector('#tiles .tile[data-ti="0"]')); const played = FEEL.log.filter(e => e.name === 'note' || e.name === 'series');
    return {n, played: played.length, levels: new Set(played.map(e => e.p.i)).size, voices: [...new Set(played.map(e => e.v))], band: FEEL.lastBand, legend: [...document.querySelectorAll('#tiles .tile[data-ti="0"] .dv-leg')].map(b => b.textContent.trim()), sound: FEEL.sound}; });
  ok(heard.n > 10 && heard.played === heard.n && heard.levels > 2 && heard.sound === false, '"Hear this chart" plays one note per mark at several pitches and leaves the sound switch as it was', heard);
  // voice per series (terrain gem s.9): each colour on its own instrument from series_voices.csv, in legend order, named
  const SVR = await p.evaluate(() => FEEL.rows.series_voices.map(r => r.voice));
  ok(heard.band.length === heard.legend.length && heard.band.length > 1 && heard.band.every((b, j) => b.label === heard.legend[j]) && heard.voices.length === heard.band.length && heard.voices.every(v => SVR.slice(0, heard.band.length).map(x => x === 'note' ? 'note' : x).includes(v)), 'each series plays on its own instrument, in legend order, from series_voices.csv', {heard, SVR});
  const each = await p.evaluate(async () => { FEEL.log.length = 0; const said = []; const lr = document.getElementById('feellive') || document.querySelector('[aria-live]'); const mo = lr ? new MutationObserver(() => said.push(lr.textContent)) : null; if (mo) mo.observe(lr, {childList: true, characterData: true, subtree: true});
    const n = await FEEL.hear(document.querySelector('#tiles .tile[data-ti="0"]'), {each: true}); if (mo) mo.disconnect(); const vs = FEEL.log.filter(e => e.name === 'note' || e.name === 'series').map(e => e.v); let runs = 0; vs.forEach((v, k) => { if (!k || v !== vs[k - 1]) runs++; }); return {n, played: vs.length, runs, said}; });
  ok(each.played === each.n && each.runs === heard.band.length, '"Hear each series in turn" plays every mark, one unbroken run per series', each);
  // known-bad twin: a one-colour chart stays on the chart's own mallet, as before
  const one = await p.evaluate(async () => { const t = document.querySelector('#tiles .tile[data-ti="0"]'), ms = [...t.querySelectorAll('svg [data-dv]')], was = ms.map(m => m.style.fill); ms.forEach(m => { m.style.fill = 'rgb(1, 2, 3)'; }); FEEL.log.length = 0; const n = await FEEL.hear(t); ms.forEach((m, k) => { m.style.fill = was[k]; });
    return {n, notes: FEEL.log.filter(e => e.name === 'note').length, other: FEEL.log.filter(e => e.name === 'series').length, band: FEEL.lastBand.length}; });
  ok(one.notes === one.n && one.other === 0 && one.band === 0, 'a one-colour chart plays every mark on the mallet, with no band', one);
  await p.evaluate(() => { delete state.dash[1].feelTheme; renderDash(); });
  // every theme, three tabs: text contrast
  if (!QUICK) for (const t of T.ids){
    await p.evaluate(t => FEEL.setTheme(t), t); let bad = [];
    for (const tab of ['dash', 'build', 'flows']){ await p.evaluate(tab => switchTab(tab), tab); await p.waitForTimeout(700); bad = bad.concat(await p.evaluate(() => FEEL.audit())); }
    ok(bad.length === 0, `theme ${t}: every visible text on Dashboard, Build and Flows meets WCAG AA contrast`, bad.slice(0, 4));
  }
  ok(p.errs.length === 0, 'no page errors in the theme run', p.errs);
  await browser.close();
  console.log(`${pass}/${pass + fail} feel checks passed`);
  process.exit(fail ? 1 : 0);
})();
