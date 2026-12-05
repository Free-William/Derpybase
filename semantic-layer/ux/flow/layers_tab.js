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
const PLEDE = 'One plant, drawn as a Sankey per MJ of wood from the published PSI/EPFL figures. <b>Loops back</b> draws the steam network once, as a band that dips under the line and returns to drying and gasification; <b>moving flow</b> runs dashes the way the energy goes, and the <b>balance check</b> ticks each step where energy in equals energy out. Swap the nodes back to <b>US energy flow</b> for the layered years.';
const L = window.FlowLayers, FL = window.FLOWS, DATA = window.FLOW_ENERGY, LP = window.FlowLoops, PLANT = window.FLOW_PLANT, SECT = window.FLOW_SECTORS;
const dataOf = b => L.sourceOf(b) === 'sectors' && SECT ? SECT : DATA;
if (!L || !FL || !DATA) return;
const HUE = {nodes: '#4b3fd1', links: '#2a86c7', weight: '#c2410c', layer: '#7a4fb0', loop: '#be185d', cues: '#b4236b'};
const PIECES = {}; Object.entries(L.PIECES).forEach(([id, p]) => { if (LP && PLANT || !(id === 'n_plant' || id === 'w_mj' || id === 'r_loop' || id === 'c_flow' || id === 'c_balance')) PIECES[id] = Object.assign({hue: HUE[p.rail]}, p); });
if (!SECT) delete PIECES.n_sectors;
const BY_SOURCE = {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: ['t_year'], loop: [], cues: ['c_ghost', 'c_trend', 'c_tint']};
const PLANT_FULL = {nodes: ['n_plant'], links: ['l_flow'], weight: ['w_mj'], layer: [], loop: ['r_loop'], cues: ['c_flow', 'c_balance']};
const FULL = {nodes: [SECT ? 'n_sectors' : 'n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: ['t_year'], cues: ['c_ghost', 'c_trend', 'c_tint']};
FL.layersBoard = FL.layersBoard || JSON.parse(JSON.stringify(FULL));
const V = {};
const SENT = {
  empty: () => 'Snap in US energy (eleven years) or the wood-to-gas plant (a loop) to start.',
  nodes: () => 'US energy alone is its nodes: sources, then the three groups EIA reports, then the US total.',
  network: () => '+ Flows into = a network: each source into its group, each group into the total. Add Quads and the links become bands.',
  sankey: () => '+ Quads = a Sankey for one year. Snap in Year and every year from 2015 to 2025 becomes a layer.',
  layered: b => `+ Year = a layered Sankey: eleven years stacked, the front one in full.${(b.cues || []).length ? '' : ' Add cues so the layers behind show how the flow changes.'}`,
  loop: b => `+ Loops back = the steam network drawn once: heat it recovers runs under the line and back into drying and gasification.${(b.cues || []).length ? '' : ' Add Moving flow or Balance check.'}`,
};
const SSENT = {
  nodes: () => 'The US energy flow alone is its nodes: the sources, electric power, then the four sectors and the electricity losses.',
  network: () => '+ Flows into = a network: each source into electric power or straight into a sector, electric power into the sectors and the losses. Add Quads and the links become bands.',
};
const PSENT = {
  nodes: () => 'The plant alone is its nodes: the steps along the line, the steam network under it, the losses above and the exits on the right.',
  network: () => '+ Flows into = a network: every flow row a line. Add MJ and the lines become bands.',
  sankey: () => '+ MJ = a Sankey, but a plain Sankey only runs forward, so the steam network shows twice: collecting on the right, supplying on the left. Snap in Loops back.',
};
function mountLayers(){
  const wrap = document.querySelector('#flowsmount .fl-wrap'); if (!wrap) return false;
  if (V.host && wrap.contains(V.host)) return true;
  const sec = document.createElement('section'); sec.className = 'fl-layers'; sec.id = 'fllayers';
  const doc = new DOMParser().parseFromString(`<!DOCTYPE html><html><body>
    <h2>Layered flows <span class="fl-tag">real data · US EIA</span></h2>
    <p class="fl-lede">One Sankey per year, stacked like cards. The year in front is drawn in full; the years behind it show the drift: <b>ghost outlines</b>, <b>trend badges</b> and a <b>tinted deck</b>. Coal into electric power shrinks, gas, solar and wind grow, about three fifths of what goes into power is lost on the way, and every width is on one scale. Arrow keys or the deck change the year.${LP && PLANT ? ' Swap the nodes for the <b>wood-to-gas plant</b> and snap in <b>Loops back</b>: its steam network sends recovered heat back to earlier steps.' : ''}</p>
    ${LP && PLANT ? '<p class="fl-lpre">' + (SECT ? '<button type="button" class="chipbtn" data-lpre="energy">US energy flow by year: sources → electricity → sectors</button> <button type="button" class="chipbtn" data-lpre="source">US energy by source</button>' : '<button type="button" class="chipbtn" data-lpre="energy">US energy, one layer per year</button>') + ' <button type="button" class="chipbtn" data-lpre="plant">Wood-to-gas plant, with loops</button></p>' : ''}
    <div class="fl-lmain"><div><div class="fl-lboard"></div><p class="fl-lnote" aria-live="polite"></p></div><div><div class="fl-lstage"></div><div class="fl-pstage" hidden></div></div></div></body></html>`, 'text/html');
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
    const set = real => { const pl = real && L.sourceOf(FL.layersBoard) === 'plant';
      pill.textContent = !real ? orig.t : pl ? 'Published figures · PSI/EPFL' : 'Real data · US EIA';
      pill.title = !real ? orig.title : pl ? 'This board draws a published energy-flow diagram: Paul Scherrer Institut and EPFL, wood to synthetic natural gas. Everything else in Studio is invented.' : 'This board draws real data: US Energy Information Administration, Monthly Energy Review Table 1.3 (public domain). Everything else in Studio is invented.';
      pill.classList.toggle('real', real); };
    V.io = new IntersectionObserver(es => es.forEach(e => set(e.isIntersecting && e.intersectionRatio > .25 && state.tab === 'flows')), {threshold: [0, .25, .5]});
    V.io.observe(sec); V.pill = set;
  }
  V.K = L.view(sec.querySelector('.fl-lstage'), dataOf(FL.layersBoard), {board: FL.layersBoard, onYear: y => { FL.layersYear = y; }});
  V.board = SnapKit.board(sec.querySelector('.fl-lboard'), {
    name: 'Layered flow board', slots: [{id: 'node', label: 'nodes'}, {id: 'link', label: 'bands'}, {id: 'layer', label: 'layers'}], keyLabel: 'Teeth: what a piece needs',
    rails: [{id: 'nodes', kw: 'Draw', what: 'nodes', kind: 'socket', max: 1, empty: 'what are the nodes?'},
      {id: 'links', kw: 'linked by', what: 'links', kind: 'tab', max: 1, empty: 'add links for a network'},
      {id: 'weight', kw: 'sized by', what: 'weight', kind: 'tab', max: 1, empty: 'a weight makes bands'},
      {id: 'layer', kw: 'layered by', what: 'a layer per period', kind: 'tab', max: 1, empty: 'stack a Sankey per year'},
      ...(LP && PLANT ? [{id: 'loop', kw: 'looped by', what: 'flows that go back', kind: 'tab', max: 1, empty: 'run the steam heat back as loops'}] : []),
      {id: 'cues', kw: 'with cues', what: 'what helps read it', kind: 'tab', max: 3, empty: LP && PLANT ? 'ghosts, badges, tint; or flow, balance' : 'ghosts, badges, tint'}],
    pieces: PIECES, tray: Object.keys(PIECES), state: FL.layersBoard, fit: L.fit, after: st => L.after(st), trayLabel: 'Fields',
    toothWords: {tab: 'needs', socket: 'gives'},
    tooth: (id, slot, st) => { if (!(PIECES[id].teeth || []).includes(slot)) return ''; const ok = slot === 'node' ? (st.nodes || []).length : slot === 'link' ? (st.links || []).length && (st.weight || []).length : (st.layer || []).length; return ok ? 'lock' : 'clash'; },
    onChange: (st, ev) => {
      if (['snap', 'fix'].includes(ev.type)){ const was = JSON.stringify(st); L.after(st); if (JSON.stringify(st) !== was && V.board) V.board.render(); }
      FL.layersBoard = JSON.parse(JSON.stringify(st)); draw(); },
    replayPause: 800,
  });
  sec.querySelectorAll('[data-lpre]').forEach(b => b.addEventListener('click', () => V.board.set(JSON.parse(JSON.stringify(b.dataset.lpre === 'plant' ? PLANT_FULL : b.dataset.lpre === 'source' ? BY_SOURCE : FULL)))));
  draw();
  return true;
}
function draw(){
  if (!V.K) return;
  const B = FL.layersBoard, m = L.mode(B), src = L.sourceOf(B), n = V.host.querySelector('.fl-lnote'), ls = V.host.querySelector('.fl-lstage'), ps = V.host.querySelector('.fl-pstage');
  const plant = src === 'plant' && LP && PLANT && m !== 'empty';
  ls.hidden = plant; ps.hidden = !plant;
  if (plant){
    const opt = {loops: m === 'loop', mark: m === 'sankey' || m === 'loop' ? 'band' : m === 'network' ? 'line' : 'none', cues: L.cuesOf(B)};
    if (!V.P) V.P = LP.view(ps, PLANT, Object.assign({grow: true}, opt)); else V.P.set(opt);
  } else { const D = dataOf(B); if (V.K.M.data !== D){ V.K.stop(); V.K = L.view(ls, D, {board: B, onYear: y => { FL.layersYear = y; }}); } else V.K.setBoard(B); }
  if (n) n.textContent = (src === 'plant' && PSENT[m] ? PSENT : src === 'sectors' && SSENT[m] ? SSENT : SENT)[m](B);
  // the lede follows the board: the layered years, or the one plant with its loop (the 400 px pass found the plant under the years' text)
  const lede = V.host.querySelector('.fl-lede'); if (lede){ if (V.ledeL == null) V.ledeL = lede.innerHTML; const want = plant ? PLEDE : V.ledeL; if (lede.innerHTML !== want) lede.innerHTML = want; }
  const h2 = V.host.querySelector('h2'), tag = h2 && h2.querySelector('.fl-tag'); if (tag){ h2.firstChild.textContent = plant ? 'Energy flow with loops ' : 'Layered flows '; tag.textContent = plant ? 'published figures · PSI/EPFL' : 'real data · US EIA'; }
  if (V.pill && V.io) V.pill(V.host.getBoundingClientRect().top < innerHeight * .75 && state.tab === 'flows');
  FL.layersLast = {mode: m, source: src, cues: L.cuesOf(B), year: V.K.year};
}
// The prompt hook: an energy recipe builds the layered board; any other recipe goes to the care-flow board as before.
const baseApply = FL.apply;
FL.apply = function(recipe){
  if (!(recipe && recipe.nodes && (recipe.nodes.by === 'energy' || recipe.nodes.by === 'sectors' && SECT || recipe.nodes.by === 'plant' && LP && PLANT))) return baseApply.apply(this, [recipe]);
  const r = L.fromRecipe(recipe); if (!r.board) return r;
  if (state.tab !== 'flows') switchTab('flows');
  mountLayers(); V.board.set(r.board);
  V.host.scrollIntoView({block: 'start'});
  return {board: FL.layersBoard, mode: L.mode(FL.layersBoard)};
};
FL.layersRecipe = () => L.toRecipe(FL.layersBoard);
FL.layers = () => V;
FL.plantPreset = () => JSON.parse(JSON.stringify(PLANT_FULL));
const baseSwitch = switchTab;
switchTab = function(t){ const r = baseSwitch.apply(this, [t]); if (t === 'flows') mountLayers(); else if (V.pill) V.pill(false); return r; };
// #layers opens the Flows tab at this board; Studio settles its own first tab on load, so ask after that
const landing = typeof LANDING_HASH === 'string' ? LANDING_HASH : location.hash;   // app.html reads it before init() rewrites the hash
if (/^#layers$/.test(landing)){ switchTab('flows'); if (V.host) V.host.scrollIntoView({block: 'start'}); }
else if (state.tab === 'flows') mountLayers();
})();
