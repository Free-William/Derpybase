// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// ToyView: Groovy as a portable player, for pages that are not Groovy's own (the Tableau viz extension and the Power BI
// custom visual). build.py wraps this file with feel.js's voice section (VX) and Groovy's shipped rows (SHIPPED) into
// toyview.js, one file with no other loads.
//
//   const v = ToyView.draw(el, tables, opts);  v.play(); v.stop(); v.setTempo(bpm); v.destroy();
//
// tables: an array of note rows, or an object shaped like GROOVY_ROWS ({sounds, channels, tones, mixer, effects,
//   patterns, notes, song}); a table left out comes from Groovy's shipped rows. A note row is Groovy's
//   {pattern, channel, step, pitch, velocity, semi, gate, chance, ratchet} or Studio's toy shape
//   {player, pad, step, velocity}, where the pad becomes the channel (tables.pads may say each pad's voice and hz).
// opts: {audio: 'on-click' | an AudioContext | null, reducedMotion, onStep(i), onSound(state), width, height,
//   pattern, mode: 'pattern' | 'song', volume}. With audio null it plays visually only: steps light and balls flow.
//
// It never reads window storage or Studio's page, builds its DOM with createElement and textContent only (the Power BI visual's lint refuses HTML strings), and
// makes sound only after a click inside el, because hosts block audio that starts by itself.
'use strict';
const FVOICE = {kick: 1, snare: 1, clap: 1, hat: 1, ohat: 1, shake: 1, pluck: 1, chime: 1};
const VROOT = {ping: 523.25, bell: 523.25, note: 523.25, mark: 523.25, blip: 523.25, boop: 392.44, la: 392.44, squelch: 261.63, doo: 261.63};
const SEMI = {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11};
const midi = n => { const m = /^([A-G])(#|b)?(-?\d)$/.exec(n || ''); return m ? 12 * (+m[3] + 1) + SEMI[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) : null; };
const hzOf = m => 440 * Math.pow(2, (m - 69) / 12);
const cut = t => 120 * Math.pow(100, t);
const num = (v, d) => { const x = parseFloat(v); return isFinite(x) ? x : d; };
function hash(str){ let h = 2166136261; for (let i = 0; i < str.length; i++){ h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822519); h ^= h >>> 13; h = Math.imul(h, 3266489917); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
const DRUMVOICE = {kick: 'kick', snare: 'snare', clap: 'clap', hat: 'hat', ohat: 'ohat', open: 'ohat', shake: 'shake', shaker: 'shake'};
const PALETTE = ['#b8401f', '#9a5a00', '#2e7a3c', '#22689e', '#5b45c9', '#93378a', '#bd2f63', '#1d7468', '#7d6a00'];

// ------------------------------------------------------------------ the rows: whatever the host gave, completed from the shipped rows
function rowsFrom(tables){
  const T = Array.isArray(tables) ? {notes: tables} : Object.assign({}, tables || {});
  const R = {};
  for (const k of ['sounds', 'channels', 'tones', 'mixer', 'effects', 'patterns', 'song']) R[k] = (T[k] && T[k].length ? T[k] : SHIPPED[k]).map(r => Object.assign({}, r));
  const toy = (T.notes || []).some(n => n && n.pad != null && n.channel == null);
  if (toy){
    // Studio's toy shape: each pad is a channel. Its voice comes from tables.pads, else from its name, else a mallet note.
    const pads = {}; (T.pads || []).forEach(p => { pads[p.pad] = p; });
    const ids = [...new Set(T.notes.map(n => String(n.pad)))];
    R.channels = []; R.mixer = []; R.tones = [];
    ids.forEach((id, i) => { const p = pads[id] || {}, v = p.voice || DRUMVOICE[id.toLowerCase()] || 'note', drum = !!FVOICE[v] && v !== 'pluck' && v !== 'chime', snd = 'pad_' + id;
      R.sounds.push({sound: snd, name: p.label || id, kind: drum ? 'drum' : 'lead', voice: v, hz: p.hz || '', transpose: 0, gain: 1, decay: 1, wave: '', about: ''});
      R.channels.push({channel: id, name: p.label || id, kind: drum ? 'drum' : 'lead', sound: snd, color: PALETTE[i % PALETTE.length], poly: 0, root: drum ? '' : 'A4', low: '', high: '', order: i + 1, swing: 1, hz: drum ? '' : p.hz || ''});
      R.mixer.push({channel: id, level: .8, pan: 0, mute: 0, solo: 0, echo: 0, reverb: .1}); });
  }
  R.notes = (T.notes && T.notes.length ? T.notes : SHIPPED.notes).map(n => toy
    ? {pattern: String(n.pattern || 'p1'), channel: String(n.pad), step: num(n.step, 0), pitch: '', velocity: num(n.velocity, .7), semi: 0, gate: 1, chance: 1, ratchet: 1}
    : {pattern: String(n.pattern), channel: String(n.channel), step: num(n.step, 0), pitch: n.pitch || '', velocity: num(n.velocity, .7), semi: num(n.semi, 0), gate: num(n.gate, 1), chance: num(n.chance, 1), ratchet: num(n.ratchet, 1)});
  // patterns the notes name but the rows don't: long enough for every note, in whole beats
  const known = new Set(R.patterns.map(p => p.pattern));
  if (toy || !R.notes.every(n => known.has(n.pattern))){
    const need = {}; R.notes.forEach(n => { need[n.pattern] = Math.max(need[n.pattern] || 0, n.step + 1); });
    const given = {}; (T.patterns || []).forEach(p => { given[p.pattern] = p; });
    R.patterns = Object.keys(need).map((id, i) => { const g = given[id] || {}; return {pattern: id, name: g.name || id, steps: num(g.steps, Math.max(8, Math.ceil(need[id] / 4) * 4)), color: g.color || PALETTE[i % PALETTE.length], bpm: g.bpm || g.tempo || ''}; });
    if (!T.song) R.song = R.patterns.map((p, i) => ({order: i + 1, pattern: p.pattern, bars: 1, label: p.name}));
  }
  // a tones row per channel: the newest rev
  const tone = {}; R.tones.forEach(t => { if (!tone[t.channel] || +t.rev > +tone[t.channel].rev) tone[t.channel] = t; }); R.tone = tone;
  R.fx = {}; R.effects.forEach(e => { R.fx[e.unit + '.' + e.param] = +e.value; });
  R.channels.sort((a, b) => num(a.order, 0) - num(b.order, 0));
  return R;
}

// ------------------------------------------------------------------ the look: a small scoped sheet, set as text
const CSS = `
.tv{--tv-ink:#1b2340;--tv-dim:#55607e;--tv-cell:#e3e9f6;--tv-panel:#fff;--tv-line:#cfd8ea;font:13px/1.3 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--tv-ink);background:var(--tv-panel);box-sizing:border-box;display:flex;flex-direction:column;gap:8px;padding:10px;height:100%;overflow:hidden;position:relative}
.tv *{box-sizing:border-box}
.tv-bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.tv-bar b{font-weight:650;letter-spacing:.01em}
.tv-play{font:inherit;font-weight:600;border:0;border-radius:8px;padding:6px 14px;background:#4b3fd1;color:#fff;cursor:pointer;transition:transform .12s cubic-bezier(.2,.8,.2,1),filter .12s}
.tv-play:hover{filter:brightness(1.12)}.tv-play:active{transform:scale(.96)}.tv-play:focus-visible{outline:3px solid #f2b705;outline-offset:2px}
.tv-sel{font:inherit;border:1px solid var(--tv-line);border-radius:6px;padding:4px 6px;background:#fff;color:var(--tv-ink)}
.tv-dim{color:var(--tv-dim)}
.tv-note{color:var(--tv-dim);font-size:12px;min-height:1.3em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
.tv-wrap{position:relative;flex:1;min-height:0;overflow:auto;display:flex;flex-direction:column}
.tv-grid{display:grid;gap:3px;align-items:stretch;flex:1;grid-auto-rows:minmax(14px,1fr)}
.tv-name{align-self:center;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding-right:6px;display:flex;align-items:center;gap:6px}
.tv-name i{width:9px;height:9px;border-radius:2px;flex:none}
.tv-cell{min-height:12px;max-height:44px;align-self:center;height:100%;border-radius:4px;background:var(--tv-cell);transition:transform .14s cubic-bezier(.2,.8,.2,1),filter .14s}
.tv-cell.beat{box-shadow:inset 2px 0 0 var(--tv-line)}
.tv-cell.on{background:var(--c)}
.tv-cell.now{outline:2px solid #4b3fd1;outline-offset:-1px}
.tv-cell.hit{transform:scale(1.18);filter:brightness(1.25)}
.tv-calm .tv-cell,.tv-calm .tv-play{transition:none}.tv-calm .tv-cell.hit{transform:none}
.tv-balls{position:absolute;left:0;top:0;pointer-events:none}
.tv-song{display:flex;gap:2px;height:8px;margin-left:var(--tv-head,110px)}
.tv-song i{flex:1;border-radius:3px;background:var(--c);opacity:.28;transition:opacity .2s}
.tv-song i.now{opacity:1}
.tv-calm .tv-song i{transition:none}
.tv-play.invite{animation:tvinvite 1.6s ease-in-out infinite}
@keyframes tvinvite{0%,100%{box-shadow:0 0 0 0 rgba(75,63,209,.45)}50%{box-shadow:0 0 0 6px rgba(75,63,209,0)}}
.tv-calm .tv-play.invite{animation:none}
`;

// ------------------------------------------------------------------ sound: a small mixer of the rows' strips, made on demand
function graph(C, R, volume){
  const G = {C, ch: {}};
  G.mIn = C.createGain(); G.lp = C.createBiquadFilter(); G.out = C.createGain(); G.lim = C.createDynamicsCompressor();
  G.lp.type = 'lowpass'; G.lp.Q.value = .5; G.lp.frequency.value = cut(num(R.fx['master.tone'], .5));
  G.lim.threshold.value = num(R.fx['master.limit'], -14); G.lim.ratio.value = 12; G.lim.knee.value = 6; G.lim.attack.value = .003; G.lim.release.value = .25;
  G.out.gain.value = num(R.fx['master.level'], .8) * volume;
  G.mIn.connect(G.lp); G.lp.connect(G.out); G.out.connect(G.lim); G.lim.connect(C.destination);
  G.rIn = C.createGain(); G.rv = C.createConvolver(); const sec = num(R.fx['reverb.seconds'], 1.6), n = Math.floor(C.sampleRate * sec), b = C.createBuffer(2, n, C.sampleRate); let s = 9137;
  for (let ch = 0; ch < 2; ch++){ const d = b.getChannelData(ch); for (let i = 0; i < n; i++){ s = (s * 16807) % 2147483647; d[i] = (s / 1073741823.5 - 1) * Math.pow(1 - i / n, 3.2) * .5; } }
  G.rv.buffer = b; G.rIn.connect(G.rv); G.rv.connect(G.mIn);
  const solo = R.mixer.some(m => +m.solo);
  R.channels.forEach(c => { const m = R.mixer.find(x => x.channel === c.channel) || {level: .8, pan: 0}, t = R.tone[c.channel] || {};
    const inp = C.createGain(), f = C.createBiquadFilter(), lvl = C.createGain(), pan = C.createStereoPanner ? C.createStereoPanner() : C.createGain(), rs = C.createGain();
    f.type = 'lowpass'; f.frequency.value = num(t.cutoff, 12000); f.Q.value = num(t.resonance, .7);
    lvl.gain.value = (solo ? +m.solo : !+m.mute) ? num(m.level, .8) : 0; if (pan.pan) pan.pan.value = num(m.pan, 0); rs.gain.value = num(m.reverb, 0);
    inp.connect(f); f.connect(lvl); lvl.connect(pan); pan.connect(G.mIn); pan.connect(rs); rs.connect(G.rIn);
    G.ch[c.channel] = {inp}; });
  G.dispose = () => { try { G.lim.disconnect(); } catch (e) {} };
  return G;
}
function voice(G, R, c, pitch, vel, t, o){
  const s = R.sounds.find(x => x.sound === c.sound), st = G.ch[c.channel]; if (!s || !st || !VX.voices[s.voice]) return false;
  const T = R.tone[c.channel] || {}, C = G.C, semi = num(T.tune, 0) + (o.semi || 0);
  let k = Math.pow(2, num(s.transpose, 0) / 12); const p = {};
  const base = c.kind === 'drum' ? num(s.hz, 200) : (c.hz ? +c.hz : hzOf(midi(pitch) != null ? midi(pitch) : midi(c.root) != null ? midi(c.root) : 69)), f = base * Math.pow(2, semi / 12);
  if (FVOICE[s.voice]) p.f = f; else { p.i = 0; k *= f / (VROOT[s.voice] || 523.25); }
  let out = st.inp;
  if (c.kind !== 'drum'){ const env = C.createGain(), at = Math.max(.001, num(T.attack, .005)), rel = num(T.release, .2), end = t + Math.max(at, o.hold);
    env.gain.setValueAtTime(0, t); env.gain.linearRampToValueAtTime(1, t + at); env.gain.setValueAtTime(1, end); env.gain.linearRampToValueAtTime(0, end + rel); env.connect(st.inp); out = env; }
  VX.mod({k, g: vel * num(s.gain, 1), d: num(s.decay, 1) * num(T.decay, 1), wave: s.wave || ''});
  try { VX.voices[s.voice](C, out, Math.max(C.currentTime, t), p); } finally { VX.mod({k: 1, g: 1, d: 1, wave: ''}); }
  return true;
}

// ------------------------------------------------------------------ the view
function draw(el, tables, opts){
  if (!el || !el.ownerDocument) throw new Error('ToyView.draw needs an element');
  opts = opts || {};
  const doc = el.ownerDocument, win = doc.defaultView || {};
  let R = rowsFrom(tables); const mk = (tag, cls, text) => { const e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const calm = () => opts.reducedMotion != null ? !!opts.reducedMotion : !!(win.matchMedia && win.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const S = {playing: false, pattern: opts.pattern && R.patterns.some(p => p.pattern === opts.pattern) ? opts.pattern : R.patterns[0].pattern, mode: opts.mode === 'song' ? 'song' : 'pattern',
    bpm: num(opts.bpm, num((R.patterns[0] || {}).bpm, num(R.fx['transport.bpm'], 110))), step: -1, fired: 0, landed: 0, G: null, own: false, sounded: false, timers: new Set()};
  const pat = id => R.patterns.find(p => p.pattern === id) || R.patterns[0];
  const patDiv = P => num(P && P.div, 4);
  const secBpm = s => s && s.bpm !== '' && s.bpm != null ? num(s.bpm, S.bpm) : S.bpm;
  const stepDur = (P, s) => 60 / secBpm(s) / patDiv(P);
  const swing = (k, c, P, s) => patDiv(P) === 4 && k % 2 && String(c.swing) !== '0' ? (num(R.fx['transport.swing'], 50) / 50 - 1) * stepDur(P, s) : 0;

  // the DOM, built with createElement and textContent only
  const root = mk('div', 'tv'); root.setAttribute('role', 'group'); root.setAttribute('aria-label', 'Groovy: a beat made of rows');
  if (opts.width) root.style.width = typeof opts.width === 'number' ? opts.width + 'px' : opts.width;
  if (opts.height) root.style.height = typeof opts.height === 'number' ? opts.height + 'px' : opts.height;
  const style = mk('style'); style.textContent = CSS; root.appendChild(style);
  const bar = mk('div', 'tv-bar'), play = mk('button', 'tv-play', '▶ Play'); play.type = 'button'; play.setAttribute('aria-pressed', 'false');
  const sel = mk('select', 'tv-sel'); sel.setAttribute('aria-label', 'Pattern');
  R.patterns.forEach(p => { const o = mk('option', null, p.name || p.pattern); o.value = p.pattern; sel.appendChild(o); });
  if (R.song.length > 1){ const o = mk('option', null, 'The whole song'); o.value = '__song'; sel.appendChild(o); }
  const tempo = mk('span', 'tv-dim'), note = mk('span', 'tv-note'), live = mk('span', null); live.setAttribute('aria-live', 'polite'); live.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)';
  bar.append(mk('b', null, 'Groovy'), play, sel, tempo, note, live); root.appendChild(bar);
  const wrap = mk('div', 'tv-wrap'), grid = mk('div', 'tv-grid'), canvas = mk('canvas', 'tv-balls'); canvas.setAttribute('aria-hidden', 'true');
  const song = mk('div', 'tv-song'); song.setAttribute('aria-hidden', 'true');
  wrap.append(grid, canvas); root.append(song, wrap); el.appendChild(root);
  function renderSong(){ song.textContent = ''; song.hidden = R.song.length < 2;
    R.song.forEach(x => { const i = mk('i'); i.style.setProperty('--c', pat(x.pattern).color || '#4b3fd1'); i.style.flexGrow = String(num(x.bars, 1) * num(pat(x.pattern).steps, 16)); i.title = x.label || x.pattern; song.appendChild(i); }); }
  function lightSong(g){ const kids = song.children; let at = 0; R.song.forEach((x, i) => { const len = num(pat(x.pattern).steps, 16) * num(x.bars, 1); if (kids[i]) kids[i].classList.toggle('now', S.mode === 'song' ? g >= at && g < at + len : x.pattern === S.pattern); at += len; }); }
  let cells = {};
  function renderGrid(){
    const P = pat(S.pattern), n = num(P.steps, 16), dv = patDiv(P); grid.textContent = ''; cells = {};
    grid.style.gridTemplateColumns = `minmax(64px,110px) repeat(${n},minmax(12px,1fr))`;
    R.channels.forEach(c => { const name = mk('div', 'tv-name'), sw = mk('i'); sw.style.background = c.color; name.append(sw, doc.createTextNode(c.name || c.channel)); grid.appendChild(name); cells[c.channel] = [];
      for (let k = 0; k < n; k++){ const d = mk('div', 'tv-cell' + (k % dv === 0 && k ? ' beat' : '')); d.style.setProperty('--c', c.color);
        if (R.notes.some(x => x.pattern === P.pattern && x.channel === c.channel && x.step === k)) d.classList.add('on'); grid.appendChild(d); cells[c.channel].push(d); } });
    sel.value = S.mode === 'song' ? '__song' : P.pattern; tempo.textContent = Math.round(S.bpm) + ' bpm';
    root.classList.toggle('tv-calm', calm()); renderSong(); lightSong(-1); sizeCanvas();
  }
  const say = t => { live.textContent = t; };
  // the note never empties, so the bar keeps its height and Play stays under the pointer on the first click
  function paintSound(){ note.textContent = !opts.audio ? 'Visual only: this host plays the beat without sound.' : S.G && S.G.C.state === 'running' ? 'Sound on.' : S.sounded ? 'This host kept sound off, so the beat plays visually.' : 'Click to turn sound on.'; }

  // sound: only after a click inside el
  function wake(){
    if (S.G || !opts.audio) return;
    let C = null;
    try { if (opts.audio === 'on-click'){ const AC = win.AudioContext || win.webkitAudioContext; if (AC){ C = new AC(); S.own = true; } } else if (typeof opts.audio === 'object') C = opts.audio; } catch (e) { C = null; }
    if (C){ try { if (C.state === 'suspended' && C.resume) C.resume(); S.G = graph(C, R, num(opts.volume, .264)); } catch (e) { S.G = null; } }
    const state = C ? C.state : 'suspended';
    if (!S.sounded){ S.sounded = true; if (typeof opts.onSound === 'function') try { opts.onSound(state); } catch (e) {} }
    if (C && C.state === 'suspended' && C.resume) C.resume().then(paintSound, paintSound);
    paintSound();
  }
  const onDown = () => wake();
  el.addEventListener('pointerdown', onDown); el.addEventListener('keydown', onDown);

  // the clock: steps scheduled a little ahead; sound on the audio clock, sight on timers
  const now = () => (win.performance ? win.performance.now() : Date.now()) / 1000;
  let Q = null, iv = 0;
  function songAt(g){ let at = 0; for (const s of R.song){ const P = pat(s.pattern), len = num(P.steps, 16) * num(s.bars, 1); if (g < at + len) return {pid: P.pattern, step: (g - at) % num(P.steps, 16), g, sec: s}; at += len; } return null; }
  const songLen = () => R.song.reduce((a, s) => a + num(pat(s.pattern).steps, 16) * num(s.bars, 1), 0);
  function fire(pos, t){
    const P = pat(pos.pid), sd = stepDur(P, pos.sec), G = S.G, lead = G ? G.C.currentTime - now() : 0, hits = [];
    R.notes.forEach(x => { if (x.pattern !== P.pattern || x.step !== pos.step) return; const c = R.channels.find(y => y.channel === x.channel); if (!c) return;
      const pass = String(pos.pass);
      if (hash(num(R.fx['groove.seed'], 1) + '|chance|' + pass + '|' + P.pattern + '|' + x.channel + '|' + pos.step) >= x.chance) return;
      hits.push(x); const r = Math.max(1, Math.min(4, Math.round(x.ratchet) || 1));
      if (G) for (let i = 0; i < r; i++) voice(G, R, c, x.pitch, Math.max(.02, Math.min(1, x.velocity)), t + swing(pos.step, c, P, pos.sec) + i * sd / r + lead, {semi: x.semi, hold: x.gate * sd / r}); });
    S.fired += hits.length;
    const p = Object.assign({}, pos), id = setTimeout(() => { S.timers.delete(id); show(p, hits); }, Math.max(0, (t - now()) * 1000)); S.timers.add(id);
  }
  function advance(pos){
    if (S.mode === 'song'){ const g = (pos.g + 1) % Math.max(1, songLen()), a = songAt(g); return Object.assign(a, {pass: 's' + (g === 0 ? pos.loop + 1 : pos.loop) + '.' + g, loop: g === 0 ? pos.loop + 1 : pos.loop}); }
    const n = num(pat(S.pattern).steps, 16), step = (pos.step + 1) % n, loop = step === 0 ? pos.loop + 1 : pos.loop; return {pid: S.pattern, step, g: step, loop, pass: 'p' + loop};
  }
  function tick(){ const t = now(); if (t - Q.t > .3) Q.t = t + .02; while (Q.t - t < .12){ const P = pat(Q.pos.pid); fire(Q.pos, Q.t); Q.t += stepDur(P, Q.pos.sec); Q.pos = advance(Q.pos); } }
  function show(pos, hits){
    if (!S.playing) return;
    if (pos.pid !== S.pattern){ S.pattern = pos.pid; renderGrid(); }
    const P = pat(S.pattern); for (const id in cells) cells[id].forEach((d, k) => d.classList.toggle('now', k === pos.step));
    S.step = pos.step; lightSong(pos.g);
    hits.forEach(x => { const d = (cells[x.channel] || [])[pos.step]; if (d && !calm()){ d.classList.add('hit'); const id = setTimeout(() => { S.timers.delete(id); d.classList.remove('hit'); }, 130); S.timers.add(id); } });
    Balls.land(pos, hits, num(P.steps, 16));
    if (typeof opts.onStep === 'function') try { opts.onStep(pos.step); } catch (e) {}
  }

  // the balls: each channel's ball in its own colour hops to its next note and lands with a ring; none with reduced motion
  const Balls = (() => {
    const B = {}, rings = []; let raf = 0;
    const center = (ch, k) => { const d = (cells[ch] || [])[k]; if (!d) return null; return {x: d.offsetLeft + d.offsetWidth / 2, y: d.offsetTop + d.offsetHeight / 2}; };
    function land(pos, hits, n){
      if (calm()){ clear(); return; }
      const t = now(), sd = stepDur();
      hits.forEach(x => { const to = center(x.channel, pos.step); if (!to) return; S.landed++;
        const nexts = R.notes.filter(y => y.pattern === pos.pid && y.channel === x.channel).map(y => y.step).sort((a, b) => a - b), nk = nexts.find(s => s > pos.step), next = nk != null ? nk : nexts[0];
        const dist = ((next - pos.step + n) % n) || n, c = R.channels.find(y => y.channel === x.channel) || {};
        B[x.channel] = {from: to, to: center(x.channel, next) || to, t0: t, dur: dist * sd, color: c.color || '#4b3fd1', wrap: next <= pos.step};
        rings.push({x: to.x, y: to.y, t0: t, color: c.color || '#4b3fd1', v: x.velocity}); });
      if (!raf) raf = win.requestAnimationFrame ? win.requestAnimationFrame(frame) : 0;
    }
    function frame(){
      raf = 0; const ctx = canvas.getContext && canvas.getContext('2d'); if (!ctx || !S.playing) return;
      const dpr = win.devicePixelRatio || 1; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, canvas.width, canvas.height);
      const t = now(), h = 18;
      for (let i = rings.length - 1; i >= 0; i--){ const r = rings[i], u = (t - r.t0) / .45; if (u >= 1){ rings.splice(i, 1); continue; }
        ctx.globalAlpha = (1 - u) * .7; ctx.strokeStyle = r.color; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(r.x, r.y, 6 + u * 16 * (.5 + r.v), 0, Math.PI * 2); ctx.stroke(); }
      ctx.globalAlpha = 1;
      for (const id in B){ const b = B[id]; let u = Math.min(1, (t - b.t0) / Math.max(.05, b.dur)); const e = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
        let x, y; if (b.wrap){ // round the end of the bar: up and over, back in from the left
          x = b.from.x + (b.to.x - b.from.x) * e; y = b.from.y - Math.sin(Math.PI * e) * h * 1.6; }
        else { x = b.from.x + (b.to.x - b.from.x) * e; y = b.from.y - Math.sin(Math.PI * e) * h; }
        const g = ctx.createRadialGradient(x - 2, y - 2, 1, x, y, 7); g.addColorStop(0, '#ffffff'); g.addColorStop(.35, b.color); g.addColorStop(1, b.color);
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,.9)'; ctx.lineWidth = 1.5; ctx.stroke(); }
      raf = win.requestAnimationFrame(frame);
    }
    function clear(){ for (const k in B) delete B[k]; rings.length = 0; if (raf && win.cancelAnimationFrame) win.cancelAnimationFrame(raf); raf = 0; const ctx = canvas.getContext && canvas.getContext('2d'); if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height); }
    return {land, clear, count: () => Object.keys(B).length};
  })();
  function sizeCanvas(){ const nm = grid.firstChild; if (nm && nm.offsetWidth) root.style.setProperty('--tv-head', (nm.offsetWidth + 3) + 'px'); const w = Math.max(grid.scrollWidth, 1), h = Math.max(grid.scrollHeight, 1), dpr = win.devicePixelRatio || 1;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); canvas.style.width = w + 'px'; canvas.style.height = h + 'px'; }
  const ro = win.ResizeObserver ? new win.ResizeObserver(sizeCanvas) : null; if (ro) ro.observe(grid);

  function start(){ if (S.playing) return; if (opts.audio && typeof opts.audio === 'object') wake(); play.classList.remove('invite'); S.playing = true; S.fired = 0;
    const pos = S.mode === 'song' ? Object.assign(songAt(0), {loop: 0, pass: 's0.0'}) : {pid: S.pattern, step: 0, g: 0, loop: 0, pass: 'p0'};
    if (pos.pid !== S.pattern){ S.pattern = pos.pid; renderGrid(); }
    Q = {pos, t: now() + .06}; iv = setInterval(tick, 25); tick();
    play.textContent = '■ Stop'; play.setAttribute('aria-pressed', 'true'); say(S.mode === 'song' ? 'Playing the song.' : 'Playing ' + (pat(S.pattern).name || S.pattern) + '.'); }
  function stop(){ if (!S.playing) return; S.playing = false; clearInterval(iv); S.timers.forEach(id => clearTimeout(id)); S.timers.clear(); Balls.clear(); S.step = -1; lightSong(-1);
    for (const id in cells) cells[id].forEach(d => d.classList.remove('now', 'hit'));
    play.textContent = '▶ Play'; play.setAttribute('aria-pressed', 'false'); say('Stopped.'); }
  const onPlay = () => { wake(); S.playing ? stop() : start(); };
  const onSel = () => { const was = S.playing; stop(); if (sel.value === '__song') S.mode = 'song'; else { S.mode = 'pattern'; S.pattern = sel.value; } renderGrid(); if (was) start(); };
  const onKey = e => { if (e.key === ' ' && e.target === root){ e.preventDefault(); onPlay(); } };
  play.addEventListener('click', onPlay); sel.addEventListener('change', onSel); root.addEventListener('keydown', onKey); root.tabIndex = 0;
  renderGrid(); paintSound(); play.classList.add('invite');

  return {
    play(){ start(); }, stop(){ stop(); },
    // new rows (a filter in the host changed them): the clock, the step, the sound and playing go on
    setRows(tables){ R = rowsFrom(tables);
      if (!R.patterns.some(p => p.pattern === S.pattern)) S.pattern = R.patterns[0].pattern;
      if (S.G){ const C = S.G.C; S.G.dispose(); S.G = graph(C, R, num(opts.volume, .264)); }
      Balls.clear();
      if (S.mode === 'song' && Q){ const n = Math.max(1, songLen()); Q.pos = Object.assign(songAt(Q.pos.g % n), {loop: Q.pos.loop, pass: Q.pos.pass}); }
      else if (Q){ const n = num(pat(S.pattern).steps, 16); Q.pos = Object.assign({}, Q.pos, {pid: S.pattern, step: Q.pos.step % n, g: Q.pos.step % n}); }
      renderGrid(); return this; },
    setTempo(bpm){ S.bpm = Math.max(40, Math.min(240, num(bpm, S.bpm))); tempo.textContent = Math.round(S.bpm) + ' bpm'; },
    destroy(){ stop(); el.removeEventListener('pointerdown', onDown); el.removeEventListener('keydown', onDown); if (ro) ro.disconnect();
      if (S.G){ S.G.dispose(); if (S.own && S.G.C.close) try { S.G.C.close(); } catch (e) {} } S.G = null; if (root.parentNode) root.parentNode.removeChild(root); },
    get state(){ return {playing: S.playing, pattern: S.pattern, mode: S.mode, bpm: S.bpm, step: S.step, fired: S.fired, landed: S.landed, balls: Balls.count(), sound: S.G ? S.G.C.state : 'none', channels: R.channels.length, notes: R.notes.length}; }
  };
}
return {draw, rows: rowsFrom, SHIPPED: Object.freeze(JSON.parse(JSON.stringify(SHIPPED)))};
