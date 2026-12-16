// SPDX-License-Identifier: Apache-2.0
// Clip: marks made of rows (viz/geometry/demo.html). Curves swapped from curves.csv, a lollipop dragged, a ratio
// refused by a row, then a new mark typed in as rows, a typo refused at load, fixed, and drawn.
// Run: NODE_PATH=<playwright> CHROME=/usr/bin/google-chrome node rec_geometry.js && ./encode.sh geometry-rows 1000 12 128
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.join(__dirname, '..', 'viz', 'geometry', 'demo.html');
  const cap = await open(url, {name: 'geometry-rows', W: 1400, H: 1360, settle: 1600});
  const {page} = cap;
  await cap.start(); await cap.wait(700);
  // hover a few ranks
  for (const [crop, season] of [['Peas', 'Spring'], ['Tomatoes', 'Summer'], ['Squash', 'Fall']]) {
    for (const e of await page.$$('#bump .dv-rm')) { const lab = await e.getAttribute('aria-label');
      if (lab && lab.startsWith(season + ' · ' + crop)) { await cap.glide(e, {scroll: false}); await cap.wait(650); break; } } }
  // swap curves
  for (const c of ['step', 'spring', 'wave', 'sigmoid_sharp', 'sigmoid']) { await cap.click(`#curves .chip:text-is("${c}")`, {scroll: false}); await cap.wait(c === 'sigmoid' ? 500 : 750); }
  // drag the Tomatoes lollipop down
  const heads = await page.$$('#lol .dv-rm'); const b = await heads[heads.length - 1].boundingBox();
  await cap.move(b.x + b.width / 2, b.y + b.height / 2); await cap.wait(250); await page.mouse.down();
  for (let i = 1; i <= 24; i++) { await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2 + i * 3.4); await cap.wait(22); }
  await cap.wait(250); await page.mouse.up(); await cap.wait(700);
  // a ratio on the rose: refused by a row
  await cap.click('#roseM .chip:has-text("Kg per plot")', {scroll: false}); await cap.wait(1500);
  await cap.click('#roseM .chip:has-text("Harvest")', {scroll: false}); await cap.wait(700);
  // a new mark, typed in as rows
  const EX = await page.evaluate(() => window.DVGEO_DEMO.EX);
  await cap.click('#newMarks', {scroll: false}); await page.keyboard.type(EX.marks, {delay: 9}); await cap.wait(400);
  await cap.click('#newLayers', {scroll: false});
  const [l1, l2] = EX.layers.split('\n'); const cut = l1.indexOf('w1=3') + 4;
  await page.keyboard.type(l1.slice(0, cut) + '; glow=2', {delay: 9}); await cap.wait(1700);   // refused: ribbon has no channel "glow"
  for (let i = 0; i < 8; i++) { await page.keyboard.press('Backspace'); await cap.wait(30); }
  await page.keyboard.type(l1.slice(cut) + '\n' + l2, {delay: 9}); await cap.wait(1200);
  await page.evaluate(() => document.getElementById('newCard').scrollIntoView({block: 'end', behavior: 'instant'})); await cap.wait(500);
  const pts = await page.$$('#newChart .dv-rm'); for (const i of [1, 4, 7]) if (pts[i]) { await cap.glide(pts[i], {scroll: false}); await cap.wait(600); }
  await cap.stop(2400);
})();
