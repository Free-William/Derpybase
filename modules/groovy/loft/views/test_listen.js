// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy by ear, checked two ways. In node: the listener (ear_core.js) hears the tempo, the kicks and the bass note of
// a made-up signal whose answer is known. In a real browser over a local server: the shelf lists the recordings; a
// preview plays one at a time; "Rebuild it by ear" lands a first pass as one edit that breaks no rule, under the
// artist's credit and marked as a guess; "Listen closer" is one more edit and adds an automation lane where the
// sound sweeps; a tempo given by hand is kept; Undo takes each step back.
// Run: node modules/groovy/loft/views/test_listen.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), http = require('http'), {spawnSync} = require('child_process'), EAR = require('./ear_core.js');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { chromium = null; } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'listen-test-'));
let pass = 0, fail = 0; const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };
(async () => {
  // a made-up recording: 120 bpm, a thump on every beat, a hiss on every off-beat eighth, and a bass on A2 then E3, two bars each
  const sr = 22050, bpm = 120, beat = 60 / bpm, secs = 16, x = new Float32Array(sr * secs); let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647 * 2 - 1;
  for (let b = 0; b < secs / beat; b++){ const t0 = Math.round(b * beat * sr); for (let i = 0; i < sr * .12; i++) x[t0 + i] += Math.sin(2 * Math.PI * (55 + 60 * Math.exp(-i / 300)) * i / sr) * Math.exp(-i / 900) * .9;
    const h0 = Math.round((b + .5) * beat * sr); for (let i = 0; i < sr * .03 && h0 + i < x.length; i++) x[h0 + i] += (rnd() - (i ? rnd() : 0)) * Math.exp(-i / 200) * .25;
    const hz = Math.floor(b / 8) % 2 ? 164.81 : 110; for (let i = 0; i < beat * sr && t0 + i < x.length; i++) x[t0 + i] += (Math.sin(2 * Math.PI * hz * i / sr) + .5 * Math.sin(4 * Math.PI * hz * i / sr)) * .3 * Math.min(1, i / 200); }
  const H = EAR.hear(x, sr), kicks = H.steps.map((s, i) => s.kick ? i : -1).filter(i => i >= 0), onBeat = kicks.filter(i => i % 4 === 0).length, beats = Math.floor(H.steps.length / 4);
  ok(H.bpm === 120, 'it hears the tempo of a made-up recording', H.bpm);
  ok(onBeat / (kicks.length || 1) > .9 && onBeat / beats > .9, 'it hears the kick on the beats and almost nowhere else', {kicks: kicks.length, onBeat, beats});
  const bass = H.steps.map(s => s.bass).filter(n => n != null), names = bass.map(EAR.name), share = n => names.filter(v => v === n).length / (names.length || 1);
  const pc = l => names.filter(v => v.replace(/-?\d+$/, '') === l).length / (names.length || 1);
  ok(pc('A') > .3 && pc('E') > .3 && pc('A') + pc('E') > .8 && share('A2') > .2 && share('E3') > .2, 'it hears the two bass notes, give or take an octave', {A: pc('A'), E: pc('E'), A2: share('A2'), E3: share('E3'), n: names.length});
  const R = EAR.rows(H); ok(R.channels.some(c => c.channel === 'kick') && R.notes.length > 20 && R.patterns.every(p => +p.steps === 32) && R.clips.every(c => +c.bars >= 2) && +R.params.find(p => p.param === 'bpm').value === 120, 'what it heard becomes channels, patterns, notes and clips', {ch: R.channels.length, notes: R.notes.length});
  const fine = EAR.hear(x, sr, {bpm: 120, first: H.first, from: H.first, to: H.first + 4, fine: true}); ok(fine.steps.length === 32 && fine.steps.filter(s => s.kick).length >= 7, 'a closer listen covers just the stretch asked for', {n: fine.steps.length});
  if (!chromium){ console.log('SKIP the browser half: Playwright is not installed'); console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0); }
  const PAGE = path.join(TMP, 'loft.html'), built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes the page', built.stdout + built.stderr);
  const srv = http.createServer((q, s) => { const u = decodeURIComponent(q.url.split('?')[0]), f = u === '/loft.html' ? PAGE : path.join(LOFTDIR, u); if (!f.startsWith(LOFTDIR) && f !== PAGE || !fs.existsSync(f)){ s.writeHead(404); return s.end(); } s.writeHead(200, {'content-type': f.endsWith('.mp3') ? 'audio/mpeg' : 'text/html'}); fs.createReadStream(f).pipe(s); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + srv.address().port;
  const browser = await chromium.launch(), p = await browser.newPage({viewport: {width: 1440, height: 900}}), errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
  await p.goto(base + '/loft.html'); await p.waitForSelector('.lf-app[data-ready]'); const E = (f, a) => p.evaluate(f, a);
  const shelf = await E(() => ({rows: [...document.querySelectorAll('#lf-browser .ls-row')].map(r => r.dataset.song), files: LOFT.listen.songs.map(c => c.audio), says: LOFT.listen.songs.every(c => c.audio_says && c.licence)}));
  ok(shelf.rows.length >= 3 && shelf.says && shelf.files.every(f => fs.existsSync(path.join(LOFTDIR, f))), 'the Browser has a shelf of recordings to hear, each with its licence and what the recording is', shelf);
  const pv = await E(() => { const a = LOFT.listen.preview('buzzer'), b = LOFT.listen.preview('mauiwowi'), c = LOFT.listen.preview('mauiwowi'); return {a, b, c, pressed: document.querySelectorAll('.ls-play[aria-pressed=true]').length}; });
  ok(pv.a === 'buzzer' && pv.b === 'mauiwowi' && pv.c === '' && pv.pressed === 0, 'a preview plays one recording at a time, and a second press stops it', pv);
  const f1 = await E(async () => { const H0 = LOFT.history.head, r = await LOFT.listen.first('buzzer'), c = LOFT.credits.now(), card = document.querySelector('.cr-card'); return {ok: r.ok, why: r.why, one: LOFT.history.head === H0 + 1, bad: LOFT.problems(LOFT.R).length, bpm: r.bpm, notes: LOFT.R.notes.length, ch: LOFT.R.channels.map(c => c.channel).join(), artist: c && c.artist, ear: c && c.ear, text: card ? card.innerText : '', label: LOFT.history.groups[LOFT.history.head - 1].label, songs: [...document.querySelectorAll('.br-song')].length}; });
  ok(f1.ok && f1.one && f1.bad === 0 && f1.notes > 100 && /kick/.test(f1.ch), 'picking a song lands a first pass by ear as one edit that breaks no rule', f1);
  ok(f1.bpm === 128, 'it hears Buzzer Beater\'s tempo from the recording', f1.bpm);
  ok(f1.artist === 'Jousboxx' && f1.ear && /best guess/.test(f1.text) && /first pass/.test(f1.label) && f1.songs === 7, 'the first pass is credited to the artist and marked as the studio\'s guess, not their notes', {text: f1.text.slice(0, 200), songs: f1.songs});
  const sound = await E(async () => { const buf = await LOFT.render({fromBar: 5, toBar: 12, tail: 0}), d = buf.getChannelData(0); let s = 0, pk = 0; for (let i = 0; i < d.length; i++){ s += d[i] * d[i]; pk = Math.max(pk, Math.abs(d[i])); } return {rms: Math.sqrt(s / d.length), pk}; });
  ok(sound.rms > .02 && sound.pk < .98, 'the first pass plays as real, unclipped sound', sound);
  const c1 = await E(async () => { const H0 = LOFT.history.head, a0 = LOFT.R.automation.length, r = await LOFT.listen.closer('buzzer', 37.5, 45); return {ok: r.ok, why: r.why, one: LOFT.history.head === H0 + 1, bad: LOFT.problems(LOFT.R).length, bars: r.bars, added: r.added, auto: LOFT.R.automation.filter(a => a.owner === 'strip:master' && a.param === 'high').map(a => +a.bar), a0, label: LOFT.history.groups[LOFT.history.head - 1].label, credit: (LOFT.credits.now() || {}).artist}; });
  ok(c1.ok && c1.one && c1.bad === 0 && /closer at 0:37 to 0:45/.test(c1.label) && c1.credit === 'Jousboxx', 'listening closer to a stretch is one more edit that breaks no rule', c1);
  ok(c1.a0 === 0 && c1.auto.length === 3 && c1.auto[0] === c1.bars[0] && /sweep/.test(c1.added.join()), 'where the sound sweeps brighter it adds an automation lane across those bars', c1);
  const bad = await E(async () => ({none: (await LOFT.listen.closer('tectonic', 5, 9)).ok, back: (await LOFT.listen.closer('buzzer', 30, 20)).ok}));
  ok(!bad.none && !bad.back, 'listening closer needs a first pass and a stretch that runs forwards', bad);
  const tp = await E(async () => { const r = await LOFT.listen.first('tectonic', {bpm: 70}); return {ok: r.ok, bpm: +LOFT.val('song', 'bpm'), label: LOFT.history.groups[LOFT.history.head - 1].label, box: !!document.querySelector('.ls-tempo[data-song=tectonic] input')}; });
  ok(tp.ok && tp.bpm === 70 && /again at 70 bpm/.test(tp.label) && tp.box, 'a tempo given by hand is kept, and the shelf offers the correction', tp);
  const un = await E(() => { LOFT.undo(); LOFT.undo(); LOFT.undo(); return {notes: LOFT.R.notes.length, now: LOFT.credits.now(), first: LOFT.R.channels.length}; });
  ok(un.now === null && un.first > 0, 'Undo takes each step back, down to the song that was there', un);
  const who = await E(() => { LOFT.credits.close(); const b = document.querySelector('.ls-row[data-song=tectonic] .ls-what'); if (!b) return null; b.click(); const c = document.querySelector('.cr-card'); return {tag: b.tagName, card: !!c, text: c ? c.textContent.slice(0, 400) : '', song: (LOFT.credits.now() || {}).song}; });
  ok(who && who.tag === 'BUTTON' && who.card && /Tectonic/.test(who.text) && /Farbro/.test(who.text) && who.song !== 'tectonic', 'a press on a song\'s name on the shelf opens its maker\'s credit card, whichever song is open', who);
  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); srv.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
