// Record the same human-paced script twice, once per look (Desk, Arcade): node record_pair.js OUTDIR
// With --narrow: record the same narrowing in both narrow-next hand-off takes (Take A Loot drop, Take B Mission brief):
//   node record_pair.js --narrow OUTDIR
if (process.argv.includes('--narrow')) {
  process.argv = process.argv.filter(a => a !== '--narrow');
  require('./record_narrow_pair.js');
  return;
}
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const BASE = 'file://' + path.resolve(__dirname);
const OUT = process.argv[2] || '/tmp/suite-clips';
const CURSOR = `(() => { const c = document.createElement('div'); c.id='fakecursor'; c.style.cssText='position:fixed;z-index:9999;width:18px;height:18px;margin:-3px 0 0 -3px;pointer-events:none;border-radius:50%;background:rgba(255,255,255,.9);border:2px solid #111;box-shadow:0 0 0 3px rgba(0,0,0,.15);transition:transform .08s'; document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(c)); addEventListener('pointermove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; }, true); addEventListener('pointerdown', () => c.style.transform='scale(.7)', true); addEventListener('pointerup', () => c.style.transform='', true); })()`;

async function glide(p, sel, opts = {}) { const b = await p.locator(sel).first().boundingBox(); await p.mouse.move(b.x + b.width / 2 + (opts.dx || 0), b.y + b.height / 2 + (opts.dy || 0), { steps: 18 }); await p.waitForTimeout(opts.wait || 250); return b; }
async function tap(p, sel, opts) { await glide(p, sel, opts); await p.locator(sel).first().click({ force: true }); }
async function dragTo(p, from, to) { await glide(p, from); await p.mouse.down(); await p.waitForTimeout(120); const b = await p.locator(to).first().boundingBox(); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 30 }); await p.waitForTimeout(350); await p.mouse.up(); await p.waitForTimeout(900); }

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  for (const look of ['desk', 'arcade']) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 760 }, recordVideo: { dir: OUT, size: { width: 1280, height: 760 } } });
    await ctx.addInitScript(CURSOR); await ctx.addInitScript(`localStorage.setItem('suite.look','${look}');localStorage.setItem('suite.pin','0')`);
    const p = await ctx.newPage();
    await p.goto(BASE + `/suite.html?ds=school&viz=line&look=${look}`); await p.mouse.move(640, 420); await p.waitForTimeout(2600);
    await p.mouse.move(640, 300, { steps: 10 }); await p.waitForTimeout(900);            // the menu hides itself
    await p.mouse.move(300, 2, { steps: 14 }); await p.waitForTimeout(700);               // top edge: it comes back
    await glide(p, '.mgroup:nth-of-type(1) .mbtn'); await p.locator('.mgroup:nth-of-type(1) .mbtn').click(); await p.waitForTimeout(900);
    await p.mouse.move(260, 60, { steps: 12 }); await p.waitForTimeout(500); await p.keyboard.press('d'); await p.waitForTimeout(1500);   // Choose a dataset (menu item's key)
    await tap(p, '.dscard:has-text("World health")', { wait: 600 }); await p.waitForTimeout(1500);
    await tap(p, '#play'); await p.waitForTimeout(look === 'desk' ? 9400 : 9400);  // sixty years
    await dragTo(p, '.chip[data-field="population"]', '.shelf[data-slot="y"]');           // swap a measure by drag
    await p.waitForTimeout(600);
    await dragTo(p, '.chip[data-field="life_expectancy"]', '.shelf[data-slot="y"]');
    const dot = await glide(p, '#view circle.mk >> nth=3', { wait: 700 }); await p.mouse.click(dot.x + dot.width / 2, dot.y + dot.height / 2); await p.waitForTimeout(1300);
    await tap(p, '.ctx .citem'); await p.waitForTimeout(1400);   // keep only that region
    await p.keyboard.press('Control+z'); await p.waitForTimeout(1000);
    await tap(p, '#tabs button[data-t="views"]'); await p.waitForTimeout(1200);
    await dragTo(p, '.vcard[data-viz="small"]', '#view'); await p.waitForTimeout(800);
    await tap(p, '#rail-toggle'); await p.waitForTimeout(1600);   // panel pops in, view gets the room
    await p.mouse.move(1260, 300, { steps: 14 }); await p.waitForTimeout(1400);         // hover the rail: it slides over
    await p.mouse.move(600, 400, { steps: 14 }); await p.waitForTimeout(800);
    await p.keyboard.press('d'); await p.waitForTimeout(1000);
    await tap(p, '.dscard:has-text("Tree of life")', { wait: 500 }); await p.waitForTimeout(2600);
    await p.keyboard.press('Control+0'); await p.waitForTimeout(1800);                   // the anchor: plain look
    await p.goto(BASE + '/gallery.html'); await p.waitForTimeout(800); await p.mouse.wheel(0, 500); await p.waitForTimeout(1800);
    const v = p.video(); await ctx.close(); fs.renameSync(await v.path(), path.join(OUT, 'suite-' + look + '.webm'));
  }
  await b.close();
})();
