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

async function open(b, opts) {
  const ctx = await b.newContext({ viewport: { width: 1500, height: 920 }, ...(opts || {}) });
  const p = await ctx.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + page0);
  await p.evaluate(() => { localStorage.setItem('wreck-scale', 's100k'); localStorage.setItem('wreck-ux', 'glass'); });
  await p.reload();
  await p.waitForFunction(() => window.WRECK && document.getElementById('loading').hidden && document.querySelectorAll('#dxmap .node').length > 5, null, { timeout: 90000 });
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
  ok(await p.locator('#lsvg .obj[data-id="t.robot.chronic"] rect').count() > 40, 'the condition-flag row draws its planes (a column per condition)');
  await p.hover('#lsvg .obj[data-id="s.cond"]');
  ok(await p.locator('#lsvg path.ln.on').count() >= 3, 'hovering dim_condition lights its lines');

  // tab 1: map + journey + card
  ok(await inked(p, '#jdots') > 50, 'journey dots are drawn by the engine');
  ok(/robots had/.test(await p.textContent('#mapcap')), 'map caption names the cohort');
  await p.evaluate(() => WRECK.setLayer(false));
  const robot = await p.evaluate(() => { const w = WRECK.W, ids = new Uint32Array(w.mem.buffer, w.E.wb_jsample_ptr(), 50); WRECK.pickRobot(ids[3]); return ids[3]; });
  ok((await p.textContent('#card .nm')).includes('#' + robot), 'picking a robot puts its card above the map');
  ok(await p.locator('#card svg.bits rect').count() >= 4 * 40, 'the card shows its four bit planes');
  ok(await p.locator('#dxmap .mine').count() >= 1, 'the robot\'s conditions are ringed on the map');
  await p.evaluate(() => { WRECK.setDx(WRECK.W.dIdx.t2d); });
  await p.waitForTimeout(300);
  await p.evaluate(() => { WRECK.setDx(WRECK.W.dIdx.chf); });
  await p.waitForTimeout(300);
  ok(/cache/.test(await p.textContent('#hud')), 'coming back to a condition answers from the map cache');

  // the planes: adding a condition splits robots four ways, and "don't know" is its own button
  await p.selectOption('#addterm', String(await p.evaluate(() => WRECK.W.dIdx.copd)));
  const sides = await p.locator('#sides button').allTextContents();
  ok(sides.some(t => /don't know \d/.test(t)) && sides.some(t => /^held/.test(t.trim())) && sides.some(t => /^no/.test(t.trim())), 'filter shows yes / no / don\'t know / held: ' + sides.join(' | '));
  await p.locator('#sides button', { hasText: 'don\'t know' }).click();
  await p.waitForTimeout(300);
  ok(/robots had/.test(await p.textContent('#mapcap')), 'the map redraws for the don\'t-know robots');

  // tab 2: every claim, a brush, a distinct count, and the brushed robots as a filter
  await p.keyboard.press('Escape'); await p.locator('body').press('2');
  await p.waitForTimeout(1200);
  ok(await p.evaluate(() => WRECK.S.tab) === 'claims', 'key 2 opens Every claim');
  ok(await inked(p, '#tcan') > 200, 'the terrain is drawn');
  const bx = await p.locator('#tcan').boundingBox();
  await p.mouse.move(bx.x + bx.width * 0.35, bx.y + bx.height * 0.2); await p.mouse.down();
  await p.mouse.move(bx.x + bx.width * 0.7, bx.y + bx.height * 0.7, { steps: 4 }); await p.mouse.up();
  await p.waitForTimeout(400);
  ok(/distinct robots, exact/.test(await p.textContent('#bbody')), 'a brush reports an exact distinct-robot count');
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
  await p.click('#cachebtn');
  ok(/memory cache|hits/.test(await p.textContent('#ledger')) || (await p.locator('#ledger tr').count()) > 3, 'the cache ledger lists each tab\'s cache');
  ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' / ') : ''));
  await ctx.close();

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
