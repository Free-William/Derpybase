// SPDX-License-Identifier: Apache-2.0
// Records the Studio clips (DRAFT) from the real studio.html. Run from this folder: node record.js [scene], then the
// encode line printed beside each scene. Scenes: hover-links, ai-builds, sankey-sheets, tooltips.
// Needs Playwright with Chromium, and ffmpeg. Frames are lossless screencast PNGs (see capture.js).
const { open } = require('./capture');
const path = require('path');
const U = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?cursor=1#build';
const W = 1220, H = 760;
const TILES = `[
 {rows:['payer','month'], vals:['pmpm'], viz:'bars', t:'PMPM by payer (Finance layer)'},
 {rows:['specialty','provider'], vals:['claim_events'], viz:'tree', t:'Claims by specialty and provider (Care layer)'},
 {rows:['payer'], vals:['per_1000','claim_events','mm_any'], viz:'table', t:'Claims per 1,000 by payer (combines both)'},
 {rows:['payer','claim_status'], vals:['claim_events'], viz:'sankey', t:'Claims from payer to status (Care layer)'}]`;
const SCENES = {
  // ./encode.sh hover-links 900 10 96 semantic-motion-hover-links
  'hover-links': async () => {
    const c = await open(U, {name: 'hover-links', W, H}), p = c.page;
    await p.evaluate(T => { eval(T).forEach(x => { Object.assign(state, {rows:x.rows, vals:x.vals, filters:[], keyset:[], viz:x.viz}); pin(x.t); }); switchTab('dash'); $('#toast') && $('#toast').classList.remove('on'); }, TILES);
    await p.evaluate(() => document.querySelector('#tiles').scrollIntoView({block:'start'}));
    await c.wait(700); await c.move(W * .55, H * .5, 200);
    await c.start(); await c.wait(500);    // first frame: the finished four-tile dashboard
    // On the dashboard a field's card opens after 1.2 s of stillness and would cover the lines; a small drift along
    // the row, as a hand does, keeps the lines up for longer without it.
    for (const id of ['payer', 'specialty', 'per_1000', 'pmpm']){
      const sel = `#tree .obj[data-id="${id}"]`;
      await c.glide(sel, {dx: 90, ms: 420}); await c.wait(600); await c.glide(sel, {dx: 30, ms: 300, scroll: false}); await c.wait(600);
    }
    await c.glide('#tiles .tile:nth-child(3) .uchip[data-fid="claim_events"]', {scroll: false}); await c.wait(1900);
    await c.move(W * .55, H * .5); await c.wait(300);   // back where the loop starts
    await c.stop(1400);
  },
  // ./encode.sh ai-builds 900 8 80 semantic-motion-ai-builds
  'ai-builds': async () => {
    const c = await open(U, {name: 'ai-builds', W, H}), p = c.page;
    await p.evaluate(() => { const w = document.querySelector('#welcome'); if (w) w.remove(); switchTab('dash'); }); await c.move(W * .75, 22, 30); await c.wait(400);
    await c.click('#askq', {dx: 40}); await p.keyboard.type('Cost per member by payer ', {delay: 20}); await c.wait(300);
    await c.start();                       // first frame: the question half typed
    // not a showcase question, so the page plans it from the words and the dictionary (agentWordPlan), live
    await p.keyboard.type('and specialty over time', {delay: 55}); await c.wait(450);
    await c.glide('#askbtn'); await p.evaluate(() => { AG.speed = 2.2; }); await c.wait(150); await p.click('#askbtn');
    await p.waitForFunction(() => !AG.running, null, {timeout: 180000});
    await c.wait(700); await p.evaluate(() => document.querySelector('#tiles .tile:last-child').scrollIntoView({block:'center', behavior:'smooth'}));
    await p.waitForFunction(() => !document.querySelector('#agentlog').classList.contains('on'), null, {timeout: 20000});   // the step log closes itself
    await c.stop(3400);                    // hold on the new tile, beside the starter dashboard
  },
  // ./encode.sh sankey-sheets 0 6 64 semantic-motion-sankey-sheets   (cropped to the chart, 1:1)
  'sankey-sheets': async () => {
    // in the Night shift theme: the dark ground shows the soft sheets off (Will, 2026-12-05)
    const c = await open(U.replace('?cursor=1', '?cursor=1&feel=night'), {name: 'sankey-sheets', W, H}), p = c.page;
    // the sample rows with a real trend: US energy (EIA) every other year 2001-2025, set with the chart's Data switch
    await p.evaluate(() => { Object.assign(state, {rows:['payer','bill_kind','specialty','year'], vals:['paid'], filters:[], keyset:[], viz:'sankey', s3scale:'shared', s3cur:null, s3data:'energy'}); switchTab('build'); });
    await c.wait(300); await p.evaluate(() => { document.querySelector('#vizbox').scrollIntoView({block:'start'}); window.scrollBy(0, -8); });
    await c.wait(1800);
    const b = await (await p.$('#vizbox .s3stage')).boundingBox();
    await c.cropTo('#vizbox');
    await c.move(b.x + b.width * .5, b.y + b.height * .85, 300);
    await c.start(); await c.wait(1300);
    await p.mouse.down(); await p.mouse.up(); await c.wait(300); await c.move(b.x + b.width * .55, b.y + b.height * .5);
    for (let i = 0; i < 12; i++){ await p.mouse.wheel(0, -60); await c.wait(i ? 430 : 700); }   // back to 2001: coal's band is thick
    await c.wait(1500);
    for (let i = 0; i < 12; i++){ await p.mouse.wheel(0, 60); await c.wait(430); }    // forward to 2025: it thins, gas and solar grow
    await c.move(b.x + b.width * .9, b.y + 6); await c.wait(600);
    await c.stop(2600);
  },
  // ./encode.sh tooltips 900 10 96 semantic-motion-tooltips
  'tooltips': async () => {
    const c = await open(U, {name: 'tooltips', W, H}), p = c.page;
    await p.evaluate(() => switchTab('build')); await c.wait(500);
    let rb = await c.glide('#tree .obj[data-id="pmpm"]', {dx: 70}); await c.wait(900);
    await c.start(); await c.wait(1900);   // first frame: the PMPM card already open
    for (const id of ['age_band', 'specialty']){ rb = await c.glide(`#tree .obj[data-id="${id}"]`, {dx: 70}); await c.wait(2300); }
    const tb = await (await p.$('#tip')).boundingBox(); console.log('tip', JSON.stringify(tb));
    await c.move(tb.x + 30, rb.y + rb.height / 2, 260); await c.wait(500);
    await c.click('#tip [data-ta="values"]', {scroll: false}); await c.wait(1500);
    await c.stop(2400);
  },
};
(async () => { for (const s of process.argv[2] ? [process.argv[2]] : Object.keys(SCENES)) await SCENES[s](); })();
