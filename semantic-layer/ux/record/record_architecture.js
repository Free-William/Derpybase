// SPDX-License-Identifier: Apache-2.0
// Records the architecture page frame by frame (DRAFT). The page draws any moment exactly (window.__seek), so the
// frames are evenly spaced and the GIF loops cleanly. Run from this folder:
//   node record_architecture.js [fps] [width] [height]     then ./architecture_to_gif.sh
// Needs Playwright with Chromium, and ffmpeg.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
// The default window is 1120x630 (the smallest where no label overlaps), scaled to a 960px GIF. LEAD (seconds, default 1) starts the loop
// once the first title is up, so the first frame is never blank.
const fps = +(process.argv[2] || 10), W = +(process.argv[3] || 1120), H = +(process.argv[4] || 630), LEAD = +(process.env.LEAD || 1);
const out = path.join(__dirname, 'frames', `arch-${W}x${H}`);
(async () => {
  fs.rmSync(out, {recursive: true, force: true}); fs.mkdirSync(out, {recursive: true});
  const b = await chromium.launch(); const errs = [];
  const p = await b.newPage({viewport: {width: W, height: H}, deviceScaleFactor: +(process.env.DSF || 1)});
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve(__dirname, '..', 'architecture.html') + '?rec=1&t=0');
  await p.waitForTimeout(300);
  const T = await p.evaluate(() => window.__T);
  const n = Math.round(T * fps);
  for (let i = 0; i < n; i++){
    await p.evaluate(t => window.__seek(t), (i / fps + LEAD) % T);
    await p.screenshot({path: path.join(out, String(i).padStart(4, '0') + '.png')});
  }
  await b.close();
  console.log(n, 'frames in', out, errs.length ? errs : 'no page errors');
})();
