// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft, song charts: the song read as data with Studio's own chart engine (DViz, through LOFT.chart). Every chart
// here is a group-by over the rows the song is made of: what the clips and notes rows will play, bar by bar. Each card
// has a "draw it as" picker that offers every mark the engine has; a mark that can't draw these rows says why, in the
// engine's own words, and the reason is kept on the Findings tab. One chart is measured from the sound itself: the
// song is rendered offline from the rows and its loudness per bar comes back as rows.
'use strict';
(function(){
const LOFT = window.LOFT; if (!LOFT) return; const h = LOFT.h;
LOFT.view('insight', body => {
  const MARKS = Object.keys((window.DViz && window.DViz.MARKS) || {}), cards = [], stats = h('div.in-stats'), grid = h('div.in-grid');
  let played = [], loud = null, measuring = false;
  // every note the song will play, from the rows alone (the same reading the engine plays from)
  function read(){ const R = LOFT.R, bars = LOFT.val('song', 'bars'), name = {}, group = {}, sname = {}; R.channels.forEach(c => name[c.channel] = c.name); R.strips.forEach(s => sname[s.strip] = s.name); R.tracks.forEach(t => group[t.track] = sname[t.group] || t.group);
    const clipPat = {}; R.clips.forEach(c => clipPat[c.clip] = c.pattern); const pname = {}; R.patterns.forEach(p => pname[p.pattern] = p.name); played = [];
    for (let abs = 0; abs < bars * 16; abs++) LOFT.notesAt(abs).forEach(n => played.push({bar: Math.floor(abs / 16) + 1, track: name[n.channel] || n.channel, group: group[n.channel] || '', pattern: pname[clipPat[n.clip]] || '', vel: n.vel})); }
  const sum = (rows, dims, f) => { const m = new Map(); rows.forEach(r => { const k = dims.map(d => r[d]).join('\u0001'); let o = m.get(k); if (!o){ o = {notes: 0}; dims.forEach(d => o[d] = r[d]); m.set(k, o); } o.notes += f ? f(r) : 1; }); return [...m.values()]; };
  const barOrder = () => Array.from({length: LOFT.val('song', 'bars')}, (_, i) => String(i + 1));
  const trackOrder = () => LOFT.R.tracks.slice().sort((a, b) => a.order - b.order).map(t => (LOFT.find('channels', {channel: t.track}) || {}).name || t.track);
  const BANDS = ['soft (under 0.4)', 'medium (0.4 to 0.6)', 'firm (0.6 to 0.8)', 'hard (0.8 and up)'], band = v => BANDS[v < .4 ? 0 : v < .6 ? 1 : v < .8 ? 2 : 3];
  const jump = k => { try { const v = JSON.parse(k), b = v.map(Number).find(x => x >= 1 && x === Math.round(x)); if (b){ LOFT.seek((b - 1) * 16); LOFT.toast('Playhead moved to bar ' + b); } } catch (e) {} };
  const CH = [
    {id: 'busy', title: 'How busy each bar is', sub: 'notes played per bar, by group', mark: 'area', bar: true,
      data: () => ({rows: sum(played, ['bar', 'group']).map(r => Object.assign(r, {bar: String(r.bar)})), frame: {dims: ['bar', 'group'], meas: ['notes'], fields: {bar: {name: 'Bar', order: barOrder()}, group: {name: 'Group'}, notes: {name: 'Notes'}}}, spec: {x: 'bar', color: 'group', y: ['notes']}})},
    {id: 'who', title: 'Who plays the most', sub: 'notes played by track', mark: 'bar',
      data: () => ({rows: sum(played, ['track']), frame: {dims: ['track'], meas: ['notes'], fields: {track: {name: 'Track', order: trackOrder()}, notes: {name: 'Notes'}}}, spec: {x: 'track', y: ['notes']}})},
    {id: 'pat', title: 'Which pattern carries which track', sub: 'notes played, pattern by track', mark: 'crosstab',
      data: () => ({rows: sum(played, ['track', 'pattern']), frame: {dims: ['track', 'pattern'], meas: ['notes'], fields: {track: {name: 'Track', order: trackOrder()}, pattern: {name: 'Pattern'}, notes: {name: 'Notes'}}}, spec: {x: 'track', color: 'pattern', y: ['notes'], heat: true}})},
    {id: 'vel', title: 'How hard the notes are hit', sub: 'notes played by velocity band', mark: 'bar',
      data: () => ({rows: sum(played.map(p => ({band: band(p.vel)})), ['band']), frame: {dims: ['band'], meas: ['notes'], fields: {band: {name: 'Velocity', order: BANDS}, notes: {name: 'Notes'}}}, spec: {x: 'band', y: ['notes']}})},
    {id: 'loud', title: 'How loud each bar is', sub: 'measured from the sound: the song rendered from the rows', mark: 'line', bar: true, needs: 'loud',
      data: () => ({rows: loud || [], frame: {dims: ['bar'], meas: ['level'], fields: {bar: {name: 'Bar', order: barOrder()}, level: {name: 'Loudness (% of full scale)', additive: false, fmt: v => (+v).toFixed(1) + '%'}}}, spec: {x: 'bar', y: ['level'], ref: [{type: 'avg', label: 'average'}]}})},
  ];
  function drawCard(c){ const host = c.host; if (c.needs === 'loud' && !loud){ while (host.firstChild) host.removeChild(host.firstChild);
      host.appendChild(h('p.lf-hint', {text: measuring ? 'Rendering the whole song from the rows…' : 'This one listens. It renders the whole song from the rows (no speakers needed) and measures each bar.'}));
      host.appendChild(h('button', {type: 'button', disabled: measuring, onclick: measure}, measuring ? 'Measuring…' : 'Measure the sound')); return; }
    if (c.needs === 'loud' && measuring && !host.querySelector('svg')) while (host.firstChild) host.removeChild(host.firstChild);
    const d = c.data(), spec = Object.assign({}, d.spec, {mark: c.pick.value});
    LOFT.chart(host, d.rows, d.frame, spec, {height: Math.max(170, host.clientHeight || 200), labels: false, wire: {onDrill: c.bar ? jump : () => {}}}); }
  // measure four bars at a time, so the line grows as the song is rendered
  function measure(){ measuring = true; loud = null; drawAll(); const bars = LOFT.val('song', 'bars'), sd = LOFT.stepDur(), c = cards.find(x => x.id === 'loud');
    const rows = (L, sr, upTo) => { const per = Math.floor(sd * 16 * sr), out = []; for (let b = 0; b < bars; b++){ if (b >= upTo){ out.push({bar: String(b + 1), level: ''}); continue; } let sq = 0, n = 0; for (let i = b * per; i < Math.min(L.length, (b + 1) * per); i++){ sq += L[i] * L[i]; n++; } out.push({bar: String(b + 1), level: n ? Math.round(Math.sqrt(sq / n) * 1000) / 10 : 0}); } return out; };
    const p = LOFT.render({tail: 0, rate: 22050, progress: (f, d) => { loud = rows(d.L, d.rate, d.toBar); drawCard(c); }}).then(buf => { loud = rows(buf.getChannelData(0), buf.sampleRate, bars);
      measuring = false; drawAll(); LOFT.toast('Measured ' + bars + ' bars of sound into ' + bars + ' rows'); window.FEEL.play('done'); }).catch(e => { measuring = false; loud = null; drawAll(); LOFT.toast('Could not render the song: ' + e.message); });
    if (window.FEEL.track) window.FEEL.track(p); }
  function drawStats(){ while (stats.firstChild) stats.removeChild(stats.firstChild); const R = LOFT.R, secs = LOFT.val('song', 'bars') * 16 * LOFT.stepDur(), tile = (n, l) => h('div.in-stat', {}, h('b', {text: n}), h('span', {text: l}));
    [[R.clips.length, 'clips'], [played.length, 'notes played'], [R.tracks.length, 'tracks'], [Math.floor(secs / 60) + ':' + String(Math.round(secs % 60)).padStart(2, '0'), 'long'], [Object.keys(LOFT.COLS).reduce((n, t) => n + R[t].length, 0), 'rows in all']].forEach(([n, l]) => stats.appendChild(tile(String(n), l))); }
  function drawAll(){ drawStats(); cards.forEach(drawCard); }
  CH.forEach(c => { c.pick = h('select', {'aria-label': c.title + ': draw it as', onchange: () => { drawCard(c); window.FEEL.play('morph'); }}, MARKS.map(m => h('option', {value: m, text: m, selected: m === c.mark})));
    c.host = h('div.in-chart'); cards.push(c);
    grid.appendChild(h('section.in-card', {'aria-label': c.title}, h('div.in-card-h', {}, h('h3', {text: c.title}), h('small', {text: c.sub}), h('label', {}, 'draw it as ', c.pick)), c.host, c.bar ? h('p.in-foot', {text: 'Press a mark to move the playhead to that bar.'}) : null)); });
  body.appendChild(h('p.lf-hint', {text: 'The song as data. These are Studio\'s own charts over the rows the song plays from; try any mark on any chart, and when the engine says no it says why (kept on the Findings tab).'}));
  body.appendChild(stats); body.appendChild(grid);
  let t = 0, stale = true; const later = () => { stale = true; clearTimeout(t); t = setTimeout(() => { if (!body.closest('[hidden]')){ read(); loud = null; drawAll(); stale = false; } }, 250); };
  LOFT.on('change', later); LOFT.on('resize', () => { if (!body.closest('[hidden]')) drawAll(); });
  read(); drawAll(); stale = false;
  return {show(){ if (stale){ read(); loud = null; stale = false; } drawAll(); }};
});
})();
