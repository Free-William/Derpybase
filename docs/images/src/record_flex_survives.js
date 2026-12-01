// SPDX-License-Identifier: Apache-2.0
// Records docs/images/flex-motion-what-survives.gif: the 'See what survives' export panel (DRAFT).
// The page draws no cursor of its own here, so this script adds one, with a click ripple.
const { chromium } = require('playwright');
const fs = require('fs');
// Usage: node record_flex_survives.js path/to/studio.html  (studio.html from the Sankey export branch, PR 9)
// Then: ffmpeg -ss START -to END -i VIDEO -vf "fps=6,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" flex-motion-what-survives.gif
// START, END and VIDEO are written to vid/flex.json. Needs Playwright with Chromium, and ffmpeg.
const U = 'file://' + require('path').resolve(process.argv[2] || 'studio.html');
const W = 1280, H = 800;
const CURSOR = `(() => { const c = document.createElement('div'); c.id='fakecur';
 c.innerHTML='<svg width="22" height="26" viewBox="0 0 22 26"><path d="M2 2 L2 21 L7 16 L11 24 L14 23 L10 15 L17 15 Z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
 c.style.cssText='position:fixed;left:0;top:0;z-index:99999;pointer-events:none;transform:translate(-100px,-100px)';
 document.documentElement.appendChild(c);
 addEventListener('mousemove', e => { c.style.transform = 'translate('+(e.clientX-2)+'px,'+(e.clientY-2)+'px)'; }, true);
 addEventListener('mousedown', e => { const r=document.createElement('div'); r.style.cssText='position:fixed;z-index:99998;pointer-events:none;left:'+(e.clientX-14)+'px;top:'+(e.clientY-14)+'px;width:28px;height:28px;border-radius:50%;border:3px solid #4b3fd1;opacity:.9;transition:all .5s ease-out'; document.documentElement.appendChild(r); requestAnimationFrame(()=>{r.style.transform='scale(1.8)';r.style.opacity='0'}); setTimeout(()=>r.remove(),600); }, true);
})()`;
async function glide(p, sel, opt={}){ const el = await p.$(sel); const b = await el.boundingBox();
  await p.mouse.move(b.x + (opt.dx ?? b.width/2), b.y + b.height/2, {steps: opt.steps || 20}); return b; }
async function smoothScroll(p, sel, off){ await p.evaluate(([s,o]) => { const e=document.querySelector(s); e.style.scrollMarginTop=o+'px'; e.scrollIntoView({behavior:'instant', block:'start'}); }, [sel, off]); await p.waitForTimeout(1100); }
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({viewport:{width:W,height:H}, recordVideo:{dir:'vid', size:{width:W,height:H}}});
  const p = await ctx.newPage(); const t0 = Date.now(); const errs=[]; p.on('pageerror', e => errs.push(e.message));
  await p.goto(U); await p.waitForTimeout(800); await p.evaluate(CURSOR);
  await p.evaluate(() => switchTab('dash')); await p.mouse.move(W/2, H/2); await p.waitForTimeout(500);
  const start = (Date.now()-t0)/1000;
  await p.waitForTimeout(700);
  await glide(p, '#tabs button[data-tab="trip"]'); await p.waitForTimeout(250); await p.click('#tabs button[data-tab="trip"]');
  await p.waitForTimeout(1300);
  await smoothScroll(p, '#trip .surv', 70); await p.waitForTimeout(700);
  for (const k of ['powerbi','tableau']) {
    await glide(p, `#trip [data-surv="${k}"]`, {steps:16}); await p.waitForTimeout(200); await p.click(`#trip [data-surv="${k}"]`);
    await p.waitForTimeout(1800);
    await smoothScroll(p, '#trip .surv table', 60); await p.mouse.move(W*0.55, H*0.55, {steps:14}); await p.waitForTimeout(1500);
    await p.evaluate(() => document.querySelector('#trip .surv table tr:last-child').scrollIntoView({behavior:'instant', block:'end'})); await p.waitForTimeout(2600);
    await smoothScroll(p, '#trip .surv', 70); await p.waitForTimeout(500);
  }
  await glide(p, '#trip [data-surv="studio"]', {steps:16}); await p.waitForTimeout(200); await p.click('#trip [data-surv="studio"]');
  await p.waitForTimeout(2200);
  const end = (Date.now()-t0)/1000;
  const v = p.video(); await ctx.close(); const path = await v.path(); await b.close();
  fs.writeFileSync('vid/flex.json', JSON.stringify({path, start, end, errs})); console.log(start, end, errs);
})();
