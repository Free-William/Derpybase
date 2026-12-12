// SPDX-License-Identifier: Apache-2.0
// Records "the same information, many interfaces" on the real page (forms/*): one Build view that keeps its numbers
// while its menus, frames, depth, next steps, locks and whole work styles change around it. Every change is made the
// way a person makes it (FORMS.set is what the Form chooser's buttons call); a small caption names each form for the
// clip only. Run: CHROME=/usr/bin/google-chrome node record_forms_all.js && ./encode.sh studio-forms-all 960 10 160
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptlevel=off#build';
  const cap = await open(url, {name: 'studio-forms-all', W: 1440, H: 860, settle: 1800});
  const p = cap.page;
  await p.evaluate(() => {
    const w = document.getElementById('welcome'); w && w.remove();
    try { ['derpy-forms', 'derpy-lean', 'derpy-locks'].forEach(k => localStorage.removeItem(k)); } catch (e) {}
    FORMS.reset(); switchTab('build'); window.scrollTo(0, 0);
    const c = document.createElement('div'); c.id = 'reccap';
    c.style.cssText = 'position:fixed;left:50%;bottom:18px;translate:-50% 0;z-index:99999;background:rgba(18,18,30,.88);color:#fff;font:600 17px/1.3 system-ui,sans-serif;padding:9px 18px;border-radius:999px;box-shadow:0 8px 24px rgba(0,0,0,.3);pointer-events:none;transition:opacity .2s';
    document.body.appendChild(c);
  });
  const say = t => p.evaluate(t => { document.getElementById('reccap').textContent = t; }, t);
  const set = (f, v) => p.evaluate(([f, v]) => FORMS.set(f, v, true), [f, v]);
  const right = async sel => { const b = await cap.glide(sel); await cap.wait(150); await p.mouse.click(b.x + b.width * .4, b.y + b.height / 2, {button: 'right'}); };
  const esc = async () => { await p.keyboard.press('Escape'); await cap.wait(300); };
  const FIELD = '#tree .obj[data-id="age_band"]';
  await cap.move(760, 520, 30);
  await cap.start(); await say('One view, one set of numbers. Studio as it ships'); await cap.wait(1600);

  // 1. the same right-click in four menu forms
  await say('Right-click: a desktop list'); await right(FIELD); await cap.wait(1700); await esc();
  await set('menu', 'radial'); await say('The same choices as a ring: a direction is enough'); await right(FIELD); await cap.wait(500);
  await cap.move(760, 330); await cap.wait(1100); await cap.move(900, 480); await cap.wait(900); await esc();
  await set('menu', 'tiles'); await say('As console tiles, big enough for a thumb or a stick'); await right(FIELD); await cap.wait(1900); await esc();
  await set('menu', 'palette'); await say('As a palette you type into'); await right(FIELD); await cap.wait(400); await p.keyboard.type('group', {delay: 90}); await cap.wait(1200); await esc();

  // 2. next steps pulled in: one press does both
  await set('menu', 'list'); await set('lean', 'pull');
  await say('Rest on a step and its usual next steps slide in'); await right(FIELD); await cap.wait(300);
  await cap.glide('#ctxmenu [data-mi="0"]'); await cap.wait(1500);
  await say('One press: add it, then choose its values'); await cap.click('#ctxmenu .fm-then[data-then="0"]'); await cap.wait(2200); await esc(); await esc();
  await say('One undo puts it back'); await p.evaluate(() => { HIST.i > 0 && restore(-1); }); await cap.wait(1200);

  // 3. the frames and the depth around the same view
  const looks = [['notch', 'block', 'Cut corners, solid blocks'], ['glass', 'tilt', 'Glass over a colour field; cards lean to the pointer'], ['sketch', 'stack', 'Drawn by hand, stacked like paper'], ['bevel', 'lift', 'Raised controls that sink when pressed'], ['curved', 'flat', 'Deep curves']];
  for (const [b, d, t] of looks){
    await set('box', b); await set('depth', d); await say(t);
    await cap.glide('#buildpane .shelf[data-shelf="vals"]', {dx: 120}); await cap.wait(500); await cap.glide('#buildpane .shelf[data-shelf="rows"]', {dx: 600}); await cap.wait(900);
  }
  await set('box', 'studio'); await set('depth', 'flat');

  // 4. locks: the by shelf holds its fields
  await set('hold', 'lock'); await say('Locks: a locked shelf keeps its fields');
  await cap.glide('#buildpane .shelf[data-shelf="rows"]', {dx: 300}); await cap.wait(500);
  await cap.click('#buildpane .shelf[data-shelf="rows"] > .fm-lockbtn'); await cap.wait(1000);
  await cap.click('#sh-rows .chip .x'); await cap.wait(1800);
  await cap.click('#buildpane .shelf[data-shelf="rows"] > .fm-lockbtn'); await cap.wait(700);
  await set('hold', 'free'); await set('lean', 'off');

  // 5. whole work styles: every family at once
  for (const [s, t] of [['cockpit', 'Work style: Cockpit'], ['presenter', 'Work style: Presenter'], ['playful', 'Work style: Playful'], ['storyteller', 'Work style: Storyteller']]){
    await p.evaluate(s => FEEL.setStyle(s), s); await say(t); await cap.move(700 + Math.random() * 200, 420, 400); await cap.wait(1700);
  }
  await p.evaluate(() => FEEL.setStyle('studio')); await say('Back to how Studio ships. Same numbers all the way through'); await cap.wait(1400);
  await cap.stop(2400);
})();
