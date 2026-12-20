/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. Hardware evidence: node test_mark_contact.js --hardware contact.png */
'use strict';
const { chromium } = require('playwright'), assert = require('node:assert/strict'), path = require('node:path');
const hardware = process.argv[2] === '--hardware';
(async () => {
  const b = await chromium.launch(hardware ? { channel: 'chrome', headless: false, args: [] } : { args: [] });
  try {
    const p = await b.newPage({ viewport: { width: 660, height: 225 }, deviceScaleFactor: 1 });
    await p.setContent(`<style>body{display:flex;gap:10px;margin:10px;font:16px sans-serif}
      section{padding:10px}svg{display:block}text{fill:currentColor}</style>` +
      ['desk', 'arcade'].map((look, i) => `<section style="background:${i ? '#0d0f1e;color:#eef0ff' : '#f6f5f1;color:#1d2330'}">
      ${look} · Focus / Hover / Press
      <svg id="${look}" width="295" height="165" viewBox="0 0 295 165">
      ${[0,1,2].map(j => `<rect tabindex="0" class="mk grow" x="${25+95*j}" y="35" width="54" height="110" fill="${i ? '#38e1c4' : '#2b5bd7'}"/>`).join('')}
      <text x="20" y="30">Same value across all three</text></svg></section>`).join(''));
    for (const file of ['engines_data.js','engines.js']) await p.addScriptTag({ path: path.join(__dirname, file) });
    const gpu = await p.evaluate(async () => {
      const E = DERPY_ENGINES;
      await E.ready;
      for (const svg of document.querySelectorAll('svg')) {
        if (!E.marks(svg, {look:svg.id, pin:true}).ok) throw Error('WebGL2 required');
      }
      return [E.gpuName, E.caps.software_gl];
    });
    console.log(gpu);
    if (hardware) assert.ok(gpu[0] && gpu[1] === false && !/swiftshader|llvmpipe|software|warp/i.test(gpu[0]));
    for (const look of ['desk','arcade']) {
      const result = await p.evaluate(look => {
        const svg = document.getElementById(look), s = svg.__derpyGpuMarks;
        const [a,b,c] = svg.querySelectorAll('rect'), box = c.getBoundingClientRect();
        const fire = (el,type,id=1) => el.dispatchEvent(new PointerEvent(type, {
          bubbles:true, pointerId:id, isPrimary:true, clientX:box.left+10, clientY:box.top+12
        }));
        a.focus(); fire(b,'pointerover'); fire(b,'pointerout');
        const focus = s.focused === a && !s.hovered;
        const alpha = () => {
          const data = s.ctx.getImageData(196, 35, 95, 125).data;
          let sum = 0;
          for (let i=3; i<data.length; i+=4) sum += data[i];
          return sum;
        };
        const idle = alpha();
        fire(c,'pointerdown'); fire(c,'pointercancel',2);
        const dimmed = alpha() < idle;
        const held = s.pressed?.el === c && !s.ripples.length;
        fire(c,'pointercancel');
        const cancel = !s.pressed && !s.ripples.length;
        fire(c,'pointerdown'); fire(c,'pointerup');
        const release = !s.pressed && s.ripples.length === 1 && Math.abs(s.ripples[0].cy - 47) < 1;
        document.body.dataset.calm = '1'; s.syncMode();
        const quiet = !s.animating && !s.ripples.length && !s.vel;
        document.body.dataset.calm = '0'; s.syncMode();
        return {focus,held,dimmed,cancel,release,quiet};
      },look);
      console.log(look,result);
      assert.ok(Object.values(result).every(Boolean));
    }
    await p.emulateMedia({ reducedMotion:'reduce' });
    await p.waitForFunction(() => [...document.querySelectorAll('svg')].every(s => !s.__derpyGpuMarks.animating));
    await p.emulateMedia({ reducedMotion:'no-preference' });
    // Stage the same three states in both palettes for a direct comparison.
    await p.evaluate(() => {
      for (const svg of document.querySelectorAll('svg')) {
        const [a,b,c] = svg.querySelectorAll('rect');
        a.dispatchEvent(new FocusEvent('focusin',{bubbles:true}));
        b.dispatchEvent(new PointerEvent('pointerover',{bubbles:true}));
        c.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,isPrimary:true}));
      }
    });
    await p.waitForTimeout(420);
    if (hardware) await p.screenshot({path:process.argv[3]});
  } finally { await b.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
