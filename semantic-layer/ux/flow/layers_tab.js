// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Layered flows inside Studio's Flows tab: a second board under the care flows, built from the same snap pieces, that
// draws real US energy data (EIA, window.FLOW_ENERGY, embedded by embed.py) as one Sankey layer per year.
// FlowLayers (layers.js) does the grammar and the drawing; this file only wires the board, the tab and the prompt hook:
//   FLOWS.apply({nodes: {by: 'energy'}, links: {via: 'flow'}, size: 'quads', layers: {by: 'year'}, cues: [...]})
// builds it through the board (undoable, replayable), the same way a care-flow recipe does.
(function(){
'use strict';
const L = window.FlowLayers, FL = window.FLOWS, DATA = window.FLOW_ENERGY;
if (!L || !FL || !DATA) return;
const HUE = {nodes: '#4b3fd1', links: '#2a86c7', weight: '#c2410c', layer: '#7a4fb0', cues: '#b4236b'};
const PIECES = {}; Object.entries(L.PIECES).forEach(([id, p]) => PIECES[id] = Object.assign({hue: HUE[p.rail]}, p));
const FULL = {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: ['t_year'], cues: ['c_ghost', 'c_trend', 'c_tint']};
FL.layersBoard = FL.layersBoard || JSON.parse(JSON.stringify(FULL));
const V = {};
const SENT = {
  empty: () => 'Snap in US energy to start.',
  nodes: () => 'US energy alone is its nodes: sources, then the three groups EIA reports, then the US total.',
  network: () => '+ Flows into = a network: each source into its group, each group into the total. Add Quads and the links become bands.',
  sankey: () => '+ Quads = a Sankey for one year. Snap in Year and every year from 2015 to 2025 becomes a layer.',
  layered: b => `+ Year = a layered Sankey: eleven years stacked, the front one in full.${(b.cues || []).length ? '' : ' Add cues so the layers behind show how the flow changes.'}`,
};
function mountLayers(){
  const wrap = document.querySelector('#flowsmount .fl-wrap'); if (!wrap) return false;
  if (V.host && wrap.contains(V.host)) return true;
  const sec = document.createElement('section'); sec.className = 'fl-layers'; sec.id = 'fllayers';
  const doc = new DOMParser().parseFromString(`<!DOCTYPE html><html><body>
    <h2>Layered flows <span class="fl-tag">real data · US EIA</span></h2>
    <p class="fl-lede">One Sankey per year, stacked like cards. The year in front is drawn in full; the years behind it show the drift: <b>ghost outlines</b>, <b>trend badges</b> and a <b>tinted deck</b>. Coal shrinks, solar and wind grow, and every width is on one scale. Arrow keys or the deck change the year.</p>
    <div class="fl-lmain"><div><div class="fl-lboard"></div><p class="fl-lnote" aria-live="polite"></p></div><div class="fl-lstage"></div></div></body></html>`, 'text/html');
  [...doc.body.childNodes].forEach(n => sec.appendChild(document.importNode(n, true)));
  wrap.appendChild(sec);
  // a way down from the top of the tab
  const acts = wrap.querySelector('.fl-acts');
  if (acts && !acts.querySelector('[data-fllayers]')){ const b = document.createElement('button'); b.className = 'chipbtn'; b.dataset.fllayers = '1'; b.title = 'Real US energy data, one Sankey layer per year'; b.textContent = '⧉ Layered energy flows'; b.addEventListener('click', () => sec.scrollIntoView({block: 'start', behavior: 'smooth'})); acts.prepend(b); }
  V.host = sec;
  // the header says "Invented data" for the whole page; while this board is on screen, it says what is true here instead
  const pill = document.querySelector('header .draft, .draft');
  if (pill && 'IntersectionObserver' in window){
    const orig = {t: pill.textContent, title: pill.title};
    const set = real => { pill.textContent = real ? 'Real data · US EIA' : orig.t; pill.title = real ? 'This board draws real data: US Energy Information Administration, Monthly Energy Review Table 1.3 (public domain). Everything else in Studio is invented.' : orig.title; pill.classList.toggle('real', real); };
    V.io = new IntersectionObserver(es => es.forEach(e => set(e.isIntersecting && e.intersectionRatio > .25 && state.tab === 'flows')), {threshold: [0, .25, .5]});
    V.io.observe(sec); V.pill = set;
  }
  V.K = L.view(sec.querySelector('.fl-lstage'), DATA, {board: FL.layersBoard, onYear: y => { FL.layersYear = y; }});
  V.board = SnapKit.board(sec.querySelector('.fl-lboard'), {
    name: 'Layered flow board', slots: [{id: 'node', label: 'nodes'}, {id: 'link', label: 'bands'}, {id: 'layer', label: 'layers'}], keyLabel: 'Teeth: what a piece needs',
    rails: [{id: 'nodes', kw: 'Draw', what: 'nodes', kind: 'socket', max: 1, empty: 'what are the nodes?'},
      {id: 'links', kw: 'linked by', what: 'links', kind: 'tab', max: 1, empty: 'add links for a network'},
      {id: 'weight', kw: 'sized by', what: 'weight', kind: 'tab', max: 1, empty: 'a weight makes bands'},
      {id: 'layer', kw: 'layered by', what: 'a layer per period', kind: 'tab', max: 1, empty: 'stack a Sankey per year'},
      {id: 'cues', kw: 'with cues', what: 'how the layers behind show change', kind: 'tab', max: 3, empty: 'ghosts, badges, tint'}],
    pieces: PIECES, tray: Object.keys(PIECES), state: FL.layersBoard, fit: L.fit, after: st => L.after(st), trayLabel: 'Fields',
    toothWords: {tab: 'needs', socket: 'gives'},
    tooth: (id, slot, st) => { if (!(PIECES[id].teeth || []).includes(slot)) return ''; const ok = slot === 'node' ? (st.nodes || []).length : slot === 'link' ? (st.links || []).length && (st.weight || []).length : (st.layer || []).length; return ok ? 'lock' : 'clash'; },
    onChange: (st, ev) => {
      if (ev.type === 'snap' || ev.type === 'fix'){ const was = JSON.stringify(st); L.after(st); if (JSON.stringify(st) !== was && V.board) V.board.render(); }
      FL.layersBoard = JSON.parse(JSON.stringify(st)); draw(); },
    replayPause: 800,
  });
  draw();
  return true;
}
function draw(){
  if (!V.K) return;
  V.K.setBoard(FL.layersBoard);
  const m = L.mode(FL.layersBoard), n = V.host.querySelector('.fl-lnote');
  if (n) n.textContent = SENT[m](FL.layersBoard);
  FL.layersLast = {mode: m, cues: L.cuesOf(FL.layersBoard), year: V.K.year};
}
// The prompt hook: an energy recipe builds the layered board; any other recipe goes to the care-flow board as before.
const baseApply = FL.apply;
FL.apply = function(recipe){
  if (!(recipe && recipe.nodes && recipe.nodes.by === 'energy')) return baseApply.apply(this, [recipe]);
  const r = L.fromRecipe(recipe); if (!r.board) return r;
  if (state.tab !== 'flows') switchTab('flows');
  mountLayers(); V.board.set(r.board);
  V.host.scrollIntoView({block: 'start'});
  return {board: FL.layersBoard, mode: L.mode(FL.layersBoard)};
};
FL.layersRecipe = () => L.toRecipe(FL.layersBoard);
FL.layers = () => V;
const baseSwitch = switchTab;
switchTab = function(t){ const r = baseSwitch.apply(this, [t]); if (t === 'flows') mountLayers(); else if (V.pill) V.pill(false); return r; };
// #layers opens the Flows tab at this board; Studio settles its own first tab on load, so ask after that
const landing = typeof LANDING_HASH === 'string' ? LANDING_HASH : location.hash;   // app.html reads it before init() rewrites the hash
if (/^#layers$/.test(landing)){ switchTab('flows'); if (V.host) V.host.scrollIntoView({block: 'start'}); }
else if (state.tab === 'flows') mountLayers();
})();
