// SPDX-License-Identifier: Apache-2.0
// Records the layered Sankey of US energy (EIA): the board snaps itself together piece by piece (nodes, a network,
// bands, a layer per year, then the cues), then the years play from 2015 to 2025 with the ghosts, badges and deck.
// Run: node record_layers.js && ./encode.sh layers 960 12 160
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#layers';
  const cap = await open(url, {name: 'layers', W: 1360, H: 1300, settle: 1400});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); document.querySelector('#fllayers').scrollIntoView({block: 'start'}); });
  await p.waitForTimeout(300);
  await cap.cropTo('#fllayers', 6);
  await cap.start(); await cap.wait(1400);
  const snap = await p.evaluateHandle(() => [...document.querySelectorAll('#fllayers button')].find(x => /Snap it together/.test(x.textContent)));
  const bb = await snap.boundingBox(); await cap.move(bb.x + bb.width / 2, bb.y + bb.height / 2, 600); await p.mouse.click(bb.x + bb.width / 2, bb.y + bb.height / 2);
  for (let i = 0; i < 90 && await p.evaluate(() => !!document.querySelector('#fllayers .busy')); i++) await cap.wait(150);
  await cap.wait(1200);
  await cap.click('#fllayers .lx-card[data-year="2015"]'); await cap.wait(1800);
  await cap.click('#fllayers [data-lx="play"]');
  for (let i = 0; i < 120 && await p.evaluate(() => FLOWS.layers().K.playing); i++) await cap.wait(150);
  await cap.wait(1000);
  // hover the solar band in front: its tooltip has every year
  const s = await p.evaluate(() => { const r = document.querySelector('#fllayers .lx-node[data-node="solar"]').getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; });
  await cap.move(s.x, s.y, 700); await cap.wait(1400);
  await cap.stop(2200);
  if (cap.errs.length) console.log('page errors:', cap.errs);
})();
