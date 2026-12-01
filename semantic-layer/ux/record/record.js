// SPDX-License-Identifier: Apache-2.0
// Records the Studio GIFs and MP4s (DRAFT). Run from this folder: node record.js [scene], then ./to_gif.sh scene.
// Needs Playwright with Chromium, and ffmpeg. Scenes: hover-links, ai-builds, sankey-sheets, tooltips.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const U = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?cursor=1';
const W = 1280, H = 800;
const TILES = `[
 {rows:['payer','month'], vals:['pmpm'], viz:'bars', t:'PMPM by payer (Finance layer)'},
 {rows:['specialty','provider'], vals:['claim_events'], viz:'tree', t:'Claims by specialty and provider (Care layer)'},
 {rows:['payer'], vals:['per_1000','claim_events','mm_any'], viz:'table', t:'Claims per 1,000 by payer (combines both)'},
 {rows:['payer','claim_status'], vals:['claim_events'], viz:'sankey', t:'Claims from payer to status (Care layer)'}]`;
async function glide(p, sel, opt={}){
  const el = typeof sel==='string' ? await p.$(sel) : sel; if (opt.scroll!==false) await el.evaluate(e => e.scrollIntoView({block:'nearest'}));
  const b = await el.boundingBox(); await p.mouse.move(b.x + (opt.dx ?? b.width*0.4), b.y + b.height/2, {steps: opt.steps || 18}); return b;
}
async function scene(name, prep, act){
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport:{width:W,height:H}, recordVideo:{dir:'vid/'+name, size:{width:W,height:H}}});
  const p = await ctx.newPage(); const t0 = Date.now(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto(U); await p.waitForTimeout(600);
  await prep(p); await p.mouse.move(W/2, H/2); await p.waitForTimeout(400);
  const start = (Date.now() - t0)/1000;
  await act(p);
  const end = (Date.now() - t0)/1000;
  const v = p.video(); await ctx.close(); const path = await v.path(); await b.close();
  fs.writeFileSync(`vid/${name}.json`, JSON.stringify({path, start, end, errs}));
  console.log(name, start.toFixed(1), end.toFixed(1), errs);
}
(async () => {
  const only = process.argv[2];
  if (!only || only==='hover-links') await scene('hover-links', async p => {
    await p.evaluate(T => { eval(T).forEach(x => { Object.assign(state, {rows:x.rows, vals:x.vals, filters:[], keyset:[], viz:x.viz}); pin(x.t); }); switchTab('dash'); $('#toast') && $('#toast').classList.remove('on'); }, TILES);
    await p.waitForTimeout(500);
  }, async p => {
    for (const id of ['payer','specialty','per_1000','pmpm']){ await glide(p, `#tree .obj[data-id="${id}"]`, {dx:60}); await p.waitForTimeout(1050); }
    await glide(p, '#tiles .tile:nth-child(3) .uchip[data-fid="claim_events"]', {scroll:false, steps:30}); await p.waitForTimeout(1600);
    await p.mouse.move(W-60, H-40, {steps:15}); await p.waitForTimeout(500);
  });
  if (!only || only==='ai-builds') await scene('ai-builds', async p => {
    await p.evaluate(() => switchTab('dash'));
  }, async p => {
    await glide(p, '#askq', {dx:40}); await p.click('#askq');
    await p.keyboard.type('Cost and care network across both layers', {delay:45}); await p.waitForTimeout(400);
    await glide(p, '#askbtn', {steps:12}); await p.evaluate(() => { AG.speed = 2.2; }); await p.click('#askbtn');
    await p.waitForFunction(() => !AG.running, null, {timeout:180000}); await p.waitForTimeout(2200);
  });
  if (!only || only==='sankey-sheets') await scene('sankey-sheets', async p => {
    await p.evaluate(() => { Object.assign(state, {rows:['payer','bill_kind','specialty','month'], vals:['paid'], filters:[], keyset:[], viz:'sankey', s3scale:'shared', s3cur:null}); switchTab('build'); });
    await p.waitForTimeout(300); await p.evaluate(() => { document.querySelector('#vizbox').scrollIntoView({block:'start'}); window.scrollBy(0,-8); });
  }, async p => {
    await p.waitForTimeout(1500);
    const b = await (await p.$('#vizbox .s3stage')).boundingBox(); await p.mouse.move(b.x + b.width*0.5, b.y + b.height*0.9, {steps:20}); await p.waitForTimeout(250); await p.mouse.down(); await p.mouse.up(); await p.waitForTimeout(300); await p.mouse.move(b.x + b.width*0.55, b.y + b.height*0.5, {steps:12});
    for (let i = 0; i < 8; i++){ await p.mouse.wheel(0, -60); await p.waitForTimeout(380); }
    await p.waitForTimeout(700);
    for (let i = 0; i < 3; i++){ await p.mouse.wheel(0, 60); await p.waitForTimeout(380); }
    await p.mouse.move(b.x + b.width*0.9, b.y - 30, {steps:12});
    await p.waitForTimeout(2600);
  });
  if (!only || only==='tooltips') await scene('tooltips', async p => {
    await p.evaluate(() => { switchTab('build'); });
  }, async p => {
    let rb; for (const id of ['pmpm','age_band','specialty']){ rb = await glide(p, `#tree .obj[data-id="${id}"]`, {dx:70}); await p.waitForTimeout(1900); }
    const tb = await (await p.$('#tip')).boundingBox(); await p.mouse.move(tb.x + 30, rb.y + rb.height/2, {steps:4}); await p.waitForTimeout(600);
    await glide(p, '#tip [data-ta="values"]', {scroll:false, steps:10}); await p.waitForTimeout(400); await p.click('#tip [data-ta="values"]'); await p.waitForTimeout(1800);
  });
})();
