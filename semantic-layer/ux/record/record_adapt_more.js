// SPDX-License-Identifier: Apache-2.0
// Two more clips of the adaptive workspace (adapt/), beside record_adapt.js, which shows the canvas itself.
//   task-shape: in Focus, one question changes shape. A date on "by" brings Calculation and Compare cutoffs to the
//               For this task strip; swapping the date for a payer brings Top N and the date's tools leave with their
//               reason; a ratio on Show brings the wiring lines; × sends one away for good; "why?" opens the ledger.
//   refused:    a model outside Studio proposes changes as rows (ADAPT.propose). Moving a home is refused by the
//               Steady gate, folding Data labels by the parity floor (Tableau has it one action away), and a copy
//               with a reason and a signal is let through. The ledger keeps the refused rows with their gates.
// Run: node record_adapt_more.js [task-shape|refused]
//      ./encode.sh adapt-task-shape 960 10 160    ./encode.sh adapt-refused 960 10 160
const path = require('path');
const {open} = require('./capture');
const U = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adapt=focus&adaptlevel=off&adaptrest=700#build';
async function begin(name, vals){
  const cap = await open(U, {name, W: 1280, H: 760, settle: 1500}), p = cap.page;
  await p.evaluate(v => { const w = document.getElementById('welcome'); w && w.remove(); try { localStorage.removeItem('derpy-adapt'); } catch (e) {}
    switchTab('build'); Object.assign(state, {rows: [], vals: v, filters: [], viz: 'bars', wiring: false}); renderAll(); }, vals);
  await cap.move(820, 560, 30); await cap.wait(900);
  // the page opens with the adaptive layer off so nothing is proposed for the page's own starting view; each take
  // switches it on (Suggest, the default) once the shelves are as the take needs them
  cap.wake = () => p.evaluate(() => ADAPT.level('suggest'));
  return cap;
}
const add = async (cap, id) => { const p = cap.page;
  await p.evaluate(id => document.querySelector(`#tree .obj[data-id="${id}"]`).scrollIntoView({block: 'center'}), id); await cap.wait(200);
  const b = await cap.glide(`#tree .obj[data-id="${id}"]`, {dx: 60, scroll: false}); await cap.wait(250);
  await p.mouse.dblclick(b.x + 60, b.y + b.height / 2); await cap.wait(500);
  await p.evaluate(() => { const d = document.querySelector('#fieldpage, .fieldpage, #fpage'); d && d.querySelector('[data-close], .close') && d.querySelector('[data-close], .close').click(); });
  await p.keyboard.press('Escape'); await cap.wait(150);
  if (process.env.DEBUG) console.log('added', id, await p.evaluate(() => [state.rows, state.vals, ADAPT.onStrip()])); };
const SCENES = {
  'task-shape': async () => {
    const cap = await begin('adapt-task-shape', ['paid']), p = cap.page;
    await cap.start(); await cap.wake(); await cap.wait(1200);
    await add(cap, 'month'); await cap.move(820, 600); await cap.wait(3000); if (process.env.DEBUG) console.log(await p.evaluate(() => [ADAPT.onStrip(), ADAPT.S.proposals.map(x => [x.rule, x.status, x.gate, x.why])]));                 // a date: Calculation, Compare cutoffs
    await cap.glide('#adstrip [data-adcopy="compare"]'); await cap.wait(1800);
    await cap.click('#sh-rows [data-rm="month"]'); await cap.wait(500);                      // the date goes, its tools go with it
    await add(cap, 'payer'); await cap.move(820, 600); await cap.wait(3000);                 // a category with no date: Top N
    await add(cap, 'pmpm'); await cap.move(820, 600); await cap.wait(3000);                  // a ratio: wiring lines
    const x = await p.$('#adstrip [data-addismiss="topn"]');
    if (x){ await cap.click(x); await cap.wait(1500); }                                       // yours wins: it stays away
    await cap.click('#adstrip [data-adwhy]'); await cap.wait(3600);                           // the ledger: every change, its reason, Undo
    await p.keyboard.press('Escape'); await cap.wait(600);
    if (cap.errs.length) console.log('page errors', cap.errs);
    await cap.stop(2000);
  },
  'refused': async () => {
    const cap = await begin('adapt-refused', ['paid']), p = cap.page;
    await p.evaluate(() => { state.rows = ['payer']; renderAll(); }); await cap.wait(1500);
    await cap.start(); await cap.wake(); await cap.wait(1000);
    await cap.click('#adtab'); await cap.wait(900);
    await p.evaluate(() => { const d = document.getElementById('adledger'); if (d){ d.open = true; d.scrollIntoView({block: 'center'}); } }); await cap.wait(900);
    const ask = (pr, ms) => p.evaluate(pr => ADAPT.propose(pr, 'outside'), pr).then(() => cap.wait(ms));
    await ask({changes: [{op: 'fold', tool: 'calc'}], reason: 'Tidy the view bar', signals: ['always']}, 2400);
    await ask({changes: [{op: 'fold', tool: 'labels'}], reason: 'Data labels are rarely used', signals: ['always']}, 2400);
    await ask({changes: [{op: 'add', tool: 'table'}], reason: 'The numbers behind PMPM are worth a look', signals: ['category']}, 2600);
    await cap.move(820, 600); await cap.wait(1800);
    if (cap.errs.length) console.log('page errors', cap.errs);
    await cap.stop(2200);
  },
};
(async () => { for (const s of process.argv[2] ? [process.argv[2]] : Object.keys(SCENES)) await SCENES[s](); })();
