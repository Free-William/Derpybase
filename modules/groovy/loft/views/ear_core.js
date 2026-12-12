// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, listening: a recording in, a rough set of notes out. No model: plain signal arithmetic that anyone can read.
// It finds the tempo from how often the sound gets suddenly louder, lays a sixteenth grid over the recording, and at
// each step asks four questions: did something low thump (kick), did something bright hiss (hat), did something in
// the middle crack (snare), and which low and which high pitch are sounding (bass, lead). Twice a bar it asks which
// three pitch classes are strongest (chords). It is a first pass and it says so: listen(...).heard carries how sure
// each voice is. hear(samples, rate, {from, to, fine}) listens again to one stretch with a finer ear, for "catch the
// bit at 0:42". Works in a page (window.GROOVY_LISTEN) and in node (module.exports), so its accuracy can be measured.
'use strict';
(function(root){
const NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'], name = m => NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
const midiOf = hz => Math.round(69 + 12 * Math.log2(hz / 440)), hzOf = m => 440 * Math.pow(2, (m - 69) / 12);
function fft(re, im){ const n = re.length; for (let i = 1, j = 0; i < n; i++){ let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j){ let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
  for (let len = 2; len <= n; len <<= 1){ const ang = -2 * Math.PI / len, wr = Math.cos(ang), wi = Math.sin(ang); for (let i = 0; i < n; i += len){ let cr = 1, ci = 0; for (let k = 0; k < len / 2; k++){ const a = i + k, b = a + len / 2, xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr; re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi; const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t; } } } }
// one mono channel at about 11 kHz: enough for every question asked here, and a quarter of the arithmetic
function down(x, rate){ const k = Math.max(1, Math.round(rate / 11025)), out = new Float32Array(Math.floor(x.length / k)); for (let i = 0; i < out.length; i++){ let s = 0; for (let j = 0; j < k; j++) s += x[i * k + j]; out[i] = s / k; } return {x: out, sr: rate / k}; }
function spectrum(x, at, N, win){ const re = new Float32Array(N), im = new Float32Array(N), s = Math.round(at - N / 2); for (let i = 0; i < N; i++){ const j = s + i; re[i] = j >= 0 && j < x.length ? x[j] * win[i] : 0; } fft(re, im); const m = new Float32Array(N / 2); for (let i = 0; i < N / 2; i++) m[i] = Math.hypot(re[i], im[i]); return m; }
const hann = N => { const w = new Float32Array(N); for (let i = 0; i < N; i++) w[i] = .5 - .5 * Math.cos(2 * Math.PI * i / (N - 1)); return w; };
const median = a => { const b = Array.from(a).sort((p, q) => p - q); return b[b.length >> 1] || 0; };
// how suddenly each band got louder, frame by frame (low: thumps, mid: cracks, high: hiss)
function flux(x, sr){ const N = 512, hop = 128, win = hann(N), n = Math.floor((x.length - N) / hop), bin = hz => Math.round(hz * N / sr), B = [[bin(35), bin(130)], [bin(180), bin(1800)], [bin(2600), N / 2 - 1]], F = B.map(() => new Float32Array(n)); let prev = null;
  for (let f = 0; f < n; f++){ const m = spectrum(x, f * hop + N / 2, N, win); if (prev) B.forEach(([a, b], k) => { let s = 0; for (let i = a; i <= b; i++){ const d = m[i] - prev[i]; if (d > 0) s += d; } F[k][f] = s; }); prev = m; }
  return {F, hop, rate: sr / hop}; }
function tempo(F, rate, lo, hi, fixed){ const all = new Float32Array(F[0].length); for (let i = 0; i < all.length; i++) all[i] = F[0][i] + F[1][i] + F[2][i]; let best = 0, bpm = 120;
  for (let b = lo || 70; !fixed && b <= (hi || 180); b += .5){ const lag = 60 / b * rate; let s = 0; for (const mult of [.5, 1, 2, 4]){ const L = lag * mult; for (let i = 0; i + L < all.length; i += 2){ const j = i + L, j0 = Math.floor(j); s += all[i] * (all[j0] + (all[j0 + 1] - all[j0]) * (j - j0)) / Math.max(1, mult); } }   // the half beat too: a tempo counted in threes has nothing there
    const pref = Math.exp(-.5 * Math.pow(Math.log2(b / 120) / .9, 2)); if (s * pref > best){ best = s * pref; bpm = b; } }
  // sharpen it: lay a comb of sixteenths over the whole recording and keep the tempo whose teeth catch the most
  const comb = b => { const st = 60 / b / 4 * rate; let top = 0; for (let o = 0; o < st; o += .5){ let e = 0; for (let t = o; t < all.length - 1; t += st){ const i = Math.floor(t); e += all[i] + (all[i + 1] - all[i]) * (t - i); } if (e > top) top = e; } return top; };
  if (fixed) bpm = fixed; let sharp = bpm, most = 0; for (let b = bpm * .96; !fixed && b <= bpm * 1.04; b += .05){ const e = comb(b); if (e > most){ most = e; sharp = b; } }
  bpm = Math.abs(sharp - Math.round(sharp)) < .26 ? Math.round(sharp) : +sharp.toFixed(1); const step = 60 / bpm / 4 * rate; let off = 0, top = -1;      // where the grid starts: the offset whose beats carry the most
  for (let o = 0; o < step * 4; o++){ let s = 0; for (let t = o; t < all.length; t += step * 4) s += all[Math.round(t)] || 0; if (s > top){ top = s; off = o; } }
  let bar = 0, tb = -1; for (let k = 0; k < 4; k++){ let s = 0; for (let t = off + k * step * 4; t < F[0].length; t += step * 16) s += F[0][Math.round(t)] || 0; if (s > tb){ tb = s; bar = k; } }   // the bar starts on the beat with the most low thump
  let first = (off + bar * step * 4) % (step * 16); if (first > step * 15) first = 0;   // a grid that starts a hair before the end of a bar starts at the top
  return {bpm, all, first: first / rate}; }
// the strongest pitch between two notes: the note whose first four harmonics carry the most
function pitch(m, sr, N, lowM, highM, skip){ let best = 0, at = null, second = 0; for (let n = lowM; n <= highM; n++){ if (skip && skip.has(n % 12)) continue; let s = 0; for (let h = 1; h <= 4; h++){ const b = hzOf(n) * h * N / sr; if (b >= N / 2 - 1) break; const i = Math.round(b); s += Math.max(m[i - 1] || 0, m[i], m[i + 1] || 0) / h; }
    const sub = hzOf(n) / 2 * N / sr, ghost = sub > 2 ? m[Math.round(sub)] : 0; s -= ghost * .5; if (s > best){ second = best; best = s; at = n; } else if (s > second) second = s; } return {note: at, power: best, clear: best ? 1 - second / best : 0}; }
function chroma(m, sr, N, lo, hi){ const c = new Float32Array(12); for (let i = Math.ceil(lo * N / sr); i < Math.min(N / 2, hi * N / sr); i++){ const n = midiOf(i * sr / N); c[((n % 12) + 12) % 12] += m[i] * m[i]; } return c; }

// listen to a stretch. Returns steps of 16ths with what was heard at each, the tempo, and how sure it is
function hear(samples, rate, o){ o = o || {}; const d = down(samples, rate), x = d.x, sr = d.sr, fl = flux(x, sr), T = o.bpm && o.first != null ? {bpm: o.bpm, first: o.first} : tempo(fl.F, fl.rate, o.lo, o.hi, o.bpm) /* a tempo given by a person is kept; only where the bars start is listened for */, stepS = 60 / T.bpm / 4;
  const from = o.from == null ? T.first : o.from, to = o.to == null ? x.length / sr : o.to, n = Math.floor((to - from) / stepS), fine = !!o.fine, N = 2048, win = hann(N);
  const at = k => Math.round((from + k * stepS) * fl.rate), peak = (F, k) => { let p = 0; for (let i = at(k) - 2; i <= at(k) + 3; i++) if (F[i] > p) p = F[i]; return p; };
  const lows = [], mids = [], highs = []; for (let k = 0; k < n; k++){ lows.push(peak(fl.F[0], k)); mids.push(peak(fl.F[1], k)); highs.push(peak(fl.F[2], k)); }
  // a hit is a step that stands out from the sixteen around it and from its two neighbours
  const local = (v, k) => { const nb = []; for (let j = k - 8; j <= k + 8; j++) if (j >= 0 && j < v.length && j !== k) nb.push(v[j]); return median(nb) || 1e-9; }, top = (v, k) => v[k] >= (v[k - 1] || 0) && v[k] >= (v[k + 1] || 0);
  const rel = fine ? 1.1 : 1.3, isKick = k => lows[k] > local(lows, k) * rel && top(lows, k) && lows[k] / local(lows, k) > .7 * highs[k] / local(highs, k) /* a hiss lifts every band; a thump lifts the low one most */, isSnare = k => mids[k] > local(mids, k) * (fine ? 1.5 : 2) && top(mids, k), isHat = k => highs[k] > local(highs, k) * rel && top(highs, k);
  const steps = [], tops = lows.map((v, k) => v / local(lows, k)); let bassPow = [], leadPow = [];
  const specs = []; for (let k = 0; k < n; k++){ const m = spectrum(x, (from + (k + .5) * stepS) * sr, N, win); specs.push(m); bassPow.push(pitch(m, sr, N, 28, 62).power); leadPow.push(pitch(m, sr, N, 60, 88).power); }
  const bFloor = median(bassPow) * .45, lFloor = median(leadPow) * (fine ? .6 : .9);
  for (let k = 0; k < n; k++){ const m = specs[k], b = pitch(m, sr, N, 28, 62), skip = b.note != null ? new Set([b.note % 12]) : null, l = pitch(m, sr, N, 60, 88, fine ? null : skip);
    steps.push({kick: isKick(k) ? Math.min(1, .5 + .15 * tops[k]) : 0, snare: isSnare(k) && !isKick(k) ? .8 : 0, hat: isHat(k) && !isSnare(k) ? Math.min(.9, .35 + .15 * highs[k] / local(highs, k)) : 0,
      roll: fine && (() => { const i = Math.round((from + (k + .5) * stepS) * fl.rate), v = Math.max(fl.F[2][i - 1] || 0, fl.F[2][i] || 0, fl.F[2][i + 1] || 0); return v > local(highs, k) * 1.6 && (isHat(k) || isSnare(k)); })() ? 1 : 0,
      _low: lows[k], _mid: mids[k], _high: highs[k], bass: b.power > bFloor ? b.note : null, bassSure: b.clear, lead: l.power > lFloor && l.clear > (fine ? .04 : .1) ? l.note : null, leadSure: l.clear, bright: (() => { let a = 0, s = 0; for (let i = 4; i < N / 2; i++){ a += m[i] * i; s += m[i]; } return s ? a / s * sr / N : 0; })()}); }
  const chords = []; for (let k = 0; k + 8 <= n; k += 8){ const c = new Float32Array(12); for (let j = k; j < k + 8; j++){ const cj = chroma(specs[j], sr, N, 180, 1400); for (let i = 0; i < 12; i++) c[i] += cj[i]; } const top = Array.from(c).map((v, i) => [v, i]).sort((p, q) => q[0] - p[0]); chords.push({step: k, pcs: top.slice(0, 3).filter(t => t[0] > top[0][0] * .35).map(t => t[1])}); }
  const sure = key => { const v = steps.filter(s => s[key] != null && s[key] !== 0); return v.length ? +(v.reduce((a, s) => a + (s[key + 'Sure'] == null ? 1 : s[key + 'Sure']), 0) / v.length).toFixed(2) : 0; };
  return {bpm: T.bpm, first: from, stepSeconds: stepS, steps, chords, seconds: x.length / sr, heard: {kick: steps.filter(s => s.kick).length, snare: steps.filter(s => s.snare).length, hat: steps.filter(s => s.hat).length, bass: steps.filter(s => s.bass != null).length, lead: steps.filter(s => s.lead != null).length, bassSure: sure('bass'), leadSure: sure('lead')}}; }

// what was heard, as Groovy rows: six voices, patterns of two bars kept once each, a clip wherever one plays
const VOICES = [['kick', 'Kick', 'drum', 'kick_round', '#b8401f'], ['snare', 'Snare', 'drum', 'snare_soft', '#9a5a00'], ['hat', 'Hat', 'drum', 'hat_closed', '#7d6a00'], ['bass', 'Bass', 'bass', 'bass_pluck', '#5b45c9'], ['chords', 'Chords', 'chords', 'chord_chime', '#93378a'], ['lead', 'Lead', 'lead', 'lead_mallet', '#bd2f63']];
const TONES = {drum: ['1', '0', '1', '4800', '0.7', '0', '', ''], bass: ['1', '0', '1', '1900', '0.7', '0', '0.005', '0.3'], chords: ['1', '0', '1', '3000', '0.7', '0', '0.005', '1.4'], lead: ['1', '0', '1', '4800', '0.7', '0', '0.005', '0.6']};
function notesOf(H, startStep){ const ev = {kick: [], snare: [], hat: [], bass: [], chords: [], lead: []}, S = H.steps, s0 = startStep || 0;
  S.forEach((s, k) => { ['kick', 'snare', 'hat'].forEach(v => { if (s[v]) ev[v].push({step: s0 + k, pitch: '', vel: +s[v].toFixed(2), gate: 1, ratchet: s.roll && v !== 'kick' ? 2 : 1}); }); });
  ['bass', 'lead'].forEach(v => { let cur = null; S.forEach((s, k) => { const n = s[v], hit = v === 'bass' && s.kick && cur && cur.gate >= 2;
    if (n != null && cur && cur.m === n && !hit && cur.gate < 16) cur.gate++; else { cur = n != null ? {step: s0 + k, m: n, pitch: name(n), vel: v === 'bass' ? .8 : .7, gate: 1} : null; if (cur) ev[v].push(cur); } }); });
  H.chords.forEach(c => c.pcs.forEach(pc => ev.chords.push({step: s0 + c.step, pitch: name(60 + pc), vel: .5, gate: 8})));
  return ev; }
function rows(H, o){ o = o || {}; const ev = notesOf(H), T = {channels: [], tones: [], patterns: [], notes: [], tracks: [], clips: [], strips: [], routes: [], params: []}, bars = Math.max(2, Math.ceil(H.steps.length / 32) * 2); let order = 0;
  VOICES.forEach(([id, label, kind, sound, color]) => { const E = ev[id]; if (!E.length) return; order++; const ms = E.filter(e => e.m != null).map(e => e.m), lo = kind === 'drum' ? '' : kind === 'chords' ? 'C4' : name(Math.min(...ms)), hi = kind === 'drum' ? '' : kind === 'chords' ? 'B4' : name(Math.max(...ms));
    T.channels.push({channel: id, name: label, kind, sound, color, poly: kind === 'chords' ? 1 : 0, root: kind === 'drum' ? '' : kind === 'chords' ? 'C4' : name(median(ms)), low: lo, high: hi, order, swing: 0});
    T.tones.push(Object.fromEntries(['channel', 'rev', 'tune', 'decay', 'cutoff', 'resonance', 'drive', 'attack', 'release'].map((c, i) => [c, i ? TONES[kind][i - 1] : id])));
    T.tracks.push({track: id, group: 'master', height: 1, order}); T.strips.push({strip: id, name: label, kind: 'channel', color, order, level: kind === 'drum' ? .85 : .7, pan: 0, mute: 0, solo: 0, low: 0, mid: 0, high: 0}); T.routes.push({from: id, to: 'master', kind: 'main', amount: 1});
    const chunks = {}, made = {}; E.forEach(e => { (chunks[Math.floor(e.step / 32)] = chunks[Math.floor(e.step / 32)] || []).push([e.step % 32, e.pitch, e.vel, e.gate, e.ratchet || 1]); }); let run = null;
    Object.keys(chunks).map(Number).sort((a, b) => a - b).forEach(ci => { const seen = new Set(), body = chunks[ci].filter(n => { const k = n[0] + '|' + n[1]; if (seen.has(k)) return false; seen.add(k); return true; }).sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1)), key = JSON.stringify(body); let pid = made[key];
      if (!pid){ pid = made[key] = id + '_' + (Object.keys(made).length + 1); T.patterns.push({pattern: pid, name: label + ' ' + Object.keys(made).length, steps: 32, color}); body.forEach(n => T.notes.push({pattern: pid, channel: id, step: n[0], pitch: n[1], velocity: n[2], semi: 0, gate: n[3], chance: 1, ratchet: n[4]})); }
      const bar = ci * 2 + 1; if (run && run.pattern === pid && run.bar + run.bars === bar && run.bars + 2 <= 64) run.bars += 2; else { run = {clip: 'h' + (T.clips.length + 1), track: id, pattern: pid, bar, bars: 2, mute: 0}; T.clips.push(run); } }); });
  T.strips.push({strip: 'master', name: 'Master', kind: 'master', color: '#33333c', order: order + 1, level: 1, pan: 0, mute: 0, solo: 0, low: 0, mid: 0, high: 0});
  [['bpm', H.bpm], ['swing', 50], ['bars', bars], ['loop', 0], ['loop_from', 1], ['loop_to', 4], ['humanize', 0], ['seed', 2026], ['volume', o.volume || 2]].forEach(([p, v]) => T.params.push({owner: 'song', param: p, value: v}));
  return T; }
const API = {hear, rows, notesOf, name, midiOf};
if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.GROOVY_LISTEN = API;
})(typeof window !== 'undefined' ? window : globalThis);
