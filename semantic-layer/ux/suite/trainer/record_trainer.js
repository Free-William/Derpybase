// Record the same human-paced coach script twice, once per pairing of styles (rows/styles.csv):
//   bubble + ghost cursor (cinema), and edge tab + filmstrip (film).      node record_trainer.js OUTDIR
// The person's own pointer is a plain dot; the coach's ghost is the arrow. CHROME=/path/to/chrome to use that browser.
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const BASE = 'file://' + path.resolve(__dirname, '..');
const OUT = process.argv[2] || '/tmp/trainer-clips';
const DOT = `(() => { addEventListener('DOMContentLoaded', () => { const c = document.createElement('div'); c.id = 'persondot'; c.style.cssText = 'position:fixed;z-index:9999;width:16px;height:16px;margin:-8px 0 0 -8px;pointer-events:none;border-radius:50%;background:rgba(20,20,30,.55);border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.4);transition:transform .08s'; document.body.appendChild(c); addEventListener('pointermove', e => { if (e.pointerId === 77) return; c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true); addEventListener('pointerdown', e => { if (e.pointerId !== 77) c.style.transform = 'scale(.7)'; }, true); addEventListener('pointerup', () => { c.style.transform = ''; }, true); }); })()`;
async function glide(p, sel) { const b = await p.locator(sel).first().boundingBox(); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 16 }); await p.waitForTimeout(250); return b; }
async function tap(p, sel) { await glide(p, sel); await p.locator(sel).first().click(); }
async function dragTo(p, from, to) { await glide(p, from); await p.mouse.down(); await p.waitForTimeout(150); const b = await p.locator(to).first().boundingBox(); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 24 }); await p.waitForTimeout(200); await p.mouse.up(); }
const idle = p => p.waitForFunction(() => !TRAINER.busy(), null, { timeout: 60000 });

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  for (const [coach, replay] of [['bubble', 'cinema'], ['edge', 'film']]) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 760 }, recordVideo: { dir: OUT, size: { width: 1280, height: 760 } } });
    await ctx.addInitScript(DOT); await ctx.addInitScript(`localStorage.setItem('suite.pin','1')`);
    const p = await ctx.newPage();
    await p.goto(BASE + `/suite.html?ds=school&viz=line&look=desk&coach=${coach}&replay=${replay}`); await p.mouse.move(640, 420); await p.waitForTimeout(1500);
    await tap(p, '#coach .tr-orb'); await p.waitForTimeout(900);                                       // the coach opens from its resting place
    await glide(p, '#coach .tr-form input'); await p.keyboard.type('bars of attendance by school, only middle', { delay: 45 }); await p.waitForTimeout(300);
    await p.keyboard.press('Enter'); await idle(p); await p.waitForTimeout(1400);                       // fast-forward: it works with the real controls
    await tap(p, '#coach .tr-tabs button[data-c="steps"]'); await p.waitForTimeout(1200);               // every step it took
    await tap(p, '#coach .tr-transport button[title="Before the first step"]'); await p.waitForTimeout(1200);   // rewind
    await tap(p, '#coach .tr-transport button[title^="Replay from here"]'); await idle(p); await p.waitForTimeout(1200);   // watch it at a pace you can follow
    await tap(p, '#coach .tr-tabs button[data-c="code"]'); await p.waitForTimeout(2600);                // the same work as Derpish and rows
    await tap(p, '#coach .tr-tabs button[data-c="steps"]'); await p.waitForTimeout(400);
    await p.evaluate(() => TRAINER.teach(TRAINER.cur(), 2)); await p.waitForTimeout(1600);               // your turn on step 2
    await dragTo(p, '#pane-fields .chip[data-field="attendance_pct"]', '.shelf[data-slot="y"]'); await p.waitForTimeout(2200);
    await p.evaluate(() => TRAINER.stopTeach()); await p.mouse.move(600, 420, { steps: 10 }); await p.waitForTimeout(1500);
    const v = p.video(); await ctx.close(); fs.renameSync(await v.path(), path.join(OUT, `coach-${coach}-${replay}.webm`));
    console.log('recorded', coach, replay);
  }
  await b.close();
})();
