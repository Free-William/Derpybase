// SPDX-License-Identifier: Apache-2.0
// Records "start from a source" on the real page (adapt/source.js): the picker opens from the Tools bar, Claim event
// is chosen, Build makes a first view from it, the field list regroups by table, Focus folds the rest, the strip
// fills at rest, a next field is added from the line beside the chart, then the source is changed to Provider.
// Run: node record_source.js && ./encode.sh studio-source 960 10 128
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptrest=700#build';
  const cap = await open(url, {name: 'studio-source', W: 1440, H: 860, settle: 1500});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); try { localStorage.removeItem('derpy-adapt'); } catch (e) {} switchTab('build'); });
  await cap.move(700, 520, 30); await cap.wait(500);
  await cap.start(); await cap.wait(1000);
  await cap.click('#adtab'); await cap.wait(1000);
  await cap.click('#adbar .adsrcbtn'); await cap.wait(1800);
  await cap.glide('#adsrc [data-adsrc="member_month"]'); await cap.wait(900);
  await cap.glide('#adsrc [data-adsrc="claim_event"]'); await cap.wait(1200);
  await p.mouse.down(); await cap.wait(60); await p.mouse.up(); await cap.wait(2600);
  await cap.move(760, 640); await cap.wait(2400);
  const chip = await p.$('#adnext [data-adshelf="rows"]'); if (chip){ await cap.click(chip); await cap.wait(2600); }
  await cap.move(760, 640); await cap.wait(1800);
  await cap.click('#adnext [data-adsrcopen]'); await cap.wait(1500);
  await cap.click('#adsrc [data-adsrc="provider"]'); await cap.wait(3000);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2400);
})();
