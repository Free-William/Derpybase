// SPDX-License-Identifier: Apache-2.0
// Prompt routes (plan/routes.js) on the built studio.html in Chromium: asks that must route to each chart type or to a hybrid,
// known-bad asks that must not, and the AI box itself: one typed ask per route builds the expected tile.
// Exit codes: 0 all checks passed, 1 a check failed, 2 the run crashed (a crash is never counted as a check failing).
// Run: NODE_PATH=$(npm root -g) node plan/test_routes.js [studio.html]      ROUTES_SRC=<file> swaps in another routes.js (mutations.js)
const path = require('path'), fs = require('fs');
const {chromium} = require('playwright');
const url = 'file://' + path.resolve(__dirname, '..', process.argv[2] || 'studio.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };

// asks that must route, by route
const MUST = {
  crosstab: ['crosstab of paid by payer and specialty', 'pivot table of claims by age band and payer', 'matrix of pmpm by payer and month', 'cross tab of claims by sex and payer'],
  map: ['map of claims by zip', 'claims by zip3', 'where are our members', 'geography of paid'],
  kpi: ['kpi cost', 'headline number for pmpm', 'scorecard', 'big number for claims'],
  heat: ['heatmap of paid by payer and specialty', 'heat map claims by month and payer', 'heatmap of pmpm by age band and payer'],
  box: ['box plot of paid by payer', 'spread of paid', 'box plot of allowed amount by specialty'],
  hist: ['histogram of paid', 'distribution of paid by payer', 'histogram of allowed amount'],
};
const HYB = {
  'scatter of doctors by links against paid': 'opus-scatter-net', 'knock out the hospital': 'rivet-knockout', 'after an ER visit who saw them next': 'ember-er-handoff',
  'providers linked by shared patients': null, 'take out the busiest provider and see what is left': null,
};
// asks that must NOT route: agentPlan keeps them (its own tiles, or its own refusal)
const MUSTNOT = [
  'cost per member by payer', 'paid by payer and month', 'claims by month', 'paid by provider', 'high-cost members', 'where do high cost members get care',
  'cost and care network across both layers', 'sankey of cost over time', 'cost and utilization overview',
  'premiums by payer', 'crosstab of premiums by payer', 'heatmap of revenue by payer and month', 'kpi for profit', 'histogram of margins',
  'crosstab of paid by foo and payer', 'weekly crosstab of paid by payer', 'top 5 specialty crosstab of paid', 'map of paid by quarter',
];
const j = x => (x && x[0] ? x[0].join() : '');
const VIZ_OF = {crosstab: 'crosstab', map: 'map', kpi: 'kpi', heat: 'heat', box: 'box', hist: 'hist'};

const summary = (p, ask) => p.evaluate(a => { const r = PLANROUTES.route(a); return r && {viz: r.tiles.map(t => t.viz), rows: r.tiles.map(t => t.rows), vals: r.tiles.map(t => t.vals), hybrid: r.hybrid ? r.hybrid.form : null, tiles: r.tiles.length, preface: r.preface}; }, ask);

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport: {width: 1360, height: 900}}), p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto(url + '#dash'); await p.waitForTimeout(1200);
  if (process.env.ROUTES_SRC) await p.evaluate(fs.readFileSync(process.env.ROUTES_SRC, 'utf8'));

  // ---------------------------------------------------------------- 1. asks that route
  for (const [route, asks] of Object.entries(MUST)) {
    ok(asks.length >= 3, `${route}: at least 3 asks are checked`);
    for (const a of asks) {
      const s = await summary(p, a);
      ok(s && s.tiles === 1 && s.viz[0] === VIZ_OF[route], `"${a}" routes to ${route} (got ${s ? s.viz.join() || (s.hybrid ? 'hybrid ' + s.hybrid : 'refusal') : 'null'})`);
    }
  }
  // fields come from the resolver, in the order written
  let s = await summary(p, 'crosstab of paid by payer and specialty');
  ok(s && j(s.rows) === 'payer,specialty' && j(s.vals) === 'paid', 'crosstab: payer down, specialty across, paid in the cells');
  s = await summary(p, 'crosstab of paid by specialty and payer');
  ok(s && j(s.rows) === 'specialty,payer', 'crosstab: the order written is the order used');
  s = await summary(p, 'map of claims by zip');
  ok(s && j(s.rows) === 'zip3' && j(s.vals) === 'claim_events', 'map: ZIP3 shaded by claims');
  ok(s && s.preface.some(x => /fewer than 11 members is suppressed/.test(x)), 'map: the plan says small cells are suppressed');
  s = await summary(p, 'histogram of paid');
  ok(s && s.viz[0] === 'hist' && s.viz[0] !== 'box', 'a histogram ask is a histogram, not a box');
  s = await summary(p, 'distribution of paid by payer');
  ok(s && s.viz[0] === 'hist', '"distribution of" is a histogram');
  s = await summary(p, 'spread of paid');
  ok(s && s.viz[0] === 'box', '"spread" is a box and strip');
  s = await summary(p, 'heatmap of paid by payer and specialty');
  ok(s && s.viz[0] === 'heat' && s.viz[0] !== 'map', '"heatmap" is a heatmap, not a map');
  s = await summary(p, 'scorecard');
  ok(s && (s.vals[0] || []).length >= 2, 'a scorecard is several KPI cards');
  for (const [a, form] of Object.entries(HYB)) {
    s = await summary(p, a);
    ok(s && s.hybrid && s.tiles === 0 && (!form || s.hybrid === form), `"${a}" opens a hybrid${form ? ' (' + form + ')' : ''} (got ${s && s.hybrid})`);
  }

  // ---------------------------------------------------------------- 2. known-bad asks: no route
  for (const a of MUSTNOT) {
    s = await summary(p, a);
    ok(s === null, `"${a}" does not route (got ${s ? JSON.stringify(s.viz) : 'null'})`);
  }
  // agentPlan's own refusals still apply for the ones that name a field that does not exist
  let plan = await p.evaluate(() => { const x = agentPlan('crosstab of premiums by payer'); return {tiles: x.tiles.length, pre: x.preface.join(' ')}; });
  ok(plan.tiles === 0 && /premiums/.test(plan.pre) && /isn't a term/.test(plan.pre), 'a crosstab of premiums is still refused, with the premiums reason');
  plan = await p.evaluate(() => { const x = agentPlan('cost per member by payer'); return {viz: x.tiles.map(t => t.viz).join(), vals: x.tiles[0] ? x.tiles[0].vals.join() : ''}; });
  ok(plan.viz === 'bars' && plan.vals === 'pmpm', 'cost per member by payer is still the word plan: bars of PMPM');
  // an ask a route owns but the engine can't draw is refused with the engine's reason, never swapped for another view
  s = await summary(p, 'map of paid by payer');
  ok(s && s.tiles === 0 && !s.hybrid && s.preface.some(x => /ZIP3 is the only one/.test(x)), 'a map by payer is refused with a reason, with no tile built');
  s = await summary(p, 'box plot of pmpm by payer');
  ok(s && s.tiles === 0 && s.preface.some(x => /ratio/.test(x)), 'a box plot of a ratio is refused with the engine\'s reason');
  s = await summary(p, 'heatmap of paid by payer');
  ok(s && s.tiles === 0 && s.preface.some(x => /two dimensions/.test(x)), 'a heatmap with one dimension is refused, not guessed');
  s = await summary(p, 'kpi cost by payer');
  ok(s && s.tiles === 0, 'KPI cards by payer are refused: they take only a time dimension');

  s = await summary(p, 'crosstab of pmpm by specialty and payer');
  ok(s && s.tiles === 0 && s.preface.some(x => /chasm trap/.test(x)), 'a dimension that does not reach the measure is refused with the dictionary\'s reason (PMPM by specialty)');
  // the seeded dashboard and the old plans are untouched
  const seeds = await p.evaluate(() => state.dash.filter(t => t.seeded).map(t => t.viz).join());
  ok(seeds === 'bars,tree,table,sankey', `the starter dashboard still has its four tiles (${seeds})`);

  // the new views' steps are named, never "undefined"
  const say = await p.evaluate(() => agentSteps(agentPlan('crosstab of paid by payer and specialty')).filter(x => x.op === 'set_viz').map(x => x.say).join());
  ok(/crosstab/.test(say) && !/undefined/.test(say), `the set_viz step is named (${say})`);

  try {
  // ---------------------------------------------------------------- 3. the AI box: one typed ask per route builds the expected tile
  const typed = async ask => {
    await p.evaluate(() => { AG.speed = 8; });
    await p.fill('#askq', ask); await p.click('#askbtn');
    await p.waitForFunction(() => !AG.running, null, {timeout: 30000}); await p.waitForTimeout(400);
    return p.evaluate(() => { const t = state.dash[state.dash.length - 1]; return {n: state.dash.length, viz: t && t.viz, title: t && t.title, tab: state.tab, form: window.HYBTAB && HYBTAB.state.bench ? HYBTAB.state.bench.form() : null, log: document.getElementById('agentlog').innerText}; });
  };
  await p.click('#tabs button[data-tab="dash"]');
  for (const route of Object.keys(MUST)) {
    const ask = MUST[route][0], n0 = await p.evaluate(() => state.dash.length), r = await typed(ask);
    ok(r.n === n0 + 1 && r.viz === VIZ_OF[route], `typing "${ask}" builds a ${VIZ_OF[route]} tile (got ${r.viz}, ${r.n - n0} new)`);
    ok(r.tab === 'dash', `${route}: the finished tile is on the dashboard`);
    const tile = await p.evaluate(() => { const el = document.querySelector('#tiles .tile:last-child'); return {svg: el.querySelectorAll('svg').length, refused: !!el.querySelector('.vrefuse'), txt: el.innerText}; });
    ok(tile.svg >= 1 && !tile.refused, `${route}: the tile is drawn, not refused`);
  }
  // small cells: the typed map's tile, drawn by the engine, hides every area under 11 members
  const smallOk = f => f.suppression && f.suppression.primary >= 1 && !f.cells.some(c => c.pop != null && c.pop < 11 && Object.values(c.v).some(v => v != null));
  const frame = await p.evaluate(() => { const t = state.dash.find(x => x.viz === 'map'); return withSpec(t, () => { const o = drawViz(runQuery(), 'map', {}, {width: 640, height: 260, tile: true}); return {suppression: o.frame.suppression, cells: o.frame.cells.map(c => ({pop: c.pop, v: c.v}))}; }); });
  ok(smallOk(frame), `the typed map suppresses small cells (${frame.suppression && frame.suppression.primary} areas under 11 members hidden)`);
  const meta = await p.evaluate(() => { const t = [...document.querySelectorAll('#tiles .tile')].find(x => /\(map\)/.test(x.innerText)); return t ? t.innerText : ''; });
  ok(/held count withheld \(small cells are suppressed\)/.test(meta), 'the map tile withholds its held count, as the Build table does');
  const leaked = {suppression: {primary: 1}, cells: [{pop: 4, v: {claim_events: 9}}, {pop: 30, v: {claim_events: 50}}]};
  ok(!smallOk(leaked), 'known-bad: a map that draws an area of 4 members is not accepted');
  // a ask that must not route builds what it always did
  const nb = await p.evaluate(() => state.dash.length), r2 = await typed('cost per member by payer');
  ok(r2.n === nb + 1 && r2.viz === 'bars', `typing "cost per member by payer" still builds bars (${r2.viz})`);
  const n3 = await p.evaluate(() => state.dash.length), r3 = await typed('crosstab of premiums by payer');
  ok(r3.n === n3, 'typing "crosstab of premiums by payer" builds no tile');
  // a hybrid ask opens the Hybrids tab and replays there; the log says so
  for (const [ask, form] of [['knock out the hospital', 'rivet-knockout'], ['scatter of doctors by links against paid', 'opus-scatter-net']]) {
    const nh = await p.evaluate(() => state.dash.length), r = await typed(ask);
    ok(r.tab === 'hybrids' && r.form === form && r.n === nh, `typing "${ask}" opens the Hybrids tab on ${form} (tab ${r.tab}, form ${r.form}, ${r.n - nh} tiles)`);
    ok(/Hybrids tab/.test(r.log) && /hybrid form/.test(r.log), 'the log says it opened the Hybrids tab');
    const steps = await p.evaluate(() => document.querySelectorAll('#hybstudio .hs-steps li').length);
    ok(steps >= 3, `the replay is on the Hybrids board (${steps} steps)`);
    await p.click('#tabs button[data-tab="dash"]');
  }

  } catch (e) { ok(false, 'the typed-ask checks stopped on an error: ' + String(e && e.message || e).split('\n')[0].slice(0, 200)); }   // a fault in the router is a failed check, not a crash
  ok(errs.length === 0, `no page errors (${errs.join('; ').slice(0, 300)})`);
  await b.close();
  console.log(`${pass}/${pass + fail} route checks passed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.log('CRASH', e && e.stack || e); process.exit(2); });
