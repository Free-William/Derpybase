/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   How the light answers a person's hands, in both looks: node test_mark_input.js [--shot prefix]
   From the gpu-marks round 2 takes of Codex on DERPY (test_mark_input.js) and Codex on BEAST (test_mark_contact.js):
   focus survives a hover elsewhere, only the pointer that pressed can release, a cancelled press leaves nothing,
   the light returns where the press let go, the keyboard presses too, Calm and reduced motion move nothing and keep a
   still focus frame, and text stays clear. */
'use strict';
const { chromium } = require('playwright'), path = require('path');
const SHOT = (i => i > 0 ? process.argv[i + 1] : null)(process.argv.indexOf('--shot'));
let pass = 0, fail = 0;
/* FAIL_FAST=1 (the mutation runner): stop at the first failure, a caught mutant needs no more checks */
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (c) pass++; else { fail++; if (process.env.FAIL_FAST) process.exit(1); } };
(async () => {
  const b = await chromium.launch();
  try {
    const p = await b.newPage({ viewport: { width: 660, height: 225 }, deviceScaleFactor: 1 });
    await p.setContent(`<style>body{display:flex;gap:10px;margin:10px;font:16px sans-serif}section{padding:10px}svg{display:block}text{fill:currentColor}</style>` +
      ['desk', 'arcade'].map((look, i) => `<section style="background:${i ? '#0d0f1e;color:#eef0ff' : '#f6f5f1;color:#1d2330'}">${look}
      <svg id="${look}" width="295" height="165" viewBox="0 0 295 165">
      ${[0, 1, 2].map(j => `<rect tabindex="0" class="mk grow" x="${25 + 95 * j}" y="35" width="54" height="110" fill="${i ? '#38e1c4' : '#2b5bd7'}"/>`).join('')}
      <text x="20" y="30">Same value across all three</text></svg></section>`).join(''));
    /* watch the shared WebGL context's draw calls (kind of mark, blend) from the start, before the light compiles */
    await p.evaluate(() => {
      const P = WebGL2RenderingContext.prototype, st = window.__glWatch = { kind: -1, eq: P.FUNC_ADD, log: [] }, keep = {};
      for (const n of ['getUniformLocation', 'uniform1i', 'blendEquation', 'drawArrays']) keep[n] = P[n];
      P.getUniformLocation = function (pr, name) { const l = keep.getUniformLocation.call(this, pr, name); if (name === 'u_kind') st.loc = l; return l; };
      P.uniform1i = function (l, v) { if (l === st.loc) st.kind = v; return keep.uniform1i.call(this, l, v); };
      P.blendEquation = function (e) { st.eq = e; return keep.blendEquation.call(this, e); };
      P.drawArrays = function (...a) { if (st.log.length < 5000) st.log.push([st.kind, st.eq]); return keep.drawArrays.apply(this, a); };
    });
    for (const f of ['engines_data.js', 'engines.js']) await p.addScriptTag({ path: path.join(__dirname, f) });
    const gpu = await p.evaluate(async () => {
      const E = DERPY_ENGINES; await E.ready;
      for (const svg of document.querySelectorAll('svg')) { const r = E.marks(svg, { look: svg.id, pin: true }); if (!r.ok) return 'no light: ' + r.reason; }
      return E.gpuName + (E.caps.software_gl ? ' (software)' : '');
    });
    ok(!/^no light/.test(gpu), 'both looks lit (' + gpu + ')');
    for (const look of ['desk', 'arcade']) {
      const r = await p.evaluate(async look => {
        const svg = document.getElementById(look), s = svg.__derpyGpuMarks, [a, bb, c] = svg.querySelectorAll('rect');
        const box = c.getBoundingClientRect(), sv = svg.getBoundingClientRect();
        const at = (el, type, id = 1, dx = 10, dy = 12) => el.dispatchEvent(new PointerEvent(type, { bubbles: true, pointerId: id, isPrimary: id === 1, clientX: box.left + dx, clientY: box.top + dy }));
        const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        const alpha = (x, y, w, h) => { const d = s.ctx.getImageData(x, y, w, h).data; let t = 0; for (let i = 3; i < d.length; i += 4) t += d[i]; return t; };
        const out = {};
        a.focus(); at(bb, 'pointerover'); at(bb, 'pointerout');
        out.focusKept = s.focused === a && !s.hovered;
        at(c, 'pointerover'); const idle = alpha(196, 30, 95, 130);
        at(c, 'pointerdown'); out.pressNoRing = s.pressed === c && !s.ripples.length;
        await frame(); await new Promise(r => setTimeout(r, 120)); out.pressShows = alpha(196, 30, 95, 130) !== idle;
        at(c, 'pointerup', 2); out.foreignIgnored = s.pressed === c;
        at(c, 'pointercancel'); out.cancelQuiet = !s.pressed && !s.ripples.length;
        at(c, 'pointerdown', 1, 10, 12); at(c, 'pointerup', 1, 30, 90);
        const rp = s.ripples[0], vb = svg.viewBox.baseVal, sc = sv.width / vb.width;
        out.releaseHere = !s.pressed && s.ripples.length >= 1 && Math.abs(rp.cx - (box.left - sv.left + 30) / sc) < 1 && Math.abs(rp.cy - (box.top - sv.top + 90) / sc) < 1;
        await new Promise(r => setTimeout(r, 700));
        c.focus(); c.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); out.keyPress = s.pressed === c;
        c.dispatchEvent(new KeyboardEvent('keyup', { key: 'Enter', bubbles: true })); out.keyRelease = !s.pressed && s.ripples.length >= 1;
        document.body.dataset.calm = '1'; s.syncMode();
        c.blur(); at(c, 'pointerout'); await frame();
        const resting = alpha(196, 30, 95, 130);
        at(c, 'pointerdown'); await frame();
        out.calmPress = !s.animating && alpha(196, 30, 95, 130) !== resting;
        at(c, 'pointerup'); await frame();
        out.calmRestored = alpha(196, 30, 95, 130) === resting;
        c.focus();
        out.calmStill = !s.animating && !s.ripples.length && !s.vel;
        at(bb, 'pointerover'); await frame(); const ci = s.inspect(); at(bb, 'pointerout');
        out.calmHoverSnaps = ci.maxHover === 1;   /* under Calm a hover is shown at once, never sprung */
        await frame();
        out.calmFocusFrame = alpha(196, 20, 99, 140) > 0;
        document.body.dataset.calm = '0'; s.syncMode(); at(c, 'pointerout');
        a.focus(); at(bb, 'pointerover');
        const t = svg.querySelector('text').getBoundingClientRect(), cr = s.cv.getBoundingClientRect(), k = s.cv.width / cr.width;
        out.textClear = s.ctx.getImageData(Math.round((t.left - cr.left) * k), Math.round((t.top - cr.top) * k), Math.round(t.width * k), Math.round(t.height * k)).data.every((v, i) => i % 4 !== 3 || v === 0);
        at(bb, 'pointerout');
        return out;
      }, look);
      for (const [k, v] of Object.entries(r)) ok(v, `${look}: ${k}`);
    }
    if (SHOT) {
      await p.evaluate(() => { for (const svg of document.querySelectorAll('svg')) { const [a, b, c] = svg.querySelectorAll('rect'); a.focus(); b.dispatchEvent(new PointerEvent('pointerover', { bubbles: true })); c.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, isPrimary: true, pointerId: 1 })); } });
      await p.waitForTimeout(420); await p.screenshot({ path: SHOT + '-states.png' });
      await p.evaluate(() => { for (const svg of document.querySelectorAll('svg')) { const c = svg.querySelectorAll('rect')[2]; c.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 1 })); } });
    }
    const blends = await p.evaluate(async () => {
      /* every draw call's blend: line and area light take the brighter of two overlapping pieces (MAX), so a joint is
         never a hot spot; every other mark adds light as usual */
      const P = WebGL2RenderingContext.prototype, st = window.__glWatch;
      const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
      svg.setAttribute('width', 240); svg.setAttribute('height', 140); svg.setAttribute('viewBox', '0 0 240 140');
      svg.innerHTML = '<path class="mk draw" d="M10 120L60 40L110 100L160 30L230 90" fill="none" stroke="#2b5bd7" stroke-width="3"/><rect class="mk grow" x="20" y="60" width="30" height="70" fill="#c2410c"/>';
      const box = document.createElement('div'); box.style.cssText = 'position:fixed;left:0;top:0;background:#f6f5f1;z-index:9'; box.appendChild(svg); document.body.appendChild(box);
      try {
        st.log.length = 0;
        const r = DERPY_ENGINES.marks(svg, { look: 'desk', pin: true }); if (!r.ok) return { why: r.reason };
        await new Promise(res => requestAnimationFrame(() => requestAnimationFrame(res)));
        const L = st.log.filter(x => x[0] === 1), B = st.log.filter(x => x[0] === 0);
        return { lines: L.length, linesMax: L.every(x => x[1] === P.MAX), bars: B.length, barsAdd: B.every(x => x[1] === P.FUNC_ADD), seenKind: st.loc !== undefined };
      } finally { DERPY_ENGINES.marks.detach(svg); box.remove(); }
    });
    ok(blends.lines > 0 && blends.linesMax && blends.bars > 0 && blends.barsAdd, `line light blends by MAX (no hot joints), bar light adds (${JSON.stringify(blends)})`);
    const knock = await p.evaluate(async () => {
      /* a small dot the SVG draws on top of a big bubble must not sit under the big one's light (the contrast test found it) */
      const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
      svg.setAttribute('width', 200); svg.setAttribute('height', 160); svg.setAttribute('viewBox', '0 0 200 160');
      svg.innerHTML = '<circle class="mk pop" cx="100" cy="80" r="60" fill="#2b5bd7"/><circle class="mk pop" cx="81" cy="60" r="5" fill="#c2410c"/>';
      const box = document.createElement('div'); box.style.cssText = 'position:fixed;left:0;top:0;background:#f6f5f1;z-index:9'; box.appendChild(svg); document.body.appendChild(box);
      const r = DERPY_ENGINES.marks(svg, { look: 'desk', pin: true }); if (!r.ok) return { why: r.reason };
      await new Promise(res => requestAnimationFrame(() => requestAnimationFrame(res)));
      const s = svg.__derpyGpuMarks, cr = s.cv.getBoundingClientRect(), k = s.cv.width / cr.width, sb = svg.getBoundingClientRect();
      const at = (x, y) => s.ctx.getImageData(Math.round((sb.left + x - cr.left) * k), Math.round((sb.top + y - cr.top) * k), 1, 1).data[3];
      let lit = 0; { const d = s.ctx.getImageData(0, 0, s.cv.width, s.cv.height).data; for (let i = 3; i < d.length; i += 4) if (d[i] > 8) lit++; }
      const out = { small: at(81, 60), big: at(84, 63), lit, w: s.cv.width, items: s.items ? s.items.length : -1, mode: svg.dataset.gpuMarks }; DERPY_ENGINES.marks.detach(svg); box.remove(); return out;
    });
    ok(knock.big > 0 && knock.small < 40, `a dot on top of a bubble is clear of the bubble's light (alpha ${knock.small} on the dot, ${knock.big} on the bubble; ${JSON.stringify(knock)})`);
    const glaze = await p.evaluate(() => {
      const E = DERPY_ENGINES, mm = window.matchMedia, before = E.effect('arcade', 'area').glass_alpha;
      window.matchMedia = q => /reduced-transparency/.test(q) ? { matches: true, media: q, addEventListener() {}, removeEventListener() {} } : mm.call(window, q);
      const after = E.effect('arcade', 'area').glass_alpha; window.matchMedia = mm; return [before, after];
    });
    ok(glaze[0] > 0 && glaze[1] === 0, `reduced transparency: see-through glaze ${glaze[0]} becomes solid (${glaze[1]})`);
    await p.emulateMedia({ reducedMotion: 'reduce' });
    const rm = await p.evaluate(async () => {
      const out = [];
      for (const svg of document.querySelectorAll('svg')) {
        const s = svg.__derpyGpuMarks, c = svg.querySelectorAll('rect')[2];
        s.syncMode(); c.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerId: 1 })); c.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 1 }));
        out.push(!s.animating && !s.ripples.length && !s.vel);
      }
      return out;
    });
    ok(rm.every(Boolean), 'reduced motion: a press moves nothing in either look');
  } finally { await b.close(); }
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
