/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   Browser & real-GPU verification for row-driven GPU mark effects (rows/effects.csv, DERPY_ENGINES.marks,
   SUITE_BIGDOTS, and Studio's viz kit). Run: node test_gpu_marks.js [--shot PATH.png] [--out PATH.json] */
'use strict';
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const hasFlag = (k) => process.argv.indexOf(k) > 0;
const SHOT = arg('--shot', null), OUT = arg('--out', null), CHROME = arg('--chrome', process.env.PW_CHROME || null), HEADED = hasFlag('--headed');
/* Pages come from a small local server: /engines/ is this test's own folder and everything else is the ux folder, so a
   mutated copy of this folder (tools/mutate copies only what it mutates) is what the suite page runs. */
const UX = path.resolve(__dirname, '..'), TYPES = { '.js': 'application/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.csv': 'text/csv', '.svg': 'image/svg+xml', '.png': 'image/png', '.wasm': 'application/wasm', '.c': 'text/plain; charset=utf-8' };
const server = require('http').createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]), f = u.startsWith('/engines/') ? path.join(__dirname, u.slice(9)) : path.join(UX, u);
  if (!f.startsWith(UX) && !f.startsWith(__dirname)) { r.writeHead(403); return r.end(); }
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(d); });
});
let SUITE = '', BASE = '';
let pass = 0, fail = 0;
/* FAIL_FAST=1 (the mutation runner): stop at the first failure, a caught mutant needs no more checks */
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (c) pass++; else { fail++; if (process.env.FAIL_FAST) process.exit(1); } };

async function gpuStats(p, sel) {
  return p.evaluate((sel) => {
    const cv = document.querySelector(sel || 'canvas.derpy-gpu-marks');
    const svg = document.querySelector('#view, svg.dv-svg');
    if (!cv) return { present: false, lit: 0, lum: 0, mode: svg ? svg.dataset.gpuMarks : '' };
    const tmp = document.createElement('canvas'); tmp.width = cv.width; tmp.height = cv.height;
    const g = tmp.getContext('2d'); g.drawImage(cv, 0, 0);
    const d = g.getImageData(0, 0, tmp.width, tmp.height).data;
    let lit = 0, lum = 0;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] > 6) { lit++; lum += (d[i] + d[i + 1] + d[i + 2]) / 3; }
    }
    const st = svg && svg.__derpyGpuMarks;
    return { present: true, lit, avgLum: lit ? +(lum / lit).toFixed(1) : 0, mode: svg ? svg.dataset.gpuMarks : '', animating: !!(st && st.animating), look: cv.dataset.look || '' };
  }, sel);
}

async function openSuiteView(p, look, viz) {
  const curLook = await p.evaluate(() => document.body.dataset.look || 'desk');
  if (curLook !== look) {
    await p.goto(SUITE + '?look=' + look);
    await p.waitForTimeout(420);
    await p.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  }
  await p.evaluate(([look, viz]) => {
    const A = SUITE_APP, S = SUITE;
    A.st.look = look; A.st.calm = false;
    document.body.dataset.calm = '0';
    const fits = S.R.datasets.filter(d => !+d.hidden && S.isLoaded(d.id) && S.fit(d.id, viz));
    const ds = fits[0] ? fits[0].id : A.st.ds;
    A.st.ds = ds; A.st.viz = viz; A.st.enc = S.fit(ds, viz) || A.st.enc; A.st.filters = []; A.st.year = null;
    A.paint();
  }, [look, viz]);
  await p.waitForTimeout(340);
}

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const ORIGIN = 'http://127.0.0.1:' + server.address().port;
  SUITE = ORIGIN + '/suite/suite.html'; BASE = ORIGIN + '/engines';
  const launchOpts = { args: ['--enable-unsafe-webgpu'] };
  if (CHROME) launchOpts.executablePath = CHROME;
  if (HEADED) { launchOpts.headless = false; launchOpts.args.push('--use-angle=d3d11', '--ignore-gpu-blocklist'); }
  const b = await chromium.launch(launchOpts);
  const newCtx = (o) => b.newContext(o);
  const report = { when: new Date().toISOString(), gpu: '', software_gl: null, suite: {}, viz: {}, interactions: {}, calm: {}, fallback: {} };

  // 1. Studio suite across all 5 mark families in Desk and Arcade
  const ctx = await newCtx({ viewport: { width: 1280, height: 820 } });
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(SUITE + '?look=desk');
  await p.waitForTimeout(500);
  await p.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  const caps = await p.evaluate(() => ({ gpu: DERPY_ENGINES.gpuName, software_gl: DERPY_ENGINES.caps.software_gl, webgl2: DERPY_ENGINES.caps.webgl2, webgpu: DERPY_ENGINES.caps.webgpu, effects: (DERPY_ENGINES.rows.effects || []).length }));
  report.gpu = caps.gpu; report.software_gl = caps.software_gl;
  ok(caps.effects === 12, `rows/effects.csv loaded 12 rows (got ${caps.effects})`);
  ok(caps.webgl2, `WebGL 2 active (${caps.gpu}, software_gl=${caps.software_gl})`);

  const views = [
    ['bar', 'bar'],
    ['line', 'line'],
    ['area', 'area'],
    ['bubble', 'bubble'],
    ['sankey', 'flow']
  ];
  const shots = [];

  for (const [viz, markName] of views) {
    report.suite[viz] = {};
    for (const look of ['desk', 'arcade']) {
      await openSuiteView(p, look, viz);
      const st = await gpuStats(p);
      const svgMarks = await p.evaluate(() => document.querySelectorAll('#view .mk').length);
      report.suite[viz][look] = Object.assign({ svgMarks }, st);
      ok(st.present && st.lit > 100 && svgMarks > 0, `suite ${viz} (${look}): GPU marks lit=${st.lit} avgLum=${st.avgLum} svgMarks=${svgMarks} mode=${st.mode}`);
      if (SHOT) {
        const box = await p.locator('#tiles').boundingBox();
        const buf = await p.screenshot({ clip: { x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width), height: Math.round(box.height) } });
        shots.push({ viz, look, b64: buf.toString('base64') });
      }
    }
    const dSt = report.suite[viz].desk, aSt = report.suite[viz].arcade;
    ok(dSt.mode !== aSt.mode && (dSt.lit !== aSt.lit || dSt.avgLum !== aSt.avgLum), `suite ${viz}: Desk and Arcade render distinct GPU looks (${dSt.lit}/${dSt.avgLum} vs ${aSt.lit}/${aSt.avgLum})`);
  }

  // 2. Hover swell, click rebound & SVG tooltip preservation (Arcade bar + bubble)
  await openSuiteView(p, 'arcade', 'bar');
  const beforeHover = await gpuStats(p);
  const barBox = await p.locator('#view rect.mk.grow').first().boundingBox();
  await p.mouse.move(barBox.x + barBox.width / 2, barBox.y + barBox.height / 2);
  await p.waitForTimeout(220);
  const duringHover = await gpuStats(p);
  const tipVisible = await p.evaluate(() => !document.getElementById('tip').hidden);
  await p.mouse.down(); await p.waitForTimeout(100);
  const rippleCount = await p.evaluate(() => { const s = document.getElementById('view').__derpyGpuMarks; return s ? s.ripples.length : 0; });
  await p.mouse.up();
  report.interactions = { beforeHover: beforeHover.lit, duringHover: duringHover.lit, tipVisible, rippleCount };
  ok(tipVisible, 'interaction: SVG tooltip stays active and clickable over GPU marks');
  ok(duringHover.lit !== beforeHover.lit || rippleCount > 0, `interaction: hover swell & click rebound respond on GPU (lit ${beforeHover.lit}->${duringHover.lit}, ripples=${rippleCount})`);

  // 2b. Subtle interactions round 2 (Desk + Arcade): per-mark hover wake, cursor sheen, press detent -> release rebound
  //     + neighbour sympathy, separate keyboard focus vs hover, keyboard Enter press, line/flow curve impulse, legend sympathy,
  //     and 0 label hits during active hover + focus + alignment sightline.
  report.subtle = {};
  for (const look of ['desk', 'arcade']) {
    await openSuiteView(p, look, 'bar');
    await p.waitForTimeout(260);
    /* bars measured mid-grow put the scrub beside them on a slow runner (left behind=1): let every animation end, 4 s at most */
    await p.evaluate(() => Promise.race([Promise.all(document.getAnimations().map(a => a.finished.catch(() => 0))), new Promise(r => setTimeout(r, 4000))]));
    const barBoxes = await p.evaluate(() => [...document.querySelectorAll('#view rect.mk.grow')].slice(0, 5).map(el => { const b = el.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; }));
    // (a) Per-mark trailing hover wake while scrubbing across consecutive bars (each bar left behind is counted, so a slow
    //     runner whose earlier wakes already faded still shows them; maxWake is the bar still under the cursor)
    const wake0 = (await p.evaluate(() => document.getElementById('view').__derpyGpuMarks.inspect())).firedWakes;
    for (let bi = 0; bi < Math.min(3, barBoxes.length); bi++) {
      await p.mouse.move(barBoxes[bi].x + barBoxes[bi].w / 2, barBoxes[bi].y + barBoxes[bi].h * 0.4);
      await p.waitForTimeout(55);
      /* a busy browser coalesces moves (left behind=0 under load): wait until this bar really has the cursor, 1.5 s at most */
      await p.waitForFunction(bi => { const st = document.getElementById('view').__derpyGpuMarks; return st && st.hovered === document.querySelectorAll('#view rect.mk.grow')[bi]; }, bi, { timeout: 1500 }).catch(() => 0);
    }
    const wakeSnap = await p.evaluate(() => document.getElementById('view').__derpyGpuMarks.inspect());
    const trailed = wakeSnap.firedWakes - wake0;
    ok(trailed >= 2 && wakeSnap.wakes >= 1 && wakeSnap.maxWake > 0.25, `subtle (${look}): scrub leaves independent per-mark hover wake (left behind=${trailed}, live=${wakeSnap.wakes}, maxWake=${wakeSnap.maxWake})`);

    // (b) Cursor-tracked micro-specular shifts GPU pixels inside hovered mark as pointer glides across it
    const b0 = barBoxes[0];
    await p.mouse.move(b0.x + b0.w * 0.18, b0.y + b0.h * 0.25);
    await p.waitForTimeout(160);
    const leftCrop = await p.evaluate((box) => {
      const cv = document.querySelector('canvas.derpy-gpu-marks'), cr = cv.getBoundingClientRect(), g = cv.getContext('2d');
      const sx = cv.width / cr.width, sy = cv.height / cr.height;
      return Array.from(g.getImageData(Math.round((box.x - cr.left) * sx), Math.round((box.y - cr.top) * sy), Math.max(4, Math.round(box.w * sx)), Math.max(4, Math.round(box.h * sy))).data);
    }, b0);
    await p.mouse.move(b0.x + b0.w * 0.82, b0.y + b0.h * 0.72);
    await p.waitForTimeout(120);
    const rightCrop = await p.evaluate((box) => {
      const cv = document.querySelector('canvas.derpy-gpu-marks'), cr = cv.getBoundingClientRect(), g = cv.getContext('2d');
      const sx = cv.width / cr.width, sy = cv.height / cr.height;
      return Array.from(g.getImageData(Math.round((box.x - cr.left) * sx), Math.round((box.y - cr.top) * sy), Math.max(4, Math.round(box.w * sx)), Math.max(4, Math.round(box.h * sy))).data);
    }, b0);
    let sheenDiff = 0;
    for (let k = 0; k < Math.min(leftCrop.length, rightCrop.length); k += 4) {
      if (Math.abs(leftCrop[k] - rightCrop[k]) + Math.abs(leftCrop[k + 1] - rightCrop[k + 1]) + Math.abs(leftCrop[k + 2] - rightCrop[k + 2]) + Math.abs(leftCrop[k + 3] - rightCrop[k + 3]) > 4) sheenDiff++;
    }
    ok(sheenDiff > 10, `subtle (${look}): cursor-tracked micro-specular shifts inside mark (${sheenDiff} px changed)`);

    // (c) Press detent while held -> release rebound + pointer-exact ripple + neighbour sympathetic micro-rebound
    const b2 = barBoxes[Math.min(2, barBoxes.length - 1)];
    await p.mouse.move(b2.x + b2.w * 0.5, b2.y + b2.h * 0.4);
    await p.waitForTimeout(100);
    await p.mouse.down();
    await p.waitForTimeout(120);
    const holdSnap = await p.evaluate(() => document.getElementById('view').__derpyGpuMarks.inspect());
    await p.mouse.up();
    await p.waitForTimeout(45);
    const relSnap = await p.evaluate(() => document.getElementById('view').__derpyGpuMarks.inspect());
    /* Watch every frame for 300 ms: a slow software GPU can step past the neighbour's small peak between two fixed samples. */
    const nbSnap = await p.evaluate(() => new Promise(done => {
      const st = document.getElementById('view').__derpyGpuMarks, t0 = performance.now(), out = { nudged: 0, maxNudge: 0, pendingNudges: 0 };
      (function look() { const s = st.inspect(); out.nudged = Math.max(out.nudged, s.nudged); out.maxNudge = Math.max(out.maxNudge, s.maxNudge);
        if (performance.now() - t0 < 300) requestAnimationFrame(look); else done(out); })();
    }));
    ok(holdSnap.pressed && holdSnap.maxPress > 0.35, `subtle (${look}): press detent compresses while held (pressed=${holdSnap.pressed}, maxPress=${holdSnap.maxPress})`);
    const expectRipples = look === 'arcade' ? 2 : 1;
    ok(relSnap.firedReleases === holdSnap.firedReleases + 1 && relSnap.firedRipples - holdSnap.firedRipples >= expectRipples, `subtle (${look}): release fires pointer-exact ripple(s) (ripples fired=${relSnap.firedRipples - holdSnap.firedRipples}, expected>=${expectRipples}; counted, not timed, so a slow runner still sees them)`);
    const peakNudge = Math.max(relSnap.maxNudge, nbSnap.maxNudge);
    ok(nbSnap.nudged >= 1 || relSnap.nudged >= 1 || peakNudge > 0.01 || relSnap.pendingNudges >= 1, `subtle (${look}): adjacent neighbour receives sympathetic micro-rebound (pending=${relSnap.pendingNudges}, nudged=${Math.max(relSnap.nudged, nbSnap.nudged)}, peakNudge=${peakNudge})`);

    // (d) Simultaneous mouse hover on bar 0 + distinct keyboard focus frame on bar 3 + 0 text-box hits with alignment sightline
    /* the click above can open the look's menu over the chart (Arcade's ring): close it, then measure the first bar again */
    await p.keyboard.press('Escape'); await p.mouse.move(2, 2); await p.waitForTimeout(120);
    /* and let a redraw the click caused finish growing its bars (a slow runner measured a bar mid-grow) */
    await p.evaluate(() => Promise.race([Promise.all(document.getAnimations().map(a => a.finished.catch(() => 0))), new Promise(r => setTimeout(r, 4000))]));
    const nb0 = await p.evaluate(() => { const r = document.querySelector('#view rect.mk.grow').getBoundingClientRect(); const top = document.elementFromPoint(r.left + r.width * .5, r.top + r.height * .4); return { x: r.left, y: r.top, w: r.width, h: r.height, top: top ? top.tagName + '.' + (top.getAttribute('class') || '') : 'none' }; });
    await p.mouse.move(nb0.x + nb0.w * 0.5, nb0.y + nb0.h * 0.4);
    await p.evaluate(() => { const mks = document.querySelectorAll('#view rect.mk.grow'); if (mks[3]) mks[3].focus(); });
    await p.waitForTimeout(160);
    const dualSnap = await p.evaluate(() => {
      const svg = document.getElementById('view'), st = svg.__derpyGpuMarks, cv = document.querySelector('canvas.derpy-gpu-marks');
      const g = cv.getContext('2d'), cr = cv.getBoundingClientRect(), sx = cv.width / cr.width, sy = cv.height / cr.height;
      const px = (x, y) => g.getImageData(Math.round((x - cr.left) * sx), Math.round((y - cr.top) * sy), 1, 1).data[3];
      let textHits = 0, texts = 0;
      svg.querySelectorAll('text').forEach(t => { const b = t.getBoundingClientRect(); if (b.width < 2 || b.right < cr.left || b.left > cr.right) return; texts++; for (const [fx, fy] of [[.5, .5], [.2, .5], [.8, .5]]) if (px(b.left + b.width * fx, b.top + b.height * fy) > 6) { textHits++; break; } });
      return Object.assign({ texts, textHits }, st.inspect());
    });
    ok(dualSnap.hovered && dualSnap.focused && dualSnap.guideAlpha > 0.05 && dualSnap.textHits === 0, `subtle (${look}): hover + keyboard focus + sightline coexist with 0/${dualSnap.texts} label hits (top=${nb0.top}, hovered=${!!dualSnap.hovered}, focused=${!!dualSnap.focused}, hits=${dualSnap.textHits}, guide=${dualSnap.guideAlpha})`);

    // (e) Keyboard Enter press & release on focused mark triggers ripple
    /* counted, not timed (as the pointer release above): a slow runner can let the ripple's light fade before it looks */
    /* and press on a mark that has focus now: a late redraw can replace the marks after (d) focused one (seen on a slow
       runner as released=0), so focus it again and say what had focus if the press still doesn't land */
    const kbFocus = await p.evaluate(() => { const mks = document.querySelectorAll('#view rect.mk.grow'); const m = mks[3] || mks[0]; if (m && document.activeElement !== m) m.focus(); const a = document.activeElement; return a ? a.tagName + '.' + (a.getAttribute('class') || '') : 'none'; });
    const kb0 = await p.evaluate(() => document.getElementById('view').__derpyGpuMarks.inspect());
    await p.keyboard.down('Enter'); await p.waitForTimeout(80); await p.keyboard.up('Enter'); await p.waitForTimeout(40);
    const kbSnap = await p.evaluate(() => document.getElementById('view').__derpyGpuMarks.inspect());
    const kbFired = kbSnap.firedRipples - kb0.firedRipples, kbReleased = kbSnap.firedReleases - kb0.firedReleases;
    ok(kbReleased === 1 && kbFired >= 1 && !kbSnap.pressed, `subtle (${look}): keyboard Enter press/release triggers GPU rebound & ripple (focus=${kbFocus}, released=${kbReleased}, ripples fired=${kbFired}, pressed=${kbSnap.pressed})`);
    await p.keyboard.press('Escape'); await p.waitForTimeout(40);

    // (f) Legend hover sympathy (when legend is present)
    const legSnap = await p.evaluate(async () => {
      const leg = document.querySelector('#view g.legit');
      if (!leg) return { skipped: true };
      leg.dispatchEvent(new PointerEvent('pointerover', { bubbles: true }));
      await new Promise(r => setTimeout(r, 140));
      const snap = document.getElementById('view').__derpyGpuMarks.inspect();
      leg.dispatchEvent(new PointerEvent('pointerout', { bubbles: true }));
      return snap;
    });
    if (!legSnap.skipped) {
      ok(legSnap.legendCat !== null && legSnap.symps >= 1 && legSnap.maxSympathy > 0.05, `subtle (${look}): legend hover wakes same-series sibling marks (cat=${legSnap.legendCat}, symps=${legSnap.symps}, maxSymp=${legSnap.maxSympathy})`);
    }

    // (g) Line cursor bead + bidirectional curve impulse wave on click
    await openSuiteView(p, look, 'line');
    await p.waitForTimeout(240);
    const lineImp = await p.evaluate(async () => {
      const path = [...document.querySelectorAll('#view path.mk.draw')].find(el => el.getTotalLength() > 20);
      if (!path) return { missing: true };
      const L = path.getTotalLength(), pt = path.getPointAtLength(L * 0.5), m = path.getScreenCTM();
      const cx = m.a * pt.x + m.c * pt.y + m.e, cy = m.b * pt.x + m.d * pt.y + m.f;
      path.dispatchEvent(new PointerEvent('pointerover', { bubbles: true, clientX: cx, clientY: cy }));
      path.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientX: cx, clientY: cy }));
      await new Promise(r => setTimeout(r, 90));
      const st = document.getElementById('view').__derpyGpuMarks;
      const ms = st.mstate.get(path);
      const uTracked = ms ? ms.cursorU : -1;
      path.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: cx, clientY: cy }));
      await new Promise(r => setTimeout(r, 70));
      window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: cx, clientY: cy }));
      await new Promise(r => setTimeout(r, 50));
      return { uTracked: +uTracked.toFixed(3), snap: st.inspect() };
    });
    ok(!lineImp.missing && lineImp.uTracked >= 0 && lineImp.uTracked <= 1 && lineImp.snap.firedImpulses >= 1, `subtle (${look}): line tracks cursor bead (u=${lineImp.uTracked}) and fires bidirectional curve impulse (fired=${lineImp.snap && lineImp.snap.firedImpulses})`);

    report.subtle[look] = { wakeSnap, sheenDiff, holdSnap, relSnap, nbSnap, dualSnap, kbSnap, legSnap, lineImp };
  }

  // 3. Live body[data-calm="1"] cancellation
  await openSuiteView(p, 'arcade', 'line');
  const liveArc = await gpuStats(p);
  await p.evaluate(() => { document.body.dataset.calm = '1'; });
  await p.waitForTimeout(180);
  const calmArc = await gpuStats(p);
  await p.evaluate(() => { document.body.dataset.look = 'desk'; });
  await p.waitForTimeout(180);
  const calmDesk = await gpuStats(p);
  report.calm = { liveArcadeAnim: liveArc.animating, calmArcade: calmArc, calmDesk: calmDesk };
  ok(liveArc.animating === true, 'live calm: Arcade line trail/pulse animates before calm toggle');
  ok(calmArc.animating === false && calmArc.lit === 0 && calmArc.mode === 'calm-off', `live calm: Arcade immediately halts and clears under body[data-calm="1"] (anim=${calmArc.animating}, lit=${calmArc.lit}, mode=${calmArc.mode})`);
  ok(calmDesk.animating === false && calmDesk.mode === 'calm-static', `live calm: Desk freezes to static subtle depth under body[data-calm="1"] (anim=${calmDesk.animating}, mode=${calmDesk.mode})`);
  await openSuiteView(p, 'desk', 'bar');
  await p.evaluate(() => { document.body.dataset.calm = '1'; });
  const calmBar = await p.locator('#view rect.mk.grow').nth(1).boundingBox();
  await p.mouse.move(calmBar.x + calmBar.width / 2, calmBar.y + calmBar.height / 2);
  await p.mouse.down(); await p.mouse.up();
  const calmHover = await p.evaluate(() => { const s = document.getElementById('view').__derpyGpuMarks; return s ? { animating: s.animating, ripples: s.ripples.length, vel: s.vel } : null; });
  ok(calmHover && !calmHover.animating && !calmHover.ripples && calmHover.vel === 0, `calm: hover and click on a Desk bar show focus without a spring or ripple (${JSON.stringify(calmHover)})`);
  await p.evaluate(() => { document.body.dataset.calm = '0'; });
  ok(!errs.length, 'suite: zero page errors ' + errs.join(' | '));
  await ctx.close();

  // 4. prefers-reduced-motion: reduce
  const rmCtx = await newCtx({ viewport: { width: 1280, height: 820 }, reducedMotion: 'reduce' });
  const rmP = await rmCtx.newPage();
  await rmP.goto(SUITE + '?look=arcade');
  await rmP.waitForTimeout(450);
  await rmP.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  await openSuiteView(rmP, 'arcade', 'line');
  const rmSt = await gpuStats(rmP);
  report.calm.reducedMotionArcade = rmSt;
  ok(rmSt.animating === false && rmSt.lit === 0 && rmSt.mode === 'calm-off', `reduced-motion: Arcade halts and clears (anim=${rmSt.animating}, lit=${rmSt.lit}, mode=${rmSt.mode})`);
  await rmCtx.close();

  // 5. Forced GPU failure fallback -> plain SVG intact, zero errors
  const fbCtx = await newCtx({ viewport: { width: 1280, height: 820 } });
  await fbCtx.addInitScript(() => {
    const orig = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (k, o) { return /webgl/i.test(k) ? null : orig.call(this, k, o); };
  });
  const fbP = await fbCtx.newPage(), fbErrs = []; fbP.on('pageerror', e => fbErrs.push(e.message));
  await fbP.goto(SUITE + '?look=arcade');
  await fbP.waitForTimeout(450);
  await fbP.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  await openSuiteView(fbP, 'arcade', 'bar');
  const fbRes = await fbP.evaluate(() => ({
    canvas: !!document.querySelector('canvas.derpy-gpu-marks'),
    svgMarks: document.querySelectorAll('#view .mk').length,
    attr: document.getElementById('view').dataset.gpuMarks
  }));
  report.fallback = Object.assign({ errs: fbErrs }, fbRes);
  ok(!fbRes.canvas && fbRes.svgMarks > 0 && fbRes.attr === 'fallback' && !fbErrs.length, `GPU fallback: cleanly removes GPU canvas, preserves ${fbRes.svgMarks} SVG marks, zero errors`);
  await fbCtx.close();

  // 6. Studio viz kit (DViz.mount) across bar, line, area, point in Desk & Arcade
  const vCtx = await newCtx({ viewport: { width: 1000, height: 700 } });
  const vP = await vCtx.newPage(), vErrs = []; vP.on('pageerror', e => vErrs.push(e.message));
  await vP.goto(BASE + '/engines.c');
  await vP.setContent(`<html><head><meta charset="utf-8"><link rel="stylesheet" href="${BASE}/../viz/viz.css"><link rel="stylesheet" href="${BASE}/panel.css"></head>
    <body data-look="desk" data-calm="0"><div id="host" style="width:860px;height:440px;position:relative"></div>
    <script src="${BASE}/engines_data.js"></script><script src="${BASE}/engines.js"></script><script src="${BASE}/../viz/viz.js"></script></body></html>`);
  await vP.waitForFunction(() => window.DViz && window.DERPY_ENGINES);
  await vP.evaluate(() => DERPY_ENGINES.ready);
  for (const mk of ['bar', 'line', 'area', 'point']) {
    report.viz[mk] = {};
    for (const look of ['desk', 'arcade']) {
      await vP.evaluate(([mk, look]) => {
        document.body.dataset.look = look;
        const host = document.getElementById('host'); host.innerHTML = '';
        const rows = [];
        const cats = ['2021', '2022', '2023', '2024', '2025', '2026'];
        cats.forEach((yr, i) => {
          rows.push({ Year: yr, Dept: 'Clinic', Spend: 120 + i * 28, Visits: 35 + i * 9 });
          rows.push({ Year: yr, Dept: 'Lab', Spend: 85 + i * 19, Visits: 22 + i * 7 });
        });
        const F = DViz.fromRows(rows, { dims: ['Year', 'Dept'], meas: mk === 'point' ? ['Spend', 'Visits'] : ['Spend'], fields: { Year: { time: true } } });
        const spec = mk === 'point' ? { mark: 'point', x: 'Year', y: ['Spend', 'Visits'], color: 'Dept' } : { mark: mk, x: 'Year', y: ['Spend'], color: 'Dept' };
        DViz.mount(host, F, spec, { width: 820, height: 380, anim: false });
      }, [mk, look]);
      await vP.waitForTimeout(160);
      const vst = await gpuStats(vP, '#host canvas.derpy-gpu-marks');
      report.viz[mk][look] = vst;
      ok(vst.present && vst.lit > 50, `viz kit ${mk} (${look}): GPU marks lit=${vst.lit} avgLum=${vst.avgLum} mode=${vst.mode}`);
    }
  }
  ok(!vErrs.length, 'viz kit: zero page errors ' + vErrs.join(' | '));
  await vCtx.close();

  // 7. Synthesis checks (Claude, folding in the Codex BEAST and Codex DERPY takes): labels stay clear, colours keep
  //    their hue, one shared WebGL context, people asking for more contrast get plain SVG, off-screen charts rest.
  const sCtx = await newCtx({ viewport: { width: 1280, height: 820 } });
  const sp = await sCtx.newPage(), sErrs = []; sp.on('pageerror', e => sErrs.push(e.message));
  await sp.goto(SUITE + '?look=desk'); await sp.waitForTimeout(450);
  await sp.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
  const fidelity = {};
  for (const look of ['desk', 'arcade']) for (const viz of ['bar', 'line', 'area', 'bubble']) {
    await openSuiteView(sp, look, viz);
    await sp.waitForTimeout(700);   /* marks and labels finish growing in */
    /* on a slow machine they may still be growing after 700 ms (0 bars measured): wait for every animation to end, 4 s at most */
    await sp.evaluate(() => Promise.race([Promise.all(document.getAnimations().map(a => a.finished.catch(() => 0))), new Promise(r => setTimeout(r, 4000))]));
    const r = await sp.evaluate(async (look) => {
      const svg = document.getElementById('view'), cv = document.querySelector('canvas.derpy-gpu-marks');
      if (!cv) return { none: true };
      const g = cv.getContext('2d'); if (!g) return { notShared: true };
      const cr = cv.getBoundingClientRect(), sx = cv.width / cr.width, sy = cv.height / cr.height;
      const px = (x, y) => { const d = g.getImageData(Math.round((x - cr.left) * sx), Math.round((y - cr.top) * sy), 1, 1).data; return [d[0] / 255, d[1] / 255, d[2] / 255, d[3] / 255]; };
      // a label added after the chart was lit is cut out too
      const late = document.createElementNS('http://www.w3.org/2000/svg', 'text'); late.textContent = 'Late label'; late.setAttribute('class', 'axl late');
      const firstMark = svg.querySelector('.mk'); const fb = firstMark.getBBox(); late.setAttribute('x', fb.x + fb.width / 2); late.setAttribute('y', fb.y + Math.min(fb.height / 2, 12) + 4);
      svg.appendChild(late);
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      // labels: the light is cut out under every text box
      let textHits = 0, texts = 0;
      svg.querySelectorAll('text').forEach(t => { const b = t.getBoundingClientRect(); if (b.width < 2 || b.right < cr.left || b.left > cr.right) return; texts++; for (const [fx, fy] of [[.5, .5], [.2, .5], [.8, .5]]) if (px(b.left + b.width * fx, b.top + b.height * fy)[3] > 0.02) { textHits++; break; } });
      // colour: the mark's own colour, composited with the light the way the page does (screen on arcade, over on desk), keeps its hue
      const hsl = ([r, g2, b]) => { const mx = Math.max(r, g2, b), mn = Math.min(r, g2, b), l = (mx + mn) / 2, d = mx - mn; if (!d) return [0, 0, l]; const s = d / (1 - Math.abs(2 * l - 1)); let h = mx === r ? ((g2 - b) / d) % 6 : mx === g2 ? (b - r) / d + 2 : (r - g2) / d + 4; return [(h * 60 + 360) % 360, s, l]; };
      const parse = c => { const m = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)/.exec(c); return m ? [+m[1] / 255, +m[2] / 255, +m[3] / 255] : null; };
      const diffs = [], sats = [];
      const marks = [...svg.querySelectorAll('rect.mk.grow, circle.mk.pop, path.mk.draw, path.mk.fade')];
      for (const el of marks) {
        const cs = getComputedStyle(el), col = parse(el.tagName === 'path' && el.classList.contains('draw') ? cs.stroke : cs.fill); if (!col) continue;
        const base = hsl(col); if (base[1] < 0.25) continue;
        const pts = [];
        if (el.tagName === 'path' && el.classList.contains('draw')) { const L = el.getTotalLength(), m = el.getScreenCTM(); for (let k = 1; k < 12; k++) { const q = el.getPointAtLength(L * k / 12); pts.push([m.a * q.x + m.c * q.y + m.e, m.b * q.x + m.d * q.y + m.f]); } }
        else { const b = el.getBoundingClientRect(); if (b.width < 3 || b.height < 3) continue; pts.push([b.left + b.width / 2, b.top + b.height * .6]); }
        for (const [x, y] of pts) {
          const o = px(x, y), out = look === 'arcade' ? col.map((c, i) => 1 - (1 - c) * (1 - o[i] * o[3])) : col.map((c, i) => c * (1 - o[3]) + o[i] * o[3]);
          const h = hsl(out); let dh = Math.abs(h[0] - base[0]); dh = Math.min(dh, 360 - dh); diffs.push(dh); sats.push((Math.max(...out) - Math.min(...out)) / (Math.max(...col) - Math.min(...col)));
        }
      }
      const med = a => { const v = a.slice().sort((x, y) => x - y); return v.length ? v[v.length >> 1] : 0; };
      // joints: where two segments of one line meet, the light is no brighter than along the segments
      const lum = (x, y) => { const o = px(x, y); return o[3] * (o[0] + o[1] + o[2]) / 3; };
      const atV = [], atMid = [];
      svg.querySelectorAll('path.mk.draw').forEach(el => {
        const m = el.getScreenCTM(), v = ((el.getAttribute('d') || '').match(/-?\d+\.?\d*/g) || []).map(Number), P = [];
        for (let k = 0; k + 1 < v.length; k += 2) P.push([m.a * v[k] + m.c * v[k + 1] + m.e, m.b * v[k] + m.d * v[k + 1] + m.f]);
        for (let k = 1; k + 1 < P.length; k++) { atV.push(lum(...P[k])); atMid.push(lum((P[k][0] + P[k + 1][0]) / 2, (P[k][1] + P[k + 1][1]) / 2)); }
      });
      const joint = atV.length ? +(med(atV) / Math.max(1e-3, med(atMid))).toFixed(2) : 0;
      return { texts, textHits, n: diffs.length, hue: +med(diffs).toFixed(1), sat: +med(sats).toFixed(2), joint, joints: atV.length };
    }, look);
    fidelity[look + ':' + viz] = r;
    ok(!r.none && !r.notShared && r.textHits === 0, `labels clear (${look} ${viz}): light under 0 of ${r.texts} text boxes (hits ${r.textHits})`);
    ok(r.n > 0 && r.hue <= 12 && r.sat >= 0.66, `colour kept (${look} ${viz}): median hue shift ${r.hue}° and colourfulness ×${r.sat} over ${r.n} samples`);
    if (r.joints) ok(r.joint <= 1.3, `no hot spots (${look} ${viz}): light at ${r.joints} line joints is ×${r.joint} the light along the segments`);
  }
  report.synthesis = { fidelity };
  ok(!sErrs.length, 'synthesis: zero page errors ' + sErrs.join(' | '));
  await sCtx.close();

  for (const opt of [{ forcedColors: 'active' }, { contrast: 'more' }]) {
    const cCtx = await newCtx(Object.assign({ viewport: { width: 1280, height: 820 } }, opt));
    const cp = await cCtx.newPage();
    await cp.goto(SUITE + '?look=arcade'); await cp.waitForTimeout(450);
    await cp.evaluate(async () => { await DERPY_ENGINES.ready; await SUITE.loadAll(); });
    await openSuiteView(cp, 'arcade', 'bar');
    const c = await cp.evaluate(() => ({ canvas: !!document.querySelector('canvas.derpy-gpu-marks'), mode: document.getElementById('view').dataset.gpuMarks, marks: document.querySelectorAll('#view .mk').length }));
    ok(!c.canvas && c.mode === 'contrast' && c.marks > 0, `${JSON.stringify(opt)}: plain SVG, no light (mode=${c.mode}, ${c.marks} marks)`);
    await cCtx.close();
  }

  const mCtx = await newCtx({ viewport: { width: 1000, height: 700 } });
  const mp = await mCtx.newPage(), mErrs = []; mp.on('pageerror', e => mErrs.push(e.message)); mp.on('console', m => { if (/context lost|too many/i.test(m.text())) mErrs.push(m.text()); });
  await mp.goto(BASE + '/engines.c');
  await mp.setContent(`<html><head><meta charset="utf-8"><link rel="stylesheet" href="${BASE}/../viz/viz.css"></head>
    <body data-look="arcade" data-calm="0"><div id="tiles"></div><div id="far" style="margin-top:4000px;width:600px;height:300px;position:relative"></div>
    <script src="${BASE}/engines_data.js"></script><script src="${BASE}/engines.js"></script><script src="${BASE}/../viz/viz.js"></script></body></html>`);
  await mp.waitForFunction(() => window.DViz && window.DERPY_ENGINES);
  await mp.evaluate(() => DERPY_ENGINES.ready);
  const many = await mp.evaluate(async () => {
    const rows = []; ['2021', '2022', '2023', '2024', '2025'].forEach((x, i) => { rows.push({ X: x, S: 'p', V: 10 + i * 3 }); rows.push({ X: x, S: 'q', V: 20 - i }); });
    const F = DViz.fromRows(rows, { dims: ['X', 'S'], meas: ['V'], fields: { X: { time: true } } });
    for (let i = 0; i < 24; i++) { const h = document.createElement('div'); h.style.cssText = 'width:300px;height:160px;position:relative;display:inline-block'; document.getElementById('tiles').appendChild(h); DViz.mount(h, F, { mark: i % 2 ? 'line' : 'bar', x: 'X', y: ['V'], color: 'S' }, { width: 300, height: 160, anim: false }); }
    DViz.mount(document.getElementById('far'), F, { mark: 'line', x: 'X', y: ['V'], color: 'S' }, { width: 600, height: 300, anim: false });
    await new Promise(r => setTimeout(r, 400));
    const cvs = [...document.querySelectorAll('#tiles canvas.derpy-gpu-marks')];
    const lit = cvs.filter(c => { const g = c.getContext('2d'); if (!g) return false; const d = g.getImageData(0, 0, c.width, c.height).data; for (let k = 3; k < d.length; k += 4) if (d[k] > 6) return true; return false; }).length;
    const far = document.querySelector('#far svg'), st = far && far.__derpyGpuMarks;
    return { tiles: cvs.length, lit, twoD: cvs.every(c => !!c.getContext('2d')), farAnimating: st ? st.animating : null };
  });
  ok(many.tiles === 24 && many.lit === 24 && many.twoD, `one shared WebGL context lights 24 tiles (${many.lit}/${many.tiles} lit, all plain 2D canvases: ${many.twoD})`);
  ok(many.farAnimating === false, `an off-screen arcade chart does not animate (animating=${many.farAnimating})`);
  await mp.evaluate(() => document.getElementById('far').scrollIntoView());
  await mp.waitForTimeout(300);
  const farNow = await mp.evaluate(() => document.querySelector('#far svg').__derpyGpuMarks.animating);
  ok(farNow === true, `it starts again when scrolled into view (animating=${farNow})`);
  const resized = await mp.evaluate(async () => {
    const h = document.querySelector('#tiles > div'); h.style.width = '520px'; h.querySelector('svg').style.width = '520px';
    await new Promise(r => setTimeout(r, 300));
    const s = h.querySelector('svg').getBoundingClientRect(), c = h.querySelector('canvas.derpy-gpu-marks').getBoundingClientRect();
    return { svg: Math.round(s.width), canvas: Math.round(c.width) };
  });
  ok(resized.svg === resized.canvas && resized.svg > 400, `a resized chart is lit again at its new size (svg ${resized.svg} px, light ${resized.canvas} px)`);
  const thrown = await mp.evaluate(async () => {
    const h = document.querySelectorAll('#tiles > div')[2], svg = h.querySelector('svg'), st = svg.__derpyGpuMarks;
    const par = svg.parentNode; while (par.firstChild) par.removeChild(par.firstChild);   /* a host redraws by throwing the old chart and its light away */
    try { st.wake(); return 'none'; } catch (e) { return String(e); }
  });
  ok(thrown === 'none', `a chart its host threw away lets go of its light without an error (${thrown})`);
  await mp.goto(ORIGIN + '/suite/mark-lights.html'); await mp.waitForTimeout(1200);
  const ml = [];
  for (const k of ['bar', 'line', 'area', 'bubble', 'sankey']) {
    await mp.selectOption('#kind', k); await mp.waitForTimeout(350);
    ml.push(await mp.evaluate(() => [...document.querySelectorAll('article')].map(a => { const s = a.querySelector('svg').getBoundingClientRect(), c = a.querySelector('canvas.derpy-gpu-marks'); const r = c && c.getBoundingClientRect(); return a.dataset.look + ':' + a.dataset.mode + ':' + (r && Math.round(r.width) === Math.round(s.width) ? 'fits' : 'off'); }).join(' ')));
  }
  ok(ml.every(x => /^desk:desk-webgl2:fits arcade:arcade-webgl2:fits$/.test(x)), 'mark-lights page: every chart lit in both looks at its own size (' + ml.join(' | ') + ')');
  await mp.click('#plain'); await mp.waitForTimeout(200);
  const plainCount = await mp.evaluate(() => document.querySelectorAll('canvas.derpy-gpu-marks').length);
  ok(plainCount === 0, `mark-lights page: Plain SVG removes the light (${plainCount} light layers left)`);
  ok(!mErrs.length, 'many tiles: no page errors or lost contexts ' + mErrs.join(' | '));
  await mCtx.close();

  // 8. Build side-by-side real-GPU Desk vs Arcade composite preview image if --shot given
  if (SHOT && shots.length) {
    const sPage = await b.newPage({ viewport: { width: 1520, height: 1840 } });
    const rowsHtml = views.map(([viz, label]) => {
      const d = shots.find(s => s.viz === viz && s.look === 'desk');
      const a = shots.find(s => s.viz === viz && s.look === 'arcade');
      return `<div class="row">
        <div class="card desk"><div class="cap">DESK · ${label.toUpperCase()} (Drafting Glass)</div><img src="data:image/png;base64,${d.b64}"></div>
        <div class="card arc"><div class="cap">ARCADE · ${label.toUpperCase()} (Neon Light Table)</div><img src="data:image/png;base64,${a.b64}"></div>
      </div>`;
    }).join('');
    await sPage.setContent(`<html><body style="margin:0;background:#11151d;font-family:system-ui,sans-serif;color:#e8eef8;padding:18px">
      <div style="font-size:18px;font-weight:700;margin-bottom:12px">DERPYBase GPU Marks Round 2 · Subtle Interactions (Gemini · Real AMD Radeon 8060S · rows/effects.csv) — Desk vs Arcade</div>
      <style>.row{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}.card{border-radius:10px;overflow:hidden;border:1px solid #2b3446}.card.desk{background:#f7f6f2;color:#1b2230}.card.arc{background:#0b1020;color:#8ff5e3}.cap{padding:6px 10px;font-size:12px;font-weight:700;letter-spacing:.04em}img{display:block;width:100%;height:310px;object-fit:contain}</style>
      ${rowsHtml}</body></html>`);
    await sPage.waitForTimeout(150);
    await sPage.screenshot({ path: SHOT, fullPage: true });
    await sPage.close();
  }

  await b.close(); server.close();
  if (OUT) fs.writeFileSync(OUT, JSON.stringify(report, null, 2));
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
