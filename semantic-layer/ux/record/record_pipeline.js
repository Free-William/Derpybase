// SPDX-License-Identifier: Apache-2.0
// Records the pipeline page's staging and curate GIFs and MP4s (DRAFT). Run from this folder:
//   node record_pipeline.js [scene], then ./to_gif.sh scene.   Scenes: staging-map, curate-ai, curate-sheets, drop-a-file.
// Needs Playwright with Chromium, and ffmpeg. The AI pointer in these scenes is the page's own scripted demo.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const U = 'file://' + path.resolve(__dirname, '..', 'pipeline.html') + '?cursor=1';
const W = 1280, H = 800;
async function glide(p, sel, opt={}){
  const el = typeof sel==='string' ? await p.$(sel) : sel; if (opt.scroll!==false) await el.evaluate(e => e.scrollIntoView({block:'nearest'}));
  const b = await el.boundingBox(); await p.mouse.move(b.x + (opt.dx ?? b.width*0.4), b.y + b.height/2, {steps: opt.steps || 18}); return b;
}
async function scene(name, hash, prep, act){
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport:{width:W,height:H}, recordVideo:{dir:'vid/'+name, size:{width:W,height:H}}});
  const p = await ctx.newPage(); const t0 = Date.now(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto(U + hash); await p.waitForTimeout(900);
  await prep(p); await p.mouse.move(W/2, H/2); await p.waitForTimeout(400);
  const start = (Date.now() - t0)/1000;
  await act(p);
  const end = (Date.now() - t0)/1000;
  const v = p.video(); await ctx.close(); const vp = await v.path(); await b.close();
  fs.writeFileSync(`vid/${name}.json`, JSON.stringify({path:vp, start, end, errs}));
  console.log(name, start.toFixed(1), end.toFixed(1), errs);
}
(async () => {
  const only = process.argv[2];
  if (!only || only==='staging-map') await scene('staging-map', '#intake:ec_eligibility.csv', async p => {
    await p.evaluate(() => { $('#filepane').parentElement.scrollTop = 0; });
  }, async p => {
    for (const c of ['dob','sex','zip','recipient_id']){ await glide(p, `.mchip.src[data-mc="${c}"]`, {dx:60}); await p.waitForTimeout(1100); }
    await glide(p, '.mchip.key[data-mk="member_id"]', {dx:80}); await p.waitForTimeout(1000);
    await glide(p, '#ftree .obj[data-file="bb_claims_lines_2025Q1.csv"]', {dx:80}); await p.click('#ftree .obj[data-file="bb_claims_lines_2025Q1.csv"]'); await p.waitForTimeout(700);
    await glide(p, '#playdrift', {dx:60, steps:14}); await p.click('#playdrift'); await p.waitForTimeout(400);
    await p.mouse.move(W-40, H/2, {steps:10});
    await p.waitForTimeout(8200);
  });
  if (!only || only==='curate-ai') await scene('curate-ai', '#curate', async p => {}, async p => {
    await p.waitForTimeout(500);
    await glide(p, '#aiclear', {dx:60}); await p.click('#aiclear'); await p.mouse.move(W-30, 60, {steps:10});
    await p.waitForFunction(() => !CUR.playing, null, {timeout:120000}); await p.waitForTimeout(1500);
  });
  if (!only || only==='curate-sheets') await scene('curate-sheets', '#curate', async p => {
    await p.evaluate(async () => { for (const a of D.fixes){ setAdj(a, true); } $('#cur3d').scrollIntoView({block:'start'}); });
    await p.waitForTimeout(2200);
  }, async p => {
    const b = await (await p.$('#cur3d .s3stage')).boundingBox();
    await p.mouse.move(b.x + b.width*0.5, b.y + b.height*0.6, {steps:20}); await p.mouse.down(); await p.mouse.up(); await p.waitForTimeout(300);
    for (let i = 0; i < 5; i++){ await p.mouse.wheel(0, -60); await p.waitForTimeout(550); }
    await p.waitForTimeout(400);
    for (let i = 0; i < 5; i++){ await p.mouse.wheel(0, 60); await p.waitForTimeout(450); }
    await p.mouse.move(b.x + b.width + 20, b.y - 20, {steps:12}); await p.waitForTimeout(2400);
  });
  if (!only || only==='drop-a-file') await scene('drop-a-file', '#intake:ec_eligibility.csv', async p => {}, async p => {
    await glide(p, '#sample', {dx:80}); await p.waitForTimeout(300); await p.click('#sample'); await p.waitForTimeout(1200);
    for (const c of ['BirthDt','Gender','AmtPaid','LineStatus','ClaimNbr']){ await glide(p, `.mchip.src[data-mc="${c}"]`, {dx:50}); await p.waitForTimeout(1300); }
    await p.mouse.move(W-60, 200, {steps:12}); await p.waitForTimeout(1200);
  });
})();
