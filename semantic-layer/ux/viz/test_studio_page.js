// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Studio's charts in a real browser, on the real draft store: every view either draws or refuses with a reason, no
// "no eligible result" cell is ever drawn as a bar, the belief chart agrees with the kernel, exports carry states,
// keyboard and screen-reader basics work, and network views are laid out by Cytoscape. Needs Playwright (Chromium).
// Run: node test_studio_page.js [path/to/studio.html]   Set AXE_JS=/path/to/axe.min.js to add an axe-core scan.
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 300) : ''); } };

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(PAGE)); await p.waitForFunction(() => window.DViz && typeof renderBuild === 'function');
  const set = (o) => p.evaluate(o => { Object.assign(state, o); state.vz = Object.assign({calc: '', ref: [], target: '', layout: 'color', topN: 0, sort: '', scale: 'shared'}, o.vz || {}); renderBuild(); return {viz: state.viz, refused: (document.querySelector('#vizbox .vrefuse') || {}).textContent || '', svg: !!document.querySelector('#vizbox svg.dv-svg, #vizbox .cyhost, #vizbox .dv-kpis, #vizbox svg')}; }, o);

  // 1. every view, on several questions: it draws, or the picker greys it with a reason; nothing throws
  const QS = [
    {rows: ['payer', 'month'], vals: ['paid', 'mm_any', 'pmpm'], filters: []},
    {rows: ['month'], vals: ['paid'], filters: ['f_mature']},
    {rows: ['plan', 'month'], vals: ['per_1000'], filters: []},
    {rows: ['provider'], vals: ['paid', 'claim_events', 'allowed'], filters: []},
    {rows: ['specialty', 'provider'], vals: ['paid'], filters: []},
    {rows: ['bill_kind'], vals: ['paid'], filters: []},
    {rows: [], vals: ['paid', 'pmpm'], filters: []},
    {rows: ['payer', 'bill_kind', 'month'], vals: ['claim_events'], filters: []},
  ];
  const views = await p.evaluate(() => VIZ_ORDER);
  let drawn = 0, greyed = 0;
  for (const q of QS) {
    const opts = await p.evaluate(q => { Object.assign(state, q); state.viz = 'table'; renderBuild(); return vizOptions(window.__lastQ).map(o => ({id: o[0], ok: o[2], why: o[3]})); }, q);
    for (const o of opts) {
      if (o.id === 'table') continue;
      if (!o.ok) { greyed++; check(`greyed view says why (${o.id}, ${q.rows.join('+')})`, o.why && o.why.length > 8, o); continue; }
      const r = await set(Object.assign({}, q, {viz: o.id}));
      check(`view ${o.id} on ${q.rows.join('+') || 'no dims'} draws`, r.viz === o.id && r.svg && !r.refused, r);
      drawn++;
      // the state witness on the real store: marks for no-result cells are hollow circles (or an empty dashed heat cell), never filled
      const bad = await p.evaluate(() => { const res = window.__lastViz; if (!res || !res.marks) return []; return [...document.querySelectorAll('#vizbox [data-dv]')].filter(el => { const mk = res.marks[+el.dataset.dv]; return mk && mk.lines.some(l => /no eligible result \(not a zero\)/.test(l)) && el.tagName.toLowerCase() === 'rect' && !(el.getAttribute('fill') === '#fff' && el.getAttribute('stroke-dasharray')); }).map(el => el.outerHTML.slice(0, 120)); });
      check(`no "no eligible result" cell is a bar (${o.id}, ${q.rows.join('+')})`, bad.length === 0, bad);
      // views drawn outside the engine leave no-result cells out of the shape and say how many
      const leg = await p.evaluate(() => { const res = window.__lastViz; return res && res.legacy ? {none: res.D.none, said: /no eligible result are left out/.test(document.querySelector('#vizbox').textContent)} : null; });
      if (leg) check(`a ${o.id} view says how many no-result cells it left out (${q.rows.join('+')})`, !leg.none || leg.said, leg);
    }
  }
  check('views were exercised both ways', drawn > 40 && greyed > 20, {drawn, greyed});

  // 2. a real no-result case exists and is drawn as such: per 1,000 by plan and month has months with members but no claims
  await set({rows: ['plan', 'month'], vals: ['per_1000'], filters: [], viz: 'bars'});
  const st = await p.evaluate(() => { const F = window.__lastViz.frame; const c = {}; F.cells.forEach(x => c[x.st.per_1000] = (c[x.st.per_1000] || 0) + 1); return {c, hollow: document.querySelectorAll('#vizbox circle.dv-none').length, table: (() => { state.viz = 'table'; renderBuild(); return document.querySelectorAll('#res .stnone').length; })()}; });
  check('the real store has no-result cells for this question', (st.c.none || 0) > 0, st);
  check('each is a hollow marker in the chart', st.hollow === st.c.none, st);
  check('and the chart and the table agree on how many', st.table === st.c.none, st);

  // 3. belief over time agrees with the kernel's believed()
  await set({rows: ['month'], vals: ['paid'], filters: [], viz: 'belief'});
  const bw = await p.evaluate(() => ({w: beliefWitness(), txt: (document.querySelector('#vizbox .kw') || {}).textContent || '', series: new Set(window.__lastViz.frame.cells.map(c => c.kv.__cut)).size}));
  check('belief: one line per knowledge cutoff', bw.series === 3, bw);
  check('belief: the kernel check passes and says so', bw.w.ok === true && /✓ Kernel check/.test(bw.txt), bw);
  const sums = await p.evaluate(() => { const out = {}; const F = window.__lastViz.frame; for (const c of Object.keys(M.cutoffs)) { out[c] = F.cells.filter(x => x.kv.__cut === c).reduce((a, x) => a + (x.v.paid || 0), 0); } const own = {}; Object.keys(M.cutoffs).forEach(c => own[c] = M.facts.claim_event[c].reduce((a, r) => a + r.paid, 0)); return {out, own}; });
  check('belief: each line sums to that cutoff\'s settled paid', Object.keys(sums.own).every(c => Math.abs(sums.out[c] - sums.own[c]) < 1e-6), sums);

  // 4. calculations and refusals in the page
  let r = await set({rows: ['payer'], vals: ['pmpm'], filters: [], viz: 'bars', vz: {calc: 'pct_total'}});
  check('percent of total of PMPM is refused with the reason', /Percent of total refused for PMPM/.test(r.refused), r);
  r = await set({rows: ['month'], vals: ['paid'], filters: [], viz: 'line', vz: {calc: 'pop'}});
  const imm = await p.evaluate(() => window.__lastViz.frame.cells.filter(c => c.st.paid === 'immature').map(c => c.kv.month));
  check('change vs previous flags comparisons with incomplete months', imm.length >= 1 && !r.refused, imm);
  r = await set({rows: ['payer', 'month'], vals: ['paid'], filters: [], viz: 'line', vz: {ref: ['avg']}});
  check('the average line says it uses complete periods', await p.evaluate(() => /Average \(complete periods\)/.test(document.querySelector('#vizbox').innerHTML)));

  // 5. exports carry states and the receipt
  const ex = await p.evaluate(() => { const res = window.__lastViz; const csv = DViz.csv(res.frame, res.resolved, {receipt: receiptLines().join(' | ')}); const svg = DViz.svgFile(document.querySelector('#vizbox svg.dv-svg').outerHTML, receiptLines()); const doc = new DOMParser().parseFromString(svg, 'image/svg+xml'); return {head: csv.split('\n')[0], partial: /,partial,\d+/.test(csv), receipt: /# Line: Paid amount/.test(csv), svgOK: !doc.querySelector('parsererror'), footer: /Served by/.test(svg)}; });
  check('CSV header has states and held counts', /Paid amount \(settled\) state,Paid amount \(settled\) held chains/.test(ex.head), ex);
  check('CSV has partial cells with their held counts', ex.partial, ex);
  check('CSV ends with the receipt', ex.receipt, ex);
  check('SVG export is well-formed XML with the receipt footer', ex.svgOK && ex.footer, ex);

  // 6. keyboard and screen reader basics
  await p.focus('#vizbox svg.dv-svg'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight');
  const kb = await p.evaluate(() => ({focus: document.querySelectorAll('#vizbox .dv-focus').length, live: (document.querySelector('#vizbox .dv-live') || {}).textContent || '', label: document.querySelector('#vizbox svg.dv-svg').getAttribute('aria-label')}));
  check('arrow keys move a visible focus through the marks', kb.focus === 1, kb);
  check('the focused mark is announced', /Paid amount/.test(kb.live), kb);
  check('the chart has a summary label', /Line of Paid amount \(settled\), by Month, coloured by Payer/.test(kb.label), kb);
  const picker = await p.evaluate(() => ({radios: document.querySelectorAll('#vizbar .vpick [role="radio"]').length, checked: document.querySelectorAll('#vizbar .vpick [aria-checked="true"]').length, tool: document.querySelectorAll('#vizbar .vtool [aria-checked="true"]').length}));
  check('the view picker is a radio group with one checked', picker.radios >= 17 && picker.checked === 1 && picker.tool === 1, picker);

  // 7. network view: Cytoscape lays out the same nodes the GEXF export carries
  await set({rows: ['specialty', 'bill_kind'], vals: ['paid'], filters: [], viz: 'graph'});
  await p.waitForTimeout(400);
  const cy = await p.evaluate(() => { const g = graphOfView(); const gx = DViz.gexf(g); const gm = DViz.graphml(g); const P = new DOMParser(); const a = P.parseFromString(gx, 'application/xml'), b2 = P.parseFromString(gm, 'application/xml');
    return {cyNodes: window.__cy ? window.__cy.nodes().length : -1, cyEdges: window.__cy ? window.__cy.edges().length : -1, nodes: g.nodes.length, edges: g.edges.length, gexfOK: !a.querySelector('parsererror') && a.querySelectorAll('node').length === g.nodes.length, graphmlOK: !b2.querySelector('parsererror') && b2.querySelectorAll('edge').length === g.edges.length, held: g.nodes.filter(n2 => n2.state === 'partial').length}; });
  check('Cytoscape draws every node and edge of the view', cy.cyNodes === cy.nodes && cy.cyEdges === cy.edges && cy.nodes > 10, cy);
  check('GEXF and GraphML parse and carry every node and edge', cy.gexfOK && cy.graphmlOK, cy);
  check('held chains travel to the graph files', cy.held >= 1, cy);

  // 8. a pinned chart keeps its spec (calculation included) and draws in the dashboard
  await set({rows: ['month'], vals: ['paid'], filters: [], viz: 'line', vz: {calc: 'running'}});
  const tile = await p.evaluate(() => { pin('Running paid'); switchTab('dash'); const t = document.querySelector('#tiles .tile:last-child'); return {svg: !!(t && t.querySelector('svg.dv-svg')), running: /running total/.test(t ? t.innerHTML : '')}; });
  check('a pinned chart draws in its tile with its calculation', tile.svg && tile.running, tile);
  await p.evaluate(() => switchTab('build'));

  // 8b. review fixes in the page
  r = await set({rows: ['month'], vals: ['paid'], filters: [], viz: 'kpi', vz: {calc: 'running', topN: 10, ref: ['avg']}});
  const hid = await p.evaluate(() => ({spec: window.__lastViz.spec, calcSel: !!document.querySelector('#vizbox select[data-vz="calc"]')}));
  check('settings the strip hides for a view are not applied to it (KPI with a saved running total)', !hid.spec.calc && !hid.spec.topN && !hid.spec.ref.length && !hid.calcSel, hid);
  r = await set({rows: ['month'], vals: ['paid'], filters: [], viz: 'bars', vz: {topN: 5}});
  const tn = await p.evaluate(() => ({spec: window.__lastViz.spec.topN, ctl: !!document.querySelector('#vizbox select[data-vz="topN"]'), months: window.__lastViz.frame.cells.length}));
  check('bars over months offer no Top N and drop no months', !tn.spec && !tn.ctl && tn.months > 12, tn);
  r = await set({rows: ['payer'], vals: ['paid'], filters: [], viz: 'bars'});
  const clk = await p.evaluate(() => { state.drawer = false; document.body.classList.remove('drawer'); const el = document.querySelector('#vizbox rect[data-dv]'); el.dispatchEvent(new MouseEvent('click', {bubbles: true})); return {drawer: document.body.classList.contains('drawer'), cfd: !!document.querySelector('#vizbox [data-cfd]')}; });
  check('a mouse click on a bar opens the rows behind it', clk.drawer, clk);
  await p.evaluate(() => openDrawer(false));
  const size = await p.evaluate(() => { const s = document.querySelector('#vizbox svg.dv-svg'); return {vb: s.viewBox.baseVal.width, px: s.getBoundingClientRect().width}; });
  check('the chart is drawn at its real width, so type stays at its set size', Math.abs(size.vb - size.px) / size.px < 0.08, size);
  const svgx = await p.evaluate(() => { let got = null; const save = download; download = (n, t) => { got = String(t); }; try { vizExport('svg'); } finally { download = save; } const d = new DOMParser().parseFromString(got || '', 'image/svg+xml'); return {ok: !!got && !d.querySelector('parsererror'), nb: /&nbsp;/.test(got || '')}; });
  check('the SVG download is well-formed XML (no HTML entities)', svgx.ok && !svgx.nb, svgx);
  await set({rows: ['payer', 'month'], vals: ['paid'], filters: [], viz: 'line', vz: {calc: 'ytd'}});
  const ytd = await p.evaluate(() => ({refused: (document.querySelector('#vizbox .vrefuse') || {}).textContent || '', name: window.__lastViz.frame.fields.paid.name}));
  check('year to date draws on the real store', !ytd.refused && /year to date/.test(ytd.name), ytd);
  r = await set({rows: ['payer', 'month'], vals: ['paid'], filters: [], viz: 'line', vz: {calc: 'ytd'}});
  r = await set({rows: ['payer', 'month'], vals: ['paid'], filters: [], viz: 'treemap', vz: {calc: 'running'}});
  check('a treemap of a running total is refused on the real store', /running total/.test(r.refused), r);
  await set({rows: ['payer'], vals: ['paid'], filters: [], viz: 'bars', vz: {labels: true}});
  check('data labels write the values on the bars', await p.evaluate(() => document.querySelectorAll('#vizbox .dv-lbl').length >= 3));
  const ax = await p.evaluate(() => [...document.querySelectorAll('#vizbox .dv-ax')].map(t => t.textContent).filter(t => /\$/.test(t)));
  check('money axes are compact ($1.5M, not $1,500,000)', ax.length && ax.every(t => !/,\d{3}/.test(t)), ax);
  await set({rows: ['month'], vals: ['paid'], filters: [], viz: 'kpi'});
  check('a cost going up is not shown as good', await p.evaluate(() => !document.querySelector('#vizbox .dv-kpi-d.good') || window.__lastViz.frame.fields.paid.lowerIsBetter === true));

  // 8b2. once a view is chosen the gallery folds to one line, so the chart starts higher; a line over categories is refused
  const fold = await p.evaluate(() => { Object.assign(state, {rows: ['payer', 'month'], vals: ['paid'], filters: []}); state.vz = Object.assign({}, state.vz, {tool: 'advanced'}); state.vzGallery = false; state.viz = 'line'; renderBuild(); const h = document.querySelector('#vizbar .vpick').getBoundingClientRect().height; state.vzGallery = true; renderBuild(); const h2 = document.querySelector('#vizbar .vpick').getBoundingClientRect().height; state.vzGallery = false;
    Object.assign(state, {rows: ['plan'], vals: ['paid']}); state.viz = 'table'; renderBuild(); const lo = vizOptions(window.__lastQ).find(o => o[0] === 'line'); return {h, h2, lineOk: lo[2], why: lo[3]}; });
  check('the gallery folds to one line once a view is chosen, and opens again on request', fold.h < 60 && fold.h2 > 90, fold);
  check('a line over Plan (no order) is greyed with the reason', !fold.lineOk && /no order/.test(fold.why), fold);

  // 8c. the target setting
  const tgt = async (tool, q) => p.evaluate(([tool, q]) => { Object.assign(state, q); state.vz = Object.assign({calc: '', ref: ['iqr'], target: '', layout: 'color', topN: 0, sort: '', scale: 'shared', tool}); state.viz = 'table'; renderBuild();
    const o = Object.fromEntries(vizOptions(window.__lastQ).map(x => [x[0], {ok: x[2], why: x[3]}])); state.viz = 'bars'; renderBuild();
    return {o, iqr: !!document.querySelector('#vizbox [data-vzref="iqr"]'), prior: !!document.querySelector('#vizbox [data-vzprior]'), replay: !!document.querySelector('#vizbox [data-vzreplay]'), on: (document.querySelector('#vizbar .vtb.on') || {}).textContent, tags: document.querySelectorAll('#vizbar .vn').length, spec: window.__lastViz.spec}; }, [tool, q]);
  const qBox = {rows: ['specialty'], vals: ['paid'], filters: []}, qNet = {rows: ['specialty', 'bill_kind'], vals: ['paid'], filters: []};
  const pb = await tgt('powerbi', qBox), tb = await tgt('tableau', qBox), av = await tgt('advanced', qBox);
  check('Power BI native greys the box plot with the reason; Tableau native and Advanced offer it', !pb.o.box.ok && /isn't built into Power BI/.test(pb.o.box.why) && tb.o.box.ok && av.o.box.ok, {pb: pb.o.box, tb: tb.o.box});
  check('Power BI native hides the middle-half band, the prior cutoff and the replay, and drops the band from the spec', !pb.iqr && !pb.prior && !pb.replay && !pb.spec.ref.some(r => r.type === 'iqr') && av.iqr && av.replay && av.spec.ref.some(r => r.type === 'iqr'), {pb, av: {iqr: av.iqr, replay: av.replay}});
  check('Tableau native keeps the middle-half band (Tableau has reference bands)', tb.iqr && tb.spec.ref.some(r => r.type === 'iqr'));
  check('the selector shows the target, and each card says what each tool does', pb.on === 'Power BI native' && pb.tags > 20);
  const nt = await tgt('tableau', qNet);
  check('native modes grey the network and Sankey (drawn, extension) with reasons', !nt.o.graph.ok && /isn't built into Tableau/.test(nt.o.graph.why) && !nt.o.sankey.ok && /extension/.test(nt.o.sankey.why), nt.o);
  await p.evaluate(() => { state.vz.tool = 'advanced'; renderBuild(); });

  // 9. optional: axe-core on the chart area
  if (process.env.AXE_JS && fs.existsSync(process.env.AXE_JS)) {
    await set({rows: ['payer', 'month'], vals: ['paid'], filters: [], viz: 'bars'});
    await p.addScriptTag({path: process.env.AXE_JS});
    const ax = await p.evaluate(async () => { const r = await axe.run(document.querySelector('#vizbox'), {runOnly: ['wcag2a', 'wcag2aa']}); return r.violations.map(v => v.id + ':' + v.nodes.length); });
    check('axe-core finds no WCAG A/AA violations in the chart area', ax.length === 0, ax);
  }
  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n} checks, ${failed.length} failed`);
  process.exit(failed.length || !n ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
