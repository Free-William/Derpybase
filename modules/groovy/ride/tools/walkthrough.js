// node tools/walkthrough.js <groovy-daw.html> <out-base>
// Plays the page's walkthrough rows (rows/daw/playback.csv) in real time, recording the screen and what the engine
// plays (DAW.hear), then muxes <out-base>.mp4. The MP4 is only an export: the walkthrough itself is the rows.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
(async () => {
  const [,, file, base] = process.argv;
  const dir = fs.mkdtempSync('/tmp/wt-');
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir, size: { width: 1440, height: 900 } } });
  const t0 = Date.now(), p = await ctx.newPage();
  await p.goto('file://' + path.resolve(file)); await p.waitForSelector('body[data-ready]');
  await p.evaluate(() => DAW.peaksFromRender()); await p.waitForTimeout(500);
  const end = await p.evaluate(() => DAW.playback.end);
  const vStart = await p.evaluate(() => { window.__rec = DAW.hear(); DAW.playback.play(); return true; }).then(() => (Date.now() - t0) / 1000);
  await p.waitForFunction(() => !DAW.playback.on, null, { timeout: (end + 20) * 1000, polling: 250 });
  const b64 = await p.evaluate(async () => { const blob = await window.__rec.stop(); const u = new Uint8Array(await blob.arrayBuffer()); let s = '';
    for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); });
  const v = p.video(); await ctx.close(); await b.close();
  fs.writeFileSync(dir + '/a.webm', Buffer.from(b64, 'base64'));
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-ss', String(vStart), '-i', await v.path(), '-i', dir + '/a.webm', '-map', '0:v', '-map', '1:a',
    '-vf', 'scale=1280:-2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '28', '-c:a', 'aac', '-b:a', '128k', '-shortest', base + '.mp4']);
  console.log(base + '.mp4', end, vStart.toFixed(2));
})();
