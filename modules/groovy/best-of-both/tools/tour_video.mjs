// best-of-both: record the walkthrough (rows/walkthrough.csv) as an MP4 with the studio's own live sound.
// Video from Playwright's screen recorder, audio from the engine's MediaStream tap, muxed with ffmpeg.
import { createRequire } from 'node:module'; import path from 'node:path'; import fs from 'node:fs';
import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TMP = fs.mkdtempSync('/tmp/bob-tour-');
const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, recordVideo: { dir: TMP, size: { width: 1280, height: 800 } } });
const p = await ctx.newPage();
const t0 = Date.now();
await p.goto('file://' + path.join(ROOT, 'index.html'));
await p.waitForTimeout(500);
await p.evaluate(() => { const a = window.__GROOVY_APP__; a.store.setCell('song', { param: 'sound_enabled' }, 'value', '1'); a.audio.ensureContext(); a.audio.rebuildGraph(); });
const audioStart = await p.evaluate(() => {
  const a = window.__GROOVY_APP__;
  const rec = new MediaRecorder(a.audio.audioStream, { mimeType: 'audio/webm;codecs=opus' });
  window.__chunks = []; rec.ondataavailable = e => window.__chunks.push(e.data); rec.start(200); window.__rec = rec;
  a.bob.walkthrough('play');
  return Date.now();
});
const total = await p.evaluate(() => window.__GROOVY_APP__.store.tables.walkthrough.reduce((s, r) => s + Number(r.hold_sec || 3), 0));
await p.waitForTimeout(total * 1000 + 1200);
const b64 = await p.evaluate(async () => { window.__rec.stop(); await new Promise(r => setTimeout(r, 400)); const buf = await new Blob(window.__chunks).arrayBuffer(); let s = ''; const u = new Uint8Array(buf); for (let i = 0; i < u.length; i++) s += String.fromCharCode(u[i]); return btoa(s); });
fs.writeFileSync(path.join(TMP, 'audio.webm'), Buffer.from(b64, 'base64'));
const vid = await p.video().path();
await ctx.close(); await b.close();
const offset = ((audioStart - t0) / 1000).toFixed(2);
const out = path.join(ROOT, 'pictures', 'tour.mp4');
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', vid, '-itsoffset', offset, '-i', path.join(TMP, 'audio.webm'), '-map', '0:v', '-map', '1:a',
  '-ss', String(Math.max(0, offset - 0.3)), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '30', '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '128k', '-shortest', out]);
console.log('wrote', out, fs.statSync(out).size, 'bytes; audio offset', offset, 's');
