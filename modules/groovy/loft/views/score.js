// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, opening a score: a MusicXML (.musicxml, .xml, .mxl) or MIDI (.mid) file becomes the song, as rows, in one
// edit that Undo takes back. Groovy's own reader (modules/groovy/musicxml.js, unchanged) turns the file into Groovy's
// tables and says what it could not keep; this file only lays those rows out as a studio: a track and a mixer strip
// per channel, straight to the master, and a clip wherever the score's song row has that channel playing.
'use strict';
(function(){
const LOFT = window.LOFT, MXL = window.GROOVY_MXL; if (!LOFT || !MXL) return;
const SONG = ['channels', 'tones', 'patterns', 'notes', 'tracks', 'clips', 'routes', 'inserts', 'instruments', 'samples', 'partials', 'zones', 'automation'];
// the rows Groovy's reader starts from: the sounds here, and one channel of each kind to copy for the score's parts
function base(){ const B = (window.LOFT_BUILD && window.LOFT_BUILD.kit) || LOFT.SHIPPED, R = LOFT.R, pick = t => (R[t] && R[t].length ? R[t] : B[t] || []).map(r => Object.assign({}, r));
  const channels = pick('channels'), tones = pick('tones');
  return {sounds: pick('sounds'), channels, tones, patterns: [], notes: [], song: [],
    mixer: channels.map(c => ({channel: c.channel, level: '0.8', pan: '0', mute: '0', solo: '0', echo: '0', reverb: '0'})),
    effects: [{unit: 'transport', param: 'bpm', value: String((LOFT.find('params', {owner: 'song', param: 'bpm'}) || {}).value || 100), about: ''}, {unit: 'transport', param: 'swing', value: '50', about: ''}]}; }
// Groovy's tables -> the studio's ops
function ops(T, bpm){ const R = LOFT.R, C = LOFT.COLS, o = {add: [], set: [], remove: []};
  const row = (t, v) => { const r = {}; C[t].forEach(c => r[c] = v[c] == null ? '' : String(v[c])); o.add.push({table: t, row: r}); };
  SONG.forEach(t => { if (R[t].length) o.remove.push({table: t, where: {}}); });
  R.strips.forEach(s => { if (s.kind !== 'master') o.remove.push({table: 'strips', where: {strip: s.strip}}); });
  const gone = new Set(); R.params.forEach(p => { if (p.owner !== 'song' && !gone.has(p.owner)){ gone.add(p.owner); o.remove.push({table: 'params', where: {owner: p.owner}}); } });
  const used = new Set(T.notes.map(n => n.channel)), chans = T.channels.filter(c => used.has(c.channel)), master = (R.strips.find(s => s.kind === 'master') || {strip: 'master'}).strip;
  chans.forEach((c, i) => { row('channels', Object.assign({}, c, {order: i + 1, swing: 0})); const m = T.mixer.find(x => x.channel === c.channel) || {};
    row('tracks', {track: c.channel, group: master, height: 1, order: i + 1});
    row('strips', {strip: c.channel, name: c.name, kind: 'channel', color: c.color, order: i + 1, level: m.level == null ? 0.8 : m.level, pan: m.pan || 0, mute: 0, solo: 0, low: 0, mid: 0, high: 0});
    row('routes', {from: c.channel, to: master, kind: 'main', amount: 1}); });
  T.tones.filter(t => used.has(t.channel)).forEach(t => row('tones', t)); T.patterns.forEach(p => row('patterns', p)); T.notes.forEach(n => row('notes', n));
  let bar = 1, n = 0; const has = {}; T.notes.forEach(x => { has[x.pattern + '|' + x.channel] = 1; });
  T.song.slice().sort((a, b) => a.order - b.order).forEach(s => { const bars = Math.max(1, +s.bars || 1); chans.forEach(c => { if (has[s.pattern + '|' + c.channel]) row('clips', {clip: 's' + (++n), track: c.channel, pattern: s.pattern, bar, bars, mute: 0}); }); bar += bars; });
  const song = (p, v) => { if (LOFT.find('params', {owner: 'song', param: p})) o.set.push({table: 'params', where: {owner: 'song', param: p}, to: {value: v}}); };
  song('bars', bar - 1); song('loop', 0); song('swing', 50); if (bpm) song('bpm', bpm);
  return {ops: o, bars: bar - 1, parts: chans.length}; }
async function open(file){ const name = file.name || 'score', buf = await file.arrayBuffer(); let r;
  try { if (/\.midi?$/i.test(name)) r = MXL.readMidi(buf, base(), name); else { const xml = /\.mxl$/i.test(name) ? await MXL.unzipScore(buf) : new TextDecoder().decode(buf); r = MXL.read(xml, base()); } }
  catch (e){ return {ok: false, why: ['this file could not be read as a score: ' + e.message]}; }
  if (!r || r.bad) return {ok: false, why: (r && r.bad) || ['this file could not be read as a score']};
  const made = ops(r.T, r.bpm), title = (r.title && !/^(score|untitled)$/i.test(r.title) ? r.title : name).replace(/\.[a-z]+$/i, ''), res = LOFT.propose(made.ops, 'Opened ' + title);
  if (res.ok) LOFT.seek && LOFT.seek(0);
  return Object.assign(res, {title, held: r.receipt || [], bars: made.bars, parts: made.parts, notes: r.T.notes.length}); }
function pick(){ const inp = LOFT.h('input', {type: 'file', accept: '.musicxml,.xml,.mxl,.mid,.midi', style: {display: 'none'}}); document.body.appendChild(inp);
  inp.onchange = async () => { const f = inp.files[0]; inp.remove(); if (!f) return; const r = await open(f);
    LOFT.say && LOFT.say(r.ok ? `Opened ${r.title}: ${r.parts} parts, ${r.bars} bars, ${r.notes} notes${r.held.length ? `; ${r.held.length} things it could not keep` : ''}. Undo takes it back.` : 'Not opened: ' + r.why[0]); };
  inp.click(); }
LOFT.score = {open, pick, ops, base};
})();
