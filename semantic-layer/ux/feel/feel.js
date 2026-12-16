// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Feel: the game-feel layer for DERPYBase Studio. It adds what a player expects from a good game and changes no number:
//  - sound: a small set of cues, every one synthesised here with the Web Audio API (no samples, no files, nothing
//    borrowed). Off by default; one button in the header turns it on, and the choice is remembered;
//  - a wave on the Dashboard: when a slicer or a cross-filter changes, a line runs from where you clicked to every tile
//    it reaches, the tile pulses as it lands, and the cells whose text changed flash. A tile the filter can't reach gets
//    a grey line that stops short and its "not filtered" badge nods, so the refusal is felt as well as read;
//  - streams on the Flows tab: light dashes run along a band in the direction members move (on hover, on a pick, and
//    once after each redraw), so a flow chart shows which way it flows;
//  - press, hover, pop-in and focus feedback, a sliding tab marker, a progress strip while the AI builds or a replay
//    runs, and a pulse where a piece snaps in.
// It is an observer: it wraps renderDash, switchTab, pin, runAgent and toast, and reads DASH.plan for what each tile
// did with a filter. Everything it draws is pointer-events:none and aria-hidden. "Less motion" (the header button, or
// the system's reduced-motion setting) removes every moving thing and keeps the still cues.
// Runs after the other modules. On a page without Studio's globals it still gives sound, ripples and the two buttons.
'use strict';
(function(){
if (window.FEEL) return;
const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} }};
const mm = window.matchMedia ? window.matchMedia.bind(window) : null;
const osCalm = () => !!(mm && mm('(prefers-reduced-motion: reduce)').matches);
const FEEL = window.FEEL = {sound: store.get('derpy-sound') === 'on', less: store.get('derpy-motion') === 'less', log: [], t0: performance.now(), busy: 0, volume: (v => v == null || isNaN(+v) ? .12 : Math.max(0, Math.min(1, +v)))(store.get('derpy-volume'))};
FEEL.calm = () => FEEL.less || osCalm();
// ------------------------------------------------------------------ themes are rows
// feel/themes.csv, sound_packs.csv, motion_sets.csv and tricks.csv, embedded by embed.py as window.FEEL_ROWS. A theme
// names a sound pack and a motion set. A sound pack row says which voice a cue plays and how (transpose in semitones,
// gain, decay, wave shape); a motion set row turns one trick on or off. The dashboard has one theme; a tile, or any
// element with data-feel="theme", can have its own. Menu choices over the theme (another pack, a trick on or off) are
// kept beside it and saved in the browser.
const ROWS = window.FEEL_ROWS || {themes: [{theme: 'studio', name: 'Studio', sound_pack: 'mallets', motion_set: 'full', description: ''}], sound_packs: [{pack: 'mallets', cue: '*', voice: '=', transpose: 0, gain: 1, decay: 1, wave: ''}], motion_sets: [], tricks: []};
FEEL.rows = ROWS;
const THEME = {}, PACK = {}, SET = {}; ROWS.themes.forEach(t => { THEME[t.theme] = t; });
ROWS.sound_packs.forEach(r => { (PACK[r.pack] = PACK[r.pack] || {})[r.cue] = {voice: r.voice, k: Math.pow(2, (+r.transpose || 0) / 12), g: r.gain === '' ? 1 : +r.gain, d: r.decay === '' ? 1 : +r.decay, wave: r.wave || ''}; });
ROWS.motion_sets.forEach(r => { (SET[r.set] = SET[r.set] || {})[r.trick] = String(r.on) === '1'; });
const saved = (() => { try { return JSON.parse(store.get('derpy-feel') || '{}') || {}; } catch (e) { return {}; } })();
const ASK = (() => { try { return new URLSearchParams(location.search).get('feel'); } catch (e) { return null; } })();
FEEL.theme = THEME[ASK] ? ASK : THEME[saved.theme] ? saved.theme : ROWS.themes[0].theme; FEEL.pack = PACK[saved.pack] ? saved.pack : null; FEEL.tricks = saved.tricks && typeof saved.tricks === 'object' ? saved.tricks : {};
const save = () => store.set('derpy-feel', JSON.stringify({theme: FEEL.theme, pack: FEEL.pack, tricks: FEEL.tricks}));
// the theme in force at an element: its own or its nearest ancestor's data-feel, else the dashboard's
const host = el => el && el.closest ? el.closest('[data-feel]') : null; // the nearest element that carries its own theme
FEEL.themeAt = el => { const h = host(el), id = h && h.dataset.feel; return THEME[id] ? id : FEEL.theme; };
const own = el => { const h = host(el); return !!(h && THEME[h.dataset.feel]); };
FEEL.packAt = el => own(el) ? THEME[FEEL.themeAt(el)].sound_pack : FEEL.pack || THEME[FEEL.theme].sound_pack;
// whether a trick runs at an element. Less motion wins over everything (mark tones are sound, not motion).
const SOUND_TRICK = {mark_tones: 1, ui_sounds: 1, tile_notes: 1}; // these are sound, not motion
FEEL.on = (trick, el) => { if (!SOUND_TRICK[trick] && FEEL.calm()) return false; const s = SET[THEME[FEEL.themeAt(el)].motion_set] || {};
  if (!own(el) && trick in FEEL.tricks) return !!FEEL.tricks[trick]; return trick in s ? s[trick] : true; };
// a look is dark when its panel is: dark looks get lightened status colours and dark tints (feel/skin.py)
function isDark(look){ const p = ((window.FEEL_ROWS && window.FEEL_ROWS.looks) || []).find(r => r.look === look && r.var === 'f-panel'); if (!p) return false; const h = p.value.replace('#', ''), v = [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2] < .4; }
FEEL.isDark = isDark;
// Varied colours: when the theme has no look of its own (Studio, Quiet), each area of Studio and each chart on a
// dashboard takes a look from surfaces.csv, so the product isn't one off-white everywhere. A theme with a look wins.
const SURF = {}; (ROWS.surfaces || []).forEach(r => { SURF[r.surface] = r.look; });
const TILE_LOOKS = Object.keys(SURF).filter(k => k.startsWith('tile:')).length;
FEEL.varied = store.get('derpy-varied') !== 'off';
const variedNow = () => FEEL.varied && !THEME[FEEL.theme].look;
function surfaceLook(){ if (!variedNow()) return ''; const tab = typeof state !== 'undefined' && state.tab; return SURF['tab:' + tab] || SURF['tab:*'] || ''; }
FEEL.setVaried = function(on){ FEEL.varied = !!on; store.set('derpy-varied', on ? 'on' : 'off'); paintBody(); if (typeof renderDash === 'function') renderDash(); paintCtl(); announce(on ? 'Varied colours on: each area and each chart has its own.' : 'Varied colours off.'); };
function paintBody(){ const b = document.body; if (!b) return; b.classList.toggle('feel-calm', FEEL.calm()); b.dataset.feelTheme = FEEL.theme; const lk = THEME[FEEL.theme].look || surfaceLook(); if (lk) b.dataset.feelLook = lk; else delete b.dataset.feelLook; if (isDark(lk)) b.dataset.feelDark = '1'; else delete b.dataset.feelDark;
  ['tab_slide', 'view_fade', 'pop_in', 'tile_pulse'].forEach(t => b.classList.toggle('feel-no-' + t, !FEEL.on(t, null))); }
FEEL.setTheme = function(id){ if (!THEME[id]) return false; FEEL.theme = id; FEEL.pack = null; FEEL.tricks = {}; save(); clearFx(); paintBody(); tileButtons(); movePill(true); paintCtl(); FEEL.play('done'); announce(`Theme: ${THEME[id].name}. ${THEME[id].description}`); if (FEEL.toyOpen) id === 'musictoy' ? FEEL.toyOpen() : FEEL.toyClose(); return true; };
FEEL.setPack = function(p){ FEEL.pack = PACK[p] && p !== THEME[FEEL.theme].sound_pack ? p : null; save(); paintCtl(); FEEL.play('snap'); };
FEEL.setTrick = function(t, on){ const s = SET[THEME[FEEL.theme].motion_set] || {}; if ((t in s ? s[t] : true) === !!on) delete FEEL.tricks[t]; else FEEL.tricks[t] = !!on; save(); paintBody(); movePill(true); paintCtl(); };
// Every module asks matchMedia whether to animate. With "Less motion" on, that question gets a yes from here too.
if (mm) window.matchMedia = function(q){ const r = mm(q); if (!FEEL.less || !/prefers-reduced-motion:\s*reduce/.test(String(q))) return r;
  return {matches: true, media: r.media, onchange: null, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){}, dispatchEvent(){ return false; }}; };
const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => [...(r || document).querySelectorAll(s)];
const NS = 'http://www.w3.org/2000/svg';
const svgEl = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };

// ------------------------------------------------------------------ sound: every cue is built from oscillators and noise
// A voice is (C, out, t, p): it schedules its nodes on context C into node out at time t. The same voices play live and
// render offline (FEEL.wav), so a recording carries exactly the sounds the page made.
const noiseOf = new WeakMap();
function noise(C){ let b = noiseOf.get(C); if (b) return b; b = C.createBuffer(1, C.sampleRate, C.sampleRate); const d = b.getChannelData(0); let s = 22222;
  for (let i = 0; i < d.length; i++){ s = (s * 16807) % 2147483647; d[i] = s / 1073741823.5 - 1; } noiseOf.set(C, b); return b; }
let MOD = {k: 1, g: 1, d: 1, wave: ''};
function tone(C, out, t, {f, f2, type = 'sine', g = .1, a = .004, d = .12}){
  f *= MOD.k; if (f2) f2 *= MOD.k; g *= MOD.g; d *= MOD.d; type = MOD.wave || type;
  const o = C.createOscillator(), v = C.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + d);
  v.gain.setValueAtTime(.0001, t); v.gain.exponentialRampToValueAtTime(g, t + a); v.gain.exponentialRampToValueAtTime(.0001, t + a + d);
  o.connect(v); v.connect(out); o.start(t); o.stop(t + a + d + .03); }
function hiss(C, out, t, {f = 2000, f2, q = 1.2, g = .05, a = .003, d = .05, kind = 'bandpass'}){
  g *= Math.min(1, MOD.g * 1.6); d *= MOD.d;
  const s = C.createBufferSource(), fl = C.createBiquadFilter(), v = C.createGain(); s.buffer = noise(C); s.loop = true; fl.type = kind; fl.Q.value = q;
  fl.frequency.setValueAtTime(f, t); if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t + a + d);
  v.gain.setValueAtTime(.0001, t); v.gain.exponentialRampToValueAtTime(g, t + a); v.gain.exponentialRampToValueAtTime(.0001, t + a + d);
  s.connect(fl); fl.connect(v); v.connect(out); s.start(t, (t * 7.3) % .9); s.stop(t + a + d + .03); }
// a soft mallet note: the fundamental, a quiet fourth partial that dies fast, and a felt tap
function mallet(C, out, t, f, g = .09, d = .32){ tone(C, out, t, {f, g, a: .014, d}); tone(C, out, t, {f: f * 2, g: g * .07, a: .014, d: d * .4}); }
// A mouth: a buzzy source through two or three vowel formants, with vibrato and a wobble in pitch, so it sounds like
// someone doing the noise themselves. syl = [{v: vowel, f: start pitch, f2: end pitch, d: seconds, c: 1 for a "d/b" onset}].
const VOW = {oo: [310, 870, 2250], ee: [280, 2250, 2900], oh: [500, 900, 2500], ah: [730, 1150, 2500], uh: [600, 1050, 2400], ih: [400, 1900, 2550]};
function vox(C, out, t, syl, g = .2){
  let at = t; g *= MOD.g;
  syl.forEach((s, n) => { const d = s.d * MOD.d, f = s.f * MOD.k, f2 = (s.f2 || s.f) * MOD.k, o = C.createOscillator(), lfo = C.createOscillator(), lg = C.createGain(), env = C.createGain(), K = s.s || 1, V = VOW[s.v].map(x => x * K), V2 = VOW[s.v2 || s.v].map(x => x * K);
    o.type = 'sawtooth'; o.frequency.setValueAtTime(f * (1 + ((n * 37) % 7 - 3) * .006), at); o.frequency.exponentialRampToValueAtTime(f2, at + d * (s.v2 ? .55 : 1)); if (s.f3) o.frequency.exponentialRampToValueAtTime(s.f3 * MOD.k, at + d);
    lfo.frequency.value = 5.5 + n; lg.gain.value = f * .018; lfo.connect(lg); lg.connect(o.frequency);
    env.gain.setValueAtTime(.0001, at); env.gain.exponentialRampToValueAtTime(g, at + (s.c ? .012 : .05)); env.gain.setValueAtTime(g, at + d * .7); env.gain.exponentialRampToValueAtTime(.0001, at + d);
    V.forEach((fq, i) => { const b = C.createBiquadFilter(), bg = C.createGain(); b.type = 'bandpass'; b.Q.value = i ? 9 : 5; b.frequency.setValueAtTime(fq, at);
      if (s.v2){ b.frequency.linearRampToValueAtTime(V2[i], at + d * .45); if (s.v3) b.frequency.linearRampToValueAtTime(VOW[s.v3][i] * K, at + d * .95); }
      bg.gain.value = [1, .55, .22][i]; o.connect(b); b.connect(bg); bg.connect(env); });
    env.connect(out); o.start(at); lfo.start(at); o.stop(at + d + .03); lfo.stop(at + d + .03);
    if (s.c){ const k = MOD; MOD = {k: 1, g: 1, d: 1, wave: ''}; hiss(C, out, at, {f: s.c === 'b' ? 500 : 2400, g: .05 * k.g, d: .012, kind: s.c === 'b' ? 'lowpass' : 'bandpass'}); MOD = k; }
    if (s.n){ const k = MOD; MOD = {k: 1, g: 1, d: 1, wave: ''}; hiss(C, out, at, {f: s.n[0], g: s.n[2] * k.g, d: s.n[1], q: 1.4}); MOD = k; } // p, z, h, wh: breath or buzz at the start
    at += d + (s.gap || 0); });
}
const G = 1.32;
const SCALE = [523.25, 587.33, 659.25, 783.99, 880, 1046.5, 1174.66, 1318.51]; // C major pentatonic from C5: any two of them sit well together
const VOICES = {
  tap:    (C, o, t) => { hiss(C, o, t, {f: 3200, g: .035, d: .014}); tone(C, o, t, {f: 1500, f2: 1100, g: .03, d: .03}); },
  tick:   (C, o, t) => { hiss(C, o, t, {f: 4200, g: .02, d: .008}); },
  tab:    (C, o, t) => { tone(C, o, t, {f: 587.33, g: .05, d: .07}); tone(C, o, t + .055, {f: 880, g: .05, d: .1}); },
  open:   (C, o, t) => { tone(C, o, t, {f: 520, f2: 780, g: .04, d: .06}); },
  close:  (C, o, t) => { tone(C, o, t, {f: 740, f2: 500, g: .032, d: .06}); },
  toggle: (C, o, t, p) => { tone(C, o, t, {f: p && p.on === false ? 660 : 880, type: 'triangle', g: .05, d: .06}); hiss(C, o, t, {f: 3000, g: .02, d: .01}); },
  snap:   (C, o, t) => { hiss(C, o, t, {f: 2600, q: 2, g: .07, d: .016}); tone(C, o, t + .004, {f: 1318.5, f2: 659.25, type: 'triangle', g: .085, d: .09}); tone(C, o, t + .004, {f: 329.63, g: .05, d: .07}); },
  unsnap: (C, o, t) => { tone(C, o, t, {f: 659.25, f2: 392, type: 'triangle', g: .05, d: .09}); hiss(C, o, t, {f: 1800, g: .025, d: .02}); },
  refuse: (C, o, t) => { for (const k of [0, .085]){ tone(C, o, t + k, {f: 185, f2: 120, g: .11, d: .09}); hiss(C, o, t + k, {f: 420, q: .8, g: .04, d: .03, kind: 'lowpass'}); } },
  bonk:   (C, o, t) => { tone(C, o, t, {f: 220, f2: 150, g: .07, d: .08}); hiss(C, o, t, {f: 500, g: .025, d: .02, kind: 'lowpass'}); },
  wave:   (C, o, t) => { hiss(C, o, t, {f: 500, f2: 2600, q: 1.6, g: .035, a: .05, d: .24}); tone(C, o, t, {f: 392, g: .05, d: .12}); },
  mark:   (C, o, t, p) => mallet(C, o, t, SCALE[Math.max(0, Math.min(SCALE.length - 1, (p && p.i) || 0))], .05, .16),
  // more recipes for the packs (sound_packs.csv picks which cue uses which)
  blip:   (C, o, t, p) => { const f = p && p.i != null ? SCALE[Math.max(0, Math.min(7, p.i))] : 660; tone(C, o, t, {f, f2: f * 1.5, type: 'square', g: .05, d: .07}); },
  ping:   (C, o, t, p) => { const f = p && p.i != null ? SCALE[Math.max(0, Math.min(7, p.i))] : 880; tone(C, o, t, {f, g: .07, a: .002, d: .5}); tone(C, o, t, {f: f * 1.006, g: .05, a: .002, d: .6}); tone(C, o, t, {f: f * 2.76, g: .012, d: .15}); },
  boop:   (C, o, t, p) => { const f = (p && p.i != null ? SCALE[Math.max(0, Math.min(7, p.i))] : 523.25) * .75; tone(C, o, t, {f: f * 1.25, f2: f, g: .13, a: .012, d: .16}); },
  squelch:(C, o, t, p) => { const f = (p && p.i != null ? SCALE[Math.max(0, Math.min(7, p.i))] : 440) * .5; tone(C, o, t, {f: f * .8, f2: f * 1.3, g: .1, a: .02, d: .09}); tone(C, o, t + .07, {f: f * 1.3, f2: f * .9, g: .07, a: .01, d: .1}); hiss(C, o, t, {f: 700, f2: 300, q: 3, g: .05, a: .02, d: .12}); },
  // the mouth pack: an AI derpily doing console noises itself
  bip:    (C, o, t) => vox(C, o, t, [{v: 'ih', f: 420, f2: 470, d: .07, c: 'b'}], .16),
  doo:    (C, o, t, p) => { const f = (p && p.i != null ? SCALE[Math.max(0, Math.min(7, p.i))] : 587.33) * .5; vox(C, o, t, [{v: 'oo', f, f2: f * 1.04, d: .16, c: 'd'}], .2); },
  doobly: (C, o, t) => vox(C, o, t, [{v: 'oo', f: 262, d: .11, c: 'd'}, {v: 'uh', v2: 'ee', f: 330, f2: 392, d: .12, c: 'b'}, {v: 'oo', f: 311, f2: 250, d: .2, c: 'd'}], .2),
  woo:    (C, o, t) => vox(C, o, t, [{v: 'oo', v2: 'ee', v3: 'oo', f: 196, f2: 590, f3: 240, d: .85}], .19),
  nuhuh:  (C, o, t) => vox(C, o, t, [{v: 'uh', f: 185, f2: 175, d: .13, c: 'd', gap: .05}, {v: 'uh', f: 150, f2: 120, d: .2, c: 'd'}], .2),
  // 8-bit: a small voice doing every noise itself, like a child playing spaceships. G is her formant scale; all of it is synthesis.
  pew:    (C, o, t) => vox(C, o, t, [{v: 'ee', v2: 'oo', f: 980, f2: 420, d: .17, s: G, n: [3500, .02, .07]}], .17),
  zoom:   (C, o, t) => vox(C, o, t, [{v: 'oo', f: 330, f2: 700, d: .3, s: G, n: [5200, .12, .045]}, {v: 'oo', f: 700, f2: 650, d: .09, s: 1}], .17),
  vwoo:   (C, o, t) => vox(C, o, t, [{v: 'oo', v2: 'oh', v3: 'oo', f: 300, f2: 620, f3: 340, d: .32, s: G}], .17),
  whee:   (C, o, t) => vox(C, o, t, [{v: 'ee', f: 520, f2: 1050, d: .3, s: G, n: [2200, .07, .05]}], .36),
  yay:    (C, o, t) => vox(C, o, t, [{v: 'ee', v2: 'ah', f: 620, f2: 760, d: .2, s: G}, {v: 'ah', v2: 'ee', f: 760, f2: 600, d: .16, s: G}], .16),
  uhoh:   (C, o, t) => vox(C, o, t, [{v: 'uh', f: 560, d: .12, s: G, gap: .06}, {v: 'oh', f: 420, f2: 400, d: .2, s: G}], .3),
  nope:   (C, o, t) => vox(C, o, t, [{v: 'oh', f: 520, f2: 360, d: .15, s: G, c: 'd'}], .3),
  tada:   (C, o, t) => vox(C, o, t, [{v: 'ah', f: 560, d: .07, s: G, c: 'd', gap: .02}, {v: 'ah', f: 840, f2: 860, d: .24, s: G, c: 'd'}], .17),
  bing:   (C, o, t) => vox(C, o, t, [{v: 'ih', f: 880, f2: 900, d: .14, s: G, c: 'b'}], .34),
  pip:    (C, o, t) => vox(C, o, t, [{v: 'ih', f: 760, f2: 820, d: .05, s: G, c: 'b'}], .24),
  boing:  (C, o, t) => vox(C, o, t, [{v: 'oh', v2: 'ih', f: 300, f2: 700, d: .2, s: G, c: 'b'}], .16),
  hehe:   (C, o, t) => vox(C, o, t, [820, 740, 660].map((f, i) => ({v: 'ih', f, d: i === 2 ? .08 : .06, s: G, n: [2200, .03, .035], gap: .03})), .3),
  la:     (C, o, t, p) => { const f = SCALE[Math.max(0, Math.min(7, (p && p.i) || 0))] * .75; vox(C, o, t, [{v: 'ah', f, f2: f * 1.02, d: .13, s: G, c: 'd'}], .22); },
  // clicks only, a rustle of leaves, and the music toy's bells
  clk:    (C, o, t, p) => { const f = 900 + ((p && p.i) || 0) * 140; hiss(C, o, t, {f: 3000, g: .09, d: .014}); tone(C, o, t, {f, f2: f * .7, g: .08, d: .03}); },
  clack:  (C, o, t) => { for (const [k, f] of [[0, 760], [.075, 560]]){ hiss(C, o, t + k, {f: 2200, g: .09, d: .016}); tone(C, o, t + k, {f, f2: f * .7, g: .09, d: .035}); } },
  swish:  (C, o, t, p) => hiss(C, o, t, {f: 600, f2: 1800 + ((p && p.i) || 0) * 320, q: 1.1, g: .2, a: .03, d: .16}),
  bell:   (C, o, t, p) => { const f = SCALE[Math.max(0, Math.min(7, (p && p.i) || 0))]; tone(C, o, t, {f, g: .075, a: .006, d: .5}); tone(C, o, t, {f: f * 2, g: .028, a: .006, d: .3}); tone(C, o, t, {f: f * 3.01, g: .012, a: .004, d: .15}); },
  jingle: (C, o, t, p) => { const n = Math.max(2, Math.min(7, (p && p.n) || 3)); for (let k = 0; k < n; k++) VOICES.bell(C, o, t + k * .075, {i: (k * 2 + ((p && p.i) || 0)) % 8}); hiss(C, o, t, {f: 7000, g: .012, d: .05 + n * .03}); },
  // the music toy's pads: a drum kit, a plucked bass and a chime, each at the pitch its pad row gives
  kick:   (C, o, t, p) => { const f = (p && p.f) || 52; tone(C, o, t, {f: f * 2.6, f2: f, g: .5, a: .003, d: .2}); },
  snare:  (C, o, t, p) => { const f = (p && p.f) || 190; hiss(C, o, t, {f: 1700, q: .7, g: .22, a: .002, d: .11}); tone(C, o, t, {f, f2: f * .75, g: .14, a: .002, d: .08}); },
  clap:   (C, o, t, p) => { for (const k of [0, .012, .026]) hiss(C, o, t + k, {f: (p && p.f) || 1100, q: 1.4, g: .2, a: .001, d: k === .026 ? .09 : .012}); },
  hat:    (C, o, t, p) => hiss(C, o, t, {f: (p && p.f) || 3200, q: 1.1, g: .3, a: .001, d: .03}),
  ohat:   (C, o, t, p) => hiss(C, o, t, {f: (p && p.f) || 3000, q: .9, g: .26, a: .002, d: .2}),
  shake:  (C, o, t, p) => hiss(C, o, t, {f: (p && p.f) || 2400, q: 1.2, g: .2, a: .012, d: .05}),
  pluck:  (C, o, t, p) => { const f = (p && p.f) || 110; tone(C, o, t, {f, type: 'triangle', g: .3, a: .006, d: .26}); tone(C, o, t, {f: f * 2, g: .06, a: .006, d: .12}); },
  chime:  (C, o, t, p) => { const f = (p && p.f) || 523.25; tone(C, o, t, {f, g: .2, a: .008, d: .5}); tone(C, o, t, {f: f * 2, g: .05, a: .008, d: .28}); },
  note:   (C, o, t, p) => mallet(C, o, t, SCALE[Math.max(0, Math.min(SCALE.length - 1, (p && p.i) || 0))]),
  clear:  (C, o, t) => { mallet(C, o, t, 880, .06, .22); mallet(C, o, t + .08, 659.25, .06, .26); },
  pin:    (C, o, t) => { tone(C, o, t, {f: 1318.5, g: .06, d: .5}); tone(C, o, t + .03, {f: 1975.5, g: .035, d: .6}); hiss(C, o, t, {f: 5000, g: .02, d: .02}); },
  done:   (C, o, t) => { [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => mallet(C, o, t + i * .07, f, .07, .34)); },
  start:  (C, o, t) => { mallet(C, o, t, 392, .06, .2); mallet(C, o, t + .09, 523.25, .06, .26); },
  morph:  (C, o, t) => { hiss(C, o, t, {f: 300, f2: 1800, q: 1.2, g: .03, a: .08, d: .34}); mallet(C, o, t + .3, 783.99, .06, .3); },
  drop:   (C, o, t) => { tone(C, o, t, {f: 300, f2: 190, g: .09, d: .07}); hiss(C, o, t, {f: 900, g: .03, d: .02, kind: 'lowpass'}); },
};
FEEL.voices = Object.keys(VOICES);
// Every sound goes through one soft low-pass (the mute felt on a piano), then the volume, then a limiter.
const MUTE_HZ = 1900;
function master(C){ const g = C.createGain(), c = C.createDynamicsCompressor(), lp = C.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = MUTE_HZ; lp.Q.value = .5; g.gain.value = FEEL.volume * 2.2; c.threshold.value = -16; c.ratio.value = 4; c.attack.value = .003; c.release.value = .12; lp.connect(g); g.connect(c); c.connect(C.destination); g.input = lp; return g; }
let AC = null, OUT = null, lastAt = 0;
// What a cue plays in a pack: its own row, else the pack's * row. voice "=" is the cue's own voice, "none" is silence.
function cueOf(pack, name){ const P = PACK[pack] || {}, r = P[name] || P['*'] || {voice: '=', k: 1, g: 1, d: 1, wave: ''}; const v = r.voice === '=' ? name : r.voice, lv = P.level ? P.level.g : 1; return VOICES[v] ? {v, m: lv === 1 ? r : Object.assign({}, r, {g: r.g * lv})} : null; }
FEEL.cueOf = cueOf;
function voice(C, out, t, e){ MOD = e.m; try { VOICES[e.v](C, out, t, e.p || {}); } finally { MOD = {k: 1, g: 1, d: 1, wave: ''}; } }
// p.el (optional) is the element the cue is about: its theme decides the pack. p.delay is seconds from now.
// A caption per sound, as games do: a short line at the bottom left says what the cue was (cues.csv). Captions have
// their own switch, so they also work with the sound off.
const CAP = {}; (ROWS.cues || []).forEach(r => { CAP[r.cue] = r.caption; });
FEEL.captions = store.get('derpy-captions') === 'on';
let capT = 0;
function caption(name){ const t = CAP[name]; if (!FEEL.captions || !t) return; let c = document.getElementById('feelcap'); if (!c){ c = document.createElement('div'); c.id = 'feelcap'; c.setAttribute('aria-hidden', 'true'); document.body.appendChild(c); }
  c.textContent = '♪ ' + t; c.classList.add('on'); clearTimeout(capT); capT = setTimeout(() => c.classList.remove('on'), 1500); FEEL.lastCaption = t; }
const UI_CUE = {tap: 1, tick: 1, tab: 1, open: 1, close: 1, toggle: 1};
FEEL.play = function(name, p){
  if (UI_CUE[name] && !(p && p.force) && !FEEL.on('ui_sounds', p && p.el)) return false;
  const late = p && p.delay; if (!late) caption(name); else if (FEEL.captions && CAP[name] && name !== 'note') setTimeout(() => caption(name), late * 1000);
  if (!FEEL.sound) return false;
  const c = cueOf(FEEL.packAt(p && p.el), name); lastAt = performance.now(); if (!c) return false;
  const at = (p && p.delay) || 0, q = Object.assign({}, p); delete q.el; delete q.delay;
  const e = {t: (lastAt - FEEL.t0) / 1000 + at, name, v: c.v, m: {k: c.m.k, g: c.m.g, d: c.m.d, wave: c.m.wave}, p: q};
  FEEL.log.push(e); if (FEEL.log.length > 5000) FEEL.log.shift();
  try { if (!AC){ AC = new (window.AudioContext || window.webkitAudioContext)(); OUT = master(AC); }
    if (AC.state === 'suspended') AC.resume();
    voice(AC, OUT.input, AC.currentTime + .005 + at, e); } catch (err) {}
  return true;
};
// One note of an instrument, outside the cue packs (the music toy's pads). v is a voice, p.f its pitch in Hz, g its level.
FEEL.note = function(v, p, g, delay, name){
  if (!FEEL.sound || !VOICES[v]) return false;
  const e = {t: FEEL.now() + (delay || 0), name: name || 'pad', v, m: {k: 1, g: g == null ? 1 : g, d: 1, wave: ''}, p: p || {}};
  FEEL.log.push(e); if (FEEL.log.length > 5000) FEEL.log.shift();
  try { if (!AC){ AC = new (window.AudioContext || window.webkitAudioContext)(); OUT = master(AC); }
    if (AC.state === 'suspended') AC.resume();
    voice(AC, OUT.input, AC.currentTime + .005 + (delay || 0), e); } catch (err) {}
  return true;
};
// The log as a WAV file (16-bit stereo, 48 kHz), rendered offline with the voices above. from/to are seconds on the log's clock.
FEEL.wav = async function(from, to){
  const sr = 48000, len = Math.max(1, Math.ceil((to - from) * sr)), C = new OfflineAudioContext(2, len, sr), out = master(C);
  FEEL.log.filter(e => e.t >= from - .01 && e.t < to).forEach(e => voice(C, out.input, Math.max(0, e.t - from), e));
  const buf = await C.startRendering(), L = buf.getChannelData(0), R = buf.getChannelData(1), dv = new DataView(new ArrayBuffer(44 + len * 4));
  const w = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
  w(0, 'RIFF'); dv.setUint32(4, 36 + len * 4, true); w(8, 'WAVEfmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 2, true); dv.setUint32(24, sr, true); dv.setUint32(28, sr * 4, true); dv.setUint16(32, 4, true); dv.setUint16(34, 16, true); w(36, 'data'); dv.setUint32(40, len * 4, true);
  for (let i = 0; i < len; i++){ dv.setInt16(44 + i * 4, Math.max(-1, Math.min(1, L[i])) * 32767, true); dv.setInt16(46 + i * 4, Math.max(-1, Math.min(1, R[i])) * 32767, true); }
  let s = ''; const u = new Uint8Array(dv.buffer); for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s);
};
FEEL.now = () => (performance.now() - FEEL.t0) / 1000;

// ------------------------------------------------------------------ the header: a sound button and the Feel menu
const escH = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
function setSound(on){ FEEL.sound = !!on; store.set('derpy-sound', on ? 'on' : 'off'); store.set('derpy-snap-sound', on ? 'on' : 'off'); if (window.SNAP) window.SNAP.sound = !!on; paintCtl(); if (on) FEEL.play('toggle', {on: true, force: true}); announce(on ? 'Sound on.' : 'Sound off.'); }
function setLess(on){ FEEL.less = !!on; store.set('derpy-motion', on ? 'less' : 'full'); paintBody(); paintCtl(); movePill(true); if (on) clearFx(); FEEL.play('toggle', {on: !on}); announce(on ? 'Less motion: lines, pulses and slides are off.' : 'Full motion.'); }
FEEL.setSound = setSound; FEEL.setLess = setLess;
const LOOK = {}; (ROWS.looks || []).forEach(r => { (LOOK[r.look] = LOOK[r.look] || {})[r.var] = r.value; });
FEEL.looks = LOOK;
function swatch(t){ const l = LOOK[t.look] || {'f-bg': '#f6f5f2', 'f-panel': '#ffffff', 'f-accent': '#4b3fd1', 'f-ink': '#1c1c21'}; return `<span class="feel-sw" aria-hidden="true">${['f-bg', 'f-panel', 'f-accent', 'f-ink'].map(k => `<i style="background:${escH(l[k])}"></i>`).join('')}</span>`; }
function menuHTML(){
  const T = THEME[FEEL.theme], pack = FEEL.pack || T.sound_pack, os = osCalm(), set = SET[T.motion_set] || {};
  const th = t => `<label class="feel-th${t.theme === FEEL.theme ? ' on' : ''}"><input type="radio" name="feeltheme" value="${escH(t.theme)}"${t.theme === FEEL.theme ? ' checked' : ''}><span><b>${swatch(t)}${escH(t.name)}</b><small>${escH(t.description)}</small></span></label>`;
  const fun = ROWS.themes.filter(t => t.kind === 'fun'); // the professional themes lead; the fun ones are one line until asked for
  const themes = `<div class="feel-kind">Professional</div>${ROWS.themes.filter(t => t.kind !== 'fun').map(th).join('')}<details class="feel-fun"${FEEL.funOpen || T.kind === 'fun' ? ' open' : ''}><summary>Fun themes <small>${fun.length} more, from ${escH(fun[0].name)} to ${escH(fun[fun.length - 1].name)}</small></summary>${fun.map(th).join('')}</details>`;
  const packs = Object.keys(PACK).map(k => `<option value="${escH(k)}"${k === pack ? ' selected' : ''}>${escH(k[0].toUpperCase() + k.slice(1))}${k === T.sound_pack ? ' (theme)' : ''}</option>`).join('');
  const tricks = ROWS.tricks.map(t => { const on = t.trick in FEEL.tricks ? FEEL.tricks[t.trick] : (t.trick in set ? set[t.trick] : true), dis = !SOUND_TRICK[t.trick] && FEEL.calm();
    return `<label class="feel-tr" title="${escH(t.what)}"><input type="checkbox" data-feeltrick="${escH(t.trick)}"${on ? ' checked' : ''}${dis ? ' disabled' : ''}><span>${escH(t.label)}</span></label>`; }).join('');
  const changed = FEEL.pack || Object.keys(FEEL.tricks).length;
  return `<h4>Theme <small>for the whole of Studio; a tile can take its own from its ♪ menu</small></h4><div class="feel-ths" role="radiogroup" aria-label="Theme">${themes}</div>
    <div class="feel-row"><label class="feel-tr" title="Build, Dashboard, Flows and Hybrids each get their own colour, and so does each chart on a dashboard. Applies to themes that have no colours of their own (Studio and Quiet)."><input type="checkbox" data-feelvaried${FEEL.varied ? ' checked' : ''}${THEME[FEEL.theme].look ? ' disabled' : ''}><span>Varied colours <small>each area and each chart gets its own</small></span></label></div>
    <h4>Sounds <small>all made in the page, no files</small></h4><div class="feel-row"><label class="feel-tr"><input type="checkbox" data-feelsound${FEEL.sound ? ' checked' : ''}><span>Sound on</span></label><label class="feel-tr" title="A short line at the bottom left names each sound, with the sound on or off"><input type="checkbox" data-feelcap${FEEL.captions ? ' checked' : ''}><span>Captions</span></label><label>Pack <select data-feelpack aria-label="Sound pack">${packs}</select></label><label>Volume <input type="range" data-feelvol min="0" max="100" step="5" value="${Math.round(FEEL.volume * 100)}" aria-label="Volume"></label><button type="button" class="feel-lnk" data-feeltry>▶ Try it</button></div>
    <div class="feel-row"><label class="feel-tr"><input type="checkbox" data-feelless${FEEL.calm() ? ' checked' : ''}${os && !FEEL.less ? ' disabled' : ''}><span>Less motion (turns off everything that moves)</span></label>${changed ? '<button type="button" class="feel-lnk" data-feelreset>Back to the theme’s own</button>' : ''}</div>
    <details class="feel-more"${FEEL.moreOpen ? ' open' : ''}><summary>Choose each interaction <small>${os && !FEEL.less ? 'your system asks for reduced motion, so the moving ones are off' : ROWS.tricks.length + ' effects you can switch on or off'}</small></summary><div class="feel-trs">${tricks}</div></details>`;
}
function paintCtl(){
  const s = $('#feelsound'), m = $('#feelopen'); if (!s) return;
  s.setAttribute('aria-pressed', FEEL.sound); s.setAttribute('aria-label', 'Sound'); s.innerHTML = `<span aria-hidden="true">${FEEL.sound ? '\u{1F50A}' : '\u{1F507}'}</span><span class="lb">Sound ${FEEL.sound ? 'on' : 'off'}</span>`;
  s.title = FEEL.sound ? 'Sound is on: snaps, filters and refusals each have a cue. Click to mute.' : 'Sound is off. Click for soft cues on snaps, filters and refusals (all made in the page, no files).';
  m.innerHTML = `<span aria-hidden="true">✦</span><span class="lb">Feel: ${escH(THEME[FEEL.theme].name)}${FEEL.calm() ? ' · less motion' : ''}</span><span aria-hidden="true">▾</span>`;
  const pop = $('#feelmenu'); if (pop && !pop.hidden){ const f = document.activeElement, inside = !!(f && pop.contains(f)), key = inside ? (f.dataset.feeltrick ? `[data-feeltrick="${f.dataset.feeltrick}"]` : f.name === 'feeltheme' ? `input[name=feeltheme][value="${f.value}"]` : f.matches('[data-feelpack]') ? '[data-feelpack]' : f.matches('[data-feelsound]') ? '[data-feelsound]' : f.matches('[data-feelcap]') ? '[data-feelcap]' : f.matches('[data-feelvol]') ? '[data-feelvol]' : f.matches('[data-feelless]') ? '[data-feelless]' : f.matches('[data-feelvaried]') ? '[data-feelvaried]' : null) : null;
    pop.innerHTML = menuHTML(); const again = (key && $(key, pop)) || (inside && ($('input[name=feeltheme]:checked', pop) || $('input', pop))); again && again.focus(); }
}
function liveEl(){ let l = $('#feellive'); if (!l){ l = document.createElement('div'); l.id = 'feellive'; l.className = 'feel-sr'; l.setAttribute('aria-live', 'polite'); l.setAttribute('role', 'status'); document.body.appendChild(l); } return l; }
FEEL.announce = say => announce(say);
function announce(say){ const l = liveEl(); l.textContent = ''; setTimeout(() => { l.textContent = say; }, 40); }
function openMenu(on){
  const pop = $('#feelmenu'), b = $('#feelopen'); if (!pop) return; on = on == null ? pop.hidden : on; pop.hidden = !on; b.setAttribute('aria-expanded', on);
  if (on){ pop.innerHTML = menuHTML(); const r = b.getBoundingClientRect(); pop.style.top = (r.bottom + 6) + 'px'; pop.style.right = Math.max(8, innerWidth - r.right) + 'px'; const f = $('input:checked', pop) || $('input', pop); f && f.focus(); FEEL.play('open'); } else FEEL.play('close');
}
FEEL.openMenu = openMenu;
function mountCtl(){
  if ($('#feelctl')) return;
  const g = document.createElement('span'); g.id = 'feelctl'; g.className = 'feel-ctl'; g.setAttribute('role', 'group'); g.setAttribute('aria-label', 'Sound and feel');
  g.innerHTML = '<button type="button" id="feelsound" class="feel-btn"></button><button type="button" id="feelopen" class="feel-btn" aria-haspopup="dialog" aria-expanded="false" title="Themes, sound packs and which interactions run"></button>';
  const h = $('header'), before = h && ($('#cmdbtn', h) || null);
  if (h) h.insertBefore(g, before); else { g.classList.add('float'); document.body.appendChild(g); }
  const pop = document.createElement('div'); pop.id = 'feelmenu'; pop.className = 'feel-menu'; pop.hidden = true; pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', 'Feel: theme, sounds and interactions'); document.body.appendChild(pop);
  $('#feelsound').addEventListener('click', () => setSound(!FEEL.sound)); $('#feelopen').addEventListener('click', () => openMenu());
  pop.addEventListener('change', e => { const t = e.target;
    if (t.name === 'feeltheme') FEEL.setTheme(t.value); else if (t.matches('[data-feelpack]')) FEEL.setPack(t.value); else if (t.dataset.feeltrick) FEEL.setTrick(t.dataset.feeltrick, t.checked);
    else if (t.matches('[data-feelvaried]')) FEEL.setVaried(t.checked); else if (t.matches('[data-feelsound]')) setSound(t.checked); else if (t.matches('[data-feelless]')) setLess(t.checked);
    else if (t.matches('[data-feelcap]')){ FEEL.captions = t.checked; store.set('derpy-captions', t.checked ? 'on' : 'off'); if (t.checked) caption('toggle'); announce(t.checked ? 'Sound captions on.' : 'Sound captions off.'); } });
  pop.addEventListener('input', e => { if (e.target.matches('[data-feelvol]')){ FEEL.volume = +e.target.value / 100; store.set('derpy-volume', String(FEEL.volume)); if (OUT) OUT.gain.value = FEEL.volume * 2.2; } });
  pop.addEventListener('click', e => { if (e.target.closest('[data-feelreset]')){ FEEL.pack = null; FEEL.tricks = {}; save(); paintBody(); paintCtl(); }
    if (e.target.closest('[data-feeltry]')){ const was = FEEL.sound; FEEL.sound = true; FEEL.play('snap'); [0, 1, 2, 3].forEach(i => FEEL.play('note', {i, delay: .25 + i * .11})); FEEL.play('refuse', {delay: .9}); FEEL.play('done', {delay: 1.35}); FEEL.sound = was; } });
  document.addEventListener('pointerdown', e => { if (!pop.hidden && !e.target.closest('#feelmenu,#feelopen')) openMenu(false); if (!e.target.closest('#feeltile,[data-feeltile]')) closeTileMenu(); });
  document.addEventListener('keydown', e => { if (e.key !== 'Escape') return; if (!pop.hidden){ e.stopPropagation(); openMenu(false); $('#feelopen').focus(); } else if ($('#feeltile')){ e.stopPropagation(); const b = closeTileMenu(); b && b.focus(); } }, true);
  // the menu is a dialog: Tab stays inside it until it is closed
  pop.addEventListener('keydown', e => { if (e.key !== 'Tab') return; const fs = $$('input,select,button,summary', pop).filter(x => !x.disabled && x.offsetParent && (x.type !== 'radio' || x.checked)); if (!fs.length) return;
    const k = fs.indexOf(document.activeElement); if (e.shiftKey ? k <= 0 : k === fs.length - 1){ e.preventDefault(); fs[e.shiftKey ? fs.length - 1 : 0].focus(); } });
  pop.addEventListener('toggle', e => { if (e.target.matches('details.feel-fun')) FEEL.funOpen = e.target.open; else if (e.target.matches('details')) FEEL.moreOpen = e.target.open; }, true);
  liveEl(); paintCtl();
}
// ------------------------------------------------------------------ a tile's own theme, and "hear this chart"
function closeTileMenu(){ const m = $('#feeltile'); if (!m) return null; const i = m.dataset.ti; m.remove(); const b = $(`#tiles .tile[data-ti="${i}"] [data-feeltile]`); b && b.setAttribute('aria-expanded', 'false'); return b; }
function tileMenu(btn){
  const had = $('#feeltile'), i = +btn.dataset.feeltile; if (had){ const same = +had.dataset.ti === i; closeTileMenu(); if (same) return; }
  const t = state.dash[i]; if (!t) return; const m = document.createElement('div'); m.id = 'feeltile'; m.className = 'feel-menu tile'; m.dataset.ti = i; m.setAttribute('role', 'menu'); m.setAttribute('aria-label', 'Feel for this tile');
  const item = (id, name, note) => `<button type="button" role="menuitemradio" aria-checked="${(t.feelTheme || '') === id}" data-feelpick="${escH(id)}"><b>${escH(name)}</b><small>${escH(note)}</small></button>`;
  const pick = x => `<button type="button" role="menuitemradio" aria-checked="${(t.feelTheme || '') === x.theme}" data-feelpick="${escH(x.theme)}" title="${escH(x.description)}">${swatch(x)}<b>${escH(x.name)}</b></button>`;
  m.innerHTML = `<h4>This tile’s feel</h4>${item('', 'Same as the dashboard', 'Now: ' + THEME[FEEL.theme].name)}<div class="feel-grid">${ROWS.themes.map(pick).join('')}</div><h4>Listen</h4><button type="button" role="menuitem" data-feelhear><b>▶ Hear this chart</b><small>Plays its marks left to right, higher for bigger; each colour on its own instrument. Turns sound on for the run.</small></button><button type="button" role="menuitem" data-feelhear="each"><b>▶ Hear each series in turn</b><small>One colour at a time, in legend order, each named first.</small></button>`;
  document.body.appendChild(m); const r = btn.getBoundingClientRect(); m.style.top = Math.max(8, Math.min(r.bottom + 4, innerHeight - m.offsetHeight - 8)) + 'px'; m.style.left = Math.max(8, Math.min(innerWidth - 290, r.right - 280)) + 'px'; btn.setAttribute('aria-expanded', 'true'); FEEL.play('open');
  m.addEventListener('click', e => { const p = e.target.closest('[data-feelpick]');
    if (p){ if (p.dataset.feelpick) t.feelTheme = p.dataset.feelpick; else delete t.feelTheme; closeTileMenu(); renderDash(); const b = $(`#tiles .tile[data-ti="${i}"] [data-feeltile]`); b && b.focus(); FEEL.play('done', {el: b}); announce(`${t.title}: ${t.feelTheme ? THEME[t.feelTheme].name + ' theme' : 'the dashboard’s theme'}.`); }
    else if (e.target.closest('[data-feelhear]')){ const each = e.target.closest('[data-feelhear]').dataset.feelhear === 'each'; closeTileMenu(); FEEL.hear($(`#tiles .tile[data-ti="${i}"]`), {each}); } });
  m.addEventListener('keydown', e => { const bs = $$('button', m), k = bs.indexOf(document.activeElement); if (['ArrowDown', 'ArrowUp', 'ArrowRight', 'ArrowLeft'].includes(e.key)){ e.preventDefault(); bs[(k + (e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : -1) + bs.length) % bs.length].focus(); } });
  ($('[aria-checked=true]', m) || $('button', m)).focus();
}
function tileButtons(){ $$('#tiles .tile').forEach(el => { const i = +el.dataset.ti, t = state.dash[i] || {}; if (t.feelTheme && THEME[t.feelTheme]){ el.dataset.feel = t.feelTheme; const lk = THEME[t.feelTheme].look || 'studio'; el.dataset.feelLook = lk; if (isDark(lk)){ el.dataset.feelDark = '1'; delete el.dataset.feelLight; } else { el.dataset.feelLight = '1'; delete el.dataset.feelDark; } } else { delete el.dataset.feel; delete el.dataset.feelDark; const sl = variedNow() && TILE_LOOKS ? SURF['tile:' + (i % TILE_LOOKS)] : ''; if (sl){ el.dataset.feelLook = sl; el.dataset.feelLight = '1'; } else { delete el.dataset.feelLook; delete el.dataset.feelLight; } }
  const tb = $('.tb', el); if (!tb || $('[data-feeltile]', tb)) return; const b = document.createElement('button'); b.type = 'button'; b.dataset.feeltile = i; b.setAttribute('aria-haspopup', 'menu'); b.setAttribute('aria-expanded', 'false'); b.setAttribute('aria-label', 'Feel and sound for ' + (t.title || 'this tile')); b.title = 'This tile’s theme, and hear the chart'; b.textContent = '♪'; if (t.feelTheme) b.classList.add('own');
  tb.insertBefore(b, $('[data-tedit]', tb) || tb.firstChild); }); }
document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('[data-feeltile]'); if (b){ e.stopPropagation(); tileMenu(b); } }, true);
// A mark's height on the page stands for its value: 0 (lowest) to 7 (highest) on the pack's scale.
function markLevel(m){ const svg = m.ownerSVGElement; if (!svg) return 3; const r = m.getBoundingClientRect(), s = svg.getBoundingClientRect(); if (!s.height) return 3;
  const tall = m.tagName === 'rect' && r.height > r.width * .6 ? r.height / s.height : m.tagName === 'rect' ? r.width / s.width : 1 - (r.top + r.height / 2 - s.top) / s.height; return Math.max(0, Math.min(7, Math.round(tall * 8.5))); }
let lastMark = null, lastMarkAt = 0;
document.addEventListener('pointerover', e => { const m = e.target.closest && e.target.closest('svg [data-dv], svg .fl-node, svg .fl-link'); if (!m || m === lastMark || !FEEL.sound) return; lastMark = m;
  const n = performance.now(); if (n - lastMarkAt < 70 || !FEEL.on('mark_tones', m)) return; lastMarkAt = n; FEEL.play('mark', {el: m, i: markLevel(m)}); const keep = lastAt; later(0, () => { lastAt = keep; }); }, true);
// Play a chart: its marks from left to right, each lit as it sounds.
// Each series gets its own instrument (series_voices.csv, in legend order), so a chart with several colours plays as a
// small band: marks that share a column sound together, and o.each plays one series at a time, legend first to last.
const SV = (ROWS.series_voices || []).map(r => ({voice: r.voice, octave: +r.octave || 1, gain: r.gain === '' ? 1 : +r.gain, name: r.name}));
function seriesOf(host, marks){
  const leg = $$('.dv-leg', host).map(b => { const sw = $('.dv-sw', b); return {col: sw ? getComputedStyle(sw).backgroundColor : '', label: b.textContent.trim()}; });
  const keys = [], by = new Map();
  for (const m of marks){ const c = getComputedStyle(m).fill || m.getAttribute('fill') || ''; if (!by.has(c)) by.set(c, []); by.get(c).push(m); }
  for (const l of leg) if (by.has(l.col) && !keys.some(k => k.col === l.col)) keys.push(l);
  for (const c of by.keys()) if (!keys.some(k => k.col === c)) keys.push({col: c, label: 'series ' + (keys.length + 1)});
  return keys.map((k, j) => Object.assign({}, k, {marks: by.get(k.col), v: SV.length ? SV[j % SV.length] : null}));
}
function voiceName(s){ return s.v ? s.v.name : 'mallet'; }
function sound(m, s, multi){ const i = markLevel(m);
  if (!multi || !s.v || s.v.voice === 'note') FEEL.play('note', {el: m, i});
  else FEEL.note(s.v.voice, {i, f: SCALE[i] * s.v.octave}, s.v.gain, 0, 'series'); }
FEEL.hear = async function(host, o){ o = o || {};
  if (!host) return 0; const marks = $$('svg [data-dv]', host).filter(m => { const r = m.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !m.classList.contains('dv-hit'); }).sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left);
  if (!marks.length){ announce('This tile has no chart marks to play.'); return 0; }
  const ser = seriesOf(host, marks), multi = ser.length > 1, of = new Map(); ser.forEach(s => s.marks.forEach(m => of.set(m, s)));
  // the order: one series after another, or columns left to right (marks within 2px of each other sound as a chord)
  const steps = [];
  if (o.each && multi) ser.forEach(s => s.marks.forEach((m, k) => steps.push({ms: [m], say: k ? null : s})));
  else for (const m of marks){ const x = m.getBoundingClientRect().left, last = steps[steps.length - 1]; if (last && Math.abs(last.x - x) < 2) last.ms.push(m); else steps.push({x, ms: [m]}); }
  const was = FEEL.sound, gap = Math.max(45, Math.min(160, 3200 / steps.length)); FEEL.sound = true; FEEL.hearing = true;
  FEEL.lastBand = multi ? ser.map(s => ({label: s.label, voice: voiceName(s), marks: s.marks.length})) : [];
  announce(multi ? `Playing ${marks.length} marks${o.each ? ', one series at a time' : ''}: ${ser.map(s => `${s.label} on ${voiceName(s)}`).join(', ')}.` : `Playing ${marks.length} marks, left to right.`);
  for (const st of steps){ if (!FEEL.hearing) break;
    if (st.say){ announce(`${st.say.label}, on ${voiceName(st.say)}.`); await new Promise(r => later(gap * 3, r)); }
    for (const m of st.ms){ if (!m.isConnected) continue; sound(m, of.get(m), multi); m.classList.add('feel-play'); later(gap * 1.6, () => m.classList.remove('feel-play')); }
    await new Promise(r => later(gap, r)); }
  FEEL.hearing = false; FEEL.sound = was; return marks.length;
};

// ------------------------------------------------------------------ the overlay everything is drawn on
let FX = null;
function fx(){ if (FX && document.body.contains(FX)) return FX; FX = svgEl('svg', {id: 'feelfx', 'aria-hidden': 'true', focusable: 'false'}); document.body.appendChild(FX); return FX; }
function clearFx(){ if (FX) FX.innerHTML = ''; $$('.feel-rip').forEach(x => x.remove()); }
const later = (ms, fn) => setTimeout(fn, ms);
function anim(el, frames, o){ try { const a = el.animate(frames, Object.assign({easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'both'}, o)); return a; } catch (e) { return null; } }
// a ring that opens from a point
function ring(x, y, o){ o = o || {}; if (FEEL.calm()) return;
  const c = svgEl('circle', {cx: x, cy: y, r: o.r || 26, fill: 'none', stroke: o.col || 'var(--accent,#4b3fd1)', 'stroke-width': o.w || 2, class: 'feel-ring'}); c.style.transformOrigin = `${x}px ${y}px`; fx().appendChild(c);
  const a = anim(c, [{transform: 'scale(.15)', opacity: .9}, {transform: 'scale(1)', opacity: 0}], {duration: o.ms || 520, delay: o.delay || 0}); if (a) a.onfinish = () => c.remove(); else c.remove(); }
FEEL.ring = ring;
// press ripple on anything you can press
const PRESSABLE = 'button,[role=button],[role=option],.chip,.vcard,.uchip,[data-cfd],summary,.obj,.fl-mode,select,input[type=range],input[type=checkbox],a[href]';
let PTR = {x: 0, y: 0, t: 0};
document.addEventListener('pointerdown', e => { PTR = {x: e.clientX, y: e.clientY, t: performance.now()};
  const t = e.target.closest && e.target.closest(PRESSABLE); if (!t || t.disabled || !FEEL.on('press_ripple', t)) return;
  const r = document.createElement('i'); r.className = 'feel-rip'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; document.body.appendChild(r);
  const a = anim(r, [{transform: 'translate(-50%,-50%) scale(.2)', opacity: .5}, {transform: 'translate(-50%,-50%) scale(1)', opacity: 0}], {duration: 420}); if (a) a.onfinish = () => r.remove(); else r.remove();
}, true);

// ------------------------------------------------------------------ plain presses: a soft tap unless the action made its own sound
document.addEventListener('click', e => {
  const t = e.target.closest && e.target.closest('button,[role=button],[role=option],.chip,.vcard,summary,a[href],input[type=checkbox]'); if (!t || t.closest('#feelctl')) return;
  const before = lastAt, tab = t.closest('header nav') && t.dataset.tab;
  later(0, () => { if (lastAt !== before) return; FEEL.play(tab ? 'tab' : 'tap'); });
}, true);
document.addEventListener('change', e => { if (e.target.matches && e.target.matches('select')) FEEL.play('tap'); }, true);
let lastTick = 0;
document.addEventListener('input', e => { if (e.target.matches && e.target.matches('input[type=range]')){ const n = performance.now(); if (n - lastTick > 55){ lastTick = n; FEEL.play('tick'); } } }, true);

// ------------------------------------------------------------------ the tab marker slides
let PILL = null;
function movePill(now){
  const nav = $('#tabs'); if (!nav) return; const on = $('button.on', nav);
  if (!PILL){ PILL = document.createElement('i'); PILL.className = 'feel-pill'; PILL.setAttribute('aria-hidden', 'true'); nav.insertBefore(PILL, nav.firstChild); now = true; }
  if (!on){ PILL.style.opacity = 0; return; }
  if (now || !FEEL.on('tab_slide', null)){ PILL.style.transition = 'none'; later(60, () => { PILL.style.transition = ''; }); }
  PILL.style.opacity = 1; PILL.style.width = on.offsetWidth + 'px'; PILL.style.height = on.offsetHeight + 'px'; PILL.style.transform = `translate(${on.offsetLeft}px,${on.offsetTop}px)`;
}
window.addEventListener('resize', () => movePill(true));

// ------------------------------------------------------------------ progress strip: shown while something is really running
function busy(d){ FEEL.busy = Math.max(0, FEEL.busy + d); let b = $('#feelbar'); if (!b){ b = document.createElement('div'); b.id = 'feelbar'; b.setAttribute('role', 'progressbar'); b.setAttribute('aria-label', 'Working'); b.innerHTML = '<i></i>'; document.body.appendChild(b); }
  b.classList.toggle('on', FEEL.busy > 0); b.setAttribute('aria-hidden', FEEL.busy > 0 ? 'false' : 'true'); }
FEEL.track = async function(promise){ busy(1); try { return await promise; } finally { busy(-1); } };

// ------------------------------------------------------------------ Dashboard: the wave
// What each tile did with the dashboard's filters, and what it showed. Compared before and after a redraw.
const hasDash = typeof window.renderDash === 'function' && window.DASH && typeof state !== 'undefined';
function hash(s){ let h = 2166136261; for (let i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h; }
function filterSig(){ return JSON.stringify([state.slicers, state.dashFocus]); }
function tileSnap(){ return $$('#tiles .tile').map(el => { const t = state.dash[+el.dataset.ti] || {}, body = [...el.children].filter(c => !c.matches('.tb,h5,.uses,.meta,.dsl-badges'));
  const cells = new Map(); $$('td,.dv-kpi b,.dv-kpi .v', el).forEach(td => { const tr = td.closest('tr'); const k = (tr ? tr.children[0].textContent + '|' + [...tr.children].indexOf(td) : td.className + [...td.parentNode.children].indexOf(td)); cells.set(k, td.textContent); });
  return {title: t.title, body: hash(body.map(c => c.outerHTML.replace(/ class="[^"]*"/g, '')).join('')), cells}; }); }
function edgePoint(r, x, y){ // the point on a box's edge nearest to (x, y), a little inside it
  const cx = Math.max(r.left + 16, Math.min(r.right - 16, x)), cy = Math.max(r.top + 14, Math.min(r.bottom - 14, y));
  if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return null; return {x: cx, y: cy}; }
function line(a, b, o){
  const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1, k = Math.min(60, d * .18), mx = (a.x + b.x) / 2 - dy / d * k, my = (a.y + b.y) / 2 + dx / d * k;
  const end = o.short ? {x: a.x + (b.x - a.x) * .86, y: a.y + (b.y - a.y) * .86} : b;
  const p = svgEl('path', {d: `M${a.x.toFixed(1)},${a.y.toFixed(1)}Q${mx.toFixed(1)},${my.toFixed(1)} ${end.x.toFixed(1)},${end.y.toFixed(1)}`, fill: 'none', stroke: o.col, 'stroke-width': o.short ? 1.6 : 2.2, 'stroke-linecap': 'round', class: 'feel-line' + (o.short ? ' no' : '')});
  fx().appendChild(p); const L = p.getTotalLength();
  if (o.short) p.setAttribute('stroke-dasharray', '5 5'); else { p.setAttribute('stroke-dasharray', L); }
  const a1 = o.short ? anim(p, [{opacity: 0}, {opacity: .8, offset: .3}, {opacity: .8, offset: .7}, {opacity: 0}], {duration: o.ms + 520, delay: o.delay, easing: 'linear'})
    : anim(p, [{strokeDashoffset: L, opacity: .95}, {strokeDashoffset: 0, opacity: .95, offset: .55}, {strokeDashoffset: 0, opacity: 0}], {duration: o.ms + 420, delay: o.delay, easing: 'cubic-bezier(.3,.6,.3,1)'});
  if (a1) a1.onfinish = () => p.remove(); else p.remove();
  // the head of the line: a dot that rides it
  const dot = svgEl('circle', {r: o.short ? 3 : 4.2, fill: o.col, class: 'feel-dot'}); fx().appendChild(dot); const t0 = performance.now() + o.delay;
  const step = now => { const u = (now - t0) / (o.ms * .58); if (u < 0){ dot.setAttribute('opacity', 0); return requestAnimationFrame(step); } if (u >= 1 || !dot.isConnected){ dot.remove(); return; }
    const e = 1 - Math.pow(1 - u, 2.2), q = p.isConnected ? p.getPointAtLength(L * e) : end; dot.setAttribute('cx', q.x); dot.setAttribute('cy', q.y); dot.setAttribute('opacity', 1); requestAnimationFrame(step); };
  requestAnimationFrame(step);
  return end;
}
// One-shot effects run through the Web Animations API, so no class or attribute of the page's own elements changes
// (other modules and their tests read those).
const FRAMES = {
  'feel-hit': a => [[{boxShadow: `0 0 0 0 color-mix(in srgb,${a} 70%,transparent)`}, {boxShadow: `0 0 0 4px color-mix(in srgb,${a} 55%,transparent),0 8px 26px rgba(40,30,120,.16)`, offset: .35}, {boxShadow: '0 0 0 12px transparent'}], {duration: 900}],
  'feel-chg': a => [[{backgroundColor: 'transparent'}, {backgroundColor: `color-mix(in srgb,${a} 28%,transparent)`, offset: .18}, {backgroundColor: 'transparent'}], {duration: 1100, easing: 'ease-out'}],
  'feel-nod': () => [[{transform: 'none'}, {transform: 'translateX(-4px)', offset: .2}, {transform: 'translateX(4px)', offset: .45}, {transform: 'translateX(-2px)', offset: .7}, {transform: 'none'}], {duration: 500, easing: 'ease-in-out'}],
  'feel-pop': () => [[{transform: 'scale(.7)', opacity: .2}, {transform: 'none', opacity: 1}], {duration: 320, easing: 'cubic-bezier(.34,1.56,.64,1)'}],
  'feel-bump': () => [[{transform: 'scale(1)'}, {transform: 'scale(1.6)', offset: .4}, {transform: 'scale(1)'}], {duration: 450, easing: 'cubic-bezier(.34,1.56,.64,1)'}],
  'feel-in': () => [[{opacity: .25, transform: 'translateY(4px)'}, {opacity: 1, transform: 'none'}], {duration: 200}],
  'feel-toast': () => [[{marginBottom: '-14px', opacity: 0}, {marginBottom: '0', opacity: 1}], {duration: 300, easing: 'cubic-bezier(.34,1.56,.64,1)'}],
};
const RUN = new WeakMap();
function restart(el, name, delay){
  if (FEEL.calm() || !el.animate) return null; const k = RUN.get(el) || {}; if (k[name]) try { k[name].cancel(); } catch (e) {}
  const accent = getComputedStyle(el).getPropertyValue('--accent').trim() || '#4b3fd1', [frames, o] = FRAMES[name](accent);
  if (name === 'feel-bump' && getComputedStyle(el).display === 'inline') el.style.display = 'inline-block';
  const a = anim(el, frames, Object.assign({delay: delay || 0, fill: 'none'}, o)); k[name] = a; RUN.set(el, k); FEEL.ran = (FEEL.ran || 0) + 1; (FEEL.last = FEEL.last || {})[name] = el; return a;
}
function wave(before, sigBefore, why){
  const tiles = $$('#tiles .tile'), after = tileSnap(), sigNow = filterSig(), filterChanged = sigNow !== sigBefore;
  if (!before || before.length !== after.length || !tiles.length) return;
  const plans = state.dash.map(window.DASH.plan), F = state.dashFocus;
  // where it starts: the mark just clicked, or the slicer chip that changed, or the source tile
  let o = null; const fresh = performance.now() - PTR.t < 700;
  const chip = why.dim && $(`#dashslicers [data-dslwrap="${why.dim}"]`);
  if (chip){ const r = chip.getBoundingClientRect(); o = {x: r.left + r.width / 2, y: r.top + r.height / 2}; }
  else if (fresh && document.elementFromPoint(PTR.x, PTR.y) && $('#v-dash') && $('#v-dash').contains(document.elementFromPoint(PTR.x, PTR.y))) o = {x: PTR.x, y: PTR.y};
  else { const si = plans.findIndex(p => p.src), el = si >= 0 ? tiles[si] : $('#dashslicers'); if (el){ const r = el.getBoundingClientRect(); o = {x: r.left + r.width / 2, y: r.top + Math.min(r.height / 2, 120)}; } }
  let hits = 0, cant = 0, drawn = 0; const order = [];
  tiles.forEach((el, i) => { const P = plans[i] || {};
    // a tile the change can't reach: the slicer that changed misses one of its facts, or the pick does
    const refused = filterChanged && !P.src && !!(why.dim ? (P.notOn || []).some(x => x.dim === why.dim) : P.cfNot);
    const changed = !refused && !P.src && before[i].body !== after[i].body;
    if (!changed && !refused) return;
    const r = el.getBoundingClientRect(), d = o ? Math.hypot(r.left + r.width / 2 - o.x, r.top + r.height / 2 - o.y) : 0;
    order.push({el, i, changed, refused, r, d}); });
  order.sort((a, b) => a.d - b.d);
  if (filterChanged && o && order.length && FEEL.on('origin_ring', $('#tiles'))) ring(o.x, o.y, {r: 34});
  order.forEach(w => { const delay = filterChanged && o ? Math.round(60 + Math.min(520, w.d * .42)) : 0, ms = 380 + Math.min(260, w.d * .25);
    const end = filterChanged && o && FEEL.on('wave_lines', w.el) ? edgePoint(w.r, o.x, o.y) : null;
    if (end){ drawn++; line(o, end, {col: w.refused ? '#9a9aa3' : 'var(--accent,#4b3fd1)', delay, ms, short: w.refused}); }
    const land = delay + (end ? ms * .58 : 0);
    if (w.refused){ cant++; const b = $('.dsl-badge.no', w.el); if (b && FEEL.on('refusal_nod', w.el)) restart(b, 'feel-nod', land); if (filterChanged) FEEL.play('bonk', {delay: land / 1000, el: w.el}); return; }
    if (FEEL.on('tile_pulse', w.el)) restart(w.el, 'feel-hit', land); const flash = FEEL.on('cell_flash', w.el);
    // the cells whose text changed
    $$('td,.dv-kpi b,.dv-kpi .v', w.el).forEach(td => { const tr = td.closest('tr'); const k = (tr ? tr.children[0].textContent + '|' + [...tr.children].indexOf(td) : td.className + [...td.parentNode.children].indexOf(td)); const old = before[w.i].cells.get(k);
      if (flash && old != null && old !== td.textContent && !td.querySelector('table')) restart(td, 'feel-chg', land); });
    if (filterChanged && FEEL.on('tile_notes', w.el)) FEEL.play('note', {i: hits, delay: land / 1000, el: w.el}); hits++; });
  if (!filterChanged) return;
  const cleared = !F && !state.slicers.some(s => window.DASH.active(s));
  if (cleared && sigBefore !== sigNow) FEEL.play('clear'); else if (order.length) FEEL.play('wave');
  // a slicer chip that just arrived pops in
  if (why.added){ const c = $(`#dashslicers [data-dslwrap="${why.added}"]`); c && restart(c, 'feel-pop', 0); }
  FEEL.lastWave = {hits, cant, lines: drawn, at: FEEL.now()};
}
if (hasDash){
  const baseDash = renderDash; let lastTab = state.tab;
  renderDash = function(){
    const visible = state.tab === 'dash' && lastTab === 'dash', before = visible ? tileSnap() : null;
    // which slicer the change is about: the one whose values differ from what the last redraw saw
    const prev = renderDash.seen || {}, now = {}; state.slicers.forEach(s => { now[s.dim] = JSON.stringify(s); });
    const out = baseDash.apply(this, arguments); closeTileMenu(); tileButtons();
    lastTab = state.tab;
    const dim = Object.keys(now).find(d => prev[d] !== now[d]) || null, added = Object.keys(now).find(d => !(d in prev)) || null, removed = Object.keys(prev).some(d => !(d in now));
    const sigWas = renderDash.sig; renderDash.seen = now; renderDash.sig = filterSig();
    if (visible && before) try { wave(before, sigWas, {dim, added, kind: dim || removed ? 'slicer' : 'pick'}); } catch (e) { FEEL.err = e; }
    return out;
  };
  renderDash.sig = filterSig(); renderDash.seen = {}; state.slicers.forEach(s => { renderDash.seen[s.dim] = JSON.stringify(s); });
}

// ------------------------------------------------------------------ Flows: streams along the bands, in the direction of travel
// A band's path is its top edge out and its bottom edge back; the centre line is the mean of the two.
function centre(d){
  const n = (d.match(/-?\d+(?:\.\d+)?/g) || []).map(Number); if (n.length !== 16 || !/^M[^C]+C[^L]+L[^C]+C[^Z]+Z$/.test(d)) return null;
  const P = [[n[0], n[1]], [n[2], n[3]], [n[4], n[5]], [n[6], n[7]]], Q = [[n[14], n[15]], [n[12], n[13]], [n[10], n[11]], [n[8], n[9]]];
  const m = P.map((p, i) => [(p[0] + Q[i][0]) / 2, (p[1] + Q[i][1]) / 2]), w = Math.min(Math.hypot(P[0][0] - Q[0][0], P[0][1] - Q[0][1]), Math.hypot(P[3][0] - Q[3][0], P[3][1] - Q[3][1]));
  return {d: `M${m[0][0].toFixed(1)},${m[0][1].toFixed(1)}C${m[1][0].toFixed(1)},${m[1][1].toFixed(1)} ${m[2][0].toFixed(1)},${m[2][1].toFixed(1)} ${m[3][0].toFixed(1)},${m[3][1].toFixed(1)}`, w};
}
FEEL.centre = centre;
function streams(svg, links, cls, ms){
  let g = $('g.feel-streams', svg); if (!g){ g = svgEl('g', {class: 'feel-streams', 'aria-hidden': 'true'}); const after = $('g.fl-links', svg); after ? after.after(g) : svg.appendChild(g); }
  $$('path.' + cls, g).forEach(p => p.remove());
  if (!FEEL.on('flow_streams', svg)) return 0; let n = 0;
  links.forEach(l => { const c = centre(l.getAttribute('d') || ''); if (!c || c.w < .6) return;
    const p = svgEl('path', {d: c.d, class: 'feel-stream ' + cls, 'stroke-width': Math.max(1.4, Math.min(5, c.w * .5)).toFixed(1)}); p.dataset.for = l.dataset.key || ''; g.appendChild(p); n++; });
  if (ms) later(ms, () => $$('path.' + cls, g).forEach(p => { const a = anim(p, [{opacity: .75}, {opacity: 0}], {duration: 500}); if (a) a.onfinish = () => p.remove(); else p.remove(); }));
  return n;
}
function flowsWire(){
  const host = $('#v-flows') || $('.fl-wrap'); if (!host) return;
  let timer = 0, lastMode = null, hov = null;
  const svgOf = () => $('.fl-canvas svg.fl-svg', host);
  const refresh = () => { const svg = svgOf(); if (!svg || !svg.isConnected) return; const all = $$('g.fl-links > path.fl-link', svg).filter(p => !p.style.pointerEvents);
    FEEL.lastStreams = FEEL.on('stream_auto', svg) ? streams(svg, all.filter(p => !p.classList.contains('fl-dim')), 'once', 2200) : 0; streams(svg, all.filter(p => p.classList.contains('fl-lit')), 'lit', 0); };
  const mo = new MutationObserver(ms => {
    if (ms.every(m => m.target.closest && m.target.closest('.feel-streams'))) return;
    const svg = svgOf(); if (!svg) return; const mode = (svg.getAttribute('class') || '').replace(/\s*fl-svg\s*/, '').trim();
    if (lastMode != null && mode !== lastMode && state.tab === 'flows') FEEL.play('morph'); lastMode = mode;
    clearTimeout(timer); timer = later(820, refresh); });
  const arm = () => { const svg = svgOf(); if (!svg || svg.__feel) return; svg.__feel = true; mo.observe(svg, {subtree: true, attributes: true, attributeFilter: ['d', 'class'], childList: true});
    svg.addEventListener('pointerover', e => { const l = e.target.closest('path.fl-link'); if (l === hov) return; hov = l; streams(svg, l ? [l] : [], 'hov', 0); });
    svg.addEventListener('pointerleave', () => { hov = null; streams(svg, [], 'hov', 0); });
    svg.addEventListener('focusin', e => { const l = e.target.closest && e.target.closest('path.fl-link'); streams(svg, l ? [l] : [], 'hov', 0); });
    timer = later(300, refresh); };
  FEEL.flowsArm = arm; arm();
}
// picks on the Flows tab and its linked charts
if (window.FLOWS){
  const F = window.FLOWS, basePick = F.pick, baseClear = F.clear;
  if (basePick) F.pick = function(){ const had = !!state.dashFocus, r = basePick.apply(this, arguments); FEEL.play(state.dashFocus ? 'wave' : had ? 'clear' : 'tap'); if (state.dashFocus && FEEL.on('origin_ring', $('.fl-wrap')) && performance.now() - PTR.t < 700) ring(PTR.x, PTR.y, {r: 30}); later(60, () => { $$('.fl-ltile').forEach((t, i) => { if (FEEL.on('tile_pulse', t)) restart(t, 'feel-hit', 120 + i * 90); if (state.dashFocus) FEEL.play('note', {i, delay: (120 + i * 90) / 1000}); }); }); return r; };
  if (baseClear) F.clear = function(){ const r = baseClear.apply(this, arguments); if (r) FEEL.play('clear'); return r; };
}

// ------------------------------------------------------------------ Studio hooks: tabs, pins, the AI build, toasts, snaps
if (typeof window.switchTab === 'function'){ const base = switchTab; switchTab = function(t){ const was = state.tab, r = base.apply(this, arguments); paintBody(); movePill(); if (was !== t){ const v = $('#v-' + t); if (v && FEEL.on('view_fade', null)) restart(v, 'feel-in', 0); } if (t === 'flows') later(50, () => FEEL.flowsArm && FEEL.flowsArm()); return r; }; }
if (typeof window.pin === 'function'){ const base = pin; pin = function(){ const r = base.apply(this, arguments); if (r){ FEEL.play('pin'); const n = $('#dashn'); if (n){ restart(n, 'feel-bump', 0); const b = n.getBoundingClientRect(); ring(b.left + b.width / 2, b.top + b.height / 2, {r: 22, col: '#fff'}); } } else FEEL.play('refuse'); return r; }; }
if (typeof window.runAgent === 'function'){ const base = runAgent; runAgent = function(){ const was = typeof AG !== 'undefined' && AG.running; if (was) return base.apply(this, arguments); FEEL.play('start'); return FEEL.track(base.apply(this, arguments)).then(r => { FEEL.play('done'); return r; }); }; }
if (typeof window.aiPoint === 'function'){ const base = aiPoint; aiPoint = async function(){ const r = await base.apply(this, arguments); FEEL.play('tap'); return r; }; }
if (typeof window.toast === 'function'){ const base = toast; toast = function(t){ const el = $('#toast'), was = el && el.classList.contains('on'); const r = base.apply(this, arguments); if (el && !was && FEEL.on('pop_in', null)) restart(el, 'feel-toast', 0); return r; }; }
// A piece that snaps in (Build shelves, the Flows board, any SnapKit board) gets a ring; a refusal gets a low double knock.
// snap.js and kit.js call FEEL.snapped(ok) from their tick() when this module is on the page.
FEEL.snapped = function(ok){
  FEEL.play(ok ? 'snap' : 'refuse');
  later(30, () => { const c = $('.chip.snapin') || $('.ppiece.snapin'); if (ok && c && FEEL.on('snap_ring', c)){ const r = c.getBoundingClientRect(); if (r.width) ring(r.left + r.width / 2, r.top + r.height / 2, {r: Math.max(30, r.width * .6), ms: 460, w: 1.6}); } });
};
const popSeen = new WeakSet();
new MutationObserver(ms => { for (const m of ms){ const el = m.target; if (!(el instanceof Element)) continue;
  if (el.matches('#dslpop,#rpop,#cmdk,#agentlog')){ const on = el.classList.contains('on'); if (on && !popSeen.has(el)){ popSeen.add(el); FEEL.play('open'); } else if (!on && popSeen.has(el)){ popSeen.delete(el); FEEL.play('close'); } } } })
  .observe(document.body, {subtree: true, attributes: true, attributeFilter: ['class']});

// ------------------------------------------------------------------ contrast audit (tests and the theme check use it)
// Every visible piece of HTML text in the open view: its colour against the first solid background behind it.
// Returns the ones under WCAG AA (4.5:1, or 3:1 for text of 18.66px bold / 24px and up).
FEEL.audit = function(root){
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const parse = s => { const m = /rgba?\(([^)]+)\)/.exec(s); if (!m) return null; const v = m[1].split(/[, /]+/).map(Number); return [v[0], v[1], v[2], v[3] == null || isNaN(v[3]) ? 1 : v[3]]; };
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  // what is behind a piece of text: the nearest solid colour, or, where a solid gradient is nearer, each of its colours (the text must clear the worst one).
  // A see-through gradient is a texture over the colour beneath it and is looked through.
  const bgOf = el => { let c = [0, 0, 0, 0]; for (let e = el; e && e.nodeType === 1; e = e.parentElement){ const cs = getComputedStyle(e), b = parse(cs.backgroundColor);
      if (/gradient/.test(cs.backgroundImage)){ const stops = (cs.backgroundImage.match(/rgba?\([^)]+\)/g) || []).map(parse); if (stops.length && stops.every(x => x[3] >= .9)) return stops.map(x => c[3] ? over(c, x) : x); }
      if (b && b[3] > 0){ c = c[3] ? over(c, b) : b; if (c[3] >= .999 || b[3] >= .999){ c = c[3] >= .999 ? c : over(c, b); break; } } } if (c[3] < .999) c = over(c, [255, 255, 255, 1]); return [c]; };
  const ratioOf = (fg0, bg) => { const fg = over(fg0, bg), L1 = lum(fg), L2 = lum(bg); return (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05); };
  const out = [], dimmed = [], seen = new Set(), w = document.createTreeWalker(root || document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()){ const t = n.nodeValue.trim(), el = n.parentElement; if (t.length < 2 || !el || seen.has(el) || el.closest('svg,script,style,[aria-hidden=true],.feel-sr,.dsl-sr,.snapsr,option')) continue; seen.add(el);
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) continue;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || +cs.opacity < .05) continue; let op = 1; for (let e = el; e; e = e.parentElement) op *= +getComputedStyle(e).opacity; if (el.closest(':disabled,[aria-disabled=true]')) continue; // only a disabled control is exempt
    const dim = op < .6; // dimmed on purpose (a faded field, a tile that stepped back): counted apart, as FEEL.audit.dimmed
    const fg0 = parse(cs.color); if (!fg0) continue; fg0[3] *= op; const B = bgOf(el).map(c => ({c, r: ratioOf(fg0, c)})).sort((x, y) => x.r - y.r)[0], ratio = B.r;
    const big = parseFloat(cs.fontSize) >= 24 || (parseFloat(cs.fontSize) >= 18.66 && +cs.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.49)) (dim ? dimmed : out).push({r: ratio.toFixed(2), fg: cs.color, bg: `rgb(${B.c.slice(0, 3).map(Math.round)})`, sel: (el.id ? '#' + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '')) + ' < ' + (el.parentElement.className || el.parentElement.id || el.parentElement.tagName), text: t.slice(0, 28)}); }
  FEEL.audit.dimmed = dimmed; return out;
};

// ------------------------------------------------------------------ start
function start(){
  document.body.classList.add('feel'); paintBody();
  if (window.SNAP) window.SNAP.sound = FEEL.sound;
  mountCtl(); movePill(true); flowsWire(); if (hasDash && state.tab === 'dash') tileButtons(); later(400, () => movePill(true));
  const sb = $('#snapsound'); if (sb){ sb.hidden = true; sb.classList.add('feel-gone'); } // one sound button, in the header (the piece board still owns this one, so it stays in the page, hidden)
  if (mm){ const q = mm('(prefers-reduced-motion: reduce)'); const on = () => { paintBody(); paintCtl(); }; q.addEventListener ? q.addEventListener('change', on) : q.addListener && q.addListener(on); }
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
