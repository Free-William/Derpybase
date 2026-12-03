// SPDX-License-Identifier: Apache-2.0
// Records docs/images/flex-motion-what-survives.gif: the 'See what survives' export panel (DRAFT), from the real
// studio.html through the shared lossless capture helper. Run from this folder:
//   node record_flex_survives.js
//   ../../../semantic-layer/ux/record/encode.sh flex-survives 900 10 96 flex-motion-what-survives
// Needs Playwright with Chromium, and ffmpeg.
const path = require('path');
const { open } = require('../../../semantic-layer/ux/record/capture');
const U = 'file://' + path.resolve(__dirname, '../../../semantic-layer/ux/studio.html') + '?cursor=1';
(async () => {
  const c = await open(U, {name: 'flex-survives', W: 1220, H: 760}), p = c.page;
  const to = async (sel, off, block = 'start') => { await p.evaluate(([s, o, b]) => { const e = document.querySelector(s); e.style.scrollMarginTop = o + 'px'; e.style.scrollMarginBottom = '14px'; e.scrollIntoView({behavior: 'smooth', block: b}); }, [sel, off, block]); await c.wait(1000); };
  await p.evaluate(() => switchTab('trip')); await c.wait(900);
  await to('#trip .surv', 46); await c.glide('#trip [data-surv="studio"]', {scroll: false}); await c.wait(500);
  await c.start(); await c.wait(1400);     // first frame: the panel on Studio, both Sankey pictures bright
  for (const k of ['powerbi', 'tableau']){
    await c.click(`#trip [data-surv="${k}"]`, {scroll: false}); await c.wait(2000);
    await to('#trip .surv table', 10); await c.move(c.W * .55, c.H * .55); await c.wait(1700);
    await to('#trip .surv table tr:last-child', 0, 'end'); await c.wait(2400);
    await to('#trip .surv', 46); await c.wait(300);
  }
  await c.click('#trip [data-surv="studio"]', {scroll: false}); await c.wait(1200);
  await c.stop(1800);
})();
