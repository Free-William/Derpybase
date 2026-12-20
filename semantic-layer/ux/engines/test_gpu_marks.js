/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   Browser & real-GPU verification for row-driven GPU mark effects (rows/effects.csv, DERPY_ENGINES.marks,
   SUITE_BIGDOTS, and Studio's viz kit). Run: node test_gpu_marks.js [--shot PATH.png] [--out PATH.json] */
'use strict';
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const SHOT = arg('--shot', null), OUT = arg('--out', null);
const SUITE = 'file://' + path.resolve(__dirname, '..', 'suite', 'suite.html');
const BASE = 'file://' + path.resolve(__dirname);
let pass = 0, fail = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (c) pass++; else fail++; };

async function gpuStats(p, sel) {
  return p.evaluate((sel) => {
    const cv = document.querySelector(sel || 'canvas.derpy-gpu-marks');
    const svg = document.querySelector('#view, svg.dv-svg');
    if (!cv) return { present: false, lit: 0, lum: 0, mode: svg ? svg.dataset.gpuMarks : '' };
    const tmp = document.createElement('canvas'); tmp.width = cv.width; tmp.height = cv.height;
    const g = tmp.getContext('2d'); g.drawImage(cv, 0, 0);
    const d = g.getImageData(0, 0, tmp.width, tmp.height).data;
    let lit = 0, lum = 0;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] > 6) { lit++; lum += (d[i] + d[i + 1] + d[i + 2]) / 3; }
    }
    const st = svg && svg.__derpyGpuMarks;
    return { present: true, lit, avgLum: lit ? +(lum / lit).toFixed(1) : 0, mode: svg ? svg.dataset.gpuMarks : '', animating: !!(st && st.animating), look: cv.dataset.look || '' };
  }, sel);
}

async function openSuiteView(p, look, viz) {
  const curLook = await p.evaluate(() => document.body.dataset.look || 'desk');
  if (curLook !== look) {
    await p.goto(SUITE + '?look=' + look);
    await p.waitForTimeout(420);
    await p.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  }
  await p.evaluate(([look, viz]) => {
    const A = SUITE_APP, S = SUITE;
    A.st.look = look; A.st.calm = false;
    document.body.dataset.calm = '0';
    const fits = S.R.datasets.filter(d => !+d.hidden && S.isLoaded(d.id) && S.fit(d.id, viz));
    const ds = fits[0] ? fits[0].id : A.st.ds;
    A.st.ds = ds; A.st.viz = viz; A.st.enc = S.fit(ds, viz) || A.st.enc; A.st.filters = []; A.st.year = null;
    A.paint();
  }, [look, viz]);
  await p.waitForTimeout(340);
}

(async () => {
  const b = await chromium.launch({ args: ['--enable-unsafe-webgpu'] });
  const report = { when: new Date().toISOString(), gpu: '', software_gl: null, suite: {}, viz: {}, interactions: {}, calm: {}, fallback: {} };

  // 1. Studio suite across all 5 mark families in Desk and Arcade
  const ctx = await b.newContext({ viewport: { width: 1280, height: 820 } });
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(SUITE + '?look=desk');
  await p.waitForTimeout(500);
  await p.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  const caps = await p.evaluate(() => ({ gpu: DERPY_ENGINES.gpuName, software_gl: DERPY_ENGINES.caps.software_gl, webgl2: DERPY_ENGINES.caps.webgl2, webgpu: DERPY_ENGINES.caps.webgpu, effects: (DERPY_ENGINES.rows.effects || []).length }));
  report.gpu = caps.gpu; report.software_gl = caps.software_gl;
  ok(caps.effects === 12, `rows/effects.csv loaded 12 rows (got ${caps.effects})`);
  ok(caps.webgl2, `WebGL 2 active (${caps.gpu}, software_gl=${caps.software_gl})`);

  const views = [
    ['bar', 'bar'],
    ['line', 'line'],
    ['area', 'area'],
    ['bubble', 'bubble'],
    ['sankey', 'flow']
  ];
  const shots = [];

  for (const [viz, markName] of views) {
    report.suite[viz] = {};
    for (const look of ['desk', 'arcade']) {
      await openSuiteView(p, look, viz);
      const st = await gpuStats(p);
      const svgMarks = await p.evaluate(() => document.querySelectorAll('#view .mk').length);
      report.suite[viz][look] = Object.assign({ svgMarks }, st);
      ok(st.present && st.lit > 100 && svgMarks > 0, `suite ${viz} (${look}): GPU marks lit=${st.lit} avgLum=${st.avgLum} svgMarks=${svgMarks} mode=${st.mode}`);
      if (SHOT) {
        const box = await p.locator('#tiles').boundingBox();
        const buf = await p.screenshot({ clip: { x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width), height: Math.round(box.height) } });
        shots.push({ viz, look, b64: buf.toString('base64') });
      }
    }
    const dSt = report.suite[viz].desk, aSt = report.suite[viz].arcade;
    ok(dSt.mode !== aSt.mode && (dSt.lit !== aSt.lit || dSt.avgLum !== aSt.avgLum), `suite ${viz}: Desk and Arcade render distinct GPU looks (${dSt.lit}/${dSt.avgLum} vs ${aSt.lit}/${aSt.avgLum})`);
  }

  // 2. Hover swell, click rebound & SVG tooltip preservation (Arcade bar + bubble)
  await openSuiteView(p, 'arcade', 'bar');
  const beforeHover = await gpuStats(p);
  const barBox = await p.locator('#view rect.mk.grow').first().boundingBox();
  await p.mouse.move(barBox.x + barBox.width / 2, barBox.y + barBox.height / 2);
  await p.waitForTimeout(220);
  const duringHover = await gpuStats(p);
  const tipVisible = await p.evaluate(() => !document.getElementById('tip').hidden);
  await p.mouse.down(); await p.waitForTimeout(100);
  const rippleCount = await p.evaluate(() => { const s = document.getElementById('view').__derpyGpuMarks; return s ? s.ripples.length : 0; });
  await p.mouse.up();
  report.interactions = { beforeHover: beforeHover.lit, duringHover: duringHover.lit, tipVisible, rippleCount };
  ok(tipVisible, 'interaction: SVG tooltip stays active and clickable over GPU marks');
  ok(duringHover.lit !== beforeHover.lit || rippleCount > 0, `interaction: hover swell & click rebound respond on GPU (lit ${beforeHover.lit}->${duringHover.lit}, ripples=${rippleCount})`);

  // 3. Live body[data-calm="1"] cancellation
  await openSuiteView(p, 'arcade', 'line');
  const liveArc = await gpuStats(p);
  await p.evaluate(() => { document.body.dataset.calm = '1'; });
  await p.waitForTimeout(180);
  const calmArc = await gpuStats(p);
  await p.evaluate(() => { document.body.dataset.look = 'desk'; });
  await p.waitForTimeout(180);
  const calmDesk = await gpuStats(p);
  report.calm = { liveArcadeAnim: liveArc.animating, calmArcade: calmArc, calmDesk: calmDesk };
  ok(liveArc.animating === true, 'live calm: Arcade line trail/pulse animates before calm toggle');
  ok(calmArc.animating === false && calmArc.lit === 0 && calmArc.mode === 'calm-off', `live calm: Arcade immediately halts and clears under body[data-calm="1"] (anim=${calmArc.animating}, lit=${calmArc.lit}, mode=${calmArc.mode})`);
  ok(calmDesk.animating === false && calmDesk.mode === 'calm-static', `live calm: Desk freezes to static subtle depth under body[data-calm="1"] (anim=${calmDesk.animating}, mode=${calmDesk.mode})`);
  ok(!errs.length, 'suite: zero page errors ' + errs.join(' | '));
  await ctx.close();

  // 4. prefers-reduced-motion: reduce
  const rmCtx = await b.newContext({ viewport: { width: 1280, height: 820 }, reducedMotion: 'reduce' });
  const rmP = await rmCtx.newPage();
  await rmP.goto(SUITE + '?look=arcade');
  await rmP.waitForTimeout(450);
  await rmP.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  await openSuiteView(rmP, 'arcade', 'line');
  const rmSt = await gpuStats(rmP);
  report.calm.reducedMotionArcade = rmSt;
  ok(rmSt.animating === false && rmSt.lit === 0 && rmSt.mode === 'calm-off', `reduced-motion: Arcade halts and clears (anim=${rmSt.animating}, lit=${rmSt.lit}, mode=${rmSt.mode})`);
  await rmCtx.close();

  // 5. Forced GPU failure fallback -> plain SVG intact, zero errors
  const fbCtx = await b.newContext({ viewport: { width: 1280, height: 820 } });
  await fbCtx.addInitScript(() => {
    const orig = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (k, o) { return /webgl/i.test(k) ? null : orig.call(this, k, o); };
  });
  const fbP = await fbCtx.newPage(), fbErrs = []; fbP.on('pageerror', e => fbErrs.push(e.message));
  await fbP.goto(SUITE + '?look=arcade');
  await fbP.waitForTimeout(450);
  await fbP.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  await openSuiteView(fbP, 'arcade', 'bar');
  const fbRes = await fbP.evaluate(() => ({
    canvas: !!document.querySelector('canvas.derpy-gpu-marks'),
    svgMarks: document.querySelectorAll('#view .mk').length,
    attr: document.getElementById('view').dataset.gpuMarks
  }));
  report.fallback = Object.assign({ errs: fbErrs }, fbRes);
  ok(!fbRes.canvas && fbRes.svgMarks > 0 && fbRes.attr === 'fallback' && !fbErrs.length, `GPU fallback: cleanly removes GPU canvas, preserves ${fbRes.svgMarks} SVG marks, zero errors`);
  await fbCtx.close();

  // 6. Studio viz kit (DViz.mount) across bar, line, area, point in Desk & Arcade
  const vCtx = await b.newContext({ viewport: { width: 1000, height: 700 } });
  const vP = await vCtx.newPage(), vErrs = []; vP.on('pageerror', e => vErrs.push(e.message));
  await vP.goto(BASE + '/engines.c');
  await vP.setContent(`<html><head><meta charset="utf-8"><link rel="stylesheet" href="${BASE}/../viz/viz.css"><link rel="stylesheet" href="${BASE}/panel.css"></head>
    <body data-look="desk" data-calm="0"><div id="host" style="width:860px;height:440px;position:relative"></div>
    <script src="${BASE}/engines_data.js"></script><script src="${BASE}/engines.js"></script><script src="${BASE}/../viz/viz.js"></script></body></html>`);
  await vP.waitForFunction(() => window.DViz && window.DERPY_ENGINES);
  await vP.evaluate(() => DERPY_ENGINES.ready);
  for (const mk of ['bar', 'line', 'area', 'point']) {
    report.viz[mk] = {};
    for (const look of ['desk', 'arcade']) {
      await vP.evaluate(([mk, look]) => {
        document.body.dataset.look = look;
        const host = document.getElementById('host'); host.innerHTML = '';
        const rows = [];
        const cats = ['2021', '2022', '2023', '2024', '2025', '2026'];
        cats.forEach((yr, i) => {
          rows.push({ Year: yr, Dept: 'Clinic', Spend: 120 + i * 28, Visits: 35 + i * 9 });
          rows.push({ Year: yr, Dept: 'Lab', Spend: 85 + i * 19, Visits: 22 + i * 7 });
        });
        const F = DViz.fromRows(rows, { dims: ['Year', 'Dept'], meas: mk === 'point' ? ['Spend', 'Visits'] : ['Spend'], fields: { Year: { time: true } } });
        const spec = mk === 'point' ? { mark: 'point', x: 'Year', y: ['Spend', 'Visits'], color: 'Dept' } : { mark: mk, x: 'Year', y: ['Spend'], color: 'Dept' };
        DViz.mount(host, F, spec, { width: 820, height: 380, anim: false });
      }, [mk, look]);
      await vP.waitForTimeout(160);
      const vst = await gpuStats(vP, '#host canvas.derpy-gpu-marks');
      report.viz[mk][look] = vst;
      ok(vst.present && vst.lit > 50, `viz kit ${mk} (${look}): GPU marks lit=${vst.lit} avgLum=${vst.avgLum} mode=${vst.mode}`);
    }
  }
  ok(!vErrs.length, 'viz kit: zero page errors ' + vErrs.join(' | '));
  await vCtx.close();

  // 7. Build side-by-side real-GPU Desk vs Arcade composite preview image if --shot given
  if (SHOT && shots.length) {
    const sPage = await b.newPage({ viewport: { width: 1520, height: 1840 } });
    const rowsHtml = views.map(([viz, label]) => {
      const d = shots.find(s => s.viz === viz && s.look === 'desk');
      const a = shots.find(s => s.viz === viz && s.look === 'arcade');
      return `<div class="row">
        <div class="card desk"><div class="cap">DESK · ${label.toUpperCase()} (Drafting Glass)</div><img src="data:image/png;base64,${d.b64}"></div>
        <div class="card arc"><div class="cap">ARCADE · ${label.toUpperCase()} (Neon Light Table)</div><img src="data:image/png;base64,${a.b64}"></div>
      </div>`;
    }).join('');
    await sPage.setContent(`<html><body style="margin:0;background:#11151d;font-family:system-ui,sans-serif;color:#e8eef8;padding:18px">
      <div style="font-size:18px;font-weight:700;margin-bottom:12px">DERPYBase GPU Marks (Gemini · Real AMD Radeon 8060S · rows/effects.csv) — Desk vs Arcade</div>
      <style>.row{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}.card{border-radius:10px;overflow:hidden;border:1px solid #2b3446}.card.desk{background:#f7f6f2;color:#1b2230}.card.arc{background:#0b1020;color:#8ff5e3}.cap{padding:6px 10px;font-size:12px;font-weight:700;letter-spacing:.04em}img{display:block;width:100%;height:310px;object-fit:contain}</style>
      ${rowsHtml}</body></html>`);
    await sPage.waitForTimeout(150);
    await sPage.screenshot({ path: SHOT, fullPage: true });
    await sPage.close();
  }

  await b.close();
  if (OUT) fs.writeFileSync(OUT, JSON.stringify(report, null, 2));
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
