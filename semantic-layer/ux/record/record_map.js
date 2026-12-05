// SPDX-License-Identifier: Apache-2.0
// Records the ZIP3 map on the real page: PMPM by ZIP3, a restricted field. The pointer visits areas with fewer than
// 11 members (suppressed, hatched, "<11", never a value or a shade) and an area with no member, then clicks a
// suppressed area, which doesn't drill to member rows.
// Run: node record_map.js && ./encode.sh studio-map 900 10 128
const path = require('path'), fs = require('fs');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#build';
  const cap = await open(url, {name: 'studio-map', W: 1280, H: 860, settle: 1500});
  const p = cap.page;
  await p.evaluate(() => {
    const w = document.getElementById('welcome'); if (w) w.parentNode.removeChild(w);
    Object.assign(state, {rows: ['zip3'], vals: ['pmpm'], filters: [], viz: 'map', wiring: false});
    renderAll();
    const ban = [...document.querySelectorAll('#buildpane .warn')].find(d => /ZIP3 is restricted/.test(d.textContent));
    window.scrollTo(0, 0); ban.scrollIntoView({block: 'start'}); window.__ban = ban;
  });
  await cap.wait(600);
  // the restricted-field banner down to the map card's notes
  const r = await p.evaluate(() => { const a = window.__ban.getBoundingClientRect(), v = document.querySelector('#vizbox').getBoundingClientRect(); return {x: v.x, y: a.y, w: v.width, b: v.bottom}; });
  const x = Math.max(0, Math.floor(r.x - 6)), y = Math.max(0, Math.floor(r.y - 6)), w = Math.ceil(r.w + 12) & ~1, h = Math.min(860 - y, Math.ceil(r.b - r.y + 10)) & ~1;
  fs.writeFileSync(path.join(__dirname, 'frames', 'studio-map', 'crop.txt'), `${w}:${h}:${x}:${y}`);
  const hex = z => p.$(`#vizbox polygon.dv-tile[aria-label^="${z} "]`);
  const at = async (z, ms) => { const e = await hex(z); if (!e) { console.log('no area', z); return; } await cap.glide(e, {scroll: false, dx: 15, dy: 18}); await cap.wait(ms); };
  await cap.move(1250, 500, 30); await cap.start(); await cap.wait(1000);
  // 2. fewer than 11 members: suppressed, hatched and marked <11; no value, no shade
  await at('010', 1600); await at('024', 1500); await at('030', 1300);
  // 3. no member here at all: an outline, not a zero
  await at('014', 1300);
  // 4. a click doesn't drill: the rows behind an area would name its members
  await at('023', 300); await p.mouse.down(); await cap.wait(60); await p.mouse.up(); await cap.wait(2000);
  await cap.move(1250, 500, 700); await cap.wait(600);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2400);
})();
