// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy: a beat-making toy whose song is rows. Seven tables (sounds, channels, mixer, effects, patterns, notes, song)
// arrive as window.GROOVY_ROWS; the page is drawn from them and every edit writes them, so the CSV you download is the
// song you hear. Every sound is one of feel.js's own voices (window.GROOVY_VOICES, copied from feel.js by build.py),
// routed through a mixer of Web Audio nodes: a filter, level, pan and two sends per channel, a tempo-synced echo, a
// room and a master with a soft low-pass and a gentle limiter. Sound stays off until the person turns it on with
// Studio's own Sound button (FEEL.sound, remembered by feel.js); the beat still runs silently and says so. Less motion
// (the system setting or the Feel menu, FEEL.calm()) stops every pop and bounce and shows meters as numbers.
'use strict';
(function(){
const FEEL = window.FEEL, VX = window.GROOVY_VOICES, COLS = window.GROOVY_COLS, SHIPPED = window.GROOVY_ROWS;
if (!FEEL || !VX || !COLS || !SHIPPED) return;
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const esc = t => String(t == null ? '' : t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const clone = o => JSON.parse(JSON.stringify(o));
const fmt = v => String(Math.round(v * 100) / 100);
let lastSaid = '', lastSaidAt = 0;
const say = t => { lastSaid = t; lastSaidAt = performance.now(); return FEEL.announce && FEEL.announce(t); };
const KEY = 'groovy-rows-2';

// ------------------------------------------------------------------ notes and pitches
const NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'], SEMI = {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11};
function midi(n){ const m = /^([A-G])(#|b)?(-?\d)$/.exec(n || ''); return m ? 12 * (+m[3] + 1) + SEMI[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) : null; }
const nameOf = m => NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
const hzOf = m => 440 * Math.pow(2, (m - 69) / 12);

// ------------------------------------------------------------------ the rows
const STEPS = [6, 8, 9, 12, 16, 18, 20, 24, 32, 36, 48];
const DIVS = [3, 4, 5, 6, 8, 12];
const DIV_LABELS = {3: 'Triplets (3/beat)', 4: '16ths (4/beat)', 5: 'Quintuplets (5/beat)', 6: 'Sextuplets (6/beat)', 8: '32nds (8/beat)', 12: '16ths+Triplets (12/beat)'};
const OPT_COLS = {patterns: {div: '4'}, song: {bpm: ''}};
const FXR = {'transport.bpm': [40, 240], 'transport.swing': [50, 75], 'groove.humanize': [0, 1], 'groove.seed': [1, 999999], 'song.loop': [0, 1], 'song.from': [1, 999], 'song.to': [1, 999], 'echo.steps': [1, 8], 'echo.feedback': [0, .85], 'echo.tone': [0, 1], 'reverb.seconds': [.2, 5], 'master.level': [0, 1], 'master.tone': [0, 1], 'master.limit': [-40, 0]};
const MIXR = {level: [0, 1], pan: [-1, 1], mute: [0, 1], solo: [0, 1], echo: [0, 1], reverb: [0, 1]};
// A channel's sound dials (tones.csv). A turn of a dial appends a row with the next rev; the newest rev is the sound.
const TONER = {tune: [-24, 24], decay: [.25, 4], cutoff: [60, 16000], resonance: [.5, 15], drive: [0, 1], attack: [.001, .5], release: [.02, 3]};
const MELODIC = ['attack', 'release'];
// A step's dials (notes.csv), each drawn as a lane of bars under the grid. vel is velocity; the others came in round two.
const STEPD = {
  semi: {label: 'Pitch', lo: -12, hi: 12, step: 1, whole: true, mid: 0, def: '0', fmt: v => (v > 0 ? '+' : '') + v + ' st', tip: 'Pitch: semitones up or down for this step'},
  gate: {label: 'Gate', lo: .1, hi: 16, step: .05, def: '1', fmt: v => v + (v === 1 ? ' step' : ' steps'), tip: 'Gate: how long the note is held, in steps'},
  chance: {label: 'Chance', lo: 0, hi: 1, step: .05, def: '1', fmt: v => Math.round(v * 100) + '%', tip: 'Chance: how likely the step is to play each time round'},
  ratchet: {label: 'Ratchet', lo: 1, hi: 4, step: 1, whole: true, def: '1', fmt: v => v === 1 ? 'once' : v + ' hits', tip: 'Ratchet: the step repeats 1 to 4 times inside itself'},
};
const LANES = Object.assign({velocity: {label: 'Velocity', lo: .05, hi: 1, step: .01, def: '0.8', fmt: v => Math.round(v * 100), tip: 'Velocity: how hard the step is hit'}}, STEPD);
const NEWNOTE = {velocity: '0.8', semi: '0', gate: '1', chance: '1', ratchet: '1'};
// Every problem in a set of tables, as sentences (the same rules build.py holds the shipped rows to). Empty means it plays.
function problems(T){
  const bad = [], inR = (v, [lo, hi]) => v !== '' && !isNaN(+v) && +v >= lo && +v <= hi;
  for (const t in COLS) if (!Array.isArray(T[t])) bad.push(`${t}: the table is missing`);
  if (bad.length) return bad;
  const by = (t, k) => { const o = {}; T[t].forEach(r => { if (o[r[k]]) bad.push(`${t}: ${k} ${r[k]} appears twice`); o[r[k]] = r; }); return o; };
  const snd = by('sounds', 'sound'), ch = by('channels', 'channel'), pat = by('patterns', 'pattern'), mix = by('mixer', 'channel');
  T.sounds.forEach(r => { if (!VX.voices[r.voice]) bad.push(`sound ${r.sound}: voice "${r.voice}" is not one of feel.js's voices`); if (r.kind === 'drum' && !(+r.hz > 0)) bad.push(`sound ${r.sound}: a drum needs its pitch in hz`); });
  T.channels.forEach(r => { const s = snd[r.sound]; if (!s) bad.push(`channel ${r.channel}: sound "${r.sound}" is not in sounds`); else if (s.kind !== r.kind) bad.push(`channel ${r.channel}: is ${r.kind} but its sound is ${s.kind}`);
    if (!mix[r.channel]) bad.push(`channel ${r.channel} has no mixer row`); if (r.swing !== '0' && r.swing !== '1') bad.push(`channel ${r.channel}: swing must be 1 or 0`); if (!/^#[0-9a-f]{6}$/i.test(r.color)) bad.push(`channel ${r.channel}: colour is not #rrggbb`);
    if (r.kind !== 'drum'){ const lo = midi(r.low), hi = midi(r.high), ro = midi(r.root); if (lo == null || hi == null || ro == null || ro < lo || ro > hi) bad.push(`channel ${r.channel}: root, low and high must be notes with low <= root <= high`); } });
  const revs = new Set();
  T.tones.forEach((r, i) => { const c = ch[r.channel], w = `tones row ${i + 2}`; if (!c){ bad.push(`${w}: channel "${r.channel}" is not in channels`); return; }
    if (!/^\d+$/.test(r.rev) || +r.rev < 1 || revs.has(r.channel + '|' + +r.rev)) bad.push(`${w}: rev must be a whole number from 1, once per channel`); revs.add(r.channel + '|' + +r.rev);
    for (const k in TONER){ if (MELODIC.includes(k) && c.kind === 'drum'){ if (r[k]) bad.push(`${w}: ${c.channel} is a drum, so it has no ${k}`); continue; } if (!inR(r[k], TONER[k])) bad.push(`${w}: ${k} must be between ${TONER[k][0]} and ${TONER[k][1]}`); } });
  T.channels.forEach(r => { if (!T.tones.some(x => x.channel === r.channel)) bad.push(`channel ${r.channel} has no tones row`); });
  T.mixer.forEach(r => { if (!ch[r.channel]) bad.push(`mixer: channel "${r.channel}" is not in channels`); for (const k in MIXR) if (!inR(r[k], MIXR[k])) bad.push(`mixer ${r.channel}: ${k} must be between ${MIXR[k][0]} and ${MIXR[k][1]}`); });
  for (const k in FXR){ const [u, p] = k.split('.'), r = T.effects.find(e => e.unit === u && e.param === p); if (!r) bad.push(`effects: no row for ${u} ${p}`); else if (!inR(r.value, FXR[k]) || (k === 'groove.seed' && +r.value !== Math.round(+r.value))) bad.push(`effects: ${u} ${p} must be between ${FXR[k][0]} and ${FXR[k][1]}`); }
  T.patterns.forEach(r => { if (!STEPS.includes(+r.steps)) bad.push(`pattern ${r.pattern}: steps must be one of ${STEPS.join(', ')}`); if (!DIVS.includes(+(r.div || 4))) bad.push(`pattern ${r.pattern}: div must be one of ${DIVS.join(', ')}`); });
  const seen = new Set();
  T.notes.forEach((r, i) => { const p = pat[r.pattern], c = ch[r.channel], w = `notes row ${i + 2}`; if (!p){ bad.push(`${w}: pattern "${r.pattern}" is not in patterns`); return; } if (!c){ bad.push(`${w}: channel "${r.channel}" is not in channels`); return; }
    if (!/^\d+$/.test(r.step) || +r.step >= +p.steps) bad.push(`${w}: step ${r.step} is outside pattern ${r.pattern}`);
    if (!(+r.velocity > 0 && +r.velocity <= 1)) bad.push(`${w}: velocity must be above 0 and at most 1`);
    for (const k in STEPD){ const d = STEPD[k], hi = k === 'gate' ? Math.max(16, +p.steps || 16) : d.hi; if (!inR(r[k], [d.lo, hi]) || (d.whole && +r[k] !== Math.round(+r[k]))) bad.push(`${w}: ${k} must be ${d.whole ? 'a whole number' : 'a number'} from ${d.lo} to ${hi}`); }
    if (c.kind === 'drum'){ if (r.pitch) bad.push(`${w}: ${c.channel} is a drum, so its notes have no pitch`); }
    else { const m = midi(r.pitch); if (m == null || m < midi(c.low) || m > midi(c.high)) bad.push(`${w}: pitch "${r.pitch}" is not between ${c.low} and ${c.high}`); }
    const k = [r.pattern, r.channel, r.step, c.poly === '1' ? r.pitch : ''].join('|'); if (seen.has(k)) bad.push(`${w}: ${c.channel} already has a note at step ${r.step} in ${r.pattern}`); seen.add(k); });
  T.song.forEach(r => { if (!pat[r.pattern]) bad.push(`song section ${r.order}: pattern "${r.pattern}" is not in patterns`); if (!/^\d+$/.test(r.bars) || +r.bars < 1 || +r.bars > 64) bad.push(`song section ${r.order}: bars must be a whole number from 1 to 64`);
    if (r.bpm !== '' && r.bpm != null && !inR(r.bpm, [40, 240])) bad.push(`song section ${r.order}: bpm must be empty or between 40 and 240`); });
  { const f = T.effects.find(e => e.unit === 'song' && e.param === 'from'), t = T.effects.find(e => e.unit === 'song' && e.param === 'to'); if (f && t && (!/^\d+$/.test(f.value) || !/^\d+$/.test(t.value) || +f.value > +t.value)) bad.push('effects: the song loop must run from a whole bar to a later (or the same) one'); }
  if (!T.song.length) bad.push('song: it needs at least one section'); if (!T.patterns.length) bad.push('patterns: it needs at least one pattern');
  return bad;
}
let R = clone(SHIPPED); // replaced at start-up by the shipped rows plus the saved edits (see "the edits", below)
const chans = () => R.channels.slice().sort((a, b) => +a.order - +b.order);
const CH = id => R.channels.find(c => c.channel === id), SND = id => R.sounds.find(s => s.sound === id), MIX = id => R.mixer.find(m => m.channel === id), PAT = id => R.patterns.find(p => p.pattern === id);
// the sound a channel has now: its newest tones row, with any dial still being turned laid over it
const LIVE = {};
const TONEROW = id => { let best = null; R.tones.forEach(t => { if (t.channel === id && (!best || +t.rev > +best.rev)) best = t; }); return best; };
function tone(id){ const r = TONEROW(id) || {}, o = {}; for (const k in TONER) o[k] = r[k] === '' || r[k] == null ? (k === 'attack' ? .002 : k === 'release' ? .08 : 0) : +r[k]; return Object.assign(o, LIVE[id] || {}); }
const songList = () => R.song.slice().sort((a, b) => +a.order - +b.order);
const patDiv = P => +(P && P.div) || 4;
const secBpm = s => s && s.bpm !== '' && s.bpm != null && !isNaN(+s.bpm) ? +s.bpm : fx('transport', 'bpm');
// The song as a timeline: each section starts where the one before it ends and lasts its bars (each bar is its pattern's steps, at its pattern's div and its section's bpm).
function songMap(){ let at = 0, bar = 0; return songList().map((s, i) => { const P = PAT(s.pattern) || {steps: 16, div: 4}, st = +P.steps || 16, o = {s, i, start: at, len: +s.bars * st, barStart: bar, bars: +s.bars, P, bpm: secBpm(s), sd: stepDur(P, s)}; at += o.len; bar += o.bars; return o; }); }
const songBars = () => songList().reduce((a, s) => a + +s.bars, 0);
const songSteps = () => songMap().reduce((a, o) => a + o.len, 0);
function barToStep(bar){ const m = songMap(); for (const o of m) if (bar <= o.barStart + o.bars) return o.start + (bar - 1 - o.barStart) * (+o.P.steps || 16); return songSteps(); }
function loopRange(){ const bars = songBars(), f = Math.max(1, Math.min(bars, fx('song', 'from'))), t = Math.max(f, Math.min(bars, fx('song', 'to'))); return {on: fx('song', 'loop') === 1, from: f, to: t, a: barToStep(f), b: barToStep(t + 1)}; }
function songAt(g){ const m = songMap(); let o = m[m.length - 1]; for (const x of m) if (g < x.start + x.len){ o = x; break; } const into = g - o.start, n = +(o.P || {steps: 16}).steps; return {sec: o.i, rep: Math.floor(into / n), step: into % n, g, bar: o.barStart + Math.floor(into / n)}; }
function fx(u, p){ const r = R.effects.find(e => e.unit === u && e.param === p); return r ? +r.value : 0; }
function setFx(u, p, v){ const r = R.effects.find(e => e.unit === u && e.param === p), b = FXR[u + '.' + p]; if (r) r.value = u + '.' + p === 'groove.seed' ? String(Math.round(Math.max(b[0], Math.min(b[1], v)))) : fmt(Math.max(b[0], Math.min(b[1], v))); }
const notesAt = (p, c, s) => R.notes.filter(n => n.pattern === p && n.channel === c && +n.step === s);
const audible = id => { const m = MIX(id); if (!m) return false; return R.mixer.some(x => x.solo === '1') ? m.solo === '1' : m.mute !== '1'; }; // solo wins over mute; solos add up
function tidy(){ const po = {}, co = {}; R.patterns.forEach((p, i) => { po[p.pattern] = i; }); chans().forEach((c, i) => { co[c.channel] = i; });
  R.notes.sort((a, b) => po[a.pattern] - po[b.pattern] || co[a.channel] - co[b.channel] || a.step - b.step || (midi(a.pitch) || 0) - (midi(b.pitch) || 0));
  songList().forEach((s, i) => { s.order = String(i + 1); }); R.song.sort((a, b) => a.order - b.order); }

// ------------------------------------------------------------------ the sound: feel.js's voices through a mixer
// A voice that takes its pitch as p.f gets the note's frequency; the others play their first scale note, transposed
// (feel.js's MOD.k) to the note. VROOT is the pitch each of those plays at p.i = 0, read from feel.js's recipes.
const FVOICE = {kick: 1, snare: 1, clap: 1, hat: 1, ohat: 1, shake: 1, pluck: 1, chime: 1};
const VROOT = {ping: 523.25, bell: 523.25, note: 523.25, mark: 523.25, blip: 523.25, boop: 392.44, la: 392.44, squelch: 261.63, doo: 261.63};
const cut = t => 120 * Math.pow(100, t); // a 0..1 tone dial to a low-pass cutoff, 120 Hz to 12 kHz
const vol = () => FEEL.volume * 2.2; // the same loudness as Studio's cues (feel.js master)
const stepDur = (P, s) => 60 / secBpm(s) / patDiv(P);
// Swing delays every second sixteenth (on div=4 patterns): 50% straight, 66.7% a triplet feel, 75% a dotted sixteenth.
// A channel whose swing is 0 stays straight; triplet/tuplet grids stay straight too.
const swingAt = (step, id, P, s) => patDiv(P) === 4 && step % 2 && !(id && (CH(id) || {}).swing === '0') ? (fx('transport', 'swing') / 50 - 1) * stepDur(P, s) : 0;
// Humanize: each hit moves up to 20 ms either way and its velocity up to 20% either way, at full humanize.
const HUM_T = .02, HUM_V = .2;
function impulse(C, sec){ const n = Math.max(1, Math.floor(C.sampleRate * sec)), b = C.createBuffer(2, n, C.sampleRate); let s = 9137;
  for (let ch = 0; ch < 2; ch++){ const d = b.getChannelData(ch); for (let i = 0; i < n; i++){ s = (s * 16807) % 2147483647; d[i] = (s / 1073741823.5 - 1) * Math.pow(1 - i / n, 3.2) * .5; } } return b; }
// drive: a tanh curve the signal is pushed into. Drive raises quiet parts and rounds off the peaks, so a driven channel is denser and hotter.
const DK = 4, DCURVE = (() => { const n = 2048, c = new Float32Array(n); for (let i = 0; i < n; i++){ const x = i / (n - 1) * 2 - 1; c[i] = Math.tanh(x * DK); } return c; })();
const drivePre = d => (1 + d * 30) / DK, drivePost = d => 1 / Math.sqrt(1 + d * 30);
function strip(G, id){ const C = G.C, inp = C.createGain(), pre = C.createGain(), sh = C.createWaveShaper(), post = C.createGain(), f = C.createBiquadFilter(), lvl = C.createGain(), pan = C.createStereoPanner(), es = C.createGain(), rs = C.createGain(), an = C.createAnalyser();
  an.fftSize = 512; f.type = 'lowpass'; sh.curve = DCURVE; sh.oversample = '2x';
  inp.connect(pre); pre.connect(sh); sh.connect(post); post.connect(f); f.connect(lvl); lvl.connect(pan); pan.connect(G.mIn); pan.connect(es); es.connect(G.eIn); pan.connect(rs); rs.connect(G.rIn); pan.connect(an);
  return (G.ch[id] = {inp, pre, sh, post, f, lvl, pan, es, rs, an}); }
function graph(C, offline){
  const G = {C, offline: !!offline, ch: {}, rvLen: 0};
  G.mIn = C.createGain(); G.lp = C.createBiquadFilter(); G.mLvl = C.createGain(); G.lim = C.createDynamicsCompressor(); G.an = C.createAnalyser();
  G.lp.type = 'lowpass'; G.lp.Q.value = .5; G.lim.ratio.value = 12; G.lim.knee.value = 6; G.lim.attack.value = .003; G.lim.release.value = .25; // gentle: a soft knee and a slow let-go
  G.mIn.connect(G.lp); G.lp.connect(G.mLvl); G.mLvl.connect(G.lim); G.lim.connect(G.an); G.an.connect(C.destination);
  G.eIn = C.createGain(); G.dl = C.createDelay(4); G.fb = C.createGain(); G.et = C.createBiquadFilter(); G.et.type = 'lowpass';
  G.eIn.connect(G.dl); G.dl.connect(G.et); G.et.connect(G.fb); G.fb.connect(G.dl); G.et.connect(G.mIn);
  G.rIn = C.createGain(); G.rv = C.createConvolver(); G.rIn.connect(G.rv); G.rv.connect(G.mIn);
  chans().forEach(c => strip(G, c.channel)); apply(G, true); return G;
}
function apply(G, now){ if (!G) return; const t = G.C.currentTime, set = (p, v) => { if (now || G.offline) p.value = v; else p.setTargetAtTime(v, t, .012); };
  chans().forEach(c => { const s = G.ch[c.channel] || strip(G, c.channel), m = MIX(c.channel);
    set(s.lvl.gain, audible(c.channel) ? +m.level : 0); set(s.pan.pan, +m.pan); set(s.es.gain, +m.echo); set(s.rs.gain, +m.reverb); applyTone(G, c.channel, now); });
  set(G.dl.delayTime, Math.min(3.9, fx('echo', 'steps') * stepDur())); set(G.fb.gain, fx('echo', 'feedback')); set(G.et.frequency, cut(fx('echo', 'tone')));
  const sec = fx('reverb', 'seconds'); if (Math.abs(sec - G.rvLen) > .01){ G.rv.buffer = impulse(G.C, sec); G.rvLen = sec; }
  set(G.lp.frequency, cut(fx('master', 'tone'))); G.lim.threshold.value = fx('master', 'limit'); set(G.mLvl.gain, fx('master', 'level') * vol()); }
function applyTone(G, id, now){ const s = G && G.ch[id]; if (!s) return; const T = tone(id), t = G.C.currentTime, set = (p, v) => { if (now || G.offline) p.value = v; else p.setTargetAtTime(v, t, .012); };
  set(s.f.frequency, T.cutoff); set(s.f.Q, T.resonance); set(s.pre.gain, drivePre(T.drive)); set(s.post.gain, drivePost(T.drive)); }
// A note: the channel's tune and decay go into feel.js's MOD; a melodic note also passes an envelope (attack, held for
// the gate, then release) on its way into the channel's strip.
function voice(G, id, pitch, vel, when, o){
  const c = CH(id), s = c && SND(c.sound), st = G.ch[id]; if (!s || !st || !VX.voices[s.voice]) return false;
  o = o || {}; const T = tone(id), C = G.C, t = Math.max(C.currentTime, when), semi = T.tune + (+o.semi || 0);
  let k = Math.pow(2, (+s.transpose || 0) / 12); const p = {}, f = (c.kind === 'drum' ? +s.hz : hzOf(midi(pitch) != null ? midi(pitch) : midi(c.root))) * Math.pow(2, semi / 12);
  if (FVOICE[s.voice]) p.f = f; else { p.i = 0; k *= f / (VROOT[s.voice] || 523.25); }
  let out = st.inp; const hold = (o.gate == null ? 1 : +o.gate) * (o.step || stepDur());
  if (c.kind !== 'drum' || (o.gate != null && +o.gate < 1)){ const env = C.createGain(), at = c.kind === 'drum' ? .001 : Math.max(.001, T.attack), rel = c.kind === 'drum' ? .03 : T.release, end = t + Math.max(at, hold);
    env.gain.setValueAtTime(0, t); env.gain.linearRampToValueAtTime(1, t + at); env.gain.setValueAtTime(1, end); env.gain.linearRampToValueAtTime(0, end + rel); env.connect(st.inp); out = env;
    if (!G.offline) setTimeout(() => { try { env.disconnect(); } catch (e) {} }, (end + rel - C.currentTime + 4) * 1000); }
  VX.mod({k, g: vel * (s.gain === '' ? 1 : +s.gain), d: (s.decay === '' ? 1 : +s.decay) * T.decay, wave: s.wave || ''});
  try { VX.voices[s.voice](C, out, t, p); } finally { VX.mod({k: 1, g: 1, d: 1, wave: ''}); }
  return true;
}
let A = null; // the live mixer; made the first time a sound is asked for with sound on, never before
function audio(){ if (!FEEL.sound) return null;
  if (!A){ try { A = graph(new (window.AudioContext || window.webkitAudioContext)()); } catch (e) { return null; } }
  if (A.C.state === 'suspended') A.C.resume(); return A; }
function preview(id, pitch, vel){ const G = audio(); if (G) voice(G, id, pitch, vel == null ? .8 : vel, G.C.currentTime + .005); }
// One pass of a pattern, rendered offline through the same voices and mixer (for the test, and for anyone who asks).
// ------------------------------------------------------------------ what a step plays
// Chance and (from 2.3) humanize draw from a seeded hash of where the step is in the music, so the same song plays the
// same way every time: "pass" names the pass (the bar of the song, or the loop count of a pattern).
function hash(str){ let h = 2166136261; for (let i = 0; i < str.length; i++){ h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822519); h ^= h >>> 13; h = Math.imul(h, 3266489917); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
const seed = () => fx('groove', 'seed');
const rnd = (...k) => hash(seed() + '|' + k.join('|'));
// Every note row at a step, each with whether it plays this pass, and its hits: one per ratchet, spread evenly over the
// step, each held for its share of the gate. dt is seconds after the step's place on the grid.
function stepNotes(pid, step, pass, sec){
  const P = PAT(pid), sd = stepDur(P, sec), out = [];
  R.notes.forEach(n => { if (n.pattern !== pid || +n.step !== step || !audible(n.channel)) return;
    const plays = rnd('chance', pass, pid, n.channel, step) < +n.chance, r = Math.max(1, Math.min(4, +n.ratchet || 1)), base = swingAt(step, n.channel, P, sec), hits = [], hu = fx('groove', 'humanize');
    if (plays) for (let i = 0; i < r; i++){ const w = k => (rnd(k, pass, pid, n.channel, step, n.pitch, i) * 2 - 1) * hu;
      hits.push({dt: base + i * sd / r + w('ht') * HUM_T, vel: Math.max(.02, Math.min(1, +n.velocity * (1 + w('hv') * HUM_V))), gate: (+n.gate || 1) / r}); }
    out.push({n, channel: n.channel, pitch: n.pitch, semi: +n.semi || 0, plays, hits}); });
  return out;
}
async function renderOffline(pid, seconds){
  const P = PAT(pid), sd = stepDur(P), n = +P.steps, len = seconds || n * sd + 1.2, C = new OfflineAudioContext(2, Math.ceil(len * 44100), 44100), G = graph(C, true);
  let played = 0; for (let k = 0; k < n; k++) stepNotes(pid, k, 'p0').forEach(x => { let ok = false; x.hits.forEach(h => { ok = voice(G, x.channel, x.pitch, h.vel, k * sd + h.dt, {semi: x.semi, gate: h.gate, step: sd}) || ok; }); if (ok) played++; });
  const b = await C.startRendering(); let peak = 0, sq = 0; for (let ch = 0; ch < 2; ch++){ const d = b.getChannelData(ch); for (let i = 0; i < d.length; i++){ const v = Math.abs(d[i]); if (v > peak) peak = v; sq += v * v; } }
  return {peak, rms: Math.sqrt(sq / (b.length * 2)), played, seconds: len};
}

// ------------------------------------------------------------------ the state that isn't rows: what is open and where the playhead is
const S = {pattern: R.patterns[0].pattern, sel: (chans().find(c => c.kind !== 'drum') || chans()[0]).channel, mode: 'pattern', playing: false, step: -1, sec: 0, rep: 0, from: 0, fired: 0, anims: 0, log: [], lane: 'velocity', secSel: 0, g: 0, cur: {ch: 'kick', k: 0}, pc: {pitch: '', k: 0}, vb: 0};
const lastPitch = {};
function normal(){ if (!CH(S.cur.ch) && R.channels.length) S.cur.ch = chans()[0].channel; if (!PAT(S.pattern)) S.pattern = R.patterns[0].pattern; if (!CH(S.sel)) S.sel = chans()[0].channel; if (S.from >= R.song.length) S.from = 0; if (S.secSel >= R.song.length) S.secSel = R.song.length - 1; }

// ------------------------------------------------------------------ the clock: steps are scheduled a little ahead, on the audio clock when there is one
let timer = 0, raf = 0, Q = null;
const nowS = () => performance.now() / 1000;
function patAt(pos){ if (S.mode === 'song'){ const l = songList(); return (l[pos.sec] || l[0]).pattern; } return S.pattern; }
// The next step. A pattern loops; the song walks its timeline and, with the loop range on, jumps from the end of the
// range back to its start (or, once it has played out, from the end of the song back to the top).
function advance(pos){
  if (S.mode === 'song'){ const L = loopRange(), total = songSteps(); let g = (pos.g || 0) + 1; if (L.on && g >= L.b && (pos.g || 0) < L.b) g = L.a; if (g >= total) g = L.on ? L.a : 0; return songAt(g); }
  let {sec, rep, step} = pos, loop = pos.loop || 0; const n = +(PAT(S.pattern) || {steps: 16}).steps; if (++step >= n){ step = 0; loop++; } return {sec, rep, step, loop}; }
const passOf = pos => S.mode === 'song' ? 's' + pos.sec + '.' + pos.rep : 'p' + (pos.loop || 0);
function fireStep(pos, t){
  const pid = patAt(pos), P = PAT(pid), sec = S.mode === 'song' ? songList()[pos.sec] : null; if (!P) return; if (pos.step >= +P.steps) pos.step = 0;
  const sd = stepDur(P, sec), at = t + swingAt(pos.step, null, P, sec), delay = Math.max(0, at - nowS()), G = audio(), lead = G ? G.C.currentTime - nowS() : 0;
  const all = stepNotes(pid, pos.step, passOf(pos), sec), hits = all.filter(x => x.plays);
  all.forEach(x => { S.log.push({t: t + (x.hits[0] ? x.hits[0].dt : swingAt(pos.step, null, P, sec)), pattern: pid, channel: x.channel, step: pos.step, pitch: x.pitch, velocity: +x.n.velocity, sec: pos.sec, plays: x.plays, hits: x.hits.length, pass: passOf(pos), bpm: secBpm(sec), div: patDiv(P)});
    if (x.plays) S.fired++; if (G) x.hits.forEach(h => voice(G, x.channel, x.pitch, h.vel, t + h.dt + lead, {semi: x.semi, gate: h.gate, step: sd})); });
  if (S.log.length > 4000) S.log.splice(0, 1000);
  const p = Object.assign({}, pos); setTimeout(() => show(p, pid, hits), delay * 1000);
}
function tick(){ const now = nowS(); if (now - Q.t > .3) Q.t = now + .02; // the tab slept: carry on from now
  if (A && !A.offline) A.mLvl.gain.setTargetAtTime(fx('master', 'level') * vol(), A.C.currentTime, .05);
  while (Q.t - now < .12){ const pid = patAt(Q.pos), P = PAT(pid), sec = S.mode === 'song' ? songList()[Q.pos.sec] : null; fireStep(Q.pos, Q.t); Q.t += stepDur(P, sec); Q.pos = advance(Q.pos); } }
function start(){ if (S.playing) return; normal(); S.playing = true; S.fired = 0;
  const L = loopRange(), g0 = S.mode !== 'song' ? 0 : L.on ? (songMap()[S.from].start >= L.a && songMap()[S.from].start < L.b ? songMap()[S.from].start : L.a) : songMap()[S.from].start;
  Q = {pos: S.mode === 'song' ? songAt(g0) : {sec: 0, rep: 0, step: 0, loop: 0}, t: nowS() + .06};
  if (S.mode === 'song'){ S.pattern = patAt(Q.pos); renderAll(); } timer = setInterval(tick, 25); tick(); raf = requestAnimationFrame(meters); paintTransport();
  say(S.mode === 'song' ? `Playing the song from section ${S.from + 1}.` : `Looping ${PAT(S.pattern).name}.`); }
function stop(){ if (!S.playing) return; S.playing = false; clearInterval(timer); cancelAnimationFrame(raf); Balls.clear(); S.step = -1; markStep(-1); paintTransport(); paintSongNow(); meters(); say('Stopped.'); }
function restart(){ if (S.playing){ stop(); start(); } }
function show(pos, pid, hits){ if (!S.playing) return;
  S.step = pos.step; S.sec = pos.sec; S.rep = pos.rep; S.g = pos.g || 0; S.bar = pos.bar; S.stepAt = performance.now();
  if (pid !== S.pattern){ S.pattern = pid; renderPats(); renderGrid(); renderLane(); }
  markStep(pos.step); paintTransport(); paintSongNow(); hits.forEach(x => meterHit(x.channel, x.hits[0] ? x.hits[0].vel : 0)); Balls.land(pos.step, hits);
  if (!FEEL.calm()) hits.forEach(n => { const b = $(`.rw-row[data-ch="${n.channel}"] .rw-step[data-step="${pos.step}"]`); if (b && b.animate){ S.anims++; b.animate([{transform: 'scale(1.22)', filter: 'brightness(1.25)'}, {transform: 'scale(1)', filter: 'none'}], {duration: 170, easing: 'cubic-bezier(.2,.8,.2,1)'}); } });
}
function markStep(k){ $$('.rw-step.now,.rw-ruler i.now,.rw-pc.now,.rw-vb.now').forEach(c => c.classList.remove('now', 'pulse')); if (k < 0) return;
  const on = $$(`.rw-step[data-step="${k}"],.rw-ruler i[data-step="${k}"],.rw-pc[data-step="${k}"],.rw-vb[data-step="${k}"]`); on.forEach(c => c.classList.add('now'));
  // on the beat (every div steps) the playhead pulses, unless motion is reduced
  const dv = patDiv(PAT(S.pattern));
  if (k % dv === 0 && S.playing && !FEEL.calm()){ const r = $(`.rw-ruler i[data-step="${k}"]`); if (r && r.animate){ S.pulses = (S.pulses || 0) + 1; r.animate([{transform: 'scaleY(1.6)', opacity: 1}, {transform: 'scaleY(1)', opacity: .9}], {duration: 220, easing: 'ease-out'}); }
    $$(`.rw-step[data-step="${k}"]`).forEach(c => c.classList.add('pulse')); } }
// Meters: with sound on they read each strip's analyser. With sound off there is nothing to measure, so they follow the
// notes instead (each hit sets the strip to its velocity times its level, falling away over a tenth of a second), so
// the mixer still moves with the music. With less motion they print numbers, four or five times a second.
let lastNum = 0; const MET = {}, HOLD = {};
function meterHit(id, v){ const now = performance.now(), m = MIX(id); if (!m) return; const x = v * +m.level; MET[id] = {v: Math.max(x, metEnv(id, now)), t: now}; }
const metEnv = (id, now) => { const e = MET[id]; return e ? e.v * Math.exp(-(now - e.t) / 110) : 0; };
function meters(){ const calm = FEEL.calm(), t = performance.now(), buf = new Float32Array(512), writeNum = t - lastNum > 220, live = A && S.playing && FEEL.sound;
  if (writeNum) lastNum = t;
  $$('.rw-meter').forEach(m => { const id = m.dataset.meter; let pk = 0;
    if (!S.playing) pk = 0;
    else if (live){ const an = id === '*' ? A.an : A.ch[id] && A.ch[id].an; if (an){ an.getFloatTimeDomainData(buf); for (let i = 0; i < 512; i++) pk = Math.max(pk, Math.abs(buf[i])); } }
    else if (id === '*'){ let sum = 0; chans().forEach(c => { if (audible(c.channel)) sum += metEnv(c.channel, t) ** 2; }); pk = Math.sqrt(sum) * fx('master', 'level'); }
    else pk = audible(id) ? metEnv(id, t) : 0;
    const db = pk > 0 ? 20 * Math.log10(pk) : -Infinity, w = Math.max(0, Math.min(1, (db + 48) / 48)), h = HOLD[id] = Math.max(w, (HOLD[id] || 0) - .012);
    m.classList.toggle('num', calm); m.dataset.db = isFinite(db) ? db.toFixed(1) : '';
    if (!calm){ m.firstElementChild.style.width = (w * 100).toFixed(1) + '%'; m.style.setProperty('--hold', (h * 100).toFixed(1) + '%'); }
    if (calm && writeNum) m.lastElementChild.textContent = isFinite(db) && db > -60 ? db.toFixed(0) + ' dB' : '–'; });
  const gr = $('[data-gr]'); if (gr && writeNum) gr.textContent = live && A.lim.reduction < -.05 ? `holding ${(-A.lim.reduction).toFixed(1)} dB` : 'resting';
  Balls.frame();
  if (S.playing) raf = requestAnimationFrame(meters); }

// ------------------------------------------------------------------ drawing the page from the rows
function paintTransport(){
  const b = $('[data-act="play"]'); b.setAttribute('aria-pressed', S.playing); b.textContent = S.playing ? '■ Stop' : '▶ Play';
  $$('[data-mode]').forEach(x => x.setAttribute('aria-checked', x.dataset.mode === S.mode));
  $$('[data-fx]').forEach(i => { if (document.activeElement !== i) i.value = fx(...i.dataset.fx.split('.')); });
  $$('[data-out]').forEach(o => { const k = o.dataset.out, v = fx(...k.split('.')); o.textContent = k === 'groove.humanize' ? Math.round(v * 100) + '%' : k === 'echo.steps' ? echoTxt(v) : k === 'master.limit' ? v + ' dB' : k === 'reverb.seconds' ? v + ' s' : v + (k === 'transport.swing' ? '%' : ''); });
  const P = PAT(S.pattern), l = songList(), sec = l[S.sec], sb = sec ? secBpm(sec) : fx('transport', 'bpm');
  $('[data-pos]').textContent = !S.playing ? '' : S.mode === 'song' && sec ? `Bar ${(S.bar != null ? S.bar : Math.floor(S.g / 16)) + 1} · ${sec.label || PAT(sec.pattern).name} · ${S.step + 1}${sec.bpm ? ` · ${sb} bpm` : ''}` : `${P.name} · ${S.step + 1}/${P.steps}`;
  $('.rw-quiet').hidden = !!FEEL.sound;
}
function renderPats(){
  const P = PAT(S.pattern), dv = patDiv(P), used = R.song.filter(s => s.pattern === S.pattern).length;
  $('.rw-pats').innerHTML = `<h2>Patterns</h2><div class="rw-chips" role="radiogroup" aria-label="Pattern to edit">${R.patterns.map(p => { const n = R.notes.filter(x => x.pattern === p.pattern).length;
      return `<button type="button" role="radio" class="rw-chip" data-act="pat" data-pat="${esc(p.pattern)}" aria-checked="${p.pattern === S.pattern}" style="--c:${esc(p.color)}"><i aria-hidden="true"></i>${esc(p.name)} <small>${n}</small></button>`; }).join('')}</div>
    <div class="rw-patops"><label>Name <input type="text" data-patname value="${esc(P.name)}" maxlength="24"></label>
      <label>Steps <select data-patsteps>${STEPS.map(n => `<option${n === +P.steps ? ' selected' : ''}>${n}</option>`).join('')}</select></label>
      <label title="Steps per beat: 4 for sixteenths, 3 for triplets, 6 for sextuplets, 8 for 32nds">Grid <select data-patdiv>${DIVS.map(d => `<option value="${d}"${d === dv ? ' selected' : ''}>${esc(DIV_LABELS[d])}</option>`).join('')}</select></label>
      <button type="button" data-act="patnew">+ New</button><button type="button" data-act="patdup">Duplicate</button><button type="button" data-act="patclear">Clear</button><button type="button" data-act="patdel">Delete</button>
      <small class="rw-hint">${used ? `In the song ${used} time${used === 1 ? '' : 's'}.` : 'Not in the song yet.'}</small></div>`;
}
function stepLabel(c, ns){ if (!ns.length) return ''; if (c.kind === 'drum') return +ns[0].semi ? (+ns[0].semi > 0 ? '+' : '') + ns[0].semi : ''; if (ns.length > 1) return ns.length + '♪'; return esc(ns[0].pitch.replace(/-?\d$/, '')); }
function renderGrid(){
  const P = PAT(S.pattern), n = +P.steps, dv = patDiv(P), cols = `repeat(${n},minmax(var(--stepw,24px),1fr))`, ae = document.activeElement, refocus = ae && ae.classList && ae.classList.contains('rw-step') && ae.closest('.rw-grid');
  const ruler = `<div class="rw-row rw-rulerrow"><div class="rw-head"><b>${esc(P.name)}</b><small>${n} steps${dv !== 4 ? ` · ${dv}/beat` : ''}</small></div><div class="rw-ruler" style="grid-template-columns:${cols}" aria-hidden="true">${Array.from({length: n}, (_, k) => `<i data-step="${k}"${k % dv === 0 ? ' class="beat"' : ''}>${k % dv === 0 ? k / dv + 1 : ''}</i>`).join('')}</div></div>`;
  $('.rw-grid').style.setProperty('--n', n); $('.rw-lane').style.setProperty('--n', n);
  $('.rw-grid').innerHTML = ruler + chans().map(c => { const s = SND(c.sound), m = MIX(c.channel), on = audible(c.channel);
    return `<div class="rw-row${S.sel === c.channel ? ' sel' : ''}${on ? '' : ' off'}" data-ch="${esc(c.channel)}" style="--c:${esc(c.color)}">
      <div class="rw-head"><button type="button" class="rw-name" data-act="select" aria-pressed="${S.sel === c.channel}" title="Open ${esc(c.name)} below the grid"><i aria-hidden="true"></i>${esc(c.name)}</button>
        <select data-sound aria-label="${esc(c.name)} sound">${R.sounds.filter(x => x.kind === c.kind).map(x => `<option value="${esc(x.sound)}"${x.sound === c.sound ? ' selected' : ''}>${esc(x.name)}</option>`).join('')}</select>
        <button type="button" class="rw-ms" data-act="mute" aria-pressed="${m.mute === '1'}" aria-label="Mute ${esc(c.name)}" title="Mute">M</button><button type="button" class="rw-ms" data-act="solo" aria-pressed="${m.solo === '1'}" aria-label="Solo ${esc(c.name)}" title="Solo">S</button></div>
      <div class="rw-steps" style="grid-template-columns:${cols}" role="group" aria-label="${esc(c.name)} steps">${Array.from({length: n}, (_, k) => { const ns = notesAt(S.pattern, c.channel, k), v = ns.length ? Math.max(...ns.map(x => +x.velocity)) : 0;
        const f = ns[0] || {}, maybe = ns.length && +f.chance < 1, rat = +f.ratchet || 1, sm = +f.semi || 0, alt = Math.floor(k / dv) % 2 === 1;
        return `<button type="button" class="rw-step${k % dv === 0 ? ' beat' : ''}${alt ? ' alt' : ''}${maybe ? ' maybe' : ''}" data-step="${k}" tabindex="${c.channel === S.cur.ch && k === Math.min(S.cur.k, n - 1) ? 0 : -1}" aria-pressed="${!!ns.length}" aria-label="${esc(c.name)} step ${k + 1}${ns.length ? (c.kind === 'drum' ? '' : ' ' + ns.map(x => x.pitch).join(' ')) + ', velocity ' + Math.round(v * 100) + (sm ? `, ${sm > 0 ? '+' : ''}${sm} semitones` : '') + (+f.gate !== 1 ? `, gate ${+f.gate}` : '') + (maybe ? `, ${Math.round(f.chance * 100)}% chance` : '') + (rat > 1 ? `, ${rat} hits` : '') : ''}" style="--v:${v}"><span>${stepLabel(c, ns)}</span>${rat > 1 ? `<em aria-hidden="true">${'•'.repeat(rat)}</em>` : ''}<i aria-hidden="true"></i></button>`; }).join('')}</div></div>`; }).join('');
  markStep(S.playing ? S.step : -1); if (refocus) focusStep(); Balls.dirty();
}
function renderLane(){
  const c = CH(S.sel), P = PAT(S.pattern), n = +P.steps, dv = patDiv(P), cols = `repeat(${n},minmax(var(--stepw,24px),1fr))`, ae = document.activeElement, back = ae && ae.closest && ae.closest('.rw-lane') && (ae.classList.contains('rw-pc') ? 'pc' : ae.classList.contains('rw-vb') ? 'vb' : ''); let roll = '';
  // the piano roll and the lane bars are one tab stop each (review fix 5): arrow keys move inside them
  const tab = rovers(c, n);
  if (c.kind !== 'drum'){ const lo = midi(c.low), hi = midi(c.high), on = {}; R.notes.forEach(x => { if (x.pattern === S.pattern && x.channel === c.channel) on[x.pitch + '@' + x.step] = 1; });
    const rows = []; for (let m = hi; m >= lo; m--){ const nm = nameOf(m), blk = nm.includes('#');
      rows.push(`<div class="rw-key${blk ? ' blk' : ''}${m % 12 === 0 ? ' c' : ''}"><button type="button" class="rw-kl" data-act="key" data-pitch="${nm}" tabindex="-1" title="Hear ${nm}">${nm}</button><div class="rw-pcs" style="grid-template-columns:${cols}">${Array.from({length: n}, (_, k) => `<button type="button" class="rw-pc${k % dv === 0 ? ' beat' : ''}" data-pitch="${nm}" data-step="${k}" tabindex="${nm === tab.pitch && k === tab.k ? 0 : -1}" aria-pressed="${!!on[nm + '@' + k]}" aria-label="${nm} at step ${k + 1}"></button>`).join('')}</div></div>`); }
    roll = `<div class="rw-roll" role="group" aria-label="${esc(c.name)} notes: a pitch per row, a step per column">${rows.join('')}</div>`; }
  const L = laneSpec(S.lane), vb = Array.from({length: n}, (_, k) => { const ns = notesAt(S.pattern, c.channel, k), v = ns.length ? laneVal(ns, S.lane) : null;
    return `<div class="rw-vb${ns.length ? '' : ' none'}" data-step="${k}" role="slider" tabindex="${k === tab.vb ? 0 : -1}" title="${esc(L.tip)}" aria-label="${esc(c.name)} ${L.label.toLowerCase()} at step ${k + 1}" aria-valuemin="${L.lo}" aria-valuemax="${L.hi}" aria-valuenow="${v == null ? '' : v}" aria-valuetext="${v == null ? 'no note' : esc(String(L.fmt(v)))}" aria-disabled="${!ns.length}" style="${barStyle(S.lane, v)}"><i></i><b>${v == null || S.lane === 'velocity' ? '' : esc(String(laneShort(S.lane, v)))}</b></div>`; }).join('');
  $('.rw-lane').style.setProperty('--c', c.color);
  $('.rw-lane').innerHTML = `<div class="rw-lanehead" style="--c:${esc(c.color)}"><h3><i aria-hidden="true"></i>${esc(c.name)} <small>${esc(SND(c.sound).name)} · ${c.kind === 'drum' ? 'drum' : c.poly === '1' ? 'chords: several notes a step' : 'one note a step'}</small></h3>
      <button type="button" class="rw-swingsw" data-act="chswing" aria-pressed="${c.swing !== '0'}" title="Whether ${esc(c.name)} follows the swing or stays straight">${c.swing !== '0' ? 'Swings' : 'Straight'}</button>
      <small class="rw-hint">${c.kind === 'drum' ? 'Drag the bars to set how hard each hit is.' : 'Click a cell to place a note; drag the bars to set how hard.'}</small></div>${soundDials(c)}${roll}
    <div class="rw-velrow"><div class="rw-lanesel" role="radiogroup" aria-label="Which step dial the bars show">${Object.keys(LANES).map(k => `<button type="button" role="radio" data-act="lane" data-lane="${k}" aria-checked="${k === S.lane}" title="${esc(LANES[k].tip)}">${LANES[k].label}</button>`).join('')}</div>
      <div class="rw-vel${L.mid != null ? ' bip' : ''}" data-lanefor="${S.lane}" style="grid-template-columns:${cols};--c:${esc(c.color)}">${vb}</div></div>`;
  markStep(S.playing ? S.step : -1);
  if (back){ const el = $(back === 'pc' ? '.rw-pc[tabindex="0"]' : '.rw-vb[tabindex="0"]'); el && el.focus({preventScroll: true}); }
}
// Where the piano roll's and the lane's single tab stops are: the cell or bar last used, kept inside the channel and
// the pattern; at first the channel's first note in this pattern (or its root note at step 1).
function rovers(c, n){ const mine = R.notes.filter(x => x.pattern === S.pattern && x.channel === c.channel).sort((a, b) => a.step - b.step), out = {pitch: '', k: 0, vb: 0};
  if (c.kind !== 'drum'){ const m = midi(S.pc.pitch); if (m != null && m >= midi(c.low) && m <= midi(c.high) && S.pc.k < n){ out.pitch = S.pc.pitch; out.k = S.pc.k; } else if (mine.length){ out.pitch = mine[0].pitch; out.k = +mine[0].step; } else out.pitch = c.root;
    S.pc = {pitch: out.pitch, k: out.k}; }
  out.vb = S.vb < n ? S.vb : 0; if (!mine.some(x => +x.step === out.vb) && mine.length && !(S.vb < n && S.vbSet)) out.vb = +mine[0].step; S.vb = out.vb; return out; }
// move a roving tab stop: the old one leaves the tab order, the new one joins it and takes the focus
function rove(from, to){ if (!to) return; from.tabIndex = -1; to.tabIndex = 0; to.focus(); }
// ------------------------------------------------------------------ knobs: drag up or down (Shift for fine), arrows, Page keys, Home and End
// A knob's name is "tone:<channel>:<dial>". While it turns, the sound follows at once (LIVE); letting go writes a row.
const KNOB = {
  tune: {label: 'Tune', lo: -24, hi: 24, step: 1, fmt: v => (v > 0 ? '+' : '') + Math.round(v) + ' st', tip: 'Tune: the channel\'s pitch, in semitones'},
  decay: {label: 'Decay', lo: .25, hi: 4, step: .05, log: true, fmt: v => '×' + v.toFixed(2), tip: 'Decay: how long each hit rings, as a multiple of the voice\'s own'},
  cutoff: {label: 'Cutoff', lo: 60, hi: 16000, step: 1, log: true, fmt: v => v >= 1000 ? (v / 1000).toFixed(1) + ' kHz' : Math.round(v) + ' Hz', round: v => v >= 1000 ? Math.round(v / 100) * 100 : Math.round(v / 10) * 10, tip: 'Tone cutoff: the low-pass filter, dark to bright'},
  resonance: {label: 'Reso', lo: .5, hi: 15, step: .1, log: true, fmt: v => 'Q ' + v.toFixed(1), tip: 'Tone resonance: a peak at the cutoff'},
  drive: {label: 'Drive', lo: 0, hi: 1, step: .01, fmt: v => Math.round(v * 100) + '%', tip: 'Drive: pushes the sound into a soft clip, for grit'},
  attack: {label: 'Attack', lo: .001, hi: .5, step: .001, log: true, fmt: v => v < .1 ? Math.round(v * 1000) + ' ms' : v.toFixed(2) + ' s', tip: 'Attack: how fast a note fades in'},
  release: {label: 'Release', lo: .02, hi: 3, step: .01, log: true, fmt: v => v < .1 ? Math.round(v * 1000) + ' ms' : v.toFixed(2) + ' s', tip: 'Release: how long a note fades out after its gate'},
};
const kU = (K, v) => K.log ? Math.log(v / K.lo) / Math.log(K.hi / K.lo) : (v - K.lo) / (K.hi - K.lo);
const kV = (K, u) => { u = Math.max(0, Math.min(1, u)); let v = K.log ? K.lo * Math.pow(K.hi / K.lo, u) : K.lo + u * (K.hi - K.lo); v = K.round ? K.round(v) : Math.round(v / K.step) * K.step; return Math.max(K.lo, Math.min(K.hi, +v.toFixed(4))); };
function knob(name, dialName, v, who){ const K = KNOB[dialName], u = kU(K, v);
  return `<div class="rw-knob" role="slider" tabindex="0" data-knob="${esc(name)}" title="${esc(K.tip)}" aria-label="${esc(who + ' ' + K.label)}" aria-valuemin="${K.lo}" aria-valuemax="${K.hi}" aria-valuenow="${v}" aria-valuetext="${esc(K.fmt(v))}" style="--u:${u.toFixed(3)}">
    <svg viewBox="0 0 40 40" aria-hidden="true"><circle class="trk" cx="20" cy="20" r="15" pathLength="100"/><circle class="arc" cx="20" cy="20" r="15" pathLength="100"/><line x1="20" y1="20" x2="20" y2="8"/></svg><span>${K.label}</span><output>${esc(K.fmt(v))}</output></div>`; }
function soundDials(c){ const T = tone(c.channel), n = R.tones.filter(t => t.channel === c.channel).length, list = Object.keys(KNOB).filter(k => c.kind !== 'drum' || !MELODIC.includes(k));
  return `<div class="rw-sound" role="group" aria-label="${esc(c.name)} sound dials"><span class="rw-vl">Sound</span><div class="rw-knobs">${list.map(k => knob(`tone:${c.channel}:${k}`, k, T[k], c.name)).join('')}
    <small class="rw-hint" data-tonerev>${n} tones row${n === 1 ? '' : 's'}: each turn adds one</small></div></div>`; }
function knobShow(el, v){ const [, , k] = el.dataset.knob.split(':'), K = KNOB[k]; el.style.setProperty('--u', kU(K, v).toFixed(3)); el.setAttribute('aria-valuenow', v); el.setAttribute('aria-valuetext', K.fmt(v)); el.querySelector('output').textContent = K.fmt(v); }
let lastPrev = 0;
function knobTurn(el, v, final){ const [kind, id, k] = el.dataset.knob.split(':'); if (kind !== 'tone') return;
  (LIVE[id] = LIVE[id] || {})[k] = v; knobShow(el, v); if (A) applyTone(A, id);
  const now = performance.now(); if (!final && now - lastPrev > 220){ lastPrev = now; const c = CH(id); preview(id, c.kind === 'drum' ? '' : lastPitch[id] || c.root, .7); }
  if (final) writeTone(id); }
// a turn of a dial: one new tones row with the next rev, the old rows left as they were
function writeTone(id){ const o = LIVE[id]; delete LIVE[id]; if (!o) return; const cur = TONEROW(id), T = Object.assign(tone(id), o), c = CH(id);
  if (Object.keys(o).every(k => +cur[k] === o[k])) return;
  const row = {channel: id, rev: String(Math.max(0, ...R.tones.filter(t => t.channel === id).map(t => +t.rev)) + 1)};
  for (const k in TONER) row[k] = c.kind === 'drum' && MELODIC.includes(k) ? '' : String(+T[k].toFixed(4));
  R.tones.push(row); say(`${c.name}: ${Object.keys(o).map(k => KNOB[k].label.toLowerCase() + ' ' + KNOB[k].fmt(o[k])).join(', ')}. Tones row ${row.rev}.`);
  commit([]); const h = $('[data-tonerev]'); if (h){ const n = R.tones.filter(t => t.channel === id).length; h.textContent = `${n} tones rows: each turn adds one`; } }
const dial = (label, attr, v, lo, hi, st, tip, out) => `<label class="rw-dial" title="${esc(tip)}"><span>${label}</span><input type="range" ${attr} min="${lo}" max="${hi}" step="${st}" value="${v}" aria-label="${esc(tip)}"${out ? ` aria-valuetext="${esc(out(+v))}"` : ''}>${out ? `<output>${esc(out(+v))}</output>` : ''}</label>`;
const dB = v => +v <= 0 ? '−∞' : (20 * Math.log10(+v)).toFixed(1) + ' dB';
const panTxt = v => Math.abs(v) < .02 ? 'C' : (v < 0 ? 'L' : 'R') + Math.round(Math.abs(v) * 100);
const pct = v => Math.round(v * 100) + '%';
const MIXOUT = {level: dB, pan: panTxt, echo: pct, reverb: pct};
const ECHO_NAMES = {1: 'a sixteenth', 2: 'an eighth', 3: 'a dotted eighth', 4: 'a quarter', 6: 'a dotted quarter', 8: 'a half note'};
const echoTxt = n => `${n} step${n > 1 ? 's' : ''}: ${ECHO_NAMES[n] || n + ' sixteenths'}, ${Math.round(n * stepDur() * 1000)} ms`;
function renderMixer(){
  const strips = chans().map(c => { const m = MIX(c.channel), id = esc(c.channel), at = k => `data-mix="${id}.${k}"`;
    return `<div class="rw-strip${audible(c.channel) ? '' : ' off'}" data-ch="${id}" style="--c:${esc(c.color)}"><b><i aria-hidden="true"></i>${esc(c.name)}</b>
      <div class="rw-meter" data-meter="${id}" aria-hidden="true"><i></i><span></span></div>
      ${dial('Level', at('level'), m.level, 0, 1, .01, c.name + ' level', dB)}${dial('Pan', at('pan'), m.pan, -1, 1, .01, c.name + ' pan, left to right', panTxt)}
      ${dial('Echo', at('echo'), m.echo, 0, 1, .01, c.name + ' send to the echo', pct)}${dial('Room', at('reverb'), m.reverb, 0, 1, .01, c.name + ' send to the room reverb', pct)}
      <div class="rw-msrow"><button type="button" class="rw-ms" data-act="mute" aria-pressed="${m.mute === '1'}" aria-label="Mute ${esc(c.name)}">M</button><button type="button" class="rw-ms" data-act="solo" aria-pressed="${m.solo === '1'}" aria-label="Solo ${esc(c.name)}">S</button></div></div>`; }).join('');
  const F = (u, p) => `data-fx="${u}.${p}"`;
  $('.rw-mixer').innerHTML = `<h2>Mixer <small>each channel's strip, two shared effects and the master</small></h2><div class="rw-strips">${strips}
    <div class="rw-strip rw-fxs"><b>Echo</b>${dial('Time', F('echo', 'steps'), fx('echo', 'steps'), 1, 8, 1, 'Echo time in sixteenth steps, so it follows the tempo')}<output data-out="echo.steps" class="rw-wide"></output>
      ${dial('Repeats', F('echo', 'feedback'), fx('echo', 'feedback'), 0, .85, .01, 'How much of each echo comes back')}${dial('Tone', F('echo', 'tone'), fx('echo', 'tone'), 0, 1, .01, 'How dark each repeat gets')}
      <b>Room</b>${dial('Size', F('reverb', 'seconds'), fx('reverb', 'seconds'), .2, 5, .1, 'How long the room rings, in seconds')}<output data-out="reverb.seconds"></output></div>
    <div class="rw-strip rw-master"><b>Master</b><div class="rw-meter" data-meter="*" aria-hidden="true"><i></i><span></span></div>
      ${dial('Level', F('master', 'level'), fx('master', 'level'), 0, 1, .01, 'The whole mix')}${dial('Tone', F('master', 'tone'), fx('master', 'tone'), 0, 1, .01, 'One soft low-pass over everything, as in Studio')}
      ${dial('Limit', F('master', 'limit'), fx('master', 'limit'), -40, 0, 1, 'The gentle limiter: where it starts holding the mix down, in dB')}<output data-out="master.limit"></output>
      <small class="rw-gr" title="How much the limiter is holding the mix down right now">Limiter <span data-gr>resting</span></small></div></div>`;
  paintTransport();
}
// The song panel: a palette of patterns to drag onto the timeline, a ruler with the loop range, the timeline (a block
// per section, as wide as its bars, dragged to reorder and stretched by its right edge) and an editor for the picked block.
function renderSong(){
  const m = songMap(), total = songBars(), secs = m.reduce((a, o) => a + o.len * o.sd, 0), L = loopRange(), cols = `repeat(${total},minmax(30px,1fr))`, sel = m[S.secSel] || m[0];
  const bpms = [...new Set(m.map(o => Math.round(o.bpm)))], bpmTxt = bpms.length > 1 ? `${Math.min(...bpms)}–${Math.max(...bpms)} bpm` : `${fx('transport', 'bpm')} bpm`;
  $('.rw-song').innerHTML = `<h2>Song <small>${m.length} sections, ${total} bars, ${Math.floor(secs / 60)}:${String(Math.round(secs % 60)).padStart(2, '0')} at ${bpmTxt}</small></h2>
    <div class="rw-palette" role="group" aria-label="Patterns to put in the song"><span class="rw-hint">Drag a pattern onto the timeline, or click it to add it at the end:</span>
      ${R.patterns.map(p => `<button type="button" class="rw-src" data-src="${esc(p.pattern)}" style="--c:${esc(p.color)}" title="Drag onto the timeline, or click to add ${esc(p.name)} at the end"><i aria-hidden="true"></i>${esc(p.name)}</button>`).join('')}
      <button type="button" class="rw-looptog" data-act="looptog" aria-pressed="${L.on}" title="Play only the loop range of the song">⟲ Loop bars ${L.from}–${L.to}</button></div>
    <div class="rw-tlwrap"><div class="rw-tl" style="--n:${total}">
      <div class="rw-tlruler" style="grid-template-columns:${cols}" title="Drag along the ruler to set the loop range">${Array.from({length: total}, (_, b) => `<i data-bar="${b + 1}">${b + 1}</i>`).join('')}
        <div class="rw-loop${L.on ? ' on' : ''}" style="left:${(L.from - 1) / total * 100}%;width:${(L.to - L.from + 1) / total * 100}%"><span class="rw-lh" data-lh="from" role="slider" tabindex="0" aria-label="Loop starts at bar" aria-valuemin="1" aria-valuemax="${total}" aria-valuenow="${L.from}" title="Loop start: drag, or use the arrow keys"></span><span class="rw-lh" data-lh="to" role="slider" tabindex="0" aria-label="Loop ends after bar" aria-valuemin="1" aria-valuemax="${total}" aria-valuenow="${L.to}" title="Loop end: drag, or use the arrow keys"></span></div></div>
      <ol class="rw-track rw-secs" style="grid-template-columns:${cols}" aria-label="The song timeline">${m.map(o => `<li class="rw-sec rw-block${o.i === S.secSel ? ' sel' : ''}" data-sec="${o.i}" style="--c:${esc(o.P.color)};grid-column:span ${o.s.bars}">
          <button type="button" class="rw-secgo" data-act="secgo" title="Pick this section: play from here and edit ${esc(o.P.name)}. Drag to move it."><b>${esc(o.s.label || o.P.name)}</b><small>${esc(o.P.name)} · ${o.s.bars} bar${+o.s.bars === 1 ? '' : 's'}${o.s.bpm ? ` · ${esc(o.s.bpm)} bpm` : ''}</small></button>
          <span class="rw-grip" data-grip aria-hidden="true" title="Drag to stretch or shrink"></span></li>`).join('')}</ol>
      <div class="rw-tlhead" aria-hidden="true"></div></div></div>
    <div class="rw-secedit" data-sec="${sel.i}" role="group" aria-label="Section ${sel.i + 1}"><b>Section ${sel.i + 1}</b>
      <label>Pattern <select data-secpat>${R.patterns.map(p => `<option value="${esc(p.pattern)}"${p.pattern === sel.s.pattern ? ' selected' : ''}>${esc(p.name)}</option>`).join('')}</select></label>
      <label>Label <input type="text" data-seclabel value="${esc(sel.s.label)}" maxlength="24"></label>
      <label title="Optional tempo for this section (40 to 240 bpm; leave blank to follow the song tempo)">Tempo <input type="number" data-secbpm min="40" max="240" step="1" placeholder="${fx('transport', 'bpm')}" value="${esc(sel.s.bpm || '')}" inputmode="numeric"> <small>bpm</small></label>
      <span class="rw-bars">Bars <button type="button" data-act="secless" aria-label="Section ${sel.i + 1}: one bar shorter" title="One bar shorter">−</button><output>${sel.s.bars}</output><button type="button" data-act="secmore" aria-label="Section ${sel.i + 1}: one bar longer" title="One bar longer">+</button></span>
      <button type="button" data-act="secleft" aria-label="Move section ${sel.i + 1} earlier" title="Earlier"${sel.i ? '' : ' disabled'}>← Earlier</button><button type="button" data-act="secright" aria-label="Move section ${sel.i + 1} later" title="Later"${sel.i < m.length - 1 ? '' : ' disabled'}>Later →</button>
      <button type="button" data-act="secdel" aria-label="Remove section ${sel.i + 1}" title="Remove this section">✕ Remove</button>
      <button type="button" data-act="secadd">+ Add ${esc(PAT(S.pattern).name)} at the end</button></div>`;
  paintSongNow();
}
function paintSongNow(){ $$('.rw-sec').forEach(e => { const i = +e.dataset.sec; e.classList.toggle('now', S.playing && S.mode === 'song' && i === S.sec); e.classList.toggle('from', !S.playing && S.mode === 'song' && i === S.from); });
  const h = $('.rw-tlhead'); if (h){ const on = S.playing && S.mode === 'song'; h.style.display = on ? '' : 'none';
    if (on){ const m = songMap(), o = m[S.sec] || m[0], frac = (o.barStart + S.rep + S.step / Math.max(1, +o.P.steps)) / Math.max(1, songBars()); h.style.left = (frac * 100).toFixed(3) + '%'; } } }
// song edits from the timeline
function insertSection(pid, at){ const l = songList(), P = PAT(pid); at = Math.max(0, Math.min(l.length, at)); l.forEach((s, i) => { if (i >= at) s.order = String(i + 2); else s.order = String(i + 1); });
  R.song.push({order: String(at + 1), pattern: pid, bars: String(Math.max(1, Math.ceil(+P.steps / (4 * patDiv(P))))), label: '', bpm: ''}); S.secSel = at; FEEL.play('snap'); say(`Put ${P.name} in the song as section ${at + 1}.`); commit(['song', 'pats']); }
function moveSection(i, to){ const l = songList(); if (to === i || to === i + 1) return false; const [x] = l.splice(i, 1); l.splice(to > i ? to - 1 : to, 0, x); l.forEach((s, k) => { s.order = String(k + 1); }); S.secSel = l.indexOf(x); say(`Moved ${x.label || PAT(x.pattern).name} to section ${S.secSel + 1}.`); commit(['song']); return true; }
function setBars(i, n){ const s = songList()[i]; n = Math.max(1, Math.min(64, Math.round(n))); if (+s.bars === n) return false; s.bars = String(n); commit(['song']); say(`Section ${i + 1} is ${n} bar${n === 1 ? '' : 's'}.`); return true; }
function setLoop(f, t, on){ const total = songBars(); f = Math.max(1, Math.min(total, Math.round(f))); t = Math.max(f, Math.min(total, Math.round(t))); setFx('song', 'from', f); setFx('song', 'to', t); if (on != null) setFx('song', 'loop', on ? 1 : 0); commit(['song']); }
let rowsTab = 'notes';
function toCSV(t){ const q = v => /[",\n]/.test(v) ? '"' + String(v).replace(/"/g, '""') + '"' : String(v); return [COLS[t].join(',')].concat(R[t].map(r => COLS[t].map(c => q(r[c] == null ? '' : r[c])).join(','))).join('\n') + '\n'; }
function parseCSV(text){ const out = []; let row = [], f = '', q = false;
  for (let i = 0; i < text.length; i++){ const ch = text[i];
    if (q){ if (ch === '"'){ if (text[i + 1] === '"'){ f += '"'; i++; } else q = false; } else f += ch; }
    else if (ch === '"') q = true; else if (ch === ','){ row.push(f); f = ''; } else if (ch === '\n' || ch === '\r'){ if (ch === '\r' && text[i + 1] === '\n') i++; row.push(f); f = ''; if (row.length > 1 || row[0] !== '') out.push(row); row = []; } else f += ch; }
  if (f !== '' || row.length){ row.push(f); out.push(row); } return out; }
function renderRows(){
  $('.rw-rows summary').textContent = `The rows: ${Object.keys(COLS).map(t => `${R[t].length} ${t}`).join(', ')}`;
  const t = rowsTab, cols = COLS[t], shown = R[t].slice(0, 400);
  $('.rw-rowsbody').innerHTML = `<p class="rw-hint">This is the song. Every click above writes these rows, and these rows draw everything above. Download a table, change it in any spreadsheet and load it back.</p>
    <div class="rw-tabs" role="tablist">${Object.keys(COLS).map(k => `<button type="button" role="tab" data-act="rowstab" data-t="${k}" aria-selected="${k === t}">${k}.csv <small>${R[k].length}</small></button>`).join('')}</div>
    <div class="rw-rowsops"><a class="rw-btn" data-dl download="${t}.csv" href="data:text/csv;charset=utf-8,${encodeURIComponent(toCSV(t))}">Download ${t}.csv</a>
      <label class="rw-btn">Load ${t}.csv <input type="file" accept=".csv,text/csv" data-load="${t}"></label><button type="button" data-act="reset">Back to the shipped rows</button><span class="rw-loadmsg" role="status"></span></div>
    <div class="rw-table"><table data-table="${t}"><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${shown.map(r => `<tr>${cols.map(c => `<td>${esc(r[c])}</td>`).join('')}</tr>`).join('')}</tbody></table>${R[t].length > shown.length ? `<p class="rw-hint">…and ${R[t].length - shown.length} more in the download.</p>` : ''}</div>`;
}
function renderAll(){ normal(); renderPats(); renderGrid(); renderLane(); renderSong(); renderMixer(); renderRows(); renderHistory(); paintTransport(); }
// after an edit: keep the rows tidy and saved, and redraw what reads them
function commit(parts){ tidy(); record(); save(); apply(A); (parts || ['pats', 'grid', 'lane', 'song', 'mixer']).forEach(p => ({pats: renderPats, grid: renderGrid, lane: renderLane, song: renderSong, mixer: renderMixer})[p]()); renderRows(); renderHistory(); paintTransport(); }

// ------------------------------------------------------------------ edits: each one writes rows
function toggleStep(id, k){ const c = CH(id), ns = notesAt(S.pattern, id, k); S.cur = {ch: id, k};
  if (ns.length){ R.notes = R.notes.filter(n => !ns.includes(n)); say(`${c.name} step ${k + 1}: off.`); }
  else { const pitch = c.kind === 'drum' ? '' : lastPitch[id] || c.root; R.notes.push(Object.assign({pattern: S.pattern, channel: id, step: String(k), pitch}, NEWNOTE)); preview(id, pitch, .8); pop(id, k); say(`${c.name} step ${k + 1}: on${pitch ? ', ' + pitch : ''}.`); }
  commit(['pats', 'grid', 'lane']); }
function placePitch(pitch, k){ S.pc = {pitch, k}; const c = CH(S.sel), ns = notesAt(S.pattern, c.channel, k), same = ns.find(n => n.pitch === pitch);
  if (same) R.notes = R.notes.filter(n => n !== same);
  else { if (c.poly !== '1') R.notes = R.notes.filter(n => !ns.includes(n)); const like = ns[0] || NEWNOTE; R.notes.push({pattern: S.pattern, channel: c.channel, step: String(k), pitch, velocity: like.velocity, semi: like.semi, gate: like.gate, chance: like.chance, ratchet: like.ratchet}); lastPitch[c.channel] = pitch; preview(c.channel, pitch, .8); }
  say(`${c.name} ${pitch} at step ${k + 1}: ${same ? 'removed' : 'placed'}.`); commit(['pats', 'grid', 'lane']); }
let painted = false;
function setStepOn(id, k, on){ const c = CH(id), ns = notesAt(S.pattern, id, k), b = $(`.rw-row[data-ch="${id}"] .rw-step[data-step="${k}"]`);
  if (on && !ns.length){ const pitch = c.kind === 'drum' ? '' : lastPitch[id] || c.root; R.notes.push(Object.assign({pattern: S.pattern, channel: id, step: String(k), pitch}, NEWNOTE)); if (b){ b.setAttribute('aria-pressed', 'true'); b.style.setProperty('--v', .8); } pop(id, k); }
  else if (!on && ns.length){ R.notes = R.notes.filter(n => !ns.includes(n)); if (b) b.setAttribute('aria-pressed', 'false'); } }
function focusStep(){ const n = +PAT(S.pattern).steps; S.cur.k = Math.min(S.cur.k, n - 1); $$('.rw-step[tabindex="0"]').forEach(b => { b.tabIndex = -1; }); const b = $(`.rw-row[data-ch="${S.cur.ch}"] .rw-step[data-step="${S.cur.k}"]`); if (b){ b.tabIndex = 0; b.focus(); } }
// ------------------------------------------------------------------ the row menu: copy, paste, fill, shift, randomize, clear
let CLIP = null, menuFrom = null;
const MENU = [['copy', 'Copy'], ['paste', 'Paste'], ['fill2', 'Fill every 2 steps'], ['fill4', 'Fill every 4 steps'], ['left', 'Shift left'], ['right', 'Shift right'], ['random', 'Randomize (seeded)'], ['clear', 'Clear']];
function openMenu(x, y, id, k, from){ closeMenu(); const c = CH(id); menuFrom = from;
  const m = document.createElement('div'); m.className = 'rw-menu'; m.setAttribute('role', 'menu'); m.setAttribute('aria-label', `${c.name} in ${PAT(S.pattern).name}`); m.dataset.ch = id; m.dataset.step = k; m.style.setProperty('--c', c.color);
  m.innerHTML = `<div class="rw-menuhead" aria-hidden="true"><i></i>${esc(c.name)}${k ? ` · from step ${k + 1}` : ''}</div>` + MENU.map(([a, l]) => `<button type="button" role="menuitem" tabindex="-1" data-m="${a}"${a === 'paste' && !CLIP ? ' aria-disabled="true"' : ''}>${l}</button>`).join('');
  document.body.appendChild(m); const r = m.getBoundingClientRect(); m.style.left = Math.max(4, Math.min(innerWidth - r.width - 4, x)) + 'px'; m.style.top = Math.max(4, Math.min(innerHeight - r.height - 4, y)) + 'px';
  m.querySelector('[data-m]').focus();
  m.addEventListener('click', e => { const b = e.target.closest('[data-m]'); if (!b) return; const a = b.dataset.m; closeMenu(true); rowOp(id, a, k); });
  m.addEventListener('keydown', e => { const items = $$('[data-m]', m), i = items.indexOf(document.activeElement);
    if (e.key === 'Escape' || e.key === 'Tab'){ e.preventDefault(); closeMenu(true); }
    else if (/^Arrow(Down|Up)$/.test(e.key) || e.key === 'Home' || e.key === 'End'){ e.preventDefault(); const j = e.key === 'Home' ? 0 : e.key === 'End' ? items.length - 1 : (i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length; items[j].focus(); }
    else if (e.key === ' '){ e.preventDefault(); document.activeElement.click(); } });
  setTimeout(() => document.addEventListener('pointerdown', outside, true), 0); }
function outside(e){ if (!e.target.closest('.rw-menu')) closeMenu(); }
function closeMenu(refocus){ const m = $('.rw-menu'); document.removeEventListener('pointerdown', outside, true); if (!m) return; m.remove(); if (refocus && menuFrom && menuFrom.isConnected) menuFrom.focus(); }
const PENTA = [0, 3, 5, 7, 10];
function rowOp(id, a, k){ const c = CH(id), P = PAT(S.pattern), n = +P.steps, mine = R.notes.filter(x => x.pattern === S.pattern && x.channel === id), add = (step, o) => R.notes.push(Object.assign({pattern: S.pattern, channel: id, step: String(step), pitch: c.kind === 'drum' ? '' : lastPitch[id] || c.root}, NEWNOTE, o || {}));
  const drop = () => { R.notes = R.notes.filter(x => !mine.includes(x)); };
  if (a === 'copy'){ CLIP = {kind: c.kind, notes: mine.map(x => Object.assign({}, x))}; FEEL.play('snap'); say(`Copied ${c.name}: ${mine.length} note${mine.length === 1 ? '' : 's'}.`); return; }
  if (a === 'paste'){ if (!CLIP) return refuse('Nothing copied yet: right-click a row and choose Copy first.'); drop(); const seen = new Set();
    CLIP.notes.forEach(x => { if (+x.step >= n) return; let pitch = c.kind === 'drum' ? '' : (CLIP.kind === 'drum' ? c.root : x.pitch); const m = midi(pitch); if (pitch && (m < midi(c.low) || m > midi(c.high))) pitch = c.root; const key = x.step + '|' + (c.poly === '1' ? pitch : ''); if (seen.has(key)) return; seen.add(key); R.notes.push(Object.assign({}, x, {pattern: S.pattern, channel: id, pitch})); });
    say(`Pasted ${seen.size} note${seen.size === 1 ? '' : 's'} into ${c.name}.`); }
  else if (a === 'fill2' || a === 'fill4'){ const N = a === 'fill2' ? 2 : 4; drop(); for (let s = k % N; s < n; s += N) add(s); say(`${c.name}: a note every ${N} steps.`); }
  else if (a === 'left' || a === 'right'){ const d = a === 'left' ? -1 : 1; mine.forEach(x => { x.step = String((+x.step + d + n) % n); }); say(`${c.name} shifted ${a}.`); }
  else if (a === 'random'){ drop(); const nonce = H.head, lo = midi(c.low), hi = midi(c.high), root = midi(c.root), opts = [];
    for (let m = lo; m <= hi; m++) if (PENTA.includes(((m - root) % 12 + 12) % 12)) opts.push(m);
    for (let s = 0; s < n; s++){ const r = rnd('rand', nonce, S.pattern, id, s), dens = (c.kind === 'drum' ? .3 : .28) + (s % 4 === 0 ? .25 : 0); if (r >= dens) continue;
      const o = {velocity: fmt(.5 + rnd('rvel', nonce, S.pattern, id, s) * .45)}; if (c.kind !== 'drum'){ const near = opts.filter(m => Math.abs(m - root) <= 12); o.pitch = nameOf(near[Math.floor(rnd('rpit', nonce, S.pattern, id, s) * near.length)]); } add(s, o); }
    say(`${c.name} randomized from seed ${seed()}: ${R.notes.filter(x => x.pattern === S.pattern && x.channel === id).length} notes.`); }
  else if (a === 'clear'){ drop(); say(`Cleared ${c.name}: ${mine.length} note${mine.length === 1 ? '' : 's'} gone.`); }
  commit(['pats', 'grid', 'lane']); }
function pop(id, k){ if (FEEL.calm()) return; requestAnimationFrame(() => { const b = $(`.rw-row[data-ch="${id}"] .rw-step[data-step="${k}"]`); if (b && b.animate){ S.anims++; b.animate([{transform: 'scale(.82)'}, {transform: 'scale(1.08)'}, {transform: 'scale(1)'}], {duration: 220, easing: 'cubic-bezier(.34,1.56,.64,1)'}); } }); }
// the lanes: a step's value for the lane shown (the loudest note's, for a chord), drawn as a bar from the bottom, or from
// the middle for pitch
const laneSpec = k => k === 'gate' ? Object.assign({}, LANES.gate, {hi: Math.max(16, +(PAT(S.pattern) || {steps: 16}).steps)}) : LANES[k];
const snapL = (L, v) => { v = Math.max(L.lo, Math.min(L.hi, Math.round(v / L.step) * L.step)); return +v.toFixed(2); };
const laneVal = (ns, k) => k === 'velocity' ? Math.max(...ns.map(x => +x.velocity)) : +ns[0][k];
const laneShort = (k, v) => k === 'semi' ? (v > 0 ? '+' : '') + v : k === 'chance' ? Math.round(v * 100) : k === 'ratchet' ? '×' + v : k === 'gate' ? v : '';
function barStyle(k, v){ const L = laneSpec(k); if (v == null) return '--v:0;--b:0'; if (L.mid != null){ const u = (v - L.lo) / (L.hi - L.lo); return `--v:${Math.abs(u - .5).toFixed(3)};--b:${Math.min(u, .5).toFixed(3)}`; } return `--v:${(v / L.hi).toFixed(3)};--b:0`; }
function setLane(k, v, lane){ lane = lane || S.lane; const L = laneSpec(lane), ns = notesAt(S.pattern, S.sel, k); if (!ns.length) return false; v = snapL(L, v); ns.forEach(n => { n[lane] = fmt(v); });
  const b = $(`.rw-vb[data-step="${k}"]`); if (b){ b.setAttribute('style', barStyle(lane, lane === 'velocity' ? laneVal(ns, lane) : v)); b.setAttribute('aria-valuenow', v); b.setAttribute('aria-valuetext', L.fmt(v)); const t = b.querySelector('b'); if (t) t.textContent = lane === 'velocity' ? '' : laneShort(lane, v); } return true; }
const setVel = (k, v) => setLane(k, v, 'velocity');
function refuse(msg){ FEEL.play('refuse'); say(msg); const h = $('.rw-pats .rw-hint'); if (h) h.textContent = msg; }
function uid(prefix, taken){ let i = 1; while (taken(prefix + i)) i++; return prefix + i; }
// The header's Export menu: CSV rows, WAV, MIDI and Import, one click from anywhere. Arrow keys, Home and End move
// through it, Escape closes it and gives the focus back to the button. The Edits panel keeps its own copies.
function xmenu(open, refocus){ const m = $('#rw-xmenu'), b = $('[data-act="xmenu"]'); if (!m) return; if (open == null) open = m.hidden;
  m.hidden = !open; b.setAttribute('aria-expanded', String(!!open));
  if (open){ m.style.left = '0px'; const r = m.getBoundingClientRect(); if (r.right > innerWidth - 4) m.style.left = Math.round(innerWidth - 4 - r.right) + 'px'; m.querySelector('[role=menuitem]').focus(); document.addEventListener('pointerdown', xout, true); }
  else { document.removeEventListener('pointerdown', xout, true); if (refocus) b.focus(); } }
function xout(e){ if (!(e.target.closest && e.target.closest('.rw-xwrap'))) xmenu(false); }
// A short note at the foot of the screen, for things said away from where they happened (an import from the header,
// a pattern deleted with its song sections), with an Undo button when the thing can be undone.
let toastT = 0;
function toast(msg, canUndo){ const t = $('.rw-toast'); if (!t) return; clearTimeout(toastT); if (!msg){ t.hidden = true; return; }
  t.firstElementChild.textContent = msg; t.querySelector('[data-toastundo]').hidden = !canUndo; t.hidden = false; toastT = setTimeout(() => { t.hidden = true; }, 7000); }
// Tap tempo: tap on the beat; the tempo is the average of the last four taps (three gaps). A pause of two seconds starts
// over. The tempo follows each tap at once, and is written as one effects row a moment after the last tap.
let taps = [], tapT = 0;
function tap(now){ now = now == null ? performance.now() : now; if (taps.length && (now - taps[taps.length - 1] > 2000 || now < taps[taps.length - 1])) taps = []; taps.push(now); if (taps.length > 4) taps.shift();
  const b = $('[data-act="tap"]');
  if (taps.length < 2){ if (b) b.textContent = 'Tap…'; say('Tap tempo: keep tapping on the beat.'); return null; }
  const gaps = taps.slice(1).map((t, i) => t - taps[i]), bpm = Math.round(Math.max(40, Math.min(240, 60000 / (gaps.reduce((a, g) => a + g, 0) / gaps.length))));
  setFx('transport', 'bpm', bpm); apply(A); paintTransport(); if (b) b.textContent = 'Tap ' + bpm;
  clearTimeout(tapT); tapT = setTimeout(tapDone, 1200); return bpm; }
function tapDone(){ clearTimeout(tapT); const b = $('[data-act="tap"]'); if (b) b.textContent = 'Tap'; taps = []; say(`Tap tempo: ${fx('transport', 'bpm')} bpm.`); commit(['song']); }
// The keyboard shortcuts sheet: the ? button or the ? key opens it; Escape or Close shuts it and the focus goes back.
let keysFrom = null;
function keysSheet(open){ const d = $('.rw-keys'); if (!d) return; if (open){ if (d.open) return; keysFrom = document.activeElement; d.showModal ? d.showModal() : d.setAttribute('open', ''); const c = d.querySelector('[data-keysclose]'); c && c.focus(); }
  else { if (d.close) d.close(); else d.removeAttribute('open'); } }
const PCOL = ['#4b3fd1', '#b8401f', '#2e7a3c', '#93378a', '#22689e', '#9a5a00', '#bd2f63', '#1d7468'];
function act(a, el){
  const row = el.closest('[data-ch]'), id = row && row.dataset.ch, sec = el.closest('[data-sec]'), si = sec ? +sec.dataset.sec : -1, l = songList();
  switch (a){
    case 'play': S.playing ? stop() : start(); return;
    case 'sound': FEEL.setSound(true); paintTransport(); return;
    case 'select': S.sel = id; renderGrid(); renderLane(); const s = CH(id); preview(id, s.kind === 'drum' ? '' : s.root, .7); return;
    case 'mute': case 'solo': { const m = MIX(id); m[a] = m[a] === '1' ? '0' : '1'; say(`${CH(id).name} ${a === 'mute' ? (m.mute === '1' ? 'muted' : 'unmuted') : (m.solo === '1' ? 'soloed' : 'unsoloed')}.`); commit(['grid', 'mixer']); return; }
    case 'chswing': { const c = CH(S.sel); c.swing = c.swing === '0' ? '1' : '0'; say(`${c.name} ${c.swing === '1' ? 'follows the swing' : 'stays straight'}.`); commit(['lane']); const b = $('[data-act="chswing"]'); b && b.focus(); return; }
    case 'reseed': { let v; do { v = 1 + Math.floor(Math.random() * 999999); } while (v === fx('groove', 'seed')); setFx('groove', 'seed', v); say(`Seed ${v}: chance and humanize fall a new way.`); commit([]); return; }
    case 'lane': S.lane = el.dataset.lane; renderLane(); { const b = $(`[data-act="lane"][data-lane="${S.lane}"]`); b && b.focus(); } say(`The bars show ${LANES[S.lane].label.toLowerCase()}.`); return;
    case 'key': preview(S.sel, el.dataset.pitch, .8); lastPitch[S.sel] = el.dataset.pitch; return;
    case 'pat': S.pattern = el.dataset.pat; renderPats(); renderGrid(); renderLane(); renderSong(); say(`Editing ${PAT(S.pattern).name}.`); return;
    case 'patnew': case 'patdup': { const src = PAT(S.pattern), p = uid('p', x => PAT(x)), dup = a === 'patdup';
      R.patterns.push({pattern: p, name: dup ? (src.name + ' copy').slice(0, 24) : 'Pattern ' + (R.patterns.length + 1), steps: dup ? src.steps : '16', color: PCOL[R.patterns.length % PCOL.length], div: dup ? (src.div || '4') : '4'});
      if (dup) R.notes.filter(n => n.pattern === src.pattern).forEach(n => R.notes.push(Object.assign({}, n, {pattern: p})));
      S.pattern = p; FEEL.play('snap'); say(dup ? `Copied ${src.name}.` : 'New empty pattern.'); commit(); return; }
    case 'patclear': { const n = R.notes.filter(x => x.pattern === S.pattern).length; R.notes = R.notes.filter(x => x.pattern !== S.pattern); say(`Cleared ${n} notes from ${PAT(S.pattern).name}.`); commit(); return; }
    case 'patdel': { if (R.patterns.length < 2) return refuse('A song needs at least one pattern, so the last one stays.');
      const gone = S.pattern, name = PAT(gone).name, secs = R.song.filter(s => s.pattern === gone).length; R.patterns = R.patterns.filter(p => p.pattern !== gone); R.notes = R.notes.filter(n => n.pattern !== gone); R.song = R.song.filter(s => s.pattern !== gone);
      if (!R.song.length) R.song.push({order: '1', pattern: R.patterns[0].pattern, bars: '1', label: '', bpm: ''}); S.pattern = R.patterns[0].pattern;
      const with_ = secs ? ` and the ${secs} song section${secs === 1 ? '' : 's'} that used it` : '';
      say(`Deleted ${name}${with_}.`); restart(); commit(); // the edit's label is the short sentence; then say how to get it back
      const msg = `Deleted ${name}${with_}. Undo brings ${secs ? (secs === 1 ? 'both' : 'them all') : 'it'} back.`; say(msg); toast(msg, true); return; }
    case 'secgo': S.from = si; S.secSel = si; S.pattern = l[si].pattern; if (S.mode !== 'song'){ S.mode = 'song'; } if (S.playing) restart(); renderPats(); renderGrid(); renderLane(); renderSong(); paintTransport(); { const b = $(`.rw-block[data-sec="${si}"] .rw-secgo`); b && b.focus(); } say(`Section ${si + 1}, ${PAT(S.pattern).name}: Play starts here.`); return;
    case 'secadd': insertSection(S.pattern, l.length); return;
    case 'secless': case 'secmore': { const n = +l[si].bars + (a === 'secmore' ? 1 : -1); if (n < 1 || n > 64) return refuse(n < 1 ? 'A section is at least one bar; remove it instead.' : 'Sixty-four bars is the longest a section gets.'); setBars(si, n); const b = $(`.rw-secedit [data-act="${a}"]`); b && b.focus(); return; }
    case 'secleft': case 'secright': { const j = si + (a === 'secleft' ? -1 : 2); if (j < 0 || j > l.length) return; moveSection(si, j); const b = $(`.rw-secedit [data-act="${a}"]:not(:disabled)`) || $('.rw-secedit [data-act="secgo"], .rw-secedit select'); b && b.focus(); return; }
    case 'secdel': if (l.length < 2) return refuse('The song needs at least one section.'); R.song = R.song.filter(s => s !== l[si]); if (S.from >= R.song.length) S.from = 0; S.secSel = Math.min(si, R.song.length - 1); tidy(); commit(['song', 'pats']); return;
    case 'looptog': { const L = loopRange(); setLoop(L.from, L.to, !L.on); say(L.on ? 'The song plays all the way through.' : `The song loops bars ${L.from} to ${L.to}.`); if (S.playing && S.mode === 'song') restart(); const b = $('[data-act="looptog"]'); b && b.focus(); return; }
    case 'rowstab': rowsTab = el.dataset.t; renderRows(); const tb = $(`[data-act="rowstab"][data-t="${rowsTab}"]`); tb && tb.focus(); return;
    case 'reset': stop(); R = clone(SHIPPED); if (A){ try { A.C.close(); } catch (e) {} A = null; } say('Back to the rows Groovy shipped with.'); commit(); renderAll(); FEEL.play('done'); return;
    case 'undo': undo(); if (el.hasAttribute('data-toastundo')) toast(''); return;
    case 'redo': redo(); return;
    case 'replay': S.replaying ? (S.replaying = 'stop') : replay(); return;
    case 'xmenu': xmenu(); return;
    case 'tap': tap(); return;
    case 'keys': keysSheet(true); return;
    case 'ximport': { const f = $('[data-ximport]'); f && f.click(); return; }
    case 'xscore': { const f = $('[data-xscore]'); f && f.click(); return; }
    case 'xmxl': { const lost = [], x = window.GROOVY_MXL.write(R, songList(), 'Groovy song', lost); download('groovy-song.musicxml', new Blob([x], {type: 'application/vnd.recordare.musicxml+xml'}));
      const m = `Downloaded the song as MusicXML: ${(x.match(/<score-part /g) || []).length} parts, ${songSteps() ? (x.match(/<measure /g) || []).length / Math.max(1, (x.match(/<score-part /g) || []).length) : 0} measures.${lost.length ? ' Not carried: ' + lost.map(r => `${r.what} (${r.why})`).join('; ') + '.' : ' Everything carried.'}`;
      say(m); if (lost.length) toast(m); return; }
    case 'xcsv': download('groovy-song.csv', new Blob([songCSV()], {type: 'text/csv'})); say('Downloaded the song as CSV rows.'); return;
    case 'xedits': download('groovy-edits.csv', new Blob([editsCSV()], {type: 'text/csv'})); say('Downloaded the edits as CSV rows.'); return;
    case 'xwav': { const was = el.innerHTML; el.disabled = true; el.textContent = 'Rendering…'; wavFile().then(b => { download('groovy-song.wav', b.blob); say(`Rendered the song to a WAV file, ${b.seconds.toFixed(1)} seconds.`); }).finally(() => { el.disabled = false; el.innerHTML = was; }); return; }
    case 'xmidi': { const m = midiFile(); download('groovy-song.mid', new Blob([m.bytes], {type: 'audio/midi'})); say(`Downloaded the song as a MIDI file: ${m.notes} notes on ${m.tracks - 1} tracks.`); return; }
  }
}

// ------------------------------------------------------------------ wiring
function wire(){
  document.addEventListener('click', e => { if (e.target.closest && e.target.closest('[data-skip]')){ e.preventDefault(); focusStep(); return; } }, true);
  document.addEventListener('click', e => { const t = e.target.closest('button,[data-act]'); if (!t || t.closest('#feelctl,#feelmenu')) return;
    if (t.dataset.mode){ if (S.mode !== t.dataset.mode){ S.mode = t.dataset.mode; restart(); paintTransport(); paintSongNow(); say(S.mode === 'song' ? 'Play plays the song.' : 'Play loops the pattern you are editing.'); } return; }
    if (t.classList.contains('rw-step')){ if (painted){ painted = false; return; } return toggleStep(t.closest('[data-ch]').dataset.ch, +t.dataset.step); }
    if (t.classList.contains('rw-pc')) return placePitch(t.dataset.pitch, +t.dataset.step);
    if (t.closest('.rw-xmenu')) xmenu(false, true);
    if (t.dataset.act) act(t.dataset.act, t); });
  document.addEventListener('input', e => { const t = e.target;
    if (t.dataset.mix){ const [id, k] = t.dataset.mix.split('.'); MIX(id)[k] = fmt(+t.value); apply(A); const o = t.nextElementSibling, f = MIXOUT[k]; if (o && f){ o.textContent = f(+t.value); t.setAttribute('aria-valuetext', f(+t.value)); } }
    else if (t.dataset.fx && t.type === 'range'){ const [u, p] = t.dataset.fx.split('.'); setFx(u, p, +t.value); apply(A); paintTransport(); } });
  const rd0 = $('.rw-receipt'); if (rd0) rd0.addEventListener('click', e => { if (e.target === rd0 || e.target.closest('[data-receiptclose]')) rd0.close ? rd0.close() : rd0.removeAttribute('open'); });
  const kd0 = $('.rw-keys'); if (kd0){ kd0.addEventListener('close', () => { if (keysFrom && keysFrom.isConnected) keysFrom.focus(); keysFrom = null; }); kd0.addEventListener('click', e => { if (e.target === kd0 || e.target.closest('[data-keysclose]')) keysSheet(false); }); }
  document.addEventListener('change', e => { const t = e.target;
    if (t.dataset.mix){ commit(['grid']); }
    else if (t.dataset.fx){ const [u, p] = t.dataset.fx.split('.'), b = FXR[u + '.' + p], v = t.value.trim() === '' ? NaN : +t.value;
      if (t.type === 'number' && !(isFinite(v) && v >= b[0] && v <= b[1])){ const was = fx(u, p), what = u === 'transport' ? 'Tempo' : 'Seed', m = `${what} stays at ${was}: type a number from ${b[0]} to ${b[1]}.`;
        t.value = was; t.classList.add('rw-bad'); setTimeout(() => t.classList.remove('rw-bad'), 1200); FEEL.play('refuse'); say(m); toast(m); return; }
      setFx(u, p, v); t.value = fx(u, p); if (t.type === 'number') say(u === 'transport' ? `Tempo: ${fx(u, p)} bpm.` : `Seed ${fx(u, p)}.`); commit(['song']); }
    else if (t.matches('[data-sound]')){ const id = t.closest('[data-ch]').dataset.ch, c = CH(id); c.sound = t.value; commit(['grid', 'lane']); preview(id, c.kind === 'drum' ? '' : c.root, .8); say(`${c.name} plays ${SND(c.sound).name}.`); }
    else if (t.matches('[data-patname]')){ const v = t.value.trim().slice(0, 24); if (v) PAT(S.pattern).name = v; commit(['pats', 'grid', 'song']); }
    else if (t.matches('[data-patsteps]')){ const n = +t.value, P = PAT(S.pattern), drop = R.notes.filter(x => x.pattern === P.pattern && +x.step >= n); P.steps = String(n); R.notes = R.notes.filter(x => !drop.includes(x)); commit(); say(`${P.name} has ${n} steps${drop.length ? `; ${drop.length} notes past the end were removed` : ''}.`); }
    else if (t.matches('[data-patdiv]')){ const d = +t.value, P = PAT(S.pattern); if (DIVS.includes(d)){ P.div = String(d); commit(); say(`${P.name}: ${DIV_LABELS[d]}.`); } }
    else if (t.matches('[data-secpat]')){ songList()[+t.closest('[data-sec]').dataset.sec].pattern = t.value; commit(['song', 'pats']); }
    else if (t.matches('[data-seclabel]')){ songList()[+t.closest('[data-sec]').dataset.sec].label = t.value.trim().slice(0, 24); commit(['song']); }
    else if (t.matches('[data-secbpm]')){ const s = songList()[+t.closest('[data-sec]').dataset.sec], raw = t.value.trim();
      if (raw === ''){ s.bpm = ''; commit(['song']); say(`Section ${s.order} follows the song tempo (${fx('transport', 'bpm')} bpm).`); }
      else { const v = +raw; if (!(isFinite(v) && v >= 40 && v <= 240)){ const m = 'Section tempo must be empty or from 40 to 240 bpm.'; t.value = s.bpm || ''; t.classList.add('rw-bad'); setTimeout(() => t.classList.remove('rw-bad'), 1200); FEEL.play('refuse'); say(m); toast(m); return; }
        s.bpm = String(Math.round(v)); t.value = s.bpm; commit(['song']); say(`Section ${s.order} tempo: ${s.bpm} bpm.`); } }
    else if (t.matches('[data-load]')) load(t.dataset.load, t.files && t.files[0], t);
    else if (t.matches('[data-import],[data-ximport]')) importSong(t.files && t.files[0], t);
    else if (t.matches('[data-xscore]')) importScore(t.files && t.files[0], t); });
  // the Export menu from the keyboard: arrows, Home, End, Space; Escape closes it; ArrowDown on the button opens it
  document.addEventListener('keydown', e => { const t = e.target;
    if (t.matches && t.matches('[data-act="xmenu"]') && e.key === 'ArrowDown'){ e.preventDefault(); xmenu(true); return; }
    const m = t.closest && t.closest('.rw-xmenu'); if (!m) return; const items = $$('[role=menuitem]', m), i = items.indexOf(t);
    if (e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); xmenu(false, true); }
    else if (e.key === 'Tab') xmenu(false);
    else if (/^Arrow(Down|Up)$/.test(e.key) || e.key === 'Home' || e.key === 'End'){ e.preventDefault(); items[e.key === 'Home' ? 0 : e.key === 'End' ? items.length - 1 : (i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length].focus(); }
    else if (e.key === ' '){ e.preventDefault(); t.click(); } }, true);
  // the timeline: drag a pattern in, drag a block to move it, drag its right edge to stretch it, drag the loop range
  let td = null, ghost = null, swallow = false;
  const barW = () => { const tr = $('.rw-track'); return tr ? tr.getBoundingClientRect().width / Math.max(1, songBars()) : 40; };
  const slotAt = x => { const bs = $$('.rw-block'); for (let i = 0; i < bs.length; i++){ const r = bs[i].getBoundingClientRect(); if (x < r.left + r.width / 2) return i; } return bs.length; };
  const overTrack = (x, y) => { const r = $('.rw-tl').getBoundingClientRect(); return x >= r.left - 20 && x <= r.right + 20 && y >= r.top - 30 && y <= r.bottom + 30; };
  const mark = i => { let mk = $('.rw-ins'); if (i == null){ if (mk) mk.remove(); return; } if (!mk){ mk = document.createElement('div'); mk.className = 'rw-ins'; $('.rw-tl').appendChild(mk); }
    const bs = $$('.rw-block'), tl = $('.rw-tl').getBoundingClientRect(), x = i < bs.length ? bs[i].getBoundingClientRect().left : bs[bs.length - 1].getBoundingClientRect().right; mk.style.left = (x - tl.left - 2) + 'px'; };
  const barAt = x => { const r = $('.rw-track').getBoundingClientRect(); return Math.floor((x - r.left) / r.width * songBars()) + 1; };
  document.addEventListener('pointerdown', e => { if (e.button > 0) return; const t = e.target.closest && e.target;
    if (!t || !t.closest('.rw-song')) return;
    const src = t.closest('.rw-src'), grip = t.closest('[data-grip]'), blk = t.closest('.rw-block'), lh = t.closest('[data-lh]'), ruler = t.closest('.rw-tlruler');
    if (grip){ e.preventDefault(); const i = +blk.dataset.sec; td = {type: 'stretch', i, x: e.clientX, bars: +songList()[i].bars, w: barW(), el: blk}; }
    else if (src) td = {type: 'add', pid: src.dataset.src, x: e.clientX, y: e.clientY, moved: false};
    else if (blk) td = {type: 'move', i: +blk.dataset.sec, x: e.clientX, y: e.clientY, moved: false, el: blk};
    else if (lh){ e.preventDefault(); td = {type: 'loop', which: lh.dataset.lh}; }
    else if (ruler){ e.preventDefault(); const b = barAt(e.clientX); td = {type: 'range', b0: b}; const L = loopRange(); setFx('song', 'from', b); setFx('song', 'to', b); paintLoop(); }
    if (td && t.setPointerCapture && td.type !== 'add' && td.type !== 'move') try { t.setPointerCapture(e.pointerId); } catch (er) {} });
  function paintLoop(){ const L = loopRange(), total = songBars(), el = $('.rw-loop'); if (!el) return; el.style.left = (L.from - 1) / total * 100 + '%'; el.style.width = (L.to - L.from + 1) / total * 100 + '%';
    const [a, b] = $$('[data-lh]'); a.setAttribute('aria-valuenow', L.from); b.setAttribute('aria-valuenow', L.to); const tg = $('[data-act="looptog"]'); if (tg) tg.textContent = `⟲ Loop bars ${L.from}–${L.to}`; }
  document.addEventListener('pointermove', e => { if (!td) return;
    if (td.type === 'stretch'){ const n = Math.max(1, Math.min(64, td.bars + Math.round((e.clientX - td.x) / td.w))); td.n = n; td.el.style.gridColumn = 'span ' + n; td.el.querySelector('small').textContent = `${PAT(songList()[td.i].pattern).name} · ${n} bar${n === 1 ? '' : 's'}`; return; }
    if (td.type === 'loop'){ const b = barAt(e.clientX), L = loopRange(); if (td.which === 'from') setFx('song', 'from', Math.max(1, Math.min(L.to, b))); else setFx('song', 'to', Math.max(L.from, Math.min(songBars(), b))); paintLoop(); return; }
    if (td.type === 'range'){ const b = Math.max(1, Math.min(songBars(), barAt(e.clientX))); setFx('song', 'from', Math.min(td.b0, b)); setFx('song', 'to', Math.max(td.b0, b)); paintLoop(); return; }
    if (!td.moved && Math.hypot(e.clientX - td.x, e.clientY - td.y) < 6) return;
    td.moved = true; e.preventDefault();
    if (!ghost){ ghost = document.createElement('div'); ghost.className = 'rw-ghost'; const P = PAT(td.type === 'add' ? td.pid : songList()[td.i].pattern); ghost.textContent = P.name; ghost.style.setProperty('--c', P.color); document.body.appendChild(ghost); if (td.el) td.el.classList.add('dragging'); }
    ghost.style.left = e.clientX + 'px'; ghost.style.top = e.clientY + 'px'; mark(overTrack(e.clientX, e.clientY) ? slotAt(e.clientX) : null); });
  const tend = e => { if (!td) return; const d = td; td = null; mark(null); if (ghost){ ghost.remove(); ghost = null; } if (d.el) d.el.classList.remove('dragging');
    if (d.type === 'stretch'){ if (d.n && d.n !== d.bars) setBars(d.i, d.n); else renderSong(); return; }
    if (d.type === 'loop' || d.type === 'range'){ const L = loopRange(); setLoop(L.from, L.to, d.type === 'range' ? true : null); say(`Loop range: bars ${L.from} to ${L.to}.`); if (S.playing && S.mode === 'song') restart(); return; }
    if (!d.moved){ if (d.type === 'add' && e.type === 'pointerup'){ swallow = true; insertSection(d.pid, songList().length); } return; }
    swallow = true; if (e.type !== 'pointerup' || !overTrack(e.clientX, e.clientY)) return; const at = slotAt(e.clientX);
    if (d.type === 'add') insertSection(d.pid, at); else moveSection(d.i, at); };
  document.addEventListener('pointerup', tend); document.addEventListener('pointercancel', tend);
  document.addEventListener('click', e => { if (swallow){ swallow = false; if (e.target.closest && e.target.closest('.rw-song')){ e.stopPropagation(); e.preventDefault(); } } }, true);
  document.addEventListener('keydown', e => { const h = e.target.closest && e.target.closest('[data-lh]'); if (!h) return; const d = {ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1}[e.key]; if (!d) return; e.preventDefault();
    const L = loopRange(); if (h.dataset.lh === 'from') setLoop(L.from + d, L.to); else setLoop(L.from, L.to + d); const n = $(`[data-lh="${h.dataset.lh}"]`); n && n.focus(); });
  document.addEventListener('toggle', e => { if (e.target.matches && e.target.matches('.rw-history') && e.target.open) renderHistory(); }, true);
  // knobs
  let kd = null;
  document.addEventListener('pointerdown', e => { const el = e.target.closest && e.target.closest('.rw-knob'); if (!el) return; e.preventDefault(); el.focus();
    const K = KNOB[el.dataset.knob.split(':')[2]]; kd = {el, K, y: e.clientY, u: kU(K, +el.getAttribute('aria-valuenow')), v: null}; el.setPointerCapture && el.setPointerCapture(e.pointerId); el.classList.add('turning'); });
  document.addEventListener('pointermove', e => { if (!kd) return; const v = kV(kd.K, kd.u + (kd.y - e.clientY) / (e.shiftKey ? 600 : 160)); if (v !== kd.v){ kd.v = v; knobTurn(kd.el, v, false); } });
  const kend = () => { if (!kd) return; const d = kd; kd = null; d.el.classList.remove('turning'); if (d.v != null) knobTurn(d.el, d.v, true); };
  document.addEventListener('pointerup', kend); document.addEventListener('pointercancel', kend);
  let kt = 0;
  document.addEventListener('keydown', e => { const el = e.target.closest && e.target.closest('.rw-knob'); if (!el) return; const K = KNOB[el.dataset.knob.split(':')[2]], v0 = +el.getAttribute('aria-valuenow'), u0 = kU(K, v0);
    const nu = {ArrowUp: u0 + .02, ArrowRight: u0 + .02, ArrowDown: u0 - .02, ArrowLeft: u0 - .02, PageUp: u0 + .1, PageDown: u0 - .1, Home: 0, End: 1}[e.key]; if (nu == null) return;
    e.preventDefault(); e.stopPropagation(); let v = kV(K, nu); if (v === v0 && /Up|Right|PageUp|End/.test(e.key)) v = Math.min(K.hi, +(v0 + K.step).toFixed(4)); if (v === v0 && /Down|Left|PageDown|Home/.test(e.key)) v = Math.max(K.lo, +(v0 - K.step).toFixed(4));
    knobTurn(el, v, false); clearTimeout(kt); kt = setTimeout(() => knobTurn(el, +el.getAttribute('aria-valuenow'), true), 400); }, true);
  // velocity: drag across the bars like drawing a bar chart; arrows on a focused bar
  let drag = null;
  const velAt = (lane, e) => { const r = lane.getBoundingClientRect(), n = +PAT(S.pattern).steps, k = Math.max(0, Math.min(n - 1, Math.floor((e.clientX - r.left) / r.width * n))), u = 1 - (e.clientY - r.top) / r.height, L = laneSpec(S.lane);
    return {k, v: L.mid != null ? L.lo + u * (L.hi - L.lo) : u * L.hi}; };
  document.addEventListener('pointerdown', e => { const lane = e.target.closest && e.target.closest('.rw-vel'); if (!lane) return; e.preventDefault(); drag = lane; lane.setPointerCapture && lane.setPointerCapture(e.pointerId); const p = velAt(lane, e); setLane(p.k, p.v); });
  document.addEventListener('pointermove', e => { if (!drag) return; const p = velAt(drag, e); setLane(p.k, p.v); });
  const end = () => { if (!drag) return; drag = null; commit(['grid']); }; document.addEventListener('pointerup', end); document.addEventListener('pointercancel', end);
  document.addEventListener('keydown', e => { const t = e.target;
    if ((e.ctrlKey || e.metaKey) && !e.altKey && /^[zy]$/i.test(e.key) && !(t.closest && t.closest('input[type=text],input[type=number],textarea,[contenteditable]'))){ e.preventDefault(); if (S.replaying) return; (e.key.toLowerCase() === 'y' || e.shiftKey) ? redo() : undo(); return; }
    if (t.classList && t.classList.contains('rw-vb') && /^(Arrow(Left|Right)|Home|End)$/.test(e.key)){ e.preventDefault(); const bars = $$('.rw-vb'), i = bars.indexOf(t), j = e.key === 'Home' ? 0 : e.key === 'End' ? bars.length - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + bars.length) % bars.length; S.vb = j; S.vbSet = true; rove(t, bars[j]); return; }
    if (t.classList && t.classList.contains('rw-vb') && /^(Arrow(Up|Down)|Page(Up|Down))$/.test(e.key)){ e.preventDefault(); const k = +t.dataset.step, ns = notesAt(S.pattern, S.sel, k); if (!ns.length) return; const by = {velocity: .05, semi: 1, gate: .25, chance: .05, ratchet: 1}[S.lane] * (/Page/.test(e.key) ? 4 : 1); setLane(k, laneVal(ns, S.lane) + (/Up/.test(e.key) ? by : -by)); commit(['grid']); return; }
    if (t.classList && t.classList.contains('rw-pc') && /^(Arrow(Up|Down|Left|Right)|Home|End)$/.test(e.key)){ e.preventDefault(); const keys = $$('.rw-key'), row = t.closest('.rw-key'), cells = $$('.rw-pc', row), n = cells.length; let ri = keys.indexOf(row), k = +t.dataset.step;
      if (e.key === 'ArrowLeft') k = (k + n - 1) % n; else if (e.key === 'ArrowRight') k = (k + 1) % n; else if (e.key === 'Home') k = 0; else if (e.key === 'End') k = n - 1; else ri = Math.max(0, Math.min(keys.length - 1, ri + (e.key === 'ArrowUp' ? -1 : 1)));
      const to = $$('.rw-pc', keys[ri])[k]; S.pc = {pitch: to.dataset.pitch, k}; rove(t, to); return; }
    if (t.closest && t.closest('#feelctl,#feelmenu,.rw-menu,.rw-xmenu,.rw-keys')) return;
    const typing = t.closest && t.closest('input[type=text],input[type=number],input:not([type]),select,textarea,[contenteditable]');
    // Space plays and stops from anywhere but a text box or a menu (it no longer presses the focused button: Enter does)
    if (e.key === ' ' && !e.ctrlKey && !e.metaKey && !e.altKey && !typing){ e.preventDefault(); if (!S.replaying) S.playing ? stop() : start(); return; }
    if (e.key === '?' && !e.ctrlKey && !e.metaKey && !e.altKey && !typing){ e.preventDefault(); keysSheet(true); return; }
    if ((e.key === 't' || e.key === 'T') && !e.ctrlKey && !e.metaKey && !e.altKey && !typing){ e.preventDefault(); tap(); return; }
    // number keys pick a channel
    if (/^[1-9]$/.test(e.key) && !e.ctrlKey && !e.metaKey && !e.altKey && !typing){ const c = chans()[+e.key - 1]; if (!c) return; e.preventDefault(); const inGrid = t.classList && t.classList.contains('rw-step');
      S.sel = c.channel; S.cur.ch = c.channel; renderGrid(); renderLane(); say(`${c.name}.`); if (inGrid) focusStep(); else { const b = $(`.rw-row[data-ch="${c.channel}"] .rw-name`); b && b.focus(); } return; }
    // arrows move around the grid; Home and End go to the ends of a row; Enter toggles (the button's own click)
    if (t.classList && t.classList.contains('rw-step') && /^(Arrow(Up|Down|Left|Right)|Home|End)$/.test(e.key)){ e.preventDefault(); const L = chans(), n = +PAT(S.pattern).steps; let ci = L.findIndex(c => c.channel === t.closest('[data-ch]').dataset.ch), k = +t.dataset.step;
      if (e.key === 'ArrowLeft') k = (k + n - 1) % n; else if (e.key === 'ArrowRight') k = (k + 1) % n; else if (e.key === 'Home') k = 0; else if (e.key === 'End') k = n - 1; else ci = Math.max(0, Math.min(L.length - 1, ci + (e.key === 'ArrowUp' ? -1 : 1)));
      S.cur = {ch: L[ci].channel, k}; focusStep(); return; }
    if ((e.key === 'ContextMenu' || (e.key === 'F10' && e.shiftKey)) && t.closest && t.closest('.rw-row[data-ch]:not(.rw-rulerrow)')){ e.preventDefault(); const r = t.getBoundingClientRect(); openMenu(r.left + 8, r.bottom, t.closest('[data-ch]').dataset.ch, t.classList.contains('rw-step') ? +t.dataset.step : 0, t); } });
  document.addEventListener('keyup', e => { if (e.key === ' ' && !(e.target.closest && e.target.closest('input,select,textarea,[contenteditable],#feelctl,#feelmenu,.rw-menu,.rw-xmenu,.rw-keys'))) e.preventDefault(); });
  // right-click (or a long press on a touch screen) on a step or a channel opens its row menu
  document.addEventListener('contextmenu', e => { const row = e.target.closest && e.target.closest('.rw-row[data-ch]:not(.rw-rulerrow)'); if (!row || e.target.closest('select')) return; e.preventDefault();
    const st = e.target.closest('.rw-step'); openMenu(e.clientX, e.clientY, row.dataset.ch, st ? +st.dataset.step : 0, st || row.querySelector('.rw-name')); });
  let press = 0;
  document.addEventListener('pointerdown', e => { if (e.pointerType !== 'touch') return; const row = e.target.closest && e.target.closest('.rw-row[data-ch]:not(.rw-rulerrow)'); if (!row) return; const st = e.target.closest('.rw-step'), x = e.clientX, y = e.clientY;
    clearTimeout(press); press = setTimeout(() => { painted = true; openMenu(x, y, row.dataset.ch, st ? +st.dataset.step : 0, st || row.querySelector('.rw-name')); setTimeout(() => { painted = false; }, 700); }, 550); });
  ['pointerup', 'pointercancel', 'pointermove'].forEach(ev => document.addEventListener(ev, e => { if (e.pointerType === 'touch' && (ev !== 'pointermove' || e.movementX * e.movementX + e.movementY * e.movementY > 16)) clearTimeout(press); }));
  // paint: press on a step and drag along the row to set every step you cross the same way (one edit)
  let paint = null;
  document.addEventListener('pointerdown', e => { if (e.button !== 0 || e.pointerType === 'touch') return; const b = e.target.closest && e.target.closest('.rw-step'); if (!b) return;
    const id = b.closest('[data-ch]').dataset.ch, k = +b.dataset.step, on = !notesAt(S.pattern, id, k).length; paint = {id, on, n: 0, seen: new Set()}; paintStep(b); });
  document.addEventListener('pointerover', e => { if (!paint) return; const b = e.target.closest && e.target.closest('.rw-step'); if (b && b.closest('[data-ch]').dataset.ch === paint.id) paintStep(b); });
  document.addEventListener('pointerup', () => { if (!paint) return; const P0 = paint; paint = null; if (P0.n > 1 || (P0.n === 1 && P0.first !== undefined)){ painted = true; const c = CH(P0.id); say(`${c.name}: ${P0.on ? 'painted' : 'cleared'} ${P0.n} step${P0.n === 1 ? '' : 's'}.`); commit(['pats', 'grid', 'lane']); setTimeout(() => { painted = false; }, 0); } else painted = false; });
  function paintStep(b){ const k = +b.dataset.step; if (paint.seen.has(k)) return; paint.seen.add(k); const id = paint.id, c = CH(id), ns = notesAt(S.pattern, id, k); if (!!ns.length === paint.on) return;
    if (paint.seen.size === 1){ paint.first = k; return; } // the first step is left to the click, unless the drag goes on
    if (paint.first !== undefined && paint.first !== null){ setStepOn(id, paint.first, paint.on); paint.n++; paint.first = null; }
    setStepOn(id, k, paint.on); paint.n++; painted = true; }
  // Studio's Sound button decides; Groovy follows it (and wakes or sleeps its own mixer with it)
  const sb = $('#feelsound'); if (sb) new MutationObserver(() => { paintTransport(); if (A){ if (FEEL.sound) A.C.resume(); else A.C.suspend(); } }).observe(sb, {attributes: true, attributeFilter: ['aria-pressed']});
  const q = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)'); if (q && q.addEventListener) q.addEventListener('change', () => meters());
}
function load(t, file, input){ const msg = $('.rw-loadmsg'); if (!file) return;
  const rd = new FileReader(); rd.onload = () => { const rows = parseCSV(String(rd.result)), head = (rows.shift() || []).map(h => h.trim()), opt = OPT_COLS[t] || {}, miss = COLS[t].filter(c => !(c in opt) && !head.includes(c));
    if (miss.length){ msg.textContent = `Not loaded: ${t}.csv needs the column${miss.length > 1 ? 's' : ''} ${miss.join(', ')}.`; FEEL.play('refuse'); input.value = ''; return; }
    const next = Object.assign({}, R, {[t]: rows.map(r => { const o = {}; COLS[t].forEach(c => { const idx = head.indexOf(c); o[c] = idx >= 0 ? (r[idx] || '').trim() : (c in opt ? opt[c] : ''); }); return o; })}), bad = problems(next);
    if (bad.length){ msg.textContent = `Not loaded: ${bad.length} problem${bad.length > 1 ? 's' : ''}. ${bad.slice(0, 3).join('; ')}${bad.length > 3 ? '…' : ''}`; FEEL.play('refuse'); input.value = ''; return; }
    stop(); R = next; if (A){ try { A.C.close(); } catch (e) {} A = null; } say(`Loaded ${t}.csv.`); commit(); renderAll(); $('.rw-loadmsg').textContent = `Loaded ${R[t].length} rows into ${t}.csv.`; FEEL.play('done'); };
  rd.readAsText(file); }

// ------------------------------------------------------------------ balls in motion: one ball per channel, flowing through the beats
// The same reading of the rows as Studio's music toy (semantic-layer/ux/feel/toy.js): FlowCore.visits treats a note as
// "a player is at a place at a time", so each channel is a member, each step of the pattern is a node and step k is day k.
// A channel's ball is always on its way (review fix 2): it leaves each note as the note sounds and flies on an arc to the
// channel's next note, landing as that note sounds. From the last note of the bar it flies on over the bar's end and
// comes in again from the left to the first. Each ball is the channel's colour, lifted brighter, with a highlight, a
// soft shadow and a short trail. A played note lands with a ring and a burst of dots, both sized by how hard it was
// hit; a note that its chance skips gets the ball but no burst. The canvas never takes a click.
// With less motion (the system setting or Studio's Less motion; review fix 3) nothing travels, opens or scales: each
// struck cell shows a dot in its channel's colour that fades out by opacity alone, so the flow is still there to see.
const FC = window.FlowCore;
const Balls = (() => {
  let cv = null, ctx = null, cells = null, V = null, key = '', bursts = [], cues = [];
  const cueMs = () => Math.max(360, stepDur() * 2500), cueR = h => Math.max(6, Math.min(9, h * .26));
  const day = k => new Date(Date.UTC(2000, 0, 1 + k)).toISOString().slice(0, 10);
  const BURST_MS = 560, ring = v => 6 + 10 + 26 * v; // a ring's widest radius for a hit of velocity v
  const LIFT = {}, lift = hex => LIFT[hex] || (LIFT[hex] = (() => { const n = parseInt(hex.slice(1), 16); return 'rgb(' + [n >> 16, n >> 8 & 255, n & 255].map(x => Math.round(x + (255 - x) * .3)).join(',') + ')'; })());
  const ease = u => (1 - Math.cos(Math.PI * u)) / 2;
  function flow(){ const P = PAT(S.pattern), n = +P.steps, k = S.pattern + '|' + n + '|' + R.notes.filter(x => x.pattern === S.pattern).map(x => x.channel + x.step + x.velocity).join(',') + '|' + R.mixer.map(m => m.mute + m.solo).join('');
    if (k === key && V) return V; key = k;
    const nodes = Array.from({length: n}, (_, i) => ({id: 's' + i, label: 'step ' + (i + 1), values: ['s' + i]}));
    const claims = R.notes.filter(x => x.pattern === S.pattern && audible(x.channel)).map((x, i) => ({status: 'note', member_key: x.channel, step: 's' + x.step, svc: day(+x.step), paid: +x.velocity, payer: x.channel, chain: 'n' + String(i).padStart(4, '0')}));
    return (V = FC.visits(claims, nodes, 'step')); }
  // Where a channel's ball is at step phase f: on the hop from the note it last played (from) to its next one (to), u of
  // the way there. wrap says the hop crosses the end of the bar; v is how hard the note it is flying to will be hit.
  function where(id, f){ const n = +PAT(S.pattern).steps, vs = flow().byMember[id]; if (!vs || !vs.length) return null;
    const t0 = FC.t(day(0)), at = vs.map(v => (FC.t(v.start) - t0) / FC.DAY), last = vs.length - 1;
    let i = -1; for (let j = 0; j <= last; j++) if (at[j] <= f) i = j;
    const [a, b, sa, sb, wrap] = i < 0 ? [last, 0, at[last] - n, at[0], true] : i === last ? [last, 0, at[last], at[0] + n, true] : [i, i + 1, at[i], at[i + 1], false];
    const to = vs[b]; return {from: +vs[a].node.slice(1), to: +to.node.slice(1), u: +((f - sa) / (sb - sa)).toFixed(4), wrap, v: to.paid / to.claims}; }
  function layout(){ const g = $('.rw-grid'); if (!g) return null; if (!cv || !cv.isConnected){ cv = document.createElement('canvas'); cv.className = 'rw-balls'; cv.setAttribute('aria-hidden', 'true'); ctx = cv.getContext('2d'); g.appendChild(cv); cells = null; }
    if (!cells){ const gr = g.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; cv.width = Math.round(gr.width * dpr); cv.height = Math.round(gr.height * dpr); cv.style.width = gr.width + 'px'; cv.style.height = gr.height + 'px'; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      cells = {}; $$('.rw-row[data-ch]', g).forEach(r => { cells[r.dataset.ch] = $$('.rw-step', r).map(b => { const q = b.getBoundingClientRect(); return {x: q.left - gr.left + q.width / 2, y: q.top - gr.top + q.height / 2, w: q.width, h: q.height}; }); }); }
    return cells; }
  // a point on the arc from one cell to another, u of the way (eased), higher for a longer hop, up to a little over a cell
  function arc(row, w, u){ const A0 = row[w.from], B0 = row[w.to], span = row.length > 1 ? (row[row.length - 1].x - row[0].x) * row.length / (row.length - 1) : A0.w;
    const bx = B0.x + (w.wrap ? span : 0), d = Math.abs(bx - A0.x), h = Math.min(A0.h * 1.3, 8 + d * .2), e = ease(u);
    return {x: A0.x + (bx - A0.x) * e, y: A0.y + (B0.y - A0.y) * e - Math.sin(Math.PI * u) * h, lift: Math.sin(Math.PI * u), span, left: row[0].x - row[0].w / 2, base: A0.y}; }
  function ball(x, y, r, c, alpha){ ctx.save(); ctx.globalAlpha = alpha;
    if (alpha === 1){ ctx.shadowColor = 'rgba(0,0,0,.34)'; ctx.shadowBlur = 9; ctx.shadowOffsetY = 3; }
    let g = lift(c); if (alpha === 1){ g = ctx.createRadialGradient(x - r * .38, y - r * .42, r * .08, x, y, r); g.addColorStop(0, '#fff'); g.addColorStop(.3, lift(c)); g.addColorStop(1, c); }
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fillStyle = g; ctx.fill(); ctx.restore();
    if (alpha === 1){ ctx.lineWidth = 1.6; ctx.strokeStyle = 'rgba(255,255,255,.92)'; ctx.beginPath(); ctx.arc(x, y, r - .4, 0, Math.PI * 2); ctx.stroke(); ctx.lineWidth = 1; ctx.strokeStyle = 'rgba(20,20,30,.35)'; ctx.beginPath(); ctx.arc(x, y, r + .9, 0, Math.PI * 2); ctx.stroke(); } }
  // less motion: a still dot on each struck cell, fading by opacity only
  function still(){ bursts = []; S.balls = 0; S.flying = 0; const L = layout(); if (!L) return; const now = performance.now(), dur = cueMs();
    ctx.clearRect(0, 0, cv.width, cv.height); cues = cues.filter(q => now - q.t < dur);
    cues.forEach(q => { q.a = +(1 - (now - q.t) / dur).toFixed(3); ctx.globalAlpha = q.a; ctx.beginPath(); ctx.arc(q.x, q.y, q.r, 0, Math.PI * 2); ctx.fillStyle = q.lit; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = '#fff'; ctx.stroke(); ctx.beginPath(); ctx.arc(q.x, q.y, q.r + 1.5, 0, Math.PI * 2); ctx.lineWidth = 1; ctx.strokeStyle = 'rgba(20,20,30,.55)'; ctx.stroke(); });
    ctx.globalAlpha = 1; }
  function frame(){ let drawn = 0, flying = 0, rmax = 0; if (!S.playing || S.step < 0 || !FC){ if (cv && ctx) ctx.clearRect(0, 0, cv.width, cv.height); return; }
    if (FEEL.calm()) return still(); cues = [];
    const L = layout(); if (!L) return; const now = performance.now(), curSd = stepDur(PAT(S.pattern), S.mode === 'song' ? songList()[S.sec] : null), f = S.step + Math.min(.999, (now - (S.stepAt || now)) / (curSd * 1000));
    ctx.clearRect(0, 0, cv.width, cv.height);
    // landings: a ring that opens and fades, a soft flash and a burst of dots, all sized by velocity
    bursts = bursts.filter(b => now - b.t < BURST_MS);
    bursts.forEach(b => { const a = (now - b.t) / BURST_MS, e = 1 - Math.pow(1 - a, 3);
      ctx.globalAlpha = .35 * (1 - a) * (1 - a); ctx.fillStyle = b.lit; ctx.beginPath(); ctx.arc(b.x, b.y, b.r * (1 + .6 * e), 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = (1 - a) * .9; ctx.strokeStyle = b.lit; ctx.lineWidth = 3.5 * (1 - a) + .6; ctx.beginPath(); ctx.arc(b.x, b.y, 6 + e * (ring(b.v) - 6), 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = b.c; for (let i = 0; i < 7; i++){ const an = b.s + i * Math.PI * 2 / 7, d = 6 + e * (14 + 26 * b.v); ctx.beginPath(); ctx.arc(b.x + Math.cos(an) * d, b.y + Math.sin(an) * d * .75, (2.8 * (1 - a) + .6) * (.7 + .6 * b.v), 0, Math.PI * 2); ctx.fill(); } });
    ctx.globalAlpha = 1;
    chans().forEach(c => { const row = L[c.channel], w = row && where(c.channel, f); if (!w || !row[w.from] || !row[w.to]) return;
      const p = arc(row, w, w.u), r = Math.max(9, Math.min(13, row[w.from].h * .38)) * (.85 + .3 * w.v);
      // wrapping over the bar's end: the ball leaves on the right and comes in again on the left, clipped to the steps
      const xs = w.wrap ? [p.x, p.x - p.span].filter(x => x > p.left - r && x < p.left + p.span + r) : [p.x];
      ctx.save(); if (w.wrap){ ctx.beginPath(); ctx.rect(p.left - 2, 0, p.span + 4, cv.height); ctx.clip(); }
      xs.forEach(x0 => { const dx = x0 - p.x;
        ctx.globalAlpha = .18 * (1 - p.lift * .6); ctx.fillStyle = '#000'; ctx.beginPath(); ctx.ellipse(x0, p.base + row[w.from].h * .42, r * (1 - .35 * p.lift), r * .28, 0, 0, Math.PI * 2); ctx.fill(); ctx.globalAlpha = 1;
        for (let k = 4; k >= 1; k--){ const uk = w.u - k * .06; if (uk <= 0) continue; const q = arc(row, w, uk); ball(q.x + dx, q.y, r * (1 - k * .13), c.color, .26 * (1 - k / 5)); }
        ball(x0, p.y, r, c.color, 1); });
      ctx.restore(); drawn++; if (w.u > 0 && w.u < 1 && (w.from !== w.to || w.wrap)) flying++; rmax = Math.max(rmax, r); });
    S.balls = drawn; S.flying = flying; S.ballR = rmax; }
  function land(step, hits){ if (!S.playing) return; const L = layout(); if (!L) return; const now = performance.now();
    if (FEEL.calm()){ hits.forEach(x => { const c = CH(x.channel), p = L[x.channel] && L[x.channel][step]; if (!c || !p) return; cues.push({ch: x.channel, step, x: p.x, y: p.y, r: cueR(p.h), lit: lift(c.color), t: now, a: 1}); S.cues = (S.cues || 0) + 1; }); if (cues.length > 60) cues.splice(0, cues.length - 60); return; }
    hits.forEach(x => { const c = CH(x.channel), row = L[x.channel], p = row && row[step]; if (!c || !p) return; const v = x.hits[0] ? x.hits[0].vel : .5;
      bursts.push({x: p.x, y: p.y, c: c.color, lit: lift(c.color), t: now, v, r: Math.max(9, Math.min(13, p.h * .38)), s: hash(x.channel + step) * 6.28}); S.bubbles = (S.bubbles || 0) + 1; S.lastRing = ring(v); });
    if (bursts.length > 60) bursts.splice(0, bursts.length - 60); }
  window.addEventListener('resize', () => { cells = null; });
  return {frame, land, ring, cues: () => cues.map(q => ({ch: q.ch, step: q.step, t: q.t, x: q.x, y: q.y, r: q.r, a: q.a})), clear(){ bursts = []; cues = []; if (cv && ctx) ctx.clearRect(0, 0, cv.width, cv.height); S.balls = 0; S.flying = 0; }, dirty(){ cells = null; key = ''; }, where};
})();

// ------------------------------------------------------------------ the edits (2.6): every edit is a new row, with the time it was made
// An edit is a group of rows, one per table row it added, changed or took out, each holding the row before and after.
// The song is the edits folded together: the shipped rows arrive as the first edits (the instruments and layout, then
// each pattern's notes, channel by channel), and every click after that adds more. Undo and redo walk the groups;
// "Replay my session" folds them again from empty, one at a time, so you watch the song being rebuilt.
const KEYS = {sounds: ['sound'], channels: ['channel'], tones: ['channel', 'rev'], mixer: ['channel'], effects: ['unit', 'param'], patterns: ['pattern'], notes: ['pattern', 'channel', 'step', 'pitch'], song: ['order']};
const keyOf = (t, r) => KEYS[t].map(c => r[c]).join('|');
const norm = (t, r) => { const o = {}; COLS[t].forEach(c => { o[c] = r[c] == null ? '' : String(r[c]); }); return o; };
const same = (t, a, b) => COLS[t].every(c => String(a[c] == null ? '' : a[c]) === String(b[c] == null ? '' : b[c]));
const EMPTY = () => { const o = {}; for (const t in COLS) o[t] = []; return o; };
function diff(A0, B0){ const ops = []; for (const t in COLS){ const a = new Map(A0[t].map(r => [keyOf(t, r), r])), b = new Map(B0[t].map(r => [keyOf(t, r), r]));
    for (const [k, r] of a) if (!b.has(k)) ops.push({t, k, b: norm(t, r), a: null});
    for (const [k, r] of b){ const o = a.get(k); if (!o) ops.push({t, k, b: null, a: norm(t, r)}); else if (!same(t, o, r)) ops.push({t, k, b: norm(t, o), a: norm(t, r)}); } }
  return ops; }
function applyOps(T, ops, forward){ (forward ? ops : ops.slice().reverse()).forEach(op => { const v = forward ? op.a : op.b, L = T[op.t], i = L.findIndex(r => keyOf(op.t, r) === op.k);
  if (!v){ if (i >= 0) L.splice(i, 1); } else if (i >= 0) L[i] = clone(v); else L.push(clone(v)); }); }
function seedGroups(){ const G = [], add = (label, rows) => G.push({time: 'shipped', label, ops: rows.map(([t, r]) => ({t, k: keyOf(t, r), b: null, a: norm(t, r)}))});
  add('The instruments, sound dials, mixer, effects, patterns and song', ['sounds', 'channels', 'tones', 'mixer', 'effects', 'patterns', 'song'].flatMap(t => SHIPPED[t].map(r => [t, r])));
  SHIPPED.patterns.forEach(p => SHIPPED.channels.forEach(c => { const ns = SHIPPED.notes.filter(n => n.pattern === p.pattern && n.channel === c.channel); if (ns.length) add(`${p.name}: ${c.name}, ${ns.length} note${ns.length === 1 ? '' : 's'}`, ns.map(n => ['notes', n])); }));
  return G; }
const H = {groups: seedGroups(), head: 0, seed: 0};
H.seed = H.head = H.groups.length;
let BASE = null;
function fold(n){ const T = EMPTY(); for (let i = 0; i < n; i++) applyOps(T, H.groups[i].ops, true); return T; }
function boot(){ let saved = null; try { saved = JSON.parse(localStorage.getItem(KEY) || localStorage.getItem('rowdy-rows-2') || 'null'); } catch (e) {}
  if (saved && Array.isArray(saved.groups)){ H.groups = H.groups.slice(0, H.seed).concat(saved.groups); H.head = Math.max(H.seed, Math.min(H.groups.length, H.seed + (+saved.head || 0)));
    R = fold(H.head); tidy(); if (problems(R).length){ H.groups.length = H.seed; H.head = H.seed; R = fold(H.seed); } }
  else R = fold(H.seed);
  tidy(); BASE = clone(R); }
function save(){ try { localStorage.setItem(KEY, JSON.stringify({head: H.head - H.seed, groups: H.groups.slice(H.seed)})); } catch (e) {} }
function describe(ops){ const by = {}; ops.forEach(o => { const k = o.t + (o.a && o.b ? ' changed' : o.a ? ' added' : ' removed'); by[k] = (by[k] || 0) + 1; }); return Object.entries(by).map(([k, n]) => `${n} ${k}`).join(', '); }
function record(){ if (S.replaying || !BASE) return; const ops = diff(BASE, R); if (!ops.length) return;
  const label = lastSaid && performance.now() - lastSaidAt < 2500 ? lastSaid.replace(/\.$/, '') : describe(ops); lastSaid = '';
  H.groups.length = H.head; H.groups.push({time: new Date().toISOString(), label, ops}); H.head++; BASE = clone(R); }
function walk(dir){ const i = dir < 0 ? H.head - 1 : H.head, G = H.groups[i];
  if (dir < 0 && H.head <= H.seed) return refuse('Nothing to undo: these are the rows Groovy shipped with.');
  if (dir > 0 && H.head >= H.groups.length) return refuse('Nothing to redo.');
  for (const k in LIVE) delete LIVE[k]; applyOps(R, G.ops, dir > 0); H.head += dir; tidy(); BASE = clone(R); save(); apply(A); renderAll(); say(`${dir < 0 ? 'Undid' : 'Redid'}: ${G.label}.`); }
const undo = () => walk(-1), redo = () => walk(1);
// Replay: from empty tables, fold the edits one at a time and draw each step. The tables at the end are the song.
async function replay(){ stop(); const n = H.head, wait = Math.max(25, Math.min(220, 7000 / n)); S.replaying = true; document.body.classList.add('rw-replaying'); paintHistoryBar();
  R = EMPTY(); S.replayAt = 0; renderHistory(); say(`Replaying ${n} edits from empty.`);
  for (let i = 0; i < n && S.replaying === true; i++){ applyOps(R, H.groups[i].ops, true); tidy(); S.replayAt = i + 1; if (!problems(R).length) renderAll(); else renderHistory(); await new Promise(r => setTimeout(r, wait)); }
  const cut = S.replaying !== true; if (cut){ R = fold(n); tidy(); }
  S.replaying = false; S.replayAt = 0; document.body.classList.remove('rw-replaying'); BASE = clone(R); renderAll(); say(cut ? 'Replay stopped; the song is back as it was.' : `Replayed ${n} edits: the song is rebuilt.`); return n; }
const hhmmss = t => t === 'shipped' ? 'shipped' : new Date(t).toTimeString().slice(0, 8);
function change(o){ if (!o.b) return '+ ' + COLS[o.t].filter(c => o.a[c] !== '').map(c => `${c} ${o.a[c]}`).join(', '); if (!o.a) return '− removed';
  return COLS[o.t].filter(c => o.a[c] !== o.b[c]).map(c => `${c} ${o.b[c] || '∅'} → ${o.a[c] || '∅'}`).join(', '); }
function paintHistoryBar(){ const u = $('[data-act="undo"]'), r = $('[data-act="redo"]'), p = $('[data-act="replay"]');
  $$('[data-act="undo"]').forEach(b => { b.disabled = H.head <= H.seed || !!S.replaying; }); $$('[data-act="redo"]').forEach(b => { b.disabled = H.head >= H.groups.length || !!S.replaying; });
  if (p) p.textContent = S.replaying ? '■ Stop the replay' : '⟲ Replay my session'; }
function renderHistory(){ const box = $('.rw-history'); if (!box) return;
  let seq = 0; const flat = []; H.groups.forEach((G, gi) => G.ops.forEach((o, j) => flat.push({seq: ++seq, gi, first: j === 0, G, o})));
  const ops = flat.length, mine = H.groups.length - H.seed, undone = H.groups.length - H.head, shown = flat.slice(-160), on = S.replaying ? S.replayAt : H.head;
  $('.rw-history summary').textContent = `Edits: ${H.head - H.seed} of yours${undone ? `, ${undone} undone` : ''} · ${ops} rows in all`;
  box.querySelector('.rw-histbody').innerHTML = `<p class="rw-hint">Every edit is a new row, stamped with the time it was made. The first ${H.seed} are the song as it shipped. Undo and redo walk these rows; Replay rebuilds the song from empty, edit by edit.</p>
    <div class="rw-rowsops"><button type="button" data-act="undo" title="Undo the last edit (Ctrl+Z)">↶ Undo</button><button type="button" data-act="redo" title="Redo (Ctrl+Shift+Z)">↷ Redo</button><button type="button" data-act="replay" title="Rebuild the song from empty, one edit at a time">⟲ Replay my session</button>
      <span class="rw-sp"></span><span class="rw-hint">Export the song:</span><button type="button" data-act="xcsv" title="Every table in one CSV file, which Import reads back">CSV rows</button><button type="button" data-act="xwav" title="The whole song rendered offline to a WAV file">WAV</button><button type="button" data-act="xmidi" title="The whole song as a MIDI file, a track per channel">MIDI</button>
      <label class="rw-btn" title="Load a song CSV exported from Groovy">Import CSV <input type="file" accept=".csv,text/csv" data-import></label><button type="button" data-act="xedits" title="These edit rows as a CSV file">edits.csv</button><span class="rw-importmsg" role="status"></span></div>
    <div class="rw-table rw-edits"><table><thead><tr><th>#</th><th>time</th><th>edit</th><th>table</th><th>row</th><th>change</th></tr></thead><tbody>${flat.length > shown.length ? `<tr><td colspan="6" class="rw-hint">… ${flat.length - shown.length} earlier rows (all of them are in edits.csv)</td></tr>` : ''}${shown.map(x => `<tr class="${x.gi >= on ? 'undone' : ''}${x.gi === on - 1 ? ' last' : ''}${x.first ? ' first' : ''}"><td>${x.seq}</td><td>${x.first ? hhmmss(x.G.time) : ''}</td><td>${x.first ? esc(x.G.label) : ''}</td><td>${x.o.t}</td><td>${esc(x.o.k)}</td><td>${esc(change(x.o))}</td></tr>`).join('')}</tbody></table></div>`;
  paintHistoryBar(); const tb = box.querySelector('.rw-edits'); const last = tb.querySelector('tr.last'); if (last && box.open) tb.scrollTop = last.offsetTop - tb.clientHeight + 40; }
function editsCSV(){ const q = v => /[",\n]/.test(v) ? '"' + String(v).replace(/"/g, '""') + '"' : String(v); let seq = 0; const out = ['seq,edit,time,label,undone,table,key,before,after'];
  H.groups.forEach((G, gi) => G.ops.forEach(o => out.push([++seq, gi + 1, G.time, G.label, gi >= H.head ? 1 : 0, o.t, o.k, o.b ? JSON.stringify(o.b) : '', o.a ? JSON.stringify(o.a) : ''].map(v => q(String(v))).join(',')))); return out.join('\n') + '\n'; }
// The song as one CSV file: a "table" column, then every table's columns; each row fills its own table's columns.
const ALLCOLS = [...new Set(Object.values(COLS).flat())];
function songCSV(){ const q = v => /[",\n]/.test(v) ? '"' + String(v).replace(/"/g, '""') + '"' : String(v);
  return [['table'].concat(ALLCOLS).join(',')].concat(Object.keys(COLS).flatMap(t => R[t].map(r => [t].concat(ALLCOLS.map(c => COLS[t].includes(c) ? q(r[c] == null ? '' : r[c]) : '')).join(',')))).join('\n') + '\n'; }
function parseSong(text){ const rows = parseCSV(text), head = (rows.shift() || []).map(h => h.trim()), ti = head.indexOf('table'); if (ti < 0) return {bad: ['the file has no "table" column, so it is not a Groovy song']};
  const T = EMPTY(), miss = []; for (const t in COLS){ const opt = OPT_COLS[t] || {}; COLS[t].forEach(c => { if (!(c in opt) && !head.includes(c)) miss.push(`${t}.${c}`); }); } if (miss.length) return {bad: [`missing column${miss.length > 1 ? 's' : ''} ${miss.slice(0, 4).join(', ')}`]};
  for (const r of rows){ const t = (r[ti] || '').trim(); if (!COLS[t]) return {bad: [`a row names the table "${t}", which Groovy doesn't have`]}; const o = {}, opt = OPT_COLS[t] || {}; COLS[t].forEach(c => { const idx = head.indexOf(c); o[c] = idx >= 0 ? (r[idx] || '').trim() : (c in opt ? opt[c] : ''); }); T[t].push(o); }
  const bad = problems(T); return bad.length ? {bad} : {T}; }
function importSong(file, input){ const msg = $('.rw-importmsg'); if (!file) return; const rd = new FileReader();
  rd.onload = () => { const r = parseSong(String(rd.result)); input.value = '';
    if (r.bad){ const m = `Not imported: ${r.bad.slice(0, 3).join('; ')}${r.bad.length > 3 ? '…' : ''}`; msg.textContent = m; FEEL.play('refuse'); say(m); toast(m); return; }
    stop(); R = r.T; say(`Imported a song: ${R.notes.length} notes in ${R.patterns.length} patterns.`); commit(); renderAll(); const m = `Imported ${Object.keys(COLS).reduce((a, t) => a + R[t].length, 0)} rows.`; $('.rw-importmsg').textContent = m; toast(m, true); FEEL.play('done'); };
  rd.readAsText(file); }
// Sheet music (MusicXML, .mxl) or a Standard MIDI File, made into rows by musicxml.js and checked by the same rules as
// any song; what doesn't fit is held and listed in the receipt sheet. The whole import is one edit, so Undo takes it back.
async function parseScore(buf, name){ const M = window.GROOVY_MXL; let r;
  try { const magic = String.fromCharCode(...new Uint8Array(buf.slice(0, 4)));
    if (magic === 'MThd') r = M.readMidi(buf, R, name);
    else if (magic.startsWith('PK')) r = M.read(await M.unzipScore(buf), R);
    else r = M.read(new TextDecoder().decode(buf), R);
  } catch (e) { r = {bad: [String(e && e.message || e)]}; }
  if (!r.bad){ const bad = problems(r.T); if (bad.length) r = {bad: bad.map(b => 'the rows it made break a rule: ' + b), T: r.T}; }
  return r; }
async function importScore(file, input){ if (!file) return;
  const r = await parseScore(await file.arrayBuffer(), file.name);
  if (input) input.value = '';
  return takeScore(r, file.name); }
function takeScore(r, name){
  if (!r.bad){ const bad = problems(r.T); if (bad.length) r = {bad}; }
  if (r.bad){ const m = `Not imported: ${r.bad.slice(0, 3).join('; ')}${r.bad.length > 3 ? '…' : ''}`; FEEL.play('refuse'); say(m); toast(m); return r; }
  stop(); R = r.T; S.pattern = R.patterns[0].pattern; S.mode = 'song'; S.from = 0; commit(); renderAll();
  const sum = `${name || r.title}: ${R.channels.length} channels, ${R.patterns.length} patterns from ${r.played} bars${r.bpm ? `, ${Math.round(r.bpm)} bpm` : ''}. ${r.receipt.length ? r.receipt.length + ' thing' + (r.receipt.length > 1 ? 's' : '') + ' held or changed, listed below.' : 'Nothing held.'}`;
  const d = $('.rw-receipt'); if (d){ $('.rw-receipt-sum', d).textContent = sum; const L = $('.rw-receipt-list', d); L.textContent = '';
    if (r.receipt.length){ const tb = document.createElement('table'), hr = tb.insertRow(); ['Bar', 'Part', 'What', 'Why'].forEach(h => { const th = document.createElement('th'); th.textContent = h; hr.appendChild(th); });
      r.receipt.slice(0, 200).forEach(x => { const tr = tb.insertRow(); [x.measure, x.part, x.what, x.why].forEach(v => { tr.insertCell().textContent = v; }); }); L.appendChild(tb);
      if (r.receipt.length > 200){ const p = document.createElement('p'); p.className = 'rw-hint'; p.textContent = `…and ${r.receipt.length - 200} more.`; L.appendChild(p); } }
    if (d.showModal && !d.open) d.showModal(); else d.setAttribute('open', ''); const c = d.querySelector('[data-receiptclose]'); c && c.focus(); }
  say(sum); toast(`Imported ${name || r.title}.`, true); FEEL.play('done'); S.lastImport = r; return r; }
// Inside the Claude artifact viewer a page can't start downloads itself; it asks the viewer's downloads capability
// instead (window.claude.use), which saves CSV but not WAV or MIDI. Everywhere else, a plain link does it.
let DL = null;
try { if (window.claude && typeof window.claude.use === 'function') window.claude.use('downloads').then(d => { DL = d; }, () => {}); } catch (e) {}
document.addEventListener('click', e => { const a = DL && e.target.closest && e.target.closest('a[data-dl]'); if (!a) return; e.preventDefault();
  const h = a.getAttribute('href') || '', i = h.indexOf(','); download(a.getAttribute('download') || 'rows.csv', new Blob([decodeURIComponent(h.slice(i + 1))], {type: 'text/csv'})); }, true);
function download(name, blob){
  if (DL){ DL.save({filename: name, data: blob}).catch(e => { const c = e && e.code, ext = name.split('.').pop();
    say(c === 'declined' ? 'Not saved.' : c === 'rejected_extension' || c === 'extension_not_enabled' ? `This viewer can't save .${ext} files. Open groovy.html from the repository to get the ${ext.toUpperCase()} file; CSV saves here.` : 'This viewer could not save the file.'); }); return; }
  const a = document.createElement('a'), u = URL.createObjectURL(blob); a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000); }
// The whole song as note events, played the way the clock plays it (swing, humanize, chance, ratchets, per-pattern div
// and per-section tempo), for WAV and MIDI.
function score(){ const list = songList(), total = songSteps(), ev = [], tempos = [], meters = [];
  let tSec = 0, beat = 0, lastBpm = null, lastMeter = '';
  for (let g = 0; g < total; g++){
    const pos = songAt(g), sec = list[pos.sec], pid = sec.pattern, P = PAT(pid), dv = patDiv(P), bpm = secBpm(sec), sd = stepDur(P, sec);
    if (pos.step === 0){
      if (lastBpm == null || Math.abs(bpm - lastBpm) > .01){ tempos.push({beat, bpm}); lastBpm = bpm; }
      const n = +P.steps || 16, num = n % dv === 0 ? n / dv : n * 2 / dv, den = n % dv === 0 ? 4 : 8, mk = num + '/' + den;
      if (mk !== lastMeter){ meters.push({beat, num, den}); lastMeter = mk; }
    }
    stepNotes(pid, pos.step, 's' + pos.sec + '.' + pos.rep, sec).forEach(x => x.hits.forEach(h => ev.push({t: Math.max(0, tSec + h.dt), beat: Math.max(0, beat + h.dt / sd / dv), sd, div: dv, bpm, channel: x.channel, pitch: x.pitch, semi: x.semi, vel: h.vel, gate: h.gate})));
    tSec += sd; beat += 1 / dv;
  }
  return {ev, seconds: tSec, sd: stepDur(), tempos, meters}; }
async function wavFile(){ const sc = score(), len = sc.seconds + 2.5, rate = 44100, C = new OfflineAudioContext(2, Math.ceil(len * rate), rate), G = graph(C, true);
  sc.ev.forEach(e => voice(G, e.channel, e.pitch, e.vel, e.t, {semi: e.semi, gate: e.gate, step: e.sd}));
  const b = await C.startRendering(), L = b.getChannelData(0), Rt = b.getChannelData(1); let peak = 0; for (let i = 0; i < L.length; i++) peak = Math.max(peak, Math.abs(L[i]), Math.abs(Rt[i]));
  const k = peak > 0 ? .89 / peak : 1, n = L.length, buf = new ArrayBuffer(44 + n * 4), v = new DataView(buf), str = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  str(0, 'RIFF'); v.setUint32(4, 36 + n * 4, true); str(8, 'WAVE'); str(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 2, true); v.setUint32(24, rate, true); v.setUint32(28, rate * 4, true); v.setUint16(32, 4, true); v.setUint16(34, 16, true); str(36, 'data'); v.setUint32(40, n * 4, true);
  for (let i = 0, o = 44; i < n; i++, o += 4){ v.setInt16(o, Math.max(-32767, Math.min(32767, Math.round(L[i] * k * 32767))), true); v.setInt16(o + 2, Math.max(-32767, Math.min(32767, Math.round(Rt[i] * k * 32767))), true); }
  return {blob: new Blob([buf], {type: 'audio/wav'}), bytes: buf, seconds: len, peak, notes: sc.ev.length}; }
// MIDI: format 1, 96 ticks a quarter (24 a sixteenth, 32 an eighth-triplet, 16 a sextuplet, 12 a 32nd, 8 a 12/beat step).
// Track 1 holds the tempo and meter map; then a track per channel with notes. Drums go to MIDI channel 10 on the General
// MIDI drum notes; melodic channels get their own channel and a General MIDI program.
const GM_DRUM = {kick: 36, snare: 38, clap: 39, hat: 42, ohat: 46, shake: 70}, GM_PROG = {bass: 38, chords: 89, lead: 80};
function midiFile(){ const sc = score(), PPQ = 96, bt = b => Math.max(0, Math.round(b * PPQ)), u32 = n => [n >>> 24 & 255, n >>> 16 & 255, n >>> 8 & 255, n & 255];
  const vlq = n => { const b = [n & 127]; while ((n >>>= 7)) b.unshift((n & 127) | 128); return b; }, txt = s => [...unescape(encodeURIComponent(s))].map(c => c.charCodeAt(0));
  const track = E => { E.sort((a, b) => a.tick - b.tick || a.ord - b.ord); let last = 0; const out = []; E.forEach(e => { out.push(...vlq(e.tick - last), ...e.bytes); last = e.tick; }); out.push(0, 0xFF, 0x2F, 0); return [0x4D, 0x54, 0x72, 0x6B, ...u32(out.length), ...out]; };
  const T0 = [{tick: 0, ord: 0, bytes: [0xFF, 0x03, ...vlq(txt('Groovy').length), ...txt('Groovy')]}];
  (sc.tempos.length ? sc.tempos : [{beat: 0, bpm: fx('transport', 'bpm')}]).forEach(x => { const us = Math.round(60e6 / x.bpm); T0.push({tick: bt(x.beat), ord: 0, bytes: [0xFF, 0x51, 3, us >> 16 & 255, us >> 8 & 255, us & 255]}); });
  (sc.meters.length ? sc.meters : [{beat: 0, num: 4, den: 4}]).forEach(x => { const dd = Math.round(Math.log2(x.den)); T0.push({tick: bt(x.beat), ord: 0, bytes: [0xFF, 0x58, 4, x.num, dd, 24, 8]}); });
  const tracks = [track(T0)];
  let mch = 0, notes = 0;
  chans().forEach(c => { const ev = sc.ev.filter(e => e.channel === c.channel); if (!ev.length) return; const drum = c.kind === 'drum', T = tone(c.channel); let ch = 9; if (!drum){ if (mch === 9) mch++; ch = mch++; } const E = [{tick: 0, ord: 0, bytes: [0xFF, 0x03, ...vlq(txt(c.name).length), ...txt(c.name)]}];
    if (!drum) E.push({tick: 0, ord: 0, bytes: [0xC0 | ch, GM_PROG[c.kind] || 0]});
    ev.forEach(e => { const s = SND(c.sound), key = drum ? (window.GROOVY_MXL ? window.GROOVY_MXL.gmKey(R, c.sound) : (GM_DRUM[s.voice] || 37)) : Math.max(0, Math.min(127, midi(e.pitch) + Math.round(T.tune) + e.semi)), on = bt(e.beat), off = Math.max(on + 1, bt(e.beat + e.gate / e.div)), vel = Math.max(1, Math.min(127, Math.round(e.vel * 127)));
      E.push({tick: on, ord: 2, bytes: [0x90 | ch, key, vel]}, {tick: off, ord: 1, bytes: [0x80 | ch, key, 0]}); notes++; });
    tracks.push(track(E)); });
  const bytes = new Uint8Array([0x4D, 0x54, 0x68, 0x64, 0, 0, 0, 6, 0, 1, tracks.length >> 8, tracks.length & 255, 0, PPQ, ...tracks.flat()]); return {bytes, notes, tracks: tracks.length}; }

function init(){ boot(); renderAll(); wire(); document.body.classList.add('groovy'); }
window.GROOVY = {importScore, takeScore, parseScore, rows: () => R, state: S, ballAt: (id, f) => Balls.where(id, f), ringFor: v => Balls.ring(v), cues: () => Balls.cues(), tap, tapDone, history: H, undo, redo, replay, songCSV, parseSong, editsCSV, wavFile, midiFile, score, fold, tone, stepNotes, hash, writeTone, LIVE, problems, toCSV, parseCSV, advance, swingAt, stepDur, audible, start, stop, audio: () => A, render: renderOffline, voicesUsed: () => [...new Set(R.sounds.map(s => s.voice))]};
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
