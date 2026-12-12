// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, more songs: a song is rows, so a different kind of music is a different set of rows. Each song here was
// asked for in four prompts and answered by fresh agents that wrote rows through the page's own gate
// (receipt/songs/<song>/); build.py embeds the rows each run left. Picking one swaps the song's rows in as one edit,
// held to the rules like any other, and Undo brings the last song back. The panels and the studio's kit stay as they are.
'use strict';
(function(){
const LOFT = window.LOFT, SONGS = window.LOFT_SONGS; if (!LOFT || !SONGS || !SONGS.length) return;
const TABLES = ['channels', 'tones', 'patterns', 'notes', 'tracks', 'clips', 'routes', 'inserts', 'instruments', 'samples', 'partials', 'zones', 'automation'];
function ops(S){ const R = LOFT.R, o = {add: [], set: [], remove: []}, add = (t, r) => o.add.push({table: t, row: Object.assign({}, r)});
  TABLES.forEach(t => { if (R[t].length) o.remove.push({table: t, where: {}}); });
  R.strips.forEach(s => { if (s.kind !== 'master') o.remove.push({table: 'strips', where: {strip: s.strip}}); });
  const gone = new Set(); R.params.forEach(p => { if (p.owner !== 'song' && !gone.has(p.owner)){ gone.add(p.owner); o.remove.push({table: 'params', where: {owner: p.owner}}); } });
  TABLES.forEach(t => (S.rows[t] || []).forEach(r => add(t, r)));
  const master = R.strips.find(s => s.kind === 'master');
  (S.rows.strips || []).forEach(s => { if (s.kind !== 'master') add('strips', s); else if (master){ const to = Object.assign({}, s); delete to.strip; o.set.push({table: 'strips', where: {strip: master.strip}, to}); } });
  (S.rows.params || []).forEach(p => { if (p.owner !== 'song') add('params', p); else if (LOFT.find('params', {owner: 'song', param: p.param})) o.set.push({table: 'params', where: {owner: 'song', param: p.param}, to: {value: p.value}}); else add('params', p); });
  return o; }
function open(id){ const S = SONGS.find(s => s.song === id); if (!S) return {ok: false, why: ['there is no song called ' + id]}; if (LOFT.playing) LOFT.stop();
  const r = LOFT.propose(ops(S), 'Song: ' + S.title); if (r.ok){ LOFT.seek && LOFT.seek(0); LOFT.say && LOFT.say(S.title + ' is the song now: ' + S.about + '. Undo brings the last one back.'); } else LOFT.toast && LOFT.toast(S.title + ' did not open: ' + r.why[0]); return r; }
// the Browser's list of songs: one button each
function list(){ const h = LOFT.h, box = h('div.br-songs', {role: 'group', 'aria-label': 'Songs'}, h('b', {text: 'Songs'}));
  SONGS.filter(S => !S.hidden).forEach(S => box.appendChild(h('button.br-song', {type: 'button', 'data-song': S.song, title: S.about + '. Swaps the song\'s rows in as one edit', onclick: () => open(S.song)}, S.title, LOFT.credits && LOFT.credits.by(S.song) ? h('small', {text: 'by ' + LOFT.credits.by(S.song).artist}) : null))); if (LOFT.credits) box.appendChild(LOFT.credits.ask()); return box; }
LOFT.songs = {all: SONGS, ops, open, list};
})();
