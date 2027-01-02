// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Studio's Flows views inside the plugins, against mocked hosts. The rows are Studio's own claim rows
// (semantic-layer/ux/store.json, cutoff CUT-2025-H1), handed over the way each host hands them: Tableau summary data
// (aggregate column names, Dates as native values, paid in dollars) and a Power BI table data view.
//
// The checks, each with a known-bad case:
//  - Every flow card draws exactly what FlowView draws from Studio's raw rows on the same board at the same size. The
//    markup is compared. flow/test_view.js separately proves FlowView draws Studio's own picture. Known-bad: rows that
//    were reshaped wrong (paid in dollars, void claims kept, a lost claim id) would change the picture.
//  - A pick on a node or band selects exactly the members Studio's term means, in the host's own selection call:
//    Tableau's selectMarksByValueAsync on the member field, and Power BI selection ids for exactly those members' rows.
//  - Views the flows can't draw are refused with the reason. Power BI runs in Tokyo with local-midnight dates.
//  - Reshaping edge cases: a blank care setting, a claim split over rows.
//   python3 build.py tableau-hybrids && python3 build.py powerbi-hybrids && node test_flows.js [--shots DIR]
'use strict';
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const {chromium} = require('playwright');
const UX = path.join(__dirname, '..', '..', 'semantic-layer', 'ux');
const SHOTS = process.argv.includes('--shots') ? process.argv[process.argv.indexOf('--shots') + 1] : null;
// store.json is built, not committed: build it the way Studio does when it isn't there
if (!fs.existsSync(path.join(UX, 'store.json'))) {
  spawnSync('python3', ['make_dictionary.py'], {cwd: UX, stdio: 'ignore'});
  spawnSync('python3', ['build_store.py', path.join('..', '..', 'data', 'stage-a', 'inputs'), 'store.json'], {cwd: UX, stdio: 'ignore'});
}
const STORE = JSON.parse(fs.readFileSync(path.join(UX, 'store.json'), 'utf8')).facts.claim_event['CUT-2025-H1'];
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 300) : ''); } };

// the boards each card should draw, written out here rather than taken from the plugin
const BOARDS = {
  'flow-map': {nodes: ['n_setting']}, 'flow-bubbles': {nodes: ['n_setting'], weight: ['w_members']},
  'flow-network': {nodes: ['n_setting'], links: ['l_next']}, 'flow-sankey': {nodes: ['n_setting'], links: ['l_next'], weight: ['w_members']},
  'flow-alluvial': {nodes: ['n_setting'], links: ['l_next'], weight: ['w_members'], order: ['o_visit']},
  'flow-dots': {nodes: ['n_setting'], links: ['l_next'], follow: ['f_member', 'f_date']},
  'flow-cards': {nodes: ['n_setting'], links: ['l_next'], as: ['g_payer']},
  'flow-strip': {nodes: ['n_setting'], links: ['l_next'], follow: ['f_member', 'f_date'], as: ['g_strip']},
};
const IDS = Object.keys(BOARDS);
const COLS = ['Member key', 'Service date', 'Paid', 'Bill kind', 'Specialty', 'Payer', 'Claim id', 'Status'];
const named = STORE.map(r => [r.member_key, r.svc, r.paid / 100, r.bill_kind, r.specialty, r.payer, r.chain, r.status]);

// in the page: FlowView on Studio's raw rows, into a box the plugin's size, compared with what the plugin drew
async function sameAsStudio(page, id) {
  return page.evaluate(([raw, board]) => {
    const drawn = document.querySelector('.hy-draw'); if (!drawn) return {ok: false, why: 'no drawing area'};
    const w = drawn.clientWidth || 640, h = drawn.clientHeight || 360;
    const ref = document.createElement('div'); ref.style.cssText = `position:absolute;left:-9999px;top:0;width:${w}px;height:${h}px`; document.body.appendChild(ref);
    const D = FlowView.DEFAULT, payers = {}; D.payers.forEach(p => { payers[p] = {name: p, color: D.payerColor(p)}; });
    FlowView.draw(ref, raw, FlowCore.preset('bill_kind'), board, {width: w, height: h, payers});
    const a = drawn.innerHTML, b = ref.innerHTML; ref.remove();
    const at = [...a].findIndex((c, i) => c !== b[i]);
    return {ok: a.length > 500 && a === b, len: [a.length, b.length], at, got: a.slice(at - 80, at + 80), want: b.slice(at - 80, at + 80)};
  }, [STORE, BOARDS[id]]);
}
// Studio's meaning of a pick, from the raw rows (the members a node or band stands for)
async function studioMembers(page, attr, value) {
  return page.evaluate(([raw, attr, value]) => {
    const ref = document.createElement('div'); document.body.appendChild(ref); let got = null;
    FlowView.draw(ref, raw, FlowCore.preset('bill_kind'), {nodes: ['n_setting'], links: ['l_next'], weight: ['w_members']}, {width: 900, height: 500, onPick: p => { got = p.members; }});
    ref.querySelector(`[data-cfd="${attr}"][data-cfv="${value}"]`).dispatchEvent(new MouseEvent('click', {bubbles: true}));
    ref.remove(); return got;
  }, [STORE, attr, value]);
}
const click = (page, attr, value, additive) => page.evaluate(([a, v, add]) => {
  const t = document.querySelector(`.hy-draw [data-cfd="${a}"][data-cfv="${v}"]`); if (!t) return false;
  t.dispatchEvent(new MouseEvent('click', {bubbles: true, ctrlKey: !!add})); return true;
}, [attr, value, additive]);

// ---------------------------------------------------------------- Tableau
const TABLEAU_MOCK = `(() => {
  const S = window.__host = {released: 0, handlers: {}, settings: {}, saved: 0, selected: [], cleared: 0};
  const ws = {
    getVisualSpecificationAsync: async () => S.spec,
    getSummaryDataReaderAsync: async () => ({totalRowCount: (S.table.data || []).length, columns: S.table.columns, getAllPagesAsync: async () => { if (!(S.table.data || []).length) throw new Error('invalid-parameter: 0 is invalid value for range: [0..0]'); return S.table; }, releaseAsync: async () => { S.released++; }}),
    addEventListener: (t, f) => { (S.handlers[t] = S.handlers[t] || []).push(f); return () => {}; },
    selectMarksByValueAsync: async (sel, how) => { S.selected.push({sel: JSON.parse(JSON.stringify(sel)), how}); },
    clearSelectedMarksAsync: async () => { S.cleared++; },
  };
  window.tableau = {TableauEventType: {SummaryDataChanged: 'summary-data-changed'}, SelectionUpdateType: {Replace: 'select-replace', Add: 'select-add', Remove: 'select-remove'},
    extensions: {initializeAsync: async () => {}, worksheetContent: {worksheet: ws},
      settings: {get: k => S.settings[k], set: (k, v) => { S.settings[k] = v; }, saveAsync: async () => { S.saved++; }}}};
})();`;
function tTable(rows = named) {
  const names = COLS.map(c => c === 'Paid' ? 'SUM(Paid)' : c);
  return {columns: names.map((fieldName, index) => ({fieldName, index, dataType: fieldName === 'Service date' ? 'date' : undefined})),
    data: rows.map(r => r.map((v, i) => ({value: String(v), nativeValue: i === 1 ? {__date: v} : v})))};
}
const tSpec = {activeMarksSpecificationIndex: 0, marksSpecifications: [{encodings: [
  {id: 'member', field: {name: 'Member key'}}, {id: 'date', field: {name: 'Service date'}}, {id: 'paid', field: {name: 'Paid'}},
  ...['Bill kind', 'Specialty', 'Payer', 'Claim id', 'Status'].map(name => ({id: 'keys', field: {name}}))]}]};

async function tableau(browser) {
  const dist = path.join(__dirname, 'recipes', 'tableau', 'dist');
  const page = await browser.newPage({viewport: {width: 900, height: 620}, deviceScaleFactor: SHOTS ? 2 : 1});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.route('http://derpy.test/**', r => {
    const f = new URL(r.request().url()).pathname.slice(1);
    if (f === 'tableau.extensions.1.latest.js') return r.fulfill({body: TABLEAU_MOCK, contentType: 'text/javascript'});
    const p = path.join(dist, f); return fs.existsSync(p) ? r.fulfill({path: p}) : r.fulfill({status: 404});
  });
  await page.addInitScript(([spec, table]) => {
    table.data.forEach(r => r.forEach(d => { if (d.nativeValue && d.nativeValue.__date) d.nativeValue = new Date(d.nativeValue.__date + 'T00:00:00Z'); }));
    window.__seed = {spec, table};
    document.addEventListener('DOMContentLoaded', () => Object.assign(window.__host, window.__seed));
  }, [tSpec, tTable()]);
  await page.goto('http://derpy.test/hybrids.html');
  await page.waitForFunction(() => document.body.dataset.drawn || window.__derpyError);
  const listed = await page.evaluate(() => [...document.querySelectorAll('.hy-bar select option')].map(o => o.value));
  check('Tableau: the picker lists every flow card after the hybrids', JSON.stringify(listed.slice(-IDS.length)) === JSON.stringify(IDS), listed);
  for (const id of IDS) {
    await page.evaluate(id => { delete document.body.dataset.drawn; const s = document.querySelector('.hy-bar select'); s.value = id; s.dispatchEvent(new Event('change')); }, id);
    await page.waitForFunction(() => document.body.dataset.drawn || window.__derpyError);
    const same = await sameAsStudio(page, id);
    check(`Tableau: ${id} draws exactly what the Flows tab draws from Studio's rows`, same.ok, same);
    if (SHOTS) await page.screenshot({path: path.join(SHOTS, `tableau-${id}.png`)});
  }
  const info = await page.evaluate(() => ({notes: window.__derpy.notes, rows: window.__derpy.rows, flow: window.__derpy.flow,
    fr: window.__derpy.flowRows.map(r => [r.member_key, r.svc, r.paid, r.status, r.chain])}));
  const voids = STORE.filter(r => r.status === 'void').length;
  // the rows handed to FlowView carry Studio's values: paid in cents, the claim's status and id. (On these rows the 4
  // void claims are same-day repeats, so the picture alone can't show a void kept as settled.)
  check('Tableau: the rows handed to the Flows drawing equal Studio\'s (member, day, paid cents, status, claim id)',
    JSON.stringify(info.fr) === JSON.stringify(STORE.map(r => [r.member_key, r.svc, r.paid, r.status, r.chain])), info.fr.slice(0, 2));
  check('Tableau: void claims are named in a note, as Studio drops them', voids > 0 && info.notes.some(t => t.startsWith(`${voids} void`)), info.notes);
  check('Tableau: the card is saved in the workbook settings', await page.evaluate(() => window.__host.settings.hybrid === 'flow-strip'));
  // picks: a node, then a band added to it
  await page.evaluate(() => { delete document.body.dataset.drawn; const s = document.querySelector('.hy-bar select'); s.value = 'flow-sankey'; s.dispatchEvent(new Event('change')); });
  await page.waitForFunction(() => document.body.dataset.drawn);
  const node = await studioMembers(page, 'care_node', 'bill_kind|ed'), office = await studioMembers(page, 'care_node', 'bill_kind|office');
  const band = await studioMembers(page, 'care_path', 'bill_kind|office>ed'), both = [...new Set(node.concat(office))].sort();
  const plain = await page.evaluate(() => document.querySelector('.hy-draw').innerHTML);
  const vals = i => page.evaluate(i => { const x = window.__host.selected[i]; return x && {how: x.how, field: x.sel[0].fieldName, v: x.sel[0].value}; }, i);
  check('Tableau: the node exists to pick', await click(page, 'care_node', 'bill_kind|ed'));
  await page.waitForTimeout(30);
  let s0 = await vals(0);
  check('Tableau: a node pick selects exactly its members on the member field, replacing the selection',
    s0 && s0.how === 'select-replace' && s0.field === 'Member key' && JSON.stringify(s0.v) === JSON.stringify(node) && node.length > 0 && node.length < 152, s0);
  const lit = await page.evaluate(() => document.querySelector('.hy-draw').innerHTML);
  check('Tableau: the picked node is lit in the drawing (the rest dims)', lit !== plain && /fl-dim|dim/.test(lit));
  await click(page, 'care_node', 'bill_kind|office', true); await page.waitForTimeout(30);
  s0 = await vals(1);
  check('Tableau: a ctrl-click on a second node selects both nodes\' members', s0 && s0.how === 'select-replace' && JSON.stringify(s0.v) === JSON.stringify(both) && both.length > node.length, s0 && s0.v.length);
  await click(page, 'care_node', 'bill_kind|office', true); await page.waitForTimeout(30);
  s0 = await vals(2);
  check('Tableau: a ctrl-click on it again takes it back out', s0 && JSON.stringify(s0.v) === JSON.stringify(node));
  await page.evaluate(() => document.querySelector('.hy-draw svg').dispatchEvent(new MouseEvent('click', {bubbles: true}))); await page.waitForTimeout(30);
  check('Tableau: a click on empty space clears the selection and the highlight',
    await page.evaluate(() => window.__host.cleared === 1) && await page.evaluate(() => document.querySelector('.hy-draw').innerHTML) === plain);
  await click(page, 'care_path', 'bill_kind|office>ed'); await page.waitForTimeout(30);
  s0 = await vals(3);
  check('Tableau: a band pick selects exactly the members who made that move', s0 && JSON.stringify(s0.v) === JSON.stringify(band) && band.length < node.length, s0 && s0.v.length);
  // a numeric member id: Tableau matches the field's own values, so numbers go back as numbers
  await page.evaluate(t => { t.data.forEach(r => { r[0] = {value: r[0].value.slice(1), nativeValue: Number(r[0].value.slice(1))}; }); window.__host.table = t;
    delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); }, await page.evaluate(() => JSON.parse(JSON.stringify(window.__host.table))));
  await page.waitForFunction(() => document.body.dataset.drawn);
  await click(page, 'care_node', 'bill_kind|ed'); await page.waitForTimeout(30);
  s0 = await page.evaluate(() => { const x = window.__host.selected[window.__host.selected.length - 1]; return x.sel[0].value; });
  check('Tableau: numeric member ids are selected as numbers, the field\'s own values', s0.length === node.length && s0.every(v => typeof v === 'number') && JSON.stringify(s0.slice().sort((a, b) => a - b)) === JSON.stringify(node.map(m => Number(m.slice(1))).sort((a, b) => a - b)), [s0.length, node.length, s0.slice(0, 5), node.slice(0, 5)]);
  // known-bad: no care setting or specialty on the view
  await page.evaluate(t => { t.columns = t.columns.filter(c => !/Bill kind|Specialty/.test(c.fieldName)); t.columns.forEach((c, i) => { c.index = i; });
    t.data = t.data.map(r => [r[0], r[1], r[2], r[5], r[6], r[7]]); window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); },
    await page.evaluate(() => JSON.parse(JSON.stringify(window.__host.table))));
  await page.waitForFunction(() => document.body.dataset.drawn);
  check('Tableau: a view with no care setting or specialty is refused with what to add', /bill kind \(care setting\) or specialty/.test(await page.evaluate(() => (document.querySelector('.hy-refused') || {}).textContent || '')));
  check('Tableau: no uncaught errors', errors.length === 0, errors);
  await page.close();
}

// ---------------------------------------------------------------- Power BI
function pbivizContent() {
  const dist = path.join(__dirname, 'recipes', 'powerbi', 'dist');
  const file = fs.readdirSync(dist).filter(f => f.endsWith('.pbiviz')).sort().pop();
  const py = 'import json,sys,zipfile;z=zipfile.ZipFile(sys.argv[1]);n=[x for x in z.namelist() if x.endswith(".pbiviz.json")][0];print(z.read(n).decode())';
  return JSON.parse(spawnSync('python3', ['-c', py, path.join(dist, file)], {encoding: 'utf8', maxBuffer: 1 << 26}).stdout);
}
const ROLE = {'Member key': 'member', 'Service date': 'date', Paid: 'paid'};
const pView = card => ({metadata: {columns: [], objects: card ? {view: {card}} : undefined},
  table: {columns: COLS.map(c => ({displayName: c, roles: {[ROLE[c] || 'keys']: true}, type: c === 'Service date' ? {dateTime: true} : {}})), rows: named.map(r => r.slice())}});

async function powerbi(browser) {
  const pkg = pbivizContent();
  // Power BI hands dates over at the viewer's local midnight; east of Greenwich that is the previous UTC day
  const caps = pkg.capabilities.objects.view.properties.card.type.enumeration.map(e => e.value);
  check('Power BI: the format pane lists every flow card after the hybrids', JSON.stringify(caps.slice(-IDS.length)) === JSON.stringify(IDS), caps);
  check('Power BI: the package carries the Flows drawing and its styles', /FlowView/.test(pkg.content.js) && /\.fl-view|\.fl-legend/.test(pkg.content.css));
  const page = await browser.newPage({viewport: {width: 900, height: 620}, deviceScaleFactor: SHOTS ? 2 : 1, timezoneId: 'Asia/Tokyo'});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.setContent(`<!doctype html><html><head><style>${pkg.content.css}</style></head><body style="margin:0"><div id="v" style="width:900px;height:620px"></div></body></html>`);
  await page.evaluate(js => { window.powerbi = {}; (0, eval)(js); }, pkg.content.js);
  await page.evaluate(g => {
    window.__ev = []; window.__sel = [];
    const builder = () => { let row = null; const b = {withTable: (t, i) => { row = i; return b; }, createSelectionId: () => ({row})}; return b; };
    const host = {fetchMoreData: () => false, createSelectionIdBuilder: builder,
      createSelectionManager: () => ({select: (ids, add) => { __sel.push({rows: ids.map(x => x.row), add: !!add}); return Promise.resolve([]); }, clear: () => { __sel.push({clear: true}); return Promise.resolve(); }}),
      eventService: {renderingStarted: () => __ev.push('s'), renderingFinished: () => __ev.push('f'), renderingFailed: (o, r) => __ev.push('failed ' + r)}};
    window.__vis = window.powerbi.visuals.plugins[g].create({element: document.getElementById('v'), host});
  }, pkg.visual.guid);
  const update = dv => page.evaluate(dv => {
    if (dv && dv.table) dv.table.rows.forEach(r => { const [y, m, d] = r[1].split('-').map(Number); r[1] = new Date(y, m - 1, d); });
    window.__vis.update({dataViews: dv ? [dv] : [], viewport: {width: 900, height: 620}, type: 2});
  }, dv);
  for (const id of IDS) {
    await update(pView(id));
    const same = await sameAsStudio(page, id);
    check(`Power BI: ${id} draws exactly what the Flows tab draws from Studio's rows`, same.ok, same);
    if (SHOTS) await page.screenshot({path: path.join(SHOTS, `powerbi-${id}.png`)});
  }
  await update(pView('flow-sankey'));
  const node = await studioMembers(page, 'care_node', 'bill_kind|ed');
  const want = new Set(node), rowsOf = named.map((r, i) => want.has(r[0]) ? i : -1).filter(i => i >= 0);
  check('Power BI: the node exists to pick', await click(page, 'care_node', 'bill_kind|ed'));
  await click(page, 'care_node', 'bill_kind|office', true);
  await page.evaluate(() => document.querySelector('.hy-draw svg').dispatchEvent(new MouseEvent('click', {bubbles: true})));
  const sel = await page.evaluate(() => window.__sel);
  check('Power BI: a node pick selects exactly the rows of its members (and no others)', sel[0] && !sel[0].add && JSON.stringify(sel[0].rows) === JSON.stringify(rowsOf) && rowsOf.length < named.length, sel[0] && sel[0].rows.length);
  check('Power BI: a ctrl-click selects both nodes\' rows as one set (no toggling ids)', sel[1] && sel[1].add === false && sel[1].rows.length > sel[0].rows.length);
  check('Power BI: a click on empty space clears the selection', sel[2] && sel[2].clear === true);
  check('Power BI: no uncaught errors and no failed renders', errors.length === 0 && !(await page.evaluate(() => __ev.some(e => e.startsWith('failed')))), errors);
  await page.close();
}

// reshaping edge cases, no host needed
function reshaping() {
  global.window = global; const F = require(process.env.FLOW_ROWS_JS || path.join(__dirname, 'core', 'flow_rows.js'));
  const roles = {member: 'M', service_date: 'D', paid: 'P', bill_kind: 'B', claim: 'C', status: 'S'};
  const absent = F.toFlowRows([{M: 'a', D: '2025-03-05'}], {member: 'M', service_date: 'D'});
  check('reshaping: a missing node role is refused before drawing', absent.rows === null &&
    /bill kind .* or specialty/.test(absent.refused), absent);
  const r = F.toFlowRows([{M: 'a', D: '2025-03-05', P: 1, B: null, C: 'x'}, {M: 'a', D: '2025-03-05', P: 1, B: '%null%', C: 'w'},
    {M: 'a', D: '2025-03-06', P: 2, B: 'ED', C: 'y'}, {M: 'a', D: '2025-03-06', P: 3.5, B: 'ED', C: 'y'}], roles);
  check('reshaping: a blank care setting is no node (never a node named "null"), and a note says so',
    r.rows.filter(x => x.bill_kind != null).every(x => x.bill_kind === 'ED') && r.rows.filter(x => x.bill_kind == null).length === 2 && r.notes.some(t => /^2 claim\(s\) have no bill kind/.test(t)), r);
  check('reshaping: rows sharing a claim id are one claim with paid summed', r.rows.filter(x => x.chain === 'y').length === 1 && r.rows.find(x => x.chain === 'y').paid === 550 && r.notes.some(t => /^1 row\(s\) share a claim id/.test(t)), r.rows);
}

(async () => {
  reshaping();
  if (failed.length) process.exit(1);
  const browser = await chromium.launch();
  try { await tableau(browser); if (process.env.FLOWS_HOST !== 'tableau') await powerbi(browser); } finally { await browser.close(); }
  console.log(`${n - failed.length}/${n} flow checks passed`);
  process.exit(failed.length || !n ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
