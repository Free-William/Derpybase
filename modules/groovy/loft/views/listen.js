// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, by ear: hear a few songs by other people, pick one, and the studio does its best to rebuild it as notes.
// The first pass is rough and says so (ear_core.js: tempo, kick, snare, hat, bass, chords, lead, by plain signal
// arithmetic). Then you say where a cool bit is ("0:42 to 0:50") and it listens to that stretch again with a finer
// ear and adds what the bit needs: rolls as ratchets, and a sweep in brightness as an automation lane on the mixer.
// Every step is one edit of rows, held to the rules, and Undo takes it back. The artist's recording is only ever
// played and listened to here: it is fetched from where the credits row says, never copied into the rows.
'use strict';
(function(){
const LOFT = window.LOFT, G = window.GROOVY_LISTEN, D = window.LOFT_CREDITS; if (!LOFT || !G || !D) return;
const h = LOFT.h, can = D.credits.filter(c => c.audio), ear = id => id + '~ear'; if (!can.length) return;
const S = {audio: null, playing: '', buf: {}, heard: {}, box: null};
const mmss = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0'), secs = v => { const m = /^\s*(?:(\d+):)?(\d+(?:\.\d+)?)\s*$/.exec(v); return m ? (+m[1] || 0) * 60 + +m[2] : null; };
// previews: one at a time, the artist's own recording
function preview(id){ const c = LOFT.credits.by(id); if (!S.audio){ S.audio = new Audio(); S.audio.onended = () => { S.playing = ''; paint(); }; }
  if (S.playing === id){ S.audio.pause(); S.playing = ''; } else { if (LOFT.playing) LOFT.stop(); S.audio.src = c.audio; S.audio.currentTime = 0; S.audio.play().catch(() => {}); S.playing = id; } paint(); return S.playing; }
function hush(){ if (S.audio && S.playing){ S.audio.pause(); S.playing = ''; paint(); } }
async function samples(id){ if (S.buf[id]) return S.buf[id]; const c = LOFT.credits.by(id), res = await fetch(c.audio); if (!res.ok) throw new Error('the recording could not be fetched');
  const AC = window.OfflineAudioContext || window.webkitOfflineAudioContext, ctx = new AC(1, 2, 22050), b = await ctx.decodeAudioData(await res.arrayBuffer()), x = new Float32Array(b.length);
  for (let ch = 0; ch < b.numberOfChannels; ch++){ const d = b.getChannelData(ch); for (let i = 0; i < x.length; i++) x[i] += d[i] / b.numberOfChannels; } return (S.buf[id] = {x, rate: b.sampleRate}); }
// the rows of what was heard become the song, the way any song does
function land(id, H, label){ const c = LOFT.credits.by(id), rows = G.rows(H), all = LOFT.songs.all, was = all.findIndex(s => s.song === ear(id)), entry = {song: ear(id), title: c.title + ' (by ear)', about: 'a first pass by ear', rows, hidden: true};
  rows.automation = H.automation || []; ['inserts', 'instruments', 'samples', 'partials', 'zones'].forEach(t => { rows[t] = []; });
  if (was >= 0) all[was] = entry; else all.push(entry); const r = LOFT.propose(LOFT.songs.ops(entry), label); if (r.ok){ S.heard[id] = H; LOFT.seek && LOFT.seek(0); } return r; }
async function first(id, o){ hush(); const c = LOFT.credits.by(id); let a; try { a = await samples(id); } catch (e){ return {ok: false, why: [e.message]}; }
  const H = G.hear(a.x, a.rate, o && o.bpm ? {bpm: +o.bpm} : null), r = land(id, H, (o && o.bpm ? 'By ear, again at ' + o.bpm + ' bpm: ' : 'By ear, first pass: ') + c.title);
  if (r.ok) LOFT.say && LOFT.say(`A first pass at ${c.title} by ear: ${H.bpm} bpm, ${H.heard.kick} kicks, ${H.heard.snare} snares, ${H.heard.hat} hats, ${H.heard.bass} steps of bass. It is rough. Tell it where a cool bit is and it listens closer.`);
  paint(); return Object.assign(r, {heard: H.heard, bpm: H.bpm}); }
// listen closer to one stretch, and add what that bit needs
async function closer(id, from, to){ const c = LOFT.credits.by(id), H0 = S.heard[id]; if (!H0) return {ok: false, why: ['pick the song first, so there is a first pass to refine']}; if (!(to > from)) return {ok: false, why: ['say where the bit starts and ends, like 0:42 to 0:50']};
  const a = await samples(id), st = H0.stepSeconds, k0 = Math.max(0, Math.floor((from - H0.first) / st / 16) * 16), k1 = Math.min(H0.steps.length, Math.ceil((to - H0.first) / st / 16) * 16); if (k1 <= k0) return {ok: false, why: ['that stretch is outside the recording']};
  const F = G.hear(a.x, a.rate, {bpm: H0.bpm, first: H0.first, from: H0.first + k0 * st, to: H0.first + k1 * st, fine: true}), H = Object.assign({}, H0, {steps: H0.steps.slice(), chords: H0.chords.filter(ch => ch.step < k0 || ch.step >= k1).concat(F.chords.map(ch => ({step: ch.step + k0, pcs: ch.pcs}))), automation: (H0.automation || []).slice()});
  F.steps.forEach((s, i) => { H.steps[k0 + i] = s; }); const count = k => H.steps.slice(k0, k1).filter(s => s[k] != null && s[k] !== 0).length, before = k => H0.steps.slice(k0, k1).filter(s => s[k] != null && s[k] !== 0).length, added = [];
  const rolls = F.steps.filter(s => s.roll).length; if (rolls) added.push(rolls + ' rolls, as ratchets on the hats and snares');
  // a sweep: the sound gets steadily brighter or duller across the bit. It becomes an automation lane on the master's high band
  const br = F.steps.map(s => s.bright), n3 = Math.max(1, Math.floor(br.length / 3)), avg = v => v.reduce((x, y) => x + y, 0) / (v.length || 1), b0 = avg(br.slice(0, n3)), b1 = avg(br.slice(-n3)), bar0 = k0 / 16 + 1, bar1 = k1 / 16 + 1;
  if (b0 && Math.abs(b1 / b0 - 1) > .25){ const up = b1 > b0, lane = H.automation.filter(p => !(p.owner === 'strip:master' && p.param === 'high' && +p.bar >= bar0 - .1 && +p.bar <= bar1 + .1));
    lane.push({owner: 'strip:master', param: 'high', bar: bar0, value: up ? -9 : 6}, {owner: 'strip:master', param: 'high', bar: +(bar1 - .1).toFixed(1), value: up ? 6 : -9}, {owner: 'strip:master', param: 'high', bar: bar1, value: 0}); H.automation = lane;
    added.push('a sweep that gets ' + (up ? 'brighter' : 'duller') + ', as an automation lane on the master\'s high band'); }
  const r = land(id, H, `By ear, closer at ${mmss(from)} to ${mmss(to)}: ${c.title}`);
  if (r.ok){ const more = ['kick', 'snare', 'hat', 'bass', 'lead'].map(k => [k, count(k) - before(k)]).filter(x => x[1]).map(x => (x[1] > 0 ? '+' : '') + x[1] + ' ' + x[0]).join(', ');
    if (added.length && LOFT.find('panels', {panel: 'mixer'})) LOFT.openPanel('mixer'); LOFT.say && LOFT.say(`Listened closer to bars ${bar0} to ${bar1 - 1}: ${more || 'the same notes'}${added.length ? '. Added ' + added.join(' and ') : ''}.`); }
  paint(); return Object.assign(r, {bars: [bar0, bar1 - 1], rolls, added, notes: {kick: count('kick'), snare: count('snare'), hat: count('hat'), bass: count('bass'), lead: count('lead')}}); }
// the Browser's "Hear it first" shelf
function paint(){ const box = S.box; if (!box) return; box.textContent = ''; box.appendChild(h('b', {text: 'Hear it, then rebuild it by ear'}));
  can.forEach(c => { const on = S.playing === c.song, done = !!S.heard[c.song];
    box.appendChild(h('div.ls-row', {'data-song': c.song}, h('button.ls-play', {type: 'button', 'aria-pressed': on ? 'true' : 'false', 'aria-label': (on ? 'Stop ' : 'Hear ') + c.title + ' by ' + c.artist, title: c.audio_says || 'The artist\'s own recording', onclick: () => preview(c.song)}, on ? '■' : '▶'),
      h('button.ls-what', {type: 'button', title: 'Who made this? The artist, their pages, the licence and what people say', 'aria-label': c.title + ' by ' + c.artist + ', ' + c.licence + '. Who made this?', onclick: () => LOFT.credits.show({song: c.song})}, h('strong', {text: c.title}), h('small', {text: 'by ' + c.artist + ' · ' + c.licence})),
      h('button.ls-pick', {type: 'button', title: 'Listen to the recording and write down the notes it hears, as rows, in one edit. A rough first pass', onclick: e => { e.currentTarget.disabled = true; e.currentTarget.textContent = 'Listening…'; setTimeout(() => first(c.song), 30); }}, done ? 'Listen again' : 'Rebuild it by ear')));
    if (done){ const H = S.heard[c.song], f = h('input', {type: 'text', value: '0:20', size: 5, 'aria-label': 'The cool bit starts at'}), t = h('input', {type: 'text', value: '0:30', size: 5, 'aria-label': 'The cool bit ends at'});
      const bp = h('input', {type: 'text', value: H.bpm, size: 5, 'aria-label': 'The tempo, if it heard it wrong'});
      box.appendChild(h('div.ls-closer.ls-tempo', {'data-song': c.song}, h('span', {text: 'It heard ' + H.bpm + ' bpm. Wrong? It is'}), bp, h('span', {text: 'bpm'}),
        h('button', {type: 'button', text: 'Listen again at this tempo', onclick: e => { const v = +bp.value; if (!(v >= 40 && v <= 240)) return LOFT.toast('A tempo is a number from 40 to 240'); e.currentTarget.disabled = true; setTimeout(() => first(c.song, {bpm: v}), 30); }})));
      box.appendChild(h('div.ls-closer', {'data-song': c.song}, h('span', {text: `Rough first pass: ${H.bpm} bpm, ${H.heard.kick + H.heard.snare + H.heard.hat} drum hits. Missed a cool bit? From`}), f, h('span', {text: 'to'}), t,
        h('button', {type: 'button', text: 'Listen closer here', onclick: async e => { const b = e.currentTarget; b.disabled = true; const r = await closer(c.song, secs(f.value), secs(t.value)); if (!r.ok){ LOFT.toast(r.why[0]); b.disabled = false; } }}))); } }); }
function shelf(){ S.box = h('div.ls-shelf', {role: 'group', 'aria-label': 'Songs to hear and rebuild by ear'}); paint(); return S.box; }
LOFT.on('play', hush);
LOFT.listen = {songs: can, preview, hush, first, closer, shelf, samples, get heard(){ return S.heard; }, get playing(){ return S.playing; }};
})();
