// SPDX-License-Identifier: Apache-2.0
// Records the Every row tab's GIF and MP4 (DRAFT). Run from this folder: node record_rows.js, then ./to_gif.sh rows-regroup.
// Needs Playwright with Chromium, and ffmpeg. Every mark is a staged value from the embedded kernel run.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const U = 'file://' + path.resolve(__dirname, '..', 'pipeline.html') + '?cursor=1';
const W = 1280, H = 800;
async function glide(p, sel, opt={}){
  const el = await p.$(sel); const b = await el.boundingBox();
  await p.mouse.move(b.x + (opt.dx ?? b.width / 2), b.y + b.height / 2, {steps: opt.steps || 16}); return b;
}
async function clickOn(p, sel, wait){ await glide(p, sel); await p.click(sel); await p.waitForTimeout(wait); }
(async () => {
  const name = 'rows-regroup';
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport:{width:W, height:H}, recordVideo:{dir:'vid/' + name, size:{width:W, height:H}}});
  const p = await ctx.newPage(); const t0 = Date.now(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto(U + '#rows:gate'); await p.waitForTimeout(2200);
  const start = (Date.now() - t0) / 1000;
  await p.waitForTimeout(900);
  await clickOn(p, '[data-rwadj="no_ec_format"]', 2600);     // rows walk to refused
  await clickOn(p, '[data-rwadj="no_ec_format"]', 2200);     // and back
  await clickOn(p, '[data-rwp="payers"]', 1900);
  await clickOn(p, '[data-rwp="keys"]', 2300);
  await clickOn(p, '[data-rwp="clocks"]', 2000);
  await glide(p, '#rwplay'); await p.click('#rwplay');       // the triangle fills load by load
  await p.waitForTimeout(9 * 1100 + 600);
  const cv = await (await p.$('#rwcv')).boundingBox();
  const pt = await p.evaluate(() => { const g = RWS.groups.find(x => x.v === '2024-11' && x.yv.startsWith('2025-01-05')); return [g.x0 + 6, g.y0 + g.h - 6]; });
  await p.mouse.move(cv.x + pt[0], cv.y + pt[1], {steps:18}); await p.waitForTimeout(900);
  await p.mouse.click(cv.x + pt[0], cv.y + pt[1]); await p.waitForTimeout(1400);
  await clickOn(p, '[data-rwp="gate"]', 2400);
  const end = (Date.now() - t0) / 1000;
  const v = p.video(); await ctx.close(); const vp = await v.path(); await b.close();
  fs.mkdirSync('vid', {recursive:true});
  fs.writeFileSync(`vid/${name}.json`, JSON.stringify({path:vp, start, end, errs}));
  console.log(name, start.toFixed(1), end.toFixed(1), errs);
})();
