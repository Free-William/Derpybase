// SPDX-License-Identifier: Apache-2.0
// Records the two flow hybrids: a chart inside a Sankey node is refused and its fix draws a network of charts (paid by
// payer in every node, one scale), then the dots get a journey strip, linked both ways.
// Run: node record_hybrids.js && ./encode.sh hybrids 960 12 160
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#flows';
  const cap = await open(url, {name: 'hybrids', W: 1280, H: 1500, settle: 1400});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); document.querySelector('[data-flmode="sankey"]').click(); });
  await cap.cropTo('.fl-main', 0);
  await cap.start(); await cap.wait(1200);
  const tray = id => `.fl-board .skit-tray .chip[data-id="${id}"]`;
  await cap.click(tray('g_payer')); await cap.wait(2600);
  await cap.click('.fl-board .snappop [data-fix]'); await cap.wait(3200);
  await cap.click('[data-flmode="bubbles"]'); await cap.wait(2600);
  await cap.click('[data-flmode="dots"]'); await cap.wait(1200);
  await cap.click(tray('g_strip')); await p.evaluate(() => { FLOWS.speed = 4; }); await cap.wait(800);
  await cap.click('.fl-play'); await cap.wait(5200);
  // hover a mover's row, then pick it: its dot lights up
  const r = await p.evaluate(() => { const row = document.querySelectorAll('.fl-ssvg .fl-srow')[6]; const bb = row.querySelector('.fl-shit').getBoundingClientRect(); return {x: bb.x + bb.width * .6, y: bb.y + bb.height / 2}; });
  await cap.move(r.x, r.y, 700); await cap.wait(1200);
  await p.mouse.click(r.x, r.y); await cap.wait(2600);
  await cap.stop(2000);
  if (cap.errs.length) console.log('page errors:', cap.errs);
})();
