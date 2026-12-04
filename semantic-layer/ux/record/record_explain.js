// SPDX-License-Identifier: Apache-2.0
// Records the explainer's boards on the real page (explain.html, snap/kit.js):
//  explain-reshape: take the as-of out and Paid total shows two values in one cell (the red tab said so); the fix puts it
//    back; an earlier as-of shows only what was known then; one row per member is refused with the reason; turn it
//    sideways; "Snap it together" rebuilds the board in front of you.
//  explain-shape: joining raw claim lines is refused (it would repeat the paid total); roll lines up first and both
//    shapes agree; make lines the fact and one big table shows the copied totals; draw it as a star.
// Run: node record_explain.js reshape && ./encode.sh explain-reshape 0 12 128
//      node record_explain.js shape && ./encode.sh explain-shape 0 12 128
const path = require('path');
const {open} = require('./capture');
const which = process.argv[2] || 'reshape';
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'explain.html');
  const cap = await open(url, {name: 'explain-' + which, W: 1240, H: 900, settle: 900});
  const p = cap.page;
  if (which === 'reshape'){
    await p.evaluate(() => { const s = document.getElementById('reshape'); window.scrollTo(0, s.getBoundingClientRect().top + scrollY - 56); });
    await p.evaluate(() => { document.querySelector('#reshape .say').style.display = 'none'; });
    await cap.cropTo('#reshape', 0);
    await cap.start(); await cap.wait(1400);
    await cap.click('#b-reshape .skit-sentence [data-out^="a_"]'); await cap.wait(2600);
    await cap.click('#o-reshape [data-rfix]'); await cap.wait(1800);
    await cap.click('#b-reshape .skit-tray .chip[data-id^="a_2024"]'); await cap.wait(2400);
    await cap.click('#b-reshape .skit-tray .chip[data-id^="a_2025-04"]'); await cap.wait(1400);
    await cap.click('#b-reshape .skit-tray .chip[data-id="g_member"]'); await cap.wait(3400);
    await cap.click('#b-reshape .snappop [data-close]'); await cap.wait(500);
    await cap.click('#b-reshape .skit-tray .chip[data-id="c_dob"]'); await cap.wait(1300);
    await cap.click('#turn'); await cap.wait(2000);
    await cap.click('#turn'); await cap.wait(900);
    await cap.click('#b-reshape .skit-replay'); await p.waitForFunction(() => !BOARDS.reshape.busy, null, {timeout: 30000}); await cap.wait(1800);
  } else {
    await p.evaluate(() => { const s = document.getElementById('shape'); window.scrollTo(0, s.getBoundingClientRect().top + scrollY - 56); document.querySelector('#shape .say').style.display = 'none'; });
    await cap.cropTo('#shape', 0);
    await cap.start(); await cap.wait(1400);
    await cap.click('#b-shape .skit-tray .chip[data-id="j_lines"]'); await cap.wait(3600);
    await cap.click('#b-shape .snappop [data-fix="0"]'); await cap.wait(2600);
    await cap.click('#b-shape .skit-sentence [data-out="j_rolled"]'); await cap.wait(900);
    await cap.click('#b-shape .skit-tray .chip[data-id="j_lines"]'); await cap.wait(1400);
    await cap.click('#b-shape .snappop [data-fix="1"]'); await cap.wait(3400);
    await cap.click('#b-shape .skit-tray .chip[data-id="f_versions"]'); await cap.wait(2600);
    await cap.click('#b-shape .skit-tray .chip[data-id="s_star"]'); await cap.wait(2600);
  }
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2600);
})();
