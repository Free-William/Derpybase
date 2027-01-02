// node tools/demo.js <groovy-daw.html> <out-base> <scenario>
// Records one stage-2 idea in use, screen plus what the engine plays (DAW.hear), muxed to <out-base>.mp4 and a GIF.
// Scenarios: sketch (draw a melody on the Lead), highway (watch the Lead fall to the line), stage (the visualiser).
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
(async () => {
  const [,, file, base, scen] = process.argv; const dir = fs.mkdtempSync('/tmp/demo-');
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, recordVideo: { dir, size: { width: 1440, height: 900 } } });
  const t0 = Date.now(), p = await ctx.newPage();
  await p.goto('file://' + path.resolve(file)); await p.waitForSelector('body[data-ready]');
  await p.evaluate(async s => { await DAW.peaksFromRender(); DAW.focus('lead'); DAW.seek(8); DAW.st.loop = true; DAW.song.loop_start = 8; DAW.song.loop_end = 12;
    DAW.tab({ sketch: 'e_sketch', highway: 'e_high', stage: 'e_stage' }[s]); }, scen);
  await p.waitForTimeout(400);
  const vStart = await p.evaluate(() => { window.__rec = DAW.hear(); DAW.start(); return 1; }).then(() => (Date.now() - t0) / 1000);
  if (scen === 'sketch') { await p.waitForTimeout(1500); const bx = await (await p.$('.grid.sketch canvas')).boundingBox(); await p.mouse.move(bx.x + 12, bx.y + bx.height * .75); await p.mouse.down();
    for (let i = 0; i <= 40; i++) { await p.mouse.move(bx.x + 12 + i * (bx.width - 24) / 40, bx.y + bx.height * (.75 - .5 * Math.abs(Math.sin(i / 40 * Math.PI * 1.5)))); await p.waitForTimeout(40); }
    await p.mouse.up(); await p.waitForTimeout(6500); }
  else await p.waitForTimeout(9000);
  const b64 = await p.evaluate(async () => { const bl = await window.__rec.stop(); const u = new Uint8Array(await bl.arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); });
  const v = p.video(); await ctx.close(); await b.close(); fs.writeFileSync(dir + '/a.webm', Buffer.from(b64, 'base64'));
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-ss', String(vStart), '-i', await v.path(), '-i', dir + '/a.webm', '-map', '0:v', '-map', '1:a', '-vf', 'scale=960:-2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '30', '-c:a', 'aac', '-b:a', '96k', '-shortest', base + '.mp4']);
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-ss', String(vStart + 1), '-t', '5', '-i', await v.path(), '-vf', 'fps=8,crop=1100:360:0:230,scale=660:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse', base + '.gif']);
  console.log(base);
})();
