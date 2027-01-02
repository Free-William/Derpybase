// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The Groovy ride's DAW. Everything it shows and plays is rows (window.DAW_ROWS, embedded by build.py): the song, the
// mixer, every control kind, where each control sits and which row it moves, presets, grooves, wavetables, macros,
// effect chains and markers. This file is what rows can't be: a sound engine, seven renderers (one per widget family
// in widgets.csv), the gestures, and the file formats (WAV, MIDI, the project file, which is the rows themselves).
// Every change a person makes is an edit row (DAW.st.edits) that undo walks back.
'use strict';
(function () {
  const R = window.DAW_ROWS, $ = (s, e) => (e || document).querySelector(s);
  const UPTO = window.DAW_UPTO || '';
  const stepNo = s => { const m = /s(\d+)-(\d+)/.exec(s || ''); return m ? (+m[1]) * 100 + (+m[2]) : 0; };
  const shown = r => !UPTO || stepNo(r.step) <= stepNo(UPTO);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const KIND = Object.fromEntries(R.widgets.map(w => [w.kind, w]));
  const PAR = Object.fromEntries(R.params.map(p => [p.param, p]));
  const num = v => (v === '' || v == null || isNaN(+v)) ? v : +v;
  const numify = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, num(v)]));
  const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------- live state, all read from rows
  const S = {
    song: numify(Object.fromEntries(R.song.map(r => [r.key, r.value]))),
    fx: numify(Object.fromEntries((R.fx || []).map(r => [r.key, r.value]))),
    inst: Object.fromEntries(R.instruments.map(r => [r.track, numify(r)])),
    strips: Object.fromEntries(R.strips.map(r => [r.strip, numify(r)])),
    macro: { m1: .5, m2: .5, m3: .5 },
  };
  const tracks = () => R.tracks.filter(shown);
  const play = { bend: 0, mod: 0, ribbon: 0, xfade: 0 };
  const st = { focus: (R.tracks.find(t => t.kind === 'synth') || R.tracks[0] || {}).track, pos: 0, playing: false, loop: false, metro: false,
    rec: false, learn: false, edits: [], undone: [], scene: null, sel: null, gen: 0, touched: {}, capture: [], midimap: {}, samples: {} };
  const listeners = [];
  const changed = what => listeners.forEach(f => f(what));

  // ---------- edits: every change is a row, and undo walks them back
  function edit(op, quiet) {
    op.at = +(AC ? AC.currentTime : 0).toFixed(3); doOp(op, false);
    if (!quiet) { st.edits.push(op); st.undone = []; if (st.edits.length > 5000) st.edits.shift(); autosave(); }
    changed(op.what || 'edit');
  }
  function doOp(op, back) {
    if (op.op === 'set') { op.obj[op.attr] = back ? op.from : op.to; engine.apply(); }
    else if (op.op === 'add') { const t = R[op.table]; if (back) t.splice(t.indexOf(op.row), 1); else t.push(op.row); dirty(); }
    else if (op.op === 'del') { const t = R[op.table]; if (back) t.splice(Math.min(op.index, t.length), 0, op.row); else { op.index = t.indexOf(op.row); t.splice(op.index, 1); } dirty(); }
    else if (op.op === 'row') { Object.assign(op.row, back ? op.from : op.to); dirty(); }
    else if (op.op === 'group') (back ? [...op.ops].reverse() : op.ops).forEach(o => doOp(o, back));
  }
  function undo() { const op = st.edits.pop(); if (!op) return; doOp(op, true); st.undone.push(op); autosave(); changed('undo'); }
  function redo() { const op = st.undone.pop(); if (!op) return; doOp(op, false); st.edits.push(op); autosave(); changed('redo'); }

  // ---------- binds: "song.tempo", "inst.cutoff" (the focused track's), "strip.gain" (a strip's), "fx.rev_size", "macro.m1"
  function target(bind, track) {
    const [tab, attr] = bind.split('.');
    if (tab === 'song') return [S.song, attr]; if (tab === 'fx') return [S.fx, attr]; if (tab === 'macro') return [S.macro, attr];
    if (tab === 'inst') return [S.inst[track || st.focus], attr]; if (tab === 'strip') return [S.strips[track], attr];
    if (tab === 'master') return [S.strips.master, attr]; if (tab === 'play') return [play, attr];
    return null;
  }
  function get(bind, track) { const t = target(bind, track); return t && t[0] ? t[0][t[1]] : 0; }
  function range(bind) {
    const p = PAR[bind.replace(/^master\./, 'strip.')] || { min: 0, max: 1, curve: 'lin' };
    return { min: +p.min, max: +p.max, curve: p.curve, choices: (p.choices || '').split('|').filter(Boolean), unit: p.unit || '' };
  }
  function clamp(bind, v) {
    const r = range(bind);
    if (r.curve === 'choice') return r.choices.map(num).includes(num(v)) ? num(v) : null;
    if (!PAR[bind.replace(/^master\./, 'strip.')] && typeof v === 'string') return v;
    v = +v; if (!isFinite(v)) return null; if (r.curve === 'bool') return v ? 1 : 0;
    return isFinite(r.min) && isFinite(r.max) ? Math.min(r.max, Math.max(r.min, v)) : v;
  }
  function set(bind, v, track, quiet) {
    const t = target(bind, track); if (!t || !t[0]) return; v = clamp(bind, v); if (v === null) return;
    const old = t[0][t[1]]; if (old === v) return;
    if (bind.startsWith('macro.')) { S.macro[t[1]] = v; return applyMacro(t[1], quiet); }
    if (bind.startsWith('play.')) { play[t[1]] = v; engine.live(); return changed(bind); }
    const tr = track || st.focus, rowName = bind.replace(/^(inst|strip)/, '$1:' + tr);
    // touching a dial that an automation lane owns while the song plays writes a point on the lane (touch automation)
    const lane = bind.startsWith('inst.') || bind.startsWith('strip.') ? tr + '.' + t[1] : bind;
    if (st.playing && R.automation.some(a => a.param === lane)) {
      const bar = Math.round(st.pos * 4) / 4, hit = R.automation.find(a => a.param === lane && +a.bar === bar);
      st.touched[lane] = performance.now();
      if (hit) edit({ op: 'row', row: hit, from: { value: hit.value }, to: { value: String(v) }, what: 'auto' }, quiet);
      else edit({ op: 'add', table: 'automation', row: { param: lane, bar: String(bar), value: String(v) }, what: 'auto' }, quiet);
    }
    edit({ op: 'set', obj: t[0], attr: t[1], from: old, to: v, row: rowName, what: bind }, quiet);
  }
  function applyMacro(m, quiet) {
    const u = S.macro[m], ops = [];
    for (const r of (R.macros || []).filter(r => r.macro === m)) {
      const [tab, rest] = r.target.split(':'), [tr, attr] = rest.split('.'), obj = tab === 'inst' ? S.inst[tr] : S.strips[tr]; if (!obj) continue;
      const v = +(+r.from + (+r.to - +r.from) * u).toFixed(3); ops.push({ op: 'set', obj, attr, from: obj[attr], to: v, row: r.target });
    }
    edit({ op: 'group', ops, what: 'macro.' + m }, quiet);
  }
  const to01 = (b, v) => { const r = range(b); if (r.curve === 'choice') return Math.max(0, r.choices.map(num).indexOf(num(v))) / Math.max(1, r.choices.length - 1);
    if (r.curve === 'log') return Math.log(v / r.min) / Math.log(r.max / r.min); return (v - r.min) / ((r.max - r.min) || 1); };
  const from01 = (b, u) => { u = Math.min(1, Math.max(0, u)); const r = range(b);
    if (r.curve === 'choice') return num(r.choices[Math.round(u * (r.choices.length - 1))]);
    if (r.curve === 'bool') return u > .5 ? 1 : 0;
    if (r.curve === 'log') return +(r.min * Math.pow(r.max / r.min, u)).toPrecision(4); return +(r.min + u * (r.max - r.min)).toFixed(3); };
  function nudge(b, d, track) { const r = range(b);   // one detent for a choice, a small turn for anything else
    if (r.curve === 'choice') { const i = r.choices.map(num).indexOf(num(get(b, track))); return set(b, r.choices[Math.max(0, Math.min(r.choices.length - 1, i + Math.sign(d)))], track); }
    set(b, from01(b, to01(b, get(b, track)) + d), track); }

  // ---------- timing: meter, groove, swing
  const spb = () => ({ '3/4': 12, '6/8': 12, '7/8': 14 })[S.song.meter] || 16;
  const stepSec = (s) => 60 / (s || S.song).tempo / 4;
  const groove = () => { const g = (R.grooves || []).find(g => g.groove === S.song.groove) || { offsets: '', weights: '' };
    return { off: g.offsets.split(' ').map(Number), w: g.weights.split(' ').map(Number) }; };
  // a seeded random per note and pass, so probability and the arp's random order are the same in every render
  const rnd = (a, b) => { let h = (a * 374761393 + b * 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

  // ---------- the song as events, cached per pattern and rebuilt when notes change
  let NOTES = null;
  function dirty() { NOTES = null; peaksSoon(); }
  function notesOf(p) {
    if (!NOTES) { NOTES = {}; R.notes.forEach((n, i) => (NOTES[n.pattern] = NOTES[n.pattern] || []).push({ step: +n.step, len: +n.len, pitch: +n.pitch, vel: +n.vel,
      prob: n.prob === '' || n.prob == null ? 1 : +n.prob, ratchet: +n.ratchet || 1, i, row: n })); }
    return NOTES[p] || [];
  }
  function eventsInBar(bar, scene) {
    const ev = [], trs = tracks();
    if (scene) { const sc = R.scenes.find(s => s.scene === scene); if (sc) for (const t of trs) if (sc[t.track]) for (const nt of notesOf(sc[t.track])) ev.push({ track: t.track, ...nt }); return ev; }
    for (const c of R.clips) { if (!trs.find(t => t.track === c.track)) continue; const b0 = +c.bar, b1 = b0 + +c.bars;
      if (bar >= b0 && bar < b1 && c.mute !== '1') for (const nt of notesOf(c.pattern)) if (nt.step < spb()) ev.push({ track: c.track, ...nt }); }
    return ev;
  }
  function autoAt(param, barF) {
    const pts = R.automation.filter(a => a.param === param).map(a => [+a.bar, +a.value]).sort((a, b) => a[0] - b[0]);
    if (!pts.length) return null; if (barF <= pts[0][0]) return pts[0][1];
    for (let i = 1; i < pts.length; i++) if (barF <= pts[i][0]) { const [b0, v0] = pts[i - 1], [b1, v1] = pts[i]; return v0 + (v1 - v0) * (barF - b0) / ((b1 - b0) || 1); }
    return pts[pts.length - 1][1];
  }
  function automate(barF, s, live) {   // writes lane values into a state (the live one, or a render's copy)
    for (const p of new Set(R.automation.map(a => a.param))) {
      if (live && st.touched[p] && performance.now() - st.touched[p] < 400) continue;
      const v = autoAt(p, barF); if (v == null) continue; const [tab, attr] = p.split('.');
      if (tab === 'song') s.song[attr] = v; else if (tab === 'master') s.strips.master[attr] = v;
      else if (bindOf(p).startsWith('inst.') && s.inst[tab]) s.inst[tab][attr] = v; else if (s.strips[tab]) s.strips[tab][attr] = v;
    }
  }

  // ---------- the sound engine
  let AC = null, tapDest = null;
  const engine = { nodes: {}, apply() { if (AC && engine.nodes.master) applyAll(engine.nodes, AC, S); }, live() { if (AC && engine.nodes.bend) liveCtl(engine.nodes, AC); } };
  const NOISE = new WeakMap();
  function noiseBuf(ac) { if (NOISE.has(ac)) return NOISE.get(ac); const b = ac.createBuffer(1, ac.sampleRate, ac.sampleRate), d = b.getChannelData(0); let s = 3;
    for (let i = 0; i < d.length; i++) d[i] = ((s = (s * 16807) % 2147483647) / 2147483647) * 2 - 1; NOISE.set(ac, b); return b; }
  function impulse(ac, secs) { const len = Math.max(1, Math.floor(ac.sampleRate * secs)), ir = ac.createBuffer(2, len, ac.sampleRate); let seed = 7;
    for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); for (let i = 0; i < len; i++) d[i] = (((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1) * Math.pow(1 - i / len, 3); } return ir; }
  function unit(ac, row) {   // one insert effect: input and output nodes
    const i = ac.createGain(), o = ac.createGain(), dry = ac.createGain(), wet = ac.createGain(); i.connect(dry).connect(o); wet.connect(o);
    let fx; const a = +row.amount;
    if (row.unit === 'drive') { fx = ac.createWaveShaper(); const k = 1 + a * 40, c = new Float32Array(1024); for (let j = 0; j < 1024; j++) { const x = j / 512 - 1; c[j] = Math.tanh(k * x) / Math.tanh(k); } fx.curve = c; }
    else if (row.unit === 'crush') { fx = ac.createWaveShaper(); const lv = Math.max(2, Math.round(32 * (1 - a))), c = new Float32Array(1024); for (let j = 0; j < 1024; j++) c[j] = Math.round((j / 512 - 1) * lv) / lv; fx.curve = c; }
    else if (row.unit === 'filter') { fx = ac.createBiquadFilter(); fx.type = 'lowpass'; fx.frequency.value = 200 * Math.pow(60, 1 - a); }
    else { fx = ac.createGain(); const lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = row.unit === 'chorus' ? .8 : .3; lfo.start(); lfo.connect(lg);
      if (row.unit === 'chorus') { const d = ac.createDelay(.05); d.delayTime.value = .015; lg.gain.value = .006 * (.3 + a); lg.connect(d.delayTime); fx.connect(d); fx.out = d; }
      else { let last = fx; for (let s = 0; s < 4; s++) { const ap = ac.createBiquadFilter(); ap.type = 'allpass'; ap.frequency.value = 700; lg.connect(ap.frequency); last.connect(ap); last = ap; } lg.gain.value = 600 * (.3 + a); fx.out = last; } }
    i.connect(fx); (fx.out || fx).connect(wet);
    const on = +row.on, replace = ['drive', 'crush', 'filter'].includes(row.unit); dry.gain.value = on && replace ? 0 : 1; wet.gain.value = on ? (replace ? 1 : .7) : 0;
    return { i, o };
  }
  function buildGraph(ac, s) {
    const n = { strip: {}, bus: {} };
    n.master = ac.createGain(); n.comp = ac.createDynamicsCompressor(); n.lim = ac.createDynamicsCompressor(); n.lim.ratio.value = 20; n.lim.attack.value = .002; n.lim.knee.value = 0;
    n.out = ac.createGain(); n.sum = ac.createGain(); n.sum.connect(n.comp).connect(n.lim).connect(n.master).connect(n.out);   // the master level comes after the dynamics, so it sets the loudness
    n.an = ac.createAnalyser(); n.an.fftSize = 2048; n.out.connect(n.an);
    n.split = ac.createChannelSplitter(2); n.anL = ac.createAnalyser(); n.anR = ac.createAnalyser(); n.anL.fftSize = n.anR.fftSize = 512;
    n.out.connect(n.split); n.split.connect(n.anL, 0); n.split.connect(n.anR, 1);
    // loudness: K-weighting (a high shelf and a high-pass, as ITU BS.1770 draws them) feeding its own analyser
    n.kA = ac.createBiquadFilter(); n.kA.type = 'highshelf'; n.kA.frequency.value = 1680; n.kA.gain.value = 4; n.kB = ac.createBiquadFilter(); n.kB.type = 'highpass'; n.kB.frequency.value = 38;
    n.kAn = ac.createAnalyser(); n.kAn.fftSize = 2048; n.out.connect(n.kA).connect(n.kB).connect(n.kAn);
    n.out.connect(ac.destination); if (tapDest && ac === AC) n.out.connect(tapDest);   // what you hear, for recording the walkthrough
    n.rev = ac.createConvolver(); n.rev.buffer = impulse(ac, s.fx.rev_size || 2.2); n.revSize = s.fx.rev_size; n.revOut = ac.createGain(); n.rev.connect(n.revOut).connect(n.sum);
    n.dly = ac.createDelay(4); n.dlyFb = ac.createGain(); n.dlyOut = ac.createGain(); n.dly.connect(n.dlyFb).connect(n.dly); n.dly.connect(n.dlyOut).connect(n.sum);
    // live controls that reach notes already sounding: bend and vibrato into every oscillator, the ribbon into the focused track's filters
    n.bend = ac.createConstantSource(); n.bend.offset.value = 0; n.bend.start();
    n.vib = ac.createOscillator(); n.vib.frequency.value = 5.5; n.vibG = ac.createGain(); n.vibG.gain.value = 0; n.vib.connect(n.vibG); n.vib.start();
    for (const b of new Set(tracks().map(t => t.bus).filter(b => b && b !== 'master'))) { const g = ac.createGain(); g.connect(n.sum); n.bus[b] = g; }
    for (const t of tracks()) {
      const x = {}; x.in = ac.createGain(); x.rib = ac.createConstantSource(); x.rib.offset.value = 0; x.rib.start();
      x.low = ac.createBiquadFilter(); x.low.type = 'lowshelf'; x.low.frequency.value = 180;
      x.mid = ac.createBiquadFilter(); x.mid.type = 'peaking'; x.mid.frequency.value = 1200; x.mid.Q.value = .8;
      x.high = ac.createBiquadFilter(); x.high.type = 'highshelf'; x.high.frequency.value = 5000;
      x.comp = ac.createDynamicsCompressor(); x.comp.threshold.value = -18; x.comp.ratio.value = 3;
      x.duck = ac.createGain(); x.gain = ac.createGain(); x.pan = ac.createStereoPanner(); x.meter = ac.createAnalyser(); x.meter.fftSize = 256;
      x.rev = ac.createGain(); x.dly = ac.createGain();
      let last = x.in; for (const r of (R.inserts || []).filter(r => r.strip === t.track).sort((a, b) => +a.slot - +b.slot)) { const u = unit(ac, r); last.connect(u.i); last = u.o; }
      last.connect(x.low).connect(x.mid).connect(x.high).connect(x.comp).connect(x.duck).connect(x.gain).connect(x.pan);
      x.pan.connect(n.bus[t.bus] || n.sum); x.pan.connect(x.meter); x.pan.connect(x.rev).connect(n.rev); x.pan.connect(x.dly).connect(n.dly);
      n.strip[t.track] = x;
    }
    return n;
  }
  function applyAll(n, ac, s, at) {
    const now = at == null ? ac.currentTime : at, trs = tracks(), anySolo = trs.some(t => s.strips[t.track] && s.strips[t.track].solo);
    const put = (p, v) => at == null ? p.setTargetAtTime(v, now, .01) : p.setValueAtTime(v, now);
    for (const t of trs) { const x = n.strip[t.track], v = s.strips[t.track]; if (!x || !v) continue; const on = !v.mute && (!anySolo || v.solo);
      put(x.gain.gain, on ? v.gain : 0); x.pan.pan.setValueAtTime(v.pan, now); x.low.gain.setValueAtTime(v.low, now); x.mid.gain.setValueAtTime(v.mid, now);
      x.high.gain.setValueAtTime(v.high, now); x.rev.gain.setValueAtTime(v.rev, now); x.dly.gain.setValueAtTime(v.dly, now); }
    for (const b in n.bus) if (s.strips[b]) put(n.bus[b].gain, s.strips[b].mute ? 0 : s.strips[b].gain);
    put(n.master.gain, s.strips.master.gain);
    n.comp.threshold.setValueAtTime(s.fx.comp_thresh, now); n.comp.ratio.setValueAtTime(s.fx.comp_ratio, now); n.lim.threshold.setValueAtTime(s.fx.lim_thresh, now);
    n.dly.delayTime.setValueAtTime(Math.min(3.9, 60 / s.song.tempo * s.fx.dly_time), now); n.dlyFb.gain.setValueAtTime(Math.min(.9, s.fx.dly_fb), now);
    if (n.revSize !== s.fx.rev_size && at == null) { n.revSize = s.fx.rev_size; n.rev.buffer = impulse(ac, s.fx.rev_size); }
    n.revOut.gain.setValueAtTime(1 - Math.max(0, play.xfade) * .9, now); n.dlyOut.gain.setValueAtTime(1 + Math.min(0, play.xfade) * .9, now);
  }
  function liveCtl(n, ac) { n.bend.offset.setTargetAtTime(play.bend * 100, ac.currentTime, .01); n.vibG.gain.setTargetAtTime(play.mod * 30, ac.currentTime, .02);
    for (const t of tracks()) if (n.strip[t.track]) n.strip[t.track].rib.offset.setTargetAtTime(t.track === st.focus ? play.ribbon * 4000 : 0, ac.currentTime, .02); }

  function drum(ac, out, pitch, t, vel) {   // each drum is a row in drumkit.csv: a tone that falls in pitch, filtered noise, or both
    const k = (R.drumkit || []).find(r => +r.pitch === pitch) || (R.drumkit || []).find(r => +r.pitch === 37); if (!k) return;
    const v = vel / 127, dur = +k.dur || .1, env = (g, lvl, d) => { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(lvl, t + .002); g.gain.exponentialRampToValueAtTime(.001, t + d); };
    if (+k.tone_level) { const g = ac.createGain(), o = ac.createOscillator(); g.connect(out); o.frequency.setValueAtTime(+k.tone_from, t);
      o.frequency.exponentialRampToValueAtTime(+k.tone_to, t + (+k.tone_time || .1)); env(g, v * +k.tone_level, k.noise_filter ? Math.min(dur, .12) : dur); o.connect(g); o.start(t); o.stop(t + dur + .05); }
    if (k.noise_filter) { const g = ac.createGain(), src = ac.createBufferSource(), f = ac.createBiquadFilter(); g.connect(out); src.buffer = noiseBuf(ac); src.connect(f).connect(g);
      f.type = k.noise_filter; f.frequency.value = +k.noise_hz; f.Q.value = +k.noise_q || 1; env(g, v * +k.noise_level, dur);
      if (pitch === 39) { g.gain.setValueAtTime(v * +k.noise_level, t + .012); g.gain.exponentialRampToValueAtTime(.001, t + dur); }
      src.start(t); src.stop(t + dur + .05); }
  }
  const hz = p => 440 * Math.pow(2, (p - 69) / 12);
  const WAVES = new WeakMap();
  function table(ac, name) { const m = WAVES.get(ac) || {}; WAVES.set(ac, m); if (m[name]) return m[name];
    const row = (R.wavetables || []).find(w => w.table === name); const h = row ? row.harmonics.split(' ').map(Number) : [1];
    const re = new Float32Array(h.length + 1), im = new Float32Array([0, ...h]); return (m[name] = ac.createPeriodicWave(re, im)); }
  function sampleBuf(ac, name) {   // a sample is a recipe of partials (samples.csv) or a recording kept in memory
    if (st.samples[name]) return st.samples[name];
    const cache = WAVES.get(ac) || {}; WAVES.set(ac, cache); const key = '_buf_' + name; if (cache[key]) return cache[key];
    const row = (R.samples || []).find(s => s.sample === name); const len = ac.sampleRate * 2, b = ac.createBuffer(1, len, ac.sampleRate), d = b.getChannelData(0);
    const parts = row ? row.recipe.split(' ').map(x => x.split(':')) : [['220', '1']]; const vib = +((parts.find(p => p[0] === 'vib') || [])[1] || 0); let s = 11;
    for (let i = 0; i < len; i++) { const t = i / ac.sampleRate, env = Math.min(1, t * 20) * Math.exp(-t * 1.2); let v = 0;
      for (const [f, a] of parts) { if (f === 'vib') continue; if (f === 'noise') { v += +a * (((s = (s * 16807) % 2147483647) / 2147483647) * 2 - 1); continue; }
        v += +a * Math.sin(2 * Math.PI * +f * t + (vib ? Math.sin(2 * Math.PI * vib * t) * .3 : 0)); }
      d[i] = v * env * .4 * (1 + .5 * Math.sin(2 * Math.PI * 2 * t)); }
    return (cache[key] = b);
  }
  function synth(ac, n, x, ins, pitch, t, dur, vel) {
    const p = pitch + 12 * (+ins.octave || 0);
    const g = ac.createGain(), f = ac.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = ins.res || 0; f.connect(g).connect(x.in);
    f.frequency.setValueAtTime(ins.cutoff || 8000, t); x.rib.connect(f.frequency);
    const end = t + dur + (ins.release || .1) * 1.5 + .05;
    if (ins.lfo_depth > 0) { const l = ac.createOscillator(), lg = ac.createGain(); l.type = ins.lfo_shape || 'sine'; l.frequency.value = ins.lfo_rate; lg.gain.value = ins.lfo_depth;
      l.connect(lg).connect(f.frequency); l.start(t); l.stop(end); }
    let srcs = [];
    if (ins.engine === 'sampler') {   // the sample is cut into equal slices; the note picks the slice, each octave of slices up plays it faster
      const buf = sampleBuf(ac, ins.sample || 'vox'), sl = +ins.slices || 8, slice = ((pitch % sl) + sl) % sl, sd = buf.duration / sl;
      const b = ac.createBufferSource(); b.buffer = buf; b.playbackRate.value = Math.pow(2, Math.floor((pitch - 60) / sl)); b.connect(f); n.bend.connect(b.detune);
      b.start(t, slice * sd, Math.min(sd, dur + (ins.release || .1)));
    } else {
      const mk = (det) => { const o = ac.createOscillator(); if (ins.engine === 'wavetable' && ins.table) o.setPeriodicWave(table(ac, ins.table)); else o.type = ins.wave || 'sawtooth';
        o.frequency.value = hz(p); o.detune.value = det; n.bend.connect(o.detune); n.vibG.connect(o.detune); o.connect(f); return o; };
      srcs = [mk(0)]; if (ins.detune) srcs.push(mk(ins.detune));
      if (ins.engine === 'fm') { const m = ac.createOscillator(), mg = ac.createGain(); m.frequency.value = hz(p) * (ins.fm_ratio || 2);
        mg.gain.setValueAtTime(ins.fm_index || 0, t); mg.gain.setTargetAtTime((ins.fm_index || 0) * .3, t, Math.max(.01, ins.decay || .1)); m.connect(mg); srcs.forEach(o => mg.connect(o.frequency)); m.start(t); m.stop(end); }
    }
    const peak = vel / 127 * .32 / Math.max(1, srcs.length), a = Math.max(.001, ins.attack || .005), d = Math.max(.01, ins.decay || .1), s = ins.sustain === '' || ins.sustain == null ? .7 : ins.sustain;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.setTargetAtTime(peak * s, t + a, d / 3);
    g.gain.setValueAtTime(peak * s, t + Math.max(a, dur)); g.gain.setTargetAtTime(0, t + Math.max(a, dur), Math.max(.01, ins.release || .1) / 3);
    srcs.forEach(o => { o.start(t); o.stop(end); });
  }
  function voice(ac, n, s, track, pitch, t, dur, vel) {
    const tr = R.tracks.find(x => x.track === track), x = n.strip[track]; if (!tr || !x || !isFinite(pitch) || !isFinite(t)) return;
    if (tr.kind === 'drums') drum(ac, x.in, pitch, t, vel); else synth(ac, n, x, s.inst[track] || {}, pitch, t, dur, vel);
  }
  function duck(n, s, t) {   // the kick pushes ducked strips down (sidechain); their gain-reduction meters show it
    for (const tr of tracks()) { const v = s.strips[tr.track], x = n.strip[tr.track]; if (!v || !v.duck || !x) continue; const g = x.duck.gain;
      g.cancelScheduledValues(t); g.setValueAtTime(1 - v.duck * .8, t); g.setTargetAtTime(1, t + .03, .09); x.ducked = t; }
  }
  // everything that happens on one step, for the live player and the offline render alike
  function playStep(ac, n, s, k, t, scene, pass) {
    const per = spb(), bar = Math.floor(k / per), step = k % per, ss = stepSec(s.song), g = groove();
    const swung = (s.song.swing - 50) / 50 * ss * (step % 2) + (g.off[step % 16] || 0) * ss, hz = +s.song.humanize || 0;
    const evs = eventsInBar(bar, scene).filter(e => e.step === step);
    for (const tr of new Set(evs.map(e => e.track))) {
      const trow = R.tracks.find(x => x.track === tr) || {}, lean = trow.swing === '0' ? 0 : swung;   // a track whose swing row is 0 stays straight
      const ins = s.inst[tr] || {}, mine = evs.filter(e => e.track === tr), kind = trow.kind;
      if (ins.arp && ins.arp !== 'off' && mine.length > 1 && kind !== 'drums') {
        let ord = mine.map(e => e.pitch).sort((a, b) => a - b); if (ins.arp === 'down') ord.reverse(); if (ins.arp === 'updown') ord = ord.concat(ord.slice(1, -1).reverse());
        const rate = +ins.arp_rate || 1, cnt = Math.max(1, Math.round(Math.max(...mine.map(e => e.len)) * rate)), dt = ss / rate;
        for (let i = 0; i < cnt; i++) { const p = ins.arp === 'random' ? ord[Math.floor(rnd(k * 31 + i, pass) * ord.length)] : ord[i % ord.length];
          voice(ac, n, s, tr, p, t + lean + i * dt, dt * .9, mine[0].vel); }
        continue; }
      for (const e of mine) { if (e.prob < 1 && rnd(k * 131 + e.i, pass) > e.prob) continue;
        const r = Math.max(1, e.ratchet), dt = e.len * ss / r, hv = hz ? 1 + (rnd(k * 977 + e.i, pass + 7) - .5) * hz * .4 : 1;   // humanize: seeded, so renders repeat
        const ht = hz ? (rnd(k * 613 + e.i, pass + 11) - .5) * hz * .16 * ss : 0, vel = Math.max(1, Math.min(127, Math.round(e.vel * (g.w[step % 16] || 1) * hv)));
        for (let j = 0; j < r; j++) voice(ac, n, s, tr, e.pitch, t + Math.max(0, lean + ht) + j * dt, dt * (r > 1 ? .8 : 1), vel);
        if (kind === 'drums' && e.pitch === 36) duck(n, s, t + lean); }
    }
    return evs;
  }

  // ---------- the live player: look ahead 0.12 s, whole steps at a time
  let nextStep = 0, nextT = 0, timer = null, countLeft = 0;
  function ensure() { if (!AC) { AC = new (window.AudioContext || window.webkitAudioContext)(); engine.nodes = buildGraph(AC, S); applyAll(engine.nodes, AC, S); liveCtl(engine.nodes, AC); } if (AC.resume) AC.resume(); }
  function rebuild() { if (!AC) return; const was = st.playing; if (was) stop(true); try { engine.nodes.out.disconnect(); } catch (e) { /* already gone */ }
    engine.nodes = buildGraph(AC, S); applyAll(engine.nodes, AC, S); liveCtl(engine.nodes, AC); if (was) start(); }
  function start() {
    ensure(); if (st.playing) return; st.playing = true; st.gen++;
    st.pos = Math.max(0, Math.min(S.song.bars - 1e-6, st.pos || 0)); nextStep = Math.round(st.pos * spb()); nextT = AC.currentTime + .05;
    countLeft = st.rec && !st.scene ? (+S.song.countin || 0) * spb() : 0; st.stepAt = null;
    timer = setInterval(tick, 25); tick(); changed('play');
  }
  function stop(keep) { st.playing = false; st.gen++; clearInterval(timer); timer = null; countLeft = 0; if (!keep) changed('play'); }
  function tick() {
    const gen = st.gen;
    while (st.playing && nextT < AC.currentTime + .12) {
      if (countLeft > 0) { const c = (+S.song.countin * spb()) - countLeft; if (c % 4 === 0) drum(AC, engine.nodes.sum, c % spb() ? 42 : 46, nextT, c % spb() ? 70 : 110); countLeft--; nextT += stepSec(); continue; }
      const per = spb(), bar = Math.floor(nextStep / per), loopEnd = st.loop && !st.scene ? Math.min(S.song.bars, +S.song.loop_end || S.song.bars) : S.song.bars;
      if (bar >= loopEnd) { if (st.loop || st.scene) { nextStep = st.loop && !st.scene ? Math.round((+S.song.loop_start || 0) * per) : 0; continue; } stop(); st.pos = 0; changed('pos'); return; }
      automate(nextStep / per, S, true); applyAll(engine.nodes, AC, S);
      if (st.rec && st.scene && nextStep % per === 0) recordScene(bar);
      playStep(AC, engine.nodes, S, nextStep, nextT, st.scene, 0);
      if (st.metro && nextStep % 4 === 0) drum(AC, engine.nodes.sum, nextStep % per ? 42 : 46, nextT, nextStep % per ? 60 : 100);
      const at = nextT, ns = nextStep; setTimeout(() => { if (st.gen !== gen) return; st.pos = ns / per; st.stepAt = { step: ns, t: at }; changed('pos'); }, Math.max(0, (at - AC.currentTime) * 1000));
      nextT += stepSec(); nextStep++;
    }
  }
  function seek(bar) { bar = +bar; if (!isFinite(bar)) return; st.pos = Math.max(0, Math.min(S.song.bars - 1e-6, bar));
    if (st.playing) { st.gen++; nextStep = Math.round(st.pos * spb()); nextT = AC.currentTime + .03; } changed('pos'); }

  // ---------- the offline render: the same steps into an OfflineAudioContext, on a copy of the state, lanes and all
  async function render(opts) {
    opts = opts || {}; const s = JSON.parse(JSON.stringify(S)), sr = 44100;
    if (opts.solo) for (const t of R.tracks) if (s.strips[t.track]) { s.strips[t.track].solo = t.track === opts.solo ? 1 : 0; s.strips[t.track].mute = 0; }
    const per = spb(), steps = Math.max(1, S.song.bars * per); let len = 2;
    { const c = JSON.parse(JSON.stringify(s)); for (let k = 0; k < steps; k++) { automate(k / per, c); len += stepSec(c.song); } }
    const ac = new OfflineAudioContext(2, Math.ceil(len * sr), sr), n = buildGraph(ac, s); applyAll(n, ac, s, 0);
    let t = 0; for (let k = 0; k < steps; k++) { automate(k / per, s); applyAll(n, ac, s, t); playStep(ac, n, s, k, t, null, 1); t += stepSec(s.song); }
    const buf = await ac.startRendering();
    let pk = 0; for (let c = 0; c < buf.numberOfChannels; c++) { const d = buf.getChannelData(c); for (let i = 0; i < d.length; i++) pk = Math.max(pk, Math.abs(d[i])); }
    buf.peak = pk; if (pk > .989 && !opts.raw) { const g = .989 / pk; for (let c = 0; c < buf.numberOfChannels; c++) { const d = buf.getChannelData(c); for (let i = 0; i < d.length; i++) d[i] *= g; } buf.trimmed = 20 * Math.log10(g); }
    return buf;
  }
  function kweight(d, sr) {   // the two K filters as biquads (BS.1770 coefficients, given at 48 kHz; close enough at 44.1 kHz)
    const bq = (x, b0, b1, b2, a1, a2) => { const y = new Float32Array(x.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = 0; i < x.length; i++) { const v = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; } return y; };
    return bq(bq(d, 1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585), 1, -2, 1, -1.99004745483398, 0.99007225036621);
  }
  function loudness(buf) {   // integrated loudness, gated at -70 LUFS absolute and -10 relative (BS.1770)
    const sr = buf.sampleRate, blk = Math.floor(sr * .4), hop = Math.floor(sr * .1), chans = [...Array(buf.numberOfChannels)].map((_, c) => kweight(buf.getChannelData(c), sr)), ms = [];
    for (let i = 0; i + blk <= chans[0].length; i += hop) { let z = 0; for (const d of chans) { let a = 0; for (let j = i; j < i + blk; j++) a += d[j] * d[j]; z += a / blk; } ms.push(z); }
    const L = z => -0.691 + 10 * Math.log10(z || 1e-12); let g = ms.filter(z => L(z) > -70); if (!g.length) return -70;
    const rel = L(g.reduce((a, b) => a + b, 0) / g.length) - 10; g = g.filter(z => L(z) > rel); return L(g.reduce((a, b) => a + b, 0) / g.length);
  }
  function wav(buf) {
    const ch = buf.numberOfChannels, n = buf.length, b = new DataView(new ArrayBuffer(44 + n * ch * 2));
    const w = (o, s) => [...s].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
    w(0, 'RIFF'); b.setUint32(4, 36 + n * ch * 2, true); w(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, ch, true);
    b.setUint32(24, buf.sampleRate, true); b.setUint32(28, buf.sampleRate * ch * 2, true); b.setUint16(32, ch * 2, true); b.setUint16(34, 16, true); w(36, 'data'); b.setUint32(40, n * ch * 2, true);
    const d = [...Array(ch)].map((_, c) => buf.getChannelData(c)); let o = 44;
    for (let i = 0; i < n; i++) for (let c = 0; c < ch; c++) { b.setInt16(o, Math.max(-1, Math.min(1, d[c][i])) * 32767, true); o += 2; }
    return new Blob([b], { type: 'audio/wav' });
  }
  function download(blob, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove(); }
  const fileName = ext => String(S.song.title || 'groovy').replace(/[^\w-]+/g, '-').toLowerCase() + ext;

  // ---------- MIDI files: the song's clips written as a type-1 file, and a file read back into pattern and clip rows
  function midiOut() {
    const tpq = 96, per = spb(), vlq = v => { const o = [v & 127]; while ((v >>= 7)) o.unshift((v & 127) | 128); return o; };
    const trk = ev => { ev.sort((a, b) => a.t - b.t || a.on - b.on); let last = 0; const out = []; for (const e of ev) { out.push(...vlq(Math.round(e.t - last)), ...e.d); last = Math.round(e.t); } out.push(0, 0xff, 0x2f, 0); return out; };
    const head = [...'MThd'].map(c => c.charCodeAt(0)).concat([0, 0, 0, 6, 0, 1, 0, tracks().length + 1, 0, tpq]);
    const us = Math.round(60e6 / S.song.tempo), sig = { '4/4': [4, 2], '3/4': [3, 2], '6/8': [6, 3], '7/8': [7, 3] }[S.song.meter] || [4, 2];
    const chunks = [trk([{ t: 0, on: 0, d: [0xff, 0x51, 3, us >> 16 & 255, us >> 8 & 255, us & 255] }, { t: 0, on: 0, d: [0xff, 0x58, 4, sig[0], sig[1], 24, 8] }])];
    tracks().forEach((t, ti) => { const ch = t.kind === 'drums' ? 9 : ti % 9, ev = [];
      const name = [...t.name].map(c => c.charCodeAt(0) & 127); ev.push({ t: 0, on: 0, d: [0xff, 3, name.length, ...name] });
      for (const c of R.clips.filter(c => c.track === t.track)) for (let b = 0; b < +c.bars; b++) for (const nt of notesOf(c.pattern)) { const at = ((+c.bar + b) * per + nt.step) * tpq / 4;
        ev.push({ t: at, on: 1, d: [0x90 | ch, nt.pitch & 127, nt.vel & 127] }, { t: at + Math.max(1, nt.len * tpq / 4 - 1), on: 0, d: [0x80 | ch, nt.pitch & 127, 0] }); }
      chunks.push(trk(ev)); });
    const bytes = [...head]; for (const c of chunks) bytes.push(...[...'MTrk'].map(c => c.charCodeAt(0)), c.length >>> 24, c.length >> 16 & 255, c.length >> 8 & 255, c.length & 255, ...c);
    return new Uint8Array(bytes);
  }
  function midiIn(bytes) {   // each track of the file becomes one pattern per distinct bar, placed as clips on the matching track
    const d = bytes, rd = (o, n) => { let v = 0; for (let i = 0; i < n; i++) v = v * 256 + d[o + i]; return v; };
    if (String.fromCharCode(...d.slice(0, 4)) !== 'MThd') throw new Error('not a MIDI file');
    const tpq = rd(12, 2), per = spb(), ops = []; let o = 14, ti = 0;
    while (o + 8 <= d.length) { const len = rd(o + 4, 4), end = o + 8 + len; let p = o + 8, t = 0, run = 0; const on = {}, notes = [];
      while (p < end) { let v = 0, b; do { b = d[p++]; v = (v << 7) | (b & 127); } while (b & 128); t += v; let s = d[p]; if (s & 128) { p++; run = s; } else s = run;
        if (s === 0xff) { const l = d[p + 1]; p += 2 + l; continue; } if (s === 0xf0 || s === 0xf7) { let l = 0; do { b = d[p++]; l = (l << 7) | (b & 127); } while (b & 128); p += l; continue; }
        const hi = s & 0xf0, a = d[p], c = d[p + 1]; p += (hi === 0xc0 || hi === 0xd0) ? 1 : 2;
        if (hi === 0x90 && c) on[a] = [t, c]; else if ((hi === 0x80 || hi === 0x90) && on[a]) { notes.push({ at: on[a][0], len: t - on[a][0], pitch: a, vel: on[a][1] }); delete on[a]; } }
      o = end; if (!notes.length) continue; ti++;
      const trs = tracks(), tr = trs[Math.min(trs.length - 1, ti - 1)] || trs[0], bars = {};
      for (const nt of notes) { const s16 = Math.round(nt.at / tpq * 4), bar = Math.floor(s16 / per); (bars[bar] = bars[bar] || []).push({ step: s16 % per, len: Math.max(1, Math.round(nt.len / tpq * 4)), pitch: nt.pitch, vel: nt.vel }); }
      const seen = {}; for (const bar in bars) { const key = JSON.stringify(bars[bar]); let pat = seen[key];
        if (!pat) { pat = seen[key] = 'mid' + ti + '_' + bar; for (const nt of bars[bar]) ops.push({ op: 'add', table: 'notes', row: { pattern: pat, step: String(nt.step), len: String(nt.len), pitch: String(nt.pitch), vel: String(nt.vel), prob: '1', ratchet: '1' } }); }
        ops.push({ op: 'add', table: 'clips', row: { clip: 'm' + ti + '_' + bar, track: tr.track, pattern: pat, bar: String(bar), bars: '1' } }); } }
    edit({ op: 'group', ops, what: 'midi-in' }); return ops.length;
  }

  // ---------- the project file is the rows: save as JSON, open it back, and keep a copy in the browser as you go
  const TABLES = ['song', 'fx', 'tracks', 'instruments', 'strips', 'notes', 'clips', 'automation', 'scenes', 'markers', 'inserts', 'macros'];
  const strRows = o => Object.values(o).map(r => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, String(v)])));
  function snapshot() { const out = { format: 'groovy-rows/1' }; for (const t of TABLES) out[t] = R[t];
    out.song = Object.entries(S.song).map(([key, value]) => ({ key, value: String(value) })); out.fx = Object.entries(S.fx).map(([key, value]) => ({ key, value: String(value) }));
    out.instruments = strRows(S.inst); out.strips = strRows(S.strips); return out; }
  function restore(o) { if (!o || o.format !== 'groovy-rows/1') throw new Error('not a Groovy project');
    for (const t of TABLES) if (Array.isArray(o[t])) R[t] = o[t];
    S.song = numify(Object.fromEntries(R.song.map(r => [r.key, r.value]))); S.fx = numify(Object.fromEntries(R.fx.map(r => [r.key, r.value])));
    S.inst = Object.fromEntries(R.instruments.map(r => [r.track, numify(r)])); S.strips = Object.fromEntries(R.strips.map(r => [r.strip, numify(r)]));
    st.edits = []; st.undone = []; dirty(); rebuild(); changed('all'); }
  let saveT = null; function autosave() { clearTimeout(saveT); saveT = setTimeout(() => { try { localStorage.setItem('groovy-ride-autosave', JSON.stringify(snapshot())); } catch (e) { /* private mode */ } }, 800); }

  // ---------- recording: played notes go into the pattern under the playhead (quantised to the step); the last minute is kept for Capture
  function played(track, pitch, vel) {
    const now = AC ? AC.currentTime : 0; st.capture.push({ track, pitch, vel, t: now }); st.capture = st.capture.filter(c => now - c.t < 60);
    if (!(st.rec && st.playing && !st.scene && countLeft <= 0 && st.stepAt)) return;
    if (R.tracks.some(t => t.arm === '1') && (R.tracks.find(t => t.track === track) || {}).arm !== '1') return;   // record-arm: armed tracks only
    const per = spb(), k = st.stepAt.step + Math.round((now - st.stepAt.t) / stepSec()), bar = Math.floor(k / per), step = ((k % per) + per) % per;
    let clip = R.clips.find(c => c.track === track && +c.bar <= bar && +c.bar + +c.bars > bar);
    const ops = []; if (!clip) { const pat = 'rec_' + track + '_' + bar; clip = { clip: 'r' + Date.now().toString(36), track, pattern: pat, bar: String(bar), bars: '1' }; ops.push({ op: 'add', table: 'clips', row: clip }); }
    if (!notesOf(clip.pattern).some(n => n.step === step && n.pitch === pitch)) ops.push({ op: 'add', table: 'notes', row: { pattern: clip.pattern, step: String(step), len: '1', pitch: String(pitch), vel: String(vel), prob: '1', ratchet: '1' } });
    if (ops.length) edit({ op: 'group', ops, what: 'rec' });
  }
  function capture() {
    const c = st.capture.filter(x => x.track === st.focus); if (!c.length) return 0; const ss = stepSec(), t0 = c[0].t, pat = 'cap_' + Date.now().toString(36), ops = [], per = spb(); let maxk = 0;
    for (const x of c) { const k = Math.round((x.t - t0) / ss); maxk = Math.max(maxk, k); ops.push({ op: 'add', table: 'notes', row: { pattern: pat, step: String(k % per), len: '1', pitch: String(x.pitch), vel: String(x.vel), prob: '1', ratchet: '1' } }); }
    ops.push({ op: 'add', table: 'clips', row: { clip: 'cap' + Date.now().toString(36), track: st.focus, pattern: pat, bar: String(Math.floor(st.pos)), bars: String(Math.max(1, Math.ceil((maxk + 1) / per))) } });
    edit({ op: 'group', ops, what: 'capture' }); return c.length;
  }
  function recordScene(bar) {
    const sc = R.scenes.find(s => s.scene === st.scene); if (!sc || bar >= S.song.bars) return; const ops = [];
    for (const t of tracks()) { for (const c of R.clips.filter(c => c.track === t.track && +c.bar === bar && +c.bars === 1)) ops.push({ op: 'del', table: 'clips', row: c });
      if (sc[t.track]) ops.push({ op: 'add', table: 'clips', row: { clip: 'l' + bar + t.track, track: t.track, pattern: sc[t.track], bar: String(bar), bars: '1' } }); }
    edit({ op: 'group', ops, what: 'launch-rec' });
  }
  async function micSample() {
    ensure(); const ins = S.inst[st.focus]; if (!ins || ins.engine !== 'sampler') return 'Pick a sampler track first (Chops)';
    const ms = await navigator.mediaDevices.getUserMedia({ audio: true }); const src = AC.createMediaStreamSource(ms), sp = AC.createScriptProcessor(4096, 1, 1), chunks = [];
    sp.onaudioprocess = e => chunks.push(new Float32Array(e.inputBuffer.getChannelData(0))); src.connect(sp); sp.connect(AC.destination);
    await new Promise(r => setTimeout(r, 2000)); sp.disconnect(); src.disconnect(); ms.getTracks().forEach(t => t.stop());
    const len = chunks.reduce((a, c) => a + c.length, 0), b = AC.createBuffer(1, Math.max(1, len), AC.sampleRate); let o = 0; for (const c of chunks) { b.getChannelData(0).set(c, o); o += c.length; }
    const name = 'rec' + Date.now().toString(36); st.samples[name] = b; edit({ op: 'set', obj: ins, attr: 'sample', from: ins.sample, to: name, row: 'inst:' + st.focus + '.sample', what: 'sample' });
    return 'Recorded ' + (len / AC.sampleRate).toFixed(1) + ' s into ' + st.focus;
  }
  async function loadSample(file) { ensure(); const b = await AC.decodeAudioData(await file.arrayBuffer()); const name = file.name.replace(/\W+/g, '_'); st.samples[name] = b;
    const t = R.tracks.find(t => (S.inst[t.track] || {}).engine === 'sampler'), ins = t && S.inst[t.track];
    if (ins) edit({ op: 'set', obj: ins, attr: 'sample', from: ins.sample, to: name, row: 'inst:' + t.track + '.sample', what: 'sample' }); }
  async function masterIt() {   // render, measure loudness, set the master level for the target, as undoable edits
    const buf = await render({ raw: true }), L = loudness(buf), want = S.fx.target_lufs, gain = Math.pow(10, (want - L) / 20);
    set('master.gain', +Math.max(.1, Math.min(1.2, S.strips.master.gain * gain)).toFixed(3), 'master'); set('fx.lim_thresh', buf.peak * gain > .9 ? -3 : -1);
    return { before: +L.toFixed(1), target: want, gain: S.strips.master.gain };
  }
  async function midiInput() {   // notes from any MIDI input play the focused track; with Learn on, the next controller knob drives the last dial touched
    if (!navigator.requestMIDIAccess) return 'This browser has no Web MIDI';
    const acc = await navigator.requestMIDIAccess(); let n = 0;
    for (const inp of acc.inputs.values()) { n++; inp.onmidimessage = m => { const [s, a, b] = m.data, hi = s & 0xf0;
      if (hi === 0x90 && b) { ensure(); voice(AC, engine.nodes, S, st.focus, a, AC.currentTime, .4, b); played(st.focus, a, b); flash('keys', a); }
      if (hi === 0xb0) { if (st.learn && st.lastBind) { st.midimap[a] = st.lastBind; st.learn = false; changed('learn'); }
        const mm = st.midimap[a]; if (mm) set(mm.bind, from01(mm.bind, b / 127), mm.track); } }; }
    return n + ' MIDI input' + (n === 1 ? '' : 's') + ' listening';
  }

  // ---------- drawing: one renderer per family; a widget row picks the family and gives it numbers
  const css = k => getComputedStyle(document.documentElement).getPropertyValue(k).trim();
  function canvas(el, w, h) { const c = document.createElement('canvas'), d = window.devicePixelRatio || 1; c.width = w * d; c.height = h * d;
    c.style.width = w + 'px'; c.style.height = h + 'px'; el.appendChild(c); const g = c.getContext('2d'); g.scale(d, d); return [c, g]; }
  const SIZE = { s: [46, 50], m: [86, 86], l: [180, 120] };
  // stage 2: a note highway (rhythm-game lanes for the focused track) and a stage (a generative picture from the spectrum)
  function laneOf(pitch, sc) { const pc = ((pitch % 12) + 12) % 12; let best = 0, d = 99; sc.forEach((x, i) => { const dd = Math.min(Math.abs(x - pc), 12 - Math.abs(x - pc)); if (dd < d) { d = dd; best = i; } }); return best; }
  function highway(g, w, h) {
    const t = R.tracks.find(t => t.track === st.focus) || {}, c = clipAt(st.focus), ns = c ? notesOf(c.pattern) : [], per = spb(), sc = scaleOf(), L = sc.length, lw = w / L, hit = h - 26, ahead = 8;
    const cur = (st.pos * per) % per; g.clearRect(0, 0, w, h);
    for (let i = 0; i < L; i++) { g.fillStyle = i % 2 ? 'rgba(255,255,255,.03)' : 'rgba(255,255,255,.06)'; g.fillRect(i * lw, 0, lw, h);
      g.fillStyle = '#9aa3c7'; g.font = '11px system-ui'; g.textAlign = 'center'; g.fillText(NOTE[sc[i]], i * lw + lw / 2, h - 8); }
    g.fillStyle = 'rgba(255,255,255,.7)'; g.fillRect(0, hit, w, 2);
    for (const n of ns) for (const rep of [0, 1]) { const dt = n.step + rep * per - cur; if (dt < -1 || dt > ahead) continue;
      const y = hit - dt * (hit / ahead), len = Math.max(6, n.len * hit / ahead), x = laneOf(n.pitch, sc) * lw;
      g.fillStyle = t.color || '#38e1c4'; g.globalAlpha = dt < 0 ? .4 : .5 + n.vel / 254; g.beginPath(); g.roundRect ? g.roundRect(x + 6, y - len, lw - 12, len, 4) : g.rect(x + 6, y - len, lw - 12, len); g.fill(); g.globalAlpha = 1;
      if (Math.abs(dt) < .35) { g.strokeStyle = '#fff'; g.lineWidth = 2; g.strokeRect(x + 4, hit - 6, lw - 8, 10); } }
    g.fillStyle = '#9aa3c7'; g.textAlign = 'left'; g.fillText((t.name || '') + ' · ' + (c ? c.pattern : 'no clip'), 6, 14); }
  function stage(g, w, h, data, parts, prevLow) {
    g.fillStyle = 'rgba(8,10,22,' + (reduced() ? 1 : .25) + ')'; g.fillRect(0, 0, w, h); if (!data) return;
    const B = 8, bands = [...Array(B)].map((_, b) => { let m = 0; const a = Math.floor(Math.pow(b / B, 2) * data.length * .7), z = Math.floor(Math.pow((b + 1) / B, 2) * data.length * .7);
      for (let i = a; i <= z; i++) m = Math.max(m, data[i]); return m / 255; });
    const cx = w / 2, cy = h / 2, base = R.tracks.map(t => t.color);
    bands.forEach((v, b) => { g.strokeStyle = base[b % base.length] || '#38e1c4'; g.globalAlpha = .35 + v * .65; g.lineWidth = 2 + v * 6; g.beginPath(); g.ellipse(cx, cy, 14 + b * 12 + v * 22, (14 + b * 12 + v * 22) * .62, 0, 0, 7); g.stroke(); });
    g.globalAlpha = 1; const low = bands[0];
    if (!reduced() && low - prevLow.v > .12) for (let i = 0; i < 24; i++) { const a = Math.random() * 7; parts.push({ x: cx, y: cy, vx: Math.cos(a) * (2 + Math.random() * 4), vy: Math.sin(a) * (1.4 + Math.random() * 3), life: 1 }); }
    prevLow.v = low;
    for (let i = parts.length - 1; i >= 0; i--) { const p = parts[i]; p.x += p.vx; p.y += p.vy; p.life -= .03; if (p.life <= 0) { parts.splice(i, 1); continue; }
      g.fillStyle = `rgba(255,209,102,${p.life})`; g.fillRect(p.x, p.y, 3, 3); } }
  const RENDER = {
    rotary(el, row, k) {
      const [w, h] = k.kind === 'jog' ? [70, 70] : k.kind === 'vu_needle' ? [96, 64] : SIZE.s;
      const [c, g] = canvas(el, w, h), arc = +k.arc * Math.PI / 180, steps = +k.steps, bi = k.bipolar === 'yes', full = arc >= 6.28;
      const cx = w / 2, cy = k.kind === 'vu_needle' ? h - 8 : h / 2 - 2, r = Math.min(w, h) / 2 - 7;
      const a0 = k.kind === 'vu_needle' ? -Math.PI / 2 - arc / 2 : Math.PI / 2 + (2 * Math.PI - arc) / 2;
      const targets = k.kind === 'macro' ? (R.macros || []).filter(m => 'macro.' + m.macro === row.binds).length : 0;
      return (u) => { g.clearRect(0, 0, w, h); const acc = css('--acc') || '#38e1c4'; u = +u || 0;
        if (k.kind === 'vu_needle') { g.fillStyle = '#f5ecd2'; g.beginPath(); g.arc(cx, cy, r + 4, Math.PI, 2 * Math.PI); g.fill();
          g.strokeStyle = '#c33'; g.lineWidth = 3; g.beginPath(); g.arc(cx, cy, r - 2, a0 + arc * .75, a0 + arc); g.stroke(); }
        g.lineWidth = 4; g.strokeStyle = (css('--line') || 'rgba(255,255,255,.12)'); g.beginPath(); g.arc(cx, cy, r, a0, a0 + (full ? 2 * Math.PI : arc)); g.stroke();
        if (k.kind !== 'vu_needle' && !full) { g.strokeStyle = k.kind === 'macro' ? '#ffd166' : acc; g.beginPath(); const from = bi ? a0 + arc / 2 : a0, to = a0 + arc * u;
          g.arc(cx, cy, r, Math.min(from, to), Math.max(from, to)); g.stroke(); }
        if (steps) for (let i = 0; i < steps; i++) { const a = a0 + arc * i / (full ? steps : steps - 1); g.fillStyle = 'rgba(255,255,255,.35)'; g.beginPath(); g.arc(cx + Math.cos(a) * (r + 5), cy + Math.sin(a) * (r + 5), 1.4, 0, 7); g.fill(); }
        for (let i = 0; i < targets; i++) { g.fillStyle = '#ffd166'; g.beginPath(); g.arc(cx - (targets - 1) * 4 + i * 8, h - 3, 2, 0, 7); g.fill(); }
        const a = a0 + arc * (full ? (u % 1) : u);
        if (k.kind === 'stepped') { g.fillStyle = '#cfd3f0'; g.font = '9px system-ui'; g.textAlign = 'center'; g.fillText(String(get(row.binds, el.dataset.track)).slice(0, 7), cx, h - 1); }
        if (k.kind === 'jog') { g.fillStyle = '#20243a'; g.beginPath(); g.arc(cx, cy, r - 3, 0, 7); g.fill(); for (let i = 0; i < 12; i++) { const b = a + i * Math.PI / 6;
          g.strokeStyle = 'rgba(255,255,255,.18)'; g.beginPath(); g.moveTo(cx + Math.cos(b) * r * .4, cy + Math.sin(b) * r * .4); g.lineTo(cx + Math.cos(b) * (r - 5), cy + Math.sin(b) * (r - 5)); g.stroke(); } }
        g.strokeStyle = k.kind === 'vu_needle' ? '#222' : '#fff'; g.lineWidth = k.kind === 'vu_needle' ? 1.5 : 2.5; g.beginPath();
        const r0 = k.kind === 'vu_needle' ? 0 : r * .3; g.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0); g.lineTo(cx + Math.cos(a) * (r - 1), cy + Math.sin(a) * (r - 1)); g.stroke(); };
    },
    linear(el, row, k) {
      const vert = ['fader', 'mod_wheel', 'pitch_bend', 'meter', 'gain_reduction', 'lufs'].includes(k.kind);
      const [w, h] = vert ? [k.kind === 'fader' ? 34 : 22, row.area === 'strip' ? 170 : row.size === 'l' ? 120 : 90] : [row.size === 's' ? 70 : 130, 26];
      const [c, g] = canvas(el, w, h), bi = k.bipolar === 'yes', disp = k.input === 'none';
      return (u) => { g.clearRect(0, 0, w, h); const acc = css('--acc') || '#38e1c4'; u = Math.max(0, Math.min(1, +u || 0));
        const L = vert ? h - 8 : w - 8; g.fillStyle = 'rgba(255,255,255,.09)'; vert ? g.fillRect(w / 2 - 3, 4, 6, L) : g.fillRect(4, h / 2 - 3, L, 6);
        if (disp) { const grad = vert ? g.createLinearGradient(0, h, 0, 0) : g.createLinearGradient(0, 0, w, 0);
          grad.addColorStop(0, k.kind === 'gain_reduction' ? '#ffb347' : '#38e1c4'); grad.addColorStop(.75, '#ffd166'); grad.addColorStop(1, '#ff5f6d');
          g.fillStyle = grad; if (k.kind === 'gain_reduction') g.fillRect(w / 2 - 5, 4, 10, L * u); else g.fillRect(w / 2 - 5, 4 + L * (1 - u), 10, L * u);
          if (k.kind === 'lufs') { const tgt = 1 - (S.fx.target_lufs + 40) / 40; g.strokeStyle = '#fff'; g.setLineDash([3, 2]); g.beginPath(); g.moveTo(2, 4 + L * tgt); g.lineTo(w - 2, 4 + L * tgt); g.stroke(); g.setLineDash([]); }
          return; }
        g.fillStyle = acc; if (bi) { const m = L / 2, p = L * u; vert ? g.fillRect(w / 2 - 3, 4 + Math.min(m, L - p), 6, Math.abs(L - p - m)) : g.fillRect(4 + Math.min(m, p), h / 2 - 3, Math.abs(p - m), 6); }
        else vert ? g.fillRect(w / 2 - 3, 4 + L * (1 - u), 6, L * u) : g.fillRect(4, h / 2 - 3, L * u, 6);
        g.fillStyle = k.kind.includes('wheel') || k.kind === 'pitch_bend' ? '#d9dcef' : '#fff';
        if (vert) g.fillRect(w / 2 - (k.kind === 'fader' ? 13 : 10), 4 + L * (1 - u) - 5, k.kind === 'fader' ? 26 : 20, 10);
        else g.fillRect(4 + L * u - 5, h / 2 - (k.kind === 'ribbon' ? 4 : 10), 10, k.kind === 'ribbon' ? 8 : 20); };
    },
    pad(el, row, k) {
      if (k.kind === 'xy_pad') { const [c, g] = canvas(el, 150, 110);
        return (u) => { g.clearRect(0, 0, 150, 110); const acc = css('--acc') || '#38e1c4'; g.strokeStyle = (css('--line') || 'rgba(255,255,255,.12)');
          for (let i = 1; i < 4; i++) { g.beginPath(); g.moveTo(i * 37.5, 0); g.lineTo(i * 37.5, 110); g.moveTo(0, i * 27.5); g.lineTo(150, i * 27.5); g.stroke(); }
          const [x, y] = u; g.fillStyle = acc; g.globalAlpha = .25; g.beginPath(); g.arc(x * 150, (1 - y) * 110, 16, 0, 7); g.fill(); g.globalAlpha = 1; g.beginPath(); g.arc(x * 150, (1 - y) * 110, 6, 0, 7); g.fill(); }; }
      if (k.kind === 'drum_pad') { el.classList.add('pads'); const pads = [[36, 'Kick'], [38, 'Snare'], [39, 'Clap'], [42, 'Hat'], [46, 'Open'], [45, 'Tom'], [49, 'Crash'], [37, 'Rim']];
        const bs = pads.map(([p, n]) => { const b = document.createElement('button'); b.className = 'pad'; b.textContent = n; b.dataset.pitch = p; el.appendChild(b); return b; });
        return (lit) => bs.forEach(b => b.classList.toggle('lit', !!(lit && lit[b.dataset.pitch]))); }
      if (k.kind === 'chord_pad') { el.classList.add('pads'); const box = el;
        return () => { if (box.dataset.key === S.song.key) return; box.dataset.key = S.song.key; box.querySelectorAll('.pad').forEach(b => b.remove());
          chords().forEach(c => { const b = document.createElement('button'); b.className = 'pad chord'; b.textContent = c.name; b.dataset.chord = c.notes.join(' '); box.insertBefore(b, box.querySelector('label')); }); }; }
      const b = document.createElement('button'); b.className = 'btn ' + k.kind; b.textContent = row.label; el.appendChild(b);
      return (on) => b.classList.toggle('on', !!on);
    },
    keys(el, row, k) {
      if (k.kind === 'chord_pad') return RENDER.pad(el, row, k);
      const kb = document.createElement('div'); kb.className = 'kb'; el.appendChild(kb); const keys = {};
      for (let p = 48; p <= 72; p++) { const black = [1, 3, 6, 8, 10].includes(p % 12); const d = document.createElement('div'); d.className = 'key' + (black ? ' black' : ''); d.dataset.pitch = p; kb.appendChild(d); keys[p] = d; }
      return (lit) => { for (const p in keys) keys[p].classList.toggle('lit', !!(lit && lit[p])); };
    },
    number(el, row, k) { const d = document.createElement('div'); d.className = 'num ' + k.kind; el.appendChild(d);
      return (v) => { if (d.isContentEditable) return; d.textContent = k.kind === 'clock' ? clockText(v) : k.kind === 'tap' ? 'TAP' : (typeof v === 'number' ? String(+v.toFixed(1)) : String(v)); }; },
    plot(el, row, k) {
      const big = row.size === 'l', [w, h] = (k.kind === 'highway' || k.kind === 'stage') ? [560, 210] : k.kind === 'goniometer' ? [80, 80] : k.kind === 'eq_curve' ? [130, 36] : k.kind === 'filter_curve' ? [150, 60] : k.kind === 'adsr' ? [150, 70] : [big ? 300 : 150, 70];
      const [c, g] = canvas(el, w, h); let lastGram = 0; const parts = [], prevLow = { v: 0 };
      return (data) => { const acc = css('--acc') || '#38e1c4';
        if (k.kind === 'highway') return highway(g, w, h);
        if (k.kind === 'stage') return stage(g, w, h, data, parts, prevLow);
        if (k.kind === 'spectrogram') { if (!data) return; const now = performance.now(); if (reduced() && now - lastGram < 250) return; lastGram = now;
          const dp = window.devicePixelRatio || 1, img = g.getImageData(dp, 0, c.width - dp, c.height); g.putImageData(img, 0, 0);
          for (let y = 0; y < h; y++) { const i = Math.floor(Math.pow(1 - y / h, 2) * data.length * .7), v = data[i] / 255; g.fillStyle = `hsl(${260 - v * 220},90%,${v * 60}%)`; g.fillRect(w - 1, y, 1, 1); } return; }
        g.clearRect(0, 0, w, h); g.strokeStyle = acc; g.lineWidth = 1.5; g.beginPath();
        if (k.kind === 'scope' && data) data.forEach((v, i) => { const x = i / data.length * w, y = h / 2 + (v - 128) / 128 * h * .45; i ? g.lineTo(x, y) : g.moveTo(x, y); });
        if (k.kind === 'spectrum' && data) { g.fillStyle = acc; for (let i = 0; i < 64; i++) { const j = Math.floor(Math.pow(i / 64, 2) * data.length * .8), v = data[j] / 255; g.fillRect(i * w / 64, h * (1 - v), w / 64 - 1, h * v); } }
        if (k.kind === 'goniometer' && data) { g.fillStyle = acc; const [L, Rr] = data; for (let i = 0; i < L.length; i += 2) { const l = (L[i] - 128) / 128, r = (Rr[i] - 128) / 128; g.fillRect(w / 2 + (l - r) * w * .35, h / 2 - (l + r) * h * .35, 1.5, 1.5); } }
        if (k.kind === 'waveform') { if (data) { g.fillStyle = acc; for (let x = 0; x < w; x++) { const v = data[Math.floor(x / w * data.length)] || 0; g.fillRect(x, h / 2 - v * h / 2, 1, Math.max(1, v * h)); } }
          else { g.fillStyle = '#8a90b8'; g.font = '11px system-ui'; g.fillText('rendering the rows…', 8, h / 2); }
          const trs = tracks(), lh = Math.max(2, Math.min(5, (h * .3) / Math.max(1, trs.length)));   // minimap: each track's clips as a thin strip along the top
          trs.forEach((t, i) => { g.fillStyle = t.color || acc; for (const c of R.clips.filter(c => c.track === t.track && c.mute !== '1')) g.fillRect(+c.bar / S.song.bars * w + .5, 1 + i * (lh + 1), +c.bars / S.song.bars * w - 1, lh); });
          for (const m of R.markers || []) { g.fillStyle = 'rgba(255,209,102,.7)'; g.fillRect(+m.bar / S.song.bars * w, 0, 1, h); }
          g.fillStyle = '#fff'; g.fillRect(st.pos / S.song.bars * w, 0, 2, h); return; }
        if (k.kind === 'adsr' && data) { const [a, d, s, r] = data.map(Number), tot = a + d + 1 + r, X = t => t / tot * (w - 6) + 3, Y = v => 4 + (h - 8) * (1 - v);
          const pts = [[3, h - 3], [X(a), 4], [X(a + d), Y(s)], [X(a + d + 1), Y(s)], [X(tot), h - 3]]; pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke();
          g.fillStyle = '#fff'; pts.slice(1).forEach(([x, y]) => { g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); }); return; }
        if (k.kind === 'lfo_shape' && data) { const [rate, depth, shape] = data; for (let x = 0; x < w; x++) { const ph = (x / w * Math.min(8, rate)) % 1;
          const v = shape === 'square' ? (ph < .5 ? 1 : -1) : shape === 'sawtooth' ? ph * 2 - 1 : shape === 'triangle' ? 1 - 4 * Math.abs(ph - .5) : Math.sin(ph * 2 * Math.PI);
          const y = h / 2 - v * (h * .4) * Math.min(1, depth / 1000 + .1); x ? g.lineTo(x, y) : g.moveTo(x, y); } }
        if (k.kind === 'eq_curve' && data) { const [lo, mi, hi] = data.map(Number); for (let x = 0; x < w; x++) { const f = x / w;
          const db = lo / (1 + Math.exp((f - .2) * 25)) + mi * Math.exp(-Math.pow((f - .5) * 6, 2)) + hi / (1 + Math.exp(-(f - .8) * 25)); const y = h / 2 - db / 12 * h * .45; x ? g.lineTo(x, y) : g.moveTo(x, y); } }
        if (k.kind === 'filter_curve' && data) { const [fc, q] = data.map(Number), sr = 44100, w0 = 2 * Math.PI * Math.min(fc, sr / 2.2) / sr, al = Math.sin(w0) / (2 * Math.max(.1, q || .707));   // the synth's lowpass, as Web Audio draws it (RBJ)
          const b0 = (1 - Math.cos(w0)) / 2, b1 = 1 - Math.cos(w0), a0 = 1 + al, a1 = -2 * Math.cos(w0), a2 = 1 - al, Y = db => h * .35 - db / 24 * h * .6;
          g.fillStyle = css('--line') || 'rgba(255,255,255,.12)'; for (const f of [100, 1000, 10000]) g.fillRect(Math.log(f / 20) / Math.log(1000) * w, 0, 1, h);
          for (let x = 0; x < w; x++) { const f = 20 * Math.pow(1000, x / w), om = 2 * Math.PI * f / sr, c1 = Math.cos(om), c2 = Math.cos(2 * om), s1 = Math.sin(om), s2 = Math.sin(2 * om);
            const nr = b0 + b1 * c1 + b0 * c2, ni = -(b1 * s1 + b0 * s2), dr = a0 + a1 * c1 + a2 * c2, di = -(a1 * s1 + a2 * s2), db = 10 * Math.log10((nr * nr + ni * ni) / (dr * dr + di * di));
            const y = Math.max(1, Math.min(h - 1, Y(db))); x ? g.lineTo(x, y) : g.moveTo(x, y); }
          g.stroke(); const fx = Math.log(fc / 20) / Math.log(1000) * w; g.fillStyle = '#fff'; g.beginPath(); g.arc(fx, Math.max(4, Math.min(h - 4, Y(20 * Math.log10(Math.max(.1, q || .707))))), 4, 0, 7); g.fill(); return; }
        g.stroke(); };
    },
    grid(el, row, k) { const d = document.createElement('div'); d.className = 'grid ' + k.kind; el.appendChild(d); return () => GRID[k.kind] && GRID[k.kind](d, el.dataset.track); },
  };
  const clockText = p => { const per = spb(), b = Math.floor(p), stp = Math.floor((p - b) * per), beat = Math.floor(stp / 4), s = stp % 4;
    const sec = p * per * stepSec(); return `${b + 1}.${beat + 1}.${s + 1}  ${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')}`; };
  const NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  function scaleOf() { const [root, mode] = String(S.song.key || 'C major').split(' '), r0 = Math.max(0, NOTE.indexOf(root));
    return (mode === 'minor' ? [0, 2, 3, 5, 7, 8, 10] : [0, 2, 4, 5, 7, 9, 11]).map(x => (x + r0) % 12); }
  function chords() {   // the chord pads are the seven triads of the song's key, plus the home chord's seventh
    const [root, mode] = String(S.song.key || 'C major').split(' '), r0 = Math.max(0, NOTE.indexOf(root)), sc = mode === 'minor' ? [0, 2, 3, 5, 7, 8, 10] : [0, 2, 4, 5, 7, 9, 11], out = [];
    const base = 48 + r0 + (r0 > 6 ? -12 : 0) + 12;
    for (let i = 0; i < 7; i++) { const n = [0, 2, 4].map(j => base + sc[(i + j) % 7] + 12 * Math.floor((i + j) / 7)); const third = n[1] - n[0], fifth = n[2] - n[0];
      out.push({ name: NOTE[(r0 + sc[i]) % 12] + (third === 3 ? (fifth === 6 ? 'dim' : 'm') : ''), notes: n }); }
    out.push({ name: out[0].name + '7', notes: [...out[0].notes, out[0].notes[0] + (mode === 'minor' ? 10 : 11)] }); return out;
  }

  // the editors are grids of rows: clips, notes, steps, automation points, scenes, routes, insert chains and a staff
  const clipAt = (track) => R.clips.find(c => c.track === track && +c.bar <= st.pos && +c.bar + +c.bars > st.pos) || R.clips.find(c => c.track === track);
  const bindOf = p => { const [tab, attr] = p.split('.'); if (tab === 'song') return 'song.' + attr; if (tab === 'master') return 'strip.' + attr;
    return PAR['inst.' + attr] ? 'inst.' + attr : 'strip.' + attr; };
  const GRID = {
    credits(d) {   // stage 3: makers who said, in their own words, that AI may use their work; each card is built from four row files
      if (d.dataset.made) return; d.dataset.made = 1; const A = R.artists || [], C = R.consent || [], P = R.presence || [], F = R.facts || [];
      const link = (u, t) => /^https:\/\//.test(u) ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t);
      d.innerHTML = `<div class="cap">Music makers who have said AI may use their work: consent receipts (artists, consent, presence, facts rows). Licence alone is not enough here.</div>` +
        A.map(a => { const cs = C.filter(c => c.artist === a.artist), ps = P.filter(p => p.artist === a.artist), fs = F.filter(f => f.artist === a.artist);
          const mono = a.name.split(/\s+/).map(w => w[0]).join('').slice(0, 2);
          return `<div class="cred ${/^kept/.test(a.verdict) ? 'kept' : 'held'}"><div class="logo" title="Logo space: their own artwork goes here once fetched with credit">${esc(mono)}</div>` +
            `<div class="cbody"><b>${esc(a.name)}</b> <em>${esc(a.verdict)}</em><small>${esc(a.what)}</small><p>${esc(a.why)}</p>` +
            cs.map(c => `<blockquote>${esc(c.statement)} <span>${link(c.source, 'source')}${c.said_on ? ' · said ' + esc(c.said_on) : ''} · checked ${esc(c.checked_on)}</span></blockquote>`).join('') +
            (ps.length ? `<div class="pres">${ps.map(p => `<span class="${p.last_seen ? 'seen' : 'owed'}">${esc(p.where)}: ${p.last_seen ? 'active ' + esc(p.last_seen) : esc(p.what_we_saw)}</span>`).join('')}</div>` : '') +
            (fs.length ? `<div class="facts">${fs.map(f => `<span title="${esc(f.fact)}">${link(f.source, 'i')}</span>`).join('')} <i>${esc(fs[0].fact)}</i></div>` : '') + `</div></div>`; }).join('');
      d.querySelectorAll('.facts').forEach(x => { const fs = [...x.querySelectorAll('span')].map(s => s.title); let k = 0; if (fs.length > 1 && !reduced()) setInterval(() => { k = (k + 1) % fs.length; x.querySelector('i').textContent = fs[k]; }, 4000); }); },
    sketch(d) {   // draw a line on the pitch grid; each column you cross becomes one note row in the focused clip's pattern
      const c = clipAt(st.focus), p = c && c.pattern, per = spb(), sc = scaleOf(), ns = p ? notesOf(p) : [], t = R.tracks.find(t => t.track === st.focus) || {};
      const mid = ns.length ? ns.map(n => n.pitch).sort((a, b) => a - b)[ns.length >> 1] : 60, pitches = [];
      for (let q = mid - 14; q <= mid + 14; q++) if (sc.includes(((q % 12) + 12) % 12)) pitches.push(q);
      if (!d.firstChild) { d.innerHTML = '<div class="cap"></div><canvas></canvas>'; const cv = d.querySelector('canvas'); let down = false;
        const at = e => { const b = cv.getBoundingClientRect(), P = JSON.parse(cv.dataset.p || '[]'); return [Math.floor((e.clientX - b.left) / b.width * +cv.dataset.per), P[P.length - 1 - Math.floor((e.clientY - b.top) / b.height * P.length)]]; };
        const put = e => { const pat = cv.dataset.pattern; if (!pat) return; const [step, pitch] = at(e); if (!(step >= 0) || pitch == null) return;
          const here = notesOf(pat).filter(n => n.step === step); if (here.length === 1 && here[0].pitch === pitch) return;
          edit({ op: 'group', what: 'notes', ops: [...here.map(n => ({ op: 'del', table: 'notes', row: n.row })), { op: 'add', table: 'notes', row: { pattern: pat, step, len: 1, pitch, vel: 96, prob: 1, ratchet: 1 } }] });
          if (!st.playing) { ensure(); voice(AC, engine.nodes, S, st.focus, pitch, AC.currentTime, .25, 96); } };
        cv.addEventListener('pointerdown', e => { down = true; cv.setPointerCapture(e.pointerId); put(e); }); cv.addEventListener('pointermove', e => down && put(e));
        cv.addEventListener('pointerup', () => { down = false; }); }
      const cv = d.querySelector('canvas'), W = 560, H = 200, dp = window.devicePixelRatio || 1; if (cv.width !== W * dp) { cv.width = W * dp; cv.height = H * dp; cv.style.width = W + 'px'; cv.style.height = H + 'px'; }
      cv.dataset.p = JSON.stringify(pitches); cv.dataset.per = per; cv.dataset.pattern = p || '';
      d.querySelector('.cap').textContent = `${t.name || st.focus} · ${p || 'no clip'} · draw a line: each column becomes one note, snapped to ${S.song.key}`;
      const g = cv.getContext('2d'); g.setTransform(dp, 0, 0, dp, 0, 0); g.clearRect(0, 0, W, H); const cw = W / per, rh = H / pitches.length, cur = Math.floor((st.pos * per) % per);
      pitches.forEach((q, i) => { g.fillStyle = ((q % 12) + 12) % 12 === sc[0] ? 'rgba(56,225,196,.10)' : i % 2 ? 'rgba(255,255,255,.03)' : 'rgba(255,255,255,.05)'; g.fillRect(0, H - (i + 1) * rh, W, rh); });
      for (let s2 = 0; s2 < per; s2++) { g.fillStyle = s2 % 4 ? 'rgba(255,255,255,.04)' : (css('--line') || 'rgba(255,255,255,.12)'); g.fillRect(s2 * cw, 0, 1, H); }
      if (st.playing) { g.fillStyle = (css('--line') || 'rgba(255,255,255,.12)'); g.fillRect(cur * cw, 0, cw, H); }
      g.strokeStyle = t.color || '#38e1c4'; g.lineWidth = 2; g.beginPath(); let first = true;
      for (const n of [...ns].sort((a, b) => a.step - b.step)) { const i = pitches.indexOf(n.pitch); if (i < 0) continue; const x = n.step * cw + cw / 2, y = H - (i + .5) * rh; first ? g.moveTo(x, y) : g.lineTo(x, y); first = false; } g.stroke();
      g.fillStyle = t.color || '#38e1c4'; for (const n of ns) { const i = pitches.indexOf(n.pitch); if (i < 0) continue; g.beginPath(); g.arc(n.step * cw + cw / 2, H - (i + .5) * rh, 5, 0, 7); g.fill(); } },
    arrangement(d) { const W = 100 / S.song.bars, trs = tracks(), folders = {}; d.innerHTML = '';
      d.insertAdjacentHTML('beforeend', `<div class="ruler" data-ruler="1" title="Click to move the playhead; drag to set a loop">${[...Array(S.song.bars)].map((_, i) => `<span style="left:${i * W}%">${i + 1}</span>`).join('')}${(R.markers || []).map(m => `<em class="marker" style="left:${+m.bar * W}%">${esc(m.name)}</em>`).join('')}${st.loop ? `<div class="loopband" style="left:${(+S.song.loop_start || 0) * W}%;width:${((+S.song.loop_end || S.song.bars) - (+S.song.loop_start || 0)) * W}%"></div>` : ''}</div>`);
      for (const t of trs) {
        if (t.folder && !folders[t.folder]) { folders[t.folder] = 1; d.insertAdjacentHTML('beforeend', `<div class="folder" data-folder="${esc(t.folder)}">${st['fold_' + t.folder] ? '&#9656;' : '&#9662;'} ${esc(t.folder)}</div>`); }
        if (t.folder && st['fold_' + t.folder]) continue;
        const lane = document.createElement('div'); lane.className = 'lane' + (t.track === st.focus ? ' focus' : ''); lane.dataset.track = t.track;
        lane.innerHTML = `<b style="color:${esc(t.color)}">${esc(t.name)}<button class="armt${t.arm === '1' ? ' on' : ''}" data-arm="${esc(t.track)}" title="Record-arm: ${t.arm === '1' ? 'armed, played notes record here' : 'off'} (tracks.csv arm)">&#9679;</button><button class="swingt${t.swing === '0' ? ' off' : ''}" data-swing="${esc(t.track)}" title="Swing for this track: ${t.swing === '0' ? 'off, it plays straight' : 'on'} (tracks.csv swing)">&#8776;</button></b>`;
        for (const c of R.clips.filter(c => c.track === t.track)) { const e = document.createElement('div'); e.className = 'clip' + (st.sel === c ? ' sel' : '') + (c.mute === '1' ? ' muted' : ''); e.dataset.clip = c.clip;
          e.style.cssText = `left:${+c.bar * W}%;width:${+c.bars * W}%;background:${t.color}33;border-color:${t.color}`; e.textContent = c.pattern;
          const ns = notesOf(c.pattern); if (ns.length) { const pm = Math.min(...ns.map(n => n.pitch)), px = Math.max(...ns.map(n => n.pitch)), per = spb();
            e.insertAdjacentHTML('beforeend', ns.map(n => `<i style="left:${n.step / per / +c.bars * 100}%;bottom:${(n.pitch - pm) / Math.max(1, px - pm) * 70 + 10}%;width:${Math.max(1, n.len / per / +c.bars * 100)}%;background:${t.color}"></i>`).join('')); }
          e.insertAdjacentHTML('beforeend', '<u class="grip" title="Drag to stretch"></u>'); lane.appendChild(e); }
        d.appendChild(lane); }
      d.insertAdjacentHTML('beforeend', `<button class="addtrack" title="Add a synth track (a new row in tracks.csv)">+ track</button><div class="playhead" style="left:calc(70px + (100% - 70px) * ${st.pos / S.song.bars})"></div>`); },
    piano_roll(d) { const t = st.focus, c = clipAt(t), p = c && c.pattern, ns = p ? notesOf(p) : [], per = spb(), sc = scaleOf();
      const lo = Math.min(48, ...ns.map(n => n.pitch)) - 2, hi = Math.max(72, ...ns.map(n => n.pitch)) + 2;
      d.innerHTML = `<div class="cap">${esc(t)} &middot; ${esc(p || 'no clip: click a lane in the arrangement')} &middot; click to add, Shift-click for a chord, drag a note to move it or its end to resize, click to remove; new notes snap to ${esc(S.song.key)} <button data-bake="1" title="Write what the arpeggiator plays as note rows, then turn it off">Bake arp</button></div>`;
      for (let pi = hi; pi >= lo; pi--) { const r = document.createElement('div'); r.className = 'prow' + ([1, 3, 6, 8, 10].includes(pi % 12) ? ' black' : '') + (sc.includes(pi % 12) ? ' inkey' : ''); r.dataset.pitch = pi; d.appendChild(r);
        for (const n of ns.filter(n => n.pitch === pi)) r.insertAdjacentHTML('beforeend', `<i data-i="${n.i}" style="left:${n.step / per * 100}%;width:${n.len / per * 100}%;opacity:${.35 + n.vel / 200}"></i>`); }
      d.insertAdjacentHTML('beforeend', `<div class="vlane stalks" data-vlane="vel" title="Velocity: drag the stalks up or down">${ns.map(n => `<i style="left:${n.step / per * 100}%;width:${Math.max(.8, 60 / per)}%;height:${n.vel / 127 * 100}%"></i>`).join('')}</div>`);
      d.dataset.pattern = p || ''; },
    step_grid(d) { const c = clipAt('drums'), ns = c ? notesOf(c.pattern) : [], per = spb(), cur = Math.round(st.pos * per) % per;
      const sel = st.drumRow || 36, mode = st.laneMode || 'vel';
      d.innerHTML = `<div class="cap">drums &middot; ${esc(c ? c.pattern : '')} &middot; click or drag to paint steps; right-click for chance, Alt-click to repeat; the lane below edits the chosen row</div>` +
        `<div class="patops">${(R.patops || []).map(o => `<button data-patop="${esc(o.op)}" data-arg="${esc(o.arg)}" title="${esc(o.title)}">${esc(o.label)}</button>`).join('')}</div>`; d.dataset.pattern = c ? c.pattern : '';
      for (const [p, nm] of [[36, 'Kick'], [38, 'Snare'], [39, 'Clap'], [37, 'Rim'], [42, 'Hat'], [46, 'Open'], [45, 'Tom'], [49, 'Crash']]) { const r = document.createElement('div'); r.className = 'srow'; r.innerHTML = `<b data-drumrow="${p}" class="${p === sel ? 'sel' : ''}" title="Choose this row for the lane and the pattern tools">${nm}</b>`;
        for (let s = 0; s < per; s++) { const n = ns.find(n => n.pitch === p && n.step === s);
          r.insertAdjacentHTML('beforeend', `<button class="step${n ? ' on' : ''}${s === cur && st.playing ? ' now' : ''}${s % 4 === 0 ? ' beat' : ''}" data-pitch="${p}" data-step="${s}" style="${n ? `--p:${n.prob}` : ''}" title="${n ? `chance ${Math.round(n.prob * 100)}%, x${n.ratchet}` : 'off'}">${n && n.ratchet > 1 ? n.ratchet : ''}</button>`); }
        d.appendChild(r); }
      const lane = document.createElement('div'); lane.className = 'lanebox';
      lane.innerHTML = `<div class="lanemodes">${['vel', 'chance', 'gate', 'ratchet'].map(m => `<button data-lanemode="${m}" class="${m === mode ? 'on' : ''}">${{ vel: 'Velocity', chance: 'Chance', gate: 'Gate', ratchet: 'Ratchet' }[m]}</button>`).join('')}</div>` +
        `<div class="vlane" data-vlane="${mode}" data-pitch="${sel}" title="Drag up and down to set ${mode} for each step of the chosen row">${ns.filter(n => n.pitch === sel).map(n => `<i style="left:${n.step / per * 100}%;width:${100 / per}%;height:${LANE_OF[mode](n) * 100}%"></i>`).join('')}</div>`;
      d.appendChild(lane); },
    automation(d) { const ps = [...new Set(R.automation.map(a => a.param))]; d.innerHTML = '<div class="cap">click a lane to add a point at that bar and height; click a point to remove it; turning a dial a lane owns while playing writes points</div>';
      for (const p of ps) { const b = bindOf(p), pts = R.automation.filter(a => a.param === p).sort((a, c) => +a.bar - +c.bar);
        const Y = v => 50 - Math.max(0, Math.min(1, to01(b, +v))) * 44, X = bar => +bar / S.song.bars * 300;
        d.insertAdjacentHTML('beforeend', `<div class="alane" data-param="${esc(p)}"><b>${esc(p)}</b><svg viewBox="0 0 300 54" preserveAspectRatio="none"><polyline points="${pts.map(a => X(a.bar) + ',' + Y(a.value)).join(' ')}" fill="none" stroke="var(--acc)" stroke-width="2"/>${pts.map(a => `<circle data-bar="${esc(a.bar)}" cx="${X(a.bar)}" cy="${Y(a.value)}" r="4" fill="#fff"/>`).join('')}<line x1="${X(st.pos)}" x2="${X(st.pos)}" y1="0" y2="54" stroke="#fff" opacity=".5"/></svg></div>`); } },
    launcher(d) { const trs = tracks(); d.innerHTML = `<div class="lrow head" style="--n:${trs.length}"><b></b>${trs.map(t => `<span style="color:${esc(t.color)}">${esc(t.name)}</span>`).join('')}</div>`;
      for (const s of R.scenes) d.insertAdjacentHTML('beforeend', `<div class="lrow${st.scene === s.scene ? ' on' : ''}" style="--n:${trs.length}"><button class="scene" data-scene="${esc(s.scene)}">&#9654; ${esc(s.name)}</button>${trs.map(t => `<span class="cell${s[t.track] ? ' full' : ''}" style="--c:${esc(t.color)}">${esc(s[t.track] || '')}</span>`).join('')}</div>`);
      d.insertAdjacentHTML('beforeend', `<div class="cap">${st.rec ? 'Recording: every bar the launcher plays is written into the arrangement' : 'Turn Record on to write what you launch into the arrangement'}</div>`); },
    routing(d) { const outs = ['out', 'reverb', 'delay', 'duck'], trs = tracks(), buses = [...new Set(['master', ...Object.keys(S.strips).filter(k2 => !R.tracks.some(t => t.track === k2) && k2 !== 'master')])];
      const W = 560, H = 40 + trs.length * 30, bx = b => b === 'master' ? 500 : 330, by = (b, i) => b === 'master' ? H / 2 : 30 + i * 40, tY = i => 22 + i * 30;
      const busY = Object.fromEntries(buses.filter(b => b !== 'master').map((b, i) => [b, by(b, i)]).concat([['master', H / 2]]));
      let svg = `<svg class="graph" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">`;
      trs.forEach((t, i) => { const to = busY[t.bus] != null ? t.bus : 'master', v = S.strips[t.track] || {}, y2 = busY[to];
        svg += `<path d="M120 ${tY(i)} C 220 ${tY(i)}, 230 ${y2}, ${bx(to) - 40} ${y2}" stroke="${esc(t.color)}" stroke-width="${1 + 3 * Math.min(1, +v.gain || 0)}" fill="none" opacity="${v.mute ? .2 : .85}" class="wire"/>`;
        if (+v.rev > 0) svg += `<path d="M120 ${tY(i)} C 160 ${tY(i) + 12}, 200 ${H - 8}, 250 ${H - 8}" stroke="${esc(t.color)}" stroke-dasharray="3 3" stroke-width="1" fill="none" opacity=".5"/>`; });
      for (const b of buses) if (b !== 'master') svg += `<path d="M${bx(b) + 40} ${busY[b]} C 440 ${busY[b]}, 430 ${H / 2}, 460 ${H / 2}" stroke="var(--dim)" stroke-width="2" fill="none"/>`;
      trs.forEach((t, i) => { svg += `<g class="node src" data-src="${esc(t.track)}"><rect x="10" y="${tY(i) - 11}" width="110" height="22" rx="6" fill="var(--well)" stroke="${esc(t.color)}"/><text x="18" y="${tY(i) + 4}" fill="${esc(t.color)}" font-size="11">${esc(t.name)}</text></g>`; });
      for (const b of buses) svg += `<g class="node dst" data-dst="${esc(b)}"><rect x="${bx(b) - 40}" y="${busY[b] - 12}" width="80" height="24" rx="12" fill="var(--btn)" stroke="var(--acc)"/><text x="${bx(b)}" y="${busY[b] + 4}" text-anchor="middle" fill="var(--ink)" font-size="11">${esc(b === 'master' ? 'Master' : b + ' bus')}</text></g>`;
      svg += `<text x="250" y="${H - 2}" fill="var(--dim)" font-size="9">dashed: reverb send</text></svg>`;
      d.innerHTML = `<div class="cap">Signal flow: drag a track onto a bus or Master to re-route it (tracks.csv bus). Buses only feed Master, so no route can loop back.</div>` + svg + `<div class="rrow head"><b></b>${outs.map(o => `<span>${o}</span>`).join('')}</div>` +
      tracks().map(t => { const v = S.strips[t.track] || {}; return `<div class="rrow"><b style="color:${esc(t.color)}">${esc(t.name)} &rarr; ${esc(t.bus)}</b>${[v.gain, v.rev, v.dly, v.duck].map((a, i) => `<span class="dot" style="--a:${Math.min(1, +a || 0)}" title="${esc(t.name)} ${outs[i]}: ${(+a || 0).toFixed(2)}"></span>`).join('')}</div>`; }).join(''); },
    chain(d, track) { const ins = (R.inserts || []).filter(r => r.strip === track).sort((a, b) => +a.slot - +b.slot);
      d.innerHTML = ins.map(r => `<span class="fxchip${+r.on ? ' on' : ''}" data-slot="${esc(r.slot)}" tabindex="0" title="${esc(r.unit)} ${esc(r.amount)}: press to bypass, arrows to move">${esc(r.unit)}</span>`).join('') || '<span class="fxchip empty">no inserts</span>'; },
    score(d) { const t = st.focus, c = clipAt(t), ns = c ? notesOf(c.pattern) : [], per = spb(), W = 600, H = 120, top = 30, gap = 8;
      const bass = ns.length && ns.map(n => n.pitch).sort((a, b) => a - b)[ns.length >> 1] < 57;
      const diat = p => Math.floor(p / 12) * 7 + [0, 0, 1, 1, 2, 3, 3, 4, 4, 5, 5, 6][p % 12], ref = diat(bass ? 43 : 64), y = p => top + 4 * gap - (diat(p) - ref) * gap / 2;
      let svg = `<svg viewBox="0 0 ${W} ${H}" class="staff">${bass ? `<text x="8" y="${top + 2.6 * gap}" font-size="30" fill="#cfd3f0">&#119074;</text>` : `<text x="6" y="${top + 3.3 * gap}" font-size="44" fill="#cfd3f0">&#119070;</text>`}`;
      for (let i = 0; i < 5; i++) svg += `<line x1="40" x2="${W - 10}" y1="${top + i * gap}" y2="${top + i * gap}" stroke="#8a90b8"/>`;
      for (let b = 0; b <= 4; b++) svg += `<line x1="${40 + b * (W - 50) / 4}" x2="${40 + b * (W - 50) / 4}" y1="${top}" y2="${top + 4 * gap}" stroke="#8a90b8"/>`;
      for (const n of ns) { const x = 50 + n.step / per * (W - 60), yy = y(n.pitch), sharp = [1, 3, 6, 8, 10].includes(n.pitch % 12);
        svg += `<ellipse cx="${x}" cy="${yy}" rx="5" ry="3.6" fill="${n.len >= 4 ? 'none' : '#e8eaf8'}" stroke="#e8eaf8"/>${sharp ? `<text x="${x - 13}" y="${yy + 4}" fill="#e8eaf8" font-size="12">&#9839;</text>` : ''}`;
        if (n.len < 8) svg += `<line x1="${x + 5}" x2="${x + 5}" y1="${yy}" y2="${yy - 24}" stroke="#e8eaf8"/>`;
        for (let l = top + 5 * gap; l <= yy; l += gap) svg += `<line x1="${x - 8}" x2="${x + 8}" y1="${l}" y2="${l}" stroke="#8a90b8"/>`;
        for (let l = top - gap; l >= yy; l -= gap) svg += `<line x1="${x - 8}" x2="${x + 8}" y1="${l}" y2="${l}" stroke="#8a90b8"/>`; }
      d.innerHTML = `<div class="cap">${esc(t)} &middot; ${esc(c ? c.pattern : 'no clip')} as notes on a staff (${bass ? 'bass' : 'treble'} clef, one bar)</div>` + svg + '</svg>'; },
  };

  // ---------- laying out panel rows and wiring gestures
  const widgets = [];
  function mount(root) {
    const areas = { top: $('#a-top', root), viz: $('#a-viz', root), rack: $('#a-rack', root), play: $('#a-play', root), editor: $('#a-editor', root), strip: $('#a-mixer', root) };
    const rows = R.panel.filter(shown);
    for (const row of rows) { const k = KIND[row.kind]; if (!k || row.area === 'strip' || row.area === 'master') continue;
      if (row.area === 'editor') { addTab(areas.editor, row, k); continue; } widgets.push(make(areas[row.area], row, k)); }
    const busNames = [...new Set(tracks().map(t => t.bus).filter(b => b && b !== 'master' && S.strips[b]))];
    for (const t of [...tracks().map(t => t.track), ...busNames, 'master']) {
      const tr = R.tracks.find(x => x.track === t), s = document.createElement('div'); s.className = 'strip' + (t === 'master' ? ' master' : tr ? '' : ' bus'); s.dataset.track = t;
      s.innerHTML = `<h4 style="color:${esc(tr ? tr.color : "var(--ink)")}">${esc(tr ? tr.name : t === 'master' ? 'Master' : t[0].toUpperCase() + t.slice(1) + ' bus')}</h4>`; areas.strip.appendChild(s);
      const mine = rows.filter(r => r.area === 'strip' && (tr ? true : /^s_(fad|met)$/.test(r.id))).concat(t === 'master' ? rows.filter(r => r.area === 'master') : []);
      for (const row of mine) widgets.push(make(s, row, KIND[row.kind], t));
    }
    if (!mount.once) { mount.once = 1; document.addEventListener('keydown', keys); document.addEventListener('keyup', e => { delete held[e.key.toLowerCase()]; });
      document.addEventListener('dragover', e => e.preventDefault()); document.addEventListener('drop', e => { e.preventDefault(); const f = e.dataTransfer && e.dataTransfer.files[0]; if (f) openFile(f); }); }
    document.body.dataset.ready = '1'; changed('all'); peaksSoon(30);
  }
  function openFile(f) {
    if (/\.midi?$/i.test(f.name)) return f.arrayBuffer().then(b => say('Read ' + midiIn(new Uint8Array(b)) + ' rows from ' + f.name));
    if (/\.zip$/i.test(f.name)) return f.arrayBuffer().then(b => say('Opened ' + openBundle(b) + ' CSV tables from ' + f.name)).catch(e => say(e.message));
    if (/\.json$/i.test(f.name)) return f.text().then(t => { restore(JSON.parse(t)); say('Opened ' + f.name); }).catch(e => say(e.message));
    return loadSample(f).then(() => say('Loaded ' + f.name + ' into the sampler')).catch(e => say('Could not read ' + f.name + ': ' + e.message));
  }
  let tabsMade = null;
  function addTab(area, row, k) {
    if (!tabsMade) { tabsMade = { bar: document.createElement('div'), body: document.createElement('div') }; tabsMade.bar.className = 'tabs'; tabsMade.body.className = 'tabbody'; area.append(tabsMade.bar, tabsMade.body); }
    const b = document.createElement('button'); b.textContent = row.label; b.dataset.tab = row.id; tabsMade.bar.appendChild(b);
    const w = make(tabsMade.body, row, k); w.el.hidden = tabsMade.bar.children.length > 1; widgets.push(w); if (tabsMade.bar.children.length === 1) b.classList.add('on');
    b.onclick = () => tab(row.id);
  }
  function tab(id) { if (!tabsMade) return; [...tabsMade.bar.children].forEach(x => x.classList.toggle('on', x.dataset.tab === id)); widgets.filter(x => x.row.area === 'editor').forEach(x => { x.el.hidden = x.row.id !== id; }); refresh(); }
  function make(area, row, k, track) {
    const el = document.createElement('div'); el.className = `w w-${k.family} k-${k.kind} sz-${row.size}`; el.dataset.id = row.id; el.dataset.kind = k.kind; if (track) el.dataset.track = track;
    el.title = `${row.label}: ${k.label}. ${k.why}. Moves ${row.binds}${track ? ' on ' + track : ''}`;
    el.insertAdjacentHTML('beforeend', `<label>${esc(row.label)}</label>`);
    const draw = RENDER[k.family](el, row, k); const w = { el, row, k, track, draw }; wire(w); area && area.appendChild(el); return w;
  }
  function value(w) {
    const b = w.row.binds, parts = b.split('|'), tr = w.track;
    if (w.k.kind === 'xy_pad') return [to01(parts[0], get(parts[0])), to01(parts[1], get(parts[1]))];
    if (w.k.kind === 'lfo_shape') return [get('inst.lfo_rate'), get('inst.lfo_depth'), get('inst.lfo_shape')];
    if (w.k.family === 'plot' && !b.startsWith('live')) return parts.map(p => get(p, tr));
    if (b === 'live.pos') return w.k.kind === 'jog' ? st.pos * 4 : st.pos;
    if (b === 'live.beat') return st.playing && Math.round(st.pos * spb()) % 4 === 0;
    if (b === 'act.focus') return (R.tracks.find(t => t.track === st.focus) || {}).name || '';
    if (b === 'act.preset') return (st.preset || 0) / Math.max(1, (R.presets || []).length - 1);
    if (b === 'act.play') return st.playing; if (b === 'act.loop') return st.loop; if (b === 'act.metro') return st.metro; if (b === 'act.rec') return st.rec; if (b === 'act.learn') return st.learn;
    if (b.startsWith('act.')) return 0;
    if (b.startsWith('live.')) return LIVE[b] ? LIVE[b](w) : 0;
    if (w.k.family === 'number' || w.k.kind === 'picker') return get(b, tr);
    if (w.k.family === 'pad' && ['toggle', 'button'].includes(w.k.kind)) return get(b, tr);
    if (b.startsWith('play.pads') || b.startsWith('play.keys')) return lit[w.k.kind === 'keys' ? 'keys' : 'pads'];
    if (w.k.family === 'grid' || w.k.kind === 'chord_pad') return null;
    return to01(b, get(b, tr));
  }
  const lit = { pads: {}, keys: {} };
  const meterOf = track => { const n = engine.nodes; return track && track !== 'master' && n.strip && n.strip[track] ? n.strip[track].meter : n.an; };
  const ball = {};
  const LIVE = {
    'live.peak': (w) => { const an = meterOf(w.track); if (!an) return 0; const d = new Float32Array(an.fftSize); an.getFloatTimeDomainData(d); let m = 0; for (const v of d) m = Math.max(m, Math.abs(v)); return Math.min(1, m); },
    'live.gr': (w) => { const n = engine.nodes; if (!n.strip) return 0; const x = n.strip[w.track]; if (!x) return Math.min(1, -n.comp.reduction / 12);
      const since = x.ducked != null && AC ? AC.currentTime - x.ducked : 9, dk = since >= 0 && since < .25 ? ((S.strips[w.track] || {}).duck || 0) * .8 * (1 - since / .25) : 0; return Math.min(1, -x.comp.reduction / 12 + dk); },
    'live.level': (w) => {   // VU: RMS with ~300 ms ballistics; loudness bar: K-weighted short-term (3 s) on a -40..0 LUFS scale
      const n = engine.nodes; if (!n.an) return 0; const k = w.k.kind, an = k === 'lufs' ? n.kAn : n.an, d = new Float32Array(an.fftSize); an.getFloatTimeDomainData(d);
      let ms = 0; for (const v of d) ms += v * v; ms /= d.length; const key = w.row.id, now = performance.now(), dt = Math.min(.1, (now - (ball[key + 't'] || now)) / 1000); ball[key + 't'] = now;
      const tau = k === 'lufs' ? 3 : .3; ball[key] = (ball[key] || 0) + (ms - (ball[key] || 0)) * Math.min(1, dt / tau);
      const db = k === 'lufs' ? -0.691 + 10 * Math.log10(ball[key] + 1e-12) : 20 * Math.log10(Math.sqrt(ball[key]) + 1e-9); if (k === 'lufs') st.lufs = db;
      return Math.max(0, Math.min(1, (db + 40) / 40)); },
    'live.wave': () => { const an = engine.nodes.an; if (!an) return null; const d = new Uint8Array(512); an.getByteTimeDomainData(d); return d; },
    'live.freq': () => { const an = engine.nodes.an; if (!an) return null; const d = new Uint8Array(an.frequencyBinCount); an.getByteFrequencyData(d); return d; },
    'live.lr': () => { const n = engine.nodes; if (!n.anL) return null; const L = new Uint8Array(512), Rr = new Uint8Array(512); n.anL.getByteTimeDomainData(L); n.anR.getByteTimeDomainData(Rr); return [L, Rr]; },
    'live.render': () => DAW.peaks || null,
  };
  function refresh() { for (const w of widgets) if (!w.el.hidden) try { w.draw(value(w)); } catch (e) { /* a widget that can't draw yet keeps its last picture */ } }
  listeners.push(refresh);
  let lastFrame = 0;
  function frame(now) { if (st.playing && (!reduced() || now - lastFrame > 250)) { lastFrame = now; for (const w of widgets) if ((w.row.binds.startsWith('live') || w.k.family === 'grid') && !w.el.hidden) try { w.draw(value(w)); } catch (e) { /* keep going */ } }
    requestAnimationFrame(frame); }
  requestAnimationFrame(frame);
  let peakT = null; function peaksSoon(ms) { clearTimeout(peakT); peakT = setTimeout(() => window.DAW && DAW.peaksFromRender().catch(() => {}), ms == null ? 1200 : ms); }

  const held = {}, KEYS = 'awsedftgyhujk';
  let octave = 0;
  function keys(e) {
    if (e.target.isContentEditable || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
    const k = e.key.toLowerCase();
    if ((e.ctrlKey || e.metaKey) && k === 'z') { e.preventDefault(); return e.shiftKey ? redo() : undo(); }
    if ((e.ctrlKey || e.metaKey) && k === 'y') { e.preventDefault(); return redo(); }
    if (e.key === ' ' && !e.target.closest('button')) { e.preventDefault(); return st.playing ? stop() : start(); }
    if ((e.key === 'Delete' || e.key === 'Backspace') && st.sel) { edit({ op: 'del', table: 'clips', row: st.sel, what: 'clips' }); st.sel = null; return; }
    if (k === 's' && e.altKey && st.sel) { e.preventDefault(); return split(st.sel); }
    if (k === 'm' && !e.ctrlKey && !e.metaKey && st.sel && !e.target.closest('input,[contenteditable="true"]')) return edit({ op: 'row', row: st.sel, from: { mute: st.sel.mute || '0' }, to: { mute: st.sel.mute === '1' ? '0' : '1' }, what: 'clips' });
    if (e.key === '?') return sheet();
    if (e.target.closest('.w-rotary,.w-linear')) return;
    if (k === 'z') { octave = Math.max(-3, octave - 1); return; } if (k === 'x') { octave = Math.min(3, octave + 1); return; }
    const i = KEYS.indexOf(k); if (i < 0 || held[k] || e.ctrlKey || e.metaKey || e.altKey) return; held[k] = 1;
    const p = 60 + i + octave * 12; ensure(); voice(AC, engine.nodes, S, st.focus, p, AC.currentTime, .35, 100); played(st.focus, p, 100); flash(st.focus === 'drums' ? 'pads' : 'keys', p);
  }

  // ---------- low-bar tools (Antigravity's blind build set the bar): lanes, pattern ops from patops.csv, chord stamp, arp bake, pattern loop, shortcut sheet
  const LANE = { vel: u => String(Math.max(1, Math.round(u * 127))), chance: u => String(Math.max(.05, Math.round(u * 20) / 20)),
    gate: u => String(Math.max(1, Math.round(u * 8))), ratchet: u => String(Math.max(1, Math.min(4, Math.ceil(u * 4)))) };
  const LANE_OF = { vel: n => n.vel / 127, chance: n => n.prob, gate: n => Math.min(1, n.len / 8), ratchet: n => n.ratchet / 4 };
  function chordIn(p, sc) { const b = next3(p, sc); return [p, b, next3(b, sc)]; }   // root, third and fifth, all in key
  function next3(p, sc) { let q = p, seen = 0; while (seen < 2) { q++; if (sc.includes(q % 12)) seen++; } return q; }   // two scale steps up = a third in key
  function euclid(k, n) { const out = []; for (let i = 0; i < n; i++) out.push(Math.floor((i + 1) * k / n) - Math.floor(i * k / n)); return out; }   // k hits as even as they go over n steps
  function patOp(op, arg, pat) {
    if (!pat) return say('No pattern here: click a lane in the arrangement first');
    const ns = notesOf(pat), per = spb(), row = st.drumRow || 36, mk = (s, p, extra) => ({ op: 'add', table: 'notes', row: { pattern: pat, step: String(s), len: '1', pitch: String(p), vel: '100', prob: '1', ratchet: '1', ...extra } });
    const inRow = ns.filter(n => n.pitch === row), ops = [];
    if (op === 'dup') { const c = clipAt(st.focus === 'drums' || !notesOf(pat).length ? 'drums' : st.focus) || R.clips.find(c => c.pattern === pat); let id = pat + '_2', i = 2; while (R.notes.some(n => n.pattern === id)) id = pat + '_' + (++i);
      for (const n of ns) ops.push({ op: 'add', table: 'notes', row: { ...n.row, pattern: id } }); if (c) ops.push({ op: 'row', row: c, from: { pattern: c.pattern }, to: { pattern: id } });
      edit({ op: 'group', ops, what: 'notes' }); return say('Copied ' + pat + ' to ' + id + (c ? '; the clip at bar ' + (+c.bar + 1) + ' now plays the copy' : '')); }
    if (op === 'clear') inRow.forEach(n => ops.push({ op: 'del', table: 'notes', row: n.row }));
    if (op === 'shift') ns.forEach(n => ops.push({ op: 'row', row: n.row, from: { step: n.row.step }, to: { step: String(((n.step + +arg) % per + per) % per) } }));
    if (op === 'fill' || op === 'random' || op === 'euclid') {
      const want = op === 'fill' ? [...Array(per)].map((_, s) => s % +arg === 0)
        : op === 'random' ? [...Array(per)].map((_, s) => rnd(s * 53 + row, st.edits.length) < +arg)
        : (() => { const [k, n] = arg.split('/').map(Number), e = euclid(k, n); return [...Array(per)].map((_, s) => !!e[s % n]); })();
      inRow.forEach(n => ops.push({ op: 'del', table: 'notes', row: n.row })); want.forEach((on, s) => on && ops.push(mk(s, row)));
    }
    if (ops.length) edit({ op: 'group', ops, what: 'notes' });
  }
  function bakeArp() {   // write what the arpeggiator plays as note rows, then turn the arp off so it sounds the same
    const t = st.focus, ins = S.inst[t] || {}, c = clipAt(t), pat = c && c.pattern; if (!pat) return say('No clip to bake');
    if (!ins.arp || ins.arp === 'off') return say('The arp is off on ' + t + ': nothing to bake');
    const ns = notesOf(pat), per = spb(), ops = [], rate = +ins.arp_rate || 1, by = {};
    ns.forEach(n => (by[n.step] = by[n.step] || []).push(n));
    for (const st0 in by) { const mine = by[st0]; if (mine.length < 2) continue; let ord = mine.map(e => e.pitch).sort((a, b) => a - b);
      if (ins.arp === 'down') ord.reverse(); if (ins.arp === 'updown') ord = ord.concat(ord.slice(1, -1).reverse());
      const cnt = Math.max(1, Math.round(Math.max(...mine.map(e => e.len)) * rate));
      mine.forEach(n => ops.push({ op: 'del', table: 'notes', row: n.row }));
      for (let i = 0; i < cnt; i++) { const s2 = +st0 + Math.floor(i / rate); if (s2 >= per) break; const p = ins.arp === 'random' ? ord[Math.floor(rnd(+st0 * 31 + i, 0) * ord.length)] : ord[i % ord.length];
        ops.push({ op: 'add', table: 'notes', row: { pattern: pat, step: String(s2), len: '1', pitch: String(p), vel: String(mine[0].vel), prob: '1', ratchet: '1' } }); } }
    if (!ops.length) return say('No chords to bake in ' + pat);
    ops.push({ op: 'set', obj: ins, attr: 'arp', from: ins.arp, to: 'off' }); edit({ op: 'group', ops, what: 'notes' }); say('Baked the arp into ' + pat + ' as note rows; the arp is now off');
  }
  let patWas = null;
  function patLoop() {   // pattern mode: loop just the clip under the playhead on the focused track; press again for the song
    if (patWas) { Object.assign(S.song, patWas.song); st.loop = patWas.loop; patWas = null; say('Song mode'); return changed('loop'); }
    const c = clipAt(st.focus); if (!c) return say('No clip on ' + st.focus);
    patWas = { song: { loop_start: S.song.loop_start, loop_end: S.song.loop_end }, loop: st.loop };
    S.song.loop_start = +c.bar; S.song.loop_end = +c.bar + Math.min(+c.bars, 1); st.loop = true; if (st.pos < S.song.loop_start || st.pos >= S.song.loop_end) seek(S.song.loop_start);
    say('Pattern mode: looping ' + c.pattern + ' (bar ' + (+c.bar + 1) + ')'); changed('loop');
  }
  function sheet() { let d = document.getElementById('sheet'); if (d) return d.remove();
    d = document.createElement('div'); d.id = 'sheet'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Keyboard shortcuts');
    d.innerHTML = '<b>Keys (shortcuts.csv)</b>' + (R.shortcuts || []).map(r => `<div><kbd>${esc(r.key)}</kbd><span>${esc(r.does)}</span></div>`).join('') + '<small>Press ? or click to close</small>';
    d.addEventListener('click', () => d.remove()); document.body.appendChild(d); }

  // ---------- A/B mix snapshots: two slots of the whole row set, each diffed against now, row by row
  const AB = { A: null, B: null, back: null };
  function rowKey(t, r, i) { return r.key || r.track || r.strip || r.clip || (r.param != null ? r.param + '@' + r.bar : '') || (t === 'notes' ? `${r.pattern}:${r.step}:${r.pitch}` : '') || String(i); }
  function diffRows(a, b) {   // every cell that differs between two snapshots: table, row, column, then and now
    const out = []; for (const t of TABLES) { const ma = new Map((a[t] || []).map((r, i) => [rowKey(t, r, i), r])), mb = new Map((b[t] || []).map((r, i) => [rowKey(t, r, i), r]));
      for (const [k2, ra] of ma) { const rb = mb.get(k2); if (!rb) { out.push([t, k2, '(row)', 'present', 'gone']); continue; }
        for (const c of new Set([...Object.keys(ra), ...Object.keys(rb)])) if (String(ra[c] ?? '') !== String(rb[c] ?? '')) out.push([t, k2, c, ra[c] ?? '', rb[c] ?? '']); }
      for (const k2 of mb.keys()) if (!ma.has(k2)) out.push([t, k2, '(row)', 'none', 'added']); }
    return out; }
  function abSlot(name, keep) {   // empty slot or Shift: store now; full slot: recall it (the state you left is kept as Back)
    const now = JSON.parse(JSON.stringify(snapshot()));
    if (!AB[name] || keep) { AB[name] = now; say('Mix ' + name + ' stored'); return changed('ab'); }
    AB.back = now; const d = diffRows(now, AB[name]).length; restore(JSON.parse(JSON.stringify(AB[name]))); say('Mix ' + name + ': ' + d + ' cells differ from where you were (Back returns)'); changed('ab'); }
  function abBack() { if (!AB.back) return say('Nothing to go back to'); const b = AB.back; AB.back = null; restore(b); say('Back to where you were'); }
  function abDiff() { let d = document.getElementById('abdiff'); if (d) return d.remove(); const now = snapshot(), rows = [];
    for (const n of ['A', 'B']) if (AB[n]) for (const x of diffRows(AB[n], now)) rows.push([n, ...x]);
    d = document.createElement('div'); d.id = 'abdiff'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Row diff');
    d.innerHTML = `<b>Rows that differ from each stored mix (${rows.length})</b><table><tr><th>mix</th><th>table</th><th>row</th><th>column</th><th>then</th><th>now</th></tr>${rows.slice(0, 200).map(r => `<tr>${r.map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</table><small>${rows.length > 200 ? 'first 200 shown · ' : ''}click to close</small>`;
    d.addEventListener('click', () => d.remove()); document.body.appendChild(d); }

  // ---------- CSV bundle: every table as its own CSV file inside one .zip (stored, no compression), and back
  const csvCell = v => { v = v == null ? '' : String(v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  function toCsv(rows) { const cols = [...new Set(rows.flatMap(r => Object.keys(r)))]; return [cols.join(','), ...rows.map(r => cols.map(c => csvCell(r[c])).join(','))].join('\n') + '\n'; }
  function fromCsv(text) { const rows = [], cell = []; let row = [], cur = '', q = false;
    for (let i = 0; i < text.length; i++) { const ch = text[i]; if (q) { if (ch === '"') { if (text[i + 1] === '"') { cur += '"'; i++; } else q = false; } else cur += ch; }
      else if (ch === '"') q = true; else if (ch === ',') { row.push(cur); cur = ''; } else if (ch === '\n' || ch === '\r') { if (ch === '\r' && text[i + 1] === '\n') i++; row.push(cur); rows.push(row); row = []; cur = ''; } else cur += ch; }
    if (cur || row.length) { row.push(cur); rows.push(row); } const [h, ...body] = rows.filter(r => r.length > 1 || r[0] !== ''); void cell;
    return body.map(r => Object.fromEntries(h.map((c, i) => [c, r[i] ?? '']))); }
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return b => { let c = ~0; for (const x of b) c = t[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; }; })();
  function zip(files) {   // [[name, Uint8Array]] -> a stored (uncompressed) zip
    const enc = new TextEncoder(), parts = [], cen = []; let off = 0;
    const le = (n, b) => { const a = []; for (let i = 0; i < b; i++) a.push((n >>> (8 * i)) & 255); return a; };
    for (const [name, data] of files) { const nm = enc.encode(name), crc = CRC(data);
      const head = [...le(0x04034b50, 4), ...le(20, 2), 0, 0, 0, 0, 0, 0, 0x21, 0, ...le(crc, 4), ...le(data.length, 4), ...le(data.length, 4), ...le(nm.length, 2), 0, 0];
      parts.push(new Uint8Array(head), nm, data); cen.push([...le(0x02014b50, 4), ...le(20, 2), ...le(20, 2), 0, 0, 0, 0, 0, 0, 0x21, 0, ...le(crc, 4), ...le(data.length, 4), ...le(data.length, 4), ...le(nm.length, 2), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, ...le(off, 4), ...nm]);
      off += head.length + nm.length + data.length; }
    const c = new Uint8Array(cen.flat()); return new Blob([...parts, c, new Uint8Array([...le(0x06054b50, 4), 0, 0, 0, 0, ...le(files.length, 2), ...le(files.length, 2), ...le(c.length, 4), ...le(off, 4), 0, 0])], { type: 'application/zip' }); }
  function unzip(buf) {   // stored entries only (what csvBundle writes); a compressed entry is refused with its name
    const d = new DataView(buf), u8 = new Uint8Array(buf), dec = new TextDecoder(), out = {}; let i = 0;
    while (i + 30 <= u8.length && d.getUint32(i, true) === 0x04034b50) { const method = d.getUint16(i + 8, true), size = d.getUint32(i + 18, true), nl = d.getUint16(i + 26, true), xl = d.getUint16(i + 28, true), name = dec.decode(u8.subarray(i + 30, i + 30 + nl));
      if (method !== 0) throw new Error(name + ' is compressed; save the bundle from Groovy or zip with no compression'); out[name] = dec.decode(u8.subarray(i + 30 + nl + xl, i + 30 + nl + xl + size)); i += 30 + nl + xl + size; }
    return out; }
  function csvBundle() { const snap = snapshot(), enc = new TextEncoder(); return zip(TABLES.map(t => [t + '.csv', enc.encode(toCsv(snap[t] || []))])); }
  function openBundle(buf) { const files = unzip(buf), o = { format: 'groovy-rows/1' }; for (const t of TABLES) if (files[t + '.csv'] != null) o[t] = fromCsv(files[t + '.csv']);
    restore(o); return Object.keys(files).length; }
  function split(c) { const at = Math.floor(st.pos); if (at <= +c.bar || at >= +c.bar + +c.bars) return;
    const right = { ...c, clip: c.clip + 'b', bar: String(at), bars: String(+c.bar + +c.bars - at) };
    edit({ op: 'group', ops: [{ op: 'row', row: c, from: { bars: c.bars }, to: { bars: String(at - +c.bar) } }, { op: 'add', table: 'clips', row: right }], what: 'clips' }); }
  function say(t) { const s = document.getElementById('saybar'); if (!s) return; s.textContent = t; clearTimeout(say.t); say.t = setTimeout(() => { if (s.textContent === t) s.textContent = ''; }, 3500); }

  const ACTS = {
    'act.play': () => st.playing ? stop() : start(), 'act.stop': () => { stop(); st.pos = 0; changed('pos'); },
    'act.loop': () => { st.loop = !st.loop; changed('loop'); }, 'act.theme': () => DAW.theme && DAW.theme(), 'act.card': () => DAW.card && DAW.card(), 'act.metro': () => { st.metro = !st.metro; changed('m'); },
    'act.rec': () => { st.rec = !st.rec; changed('r'); }, 'act.learn': () => { st.learn = !st.learn; say(st.learn ? 'Turn a dial here, then move a knob on your controller' : 'Learn off'); changed('learn'); },
    'act.undo': undo, 'act.redo': redo,
    'act.save': () => download(new Blob([JSON.stringify(snapshot(), null, 1)], { type: 'application/json' }), fileName('.groovy.json')),
    'act.open': () => { const i = document.createElement('input'); i.type = 'file'; i.accept = '.json,.zip,.mid,.midi,audio/*'; i.onchange = () => i.files[0] && openFile(i.files[0]); i.click(); },
    'act.wav': async () => { say('Rendering the rows…'); const b = await render(); download(wav(b), fileName('.wav')); say('WAV ready: ' + b.duration.toFixed(1) + ' s' + (b.trimmed ? ', turned down ' + (-b.trimmed).toFixed(1) + ' dB to stay under full scale' : '')); },
    'act.stems': async () => { for (const t of tracks()) { say('Rendering ' + t.name + '…'); download(wav(await render({ solo: t.track })), fileName('-' + t.track + '.wav')); } say('Stems ready: one WAV per track'); },
    'act.midiout': () => download(new Blob([midiOut()], { type: 'audio/midi' }), fileName('.mid')),
    'act.midiin': () => midiInput().then(say).catch(e => say('MIDI: ' + e.message)),
    'act.capture': () => { const n = capture(); say(n ? 'Captured ' + n + ' notes into a new clip' : 'Play something first: the last minute you play is kept'); },
    'act.master': () => { say('Measuring loudness…'); masterIt().then(r => say(`Was ${r.before} LUFS; master level set to ${r.gain} to aim for ${r.target} LUFS`)); },
    'act.patloop': patLoop, 'act.sheet': sheet,
    'act.abA': e => abSlot('A', e && e.shiftKey), 'act.abB': e => abSlot('B', e && e.shiftKey), 'act.abback': abBack, 'act.abdiff': abDiff,
    'act.csvout': () => { download(csvBundle(), fileName('-rows.zip')); say('Saved every table as its own CSV file, in one zip'); },
    'act.mic': () => micSample().then(say).catch(e => say('Microphone: ' + e.message)),
  };
  function wire(w) {
    const { el, row, k } = w, b = row.binds.split('|')[0];
    if (ACTS[b]) return el.addEventListener('click', ACTS[b]);
    if (b === 'act.focus') return el.addEventListener('click', () => { const trs = tracks(), i = trs.findIndex(t => t.track === st.focus); st.focus = trs[(i + 1) % trs.length].track; engine.live(); changed('focus'); });
    if (b === 'act.preset') { st.preset = 0; const pick = d => { const ps = R.presets || []; if (!ps.length) return; const ins = S.inst[st.focus], tr = R.tracks.find(t => t.track === st.focus);
        if (!ins || !tr || tr.kind !== 'synth') return say('Presets are for synth tracks'); st.preset = ((st.preset || 0) + d + ps.length) % ps.length; const p = ps[st.preset];
        const ops = Object.keys(p).filter(a => a in ins && p[a] !== '').map(a => ({ op: 'set', obj: ins, attr: a, from: ins[a], to: num(p[a]), row: 'inst:' + st.focus + '.' + a }));
        edit({ op: 'group', ops, what: 'preset' }); say('Preset ' + p.preset + ': ' + p.why); };
      let acc = 0; el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); const mv = ev => { acc += ev.movementY; if (Math.abs(acc) > 18) { pick(acc > 0 ? 1 : -1); acc = 0; } };
        const up = () => { el.removeEventListener('pointermove', mv); el.removeEventListener('pointerup', up); }; el.addEventListener('pointermove', mv); el.addEventListener('pointerup', up); });
      el.addEventListener('click', () => pick(1));
      el.addEventListener('wheel', e => { e.preventDefault(); pick(e.deltaY > 0 ? 1 : -1); }, { passive: false }); el.tabIndex = 0;
      return el.addEventListener('keydown', e => { if (e.key === 'ArrowUp' || e.key === 'ArrowRight') pick(1); if (e.key === 'ArrowDown' || e.key === 'ArrowLeft') pick(-1); }); }
    if (k.kind === 'tap') { let taps = []; return el.addEventListener('click', () => { const t = performance.now(); if (taps.length && t - taps[taps.length - 1] > 2100) taps = []; taps.push(t); taps = taps.slice(-6);
      if (taps.length >= 4) set('song.tempo', Math.round(60000 / ((taps[taps.length - 1] - taps[0]) / (taps.length - 1)))); }); }
    if (k.kind === 'picker') return el.addEventListener('click', () => { st.lastBind = { bind: b, track: w.track }; cycle(b, w.track); if (b === 'song.meter') dirty(); });
    if (k.kind === 'drum_pad') return el.addEventListener('pointerdown', e => { const p = e.target.dataset.pitch; if (!p) return; ensure();
      const r = e.target.getBoundingClientRect(), dist = Math.hypot(e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2) / (r.width / 2), vel = Math.round(127 * (1 - Math.min(.8, dist * .6)));
      const x = engine.nodes.strip.drums; drum(AC, x ? x.in : engine.nodes.sum, +p, AC.currentTime, vel); played('drums', +p, vel); flash('pads', p); });
    if (k.kind === 'keys') return el.addEventListener('pointerdown', e => { const p = e.target.dataset.pitch; if (!p) return; ensure(); voice(AC, engine.nodes, S, st.focus, +p, AC.currentTime, .4, 100); played(st.focus, +p, 100); flash('keys', p); });
    if (k.kind === 'chord_pad') return el.addEventListener('pointerdown', e => { const c = e.target.dataset.chord; if (!c) return; ensure();
      const tr = R.tracks.find(t => t.track === st.focus), to = tr && tr.kind !== 'drums' ? st.focus : (tracks().find(t => t.kind === 'synth') || {}).track; if (!to) return;
      for (const p of c.split(' ').map(Number)) { voice(AC, engine.nodes, S, to, p, AC.currentTime, .8, 85); played(to, p, 85); } });
    if (['adsr', 'eq_curve', 'lfo_shape', 'waveform', 'filter_curve'].includes(k.kind)) return wirePlot(w);
    if (k.family === 'grid') return wireGrid(w);
    if (k.kind === 'toggle' || k.kind === 'button') return el.addEventListener('click', () => set(b, get(b, w.track) ? 0 : 1, w.track));
    if (k.kind === 'number') { const edit1 = () => { const d = el.querySelector('.num'); if (!d.isContentEditable) return; d.contentEditable = 'false'; set(b, +d.textContent.trim(), w.track); refresh(); };
      el.addEventListener('dblclick', () => { const d = el.querySelector('.num'); d.contentEditable = 'true'; d.focus(); document.getSelection().selectAllChildren(d); });
      el.addEventListener('keydown', e => { const d = el.querySelector('.num'); if (d.isContentEditable && e.key === 'Enter') { e.preventDefault(); edit1(); } }); el.addEventListener('focusout', edit1); }
    if (k.family === 'rotary' || k.family === 'linear' || k.kind === 'xy_pad' || k.kind === 'number') {
      if (k.input === 'none') return;
      el.addEventListener('pointerdown', e => { if (e.target.isContentEditable) return; e.preventDefault(); el.setPointerCapture(e.pointerId); st.lastBind = { bind: b, track: w.track };
        const parts = row.binds.split('|'), start0 = parts.map(p => to01(p, get(p, w.track))), x0 = e.clientX, y0 = e.clientY, rect = el.getBoundingClientRect();
        const vert = ['fader', 'mod_wheel', 'pitch_bend'].includes(k.kind), choice = range(parts[0]).curve === 'choice';
        const abs = ev => { const c = el.querySelector('canvas').getBoundingClientRect(); return vert ? 1 - (ev.clientY - c.top) / c.height : (ev.clientX - c.left) / c.width; };
        const mv = ev => { if (k.kind === 'xy_pad') { const c = el.querySelector('canvas').getBoundingClientRect();
            set(parts[0], from01(parts[0], (ev.clientX - c.left) / c.width), w.track); set(parts[1], from01(parts[1], 1 - (ev.clientY - c.top) / c.height), w.track); return; }
          if (k.kind === 'jog') return seek(st.pos + (ev.movementX + ev.movementY) / 200);
          if (k.kind === 'ribbon') return set(parts[0], from01(parts[0], abs(ev)), w.track);
          const d = k.family === 'linear' && !vert ? (ev.clientX - x0) / rect.width : (y0 - ev.clientY) / (vert ? rect.height : choice ? 60 : 150);
          set(parts[0], from01(parts[0], start0[0] + d), w.track); };
        if (k.kind === 'ribbon' || k.kind === 'xy_pad') mv(e);
        const up = () => { el.removeEventListener('pointermove', mv); el.removeEventListener('pointerup', up); el.removeEventListener('pointercancel', up); if (k.spring === 'yes') set(parts[0], 0, w.track); };
        el.addEventListener('pointermove', mv); el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); });
      el.addEventListener('wheel', e => { e.preventDefault(); if (k.kind === 'jog') return seek(st.pos + Math.sign(e.deltaY) * .25); nudge(b, -Math.sign(e.deltaY) * .03, w.track); }, { passive: false });
      el.tabIndex = 0; el.addEventListener('keydown', e => { const d = { ArrowUp: .02, ArrowRight: .02, ArrowDown: -.02, ArrowLeft: -.02 }[e.key]; if (!d) return; e.preventDefault();
        if (k.kind === 'jog') return seek(st.pos + Math.sign(d) * (e.shiftKey ? 1 : .25)); nudge(b, d * (e.shiftKey ? 5 : 1), w.track);
        if (k.spring === 'yes') { clearTimeout(w.spr); w.spr = setTimeout(() => set(b, 0, w.track), 300); } });
    }
  }
  function cycle(b, track) { const r = range(b), i = r.choices.map(num).indexOf(num(get(b, track))); set(b, r.choices[(i + 1) % r.choices.length], track); }
  function wirePlot(w) {
    const { el, k } = w, parts = w.row.binds.split('|'), cv = () => el.querySelector('canvas').getBoundingClientRect();
    if (k.kind === 'waveform') return el.addEventListener('click', e => { const c = cv(); seek((e.clientX - c.left) / c.width * S.song.bars); });
    if (k.kind === 'lfo_shape') return el.addEventListener('click', () => cycle('inst.lfo_shape'));
    el.addEventListener('pointerdown', e => { e.preventDefault(); el.setPointerCapture(e.pointerId); const c = cv(), x = (e.clientX - c.left) / c.width;
      if (k.kind === 'filter_curve') { const mv = ev => { set(parts[0], from01(parts[0], (ev.clientX - c.left) / c.width), w.track); set(parts[1], from01(parts[1], 1 - (ev.clientY - c.top) / c.height), w.track); }; mv(e);   // across = cutoff, up = resonance
        const up = () => { el.removeEventListener('pointermove', mv); el.removeEventListener('pointerup', up); }; el.addEventListener('pointermove', mv); el.addEventListener('pointerup', up); return; }
      if (k.kind === 'eq_curve') { const b = parts[x < .35 ? 0 : x < .65 ? 1 : 2]; const mv = ev => set(b, from01(b, 1 - (ev.clientY - c.top) / c.height), w.track); mv(e);
        const up = () => { el.removeEventListener('pointermove', mv); el.removeEventListener('pointerup', up); }; el.addEventListener('pointermove', mv); el.addEventListener('pointerup', up); return; }
      // ADSR: grab the nearest point. Attack and release move in time, decay in time and level, sustain in level
      const [a, d] = parts.map(p => +get(p)), r = +get(parts[3]), tot = a + d + 1 + r, xs = [a / tot, (a + d) / tot, (a + d + 1) / tot, 1], which = xs.map((v, i) => [Math.abs(v - x), i]).sort((p, q) => p[0] - q[0])[0][1];
      const mv = ev => { const nx = Math.max(.001, (ev.clientX - c.left) / c.width), ny = 1 - (ev.clientY - c.top) / c.height;
        if (which === 0) set(parts[0], nx * tot, w.track); if (which === 1) { set(parts[1], nx * tot - a, w.track); set(parts[2], ny, w.track); }
        if (which === 2) set(parts[2], ny, w.track); if (which === 3) set(parts[3], nx * tot - (a + d + 1), w.track); };
      const up = () => { el.removeEventListener('pointermove', mv); el.removeEventListener('pointerup', up); }; el.addEventListener('pointermove', mv); el.addEventListener('pointerup', up); });
  }
  function wireGrid(w) {
    const { el, k } = w, grid = () => el.querySelector('.grid');
    el.addEventListener('click', e => {
      const sc = e.target.closest('.scene'); if (sc) { st.scene = st.scene === sc.dataset.scene ? null : sc.dataset.scene; if (st.scene && !st.playing) start(); changed('scene'); return; }
      if (e.target.closest('.addtrack')) return addTrack();
      const am = e.target.closest('[data-arm]'); if (am) { const t = R.tracks.find(x => x.track === am.dataset.arm); return edit({ op: 'row', row: t, from: { arm: t.arm || '0' }, to: { arm: t.arm === '1' ? '0' : '1' }, what: 'tracks' }); }
      const sw = e.target.closest('[data-swing]'); if (sw) { const t = R.tracks.find(x => x.track === sw.dataset.swing); return edit({ op: 'row', row: t, from: { swing: t.swing || '1' }, to: { swing: t.swing === '0' ? '1' : '0' }, what: 'tracks' }); }
      const po = e.target.closest('[data-patop]'); if (po) return patOp(po.dataset.patop, po.dataset.arg, grid().dataset.pattern);
      if (e.target.closest('[data-bake]')) return bakeArp();
      const lm = e.target.closest('[data-lanemode]'); if (lm) { st.laneMode = lm.dataset.lanemode; return changed('lane'); }
      const dr = e.target.closest('[data-drumrow]'); if (dr) { st.drumRow = +dr.dataset.drumrow; return changed('lane'); }
      const fo = e.target.closest('.folder'); if (fo) { st['fold_' + fo.dataset.folder] = !st['fold_' + fo.dataset.folder]; return changed('fold'); }
      const step = e.target.closest('.step'); if (step) { const pat = grid().dataset.pattern; if (!pat || !e.altKey) return; const s = +step.dataset.step, p = +step.dataset.pitch, n = notesOf(pat).find(n => n.step === s && n.pitch === p);
        if (n) edit({ op: 'row', row: n.row, from: { ratchet: n.row.ratchet }, to: { ratchet: String(n.ratchet % 4 + 1) }, what: 'notes' }); return; }
      if (k.kind === 'piano_roll') { const pat = grid().dataset.pattern; if (!pat) return; const note = e.target.closest('i[data-i]');
        if (st.dragged) { st.dragged = false; return; }
        if (note) return edit({ op: 'del', table: 'notes', row: R.notes[+note.dataset.i], what: 'notes' });
        const row = e.target.closest('.prow'); if (!row) return; let p = +row.dataset.pitch; const sc = scaleOf(); if (!sc.includes(p % 12)) p += sc.includes((p + 1) % 12) ? 1 : -1;
        const rect = row.getBoundingClientRect(), s = Math.max(0, Math.min(spb() - 1, Math.floor((e.clientX - rect.left) / rect.width * spb())));
        const chord = e.shiftKey ? chordIn(p, sc) : [p];   // Shift-click: a triad built from the key, rooted on that note
        return edit({ op: 'group', what: 'notes', ops: chord.map(q => ({ op: 'add', table: 'notes', row: { pattern: pat, step: String(s), len: e.shiftKey ? '4' : '2', pitch: String(q), vel: '96', prob: '1', ratchet: '1' } })) }); }
      if (k.kind === 'automation') { const lane = e.target.closest('.alane'); if (!lane) return; const p = lane.dataset.param, svg = lane.querySelector('svg').getBoundingClientRect();
        if (st.dragged) { st.dragged = false; return; }
        const dot = e.target.closest('circle'); if (dot) { const hit = R.automation.find(a => a.param === p && a.bar === dot.dataset.bar); return hit && edit({ op: 'del', table: 'automation', row: hit, what: 'auto' }); }
        const bar = Math.round((e.clientX - svg.left) / svg.width * S.song.bars * 4) / 4, v = from01(bindOf(p), (50 - (e.clientY - svg.top) / svg.height * 54) / 44);
        return edit({ op: 'add', table: 'automation', row: { param: p, bar: String(bar), value: String(v) }, what: 'auto' }); }
      if (k.kind === 'chain') { const chip = e.target.closest('.fxchip[data-slot]'); if (!chip) return; const r = R.inserts.find(x => x.strip === w.track && x.slot === chip.dataset.slot);
        edit({ op: 'row', row: r, from: { on: r.on }, to: { on: +r.on ? '0' : '1' }, what: 'inserts' }); rebuild(); return; }
      if (k.kind === 'arrangement') { if (e.target.closest('.clip') || e.target.closest('[data-ruler]')) return; const lane = e.target.closest('.lane'); if (lane) { st.focus = lane.dataset.track; st.sel = null; engine.live(); changed('focus'); } }
    });
    el.addEventListener('contextmenu', e => { const step = e.target.closest('.step'); if (!step) return; e.preventDefault(); const pat = grid().dataset.pattern;
      const n = notesOf(pat).find(n => n.step === +step.dataset.step && n.pitch === +step.dataset.pitch); if (!n) return; const next = { 1: .75, .75: .5, .5: .25, .25: 1 }[n.prob] || 1;
      edit({ op: 'row', row: n.row, from: { prob: n.row.prob }, to: { prob: String(next) }, what: 'notes' }); });
    el.addEventListener('wheel', e => { const note = e.target.closest('i[data-i]'); if (!note || k.kind !== 'piano_roll') return; e.preventDefault(); const r = R.notes[+note.dataset.i];
      edit({ op: 'row', row: r, from: { vel: r.vel }, to: { vel: String(Math.max(1, Math.min(127, +r.vel - Math.sign(e.deltaY) * 8))) }, what: 'notes' }); }, { passive: false });
    el.addEventListener('keydown', e => { const chip = e.target.closest('.fxchip[data-slot]'); if (!chip || !/Arrow(Left|Right)/.test(e.key)) return; const list = R.inserts.filter(x => x.strip === w.track).sort((a, b) => +a.slot - +b.slot);
      const i = list.findIndex(x => x.slot === chip.dataset.slot), j = i + (e.key === 'ArrowRight' ? 1 : -1); if (j < 0 || j >= list.length) return;
      edit({ op: 'group', ops: [{ op: 'row', row: list[i], from: { slot: list[i].slot }, to: { slot: list[j].slot } }, { op: 'row', row: list[j], from: { slot: list[j].slot }, to: { slot: list[i].slot } }], what: 'inserts' }); rebuild(); });
    el.addEventListener('pointerdown', e => {   // drags that edit rows: paint steps, move and resize notes, draw stalks and lanes, move automation points
      if (e.button !== 0 || e.altKey) return;
      const src = e.target.closest('.node.src');
      if (src) { e.preventDefault(); const t = R.tracks.find(x => x.track === src.dataset.src); src.classList.add('lift');
        const up = ev => { removeEventListener('pointerup', up); src.classList.remove('lift'); const hit = document.elementFromPoint(ev.clientX, ev.clientY), dst = hit && hit.closest && hit.closest('.node.dst');
          if (!dst || !t || (t.bus || 'master') === dst.dataset.dst) return; if (dst.dataset.dst !== 'master' && R.tracks.some(x => x.track === dst.dataset.dst)) return say('A track cannot feed another track');
          edit({ op: 'row', row: t, from: { bus: t.bus }, to: { bus: dst.dataset.dst }, what: 'tracks' }); rebuild(); say(t.name + ' now goes to ' + (dst.dataset.dst === 'master' ? 'Master' : 'the ' + dst.dataset.dst + ' bus')); };
        addEventListener('pointerup', up); return; }
      const step = e.target.closest('.step');
      if (step) { const pat = grid().dataset.pattern; if (!pat) return; e.preventDefault(); const p0 = +step.dataset.pitch, s0 = +step.dataset.step, on = !notesOf(pat).some(n => n.step === s0 && n.pitch === p0);
        st.drumRow = p0; const ops = [];
        const paint = (p, s) => { const n = notesOf(pat).find(n => n.step === s && n.pitch === p); if (on === !!n) return;
          const op = n ? { op: 'del', table: 'notes', row: n.row } : { op: 'add', table: 'notes', row: { pattern: pat, step: String(s), len: '1', pitch: String(p), vel: '100', prob: '1', ratchet: '1' } };
          doOp(op, false); ops.push(op); changed('notes'); };
        paint(p0, s0);
        const mv = ev => { const t = document.elementFromPoint(ev.clientX, ev.clientY), b = t && t.closest && t.closest('.step'); if (b && +b.dataset.pitch === p0) paint(p0, +b.dataset.step); };
        const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (ops.length) { ops.forEach(o => doOp(o, true)); edit({ op: 'group', ops, what: 'notes' }); } };
        addEventListener('pointermove', mv); addEventListener('pointerup', up); return; }
      const lane = e.target.closest('[data-vlane]');
      if (lane) { const pat = grid().dataset.pattern; if (!pat) return; e.preventDefault(); const mode = lane.dataset.vlane, rows = new Map();
        const put = ev => { const b = lane.getBoundingClientRect(), u = Math.max(0, Math.min(1, 1 - (ev.clientY - b.top) / b.height)), s = Math.floor((ev.clientX - b.left) / b.width * spb());
          const ns = notesOf(pat).filter(n => (lane.dataset.pitch ? n.pitch === +lane.dataset.pitch : true) && n.step === s); if (!ns.length) return;
          const col = { vel: 'vel', chance: 'prob', gate: 'len', ratchet: 'ratchet' }[mode], val = LANE[mode](u);
          for (const n of ns) { if (!rows.has(n.row)) rows.set(n.row, { [col]: n.row[col] }); n.row[col] = val; } dirty(); changed('notes'); };
        put(e); const mv = ev => put(ev);
        const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (!rows.size) return;
          const ops = [...rows].map(([row, from]) => { const col = Object.keys(from)[0]; return { op: 'row', row, from, to: { [col]: row[col] } }; }); ops.forEach(o => Object.assign(o.row, o.from)); edit({ op: 'group', ops, what: 'notes' }); };
        addEventListener('pointermove', mv); addEventListener('pointerup', up); return; }
      const note = k.kind === 'piano_roll' && e.target.closest('i[data-i]');
      if (note) { const r = R.notes[+note.dataset.i], nb = note.getBoundingClientRect(), gb = grid().getBoundingClientRect(), edge = e.clientX > nb.right - 6, x0 = e.clientX, y0 = e.clientY;
        const rowH = (note.parentElement.getBoundingClientRect().height) || 6, from = { step: r.step, len: r.len, pitch: r.pitch }; let moved = false;
        const mv = ev => { const ds = Math.round((ev.clientX - x0) / gb.width * spb()), dp = -Math.round((ev.clientY - y0) / rowH); if (!ds && !dp && !moved) return; moved = true;
          if (edge) r.len = String(Math.max(1, Math.min(spb() - +from.step, +from.len + ds)));
          else { r.step = String(Math.max(0, Math.min(spb() - +from.len, +from.step + ds))); r.pitch = String(Math.max(0, Math.min(127, +from.pitch + dp))); } dirty(); changed('drag'); };
        const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (!moved) return; st.dragged = true; setTimeout(() => { st.dragged = false; }, 0);
          const to = { step: r.step, len: r.len, pitch: r.pitch }; Object.assign(r, from); edit({ op: 'row', row: r, from, to, what: 'notes' }); };
        e.preventDefault(); addEventListener('pointermove', mv); addEventListener('pointerup', up); return; }
      const dot = k.kind === 'automation' && e.target.closest('circle');
      if (dot) { const al = dot.closest('.alane'), p = al.dataset.param, hit = R.automation.find(a => a.param === p && a.bar === dot.dataset.bar); if (!hit) return; e.preventDefault();
        const svg = al.querySelector('svg'), from = { bar: hit.bar, value: hit.value }; let moved = false;
        const mv = ev => { const b = svg.getBoundingClientRect(); moved = true; hit.bar = String(Math.max(0, Math.min(S.song.bars, Math.round((ev.clientX - b.left) / b.width * S.song.bars * 4) / 4)));
          hit.value = String(from01(bindOf(p), (50 - (ev.clientY - b.top) / b.height * 54) / 44)); changed('drag'); };
        const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (!moved) return; st.dragged = true; setTimeout(() => { st.dragged = false; }, 0);
          const to = { bar: hit.bar, value: hit.value }; Object.assign(hit, from); edit({ op: 'row', row: hit, from, to, what: 'auto' }); };
        addEventListener('pointermove', mv); addEventListener('pointerup', up); }
    });
    if (k.kind === 'arrangement') {   // clips: drag to move, drag the right edge to stretch, Alt-drag to copy, double-click a lane to add, Alt+S splits at the playhead
      el.addEventListener('pointerdown', e => {
        const ruler = e.target.closest('[data-ruler]'), g = grid(), W = (g.getBoundingClientRect().width - 70) / S.song.bars, x0 = e.clientX;
        if (ruler) { const r = ruler.getBoundingClientRect(), b0 = Math.round((e.clientX - r.left) / r.width * S.song.bars); seek((e.clientX - r.left) / r.width * S.song.bars);
          const mv = ev => { const b1 = Math.round((ev.clientX - r.left) / r.width * S.song.bars); if (b1 === b0) return; st.loop = true;
            edit({ op: 'group', ops: [{ op: 'set', obj: S.song, attr: 'loop_start', from: S.song.loop_start, to: Math.min(b0, b1) }, { op: 'set', obj: S.song, attr: 'loop_end', from: S.song.loop_end, to: Math.max(b0, b1) }], what: 'loop' }, true); };
          const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (st.loop) edit({ op: 'group', ops: [], what: 'loop' }); }; addEventListener('pointermove', mv); addEventListener('pointerup', up); return; }
        const ce = e.target.closest('.clip'); if (!ce) return; e.preventDefault(); let c = R.clips.find(c => c.clip === ce.dataset.clip); if (!c) return; st.sel = c; const grip = e.target.classList.contains('grip');
        if (e.altKey && !grip) { const copy = { ...c, clip: c.clip + 'c' + Date.now().toString(36).slice(-4) }; edit({ op: 'add', table: 'clips', row: copy, what: 'clips' }); c = copy; st.sel = c; }
        const from = { bar: c.bar, bars: c.bars };
        const mv = ev => { const db = Math.round((ev.clientX - x0) / W); if (grip) c.bars = String(Math.max(1, Math.min(S.song.bars - +c.bar, +from.bars + db))); else c.bar = String(Math.max(0, Math.min(S.song.bars - +c.bars, +from.bar + db))); changed('drag'); };
        const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); const to = { bar: c.bar, bars: c.bars }; Object.assign(c, from);
          if (to.bar !== from.bar || to.bars !== from.bars) edit({ op: 'row', row: c, from, to, what: 'clips' }); else changed('sel'); };
        addEventListener('pointermove', mv); addEventListener('pointerup', up); });
      el.addEventListener('dblclick', e => { const lane = e.target.closest('.lane'); if (!lane || e.target.closest('.clip')) return; const r = lane.getBoundingClientRect(), bar = Math.floor((e.clientX - r.left - 70) / (r.width - 70) * S.song.bars);
        const t = lane.dataset.track, pat = (R.clips.find(c => c.track === t) || {}).pattern || ('p_' + t); edit({ op: 'add', table: 'clips', row: { clip: 'n' + Date.now().toString(36), track: t, pattern: pat, bar: String(Math.max(0, bar)), bars: '1' }, what: 'clips' }); });
    }
  }
  function addTrack() {
    const n = R.tracks.length + 1, id = 'synth' + n, colors = ['#f78fb3', '#63cdda', '#f3a683', '#cf6a87', '#786fa6'];
    const inst = { ...R.instruments.find(i => i.track === 'keys'), track: id }, strip = { ...R.strips.find(s => s.strip === 'keys'), strip: id, gain: '0.5' };
    S.inst[id] = numify(inst); S.strips[id] = numify(strip);
    edit({ op: 'group', ops: [{ op: 'add', table: 'tracks', row: { track: id, name: 'Synth ' + n, kind: 'synth', color: colors[n % colors.length], bus: 'master', folder: '', step: 's2-02' } },
      { op: 'add', table: 'instruments', row: inst }, { op: 'add', table: 'strips', row: strip }], what: 'tracks' }); rebuildUI();
  }
  function rebuildUI() { const pbBar = document.getElementById('pb'); for (const id of ['#a-top', '#a-viz', '#a-editor', '#a-rack', '#a-mixer', '#a-play']) $(id).innerHTML = ''; widgets.length = 0; tabsMade = null; mount(document); rebuild(); if (pbBar) $('#a-editor').appendChild(pbBar); }
  function flash(which, p) { if (reduced()) return; lit[which][p] = 1; changed('lit'); setTimeout(() => { delete lit[which][p]; changed('lit'); }, 180); }
  listeners.push((what) => { if (what !== 'pos' || !st.playing) return; const per = spb(), k = Math.round(st.pos * per), bar = Math.floor(k / per), s = k % per;
    for (const e of eventsInBar(bar, st.scene)) if (e.step === s) { if (e.track === 'drums') flash('pads', e.pitch); else if (e.track === st.focus) flash('keys', e.pitch); } });
  listeners.push((what) => { const rack = $('#a-rack'); if (rack) { const t = R.tracks.find(t => t.track === st.focus); rack.dataset.title = 'Instrument: ' + (t ? t.name + ' (' + ((S.inst[t.track] || {}).engine || 'drums') + ')' : ''); }
    if (['undo', 'redo', 'preset', 'macro.m1', 'macro.m2', 'macro.m3', 'tracks', 'inserts'].includes(what) || /^(inst|strip|song|fx|master)\./.test(what)) peaksSoon(); });

  window.DAW = { rows: R, S, st, esc, abSlot, abBack, diffRows, csvBundle, openBundle, toCsv, fromCsv, patOp, bakeArp, patLoop, sheet, euclid, get song() { return S.song; }, get inst() { return S.inst; }, get strips() { return S.strips; }, play, get, set, start, stop, render, wav, loudness, mount, changed, widgets,
    undo, redo, edit, snapshot, restore, midiOut, midiIn, capture, masterIt, seek, tab, say, spb, chords, notesOf, peaks: null,
    hear() { ensure(); if (!tapDest) { tapDest = AC.createMediaStreamDestination(); engine.nodes.out.connect(tapDest); }   // record what you hear (WebM/Opus)
      const rec = new MediaRecorder(tapDest.stream), parts = []; rec.ondataavailable = e => parts.push(e.data); rec.start(250);
      return { stop: () => new Promise(r => { rec.onstop = () => r(new Blob(parts, { type: rec.mimeType })); rec.stop(); }) }; },
    focus(t) { st.focus = t; engine.live(); changed('focus'); }, scene(s) { st.scene = s; changed('scene'); },
    async peaksFromRender() { const b = await render(); const d = b.getChannelData(0), n = 600, out = new Float32Array(n), k = Math.floor(d.length / n);
      for (let i = 0; i < n; i++) { let m = 0; for (let j = 0; j < k; j += 16) m = Math.max(m, Math.abs(d[i * k + j])); out[i] = m; } DAW.peaks = out; DAW.lastRender = b; changed('render'); return b; } };
})();
