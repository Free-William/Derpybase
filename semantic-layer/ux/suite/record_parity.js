// Record the parity script, the same human-paced run in both looks (Desk, Arcade): node record_parity.js OUTDIR
// World health, drag fields, Ctrl-click and Keep only, the ranked menu, a calculated field, a hierarchy and a drill, a quick filter and a
// Top N in each region (through the new one-click filter icon), percent of the total, a three-sheet dashboard with a filter action,
// Present, and Save as PowerPoint. Each click is a visible pointer glide, then locator.click (mouse.down/up on cards is not reliable).
// OUTDIR gets parity-desk.webm and parity-arcade.webm; the mp4s and the side-by-side are made with ffmpeg (see the end of this file).
// DRY=1 runs fast with no video and prints each step (for fixing selectors); SHOTS=dir keeps a still after every step.
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), cp = require('child_process');
const BASE = 'file://' + path.resolve(__dirname);
const OUT = process.argv[2] || '/tmp/suite-clips', DRY = !!process.env.DRY, SHOTS = process.env.SHOTS;
const CURSOR = `(() => { const c = document.createElement('div'); c.id='fakecursor'; c.style.cssText='position:fixed;z-index:9999;width:18px;height:18px;margin:-3px 0 0 -3px;pointer-events:none;border-radius:50%;background:rgba(255,255,255,.9);border:2px solid #111;box-shadow:0 0 0 3px rgba(0,0,0,.15);transition:transform .08s'; document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(c)); addEventListener('pointermove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; }, true); addEventListener('pointerdown', () => c.style.transform='scale(.7)', true); addEventListener('pointerup', () => c.style.transform='', true); })()`;
const K = DRY ? 0.15 : +(process.env.PACE || 0.6);   // pace: waits are scaled down in a dry run
const wait = (p, ms) => p.waitForTimeout(Math.max(30, Math.round(ms * K)));
async function glide(p, sel, o = {}) { await p.locator(sel).first().scrollIntoViewIfNeeded().catch(() => { throw new Error('not found: ' + sel); }); const b = await p.locator(sel).first().boundingBox(); if (!b) throw new Error('no box: ' + sel); await p.mouse.move(b.x + b.width / 2 + (o.dx || 0), b.y + b.height / 2 + (o.dy || 0), { steps: DRY ? 4 : 16 }); await wait(p, o.wait || 220); return b; }
async function tap(p, sel, o) { await glide(p, sel, o); await p.locator(sel).first().click({ force: true }); }
async function dragTo(p, from, to) { await glide(p, from); await p.mouse.down(); await wait(p, 100); const b = await p.locator(to).first().boundingBox(); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: DRY ? 6 : 26 }); await wait(p, 300); await p.mouse.up(); await wait(p, 700); }
async function rclick(p, sel, o) { const b = await glide(p, sel, o); await p.mouse.click(b.x + b.width / 2 + ((o || {}).dx || 0), b.y + b.height / 2 + ((o || {}).dy || 0), { button: 'right' }); await wait(p, 700); }
async function type(p, text, delay = 55) { await p.keyboard.type(text, { delay: DRY ? 0 : delay }); }
async function menu(p, group, item) { await p.mouse.move(400, 3, { steps: DRY ? 3 : 10 }); await wait(p, 300); await tap(p, `.mgroup:has(> .mbtn:text-is("${group}")) > .mbtn`); await wait(p, 400); await tap(p, `.mgroup.open .mitem:has-text("${item}")`); await wait(p, 600); }
async function pickMenu(p, text, group) {   // an item of the ranked menu; folded items open with More (Desk) or their group's ring (Arcade, group names the ring to open)
  const item = () => p.locator('.ctx .citem', { hasText: text }).first();
  if (!(await item().isVisible()) && (await p.locator('.ctx .cmore').count())) { await tap(p, '.ctx .cmore', { wait: 300 }); await wait(p, 700); }
  if (!(await item().isVisible()) && group && (await p.locator('.ctx .cgroupb', { hasText: group }).count())) { await tap(p, `.ctx .cgroupb:has-text("${group}")`, { wait: 300 }); await wait(p, 700); }
  const n = await p.locator('.ctx .cgroupb').count();
  for (let i = 0; i < n && !(await item().isVisible()); i++) {   // not where we thought: look through the rings
    if (await p.locator('.ctx .cback').count()) { await tap(p, '.ctx .cback', { wait: 200 }); await wait(p, 500); }
    await tap(p, `.ctx .cgroupb >> nth=${i}`, { wait: 300 }); await wait(p, 700);
  }
  const sel = `.ctx .citem:has-text("${text}")`, h = p.locator(sel).first(); await h.scrollIntoViewIfNeeded();
  const pt = await h.evaluate(el => {   // a point on the item that is not covered by a neighbour (the ring's items overlap): nearest the centre
    const r = el.getBoundingClientRect(); let best = null;
    for (let i = 1; i < 12; i++) for (let j = 1; j < 6; j++) { const x = r.left + r.width * i / 12, y = r.top + r.height * j / 6, t = document.elementFromPoint(x, y); if (t && (t === el || el.contains(t))) { const d = Math.hypot(x - (r.left + r.width / 2), y - (r.top + r.height / 2)); if (!best || d < best.d) best = { x, y, d }; } }
    return best; });
  if (!pt) throw new Error('item covered: ' + text);
  await p.mouse.move(pt.x, pt.y, { steps: DRY ? 4 : 16 }); await wait(p, 300); await p.mouse.click(pt.x, pt.y); await wait(p, 900);
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(); const bad = [];
  for (const look of ['desk', 'arcade']) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 760 }, acceptDownloads: true, ...(DRY ? {} : { recordVideo: { dir: OUT, size: { width: 1280, height: 760 } } }) });
    await ctx.addInitScript(CURSOR); await ctx.addInitScript(`if (!sessionStorage.getItem('seeded')) { localStorage.clear(); localStorage.setItem('suite.look','${look}'); localStorage.setItem('suite.pin','1'); sessionStorage.setItem('seeded','1'); }`);
    const p = await ctx.newPage(); p.setDefaultTimeout(DRY ? 4000 : 15000); p.on('pageerror', e => bad.push(look + ' page error: ' + e.message));
    let n = 0;
    const step = async (name, fn) => { const t = Date.now(); try { await fn(); } catch (e) { bad.push(look + ' step ' + name + ': ' + String(e.message).split('\n').slice(0, 2).join(' ')); console.log('FAILED', look, name, String(e.message).split('\n').slice(0, 2).join(' ')); } if (SHOTS) await p.screenshot({ path: path.join(SHOTS, `${look}-${String(++n).padStart(2, '0')}-${name}.png`) }); if (DRY) console.log(look, name, Date.now() - t, 'ms'); };
    await p.goto(BASE + `/suite.html?ds=school&viz=line&look=${look}`); await p.mouse.move(640, 420); await wait(p, 1800);

    await step('world', async () => { await p.keyboard.press('d'); await wait(p, 1200); await tap(p, '.dscard:has-text("World health")', { wait: 500 }); await wait(p, 1800); });   // pick World health
    await step('drag', async () => { await dragTo(p, '.chip[data-field="child_deaths_per_1000"]', '.shelf[data-slot="y"]'); await wait(p, 500); await dragTo(p, '.chip[data-field="babies_per_woman"]', '.shelf[data-slot="x"]'); await wait(p, 900); });   // fields to shelves
    await step('select', async () => {   // Ctrl-click three marks, then the same menu a lasso gives, Keep only
      for (const i of [3, 7, 12]) { const m = await glide(p, `#view circle.mk >> nth=${i}`, { wait: 350 }); await p.keyboard.down('Control'); await p.mouse.click(m.x + m.width / 2, m.y + m.height / 2); await p.keyboard.up('Control'); await wait(p, 300); }
      await rclick(p, '#view circle.mk >> nth=7'); await wait(p, 1200); await pickMenu(p, 'Keep only'); await wait(p, 1500);
      await p.keyboard.press('Control+z'); await wait(p, 1200); });
    await step('ranked', async () => { await rclick(p, '#view circle.mk >> nth=5'); await wait(p, 2200); await p.keyboard.press('Escape'); await wait(p, 600); });   // right-click: the ranked menu
    await step('calc', async () => {   // an aggregate calculated field, from the one-press strip
      await tap(p, '#qbar [data-b=newcalc]', { wait: 500 }); await wait(p, 800);
      const nm = p.locator('.scalc input.dinput').first(); await glide(p, '.scalc input.dinput'); await nm.fill(''); await type(p, 'Weighted income');
      await glide(p, '.scalc textarea.sfx'); await p.locator('.scalc textarea.sfx').click(); await type(p, 'SUM([gdp_per_person] * [population]) / SUM([population])', 40); await wait(p, 1800);   // live preview
      await tap(p, '.scalc button:has-text("Save and put it")', { wait: 500 }); await wait(p, 2200); });   // it lands on the view
    await step('hier', async () => {   // a hierarchy built from two dimensions, then drilled
      await tap(p, '#tabs button[data-t="fields"]'); await wait(p, 600); await tap(p, '.modeb'); await wait(p, 900);   // Edit: the fields' own menus
      await rclick(p, '.chip[data-field="country"]'); await pickMenu(p, 'Take Country out', 'More'); await wait(p, 900);   // the ready-made Geography goes, so Region is free
      await rclick(p, '.chip[data-field="region"]'); await pickMenu(p, 'Start a hierarchy with Region', 'Create'); await wait(p, 700);
      await tap(p, '.dcard label:has-text("Income band") input'); await wait(p, 700); await tap(p, '.dcard button:has-text("Save")'); await wait(p, 1300);
      await tap(p, '.modeb'); await wait(p, 900);   // back to Using
      await tap(p, '#qbar .qv[data-viz="bar"]'); await wait(p, 1300);
      const m = await glide(p, '#view rect.mk >> nth=1', { wait: 600 }); await p.mouse.dblclick(m.x + m.width / 2, m.y + m.height / 2); await wait(p, 900);   // double-click a bar: one level down, into income bands
      if (await p.locator('.ctx').count()) await pickMenu(p, 'Drill down', 'Explore');   // Arcade's ring opened on the first click: take its Drill down
      await wait(p, 1800); });
    await step('qf', async () => {   // a quick filter beside the view, a Top N inside each region from the chip's filter icon
      await tap(p, '#tabs button[data-t="fields"]'); await wait(p, 600); await rclick(p, '.chip[data-field="region"]'); await pickMenu(p, 'Quick filter: Region as a list', 'Quick filter'); await wait(p, 1600);
      await tap(p, '.chip[data-field="country"] .chipfilt'); await wait(p, 900);
      await tap(p, '#fdlg .dtab:has-text("Top")'); await wait(p, 700);
      const nn = p.locator('#fdlg input[type=number]').first(); await glide(p, '#fdlg input[type=number]'); await nn.fill('3'); await wait(p, 400);
      await p.locator('#fdlg .tper').selectOption('region'); await wait(p, 1200); await tap(p, '#fdlg button:has-text("OK")'); await wait(p, 1800); });
    await step('pct', async () => { await rclick(p, '#view rect.mk >> nth=1'); await pickMenu(p, 'ercent of the total'); await wait(p, 2000); });   // table calculation
    await step('dash', async () => {   // three sheets, a mark filters the others
      await tap(p, '#sheettabs .plus'); await wait(p, 1500); await tap(p, '#qbar .qv[data-viz="line"]'); await wait(p, 1400);
      await tap(p, '#sheettabs .plus'); await wait(p, 1500); await tap(p, '#qbar .qv[data-viz="bubble"]'); await wait(p, 1400);
      await tap(p, '#sheettabs .stab >> nth=0'); await wait(p, 1200);
      const m = await glide(p, '#view rect.mk >> nth=0', { wait: 600 }); await p.mouse.click(m.x + m.width / 2, m.y + m.height / 2); await wait(p, 2400); });
    await step('present', async () => { await menu(p, 'View', 'Present'); await wait(p, 2600); await p.keyboard.press('ArrowRight'); await wait(p, 1600); await p.keyboard.press('Escape'); await wait(p, 900); });
    await step('pptx', async () => { await menu(p, 'File', 'PowerPoint'); await wait(p, 2800); });   // the toast says it was saved
    await wait(p, 600);
    if (!DRY) { const v = p.video(); await ctx.close(); fs.renameSync(await v.path(), path.join(OUT, 'parity-' + look + '.webm')); } else await ctx.close();
  }
  await b.close(); console.log(bad.length ? bad.join('\n') : 'script ran clean');
  process.exit(bad.length && DRY ? 1 : 0);
})();
