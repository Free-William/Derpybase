// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy inside DERPYBase Studio. build.py --studio writes a page that is Studio's own page plus Groovy's rows and
// scripts, the way an installed module would sit in it. Nothing changes in Studio until the person picks the Groovy
// workspace. Then Studio's adaptive layer (semantic-layer/ux/adapt) shows Groovy's panels in place of the BI view,
// and from there on it is the adaptive layer that decides what comes forward: this file hands it a kit of rows
// (panels, tools, placements, rules) and a few hooks, and tells it what the song has in it (signals). The panels are
// Groovy's own views, mounted into the elements Studio gives (LOFT.mount). The tools are Groovy's transport; the
// dials among them are the shared blocks. A music panel comes forward when an answer adds its panels row (the person
// asked for it) and leaves when the row does. Beside them stands the developer's view of the same studio: every table
// and the objects in it, with what the last answer made marked as a best guess the person can correct.
'use strict';
(function(){
const L = window.LOFT, A = window.ADAPT, RUN = window.LOFT_BUILD; if (!L || !A || !A.kit || !RUN) return;
const n = (t, f) => L.R[t].filter(f || (() => true)).length;
let hands = 0;   // edits made by hand in this workspace so far
const isAsk = label => /^(Ask \d+:|The music kit$|A plain studio$|The panels changed$|Back to the shipped song$)/.test(label || '');
function kitIn(){ if (!L.R.sounds.length && L.build.at === 0) L.build.landNow(0); }   // the kit's rows land the first time a Groovy panel is shown
const MOUNTED = [];
const mountOf = id => el => { kitIn(); MOUNTED.push(id); el.style.minHeight = id === 'arrange' ? '300px' : id === 'browser' ? '300px' : '280px'; L.mount(id, el); };
const dial = param => el => { const c = L.R.controls.find(x => x.panel === 'song' && x.param === param); if (!c || el.firstChild) return; el.appendChild(L.control(c, 'song', {who: 'Song'})); };
const P = (panel, title, area, order, about, shown) => ({panel, title, area, order, about, shown: shown ? 1 : 0});
A.kit({kit: 'groovy',
  workspaces: [{workspace: 'groovy', title: 'Groovy', about: 'A music studio made of rows. Its panels arrive as the song grows', main: 'arrange', tuck: 1}],
  panels: [P('objects', 'What it is made of', 'left', 1, 'The developer\'s view: every table of the studio and the objects in it. What the last answer made is marked', 1), P('browser', 'Browser', 'left', 2, 'Everything you can drag into the song. Each folder is a table'), P('arrange', 'Arrangement', 'main', 1, 'Tracks down the side and bars across. A clip is one row'),
    P('prompts', 'Prompts', 'dock', 1, 'Ask for the next thing. Each answer lands as rows in one edit', 1), P('mixer', 'Mixer', 'dock', 2, 'One strip per channel and bus'), P('instrument', 'Instrument', 'dock', 3, 'A sampler whose samples are recipes of partials'),
    P('routing', 'Routing', 'dock', 4, 'Where the sound goes. Each ribbon is a route row'), P('insight', 'Song charts', 'dock', 5, 'The song read as data with Studio\'s chart engine. Two of the charts can be worked'), P('balls', 'Bubbles', 'dock', 6, 'The song as balls and bubbles moving along a timeline'),
    P('rows', 'Rows', 'dock', 7, 'Every table as it stands now and every edit'), P('findings', 'Findings', 'dock', 8, 'What building this asked of DERPYBase')],
  tools: [{tool: 'g_play', title: 'Play', icon: '▶', kind: 'action', about: 'Play or stop the song'}, {tool: 'g_loop', title: 'Loop', icon: '⟲', kind: 'toggle', about: 'Loop the bars marked on the ruler'},
    {tool: 'g_tempo', title: 'Tempo', kind: 'view', about: 'How fast the song goes. A dial bound to one params row'}, {tool: 'g_swing', title: 'Swing', kind: 'view', about: 'How late the off-beats fall'}, {tool: 'g_volume', title: 'Volume', kind: 'view', about: 'The song\'s volume'},
    {tool: 'g_undo', title: 'Undo', icon: '↶', kind: 'action', about: 'Take back the last edit, row for row'}],
  placements: [{workspace: 'groovy', tool: 'g_play', place: 'strip'}],
  rules: [
    {rule: 'G-TEMPO', when: 'clips>=1', op: 'add', tools: 'g_loop|g_tempo', reason: 'There are clips to play, so looping and the tempo apply'},
    {rule: 'G-UNDO', when: 'hands>=1', op: 'add', tools: 'g_undo', reason: 'You changed something by hand, so Undo is one press away'},
    {rule: 'G-SWING', when: 'hands>=3', op: 'add', tools: 'g_swing', reason: 'You are shaping the feel by hand, so swing comes forward'}]
}, {
  mount: {objects: el => { kitIn(); OB = el; drawObjects(); }, browser: mountOf('browser'), arrange: mountOf('arrange'), prompts: mountOf('prompts'), mixer: mountOf('mixer'), instrument: mountOf('instrument'), routing: mountOf('routing'), insight: mountOf('insight'), balls: mountOf('balls'), rows: mountOf('rows'), findings: mountOf('findings')},
  run: {g_play: () => (L.playing ? L.stop() : L.play()), g_loop: () => L.edit(+L.val('song', 'loop') ? 'Loop off' : 'Loop on', () => L.setVal('song', 'loop', +L.val('song', 'loop') ? 0 : 1)), g_undo: () => L.undo()},
  state: {g_loop: () => !!+L.val('song', 'loop')},
  view: {g_tempo: dial('bpm'), g_swing: dial('swing'), g_volume: dial('volume')},
  signals: () => ({sounds: n('sounds'), strips: n('strips'), groups: n('strips', s => s.kind === 'group'), sends: n('routes', r => r.kind === 'send'), tracks: n('tracks'), clips: n('clips'), instruments: n('instruments'), inserts: n('inserts'), automation: n('automation'), playing: L.playing ? 1 : 0, hands})
});
// what the song has in it changed: tell the adaptive layer at its next rest point. A panel is a row, so an answer that
// adds a panels row is the person asking for that panel: it is proposed through the same gates with that reason, once
// the ask has been said and its rows are in. When the row goes (a correction, or Undo) the panel goes with it.
const MUSIC = ['browser', 'arrange', 'mixer', 'instrument', 'routing', 'insight', 'balls'], HAS = {};
function panelsFollowRows(){ if (A.workspace() !== 'groovy') return; MUSIC.forEach(id => { const has = !!L.find('panels', {panel: id}); if (has === !!HAS[id]) return; HAS[id] = has; const row = L.find('panels', {panel: id});
  if (has !== !!A.shown(id)) A.propose({changes: [{op: has ? 'show' : 'hide', tool: 'panel:' + id}], reason: has ? 'You asked for it. A best guess: say if you had something else in mind' : 'You asked for it to go', signals: ['ask']}, 'groovy'); }); }
L.on('change', d => { if (!d) return; const ask = isAsk(d.label); if (!ask && !/^(Undo|Redo): /.test(d.label || '') && !d.refused) hands++;
  if (!d.refused){ const H = L.history, g = H.groups[H.head - 1]; GUESS = ask && /^Ask \d+:/.test(d.label) && g && g.label === d.label ? {title: d.label.replace(/^Ask \d+: /, ''), ops: g.ops} : ask || /^(Undo|Redo): /.test(d.label || '') ? null : GUESS; }
  panelsFollowRows(); drawObjects(); A.rest();
  if (ask && A.workspace() === 'groovy'){ const s = document.querySelector('#adstrip') || document.querySelector('#admain'); if (s && s.offsetParent) s.scrollIntoView({block: 'center'}); scrollTo(0, 0); } });   // an answer is in: bring the top of the workspace back, where the new panel and the best guess are
// the developer's view: the studio's tables in groups, each with its row count and, for the tables whose rows are things
// a person names (tracks, strips, panels...), the objects themselves. Pressing one opens its rows, where it is edited.
const GROUPS = [['The song', ['tracks', 'clips', 'patterns', 'notes', 'automation']], ['Its sounds', ['channels', 'sounds', 'tones', 'instruments', 'samples', 'partials', 'zones']], ['The mix', ['strips', 'routes', 'inserts', 'units']], ['The interface', ['panels', 'controls', 'params', 'balls']], ['The rules', ['rules', 'findings']]];
const CHIPS = {tracks: 1, patterns: 1, instruments: 1, strips: 1, inserts: 1, panels: 1, automation: 1, balls: 1};
let OB = null, GUESS = null;
const AUTO = r => { const c = L.COLS.automation; return c.slice(0, 3).map(k => String(r[k]).replace(/^strip:/, '')).join(' '); };
const nameOf = (t, r) => r.title || r.name || (t === 'inserts' ? r.unit + ' on ' + r.strip : t === 'automation' ? AUTO(r) : r[L.COLS[t][0]]);
const plural = (n, t) => n + ' ' + (n === 1 ? t.replace(/s$/, '') : t);
// what an answer made, in words: panels by name, everything else by table
function guessText(ops){ const by = {}, out = []; ops.forEach(o => { if (o.t === 'panels'){ if (!o.b) out.push('the ' + o.a.title + ' panel' + (o.a.tables ? ' (drawn from ' + o.a.tables.split('|').join(', ') + ')' : '')); else if (!o.a) out.push('the ' + o.b.title + ' panel taken away'); return; } const b = by[o.t] = by[o.t] || {add: 0, cut: 0, set: 0}; b[!o.b ? 'add' : !o.a ? 'cut' : 'set']++; });
  Object.keys(by).sort((a, b) => (by[b].add + by[b].cut + by[b].set) - (by[a].add + by[a].cut + by[a].set)).forEach(t => { const b = by[t]; if (b.add) out.push('+' + plural(b.add, t)); if (b.cut) out.push('−' + plural(b.cut, t)); if (b.set) out.push(plural(b.set, t) + ' changed'); }); return out.slice(0, 6).join(', ') + (out.length > 6 ? ' and more' : ''); }
function drawObjects(){ if (!OB) return; const h = L.h, root = h('div.ob'), touched = {}, hit = {}, drawn = {}; (GUESS ? GUESS.ops : []).forEach(o => { if (o.t === 'panels' && !o.b && o.a.tables) o.a.tables.split('|').forEach(t => { drawn[t] = o.a.title; }); touched[o.t] = (touched[o.t] || 0) + (!o.b ? 1 : 0); hit[o.t + '|' + (o.a || o.b)[L.COLS[o.t][0]] + (o.t === 'inserts' ? '|' + (o.a || o.b).strip + '|' + (o.a || o.b).unit : '')] = o.b ? 'set' : 'new'; if (touched[o.t] === 0) touched[o.t] = 0; });
  if (GUESS) root.appendChild(h('p.ob-guess', {role: 'status'}, h('b', {text: 'My best guess for “' + GUESS.title + '”: '}), guessText(GUESS.ops) + '. ', h('span', {text: 'Let me know if you had something else in mind.'})));
  else root.appendChild(h('p.ob-guess.ob-quiet', {text: L.R.sounds.length ? 'Every table of this studio, and the objects in it. Ask for something and what the answer makes is marked here.' : 'Nothing here yet.'}));
  GROUPS.forEach(([title, ts]) => { const live = ts.filter(t => L.R[t] && (L.R[t].length || t in touched || drawn[t])); if (!live.length) return; const sec = h('section.ob-g', {}, h('h4', {text: title}));
    live.forEach(t => { const rows = L.R[t], line = h(t in touched || drawn[t] ? 'div.ob-t.ob-on' : 'div.ob-t', {}, h('button.ob-name', {type: 'button', 'data-ob': t, title: 'See the ' + t + ' rows', text: t}), h('span.ob-n', {text: rows.length}), touched[t] ? h('span.ob-d', {text: '+' + touched[t]}) : t in touched ? h('span.ob-d', {text: 'changed'}) : drawn[t] ? h('span.ob-d.ob-dr', {title: 'The ' + drawn[t] + ' panel is drawn from these rows', text: 'in ' + drawn[t]}) : null);
      sec.appendChild(line); if (CHIPS[t] && rows.length && rows.length <= 16){ const c = h('div.ob-chips'); rows.forEach(r => { const k = hit[t + '|' + r[L.COLS[t][0]] + (t === 'inserts' ? '|' + r.strip + '|' + r.unit : '')]; c.appendChild(h('button.ob-chip' + (k ? '.ob-' + k : ''), {type: 'button', 'data-ob': t, title: (k === 'new' ? 'New with this answer. ' : k === 'set' ? 'Changed by this answer. ' : '') + 'One ' + t.replace(/s$/, '') + ' row. Press to see and edit it', text: nameOf(t, r)})); }); sec.appendChild(c); } });
    root.appendChild(sec); });
  while (OB.firstChild) OB.removeChild(OB.firstChild); OB.appendChild(root); const on = root.querySelector('.ob-on'), card = root.querySelector('.ob-guess'); if (on) root.scrollTop = Math.max(0, on.offsetTop - root.offsetTop - (card ? card.offsetHeight + 28 : 0)); }
document.addEventListener('click', e => { const b = e.target.closest && e.target.closest('.ob [data-ob]'); if (!b) return; if (!A.shown('rows')) A.propose({changes: [{op: 'show', tool: 'panel:rows'}]}, 'you'); if (A.showPanel) A.showPanel('rows', true); L.openPanel('rows', true); L.emit('showtable', {table: b.dataset.ob}); });
// a Groovy panel asked to come to the front (a prompt landed most of its rows there): bring its tab forward if Studio is showing it
L.on('panel', d => { if (d && A.shown && A.shown(d.panel) && A.S.panel !== d.panel && A.showPanel) A.showPanel(d.panel, true); });
document.addEventListener('adapt:change', () => { panelsFollowRows(); MOUNTED.forEach(id => { if (L.find('panels', {panel: id})) L.openPanel(id, true); }); L.emit('resize'); });
L.build.plain();   // Studio opens as Studio: Groovy's store holds no music until its workspace is chosen
// everything on one screen: the workspace is fitted to the window. The dock takes more of it as panels arrive, and the
// arrangement's lanes get shorter to make room, so the whole song and every panel tab stay in view without scrolling.
const SEEN = new Set(); let fitQ = 0;
function fit(){ fitQ = 0; const on = A.workspace() === 'groovy', B = document.body, m = document.querySelector('#admain'); B.classList.toggle('gv-fit', on); if (!on || !m || !m.offsetParent) return;
  const sc = m.closest('#buildpane') || m.parentElement, dock = m.querySelector('.adkdock'), shell = m.querySelector('.adshell'), main = m.querySelector('.admainp'); if (!shell || !main) return;
  const tabs = dock ? [...dock.querySelectorAll('[data-adkdock]')] : []; tabs.forEach(t => { if (!SEEN.has(t.dataset.adkdock)){ if (SEEN.size) { t.classList.add('gv-new'); } SEEN.add(t.dataset.adkdock); } });
  const H = Math.max(420, innerHeight - (shell.getBoundingClientRect().top + (sc.scrollTop || 0) - (sc === document.body ? 0 : 0)) - 44), dockH = !dock || !tabs.length ? 0 : Math.round(tabs.length <= 1 ? Math.max(210, H * .3) : H * (tabs.length <= 3 ? .44 : .5)), shellH = H - dockH - 10;
  const n = L.R.tracks.length, sheet = main.querySelector('.ar-sheet'), first = sheet && sheet.querySelector('.ar-row:not(.ar-rulerrow)'), chrome = sheet ? (first ? first.getBoundingClientRect().top : sheet.getBoundingClientRect().bottom) - main.getBoundingClientRect().top + 14 : 150;
  const lane = Math.max(13, Math.min(36, Math.floor((shellH - chrome) / Math.max(n, 1))));
  B.style.setProperty('--gv-shell', shellH + 'px'); B.style.setProperty('--gv-dock', dockH + 'px'); B.style.setProperty('--gv-lane', lane + 'px'); B.classList.toggle('gv-small', lane < 26); B.classList.toggle('gv-tiny', lane < 18); }
const fitSoon = () => { if (!fitQ) fitQ = requestAnimationFrame(fit); };
document.addEventListener('adapt:change', () => { fitSoon(); setTimeout(fit, 350); }); addEventListener('resize', fitSoon); L.on('change', fitSoon);
// a link can land on Groovy: ?groovy opens Build with the Groovy workspace chosen, ready for the first ask
if (new URLSearchParams(location.search).has('groovy')) setTimeout(() => { const t = document.querySelector('[data-tab="build"]'); t && t.click(); A.workspace('groovy'); }, 0);
window.GROOVY_IN_STUDIO = {signals: () => A.signals && A.signals()};
})();
