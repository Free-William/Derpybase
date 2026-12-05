// SPDX-License-Identifier: Apache-2.0
// Records the energy flow with loops (a wood-to-gas plant, PSI/EPFL figures): the plant preset pours in, Loops back comes
// off (a plain Sankey: the steam network drawn twice) and goes back on (one hub, its heat looping back under the line),
// then the keyboard walks the steps and each one lights its bands and reads its balance.
// Run: node record_loops.js && ./encode.sh loops 960 12 160
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#layers';
  const cap = await open(url, {name: 'loops', W: 1360, H: 1180, settle: 1400});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); document.querySelector('#fllayers').scrollIntoView({block: 'start'}); });
  await p.waitForTimeout(300);
  await cap.cropTo('#fllayers', 6);
  await cap.start(); await cap.wait(1000);
  await cap.click('#fllayers [data-lpre="plant"]'); await cap.wait(3200);
  // Loops back off: the board's own × on the chip
  const x = await p.evaluate(() => { const c = document.querySelector('#fllayers .skit-rail .chip[data-id="r_loop"]'); const b = c && c.querySelector('button, .x, [data-x]'); if (!b) return null; const r = b.getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; });
  if (x){ await cap.move(x.x, x.y, 600); await p.mouse.click(x.x, x.y); } else await p.evaluate(() => { const b = JSON.parse(JSON.stringify(FLOWS.layersBoard)); b.loop = []; FLOWS.layers().board.set(b); });
  await cap.wait(3000);
  await p.evaluate(() => FLOWS.apply({nodes: {by: 'plant'}, links: {via: 'flow'}, size: 'MJ', loops: true, cues: ['flow', 'balance']})); await cap.wait(3000);
  for (const id of ['dry', 'gasify', 'methan', 'steam']){
    const r = await p.evaluate(i => { const g = document.querySelector(`#fllayers .lp-node[data-node="${i}"]`); const b = g.getBoundingClientRect(); return {x: b.x + b.width / 2, y: b.y + b.height / 2}; }, id);
    await cap.move(r.x, r.y, 500); await p.focus(`#fllayers .lp-node[data-node="${id}"]`); await cap.wait(1500);
  }
  await p.evaluate(() => document.activeElement.blur()); await cap.move(1300, 200, 500);
  await cap.stop(1800);
  if (cap.errs.length) console.log('page errors:', cap.errs);
})();
