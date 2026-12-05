// SPDX-License-Identifier: Apache-2.0
// Records the Dashboard's slicers and click-to-cross-filter on the real page: a Payer slicer is added and set to
// Heronwood (every tile can use it), a bar in the PMPM tile cross-filters the other tiles on its payer and month, and a
// specialty block in the icicle cross-filters again, where the PMPM tile stays untouched and its badge says why
// (member months don't carry Specialty). Run: node record_dash.js && ./encode.sh studio-slicers 900 10 128
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#dash';
  const cap = await open(url, {name: 'studio-slicers', W: 1280, H: 860, settle: 1500});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  // the dashboard area, from its title down, without the field list
  const b = await (await p.$('#v-dash')).boundingBox();
  const x = Math.floor(b.x) & ~1, y = 84, w = (1280 - x) & ~1, h = (860 - y) & ~1;
  require('fs').writeFileSync(path.join(__dirname, 'frames', 'studio-slicers', 'crop.txt'), `${w}:${h}:${x}:${y}`);
  await cap.move(1200, 150, 30); await cap.wait(400); // start the pointer in the empty end of the slicer strip
  await p.evaluate(() => clearLinks()); await cap.wait(300); // its jump there crossed a field chip
  await cap.start(); await cap.wait(900);
  // 1. + Slicer lists the dimensions and how many tiles can use each; pick Payer, then Heronwood
  await cap.move(700, 196); await cap.click('[data-dsladd]'); await cap.wait(1100);
  await cap.click('[data-dslpick="payer"]'); await cap.wait(900);
  await cap.click('.dsl-list [data-dslv="HW"]'); await cap.wait(1400);
  await cap.move(1180, 150); await p.keyboard.press('Escape'); await cap.wait(1600);
  // 2. click a bar: the other tiles are cross-filtered on its payer and month, the source tile highlights it
  const bars = await p.$$('#tiles .tile[data-ti="0"] [data-dv][data-cfd="payer"][data-cfv="HW"]');
  const bar = bars[Math.min(bars.length - 1, Math.floor(bars.length * .55))];
  // the pointer travels down the gutter between the tiles, so it doesn't hover a field chip on the way (that lights hover links)
  await cap.move(795, 200); await cap.move(795, 470);
  await cap.click(bar, {scroll: false, dy: 4}); await cap.wait(2600);
  // 3. click a specialty block: member months don't carry Specialty, so the PMPM tile is untouched and says why
  await cap.move(795, 470);
  const blk = await p.$('#tiles .tile[data-ti="1"] [data-cfd="specialty"]'), kb = await blk.boundingBox();
  await cap.click(blk, {scroll: false, dx: kb.width * .35, dy: kb.height * .82}); await cap.wait(1400);
  const badge = await p.$('#tiles .tile[data-ti="0"] [data-dslnot="cf"]');
  if (badge){ await cap.move(795, 470); await cap.glide(badge, {scroll: false}); } else console.log('no badge');
  await cap.wait(2400);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2600);
})();
