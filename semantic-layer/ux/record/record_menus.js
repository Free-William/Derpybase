// SPDX-License-Identifier: Apache-2.0
// The menu bar deep dive: File, Data and View menus whose items come and go with what is on the canvas.
// A blank canvas has no Save; a view brings Save, Export and Pin; a second source brings Blend and Relationships;
// asking for more view options (in Search and run) brings sizes, auto-arrange and phone and tablet previews.
// Run: CHROME=/usr/bin/google-chrome node record_menus.js && ./encode.sh studio-menus 1280 12 192
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptlevel=off&form.bar=menus#build';
  const cap = await open(url, {name: 'studio-menus', W: 1280, H: 800, settle: 1800});
  const p = cap.page;
  await p.evaluate(() => {
    const w = document.getElementById('welcome'); w && w.remove();
    switchTab('build'); document.getElementById('clear').click(); state.viz = 'bars'; renderAll(); FORMS.menubar.reset();
    const c = document.createElement('div'); c.id = 'reccap';
    c.style.cssText = 'position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:99999;background:rgba(18,18,30,.92);color:#fff;font:600 21px/1.25 system-ui,sans-serif;padding:9px 20px;border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.3);pointer-events:none;transition:opacity .25s;max-width:900px;text-align:center';
    document.body.appendChild(c);
  });
  const say = t => p.evaluate(t => { const c = document.getElementById('reccap'); c.style.opacity = 0; setTimeout(() => { c.textContent = t; c.style.opacity = 1; }, 220); }, t);
  const menu = async m => { await cap.click(`#mbbar [data-mbt="${m}"]`, {ms: 550}); };
  const item = async i => { await cap.click(`#mbbar .mbdrop [data-mbi="${i}"]`, {ms: 500}); };
  const add = async id => { const b = await cap.glide(`#tree .obj[data-id="${id}"]`, {ms: 650}); await cap.wait(150); await p.mouse.dblclick(b.x + b.width * .4, b.y + b.height / 2); await cap.wait(200); await p.evaluate(() => { openDrawer(false); const t = document.getElementById('tip'); t && (t.hidden = true, t.classList.remove('on')); }); await cap.move(760, 420, 400); };
  const away = async () => { await p.keyboard.press('Escape'); await cap.wait(250); };
  await cap.move(640, 400, 30);
  await cap.start(); await cap.wait(500);

  await say('A blank canvas: there is nothing to save, so File has no Save');
  await cap.wait(700); await menu('File'); await cap.wait(2200); await away();
  await say('Add a measure and split it by payer');
  await add('paid'); await cap.wait(700); await add('payer'); await cap.wait(500);
  await cap.click('#vizbar [data-viz="bars"]', {ms: 600}); await cap.wait(900);
  await say('Now there is a view: File grows Save, Export and Pin, marked new');
  await menu('File'); await cap.wait(2600);
  await say('Data shows the one source this view reads');
  await cap.move(...(await p.evaluate(() => { const r = document.querySelector('#mbbar [data-mbt="Data"]').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })), 500);
  await cap.wait(2000); await away();
  await say('Add Member months: a second source');
  await add('mm_any'); await cap.wait(1200);
  await say('Data brings in Blend and Relationships, and says why');
  await menu('Data'); await cap.wait(3000);
  await say('Blend: the plan that stitches the two sources together');
  await item('blend'); await cap.wait(2800);
  await p.evaluate(() => document.getElementById('routepop').classList.remove('on')); await cap.wait(300);
  await say('Ask for more view options');
  await cap.click('#cmdbtn', {ms: 600}); await cap.wait(400);
  await p.keyboard.type('more view options', {delay: 70}); await cap.wait(600); await p.keyboard.press('Enter');
  await cap.wait(400);
  await say('View grows sizes, auto-arrange and device previews');
  await cap.wait(2800);
  await say('Auto-arrange: the sentence in a column, the chart takes the rest');
  await item('arrange'); await cap.wait(2600);
  await menu('View'); await cap.wait(700); await item('bigger'); await cap.wait(1600);
  await say('See it as a phone');
  await menu('View'); await cap.wait(700); await item('phone'); await cap.wait(2800);
  await say('…or as a tablet, then back to the desktop');
  await menu('View'); await cap.wait(600); await item('tablet'); await cap.wait(2200);
  await menu('View'); await cap.wait(600); await item('desktop'); await cap.wait(900);
  await menu('View'); await cap.wait(600); await item('arrange'); await cap.wait(1200);
  await cap.stop(1400);
})();
