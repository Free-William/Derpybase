// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy inside DERPYBase Studio. build.py --studio writes a page that is Studio's own page plus Groovy's rows and
// scripts, the way an installed module would sit in it. Nothing changes in Studio until the person picks the Groovy
// workspace. Then Studio's adaptive layer (semantic-layer/ux/adapt) shows Groovy's panels in place of the BI view,
// and from there on it is the adaptive layer that decides what comes forward: this file hands it a kit of rows
// (panels, tools, placements, rules) and a few hooks, and tells it what the song has in it (signals). The panels are
// Groovy's own views, mounted into the elements Studio gives (LOFT.mount). The tools are Groovy's transport; the
// dials among them are the shared blocks.
'use strict';
(function(){
const L = window.LOFT, A = window.ADAPT, RUN = window.LOFT_BUILD; if (!L || !A || !A.kit || !RUN) return;
const n = (t, f) => L.R[t].filter(f || (() => true)).length;
let hands = 0;   // edits made by hand in this workspace so far
const isAsk = label => /^(Prompt \d+:|The music kit$|A plain studio$|The panels changed$|Back to the shipped song$)/.test(label || '');
function kitIn(){ if (!L.R.sounds.length && L.build.at === 0) L.build.landNow(0); }   // the kit's rows land the first time a Groovy panel is shown
const MOUNTED = [];
const mountOf = id => el => { kitIn(); MOUNTED.push(id); el.style.minHeight = id === 'arrange' ? '300px' : id === 'browser' ? '300px' : '280px'; L.mount(id, el); };
const dial = param => el => { const c = L.R.controls.find(x => x.panel === 'song' && x.param === param); if (!c || el.firstChild) return; el.appendChild(L.control(c, 'song', {who: 'Song'})); };
const P = (panel, title, area, order, about, shown) => ({panel, title, area, order, about, shown: shown ? 1 : 0});
A.kit({kit: 'groovy',
  workspaces: [{workspace: 'groovy', title: 'Groovy', about: 'A music studio made of rows. Its panels arrive as the song grows', main: 'arrange', tuck: 1}],
  panels: [P('browser', 'Browser', 'left', 1, 'Everything you can drag into the song. Each folder is a table', 1), P('arrange', 'Arrangement', 'main', 1, 'Tracks down the side and bars across. A clip is one row', 1),
    P('prompts', 'Prompts', 'dock', 1, 'Ask for the next thing. Each answer lands as rows in one edit', 1), P('mixer', 'Mixer', 'dock', 2, 'One strip per channel and bus'), P('instrument', 'Instrument', 'dock', 3, 'A sampler whose samples are recipes of partials'),
    P('routing', 'Routing', 'dock', 4, 'Where the sound goes. Each ribbon is a route row'), P('insight', 'Song charts', 'dock', 5, 'The song read as data with Studio\'s chart engine. Two of the charts can be worked'), P('balls', 'Bubbles', 'dock', 6, 'The song as balls and bubbles moving along a timeline'),
    P('rows', 'Rows', 'dock', 7, 'Every table as it stands now and every edit'), P('findings', 'Findings', 'dock', 8, 'What building this asked of DERPYBase')],
  tools: [{tool: 'g_play', title: 'Play', icon: '▶', kind: 'action', about: 'Play or stop the song'}, {tool: 'g_loop', title: 'Loop', icon: '⟲', kind: 'toggle', about: 'Loop the bars marked on the ruler'},
    {tool: 'g_tempo', title: 'Tempo', kind: 'view', about: 'How fast the song goes. A dial bound to one params row'}, {tool: 'g_swing', title: 'Swing', kind: 'view', about: 'How late the off-beats fall'}, {tool: 'g_volume', title: 'Volume', kind: 'view', about: 'The song\'s volume'},
    {tool: 'g_undo', title: 'Undo', icon: '↶', kind: 'action', about: 'Take back the last edit, row for row'}],
  placements: [{workspace: 'groovy', tool: 'g_play', place: 'strip'}],
  rules: [
    {rule: 'G-MIXER', when: 'strips>=2', op: 'show', tools: 'mixer', reason: 'The mixer has strips now, so their faders get a panel'},
    {rule: 'G-TEMPO', when: 'clips>=1', op: 'add', tools: 'g_loop|g_tempo', reason: 'There are clips to play, so looping and the tempo apply'},
    {rule: 'G-CHARTS', when: 'clips>=20', op: 'show', tools: 'insight', reason: 'There is a whole song to read, so its charts apply'},
    {rule: 'G-INSTRUMENT', when: 'instruments>=1', op: 'show', tools: 'instrument', reason: 'The song has a sampler instrument, so its dials and keys get a panel'},
    {rule: 'G-ROUTING', when: 'inserts>=4', op: 'show', tools: 'routing', reason: 'Effects sit on several strips now, so where the sound goes is worth seeing'},
    {rule: 'G-UNDO', when: 'hands>=1', op: 'add', tools: 'g_undo', reason: 'You changed something by hand, so Undo is one press away'},
    {rule: 'G-SWING', when: 'hands>=3', op: 'add', tools: 'g_swing', reason: 'You are shaping the feel by hand, so swing comes forward'}]
}, {
  mount: {browser: mountOf('browser'), arrange: mountOf('arrange'), prompts: mountOf('prompts'), mixer: mountOf('mixer'), instrument: mountOf('instrument'), routing: mountOf('routing'), insight: mountOf('insight'), balls: mountOf('balls'), rows: mountOf('rows'), findings: mountOf('findings')},
  run: {g_play: () => (L.playing ? L.stop() : L.play()), g_loop: () => L.edit(+L.val('song', 'loop') ? 'Loop off' : 'Loop on', () => L.setVal('song', 'loop', +L.val('song', 'loop') ? 0 : 1)), g_undo: () => L.undo()},
  state: {g_loop: () => !!+L.val('song', 'loop')},
  view: {g_tempo: dial('bpm'), g_swing: dial('swing'), g_volume: dial('volume')},
  signals: () => ({sounds: n('sounds'), strips: n('strips'), groups: n('strips', s => s.kind === 'group'), sends: n('routes', r => r.kind === 'send'), tracks: n('tracks'), clips: n('clips'), instruments: n('instruments'), inserts: n('inserts'), automation: n('automation'), playing: L.playing ? 1 : 0, hands})
});
// what the song has in it changed: tell the adaptive layer at its next rest point. A prompt that lands a panel row is
// the person asking for that panel, so it is proposed through the same gates with that reason.
let hadBalls = false;
L.on('change', d => { if (!d) return; if (isAsk(d.label)){ } else if (!/^(Undo|Redo): /.test(d.label || '') && !d.refused) hands++;
  const balls = !!L.find('panels', {panel: 'balls'}); if (balls && !hadBalls && A.workspace() === 'groovy') A.propose({changes: [{op: 'show', tool: 'panel:balls'}], reason: 'You asked for the moving bubbles', signals: ['ask']}, 'groovy'); hadBalls = balls;
  A.rest(); });
// a Groovy panel asked to come to the front (a prompt landed most of its rows there): bring its tab forward if Studio is showing it
L.on('panel', d => { if (d && A.shown && A.shown(d.panel) && A.S.panel !== d.panel && A.showPanel) A.showPanel(d.panel, true); });
document.addEventListener('adapt:change', () => { MOUNTED.forEach(id => { if (L.find('panels', {panel: id})) L.openPanel(id, true); }); L.emit('resize'); });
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
