// node tools/clip.js <page.html> <out-base> [seconds] [from-bar]
// Records the DAW playing (video) and renders the same bars offline (WAV),
// then tools/clip.sh muxes them. Sound comes from the rows, not from a mic.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [,, file, base, secs = '10', bar = '0'] = process.argv;
  const dir = path.dirname(base); fs.mkdirSync(dir, { recursive: true });
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir, size: { width: 1440, height: 900 } } });
  const t0 = Date.now();
  const p = await ctx.newPage();
  await p.goto('file://' + path.resolve(file));
  await p.waitForSelector('body[data-ready]');
  const wavB64 = await p.evaluate(async () => {
    const buf = await DAW.render(); await DAW.peaksFromRender();
    const blob = DAW.wav(buf); const ab = await blob.arrayBuffer();
    let s = ''; const u = new Uint8Array(ab); for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
    return btoa(s);
  });
  fs.writeFileSync(base + '.wav', Buffer.from(wavB64, 'base64'));
  const aoff = await p.evaluate(b => +b * DAW.spb() * 15 / DAW.S.song.tempo, bar);
  const startAt = await p.evaluate(b => { DAW.seek(+b); DAW.start(); return true; }, bar).then(() => (Date.now() - t0) / 1000);
  await p.waitForTimeout(+secs * 1000 + 300);
  const v = p.video(); await ctx.close(); await b.close();
  fs.renameSync(await v.path(), base + '.webm');
  fs.writeFileSync(base + '.json', JSON.stringify({ startAt, secs: +secs, bar: +bar, aoff }));
  console.log(base, startAt.toFixed(2));
})();
