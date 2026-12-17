// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Records clips/script.csv in each look (rows/looks.csv) with a simulated controller and the practice lines, so no
// microphone or pad is needed: node record_voice.js OUTDIR  ->  OUTDIR/voice-<look>/ frames + frames.txt (ffmpeg concat)
'use strict';
const fs = require('fs'), path = require('path');
const {chromium} = require('playwright');
const out = path.resolve(process.argv[2] || 'out');
const csv = t => { const [h, ...r] = t.trim().split('\n'); const k = h.split(','); return r.map(l => { const v = []; let q = false, c = ''; for (const ch of l) { if (ch === '"') q = !q; else if (ch === ',' && !q) { v.push(c); c = ''; } else c += ch; } v.push(c); return Object.fromEntries(k.map((x, i) => [x, v[i] || ''])); }); };
const STEPS = csv(fs.readFileSync(path.join(__dirname, 'clips', 'script.csv'), 'utf8'));
const LOOKS = csv(fs.readFileSync(path.join(__dirname, 'rows', 'looks.csv'), 'utf8')).map(r => r.look);
const PAD = `window.__pad = {connected: true, id: 'simulated pad', buttons: Array.from({length: 17}, () => ({pressed: false, value: 0})), axes: [0, 0, 0, 0]};
navigator.getGamepads = () => [window.__pad];
localStorage.setItem('derpy-voice-speak', 'off');`;
const IDX = {LB: 4, LT: 6};
(async () => {
  fs.mkdirSync(out, {recursive: true});
  const browser = await chromium.launch();
  for (const look of LOOKS) {
    const ctx = await browser.newContext({viewport: {width: 1280, height: 720}});
    await ctx.addInitScript(PAD);
    const page = await ctx.newPage();
    await page.goto('file://' + path.join(__dirname, 'demo.html') + '?practice=1&look=' + look);
    await page.evaluate(() => { dispatchEvent(new Event('gamepadconnected')); document.body.classList.add('bar-pinned'); });
    await page.waitForTimeout(400);
    const dir = path.join(out, 'voice-' + look); fs.mkdirSync(dir, {recursive: true});
    const cdp = await ctx.newCDPSession(page), frames = [];
    cdp.on('Page.screencastFrame', f => { const n = path.join(dir, String(frames.length).padStart(5, '0') + '.jpg'); fs.writeFileSync(n, Buffer.from(f.data, 'base64')); frames.push([n, f.metadata.timestamp]); cdp.send('Page.screencastFrameAck', {sessionId: f.sessionId}).catch(() => {}); });
    await cdp.send('Page.startScreencast', {format: 'jpeg', quality: 88, maxWidth: 1280, maxHeight: 720, everyNthFrame: 1});
    for (const s of STEPS) {
      if (s.do === 'button') { const [b, v] = s.arg.split(' '); await page.evaluate(([i, on]) => { window.__pad.buttons[i] = {pressed: on, value: on ? 1 : 0}; }, [IDX[b], v === '1']); }
      if (s.do === 'aim') await page.evaluate(id => { const R = VOICE.rows.looks.find(l => l.look === VOICE.look()), a = +R.arc_from, b = +R.arc_to, n = VOICE.ring.length, i = VOICE.ring.indexOf(id);
        const t = (a + (b - a) * (Math.abs(b - a) >= 360 ? i / n : (i + .5) / n)) * Math.PI / 180; window.__pad.axes = [0, 0, Math.cos(t), Math.sin(t)]; }, s.arg);
      if (s.do === 'stick') { const [x, y] = s.arg.split(' ').map(Number); await page.evaluate(([x, y]) => { window.__pad.axes = [0, 0, x, y]; }, [x, y]); }
      await page.waitForTimeout(+s.wait_ms);
    }
    await page.evaluate(() => { window.__pad.axes = [0, 0, 0, 0]; });
    await page.waitForTimeout(300);
    await cdp.send('Page.stopScreencast');
    const lines = frames.map(([n, t], i) => `file '${n}'\nduration ${((frames[i + 1] ? frames[i + 1][1] : t + .04) - t).toFixed(3)}`);
    fs.writeFileSync(path.join(dir, 'frames.txt'), lines.join('\n') + `\nfile '${frames[frames.length - 1][0]}'\n`);
    await ctx.close();
    console.log('recorded', look, frames.length, 'frames');
  }
  await browser.close();
})();
