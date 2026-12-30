// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// The page in a real browser: every tab draws, the caches answer on a revisit, the planes keep "don't know", both looks
// apply their rows, reduced motion stops autoplay.   node test_page.js [out/wreck.html]   (CHROME=/path/to/chrome to pick one)
'use strict';
const { chromium } = require('playwright');
const path = require('path');
const page0 = path.resolve(process.argv[2] || path.join(__dirname, 'out', 'wreck.html'));
let fails = 0, checks = 0;
const ok = (c, msg) => { checks++; console.log((c ? 'ok   ' : 'FAIL ') + msg); if (!c) fails++; };

async function open(b, opts, query) {
  const ctx = await b.newContext({ viewport: { width: 1500, height: 920 }, ...(opts || {}) });
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + page0 + (query || ''));
  await p.evaluate(() => { localStorage.setItem('wreck-scale', 's100k'); localStorage.setItem('wreck-ux', 'glass'); });
  await p.reload();
  await p.waitForFunction(() => window.WRECK && document.getElementById('loading').hidden && document.querySelectorAll('#dxmap .node').length > 5 && (!/dash|fly/.test(location.search) || window.DASH), null, { timeout: 90000 });
  return { p, errs, ctx };
}
const inked = (p, sel) => p.evaluate(s => { const c = document.querySelector(s), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i]) n++; return n; }, sel);

(async () => {
  const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  const { p, errs, ctx } = await open(b);
  const R = await p.evaluate(() => ({ layer: WRECK_ROWS.layer.length, links: WRECK_ROWS.layer_links.length }));

  // the semantic layer: every row is an object, every link a line, and each draws its own data
  ok(await p.locator('#lsvg .obj[data-id]').count() === R.layer, 'layer draws one object per rows/layer.csv row');
  ok(await p.locator('#lsvg path.ln').count() === R.links, 'layer draws one line per rows/layer_links.csv row');
  ok(await p.locator('#lsvg .obj[data-id="t.patient.chronic"] rect').count() > 40, 'the condition-flag row draws its planes (a column per condition)');
  await p.hover('#lsvg .obj[data-id="s.cond"]');
  ok(await p.locator('#lsvg path.ln.on').count() >= 3, 'hovering dim_condition lights its lines');

  // tab 1: map + journey + card
  ok(await p.evaluate(() => { const gl = document.querySelector('#jgl'), c = document.createElement('canvas'); c.width = gl.width; c.height = gl.height; const g = c.getContext('2d'); g.drawImage(gl, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i]) n++; return n; }) > 50, 'journey dots are drawn (graphics card)');
  ok(/patients had/.test(await p.textContent('#mapcap')), 'map caption names the cohort');
  ok(await p.evaluate(() => WRECK.J.cal === 1 && /20[12][0-9]/.test(document.querySelector('#daylbl').textContent)), 'the journey opens on the calendar clock (a date, not a day count)');
  await p.selectOption('#jclock', '0'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => WRECK.J.cal === 0 && !document.querySelector('#jacute').disabled), 'the per-robot clock is one pick away');
  await p.selectOption('#jclock', '1'); await p.waitForTimeout(100);
  await p.evaluate(() => WRECK.setLayer(false));
  const robot = await p.evaluate(() => { const w = WRECK.W, ids = new Uint32Array(w.mem.buffer, w.E.wb_jsample_ptr(), 50); WRECK.pickRobot(ids[3]); return ids[3]; });
  ok((await p.textContent('#card .nm')).includes('#' + robot), 'picking a robot puts its card above the map');
  ok(/Attributed to|Not attributed/.test(await p.textContent('#card .attr')), 'the card names the robot\'s attributed doctor (or says none)');
  await p.click('#card .sheetbtn');
  await p.waitForTimeout(200);
  ok(await p.locator('#card.sheet').count() === 1, 'the card opens down into the full patient dashboard');
  ok(await p.locator('#card .shsec').count() === (await p.evaluate(() => WRECK_ROWS)).sheet.length, 'every sheet section from rows/sheet.csv is there');
  ok(await p.locator('#card .srow').count() === 7, 'seven stats (risk score included), each placed among everyone');
  ok(await p.locator('#card svg.bits rect').count() >= 4 * 40, 'the sheet shows the four bit planes');
  ok(await p.locator('#card .claims tbody tr').count() >= 1 && /(Dr\. |, (RN|NP|PA|EMT-P))/.test(await p.textContent('#card .claims')), 'every claim line names its facility and doctor');
  ok(/Panel: [0-9,]+ patients/.test(await p.textContent('#card .care')) || /Not attributed/.test(await p.textContent('#card .care')), 'the care team shows the attributed doctor\'s panel');
  ok(await p.locator('#card .twin').count() >= 3, 'robots like this one, from a scan of every robot');
  { const before = await p.textContent('#card .nm'); await p.click('#card .twin >> nth=0'); await p.waitForTimeout(150); ok((await p.textContent('#card .nm')) !== before && await p.locator('#card.sheet').count() === 1, 'a twin opens its own sheet'); }
  await p.keyboard.press('Escape'); await p.waitForTimeout(100);
  ok(await p.locator('#card.sheet').count() === 0 && await p.locator('#card .nm').count() === 1, 'Escape folds the sheet back to the card');
  ok(await p.evaluate(() => { const e = new Float32Array(WRECK.W.mem.buffer, WRECK.W.E.wb_ext(), 18); return e[WRECK.W.sIdx.home] > e[WRECK.W.sIdx.hospice] && e[WRECK.W.sIdx.home] > 12; }), 'journey bubbles grow with their crowd (home is bigger than hospice)');
  // HCC risk score: an adult with payment HCCs; the dashboard's total matches the engine, the card shows the chip, claims carry ICD-10 codes
  { const pick = await p.evaluate(() => { const w = WRECK.W, C = w.cols(); for (let q = 0; q < w.np; q += 7) { const e = C.dead[q] !== 0xFFFF && C.dead[q] < C.end[q] ? C.dead[q] : C.end[q], r = w.raf(q, Math.floor(e / 365.25)); if (r && r.paid.length >= 2) { WRECK.pickRobot(q); return { q, total: r.total.toFixed(3), n: r.paid.length }; } } return null; });
    ok(pick != null, 'some adult patient has two or more payment HCCs');
    await p.waitForTimeout(150);
    ok(/risk \d\.\d\d/.test(await p.textContent('#card .stats')), 'the card shows the risk score');
    if (!(await p.locator('#card.sheet').count())) await p.click('#card .sheetbtn');
    await p.waitForTimeout(200);
    if (await p.locator('#card .shtabs').count()) await p.click('#card .shtabs button:has-text("Risk score")');
    const rt = await p.textContent('#card .riskbox');
    ok(pick && rt.includes(pick.total) && (rt.match(/HCC \d+ ·/g) || []).length >= pick.n, 'the risk section itemises the payment HCCs and its total matches the engine (' + (pick && pick.total) + ')');
    ok(await p.locator('#card .riskbox svg.rbars rect').count() >= 2, 'a stacked bar for each scored year');
    if (!(await p.locator('#card .claims').count()) && await p.locator('#card .shtabs').count()) await p.click('#card .shtabs button:has-text("Every claim")');
    else await p.evaluate(() => document.querySelectorAll('#card details.shsec').forEach(d => d.open = true));
    ok(/\([A-Z]\d\d(\.\w+)?\)/.test(await p.textContent('#card .claims')), 'claim lines carry ICD-10 codes');
    ok(!/\brobots?\b/i.test(await p.evaluate(() => document.body.innerText)), 'the page says patients, never robots');
    ok(/Full patient dashboard|Close dashboard/.test(await p.textContent('#card .sheetbtn')), 'the button is called the full patient dashboard');
    await p.keyboard.press('Escape'); await p.waitForTimeout(100); }
  ok(await p.locator('#dxmap .mine').count() >= 1, 'the robot\'s conditions are ringed on the map');
  await p.evaluate(() => { WRECK.setDx(WRECK.W.dIdx.t2d); });
  await p.waitForTimeout(300);
  await p.evaluate(() => { WRECK.setDx(WRECK.W.dIdx.chf); });
  await p.waitForTimeout(300);
  ok(/cache/.test(await p.textContent('#hud')), 'coming back to a condition answers from the map cache');

  // the dots on the graphics card: WebGL2 draws them, every dot lands where the engine says, the CPU path is one pick
  // away, and "everyone" with a million-dot pick holds the whole cohort
  { await p.evaluate(() => { WRECK.J.playing = false; });
    ok(await p.evaluate(() => WRECK.J.draw === 'gpu' && /graphics card/.test(document.querySelector('#daylbl').textContent)), 'the journey draws on the graphics card (WebGL2)');
    const hit = await p.evaluate(() => new Promise(res => requestAnimationFrame(() => requestAnimationFrame(() => {
      const w = WRECK.W, n = WRECK.J.sample; w.E.wb_jpos(WRECK.J.u);
      const x = new Float32Array(w.mem.buffer, w.E.wb_jx() >>> 0, n), y = new Float32Array(w.mem.buffer, w.E.wb_jy() >>> 0, n), gl = document.querySelector('#jgl');
      const c = document.createElement('canvas'); c.width = gl.width; c.height = gl.height; const g = c.getContext('2d'); g.drawImage(gl, 0, 0);
      const d = g.getImageData(0, 0, c.width, c.height).data; let on = 0, tried = 0;
      for (let i = 0; i < n; i += Math.max(1, Math.floor(n / 400))) { const px = Math.round(x[i] - 0.5), py = Math.round(y[i] - 0.5); if (px < 0 || py < 0 || px >= c.width || py >= c.height) continue; tried++; if (d[(py * c.width + px) * 4 + 3] > 20) on++; }
      res({ on, tried });
    }))));
    ok(hit.tried > 50 && hit.on === hit.tried, 'every sampled dot is inked on the graphics card where the engine puts it (' + hit.on + ' of ' + hit.tried + ')');
    await p.selectOption('#jdraw', 'cpu'); await p.waitForTimeout(300);
    ok(await inked(p, '#jdots') > 100 && /engine/.test(await p.textContent('#daylbl')), 'the CPU path draws the same dots when picked');
    await p.selectOption('#jdraw', 'gpu'); await p.selectOption('#jwho', '1'); await p.selectOption('#jn', '1000000'); await p.waitForTimeout(1500);
    const big = await p.evaluate(() => [WRECK.J.sample, WRECK.W.np]);
    ok(big[0] > big[1] * 0.5 && /everyone|patients, every/.test(await p.textContent('#jcap')), 'everyone: ' + big[0] + ' dots of ' + big[1] + ' patients in one frame');
    await p.selectOption('#jwho', '0'); await p.selectOption('#jn', '20000'); await p.waitForTimeout(600); }
  // the planes: adding a condition splits robots four ways, and "don't know" is its own button
  await p.selectOption('#addterm', String(await p.evaluate(() => WRECK.W.dIdx.copd)));
  const sides = await p.locator('#sides button').allTextContents();
  ok(sides.some(t => /don't know \d/.test(t)) && sides.some(t => /^held/.test(t.trim())) && sides.some(t => /^no/.test(t.trim())), 'filter shows yes / no / don\'t know / held: ' + sides.join(' | '));
  await p.locator('#sides button', { hasText: 'don\'t know' }).click();
  await p.waitForTimeout(300);
  ok(/patients had/.test(await p.textContent('#mapcap')), 'the map redraws for the don\'t-know robots');

  // tab 2: every claim, a brush, a distinct count, and the brushed robots as a filter
  await p.keyboard.press('Escape'); await p.locator('body').press('2');
  await p.waitForTimeout(1200);
  ok(await p.evaluate(() => WRECK.S.tab) === 'claims', 'key 2 opens Every claim');
  ok(await inked(p, '#tcan') > 200, 'the terrain is drawn');
  const bx = await p.locator('#tcan').boundingBox();
  await p.mouse.move(bx.x + bx.width * 0.35, bx.y + bx.height * 0.2); await p.mouse.down();
  await p.mouse.move(bx.x + bx.width * 0.7, bx.y + bx.height * 0.7, { steps: 4 }); await p.mouse.up();
  await p.waitForTimeout(400);
  ok(/distinct patients, exact/.test(await p.textContent('#bbody')), 'a brush reports an exact distinct-robot count');
  await p.click('#bbody button.act');
  await p.waitForTimeout(500);
  ok(/brushed/.test(await p.textContent('#terms')), 'the brushed robots become the filter');

  // tab 3: the referral web
  await p.locator('body').press('3');
  await p.waitForTimeout(1500);
  ok(await inked(p, '#wcan') > 200, 'the referral web is drawn');
  ok(/moves between providers/.test(await p.textContent('#wcap')), 'the web says how many moves it counted');

  // the other look: rows/ux.csv changes the colours, the drawer and the tabs
  await p.click('.seg button[data-ux="bench"]');
  await p.waitForTimeout(400);
  ok(await p.evaluate(() => document.body.dataset.ux === 'bench' && getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() === WRECK_ROWS.ux.find(r => r.variant === 'bench' && r.key === 'bg').value), 'Workbench applies its rows');
  await p.evaluate(() => { WRECK.switchTab('map'); const w = WRECK.W, ids = new Uint32Array(w.mem.buffer, w.E.wb_jsample_ptr(), 50); WRECK.pickRobot(ids[5]); });
  await p.keyboard.press('s'); await p.waitForTimeout(150);
  ok(await p.locator('#card .shtabs button[role=tab]').count() === (await p.evaluate(() => WRECK_ROWS)).sheet.length && await p.locator('#card .shsec').count() === 1, 'Workbench shows the sheet as tabs, one section at a time');
  await p.click('#card .shtabs button >> text=Every claim line'); await p.waitForTimeout(100);
  ok(await p.locator('#card .claims tbody tr').count() >= 1, 'a Workbench tab switches the sheet section');
  await p.keyboard.press('Escape');
  await p.click('#cachebtn');
  ok(/memory cache|hits/.test(await p.textContent('#ledger')) || (await p.locator('#ledger tr').count()) > 3, 'the cache ledger lists each tab\'s cache');
  ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' / ') : ''));
  await ctx.close();

  // the fly-away dashboards (rows/dash.csv): the flow board opens zoomed on the flow, zooms out to four tiles in one grid
  {
    const f = await open(b, {}, '?fly=1&dots=8000');
    await f.p.waitForTimeout(1500);
    ok(await f.p.evaluate(() => DASH.state() === 'pre' && document.body.classList.contains('pre')), 'fly=1 opens on the flow alone');
    { const t1 = await f.p.evaluate(() => WRECK.J.t); await f.p.waitForTimeout(1200); const t2 = await f.p.evaluate(() => WRECK.J.t); ok(t2 > t1, 'the flow keeps playing after the referral web warms up (day ' + Math.round(t1) + ' → ' + Math.round(t2) + ')'); }
    const pre = await f.p.evaluate(() => [[...document.querySelectorAll('#lsvg .obj.far')].map(g => g.dataset.id).sort().join(' '), WRECK_ROWS.dash.find(r => r.board === 'flow' && r.key === 'pre_hidden').value.split(' ').sort().join(' ')]);
    ok(pre[0] === pre[1], 'before the zoom only the enhanced layer objects are hidden: ' + pre[0]);
    ok(await f.p.evaluate(() => document.querySelectorAll('.jkpi .kp').length >= 5 && !!document.querySelector('canvas.census')), 'the flow has the Patient journeys low bar: band tiles, clock, census');
    await f.p.evaluate(() => DASH.zoomOut()); await f.p.waitForTimeout(2600);
    ok(await f.p.evaluate(() => DASH.state() === 'out' && document.querySelectorAll('#dash .q').length === 4), 'zoom out: four tiles in one grid');
    ok(await f.p.evaluate(() => document.querySelectorAll('#lsvg .obj.far').length === 0), 'zoom out: every layer object is in view');
    ok(await f.p.evaluate(() => WRECK.S.robot >= 0 && WRECK.S.sheet && !!document.querySelector('.q-sheet .card.sheet')), 'the patient tile holds a full patient dashboard');
    // asking in words (rows/asks.csv + rows/tall.csv)
    const rd = await f.p.evaluate(() => [
      'what if we only included people with two visits in a year', 'at least 3 ER visits', 'no clinic visits', 'women in Franklin county with diabetes', 'more than 10 providers and without COPD'
    ].map(q => { const r = DASH.read(q); return r.terms.map(t => DASH.MEAS[t.slot].attr + t.op + t.n).sort().concat(r.conds.map(c => WRECK.DX[c.dx].dx + (c.want ? '+' : '-'))).join(' '); }));
    ok(rd[0] === 't.patient.visits_yr=2', 'two visits in a year → ' + rd[0]);
    ok(rd[1] === 't.patient.ed_days>=3', 'at least 3 ER visits → ' + rd[1]);
    ok(rd[2] === 't.patient.clinic_yr=00', 'no clinic visits → ' + rd[2]);
    ok(rd[3] === 't.patient.county=1 t.patient.sex=1 t2d+', 'women in Franklin county with diabetes → ' + rd[3]);
    ok(rd[4] === 't.patient.providers>10 copd-', 'more than 10 providers and without COPD → ' + rd[4]);
    const before = await f.p.evaluate(() => WRECK.counts().all != null ? WRECK.counts().all : WRECK.W.np);
    await f.p.fill('.askin', 'what if we only included people with two visits in a year'); await f.p.click('.askgo'); await f.p.waitForTimeout(400);
    const after = await f.p.evaluate(() => WRECK.counts().all);
    ok(after > 0 && after < before, 'the ask narrows every tile: ' + before + ' → ' + after);
    ok(/at least 2/.test(await f.p.textContent('.reading')), 'the other reading (at least 2) is one press away');
    await f.p.click('.tallf .wide'); ok(await f.p.evaluate(() => document.querySelector('#tallf').classList.contains('wide') && document.getElementById('layer').dataset.open === 'false'), 'the tall filter expands over the left and the layer tucks away');
    ok(f.errs.length === 0, 'no page errors on the flow board' + (f.errs.length ? ': ' + f.errs.join(' / ') : ''));
    await f.ctx.close();
  }
  {
    const c = await open(b, {}, '?dash=board&cam=unfold&dots=4000');
    await c.p.waitForTimeout(600);
    ok(await c.p.evaluate(() => DASH.board() === 'board' && ['kpis', 'bar', 'line', 'map', 'table', 'tall'].every(k => document.querySelector('#dash .q-' + k))), 'the classic board: cards, bars, trend, map, table, filter');
    ok(await c.p.evaluate(() => document.querySelectorAll('.q-bar .bbar').length >= 6 && document.querySelectorAll('.q-map .cty').length === WRECK_ROWS.counties.length), 'bars and counties draw');
    const n0 = await c.p.evaluate(() => +document.querySelector('.kcard b').textContent.replace(/,/g, ''));
    await c.p.evaluate(() => document.querySelector('.q-bar .bbar').dispatchEvent(new MouseEvent('click', { bubbles: true }))); await c.p.waitForTimeout(300);
    const n1 = await c.p.evaluate(() => +document.querySelector('.kcard b').textContent.replace(/,/g, ''));
    ok(n1 > 0 && n1 < n0, 'a bar press filters every tile: patients ' + n0 + ' → ' + n1);
    await c.p.evaluate(() => DASH.openData('bar')); await c.p.waitForTimeout(500);
    ok(await c.p.evaluate(() => document.querySelectorAll('.ddraw .dtab tr').length === WRECK.DX.length + 1), 'data behind the bars: every condition, not just the top ones');
    await c.p.evaluate(() => document.querySelectorAll('.ddraw .dtab tr')[2].click()); await c.p.waitForTimeout(300);
    ok(await c.p.evaluate(() => document.querySelectorAll('.ddraw .prow').length > 0), 'a row lists the patients under it');
    await c.p.evaluate(() => document.querySelector('.ddraw .prow').click()); await c.p.waitForTimeout(300);
    ok(await c.p.evaluate(() => !!document.querySelector('.ddraw .card.sheet')), 'a patient opens their full dashboard inside the drawer');
    ok(c.errs.length === 0, 'no page errors on the classic board' + (c.errs.length ? ': ' + c.errs.join(' / ') : ''));
    await c.ctx.close();
  }

  // reduced motion: nothing plays by itself
  const calm = await open(b, { reducedMotion: 'reduce' });
  await calm.p.waitForTimeout(1500);
  ok(await calm.p.evaluate(() => !WRECK.J.playing && document.body.classList.contains('calm')), 'reduced motion: the journey waits for a press');
  ok(calm.errs.length === 0, 'no page errors with reduced motion');
  await calm.ctx.close();
  await b.close();
  console.log(fails ? fails + ' of ' + checks + ' checks failed' : 'all ' + checks + ' checks pass');
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
