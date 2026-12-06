// SPDX-License-Identifier: Apache-2.0
// The landing page's hero clip and its pictures, recorded on the real studio.html.
//   node record_hero.js clip    docs/images/studio-hero.mp4 (a silent loop) and studio-hero.png (its poster)
//   node record_hero.js cards   docs/images/card-snap.png, card-states.png, card-export.png (the three landing cards)
//   node record_hero.js og      docs/images/og-card.png (1200x630 social card, from og_card.html)
//   node record_hero.js         all three
// The clip: the Dashboard as a first visit opens it; a Payer slicer set to Heronwood; a click on a specialty block in the
// icicle cross-filters the other tiles while the PMPM tile stays untouched and its badge says why; Build, where Paid
// amount and Specialty snap into a bar chart, one press on Sort puts the biggest first, a right-click on a bar opens its
// menu, PMPM is refused next to Specialty and the offered fix snaps in instead;
// then the Flows tab's Sankey. 1600x1000 at deviceScaleFactor 2 through Chromium's screencast, a drawn pointer (headless
// Chromium paints none) that moves with ease-in-out, real clicks, and synthetic drag events (the screencast can't see the
// operating system's drag image, so the held piece is drawn too, as in record_snap.js). Needs ffmpeg; pngquant if present.
const {chromium} = require('playwright');
const fs = require('fs');
const path = require('path');
const {execFileSync} = require('child_process');
const ROOT = path.resolve(__dirname, '..', '..'), UX = path.join(ROOT, 'semantic-layer', 'ux'), IMG = path.join(ROOT, 'docs', 'images');
const STUDIO = 'file://' + path.join(UX, 'studio.html');
const W = 1600, H = 1000;
const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const has = bin => { try { execFileSync('which', [bin], {stdio: 'ignore'}); return true; } catch (e) { return false; } };

// the drawn pointer: a dark dot with a white rim that follows the real mouse, and a ring that pulses on mousedown
const POINTER = () => {
  const add = () => {
    if (document.getElementById('__ptr')) return;
    const s = document.createElement('style');
    s.textContent = `#__ptr{position:fixed;left:0;top:0;width:18px;height:18px;margin:-9px 0 0 -9px;border-radius:50%;background:rgba(22,22,28,.88);border:2.5px solid #fff;box-shadow:0 1px 6px rgba(0,0,0,.35);z-index:2147483647;pointer-events:none;transition:transform .12s ease-out;will-change:left,top}
#__ptr.down{transform:scale(.72)}
.__ring{position:fixed;width:18px;height:18px;margin:-9px 0 0 -9px;border-radius:50%;border:2.5px solid #4b3fd1;z-index:2147483646;pointer-events:none;animation:__ring .5s ease-out forwards}
@keyframes __ring{from{transform:scale(.8);opacity:.9}to{transform:scale(2.6);opacity:0}}`;
    document.head.appendChild(s);
    const d = document.createElement('div'); d.id = '__ptr'; d.style.left = '-40px'; d.style.top = '-40px'; document.body.appendChild(d);
    document.addEventListener('mousemove', e => { d.style.left = e.clientX + 'px'; d.style.top = e.clientY + 'px'; }, true);
    document.addEventListener('mousedown', e => { d.classList.add('down'); const r = document.createElement('div'); r.className = '__ring'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; document.body.appendChild(r); setTimeout(() => r.remove(), 600); }, true);
    document.addEventListener('mouseup', () => d.classList.remove('down'), true);
  };
  if (document.body) add(); else document.addEventListener('DOMContentLoaded', add);
};

async function openStudio(hash, {dsf = 2, w = W, h = H, pointer = false} = {}){
  const browser = await chromium.launch();
  const ctx = await browser.newContext({viewport: {width: w, height: h}, deviceScaleFactor: dsf});
  if (pointer) await ctx.addInitScript(POINTER);
  const page = await ctx.newPage(); const errs = [];
  page.on('pageerror', e => errs.push(e.message));
  await page.goto(STUDIO + '#' + hash); await page.waitForTimeout(1600);
  await page.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  return {browser, ctx, page, errs};
}

async function clip(){
  const dir = path.join(__dirname, 'frames', 'studio-hero');
  fs.rmSync(dir, {recursive: true, force: true}); fs.mkdirSync(dir, {recursive: true});
  const {browser, ctx, page: p, errs} = await openStudio('dash', {pointer: true});
  const cdp = await ctx.newCDPSession(p);
  const frames = []; let on = false, pos = {x: 1180, y: 150};
  cdp.on('Page.screencastFrame', f => {
    cdp.send('Page.screencastFrameAck', {sessionId: f.sessionId}).catch(() => {});
    if (!on) return;
    const file = String(frames.length).padStart(5, '0') + '.jpg';
    fs.writeFileSync(path.join(dir, file), Buffer.from(f.data, 'base64'));
    frames.push({file, t: f.metadata.timestamp});
  });
  const wait = ms => p.waitForTimeout(ms);
  let T0 = Date.now(); const mark = l => process.env.MARKS && console.log(((Date.now() - T0) / 1000).toFixed(1).padStart(5), l);
  async function move(x, y, ms){
    const d = Math.hypot(x - pos.x, y - pos.y); ms = ms ?? Math.min(820, 300 + d * 0.5);
    const from = {...pos}, t0 = Date.now(); // by the clock, so a busy page drops steps rather than slowing the hand
    for (;;){ const u = Math.min(1, (Date.now() - t0) / ms), k = ease(u); await p.mouse.move(from.x + (x - from.x) * k, from.y + (y - from.y) * k); if (u >= 1) break; await wait(12); }
    pos = {x, y};
  }
  const box = async sel => { const el = typeof sel === 'string' ? await p.$(sel) : sel; if (!el) throw new Error('missing ' + sel); return el.boundingBox(); };
  async function glide(sel, o = {}){ const b = await box(sel); await move(b.x + (o.fx ?? .5) * b.width + (o.dx ?? 0), b.y + (o.fy ?? .5) * b.height + (o.dy ?? 0), o.ms); return b; }
  async function click(sel, o = {}){ await glide(sel, o); await wait(o.pause ?? 260); await p.mouse.down(); await wait(90); await p.mouse.up(); }
  await p.mouse.move(pos.x, pos.y);

  // the Dashboard as a first visit opens it
  T0 = Date.now(); on = true; await cdp.send('Page.startScreencast', {format: 'jpeg', quality: 92, everyNthFrame: 1}); await wait(200);
  await wait(600);
  // 1. a slicer: + Slicer, Payer, Heronwood Advantage
  mark('1. a slicer: + Slicer, Payer, He');
  await click('[data-dsladd]'); await wait(650);
  await click('[data-dslpick="payer"]', {fx: .3}); await wait(550);
  await click('.dsl-list [data-dslv="HW"]', {fx: .3}); await wait(750);
  await move(1180, 194, 550); await p.keyboard.press('Escape'); await wait(700);
  // 2. click a specialty block in the icicle: the other tiles cross-filter; PMPM can't take Specialty and says why
  mark('2. click a specialty block in th');
  // (down the gutter between the tiles, so the pointer crosses no field chip; a chip lights its hover links)
  await move(955, 200, 500); await move(955, 345, 450);
  const blk = await p.$('#tiles .tile[data-ti="1"] [data-cfd="specialty"]');
  await click(blk, {fx: .5, fy: .22}); await wait(1000);   // above the block's label: the label text isn't part of the mark
  const badge = await p.$('#tiles .tile[data-ti="0"] [data-dslnot="cf"]');
  if (!badge) console.log('no cross-filter badge'); else { const b = await badge.boundingBox(); await move(955, b.y + b.height / 2, 700); }
  await wait(1000);
  // 3. Build: clear the board, then snap Paid amount and Specialty in, and show it as bars
  mark('3. Build: clear the board, then ');
  // the board starts empty and the slicer and cross-filter step aside (Flows honours them), out of sight behind the Dashboard
  await p.evaluate(() => { Object.assign(state, {rows: [], vals: [], filters: [], viz: 'bars', wiring: false, slicers: [], dashFocus: null}); });
  await click('#tabs [data-tab="build"]', {ms: 800}); await wait(500);
  await p.evaluate(() => {
    document.getElementById('wiretoggle') && document.getElementById('wiretoggle').classList.remove('on');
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
  const showInTree = async id => {
    const moved = await p.evaluate(id => { const el = document.querySelector(`#tree .obj[data-id="${id}"]`), r = el.getBoundingClientRect(), t = el.closest('.treebody').getBoundingClientRect();
      if (r.top > t.top + 40 && r.bottom < t.bottom - 40) return false; el.scrollIntoView({block: 'center', behavior: 'smooth'}); return true; }, id);
    if (moved) await wait(450);
  };
  async function drag(id, toSel, o = {}){
    await showInTree(id);
    const src = `#tree .obj[data-id="${id}"]`;
    await glide(src, {fx: .35}); await wait(150);
    await p.evaluate(s => window.__dragStart(s), src);
    const b = await box(toSel);
    const x = b.x + (o.fx ?? .5) * b.width + (o.dx ?? 0), y = b.y + (o.fy ?? .5) * b.height;
    await move(x, y, 700); await wait(o.hold ?? 300);
    await p.evaluate(([x, y]) => window.__dragDrop(x, y), [x, y]);
  }
  // scroll the centre pane just far enough that the chart's bottom edge is on screen
  const showChart = () => p.evaluate(() => { const pane = document.querySelector('section.pane.center'), v = document.querySelector('#vizbox').getBoundingClientRect();
    pane.scrollTo({top: Math.max(0, pane.scrollTop + v.bottom - innerHeight + 18), behavior: 'smooth'}); });
  await drag('paid', '#sh-vals', {fx: .25}); await wait(700);
  await drag('specialty', '#sh-rows', {fx: .25}); await wait(600);
  // take the suggested chart, then bring the chart up into view
  await click('#vizbar .vcard[data-viz="bars"]', {pause: 200}); await wait(450);
  await showChart(); await move(1250, 560, 800); await wait(900);
  // 3b. one press on Sort puts the biggest first; a right-click on a bar opens the menu of what it can do
  mark('3b. Sort, then a bar menu');
  await click('#vizbox [data-dsort]', {pause: 220}); await wait(1100);
  { const bars = await p.$$('#vizbox svg rect[data-dv]'); if (bars.length) { const b = await bars[0].boundingBox();
    await move(b.x + b.width / 2, b.y + Math.min(30, b.height / 2), 650); await wait(200);
    await p.mouse.click(pos.x, pos.y, {button: 'right'}); await wait(1500); await p.keyboard.press('Escape'); await wait(400); } }
  // 4. PMPM by specialty: refused, with the reason and the fix
  mark('4. PMPM by specialty: refused, w');
  await p.evaluate(() => { document.querySelector('section.pane.center').scrollTo({top: 0, behavior: 'smooth'}); }); await wait(500);
  await drag('pmpm', '#sh-vals', {fx: .7, hold: 700}); await wait(1900);
  await click('.snappop [data-snapallden]', {fx: .5}); await wait(300);
  await move(1150, 330, 700); await wait(800);
  // 5. Flows: one set of rows drawn as a Sankey
  mark('5. Flows: one set of rows drawn ');
  await click('#tabs [data-tab="flows"]', {ms: 900}); await wait(700);
  await move(1450, 640, 800); await wait(700);
  mark('end'); await p.waitForTimeout(250); on = false; await cdp.send('Page.stopScreencast');
  const hold = 900, L = [];
  for (let i = 0; i < frames.length; i++){
    const d = i + 1 < frames.length ? frames[i + 1].t - frames[i].t : hold / 1000;
    L.push(`file '${frames[i].file}'`, `duration ${Math.max(d, .001).toFixed(4)}`);
  }
  L.push(`file '${frames[frames.length - 1].file}'`);
  fs.writeFileSync(path.join(dir, 'list.txt'), L.join('\n') + '\n');
  const secs = frames[frames.length - 1].t - frames[0].t + hold / 1000;
  console.log('clip', frames.length, 'frames', secs.toFixed(1) + ' s', errs.length ? errs : 'no page errors');
  await browser.close();
  const out = path.join(IMG, 'studio-hero.mp4');
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(dir, 'list.txt'),
    '-vf', 'fps=30,scale=1600:-2:flags=lanczos', '-c:v', 'libx264', '-preset', 'slow', '-crf', process.env.CRF || '23', '-pix_fmt', 'yuv420p',
    '-movflags', '+faststart', '-an', out], {stdio: 'inherit'});
  console.log(out, (fs.statSync(out).size / 1e6).toFixed(2) + ' MB');
}

// ------------------------------------------------------------------ stills: 2x screenshots, cropped to 16:10 around what matters
// a PNG cut to a palette with ffmpeg (or pngquant where installed), so a 2x still stays a few hundred KB
function shrink(src, dst){
  if (has('pngquant')){ execFileSync('pngquant', ['--quality=70-95', '--force', '--output', dst, src]); return; }
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', src, '-vf', 'split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=none', dst]);
}
// the smallest 16:10 box (CSS pixels) holding every rect, padded, kept inside the viewport
function box1610(rects, pad = 14, down = false, vw = W, vh = H){
  let x0 = Math.min(...rects.map(r => r.x)) - pad, y0 = Math.min(...rects.map(r => r.y)) - pad;
  const x1 = Math.max(...rects.map(r => r.x + r.width)) + pad, y1 = Math.max(...rects.map(r => r.y + r.height)) + pad;
  let w = x1 - x0, h = y1 - y0;
  if (w / h < 1.6){ const nw = h * 1.6; x0 -= (nw - w) / 2; w = nw; } else { const nh = w / 1.6; y0 -= down ? 0 : (nh - h) / 2; h = nh; }
  x0 = Math.max(0, Math.min(vw - w, x0)); y0 = Math.max(0, Math.min(vh - h, y0));
  return {x: Math.round(x0), y: Math.round(y0), width: Math.round(w), height: Math.round(w / 1.6)};
}
async function still(p, rects, name, pad, down){
  const tmp = path.join(__dirname, 'frames', name + '.raw.png'); fs.mkdirSync(path.dirname(tmp), {recursive: true});
  const clip = box1610(rects, pad, down);
  await p.screenshot({path: tmp, clip});
  const out = path.join(IMG, name + '.png'); shrink(tmp, out);
  console.log(out, clip.width + 'x' + clip.height, 'css px,', Math.round(fs.statSync(out).size / 1024) + ' KB');
}
const rectOf = async (p, sel) => { const el = await p.$(sel); if (!el) throw new Error('missing ' + sel); return el.boundingBox(); };

// the hero's poster: the Dashboard with the Payer slicer on and the Family medicine block picked, as the clip shows it
async function poster(){
  const {browser, page: p, errs} = await openStudio('dash');
  await p.click('[data-dsladd]'); await p.waitForTimeout(400);
  await p.click('[data-dslpick="payer"]'); await p.waitForTimeout(400);
  await p.click('.dsl-list [data-dslv="HW"]'); await p.waitForTimeout(400);
  await p.keyboard.press('Escape'); await p.waitForTimeout(500);
  const blk = await p.$('#tiles .tile[data-ti="1"] [data-cfd="specialty"]'); const bb = await blk.boundingBox(); await p.mouse.click(bb.x + bb.width / 2, bb.y + bb.height * .22); await p.waitForTimeout(900);
  await p.mouse.move(W - 2, H - 2); await p.waitForTimeout(400);
  const tmp = path.join(__dirname, 'frames', 'studio-hero.raw.png'); fs.mkdirSync(path.dirname(tmp), {recursive: true});
  await p.screenshot({path: tmp});
  const out = path.join(IMG, 'studio-hero.png'); shrink(tmp, out);
  console.log(out, Math.round(fs.statSync(out).size / 1024) + ' KB', errs.length ? errs : '');
  await browser.close();
}

async function cards(){
  const {browser, page: p, errs} = await openStudio('build');
  // (a) snap: Paid amount by Specialty, and PMPM refused next to Specialty with the two fixes offered
  await p.evaluate(() => { Object.assign(state, {rows: ['specialty'], vals: ['paid'], filters: [], viz: 'bars', wiring: false});
    document.getElementById('wiretoggle').classList.remove('on'); renderAll(); });
  await p.waitForTimeout(900);
  await p.evaluate(() => {
    const src = document.querySelector('#tree .obj[data-id="pmpm"]'), dt = new DataTransfer();
    src.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: dt}));
    const r = document.querySelector('#sh-vals').getBoundingClientRect(), x = r.left + 420, y = r.top + r.height / 2, t = document.elementFromPoint(x, y);
    t.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, clientX: x, clientY: y, dataTransfer: dt}));
    t.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, clientX: x, clientY: y, dataTransfer: dt}));
    src.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt}));
  });
  await p.waitForTimeout(1800); // the shelf's refusal flash has faded; the card stays
  // the card sits just right of the Specialty piece it clashes with, under the Show shelf, so one tight crop holds all three
  await p.evaluate(() => { const pop = document.querySelector('.snappop'), host = document.querySelector('#buildpane').getBoundingClientRect(),
    ch = document.querySelector('#sh-rows .chip[data-id="specialty"]').getBoundingClientRect(), sv = document.querySelector('#sh-vals').getBoundingClientRect();
    pop.style.left = (ch.right - host.left + 18) + 'px'; pop.style.top = (sv.bottom - host.top + 10) + 'px'; });
  await p.mouse.move(W - 2, H - 2);
  const pc = await rectOf(p, '#sh-vals .chip[data-id="paid"]'); // and the shelf's "Show" label above it
  await still(p, [{x: pc.x, y: pc.y - 34, width: pc.width, height: pc.height + 34}, await rectOf(p, '#sh-rows .chip[data-id="specialty"]'), await rectOf(p, '.snappop')], 'card-snap', 14, true);
  await p.keyboard.press('Escape');
  // (b) result states: Paid amount and PMPM by Payer › Calendar year, all on rows. 2025 is still filling in, so its cells
  // are hatched; held chains put a partial badge on cells and on the totals; group totals re-divide PMPM, never sum it
  await p.evaluate(() => { Object.assign(state, {rows: ['payer', 'year'], vals: ['paid', 'pmpm'], filters: [], viz: 'crosstab', vz: {xtCols: '-'}}); renderAll(); });
  await p.waitForTimeout(1000);
  await p.evaluate(() => { const v = document.querySelector('#vizbox'); v.style.maxWidth = '640px'; v.scrollIntoView({block: 'center'});
    // the notes under the chart would show as a cut line at the crop's bottom edge
    let n = v.nextElementSibling; while (n){ n.style.visibility = 'hidden'; n = n.nextElementSibling; } });
  await p.waitForTimeout(500);
  // the table and its legend (the two legend lines, not the info button under them)
  const lg = await p.evaluate(() => { const s = [...document.querySelectorAll('#vizbox span')].find(e => e.textContent.trim() === 'incomplete period');
    let e = s.parentElement; while (e.parentElement && e.parentElement.getBoundingClientRect().width < 640 && !e.parentElement.matches('#vizbox')) e = e.parentElement; const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, width: r.width, height: r.height}; });
  await still(p, [await rectOf(p, '#vizbox table'), lg], 'card-states', 12, true);
  // (c) the export receipt: the Power BI card on the Power BI · Tableau tab, its item list shortened so the download fits
  await p.evaluate(() => { document.querySelector('#tabs [data-tab="trip"]').click(); });
  await p.waitForTimeout(1200);
  await p.addStyleTag({content: '.trip .items{max-height:none !important}.trip .items > div:nth-child(n+3){display:none}'});
  await p.evaluate(() => { const c = [...document.querySelectorAll('.tcard')].find(e => /Power BI/.test(e.querySelector('h3') && e.querySelector('h3').textContent)); c.id = '__pbi'; c.scrollIntoView({block: 'center'}); });
  await p.waitForTimeout(500);
  await still(p, [await rectOf(p, '#__pbi')], 'card-export', 10);
  if (errs.length) console.log('page errors', errs);
  await browser.close();
}

// the social card: og_card.html (the landing page's palette, its headline, and a crop of the poster) at 1200x630
async function og(){
  const browser = await chromium.launch();
  const page = await (await browser.newContext({viewport: {width: 1200, height: 630}, deviceScaleFactor: 1})).newPage();
  await page.goto('file://' + path.join(__dirname, 'og_card.html')); await page.waitForTimeout(500);
  const out = path.join(IMG, 'og-card.png'); await page.screenshot({path: out});
  console.log(out, Math.round(fs.statSync(out).size / 1024) + ' KB');
  await browser.close();
}

module.exports = {openStudio, POINTER};
if (require.main === module){
  const what = process.argv[2] || 'all';
  (async () => {
    if (what === 'clip' || what === 'all'){ await clip(); await poster(); }
    if (what === 'poster') await poster();
    if (what === 'cards' || what === 'all') await cards();
    if (what === 'og' || what === 'all') await og();
  })();
}
