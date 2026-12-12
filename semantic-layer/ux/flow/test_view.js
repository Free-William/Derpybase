// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// FlowView on its own, as a Tableau or Power BI plugin would use it: a blank page with only core.js and view.js, claim
// rows from the store, and nothing of Studio. Every check has a known-bad case:
//  - for every mode and both hybrids, FlowView.draw gives byte-for-byte the picture Studio draws for the same board
//    (known-bad: a drawing that drifted from the Flows tab);
//  - a pick hands back exactly the members Studio's key-set term means (known-bad: the unfiltered member list);
//  - the source assigns no innerHTML (Power BI's certification lint) and reads no Studio global.
// Run: node test_view.js [path/to/studio.html]
'use strict';
const fs = require('fs'), path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const uiCore = fs.readFileSync(path.join(__dirname, '..', 'pagekit', 'ui_core.js'), 'utf8');
const core = fs.readFileSync(path.join(__dirname, 'core.js'), 'utf8'), view = fs.readFileSync(path.join(__dirname, 'view.js'), 'utf8');
const M = require(path.join(__dirname, '..', 'store.json')), rows = M.facts.claim_event['CUT-2025-H1'];
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond){ failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };

check('view.js assigns no innerHTML', !/\.innerHTML\s*=/.test(view) && !/outerHTML\s*=|insertAdjacentHTML|document\.write/.test(view));
check('view.js uses no `arguments` (Power BI lint: no-banned-terms)', !/\barguments\b/.test(view.replace(/\/\/.*$/gm, '')));
check('view.js reads no Studio global', !/\b(state|atomSet|DASH|FLOWS|factRows|SRC_COL|SRC_NAME|fmtN|KEY_ATTRS)\b/.test(view.replace(/\/\/.*$/gm, '')));

const BOARDS = {
  map: {nodes: ['n_setting']}, bubbles: {nodes: ['n_setting'], weight: ['w_paid']}, network: {nodes: ['n_setting'], links: ['l_next']},
  sankey: {nodes: ['n_setting'], links: ['l_next'], weight: ['w_members']}, alluvial: {nodes: ['n_setting'], links: ['l_next'], weight: ['w_visits'], order: ['o_visit']},
  dots: {nodes: ['n_specialty'], links: ['l_next'], follow: ['f_member', 'f_date']}, charts: {nodes: ['n_setting'], links: ['l_next'], as: ['g_payer']},
  strip: {nodes: ['n_setting'], links: ['l_next'], follow: ['f_member', 'f_date'], as: ['g_strip']},
  // a journeys board draws here as its still frame: the same picture Studio draws for the dots on the same nodes
  journeys: {nodes: ['n_setting'], clock: ['c_week'], colour: ['k_payer'], sizeby: ['s_cost'], show: ['p_kpis']},
};
const AS_STUDIO = {journeys: {nodes: ['n_setting'], links: ['l_next'], follow: ['f_member', 'f_date']}};
(async () => {
  const b = await chromium.launch();
  // Studio's own pictures for the same boards, unfiltered, at the same size and date
  const sp = await b.newPage(); await sp.goto('file://' + path.resolve(PAGE) + '#flows'); await sp.waitForFunction(() => window.FLOWS && document.querySelector('.fl-mode'));
  const studio = await sp.evaluate(({B, AS}) => { const out = {}; state.dashFocus = null;
    for (const [k, board] of Object.entries(B)){ const ctx = FLOWS.compute(AS[k] || board, 'z', {T: Date.UTC(2024, 9, 1)}); out[k] = {svg: FLOWS.staticSVG(ctx, 900, 500), mode: ctx.m, hy: ctx.hy}; }
    out.members = {node: [...FLOWS.memberSet('care_node', 'bill_kind|ed')].sort(), path: [...FLOWS.memberSet('care_path', 'bill_kind|office>ed')].sort()};
    out.names = {BB: SRC_NAME.BB, HW: SRC_NAME.HW, EC: SRC_NAME.EC}; out.cols = {BB: SRC_COL.BB, HW: SRC_COL.HW, EC: SRC_COL.EC}; return out; }, {B: BOARDS, AS: AS_STUDIO});
  await sp.close();
  // a blank page: core.js + view.js, nothing else
  const p = await b.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.setContent('<!DOCTYPE html><html><body><div id="v" style="width:900px"></div></body></html>');
  await p.addScriptTag({content: uiCore}); await p.addScriptTag({content: core}); await p.addScriptTag({content: view});
  const got = await p.evaluate(({B, rows, names, cols}) => { const nodes = a => FlowCore.preset(a), out = {}, NF = new Intl.NumberFormat('en-US');
    const opts = {width: 900, height: 500, T: Date.UTC(2024, 9, 1), money: c => '$' + NF.format(Math.round(c / 100)), payers: Object.fromEntries(Object.keys(names).map(k => [k, {name: names[k], color: cols[k]}]))};
    const el = document.getElementById('v');
    for (const [k, board] of Object.entries(B)){ const r = FlowView.draw(el, rows, nodes(FlowCore.fields(board).attr), board, opts); out[k] = {svg: el.querySelector('.fl-view').innerHTML, r}; }
    // picks: a node and a band, handed back as member lists
    const picks = []; FlowView.draw(el, rows, nodes('bill_kind'), B.sankey, Object.assign({}, opts, {onPick: x => picks.push(x)}));
    el.querySelector('[data-cfd="care_node"][data-cfv="bill_kind|ed"]').dispatchEvent(new MouseEvent('click', {bubbles: true}));
    el.querySelector('[data-cfd="care_path"][data-cfv="bill_kind|office>ed"]').dispatchEvent(new MouseEvent('click', {bubbles: true}));
    out.picks = picks; out.globals = ['state', 'atomSet', 'DASH', 'FLOWS'].filter(g => g in window); return out; }, {B: BOARDS, rows, names: studio.names, cols: studio.cols});
  // innerHTML is read here only to compare; the page parsed the markup through DOMParser
  const norm = s => s.replace(/\s+/g, ' ').replace(/="([^"]*)"/g, (m, v) => '="' + v.replace(/&#39;/g, "'").replace(/&quot;/g, '"') + '"');
  for (const k of Object.keys(BOARDS)){
    const want = await (async () => { const pg = await b.newPage(); await pg.setContent(`<div id="w">${studio[k].svg}</div>`); const h = await pg.evaluate(() => document.getElementById('w').innerHTML); await pg.close(); return h; })();
    const a = norm(got[k].svg), w = norm(want);
    if (a !== w){ const i = [...a].findIndex((c, j) => c !== w[j]); console.log(k, "\n got:", a.slice(i - 120, i + 120), "\n want:", w.slice(i - 120, i + 120)); }
    check(`${k}: FlowView draws Studio’s picture (${studio[k].mode}${studio[k].hy ? ' + ' + studio[k].hy : ''})`, a === w, a === w ? undefined : {len: [got[k].svg.length, want.length], at: [...a].findIndex((c, i) => c !== w[i])});
  }
  check('a journeys board is reported as journeys, and drawn as its still frame (dots)', got.journeys.r.mode === 'journeys' && got.journeys.r.members === 152 && /fl-dot/.test(got.journeys.svg));
  check('draw reports the mode and hybrid', got.dots.r.mode === 'dots' && got.charts.r.hybrid === 'payer' && got.strip.r.hybrid === 'strip' && got.sankey.r.members === 152, [got.dots.r, got.charts.r]);
  check('a node pick hands back exactly the members Studio means', got.picks[0] && got.picks[0].attr === 'care_node' && JSON.stringify(got.picks[0].members) === JSON.stringify(studio.members.node) && got.picks[0].members.length < 152, got.picks[0] && got.picks[0].members.length);
  check('a band pick hands back exactly the members who made that move', got.picks[1] && JSON.stringify(got.picks[1].members) === JSON.stringify(studio.members.path) && got.picks[1].members.length < got.picks[0].members.length, got.picks[1] && got.picks[1].members.length);
  check('the blank page has no Studio globals', !got.globals.length, got.globals);
  check('no page errors', !errs.length, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('ERROR', e.message); process.exit(1); });
