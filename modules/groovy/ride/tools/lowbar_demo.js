// Records the low-bar tools in use (paint steps, Euclid, the velocity lane, drag a note, Shift-click a chord) as a silent screen video.
// node tools/lowbar_demo.js groovy-daw.html pictures/s5-01   (writes pictures/s5-01.webm; tools/clip.sh-style ffmpeg makes the GIF/MP4)
const { chromium } = require('playwright'); const path = require('path'), fs = require('fs');
(async () => {
  const [page, out] = process.argv.slice(2), dir = fs.mkdtempSync('/tmp/lb-');
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 1000 }, recordVideo: { dir, size: { width: 1280, height: 1000 } } });
  const p = await ctx.newPage(); await p.goto('file://' + path.resolve(page)); await p.waitForSelector('body[data-ready]');
  const w = ms => p.waitForTimeout(ms), box = async s => (await p.$(s)).boundingBox();
  await p.evaluate(() => { DAW.seek(8.2); DAW.tab('e_step'); document.querySelector('#a-editor').scrollIntoView(); }); await w(700);
  const a = await box('.step[data-pitch="39"][data-step="0"]'), z = await box('.step[data-pitch="39"][data-step="15"]');
  await p.mouse.move(a.x + 8, a.y + 8); await w(300); await p.mouse.down(); for (let i = 0; i <= 30; i++) { await p.mouse.move(a.x + 8 + (z.x - a.x) * i / 30, a.y + 8); await w(25); } await p.mouse.up(); await w(500);
  await p.click('.srow b[data-drumrow="36"]'); await w(300); await p.click('button[data-patop="euclid"][data-arg="5/16"]'); await w(700);
  await p.click('button[data-patop="euclid"][data-arg="7/16"]'); await w(700); await p.click('button[data-patop="shift"][data-arg="1"]'); await w(600);
  const ln = await box('.lanebox .vlane'); await p.mouse.move(ln.x + 4, ln.y + 10); await p.mouse.down();
  for (let i = 0; i <= 40; i++) { await p.mouse.move(ln.x + 4 + (ln.width - 8) * i / 40, ln.y + ln.height * (.15 + .7 * Math.abs(Math.sin(i / 6)))); await w(20); } await p.mouse.up(); await w(600);
  await p.evaluate(() => { DAW.focus('keys'); DAW.seek(0.2); DAW.tab('e_roll'); }); await w(700);
  const nb = await box('.prow i[data-i]'); await p.mouse.move(nb.x + 3, nb.y + 3); await p.mouse.down(); await p.mouse.move(nb.x + 120, nb.y - 20, { steps: 20 }); await p.mouse.up(); await w(600);
  const rw = await box('.prow.inkey:not(.black)'); await p.keyboard.down('Shift'); await p.mouse.click(rw.x + rw.width * .85, rw.y + 3); await p.keyboard.up('Shift'); await w(900);
  await p.keyboard.press('?'); await w(1500); await p.keyboard.press('?'); await w(300);
  await p.evaluate(() => { DAW.focus('bass'); document.querySelector('[data-id="r_filt"] canvas').scrollIntoView({ block: 'center' }); }); await w(500);
  const fc = await box('[data-id="r_filt"] canvas'); await p.mouse.move(fc.x + 20, fc.y + 50); await p.mouse.down();
  for (let i = 0; i <= 30; i++) { await p.mouse.move(fc.x + 20 + i * 4, fc.y + 50 - i * 1.3); await w(25); } await p.mouse.up(); await w(500);
  await p.click('[data-id="t_abA"]'); await w(300); await p.evaluate(() => { DAW.set('strip.rev', 0.8, 'keys'); DAW.set('inst.cutoff', 5000, 'lead'); }); await w(300);
  await p.click('[data-id="t_abdiff"]'); await w(1800); await p.mouse.click(640, 200); await w(300);
  await p.evaluate(() => DAW.tab('e_route')); await w(600);
  const s1 = await box('.node.src[data-src="lead"] rect'), d1 = await box('.node.dst[data-dst="master"] rect');
  await p.mouse.move(s1.x + 20, s1.y + 10); await p.mouse.down(); await p.mouse.move(d1.x + 30, d1.y + 12, { steps: 25 }); await p.mouse.up(); await w(1500);
  await ctx.close(); await b.close(); const v = fs.readdirSync(dir).find(f => f.endsWith('.webm')); fs.copyFileSync(path.join(dir, v), out + '.webm'); console.log(out + '.webm');
})();
