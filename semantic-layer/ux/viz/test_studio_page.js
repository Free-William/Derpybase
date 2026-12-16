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
  await p.goto('file://' + path.resolve(PAGE) + '#build'); await p.waitForFunction(() => window.DViz && typeof renderBuild === 'function');
  const set = (o) => p.evaluate(o => { Object.assign(state, o); state.vz = Object.assign({calc: '', ref: [], target: '', layout: 'color', topN: 0, sort: '', scale: 'shared'}, o.vz || {}); renderBuild(); return {viz: state.viz, refused: (document.querySelector('#vizbox .vrefuse') || {}).textContent || '', svg: !!document.querySelector('#vizbox svg.dv-svg, #vizbox .cyhost, #vizbox .dv-kpis, #vizbox svg, #vizbox table[role="grid"]')}; }, o);

  // Exercise both write paths with an aggregate beside a single editable member.
  const edits = await p.evaluate(() => {
    const F = DViz.fromTall(['A', 'A', 'B'].map((value, entity) => ({entity, attr: 's', value})),
      {dims: ['s'], measure: {id: 'v'}});
    const r = DViz.render(F, {mark: 'bar', x: 's', y: ['v']}, {});
    const host = document.body.appendChild(document.createElement('div')), events = [];
    host.innerHTML = r.html;
    DViz.editable(host, r, {step: 1, max: 10, onLive: e => events.push('live ' + e.kv.s),
      onCommit: e => events.push('commit ' + e.kv.s)});
    for (const t of host.querySelectorAll('[data-dv]')) {
      t.classList.add('dv-focus');
      t.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowUp', shiftKey: true, bubbles: true}));
      t.classList.remove('dv-focus');
      for (const [type, y] of [['pointerdown', 50], ['pointermove', 230], ['pointerup', 230]])
        t.dispatchEvent(new PointerEvent(type, {clientY: y, bubbles: true, pointerId: 3}));
    }
    host.remove();
    return events;
  });
  check('keyboard and drag both skip aggregate A and edit only B', edits.join() === 'live B,commit B,live B,commit B', edits);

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
    {rows: ['zip3'], vals: ['mm_any'], filters: []},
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

  // 2. zero versus no eligible result, in the real store (CUT-FINAL, per 1,000 by plan and month): a month with members
  // but no claims is a real 0 (the denominator exists), a filled mark at zero; only a cell with no denominator (claims
  // with no coverage on the anchor date) is "no eligible result", a hollow marker. A month with no fact at all has no cell.
  const st = await p.evaluate(() => { const save = state.cutoff; state.cutoff = 'CUT-FINAL';
    try { Object.assign(state, {rows: ['plan', 'month'], vals: ['per_1000'], filters: [], keyset: [], viz: 'bars'}); renderBuild();
      const F = window.__lastViz.frame, Q = window.__lastQ; const c = {}; F.cells.forEach(x => c[x.st.per_1000] = (c[x.st.per_1000] || 0) + 1);
      const den = st => F.cells.filter(x => x.st.per_1000 === st).map(x => (x.parts.per_1000 || [])[1]);
      const hollow = document.querySelectorAll('#vizbox circle.dv-none').length;
      state.viz = 'table'; renderBuild();
      return {c, hollow, table: document.querySelectorAll('#res .stnone').length, zeroTbl: [...document.querySelectorAll('#res td.n .st0')].length,
        zeroDen: den('zero'), noneDen: den('none'), zeroNum: F.cells.filter(x => x.st.per_1000 === 'zero').map(x => x.parts.per_1000[0])}; }
    finally { state.cutoff = save; } });
  check('the real store has months with members but no claims, and they are a real 0 with a denominator', (st.c.zero || 0) > 3 && st.zeroDen.every(d => d > 0) && st.zeroNum.every(n => n == null), st);
  check('known-bad: the no-result cell is the one with no denominator (claims with no coverage on the anchor date)', st.c.none === 1 && st.noneDen.every(d => d == null), st);
  check('each no-result cell is a hollow marker in the chart, and a zero is not', st.hollow === st.c.none, st);
  check('and the table agrees: "no eligible result" only there, "confirmed 0" on every zero', st.table === st.c.none && st.zeroTbl === st.c.zero, st);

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
  check('the view picker is a radio group with one checked', picker.radios >= 19 && picker.checked === 1 && picker.tool === 1, picker);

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
  await p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))); // openDrawer redraws Build on the next frame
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

  // 8d. crosstab: totals by meaning on the real store, a keyboard grid, header sort
  await set({rows: ['payer', 'month'], vals: ['paid', 'mm_any', 'pmpm'], filters: [], viz: 'crosstab', vz: {heat: '1'}});
  const xt = await p.evaluate(() => { const res = window.__lastViz, X = res.xt, Q = window.__lastQ, gc = X.colE.find(c => c.kind === 'grand'), g = m => X.get(X.grand, gc, m);
    const own = Q.sums.paid.__tot / Q.sums.mm_any.__tot; const cells = res.frame.cells.filter(c => DViz.hasVal(c.st.pmpm)).map(c => c.v.pmpm);
    return {grid: !!document.querySelector('#vizbox table[role="grid"]'), pmpm: g('pmpm').v, own, sum: cells.reduce((a, b) => a + b, 0), mean: cells.reduce((a, b) => a + b, 0) / cells.length, paid: g('paid').v, paidOwn: Q.sums.paid.__tot, paidSt: g('paid').st, none: document.querySelectorAll('#vizbox td.st-none .dv-xn').length, noneCells: res.frame.cells.filter(c => c.st.pmpm === 'none' || c.st.paid === 'none').length, badges: document.querySelectorAll('#vizbox td.st-partial svg.dv-xb').length, tabs: document.querySelectorAll('#vizbox table [tabindex="0"]').length}; });
  check('crosstab draws as an ARIA grid with one tab stop', xt.grid && xt.tabs === 1, xt);
  check('crosstab: the PMPM grand total is total paid / total member months, not a sum or mean of cells', Math.abs(xt.pmpm - xt.own) < 1e-6 && Math.abs(xt.pmpm - xt.sum) > 1 && Math.abs(xt.pmpm - xt.mean) > 1e-3, xt);
  check('crosstab: the paid grand total is the store\'s settled total, partial because chains are held', Math.abs(xt.paid - xt.paidOwn) < 1e-6 && xt.paidSt === 'partial', xt);
  check('crosstab: no-result cells are written as such and partial cells carry the badge', xt.none >= 1 && xt.badges >= 1, xt);
  // 8d'. the CSV says what the screen says: dollars to the cent with the unit in the header, payer names, spoken parts in words
  const xc = await p.evaluate(() => { const res = window.__lastViz, csv = DViz.csv(res.frame, res.resolved, {}), L = csv.split('\n'), cols = L[0].match(/("[^"]*"|[^,]+)/g), row = L.find(l => /^Bluebonnet Mutual,BB,2024-01,/.test(l)).split(',');
    const at = re => row[cols.findIndex(c => re.test(c))], td = [...document.querySelectorAll('#vizbox td[aria-label]')].find(t => /^2024-01 · Bluebonnet Mutual\. PMPM/.test(t.getAttribute('aria-label'))), tp = [...document.querySelectorAll('#vizbox td[aria-label]')].find(t => /^2024-01 · Bluebonnet Mutual\. Paid/.test(t.getAttribute('aria-label')));
    return {head: L[0], pmpm: at(/^"PMPM.*, USD per member month"$/), paid: at(/^"Paid amount \(settled\), USD"$/), num: at(/numerator/), den: at(/denominator/), screen: td.textContent.replace(/[^\d.]/g, ''), screenPaid: tp.textContent.replace(/[^\d.]/g, ''), aria: td.getAttribute('aria-label')}; });
  check('CSV: the PMPM equals the on-screen PMPM to the cent (known-bad: 100 times too big)', xc.pmpm === xc.screen && +xc.pmpm !== 100 * +xc.screen && /^\d+\.\d\d$/.test(xc.pmpm), xc);
  check('CSV: paid is in dollars with cents, rounding to what the screen shows, and the parts divide to the PMPM', Math.round(+xc.paid) === +xc.screenPaid && xc.num === xc.paid && Math.abs(+xc.num / +xc.den - +xc.pmpm) < .005, xc);
  check('CSV: the payer is its name with the code beside it, and the header carries units', /^Payer,Payer code,Month,"Paid amount \(settled\), USD"/.test(xc.head), xc.head);
  check('a PMPM cell speaks its numerator and denominator in words and display units', /= Paid amount \(settled\) \$[\d,]+ ÷ Member months \(any day\) [\d,]+, each summed first/.test(xc.aria) && !/\$[\d,]+\d{4,} ÷/.test(xc.aria), xc.aria);
  await p.focus('#vizbox table[role="grid"] [tabindex="0"]'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowDown');
  const xk = await p.evaluate(() => ({active: document.activeElement && document.activeElement.getAttribute('role'), live: (document.querySelector('#vizbox .dv-live') || {}).textContent || '', tabs: document.querySelectorAll('#vizbox table [tabindex="0"]').length}));
  check('crosstab: arrow keys move the focus by cell and announce it', xk.active === 'gridcell' && xk.tabs === 1 && /Member months|Paid|PMPM/.test(xk.live), xk);
  const xs = await p.evaluate(() => { const first = () => document.querySelector('#vizbox tbody tr').dataset.xr; const before = [...document.querySelectorAll('#vizbox tbody tr')].map(r => r.dataset.xr).join(); const th = [...document.querySelectorAll('#vizbox th[data-xs]')].find(t => /Paid/.test(t.textContent) && t.dataset.xs.startsWith('cG')); th.click(); const after = [...document.querySelectorAll('#vizbox tbody tr')].map(r => r.dataset.xr); return {changed: before !== after.join(), last: after[after.length - 1], sort: th.getAttribute('aria-sort'), saved: state.vz.xtSort}; });
  check('crosstab: clicking a header sorts the rows, keeps the total last, and says so', xs.changed && xs.last === 'rG' && xs.sort === 'descending' && xs.saved && xs.saved.dir === 'desc', xs);

  // 8e. map: ZIP3 is restricted, so small areas are suppressed and shown as such; a non-geographic dimension is refused
  r = await set({rows: ['zip3'], vals: ['mm_any'], filters: [], viz: 'map'});
  const mp = await p.evaluate(() => { const res = window.__lastViz, F = res.frame; return {svg: !!document.querySelector('#vizbox svg.dv-svg'), sup: F.cells.filter(c => c.st.mm_any === 'suppressed').length, small: F.cells.filter(c => c.st.mm_any !== 'suppressed' && c.pop != null && c.pop < 11 && DViz.hasVal(c.st.mm_any)).length, k: F.suppression && F.suppression.k, drill: res.marks.filter(m => m.k != null).length, label: /fewer than 11 members/.test(document.querySelector('#vizbox').textContent), side: document.querySelector('#vizbox').textContent.replace(/\s+/g, ' ').match(/All areas.{0,40}/)?.[0] || '', tbl: (() => { state.viz = 'table'; renderBuild(); const t = [...document.querySelectorAll('#res td')].some(td => td.textContent === '•••'), tot = (document.querySelector('#res tr.tot td.n') || {}).textContent; state.viz = 'map'; renderBuild(); return {masked: t, tot}; })()}; });
  check('map: draws ZIP3 tiles, suppresses every area under 11 members and says so', !r.refused && mp.svg && mp.sup >= 1 && mp.small === 0 && mp.k === 11 && mp.label, mp);
  check('map: no area of a restricted dimension can be drilled to its member rows', mp.drill === 0, mp);
  check('map: the plain table names the areas as the map and the crosstab do (one rule), and withholds its total like the map', !mp.tbl.masked && mp.tbl.tot === 'withheld' && /All areas\s*withheld/.test(mp.side), mp);
  const geoNo = await p.evaluate(() => { Object.assign(state, {rows: ['payer'], vals: ['mm_any'], filters: []}); state.viz = 'table'; renderBuild(); const o = vizOptions(window.__lastQ).find(x => x[0] === 'map'); Object.assign(state, {rows: ['zip3'], vals: ['mm_any']}); renderBuild(); const b = vizOptions(window.__lastQ).find(x => x[0] === 'bars'); return {ok: o[2], why: o[3], barsOk: b[2], barsWhy: b[3]}; });
  check('map: a non-geographic dimension is greyed with the reason', !geoNo.ok && /not a geographic dimension/.test(geoNo.why), geoNo);
  check('ZIP3 keeps every other chart refused, and says which views read it', !geoNo.barsOk && /restricted/.test(geoNo.barsWhy) && /Map read it/.test(geoNo.barsWhy), geoNo);
  const tiles2 = await p.evaluate(() => { state.dash = []; Object.assign(state, {rows: ['payer', 'month'], vals: ['paid', 'pmpm'], filters: [], viz: 'crosstab'}); renderBuild(); pin('xt'); Object.assign(state, {rows: ['zip3'], vals: ['mm_any'], filters: [], viz: 'map'}); renderBuild(); pin('map'); switchTab('dash'); const t = [...document.querySelectorAll('#tiles .tile')]; const out = {xt: !!(t[0] && t[0].querySelector('table[role="grid"]')), map: !!(t[1] && t[1].querySelector('svg.dv-svg polygon.dv-tile'))}; switchTab('build'); return out; });
  check('both new views draw as dashboard tiles', tiles2.xt && tiles2.map, tiles2);

  // 10. the AI box: every content word is used or named, never silently dropped; the step log says what is drawn
  const ai = await p.evaluate(() => {
    const words = q => q.toLowerCase().replace(/[“”"?!.;:(),]/g, ' ').split(/\s+/).filter(w => w && !AG_STOP.has(w));
    const missing = (q, steps) => { const txt = steps.map(s => s.say || '').join(' ').toLowerCase(); return words(q).filter(w => !txt.includes(w)); };
    const run = q => { const pl = agentPlan(q), st = agentSteps(pl); return {pl, st, missing: missing(q, st)}; };
    const a = run('PMPM by payer for Medicare Advantage in 2024'), t = run('top 5 providers by allowed amount in 2024'), e = run('expensive claims by specialty for medicaid in 2023');
    const slicer = r => (r.pl.after || []).find(x => x.op === 'set_slicer' && x.dim === 'year') || null;
    const bad = missing('PMPM by payer for Medicare Advantage in 2024', a.st.filter(x => x.op !== 'set_slicer'));
    const pm = agentSteps(agentPlan('PMPM by payer and month')).find(x => x.op === 'set_viz'), pd = agentSteps(agentPlan('paid by payer and month')).find(x => x.op === 'set_viz');
    const net = agentPlan('cost and care network across both layers'), sk = agentPlan('cost by category sankey over time');
    return {aMiss: a.missing, tMiss: t.missing, eMiss: e.missing, aF: a.pl.tiles[0].filtersExtra, aS: slicer(a), tN: t.pl.tiles[0].topN, tS: slicer(t), eS: slicer(e), eNotes: e.pl.preface, bad,
      pm: pm.say, pd: pd.say, net: net.tiles.map(x => x.title), sk: sk.tiles.map(x => x.special + ':' + x.viz)};
  });
  check('AI box: "PMPM by payer for Medicare Advantage in 2024" uses or names every content word', ai.aMiss.length === 0, ai.aMiss);
  check('AI box: Medicare Advantage applies the predefined "Medicare Advantage only" filter', (ai.aF || []).includes('f_hw'), ai.aF);
  check('AI box: 2024 sets the dashboard Year slicer to 2024', ai.aS && ai.aS.lo === '2024' && ai.aS.hi === '2024', ai.aS);
  check('AI box: known-bad, a plan that drops the year is caught by the word check', ai.bad.length === 1 && ai.bad[0] === '2024', ai.bad);
  check('AI box: "top 5 providers by allowed amount in 2024" uses or names every content word', ai.tMiss.length === 0, ai.tMiss);
  check('AI box: "top 5" sets the engine\'s Top N to 5, and 2024 the Year slicer', ai.tN === 5 && ai.tS && ai.tS.lo === '2024', {tN: ai.tN, tS: ai.tS});
  check('AI box: a payer with no filter, a scripted-only word and a year outside the window are each named, not dropped', ai.eMiss.length === 0 && !ai.eS && ai.eNotes.some(x => /“medicaid” is a payer/.test(x)) && ai.eNotes.some(x => /“2023” is outside/.test(x)) && ai.eNotes.some(x => /“expensive”/.test(x)), {miss: ai.eMiss, notes: ai.eNotes});
  check('AI box: a ratio is never called stacked; grouped bars are named as drawn, an additive measure stacks', /grouped bars/.test(ai.pm) && !/stacked/.test(ai.pm) && /stacked bars/.test(ai.pd), {pm: ai.pm, pd: ai.pd});
  check('AI box: the two showcase prompts keep their fixed plans', ai.net.length === 4 && /PMPM\) by insurer \(money layer\)/.test(ai.net[0]) && ai.sk.join() === 's3d:sankey', {net: ai.net, sk: ai.sk});
  const ran = await p.evaluate(async () => { state.dash = []; state.slicers = []; AG.speed = 200; await runAgent('top 5 providers by allowed amount in 2024'); while (AG.running) await new Promise(r => setTimeout(r, 50));
    const t = state.dash[state.dash.length - 1]; const s = state.slicers.find(x => x.dim === 'year'); const out = {n: state.dash.length, topN: t && t.vz.topN, rows: t && t.rows, slicer: s && [s.lo, s.hi], tileNote: (document.querySelector('#tiles .tile:last-child') || {}).textContent || ''}; state.slicers = []; state.dash = []; switchTab('build'); return out; });
  check('AI box run: the pinned tile keeps Top 5 and the Year slicer is on 2024', ran.n === 1 && ran.topN === 5 && ran.rows.join() === 'provider' && ran.slicer && ran.slicer.join() === '2024,2024' && /Top 5/.test(ran.tileNote), ran);

  // 11. the export line on each tile, in plain words that carry information; tile and export receipts agree on Tableau ratios
  const tg = await p.evaluate(() => { const T = q => { const save = specOf(); Object.assign(state, q, {filters: q.filters || []}); const Q = runQuery(), t = targetsFor(specOf(), Q); Object.assign(state, save); return t; };
    const pm = T({rows: ['payer', 'month'], vals: ['pmpm'], viz: 'bars'}), mm = T({rows: ['payer'], vals: ['mm_any'], viz: 'table'}), pd = T({rows: ['payer'], vals: ['paid'], viz: 'table'});
    state.dash = []; Object.assign(state, {rows: ['payer'], vals: ['pmpm'], filters: [], viz: 'table'}); pin('p'); switchTab('dash'); const meta = (document.querySelector('#tiles .tile .meta') || {}).textContent || ''; state.dash = []; switchTab('build');
    return {pm, mm, pd, meta, words: [tgtWords(pm), tgtWords(mm), tgtWords(pd)]}; });
  check('tile export line: plain words, never the bare "PBI fallback · Tableau fallback"', !/PBI (native|fallback|blocked)/.test(tg.meta) && /Power BI: direct equivalent · Tableau: can.t be built from the export/.test(tg.meta), tg.meta);
  check('tile export line carries information: member months by payer is direct in both, paid with holds is approximated in Tableau only', tg.words[1] === 'Power BI: direct equivalent · Tableau: direct equivalent' && tg.pd.pbi === 'native' && tg.pd.tab === 'fallback', tg.words);
  const pr = tg.pm.rows.find(r => /^PMPM/.test(r[0]));
  check('PMPM tile receipt: Tableau needs both facts in one data source (the export splits per fact), Power BI DIVIDE(SUM, SUM)', pr && pr[1] === 'native' && pr[2] === 'blocked' && /one data source/.test(pr[3]) && !/SUM\(\)\/SUM\(\)/.test(pr[3]), pr);
  // 12. the practitioner's launch review (2026-12-04): each finding with its known-bad case
  const lr = await p.evaluate(() => {
    const save = specOf(), cut = state.cutoff, out = {};
    const ask = o => { Object.assign(state, {rows: [], vals: [], filters: [], keyset: [], viz: 'table', compare: null}, o); state.vz = Object.assign({}, state.vz, {calc: '', topN: 0, tool: o.tool || 'advanced'}); renderBuild(); return window.__lastQ; };
    try {
      // 4: the Build table's total for the all-member denominator equals the crosstab's grand total (the overall PMPM)
      let Q = ask({rows: ['specialty'], vals: ['pmpm_allmm']});
      out.tot = (document.querySelector('#res tr.tot td.n') || {}).textContent;
      state.viz = 'crosstab'; renderBuild(); const X = window.__lastViz.xt; out.grand = fmt('pmpm_allmm', X.get(X.grand, X.colE.find(c => c.kind === 'grand'), 'pmpm_allmm').v);
      const Q0 = ask({rows: [], vals: ['pmpm']}); out.overall = fmt('pmpm', val(Q0, 'pmpm', Q0.rows[0].k));
      out.oldTot = (() => { const [a, b] = MEAS.pmpm_allmm.ratio; return (Q.sums[b] || {}).__tot ? 'shown' : 'blank'; })();   // known-bad: the old total read the split denominator
      // 6: all-period PMPM's CSV says partial while months in scope are still filling; mature-only says yes
      Q = ask({rows: ['payer'], vals: ['pmpm']}); out.csvAll = DViz.csv(frameOf(Q), {y: ['pmpm']}).trim().split('\n').slice(1).map(l => l.split(',').pop());
      out.inc = Object.entries(M.cutoffs[state.cutoff].maturity).filter(([m, v]) => v === 'incomplete' && inWin(m)).length;
      out.warnNeeds = /needs Month/.test(document.getElementById('warns').textContent);
      Q = ask({rows: ['payer'], vals: ['pmpm'], filters: ['f_mature']}); out.csvMature = DViz.csv(frameOf(Q), {y: ['pmpm']}).trim().split('\n').slice(1).map(l => l.split(',').pop());
      Q = ask({rows: ['payer', 'month'], vals: ['pmpm']}); out.csvMonth = [...new Set(DViz.csv(frameOf(Q), {y: ['pmpm']}).trim().split('\n').slice(1).map(l => l.split(',').pop()))].sort();
      out.pairs = PAIRS.some(x => x.from === 'pmpm' && x.kind === 'needs' && x.to === 'month');
      // 10: Tableau native refuses every chart of a cross-fact ratio and names the T1c module; a one-fact measure still charts
      Q = ask({rows: ['payer'], vals: ['pmpm'], tool: 'tableau'}); out.tabViews = vizOptions(Q).filter(o => o[2]).map(o => o[0]); out.tabWhy = (vizOptions(Q).find(o => o[0] === 'bars') || [])[3] || '';
      out.tabWarn = /T1c module \(modules\/bi-blend\)/.test(document.getElementById('warns').textContent);
      Q = ask({rows: ['payer'], vals: ['pmpm'], tool: 'powerbi'}); out.pbiViews = vizOptions(Q).filter(o => o[2]).map(o => o[0]);
      Q = ask({rows: ['payer'], vals: ['paid'], tool: 'tableau'}); out.tabPaid = vizOptions(Q).filter(o => o[2]).map(o => o[0]);
      // 5: the AI box swaps a refused PMPM for the contribution measure, says so, then applies top 5
      const P = agentPlan('PMPM for Medicare Advantage in 2024, top 5 specialties'); out.ai = {rows: P.tiles[0].rows, vals: P.tiles[0].vals, topN: P.tiles[0].topN, said: P.preface.some(x => /uses PMPM contribution \(all-member denominator\) instead/.test(x))};
      // 9 and 11: the BI tab reads what the export wrote, and says which export Desktop opened
      switchTab('trip'); const t = document.getElementById('trip').textContent; out.bi = {visuals: new RegExp(`${BIX.contents.powerbi.visuals} visuals on ${BIX.contents.powerbi.pages} pages`).test(t), noCsv: BIX.contents.powerbi.csv === 0 && /no CSV files/.test(t),
        four: /four visuals/.test(t), stale: /aren't re-opened yet/.test(t), opened: t.includes(BIX.opened_export) && /checked by hand/.test(t) && !/Habitat|BEAST-Claude|DERPY-Claude/.test(t) && /kernel tests only/.test(t), contribRow: /PMPM contribution \(all-member denominator\)/.test(document.querySelector('#trip table.wit').textContent)};
      switchTab('build');
    } finally { state.cutoff = cut; Object.assign(state, save); state.vz.tool = 'advanced'; renderBuild(); }
    return out; });
  check('4: the table total of the contribution measure is the overall PMPM, as the crosstab grand total', lr.tot === lr.grand && lr.tot === lr.overall && /^\$/.test(lr.tot) && lr.oldTot === 'blank', lr);
  check('6: all-period PMPM with months still filling exports "Period complete: partial"; mature-only exports yes', lr.inc > 0 && lr.csvAll.every(x => x === 'partial') && lr.csvMature.every(x => x === 'yes'), lr);
  check('6: by month, each month answers for itself (yes or no, never partial)', lr.csvMonth.join() === 'no,yes', lr.csvMonth);
  check('9: a valid period PMPM gets no "needs Month" warning; known-bad: the pairing is still in the dictionary', !lr.warnNeeds && lr.pairs, lr);
  check('10: Tableau native draws no chart of PMPM and names the T1c module; Power BI native and a one-fact measure still chart', lr.tabViews.join() === 'table' && /T1c module \(modules\/bi-blend\)/.test(lr.tabWhy) && lr.tabWarn && lr.pbiViews.includes('bars') && lr.tabPaid.includes('bars'), lr);
  check('5: the AI box uses the contribution measure for PMPM by specialty, says so, and keeps top 5', lr.ai.rows.join() === 'specialty' && lr.ai.vals.join() === 'pmpm_allmm' && lr.ai.topN === 5 && lr.ai.said, lr.ai);
  check('9: the BI tab counts the visuals and pages written and says the rows are embedded; no "four visuals"', lr.bi.visuals && lr.bi.noCsv && !lr.bi.four, lr.bi);
  check('11: the BI tab names the export Desktop opened and that later changes are kernel-tested only; the contribution has a witness row', lr.bi.opened && !lr.bi.stale && lr.bi.contribRow, lr.bi);
  // 10. the field-page drawer never squeezes the page beside it (2026-12-05: Raising the bar and Power BI · Tableau
  // wrapped one word per line in a 310 px column). At 1280x800 with the drawer open, every tab keeps at least 560 px,
  // the five step cards are 200 px or wider and the three era cards 260 px or wider (or stacked one per row), and nothing scrolls sideways.
  // At 1100 px the drawer floats over the page instead of taking its width.
  {
    const q = await b.newPage({viewport: {width: 1280, height: 800}}); q.on('pageerror', e => errs.push(e.message));
    await q.goto('file://' + path.resolve(PAGE) + '#build'); await q.waitForFunction(() => typeof switchTab === 'function');
    const look = () => q.evaluate(() => {
      const c = document.querySelector('.pane.center').getBoundingClientRect(), r = document.querySelector('.pane.right').getBoundingClientRect();
      const cards = sel => [...document.querySelectorAll(sel)].filter(e => e.offsetParent).map(e => { const b = e.getBoundingClientRect(); return {w: Math.round(b.width), l: Math.round(b.left), t: Math.round(b.top)}; });
      const ok = (cs, min) => cs.length > 0 && (cs.every(x => x.w >= min) || new Set(cs.map(x => x.l)).size === 1);
      const steps = cards('#trip .flow > div'), eras = cards('#barpage .trio > .era');
      return {center: Math.round(c.width), right: Math.round(r.width), overlap: Math.round(c.right - r.left), hscroll: document.documentElement.scrollWidth > innerWidth + 1,
        // an era card holds a field tree and a table, so it needs 260 px
        steps: steps.length ? ok(steps, 200) : null, eras: eras.length ? ok(eras, 260) : null, stepW: steps.map(x => x.w), eraW: eras.map(x => x.w)};
    });
    const res = {};
    for (const t of ['build', 'map', 'dash', 'flows', 'hybrids', 'studio', 'bar', 'trip', 'flow']) {
      // measure the settled page: wait for the drawer's slide-in (and any other finite animation) to end. On a busy
      // box the 180 ms slide-in sat at 0 ms for 2.5 s, and its 30 px start offset read as a sideways scroll (BEAST, 12-15)
      await q.evaluate(t => { switchTab(t); openDrawer(true); }, t); await q.waitForTimeout(500);
      await q.evaluate(() => Promise.race([Promise.all(document.getAnimations()
        .filter(a => { const tm = a.effect && a.effect.getComputedTiming(); return tm && isFinite(tm.endTime); })
        .map(a => a.finished.catch(() => null))), new Promise(r => setTimeout(r, 8000))]));
      res[t] = await look();
      check(`drawer open at 1280: the ${t} tab keeps 560 px or more beside the field page, with no sideways page scroll`, res[t].center >= 560 && res[t].right >= 380 && !res[t].hscroll, res[t]);
    }
    check('drawer open at 1280: the five Power BI · Tableau step cards are 200 px or wider, or stacked', res.trip.steps === true, res.trip);
    check('drawer open at 1280: the three Raising the bar era cards are 260 px or wider, or stacked', res.bar.eras === true, res.bar);
    await q.evaluate(() => openDrawer(false)); await q.waitForTimeout(100);
    const shut = await look(); await q.evaluate(() => switchTab('trip')); await q.waitForTimeout(100); const shutTrip = await look();
    check('drawer closed: the wide tabs get the whole width and the steps sit in one row', shutTrip.center === 1280 && shutTrip.steps === true && shutTrip.stepW.length === 5 && shutTrip.stepW.every(w => w >= 160), shutTrip);
    // No tab traps its content: a view taller than the screen either scrolls itself or lets the pane scroll. The
    // journeys view clipped with overflow:hidden, so on a desktop screen most of it was out of reach (Will, 12-16).
    for (const t of ['build', 'map', 'dash', 'flows', 'hybrids', 'studio', 'bar', 'trip', 'flow']) {
      await q.evaluate(t => switchTab(t), t); await q.waitForTimeout(300);
      const cut = await q.evaluate(() => [...document.querySelectorAll('.view.on, .view.on > *')].filter(e => e.scrollHeight > e.clientHeight + 2 &&
        /^(hidden|clip)$/.test(getComputedStyle(e).overflowY)).map(e => ({id: e.id || e.className, scrollH: e.scrollHeight, clientH: e.clientHeight})));
      check(`closed drawer at 1280x800: nothing in the ${t} tab is cut off below the fold without a way to scroll to it`, cut.length === 0, cut);
    }
    await q.setViewportSize({width: 1100, height: 760}); await q.evaluate(() => { switchTab('build'); openDrawer(true); }); await q.waitForTimeout(500);
    const narrow = await look();
    check('drawer open at 1100: the drawer floats over the page instead of shrinking it under 560 px', narrow.center >= 560 && narrow.right >= 380 && !narrow.hscroll, narrow);
    check('the Field pages button shows whether the drawer is open', await q.evaluate(() => { const b = document.getElementById('drawerbtn'), on = b.getAttribute('aria-pressed'); openDrawer(false); return on === 'true' && b.getAttribute('aria-pressed') === 'false'; }));
    await q.close();
  }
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
