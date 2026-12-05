// SPDX-License-Identifier: Apache-2.0
// Records the pull lines and Member's tall-side drawer (snap/pull.js) on the real page: PMPM held over the board pulls
// toward Month (the dictionary says it needs a period), Payer and the mature-months filter; a ghost snaps Month in;
// Member held over the board pulls toward the attributes most members carry; its drawer opens by where each is
// recorded, and one value narrows the members. Run: node record_pull.js && ./encode.sh studio-pull 900 12 128
// Uses the same synthetic drag as record_snap.js (the screencast can't see the operating system's drag image).
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#build';
  const cap = await open(url, {name: 'studio-pull', W: 1280, H: 900, settle: 1200});
  const p = cap.page;
  await p.evaluate(() => {
    document.getElementById('welcome') && document.getElementById('welcome').remove();
    Object.assign(state, {rows: [], vals: ['paid'], filters: [], viz: 'table', wiring: false, links: []});
    window.PICKER && PICKER.toggle('member_key', true, true); // Member is dragged from the field list, so it's in the project set
    document.getElementById('wiretoggle').classList.remove('on'); renderAll();
    // the held piece, following the real pointer, and the drag events the browser would send
    window.__fd = null;
    document.addEventListener('mousemove', e => {
      const d = window.__fd; if (!d) return;
      d.g.style.left = (e.clientX - 14) + 'px'; d.g.style.top = (e.clientY - 17) + 'px';
      const t = document.elementFromPoint(e.clientX, e.clientY); if (t) t.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, clientX: e.clientX, clientY: e.clientY, dataTransfer: d.dt}));
    });
    window.__dragStart = sel => {
      const src = document.querySelector(sel), dt = new DataTransfer();
      src.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: dt}));
      const id = src.dataset.id, f = FB[id], g = document.createElement('div'); g.className = 'snapdragimg';
      g.innerHTML = `<span class="role r-${f.role}" style="display:inline-grid">${ROLE_CH[f.role]}</span>${f.caption || f.name}`;
      g.style.left = '-500px'; g.style.zIndex = 99; g.style.pointerEvents = 'none'; document.body.appendChild(g);
      window.__fd = {src, dt, g};
    };
    window.__dragDrop = (x, y) => {
      const d = window.__fd; window.__fd = null; d.g.remove();
      const t = document.elementFromPoint(x, y); t.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, clientX: x, clientY: y, dataTransfer: d.dt}));
      d.src.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: d.dt}));
    };
  });
  const showInTree = id => p.evaluate(id => { const el = document.querySelector(`#tree .obj[data-id="${id}"]`); el.scrollIntoView({block: 'center'}); }, id);
  async function drag(id, toSel, o = {}){
    await showInTree(id); await cap.wait(250);
    const src = `#tree .obj[data-id="${id}"]`;
    await cap.glide(src, {scroll: false}); await cap.wait(250);
    await p.evaluate(s => window.__dragStart(s), src);
    const b = await (await p.$(toSel)).boundingBox();
    const x = b.x + (o.dx ?? b.width + 18), y = b.y + (o.dy ?? b.height / 2);
    await cap.move(x, y, 1000); await cap.wait(o.hold ?? 900);
    await p.evaluate(([x, y]) => window.__dragDrop(x, y), [x, y]);
  }
  await cap.cropTo('#buildpane', 0);
  await cap.start(); await cap.wait(900);
  // 1. hold PMPM over the board: lines to what it goes with, each with its reason
  await drag('pmpm', '#sh-vals .chip[data-id="paid"]', {hold: 2600}); await cap.wait(1800);
  // 2. a ghost snaps its partner in
  await cap.click('.snapghost[data-pull-add="month"]'); await cap.wait(1600);
  await p.evaluate(() => PULL.clearPull()); await cap.wait(400);
  // 3. hold Member: lines to the attributes most members carry
  await drag('member_key', '#sh-rows .chip[data-id="month"]', {hold: 2600}); await cap.wait(1800);
  // 4. its tall-side drawer: where each attribute is recorded, then one value narrows the members
  await cap.click('[data-talltoggle]'); await cap.wait(1400);
  await cap.click('[data-tallopen="age_band"]'); await cap.wait(1200);
  await cap.click('.snaptall [data-tallonly="age_band"]'); await cap.wait(2400);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2600);
})();
