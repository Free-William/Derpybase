#!/usr/bin/env node
// Render r/dataisbeautiful static PNG + animated GIF89a (pure JS LZW encoder, zero extra deps)
// Usage: NODE_PATH=... node modules/what-spreads/exports/render_exports.js
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const CHROME = process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const EXPORTS = __dirname;
const STUDIO_DATA = path.resolve(EXPORTS, '..', 'studio', 'ws_data.js');

// Minimal, spec-compliant GIF89a encoder with 6x6x6 + 40-gray 256-color web-safe+smooth palette & LZW
function buildPalette() {
  const pal = new Uint8Array(256 * 3);
  let idx = 0;
  // 6x6x6 RGB cube (216 colors)
  for (let r = 0; r < 6; r++) {
    for (let g = 0; g < 6; g++) {
      for (let b = 0; b < 6; b++) {
        pal[idx * 3] = Math.round((r * 255) / 5);
        pal[idx * 3 + 1] = Math.round((g * 255) / 5);
        pal[idx * 3 + 2] = Math.round((b * 255) / 5);
        idx++;
      }
    }
  }
  // 40 custom tones matching our dark Containment HUD & Naturalist accents
  const extras = [
    [10, 16, 27], [17, 26, 44], [23, 36, 60], [34, 211, 238], [245, 158, 11],
    [251, 113, 133], [52, 211, 153], [148, 169, 201], [232, 241, 255], [35, 53, 84],
    [245, 241, 230], [255, 253, 248], [31, 94, 91], [180, 83, 9], [185, 28, 28],
    [21, 128, 61], [109, 40, 217], [27, 33, 40], [82, 93, 105], [212, 202, 182],
  ];
  for (const [r, g, b] of extras) {
    pal[idx * 3] = r; pal[idx * 3 + 1] = g; pal[idx * 3 + 2] = b; idx++;
  }
  while (idx < 256) {
    const v = Math.round(((idx - 236) / 19) * 255);
    pal[idx * 3] = v; pal[idx * 3 + 1] = v; pal[idx * 3 + 2] = v; idx++;
  }
  return pal;
}

function quantizeRGBA(rgba, pal) {
  const n = rgba.length / 4;
  const out = new Uint8Array(n);
  const cache = new Map();
  for (let i = 0; i < n; i++) {
    const r = rgba[i * 4], g = rgba[i * 4 + 1], b = rgba[i * 4 + 2];
    const key = ((r >> 2) << 12) | ((g >> 2) << 6) | (b >> 2);
    let best = cache.get(key);
    if (best === undefined) {
      let minD = 1e9; best = 0;
      for (let c = 0; c < 256; c++) {
        const dr = r - pal[c * 3], dg = g - pal[c * 3 + 1], db = b - pal[c * 3 + 2];
        const d = dr * dr + dg * dg + db * db;
        if (d < minD) { minD = d; best = c; if (d === 0) break; }
      }
      cache.set(key, best);
    }
    out[i] = best;
  }
  return out;
}

function lzwEncode(indices, minCodeSize = 8) {
  const clearCode = 1 << minCodeSize;
  const eoiCode = clearCode + 1;
  let codeSize = minCodeSize + 1;
  let nextCode = eoiCode + 1;
  const out = [];
  let bitBuf = 0, bitCount = 0;
  const emit = code => {
    bitBuf |= (code << bitCount);
    bitCount += codeSize;
    while (bitCount >= 8) { out.push(bitBuf & 0xff); bitBuf >>= 8; bitCount -= 8; }
  };
  let dict = new Map();
  emit(clearCode);
  let prefix = indices[0];
  for (let i = 1; i < indices.length; i++) {
    const k = indices[i];
    const key = (prefix << 8) | k;
    const hit = dict.get(key);
    if (hit !== undefined) {
      prefix = hit;
    } else {
      emit(prefix);
      if (nextCode < 4096) {
        dict.set(key, nextCode++);
        if (nextCode > (1 << codeSize) && codeSize < 12) codeSize++;
      } else {
        emit(clearCode);
        dict.clear();
        codeSize = minCodeSize + 1;
        nextCode = eoiCode + 1;
      }
      prefix = k;
    }
  }
  emit(prefix);
  emit(eoiCode);
  if (bitCount > 0) out.push(bitBuf & 0xff);
  return Buffer.from(out);
}

function writeGIF(filePath, width, height, framesRGBA, delayCs = 14) {
  const pal = buildPalette();
  const chunks = [];
  const u16 = v => Buffer.from([v & 0xff, (v >> 8) & 0xff]);
  // Header + Logical Screen Descriptor (Global Color Table = 256 colors)
  chunks.push(Buffer.from('GIF89a', 'ascii'));
  chunks.push(u16(width), u16(height), Buffer.from([0xf7, 0x00, 0x00]));
  chunks.push(Buffer.from(pal));
  // NETSCAPE2.0 infinite loop extension
  chunks.push(Buffer.from([0x21, 0xff, 0x0b, ...Buffer.from('NETSCAPE2.0', 'ascii'), 0x03, 0x01, 0x00, 0x00, 0x00]));

  framesRGBA.forEach((rgba, fi) => {
    const delay = fi === framesRGBA.length - 1 ? 140 : delayCs;
    chunks.push(Buffer.from([0x21, 0xf9, 0x04, 0x04, delay & 0xff, (delay >> 8) & 0xff, 0x00, 0x00]));
    chunks.push(Buffer.from([0x2c]), u16(0), u16(0), u16(width), u16(height), Buffer.from([0x00, 0x08]));
    const idx = quantizeRGBA(rgba, pal);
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

(async () => {
  const browser = await chromium.launch({ executablePath: CHROME });

  // 1. Static PNG for r/dataisbeautiful (1600x1060 @ 1.5x scale -> crisp retina)
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1060 }, deviceScaleFactor: 1.5 });
  const page = await ctx.newPage();
  await page.goto('file://' + path.join(EXPORTS, 'poster.html'));
  await page.waitForTimeout(300);
  const pngPath = path.join(EXPORTS, 'what-spreads-dataisbeautiful.png');
  await page.screenshot({ path: pngPath, type: 'png' });
  await ctx.close();
  console.log('wrote', pngPath, fs.statSync(pngPath).size, 'bytes');

  // 2. Animated GIF (900x540, 24 frames) quantized inside Chromium -> fast base64 transfer
  const pal = buildPalette();
  const palArr = Array.from(pal);
  const ctx2 = await browser.newContext({ viewport: { width: 900, height: 540 } });
  const p2 = await ctx2.newPage();
  const wsCode = fs.readFileSync(STUDIO_DATA, 'utf-8');
  await p2.setContent(`<!doctype html><html><body style="margin:0"><canvas id="c" width="900" height="540"></canvas><script>${wsCode}</script></body></html>`);

  const framesIdx = [];
  const totalSteps = 24;
  for (let fi = 0; fi < totalSteps; fi++) {
    const wk = Math.min(36, Math.round((fi / (totalSteps - 1)) * 36));
    const b64 = await p2.evaluate(({ week, palA }) => {
      const D = window.WS_DATA;
      const base = D.sim_default.baseline;
      const help = D.sim_default.helpers;
      const c = document.getElementById('c');
      const g = c.getContext('2d');
      const W = 900, H = 540;
      g.fillStyle = '#0a101b'; g.fillRect(0, 0, W, H);

      g.fillStyle = '#e8f1ff'; g.font = 'bold 22px "Trebuchet MS", sans-serif';
      g.fillText('What Spreads? Coupled Misinformation + Measles Outbreak HUD', 24, 34);
      g.fillStyle = '#94a9c9'; g.font = '13px sans-serif';
      g.fillText('Extending Dr. Barbara Vreede (BAHFest 2014) · SYNTHETIC model (docs/33-how-we-make-synthetic-data.md) · G01 recovery > 0', 24, 54);

      g.fillStyle = '#17243c'; g.fillRect(740, 14, 136, 36);
      g.strokeStyle = '#22d3ee'; g.lineWidth = 1.5; g.strokeRect(740, 14, 136, 36);
      g.fillStyle = '#22d3ee'; g.font = 'bold 18px monospace';
      g.fillText('WEEK ' + String(week).padStart(2, '0') + ' / 36', 754, 38);

      const curB = base[week], curH = help[week];
      const drawGauge = (x, y, w, label, valText, pct, col, hitMark) => {
        g.fillStyle = '#111a2c'; g.fillRect(x, y, w, 66);
        g.strokeStyle = '#233554'; g.strokeRect(x, y, w, 66);
        g.fillStyle = '#94a9c9'; g.font = 'bold 11px sans-serif'; g.fillText(label, x + 10, y + 18);
        g.fillStyle = col; g.font = 'bold 20px monospace'; g.fillText(valText, x + 10, y + 42);
        g.fillStyle = '#1d2d4a'; g.fillRect(x + 10, y + 50, w - 20, 8);
        g.fillStyle = col; g.fillRect(x + 10, y + 50, Math.max(2, (w - 20) * Math.min(1, pct / 100)), 8);
        if (hitMark) {
          const hx = x + 10 + (w - 20) * (hitMark / 100);
          g.fillStyle = '#fb7185'; g.fillRect(hx - 1, y + 47, 3, 14);
        }
      };
      drawGauge(24, 68, 270, 'IMMUNITY SHIELD (BASELINE vs HIT 93.3%)', curB.eff_coverage_pct + '%', curB.eff_coverage_pct, '#f59e0b', 93.3);
      drawGauge(310, 68, 270, 'IMMUNITY SHIELD (HELPERS COUNTER-WAVE)', curH.eff_coverage_pct + '%', curH.eff_coverage_pct, '#34d399', 93.3);
      const averted = Math.max(0, Math.round(curB.cumulative_cases - curH.cumulative_cases));
      drawGauge(596, 68, 280, 'HELPERS SAVE (PREBUNK + CLINICS)', averted.toLocaleString() + ' averted', Math.min(100, (averted / 7800) * 100), '#22d3ee', 0);

      const cx = 66, cy = 166, cw = 804, ch = 282;
      g.fillStyle = '#111a2c'; g.fillRect(cx - 10, cy - 14, cw + 20, ch + 46);
      g.strokeStyle = '#233554'; g.strokeRect(cx - 10, cy - 14, cw + 20, ch + 46);
      const maxInc = Math.max(...base.map(p => p.new_cases));
      const xOf = w => cx + (w / 36) * cw;
      const yOf = v => cy + ch - (v / maxInc) * ch;

      for (let k = 0; k <= 4; k++) {
        const y = cy + ch - (k / 4) * ch;
        g.strokeStyle = 'rgba(148,169,201,0.16)'; g.beginPath(); g.moveTo(cx, y); g.lineTo(cx + cw, y); g.stroke();
        g.fillStyle = '#94a9c9'; g.font = '11px monospace'; g.fillText(String(Math.round((k / 4) * maxInc)), 20, y + 4);
      }

      const x4 = xOf(4);
      g.strokeStyle = '#34d399'; g.setLineDash([4, 4]); g.beginPath(); g.moveTo(x4, cy); g.lineTo(x4, cy + ch); g.stroke(); g.setLineDash([]);
      g.fillStyle = '#34d399'; g.font = 'bold 12px sans-serif';
      g.fillText('Wk 4: Prebunking + Restored Clinics', x4 + 6, cy + 16);

      g.strokeStyle = '#fb7185'; g.lineWidth = 3.2; g.setLineDash([7, 4]); g.beginPath();
      for (let w = 0; w <= week; w++) {
        const x = xOf(w), y = yOf(base[w].new_cases);
        if (w === 0) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.stroke(); g.setLineDash([]);
      g.fillStyle = '#fb7185'; g.beginPath(); g.arc(xOf(week), yOf(curB.new_cases), 5.5, 0, Math.PI * 2); g.fill();

      g.strokeStyle = '#34d399'; g.lineWidth = 3.4; g.beginPath();
      for (let w = 0; w <= week; w++) {
        const x = xOf(w), y = yOf(help[w].new_cases);
        if (w === 0) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.stroke();
      g.fillStyle = '#34d399'; g.beginPath(); g.arc(xOf(week), yOf(curH.new_cases), 5.5, 0, Math.PI * 2); g.fill();

      g.fillStyle = '#fb7185'; g.font = 'bold 13px sans-serif';
      g.fillText('--- Baseline ("Big Science" feared): ' + Math.round(curB.cumulative_cases).toLocaleString() + ' cum. cases · Rt=' + curB.disease_rt, cx + 10, cy + 40);
      g.fillStyle = '#34d399';
      g.fillText('─── Helpers Counter-Wave (Prebunk + Clinics): ' + Math.round(curH.cumulative_cases).toLocaleString() + ' cum. cases · Rt=' + curH.disease_rt, cx + 10, cy + 60);

      for (let w = 0; w <= 36; w += 6) {
        g.fillStyle = '#94a9c9'; g.font = '11px monospace'; g.fillText('Wk ' + w, xOf(w) - 12, cy + ch + 20);
      }

      g.fillStyle = '#94a9c9'; g.font = '11.5px sans-serif';
      g.fillText('Sources: Measles R0=15 (Guerra 2017) · US K-MMR 92.4% (CDC SchoolVaxView) · Prebunking (Roozenbeek 2022) · Dallas clinics Apr 2025 · Credit: Dr. Barbara Vreede', 24, 522);

      // Quantize inside Chromium (fast) and return compact base64
      const rgba = g.getImageData(0, 0, W, H).data;
      const n = W * H;
      const out = new Uint8Array(n);
      window._qcache = window._qcache || new Map();
      const cache = window._qcache;
      for (let i = 0; i < n; i++) {
        const r = rgba[i * 4], gr = rgba[i * 4 + 1], b = rgba[i * 4 + 2];
        const key = ((r >> 2) << 12) | ((gr >> 2) << 6) | (b >> 2);
        let best = cache.get(key);
        if (best === undefined) {
          let minD = 1e9; best = 0;
          for (let c2 = 0; c2 < 256; c2++) {
            const dr = r - palA[c2 * 3], dg = gr - palA[c2 * 3 + 1], db = b - palA[c2 * 3 + 2];
            const d = dr * dr + dg * dg + db * db;
            if (d < minD) { minD = d; best = c2; if (d === 0) break; }
          }
          cache.set(key, best);
        }
        out[i] = best;
      }
      let bin = '';
      for (let i = 0; i < n; i += 8192) bin += String.fromCharCode.apply(null, out.subarray(i, i + 8192));
      return btoa(bin);
    }, { week: wk, palA: palArr });
    framesIdx.push(Uint8Array.from(Buffer.from(b64, 'base64')));
  }
  await ctx2.close();
  await browser.close();

  const gifPath = path.join(EXPORTS, 'what-spreads-outbreak.gif');
  // Write GIF89a from pre-quantized index frames
  const chunks = [];
  const u16 = v => Buffer.from([v & 0xff, (v >> 8) & 0xff]);
  chunks.push(Buffer.from('GIF89a', 'ascii'), u16(900), u16(540), Buffer.from([0xf7, 0x00, 0x00]), Buffer.from(pal));
  chunks.push(Buffer.from([0x21, 0xff, 0x0b, ...Buffer.from('NETSCAPE2.0', 'ascii'), 0x03, 0x01, 0x00, 0x00, 0x00]));
  framesIdx.forEach((idx, fi) => {
    const delay = fi === framesIdx.length - 1 ? 140 : 13;
    chunks.push(Buffer.from([0x21, 0xf9, 0x04, 0x04, delay & 0xff, (delay >> 8) & 0xff, 0x00, 0x00]));
    chunks.push(Buffer.from([0x2c]), u16(0), u16(0), u16(900), u16(540), Buffer.from([0x00, 0x08]));
    const lzw = lzwEncode(idx, 8);
    for (let p = 0; p < lzw.length; p += 255) {
      const slice = lzw.subarray(p, Math.min(lzw.length, p + 255));
      chunks.push(Buffer.from([slice.length]), slice);
    }
    chunks.push(Buffer.from([0x00]));
  });
  chunks.push(Buffer.from([0x3b]));
  fs.writeFileSync(gifPath, Buffer.concat(chunks));
  console.log('wrote', gifPath, fs.statSync(gifPath).size, 'bytes', `(${framesIdx.length} frames)`);
})();
