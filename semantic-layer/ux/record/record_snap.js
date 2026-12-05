// SPDX-License-Identifier: Apache-2.0
// Records the snap pieces on the real page: a piece that fits snaps in, one that doesn't is refused with the fix
// offered, and "Snap it together" rebuilds the sentence from empty. Run: node record_snap.js && ./encode.sh studio-snap 900 12 128
// Chromium's screencast can't see the operating system's drag image, so this recorder fires the same drag events the
// browser does (dragstart, dragover, drop, dragend, with a DataTransfer) and draws the held piece itself.
// Wiring lines start folded under snap pieces (the teeth and the plate show the joins); "Wiring lines" brings them back.
const path = require('path');
const {open} = require('./capture');
(async () => {
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '#build';
  const cap = await open(url, {name: 'studio-snap', W: 1280, H: 900, settle: 1200});
  const p = cap.page;
  await p.evaluate(() => {
    document.getElementById('welcome') && document.getElementById('welcome').remove();
    Object.assign(state, {rows: ['payer'], vals: ['paid'], filters: [], viz: 'bars', wiring: false});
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
  await cap.cropTo('#buildpane', 0); // the build area, from the toolbar down to the chart
  await cap.start(); await cap.wait(900);
  // 1. a measure that fits: its tab finds the socket, the plate locks Members
  await drag('mm_any', '#sh-vals .chip[data-id="paid"]'); await cap.wait(1500);
  // 2. a dimension that doesn't: Member months can't reach a provider, so the piece is refused with the reason and a fix
  await drag('provider', '#sh-rows .chip[data-id="payer"]', {hold: 1500}); await cap.wait(2600);
  await cap.click('.snappop [data-snapclose]'); await cap.wait(500);
  // 3. one that does: Month snaps in after Payer
  await drag('month', '#sh-rows .chip[data-id="payer"]'); await cap.wait(1500);
  // 4. the chart piece: take the suggested view
  const tryv = await p.$('[data-snapviz-try]'); if (tryv){ await cap.click('[data-snapviz-try]'); await cap.wait(1600); }
  // 5. build it in front of me: the sentence snaps together from empty, then the chart draws in recorded time
  await cap.click('#snapreplay'); await p.waitForFunction(() => !SNAP.busy, null, {timeout: 30000}); await cap.wait(2400);
  if (cap.errs.length) console.log('page errors', cap.errs);
  await cap.stop(2600);
})();
