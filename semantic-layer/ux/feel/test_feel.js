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
  ok(await p.evaluate(() => FEEL.volume <= .3 && !FEEL.on('ui_sounds', null) && !FEEL.on('tile_notes', null) && !FEEL.on('press_ripple', null) && FEEL.on('wave_lines', null)), 'the default is calm: lower volume, no press ripples, the wave lines stay');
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
  ok(await p.evaluate(() => FEEL.rows.cues.filter(c => c.caption).every(c => FEEL.voices.includes(c.cue))) && await p.evaluate(() => FEEL.voices.filter(v => !FEEL.rows.cues.some(c => c.cue === v)).every(v => FEEL.rows.sound_packs.some(r => r.voice === v))), 'every cue with a caption has a voice, and every other voice is used by a pack');
  ok(await p.evaluate(() => FEEL.rows.sound_packs.every(r => r.voice === '=' || r.voice === 'none' || FEEL.voices.includes(r.voice))), 'every sound-pack row names a voice that exists');
  ok(await p.evaluate(() => FEEL.rows.themes.every(t => FEEL.rows.sound_packs.some(r => r.pack === t.sound_pack && r.cue === '*') && FEEL.rows.motion_sets.some(r => r.set === t.motion_set) && (!t.look || FEEL.rows.looks.some(r => r.look === t.look)))), 'every theme row points at a pack, a motion set and a look that exist');
  ok(await p.evaluate(() => FEEL.cueOf('mouth', 'snap').v === 'pew' && FEEL.cueOf('mouth', 'wave').v === 'zoom' && FEEL.cueOf('mouth', 'refuse').v === 'uhoh' && FEEL.cueOf('silent', 'snap') === null), 'the 8-bit pack maps snap, the filter wave and refuse to its mouth voices; the silent pack maps to nothing');
  const wav = await p.evaluate(async () => { FEEL.log.length = 0; const t = FEEL.now(); FEEL.play('snap'); FEEL.play('note', {i: 2, delay: .2}); const b = atob(await FEEL.wav(t - .05, t + 1)); let peak = 0; for (let i = 44; i < b.length; i += 2){ let v = b.charCodeAt(i) | (b.charCodeAt(i + 1) << 8); if (v > 32767) v -= 65536; peak = Math.max(peak, Math.abs(v)); } return {head: b.slice(0, 4) + b.slice(8, 12), bytes: b.length, peak}; });
  ok(wav.head === 'RIFFWAVE' && Math.abs(wav.bytes - (44 + 50400 * 4)) <= 8, 'FEEL.wav renders the log as a 48 kHz stereo WAV', wav);
  ok(wav.peak > 800 && wav.peak < 32000, 'the rendered soundtrack is audible and does not clip', wav);
  const silent = await p.evaluate(async () => { FEEL.setTheme('quiet'); FEEL.log.length = 0; const r = FEEL.play('snap'); FEEL.setTheme('studio'); FEEL.log.length = 0; return r; });
  ok(silent === false, 'the Quiet theme plays nothing even with sound on');
  // every pack tells a refusal from a success, and a refused tile from a refused piece (reviewers found packs where they were one sound)
  ok(await p.evaluate(() => [...new Set(FEEL.rows.sound_packs.map(r => r.pack))].filter(k => k !== 'silent').every(k => { const sig = n => { const c = FEEL.cueOf(k, n); return c && [c.v, c.m.k, c.m.d].join(); }; return sig('refuse') && sig('bonk') && sig('refuse') !== sig('bonk') && sig('refuse') !== sig('snap') && sig('wave') !== sig('refuse') && new Set(['tap', 'tab', 'snap', 'pin', 'note'].map(sig)).size === 5; })), 'in every pack refuse, bonk, snap and the wave differ, and tap, tab, snap, pin and note are five sounds');
  // the music toy: one more thing selected is a longer jingle, a dot through a gate is that gate's bell, and every note is in one scale
  await p.evaluate(() => { FEEL.setTheme('musictoy'); switchTab('dash'); FEEL.log.length = 0; DASH.addSlicer('payer', {values: ['HW']}); }); await p.waitForTimeout(300);
  await p.evaluate(() => DASH.addSlicer('payer', {values: ['HW', 'EC']})); await p.waitForTimeout(300);
  const J = await p.evaluate(() => FEEL.log.filter(e => e.name === 'jingle').map(e => e.p.n));
  ok(J.length === 2 && J[1] > J[0], 'Music toy: each thing selected plays a jingle, longer than the last', J);
  await p.evaluate(() => DASH.removeSlicer('payer')); await p.waitForTimeout(200);
  ok(await p.evaluate(() => FEEL.log.filter(e => e.name === 'jingle').length) === 2, 'taking a selection away plays no jingle');
  await p.evaluate(() => switchTab('flows')); await p.waitForTimeout(900); await p.click('[data-flmode="dots"]'); await p.evaluate(() => { FEEL.log.length = 0; }); await p.waitForTimeout(5000);
  const B = await p.evaluate(() => ({bells: FEEL.log.filter(e => e.name === 'bell').length, played: FEEL.toy.played, rate: FEEL.log.filter(e => e.name === 'bell').length / 5}));
  ok(B.bells >= 3 && B.rate <= 25, 'Music toy: dots that reach a node in Flows ring it, at a rate you can follow', B);
  await p.evaluate(() => { FEEL.setTheme('studio'); FEEL.log.length = 0; }); await p.waitForTimeout(2500);
  ok(await p.evaluate(() => FEEL.log.filter(e => e.name === 'bell').length) === 0, 'in the default theme the dots are silent');
  await p.click('[data-flmode="sankey"]'); await p.waitForTimeout(600);
  await p.evaluate(() => { switchTab('dash'); });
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
  await p.check('#feelmenu input[name=feeltheme][value=eightbit]'); await p.waitForTimeout(200);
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
  const heard = await p.evaluate(async () => { FEEL.log.length = 0; const n = await FEEL.hear(document.querySelector('#tiles .tile[data-ti="0"]')); return {n, notes: FEEL.log.filter(e => e.name === 'note').length, levels: new Set(FEEL.log.map(e => e.p.i)).size, sound: FEEL.sound}; });
  ok(heard.n > 10 && heard.notes === heard.n && heard.levels > 2 && heard.sound === false, '"Hear this chart" plays one note per mark at several pitches and leaves the sound switch as it was', heard);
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
