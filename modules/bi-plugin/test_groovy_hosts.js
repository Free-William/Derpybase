// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Groovy inside the two hosts, in a real browser with mocked hosts: the Tableau viz extension (built dist, a mocked
// Extensions API handing over summary data) and the packaged Power BI visual (its own JS and CSS from the .pbiviz,
// created the way Power BI creates it). The song's notes are the host's rows; the shipped song sent through a host must
// play as the same song, a redraw that keeps the notes must keep the beat going, a filter while it plays must not stop
// it, sound must wait for a click, and a host with no sound engine must still play visually and say so.
//   python3 build.py powerbi-groovy && node test_groovy_hosts.js [--shots DIR]     (the test builds the Tableau dist)
'use strict';
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const {chromium} = require('playwright');
const SHOTS = process.argv.includes('--shots') ? process.argv[process.argv.indexOf('--shots') + 1] : null;
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };

const built = spawnSync('python3', [path.join(__dirname, 'build.py'), 'tableau-groovy'], {encoding: 'utf8'});
if (built.status !== 0) throw new Error('build.py tableau-groovy failed: ' + built.stderr);
const SHIPPED = require('../groovy/toyview.js').SHIPPED;
const NOTES = SHIPPED.notes;
const nk = x => [x.pattern, x.channel, x.step, x.pitch || '', +x.semi || 0, +(x.gate || 1), +(x.chance || 1), +(x.ratchet || 1)].join('|');
const wantKey = NOTES.map(nk).sort().join(',');

// ---------------------------------------------------------------- Tableau: a mocked Extensions API
const TABLEAU_MOCK = `(() => {
  const S = window.__host = {table: null, spec: null, handlers: {}, released: 0};
  const ws = {
    getVisualSpecificationAsync: async () => S.spec,
    getSummaryDataReaderAsync: async () => ({totalRowCount: (S.table.data || []).length, columns: S.table.columns,
      getAllPagesAsync: async () => { if (!(S.table.data || []).length) throw new Error('invalid-parameter: 0 is invalid value for range: [0..0]'); return S.table; },
      releaseAsync: async () => { S.released++; }}),
    addEventListener: (t, f) => { (S.handlers[t] = S.handlers[t] || []).push(f); return () => {}; },
  };
  window.tableau = {TableauEventType: {SummaryDataChanged: 'summary-data-changed'},
    extensions: {initializeAsync: async () => {}, worksheetContent: {worksheet: ws}, settings: {get: () => undefined}}};
})();`;
const ENC = [['details', 'Pattern'], ['channel', 'Channel'], ['step', 'Step'], ['details', 'Pitch'], ['velocity', 'Velocity'], ['details', 'semi'], ['details', 'gate'], ['details', 'chance'], ['details', 'ratchet']];
const tSpec = enc => ({activeMarksSpecificationIndex: 0, marksSpecifications: [{encodings: enc.map(([id, name]) => ({id, field: {name}}))}]});
// what Tableau hands over: the measure aggregated (AVG), dimensions as text, a blank pitch as Null
function tTable(notes) {
  const cols = ['Pattern', 'Channel', 'Step', 'Pitch', 'AVG(Velocity)', 'semi', 'gate', 'chance', 'ratchet'];
  return {columns: cols.map((fieldName, index) => ({fieldName, index})),
    data: notes.map(x => [x.pattern, x.channel, +x.step, x.pitch || null, +x.velocity, x.semi === undefined ? null : +x.semi, x.gate === undefined ? null : +x.gate, x.chance === undefined ? null : +x.chance, x.ratchet === undefined ? null : +x.ratchet].map(v => ({value: v == null ? '%null%' : String(v), nativeValue: v, formattedValue: String(v)})))};
}
async function state(page) {
  return page.evaluate(() => {
    const r = window.__groovy, s = r && r.toy ? r.toy.state : null;
    return {s, cells: document.querySelectorAll('.tv-cell').length, on: document.querySelectorAll('.tv-cell.on').length,
      bar: (document.querySelector('.rh-bar') || {}).textContent || '', refused: (document.querySelector('.rh-refused') || {}).textContent || null,
      said: [...document.querySelectorAll('.rh-said li')].map(l => l.textContent), sound: (document.querySelector('.tv-note') || {}).textContent, srcText: (document.querySelector('.rh-src') || {}).textContent || '',
      key: r && r.tables ? r.tables.notes.map(x => [x.pattern, x.channel, x.step, x.pitch || '', +x.semi || 0, +(x.gate || 1), +(x.chance || 1), +(x.ratchet || 1)].join('|')).sort().join(',') : ''};
  });
}
const fire = (page, t, s) => page.evaluate(([t, s]) => { if (s) window.__host.spec = s; window.__host.table = t; delete document.body.dataset.drawn; window.__host.handlers['summary-data-changed'].forEach(f => f()); }, [t, s]);

async function tableau(browser, {noAudio = false} = {}) {
  const dist = path.join(__dirname, 'groovy', 'tableau', 'dist');
  const page = await browser.newPage({viewport: {width: 900, height: 460}, deviceScaleFactor: SHOTS ? 2 : 1});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.route('http://derpy.test/**', r => {
    const f = new URL(r.request().url()).pathname.slice(1);
    if (f === 'tableau.extensions.1.latest.js') return r.fulfill({body: TABLEAU_MOCK, contentType: 'text/javascript'});
    const p = path.join(dist, f);
    return fs.existsSync(p) ? r.fulfill({path: p}) : r.fulfill({status: 404});
  });
  if (noAudio) await page.addInitScript(() => { delete window.AudioContext; delete window.webkitAudioContext; });
  await page.addInitScript(([spec, table]) => { window.__seed = {spec, table}; }, [tSpec(ENC), tTable(NOTES)]);
  await page.addInitScript(() => { document.addEventListener('DOMContentLoaded', () => { Object.assign(window.__host, window.__seed); }); });
  await page.goto('http://derpy.test/groovy.html');
  await page.waitForFunction(() => document.body.dataset.drawn || window.__derpyError);
  let d = await state(page);
  const T = noAudio ? 'Tableau (no sound engine)' : 'Tableau';
  if (noAudio) {
    check(`${T}: says the beat plays visually`, /Visual only/.test(d.sound));
    await page.click('.tv-play');
    await page.waitForFunction(() => window.__groovy.toy.state.step > 2, null, {timeout: 8000}).catch(() => {});
    d = await state(page);
    check(`${T}: still plays, steps advancing`, d.s.playing && d.s.step > 2 && d.s.sound === 'none');
    check(`${T}: no uncaught errors`, errors.length === 0);
    if (errors.length) console.log(errors);
    await page.close();
    return;
  }
  check(`${T}: the worksheet's rows are the song's notes, all of them, step dials included`, d.key === wantKey && d.s.notes === NOTES.length);
  check(`${T}: the grid draws every channel`, d.cells > 0 && d.s.channels === SHIPPED.channels.length);
  check(`${T}: nothing refused for the shipped song`, d.refused === null && d.said.length === 0);
  check(`${T}: sound waits for a click, and says so once`, d.s.sound === 'none' && !d.s.playing && /Click to turn sound on/.test(d.sound) && !(await page.evaluate(() => !!document.querySelector('.rh-sound'))));
  check(`${T}: plays the whole song by default`, d.s.mode === 'song');
  if (SHOTS) await page.screenshot({path: path.join(SHOTS, 'groovy-tableau.png')});

  await page.click('.tv-play');
  await page.waitForFunction(() => window.__groovy.toy.state.step > 2, null, {timeout: 8000}).catch(() => {});
  await page.waitForTimeout(900);
  d = await state(page);
  check(`${T}: a click starts sound (the browser's AudioContext runs) and the beat`, d.s.playing && d.s.sound === 'running' && d.s.step >= 0 && /^Sound on\.?$/.test(d.sound));
  await page.evaluate(() => { window.__ctx1 = window.__groovy.toy.state.sound; });
  const toy1 = await page.evaluate(() => { window.__toy1 = window.__groovy.toy; return true; });

  // a redraw with the same notes (a filter elsewhere that leaves them alone): the beat goes on
  await fire(page, tTable(NOTES.slice().reverse()));
  await page.waitForFunction(() => document.body.dataset.drawn);
  check(`${T}: a redraw with the same notes keeps the toy playing`, toy1 && await page.evaluate(() => window.__groovy.toy === window.__toy1 && window.__groovy.toy.state.playing));

  // a filter that keeps only the drums: a new song, only those notes
  const drums = NOTES.filter(x => SHIPPED.channels.find(c => c.channel === x.channel).kind === 'drum');
  await fire(page, tTable(drums));
  await page.waitForFunction(() => document.body.dataset.drawn);
  d = await state(page);
  check(`${T}: a filter that changes the notes plays exactly the rows now allowed`, d.s.notes === drums.length);
  check(`${T}: a filter while it plays keeps the beat going`, d.s.playing);
  check(`${T}: a filter while it plays keeps the sound on (same toy, rows swapped in, no second click)`, d.s.sound === 'running'
    && await page.evaluate(() => window.__groovy.toy === window.__toy1));

  // rows the toy can't play are refused in words, the rest still play
  const bad = drums.concat([{pattern: drums[0].pattern, channel: 'tuba', step: '0', velocity: '0.5'}]);
  await fire(page, tTable(bad));
  await page.waitForFunction(() => document.body.dataset.drawn);
  d = await state(page);
  check(`${T}: an unknown channel is refused in words, the rest still play`, d.s.notes === drums.length && d.said.some(t => /tuba/.test(t)) && /1 row not played/.test(d.bar));
  await page.evaluate(() => { document.querySelector('.rh-said').open = true; });
  await fire(page, tTable(bad.slice().reverse()));
  await page.waitForFunction(() => document.body.dataset.drawn);
  check(`${T}: a redraw with the same rows (a hover) leaves the open list of refused rows open`, await page.evaluate(() => document.querySelector('.rh-said').open));
  await page.evaluate(() => { document.querySelector('.rh-said').open = false; });
  const vp = page.viewportSize(); await page.setViewportSize({width: 260, height: vp.height}); await page.waitForTimeout(100);
  check(`${T}: in a narrow tile the "rows not played" note shows whole; the source text gives way`, await page.evaluate(() => {
    const b = document.querySelector('.rh-bar').getBoundingClientRect(), d = document.querySelector('.rh-said'), sm = d.querySelector('summary');
    const r = document.createRange(); r.selectNodeContents(sm); const t = r.getBoundingClientRect();   // the text itself
    const dr = d.getBoundingClientRect();
    return t.width > 0 && t.left >= dr.left - 0.5 && t.right <= dr.right + 0.5 && dr.right <= b.right + 0.5;
  }));
  await page.setViewportSize(vp);

  // only Channel and Step placed
  const two = [['channel', 'Channel'], ['step', 'Step']];
  await fire(page, {columns: [{fieldName: 'Channel', index: 0}, {fieldName: 'Step', index: 1}], data: [['kick', 0], ['kick', 8], ['snare', 4], ['hat', 2]].map(r => r.map(v => ({value: String(v), nativeValue: v})))}, tSpec(two));
  await page.waitForFunction(() => document.body.dataset.drawn);
  d = await state(page);
  check(`${T}: Channel and Step alone make a beat, one pattern looped (the pattern picker shows it)`, d.s && d.s.notes === 4 && d.s.mode === 'pattern' && await page.evaluate(() => !!document.querySelector('.tv-sel') && document.querySelector('.tv-sel').value !== ''));

  // an empty sheet: a prompt, no range error
  await fire(page, {columns: [], data: []}, tSpec([]));
  await page.waitForTimeout(400);
  d = await state(page);
  check(`${T}: an empty sheet asks for Channel and Step, naming Tableau's own encodings (Details), instead of erroring`, /Channel and a Step/.test(d.refused || '') && /Details takes pattern, pitch/.test(d.refused || '') && !/Pattern, Pitch and Velocity/.test(d.refused || '') && !/invalid-parameter|Could not draw/.test(await page.evaluate(() => document.body.innerText)));
  check(`${T}: the summary data reader is released`, await page.evaluate(() => window.__host.released) >= 1);
  check(`${T}: no uncaught errors`, errors.length === 0);
  if (errors.length) console.log(errors);
  await page.close();
}

// ---------------------------------------------------------------- Power BI: the packaged visual in a stub host
function pbivizContent() {
  const dist = path.join(__dirname, 'groovy', 'powerbi', 'dist');
  const file = fs.readdirSync(dist).filter(f => f.endsWith('.pbiviz')).sort().pop();
  const py = 'import json,sys,zipfile;z=zipfile.ZipFile(sys.argv[1]);n=[x for x in z.namelist() if x.endswith(".pbiviz.json")][0];print(z.read(n).decode())';
  return JSON.parse(spawnSync('python3', ['-c', py, path.join(dist, file)], {encoding: 'utf8', maxBuffer: 1 << 26}).stdout);
}
const pCols = [{displayName: 'Pattern', roles: {pattern: true}}, {displayName: 'First Channel', roles: {channel: true}}, {displayName: 'Step', roles: {step: true}},
  {displayName: 'Pitch', roles: {pitch: true}}, {displayName: 'Average of Velocity', roles: {velocity: true}},
  {displayName: 'semi', roles: {extras: true}}, {displayName: 'gate', roles: {extras: true}}, {displayName: 'chance', roles: {extras: true}}, {displayName: 'ratchet', roles: {extras: true}}];
const pView = (notes, objects) => ({metadata: {columns: [], objects}, table: {columns: pCols, rows: notes.map(x => [x.pattern, x.channel, +x.step, x.pitch || null, +x.velocity,
  x.semi === undefined ? null : +x.semi, x.gate === undefined ? null : +x.gate, x.chance === undefined ? null : +x.chance, x.ratchet === undefined ? null : +x.ratchet])}});

async function powerbi(browser) {
  const pkg = pbivizContent();
  const page = await browser.newPage({viewport: {width: 900, height: 460}, deviceScaleFactor: SHOTS ? 2 : 1});
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.setContent(`<!doctype html><html><head><style>${pkg.content.css}</style></head><body style="margin:0"><div id="v" style="width:900px;height:460px"></div></body></html>`);
  await page.evaluate(js => { window.powerbi = {}; (0, eval)(js); }, pkg.content.js);
  check('Power BI: the package registers its visual the way Power BI loads it', await page.evaluate(g => !!(window.powerbi.visuals && window.powerbi.visuals.plugins[g]), pkg.visual.guid));
  await page.evaluate(g => {
    const ev = window.__ev = [];
    const host = {fetchMoreData: () => !!window.__more, eventService: {renderingStarted: () => ev.push('started'), renderingFinished: () => ev.push('finished'), renderingFailed: (o, r) => ev.push('failed ' + r)}};
    window.__vis = window.powerbi.visuals.plugins[g].create({element: document.getElementById('v'), host});
  }, pkg.visual.guid);
  const update = (dv, w = 900) => page.evaluate(([dv, w]) => { window.__vis.update({dataViews: dv ? [dv] : [], viewport: {width: w, height: 460}, type: 2}); }, [dv, w]);
  await update(pView(NOTES));
  let d = await state(page);
  check("Power BI: the report's rows are the song's notes, all of them", d.key === wantKey && d.s.notes === NOTES.length);
  check('Power BI: tells the host rendering started and finished', (await page.evaluate(() => window.__ev.join())) === 'started,finished');
  check('Power BI: sound waits for a click', d.s.sound === 'none' && !d.s.playing);
  if (SHOTS) await page.screenshot({path: path.join(SHOTS, 'groovy-powerbi.png')});
  await page.click('.tv-play');
  await page.waitForFunction(() => window.__groovy.toy.state.step > 2, null, {timeout: 8000}).catch(() => {});
  await page.waitForTimeout(900);
  d = await state(page);
  check('Power BI: a click starts sound and the beat', d.s.playing && d.s.sound === 'running' && /^Sound on\.?$/.test(d.sound));
  check('Power BI: the bar is one line, so the Play button never moves under the pointer', await page.evaluate(() => { const b = document.querySelector('.rh-bar'); return b.getBoundingClientRect().height < 34; }));
  await page.evaluate(() => { window.__toy1 = window.__groovy.toy; });
  await update(pView(NOTES), 700);
  check('Power BI: a resize (same notes) keeps the beat playing', await page.evaluate(() => window.__groovy.toy === window.__toy1 && window.__groovy.toy.state.playing));
  const pDrums = NOTES.filter(x => SHIPPED.channels.find(c => c.channel === x.channel).kind === 'drum');
  await update(pView(pDrums));
  d = await state(page);
  check('Power BI: a cross-filter while it plays keeps the beat and the sound (same toy, only the allowed rows)', d.s.playing && d.s.sound === 'running'
    && d.s.notes === pDrums.length && await page.evaluate(() => window.__groovy.toy === window.__toy1));
  await update(pView(NOTES));
  await update(pView(NOTES, {play: {mode: 'pattern', bpm: 132}}));
  d = await state(page);
  const fm = await page.evaluate(() => window.__vis.getFormattingModel());
  check('Power BI: switching Play to one pattern while it plays keeps the beat going', d.s.playing);
  check('Power BI: the format pane sets one looped pattern and the tempo, and shows them', d.s.mode === 'pattern' && d.s.bpm === 132
    && fm.cards[0].groups[0].slices[0].control.properties.value.value === 'pattern' && fm.cards[0].groups[0].slices[0].control.properties.value.displayName === 'One pattern, looped' && fm.cards[0].groups[0].slices[1].control.properties.value === 132
    && fm.cards[0].groups[0].slices[0].control.properties.items.length === 2);
  check('Power BI: one looped pattern at 132 bpm fits the visual (no sideways scrollbar)', await page.evaluate(() => [...document.querySelectorAll('.rh-root *')].every(e => e.scrollWidth <= e.clientWidth + 1 || getComputedStyle(e).overflowX === 'visible' || getComputedStyle(e).overflowX === 'hidden') && document.documentElement.scrollWidth <= window.innerWidth));
  await update(pView(NOTES, {play: {mode: 'song', bpm: 2000}}));
  d = await state(page);
  check('Power BI: a tempo past 240 is held to 240', d.s.bpm === 240);
  // more rows than one window: a playing toy keeps playing while the rest load; if Power BI won't send them, say so
  await page.evaluate(() => { window.__groovy.toy.play(); });
  await page.evaluate(([dv]) => { window.__more = true; window.__vis.update({dataViews: [Object.assign(dv, {metadata: {columns: [], segment: {}}})], viewport: {width: 900, height: 460}, type: 2}); }, [pView(NOTES.slice(0, 20))]);
  d = await state(page);
  check('Power BI: while more rows load, the toy keeps playing and the bar says loading', d.s && d.s.playing && /Loading notes: 20/.test(d.srcText));
  await page.evaluate(() => { window.__more = false; });
  await page.evaluate(([dv]) => { window.__vis.update({dataViews: [Object.assign(dv, {metadata: {columns: [], segment: {}}})], viewport: {width: 900, height: 460}, type: 2}); }, [pView(NOTES.slice(0, 20))]);
  d = await state(page);
  check('Power BI: rows Power BI will not send are reported, not silently dropped', d.s.notes === 20 && d.said.some(t => /first 20 rows/.test(t)));
  await update(pView(NOTES.concat([{pattern: NOTES[0].pattern, channel: 'bass', step: '1', pitch: 'C8', velocity: '0.5'}])));
  d = await state(page);
  check('Power BI: a pitch out of range is refused in words, the rest still play', d.s.notes === NOTES.length && d.said.some(t => /C8/.test(t)));
  await update(null);
  d = await state(page);
  check('Power BI: no data yet asks for Channel and Step instead of crashing', /Channel and a Step/.test(d.refused || '') && /Pattern, Pitch and Velocity are optional/.test(d.refused || '') && !/notes ·/.test(d.bar));
  await update(pView(NOTES));
  await page.evaluate(() => { window.__groovy.toy.play(); });
  const before = await page.waitForFunction(() => window.__groovy.toy.state.playing, null, {timeout: 3000}).then(() => true, () => false);
  await page.evaluate(() => { const t = window.__groovy.toy; window.__vis.destroy(); window.__afterDestroy = t.state.playing; });
  check('Power BI: removing the visual stops the toy', before && await page.evaluate(() => window.__afterDestroy === false));
  check('Power BI: no uncaught errors', errors.length === 0);
  if (errors.length) console.log(errors);
  await page.close();
}

// the host glue never builds HTML from strings (the Power BI lint refuses it, and rows are data, never markup)
const glue = ['core/groovy_rows.js', 'core/groovy_host.js', 'groovy/tableau/groovy_main.js', 'groovy/powerbi/src/visual.ts'].map(f => fs.readFileSync(path.join(__dirname, f), 'utf8')).join('\n');
check('the host glue sets no innerHTML or outerHTML', !/\.(inner|outer)HTML\s*=|insertAdjacentHTML/.test(glue));
check('the host glue makes no network calls', !/fetch\(|XMLHttpRequest|WebSocket|sendBeacon/.test(glue));

// the manifest as Tableau Desktop 2026.3 reads it: it refuses five or more encodings (FD722608, BEAST-Claude 557), and
// one with no author email or no icon (BEAST-Claude 535)
function manifest() {
  const x = fs.readFileSync(path.join(__dirname, 'groovy/tableau/derpy-groovy.trex'), 'utf8');
  const enc = (x.match(/<encoding id="/g) || []).length;
  check(`Tableau manifest: ${enc} encodings, within Tableau Desktop's limit of four`, enc >= 3 && enc <= 4);
  check('Tableau manifest: has an author email and an icon', /<author [^>]*email="[^"]+@/.test(x) && /<icon>[A-Za-z0-9+/=]{100,}<\/icon>/.test(x));
}
(async () => {
  manifest();
  const browser = await chromium.launch({args: ['--autoplay-policy=document-user-activation-required']});
  try { await tableau(browser); await tableau(browser, {noAudio: true}); await powerbi(browser); } finally { await browser.close(); }
  console.log(`${n - failed.length}/${n} groovy host checks passed`);
  process.exit(failed.length ? 1 : 0);
})();
