// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Record Groovy's "go learn" in two looks: the plain studio, an ask with music words basic Derpish lacks, the card
// lighting the words a pack covers, the pack learned and its whole kit landing in one edit, then the song playing on
// the piano keyboard the kit brought.
//   node modules/groovy/loft/record_learn.js [OUTDIR]   (default /mnt/project-files/studio-suite; needs playwright and ffmpeg)
// Frames are screenshot-stepped on Playwright's fake clock (1/30 s of page time per frame), so the video runs at true speed.
'use strict';
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), { execFileSync } = require('child_process');
const OUT = process.argv[2] || '/mnt/project-files/studio-suite';
const ASK = 'Lay out a digital audio workstation for me, with a kick and a piano';
const LOOKS = [['studio', 'Studio'], ['night', 'Night shift']];

async function one(look, label) {
  const TMP = '/tmp/learn-frames-' + look; fs.rmSync(TMP, { recursive: true, force: true }); fs.mkdirSync(TMP, { recursive: true });
  const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 }), p = await ctx.newPage();
  await p.addInitScript(l => { localStorage.setItem('derpy-feel', JSON.stringify({ theme: l, pack: null, tricks: {} })); }, look);
  await p.clock.install(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.join(__dirname, 'loft.html')); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]'));
  await p.evaluate(() => { LOFT.learn.plain();
    const c = document.createElement('div'); c.id = 'demosay'; c.style.cssText = 'position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:200;pointer-events:none;background:rgba(13,15,30,.86);color:#eef0ff;border-radius:10px;padding:8px 16px;font:600 15px system-ui,sans-serif;transition:opacity .25s;max-width:80vw;text-align:center';
    document.body.appendChild(c); });
  const cdp = await ctx.newCDPSession(p); await cdp.send('Animation.enable'); await cdp.send('Animation.setPlaybackRate', { playbackRate: 0.5 });
  await p.clock.pauseAt(new Date(Date.now() + 1000));
  let n = 0; const FPS = 30;
  async function frame() { await p.clock.runFor(Math.round(1000 / FPS)); await p.screenshot({ path: path.join(TMP, 'f' + String(n).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 88 }); n++; }
  async function W(ms) { for (let k = Math.max(1, Math.round(ms * FPS / 1000)); k > 0; k--) await frame(); }
  const say = t => p.evaluate(t => { const c = document.getElementById('demosay'); c.textContent = t; c.style.opacity = t ? 1 : 0; }, t);

  await say(label + ' look · A plain studio: two panels, no music rows at all'); await W(2600);
  await say('Ask it for something. It reads your words against basic Derpish'); await W(600);
  for (let i = 1; i <= ASK.length; i++) { await p.evaluate(t => { const i = document.querySelector('.ln-in'); i.value = t; }, ASK.slice(0, i)); await frame(); if (i % 2) await frame(); }
  await W(500);
  await p.evaluate(() => { const f = document.querySelector('.ln-ask'); f.requestSubmit(); });
  await W(400); await say('Gold words are not basic Derpish, and the music pack has them. So it goes and learns the pack'); await W(3600);
  await say('The whole kit lands as one edit: sounds, rules, step grid, mixer, and a piano keyboard'); await W(3400);
  await p.evaluate(() => { LOFT.learn.close(); LOFT.seek(0); LOFT.play(); }); await say('Nothing music was loaded before that ask. Now it plays, and the keys light'); await W(5200);
  await p.evaluate(() => LOFT.openPanel('arrange')); await say('Undo takes the whole kit back in one step'); await W(2200);
  await p.evaluate(() => { LOFT.stop(); LOFT.undo(); }); await W(1800); await say(''); await W(400);
  await b.close();
  const file = path.join(OUT, 'groovy-learn-' + look + '.mp4');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(TMP, 'f%05d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', file]);
  console.log(file, (n / FPS).toFixed(1) + ' s', errs.length ? 'page errors: ' + errs.slice(0, 2).join(' | ') : 'no page errors');
  return file;
}

(async () => {
  const files = []; for (const [l, label] of LOOKS) files.push(await one(l, label));
  const pair = path.join(OUT, 'groovy-learn-pair.mp4');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', files[0], '-i', files[1], '-filter_complex', '[0:v]scale=960:-2[a];[1:v]scale=960:-2[b];[a][b]hstack=inputs=2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', pair]);
  console.log(pair);
})();
