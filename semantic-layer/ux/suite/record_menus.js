// Record today's interaction model the same way twice, once per look: node record_menus.js OUTDIR
// One list of behaviors, ranked; Everything; the menu as a chart; hover cards; Derpish; Edit mode with its own menus.
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const BASE = 'file://' + path.resolve(__dirname);
const OUT = process.argv[2] || '/tmp/suite-clips';
const CURSOR = `(() => { const c = document.createElement('div'); c.id='fakecursor'; c.style.cssText='position:fixed;z-index:9999;width:18px;height:18px;margin:-3px 0 0 -3px;pointer-events:none;border-radius:50%;background:rgba(255,255,255,.9);border:2px solid #111;box-shadow:0 0 0 3px rgba(0,0,0,.15);transition:transform .08s'; document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(c)); addEventListener('pointermove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; }, true); addEventListener('pointerdown', () => c.style.transform='scale(.7)', true); addEventListener('pointerup', () => c.style.transform='', true); })()`;
async function glide(p, sel, o = {}) { const b = await p.locator(sel).first().boundingBox(); await p.mouse.move(b.x + b.width / 2 + (o.dx || 0), b.y + b.height / 2 + (o.dy || 0), { steps: 18 }); await p.waitForTimeout(o.wait || 300); return b; }
async function tap(p, sel, o) { await glide(p, sel, o); await p.locator(sel).first().click({ force: true }); }
async function rclick(p, sel, o) { const b = await glide(p, sel, o); await p.mouse.click(b.x + b.width / 2 + ((o || {}).dx || 0), b.y + b.height / 2 + ((o || {}).dy || 0), { button: 'right' }); }

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  for (const look of ['desk', 'arcade']) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 760 }, recordVideo: { dir: OUT, size: { width: 1280, height: 760 } } });
    await ctx.addInitScript(CURSOR); await ctx.addInitScript(`if (!sessionStorage.getItem('seeded')) { localStorage.clear(); localStorage.setItem('suite.look','${look}'); localStorage.setItem('suite.pin','1'); sessionStorage.setItem('seeded','1'); }`);
    const p = await ctx.newPage();
    await p.goto(BASE + `/suite.html?ds=world&viz=bar&look=${look}`); await p.mouse.move(640, 420); await p.waitForTimeout(1800);
    await glide(p, '#pane-fields .chip.kind-measure', { wait: 1400 });                       // a field describes itself: little graph, nub, meaning
    await glide(p, '#view rect.mk >> nth=1', { wait: 2600 });                                 // hover card: rank, meaning, source, line over time, likely next
    await p.mouse.down(); await p.mouse.up(); await p.waitForTimeout(2600);                   // the ranked menu: likely options big, the rest folded
    await tap(p, look === 'arcade' ? '.ctx .cgroupb:has-text("More")' : '.ctx .cmore', { wait: 400 }); await p.waitForTimeout(1600);                 // ... the folded ones, and what does not apply here, greyed with why
    await tap(p, '.ctx .cfoot button:has-text("Everything")'); await p.waitForTimeout(2200);  // the flat menu everyone else shows
    await tap(p, '.ctx .cfoot button:has-text("As a chart")'); await p.waitForTimeout(2800);  // the same menu drawn by the chart engine
    await tap(p, '.ctx .cfoot button:has-text("Ranked")'); await p.waitForTimeout(1000);
    await tap(p, '.ctx .citem:has-text("Break")'); await p.waitForTimeout(1200);              // pick one
    await tap(p, '#tabs button[data-t="detail"]'); await p.waitForTimeout(3600);              // Pip says it in Derpish, asks the big one
    await p.mouse.move(640, 400, { steps: 10 }); await p.keyboard.press('Control+z'); await p.waitForTimeout(900);
    await p.keyboard.press('/'); await p.waitForTimeout(1400); await p.keyboard.type('trend', { delay: 90 }); await p.waitForTimeout(1400); await p.keyboard.press('Escape');   // the same list, typed
    await p.keyboard.press('e'); await p.waitForTimeout(1600);                                // Edit mode: its own menus
    await tap(p, '#tabs button[data-t="fields"]'); await p.waitForTimeout(500);
    await rclick(p, '#pane-fields .chip.kind-measure >> nth=1'); await p.waitForTimeout(2200);
    await tap(p, '.ctx .citem:has-text("Give")'); await p.waitForTimeout(900); await p.keyboard.press('p'); await p.waitForTimeout(1400);
    await p.keyboard.press('e'); await p.waitForTimeout(1000);
    await p.mouse.move(640, 420, { steps: 10 }); await p.keyboard.press('p'); await p.waitForTimeout(2200);   // back in Use: the key puts that field on the view
    await tap(p, '#tabs button[data-t="source"]'); await p.waitForTimeout(800); await p.mouse.wheel(0, 300); await glide(p, '#pane-source .conn svg', { wait: 2400 });   // how the fields connect, same engine
    const v = p.video(); await ctx.close(); fs.renameSync(await v.path(), path.join(OUT, 'menus-' + look + '.webm'));
  }
  await b.close();
})();
