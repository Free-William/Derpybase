// Record the same narrowing script twice, once per hand-off take (Take A: Loot drop, Take B: Mission brief):
//   node record_narrow_pair.js OUTDIR
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const BASE = 'file://' + path.resolve(__dirname);
const OUT = process.argv.slice(2).find(a => !a.startsWith('-')) || path.join(__dirname, 'clips-narrow');
const CURSOR = `(() => { const c = document.createElement('div'); c.id='fakecursor'; c.style.cssText='position:fixed;z-index:9999;width:18px;height:18px;margin:-3px 0 0 -3px;pointer-events:none;border-radius:50%;background:rgba(255,255,255,.9);border:2px solid #111;box-shadow:0 0 0 3px rgba(0,0,0,.15);transition:transform .08s'; document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(c)); addEventListener('pointermove', e => { c.style.left=e.clientX+'px'; c.style.top=e.clientY+'px'; }, true); addEventListener('pointerdown', () => c.style.transform='scale(.7)', true); addEventListener('pointerup', () => c.style.transform='', true); })()`;

async function glide(p, sel, opts = {}) {
  const b = await p.locator(sel).first().boundingBox();
  if (!b) return null;
  await p.mouse.move(b.x + b.width / 2 + (opts.dx || 0), b.y + b.height / 2 + (opts.dy || 0), { steps: 16 });
  await p.waitForTimeout(opts.wait || 280);
  return b;
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const recordVideo = !process.argv.includes('--no-video');
  for (const take of ['A', 'B']) {
    const ctxOpts = { viewport: { width: 1280, height: 760 } };
    if (recordVideo) ctxOpts.recordVideo = { dir: OUT, size: { width: 1280, height: 760 } };
    const ctx = await browser.newContext(ctxOpts);
    await ctx.addInitScript(CURSOR);
    await ctx.addInitScript(`localStorage.setItem('suite.look','desk');localStorage.setItem('suite.pin','1');localStorage.setItem('suite.narrow.take','${take}')`);
    const p = await ctx.newPage();
    await p.goto(BASE + `/suite.html?ds=gb-students&viz=bar&enc=x=short_name;y=rows&look=desk&take=${take}`);
    await p.waitForTimeout(900);

    // Narrow to GBHS students via right-click -> Save GBHS as a key flag…
    const gbhsBox = await p.evaluate(() => {
      const n = Array.from(document.querySelectorAll('#view .mk')).find(m => m.__info && m.__info.filt && m.__info.filt[1] === 'GBHS');
      if (!n) return null;
      const r = n.getBoundingClientRect();
      return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
    });
    if (gbhsBox) {
      await p.mouse.move(gbhsBox.x, gbhsBox.y, { steps: 18 });
      await p.waitForTimeout(450);
      await p.mouse.click(gbhsBox.x, gbhsBox.y, { button: 'right' });
      await p.waitForTimeout(700);
      const saveBtn = p.locator('.ctx .citem', { hasText: 'Save GBHS as a key flag' }).first();
      if (await saveBtn.count()) {
        await glide(p, '.ctx .citem:has-text("Save GBHS as a key flag")', { wait: 400 });
        await saveBtn.click();
        await p.waitForTimeout(550);
        await p.keyboard.press('Enter');
      } else {
        await p.evaluate(() => {
          const n = Array.from(document.querySelectorAll('#view .mk')).find(m => m.__info && m.__info.filt && m.__info.filt[1] === 'GBHS');
          SUITE_NARROW.saveFromMark(n.__info, 'GBHS students');
        });
      }
    }
    await p.waitForTimeout(1400);

    if (take === 'A') {
      await p.screenshot({ path: path.join(OUT, 'narrow-take-A-1-handoff.png') });
      // Hover & pick top loot-drop card, inspect Your layer, then open Your layer
      await glide(p, '#narrow-rail .nn-card >> nth=0', { wait: 650 });
      await p.locator('#narrow-rail .nn-card').first().click();
      await p.waitForTimeout(1100);
      await glide(p, '#narrow-rail .nn-layer-summary button', { wait: 500 });
      await p.locator('#narrow-rail .nn-layer-summary button').click();
      await p.waitForTimeout(1100);
      await p.screenshot({ path: path.join(OUT, 'narrow-take-A-2-layer.png') });
      await glide(p, '#narrow-rail .nn-rail-foot button.pri', { wait: 500 });
      await p.locator('#narrow-rail .nn-rail-foot button.pri').click();
      await p.waitForTimeout(1400);
      await p.screenshot({ path: path.join(OUT, 'narrow-take-A-3-scoped.png') });
    } else {
      // Mission brief: view flow lines on Briefing, switch to Next quests, pick a quest, switch to Your layer, open layer
      await p.waitForTimeout(900);
      await p.screenshot({ path: path.join(OUT, 'narrow-take-B-1-brief.png') });
      await glide(p, '#narrow-brief button[data-btab="quests"]', { wait: 450 });
      await p.locator('#narrow-brief button[data-btab="quests"]').click();
      await p.waitForTimeout(900);
      await p.screenshot({ path: path.join(OUT, 'narrow-take-B-2-quests.png') });
      await glide(p, '#narrow-brief .nn-card >> nth=0', { wait: 500 });
      await p.locator('#narrow-brief .nn-card').first().click();
      await p.waitForTimeout(1000);
      await glide(p, '#narrow-brief button[data-btab="layer"]', { wait: 450 });
      await p.locator('#narrow-brief button[data-btab="layer"]').click();
      await p.waitForTimeout(1000);
      await p.screenshot({ path: path.join(OUT, 'narrow-take-B-3-layer.png') });
      await glide(p, '#narrow-brief button.nn-btn.pri', { wait: 500 });
      await p.locator('#narrow-brief button.nn-btn.pri').click();
      await p.waitForTimeout(1400);
    }

    const v = recordVideo ? p.video() : null;
    await ctx.close();
    if (v) {
      const dest = path.join(OUT, 'narrow-take-' + take + '.webm');
      fs.renameSync(await v.path(), dest);
      console.log('Recorded:', dest, fs.statSync(dest).size, 'bytes');
    } else {
      console.log('Captured keyframes for Take', take, 'in', OUT);
    }
  }
  await browser.close();
})();
