#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Zero-dependency headless Chrome CDP verifier & screenshot harness for B37 (Walkthrough Visuals & Exports).
// Renders and checks:
//   1. Studio native pages (studio.html, suite.html, geometry/demo.html)
//   2. Plain export SVGs (Power BI DAX-evaluated Sankey/ZIP3/Two-Clock SVGs + Tableau Polygon Sankey SVG)
//   3. Plugin renders in mocked Tableau host (derpy-states: V01 line+states, V02 crosstab, V03 ZIP3 map,
//      V09 two-clock, V10 lollipop/bump/rose; derpy-hybrids: V06 flow-sankey, V07 flow-strip, V08 opus-scatter-net)
//   4. Plugin renders in mocked Power BI host (same visuals via DerpyPlugin.fromPowerBI & DerpyHybridsView.draw)
//
// Run: node tools/bi-check/b37_browser_verify.js OUT_DIR
'use strict';

const fs = require('fs');
const http = require('http');
const path = require('path');
const { spawn } = require('child_process');

const OUT = path.resolve(process.argv[2] || '.');
const REPO = path.resolve(__dirname, '..', '..');
const SHOTS = path.join(OUT, 'screenshots');
fs.mkdirSync(SHOTS, { recursive: true });

function findChrome() {
  const cands = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/chromium',
    '/usr/bin/google-chrome',
  ].filter(Boolean);
  for (const p of cands) if (fs.existsSync(p)) return p;
  throw new Error('No Chrome/Edge binary found');
}

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.png': 'image/png', '.csv': 'text/csv; charset=utf-8',
};

function startServer(routes) {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      for (const [prefix, dir] of routes) {
        if (urlPath.startsWith(prefix)) {
          const rel = urlPath.slice(prefix.length);
          const fp = path.join(dir, rel);
          if (fs.existsSync(fp) && fs.statSync(fp).isFile()) {
            const ext = path.extname(fp).toLowerCase();
            res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
            fs.createReadStream(fp).pipe(res);
            return;
          }
        }
      }
      res.writeHead(404); res.end('Not found: ' + urlPath);
    });
    srv.listen(0, '127.0.0.1', () => resolve({ srv, port: srv.address().port }));
  });
}

async function launchCDP(chromePath) {
  const port = 9300 + Math.floor(Math.random() * 400);
  const userDir = path.join(OUT, '.chrome-profile');
  fs.rmSync(userDir, { recursive: true, force: true });
  const proc = spawn(chromePath, [
    '--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    '--window-size=1280,820', `--remote-debugging-port=${port}`, `--user-data-dir=${userDir}`, 'about:blank',
  ], { stdio: 'ignore' });
  let wsUrl = null;
  for (let i = 0; i < 60; i++) {
    await new Promise(r => setTimeout(r, 200));
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
      const page = list.find(t => t.type === 'page' && t.webSocketDebuggerUrl);
      if (page) { wsUrl = page.webSocketDebuggerUrl; break; }
    } catch (_) {}
  }
  if (!wsUrl) { proc.kill(); throw new Error('Chrome CDP did not start'); }
  const ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0;
  const pending = new Map();
  const events = [];
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id); pending.delete(msg.id);
      if (msg.error) rej(new Error(msg.error.message)); else res(msg.result);
    } else if (msg.method) events.push(msg);
  };
  const send = (method, params = {}) => new Promise((res, rej) => {
    const cid = ++id; pending.set(cid, { res, rej });
    ws.send(JSON.stringify({ id: cid, method, params }));
  });
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 820, deviceScaleFactor: 1, mobile: false });
  return {
    send, events,
    close: async () => { try { ws.close(); } catch (_) {} try { proc.kill(); } catch (_) {} await new Promise(r => setTimeout(r, 250)); try { fs.rmSync(userDir, { recursive: true, force: true }); } catch (_) {} },
  };
}

function writeHarnesses() {
  const harnessDir = path.join(OUT, 'harness');
  fs.mkdirSync(harnessDir, { recursive: true });
  // Plugin host harness: renders any visual through BOTH Tableau Extensions mock (fromTableau) and Power BI mock (fromPowerBI)
  const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>B37 Plugin Host Harness</title>
<link rel="stylesheet" href="/out/tableau_plugin/derpy-states/viz.css">
<link rel="stylesheet" href="/out/tableau_plugin/derpy-states/plugin.css">
<link rel="stylesheet" href="/out/tableau_plugin/derpy-hybrids/hybrids.css">
<link rel="stylesheet" href="/out/tableau_plugin/derpy-hybrids/flow.css">
<style>
  body { font-family: "Segoe UI", system-ui, sans-serif; margin: 16px; background: #fbfaf7; color: #1f1a17; }
  .hdr { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid #d9d2c5; padding-bottom: 8px; margin-bottom: 12px; }
  .badge { font-size: 12px; font-weight: 700; padding: 3px 8px; border-radius: 999px; background: #e8ecf9; color: #243c8a; }
  #stage { width: 1180px; min-height: 540px; background: #fff; border: 1px solid #d9d2c5; border-radius: 8px; padding: 14px; }
</style>
<script src="/out/tableau_plugin/derpy-states/viz.js"></script>
<script src="/out/tableau_plugin/derpy-states/geo-new-england.js"></script>
<script src="/out/tableau_plugin/derpy-states/rows.bundle.js"></script>
<script src="/out/tableau_plugin/derpy-states/rowmarks.js"></script>
<script src="/out/tableau_plugin/derpy-states/plugin_core.js"></script>
<script src="/out/tableau_plugin/derpy-hybrids/hybrid_kit.js"></script>
<script src="/out/tableau_plugin/derpy-hybrids/hybrid_entries.js"></script>
<script src="/out/tableau_plugin/derpy-hybrids/recipe_rows.js"></script>
<script src="/out/tableau_plugin/derpy-hybrids/flow_core.js"></script>
<script src="/out/tableau_plugin/derpy-hybrids/flow_view.js"></script>
<script src="/out/tableau_plugin/derpy-hybrids/flow_rows.js"></script>
<script src="/out/tableau_plugin/derpy-hybrids/hybrids_view.js"></script>
</head><body>
<div class="hdr"><h2 id="title" style="margin:0;font-size:18px;"></h2><span id="badge" class="badge"></span></div>
<div id="stage"></div>
<script>
window.runCase = async function(cfg) {
  const data = window.__PAYLOADS || (window.__PAYLOADS = await (await fetch('/out/plugin_payloads.json')).json());
  document.getElementById('title').textContent = cfg.title;
  document.getElementById('badge').textContent = cfg.host.toUpperCase() + ' · ' + cfg.pack + ' · ' + cfg.mark;
  const el = document.getElementById('stage');
  el.replaceChildren();
  if (cfg.pack === 'derpy-states') {
    const raw = data[cfg.dataset];
    let rows, mapping;
    if (cfg.host === 'tableau') {
      const cols = Object.keys(raw[0]);
      const encs = [{id: 'x', field: {name: cfg.x}}, {id: 'y', field: {name: cfg.y}}];
      if (cfg.color) encs.push({id: 'color', field: {name: cfg.color}});
      const spec = {activeMarksSpecificationIndex: 0, marksSpecifications: [{encodings: encs}]};
      const table = {
        columns: cols.map((c, i) => ({fieldName: c === cfg.y ? 'SUM(' + c + ')' : (c.endsWith(' state') ? 'ATTR(' + c + ')' : c), index: i, dataType: /month/i.test(c) ? 'string' : 'float'})),
        data: raw.map(r => cols.map(c => ({value: r[c] == null ? '%null%' : String(r[c]), nativeValue: r[c], formattedValue: c === cfg.y && r[c] != null ? '$' + r[c] : String(r[c] ?? '')})))
      };
      ({rows, mapping} = DerpyPlugin.fromTableau(spec, table));
    } else {
      const cols = Object.keys(raw[0]);
      const dvCols = cols.map(c => ({
        displayName: c,
        format: c === cfg.y ? '$#,##0.00' : undefined,
        roles: c === cfg.x ? {x: true} : (c === cfg.color ? {color: true} : (c === cfg.y ? {y: true} : (c.endsWith(' state') || c.endsWith(' held') ? {states: true} : {})))
      }));
      const dv = {table: {columns: dvCols, rows: raw.map(r => cols.map(c => r[c]))}};
      ({rows, mapping} = DerpyPlugin.fromPowerBI(dv));
    }
    const out = DerpyPlugin.draw(DViz, el, rows, mapping, {mark: cfg.mark, width: 1120, height: 470});
    return {ok: !!(out && out.res && !out.res.refused), refused: out && out.res && out.res.refused || null, notes: out && out.notes || [], svgs: el.querySelectorAll('svg').length, tables: el.querySelectorAll('table').length, textLen: (el.textContent || '').trim().length};
  } else {
    const raw = data.claims_rows;
    const out = DerpyHybridsView.draw(el, raw, {member: 'member_id', service_date: 'svc_month', paid: 'paid_amt'}, cfg.mark, {picker: false, source: 'Heronwood (' + cfg.host + ')'});
    return {ok: !!(out && !out.refused && !out.error), refused: out && (out.refused || out.error) || null, notes: out && out.notes || [], svgs: el.querySelectorAll('svg').length, tables: el.querySelectorAll('table').length, textLen: (el.textContent || '').trim().length};
  }
};
</script></body></html>`;
  fs.writeFileSync(path.join(harnessDir, 'plugin_harness.html'), html, 'utf8');
  return harnessDir;
}

async function main() {
  const harnessDir = writeHarnesses();
  const chromePath = findChrome();
  const { srv, port } = await startServer([
    ['/out/', OUT],
    ['/repo/', REPO],
  ]);
  const base = `http://127.0.0.1:${port}`;
  const cdp = await launchCDP(chromePath);
  const results = [];

  async function snap(url, name, waitMs = 900, afterEval = null) {
    const startEv = cdp.events.length;
    await cdp.send('Page.navigate', { url });
    await new Promise(r => setTimeout(r, waitMs));
    let info = { ok: true };
    if (afterEval) {
      const ev = await cdp.send('Runtime.evaluate', { expression: afterEval, awaitPromise: true, returnByValue: true });
      if (ev.exceptionDetails) info = { ok: false, error: ev.exceptionDetails.text };
      else info = ev.result.value || { ok: true };
    }
    const errs = cdp.events.slice(startEv)
      .filter(e => e.method === 'Runtime.exceptionThrown')
      .map(e => e.params.exceptionDetails && e.params.exceptionDetails.text || 'exception');
    const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
    const shotFile = path.join(SHOTS, name + '.png');
    fs.writeFileSync(shotFile, Buffer.from(shot.data, 'base64'));
    results.push({ name, file: 'screenshots/' + name + '.png', ok: info.ok !== false && errs.length === 0, errors: errs, info });
    console.log((info.ok !== false && errs.length === 0 ? 'PASS' : 'FAIL'), name, JSON.stringify(info), errs.length ? errs : '');
  }

  try {
    // 1. Studio native renders
    await snap(`${base}/repo/semantic-layer/ux/studio.html`, '01-studio-flagship-dashboard', 1400,
      `({ok: document.querySelectorAll('svg').length > 0, svgs: document.querySelectorAll('svg').length, title: document.title})`);
    await snap(`${base}/repo/semantic-layer/ux/suite/suite.html`, '02-studio-suite-workbench', 1400,
      `({ok: document.querySelectorAll('svg').length > 0, svgs: document.querySelectorAll('svg').length, title: document.title})`);
    await snap(`${base}/repo/semantic-layer/ux/viz/geometry/demo.html`, '03-studio-geometry-rowmarks', 1000,
      `({ok: document.querySelectorAll('svg').length >= 3, svgs: document.querySelectorAll('svg').length})`);

    // 2. Plain export SVGs (Power BI DAX SVG + Tableau Polygon Look SVG)
    for (const [slug, fn] of [
      ['04-plain-pbi-v03-zip3-hex-svg', 'v03-zip3-hex-pbi.svg'],
      ['05-plain-pbi-v06-sankey-dax-svg', 'v06-sankey-pbi-dax.svg'],
      ['06-plain-tab-v06-sankey-poly-svg', 'v06-sankey-tableau-poly.svg'],
      ['07-plain-pbi-v09-two-clock-svg', 'v09-two-clock-pbi-dax.svg'],
    ]) {
      await snap(`${base}/out/svgs/${fn}`, slug, 500,
        `({ok: !!document.querySelector('svg'), elems: document.querySelectorAll('svg *').length})`);
    }

    // 3. Plugin renders across BOTH mocked Tableau & mocked Power BI hosts
    const pluginCases = [
      { id: '08-plugin-tab-v01-pmpm-states', title: 'V01 · PMPM by Payer & Month (with partial & no-result states)', host: 'tableau', pack: 'derpy-states', mark: 'line', dataset: 'pmpm_rows', x: 'Service month', color: 'Payer', y: 'PMPM' },
      { id: '09-plugin-pbi-v01-pmpm-states', title: 'V01 · PMPM by Payer & Month (with partial & no-result states)', host: 'powerbi', pack: 'derpy-states', mark: 'line', dataset: 'pmpm_rows', x: 'Service month', color: 'Payer', y: 'PMPM' },
      { id: '10-plugin-tab-v02-crosstab', title: 'V02 · Paid & PMPM Crosstab (Totals by Meaning)', host: 'tableau', pack: 'derpy-states', mark: 'crosstab', dataset: 'pmpm_rows', x: 'Service month', color: 'Payer', y: 'Paid' },
      { id: '11-plugin-tab-v03-zip3-map', title: 'V03 · New England ZIP3 Hex Map (CMS <11 Suppressed)', host: 'tableau', pack: 'derpy-states', mark: 'map', dataset: 'zip3_rows', x: 'ZIP3', y: 'PMPM' },
      { id: '12-plugin-pbi-v03-zip3-map', title: 'V03 · New England ZIP3 Hex Map (CMS <11 Suppressed)', host: 'powerbi', pack: 'derpy-states', mark: 'map', dataset: 'zip3_rows', x: 'ZIP3', y: 'PMPM' },
      { id: '13-plugin-tab-v06-flow-sankey', title: 'V06 · Care-Setting Sankey Flow (Interactive Click-to-Select)', host: 'tableau', pack: 'derpy-hybrids', mark: 'flow-sankey' },
      { id: '14-plugin-pbi-v07-flow-strip', title: 'V07 · Patient Journeys Dots + Journey Strip', host: 'powerbi', pack: 'derpy-hybrids', mark: 'flow-strip' },
      { id: '15-plugin-tab-v08-scatter-net', title: 'V08 · Network + Chart Hybrid (Scatter That Keeps Its Links)', host: 'tableau', pack: 'derpy-hybrids', mark: 'opus-scatter-net' },
      { id: '16-plugin-pbi-v09-two-clock', title: 'V09 · Two-Clock Multi-Cutoff Paid (Heronwood Across 3 Cutoffs)', host: 'powerbi', pack: 'derpy-states', mark: 'line', dataset: 'two_clock_rows', x: 'Service month', color: 'Cutoff', y: 'Paid' },
      { id: '17-plugin-tab-v10-rowmark-lollipop', title: 'V10 · Row-Driven Geometry Mark: Lollipop (Zero Mark Code)', host: 'tableau', pack: 'derpy-states', mark: 'lollipop', dataset: 'payer_totals', x: 'Payer', y: 'Paid' },
      { id: '18-plugin-pbi-v10-rowmark-bump', title: 'V10 · Row-Driven Geometry Mark: Bump Ranks (Zero Mark Code)', host: 'powerbi', pack: 'derpy-states', mark: 'bump', dataset: 'pmpm_rows', x: 'Service month', color: 'Payer', y: 'Paid' },
      { id: '19-plugin-tab-v10-rowmark-rose', title: 'V10 · Row-Driven Geometry Mark: Nightingale Rose (Zero Mark Code)', host: 'tableau', pack: 'derpy-states', mark: 'rose', dataset: 'payer_totals', x: 'Payer', y: 'Paid' },
    ];
    await cdp.send('Page.navigate', { url: `${base}/out/harness/plugin_harness.html` });
    await new Promise(r => setTimeout(r, 700));
    for (const c of pluginCases) {
      const startEv = cdp.events.length;
      const ev = await cdp.send('Runtime.evaluate', {
        expression: `window.runCase(${JSON.stringify(c)})`,
        awaitPromise: true, returnByValue: true,
      });
      await new Promise(r => setTimeout(r, 350));
      const info = ev.exceptionDetails ? { ok: false, error: ev.exceptionDetails.text } : (ev.result.value || { ok: false });
      const errs = cdp.events.slice(startEv)
        .filter(e => e.method === 'Runtime.exceptionThrown')
        .map(e => e.params.exceptionDetails && e.params.exceptionDetails.text || 'exception');
      const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(SHOTS, c.id + '.png'), Buffer.from(shot.data, 'base64'));
      const pass = info.ok === true && errs.length === 0 && ((info.svgs || 0) > 0 || (info.tables || 0) > 0);
      results.push({ name: c.id, file: 'screenshots/' + c.id + '.png', ok: pass, errors: errs, info });
      console.log(pass ? 'PASS' : 'FAIL', c.id, JSON.stringify(info), errs.length ? errs : '');
    }
  } finally {
    await cdp.close();
    srv.close();
  }

  // Write visual proof gallery HTML + receipt JSON
  const cards = results.map(r => `<figure style="margin:0;border:1px solid #d9d2c5;border-radius:8px;overflow:hidden;background:#fff;">
    <img src="${r.file}" alt="${r.name}" style="width:100%;display:block;border-bottom:1px solid #eee;">
    <figcaption style="padding:8px 10px;font-size:12px;"><b>${r.ok ? 'PASS' : 'FAIL'}</b> · ${r.name}</figcaption></figure>`).join('\n');
  fs.writeFileSync(path.join(OUT, 'gallery.html'), `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>B37 Visual Proof Gallery</title>
<style>body{font-family:system-ui,sans-serif;background:#fbfaf7;margin:20px} .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:16px}</style></head>
<body><h1>B37 · Walkthrough Visuals & Exports — Headless Chrome Visual Proof (${results.filter(r => r.ok).length}/${results.length} PASS)</h1>
<div class="grid">${cards}</div></body></html>`, 'utf8');
  const receipt = { total: results.length, passed: results.filter(r => r.ok).length, failed: results.filter(r => !r.ok).length, results };
  fs.writeFileSync(path.join(OUT, 'browser_receipt.json'), JSON.stringify(receipt, null, 2), 'utf8');
  console.log(`\nBrowser verification: ${receipt.passed}/${receipt.total} PASS (${receipt.failed} FAIL)`);
  process.exit(receipt.failed ? 1 : 0);
}

main().catch(e => { console.error(e); process.exit(1); });
