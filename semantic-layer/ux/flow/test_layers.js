// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Layered flows (layers.js, layers_tab.js), first on their own in node and then in the built studio.html.
// Every check has a known-bad case it must reject:
//  - the rows are EIA's: the archived CSV has its sha256, each band is its series' value read straight from the CSV
//    here (not from the build script), and the bands into the total add to EIA's total for every year (known-bad: a
//    year's rows swapped with the next year's);
//  - one scale for every layer: a band's width over its quads is the same constant in every year, and node slots never
//    move (known-bad: a per-year scale);
//  - the cues say what the data says: solar's badge is ▲ 7.3×, coal's ▼ −44%; with 2025 in front, the 2015 card tints
//    coal blue (more then) and solar red (less then) (known-bad: the tint reversed); ghosts are every other year,
//    dotted after the front year;
//  - the board: each snap walks nodes → network → Sankey → layered; a cue or a layer that can't fit is refused with the
//    board unchanged and a fix that works; taking Year off takes the cues off;
//  - the prompt hook builds the same board through the board, refuses what can't be drawn, and leaves care recipes alone;
//  - stepping the year: deck, arrow keys, Home/End; what grew pulses, the game-feel layer hears the biggest movers.
// Run: node test_layers.js [path/to/studio.html] [path/to/layers.js]
'use strict';
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const LJS = process.argv[3] || path.join(__dirname, 'layers.js');
const uiCore = fs.readFileSync(path.join(__dirname, '..', 'pagekit', 'ui_core.js'), 'utf8');
const src = fs.readFileSync(LJS, 'utf8');
const L = (() => { const m = {exports: {}}; new Function('module', 'globalThis', uiCore + '\n' + src)(m, {}); return m.exports; })();
const D = require(path.join(__dirname, 'energy', 'energy_rows.json'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond){ failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };
const near = (a, b, e) => Math.abs(a - b) <= (e == null ? 1e-6 : e);

// ---------------------------------------------------------------- the rows are EIA's
const csvRaw = fs.readFileSync(path.join(__dirname, 'energy', 'eia-mer-table-1-3.csv'));
check('archived CSV is the EIA download (sha256)', crypto.createHash('sha256').update(csvRaw).digest('hex') === D.sha256 && D.sha256 === 'cdd863a7954933ba441d0946c6a06a32a91b6c193390eb65f53b46903179ed0e');
const eia = {};
csvRaw.toString('utf8').split(/\r?\n/).slice(1).forEach(line => { const c = line.split('","').map(s => s.replace(/^"|"$/g, '')); if (c.length > 2 && /13$/.test(c[1])) eia[c[0] + '@' + c[1].slice(0, 4)] = +c[2]; });
const SRC = {solar: 'SOTCBUS', wind: 'WYTCBUS', hydro: 'HVTCBUS', geo: 'GETCBUS', bio: 'BMTCBUS', nuclear: 'NUETBUS', gas: 'NNTCBUS', coal: 'CLTCBUS', oil: 'PMTCBUS'};
const rowOf = (y, a, b) => D.rows.find(r => r.year === y && r.from === a && (b == null || r.to === b));
const badBands = [], badTotals = [];
for (const y of D.years){
  for (const [id, msn] of Object.entries(SRC)){ const r = rowOf(y, id); if (!r || !near(r.quads, eia[msn + '@' + y])) badBands.push([y, id]); }
  const into = D.rows.filter(r => r.year === y && r.to === 'total').reduce((s, r) => s + r.quads, 0);
  if (!near(into, eia['TETCBUS@' + y], 2e-6)) badTotals.push([y, into, eia['TETCBUS@' + y]]);
  if (!near(rowOf(y, 'renew', 'total').quads, eia['RETCBUS@' + y])) badTotals.push([y, 'renew']);
}
check('every source band is its EIA series, read from the CSV here', !badBands.length && D.years.length === 11, badBands);
check('bands into the total add to EIA TETCBUS, every year', !badTotals.length, badTotals);
const swapped = D.rows.map(r => Object.assign({}, r, {year: r.year === 2019 ? 2020 : r.year === 2020 ? 2019 : r.year}));
check('known-bad: swapped years fail the CSV check', Math.abs(swapped.find(r => r.year === 2020 && r.from === 'coal').quads - eia['CLTCBUS@2020']) > .5);
check('net imports is a remainder, never negative, and says so', D.rows.filter(r => r.from === 'imports').every(r => r.quads >= 0) && /net imports of electricity and coal coke/.test(D.nodes.find(x => x.id === 'imports').note));

// ---------------------------------------------------------------- one scale, fixed slots
const M = L.model(D), Fr = L.frame(M, 1000, 600);
const ratios = [], slotsMove = [];
for (const y of M.years){ const Ly = L.layoutYear(M, Fr, y); Ly.links.filter(l => l.w * Fr.k > 2).forEach(l => ratios.push(2 * l.hw / l.w)); M.nodes.forEach(x => { if (Ly.nodes[x.id].y !== Fr.slot[x.id].y0) slotsMove.push([y, x.id]); }); }
check('one scale: every band\'s width / quads is the same in every year', ratios.length > 50 && ratios.every(r => near(r, Fr.k, 1e-9)), [Fr.k, ratios.slice(0, 3)]);
check('node slots never move between layers', !slotsMove.length, slotsMove);
const Fr2 = L.frame(Object.assign({}, M, {nodeSeries: Object.fromEntries(Object.entries(M.nodeSeries).map(([k, s]) => [k, [s[s.length - 1]]]))}), 1000, 600);
check('known-bad: a scale fitted to one year differs', !near(Fr2.k, Fr.k, .01), [Fr2.k, Fr.k]);
const L25 = L.layoutYear(M, Fr, 2025), fitBad = [];
M.nodes.filter(x => x.col === 0).forEach(x => { const out = L25.links.filter(l => l.a === x.id); const bot = Math.max(...out.map(l => l.p[1] + l.hw)); if (out.length && L25.nodes[x.id].h > 2 && bot > L25.nodes[x.id].y + L25.nodes[x.id].h + .01) fitBad.push(x.id); });
check('bands leave inside their bar', !fitBad.length, fitBad);
const Mr = L.model(Object.assign({}, D, {rows: D.rows.slice().reverse()})), Lr = L.layoutYear(Mr, L.frame(Mr, 1000, 600), 2025);   // row order must not matter
const into = Lr.links.filter(l => l.b === 'total'), ord = into.slice().sort((a, b) => a.p[7] - b.p[7]).map(l => l.a), want = into.slice().sort((a, b) => Fr.slot[a.a].y0 - Fr.slot[b.a].y0).map(l => l.a);
check('bands arrive in the order of where they come from (no crossing at the node)', ord.join() === want.join() && ord.length === 4, [ord, want]);
check('frame fits the stage', Object.values(Fr.slot).every(s => s.y0 >= Fr.top - .01 && s.y0 + s.hs <= Fr.bottom + .01));

// ---------------------------------------------------------------- cues say what the data says
const bd = id => L.badge(L.trend(M.nodeSeries[id]));
check('solar badge ▲ 7.3×, wind ▲ 2.4×', bd('solar').glyph === '▲' && bd('solar').text === '7.3×' && bd('wind').text === '2.4×', [bd('solar'), bd('wind')]);
check('coal badge ▼ −44%, gas ▲ +23%', bd('coal').glyph === '▼' && bd('coal').text === '−44%' && bd('gas').text === '+23%', [bd('coal'), bd('gas')]);
check('petroleum and nuclear read as about the same (within 3%)', bd('oil').cls === 'flat' && bd('nuclear').cls === 'flat');
check('solar grew every single year (steady = 1)', L.trend(M.nodeSeries.solar).steady === 1 && L.trend(M.nodeSeries.coal).steady < 1);
const deck = L.deckHTML(M, 2025, {tint: true}), card = y => deck.split(`data-year="${y}"`)[1].split('</button>')[0];
const bandFill = (html, i) => (html.match(/<path d="[^"]+" fill="([^"]+)"/g) || [])[i];
const keys = L.layoutYear(M, L.frame(M, 132, 76, {top: 4, bottom: 4, gap: 2, minSlot: 2, bw: 4, X: [14, 62, 110]}), 2015).links.map(l => l.key);
const fillOf = (y, key) => (bandFill(card(y), keys.indexOf(key)) || '').replace(/.*fill="([^"]+)"/, '$1');
check('2015 card (front 2025): coal tinted blue = more then', fillOf(2015, 'coal>fossil') === L.DIV.up, fillOf(2015, 'coal>fossil'));
check('2015 card (front 2025): solar tinted red = less then', fillOf(2015, 'solar>renew') === L.DIV.down, fillOf(2015, 'solar>renew'));
check('front card keeps fuel colours, not tint', fillOf(2025, 'coal>fossil') === M.node('coal').color);
check('known-bad: a reversed tint would fail', L.delta(15.5, 8.7) > 0 && L.delta(.2, 1.4) < 0);
const svgG = L.stageSVG(M, Fr, 2018, 'layered', {ghost: true, trend: true}), svgN = L.stageSVG(M, Fr, 2018, 'layered', {ghost: false});   // 2018: 3 years before, 7 after
const ghostPaths = (svgG.match(/<path class="lx-ghost/g) || []).length, fut = (svgG.match(/<path class="lx-ghost fut"/g) || []).length, perYear = L25.links.length;
check('ghosts: every other year\'s bands, dotted after the front year', ghostPaths === perYear * 10 && fut === perYear * 7 && !/lx-ghost/.test(svgN), [ghostPaths, fut, perYear]);
check('trend cue draws a badge and sparkline per node with a value', (svgG.match(/class="lx-badge/g) || []).length === M.nodes.length && !/lx-badge/.test(svgN));
check('the line over the chart names the biggest movers since 2015', L.movers(M, 2025).text === 'Since 2015: Solar 7.3×, Wind 2.4×, Coal −44%, Natural gas +23%.' && /^From 2015 to 2025: Solar 7\.3×/.test(L.movers(M, 2015).text), [L.movers(M, 2025).text, L.movers(M, 2015).text]);
check('badges never rely on colour alone (glyph ▲ ▼ ≈ in text)', /▲<\/tspan> 7\.3×/.test(svgG) && /▼<\/tspan> −44%/.test(svgG));

// ---------------------------------------------------------------- grammar, fit, recipes
const B0 = {nodes: [], links: [], weight: [], layer: [], cues: []};
const walk = [['nodes', 'n_energy'], ['links', 'l_flow'], ['weight', 'w_quads'], ['layer', 't_year']].map(([r, id]) => { B0[r] = [id]; return L.mode(B0); });
check('each snap walks nodes → network → Sankey → layered', walk.join() === 'nodes,network,sankey,layered', walk);
check('links + Year without a weight is not a layered Sankey', L.mode({nodes: ['n_energy'], links: ['l_flow'], layer: ['t_year']}) === 'network');
const st = {nodes: ['n_energy'], links: ['l_flow'], weight: [], layer: [], cues: []};
const f1 = L.fit('t_year', 'layer', st); const st2 = JSON.parse(JSON.stringify(st)); f1.fixes && f1.fixes[0].apply(st2);
check('Year without a weight is refused, with a fix that layers it', !f1.ok && L.mode(st2) === 'layered' && st.weight.length === 0, f1);
const f2 = L.fit('c_ghost', 'cues', {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: [], cues: []});
check('a cue without Year is refused (it needs layers)', !f2.ok && /Snap in Year/.test(f2.plain));
check('known-bad: a cue fits once the board is layered', L.fit('c_ghost', 'cues', {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: ['t_year'], cues: []}).ok);
const af = {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: [], cues: ['c_tint']}; L.after(af);
check('taking Year off takes the cues off', af.cues.length === 0);
const full = {nodes: {by: 'energy'}, links: {via: 'flow'}, size: 'quads', layers: {by: 'year'}, cues: ['ghost', 'trend', 'tint']};
const rb = L.fromRecipe(full);
check('recipe → board → recipe round trip', rb.board && JSON.stringify(L.toRecipe(rb.board)) === JSON.stringify(Object.assign({nodes: {by: 'energy'}, links: {via: 'flow'}, place: {layout: 'columns'}, draw: {mark: 'band'}, size: 'quads', layers: {by: 'year'}, cues: ['ghost', 'trend', 'tint']})), L.toRecipe(rb.board));
check('recipe refusals carry a fix', (() => { try { return L.fromRecipe({nodes: {by: 'energy'}, links: {via: 'flow'}, size: 'patients'}).fix.value === 'quads' && L.fromRecipe({nodes: {by: 'energy'}, cues: ['ghost'], links: {via: 'flow'}}).fix.path === 'layers' && L.fromRecipe({nodes: {by: 'energy'}, layers: {by: 'month'}, links: {via: 'flow'}}).fix.value === 'year'; } catch (e) { return false; } })());

// ---------------------------------------------------------------- the energy flow by sector (Tables 2.2–2.6)
const S = require(path.join(__dirname, 'energy', 'sectors_rows.json'));
const sv = {}; fs.readFileSync(path.join(__dirname, 'energy', 'eia-mer-sectors-annual.csv'), 'utf8').split(/\r?\n/).slice(1).forEach(line => { const c = line.match(/("([^"]*)"|[^,]*)(,|$)/g).map(x => x.replace(/,$/, '').replace(/^"|"$/g, '')); if (c.length > 3) sv[c[1] + '@' + c[2].slice(0, 4)] = +c[3] || 0; });
const ev = (m, y) => m.split('+').reduce((t, part) => t + part.split('-').reduce((u, x, i) => u + (i ? -1 : 1) * (sv[x + '@' + y] || 0), 0), 0) / 1000;
const badS = S.rows.filter(r => Math.abs(r.quads - Math.max(0, ev(r.msn, r.year))) > 2e-6);
check('every sector band is its EIA series (or the industrial coal remainder), read from the CSV here', S.rows.length === 451 && !badS.length, badS.slice(0, 3));
const balS = [];
for (const y of S.years){
  for (const [id, L] of [['res', 'R'], ['com', 'C'], ['ind', 'I'], ['tra', 'A']]){ const into = S.rows.filter(r => r.year === y && r.to === id).reduce((t, r) => t + r.quads, 0), lo = sv[`LO${L}CBUS@${y}`] / 1000;
    if (Math.abs(into + lo - sv[`TE${L}CBUS@${y}`] / 1000) > .0006) balS.push([y, id, into + lo, sv[`TE${L}CBUS@${y}`] / 1000]); }
  const pin = S.rows.filter(r => r.year === y && r.to === 'power').reduce((t, r) => t + r.quads, 0), pout = S.rows.filter(r => r.year === y && r.from === 'power').reduce((t, r) => t + r.quads, 0);
  if (Math.abs(pin - pout) > .001 || Math.abs(pin - sv[`TXEIBUS@${y}`] / 1000) > .001) balS.push([y, 'power', pin, pout]);
}
check('each sector + its losses = EIA Total Energy, and electric power in = out = EIA Total Primary, every year', !balS.length, balS.slice(0, 3));
const crossS = [];
for (const y of [2015, 2020, 2025]) for (const id of ['solar', 'wind', 'hydro', 'geo', 'bio', 'nuclear', 'gas', 'coal', 'oil']){ const a = S.rows.filter(r => r.year === y && r.from === id).reduce((t, r) => t + r.quads, 0), b = rowOf(y, id).quads; if (Math.abs(a - b) > .03) crossS.push([y, id, a, b]); }
check('each source summed over power and the sectors matches Table 1.3 within 0.03 quads (coal coke, supplemental gas)', !crossS.length, crossS);
check('known-bad: a year of the sector rows read as the next year fails the CSV check', S.rows.some(r => r.year < 2025 && Math.abs(r.quads - Math.max(0, ev(r.msn, r.year + 1))) > .01));
const MS = L.model(S), tS = L.trend(MS.nodeSeries.coal), lS = L.trend(MS.nodeSeries.lost);
check('the sector flow says what EIA says: coal ▼ −44%, losses shrink, electric power is the middle column', L.badge(tS).text === '−44%' && lS.dir === 'down' && MS.node('power').col === 1 && S.heads[1] === 'Electric power', [L.badge(tS), lS]);
const rs = L.fromRecipe({nodes: {by: 'sectors'}, links: {via: 'flow'}, size: 'quads', layers: {by: 'year'}, cues: ['ghost']});
check('a sectors recipe builds the layered board on the sector nodes and reads back', rs.board && rs.board.nodes[0] === 'n_sectors' && L.mode(rs.board) === 'layered' && L.toRecipe(rs.board).nodes.by === 'sectors');

// ---------------------------------------------------------------- portable like FlowView
const code = src.replace(/\/\/.*$/gm, '');
check('layers.js assigns no innerHTML and uses no `arguments`', !/\.innerHTML\s*=|outerHTML\s*=|insertAdjacentHTML|document\.write/.test(code) && !/\barguments\b/.test(code));
check('layers.js reads no Studio global', !/\b(state|atomSet|DASH|FLOWS|factRows|SRC_COL|switchTab|renderAll)\b/.test(code));

// ---------------------------------------------------------------- in Studio
let chromium; try { ({chromium} = require('playwright')); } catch (e) { chromium = null; }
(async () => {
  if (!chromium){ console.log('SKIP browser checks: Playwright is not installed'); return done(); }
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1500, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.emulateMedia({reducedMotion: 'reduce'});
  await p.goto('file://' + path.resolve(PAGE) + '#layers'); await p.waitForFunction(() => window.FLOWS && FLOWS.layersLast && document.querySelector('#fllayers .lx-svg'));
  const s0 = await p.evaluate(() => ({m: FLOWS.layersLast.mode, cards: document.querySelectorAll('#fllayers .lx-card').length, on: document.querySelector('#fllayers .lx-card.on').dataset.year, tab: state.tab, deep: document.querySelector('#fllayers').getBoundingClientRect().top < 300}));
  check('#layers opens the Flows tab at a layered Sankey, 11 cards, 2025 in front', s0.m === 'layered' && s0.cards === 11 && s0.on === '2025' && s0.tab === 'flows' && s0.deep, s0);
  const dft = await p.evaluate(async () => { const sec = document.querySelector('#fllayers'), r = {src: FLOWS.layersLast.source, title: sec.querySelector('.lx-title b').textContent, heads: [...sec.querySelectorAll('.lx-head')].map(t => t.textContent)};
    sec.querySelector('[data-lpre="source"]').click(); r.src2 = FLOWS.layersLast.source; r.title2 = sec.querySelector('.lx-title b').textContent; r.m2 = FLOWS.layersLast.mode;
    sec.querySelector('[data-lpre="energy"]').click(); r.src3 = FLOWS.layersLast.source; r.ai = PLANROUTES.hooks.flows('show US energy over time', {}).flows.recipe.nodes.by; r.ai2 = PLANROUTES.hooks.flows('US primary energy by source over time', {}).flows.recipe.nodes.by; return r; });
  check('#layers opens on the US energy flow (sources, electric power, sectors); the by-source chip swaps the data and back', dft.src === 'sectors' && dft.title === 'US energy flow' && dft.heads.join() === 'Sources,Electric power,Sectors' && dft.src2 === 'energy' && dft.title2 === 'US primary energy' && dft.m2 === 'layered' && dft.src3 === 'sectors', dft);
  check('the AI box draws energy over time as the sector flow, and "by source" as Table 1.3', dft.ai === 'sectors' && dft.ai2 === 'energy', dft);
  const pill = await p.evaluate(async () => { const t1 = document.querySelector('.draft').textContent; switchTab('dash'); await new Promise(r => setTimeout(r, 200)); const t2 = document.querySelector('.draft').textContent; switchTab('flows'); document.querySelector('#fllayers').scrollIntoView(); await new Promise(r => setTimeout(r, 300)); return {t1, t2, t3: document.querySelector('.draft').textContent}; });
  check('the header pill says Real data · US EIA on the layered board and Invented data elsewhere', pill.t1 === 'Real data · US EIA' && pill.t2 === 'Invented data' && pill.t3 === 'Real data · US EIA', pill);
  const same = await p.evaluate(() => { const K = FLOWS.layers().K, svg = document.querySelector('#fllayers .lx-svg'), want = FlowLayers.stageSVG(K.M, K.Fr, K.year, 'layered', FlowLayers.cuesOf(FLOWS.layersBoard));
    const d = s => [...s.matchAll(/class="lx-band" d="([^"]+)"/g)].map(m => m[1]).join('|'); return d(svg.outerHTML) === d(want) && d(want).length > 100; });
  check('Studio draws the bands FlowLayers computes for the board', same);
  const st1 = await p.evaluate(() => { document.querySelector('#fllayers .lx-card[data-year="2015"]').click(); const a = FLOWS.layers().K.year, sel = document.querySelector('#fllayers .lx-card.on').dataset.year, mark = document.querySelector('#fllayers .lx-yearmark').textContent;
    const key = k => document.querySelector('#fllayers .lx-wrap').dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true}));   // each step redraws the wrap
    key('ArrowRight'); const r = FLOWS.layers().K.year; key('End'); const e = FLOWS.layers().K.year; key('Home');
    return {a, sel, mark, r, e, h: FLOWS.layers().K.year, said: FLOWS.layers().K.said}; });
  check('deck click brings 2015 forward; → 2016; End 2025; Home 2015', st1.a === 2015 && st1.sel === '2015' && st1.mark === '2015' && st1.r === 2016 && st1.e === 2025 && st1.h === 2015, st1);
  const foc = await p.evaluate(() => { const card = document.querySelector('#fllayers .lx-card[data-year="2018"]'); card.focus(); card.click();
    const a = document.activeElement.dataset.year; document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true}));
    const b2 = document.activeElement.dataset.year; document.querySelector('#fllayers [data-lx="next"]').focus(); document.querySelector('#fllayers [data-lx="next"]').click();
    const c = document.activeElement.dataset.lx; FLOWS.layers().K.select(2015); return {a, b: b2, c}; });
  check('keyboard focus survives each redraw (card stays focused, ▶ stays focused)', foc.a === '2018' && foc.b === '2019' && foc.c === 'next', foc);
  check('a step is announced with its biggest change', /^2015 in front\. Biggest change from 2025: /.test(st1.said), st1.said);
  // the board, through the kit's own tray and buttons
  const bd1 = await p.evaluate(() => { const sec = document.querySelector('#fllayers'), chip = id => sec.querySelector(`.skit-rail .chip[data-id="${id}"]`);
    const x = chip('t_year') && chip('t_year').querySelector('.x, button, [data-x]'); return {hasX: !!x, rails: [...sec.querySelectorAll('.skit-rail')].length}; });
  check('the layered board has six rails (nodes, links, weight, layer, loop, cues)', bd1.rails === 6, bd1);
  const bd2 = await p.evaluate(() => { const V = FLOWS.layers(); V.board.set({nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: [], cues: []});
    const r = {m: FLOWS.layersLast.mode, deck: !!document.querySelector('#fllayers .lx-deck'), note: document.querySelector('#fllayers .fl-lnote').textContent};
    const tray = document.querySelector(`#fllayers .skit-tray .chip[data-id="c_ghost"]`); tray && tray.click();
    r.after = JSON.stringify(FLOWS.layersBoard); r.pop = (document.querySelector('#fllayers .snappop') || {}).textContent || '';
    const fix = document.querySelector('#fllayers .snappop button[data-fix], #fllayers .snappop .fixes button'); fix && fix.click();
    r.fixed = FLOWS.layersLast.mode; r.cues = FLOWS.layersBoard.cues.slice(); return r; });
  check('Sankey without Year: one year, no deck, the note says to snap in Year', bd2.m === 'sankey' && !bd2.deck && /Snap in Year/.test(bd2.note), bd2);
  check('snapping a cue there is refused and leaves the board as it was', (b => JSON.stringify(b.nodes) + JSON.stringify(b.weight) + (b.layer || []).length + (b.cues || []).length + (b.loop || []).length)(JSON.parse(bd2.after)) === '["n_energy"]["w_quads"]000' && /needs layers|Snap in Year/.test(bd2.pop), bd2);
  check('the refusal\'s fix layers the board with the cue on', bd2.fixed === 'layered' && bd2.cues.includes('c_ghost'), bd2);
  // the prompt hook
  const ap = await p.evaluate(() => { const r1 = FLOWS.apply({nodes: {by: 'energy'}, links: {via: 'flow'}, size: 'quads', layers: {by: 'year'}, cues: ['ghost', 'tint']});
    const r2 = FLOWS.apply({nodes: {by: 'energy'}, links: {via: 'flow'}, size: 'quads', cues: ['trend']}), keep = JSON.stringify(FLOWS.layersBoard);
    const r3 = FLOWS.apply({nodes: {by: 'kind'}, links: {via: 'member', seq: 'next'}, size: 'patients', draw: {mark: 'band'}});
    return {r1, r2, keep, r3m: r3.mode, care: JSON.stringify(FLOWS.board.nodes), lr: FLOWS.layersRecipe()}; });
  check('FLOWS.apply(energy recipe) builds the layered board through the board', ap.r1.mode === 'layered' && JSON.stringify(ap.r1.board.cues) === '["c_ghost","c_tint"]', ap.r1);
  check('FLOWS.apply refuses a cue without layers and leaves the board alone', ap.r2.why && ap.keep.includes('c_tint'), ap);
  check('care-flow recipes still go to the care board', ap.r3m === 'sankey' && ap.care === '["n_setting"]' && JSON.stringify(ap.lr.cues) === '["ghost","tint"]', ap);
  // motion and sound: with motion on, grown bands pulse; the game-feel layer hears the biggest movers
  await p.emulateMedia({reducedMotion: 'no-preference'});
  const fx = await p.evaluate(() => new Promise(res => { const log = []; window.FEEL = {play: (name, o) => log.push(name + (o && o.i != null ? o.i : '')), on: () => true};
    FLOWS.apply({nodes: {by: 'energy'}, links: {via: 'flow'}, size: 'quads', layers: {by: 'year'}, cues: ['ghost', 'trend', 'tint']}); const K = FLOWS.layers().K; K.select(2015); log.length = 0; K.select(2016);
    setTimeout(() => { const grew = [...document.querySelectorAll('#fllayers .lx-band.lx-grew')].map(e => e.dataset.key), shrank = [...document.querySelectorAll('#fllayers .lx-band.lx-shrank')].map(e => e.dataset.key); delete window.FEEL; res({log, grew, shrank}); }, 900); }));
  const sync = await p.evaluate(() => new Promise(res => { const K = FLOWS.layers().K; K.select(2015); setTimeout(() => { K.select(2016);   // read mid-glide
    setTimeout(() => res({fy: [...document.querySelectorAll('#fllayers .lx-fy')].map(b => b.textContent), card: document.querySelector('#fllayers .lx-card.on').dataset.year, mark: document.querySelector('#fllayers .lx-yearmark').textContent, say: document.querySelector('#fllayers .lx-say').textContent}), 120); }, 900); }));
  check('mid-glide, the caption, the deck, the watermark and the line all name the new year', sync.fy.every(t => t === '2016') && sync.fy.length >= 2 && sync.card === '2016' && sync.mark === '2016' && /^Since 2015: /.test(sync.say), sync);
  check('stepping 2015 → 2016: solar pulses as grown, coal as shrunk', fx.grew.includes('solar>renew') && fx.shrank.includes('coal>fossil') && !fx.grew.includes('coal>fossil'), fx);
  check('the game-feel layer gets one morph and at most four movers', fx.log[0] === 'morph' && fx.log.length >= 2 && fx.log.length <= 5, fx.log);
  const rp = await p.evaluate(async () => { const before = JSON.stringify(FLOWS.layersBoard); const btn = [...document.querySelectorAll('#fllayers button')].find(x => /Snap it together/.test(x.textContent)); btn.click();
    for (let i = 0; i < 80 && document.querySelector('#fllayers .skit.busy, #fllayers .busy'); i++) await new Promise(r => setTimeout(r, 150)); return {before, after: JSON.stringify(FLOWS.layersBoard), m: FLOWS.layersLast.mode}; });
  check('"Snap it together" replays to exactly the same board', rp.after === rp.before && rp.m === 'layered', rp);
  const ai = await p.evaluate(() => { const h = PLANROUTES.hooks.flows; const a = h('show US energy over time', {}), b = h('sankey of coal and solar in 2025', {}), c = h('energy with ghost years', {}), d = h('show patient flow as a sankey', {});
    return {a: a && a.flows.recipe, b: b && b.flows.recipe, c: c && c.flows.recipe.cues, d: d && d.flows.recipe.nodes.by}; });
  check('the AI box sends energy asks to the layered board (all cues, one year, one cue) and care asks to the care board', ai.a && ai.a.layers && ai.a.cues.length === 3 && ai.b && !ai.b.layers && JSON.stringify(ai.c) === '["ghost"]' && ai.d === 'kind', ai);
  check('no page errors', !errs.length, errs);
  await b.close(); done();
})().catch(e => { console.log('FAIL harness', e.message); failed.push('harness'); done(); });
function done(){ console.log(`${n - failed.length}/${n} checks passed`); process.exit(failed.length ? 1 : 0); }
