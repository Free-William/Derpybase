// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/narrow/record/record.js OUT_DIR : records the workbook (webm), then ffmpeg makes narrow.gif / narrow.mp4.
'use strict';
const path = require('path'), fs = require('fs'), { execFileSync } = require('child_process');
const { chromium } = require('playwright');
const OUT = process.argv[2] || '/tmp/narrow-rec', MODE = process.argv[3] || 'hotels', NAME = MODE === 'claims' ? 'narrow-claims' : 'narrow';
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir: OUT, size: { width: 1440, height: 900 } } });
  const p = await ctx.newPage();
  await p.goto('file://' + path.join(__dirname, '..', 'narrow.html'));
  await p.waitForSelector('html[data-ready="1"]');
  await p.evaluate(() => document.querySelector('.how').open = false);
  const pause = ms => p.waitForTimeout(ms);
  await pause(900);
  if (MODE === 'claims'){
    await p.hover('[data-ds="claims"]'); await pause(400); await p.click('[data-ds="claims"]'); await pause(1500);
    await p.click('#addbtn'); await pause(600); await p.hover('#addpop [data-add="sdoh"]'); await pause(400); await p.click('#addpop [data-add="sdoh"]'); await pause(600);
    const c = p.locator('.cond .chip', { hasText: 'Transportation barrier' }); await c.hover(); await pause(400); await c.click(); await pause(1800);
    const er = p.locator('#c_setting g.m', { hasText: 'ER' }); await er.scrollIntoViewIfNeeded(); await er.hover(); await pause(800); await er.click(); await pause(1500);
    const back = p.locator('#c_lift [data-back]').first(); await back.scrollIntoViewIfNeeded(); await pause(500); await back.click(); await pause(1500);
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'smooth' })); await pause(900);
    await p.click('#storybtn'); await pause(600); await p.click('#storypop [data-story="cm"]'); await pause(4500);
    const row = p.locator('#c_list tr[data-key]').first(); await row.scrollIntoViewIfNeeded(); await pause(400); await row.click(); await pause(2000);
    await p.keyboard.press('Escape'); await pause(500);
  } else {
  // by hand: add a condition, pick a value
  await p.hover('#addbtn'); await pause(300); await p.click('#addbtn'); await pause(700);
  await p.hover('#addpop [data-add="deposit_type"]'); await pause(500); await p.click('#addpop [data-add="deposit_type"]'); await pause(700);
  const chip = p.locator('.cond .chip', { hasText: 'Non Refund' }); await chip.hover(); await pause(500); await chip.click(); await pause(1800);
  // the tall side's suggestion flows back
  const back = p.locator('#c_lift [data-back]').nth(2); await back.scrollIntoViewIfNeeded(); await pause(600); await back.hover(); await pause(500); await back.click(); await pause(1200);
  await p.evaluate(() => scrollTo({ top: 0, behavior: 'smooth' })); await pause(1200);
  // a star cross-filter (the key set stays)
  const bar = p.locator('#c_hotel g.m').first(); await bar.scrollIntoViewIfNeeded(); await bar.hover(); await pause(700); await bar.click(); await pause(1500);
  await p.evaluate(() => scrollTo({ top: 0, behavior: 'smooth' })); await pause(800);
  // a story: computed sentence
  await p.click('#storybtn'); await pause(600); await p.click('#storypop [data-story="families"]'); await pause(4200);
  const row = p.locator('#c_list tr[data-key]').first(); await row.scrollIntoViewIfNeeded(); await pause(500); await row.click(); await pause(2200);
  await p.keyboard.press('Escape'); await pause(600);
  }
  await ctx.close(); await b.close();
  const vid = fs.readdirSync(OUT).filter(f => f.endsWith('.webm')).map(f => path.join(OUT, f)).sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0];
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', vid, '-vf', 'fps=30,scale=1440:-2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '24', path.join(OUT, NAME + '.mp4')]);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', vid, '-vf', 'fps=8,scale=760:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle', path.join(OUT, NAME + '.gif')]);
  console.log('wrote', path.join(OUT, NAME + '.mp4'), path.join(OUT, NAME + '.gif'));
})();
