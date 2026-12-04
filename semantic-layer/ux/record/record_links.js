// SPDX-License-Identifier: Apache-2.0
// Records parameter pieces and hierarchy stacks on the real page (snap/links.js):
//  1. "Medicare Advantage only" has Heronwood baked in; popping it out makes ◆ Payer pick, and the filter plugs into it;
//  2. one pick drives the filter, then a linked PMPM beside the all-payer PMPM;
//  3. Month rolls up to Year and drills back down into a stack; Payer offers its children, the one PMPM can't reach is
//     refused with the reason, and Plan stacks under Payer with its narrower sockets;
//  4. "Snap it together" rebuilds it all from empty, the parameter last so its wires find their pieces.
// Run: node record_links.js && ./encode.sh studio-links 900 12 128
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#build';
  const cap = await open(url, {name: 'studio-links', W: 1280, H: 900, settle: 1200});
  const p = cap.page;
  await p.evaluate(() => {
    document.getElementById('welcome') && document.getElementById('welcome').remove();
    Object.assign(state, {rows: ['month'], vals: ['pmpm'], filters: ['f_hw'], viz: 'line', wiring: false, links: [], params: {p_payer: 'HW'}});
    document.getElementById('wiretoggle').classList.remove('on'); renderAll();
  });
  const pick = async v => { await cap.glide('#snapwith select[data-pval]'); await cap.wait(300); await p.selectOption('#snapwith select[data-pval]', v); };
  await cap.cropTo('#buildpane', 0);
  await cap.start(); await cap.wait(1200);
  // 1. pop the baked value out into a parameter
  await cap.click('[data-mkparam="p_payer"]'); await cap.wait(2200);
  // 2. one pick: the filter follows
  await pick('EC'); await cap.wait(2200);
  // the same pick drives a calculation: PMPM for the picked payer beside the all-payer PMPM
  await cap.click('[data-lkadd="pm_pmpm_sel"]'); await cap.wait(1200);
  await cap.click('#sh-filters .chip[data-id="pf_payer"] .x'); await cap.wait(1600);
  await pick('BB'); await cap.wait(2400);
  // 3. stacks: Month rolls up to Year, then drills back down
  await cap.click('[data-rollto="year"]'); await cap.wait(1500);
  await cap.click('[data-drill="month"]'); await cap.wait(1600);
  await p.evaluate(() => { const o = document.querySelector('#tree .obj[data-id="payer"]'); o && o.scrollIntoView({block: 'center'}); });
  await p.evaluate(() => addToCanvas('payer')); await cap.wait(1500);
  await cap.click('[data-drill="settle_rule"]', {pause: 500}); await cap.wait(3000);
  await cap.click('.snappop [data-snapclose]'); await cap.wait(500);
  await cap.click('[data-drill="plan"]'); await cap.wait(2600);
  // 4. build it in front of me
  await cap.click('#snapreplay'); await p.waitForFunction(() => !SNAP.busy, null, {timeout: 40000}); await cap.wait(2600);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2600);
})();
