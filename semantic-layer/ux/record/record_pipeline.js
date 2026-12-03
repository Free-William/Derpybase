// SPDX-License-Identifier: Apache-2.0
// Records the pipeline page's clips (DRAFT) from the real pipeline.html. Run from this folder:
//   node record_pipeline.js [scene], then the encode line beside each scene.
// Scenes: staging-map, curate-ai, curate-sheets, drop-a-file, rows-regroup.
// Needs Playwright with Chromium, and ffmpeg. The AI pointer in these scenes is the page's own scripted demo.
const { open } = require('./capture');
const path = require('path');
const U = 'file://' + path.resolve(__dirname, '..', 'pipeline.html') + '?cursor=1';
const W = 1220, H = 760;
const SCENES = {
  // ./encode.sh staging-map 900 10 96 pipeline-motion-staging-map
  'staging-map': async () => {
    const c = await open(U + '#intake:ec_eligibility.csv', {name: 'staging-map', W, H, settle: 1100}), p = c.page;
    await p.evaluate(() => { $('#filepane').parentElement.scrollTop = 0; });
    await c.glide('.mchip.src[data-mc="dob"]', {dx: 60}); await c.wait(700);
    await c.start(); await c.wait(1100);   // first frame: one column's road already lit
    for (const m of ['sex', 'zip', 'recipient_id']){ await c.glide(`.mchip.src[data-mc="${m}"]`, {dx: 60}); await c.wait(1300); }
    await c.glide('.mchip.key[data-mk="member_id"]', {dx: 80}); await c.wait(1300);
    await c.click('#ftree .obj[data-file="bb_claims_lines_2025Q1.csv"]', {dx: 80}); await c.wait(900);
    await c.click('#playdrift', {dx: 60}); await c.wait(300);
    await c.move(W - 40, H / 2); await c.wait(8200);
    await c.stop(2400);
  },
  // ./encode.sh curate-ai 900 8 80 pipeline-motion-curate-ai
  'curate-ai': async () => {
    const c = await open(U + '#curate', {name: 'curate-ai', W, H, settle: 1100}), p = c.page;
    await c.glide('#aiclear', {dx: 60}); await c.wait(300);
    await c.start(); await c.wait(900);
    await p.mouse.down(); await p.mouse.up(); await c.move(W - 30, 70);
    await p.waitForFunction(() => !CUR.playing, null, {timeout: 120000});
    await c.stop(3000);
  },
  // ./encode.sh curate-sheets 0 10 96 pipeline-motion-curate-sheets   (cropped to the chart, 1:1)
  'curate-sheets': async () => {
    const c = await open(U + '#curate', {name: 'curate-sheets', W, H, settle: 1100}), p = c.page;
    await p.evaluate(async () => { for (const a of D.fixes){ setAdj(a, true); } $('#cur3d').scrollIntoView({block:'start'}); });
    await c.wait(2400); await c.cropTo('#cur3d');
    const b = await (await p.$('#cur3d .s3stage')).boundingBox();
    await c.move(b.x + b.width * .5, b.y + b.height * .6, 300);
    await c.start(); await c.wait(1200);
    await p.mouse.down(); await p.mouse.up(); await c.wait(300);
    for (let i = 0; i < 5; i++){ await p.mouse.wheel(0, -60); await c.wait(750); }
    await c.wait(600);
    for (let i = 0; i < 5; i++){ await p.mouse.wheel(0, 60); await c.wait(520); }
    await c.wait(500);
    await c.stop(2200);
  },
  // ./encode.sh drop-a-file 900 10 96 pipeline-motion-drop-a-file
  'drop-a-file': async () => {
    const c = await open(U + '#intake:ec_eligibility.csv', {name: 'drop-a-file', W, H, settle: 1100}), p = c.page;
    await c.glide('#sample', {dx: 80}); await c.wait(300);
    await c.start(); await c.wait(800);
    await p.mouse.down(); await p.mouse.up(); await c.wait(1500);
    for (const m of ['BirthDt', 'Gender', 'AmtPaid', 'LineStatus', 'ClaimNbr']){ await c.glide(`.mchip.src[data-mc="${m}"]`, {dx: 50}); await c.wait(1500); }
    await c.stop(2200);
  },
  // ./encode.sh rows-regroup 900 8 96 rows-motion-regroup
  'rows-regroup': async () => {
    const c = await open(U + '#rows:gate', {name: 'rows-regroup', W, H, settle: 2600}), p = c.page;
    const tap = async (sel, wait) => { await c.click(sel, {scroll: false}); await c.wait(wait); };
    await p.evaluate(() => { const e = document.querySelector('[data-rwp="gate"]'); e.style.scrollMarginTop = '10px'; e.scrollIntoView({block: 'start'}); });   // the whole chart in view
    await c.glide('[data-rwadj="no_ec_format"]', {scroll: false}); await c.wait(300);
    await c.start(); await c.wait(1100);   // first frame: all 22,203 marks sorted by what the gate did
    await tap('[data-rwadj="no_ec_format"]', 2800);     // rows walk to refused
    await tap('[data-rwadj="no_ec_format"]', 2300);     // and back
    await tap('[data-rwp="payers"]', 2100);
    await tap('[data-rwp="keys"]', 2500);
    await tap('[data-rwp="clocks"]', 2100);
    await tap('#rwplay', 9 * 1100 + 600);               // the triangle fills load by load
    const cv = await (await p.$('#rwcv')).boundingBox();
    const pt = await p.evaluate(() => { const g = RWS.groups.find(x => x.v === '2024-11' && x.yv.startsWith('2025-01-05')); return [g.x0 + 6, g.y0 + g.h - 6]; });
    await c.move(cv.x + pt[0], cv.y + pt[1]); await c.wait(1000);
    await p.mouse.down(); await p.mouse.up(); await c.wait(1600);
    await tap('[data-rwp="gate"]', 2400);               // its 18 facts stay lit as the marks regroup
    await tap('#rwentx', 1800);                         // let go: back to the opening frame
    await c.stop(1600);
  },
};
(async () => { for (const s of process.argv[2] ? [process.argv[2]] : Object.keys(SCENES)) await SCENES[s](); })();
