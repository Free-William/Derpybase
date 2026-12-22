// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Zero-dependency 20-second animated GIF recorder for Derpy's Den (both looks: diorama + shadowbox).
// Uses headless Chrome CDP screenshots + pure Node PNG decoder + GIF89a LZW encoder.
// Usage: node modules/den/antigravity/record_clips.js
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const HERE = __dirname;
const SHOTS = path.join(HERE, 'shots');
const PAGE_URL = 'file:///' + path.join(HERE, 'index.html').replace(/\\/g, '/');

function findChrome() {
  const cands = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/google-chrome',
  ].filter(Boolean);
  for (const p of cands) if (fs.existsSync(p)) return p;
  throw new Error('Chrome not found');
}

// ---- Minimal 8-bit PNG decoder (handles Chrome's RGB/RGBA non-interlaced screenshots) ----
function decodePng(buf) {
  let off = 8;
  let w = 0, h = 0, bitDepth = 8, colorType = 6;
  const idats = [];
  while (off < buf.length) {
    const len = buf.readUInt32BE(off);
    const type = buf.toString('ascii', off + 4, off + 8);
    const data = buf.subarray(off + 8, off + 8 + len);
    if (type === 'IHDR') {
      w = data.readUInt32BE(0);
      h = data.readUInt32BE(4);
      bitDepth = data[8];
      colorType = data[9];
    } else if (type === 'IDAT') {
      idats.push(data);
    } else if (type === 'IEND') {
      break;
    }
    off += 12 + len;
  }
  if (bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) {
    throw new Error(`Unsupported PNG format bitDepth=${bitDepth} colorType=${colorType}`);
  }
  const bpp = colorType === 6 ? 4 : 3;
  const raw = zlib.inflateSync(Buffer.concat(idats));
  const stride = w * bpp;
  const pixels = Buffer.alloc(w * h * bpp);
  for (let y = 0; y < h; y++) {
    const filter = raw[y * (stride + 1)];
    const srcOff = y * (stride + 1) + 1;
    const dstOff = y * stride;
    for (let x = 0; x < stride; x++) {
      const a = x >= bpp ? pixels[dstOff + x - bpp] : 0;
      const b = y > 0 ? pixels[dstOff - stride + x] : 0;
      const c = (x >= bpp && y > 0) ? pixels[dstOff - stride + x - bpp] : 0;
      const val = raw[srcOff + x];
      let out;
      if (filter === 0) out = val;
      else if (filter === 1) out = (val + a) & 255;
      else if (filter === 2) out = (val + b) & 255;
      else if (filter === 3) out = (val + ((a + b) >> 1)) & 255;
      else {
        const p = a + b - c;
        const pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
        const pr = (pa <= pb && pa <= pc) ? a : (pb <= pc ? b : c);
        out = (val + pr) & 255;
      }
      pixels[dstOff + x] = out;
    }
  }
  return { w, h, bpp, pixels };
}

// ---- Fixed 256-color palette (6x6x6 RGB cube + 40 warm/indigo accents) & LZW GIF89a encoder ----
function buildPalette() {
  const pal = Buffer.alloc(256 * 3);
  let idx = 0;
  for (let r = 0; r < 6; r++) {
    for (let g = 0; g < 6; g++) {
      for (let b = 0; b < 6; b++) {
        pal[idx * 3] = Math.round(r * 255 / 5);
        pal[idx * 3 + 1] = Math.round(g * 255 / 5);
        pal[idx * 3 + 2] = Math.round(b * 255 / 5);
        idx++;
      }
    }
  }
  for (let i = 0; i < 40; i++) {
    const v = Math.round(i * 255 / 39);
    pal[idx * 3] = v;
    pal[idx * 3 + 1] = v;
    pal[idx * 3 + 2] = v;
    idx++;
  }
  return pal;
}

function quantizeFrame(img, outW, outH) {
  const out = new Uint8Array(outW * outH);
  const { w, h, bpp, pixels } = img;
  for (let y = 0; y < outH; y++) {
    const sy = Math.min(h - 1, Math.floor(y * h / outH));
    for (let x = 0; x < outW; x++) {
      const sx = Math.min(w - 1, Math.floor(x * w / outW));
      const p = (sy * w + sx) * bpp;
      const r = pixels[p], g = pixels[p + 1], b = pixels[p + 2];
      const ri = Math.round(r * 5 / 255);
      const gi = Math.round(g * 5 / 255);
      const bi = Math.round(b * 5 / 255);
      out[y * outW + x] = ri * 36 + gi * 6 + bi;
    }
  }
  return out;
}

function lzwEncode(indices, minCodeSize) {
  const clearCode = 1 << minCodeSize;
  const eoiCode = clearCode + 1;
  const bytes = [];
  let bitBuf = 0, bitCount = 0;
  const emit = (code, size) => {
    bitBuf |= code << bitCount;
    bitCount += size;
    while (bitCount >= 8) {
      bytes.push(bitBuf & 255);
      bitBuf >>= 8;
      bitCount -= 8;
    }
  };
  let codeSize = minCodeSize + 1;
  let nextCode = eoiCode + 1;
  let dict = new Map();
  const reset = () => {
    dict = new Map();
    codeSize = minCodeSize + 1;
    nextCode = eoiCode + 1;
  };
  emit(clearCode, codeSize);
  let prefix = indices[0];
  for (let i = 1; i < indices.length; i++) {
    const k = indices[i];
    const key = (prefix << 8) | k;
    const hit = dict.get(key);
    if (hit !== undefined) {
      prefix = hit;
    } else {
      emit(prefix, codeSize);
      if (nextCode < 4096) {
        dict.set(key, nextCode++);
        if (nextCode > (1 << codeSize) && codeSize < 12) codeSize++;
      } else {
        emit(clearCode, codeSize);
        reset();
      }
      prefix = k;
    }
  }
  emit(prefix, codeSize);
  emit(eoiCode, codeSize);
  if (bitCount > 0) bytes.push(bitBuf & 255);

  const blocks = [Buffer.from([minCodeSize])];
  for (let i = 0; i < bytes.length; i += 255) {
    const chunk = bytes.slice(i, i + 255);
    blocks.push(Buffer.from([chunk.length]), Buffer.from(chunk));
  }
  blocks.push(Buffer.from([0]));
  return Buffer.concat(blocks);
}

function encodeGif(w, h, frames, delayCs) {
  const pal = buildPalette();
  const chunks = [];
  // Header + Logical Screen Descriptor
  const hdr = Buffer.alloc(13);
  hdr.write('GIF89a', 0, 'ascii');
  hdr.writeUInt16LE(w, 6);
  hdr.writeUInt16LE(h, 8);
  hdr[10] = 0xF7; // global color table, 256 entries
  hdr[11] = 0;
  hdr[12] = 0;
  chunks.push(hdr, pal);
  // NETSCAPE2.0 loop extension (infinite loop)
  chunks.push(Buffer.from([0x21, 0xFF, 0x0B, 0x4E, 0x45, 0x54, 0x53, 0x43, 0x41, 0x50, 0x45, 0x32, 0x2E, 0x30, 0x03, 0x01, 0x00, 0x00, 0x00]));
  for (const frame of frames) {
    // Graphic Control Extension
    const gce = Buffer.alloc(8);
    gce[0] = 0x21; gce[1] = 0xF9; gce[2] = 0x04; gce[3] = 0x04;
    gce.writeUInt16LE(delayCs, 4);
    gce[6] = 0; gce[7] = 0;
    // Image Descriptor
    const imgd = Buffer.alloc(10);
    imgd[0] = 0x2C;
    imgd.writeUInt16LE(0, 1); imgd.writeUInt16LE(0, 3);
    imgd.writeUInt16LE(w, 5); imgd.writeUInt16LE(h, 7);
    imgd[9] = 0;
    chunks.push(gce, imgd, lzwEncode(frame, 8));
  }
  chunks.push(Buffer.from([0x3B])); // Trailer
  return Buffer.concat(chunks);
}

async function recordLook(look) {
  const chrome = findChrome();
  const prof = path.join(HERE, `.chrome-rec-${look}-${process.pid}`);
  const W = 960, H = 540, OUT_W = 640, OUT_H = 360;
  const proc = spawn(chrome, [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run',
    '--allow-file-access-from-files', '--disable-background-timer-throttling',
    `--window-size=${W},${H}`, '--remote-debugging-port=0', `--user-data-dir=${prof}`, 'about:blank',
  ], { stdio: ['ignore', 'pipe', 'pipe'] });

  let buf = '';
  const wsUrl = await new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error('Chrome timeout')), 15000);
    proc.stderr.on('data', d => {
      buf += d.toString();
      const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) { clearTimeout(t); resolve(m[1]); }
    });
  });
  const baseHttp = wsUrl.replace(/^ws:\/\//, 'http://').replace(/\/devtools\/browser\/.*$/, '');
  const target = (await (await fetch(baseHttp + '/json/list')).json()).find(t => t.type === 'page');
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let nextId = 1;
  const pend = new Map();
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pend.has(msg.id)) { pend.get(msg.id)(msg.result); pend.delete(msg.id); }
  };
  const send = (method, params = {}) => new Promise(res => { const id = nextId++; pend.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
  const evalJs = expr => send('Runtime.evaluate', { expression: expr, returnByValue: true });
  const wait = ms => new Promise(r => setTimeout(r, ms));

  try {
    await send('Page.enable');
    await send('Runtime.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await send('Page.navigate', { url: `${PAGE_URL}?look=${look}&idle_ms=60000` });
    await wait(700);

    // 50 frames @ 40cs (400ms) = 20.0 seconds exact clip duration
    const TOTAL = 50;
    const frames = [];
    for (let i = 0; i < TOTAL; i++) {
      if (i === 4) await evalJs(`window.DEN_API.focusRoom('study')`);
      if (i === 10) await evalJs(`window.DEN_API.openObjectPanel(window.DEN_ROWS.objects.find(o => o.id === 'painting-flow'))`);
      if (i === 16) await evalJs(`window.DEN_API.closePanel(); window.DEN_API.focusRoom('lounge')`);
      if (i === 20) await evalJs(`window.DEN_API.triggerDoorVisit()`);
      if (i === 27) await evalJs(`window.DEN_API.openDoor(window.DEN_ROWS.doors.find(d => d.label === 'B'))`);
      if (i === 33) await evalJs(`window.DEN_API.closeDoor(); window.DEN_API.focusRoom('garden')`);
      if (i === 38) await evalJs(`window.DEN_API.openObjectPanel(window.DEN_ROWS.objects.find(o => o.id === 'kettle'))`);
      if (i === 42) await evalJs(`window.DEN_API.closePanel(); window.DEN_API.enterScreensaver()`);
      if (i === 47) await evalJs(`window.DEN_API.wakeFromScreensaver(); window.DEN_API.focusRoom('lounge')`);
      await wait(160);
      const shot = await send('Page.captureScreenshot', { format: 'png' });
      const img = decodePng(Buffer.from(shot.data, 'base64'));
      frames.push(quantizeFrame(img, OUT_W, OUT_H));
    }

    fs.mkdirSync(SHOTS, { recursive: true });
    const outPath = path.join(SHOTS, `antigravity-${look}.gif`);
    const gifBuf = encodeGif(OUT_W, OUT_H, frames, 40); // 50 * 0.40s = 20.0s
    fs.writeFileSync(outPath, gifBuf);
    console.log(`WROTE ${outPath} (${(gifBuf.length / 1024).toFixed(1)} KB, ${frames.length} frames, 20.0s)`);
  } finally {
    try { ws.close(); } catch (e) {}
    try { proc.kill(); } catch (e) {}
    await wait(250);
    try { fs.rmSync(prof, { recursive: true, force: true }); } catch (e) {}
  }
}

(async () => {
  await recordLook('diorama');
  await recordLook('shadowbox');
})().catch(err => {
  console.error(err);
  process.exit(1);
});
