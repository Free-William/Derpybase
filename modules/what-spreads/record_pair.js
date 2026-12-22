#!/usr/bin/env node
// Record the same human-paced What Spreads Studio flow in BOTH UX takes (naturalist vs containment)
// Produces:
//   - exports/verify-naturalist-1366x768.png & exports/verify-containment-1366x768.png (G12 unobstructed proofs)
//   - exports/ws-pair-naturalist.gif & exports/ws-pair-containment.gif (zero-codec paired clips)
//   - exports/ws-pair-side-by-side.gif (synchronized dual-take comparison clip)
// Usage: NODE_PATH=... node modules/what-spreads/record_pair.js [OUTDIR]
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const CHROME = process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const HERE = __dirname;
const STUDIO = 'file://' + path.resolve(HERE, 'studio', 'index.html');
const OUT = process.argv[2] || path.resolve(HERE, 'exports');

function buildPalette() {
  const pal = new Uint8Array(256 * 3);
  let idx = 0;
  for (let r = 0; r < 6; r++) for (let g = 0; g < 6; g++) for (let b = 0; b < 6; b++) {
    pal[idx * 3] = Math.round((r * 255) / 5);
    pal[idx * 3 + 1] = Math.round((g * 255) / 5);
    pal[idx * 3 + 2] = Math.round((b * 255) / 5);
    idx++;
  }
  const extras = [
    [8, 13, 23], [17, 26, 44], [23, 36, 60], [34, 211, 238], [245, 158, 11],
    [251, 113, 133], [52, 211, 153], [148, 169, 201], [232, 241, 255], [35, 53, 84],
    [245, 241, 230], [255, 253, 248], [238, 231, 214], [31, 94, 91], [180, 83, 9],
    [185, 28, 28], [21, 128, 61], [109, 40, 217], [29, 34, 41], [83, 94, 107],
  ];
  for (const [r, g, b] of extras) { pal[idx * 3] = r; pal[idx * 3 + 1] = g; pal[idx * 3 + 2] = b; idx++; }
  while (idx < 256) {
    const v = Math.round(((idx - 236) / 19) * 255);
    pal[idx * 3] = v; pal[idx * 3 + 1] = v; pal[idx * 3 + 2] = v; idx++;
  }
  return pal;
}

function lzwEncode(indices, minCodeSize = 8) {
  const clearCode = 1 << minCodeSize, eoiCode = clearCode + 1;
  let codeSize = minCodeSize + 1, nextCode = eoiCode + 1;
  const out = []; let bitBuf = 0, bitCount = 0;
  const emit = code => {
    bitBuf |= (code << bitCount); bitCount += codeSize;
    while (bitCount >= 8) { out.push(bitBuf & 0xff); bitBuf >>= 8; bitCount -= 8; }
  };
  let dict = new Map();
  emit(clearCode);
  let prefix = indices[0];
  for (let i = 1; i < indices.length; i++) {
    const k = indices[i], key = (prefix << 8) | k;
    const hit = dict.get(key);
    if (hit !== undefined) { prefix = hit; }
    else {
      emit(prefix);
      if (nextCode < 4096) { dict.set(key, nextCode++); if (nextCode > (1 << codeSize) && codeSize < 12) codeSize++; }
      else { emit(clearCode); dict.clear(); codeSize = minCodeSize + 1; nextCode = eoiCode + 1; }
      prefix = k;
    }
  }
  emit(prefix); emit(eoiCode);
  if (bitCount > 0) out.push(bitBuf & 0xff);
  return Buffer.from(out);
}

function writeGIF(filePath, width, height, framesIdx, pal, delayCs = 70) {
  const chunks = [];
  const u16 = v => Buffer.from([v & 0xff, (v >> 8) & 0xff]);
  chunks.push(Buffer.from('GIF89a', 'ascii'), u16(width), u16(height), Buffer.from([0xf7, 0x00, 0x00]), Buffer.from(pal));
  chunks.push(Buffer.from([0x21, 0xff, 0x0b, ...Buffer.from('NETSCAPE2.0', 'ascii'), 0x03, 0x01, 0x00, 0x00, 0x00]));
  framesIdx.forEach((idx, fi) => {
    const delay = fi === framesIdx.length - 1 ? 150 : delayCs;
    chunks.push(Buffer.from([0x21, 0xf9, 0x04, 0x04, delay & 0xff, (delay >> 8) & 0xff, 0x00, 0x00]));
    chunks.push(Buffer.from([0x2c]), u16(0), u16(0), u16(width), u16(height), Buffer.from([0x00, 0x08]));
    const lzw = lzwEncode(idx, 8);
    for (let p = 0; p < lzw.length; p += 255) {
      const slice = lzw.subarray(p, Math.min(lzw.length, p + 255));
      chunks.push(Buffer.from([slice.length]), slice);
    }
    chunks.push(Buffer.from([0x00]));
  });
  chunks.push(Buffer.from([0x3b]));
  fs.writeFileSync(filePath, Buffer.concat(chunks));
}

async function pngsToIndexed(browser, pngBuffers, width, height, palArr, sideBySideBuffers = null) {
  const ctx = await browser.newContext({ viewport: { width, height } });
  const p = await ctx.newPage();
  await p.setContent(`<!doctype html><html><body style="margin:0"><canvas id="c" width="${width}" height="${height}"></canvas></body></html>`);
  const frames = [];
  for (let i = 0; i < pngBuffers.length; i++) {
    const b1 = pngBuffers[i].toString('base64');
    const b2 = sideBySideBuffers ? sideBySideBuffers[i].toString('base64') : null;
    const idxB64 = await p.evaluate(async ({ s1, s2, W, H, palA }) => {
      const loadImg = src => new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = 'data:image/png;base64,' + src; });
      const c = document.getElementById('c'), g = c.getContext('2d');
      g.fillStyle = '#0f172a'; g.fillRect(0, 0, W, H);
      if (s2) {
        const [im1, im2] = await Promise.all([loadImg(s1), loadImg(s2)]);
        const half = Math.floor(W / 2);
        g.drawImage(im1, 0, 24, half - 2, H - 24);
        g.drawImage(im2, half + 2, 24, half - 2, H - 24);
        g.fillStyle = '#f5f1e6'; g.fillRect(0, 0, half - 2, 24);
        g.fillStyle = '#1d2229'; g.font = 'bold 12px sans-serif'; g.fillText('Take A: Field Naturalist', 10, 16);
        g.fillStyle = '#0a101b'; g.fillRect(half + 2, 0, half - 2, 24);
        g.fillStyle = '#22d3ee'; g.fillText('Take B: Containment HUD', half + 12, 16);
      } else {
        const im1 = await loadImg(s1);
        g.drawImage(im1, 0, 0, W, H);
      }
      const rgba = g.getImageData(0, 0, W, H).data;
      const n = W * H, out = new Uint8Array(n);
      window._qc = window._qc || new Map();
      const cache = window._qc;
      for (let k = 0; k < n; k++) {
        const r = rgba[k * 4], gr = rgba[k * 4 + 1], b = rgba[k * 4 + 2];
        const key = ((r >> 2) << 12) | ((gr >> 2) << 6) | (b >> 2);
        let best = cache.get(key);
        if (best === undefined) {
          let minD = 1e9; best = 0;
          for (let j = 0; j < 256; j++) {
            const dr = r - palA[j * 3], dg = gr - palA[j * 3 + 1], db = b - palA[j * 3 + 2];
            const d = dr * dr + dg * dg + db * db;
            if (d < minD) { minD = d; best = j; if (d === 0) break; }
          }
          cache.set(key, best);
        }
        out[k] = best;
      }
      let bin = '';
      for (let k = 0; k < n; k += 8192) bin += String.fromCharCode.apply(null, out.subarray(k, k + 8192));
      return btoa(bin);
    }, { s1: b1, s2: b2, W: width, H: height, palA: palArr });
    frames.push(Uint8Array.from(Buffer.from(idxB64, 'base64')));
  }
  await ctx.close();
  return frames;
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ executablePath: CHROME });
  const captures = {};

  for (const take of ['naturalist', 'containment']) {
    const ctx = await browser.newContext({ viewport: { width: 1366, height: 768 } });
    const p = await ctx.newPage();
    await p.goto(`${STUDIO}?take=${take}&view=guide`);
    await p.waitForTimeout(250);

    // G12 unobstructed verification screenshot at 1366x768
    const verifyPng = await p.screenshot({ path: path.join(OUT, `verify-${take}-1366x768.png`) });
    const seq = [verifyPng];

    const steps = [
      () => p.locator('.tree-node[data-taxon="T_STR_COD"]').click(),
      () => p.locator('.tree-node[data-taxon="T_STR_POCKET"]').click(),
      () => p.locator('#pip-toggle').click(),
      () => p.locator('#pip-toggle').click(),
      () => p.locator('button[data-view="network"]').click(),
      () => p.locator('.net-node[data-node="DEC_GRANTS"]').click(),
      () => p.locator('button[data-view="zombie"]').click(),
      () => p.locator('button[data-preset="gaines"]').click(),
      () => p.locator('#toggle-b01').click(),
      () => p.locator('button[data-view="casestudy"]').click(),
      () => p.locator('button[data-view="vreede"]').click(),
      () => p.locator('#rail-toggle').click(),
    ];
    for (const fn of steps) {
      await fn();
      await p.waitForTimeout(160);
      seq.push(await p.screenshot());
    }
    captures[take] = seq;
    await ctx.close();
  }

  const pal = buildPalette();
  const palArr = Array.from(pal);
  for (const take of ['naturalist', 'containment']) {
    const idxFrames = await pngsToIndexed(browser, captures[take], 720, 405, palArr);
    const dst = path.join(OUT, `ws-pair-${take}.gif`);
    writeGIF(dst, 720, 405, idxFrames, pal, 85);
    console.log('recorded', dst, fs.statSync(dst).size, 'bytes', `(${idxFrames.length} frames)`);
  }
  const sbsFrames = await pngsToIndexed(browser, captures.naturalist, 1080, 330, palArr, captures.containment);
  const sbsDst = path.join(OUT, 'ws-pair-side-by-side.gif');
  writeGIF(sbsDst, 1080, 330, sbsFrames, pal, 95);
  console.log('recorded', sbsDst, fs.statSync(sbsDst).size, 'bytes', `(${sbsFrames.length} frames)`);

  await browser.close();
})();
