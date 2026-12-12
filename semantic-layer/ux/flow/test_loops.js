// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Energy flow with loops (loops.js, the plant pieces in layers.js, the plant board in layers_tab.js), first in node and
// then in the built studio.html. Every check has a known-bad case it must reject:
//  - the figures balance: every step and the steam network take in what they send out, within the published rounding
//    (known-bad: drop the heat the steam network sends to drying);
//  - one scale: every band's width over its MJ is the same constant;
//  - with loops, the steam network is one node and three flows go back under the line; the lanes never cross (known-bad:
//    two lanes' depths swapped); without loops, the hub is two copies and no band runs leftward (known-bad: the loop
//    layout does);
//  - the grammar: plant → network → Sankey → Sankey with loops; swapping nodes swaps the weight and the cues; a piece of
//    the other node set is refused with a fix that swaps; recipes round-trip and refuse what can't be drawn;
//  - in Studio: the preset, the pill, unrolling, the balance cue, the prompt hook, keyboard steps, the sound hook.
// Run: node test_loops.js [path/to/studio.html] [path/to/loops.js] [path/to/layers.js]
'use strict';
const fs = require('fs'), path = require('path');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const uiCore = fs.readFileSync(path.join(__dirname, '..', 'pagekit', 'ui_core.js'), 'utf8');
const load = f => { const m = {exports: {}}; new Function('module', 'globalThis', uiCore + '\n' + fs.readFileSync(f, 'utf8'))(m, {}); return m.exports; };
const LPJ = process.argv[3] || path.join(__dirname, 'loops.js'), LJ = process.argv[4] || path.join(__dirname, 'layers.js');
const LP = load(LPJ), L = load(LJ);
const D = require(path.join(__dirname, 'energy', 'wood_to_gas.json'));
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond){ failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };
const safe = f => { try { return f(); } catch (e) { return {error: e.message}; } };
const near = (a, b, e) => Math.abs(a - b) <= (e == null ? 1e-9 : e);
const ROUND = .0151;

// ---------------------------------------------------------------- the figures balance
const M = LP.model(D), bal = LP.balance(M);
check('every step and the steam network balance within the published rounding', bal.length === 5 && bal.every(b => Math.abs(b.gap) <= ROUND), bal);
const D2 = Object.assign({}, D, {links: D.links.filter(l => !(l.from === 'steam' && l.to === 'dry' && l.carrier === 'heat'))});
check('known-bad: without the heat sent back to drying, drying and the steam network fail', LP.balance(LP.model(D2)).filter(b => Math.abs(b.gap) > ROUND).map(b => b.id).sort().join() === 'dry,steam');
const M2 = LP.model(D2), svg2 = LP.stageSVG(M2, LP.layout(M2, 1100, 500), {balance: true});
check('the balance cue marks a step that does not balance with ✗', /in 1\.01 = out 1\.18 ✗/.test(svg2) && /in 1\.18 = out 1\.18 ✓/.test(LP.stageSVG(M, LP.layout(M, 1100, 500), {balance: true})), (svg2.match(/class="lp-bal[^>]*>[^<]*/g) || []).slice(0, 2));
const st = LP.story(M);
check('the story: 1 MJ of wood, 0.71 MJ of gas (71%), 0.39 recovered, 0.28 sent back, 0.18 lost', near(st.src, 1) && near(st.prod, .71) && near(st.hubIn, .39, 1e-9) && near(st.backIn, .28, 1e-9) && near(st.lost, .18, 1e-9) && /^71% of the wood/.test(st.text), st);

// ---------------------------------------------------------------- layout: one scale, loops, lanes
const P = LP.layout(M, 1100, 500);
check('one scale: every band\'s width / MJ is the same', P.bands.filter(b => b.w * P.k >= 3).every(b => near(b.sw / b.w, P.k, 1e-9)) && P.bands.length === 16, P.k);
check('with loops the steam network is one node, and three flows go back under the line', M.nodes.filter(x => x.base === 'steam').length === 1 && P.bands.filter(b => b.back).map(b => b.to).sort().join() === 'dry,dry,gasify', P.bands.filter(b => b.back).map(b => b.key));
const segs = b => b.pts.slice(1).map((q, i) => [b.pts[i], q]);
function crossings(bands){
  const S = []; bands.forEach(b => segs(b).forEach(s => S.push({b: b.key, s})));
  let c = 0;
  for (let i = 0; i < S.length; i++) for (let j = i + 1; j < S.length; j++){
    if (S[i].b === S[j].b) continue;
    const [a, b] = [S[i].s, S[j].s], ha = a[0][1] === a[1][1], hb = b[0][1] === b[1][1];
    if (ha === hb) continue;
    const H = ha ? a : b, V = ha ? b : a, x = V[0][0], y = H[0][1];
    const inH = x > Math.min(H[0][0], H[1][0]) + .5 && x < Math.max(H[0][0], H[1][0]) - .5, inV = y > Math.min(V[0][1], V[1][1]) + .5 && y < Math.max(V[0][1], V[1][1]) - .5;
    if (inH && inV) c++;
  }
  return c;
}
const lanes = P.bands.filter(b => b.lane);
check('the steam network\'s lanes never cross each other', lanes.length === 6 && crossings(lanes) === 0, crossings(lanes));
const bad = JSON.parse(JSON.stringify(lanes)), A = bad.find(b => b.to === 'gasify'), B = bad.find(b => b.to === 'dry' && b.carrier === 'heat');
const ya = A.pts[1][1], yb = B.pts[1][1]; [A, B].forEach(b => b.pts.forEach(p => { if (p[1] === ya && b === A) p[1] = yb; else if (p[1] === yb && b === B) p[1] = ya; }));
check('known-bad: two lanes\' depths swapped cross', crossings(bad) > 0);
const outsFit = M.nodes.filter(x => x.kind === 'step').every(x => P.bands.filter(b => b.a === x.id).every(b => b.pts[0][1] - b.sw / 2 >= P.G[x.id].y - .01 && b.pts[0][1] + b.sw / 2 <= P.G[x.id].y + P.G[x.id].h + .01));
check('every band leaves inside its step', outsFit);
const U = safe(() => LP.model(D, {loops: false})), PU = safe(() => LP.layout(U, 1100, 500)) || {};
const leftward = bs => bs.filter(b => segs(b).some(([p, q]) => q[0] < p[0] - .01)).length;
check('without loops the hub is two copies (collects 0.39, supplies 0.395) and no band runs leftward', !!safe(() => near(U.node('steam@in').in, .39) && near(U.node('steam@out').out, .395) && !U.node('steam') && leftward(PU.bands) === 0) === true, U && U.error);
check('known-bad: the loop layout has leftward runs', leftward(P.bands) >= 3);

// ---------------------------------------------------------------- the grammar
const B0 = {};
const walk = [['nodes', 'n_plant'], ['links', 'l_flow'], ['weight', 'w_mj'], ['loop', 'r_loop']].map(([r, id]) => { B0[r] = [id]; return L.mode(B0); });
check('each snap walks the plant: nodes → network → Sankey → Sankey with loops', walk.join() === 'nodes,network,sankey,loop', walk);
check('Loops back on US energy is not a loop mode', L.mode({nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], loop: ['r_loop']}) === 'sankey');
const sw = {nodes: ['n_plant'], links: ['l_flow'], weight: ['w_quads'], layer: ['t_year'], loop: [], cues: ['c_ghost', 'c_tint']}; L.after(sw);
check('swapping to the plant swaps Quads for MJ and takes Year and its cues off', JSON.stringify(sw.weight) === '["w_mj"]' && !sw.layer.length && !sw.cues.length, sw);
const sw2 = {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_mj'], layer: [], loop: ['r_loop'], cues: ['c_flow', 'c_balance']}; L.after(sw2);
check('swapping to US energy swaps MJ for Quads and takes the loop and the plant cues off', JSON.stringify(sw2.weight) === '["w_quads"]' && !sw2.loop.length && !sw2.cues.length, sw2);
const pl = {nodes: ['n_plant'], links: ['l_flow'], weight: ['w_mj'], layer: [], loop: ['r_loop'], cues: []};
const f1 = L.fit('t_year', 'layer', pl), s1 = JSON.parse(JSON.stringify(pl)); safe(() => { f1.fixes[0].apply(s1); L.after(s1); });
check('Year on the plant is refused (one design point); the fix swaps to US energy, layered', !f1.ok && /no years/.test(f1.plain) && L.mode(s1) === 'layered', [f1.plain, s1]);
const en = {nodes: ['n_energy'], links: ['l_flow'], weight: ['w_quads'], layer: ['t_year'], loop: [], cues: []};
const f2 = L.fit('r_loop', 'loop', en), s2 = JSON.parse(JSON.stringify(en)); safe(() => { f2.fixes[0].apply(s2); L.after(s2); });
check('Loops back on US energy is refused (nothing goes back); the fix swaps to the plant with loops', !f2.ok && /no flow goes back/.test(f2.plain) && L.mode(s2) === 'loop', [f2.plain, s2]);
check('known-bad: Loops back fits the plant\'s Sankey', L.fit('r_loop', 'loop', Object.assign({}, pl, {loop: []})).ok);
const f3 = L.fit('c_balance', 'cues', {nodes: ['n_plant'], links: [], weight: [], layer: [], loop: [], cues: []}), s3 = {nodes: ['n_plant'], links: [], weight: [], layer: [], loop: [], cues: []}; safe(() => f3.fixes[0].apply(s3));
check('Balance check without bands is refused; its fix adds the bands and the cue', !f3.ok && L.mode(s3) === 'sankey' && s3.cues.includes('c_balance'), s3);
const full = {nodes: {by: 'plant'}, links: {via: 'flow'}, size: 'MJ', loops: true, cues: ['flow', 'balance']}, rb = L.fromRecipe(full);
check('plant recipe → board → recipe round trip', rb.board && JSON.stringify(L.toRecipe(rb.board)) === JSON.stringify({nodes: {by: 'plant'}, links: {via: 'flow'}, place: {layout: 'columns'}, draw: {mark: 'band'}, size: 'MJ', loops: true, cues: ['flow', 'balance']}), L.toRecipe(rb.board));
check('plant recipe refusals carry a fix', safe(() => L.fromRecipe({nodes: {by: 'plant'}, links: {via: 'flow'}, layers: {by: 'year'}}).fix.value === 'energy' && L.fromRecipe({nodes: {by: 'energy'}, links: {via: 'flow'}, loops: true}).fix.value === 'plant' && L.fromRecipe({nodes: {by: 'plant'}, links: {via: 'flow'}, size: 'quads'}).fix.value === 'MJ' && L.fromRecipe({nodes: {by: 'plant'}, links: {via: 'flow'}, size: 'MJ', cues: ['ghost']}).fix.path === 'cues') === true);

// ---------------------------------------------------------------- portable like FlowLayers
const code = fs.readFileSync(LPJ, 'utf8').replace(/\/\/.*$/gm, '');
check('loops.js assigns no innerHTML, uses no `arguments`, reads no Studio global', !/\.innerHTML\s*=|outerHTML\s*=|insertAdjacentHTML|document\.write/.test(code) && !/\barguments\b/.test(code) && !/\b(state|atomSet|DASH|FLOWS|factRows|switchTab|renderAll)\b/.test(code));

// ---------------------------------------------------------------- in Studio
let chromium; try { ({chromium} = require('playwright')); } catch (e) { chromium = null; }
(async () => {
  if (!chromium){ console.log('SKIP browser checks: Playwright is not installed'); return done(); }
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1500, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.emulateMedia({reducedMotion: 'reduce'});
  await p.goto('file://' + path.resolve(PAGE) + '#layers'); await p.waitForFunction(() => window.FLOWS && FLOWS.layersLast && document.querySelector('#fllayers .lx-svg'));
  const s0 = await p.evaluate(async () => { window.__feel = []; window.FEEL = Object.assign(window.FEEL || {}, {play: (k, o) => window.__feel.push(k)});
    document.querySelector('#fllayers [data-lpre="plant"]').click(); document.querySelector('#fllayers').scrollIntoView(); await new Promise(r => setTimeout(r, 400));
    const sec = document.querySelector('#fllayers'), svg = sec.querySelector('.fl-pstage .lp-svg');
    return {m: FLOWS.layersLast.mode, src: FLOWS.layersLast.source, ls: sec.querySelector('.fl-lstage').hidden, ps: sec.querySelector('.fl-pstage').hidden, loops: svg && svg.classList.contains('loops'),
      bands: svg ? svg.querySelectorAll('.lp-band').length : 0, back: svg ? svg.querySelectorAll('.lp-band.back').length : 0, pill: document.querySelector('.draft').textContent, bal: svg ? [...svg.querySelectorAll('.lp-bal')].map(t => t.textContent) : [], dash: svg ? svg.querySelectorAll('.lp-dash').length : 0,
      say: (sec.querySelector('.fl-pstage .lx-say') || {}).textContent, note: sec.querySelector('.fl-lnote').textContent}; });
  check('the plant preset draws the Sankey with loops: 16 bands, 3 going back, the layered stage hidden', s0.m === 'loop' && s0.src === 'plant' && s0.ls && !s0.ps && s0.loops && s0.bands === 16 && s0.back === 3, s0);
  check('the header pill names the published source on the plant board', s0.pill === 'Published figures · PSI/EPFL', s0.pill);
  check('the balance cue: five ✓ lines, drying in 1.18 = out 1.18', s0.bal.length === 5 && s0.bal.every(t => /✓$/.test(t)) && s0.bal.includes('in 1.18 = out 1.18 ✓'), s0.bal);
  check('the plant says what happens to the wood, and the note explains the loop', /^71% of the wood/.test(s0.say || '') && /Loops back = the steam network drawn once/.test(s0.note), [s0.say, s0.note]);
  const same = await p.evaluate(() => { const V = FLOWS.layers().P, svg = document.querySelector('#fllayers .lp-svg'), want = FlowLoops.stageSVG(V.M, V.P, V.cues, {mark: 'band'});
    const d = s => [...s.matchAll(/class="lp-band[^"]*" d="([^"]+)"/g)].map(m => m[1]).join('|'); return d(svg.outerHTML) === d(want) && d(want).length > 100; });
  check('Studio draws the bands FlowLoops computes', same);
  const un = await p.evaluate(() => { const V = FLOWS.layers(), b = JSON.parse(JSON.stringify(FLOWS.layersBoard)); b.loop = []; V.board.set(b);
    const svg = document.querySelector('#fllayers .lp-svg'), labs = [...svg.querySelectorAll('.lp-lab')].map(t => t.textContent);
    const r = {m: FLOWS.layersLast.mode, unrolled: svg.classList.contains('unrolled'), collects: labs.some(t => /Steam network \(collects\)/.test(t)), supplies: labs.some(t => /Steam network \(supplies\)/.test(t)), back: svg.querySelectorAll('.lp-band.back').length, note: document.querySelector('#fllayers .fl-lnote').textContent};
    b.cues = ['c_flow']; V.board.set(b); r.bal = document.querySelectorAll('#fllayers .lp-bal').length; return r; });
  check('taking Loops back off unrolls it: the steam network twice, nothing goes back, and the note says why', un.m === 'sankey' && un.unrolled && un.collects && un.supplies && un.back === 0 && /shows twice/.test(un.note), un);
  check('taking Balance check off takes the ✓ lines off', un.bal === 0, un.bal);
  const ap = await p.evaluate(() => { const r1 = FLOWS.apply({nodes: {by: 'plant'}, links: {via: 'flow'}, size: 'MJ', loops: true, cues: ['flow', 'balance']}), m1 = FLOWS.layersLast.mode, c1 = FLOWS.layersBoard.cues.slice();
    const r2 = FLOWS.apply({nodes: {by: 'plant'}, links: {via: 'flow'}, layers: {by: 'year'}}); return {m1, c1, r1: r1.mode, r2}; });
  check('the prompt hook builds the plant board through the board, and refuses years with a fix', ap.m1 === 'loop' && ap.r1 === 'loop' && ap.c1.length === 2 && ap.r2 && ap.r2.fix && ap.r2.fix.value === 'energy', ap);
  const kb = await p.evaluate(async () => { window.__feel.length = 0; const g = document.querySelector('#fllayers .lp-node[data-node="dry"]'); g.focus(); await new Promise(r => setTimeout(r, 60));
    const lit = document.querySelectorAll('#fllayers .lp-band.on').length, said = FLOWS.layers().P.said;
    g.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})); await new Promise(r => setTimeout(r, 60));
    return {lit, said, next: document.activeElement.dataset.node, feel: window.__feel.slice(), dim: !!document.querySelector('#fllayers .lp-wrap.lp-lit')}; });
  check('focusing Drying lights its five bands and reads its balance', kb.lit === 5 && kb.dim && /^Drying: in 1\.18 MJ, out 1\.18 MJ/.test(kb.said), kb);
  check('→ moves to Gasification; each step sounds a note through the game-feel layer', kb.next === 'gasify' && kb.feel.filter(k => k === 'note').length >= 2, kb);
  const fr = await p.evaluate(() => { const g = document.querySelector('#fllayers .lp-node[data-node="methan"]'); g.focus(); const V = FLOWS.layers().P; V.set({loops: V.loops, mark: 'band', cues: V.cues, grow: true});
    return {node: document.activeElement && document.activeElement.dataset && document.activeElement.dataset.node, lit: document.querySelectorAll('#fllayers .lp-band.on').length}; });
  check('keyboard focus survives a redraw (the step stays focused and lit)', fr.node === 'methan' && fr.lit === 4, fr);
  const rm = await p.evaluate(() => { const d = document.querySelector('#fllayers .lp-dash'); return d ? getComputedStyle(d).display : 'none'; });
  check('under less motion the moving dashes are off', rm === 'none', rm);
  const back = await p.evaluate(() => { document.querySelector('#fllayers [data-lpre="energy"]').click(); const sec = document.querySelector('#fllayers'); return {m: FLOWS.layersLast.mode, ls: sec.querySelector('.fl-lstage').hidden, ps: sec.querySelector('.fl-pstage').hidden, pill: document.querySelector('.draft').textContent}; });
  check('the energy preset brings the layered years back, and the pill with them', back.m === 'layered' && !back.ls && back.ps && back.pill === 'Real data · US EIA', back);
  const ai = await p.evaluate(() => { const h = PLANROUTES.hooks.flows, r = q => { const x = h(q, {}); return x && x.flows ? x.flows.recipe : null; };
    return {a: r('energy flow with a loop'), b: r('steam network heat recovery sankey without loops'), c: r('show US energy over time'), d: r('patient flow with loops back to the ER')}; });
  check('the AI box sends loop and process energy asks to the plant (loops unless asked not to), energy over time to the years, care to care', ai.a && ai.a.nodes.by === 'plant' && ai.a.loops === true && ai.b && ai.b.nodes.by === 'plant' && !ai.b.loops && ai.c && ai.c.nodes.by === 'sectors' && ai.c.layers && !(ai.d && ai.d.nodes.by === 'plant'), ai);
  check('no page errors', !errs.length, errs);
  await b.close(); done();
})().catch(e => { console.log('FAIL harness', e.message); failed.push('harness'); done(); });
function done(){ console.log(`${n - failed.length}/${n} checks passed`); process.exit(failed.length ? 1 : 0); }
