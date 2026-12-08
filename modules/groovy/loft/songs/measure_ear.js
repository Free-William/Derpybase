// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// How close does listening get? For a song whose true notes we hold (songs/<id>/, made from the author's project
// file), listen to a recording of the same song and compare. Prints one CSV row: tempo heard and true, and for kick,
// hat and snare how many of the hits it heard were real (precision) and how many real hits it heard (recall), and
// how often the bass it heard was the right note name.
// Run: node modules/groovy/loft/songs/measure_ear.js <song id> <recording.wav>   (a WAV of the whole song from bar 1)
'use strict';
// how close does listening get? compare what is heard in the artist's own recording with the artist's own notes
const fs = require('fs'), path = require('path'), L = require('../views/ear_core.js');
function wav(p){ const b = fs.readFileSync(p); let o = 12, fmt, data; while (o < b.length - 8){ const id = b.toString('ascii', o, o + 4), sz = b.readUInt32LE(o + 4); if (id === 'fmt ') fmt = {ch: b.readUInt16LE(o + 10), sr: b.readUInt32LE(o + 12), bits: b.readUInt16LE(o + 22), tag: b.readUInt16LE(o + 8)}; if (id === 'data'){ data = b.subarray(o + 8, o + 8 + sz); break; } o += 8 + sz + (sz & 1); }
  const n = data.length / (fmt.bits / 8) / fmt.ch, x = new Float32Array(n); for (let i = 0; i < n; i++){ let s = 0; for (let c = 0; c < fmt.ch; c++){ const q = (i * fmt.ch + c) * fmt.bits / 8; s += fmt.bits === 16 ? data.readInt16LE(q) / 32768 : fmt.tag === 3 ? data.readFloatLE(q) : data.readInt32LE(q) / 2147483648; } x[i] = s / fmt.ch; } return {x, sr: fmt.sr}; }
const csv = p => { const L = fs.readFileSync(p, 'utf-8').trim().split('\n'), h = L[0].split(','); return L.slice(1).map(l => Object.fromEntries(l.split(',').map((v, i) => [h[i], v]))); };
const MIDI = n => { const m = /^([A-G])(#?)(-?\d)$/.exec(n); return m ? 12 * (+m[3] + 1) + {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11}[m[1]] + (m[2] ? 1 : 0) : null; };
function truth(dir){ const ch = csv(dir + '/channels.csv'), notes = csv(dir + '/notes.csv'), clips = csv(dir + '/clips.csv'), by = {}; ch.forEach(c => by[c.channel] = c); const out = {kick: new Set(), bass: {}, hat: new Set(), snare: new Set()};
  clips.forEach(c => { for (let b = 0; b < +c.bars; b += 2) notes.filter(n => n.pattern === c.pattern).forEach(n => { const s = (+c.bar - 1 + b) * 16 + +n.step, k = by[n.channel]; if (k.sound.startsWith('kick')) out.kick.add(s); else if (k.sound.startsWith('hat')) out.hat.add(s); else if (/snare|clap/.test(k.sound)) out.snare.add(s); else if (k.kind === 'bass'){ for (let g = 0; g < Math.max(1, Math.round(+n.gate)); g++) out.bass[s + g] = MIDI(n.pitch); } }); });
  return out; }


const [id, file] = process.argv.slice(2); if (!id || !file){ console.log('usage: node measure_ear.js <song id> <recording.wav>'); process.exit(2); }
const dir = path.join(__dirname, id), w = wav(file), bpmTrue = +csv(dir + '/params.csv').find(p => p.param === 'bpm').value, H = L.hear(w.x, w.sr), T = truth(dir), A = L.hear(w.x, w.sr, {bpm: bpmTrue, first: 0});
const prf = k => { const heard = A.steps.map((s, i) => s[k] ? i : -1).filter(i => i >= 0); let tp = 0; heard.forEach(s => { if (T[k].has(s)) tp++; }); return [(tp / (heard.length || 1)).toFixed(2), (tp / (T[k].size || 1)).toFixed(2)]; };
let bn = 0, bpc = 0; A.steps.forEach((s, i) => { if (T.bass[i] != null && s.bass != null){ bn++; if (s.bass % 12 === T.bass[i] % 12) bpc++; } });
console.log('song,bpm_heard,bpm_true,kick_precision,kick_recall,hat_precision,hat_recall,snare_precision,snare_recall,bass_note_name_right');
console.log([id, H.bpm, bpmTrue, ...prf('kick'), ...prf('hat'), ...prf('snare'), (bpc / (bn || 1)).toFixed(2)].join(','));
