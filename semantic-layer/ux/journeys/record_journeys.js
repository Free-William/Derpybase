// SPDX-License-Identifier: Apache-2.0
// Records the patient-journeys GIF and MP4 frame by frame (DRAFT). Deterministic: the page is paused and the clock is
// stepped a fixed amount per frame, so every run gives the same frames.
//   node record_journeys.js && ./journeys_to_gif.sh        (Playwright with Chromium, and ffmpeg)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const U = 'file://' + path.resolve(__dirname, 'journeys.html') + '?paused';
const W = 1120, H = 720, OUT = path.join(__dirname, 'frames');

(async () => {
  fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(U); await p.waitForTimeout(500);
  await p.evaluate(() => {
    FLOW.seek(-FLOW.clock.pre); for (let i = 0; i < 20; i++) FLOW.render();
    const c = document.createElement('div'); c.id = 'cur';
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="#1c1c21" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    Object.assign(c.style, { position: 'fixed', left: '1130px', top: '400px', zIndex: 999, pointerEvents: 'none', transition: 'none' });
    const ring = document.createElement('div'); ring.id = 'ring';
    Object.assign(ring.style, { position: 'fixed', width: '34px', height: '34px', marginLeft: '-14px', marginTop: '-14px', borderRadius: '50%', border: '2px solid #4b3fd1', opacity: 0, zIndex: 998, pointerEvents: 'none' });
    document.body.append(c, ring);
  });
  let n = 0, cur = { x: 1130, y: 400 };
  const shot = async () => { await p.screenshot({ path: path.join(OUT, String(n++).padStart(4, '0') + '.png') }); };
  const step = async du => { await p.evaluate(du => FLOW.step(du), du); };
  const setCur = async (x, y, click) => p.evaluate(([x, y, click]) => {
    const c = document.getElementById('cur'); c.style.left = x + 'px'; c.style.top = y + 'px';
    const r = document.getElementById('ring'); r.style.left = x + 'px'; r.style.top = y + 'px'; r.style.opacity = click ? .9 : 0;
  }, [x, y, click]);
  async function run(du, frames) { for (let i = 0; i < frames; i++) { await step(du); await shot(); } }
  async function move(sel, du, frames, idx) {
    const r = await p.evaluate(([s, idx]) => { const e = document.querySelectorAll(s)[idx || 0]; const b = e.getBoundingClientRect(); return { x: b.left + Math.min(26, b.width / 2), y: b.top + b.height / 2 }; }, [sel, idx]);
    const a = { ...cur };
    for (let i = 1; i <= frames; i++) { const s = i / frames, e = s < .5 ? 2 * s * s : 1 - Math.pow(-2 * s + 2, 2) / 2; await setCur(a.x + (r.x - a.x) * e, a.y + (r.y - a.y) * e, false); await step(du); await shot(); }
    cur = r; return r;
  }
  async function click(fn, du, frames) { await setCur(cur.x, cur.y, true); await p.evaluate(fn); for (let i = 0; i < frames; i++) { await step(du); await shot(); if (i === 2) await setCur(cur.x, cur.y, false); } }

  // 1. everyone leaves home through five ways in; the ER fills; waits turn amber, then red
  await run(0.0035, 86);
  // 2. pick a different encoding in the UI: colour by way in
  await move('[data-k="color"][data-v="channel"]', 0.0015, 12);
  await click(() => FLOW.set({ color: 'channel' }), 0.0030, 22);
  // 3. switch to swim-lanes: one row per way in; the dots glide to their new seats
  await move('.dfv-lay [data-lay="lanes"]', 0.0012, 12);
  await click(() => FLOW.set({ layout: 'lanes' }), 0.0010, 36);
  // 4. back to status; days pass: dots grow as cost accrues; returns draw coral loops
  await move('[data-k="color"][data-v="status"]', 0.003, 10);
  await click(() => FLOW.set({ color: 'status' }), 0.004, 30);
  // 5. show only the early step-downs that came back, and follow one
  await move('.dfv-kpi[data-f="bounce"]', 0.002, 12);
  await click(() => FLOW.set({ focus: 'bounce' }), 0.0022, 20);
  const id = await p.evaluate(() => {
    const t = FLOW.clock.t(FLOW.state.u);
    const it = FLOW.items.find(i => i.a.ret.startsWith('Bounced') && i.path.some(z => z[0] === 'snf') && i.path.some((z, k) => k > 4 && z[0] === 'door' && z[1] > t + 30));
    return it ? it.id : null;
  });
  if (id) {
    // ride along to just after the return
    const target = await p.evaluate(id => { const it = FLOW.items.find(i => i.id === id), t = FLOW.clock.t(FLOW.state.u); const d = it.path.find((z, k) => k > 4 && z[0] === 'door' && z[1] > t); return FLOW.clock.u(d[1]) + 0.012; }, id);
    const u0 = await p.evaluate(() => FLOW.state.u), steps = Math.max(8, Math.round((target - u0) / 0.0028));
    await p.evaluate(id => FLOW.hoverItem(id), id);
    const a = { ...cur };
    for (let i = 1; i <= steps; i++) {
      const s = Math.min(1, i / 10), q = await p.evaluate(id => FLOW.itemPos(id), id);
      await setCur(a.x + (q.x + 4 - a.x) * s, a.y + (q.y + 4 - a.y) * s, false); await step((target - u0) / steps); await shot();
    }
    for (let i = 0; i < 20; i++) { const q = await p.evaluate(id => FLOW.itemPos(id), id); await setCur(q.x + 4, q.y + 4, false); await step(0.0004); await shot(); }
    await p.evaluate(() => FLOW.hoverItem(null));
    cur = await p.evaluate(id => FLOW.itemPos(id), id);
  }
  // 6. back to everyone and the map; days 10 to 30 run faster; hold on the day-30 card
  await move('.dfv-kpi[data-f="bounce"]', 0.003, 10);
  await click(() => FLOW.set({ focus: 'all' }), 0.003, 4);
  await move('.dfv-lay [data-lay="map"]', 0.002, 10);
  await click(() => FLOW.set({ layout: 'map' }), 0.0015, 26);
  await setCur(1140, 760, false);
  const left = await p.evaluate(() => Math.max(1, Math.round((1 - FLOW.state.u) / 0.004)));
  await run(0.004, left);
  for (let i = 0; i < 40; i++) { await step(0.0001); await p.waitForTimeout(i < 8 ? 90 : 0); await shot(); }
  await b.close();
  fs.writeFileSync(path.join(__dirname, 'frames.json'), JSON.stringify({ frames: n, errs, followed: id }));
  console.log('frames', n, 'followed', id, 'errors', errs);
})();
