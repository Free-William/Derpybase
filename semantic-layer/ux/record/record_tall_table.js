// SPDX-License-Identifier: Apache-2.0
// Records the tall-table page, one metaphor at a time, frame by frame (DRAFT). The page draws any moment exactly
// (window.__seek), so frames are evenly spaced and each GIF loops cleanly. Run from this folder:
//   node record_tall_table.js [scene|all] [fps]     then ./tall_table_to_gif.sh
// Scenes: tower, bags, cards. Needs Playwright with Chromium, and ffmpeg.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const which = process.argv[2] || 'all', fps = +(process.argv[3] || 10), W = 1280, H = 720;
(async () => {
  const b = await chromium.launch(); const errs = [];
  for (const sc of which === 'all' ? ['tower', 'bags', 'cards'] : [which]){
    const out = path.join(__dirname, 'frames', `tall-${sc}`);
    fs.rmSync(out, {recursive: true, force: true}); fs.mkdirSync(out, {recursive: true});
    const p = await b.newPage({viewport: {width: W, height: H}});
    p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + path.resolve(__dirname, '..', 'tall_table.html') + `?rec=1&t=0&scene=${sc}`);
    await p.waitForTimeout(300);
    const T = await p.evaluate(s => window.__scene(s), sc), n = Math.round(T * fps);
    for (let i = 0; i < n; i++){
      await p.evaluate(t => window.__seek(t), i / fps);
      await p.screenshot({path: path.join(out, String(i).padStart(4, '0') + '.png')});
    }
    await p.close(); console.log(sc, n, 'frames');
  }
  await b.close(); console.log(errs.length ? errs : 'no page errors');
})();
