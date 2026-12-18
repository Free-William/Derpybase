// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Origami, checked. It builds the page (bad rows stop the build, named by the check that caught them: build.py runs
// gate.js itself), then in a real browser: every pattern folds rigidly in 3D from 0% to 100% with exact crease lengths
// and zero seam tear; breaks to Kawasaki, Maekawa, Big-Little-Big and even degree are held with a red ghost; with the
// gate off a Kawasaki break goes in and opens a visible red seam tear in 3D; dragging a vertex previews the green
// Kawasaki locus and snaps cleanly near it; numeric edits and crease flips go through the same gate; undo writes the
// opposite rows; sound stays off until turned on; reduced motion keeps folding still; contrast passes in every Studio
// theme; a phone gets no sideways scroll.
// Run: node modules/origami/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium;
try { ({chromium} = require('playwright')); } catch (e) {
  try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) {
    console.log('SKIP: Playwright is not installed'); process.exit(0);
  }
}
const HERE = __dirname, PAGE = path.join(HERE, 'origami.html'), BUILD = path.join(HERE, 'build.py');
const PY = process.platform === 'win32'
  ? (spawnSync('python', ['--version']).status === 0 ? 'python' : 'python3')
  : (spawnSync('python3', ['--version']).status === 0 ? 'python3' : 'python');
let pass = 0, fail = 0;
const ok = (c, name, detail) => {
  if (c) pass++;
  else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 400) : '')); }
};

const built = spawnSync(PY, [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes origami.html from the rows', built.stdout + built.stderr);

const BAD = [
  ['vertices', s => s.replace('miura_cell,v0,50,50,interior', 'miura_cell,v0,66,50,interior'), /\[kawasaki\]/, 'a vertex shifted off Kawasaki 180 deg'],
  ['creases', s => s.replace('miura_cell,v0,e1,M', 'miura_cell,v0,e1,V'), /\[maekawa\]/, 'a crease flip breaking Maekawa |M-V|=2'],
  ['creases', s => s.replace('kite_vertex,v0,e0,V', 'kite_vertex,v0,e0,M').replace('kite_vertex,v0,e2,M', 'kite_vertex,v0,e2,V'), /\[no_self_fold\]/, 'a narrow wedge pinched between two mountains (Big-Little-Big)'],
  ['creases', s => s.replace('miura_cell,v0,e3,M\n', ''), /\[even_degree\]/, 'an interior vertex with odd degree'],
  ['creases', s => s + 'miura_cell,v0,zz,M\n', /\[known_vertex\]/, 'a crease to a vertex that does not exist'],
  ['creases', s => s + 'miura_cell,v0,e1,M\n', /\[no_zero_crease\]/, 'a duplicate crease'],
  ['creases', s => s + 'miura_cell,e0,c2,M\n', /\[no_crossing\]/, 'two creases crossing without a vertex'],
  ['vertices', s => s.replace('miura_cell,v0,50,50,interior', 'miura_cell,v0,105,50,interior'), /\[inside_sheet\]/, 'an interior vertex outside the sheet'],
  ['vertices', s => s.replace('miura_cell,v0,50,50,interior', 'miura_cell,v0,5x0,50,interior'), /not a number/, 'a coordinate that is not a number'],
];
for (const [table, edit, says, name] of BAD){
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'origami-'));
  fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'), before = fs.readFileSync(f, 'utf-8'), after = edit(before), out = path.join(dir, 'out.html');
  fs.writeFileSync(f, after);
  const r = spawnSync(PY, [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {ORIGAMI_ROWS: dir, ORIGAMI_OUT: out})});
  ok(before !== after && r.status !== 0 && !fs.existsSync(out) && says.test(r.stdout + r.stderr), 'the build refuses ' + name, (r.stdout + r.stderr).slice(0, 300));
  fs.rmSync(dir, {recursive: true, force: true});
}

async function launchBrowser(){
  try { return await chromium.launch(); }
  catch (e){ return await chromium.launch({channel: 'chrome'}); }
}

(async () => {
  const b = await launchBrowser();
  const p = await (await b.newContext({viewport: {width: 1440, height: 1000}})).newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.addInitScript(() => {
    window.__audio = 0;
    const A = window.AudioContext;
    window.AudioContext = function(){ window.__audio++; return new A(); };
  });
  await p.goto('file:///' + PAGE.replace(/\\/g, '/'));
  await p.waitForTimeout(300);
  await p.evaluate(() => ORIGAMI.play(false));

  ok(await p.evaluate(() => !FEEL.sound && window.__audio === 0), 'sound is off and no audio starts on its own');

  // 1. Every pattern folds rigidly from 0% to 100% with exact crease lengths and zero seam tear
  for (const id of ['miura_cell', 'kite_vertex', 'waterbomb', 'miura_sheet']){
    const r = await p.evaluate(id => {
      document.querySelector(`[data-pat="${id}"]`).click();
      let worstLen = 0, worstSeam = 0, tears = 0;
      for (const t of [0, 0.25, 0.5, 0.75, 1.0]){
        const f = Origami.fold(ORIGAMI.R, id, t);
        worstLen = Math.max(worstLen, f.maxLenErr);
        worstSeam = Math.max(worstSeam, f.maxSeamErr);
        tears += f.tears.length;
      }
      const wantC = ORIGAMI.R.creases.filter(c => c.pattern === id).length;
      const wantV = ORIGAMI.R.vertices.filter(v => v.pattern === id).length;
      const wantInt = ORIGAMI.R.vertices.filter(v => v.pattern === id && v.kind === 'interior').length;
      return {
        worstLen, worstSeam, tears,
        creases: document.querySelectorAll('.og-cp line.crease:not(.hit)').length, wantC,
        verts: document.querySelectorAll('.og-cp [data-vertex]').length, wantV,
        rows: document.querySelectorAll('.og-verts tbody tr').length, wantInt,
        faces: document.querySelectorAll('.og-3d polygon.face').length
      };
    }, id);
    ok(r.worstLen < 1e-6 && r.worstSeam < 1e-6 && r.tears === 0,
      `${id}: folds rigidly 0%..100% (len ${r.worstLen.toExponential(1)}, seam ${r.worstSeam.toExponential(1)})`, r);
    ok(r.creases === r.wantC && r.verts === r.wantV && r.rows === r.wantInt && r.faces >= 4,
      `${id}: SVG creases, vertices, table rows and 3D faces match the CSV rows`, r);
  }

  // 2. Held breaks on miura_sheet (Kawasaki, Maekawa, even degree)
  const h1 = await p.evaluate(() => {
    const before = JSON.stringify(ORIGAMI.R.vertices);
    document.querySelector('[data-brk="shift_v11"]').click();
    const batch = ORIGAMI.S.batches.slice(-1)[0];
    return {st: batch.status, pr: batch.problems[0], same: JSON.stringify(ORIGAMI.R.vertices) === before,
      ghost: document.querySelectorAll('.og-cp .ghost').length, card: !document.querySelector('.og-holdcard').hidden};
  });
  ok(h1.st === 'held' && /Kawasaki/.test(h1.pr) && h1.same && h1.ghost > 0 && h1.card,
    'shifting v11 off Kawasaki is held; rows unchanged and red ghost + hold card appear', h1);

  const h2 = await p.evaluate(() => { document.querySelector('[data-brk="flip_link"]').click(); return ORIGAMI.S.batches.slice(-1)[0]; });
  ok(h2.status === 'held' && /Maekawa/.test(h2.problems[0]), 'flipping v11-v12 to M is held by Maekawa', h2.problems);

  const h3 = await p.evaluate(() => { document.querySelector('[data-brk="drop_link"]').click(); return ORIGAMI.S.batches.slice(-1)[0]; });
  ok(h3.status === 'held' && /even number/.test(h3.problems[0]), 'removing a crease is held by even-degree check', h3.problems);

  // 2b. Regression (PR 230 review): miura_sheet v11 -> (32.04, 29.79) passes local flat-fold checks
  // while tearing the 3D rigid preview (3 tears, ~0.38 units at 50%); both drag preview and commit
  // must report local flat-fold pass and rigid preview tear as distinct results.
  const v11Pt = await p.evaluate(() => {
    ORIGAMI.setFold(0.5);
    const svg = document.querySelector('.og-cp'), rc = svg.getBoundingClientRect();
    const toClient = (sx, sy) => [rc.left + (34 + sx * 2.92) / 360 * rc.width, rc.top + (34 + sy * 2.92) / 360 * rc.height];
    return {start: toClient(32, 30), target: toClient(32.04, 29.79)};
  });
  await p.mouse.move(v11Pt.start[0], v11Pt.start[1]);
  await p.mouse.down();
  await p.mouse.move(v11Pt.target[0], v11Pt.target[1], {steps: 3});
  const pvTear = await p.evaluate(() => ({
    cls: document.querySelector('.og-preview').className,
    txt: document.querySelector('.og-preview').textContent,
    tears: ORIGAMI.S.preview && ORIGAMI.S.preview.rigid ? ORIGAMI.S.preview.rigid.tears : -1
  }));
  await p.mouse.up();
  await p.evaluate(() => {
    // Undo drag if it snapped/committed, then commit the exact (32.04, 29.79) regression point with Gate on
    if (ORIGAMI.S.batches.slice(-1)[0] && ORIGAMI.S.batches.slice(-1)[0].status === 'admitted') {
      document.querySelector('[data-act="undo"]').click();
    }
    const cur = ORIGAMI.R.vertices.find(v => v.pattern === 'miura_sheet' && v.vertex === 'v11');
    ORIGAMI.propose([{op: 'replace', table: 'vertices', old: cur, row: Object.assign({}, cur, {x: '32.04', y: '29.79'})}], 'Move vertex v11 to (32.04, 29.79)');
  });
  const regTear = await p.evaluate(() => {
    const b = ORIGAMI.S.batches.slice(-1)[0];
    return {
      status: b.status, localOk: b.localOk, rigidTears: b.rigidTears, rigidSeamErr: b.rigidSeamErr,
      said: ORIGAMI.lastSaid,
      openHidden: document.querySelector('.og-open').hidden,
      openClass: document.querySelector('.og-open').className,
      openText: document.querySelector('.og-open').textContent,
      meterText: document.querySelector('[data-meter]').textContent,
      meterBad: document.querySelector('[data-meter]').classList.contains('bad'),
      badgeText: document.querySelector('.og-batches li .st.warn') ? document.querySelector('.og-batches li .st.warn').textContent : ''
    };
  });
  ok(pvTear.cls.includes('warn') && /Local flat-fold passes/.test(pvTear.txt) && /rigid 3D preview tears/.test(pvTear.txt) && pvTear.tears > 0,
    'dragging miura_sheet v11 onto a locally valid but tearing snap point warns distinctly in preview', pvTear);
  ok(regTear.status === 'admitted' && regTear.localOk && regTear.rigidTears === 3 && regTear.rigidSeamErr > 0.35 &&
    /Local flat-fold checks pass, but rigid 3D preview tears: 3 seam tears/.test(regTear.said) &&
    !regTear.openHidden && regTear.openClass.includes('warn') && /Rigid 3D preview tears/.test(regTear.openText) &&
    regTear.meterBad && /3 seam tears/.test(regTear.meterText) && /rigid tear: 3/.test(regTear.badgeText),
    'committing miura_sheet v11=(32.04, 29.79) with gate on reports local flat-fold pass and rigid 3D seam tear distinctly', regTear);
  await p.evaluate(() => { document.querySelector('[data-act="undo"]').click(); });

  // 3. Big-Little-Big held on kite_vertex (passes Kawasaki + Maekawa, caught ONLY by crimp check)
  const h4 = await p.evaluate(() => {
    document.querySelector('[data-pat="kite_vertex"]').click();
    document.querySelector('[data-brk="pinch_wedge"]').click();
    return ORIGAMI.S.batches.slice(-1)[0];
  });
  ok(h4.status === 'held' && /Big-Little-Big/.test(h4.problems[0]), 'pinching kite_vertex 53 deg wedge is held by Big-Little-Big', h4.problems);

  // 4. Gate off on miura_cell -> broken Kawasaki goes in and visibly opens a red seam tear in 3D!
  const tear = await p.evaluate(() => {
    document.querySelector('[data-pat="miura_cell"]').click();
    document.querySelector('[data-gate]').click();
    document.querySelector('[data-brk="shift_v0"]').click();
    ORIGAMI.setFold(0.8);
    return {
      open: !document.querySelector('.og-open').hidden,
      tears: ORIGAMI.folded.tears.length,
      seamErr: ORIGAMI.folded.maxSeamErr,
      tearEls: document.querySelectorAll('.og-3d .tear').length,
      meterBad: document.querySelector('[data-meter]').classList.contains('bad')
    };
  });
  ok(tear.open && tear.tears > 0 && tear.seamErr > 1 && tear.tearEls > 0 && tear.meterBad,
    'with gate off, a Kawasaki break goes in and opens a visible red seam tear in the 3D folded paper', tear);

  // Undo restores clean state and closes the seam tear
  await p.evaluate(() => {
    document.querySelector('[data-act="undo"]').click();
    document.querySelector('[data-gate]').click();
  });
  ok(await p.evaluate(() => ORIGAMI.folded.tears.length === 0 && ORIGAMI.folded.maxSeamErr < 1e-6 &&
    JSON.stringify(ORIGAMI.R.vertices) === JSON.stringify(ORIGAMI_ROWS.vertices)),
    'undo writes the opposite rows, closes the seam tear, and restores vertices.csv');

  // 5. Drag vertex along Kawasaki locus (snaps cleanly and admits!) + far off locus (held!)
  const vPt = await p.evaluate(() => {
    const c = document.querySelector('.og-cp [data-vertex="v0"]').getBoundingClientRect();
    return [c.x + c.width / 2, c.y + c.height / 2];
  });
  await p.mouse.move(vPt[0], vPt[1]);
  await p.mouse.down();
  await p.mouse.move(vPt[0] + 4, vPt[1] - 26, {steps: 5});
  const midOk = await p.evaluate(() => ({
    locus: document.querySelectorAll('.og-cp .locus').length,
    pv: !!ORIGAMI.S.preview,
    txt: document.querySelector('.og-preview').textContent
  }));
  await p.mouse.up();
  const endOk = await p.evaluate(() => ({
    batch: ORIGAMI.S.batches.slice(-1)[0],
    seam: Origami.fold(ORIGAMI.R, 'miura_cell', 0.7).maxSeamErr
  }));
  ok(midOk.locus > 0 && midOk.pv && /Flat-foldable/.test(midOk.txt), 'dragging v0 draws the green Kawasaki locus and previews flat-foldable snap', midOk);
  ok(endOk.batch.status === 'admitted' && endOk.batch.ops[0].table === 'vertices' && endOk.seam < 1e-6,
    'releasing near the Kawasaki locus snaps and admits a rigidly flat-foldable vertex row', endOk);

  // Drag far off locus -> held
  const vPt2 = await p.evaluate(() => {
    const c = document.querySelector('.og-cp [data-vertex="v0"]').getBoundingClientRect();
    return [c.x + c.width / 2, c.y + c.height / 2];
  });
  await p.mouse.move(vPt2[0], vPt2[1]);
  await p.mouse.down();
  await p.mouse.move(vPt2[0] + 55, vPt2[1] + 10, {steps: 5});
  const midBad = await p.evaluate(() => ({txt: document.querySelector('.og-preview').textContent, ghost: document.querySelectorAll('.og-cp .ghost').length}));
  await p.mouse.up();
  const endBad = await p.evaluate(() => ORIGAMI.S.batches.slice(-1)[0]);
  ok(/Would be held/.test(midBad.txt) && midBad.ghost > 0 && endBad.status === 'held',
    'dragging v0 far off the Kawasaki locus previews a red ghost and is held on release', {midBad, status: endBad.status});

  // 6. Numeric input edit and crease M/V button flip through the gate
  await p.fill('[data-v="v0"][data-k="y"]', '56');
  await p.evaluate(() => document.querySelector('[data-v="v0"][data-k="y"]').dispatchEvent(new Event('change', {bubbles: true})));
  ok(await p.evaluate(() => ORIGAMI.S.batches.slice(-1)[0].status === 'admitted' && /Set vertex v0 y to 56/.test(ORIGAMI.S.batches.slice(-1)[0].label)),
    'typing a valid y coordinate on the Kawasaki locus admits through the gate');

  const flipRes = await p.evaluate(() => {
    document.querySelector('.og-creases [data-flip]').click();
    return ORIGAMI.S.batches.slice(-1)[0];
  });
  ok(flipRes.status === 'held' && /Flip crease/.test(flipRes.label), 'clicking a crease M/V chip runs through the gate and holds when it breaks Maekawa', flipRes);

  // 7. 3D orbit drag and fold slider
  const orb = await p.evaluate(() => { const rc = document.querySelector('.og-3d').getBoundingClientRect(); return [rc.x + rc.width / 2, rc.y + rc.height / 2, ORIGAMI.S.yaw]; });
  await p.mouse.move(orb[0], orb[1]); await p.mouse.down(); await p.mouse.move(orb[0] + 40, orb[1] - 20, {steps: 4}); await p.mouse.up();
  ok(await p.evaluate(y0 => Math.abs(ORIGAMI.S.yaw - y0) > 10, orb[2]), 'dragging the 3D paper orbits the camera');

  // 8. Sound on: fold cycle plays click at fold extremes
  await p.evaluate(() => { FEEL.setSound(true); ORIGAMI.setFold(0.88); ORIGAMI.S.dir = 1; ORIGAMI.play(true); });
  await p.waitForTimeout(800);
  ok(await p.evaluate(() => ORIGAMI.stats.cycles > 0 && ORIGAMI.stats.sounds > 0), 'with sound on, reaching full fold clicks');
  await p.evaluate(() => { ORIGAMI.play(false); FEEL.setSound(false); });

  // 9. Download rows CSV
  const dl = await p.evaluate(() => { document.querySelector('[data-act="download"]').click(); return ORIGAMI.lastDownload; });
  ok(/# vertices\npattern,vertex,x,y,kind\n/.test(dl) && /# creases\npattern,a,b,fold\n/.test(dl) && /# checks\n/.test(dl),
    'Download rows writes every table as CSV');

  // 10. Contrast audit across all Studio themes
  const themes = await p.evaluate(() => FEEL_ROWS.themes.map(t => t.theme)), failing = [];
  for (const t of themes){
    await p.evaluate(t => FEEL.setTheme(t), t);
    await p.waitForTimeout(180);
    const a = await p.evaluate(() => FEEL.audit());
    if (a.length) failing.push([t, a.slice(0, 2)]);
  }
  ok(!failing.length, `the contrast audit passes in all ${themes.length} of Studio's themes`, failing);

  // 11. Mobile phone viewport: no horizontal overflow
  await p.setViewportSize({width: 390, height: 844});
  await p.waitForTimeout(250);
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'a phone gets no sideways scroll');

  // 12. Reduced motion keeps folding still on load
  const p2 = await (await b.newContext({viewport: {width: 1200, height: 900}, reducedMotion: 'reduce'})).newPage();
  await p2.goto('file:///' + PAGE.replace(/\\/g, '/'));
  await p2.waitForTimeout(700);
  ok(await p2.evaluate(() => !ORIGAMI.S.playing), 'with reduced motion the fold does not animate by itself');

  ok(!errs.length, 'no page errors', errs);
  await b.close();
  console.log(`Origami: ${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
