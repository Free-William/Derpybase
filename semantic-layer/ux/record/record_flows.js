// SPDX-License-Identifier: Apache-2.0
// Records the Flows tab: one set of rows, and each field snapped onto the nodes changes the chart (map, bubbles, Sankey,
// alluvial, dots), then a node is dragged onto another to merge them. Run: node record_flows.js && ./encode.sh flows 960 12 160
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#flows';
  const cap = await open(url, {name: 'flows', W: 1280, H: 860, settle: 1400});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); document.querySelector('[data-flmode="map"]').click(); });
  await cap.cropTo('.fl-main', 0);
  await cap.start(); await cap.wait(1300);
  const tray = id => `.fl-board .skit-tray .chip[data-id="${id}"]`;
  await cap.click(tray('w_members')); await cap.wait(1700);
  await cap.click(tray('l_next')); await cap.wait(2300);
  await cap.click('.fl-note [data-flmovers="1"]'); await cap.wait(1600);
  await cap.click(tray('o_visit')); await cap.wait(2400);
  await cap.click('[data-flmode="dots"]'); await p.evaluate(() => { FLOWS.speed = 2; }); await cap.wait(7000);
  await cap.click('[data-flmode="network"]'); await cap.wait(1400);
  // drag Observation onto Hospital stay: they merge, and the move between them folds away
  const a = await (await p.$('.fl-canvas rect[data-node="obs"]')).boundingBox(), b = await (await p.$('.fl-canvas rect[data-node="inpt"]')).boundingBox();
  await cap.move(a.x + a.width / 2, a.y + a.height / 2); await p.mouse.down(); await cap.move(a.x + 40, a.y - 30, 400);
  await cap.move(b.x + b.width / 2, b.y + b.height / 2, 900); await cap.wait(300); await p.mouse.up(); await cap.wait(1500);
  await cap.click('[data-flmode="sankey"]'); await cap.wait(1200);
  await cap.click('.fl-canvas rect[data-node="ed"]'); await cap.wait(2200);
  // at rest after the node edit, the adaptive strip brings Reset nodes and Node rows up from the bottom of the page
  await cap.move(1180, 300, 600); await cap.wait(2600);
  await p.evaluate(() => { const s = document.getElementById('adstrip'); s && s.scrollIntoView({block: 'nearest', behavior: 'smooth'}); }); await cap.wait(1400);
  const r = await p.$('#adstrip [data-adcopy="flreset"]'); if (r){ await cap.glide(r, {scroll: false}); await cap.wait(1600); }
  await cap.stop(2400);
  if (cap.errs.length) console.log('page errors:', cap.errs);
})();
