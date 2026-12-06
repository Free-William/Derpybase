// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The built plugins, run in a real browser against mocked hosts: Tableau's Extensions API (a worksheet with a visual
// specification and summary data) and Power BI's visual host (the packaged .pbiviz, loaded the way Power BI loads it,
// handed table data views). The rows are the demo warehouse's own SQL output (fixtures/rows.json).
//   python3 build.py powerbi && node test_hosts.js [--shots DIR]   (the test builds tableau/dist itself)
// Needs Playwright with Chromium. Exits non-zero on any failure, or if none ran.
'use strict';
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const {chromium} = require('playwright');
const FIX = require('./fixtures/rows.json').rows;
const M = 'Paid amount (settled)';
const SHOTS = process.argv.includes('--shots') ? process.argv[process.argv.indexOf('--shots') + 1] : null;
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const count = st => FIX.filter(r => r[M + ' state'] === st).length;

// what every host must show for the fixture: one mark per row, a badge per partial, a ring per no-result below the plot
async function drawn(page) {
  return page.evaluate(() => {
    const svg = document.querySelector('svg');
    const marks = [...document.querySelectorAll('[data-dv]')];
    const rings = [...document.querySelectorAll('circle.dv-none')].map(c => +c.getAttribute('cy'));
    const pts = marks.filter(m => m.tagName === 'circle' && !m.classList.contains('dv-none')).map(c => +c.getAttribute('cy'));
    const d = window.__derpy;
    return {svg: !!svg, marks: marks.length, badges: document.querySelectorAll('.dv-badge').length, rings: rings.length,
      ringsBelow: rings.length > 0 && Math.min(...rings) > Math.max(-1e9, ...pts), notes: [...document.querySelectorAll('.dp-notes div, .dp-empty div')].map(e => e.textContent),
      refused: (document.querySelector('.dp-refused') || {}).textContent || null,
      cells: d && d.frame ? d.frame.cells.map(c => ({x: c.kv.x, c: c.kv.c, v: c.v.m0, st: c.st.m0, held: c.held.m0 || 0})) : null,
      mark: d && d.spec ? d.spec.mark : null, axis: [...document.querySelectorAll('svg text')].map(t => t.textContent).filter(t => /\d/.test(t)),
      legendFits: (() => { const r = document.querySelector('.dp-root') || document.body; return r.scrollHeight <= r.clientHeight + 1 || r === document.body; })()};
  });
}
function sameAsSql(cells, rows = FIX) {
  if (!cells || cells.length !== rows.length) return false;
  const W = {confirmed: 'ok', partial: 'partial', 'no eligible result': 'none', 'confirmed zero': 'zero'};
  return rows.every(r => { const c = cells.find(z => z.x === r['Service month'] && z.c === r.Payer); const st = W[r[M + ' state']];
    return c && c.st === st && (st === 'none' ? c.v == null : Math.abs(c.v - r[M]) < 1e-9) && c.held === (r[M + ' held'] || 0); });
}

// ---------------------------------------------------------------- Tableau: a mocked Extensions API
const TABLEAU_MOCK = `(() => {
  const S = window.__host = {rows: null, spec: null, released: 0, handlers: {}, fail: null, settings: {}};
  const ws = {
    getVisualSpecificationAsync: async () => S.spec,
    getSummaryDataReaderAsync: async () => { if (S.fail) throw new Error(S.fail);
      return {totalRowCount: (S.table.data || []).length, columns: S.table.columns, getAllPagesAsync: async () => { if (!(S.table.data || []).length) throw new Error('invalid-parameter: 0 is invalid value for range: [0..0]'); return S.table; }, releaseAsync: async () => { S.released++; }}; },
    addEventListener: (t, f) => { (S.handlers[t] = S.handlers[t] || []).push(f); return () => {}; },
  };
  window.tableau = {TableauEventType: {SummaryDataChanged: 'summary-data-changed'},
    extensions: {initializeAsync: async () => {}, worksheetContent: {worksheet: ws}, settings: {get: k => S.settings[k]}}};
})();`;
const tSpec = enc => ({activeMarksSpecificationIndex: 0, marksSpecifications: [{encodings: enc.map(([id, name]) => ({id, field: {name}}))}]});
const FULL_ENC = [['x', 'Service month'], ['color', 'Payer'], ['y', M]];
function tTable(rows, withStates = true) {
  const cols = ['Service month', 'Payer', `SUM(${M})`].concat(withStates ? [`ATTR(${M} state)`, `SUM(${M} held)`] : []);
  return {columns: cols.map((fieldName, index) => ({fieldName, index})),
    data: rows.map(r => [r['Service month'], r.Payer, r[M]].concat(withStates ? [r[M + ' state'], r[M + ' held']] : []).map((v, i) => ({value: v == null ? '%null%' : String(v), nativeValue: v, formattedValue: i === 2 && v != null ? '$' + v.toLocaleString('en-US') : String(v)})))};
}

// Tableau Desktop's manifest content model (its own error text, FD722608, BEAST-Claude 535): this order, author with an
// email, and an icon. Desktop refuses the .trex outright otherwise, which no mock host would show.
function manifestOk(file) {
  const x = fs.readFileSync(file, 'utf8'), body = (/<worksheet-extension[^>]*>([\s\S]*?)<\/worksheet-extension>/.exec(x) || [])[1] || '';
  const tags = [...body.matchAll(/^\s{4}<([a-z-]+)/gm)].map(m => m[1]);
  const order = ['default-locale', 'name', 'description', 'author', 'min-api-version', 'source-location', 'icon', 'permissions', 'context-menu', 'disable-sorting-ui', 'encoding'];
  const idx = tags.map(t => order.indexOf(t));
  return idx.every((v, i) => v >= 0 && (i === 0 || v >= idx[i - 1])) && ['default-locale', 'name', 'description', 'author', 'min-api-version', 'source-location', 'icon'].every(t => tags.includes(t))
    && /<author[^>]*\semail="[^"]+"/.test(x) && /<icon>[A-Za-z0-9+\/=]{100,}<\/icon>/.test(x);
}
for (const f of [path.join(__dirname, 'tableau', 'derpy-states.trex'), path.join(__dirname, 'recipes', 'tableau', 'derpy-hybrids.trex')])
  check(`Tableau manifest ${path.basename(f)} follows Desktop's content model (author email, icon, order)`, manifestOk(f));

async function tableau(browser) {
  // tableau/dist is build output (gitignored), so a fresh checkout has none and the page would 404 and never draw.
  // Build it from the sources here; the Extensions API library is the mock below, so no --lib is needed.
  const built = spawnSync('python3', [path.join(__dirname, 'build.py'), 'tableau'], {encoding: 'utf8'});
  if (built.status !== 0) throw new Error('build.py tableau failed: ' + built.stderr);
  const dist = path.join(__dirname, 'tableau', 'dist');
  const page = await browser.newPage({viewport: {width: 720, height: 380}, deviceScaleFactor: SHOTS ? 2 : 1});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.route('http://derpy.test/**', r => {
    const f = new URL(r.request().url()).pathname.slice(1);
    if (f === 'tableau.extensions.1.latest.js') return r.fulfill({body: TABLEAU_MOCK, contentType: 'text/javascript'});
    const p = path.join(dist, f);
    return fs.existsSync(p) ? r.fulfill({path: p}) : r.fulfill({status: 404});
  });
  await page.addInitScript(([spec, table]) => { window.__seed = {spec, table}; }, [tSpec(FULL_ENC), tTable(FIX)]);
  await page.addInitScript(() => { document.addEventListener('DOMContentLoaded', () => { Object.assign(window.__host, window.__seed); }); });
  await page.goto('http://derpy.test/index.html');
  await page.waitForFunction(() => document.body.dataset.drawn || window.__derpyError);
  let d = await drawn(page);
  check('Tableau: draws the warehouse rows, one mark each', d.svg && d.marks === FIX.length);
  check('Tableau: values, states and held counts equal the SQL', sameAsSql(d.cells));
  check('Tableau: a badge per partial value', d.badges === count('partial'));
  check('Tableau: a ring per no-result, below the plot, never on the zero line', d.rings === count('no eligible result') && d.ringsBelow);
  check('Tableau: a line over months', d.mark === 'line');
  check("Tableau: the axis uses the host's currency, with short labels", d.axis.includes('$100K') && !d.axis.includes('100000'));
  check('Tableau: the summary data reader is released', await page.evaluate(() => window.__host.released) >= 1);
  if (SHOTS) await page.screenshot({path: path.join(SHOTS, 'tableau-viz-extension.png')});

  // a filter (or row-level security) changes the summary data: Tableau fires SummaryDataChanged, the chart follows
  const one = FIX.filter(r => r.Payer === FIX[0].Payer);
  await page.evaluate(t => { window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); }, tTable(one));
  await page.waitForFunction(() => document.body.dataset.drawn);
  d = await drawn(page);
  check('Tableau: redraws with exactly the rows the host now allows', d.marks === one.length && sameAsSql(d.cells, one));

  // an empty sheet (no fields placed yet): Desktop has no page 0 to read, so the extension must not ask for one (535)
  await page.evaluate(t => { window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); }, tTable([]));
  await page.waitForTimeout(400);
  const emptyText = await page.evaluate(() => document.body.innerText);
  check('Tableau: an empty sheet never shows a range error', !/invalid-parameter|Could not draw/.test(emptyText));

  // known-bad: the state field left off the worksheet
  await page.evaluate(t => { window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); }, tTable(FIX, false));
  await page.waitForFunction(() => document.body.dataset.drawn);
  d = await drawn(page);
  check('Tableau: no state field shows a note naming the field to add', d.notes.some(t => /Paid amount \(settled\) state/.test(t)));

  // known-bad: nothing on the measure encoding
  await page.evaluate(([s, t]) => { window.__host.spec = s; window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); }, [tSpec([['x', 'Service month']]), tTable(FIX)]);
  await page.waitForFunction(() => document.body.dataset.drawn);
  d = await drawn(page);
  check('Tableau: an empty measure encoding prompts instead of crashing', !d.svg && d.notes.some(t => /Put a field/.test(t)));

  // known-bad: the host refuses the data (no Download Summary Data permission)
  await page.evaluate(s => { window.__host.spec = s; window.__host.fail = 'Permission denied: summary data'; window.__host.handlers['summary-data-changed'].forEach(f => f()); }, tSpec(FULL_ENC));
  await page.waitForFunction(() => window.__derpyError);
  d = await drawn(page);
  check('Tableau: a refused read says so in the chart area', /Could not draw: Permission denied/.test(d.refused || ''));
  check('Tableau: no uncaught errors', errors.length === 0);
  if (errors.length) console.log(errors);
  await page.close();
}

// ---------------------------------------------------------------- Power BI: the packaged visual in a stub host
function pbivizContent() {
  const dist = path.join(__dirname, 'powerbi', 'dist');
  const file = fs.readdirSync(dist).filter(f => f.endsWith('.pbiviz')).sort().pop();
  const py = 'import json,sys,zipfile;z=zipfile.ZipFile(sys.argv[1]);n=[x for x in z.namelist() if x.endswith(".pbiviz.json")][0];print(z.read(n).decode())';
  const out = spawnSync('python3', ['-c', py, path.join(dist, file)], {encoding: 'utf8', maxBuffer: 1 << 26});
  return JSON.parse(out.stdout);
}
const pCols = (withStates = true) => [{displayName: 'Service month', roles: {x: true}}, {displayName: 'Payer', roles: {color: true}}, {displayName: M, roles: {y: true}, format: '\\$#,0.00'}]
  .concat(withStates ? [{displayName: M + ' state', roles: {states: true}}, {displayName: M + ' held', roles: {states: true}}] : []);
const pView = (rows, o = {}) => ({metadata: {columns: [], objects: o.mark ? {view: {mark: o.mark}} : undefined},
  table: {columns: o.columns || pCols(o.states !== false), rows: rows.map(r => [r['Service month'], r.Payer, r[M]].concat(o.states !== false ? [r[M + ' state'], r[M + ' held']] : []))}});

async function powerbi(browser) {
  const pkg = pbivizContent();
  const page = await browser.newPage({viewport: {width: 720, height: 380}, deviceScaleFactor: SHOTS ? 2 : 1});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.setContent(`<!doctype html><html><head><style>${pkg.content.css}</style></head><body style="margin:0"><div id="v" style="width:720px;height:380px"></div></body></html>`);
  await page.evaluate(js => { window.powerbi = {}; (0, eval)(js); }, pkg.content.js);
  check('Power BI: the package registers its visual the way Power BI loads it', await page.evaluate(g => !!(window.powerbi.visuals && window.powerbi.visuals.plugins[g]), pkg.visual.guid));
  await page.evaluate(g => {
    const ev = window.__ev = [];
    window.__more = [];
    const host = {fetchMoreData: agg => { window.__more.push(agg); return window.__moreOk; }, eventService: {renderingStarted: () => ev.push('started'), renderingFinished: () => ev.push('finished'), renderingFailed: (o, r) => ev.push('failed ' + r)}};
    window.__vis = window.powerbi.visuals.plugins[g].create({element: document.getElementById('v'), host});
  }, pkg.visual.guid);
  const update = (dv) => page.evaluate(dv => { window.__vis.update({dataViews: dv ? [dv] : [], viewport: {width: 720, height: 380}, type: 2}); }, dv);
  await update(pView(FIX));
  let d = await drawn(page);
  check('Power BI: draws the warehouse rows, one mark each', d.svg && d.marks === FIX.length);
  check('Power BI: values, states and held counts equal the SQL', sameAsSql(d.cells));
  check('Power BI: a badge per partial value', d.badges === count('partial'));
  check('Power BI: a ring per no-result, below the plot', d.rings === count('no eligible result') && d.ringsBelow);
  check("Power BI: the axis uses the column's currency format, with short labels", d.axis.includes('$100K'));
  check('Power BI: the chart and its legend fit the visual', d.legendFits);
  check('Power BI: tells the host rendering started and finished', (await page.evaluate(() => window.__ev.join())) === 'started,finished');
  if (SHOTS) await page.screenshot({path: path.join(SHOTS, 'powerbi-custom-visual.png')});

  // more rows than one window: the visual asks for the rest, then draws all of them; if Power BI refuses, it says so
  const seg = rows => Object.assign(pView(rows), {metadata: {columns: [], segment: {}}});
  await page.evaluate(() => { window.__moreOk = true; });
  await update(seg(FIX.slice(0, 20)));
  const waiting = await page.evaluate(() => ({text: document.querySelector('.dp-root').textContent, asked: window.__more.slice()}));
  check('Power BI: a segmented data view asks for the rest (combined) instead of drawing part of it', waiting.asked.join() === 'true' && /Loading rows: 20/.test(waiting.text));
  await update(pView(FIX));
  d = await drawn(page);
  check('Power BI: all rows drawn once they arrive', d.marks === FIX.length);
  await page.evaluate(() => { window.__moreOk = false; });
  await update(seg(FIX.slice(0, 20)));
  d = await drawn(page);
  check('Power BI: rows Power BI will not send are reported, not silently dropped', d.marks === 20 && d.notes.some(t => /first 20 rows/.test(t)));

  await update(pView(FIX, {mark: 'bar'}));
  d = await drawn(page);
  const fm = await page.evaluate(() => window.__vis.getFormattingModel());
  check('Power BI: the format pane choice switches the chart, and the pane shows it', d.mark === 'bar' && fm.cards[0].groups[0].slices[0].control.properties.value === 'bar');

  await update(pView(FIX, {states: false}));
  d = await drawn(page);
  check('Power BI: no state field shows a note naming the field to add', d.notes.some(t => /Paid amount \(settled\) state/.test(t)));
  await update(null);
  d = await drawn(page);
  check('Power BI: no data yet prompts instead of crashing', !d.svg && d.notes.some(t => /Put a field/.test(t)));
  check('Power BI: no uncaught errors and no failed renders', errors.length === 0 && !(await page.evaluate(() => window.__ev.some(e => e.startsWith('failed')))));
  if (errors.length) console.log(errors);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try { await tableau(browser); await powerbi(browser); } finally { await browser.close(); }
  console.log(`${n - failed.length}/${n} host checks passed`);
  process.exit(failed.length || !n ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
