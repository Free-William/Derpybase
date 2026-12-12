// SPDX-License-Identifier: Apache-2.0
// Records "pick how you work": one Build view stepping through work styles from the Feel menu (feel/work_styles.csv).
// Each pick changes the theme, the adaptive workspace (Everything out or Focus), how tool buttons are shown and the
// spacing, and the adaptive layer then fills the For this task strip for what is on the shelves.
// Run: node record_styles.js && ./encode.sh studio-styles 960 10 160
const path = require('path');
const {open} = require('./capture');
const PICKS = ['storyteller', 'cockpit', 'pasta', 'ledger', 'bonkers', 'studio'];
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptrest=600#build';
  const cap = await open(url, {name: 'studio-styles', W: 1280, H: 760, settle: 1500});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove();
    try { localStorage.removeItem('derpy-style'); localStorage.removeItem('derpy-adapt'); } catch (e) {}
    FEEL.setStyle('studio'); Object.assign(state, {rows: ['month', 'payer'], vals: ['paid'], filters: [], viz: 'bars', wiring: false}); renderAll(); });
  await cap.move(760, 560, 30); await cap.wait(1500);
  await cap.start(); await cap.wait(1400);
  for (const s of PICKS){
    await cap.click('#feelopen'); await cap.wait(700);
    await cap.glide(`#feelmenu input[name=feelstyle][value="${s}"]`, {dx: 30}); await cap.wait(450);
    await cap.click(`#feelmenu input[name=feelstyle][value="${s}"]`, {dx: 30, scroll: false}); await cap.wait(500);
    await p.keyboard.press('Escape'); await cap.wait(250);
    await p.evaluate(() => { try { FEEL.openMenu(false); } catch (e) {} });
    await cap.move(760, 560, 500); await cap.wait(2600);
  }
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2200);
})();
