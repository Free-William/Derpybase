// SPDX-License-Identifier: Apache-2.0
// Records the calendar-week clip (DRAFT), frame by frame like record_journeys.js: switch to the calendar clock, play
// Monday to Sunday (nights darken the map; the ER's daily tide climbs and falls on the strip), hold on the week card.
//   node record_week.js && NAME=patient-journeys-week FRAMES=frames-week ./journeys_to_gif.sh 900 12 64
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const U = 'file://' + path.resolve(__dirname, 'journeys.html') + '?paused', OUT = path.join(__dirname, 'frames-week');
(async () => {
  fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1120, height: 860 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(U); await p.waitForTimeout(500);
  // start on the first-contact clock a few hours in, with a cursor
  await p.evaluate(() => {
    FLOW.seek(0.3); for (let i = 0; i < 30; i++) FLOW.render();
    const c = document.createElement('div'); c.id = 'cur';
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="#1c1c21" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    Object.assign(c.style, { position: 'fixed', left: '700px', top: '420px', zIndex: 999, pointerEvents: 'none' });
    const ring = document.createElement('div'); ring.id = 'ring';
    Object.assign(ring.style, { position: 'fixed', width: '34px', height: '34px', marginLeft: '-14px', marginTop: '-14px', borderRadius: '50%', border: '2px solid #4b3fd1', opacity: 0, zIndex: 998, pointerEvents: 'none' });
    document.body.append(c, ring);
  });
  let n = 0, cur = { x: 700, y: 420 };
  const shot = async () => p.screenshot({ path: path.join(OUT, String(n++).padStart(4, '0') + '.png') });
  const step = du => p.evaluate(du => FLOW.step(du), du);
  const setCur = (x, y, click) => p.evaluate(([x, y, click]) => {
    const c = document.getElementById('cur'); c.style.left = x + 'px'; c.style.top = y + 'px';
    const r = document.getElementById('ring'); r.style.left = x + 'px'; r.style.top = y + 'px'; r.style.opacity = click ? .9 : 0;
  }, [x, y, click]);
  for (let i = 0; i < 8; i++) { await step(0.0008); await shot(); }
  const r = await p.evaluate(() => { const b = document.querySelector('[data-clk="wall"]').getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; });
  for (let i = 1; i <= 14; i++) { const s = i / 14, e = s < .5 ? 2 * s * s : 1 - Math.pow(-2 * s + 2, 2) / 2; await setCur(cur.x + (r.x - cur.x) * e, cur.y + (r.y - cur.y) * e, false); await step(0.0006); await shot(); }
  // the switch: the clock position carries over and the dots glide to where they are on the calendar
  await setCur(r.x, r.y, true); await p.evaluate(() => FLOW.set({ clock: 'wall' }));
  for (let i = 0; i < 30; i++) { await step(0.0004); if (i === 3) await setCur(r.x, r.y, false); await shot(); }
  await setCur(1140, 760, false);
  // then back to Monday 00:00 and play the week
  await p.evaluate(() => { FLOW.seek(-FLOW.clock.pre); for (let i = 0; i < 30; i++) FLOW.render(); });
  const left = await p.evaluate(() => Math.round((1 + FLOW.clock.pre) / 0.0045));
  for (let i = 0; i < left; i++) { await step(0.0045); await shot(); }
  for (let i = 0; i < 40; i++) { await step(0.0001); await p.waitForTimeout(i < 8 ? 90 : 0); await shot(); }
  await b.close();
  console.log('frames', n, 'errors', errs);
})();
