// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Times the page in a real browser at a few scales: making the data, a journey frame, the character sheet (six stats
// for every robot, robots-like-this over every robot) and the time from a click on a robot to its open sheet.
//   node bench_page.js [s400k s1m ...] [--out runs/chrome-sheet.json]     (CHROME=/path/to/chrome to pick one)
'use strict';
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const scales = process.argv.slice(2).filter(a => /^s\d/.test(a));
const outAt = process.argv.indexOf('--out');
(async () => {
  const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  const res = [];
  for (const sc of scales.length ? scales : ['s400k']) {
    const p = await b.newPage({ viewport: { width: 1500, height: 900 } });
    const f = 'file://' + path.join(__dirname, 'out', 'wreck.html');
    await p.goto(f);
    await p.evaluate(s => { localStorage.setItem('wreck-scale', s); localStorage.setItem('wreck-layer', '0'); }, sc);
    await p.goto(f);
    await p.waitForFunction(() => window.WRECK && WRECK.J.sample > 0, null, { timeout: 600000 });
    const r = await p.evaluate(async () => {
      const w = WRECK.W, E = w.E, t = () => performance.now();
      const out = { robots: w.np, lines: w.ncl, make_s: +(w.timing.total / 1000).toFixed(2), memory_mb: Math.round(w.mem.buffer.byteLength / 1e6) };
      const frames = async n => { const a = []; for (let i = 0; i < n; i++) { const t0 = t(); await new Promise(r => requestAnimationFrame(r)); a.push(t() - t0); } a.sort((x, y) => x - y); return +a[Math.floor(n / 2)].toFixed(1); };
      out.journey_dots = WRECK.J.n; out.frame_ms = await frames(60);
      const t0 = t(); E.wb_popstats(WRECK.S.dx); out.sheet_stats_all_robots_ms = +(t() - t0).toFixed(1);
      const t1 = t(); E.wb_twins(5, 6); out.robots_like_this_ms = +(t() - t1).toFixed(1);
      const t2 = t(); E.wb_panel(w.cols().attr.find(a => a !== 0xFFFFFFFF)); out.doctor_panel_ms = +(t() - t2).toFixed(1);
      return out;
    });
    const ids = await p.evaluate(() => Array.from(new Uint32Array(WRECK.W.mem.buffer, WRECK.W.E.wb_jsample_ptr(), 20)));
    r.open_sheet_ms = await p.evaluate(id => { const t0 = performance.now(); WRECK.pickRobot(id); document.querySelector('#card .sheetbtn').click(); return +(performance.now() - t0).toFixed(1); }, ids[9]);
    const t3 = Date.now(); await p.waitForSelector('#card .srow'); r.stats_land_ms = Date.now() - t3;
    const errs = []; p.on('pageerror', e => errs.push(e.message));
    for (const tab of ['claims', 'web']) {
      const before = await p.textContent('#hud'), t4 = Date.now(); await p.evaluate(t => WRECK.switchTab(t), tab);
      await p.waitForFunction(b => document.querySelector('#hud').textContent !== b, before, { timeout: 300000 });
      r[tab + '_tab_first_ms'] = Date.now() - t4; await p.waitForTimeout(1500); r[tab + '_hud'] = await p.textContent('#hud');
    }
    r.page_errors = errs.length;
    r.browser = 'headless Chrome ' + b.version() + ', ' + require('os').cpus().length + '-core container, CPU only';
    r.scale = sc; console.log(JSON.stringify(r)); res.push(r);
    await p.close();
  }
  await b.close();
  if (outAt > 0) fs.writeFileSync(process.argv[outAt + 1], JSON.stringify(res, null, 1) + '\n');
})().catch(e => { console.error(e); process.exit(1); });
