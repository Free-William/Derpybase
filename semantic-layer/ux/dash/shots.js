// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Screenshots of the slicer strip and a cross-filter at 1440x900 and 1280x800 (deviceScaleFactor 1), on the starter dashboard.
// Run: node shots.js [out-dir] [path/to/studio.html]
'use strict';
const path = require('path'), fs = require('fs');
const {chromium} = require('playwright');
const OUT = process.argv[2] || path.join(require('os').tmpdir(), 'dash-shots'), PAGE = process.argv[3] || path.join(__dirname, '..', 'studio.html');
fs.mkdirSync(OUT, {recursive: true});
(async () => {
  const b = await chromium.launch();
  for (const [w, h] of [[1440, 900], [1280, 800]]) {
    const p = await b.newPage({viewport: {width: w, height: h}, deviceScaleFactor: 1});
    await p.goto('file://' + path.resolve(PAGE)); await p.waitForFunction(() => window.DASH);
    await p.evaluate(() => { const x = document.getElementById('welcome'); x && x.remove(); switchTab('dash');
      DASH.addSlicer('payer', {values: ['HW', 'EC']}); DASH.addSlicer('month', {lo: '2024-03', hi: '2024-12'}); DASH.addSlicer('specialty', {values: ['Family medicine']}); });
    await p.click('#tiles .tile[data-ti="0"] [data-dv][data-cfd="payer"][data-cfv="HW"]');
    await p.mouse.move(w - 10, h - 10); await p.evaluate(() => document.getElementById('dashslicers').scrollIntoView({block: 'start'}));
    await p.screenshot({path: path.join(OUT, `dash-${w}x${h}.png`)});
    await p.click('#dashslicers [data-dsl="payer"]');
    await p.screenshot({path: path.join(OUT, `dash-${w}x${h}-open.png`)});
    await p.close();
  }
  await b.close(); console.log('wrote', OUT);
})();
