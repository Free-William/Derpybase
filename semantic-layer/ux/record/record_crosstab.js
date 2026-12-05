// SPDX-License-Identifier: Apache-2.0
// Records the crosstab on the real page: Payer › Calendar year with paid, member months and PMPM, all on rows. The
// pointer visits an incomplete (hatched) cell, a partial one (held chains not counted) and the paid grand total,
// then sorts by PMPM (groups move together, the total stays last) and by member months.
// Run: node record_crosstab.js && ./encode.sh studio-crosstab 900 10 128
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#build';
  const cap = await open(url, {name: 'studio-crosstab', W: 1280, H: 760, settle: 1500});
  const p = cap.page;
  await p.evaluate(() => {
    const w = document.getElementById('welcome'); if (w) w.parentNode.removeChild(w);
    Object.assign(state, {rows: ['payer', 'year'], vals: ['paid', 'mm_any', 'pmpm'], filters: [], viz: 'crosstab', vz: {heat: '1', xtCols: '-'}, wiring: false});
    renderAll(); document.querySelector('#vizbox').scrollIntoView({block: 'center'});
  });
  await cap.wait(600);
  await cap.cropTo('#vizbox', 4);
  const cell = (row, col) => p.$(`#vizbox tbody tr:nth-child(${row}) td:nth-child(${col}), #vizbox tbody tr:nth-child(${row}) th:nth-child(${col})`);
  const head = txt => p.$(`#vizbox thead th:has-text("${txt}")`);
  await cap.move(300, 330, 30); await cap.start(); await cap.wait(1000);
  // 1. the hatched 2025 row: the service months 2025-04 to 2025-06 are still incomplete
  await cap.glide(await cell(3, 2), {scroll: false}); await cap.wait(1300);
  // 2. a partial cell: East Calder has held chains, so its paid total carries the badge
  await cap.glide(await cell(4, 2), {scroll: false}); await cap.wait(1300);
  // 3. the paid grand total: a sum of the cells that have a value, partial because chains are held
  await cap.glide('#vizbox tfoot td:nth-child(2), #vizbox tbody tr:last-child td:nth-child(2)', {scroll: false}); await cap.wait(1800);
  // 4. sort by PMPM: largest first, groups move with their children, the total stays at the bottom
  // (up the label column and along the header row, so the pointer crosses no PMPM cell on the way)
  await cap.glide('#vizbox thead th:first-child', {scroll: false, ms: 700});
  const ph = await head('PMPM');
  await cap.click(ph, {scroll: false}); await cap.wait(2200);
  // 5. sort by member months instead
  await cap.click(await head('Member months'), {scroll: false}); await cap.wait(2600);
  await cap.move(1240, 245, 700); await cap.wait(600);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2400);
})();
