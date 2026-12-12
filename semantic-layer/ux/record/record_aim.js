// SPDX-License-Identifier: Apache-2.0
// Records the aim family (forms/aim.js): three long reaches from the chart to Wiring are learned; on the fourth the
// target grows its ring as soon as the pointer starts that way; lead then puts a copy on the strip near the chart
// (the home stays), and a joker offers a tool not tried yet. Run: CHROME=... node record_aim.js && ./encode.sh studio-aim 960 10 128
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?form.aim=joker#build';
  const cap = await open(url, {name: 'studio-aim', W: 1280, H: 800, settle: 1800});
  const p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); FORMS.aim.forget();
    const c = document.createElement('div'); c.id = 'reccap'; c.style.cssText = 'position:fixed;left:50%;bottom:18px;translate:-50% 0;z-index:99999;background:rgba(18,18,30,.88);color:#fff;font:600 17px/1.3 system-ui,sans-serif;padding:9px 18px;border-radius:999px;pointer-events:none'; document.body.appendChild(c); });
  const say = t => p.evaluate(t => { document.getElementById('reccap').textContent = t; }, t);
  const t = await (await p.$('#wiretoggle')).boundingBox(), tx = t.x + t.width / 2, ty = t.y + t.height / 2;
  await cap.move(820, 640, 30); await cap.start();
  for (let i = 1; i <= 3; i++){
    await say(`Reach ${i}: from the chart up to Wiring. Where you start, which way you move and what you press are counted`);
    await cap.move(820, 640, 300); await cap.wait(450); await cap.move(tx, ty, 900); await cap.wait(150); await p.mouse.down(); await p.mouse.up(); await cap.wait(700);
  }
  await say('Reach 4: Wiring grows as soon as you start that way. It has not moved');
  await cap.move(820, 640, 300); await cap.wait(500); await cap.move(620, 380, 500); await cap.wait(1600); await cap.move(tx, ty, 500); await cap.wait(300);
  await say('Lead: a copy of Wiring waits on the strip near the chart. One undo takes it away');
  await cap.glide('#adstrip [data-adtool="wiring"]', {ms: 900}); await cap.wait(2200);
  await say('Joker: now and then, one tool you have not tried, marked. Its × sends it away for good');
  await p.evaluate(() => FORMS.aim.joker(true)); await cap.wait(400); await cap.glide('#adstrip .fm-joker', {ms: 700}); await cap.wait(2400);
  await cap.stop(1800);
})();
