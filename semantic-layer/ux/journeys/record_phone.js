// SPDX-License-Identifier: Apache-2.0
// Records the phone clip (DRAFT): the portrait map that a narrow screen picks on its own, frame by frame like
// record_journeys.js. Writes frames-phone/.   node record_phone.js && NAME=patient-journeys-phone FRAMES=frames-phone ./journeys_to_gif.sh 360 12 64
const { chromium, devices } = require('playwright');
const fs = require('fs'), path = require('path');
const U = 'file://' + path.resolve(__dirname, 'journeys.html') + '?paused', OUT = path.join(__dirname, 'frames-phone');
(async () => {
  fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ ...devices['iPhone 13'], viewport: { width: 390, height: 1240 } });   // tall enough for the whole portrait map
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(U); await p.waitForTimeout(500);
  await p.evaluate(() => { FLOW.seek(-FLOW.clock.pre); for (let i = 0; i < 20; i++) FLOW.render(); });
  // frame the map and the clock above it
  const clip = await p.evaluate(() => {
    const k = document.querySelector('.dfv-row').getBoundingClientRect(), s = document.querySelector('.dfv-stage').getBoundingClientRect();
    window.scrollTo(0, k.top + scrollY - 6); return { x: 0, y: 0, width: innerWidth, height: Math.min(innerHeight, s.bottom - k.top + 12) };
  });
  let n = 0;
  const shot = async () => p.screenshot({ path: path.join(OUT, String(n++).padStart(4, '0') + '.png'), clip });
  for (let i = 0; i < 250; i++) { await p.evaluate(() => FLOW.step(0.0045)); await shot(); }
  for (let i = 0; i < 30; i++) { await p.evaluate(() => FLOW.step(0.0001)); await p.waitForTimeout(i < 8 ? 90 : 0); await shot(); }
  await b.close();
  console.log('frames', n, 'layout portrait', 'errors', errs);
})();
