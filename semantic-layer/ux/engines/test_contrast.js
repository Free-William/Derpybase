/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   Contrast as people see it, measured on the rendered page (GPU light included):
     node test_contrast.js [--report] [--real-gpu] [--headed] [--chrome=PATH] [--captures=DIR]
   suite/mark-lights.html, every chart, both looks, three ways: lit, plain SVG, forced colours.
   Text: 4.5:1 against what is behind it (its own halo when it has an opaque one, otherwise the darkest/lightest 5% of
   the pixels under it with the text hidden). Marks: 3:1 against the card (WCAG 1.4.11), by their fill or their edge.
   Internal boundaries (PR 709 Radeon contrast review): stacked-area adjacent bands >=3:1 on both sides of each seam,
   crossing flow ribbons >=3:1 on both sides of each crossing edge, and every flow ribbon survives visibly along its path.
   Contrast review by the ChatGPT family and Codex DERPY (Discussions/2026-12-20-c60-contrast-codex-derpy.md) and
   Codex BEAST (Discussions/2026-12-20-pr709-radeon-codex-beast.md) found the spots this guards: Arcade flow labels,
   forced-colour legend and axis, Arcade areas, crossing ribbons. */
'use strict';
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const UX = path.join(__dirname, '..'), REPORT = process.argv.includes('--report');
const hardware = process.argv.includes('--real-gpu');
const headed = process.argv.includes('--headed');
const chromePath = (process.argv.find(a => a.startsWith('--chrome=')) || '').slice(9) || process.env.PW_CHROME || '';
const captures = (process.argv.find(a => a.startsWith('--captures=')) || '').slice(11);
if (captures) fs.mkdirSync(captures, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.csv': 'text/csv', '.json': 'application/json', '.wasm': 'application/wasm' };
const server = require('http').createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]), f = u.startsWith('/engines/') ? path.join(__dirname, u.slice(9)) : path.join(UX, u);
  if (!f.startsWith(UX) && !f.startsWith(__dirname)) { r.writeHead(403); return r.end(); }
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(d); });
});
let pass = 0, fail = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (c) pass++; else fail++; };

/* Runs in the page: what is drawn, measured from a screenshot of it. */
const MEASURE = async ({ png, hidePng, mode }) => {
  const load = src => new Promise(res => { const im = new Image(); im.onload = () => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0); res(g.getImageData(0, 0, c.width, c.height)); }; im.src = 'data:image/png;base64,' + src; });
  const shot = await load(png), bare = await load(hidePng), k = devicePixelRatio;
  const px = (img, x, y) => { const ix = Math.max(0, Math.min(img.width - 1, Math.round(x * k))), iy = Math.max(0, Math.min(img.height - 1, Math.round(y * k))); const i = (iy * img.width + ix) * 4, d = img.data; return [d[i], d[i + 1], d[i + 2], d[i + 3]]; };
  const lin = c => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const L = c => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const cr = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const parse = s => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = '#000'; c.fillStyle = s; const v = c.fillStyle; if (v[0] === '#') return [1, 3, 5].map(i => parseInt(v.slice(i, i + 2), 16)).concat(1); const m = v.match(/[\d.]+/g).map(Number); return [m[0], m[1], m[2], m[3] == null ? 1 : m[3]]; };
  const over = (c, bg) => [0, 1, 2].map(i => c[i] * c[3] + bg[i] * (1 - c[3]));
  const q = (arr, f) => { const s = arr.slice().sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(s.length * f))]; };
  const medPx = arr => [0, 1, 2].map(ch => q(arr.map(p => p[ch]), 0.5)).concat(255);
  const segHit = (a, b, c, d) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], ex = d[0] - c[0], ey = d[1] - c[1], det = dx * ey - dy * ex;
    if (Math.abs(det) < 1e-6) return null;
    const t = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / det;
    const u = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / det;
    if (t < 0 || t > 1 || u < 0 || u > 1) return null;
    return [a[0] + t * dx, a[1] + t * dy];
  };
  const out = [];
  for (const card of document.querySelectorAll('#cards article')) {
    const look = card.dataset.look, bg = parse(getComputedStyle(card).backgroundColor), svg = card.querySelector('svg.ml');
    const textBoxes = [];
    for (const t of svg.querySelectorAll('text')) {
      const b = t.getBoundingClientRect(); if (b.width < 2 || !t.textContent.trim()) continue;
      if (!t.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      let fade = 1; for (let e = t; e && e !== svg; e = e.parentElement) fade *= +getComputedStyle(e).opacity; if (fade < 0.05) continue;
      textBoxes.push(b);
      const cs = getComputedStyle(t);
      const fill = parse(cs.fill), sw = parseFloat(cs.strokeWidth) || 0, halo = cs.stroke !== 'none' && sw >= 2.5 && /stroke/.test(cs.paintOrder || '') ? parse(cs.stroke) : null;
      let ratio, how;
      if (halo && halo[3] >= 0.99) { ratio = cr(over(fill, halo), halo); how = 'halo'; }
      else {
        const rs = [];
        for (let y = b.top + 1; y < b.bottom - 1; y += 1) for (let x = b.left + 1; x < b.right - 1; x += 1.5) { const p = px(bare, x, y); rs.push(cr(over(fill, p), p)); }
        ratio = rs.length ? q(rs, 0.05) : 21; how = 'backdrop';
      }
      out.push({ look, kind: 'text', what: (t.getAttribute('class') || 'text') + ' "' + t.textContent.trim().slice(0, 18) + '"', ratio: +ratio.toFixed(2), need: 4.5, how });
    }
    const nearText = (x, y, pad = 6) => textBoxes.some(b => x >= b.left - pad && x <= b.right + pad && y >= b.top - pad && y <= b.bottom + pad);
    for (const m of svg.querySelectorAll('.mk')) {
      const b = m.getBoundingClientRect(); if (b.width < 3 && b.height < 3) continue;
      const cs = getComputedStyle(m), fillNone = cs.fill === 'none', pts = [];
      const ctm = m.getScreenCTM().inverse();
      for (let y = b.top + 1; y < b.bottom - 1; y += Math.max(1, b.height / 24)) for (let x = b.left + 1; x < b.right - 1; x += Math.max(1, b.width / 24)) {
        const pt = new DOMPoint(x, y).matrixTransform(ctm);
        if (fillNone ? m.isPointInStroke(pt) : m.isPointInFill(pt)) pts.push(px(shot, x, y));
      }
      if (!pts.length) continue;
      const rs = pts.map(p => cr(p, bg)), inside = q(rs, 0.5);
      let edge = 0;
      if (!fillNone && cs.stroke !== 'none' && (parseFloat(cs.strokeWidth) || 0) >= 1) { const sc = parse(cs.stroke); sc[3] *= +cs.strokeOpacity; edge = cr(over(sc, bg), bg); }
      const ratio = Math.max(inside, edge);
      out.push({ look, kind: 'mark', what: m.tagName + (m.getAttribute('class') ? '.' + m.getAttribute('class').replace(/ /g, '.') : ''), ratio: +ratio.toFixed(2), need: 3, how: edge > inside ? 'edge' : 'fill' });
    }

    /* Stacked-area adjacent-band seam check: both sides of each shared internal edge must reach >=3:1 (direct or via keyline). */
    const areaEls = [...svg.querySelectorAll('path.mk.fade')];
    if (areaEls.length >= 2) {
      const bands = areaEls.map((el, idx) => {
        const nums = (el.getAttribute('d') || '').match(/-?(?:\d+\.?\d*|\.\d+)/g);
        if (!nums || nums.length < 8) return null;
        const ctm = el.getScreenCTM(), pts = [];
        for (let i = 0; i + 1 < nums.length; i += 2) {
          const pt = new DOMPoint(+nums[i], +nums[i + 1]).matrixTransform(ctm);
          pts.push([pt.x, pt.y]);
        }
        const half = Math.floor(pts.length / 2);
        const top = pts.slice(0, half), bot = pts.slice(half).reverse();
        const yAt = (poly, x) => {
          for (let i = 0; i + 1 < poly.length; i++) {
            const a = poly[i], b = poly[i + 1];
            if ((x >= a[0] && x <= b[0]) || (x >= b[0] && x <= a[0])) {
              const t = Math.abs(b[0] - a[0]) < 1e-6 ? 0 : (x - a[0]) / (b[0] - a[0]);
              return a[1] + t * (b[1] - a[1]);
            }
          }
          return null;
        };
        const minX = Math.min(...top.map(p => p[0])), maxX = Math.max(...top.map(p => p[0]));
        const maxH = Math.max(...top.map((p, i) => Math.abs((bot[i] ? bot[i][1] : p[1]) - p[1])));
        return { idx, top, bot, yAt, minX, maxX, maxH };
      }).filter(b => b && b.maxH >= 10);
      for (let bi = 0; bi + 1 < bands.length; bi++) {
        const lo = bands[bi], hi = bands[bi + 1];
        const x0 = Math.max(lo.minX, hi.minX), x1 = Math.min(lo.maxX, hi.maxX);
        const ratios = [];
        for (let s = 1; s <= 11; s++) {
          const sx = x0 + (x1 - x0) * (s / 12);
          const ySeam = lo.yAt(lo.top, sx), yHiTop = hi.yAt(hi.top, sx), yLoBot = lo.yAt(lo.bot, sx);
          if (ySeam == null || yHiTop == null || yLoBot == null) continue;
          if (ySeam - yHiTop < 10 || yLoBot - ySeam < 10 || nearText(sx, ySeam, 8)) continue;
          const upS = [], dnS = [];
          for (let dy = 3; dy <= 6; dy++) { upS.push(px(bare, sx, ySeam - dy)); dnS.push(px(bare, sx, ySeam + dy)); }
          const upC = medPx(upS), dnC = medPx(dnS);
          const direct = cr(upC, dnC);
          let bestSep = 0;
          for (let dy = -2; dy <= 2; dy += 0.5) {
            const p = px(bare, sx, ySeam + dy);
            bestSep = Math.max(bestSep, Math.min(cr(upC, p), cr(dnC, p)));
          }
          ratios.push({ r: Math.max(direct, bestSep), how: bestSep > direct ? 'keyline' : 'direct' });
        }
        if (ratios.length) {
          const rVals = ratios.map(x => x.r);
          const med = q(rVals, 0.2);
          const how = ratios.filter(x => x.how === 'keyline').length >= ratios.length / 2 ? 'keyline' : 'direct';
          out.push({ look, kind: 'seam', what: `band${lo.idx}/band${hi.idx}`, ratio: +med.toFixed(2), need: 3, how });
        }
      }
    }

    /* Crossing flow-ribbon check + thin-flow survival check. */
    const flowEls = [...svg.querySelectorAll('path.mk.flowband')];
    if (flowEls.length >= 2) {
      const ribbons = flowEls.map((el, idx) => {
        const len = el.getTotalLength(), ctm = el.getScreenCTM(), inv = ctm.inverse();
        const scale = Math.hypot(ctm.a, ctm.b) || 1;
        const sw = (parseFloat(getComputedStyle(el).strokeWidth) || 1) * scale;
        const caseEl = el.previousElementSibling && el.previousElementSibling.classList.contains('flowcase') ? el.previousElementSibling : null;
        const pts = [];
        const N = 48;
        for (let i = 0; i <= N; i++) {
          const p = el.getPointAtLength((len * i) / N);
          const sp = new DOMPoint(p.x, p.y).matrixTransform(ctm);
          pts.push([sp.x, sp.y]);
        }
        return { el, caseEl, idx, len, ctm, inv, sw, pts, N };
      });
      /* (1) Every flow ribbon (including the thinnest) survives visibly along its centerline. */
      for (const r of ribbons) {
        const rs = [];
        for (const frac of [0.2, 0.35, 0.5, 0.65, 0.8]) {
          const p = r.el.getPointAtLength(r.len * frac);
          const sp = new DOMPoint(p.x, p.y).matrixTransform(r.ctm);
          if (nearText(sp.x, sp.y, 4)) continue;
          rs.push(cr(px(bare, sp.x, sp.y), bg));
        }
        if (rs.length) {
          out.push({ look, kind: 'flow', what: `ribbon#${r.idx} (w=${r.sw.toFixed(1)})`, ratio: +q(rs, 0.5).toFixed(2), need: 3, how: 'center' });
        }
      }
      /* (2) Every crossing between a lower ribbon (lo) and upper ribbon (hi) reaches >=3:1 on both sides of the crossing edge. */
      const covered = (x, y, aboveIdx) => ribbons.slice(aboveIdx + 1).some(r => {
        const pt = new DOMPoint(x, y).matrixTransform(r.inv);
        return r.el.isPointInStroke(pt) || (r.caseEl && r.caseEl.isPointInStroke(pt));
      });
      for (let hiIdx = 1; hiIdx < ribbons.length; hiIdx++) {
        const hi = ribbons[hiIdx];
        for (let loIdx = 0; loIdx < hiIdx; loIdx++) {
          const lo = ribbons[loIdx];
          let hit = null, hiSeg = -1, loSeg = -1;
          for (let a = 6; a < hi.pts.length - 7 && !hit; a++) {
            for (let b = 6; b < lo.pts.length - 7 && !hit; b++) {
              const h = segHit(hi.pts[a], hi.pts[a + 1], lo.pts[b], lo.pts[b + 1]);
              if (h && !nearText(h[0], h[1], 8)) { hit = h; hiSeg = a; loSeg = b; }
            }
          }
          if (!hit || covered(hit[0], hit[1], hiIdx)) continue;
          const hdx = hi.pts[hiSeg + 1][0] - hi.pts[hiSeg][0], hdy = hi.pts[hiSeg + 1][1] - hi.pts[hiSeg][1];
          const hdl = Math.hypot(hdx, hdy) || 1;
          const nx = -hdy / hdl, ny = hdx / hdl;
          const halfW = hi.sw * 0.5;
          const corePx = px(bare, hit[0], hit[1]);
          const loBase = (loSeg + 0.5) / lo.N * lo.len;
          const sideRatios = [];
          for (const dir of [-1, 1]) {
            /* Walk along lower ribbon's exact SVG curve until clear of upper ribbon's casing and any higher ribbon (with 2 px AA margin). */
            let loPx = null, side = 0;
            for (let step = 4; step <= 64; step += 2) {
              const sLen = loBase + dir * step;
              if (sLen < lo.len * 0.08 || sLen > lo.len * 0.92) break;
              const lp = lo.el.getPointAtLength(sLen);
              const sp = new DOMPoint(lp.x, lp.y).matrixTransform(lo.ctm);
              const perp = (sp.x - hit[0]) * nx + (sp.y - hit[1]) * ny;
              if (Math.abs(perp) < halfW + 4.5) continue;
              if (nearText(sp.x, sp.y, 4) || covered(sp.x, sp.y, loIdx) || covered(sp.x + 2, sp.y, loIdx) || covered(sp.x - 2, sp.y, loIdx) || covered(sp.x, sp.y + 2, loIdx) || covered(sp.x, sp.y - 2, loIdx)) continue;
              loPx = px(bare, sp.x, sp.y);
              side = perp >= 0 ? 1 : -1;
              break;
            }
            if (!loPx) continue;
            const direct = cr(corePx, loPx);
            let bestSep = 0;
            for (let d = Math.max(0.5, halfW - 0.5); d <= halfW + 3.4; d += 0.5) {
              const sx = hit[0] + side * nx * d, sy = hit[1] + side * ny * d;
              const sp = px(bare, sx, sy);
              bestSep = Math.max(bestSep, Math.min(cr(corePx, sp), cr(loPx, sp)));
            }
            sideRatios.push({ r: Math.max(direct, bestSep), how: bestSep > direct ? 'casing' : 'direct' });
          }
          if (sideRatios.length) {
            const worstSide = sideRatios.reduce((a, c) => (c.r < a.r ? c : a));
            out.push({ look, kind: 'crossing', what: `r${loIdx}xr${hiIdx}`, ratio: +worstSide.r.toFixed(2), need: 3, how: worstSide.how });
          }
        }
      }
    }
  }
  return out;
};

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const BASE = 'http://127.0.0.1:' + server.address().port;
  const launchOpts = hardware
    ? { headless: !headed, args: ['--disable-software-rasterizer', '--use-gl=angle', '--use-angle=d3d11', '--ignore-gpu-blocklist'] }
    : { args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist'] };
  if (chromePath) launchOpts.executablePath = chromePath;
  const b = await chromium.launch(launchOpts);
  const rows = [];
  try {
    for (const mode of ['lit', 'plain', 'forced']) {
      const p = await b.newPage({ viewport: { width: 1360, height: 900 }, deviceScaleFactor: 1 });
      const renderer = await p.evaluate(() => {
        const gl = document.createElement('canvas').getContext('webgl2');
        const ext = gl && gl.getExtension('WEBGL_debug_renderer_info');
        return ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
      });
      if (hardware || REPORT) console.log(mode, b.version(), renderer);
      if (hardware && (!renderer || /swiftshader|llvmpipe|softpipe|software|basic render|warp|lavapipe/i.test(renderer)))
        throw Error('Hardware WebGL2 unavailable or unverified: ' + renderer);
      if (mode === 'forced') await p.emulateMedia({ forcedColors: 'active' });
      await p.goto(BASE + '/suite/mark-lights.html');
      await p.waitForFunction(() => document.querySelectorAll('#cards svg.ml').length === 2, null, { timeout: 20000 });
      for (const kind of ['bar', 'line', 'area', 'bubble', 'sankey']) {
        await p.selectOption('#kind', kind);
        if (mode === 'plain') await p.evaluate(() => { const c = document.getElementById('plain'); if (!c.checked) c.click(); });
        await p.waitForTimeout(900);
        const cards = await p.$('#cards');
        /* a page shot clipped to the cards: an element shot waits for the cards to hold still, and the live HUD line under
           each chart never does on a slow runner (CI timed out) */
        await p.evaluate(() => window.scrollTo(0, 0));
        /* hold the light still while it is measured: Arcade's loops kept a 2-core runner's GPU emulation so busy that
           a screenshot timed out. The canvas keeps the last frame drawn; the loop resumes after. */
        await p.evaluate(() => { window.__raf = window.requestAnimationFrame; window.requestAnimationFrame = () => 0; });
        await p.waitForTimeout(150);
        const snap = async () => (await p.screenshot({ clip: await cards.boundingBox(), animations: 'disabled', caret: 'hide', timeout: 90000 })).toString('base64');   /* CSS loops (the feel library's) paused too */
        const png = await snap();
        await p.addStyleTag({ content: '#cards svg text{visibility:hidden!important}' }).then(h => h.evaluate(e => e.id = 'hide-text'));
        const hidePng = await snap();
        await p.evaluate(() => document.getElementById('hide-text').remove());
        await p.evaluate(() => { if (window.__raf) window.requestAnimationFrame = window.__raf; });
        if (captures) {
          const stem = path.join(captures, mode + '-' + kind);
          fs.writeFileSync(stem + '.png', Buffer.from(png, 'base64'));
          fs.writeFileSync(stem + '-bare.png', Buffer.from(hidePng, 'base64'));
          fs.writeFileSync(stem + '.json', JSON.stringify({ mode, kind, renderer, browser: b.version() }));
        }
        const off = await cards.boundingBox();
        await p.evaluate(o => window.scrollTo(0, 0), off);
        const res = await p.evaluate(async args => {
          /* screenshots are of #cards: shift so page coordinates line up */
          const r = document.getElementById('cards').getBoundingClientRect();
          const fn = new Function('return ' + args.src)();
          const save = Element.prototype.getBoundingClientRect;
          Element.prototype.getBoundingClientRect = function () { const b = save.call(this); return new DOMRect(b.left - r.left, b.top - r.top, b.width, b.height); };
          const sct = SVGGraphicsElement.prototype.getScreenCTM;
          SVGGraphicsElement.prototype.getScreenCTM = function () { return new DOMMatrix([1, 0, 0, 1, -r.left, -r.top]).multiply(sct.call(this)); };
          try { return await fn(args); } finally { Element.prototype.getBoundingClientRect = save; SVGGraphicsElement.prototype.getScreenCTM = sct; }
        }, { src: MEASURE.toString(), png, hidePng, mode });
        for (const r of res) rows.push(Object.assign({ mode, chart: kind }, r));
      }
      await p.close();
    }
  } finally { await b.close(); server.close(); }
  const groups = {};
  for (const r of rows) { const key = `${r.mode} ${r.look} ${r.chart} ${r.kind}`; (groups[key] = groups[key] || []).push(r); }
  for (const [key, rs] of Object.entries(groups)) {
    const worst = rs.reduce((a, c) => (c.ratio / c.need < a.ratio / a.need ? c : a));
    const bad = rs.filter(r => r.ratio < r.need);
    ok(!bad.length, `${key}: worst ${worst.what} ${worst.ratio}:1 by ${worst.how} (need ${worst.need}; ${bad.length}/${rs.length} under)`);
    if (REPORT && bad.length) for (const r of bad.slice(0, 6)) console.log('      ' + r.what + ' ' + r.ratio + ' ' + r.how);
  }
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
