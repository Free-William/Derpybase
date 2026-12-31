/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   The engine room in a real browser, in both places it lives: Studio's suite and Studio's viz kit (what the Tableau
   and Power BI plugins draw with). Run: node test_page.js [--rows N] [--out runs/FILE.json]. Needs Playwright.
   Each fast path is checked against the row engine, and each fallback is forced (no WebAssembly, no SIMD, no GPU). */
'use strict';
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const N = +arg('--rows', 200000), OUT = arg('--out', null);
const SUITE = 'file://' + path.resolve(__dirname, '..', 'suite', 'suite.html');
let pass = 0, fail = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (c) pass++; else fail++; };
const results = { rows: N, when: new Date().toISOString(), runs: {} };

/* a seeded file of N rows, made in the page, opened as the person's own data */
async function ownFile(p, n) {
  return p.evaluate((n) => {
    let seed = 11; const rnd = () => ((seed = (seed * 1103515245 + 12345) >>> 0) / 4294967296);
    const regions = ['North', 'South', 'East', 'West', 'Hills', 'Coast', 'Lakes', 'Plains', 'Delta', 'Ridge', 'Valley', 'Bay'], kinds = ['clinic', 'hospital', 'pharmacy', 'home', 'lab'];
    const lines = ['region,kind,year,cost,age,visits'];
    for (let i = 0; i < n; i++) { const a = Math.floor(rnd() * 90); lines.push(regions[Math.floor(rnd() * 12)] + ',' + kinds[Math.floor(rnd() * 5)] + ',' + (2018 + Math.floor(rnd() * 8)) + ',' + (Math.round(rnd() * rnd() * 500000) / 100) + ',' + a + ',' + Math.floor(rnd() * (a / 10 + 2))); }
    const t0 = performance.now(); SUITE_OWN.adoptText(lines.join('\n'), 'engine-test.csv'); return performance.now() - t0;
  }, n);
}
/* the same question answered by the engine chosen now and by the row engine; every group compared to the bit */
const sameAsRows = (p, keys, m) => p.evaluate(([keys, m]) => {
  const rows = SUITE.D[SUITE_APP.st.ds], E = DERPY_ENGINES, fast = E.group(rows, keys, m), ref = SUITE.kit.groupRows(rows, keys, m);
  return { engine: fast ? fast.engine : 'rows', diff: fast ? E.compare(fast, ref) : '' };
}, [keys, m]);
const paint = (p, viz, enc) => p.evaluate(([viz, enc]) => { const A = SUITE_APP; A.st.viz = viz; A.st.enc = enc; A.st.year = null; A.st.filters = []; const t0 = performance.now(); A.paint(); return performance.now() - t0; }, [viz, enc]);

async function suiteRun(b, label, init, look) {
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: look === 'arcade' ? 'reduce' : 'no-preference' });
  if (init) await ctx.addInitScript(init);
  const p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(SUITE + '?look=' + look); await p.waitForTimeout(400);
  await p.evaluate(() => DERPY_ENGINES.ready);
  const caps = await p.evaluate(() => Object.assign({}, DERPY_ENGINES.caps, { gpu: DERPY_ENGINES.gpuName, tier: DERPY_ENGINES.tier.tier }));
  const load = await ownFile(p, N); await p.waitForTimeout(300);
  const run = { caps, load_ms: Math.round(load), n: await p.evaluate(() => SUITE.D[SUITE_APP.st.ds].length) };
  ok(run.n === N, `${label}: all ${N.toLocaleString()} rows of the file are open (tier ${caps.tier})`);
  for (const [keys, m] of [[['region'], 'cost'], [['region', 'kind'], 'cost'], [['year'], 'visits']]) {
    const r = await sameAsRows(p, keys, m); run['engine ' + keys.join('+')] = r.engine;
    ok(!r.diff, `${label}: ${keys.join(' × ')} by ${r.engine} matches the row engine to the bit ${r.diff}`);
  }
  const bars = []; for (let k = 0; k < 3; k++) bars.push(await paint(p, 'bar', { x: 'region', y: 'cost', color: '-' }));
  run.bar_paint_ms = bars.map(Math.round);
  /* the same paint with the row engine picked, and the adding-up alone, so the gain is measured, not claimed */
  await p.evaluate(() => DERPY_ENGINES.pick('tally', 'rows'));
  const rowBars = []; for (let k = 0; k < 3; k++) rowBars.push(await paint(p, 'bar', { x: 'region', y: 'cost', color: '-' }));
  await p.evaluate(() => DERPY_ENGINES.pick('tally', null));
  run.bar_paint_row_engine_ms = rowBars.map(Math.round);
  run.add_up_whole_file_ms = await p.evaluate(() => { const rows = SUITE.D[SUITE_APP.st.ds], t = f => { const ts = []; for (let k = 0; k < 5; k++) { const t0 = performance.now(); f(); ts.push(performance.now() - t0); } ts.sort((a, b) => a - b); return +ts[2].toFixed(1); };
    return { rows: t(() => SUITE.kit.groupRows(rows, ['region', 'kind'], 'cost')), chosen: t(() => DERPY_ENGINES.group(rows, ['region', 'kind'], 'cost')), engine: DERPY_ENGINES.choose('tally', rows.length).engine }; });
  ok(await p.evaluate(() => document.querySelectorAll('#view .mk').length === 12), `${label}: the bar view draws one bar per region`);
  const sc = await paint(p, 'scatter', { x: 'age', y: 'cost', color: 'kind', detail: '-' }); run.scatter_paint_ms = Math.round(sc);
  const dots = await p.evaluate(() => ({ img: !!document.querySelector('#view image.bigdots'), svgDots: document.querySelectorAll('#view circle.mk').length, cap: [...document.querySelectorAll('#view text.axl')].map(t => t.textContent).find(t => /dots/.test(t)) || '' }));
  run.scatter_caption = dots.cap;
  const shown = await p.evaluate(() => { const c = SUITE_APP.st; return c.year; });
  ok(dots.img && dots.svgDots === 0 && /^[\d,]+ dots · /.test(dots.cap) && +dots.cap.split(' ')[0].replace(/,/g, '') >= 3000, `${label}: every dot in one picture, named in the caption ("${dots.cap}"${shown ? ', year ' + shown : ''})`);
  /* each GPU path, forced: the picture has dots in it and the caption names the engine */
  if (look === 'desk' && !init) for (const eng of ['webgl2', 'webgpu']) {
    const r = await p.evaluate(async (eng) => {
      const E = DERPY_ENGINES; if (!E.caps[eng]) return { skip: true }; E.pick('draw', eng);
      const A = SUITE_APP; A.st.viz = 'scatter'; A.st.enc = { x: 'age', y: 'cost', color: 'kind', detail: '-' }; A.paint(); E.pick('draw', null);
      const img = document.querySelector('#view image.bigdots');
      for (let k = 0; k < 100 && !img.getAttribute('href'); k++) await new Promise(r => setTimeout(r, 100));   /* WebGPU's picture is read back a moment later */
      const cap = [...document.querySelectorAll('#view text.axl')].map(t => t.textContent).find(t => /dots/.test(t)) || '';
      const im = new Image(); im.src = img.getAttribute('href'); await im.decode();
      const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0);
      const d = g.getImageData(0, 0, c.width, c.height).data; let lit = 0; for (let i = 3; i < d.length; i += 4) if (d[i]) lit++;
      return { cap, lit };
    }, eng);
    if (r.skip) { console.log(`SKIP ${label}: no ${eng} here`); continue; }
    run['forced ' + eng] = r;
    ok(r.lit > 1000 && new RegExp(eng === 'webgl2' ? 'WebGL 2' : 'WebGPU').test(r.cap), `${label}: forced ${eng}: ${r.lit.toLocaleString()} lit pixels ("${r.cap}")`);
  }
  /* hover names the nearest dot */
  const box = await p.locator('#view rect.bigdots-hit').boundingBox();
  let named = false;
  for (let k = 0; k < 12 && !named; k++) { await p.mouse.move(box.x + box.width * (0.2 + k * 0.05), box.y + box.height * 0.85); await p.waitForTimeout(60); named = await p.evaluate(() => !document.getElementById('tip').hidden && /Age/.test(document.getElementById('tip').textContent)); }
  ok(named, `${label}: pointing at the picture names the dot under the pointer`);
  /* the panel, in this look's form */
  await p.evaluate(() => SUITE_ACTIONS.DO.engines()); await p.waitForTimeout(200);
  const form = await p.evaluate(() => { const e = document.querySelector('#pane-detail .eng'); return e ? e.className : ''; });
  ok(look === 'arcade' ? /eng-gauges/.test(form) : /eng-list/.test(form), `${label}: Look › Engines… opens in the Detail tab as ${look === 'arcade' ? 'gauges' : 'a list'}`);
  await p.locator('#pane-detail .eng-go').click(); await p.waitForTimeout(400);
  await p.waitForFunction(() => !!document.querySelector('#pane-detail .eng-bar.win'), null, { timeout: 120000 });
  run.race = await p.evaluate(() => DERPY_ENGINES.race.tally);
  ok(Object.keys(run.race.ok).every(k => run.race.ok[k]), `${label}: the race checked every engine against the row engine; ${run.race.winner} won`);
  if (look === 'arcade') ok(await p.evaluate(() => getComputedStyle(document.querySelector('.eng-bar u')).animationName === 'none'), `${label}: reduced motion: the race bars don't animate`);
  ok(await p.evaluate(() => !!document.querySelector('#stage > .eng-chip')), `${label}: the engine chip sits in the view's corner`);
  /* a pick is kept and used */
  await p.locator('#pane-detail .eng-job[data-job=tally] .eng-opt', { hasText: 'Typed-array columns' }).click(); await p.waitForTimeout(100);
  ok((await sameAsRows(p, ['region'], 'cost')).engine === 'columns' && await p.evaluate(() => JSON.parse(localStorage.getItem('derpy.engines')).picks.tally === 'columns'), `${label}: picking an engine uses it and keeps the pick in this browser`);
  /* the video card (rows/share.csv): giving it to a local AI moves dots to the CPU picture, keeps the mode, and is undone by Auto */
  await p.locator('#pane-detail .eng-card .eng-opt', { hasText: 'The local AI has the card' }).click(); await p.waitForTimeout(100);
  ok(await p.evaluate(() => DERPY_ENGINES.choose('draw', 1e6).engine === 'density' && localStorage.getItem('derpy.card') === 'ai_holds' && (!(DERPY_ENGINES.caps.webgpu || DERPY_ENGINES.caps.webgl2) || /set aside/.test(document.querySelector('#pane-detail .eng-job[data-job=draw] .eng-why').textContent))), `${label}: the local AI takes the card: dots go to the CPU and the panel says why`);
  ok(await p.evaluate(() => document.activeElement && document.activeElement.dataset.mode === 'ai_holds' && [...document.querySelectorAll('#pane-detail .eng-card .eng-opt')].filter(b => b.tabIndex === 0).length === 1), `${label}: the chosen card mode keeps focus after the panel redraws, and is the group's one tab stop`);
  await p.keyboard.press('ArrowRight'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => DERPY_ENGINES.card.mode === 'ai_on_cpu' && document.activeElement.dataset.mode === 'ai_on_cpu'), `${label}: an arrow key moves to the next card mode and chooses it`);
  await p.locator('#pane-detail .eng-card .eng-opt', { hasText: 'Auto (Studio first)' }).click(); await p.waitForTimeout(100);
  ok(await p.evaluate(() => DERPY_ENGINES.card.mode === '' && !localStorage.getItem('derpy.card')), `${label}: Auto gives the card back to Studio`);
  ok(!errs.length, `${label}: no page errors ${errs.join(' | ')}`);
  results.runs[label] = run;
  await ctx.close();
}

/* GPU first (our human, 2026-12-20): with a GPU the GPU draws by default; when its picture can't be read back, the
   engine is held and the next one draws the same dots, and the caption says so */
async function gpuFails(b) {
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
  await ctx.addInitScript(() => { if (window.GPUBuffer) GPUBuffer.prototype.mapAsync = function () { return Promise.reject(new Error('test: readback refused')); }; });
  const p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(SUITE + '?look=desk'); await p.waitForTimeout(400); await p.evaluate(() => DERPY_ENGINES.ready);
  const has = await p.evaluate(() => !!DERPY_ENGINES.caps.webgpu);
  if (!has) { console.log('SKIP GPU fails: no WebGPU here'); await ctx.close(); return; }
  await ownFile(p, 50000); await p.waitForTimeout(300);
  ok(await p.evaluate(() => DERPY_ENGINES.choose('draw', 50000).engine) === 'webgpu', 'GPU first: WebGPU is the default draw engine');
  await paint(p, 'scatter', { x: 'age', y: 'cost', color: 'kind', detail: '-' });
  await p.waitForFunction(() => { const i = document.querySelector('#view image.bigdots'); return i && i.getAttribute('href'); }, null, { timeout: 20000 });
  const r = await p.evaluate(() => ({ held: DERPY_ENGINES.held['draw:webgpu'] || '', cap: [...document.querySelectorAll('#view text.axl')].map(t => t.textContent).find(t => /dots/.test(t)) || '', next: DERPY_ENGINES.choose('draw', 50000).engine }));
  ok(/readback refused/.test(r.held) && /WebGL 2 dots.*\(the GPU path failed, so it (stood|stands) in\)/.test(r.cap) && r.next === 'webgl2', `GPU fails: WebGPU held ("${r.held}"), WebGL 2 drew instead ("${r.cap}")`);
  ok(!errs.length, 'GPU fails: no page errors ' + errs.join(' | '));
  results.gpu_fails = r;
  await ctx.close();
}

/* the viz kit (what the Tableau and Power BI plugins draw with): a scatter of many points becomes one picture, the
   first svg_marks_kept points keep their own marks, and the plugin shows the engine chip */
async function vizRun(b) {
  const p = await b.newPage({ viewport: { width: 1000, height: 700 } }), errs = []; p.on('pageerror', e => errs.push(e.message));
  const base = 'file://' + path.resolve(__dirname), plug = 'file://' + path.resolve(__dirname, '..', '..', '..', 'modules', 'bi-plugin', 'core');
  await p.goto(base + '/engines.c');   /* any file: URL, so the scripts below load from disk */
  await p.setContent(`<html><head><meta charset="utf-8"><link rel="stylesheet" href="${base}/../viz/viz.css"><link rel="stylesheet" href="${base}/panel.css"><link rel="stylesheet" href="${plug}/plugin.css"></head>
    <body><div style="position:relative;width:900px;height:600px"><div id="c" class="dp-root" style="width:900px;height:560px"></div></div>
    <script src="${base}/engines_data.js"></script><script src="${base}/engines.js"></script><script src="${base}/panel.js"></script><script src="${base}/../viz/viz.js"></script><script src="${plug}/plugin_core.js"></script></body></html>`);
  await p.waitForFunction(() => window.DViz && window.DERPY_ENGINES && window.DerpyPlugin);
  await p.evaluate(() => DERPY_ENGINES.ready);
  const r = await p.evaluate(() => {
    const rows = []; let seed = 3; const rnd = () => ((seed = (seed * 1103515245 + 12345) >>> 0) / 4294967296);
    for (let i = 0; i < 60000; i++) rows.push({ Member: 'm' + i, Cost: Math.round(rnd() * 1e5) / 100, Visits: Math.floor(rnd() * 30) });
    const t0 = performance.now(), out = DerpyPlugin.draw(DViz, document.getElementById('c'), rows, { x: 'Member', y: ['Cost', 'Visits'] }, { mark: 'point', width: 880, height: 520 });
    const kept = +DERPY_ENGINES.rows.policy.find(x => x.id === 'svg_marks_kept').value;
    return { ms: Math.round(performance.now() - t0), refused: out.res && out.res.refused, img: !!document.querySelector('#c image.dv-bigdots'), marks: document.querySelectorAll('#c .dv-pt').length, kept,
      note: [...document.querySelectorAll('#c text')].map(t => t.textContent).find(t => /points ·/.test(t)) || '', chip: !!document.querySelector('.eng-chip') };
  });
  ok(r.img && r.marks === r.kept, `viz kit: 60,000 points in one picture, the first ${r.kept} keep their own marks (${r.marks}); "${r.note}" in ${r.ms} ms ${r.refused || ''}`);
  ok(r.chip, 'plugin: the engine chip is there');
  await p.locator('.eng-chip').click(); await p.waitForTimeout(150);
  ok(await p.evaluate(() => !!document.querySelector('.dp-eng .eng-list')), 'plugin: the chip opens the engine panel on the right');
  ok(!errs.length, 'viz kit: no page errors ' + errs.join(' | '));
  results.viz = r;
  await p.close();
}

(async () => {
  const b = await chromium.launch({ args: ['--enable-unsafe-webgpu'] });
  const only = arg('--only', null);   /* --only desk: just the first run (the 1M timing run) */
  await suiteRun(b, 'suite desk', null, 'desk');
  if (only === 'desk') { await b.close(); if (OUT) fs.writeFileSync(OUT, JSON.stringify(results, null, 1)); console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0); }
  await suiteRun(b, 'suite arcade', null, 'arcade');
  await suiteRun(b, 'no WebAssembly', () => { delete window.WebAssembly; }, 'desk');
  await suiteRun(b, 'no SIMD', () => { const v = WebAssembly.validate; WebAssembly.validate = (bytes) => bytes.length < 40 && bytes[bytes.length - 1] === 11 && bytes.length === 31 ? false : v(bytes); }, 'desk');
  await suiteRun(b, 'no GPU', () => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { return /webgl|webgpu/.test(k) ? null : g.call(this, k, o); }; try { Object.defineProperty(navigator, 'gpu', { value: undefined }); } catch (e) { /* ignore */ } }, 'desk');
  await gpuFails(b);
  await vizRun(b);
  await b.close();
  const R = results.runs;
  ok(R['no WebAssembly'] && R['no WebAssembly']['engine region'] === 'columns', 'no WebAssembly: typed-array columns answered, and matched');
  ok(R['no SIMD'] && R['no SIMD']['engine region'] === 'wasm', 'no SIMD: plain WebAssembly answered, and matched');
  if (OUT) fs.writeFileSync(OUT, JSON.stringify(results, null, 1));
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
