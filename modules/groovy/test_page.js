// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, checked in a real browser on the built page. It builds the page first (and checks that bad rows stop the
// build), then: the page is drawn from the rows and every edit writes rows; the sounds are feel.js's own voices; sound
// stays off (and no audio starts) until the person turns it on, and the choice is remembered; the clock plays the rows
// with swing, mute and solo; the song chains patterns; the mixer renders real, unclipped audio offline; less motion
// stops every pop; text passes Studio's contrast audit; a phone gets no sideways scroll.
// Run: node modules/groovy/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'groovy.html'), BUILD = path.join(HERE, 'build.py'), FEELJS = path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'feel', 'feel.js');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 500) : '')); } };

// ---- 0. the build: good rows make the page, each kind of bad row stops it and is named
const built = spawnSync('python3', [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes groovy.html from the rows', built.stdout + built.stderr);
function badBuild(table, edit){ const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'groovy-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'); fs.writeFileSync(f, edit(fs.readFileSync(f, 'utf-8'))); const out = path.join(dir, 'out.html');
  const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {GROOVY_ROWS: dir, GROOVY_OUT: out})}); return {code: r.status, text: r.stdout + r.stderr, wrote: fs.existsSync(out)}; }
for (const [table, edit, says, name] of [
  ['notes', s => s + 'groove,cowbell,3,,0.8\n', /cowbell/, 'a note on a channel that does not exist'],
  ['notes', s => s + 'groove,kick,16,,0.8\n', /step/, 'a note past the end of its pattern'],
  ['notes', s => s + 'groove,bass,5,C7,0.8\n', /pitch/, 'a bass note outside the channel\'s range'],
  ['notes', s => s + 'groove,kick,5,,1.4\n', /velocity/, 'a velocity above 1'],
  ['song', s => s + '7,chorus,1,\n', /chorus/, 'a song section naming a missing pattern'],
  ['song', s => s + '7,lift,0,\n', /bars/, 'a song section of no bars'],
  ['effects', s => s.replace('song,from,2', 'song,from,7'), /loop/, 'a loop range that ends before it starts'],
  ['sounds', s => s.replace('kick_round,Round kick,drum,kick', 'kick_round,Round kick,drum,tuba'), /tuba/, 'a sound whose voice is not one of feel.js\'s'],
  ['effects', s => s.replace('transport,swing,56', 'transport,swing,90'), /swing/, 'swing beyond 75%'],
  ['mixer', s => s.replace(/^lead,.*$/m, ''), /lead has no mixer row/, 'a channel with no mixer strip'],
  ['notes', s => s + 'groove,kick,5,,0.8,0,1,1,5\n', /ratchet/, 'a ratchet of 5'],
  ['notes', s => s + 'groove,kick,5,,0.8,0,1,1.5,1\n', /chance/, 'a chance above 1'],
  ['channels', s => s.replace('#b8401f,0,,,,1,0', '#b8401f,0,,,,1,2'), /swing must be/, 'a channel swing that is neither 1 nor 0'],
  ['effects', s => s.replace('groove,seed,2026', 'groove,seed,20.5'), /seed/, 'a seed that is not a whole number'],
  ['tones', s => s.replace(/^kick,1,.*$/m, ''), /kick has no tones row/, 'a channel with no sound-dial row'],
  ['tones', s => s + 'bass,2,0,1,1900,40,0,0.005,0.3\n', /resonance/, 'a resonance beyond 15'],
  ['tones', s => s + 'kick,2,0,1,1900,1,0,0.01,\n', /drum, so it has no attack/, 'an attack on a drum'],
  ['patterns', s => s.replace('intro,Intro,16,#4b3fd1,4', 'intro,Intro,16,#4b3fd1,7'), /div must be/, 'a pattern div Groovy does not know'],
  ['song', s => s + '7,lift,1,,300\n', /bpm must be/, 'a song section tempo beyond 240'],
]){ const r = badBuild(table, edit); ok(r.code === 1 && !r.wrote && says.test(r.text), `the build refuses ${name}`, r.text); }

(async () => {
  const html = fs.readFileSync(PAGE, 'utf-8'), feelSrc = fs.readFileSync(FEELJS, 'utf-8');
  const vA = feelSrc.indexOf('const noiseOf = new WeakMap();'), vB = feelSrc.indexOf('FEEL.voices = Object.keys(VOICES);');
  ok(vA > 0 && html.includes(feelSrc.slice(vA, vB)), 'the page carries feel.js\'s voice section verbatim');
  ok(html.includes(feelSrc.replace('</script', '<\\/script')), 'the page carries feel.js itself, unchanged');
  ok(!/https?:\/\/(?!www\.w3\.org)/.test(html.replace(/\/\/[^\n]*\n/g, '\n')) && !/<(script|link)[^>]+(src|href)=/.test(html), 'one self-contained file: no scripts, styles or sounds fetched from anywhere');
  const coreSrc = fs.readFileSync(path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'flow', 'core.js'), 'utf-8');
  ok(html.includes(coreSrc.replace(/<\/script/g, '<\\/script')), 'the page carries FlowCore (semantic-layer/ux/flow/core.js) unchanged, for the balls');
  ok(!/\b(FL Studio|Fruity|Ableton|Logic Pro|GarageBand|Roland|TR-808|TR-909|Maschine|Bitwig|Reason|BandLab|Groovebox)\b/i.test(html.replace(feelSrc, '')), 'no other product\'s name in the page');

  const browser = await chromium.launch();
  const open = async (o = {}, ctx0) => { const ctx = ctx0 || await browser.newContext(Object.assign({viewport: {width: 1400, height: 1000}}, o));
    if (!ctx0) await ctx.addInitScript(() => { window.__acs = 0; const A = window.AudioContext; if (A) window.AudioContext = class extends A { constructor(...a){ super(...a); window.__acs++; } }; });
    const p = await ctx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message)); await p.goto('file://' + PAGE); await p.waitForFunction(() => window.GROOVY && document.querySelector('.rw-step')); p.ctx = ctx; return p; };
  const rows = (p, t) => p.evaluate(t => GROOVY.rows()[t], t);
  const shipped = {}; for (const t of ['sounds', 'channels', 'mixer', 'effects', 'patterns', 'notes', 'song']){ const L = fs.readFileSync(path.join(HERE, 'rows', t + '.csv'), 'utf-8').trim().split('\n'); shipped[t] = L.length - 1; }

  // ---- 1. drawn from the rows
  let p = await open();
  const D = await p.evaluate(() => { const R = GROOVY.rows(), pat = GROOVY.state.pattern, steps = new Set(R.notes.filter(n => n.pattern === pat).map(n => n.channel + '@' + n.step));
    return {chRows: document.querySelectorAll('.rw-grid .rw-row[data-ch]').length, channels: R.channels.length, on: document.querySelectorAll('.rw-grid .rw-step[aria-pressed=true]').length, want: steps.size,
      chips: document.querySelectorAll('.rw-chip').length, pats: R.patterns.length, secs: document.querySelectorAll('.rw-sec').length, song: R.song.length, strips: document.querySelectorAll('.rw-strip[data-ch]').length,
      kinds: [...new Set(R.channels.map(c => c.kind))].sort(), title: document.title, bpm: document.querySelector('[data-fx="transport.bpm"]').value, sum: document.querySelector('.rw-rows summary').textContent}; });
  ok(D.chRows === D.channels && D.channels === shipped.channels, 'one grid row per channel row', D);
  ok(D.on === D.want && D.want > 0, 'the lit steps are exactly the pattern\'s note rows', D);
  ok(D.chips === shipped.patterns && D.secs === shipped.song && D.strips === shipped.mixer, 'a chip per pattern, a block per song section, a mixer strip per channel', D);
  ok(JSON.stringify(D.kinds) === JSON.stringify(['bass', 'chords', 'drum', 'lead']), 'channels include drums, bass, chords and a lead', D.kinds);
  ok(/Groovy/.test(D.title) && D.bpm === '100' && /138 notes/.test(D.sum), 'the title, the tempo and the rows count come from the rows', D);
  ok(await p.evaluate(() => { const R = GROOVY.rows(); return R.sounds.every(s => GROOVY_VOICES.names.includes(s.voice)) && GROOVY.voicesUsed().length >= 10; }), 'every sound is one of feel.js\'s voices (ten or more of them in use)');

  // ---- 2. sound is off until asked for, and no audio starts
  ok(await p.evaluate(() => FEEL.sound === false && !document.querySelector('.rw-quiet').hidden && document.getElementById('feelsound').getAttribute('aria-pressed') === 'false'), 'sound is off at first, and the page says it plays silently');
  await p.click('[data-act="play"]'); await p.waitForTimeout(700);
  const Q = await p.evaluate(() => ({playing: GROOVY.state.playing, step: GROOVY.state.step, fired: GROOVY.state.fired, audio: !!GROOVY.audio(), acs: window.__acs, pressed: document.querySelector('[data-act="play"]').getAttribute('aria-pressed'), now: document.querySelectorAll('.rw-step.now').length}));
  ok(Q.playing && Q.step >= 0 && Q.fired > 0 && Q.pressed === 'true', 'Play runs the beat with sound off', Q);
  ok(!Q.audio && Q.acs === 0, 'with sound off no AudioContext is ever made', Q);
  ok(Q.now === D.channels, 'the playhead lights its column in every channel', Q);
  await p.keyboard.press('Space'); ok(await p.evaluate(() => !GROOVY.state.playing), 'Space stops (and starts) the beat');

  // ---- 3. the clock plays the rows: one bar logs exactly the pattern's notes, swing delays the odd sixteenths
  const bar = await p.evaluate(async () => { const S = GROOVY.state, R = GROOVY.rows(); document.querySelector('[data-fx="transport.bpm"]').value = 240; document.querySelector('[data-fx="transport.bpm"]').dispatchEvent(new Event('change', {bubbles: true}));
    S.log.length = 0; GROOVY.start(); await new Promise(r => setTimeout(r, 4000 + 300)); GROOVY.stop();
    const want = R.notes.filter(n => n.pattern === S.pattern).length, first = S.log.filter(e => e.pass === 'p0');
    const t0 = S.log.find(e => e.step === 0).t, odd = S.log.find(e => e.step === 2 + 1) || null;
    return {got: first.length, want, bpm: R.effects.find(e => e.param === 'bpm').value, sw: GROOVY.swingAt(1) / GROOVY.stepDur(), even: GROOVY.swingAt(2)}; });
  ok(bar.bpm === '240' && bar.got === bar.want, 'one bar plays every note row of the pattern once (the tempo box wrote its row)', bar);
  ok(Math.abs(bar.sw - .12) < 1e-9 && bar.even === 0, 'swing 56% pushes every second sixteenth 12% of a step late, and leaves the others', bar);
  ok(await p.evaluate(() => { const R = GROOVY.rows(), e = R.effects.find(x => x.param === 'swing'); const was = e.value; e.value = '50'; const z = GROOVY.swingAt(3); e.value = '75'; const h = GROOVY.swingAt(3) / GROOVY.stepDur(); e.value = was; return z === 0 && Math.abs(h - .5) < 1e-9; }), '50% is straight and 75% is a dotted sixteenth');

  // ---- 3b. (2.3) groove: per-channel swing opt-out; humanize and chance from one seed, so a song always plays the same way
  const gr = await p.evaluate(() => ({kick: GROOVY.swingAt(1, 'kick'), snare: GROOVY.swingAt(1, 'snare') / GROOVY.stepDur(), seed: GROOVY.rows().effects.find(e => e.param === 'seed').value, hum: GROOVY.rows().effects.find(e => e.param === 'humanize').value}));
  ok(gr.kick === 0 && Math.abs(gr.snare - .12) < 1e-9 && gr.seed === '2026' && gr.hum === '0.25', 'the kick opts out of swing (its channel row says 0) while the snare swings; humanize and the seed are effects rows', gr);
  await p.click('.rw-row[data-ch="snare"] .rw-name'); await p.click('[data-act="chswing"]');
  ok(await p.evaluate(() => GROOVY.rows().channels.find(c => c.channel === 'snare').swing === '0' && GROOVY.swingAt(1, 'snare') === 0 && document.querySelector('[data-act="chswing"]').getAttribute('aria-pressed') === 'false'), 'the Swings switch in the lane writes the channel\'s swing row');
  await p.click('[data-act="chswing"]');
  const hu = await p.evaluate(() => { const fxr = k => GROOVY.rows().effects.find(e => e.param === k), all = h => { const out = []; for (let k = 0; k < 16; k++) GROOVY.stepNotes('groove', k, 'p0').forEach(x => x.hits.forEach((t, i) => out.push({dt: t.dt - GROOVY.swingAt(k, x.channel) - i * GROOVY.stepDur() / x.hits.length, dv: t.vel / +x.n.velocity - 1}))); return out; };
    fxr('humanize').value = '0'; const exact = all(); fxr('humanize').value = '1'; const loose = all(), again = all(); fxr('seed').value = '7'; const other = all(); fxr('seed').value = '2026'; fxr('humanize').value = '0.25';
    return {exact: exact.every(h => Math.abs(h.dt) < 1e-9 && Math.abs(h.dv) < 1e-9), maxT: Math.max(...loose.map(h => Math.abs(h.dt))), maxV: Math.max(...loose.map(h => Math.abs(h.dv))), moved: loose.filter(h => Math.abs(h.dt) > .002).length, n: loose.length, same: JSON.stringify(loose) === JSON.stringify(again), differs: JSON.stringify(loose) !== JSON.stringify(other)}; });
  ok(hu.exact && hu.maxT <= .0201 && hu.maxV <= .2001 && hu.moved > hu.n / 2, 'humanize 0 is exact; at full humanize hits wobble up to 20 ms and 20% velocity', hu);
  ok(hu.same && hu.differs, 'the wobble is seeded: the same seed gives the same wobble, another seed another', hu);
  const twice = await p.evaluate(async () => { const S = GROOVY.state, run = async () => { S.log.length = 0; GROOVY.start(); await new Promise(r => setTimeout(r, 4400)); GROOVY.stop(); const l = S.log.filter(e => e.pass === 'p0'), t0 = S.t0; return l.map(e => [e.channel, e.step, e.plays, +(e.t - l[0].t + (l[0].dt0 || 0)).toFixed(4)].join()).sort(); };
    S.pattern = 'intro'; const a = await run(), b = await run(); return {a, same: a.join() === b.join(), skipped: a.filter(x => x.includes('false')).length}; });
  ok(twice.same && twice.a.length > 10, 'playing the same bar twice plays it the same way: the same notes, the same chances, the same wobble', twice.a.length);

  // ---- 4. editing the grid edits rows
  const n0 = (await rows(p, 'notes')).length;
  const cell = '.rw-row[data-ch="snare"] .rw-step[data-step="7"]';
  ok(await p.getAttribute(cell, 'aria-pressed') === 'false', 'the snare\'s step 8 starts empty in the intro');
  await p.click(cell);
  let N = await p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === GROOVY.state.pattern && n.channel === 'snare' && n.step === '7'));
  ok(N.length === 1 && N[0].velocity === '0.8' && N[0].pitch === '' && await p.getAttribute(cell, 'aria-pressed') === 'true', 'a click on a step adds one note row', N);
  ok(await p.evaluate(() => /139 notes/.test(document.querySelector('.rw-rows summary').textContent)), 'the rows panel counts the new row');
  ok(await p.evaluate(() => GROOVY.toCSV('notes').includes('intro,snare,7,,0.8')), 'the downloadable notes.csv holds the new row');
  await p.click(cell); ok((await rows(p, 'notes')).length === n0, 'a second click takes the row out again');

  // velocity per step: drag the lane
  await p.click('.rw-row[data-ch="kick"] .rw-name');
  const vb = await (await p.$('.rw-vel')).boundingBox();
  await p.mouse.move(vb.x + vb.width / 32, vb.y + vb.height * .75); await p.mouse.down(); await p.mouse.move(vb.x + vb.width / 32 + 2, vb.y + vb.height * .7); await p.mouse.up();
  const kv = await p.evaluate(() => GROOVY.rows().notes.find(n => n.pattern === 'intro' && n.channel === 'kick' && n.step === '0').velocity);
  ok(Math.abs(+kv - .3) < .06, 'dragging the velocity lane writes the step\'s velocity', kv);
  ok(await p.evaluate(() => getComputedStyle(document.querySelector('.rw-row[data-ch="kick"] .rw-step[data-step="0"]')).getPropertyValue('--v').trim()) === kv, 'the step shows its new velocity');
  await p.focus('.rw-vb[data-step="0"]'); await p.keyboard.press('ArrowUp');
  ok(Math.abs(await p.evaluate(() => +GROOVY.rows().notes.find(n => n.pattern === 'intro' && n.channel === 'kick' && n.step === '0').velocity) - (+kv + .05)) < 1e-9, 'arrow keys on a velocity bar nudge it');

  // piano roll: the bass takes one note a step, chords take several
  await p.click('.rw-row[data-ch="bass"] .rw-name');
  await p.click('.rw-pc[data-pitch="C2"][data-step="4"]'); await p.click('.rw-pc[data-pitch="D2"][data-step="4"]');
  N = await p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'bass' && n.step === '4').map(n => n.pitch));
  ok(JSON.stringify(N) === '["D2"]', 'a bass step holds one note: a second pitch replaces the first', N);
  await p.click('.rw-row[data-ch="chords"] .rw-name');
  for (const x of ['C4', 'E4', 'G4']) await p.click(`.rw-pc[data-pitch="${x}"][data-step="12"]`);
  N = await p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'chords' && n.step === '12').map(n => n.pitch));
  ok(JSON.stringify(N) === '["C4","E4","G4"]', 'a chords step holds a whole chord, one row per note', N);
  ok(await p.evaluate(() => document.querySelector('.rw-row[data-ch="chords"] .rw-step[data-step="12"] span').textContent) === '3♪', 'the grid shows the chord as three notes');

  // sounds: a channel's instrument is a choice from sounds.csv of its kind
  await p.selectOption('.rw-row[data-ch="lead"] select[data-sound]', 'lead_la');
  ok(await p.evaluate(() => GROOVY.rows().channels.find(c => c.channel === 'lead').sound) === 'lead_la', 'choosing a sound writes the channel row');
  ok(await p.evaluate(() => [...document.querySelectorAll('.rw-row[data-ch="kick"] select[data-sound] option')].every(o => GROOVY.rows().sounds.find(s => s.sound === o.value).kind === 'drum')), 'a drum channel offers only drum sounds');

  // ---- 4b. (2.1) sound dials: every channel has its own; a turn writes a new tones row and leaves the old one alone
  const kn = await p.evaluate(() => { const out = {}; for (const id of ['kick', 'bass']){ document.querySelector(`.rw-row[data-ch="${id}"] .rw-name`).click(); out[id] = [...document.querySelectorAll('.rw-knob')].map(k => k.dataset.knob.split(':')[2]); out[id + 'Tips'] = [...document.querySelectorAll('.rw-knob')].every(k => k.title.length > 10); } return out; });
  ok(kn.kick.join() === 'tune,decay,cutoff,resonance,drive' && kn.bass.join() === 'tune,decay,cutoff,resonance,drive,attack,release' && kn.kickTips && kn.bassTips, 'drums get tune, decay, tone (cutoff, resonance) and drive; melodic channels add attack and release, each with a tooltip', kn);
  const t0 = await p.evaluate(() => JSON.stringify(GROOVY.rows().tones));
  const kb = await (await p.$('.rw-knob[data-knob="tone:bass:cutoff"]')).boundingBox();
  await p.mouse.move(kb.x + kb.width / 2, kb.y + 20); await p.mouse.down(); for (let i = 1; i <= 6; i++) await p.mouse.move(kb.x + kb.width / 2, kb.y + 20 + i * 8); await p.mouse.up();
  let TN = await p.evaluate(() => ({rows: GROOVY.rows().tones.filter(t => t.channel === 'bass'), now: GROOVY.tone('bass').cutoff, shown: document.querySelector('.rw-knob[data-knob="tone:bass:cutoff"]').getAttribute('aria-valuenow')}));
  ok(TN.rows.length === 2 && TN.rows[1].rev === '2' && +TN.rows[1].cutoff < 1900 && TN.rows[0].cutoff === '1900' && TN.now === +TN.rows[1].cutoff && +TN.shown === TN.now, 'dragging a dial down writes a second tones row (rev 2); rev 1 is untouched and the newest rev is the sound', TN);
  ok(JSON.parse(t0).every((r, i) => JSON.stringify(r) === JSON.stringify(TN.rows.length && JSON.parse(t0)[i])) && (await rows(p, 'tones')).slice(0, 9).every((r, i) => JSON.stringify(r) === JSON.stringify(JSON.parse(t0)[i])), 'no old tones row was changed');
  await p.focus('.rw-knob[data-knob="tone:bass:drive"]'); await p.keyboard.press('ArrowUp'); await p.keyboard.press('ArrowUp'); await p.waitForTimeout(600);
  TN = await p.evaluate(() => GROOVY.rows().tones.filter(t => t.channel === 'bass'));
  ok(TN.length === 3 && +TN[2].drive > 0 && TN[2].cutoff === TN[1].cutoff, 'arrow keys turn a dial too; a pause writes one row that carries the other dials forward', TN);
  const snd = await p.evaluate(async () => { const R = GROOVY.rows(), keep = JSON.stringify(R.tones), bright = await GROOVY.render('groove');
    R.channels.forEach(c => R.tones.push(Object.assign({}, GROOVY.tone(c.channel), {channel: c.channel, rev: '99', cutoff: '60', attack: c.kind === 'drum' ? '' : '0.005', release: c.kind === 'drum' ? '' : '0.3'})));
    const dark = await GROOVY.render('groove');
    R.tones = JSON.parse(keep); R.channels.forEach(c => R.tones.push(Object.assign({}, GROOVY.tone(c.channel), {channel: c.channel, rev: '99', drive: '1', attack: c.kind === 'drum' ? '' : '0.005', release: c.kind === 'drum' ? '' : '0.3'})));
    const hot = await GROOVY.render('groove'); R.tones = JSON.parse(keep); return {bright: bright.rms, dark: dark.rms, hot: hot.rms, hotPeak: hot.peak}; });
  ok(snd.dark < snd.bright * .7 && snd.hot > snd.bright && snd.hotPeak < 1, 'the dials change the sound: the cutoff at 60 Hz is darker and quieter, full drive is hotter and still never clips', snd);

  // ---- 4c. (2.2) step dials: pitch, gate, chance and ratchet beside velocity, one lane at a time, drawn by dragging
  await p.click('.rw-row[data-ch="kick"] .rw-name');
  ok(await p.evaluate(() => [...document.querySelectorAll('[data-act="lane"]')].map(b => b.dataset.lane).join()) === 'velocity,semi,gate,chance,ratchet', 'the lane offers velocity, pitch, gate, chance and ratchet');
  const drawLane = async (lane, step, frac) => { await p.click(`[data-act="lane"][data-lane="${lane}"]`); const bb = await (await p.$('.rw-vel')).boundingBox(), x = bb.x + (step + .5) * bb.width / 16;
    await p.mouse.move(x, bb.y + bb.height * (1 - frac)); await p.mouse.down(); await p.mouse.move(x + 1, bb.y + bb.height * (1 - frac)); await p.mouse.up(); return p.evaluate(s => GROOVY.rows().notes.find(n => n.pattern === 'intro' && n.channel === 'kick' && n.step === String(s)), step); };
  let kick = await drawLane('chance', 0, .5);
  ok(kick.chance === '0.5' && kick.velocity !== '0.5' && await p.evaluate(() => document.querySelector('.rw-vel').dataset.lanefor) === 'chance', 'one lane shows at a time; dragging the chance lane writes the step\'s chance only', kick);
  kick = await drawLane('semi', 0, .99); ok(kick.semi === '12', 'the pitch lane draws from the middle: the top is +12 semitones', kick);
  kick = await drawLane('semi', 0, .5); ok(kick.semi === '0', 'the middle of the pitch lane is no change', kick);
  kick = await drawLane('ratchet', 8, .7); ok(kick.ratchet === '3', 'the ratchet lane writes 1 to 4 repeats', kick);
  kick = await drawLane('gate', 8, .5); ok(Math.abs(+kick.gate - 8) < .3, 'the gate lane writes a length in steps', kick);
  ok(await p.evaluate(() => { const b = document.querySelector('.rw-row[data-ch="kick"] .rw-step[data-step="8"]'); return b.querySelector('em').textContent === '•••' && /3 hits/.test(b.getAttribute('aria-label')) && document.querySelector('.rw-row[data-ch="kick"] .rw-step[data-step="0"]').classList.contains('maybe'); }), 'the grid marks a ratchet with dots and a chance step with stripes, and says both');
  const sn = await p.evaluate(() => { const sd = GROOVY.stepDur(), hu = GROOVY.rows().effects.find(e => e.param === 'humanize'), was = hu.value; hu.value = '0'; const r = GROOVY.stepNotes('intro', 8, 'p0').find(x => x.channel === 'kick'); hu.value = was; return {n: r.hits.length, gaps: r.hits.map(h => +(h.dt / sd).toFixed(3)), gate: r.hits[0].gate}; });
  ok(sn.n === 3 && sn.gaps.join() === '0,0.333,0.667' && Math.abs(sn.gate - 8 / 3) < .1, 'a ratchet of 3 plays three hits spread evenly inside the step, each with a third of the gate', sn);
  const ch = await p.evaluate(() => { let a = 0, again = 0; for (let i = 0; i < 400; i++){ const x = GROOVY.stepNotes('intro', 0, 'p' + i).find(x => x.channel === 'kick'); if (x.plays) a++; if (GROOVY.stepNotes('intro', 0, 'p' + i).find(x => x.channel === 'kick').plays === x.plays) again++; } return {a, again}; });
  ok(ch.a > 150 && ch.a < 250 && ch.again === 400, 'a 50% step plays about half the passes, and the same passes every time', ch);
  await drawLane('chance', 0, 1); await drawLane('ratchet', 8, 0); await drawLane('gate', 8, .25); await p.click('[data-act="lane"][data-lane="velocity"]');
  const gt = await p.evaluate(async () => { const R = GROOVY.rows(), keep = JSON.stringify(R.notes), ch = R.notes.filter(n => n.pattern === 'groove' && n.channel !== 'chords');
    const kt = JSON.stringify(R.tones); R.tones.push(Object.assign({}, GROOVY.tone('chords'), {channel: 'chords', rev: '99', release: '0.05'}));
    R.notes = R.notes.filter(n => !ch.includes(n)); R.notes.filter(n => n.pattern === 'groove').forEach(n => { n.gate = '0.1'; }); const short = await GROOVY.render('groove');
    R.notes.filter(n => n.pattern === 'groove').forEach(n => { n.gate = '4'; }); const long = await GROOVY.render('groove'); R.notes = JSON.parse(keep); R.tones = JSON.parse(kt); return {short: short.rms, long: long.rms}; });
  ok(gt.short < gt.long * .8, 'with a short release, a short gate cuts the chords off sooner than a long one', gt);

  // ---- 5. patterns
  await p.click('[data-act="patdup"]');
  let P = await p.evaluate(() => ({pats: GROOVY.rows().patterns.length, cur: GROOVY.state.pattern, n: GROOVY.rows().notes.filter(n => n.pattern === GROOVY.state.pattern).length, src: GROOVY.rows().notes.filter(n => n.pattern === 'intro').length}));
  ok(P.pats === shipped.patterns + 1 && P.n === P.src && P.cur !== 'intro', 'Duplicate makes a pattern row and copies every note row', P);
  await p.fill('[data-patname]', 'Intro two'); await p.press('[data-patname]', 'Enter'); await p.click('.rw-pats h2');
  ok(await p.evaluate(() => GROOVY.rows().patterns.find(x => x.pattern === GROOVY.state.pattern).name) === 'Intro two', 'renaming writes the pattern row');
  await p.selectOption('[data-patsteps]', '8');
  ok(await p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === GROOVY.state.pattern).every(n => +n.step < 8) && document.querySelectorAll('.rw-row[data-ch="kick"] .rw-step').length === 8), 'eight steps: the grid shrinks and notes past the end go');
  await p.selectOption('[data-patsteps]', '12'); await p.selectOption('[data-patdiv]', '3');
  ok(await p.evaluate(() => { const P = GROOVY.rows().patterns.find(x => x.pattern === GROOVY.state.pattern); const beats = [...document.querySelectorAll('.rw-ruler i.beat')].map(i => i.dataset.step).join(); return P.div === '3' && beats === '0,3,6,9' && Math.abs(GROOVY.stepDur(P) - 60 / (+GROOVY.rows().effects.find(e => e.param === 'bpm').value) / 3) < 1e-9; }), 'triplet grid (div=3): writes the pattern row, moves beat markers to every 3 steps, and sets stepDur to 1/3 beat');
  await p.click('[data-act="patdel"]');
  ok((await rows(p, 'patterns')).length === shipped.patterns, 'Delete removes the pattern row');

  // ---- 6. (2.5) the song: rows of (order, pattern, bars, label, bpm) drawn as a timeline you drag patterns onto, reorder and stretch
  const order = () => p.evaluate(() => GROOVY.rows().song.slice().sort((a, b) => a.order - b.order).map(s => s.pattern + ':' + s.bars));
  ok((await order()).join() === 'intro:1,groove:2,lift:2,break:1,groove:1,lift:2' && await p.evaluate(() => Object.keys(GROOVY.rows().song[0]).join()) === 'order,pattern,bars,label,bpm', 'the song is rows of order, pattern, bars, label and bpm', await order());
  ok(await p.evaluate(() => { const bs = [...document.querySelectorAll('.rw-block')], w = bs.map(b => b.getBoundingClientRect().width); return bs.length === 6 && Math.abs(w[1] / w[0] - 2) < .15 && Math.abs(w[2] / w[3] - 2) < .15; }), 'each block on the timeline is as wide as its bars');
  const center = async sel => { const b = await (await p.$(sel)).boundingBox(); return {x: b.x + b.width / 2, y: b.y + b.height / 2, b}; };
  const dragTo = async (from, x, y) => { await p.mouse.move(from.x, from.y); await p.mouse.down(); for (let i = 1; i <= 8; i++) await p.mouse.move(from.x + (x - from.x) * i / 8, from.y + (y - from.y) * i / 8); await p.mouse.up(); };
  let tgt = await center('.rw-block[data-sec="1"]'); await dragTo(await center('.rw-src[data-src="break"]'), tgt.b.x + 4, tgt.y);
  ok((await order()).join() === 'intro:1,break:1,groove:2,lift:2,break:1,groove:1,lift:2', 'dragging a pattern onto the timeline puts a new section row where it is dropped', await order());
  tgt = await center('.rw-block[data-sec="6"]'); await dragTo(await center('.rw-block[data-sec="1"] .rw-secgo'), tgt.b.x + tgt.b.width - 4, tgt.y);
  ok((await order()).join() === 'intro:1,groove:2,lift:2,break:1,groove:1,lift:2,break:1', 'dragging a block reorders the section rows', await order());
  const g = await center('.rw-block[data-sec="6"] [data-grip]'), bw = (await center('.rw-block[data-sec="0"]')).b.width;
  await dragTo(g, g.x + bw * 2, g.y);
  ok((await order()).slice(-1)[0] === 'break:3', 'dragging a block\'s right edge stretches it to more bars', await order());
  await p.click('.rw-src[data-src="lift"]');
  ok((await order()).length === 8 && (await order())[7] === 'lift:1', 'a click on a palette pattern adds it at the end', await order());
  await p.click('.rw-block[data-sec="7"] .rw-secgo'); await p.click('.rw-secedit [data-act="secmore"]'); await p.click('.rw-secedit [data-act="secleft"]');
  ok((await order()).slice(-2).join() === 'lift:2,break:3', 'the picked section\'s editor writes bars and order too (for the keyboard)', await order());
  const secsBefore = await p.evaluate(() => GROOVY.score().seconds);
  await p.fill('.rw-secedit [data-secbpm]', '120'); await p.press('.rw-secedit [data-secbpm]', 'Enter'); await p.dispatchEvent('.rw-secedit [data-secbpm]', 'change');
  const secT = await p.evaluate(() => ({bpm: GROOVY.rows().song.slice().sort((a, b) => a.order - b.order)[6].bpm, secs: GROOVY.score().seconds, badge: document.querySelector('.rw-block[data-sec="6"]').textContent}));
  ok(secT.bpm === '120' && Math.abs(secT.secs - secsBefore) > 1 && /120 bpm/.test(secT.badge), 'section tempo writes song.bpm, badges the block, and changes song duration', secT);
  await p.fill('.rw-secedit [data-secbpm]', ''); await p.dispatchEvent('.rw-secedit [data-secbpm]', 'change');
  await p.click('.rw-secedit [data-act="secdel"]'); await p.click('.rw-block[data-sec="6"] .rw-secgo'); await p.click('.rw-secedit [data-act="secdel"]');
  ok((await order()).join() === 'intro:1,groove:2,lift:2,break:1,groove:1,lift:2', 'Remove takes section rows out', await order());
  const walk = await p.evaluate(() => { const S = GROOVY.state; S.mode = 'song'; GROOVY.rows().effects.find(e => e.param === 'loop').value = '0'; const out = []; let pos = {g: -1}; for (let i = 0; i < 16 * 10; i++){ pos = GROOVY.advance(pos); if (pos.step === 0) out.push(GROOVY.rows().song.slice().sort((a, b) => a.order - b.order)[pos.sec].pattern + pos.rep); } S.mode = 'pattern'; return out; });
  ok(JSON.stringify(walk) === JSON.stringify(['intro0', 'groove0', 'groove1', 'lift0', 'lift1', 'break0', 'groove0', 'lift0', 'lift1', 'intro0']), 'the song walks its timeline: each section lasts its bars, then the song starts again', walk);
  // the loop range: drag along the ruler, and the switch
  const r2 = await center('.rw-tlruler i[data-bar="3"]'), r4 = await center('.rw-tlruler i[data-bar="4"]');
  await dragTo(r2, r4.x, r4.y);
  let LP = await p.evaluate(() => { const e = k => GROOVY.rows().effects.find(x => x.unit === 'song' && x.param === k).value; return {on: e('loop'), from: e('from'), to: e('to'), btn: document.querySelector('[data-act="looptog"]').getAttribute('aria-pressed')}; });
  ok(LP.on === '1' && LP.from === '3' && LP.to === '4' && LP.btn === 'true', 'dragging along the ruler sets a loop range (bars 3 to 4) and turns the loop on', LP);
  const lw = await p.evaluate(() => { const S = GROOVY.state; S.mode = 'song'; const out = []; let pos = {g: 47}; for (let i = 0; i < 16 * 5; i++){ pos = GROOVY.advance(pos); if (pos.step === 0) out.push(Math.floor(pos.g / 16) + 1); } S.mode = 'pattern'; return out; });
  ok(lw.join() === '4,3,4,3,4', 'with the loop on, the song plays bars 3 and 4 over and over', lw);
  await p.focus('[data-lh="to"]'); await p.keyboard.press('ArrowRight');
  ok(await p.evaluate(() => GROOVY.rows().effects.find(x => x.unit === 'song' && x.param === 'to').value) === '5', 'the loop ends move with the arrow keys too');
  await p.click('[data-act="looptog"]');
  ok(await p.evaluate(() => GROOVY.rows().effects.find(x => x.unit === 'song' && x.param === 'loop').value) === '0', 'the loop switch turns it off again');
  await p.click('[data-mode="song"]'); await p.click('.rw-block[data-sec="3"] .rw-secgo'); await p.click('[data-act="play"]'); await p.waitForTimeout(500);
  const sg = await p.evaluate(() => ({pat: GROOVY.state.pattern, log: [...new Set(GROOVY.state.log.slice(-20).map(e => e.pattern))], now: document.querySelector('.rw-sec.now') && document.querySelector('.rw-sec.now').dataset.sec, head: document.querySelector('.rw-tlhead').style.display !== 'none'}));
  await p.click('[data-act="play"]'); await p.click('[data-mode="pattern"]');
  ok(sg.pat === 'break' && sg.log.join() === 'break' && sg.now === '3' && sg.head, 'Play song from a picked section plays from there; the grid follows and a playhead crosses the timeline', sg);
  ok(await p.evaluate(() => document.querySelector('[data-mode="pattern"]').getAttribute('aria-checked') === 'true' && document.querySelector('[data-mode="song"]').getAttribute('aria-checked') === 'false'), 'a switch chooses between looping the pattern and playing the song');

  // ---- 7. the mixer: rows, mute and solo
  await p.evaluate(() => { const i = document.querySelector('[data-mix="hat.level"]'); i.value = .2; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); });
  ok((await rows(p, 'mixer')).find(m => m.channel === 'hat').level === '0.2', 'a level dial writes the mixer row');
  await p.click('.rw-strip[data-ch="kick"] [data-act="mute"]');
  ok(await p.evaluate(() => GROOVY.rows().mixer.find(m => m.channel === 'kick').mute === '1' && !GROOVY.audible('kick') && document.querySelector('.rw-row[data-ch="kick"]').classList.contains('off')), 'mute writes the row and dims the channel');
  await p.click('.rw-row[data-ch="kick"] [data-act="solo"]'); await p.click('.rw-row[data-ch="snare"] [data-act="solo"]');
  ok(await p.evaluate(() => GROOVY.audible('kick') && GROOVY.audible('snare') && !GROOVY.audible('hat') && !GROOVY.audible('bass')), 'solo wins over mute, and two solos add up');
  const solo = await p.evaluate(async () => { const S = GROOVY.state; S.pattern = 'groove'; S.log.length = 0; GROOVY.start(); await new Promise(r => setTimeout(r, 1200)); GROOVY.stop(); return [...new Set(S.log.map(e => e.channel))].sort(); });
  ok(JSON.stringify(solo) === '["kick","snare"]', 'only the soloed channels play', solo);
  for (const [c, a] of [['kick', 'solo'], ['snare', 'solo'], ['kick', 'mute']]) await p.click(`.rw-row[data-ch="${c}"] [data-act="${a}"]`);
  ok(D.channels === (await p.evaluate(() => GROOVY.rows().channels.filter(c => GROOVY.audible(c.channel)).length)), 'with no solo and no mute every channel plays again');

  // (2.4) every strip: level, pan, mute, solo, an echo send and a room send, each with its value; meters move with the music
  const strip = await p.evaluate(() => [...document.querySelectorAll('.rw-strip[data-ch]')].every(s => ['level', 'pan', 'echo', 'reverb'].every(k => s.querySelector(`[data-mix$=".${k}"]`)) && s.querySelector('[data-act="mute"]') && s.querySelector('[data-act="solo"]') && s.querySelector('.rw-meter')));
  ok(strip, 'every channel feeds a strip with level, pan, mute, solo, an echo send and a room send');
  await p.evaluate(() => { const i = document.querySelector('[data-mix="hat.pan"]'); i.value = -.5; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); });
  ok(await p.evaluate(() => GROOVY.rows().mixer.find(m => m.channel === 'hat').pan === '-0.5' && document.querySelector('[data-mix="hat.pan"]').nextElementSibling.textContent === 'L50' && document.querySelector('[data-mix="hat.level"]').nextElementSibling.textContent === '-14.0 dB'), 'pan writes the mixer row; each fader shows its value (L50, -14.0 dB)');
  ok(await p.evaluate(() => /dotted eighth/.test(document.querySelector('[data-out="echo.steps"]').textContent) && document.querySelector('.rw-master [data-mix], .rw-master [data-fx="master.limit"]') && document.querySelector('[data-gr]')), 'the echo says its time as a note length; the master strip has a limiter and its reading');
  const mv = await p.evaluate(async () => { const S = GROOVY.state; S.pattern = 'groove'; GROOVY.start(); const w = {kick: new Set(), master: new Set()};
    for (let i = 0; i < 30; i++){ await new Promise(r => setTimeout(r, 40)); w.kick.add(document.querySelector('.rw-meter[data-meter="kick"] i').style.width); w.master.add(document.querySelector('.rw-meter[data-meter="*"] i').style.width); }
    GROOVY.stop(); return {kick: w.kick.size, master: w.master.size, after: document.querySelector('.rw-meter[data-meter="kick"] i').style.width}; });
  ok(mv.kick > 5 && mv.master > 5 && /^0(\.0)?%$/.test(mv.after), 'the meters move with the music while it plays (even with sound off) and fall to nothing when it stops', mv);

  // ---- 8. remembered: the edits survive a reload; Back to the shipped rows undoes them
  await p.reload(); await p.waitForFunction(() => window.GROOVY && document.querySelector('.rw-step'));
  ok(await p.evaluate(() => GROOVY.rows().channels.find(c => c.channel === 'lead').sound === 'lead_la' && GROOVY.rows().notes.some(n => n.pattern === 'intro' && n.channel === 'chords' && n.step === '12')), 'the edited rows are still there after a reload');
  ok(await p.evaluate(() => { const H = GROOVY.history, n = JSON.stringify(GROOVY.rows()); if (H.head - H.seed < 10) return false; GROOVY.undo(); const changed = JSON.stringify(GROOVY.rows()) !== n; GROOVY.redo(); return changed && JSON.stringify(GROOVY.rows()) === n; }), 'the edit rows survive a reload too, so undo and redo still work');
  await p.click('.rw-rows summary'); await p.click('[data-act="reset"]');
  ok(JSON.stringify(await p.evaluate(() => GROOVY.rows())) === JSON.stringify(await p.evaluate(() => GROOVY_ROWS)), 'Back to the shipped rows restores every table');

  // ---- 9. CSV out and back in; a bad file is refused and changes nothing
  const csv = await p.evaluate(() => GROOVY.toCSV('notes'));
  ok(csv === fs.readFileSync(path.join(HERE, 'rows', 'notes.csv'), 'utf-8'), 'the page writes notes.csv byte for byte as it shipped');
  await p.click('[data-act="rowstab"][data-t="song"]');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'groovy-in-')); fs.writeFileSync(path.join(tmp, 'song.csv'), 'order,pattern,bars,label\n1,lift,3,Only\n'); fs.writeFileSync(path.join(tmp, 'bad.csv'), 'order,pattern,bars,label\n1,nowhere,3,\n');
  await p.setInputFiles('[data-load="song"]', path.join(tmp, 'bad.csv')); await p.waitForTimeout(200);
  ok(/Not loaded/.test(await p.textContent('.rw-loadmsg')) && (await rows(p, 'song')).length === shipped.song, 'a song.csv naming a missing pattern is refused and nothing changes', await p.textContent('.rw-loadmsg'));
  await p.setInputFiles('[data-load="song"]', path.join(tmp, 'song.csv')); await p.waitForTimeout(200);
  ok(await p.evaluate(() => GROOVY.rows().song.length === 1 && document.querySelectorAll('.rw-sec').length === 1 && /Lift · 3 bars/.test(document.querySelector('.rw-sec').textContent)), 'a loaded song.csv redraws the song');
  await p.click('[data-act="reset"]');
  // ---- 9b. (2.6) as data: every edit is a row with its time; undo, redo, replay; the song out as CSV, WAV and MIDI, and back in
  const canon = T => JSON.stringify(Object.keys(T).sort().map(t => [t, T[t].map(r => JSON.stringify(r)).sort()]));
  const before = await p.evaluate(() => ({g: GROOVY.history.groups.length, head: GROOVY.history.head, rows: JSON.stringify(GROOVY.rows())}));
  await p.click('.rw-row[data-ch="clap"] .rw-step[data-step="5"]');
  let HG = await p.evaluate(() => { const H = GROOVY.history, G = H.groups[H.groups.length - 1]; return {g: H.groups.length, head: H.head, time: G.time, label: G.label, ops: G.ops.map(o => [o.t, o.k, !!o.b, !!o.a])}; });
  ok(HG.g === before.g + 1 && HG.head === before.head + 1 && /^\d{4}-\d\d-\d\dT/.test(HG.time) && /Clap step 6: on/.test(HG.label) && JSON.stringify(HG.ops) === JSON.stringify([['notes', 'intro|clap|5|', false, true]]), 'a click is one new edit row: its time, what it did, and the note row it added', HG);
  await p.click('.rw-row[data-ch="kick"] .rw-name'); await p.focus('.rw-knob[data-knob="tone:kick:tune"]'); await p.keyboard.press('ArrowUp'); await p.waitForTimeout(600);
  await p.evaluate(() => { const i = document.querySelector('[data-mix="bass.level"]'); i.value = .3; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); });
  const mid = await p.evaluate(() => ({rows: JSON.stringify(GROOVY.rows()), tones: GROOVY.rows().tones.length, head: GROOVY.history.head}));
  ok(mid.head === before.head + 3, 'a dial turn and a fader move are an edit each', mid.head - before.head);
  await p.click('.rw-history summary');
  ok(await p.evaluate(() => { const t = document.querySelector('.rw-edits tbody'); return t.querySelectorAll('tr').length > 20 && /mixer/.test(t.textContent) && /level 0\.8 → 0\.3/.test(t.textContent) && /tones/.test(t.textContent); }), 'the edits panel shows the rows: table, row, and what changed (level 0.8 → 0.3)');
  await p.keyboard.press('Control+z');
  ok(await p.evaluate(() => GROOVY.rows().mixer.find(m => m.channel === 'bass').level === '0.8' && document.querySelectorAll('.rw-edits tr.undone').length === 1), 'Ctrl+Z undoes the last edit, and its row shows as undone');
  await p.click('.rw-history [data-act="undo"]'); await p.click('.rw-history [data-act="undo"]');
  ok(await p.evaluate(() => JSON.stringify(GROOVY.rows())) === before.rows, 'undoing every edit walks back to exactly the rows before them (the tones row is gone again)');
  await p.click('.rw-history [data-act="redo"]'); await p.click('.rw-history [data-act="redo"]'); await p.keyboard.press('Control+Shift+z');
  ok(await p.evaluate(() => JSON.stringify(GROOVY.rows())) === mid.rows, 'redo walks forward to the same rows again');
  ok(await p.evaluate(() => { try { GROOVY.history.groups.slice(0, GROOVY.history.seed).forEach(() => {}); } catch (e) {} const H = GROOVY.history; return H.seed > 5 && H.groups[0].time === 'shipped'; }), 'the shipped song is the first edits: the instruments and layout, then each pattern\'s notes, channel by channel');
  const rp = await p.evaluate(async () => { const want = JSON.stringify(GROOVY.rows()), H = GROOVY.history, seen = []; const t = setInterval(() => seen.push(GROOVY.rows().notes.length), 60);
    await GROOVY.replay(); clearInterval(t); return {want, got: JSON.stringify(GROOVY.rows()), seen, n: H.head, groups: H.groups.length}; });
  ok(canon(JSON.parse(rp.got)) === canon(JSON.parse(rp.want)) && rp.groups === HG.g + 2 && rp.seen[0] < 20 && rp.seen.some(x => x > 40 && x < 130), 'Replay my session rebuilds the song from empty, edit by edit, and ends on the same rows', {seen: rp.seen.slice(0, 12), n: rp.n});
  // export the song as CSV rows and import it back
  const dl = p.waitForEvent('download'); await p.click('.rw-history [data-act="xcsv"]'); const d = await dl; const songFile = path.join(tmp, 'groovy-song.csv'); await d.saveAs(songFile);
  const exported = fs.readFileSync(songFile, 'utf-8'), was = await p.evaluate(() => JSON.stringify(GROOVY.rows()));
  ok(d.suggestedFilename() === 'groovy-song.csv' && /^table,/.test(exported) && exported.split('\n').length > 200, 'Export CSV downloads every table as rows of one file', exported.slice(0, 80));
  await p.click('[data-act="patclear"]'); await p.click('.rw-chip[data-pat="groove"]'); await p.click('[data-act="patclear"]');
  ok(await p.evaluate(w => JSON.stringify(GROOVY.rows()) !== w, was), 'two patterns cleared: the song is different now');
  await p.setInputFiles('[data-import]', songFile); await p.waitForTimeout(300);
  ok(canon(JSON.parse(await p.evaluate(() => JSON.stringify(GROOVY.rows())))) === canon(JSON.parse(was)) && /Imported/.test(await p.textContent('.rw-importmsg')), 'importing the CSV gives back the same song, row for row');
  ok(await p.evaluate(() => GROOVY.history.groups[GROOVY.history.head - 1].label.startsWith('Imported')), 'the import is itself one edit, so it can be undone');
  fs.writeFileSync(path.join(tmp, 'notsong.csv'), 'table,order,pattern,bars\nsong,1,nowhere,1\n'); await p.setInputFiles('[data-import]', path.join(tmp, 'notsong.csv')); await p.waitForTimeout(200);
  ok(/Not imported/.test(await p.textContent('.rw-importmsg')), 'a CSV that isn\'t a whole Groovy song is refused', await p.textContent('.rw-importmsg'));
  // (review fix 1) the header's Export menu: CSV, WAV, MIDI and Import CSV, one click deep, by mouse or keyboard
  await p.click('[data-act="xmenu"]');
  const xm = await p.evaluate(() => { const m = document.querySelector('#rw-xmenu'), b = document.querySelector('[data-act="xmenu"]'); return {open: !m.hidden, role: m.getAttribute('role'), pop: b.getAttribute('aria-haspopup'), exp: b.getAttribute('aria-expanded'), items: [...m.querySelectorAll('[role=menuitem]')].map(i => i.textContent.split(' ')[0]).join(), focus: document.activeElement.dataset.act, inHeader: !!b.closest('header')}; });
  ok(xm.open && xm.role === 'menu' && xm.pop === 'menu' && xm.exp === 'true' && xm.items === 'CSV,WAV,MIDI,MusicXML,Import,Import' && xm.focus === 'xcsv' && xm.inHeader, '(fix 1) the header has an Export button that opens a menu of CSV, WAV, MIDI, MusicXML, Import CSV and Import sheet music or MIDI, focus on its first item', xm);
  await p.keyboard.press('ArrowDown'); await p.keyboard.press('ArrowDown'); const xk1 = await p.evaluate(() => document.activeElement.dataset.act); await p.keyboard.press('End'); const xk2 = await p.evaluate(() => document.activeElement.dataset.act);
  await p.keyboard.press('Escape'); const xk3 = await p.evaluate(() => ({hidden: document.querySelector('#rw-xmenu').hidden, focus: document.activeElement.dataset.act, exp: document.querySelector('[data-act="xmenu"]').getAttribute('aria-expanded')}));
  ok(xk1 === 'xmidi' && xk2 === 'xscore' && xk3.hidden && xk3.focus === 'xmenu' && xk3.exp === 'false', '(fix 1) arrow keys and End move through the Export menu; Escape closes it and gives the focus back to the button', {xk1, xk2, xk3});
  await p.keyboard.press('ArrowDown'); const dlh = p.waitForEvent('download'); await p.keyboard.press('Enter'); const dh = await dlh;
  ok(dh.suggestedFilename() === 'groovy-song.csv' && await p.evaluate(() => document.querySelector('#rw-xmenu').hidden && document.querySelectorAll('[data-act="xcsv"]').length === 2), '(fix 1) ArrowDown on the button opens the menu and Enter on CSV downloads the song; the Edits panel keeps its own copies', dh.suggestedFilename());
  await p.click('[data-act="patclear"]');
  await p.click('[data-act="xmenu"]'); const fc = p.waitForEvent('filechooser'); await p.click('#rw-xmenu [data-act="ximport"]'); await (await fc).setFiles(songFile); await p.waitForTimeout(300);
  const xi = await p.evaluate(() => ({toast: document.querySelector('.rw-toast').hidden ? '' : document.querySelector('.rw-toast').textContent, menu: document.querySelector('#rw-xmenu').hidden}));
  ok(canon(JSON.parse(await p.evaluate(() => JSON.stringify(GROOVY.rows())))) === canon(JSON.parse(was)) && /Imported \d+ rows/.test(xi.toast) && xi.menu, '(fix 1) Import CSV… from the Export menu reads the song back and says so in a note at the foot of the screen', xi);
  await p.click('[data-act="xmenu"]'); await p.mouse.click(5, 600); ok(await p.evaluate(() => document.querySelector('#rw-xmenu').hidden), '(fix 1) a click elsewhere closes the Export menu');
  // WAV rendered offline, and MIDI
  const wav = await p.evaluate(async () => { const w = await GROOVY.wavFile(), v = new DataView(w.bytes), s = (o, n) => String.fromCharCode(...new Uint8Array(w.bytes, o, n)); let peak = 0; for (let o = 44; o < w.bytes.byteLength; o += 2) peak = Math.max(peak, Math.abs(v.getInt16(o, true)));
    return {riff: s(0, 4), wave: s(8, 4), ch: v.getUint16(22, true), rate: v.getUint32(24, true), bits: v.getUint16(34, true), secs: (w.bytes.byteLength - 44) / 4 / 44100, song: GROOVY.score().seconds, peak, notes: w.notes}; });
  ok(wav.riff === 'RIFF' && wav.wave === 'WAVE' && wav.ch === 2 && wav.rate === 44100 && wav.bits === 16 && Math.abs(wav.secs - wav.song - 2.5) < .05 && wav.peak > 20000 && wav.peak < 32768, 'the WAV is the whole song rendered offline: 16-bit stereo at 44.1 kHz, the song\'s length plus its tail, never clipping', wav);
  const dlw = p.waitForEvent('download'); await p.click('.rw-history [data-act="xwav"]'); ok((await dlw).suggestedFilename() === 'groovy-song.wav', 'the WAV button downloads it');
  const mf = await p.evaluate(() => { const m = GROOVY.midiFile(); return {bytes: [...m.bytes], notes: m.notes, tracks: m.tracks, events: GROOVY.score().ev.length, chans: [...new Set(GROOVY.score().ev.map(e => e.channel))].length}; });
  const mb = Buffer.from(mf.bytes), mid0 = {head: mb.toString('latin1', 0, 4), fmt: mb.readUInt16BE(8), ntr: mb.readUInt16BE(10), ppq: mb.readUInt16BE(12)}; let pos = 14, ons = 0, tempo = 0, drums = 0;
  for (let k = 0; k < mid0.ntr; k++){ const len = mb.readUInt32BE(pos + 4), end = pos + 8 + len; let i = pos + 8, run = 0; const vlq = () => { let n = 0, c; do { c = mb[i++]; n = n * 128 + (c & 127); } while (c & 128); return n; };
    while (i < end){ vlq(); let st = mb[i]; if (st === 0xFF){ const ty = mb[i + 1]; i += 2; const l = vlq(); if (ty === 0x51) tempo = mb.readUIntBE(i, 3); i += l; } else { if (st & 128) i++; else st = run; run = st; const a = mb[i], b2 = mb[i + 1]; if ((st & 0xF0) === 0x90 && b2 > 0){ ons++; if ((st & 15) === 9) drums++; } i += (st & 0xF0) === 0xC0 ? 1 : 2; } }
    pos = end; }
  ok(mid0.head === 'MThd' && mid0.fmt === 1 && mid0.ppq === 96 && mid0.ntr === mf.chans + 1 && ons === mf.events && tempo === 600000 && drums > 0, 'the MIDI file has a tempo track and a track per channel, with every note the song plays (drums on channel 10)', {mid0, ons, events: mf.events, tempo, drums});
  ok(p.errs.length === 0, 'no script errors in the whole session', p.errs);

  // ---- 9c. (2.7) feel and reach: keys, the row menu, painting, tooltips, a pulsing playhead
  await p.click('.rw-chip[data-pat="intro"]');
  await p.focus('.rw-row[data-ch="kick"] .rw-step[data-step="0"]'); await p.keyboard.press('Space'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => GROOVY.state.playing && GROOVY.rows().notes.some(n => n.pattern === 'intro' && n.channel === 'kick' && n.step === '0')), 'Space on a focused step plays (it does not toggle the step)');
  await p.keyboard.press('Space'); ok(await p.evaluate(() => !GROOVY.state.playing), 'and Space stops');
  await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowDown');
  let fk = await p.evaluate(() => { const a = document.activeElement; return a.classList.contains('rw-step') && a.closest('[data-ch]').dataset.ch + '@' + a.dataset.step; });
  ok(fk === 'snare@2' && await p.evaluate(() => document.querySelectorAll('.rw-step[tabindex="0"]').length) === 1, 'arrow keys move around the grid (one step is in the tab order at a time)', fk);
  await p.keyboard.press('Enter');
  ok(await p.evaluate(() => GROOVY.rows().notes.some(n => n.pattern === 'intro' && n.channel === 'snare' && n.step === '2')), 'Enter toggles the step');
  await p.keyboard.press('Enter'); await p.keyboard.press('7');
  fk = await p.evaluate(() => ({sel: GROOVY.state.sel, f: document.activeElement.closest('[data-ch]').dataset.ch + '@' + document.activeElement.dataset.step, lane: document.querySelector('.rw-lanehead h3').textContent}));
  ok(fk.sel === 'bass' && fk.f === 'bass@2' && /Bass/.test(fk.lane), 'number keys pick a channel (7 is the bass) and the focus follows', fk);
  // the row menu
  await p.click('.rw-row[data-ch="hat"] .rw-step[data-step="0"]', {button: 'right'});
  ok(await p.evaluate(() => [...document.querySelectorAll('.rw-menu [data-m]')].map(b => b.dataset.m).join()) === 'copy,paste,fill2,fill4,left,right,random,clear', 'right-click on a step opens the row menu: copy, paste, fill every 2 or 4, shift left or right, randomize, clear');
  const hatSteps = () => p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'hat').map(n => +n.step).sort((a, b) => a - b).join());
  await p.click('.rw-menu [data-m="fill4"]'); ok(await hatSteps() === '0,4,8,12', 'Fill every 4 steps', await hatSteps());
  await p.click('.rw-row[data-ch="hat"] .rw-step[data-step="1"]', {button: 'right'}); await p.click('.rw-menu [data-m="fill2"]'); ok(await hatSteps() === '1,3,5,7,9,11,13,15', 'Fill every 2 starts from the step you right-clicked', await hatSteps());
  await p.click('.rw-row[data-ch="hat"] .rw-name', {button: 'right'}); await p.click('.rw-menu [data-m="right"]'); ok(await hatSteps() === '0,2,4,6,8,10,12,14', 'Shift right moves the row a step (and wraps)', await hatSteps());
  await p.click('.rw-row[data-ch="hat"] .rw-name', {button: 'right'}); await p.click('.rw-menu [data-m="left"]'); ok(await hatSteps() === '1,3,5,7,9,11,13,15', 'Shift left', await hatSteps());
  await p.click('.rw-row[data-ch="hat"] .rw-name', {button: 'right'}); await p.click('.rw-menu [data-m="copy"]');
  await p.click('.rw-row[data-ch="lead"] .rw-step[data-step="3"]', {button: 'right'}); await p.click('.rw-menu [data-m="paste"]');
  ok(await p.evaluate(() => { const l = GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'lead'); return l.map(n => +n.step).sort((a, b) => a - b).join() === '1,3,5,7,9,11,13,15' && l.every(n => n.pitch === 'A4'); }), 'Copy a row and Paste it into another channel (a drum row pasted into the lead plays its root note)');
  await p.click('.rw-row[data-ch="lead"] .rw-name', {button: 'right'}); await p.click('.rw-menu [data-m="random"]');
  const rand1 = await p.evaluate(() => JSON.stringify(GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'lead')));
  await p.keyboard.press('Control+z'); await p.click('.rw-row[data-ch="lead"] .rw-name', {button: 'right'}); await p.click('.rw-menu [data-m="random"]');
  const rand2 = await p.evaluate(() => JSON.stringify(GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'lead')));
  ok(rand1 === rand2 && JSON.parse(rand1).length > 2 && JSON.parse(rand1).every(n => /^[A-G]#?\d$/.test(n.pitch)), 'Randomize is seeded: undo it and randomize again and you get the same notes', JSON.parse(rand1).map(n => n.step + n.pitch).join(' '));
  await p.click('.rw-row[data-ch="lead"] .rw-name', {button: 'right'}); await p.click('.rw-menu [data-m="clear"]');
  ok(await p.evaluate(() => !GROOVY.rows().notes.some(n => n.pattern === 'intro' && n.channel === 'lead')), 'Clear empties the row');
  await p.focus('.rw-row[data-ch="hat"] .rw-step[data-step="2"]'); await p.keyboard.press('Shift+F10');
  ok(await p.evaluate(() => document.activeElement.dataset.m === 'copy'), 'Shift+F10 opens the menu from the keyboard, focus on its first item');
  await p.keyboard.press('ArrowDown'); await p.keyboard.press('ArrowDown'); ok(await p.evaluate(() => document.activeElement.dataset.m === 'fill2'), 'arrow keys move through the menu');
  await p.keyboard.press('Escape'); ok(await p.evaluate(() => !document.querySelector('.rw-menu') && document.activeElement.dataset.step === '2'), 'Escape closes it and gives the focus back');
  // paint: one press and a drag sets four steps, as one edit
  const h0 = await p.evaluate(() => GROOVY.history.head), c0 = await center('.rw-row[data-ch="clap"] .rw-step[data-step="8"]'), c3 = await center('.rw-row[data-ch="clap"] .rw-step[data-step="11"]');
  await dragTo(c0, c3.x, c3.y);
  ok(await p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'clap' && +n.step >= 8 && +n.step <= 11).length) === 4 && await p.evaluate(() => GROOVY.history.head) === h0 + 1, 'press a step and drag along the row: four steps set in one go, as one edit');
  await p.click('.rw-row[data-ch="clap"] .rw-step[data-step="9"]');
  ok(await p.evaluate(() => !GROOVY.rows().notes.some(n => n.pattern === 'intro' && n.channel === 'clap' && n.step === '9')), 'a plain click still toggles one step');
  // tooltips on every dial
  const untitled = await p.evaluate(() => [...document.querySelectorAll('input[type=range],input[type=number],.rw-knob,[role=slider]')].filter(e => !(e.title || (e.closest('[title]') && e.closest('[title]').title))).map(e => e.outerHTML.slice(0, 80)));
  ok(untitled.length === 0, 'every dial, fader, lane bar and number box has a tooltip', untitled);
  // the playhead pulses on the beat
  const pl = await p.evaluate(async () => { GROOVY.state.pulses = 0; GROOVY.start(); await new Promise(r => setTimeout(r, 1300)); const n = GROOVY.state.pulses; GROOVY.stop(); return n; });
  ok(pl >= 2, 'the playhead pulses on every beat', pl);

  // (2.8, review fix 2) the balls read FlowCore's visits: a channel's ball is always on its way from the note it last played to its next one
  const ba = await p.evaluate(() => { const S = GROOVY.state, was = S.pattern; S.pattern = 'groove'; const k = f => GROOVY.ballAt('kick', f), o = {at4: k(4), mid: k(2), q: k(9), wrap: k(14), early: GROOVY.ballAt('snare', 2), lead: GROOVY.ballAt('lead', 3), leadHas: GROOVY.rows().notes.some(n => n.pattern === 'groove' && n.channel === 'lead')}; S.pattern = was; return o; });
  ok(ba.at4.from === 4 && ba.at4.to === 8 && ba.at4.u === 0 && ba.mid.from === 0 && ba.mid.to === 4 && ba.mid.u === .5 && ba.q.from === 8 && ba.q.u === .25 && !ba.mid.wrap && (ba.lead === null || ba.leadHas), '(fix 2) each ball flies the whole way from a hit to its channel\'s next hit: leaving as a note sounds, half way at the half-way step', ba);
  ok(ba.wrap.from === 12 && ba.wrap.to === 0 && ba.wrap.u === .5 && ba.wrap.wrap && ba.early.from === 12 && ba.early.to === 4 && ba.early.u === .75 && ba.early.wrap, '(fix 2) from the last hit of the bar the ball flies on over the bar\'s end to the first hit', ba);
  ok(await p.evaluate(() => GROOVY.ringFor(1) > GROOVY.ringFor(.3) * 1.5 && GROOVY.ringFor(.3) > 10), '(fix 2) a landing\'s ring is sized by velocity: a hard hit opens a much wider ring than a soft one');

  // ---- 10. contrast: Studio's own audit on Groovy, in the default theme and a dark one
  ok((await p.evaluate(() => FEEL.audit())).length === 0, 'every piece of text passes WCAG AA (FEEL.audit) in the Studio theme', await p.evaluate(() => FEEL.audit()));
  const themes = await p.evaluate(() => FEEL.rows.themes.map(t => t.theme)), failing = [];
  for (const t of themes){ await p.evaluate(t => FEEL.setTheme(t), t); await p.waitForTimeout(300); const a = await p.evaluate(() => FEEL.audit()); if (a.length) failing.push([t, a.slice(0, 2)]); } // the wait lets colour transitions finish
  ok(themes.length >= 15 && !failing.length, `the audit passes in all ${themes.length} of Studio's themes, dark ones included`, failing);
  await p.evaluate(() => FEEL.setTheme('studio'));
  await p.ctx.close();

  // ---- 11. sound on: real audio through the mixer, remembered across reloads
  p = await open();
  await p.click('#feelsound');
  ok(await p.evaluate(() => FEEL.sound === true && localStorage.getItem('derpy-sound') === 'on' && document.querySelector('.rw-quiet').hidden), 'Studio\'s Sound button turns Groovy\'s sound on, and the notice goes');
  await p.click('[data-act="play"]'); await p.waitForTimeout(500);
  const live = await p.evaluate(() => ({audio: !!GROOVY.audio(), acs: window.__acs, strips: Object.keys(GROOVY.audio().ch).length})); await p.click('[data-act="play"]');
  ok(live.audio && live.strips === D.channels, 'with sound on Play builds the mixer: one strip per channel', live);
  const off = await p.evaluate(() => GROOVY.render('groove'));
  ok(off.played === (await p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === 'groove').length)) && off.peak > .005 && off.peak < .9 && off.rms > .0005, 'a bar of the groove renders offline through feel.js\'s voices: audible and never clipping', off);
  const sync = await p.evaluate(async () => { const A = GROOVY.audio(), b = document.querySelector('[data-fx="transport.bpm"]'); const at = bpm => { b.value = bpm; b.dispatchEvent(new Event('change', {bubbles: true})); return new Promise(r => setTimeout(() => r(A.dl.delayTime.value), 150)); };
    const e = +GROOVY.rows().effects.find(x => x.unit === 'echo' && x.param === 'steps').value, d100 = await at(100), d150 = await at(150); await at(100); return {d100, d150, want100: e * 60 / 100 / 4, want150: e * 60 / 150 / 4, ratio: A.lim.ratio.value, knee: A.lim.knee.value}; });
  ok(Math.abs(sync.d100 - sync.want100) < .005 && Math.abs(sync.d150 - sync.want150) < .005, 'the echo is synced to the tempo: its delay follows the bpm', sync);
  const loud = await p.evaluate(async () => { const R = GROOVY.rows(), keep = JSON.stringify(R.mixer), ke = JSON.stringify(R.effects); R.mixer.forEach(m => { m.level = '1'; m.echo = '1'; m.reverb = '1'; }); R.effects.find(e => e.unit === 'master' && e.param === 'level').value = '1'; R.effects.find(e => e.unit === 'master' && e.param === 'tone').value = '1';
    const FEELv = FEEL.volume; FEEL.volume = 1; const r = await GROOVY.render('groove'); FEEL.volume = FEELv; R.mixer = JSON.parse(keep); R.effects = JSON.parse(ke); return r; });
  ok(loud.peak < 1 && loud.rms > .01, 'everything at full, volume at full: the master limiter keeps the mix under full scale', loud);
  const quiet = await p.evaluate(async () => { GROOVY.rows().mixer.forEach(m => { m.mute = '1'; }); const r = await GROOVY.render('groove'); GROOVY.rows().mixer.forEach(m => { m.mute = '0'; }); return r; });
  ok(quiet.played === 0 && quiet.peak < 1e-6, 'every channel muted renders silence', quiet);
  const p2 = await open({}, p.ctx);
  ok(await p2.evaluate(() => FEEL.sound === true && document.querySelector('.rw-quiet').hidden), 'the sound choice is remembered when the page opens again');
  await p.evaluate(() => FEEL.setSound(false));
  ok(await p.evaluate(() => FEEL.sound === false && localStorage.getItem('derpy-sound') === 'off'), 'turning sound off is remembered too');
  await p.ctx.close();

  // ---- 12. less motion: no pops, meters are numbers; with full motion the pops run
  const motion = async reduced => { const q = await open({reducedMotion: reduced});
    const r = await q.evaluate(async () => { GROOVY.state.anims = 0; document.querySelector('.rw-row[data-ch="clap"] .rw-step[data-step="1"]').click(); GROOVY.start(); await new Promise(r => setTimeout(r, 900)); const cv = document.querySelector('.rw-balls'), snap = () => cv ? cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data.reduce((a, v, i) => (a + v * (i % 7 + 1)) % 1000003, 0) : 0, s1 = snap(), b1 = GROOVY.state.balls || 0, c1 = GROOVY.cues(); await new Promise(r => setTimeout(r, 40)); const c2 = GROOVY.cues(); await new Promise(r => setTimeout(r, 50)); const s2 = snap();
      const g = document.querySelector('.rw-grid').getBoundingClientRect(), both = c1.filter(a => c2.some(b => b.t === a.t && b.ch === a.ch)).map(a => [a, c2.find(b => b.t === a.t && b.ch === a.ch)]);
      const onCell = c1.every(q => { const r = document.querySelector(`.rw-row[data-ch="${q.ch}"] .rw-step[data-step="${q.step}"]`).getBoundingClientRect(); return Math.abs(r.left - g.left + r.width / 2 - q.x) < 1 && Math.abs(r.top - g.top + r.height / 2 - q.y) < 1 && GROOVY.state.log.some(n => n.channel === q.ch && n.step === q.step && n.plays); });
      const cue = {n: GROOVY.state.cues || 0, now: c1.length, onCell, still: both.length > 0 && both.every(([a, b]) => a.x === b.x && a.y === b.y && a.r === b.r), fades: both.length > 0 && both.every(([a, b]) => b.a < a.a), oneSize: new Set(c1.map(q => q.r)).size <= 1};
      const out = {balls: Math.max(b1, GROOVY.state.balls || 0), bubbles: GROOVY.state.bubbles || 0, moved: s1 !== s2, canvasShown: !!cv && getComputedStyle(cv).display !== 'none', pe: cv ? getComputedStyle(cv).pointerEvents : 'none', pulses: GROOVY.state.pulses || 0, anims: GROOVY.state.anims, calm: document.body.classList.contains('feel-calm'), num: document.querySelector('.rw-meter').classList.contains('num'), text: document.querySelector('.rw-meter[data-meter="*"] span').textContent, running: document.getAnimations().length, flying: GROOVY.state.flying || 0, ballR: GROOVY.state.ballR || 0, cue}; const st = document.querySelector('.rw-row[data-ch="hat"] .rw-step[data-step="5"]'), sr = st.getBoundingClientRect(); out.through = document.elementFromPoint(sr.left + sr.width / 2, sr.top + sr.height / 2).closest('.rw-step') === st; GROOVY.stop(); return out; });
    await q.ctx.close(); return r; };
  const still = await motion('reduce'), moving = await motion('no-preference');
  ok(still.calm && still.anims === 0 && still.pulses === 0 && still.running === 0 && still.num && /^-?\d+ dB$/.test(still.text), 'with reduced motion nothing pops or bounces and meters show numbers (in dB) instead', still);
  ok(!moving.calm && moving.anims > 0 && !moving.num, 'with full motion steps pop as they play', moving);
  ok(moving.balls >= 5 && moving.bubbles > 3 && moving.moved && moving.canvasShown && moving.pe === 'none', '(2.8) while it plays, multicoloured balls flow through the beats and notes land in bubbles and dots, drawn over the grid and never in the way', moving);
  ok(moving.flying >= 4 && moving.ballR >= 9, '(fix 2) many balls are in flight at once, and each is big enough to see (a radius of 9 px or more)', moving);
  ok(moving.through, '(fix 2) a click lands on the step under the balls, never on the balls', moving);
  ok(still.balls === 0 && still.flying === 0 && still.bubbles === 0, '(2.8) with reduced motion there are no travelling balls and no bubbles', still);
  ok(still.canvasShown && still.pe === 'none' && still.cue.n > 3 && still.cue.now > 0 && still.cue.onCell, '(fix 3) with reduced motion each struck cell shows a still dot in its channel\'s colour, right on the cell', still.cue);
  ok(still.cue.still && still.cue.fades && still.cue.oneSize && still.moved, '(fix 3) the dots fade by opacity alone: they never move or change size', still.cue);
  ok(moving.cue.n === 0, '(fix 3) with full motion there are balls instead of still dots', moving.cue);

  // ---- 13. a phone: no sideways scroll on the page; the grid scrolls in its own panel
  p = await open({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true});
  const ph = await p.evaluate(() => ({doc: document.documentElement.scrollWidth, grid: document.querySelector('.rw-gridwrap').scrollWidth > document.querySelector('.rw-gridwrap').clientWidth, step: document.querySelector('.rw-step').getBoundingClientRect().width}));
  ok(ph.doc <= 391 && ph.grid && ph.step >= 20, 'at phone width the page fits and the grid scrolls inside its panel', ph);
  await p.tap('.rw-row[data-ch="hat"] .rw-step[data-step="1"]');
  ok(await p.evaluate(() => GROOVY.rows().notes.some(n => n.pattern === 'intro' && n.channel === 'hat' && n.step === '1')), 'a tap on a step works on a phone');
  const lp = await p.evaluate(async () => { const b = document.querySelector('.rw-row[data-ch="snare"] .rw-step[data-step="3"]'), r = b.getBoundingClientRect(), o = {bubbles: true, pointerType: 'touch', clientX: r.left + 5, clientY: r.top + 5, isPrimary: true, pointerId: 7};
    b.dispatchEvent(new PointerEvent('pointerdown', o)); await new Promise(r => setTimeout(r, 750)); b.dispatchEvent(new PointerEvent('pointerup', o)); const m = document.querySelector('.rw-menu'), mr = m && m.getBoundingClientRect(); return {open: !!m, fits: m && mr.left >= 0 && mr.right <= innerWidth && mr.bottom <= innerHeight}; });
  ok(lp.open && lp.fits, 'on a phone a long press on a step opens the row menu, inside the screen', lp);
  await p.tap('.rw-menu [data-m="fill4"]');
  ok(await p.evaluate(() => GROOVY.rows().notes.filter(n => n.pattern === 'intro' && n.channel === 'snare').map(n => n.step).join()) === '3,7,11,15', 'and a tap on Fill every 4 fills the snare from that step');
  ok(await p.evaluate(() => [...document.querySelectorAll('.rw-knob,.rw-src,[data-act="looptog"],.rw-strip')].every(e => e.getBoundingClientRect().right <= innerWidth + 1)), 'at phone width the dials, the song palette and the mixer strips all fit on screen');
  // (review fix 4) bigger targets, a sticky name column, no sideways page scroll
  const ph4 = await p.evaluate(() => { const st = [...document.querySelectorAll('.rw-step')].map(b => b.getBoundingClientRect()), ms = [...document.querySelectorAll('.rw-ms')].map(b => b.getBoundingClientRect()), w = document.querySelector('.rw-gridwrap');
    const before = document.querySelector('.rw-row[data-ch="hat"] .rw-head').getBoundingClientRect().left, step0 = document.querySelector('.rw-row[data-ch="hat"] .rw-step[data-step="0"]').getBoundingClientRect().left; w.scrollLeft = 300;
    const after = document.querySelector('.rw-row[data-ch="hat"] .rw-head').getBoundingClientRect().left, step0b = document.querySelector('.rw-row[data-ch="hat"] .rw-step[data-step="0"]').getBoundingClientRect().left, n = document.querySelector('.rw-row[data-ch="ohat"] .rw-name');
    const r = {h: Math.min(...st.map(q => q.height)), w: Math.min(...st.map(q => q.width)), ms: Math.min(...ms.map(q => Math.min(q.width, q.height))), sticky: Math.abs(after - before) < 1 && step0b < step0 - 200, doc: document.documentElement.scrollWidth, body: document.body.scrollWidth, name: n.scrollWidth <= n.clientWidth}; const hd = document.querySelector('.rw-row[data-ch="hat"] .rw-head').getBoundingClientRect(), ys = hd.top + hd.height / 2; r.covered = [hd.left - 6, hd.right + 4].every(x => !document.elementFromPoint(x, ys).closest('.rw-step')); w.scrollLeft = 0; return r; });
  ok(ph4.h >= 36 && ph4.w >= 32, '(fix 4) at phone width every step is at least 36 px tall and 32 px wide', ph4);
  ok(ph4.ms >= 32, '(fix 4) at phone width the mute and solo buttons are at least 32 px', ph4);
  ok(ph4.sticky && ph4.name && ph4.covered, '(fix 4) at phone width the channel names stay put while the grid scrolls sideways (no step shows either side of them), and "Open hat" fits', ph4);
  ok(ph4.doc <= 390 && ph4.body <= 390, '(fix 4) the page itself never scrolls sideways at 390 px', ph4);
  ok(p.errs.length === 0, 'no script errors on the phone', p.errs);
  await p.ctx.close();
  for (const width of [1024, 1400]){ p = await open({viewport: {width, height: 900}});
    const cut = await p.evaluate(() => [...document.querySelectorAll('body *')].filter(e => e.children.length < 3 && /Open hat/.test(e.textContent) && !/^(SELECT|OPTION|TABLE|TBODY|TR|TD)$/.test(e.tagName) && e.scrollWidth > e.clientWidth).map(e => e.className || e.tagName));
    ok(cut.length === 0, `(fix 4) "Open hat" is shown whole everywhere at ${width} px`, cut); await p.ctx.close(); }

  // ---- (review fix 5) the tab order: a skip link, and one tab stop each for the grid, the piano roll and the lane bars
  p = await open();
  const tabs = await p.evaluate(() => { const f = [...document.querySelectorAll('a[href],button,input,select,textarea,[tabindex]')].filter(e => e.tabIndex >= 0 && !e.disabled && !e.hidden && e.getClientRects().length && !e.closest('details:not([open]) > :not(summary)'));
    return {n: f.length, pc: f.filter(e => e.classList.contains('rw-pc')).length, kl: f.filter(e => e.classList.contains('rw-kl')).length, vb: f.filter(e => e.classList.contains('rw-vb')).length, step: f.filter(e => e.classList.contains('rw-step')).length, sel: GROOVY.state.sel}; });
  ok(tabs.sel === 'bass' && tabs.pc === 1 && tabs.kl === 0 && tabs.vb === 1 && tabs.step === 1 && tabs.n < 200, '(fix 5) the step grid, the piano roll and the lane bars are one tab stop each, and the whole page has under 200 (it had 603)', tabs);
  await p.keyboard.press('Tab'); const sk = await p.evaluate(() => ({cls: document.activeElement.className, text: document.activeElement.textContent, vis: document.activeElement.getBoundingClientRect().top >= 0}));
  await p.keyboard.press('Enter'); const sk2 = await p.evaluate(() => document.activeElement.classList.contains('rw-step') && document.activeElement.tabIndex === 0);
  ok(sk.cls === 'rw-skip' && /Skip to grid/.test(sk.text) && sk.vis && sk2, '(fix 5) the first Tab reaches a visible "Skip to grid" link, and it puts the focus on the grid', {sk, sk2});
  await p.focus('.rw-pc[tabindex="0"]'); const pc0 = await p.evaluate(() => ({pitch: document.activeElement.dataset.pitch, k: +document.activeElement.dataset.step}));
  await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowUp');
  const pc1 = await p.evaluate(() => ({pitch: document.activeElement.dataset.pitch, k: +document.activeElement.dataset.step, n: document.querySelectorAll('.rw-pc[tabindex="0"]').length}));
  await p.keyboard.press('Enter');
  const pc2 = await p.evaluate(() => { const a = document.activeElement; return {pitch: a.dataset.pitch, k: +a.dataset.step, on: a.getAttribute('aria-pressed'), row: GROOVY.rows().notes.some(n => n.pattern === 'intro' && n.channel === 'bass' && n.pitch === a.dataset.pitch && +n.step === +a.dataset.step), n: document.querySelectorAll('.rw-pc[tabindex="0"]').length}; });
  ok(pc1.k === (pc0.k + 2) % 16 && pc1.pitch !== pc0.pitch && pc1.n === 1, '(fix 5) arrow keys move through the piano roll: right along the steps, up a semitone, one tab stop throughout', {pc0, pc1});
  ok(pc2.pitch === pc1.pitch && pc2.k === pc1.k && pc2.on === 'true' && pc2.row && pc2.n === 1, '(fix 5) Enter places the note and the focus stays on that cell after the roll redraws', pc2);
  await p.focus('.rw-vb[tabindex="0"]'); const vb0 = await p.evaluate(() => +document.activeElement.dataset.step); await p.keyboard.press('ArrowRight'); await p.keyboard.press('End');
  const vb1 = await p.evaluate(() => ({k: +document.activeElement.dataset.step, n: document.querySelectorAll('.rw-vb[tabindex="0"]').length})); await p.keyboard.press('Home');
  ok(vb1.k === 15 && vb1.n === 1 && await p.evaluate(() => +document.activeElement.dataset.step) === 0, '(fix 5) Left, Right, Home and End move between the lane bars (Up and Down still set the value)', {vb0, vb1});
  ok(p.errs.length === 0, '(fix 5) no script errors while moving by keyboard', p.errs);
  await p.ctx.close();

  // ---- (review fix 6) the small ones: a pattern delete says what went with it; a bad tempo keeps the old one; tap tempo; the shortcuts sheet
  p = await open();
  await p.click('.rw-chip[data-pat="break"]'); const used = await p.evaluate(() => ({secs: GROOVY.rows().song.filter(s => s.pattern === 'break').length, all: GROOVY.rows().song.length}));
  await p.click('[data-act="patdel"]');
  const pd = await p.evaluate(() => ({toast: document.querySelector('.rw-toast').hidden ? '' : document.querySelector('.rw-toast span').textContent, undo: !document.querySelector('[data-toastundo]').hidden, label: GROOVY.history.groups[GROOVY.history.head - 1].label, song: GROOVY.rows().song.length}));
  const secWord = used.secs === 1 ? 'section' : 'sections';
  ok(used.secs > 0 && pd.song === used.all - used.secs && pd.toast.includes(`Deleted Break and the ${used.secs} song ${secWord} that used it`) && /Undo brings .* back/.test(pd.toast) && pd.undo && pd.label.includes(`${used.secs} song ${secWord}`), '(fix 6) deleting a pattern the song uses says how many sections went with it, and that Undo brings them back', {used, pd});
  await p.click('[data-toastundo]');
  ok(await p.evaluate(n => GROOVY.rows().song.length === n && GROOVY.rows().patterns.some(x => x.pattern === 'break') && document.querySelector('.rw-toast').hidden, used.all), '(fix 6) the note\'s Undo button brings the pattern and its sections back');
  const bpmSet = v => p.evaluate(v => { const b = document.querySelector('[data-fx="transport.bpm"]'); b.focus(); b.value = v; b.dispatchEvent(new Event('change', {bubbles: true})); b.blur(); return {bpm: GROOVY.rows().effects.find(e => e.unit === 'transport' && e.param === 'bpm').value, box: b.value, bad: b.classList.contains('rw-bad'), head: GROOVY.history.head, toast: document.querySelector('.rw-toast span').textContent}; }, v);
  const h6 = await p.evaluate(() => GROOVY.history.head), e1 = await bpmSet(''), e2 = await bpmSet('300'), e3 = await bpmSet('120');
  ok(e1.bpm === '100' && e1.box === '100' && e1.bad && e1.head === h6 && /Tempo stays at 100/.test(e1.toast), '(fix 6) an empty tempo box goes back to the tempo it had (not 40), flags the box and says why', e1);
  ok(e2.bpm === '100' && e2.box === '100' && e2.head === h6 && e3.bpm === '120' && e3.head === h6 + 1, '(fix 6) a tempo out of range (300) keeps the old one too; a good one (120) is written as usual', {e2, e3});
  const tp = await p.evaluate(() => { const r = [0, 1000, 1400, 1800, 2200].map(t => GROOVY.tap(t)), live = GROOVY.rows().effects.find(e => e.unit === 'transport' && e.param === 'bpm').value, head = GROOVY.history.head; GROOVY.tapDone(); return {r, live, head, after: GROOVY.history.head, label: GROOVY.history.groups[GROOVY.history.head - 1].label, row: GROOVY.history.groups[GROOVY.history.head - 1].ops.map(o => o.t + ':' + (o.a && o.a.value)).join()}; });
  ok(tp.r[0] === null && tp.r[1] === 60 && tp.r[4] === 150 && tp.live === '150', '(fix 6) tap tempo is the average of the last four taps (a slow first gap drops out)', tp);
  ok(tp.after === tp.head + 1 && /Tap tempo: 150 bpm/.test(tp.label) && tp.row === 'effects:150', '(fix 6) a run of taps writes one effects row', tp);
  await bpmSet('100'); const h6b = await p.evaluate(() => GROOVY.history.head);
  for (let i = 0; i < 4; i++){ await p.click('[data-act="tap"]'); if (i < 3) await p.waitForTimeout(400); }
  const tb = await p.evaluate(() => ({txt: document.querySelector('[data-act="tap"]').textContent, bpm: +document.querySelector('[data-fx="transport.bpm"]').value})); await p.waitForTimeout(1400);
  ok(/^Tap \d+$/.test(tb.txt) && Math.abs(tb.bpm - 150) <= 25 && await p.evaluate(h => GROOVY.history.head === h + 1 && /Tap tempo/.test(GROOVY.history.groups[GROOVY.history.head - 1].label), h6b), '(fix 6) the Tap button beside Tempo works with real clicks (four taps 0.4 s apart, about 150 bpm)', tb);
  await p.focus('.rw-chip[data-pat="intro"]'); await p.keyboard.press('Shift+Slash');
  const ks = await p.evaluate(() => { const d = document.querySelector('.rw-keys'); return {open: d.open, modal: d.matches(':modal'), text: d.textContent, focus: document.activeElement.hasAttribute('data-keysclose')}; });
  ok(ks.open && ks.modal && ks.focus && ['Space', 'Ctrl', 'Shift', 'F10', 'Enter', 'Home', 'Tap tempo', 'Pick a channel'].every(w => ks.text.includes(w)), '(fix 6) the ? key opens a keyboard shortcuts sheet listing the keys', {open: ks.open, focus: ks.focus});
  await p.keyboard.press('Escape');
  ok(await p.evaluate(() => !document.querySelector('.rw-keys').open && document.activeElement.dataset.pat === 'intro'), '(fix 6) Escape closes the sheet and the focus goes back where it was');
  await p.click('[data-act="keys"]'); const kb6 = await p.evaluate(() => document.querySelector('.rw-keys').open && document.querySelector('[data-act="keys"]').getAttribute('aria-label')); await p.click('[data-keysclose]');
  ok(kb6 === 'Keyboard shortcuts' && await p.evaluate(() => !document.querySelector('.rw-keys').open), '(fix 6) the header\'s ? button opens the same sheet, and Close shuts it', kb6);
  ok(p.errs.length === 0, '(fix 6) no script errors', p.errs);
  await p.ctx.close();

  await browser.close();
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.log('FAIL (crash) ' + (e && e.stack || e)); process.exit(1); });
