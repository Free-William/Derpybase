// SPDX-License-Identifier: Apache-2.0
// Records the adaptive workspace on the real page (adapt/adapt.js and adapt/canvas.js): Build as Studio ships it, a
// ghost of what Focus would fold before it is chosen, Focus, the strip filling for the task, a card that locks and
// nests down to the gates, the workspace map with a drag that lands and one that is held, X-ray, and Reset.
// Run: node record_adapt.js && ./encode.sh studio-adapt 960 10 128
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptrest=700#build';
  const cap = await open(url, {name: 'studio-adapt', W: 1440, H: 860, settle: 1500});
  const p = cap.page, c = async s => { const b = await (await p.$(s)).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); try { localStorage.removeItem('derpy-adapt'); } catch (e) {} switchTab('build'); state.rows = ['month']; renderBuild(); });
  await cap.move(700, 520, 30); await cap.wait(500);
  await cap.start(); await cap.wait(1200);
  // 1. the Tools tab, then a ghost of Focus before choosing it
  await cap.click('#adtab'); await cap.wait(1200);
  await cap.glide('#adbar [data-adws="focus"]'); await cap.wait(2600);
  await p.mouse.down(); await cap.wait(60); await p.mouse.up(); await cap.wait(1400);
  // 2. rest: the strip fills for a date on by
  await cap.move(760, 600); await cap.wait(2600);
  // 3. a card on a copy: it locks, then Why, then the gates firing
  await cap.glide('#adstrip [data-adcopy="calc"] .adt'); await cap.wait(1800);
  await cap.click('#adpeek [data-adchip="why"]'); await cap.wait(1300);
  await cap.click('#adpeek [data-adchip="gates"]'); await cap.wait(2800);
  await cap.click('#adpeek [data-adchip="rule"]'); await cap.wait(1200);
  await cap.click('#adpeek [data-adchip="signals"]'); await cap.wait(2000);
  await p.keyboard.press('Escape'); await cap.wait(450); await p.keyboard.press('Escape'); await cap.wait(450); await p.keyboard.press('Escape'); await cap.wait(450); await p.keyboard.press('Escape'); await cap.wait(600);
  // 4. the map: drag a mark to the strip (it lands), then try to fold one that has no fold (held)
  await cap.click('#adbar [data-adzoom="map"]'); await cap.wait(1500);
  let [sx, sy] = await c('#admap [data-adlane="strip"]');
  await cap.glide('#admap [data-admark="wiring"]'); await cap.wait(300); await p.mouse.down(); await cap.move(sx, sy + 30, 900); await cap.wait(1500); await p.mouse.up(); await cap.wait(1500);
  let [bx, by] = await c('#admap [data-adlane="bar"]');
  await cap.glide('#admap [data-admark="labels"]'); await cap.wait(300); await p.mouse.down(); await cap.move(bx, by + 40, 900); await cap.wait(2000); await p.mouse.up(); await cap.wait(1000);
  // 5. X-ray
  await cap.click('#adbar [data-adxray]'); await cap.wait(2600); await cap.click('#adbar [data-adxray]'); await cap.wait(600);
  // 6. zoom all the way in, then Reset with its ghost
  await cap.click('#adbar [data-adzoom="rows"]'); await cap.wait(1800);
  await p.evaluate(() => { document.getElementById('adledger').open = true; document.querySelector('#adbar [data-adreset]').scrollIntoView({block: 'center'}); }); await cap.wait(500);
  await cap.glide('#adbar [data-adreset]'); await cap.wait(2000); await p.mouse.down(); await cap.wait(60); await p.mouse.up(); await cap.wait(1200);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2400);
})();
