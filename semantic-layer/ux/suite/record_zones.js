// Record the screen-zones script twice (Will 12-28 + the 12-15 paired-demo rule): take A Desk with the colour band,
// take B Arcade with lens tabs. The same field is right-clicked in the object pane, in the semantic layer and on the view.
//   node record_zones.js OUTDIR   (webm per take; the README's ffmpeg line turns them into mp4/gif)
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const BASE = 'file://' + path.resolve(__dirname);
const OUT = process.argv[2] || '/tmp/zone-clips';
const CURSOR = `(() => { const c = document.createElement('div'); c.id='fakecursor'; c.style.cssText='position:fixed;z-index:9999;width:18px;height:18px;margin:-3px 0 0 -3px;pointer-events:none;border-radius:50%;background:rgba(255,255,255,.9);border:2px solid #111;box-shadow:0 0 0 3px rgba(0,0,0,.15);transition:transform .08s'; document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(c)); addEventListener('pointermove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; }, true); addEventListener('pointerdown', () => c.style.transform='scale(.7)', true); addEventListener('pointerup', () => c.style.transform='', true); })()`;

async function glide(p, sel, opts = {}) { const b = await p.locator(sel).first().boundingBox(); await p.mouse.move(b.x + b.width / 2 + (opts.dx || 0), b.y + b.height / 2 + (opts.dy || 0), { steps: 18 }); await p.waitForTimeout(opts.wait || 250); return b; }
async function menuAt(p, sel, hold) { await p.locator(sel).first().scrollIntoViewIfNeeded(); await p.waitForTimeout(300); await glide(p, sel); const b = await p.locator(sel).first().boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2, { button: 'right' }); await p.waitForTimeout(hold || 2600); await p.keyboard.press('Escape'); await p.waitForTimeout(500); }

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch();
  for (const [look, cue] of [['desk', 'band'], ['arcade', 'lens']]) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 760 }, recordVideo: { dir: OUT, size: { width: 1280, height: 760 } } });
    await ctx.addInitScript(CURSOR); await ctx.addInitScript(`localStorage.setItem('suite.look','${look}');localStorage.setItem('suite.pin','0');localStorage.setItem('suite.zonecue','"${cue}"')`);
    const p = await ctx.newPage();
    await p.goto(BASE + `/suite.html?ds=school&viz=bar&look=${look}`); await p.mouse.move(640, 420); await p.waitForTimeout(1800);
    await menuAt(p, '#pane-fields .chip[data-field="school"]');          // object pane: put it to work
    await glide(p, '#tabs [data-t=source]'); await p.locator('#tabs [data-t=source]').click(); await p.waitForTimeout(700);
    await menuAt(p, '#pane-source tr[data-field="school"]');             // semantic layer: define it
    await menuAt(p, '#shelves .pill');                                   // shelves: how it sits on the view
    if (cue === 'lens') {                                                // take B: peek at a mark from every zone
      await glide(p, '#view .mk'); const m = await p.locator('#view .mk').first().boundingBox(); await p.mouse.click(m.x + m.width / 2, m.y + m.height / 2, { button: 'right' }); await p.waitForTimeout(1600);
      for (const z of ['semantic', 'shelves', 'objects', 'canvas']) { await glide(p, `.czt[data-zone="${z}"]`); await p.locator(`.czt[data-zone="${z}"]`).click(); await p.waitForTimeout(1500); }
      await p.keyboard.press('Escape'); await p.waitForTimeout(600);
    } else await menuAt(p, '#view .mk');                                // the view: ask of the marks
    await p.waitForTimeout(600); const v = p.video(); await ctx.close(); fs.renameSync(await v.path(), path.join(OUT, `zones-${look}-${cue}.webm`));
  }
  await b.close();
})();
