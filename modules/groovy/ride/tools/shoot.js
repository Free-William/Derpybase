// node tools/shoot.js <page.html> <out.png> [chart|daw] [tab]
// chart: screenshot #chart. daw: wait for the DAW, draw the waveform, play 2.5 s, screenshot.
const { chromium } = require('playwright');
(async () => {
  const [,, file, out, mode = 'daw', tab] = process.argv;
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + require('path').resolve(file));
  if (mode === 'chart') { await (await p.$('#chart')).screenshot({ path: out }); }
  else {
    await p.waitForSelector('body[data-ready]');
    await p.evaluate(async t => { await DAW.peaksFromRender(); if (t) DAW.tab(t); DAW.start(); }, tab || null);
    await p.waitForTimeout(2500);
    await p.screenshot({ path: out });
  }
  console.log(out, JSON.stringify(errs));
  await b.close();
})();
