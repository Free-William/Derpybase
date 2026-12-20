/* SPDX-License-Identifier: Apache-2.0
   DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
   Contrast as people see it, measured on the rendered page (GPU light included): node test_contrast.js [--report] [--real-gpu] [--captures=DIR]
   suite/mark-lights.html, every chart, both looks, three ways: lit, plain SVG, forced colours.
   Text: 4.5:1 against what is behind it (its own halo when it has an opaque one, otherwise the darkest/lightest 5% of
   the pixels under it with the text hidden). Marks: 3:1 against the card (WCAG 1.4.11), by their fill or their edge.
   Contrast review by the ChatGPT family and Codex DERPY (Discussions/2026-12-20-c60-contrast-codex-derpy.md) found the
   spots this guards: Arcade flow labels, forced-colour legend and axis, Arcade areas, crossing ribbons. */
'use strict';
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
const UX = path.join(__dirname, '..'), REPORT = process.argv.includes('--report');
const hardware = process.argv.includes('--real-gpu');
const captures = process.argv.find(a => a.startsWith('--captures='))?.slice(11);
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
  const px = (img, x, y) => { const i = (Math.round(y * k) * img.width + Math.round(x * k)) * 4, d = img.data; return [d[i], d[i + 1], d[i + 2], d[i + 3]]; };
  const lin = c => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const L = c => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const cr = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const parse = s => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = '#000'; c.fillStyle = s; const v = c.fillStyle; if (v[0] === '#') return [1, 3, 5].map(i => parseInt(v.slice(i, i + 2), 16)).concat(1); const m = v.match(/[\d.]+/g).map(Number); return [m[0], m[1], m[2], m[3] == null ? 1 : m[3]]; };
  const over = (c, bg) => [0, 1, 2].map(i => c[i] * c[3] + bg[i] * (1 - c[3]));
  const q = (arr, f) => { const s = arr.slice().sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(s.length * f))]; };
  const out = [];
  for (const card of document.querySelectorAll('#cards article')) {
    const look = card.dataset.look, bg = parse(getComputedStyle(card).backgroundColor), svg = card.querySelector('svg.ml');
    for (const t of svg.querySelectorAll('text')) {
      const b = t.getBoundingClientRect(); if (b.width < 2 || !t.textContent.trim()) continue;
      if (!t.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      let fade = 1; for (let e = t; e && e !== svg; e = e.parentElement) fade *= +getComputedStyle(e).opacity; if (fade < 0.05) continue;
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
  }
  return out;
};

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const BASE = 'http://127.0.0.1:' + server.address().port;
  const b = await chromium.launch(hardware ? { args: ['--disable-software-rasterizer'] } : { args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist'] });
  const rows = [];
  try {
    for (const mode of ['lit', 'plain', 'forced']) {
      const p = await b.newPage({ viewport: { width: 1360, height: 900 }, deviceScaleFactor: 1 });
      const renderer = await p.evaluate(() => {
        const gl = document.createElement('canvas').getContext('webgl2');
        const ext = gl?.getExtension('WEBGL_debug_renderer_info');
        return ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
      });
      console.log(mode, b.version(), renderer);
      if (hardware && (!renderer || /swiftshader|llvmpipe|softpipe|software|basic render|warp|lavapipe/i.test(renderer)))
        throw Error('Hardware WebGL2 unavailable or unverified');
      if (mode === 'forced') await p.emulateMedia({ forcedColors: 'active' });
      await p.goto(BASE + '/suite/mark-lights.html');
      await p.waitForFunction(() => document.querySelectorAll('#cards svg.ml').length === 2, null, { timeout: 20000 });
      for (const kind of ['bar', 'line', 'area', 'bubble', 'sankey']) {
        await p.selectOption('#kind', kind);
        if (mode === 'plain') await p.evaluate(() => { const c = document.getElementById('plain'); if (!c.checked) c.click(); });
        await p.waitForTimeout(900);
        const cards = await p.$('#cards');
        const png = (await cards.screenshot()).toString('base64');
        await p.addStyleTag({ content: '#cards svg text{visibility:hidden!important}' }).then(h => h.evaluate(e => e.id = 'hide-text'));
        const hidePng = (await cards.screenshot()).toString('base64');
        await p.evaluate(() => document.getElementById('hide-text').remove());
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
