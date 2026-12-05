// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Studio's hybrid cards inside the plugins, against mocked hosts. The rows are the gallery's own (semantic-layer/ux/
// hybrids/rows.json), handed over the way each host hands them: Tableau summary data (aggregate column names, Dates as
// native values) and a Power BI table data view (roles). Every card must draw the same picture inside the host as it
// draws in the gallery on the same rows at the same size: the markup is compared, not just "something drew".
//   python3 build.py tableau-hybrids && python3 build.py powerbi-hybrids && node test_hybrids.js [--shots DIR]
'use strict';
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const {chromium} = require('playwright');
const HYB = path.join(__dirname, '..', '..', 'semantic-layer', 'ux', 'hybrids');
const D = JSON.parse(fs.readFileSync(path.join(HYB, 'rows.json'), 'utf8'));
const SHOTS = process.argv.includes('--shots') ? process.argv[process.argv.indexOf('--shots') + 1] : null;
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };

// the gallery's rows, as named fields: what a worksheet or report built on the same claims would show
const COLS = ['Member key', 'Service date', 'Paid', 'Provider', 'Practice', 'Specialty', 'Payer', 'Dx', 'Dx description', 'Bill kind', 'Held', 'Claim id'];
const named = D.rows.map((a, i) => [D.dict.member_key[a[3]], `${D.months[a[5]]}-${String(a[6]).padStart(2, '0')}`, a[7], D.dict.provider[a[0]], D.dict.practice[a[1]],
  D.dict.specialty[a[2]], D.dict.payer[a[4]], D.dict.dx[a[8]], D.dxdesc[a[8]], D.dict.bill_kind[a[9]], a[10], 'C' + String(i).padStart(4, '0')]);

// in the page: draw the card the gallery's way into a box the same size as the plugin's, and compare the markup
async function sameAsGallery(page, id) {
  return page.evaluate(([data, id]) => {
    const drawn = document.querySelector('.hy-draw'); if (!drawn) return {ok: false, why: 'no drawing area'};
    const mine = drawn.querySelector('svg'), w = drawn.clientWidth, h = drawn.clientHeight;
    const markup = mine ? mine.innerHTML : drawn.innerHTML;
    const ref = document.createElement('div'); ref.style.cssText = `position:absolute;left:-9999px;top:0;width:${w}px;height:${h}px`; document.body.appendChild(ref);
    const K = HK.init(data); HYBRIDS.find(x => x.id === id).render(ref, K);
    const theirs = ref.querySelector('svg'); const refMarkup = theirs ? theirs.innerHTML : ref.innerHTML; ref.remove();
    return {ok: markup.length > 200 && markup === refMarkup, len: markup.length, refLen: refMarkup.length, w, h};
  }, [D, id]);
}

const TABLEAU_MOCK = `(() => {
  const S = window.__host = {released: 0, handlers: {}, settings: {}, saved: 0};
  const ws = {
    getVisualSpecificationAsync: async () => S.spec,
    getSummaryDataReaderAsync: async () => ({totalRowCount: (S.table.data || []).length, columns: S.table.columns, getAllPagesAsync: async () => { if (!(S.table.data || []).length) throw new Error('invalid-parameter: 0 is invalid value for range: [0..0]'); return S.table; }, releaseAsync: async () => { S.released++; }}),
    addEventListener: (t, f) => { (S.handlers[t] = S.handlers[t] || []).push(f); return () => {}; },
  };
  window.tableau = {TableauEventType: {SummaryDataChanged: 'summary-data-changed'},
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
  ...['Provider', 'Practice', 'Specialty', 'Payer', 'Dx', 'Bill kind', 'Claim id'].map(name => ({id: 'keys', field: {name}}))]}]};

async function tableau(browser, ids) {
  const dist = path.join(__dirname, 'recipes', 'tableau', 'dist');
  const page = await browser.newPage({viewport: {width: 900, height: 620}, deviceScaleFactor: SHOTS ? 2 : 1});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.route('http://derpy.test/**', r => {
    const f = new URL(r.request().url()).pathname.slice(1);
    if (f === 'tableau.extensions.1.latest.js') return r.fulfill({body: TABLEAU_MOCK, contentType: 'text/javascript'});
    const p = path.join(dist, f); return fs.existsSync(p) ? r.fulfill({path: p}) : r.fulfill({status: 404});
  });
  // Tableau hands dates over as Date objects
  await page.addInitScript(([spec, table]) => {
    table.data.forEach(r => r.forEach(d => { if (d.nativeValue && d.nativeValue.__date) d.nativeValue = new Date(d.nativeValue.__date + 'T00:00:00Z'); }));
    window.__seed = {spec, table};
    document.addEventListener('DOMContentLoaded', () => Object.assign(window.__host, window.__seed));
  }, [tSpec, tTable()]);
  await page.goto('http://derpy.test/hybrids.html');
  await page.waitForFunction(() => document.body.dataset.drawn || window.__derpyError);
  const first = await page.evaluate(() => ({card: window.__derpy.card.id, rows: window.__derpy.rows, notes: window.__derpy.notes, roles: window.__derpy.roles}));
  check('Tableau hybrids: every claim row arrives and every role is matched from the wells and the names', first.rows === D.rows.length && first.notes.length === 0 && first.roles.member === 'Member key' && first.roles.paid === 'SUM(Paid)' && first.roles.claim === 'Claim id');
  for (const id of ids) {
    await page.evaluate(id => { delete document.body.dataset.drawn; const s = document.querySelector('.hy-bar select'); s.value = id; s.dispatchEvent(new Event('change')); }, id);
    await page.waitForFunction(() => document.body.dataset.drawn || window.__derpyError);
    await page.waitForTimeout(80);
    const same = await sameAsGallery(page, id);
    check(`Tableau hybrids: ${id} draws exactly the gallery's picture`, same.ok);
    if (!same.ok) console.log('  ', id, same);
    if (SHOTS) await page.screenshot({path: path.join(SHOTS, `tableau-${id}.png`)});
  }
  check('Tableau hybrids: the card chosen is saved in the workbook settings', await page.evaluate(id => window.__host.settings.hybrid === id && window.__host.saved > 0, ids[ids.length - 1]));
  // known-bad: four payers (the cards draw three colour bands); no member field
  await page.evaluate(t => { t.data.push(t.data[0].map((d, i) => i === 6 ? {value: 'ZZ', nativeValue: 'ZZ'} : d)); window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); },
    await page.evaluate(() => JSON.parse(JSON.stringify(window.__host.table, (k, v) => v))));
  await page.waitForFunction(() => document.body.dataset.drawn);
  check('Tableau hybrids: a fourth payer is refused with the reason, not drawn wrong', /4 payers/.test(await page.evaluate(() => (document.querySelector('.hy-refused') || {}).textContent || '')));
  await page.evaluate(([s, t]) => { window.__host.spec = s; window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); },
    [{marksSpecifications: [{encodings: []}]}, {columns: [{fieldName: 'Provider', index: 0}], data: [[{value: 'A', nativeValue: 'A'}]]}]);
  await page.waitForFunction(() => document.body.dataset.drawn);
  check('Tableau hybrids: no member, date or paid asks for them instead of crashing', /Put member, service date, paid/.test(await page.evaluate(() => (document.querySelector('.hy-refused') || {}).textContent || '')));
  check('Tableau hybrids: no uncaught errors', errors.length === 0);
  if (errors.length) console.log(errors);
  await page.close();
}

// ---------------------------------------------------------------- Power BI: the packaged hybrids visual in a stub host
function pbivizContent() {
  const dist = path.join(__dirname, 'recipes', 'powerbi', 'dist');
  const file = fs.readdirSync(dist).filter(f => f.endsWith('.pbiviz')).sort().pop();
  const py = 'import json,sys,zipfile;z=zipfile.ZipFile(sys.argv[1]);n=[x for x in z.namelist() if x.endswith(".pbiviz.json")][0];print(z.read(n).decode())';
  return JSON.parse(spawnSync('python3', ['-c', py, path.join(dist, file)], {encoding: 'utf8', maxBuffer: 1 << 26}).stdout);
}
const ROLE = {'Member key': 'member', 'Service date': 'date', Paid: 'paid'};
const pView = (card, rows = named, o = {}) => ({metadata: {columns: [], objects: card ? {view: {card}} : undefined, segment: o.segment},
  table: {columns: COLS.map(c => ({displayName: c, roles: {[ROLE[c] || 'keys']: true}, type: c === 'Service date' ? {dateTime: true} : {}})), rows: rows.map(r => r.slice())}});

async function powerbi(browser, ids) {
  const pkg = pbivizContent();
  const caps = pkg.capabilities.objects.view.properties.card.type.enumeration.map(e => e.value);
  check('Power BI hybrids: the format pane lists every card, in the gallery order, then the flow cards', JSON.stringify(caps.slice(0, ids.length)) === JSON.stringify(ids) && caps.slice(ids.length).every(c => c.startsWith('flow-')));
  const page = await browser.newPage({viewport: {width: 900, height: 620}, deviceScaleFactor: SHOTS ? 2 : 1});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.setContent(`<!doctype html><html><head><style>${pkg.content.css}</style></head><body style="margin:0"><div id="v" style="width:900px;height:620px"></div></body></html>`);
  await page.evaluate(js => { window.powerbi = {}; (0, eval)(js); }, pkg.content.js);
  await page.evaluate(g => {
    window.__ev = []; window.__more = [];
    const host = {fetchMoreData: a => { window.__more.push(a); return false; }, createSelectionManager: () => ({select: () => Promise.resolve([]), clear: () => Promise.resolve()}), eventService: {renderingStarted: () => __ev.push('s'), renderingFinished: () => __ev.push('f'), renderingFailed: (o, r) => __ev.push('failed ' + r)}};
    window.__vis = window.powerbi.visuals.plugins[g].create({element: document.getElementById('v'), host});
  }, pkg.visual.guid);
  const update = dv => page.evaluate(dv => {
    if (dv && dv.table) dv.table.rows.forEach(r => { r[1] = new Date(r[1] + 'T00:00:00Z'); });   // Power BI hands dates over as Date objects
    window.__vis.update({dataViews: dv ? [dv] : [], viewport: {width: 900, height: 620}, type: 2});
  }, dv);
  for (const id of ids) {
    await update(pView(id));
    await page.waitForTimeout(80);
    const same = await sameAsGallery(page, id);
    check(`Power BI hybrids: ${id} draws exactly the gallery's picture`, same.ok);
    if (!same.ok) console.log('  ', id, same);
    if (SHOTS) await page.screenshot({path: path.join(SHOTS, `powerbi-${id}.png`)});
  }
  await update(pView(null));
  check('Power BI hybrids: with no card chosen, the first card draws', await page.evaluate(id => window.__derpy.card.id === id, ids[0]));
  await update(pView(ids[0], named.slice(0, 300), {segment: {}}));
  check('Power BI hybrids: rows Power BI will not send are reported', await page.evaluate(() => [...document.querySelectorAll('.hy-notes div')].some(d => /first 300 rows/.test(d.textContent))));
  await update(null);
  check('Power BI hybrids: no data yet asks for member, date and paid', /Put member, service date, paid/.test(await page.evaluate(() => (document.querySelector('.hy-refused') || {}).textContent || '')));
  check('Power BI hybrids: no uncaught errors and no failed renders', errors.length === 0 && !(await page.evaluate(() => __ev.some(e => e.startsWith('failed')))));
  if (errors.length) console.log(errors);
  await page.close();
}

(async () => {
  const ids = JSON.parse(fs.readFileSync(path.join(HYB, 'order.json'), 'utf8')).filter(id => !id.startsWith('scene-'));   // pipeline scenes draw pipeline facts, not claim rows
  const browser = await chromium.launch();
  try { await tableau(browser, ids); await powerbi(browser, ids); } finally { await browser.close(); }
  console.log(`${n - failed.length}/${n} hybrid checks passed`);
  process.exit(failed.length || !n ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
