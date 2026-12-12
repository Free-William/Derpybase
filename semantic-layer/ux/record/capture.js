// SPDX-License-Identifier: Apache-2.0
// Shared capture helper for the README clips. It records the real page through Chromium's screencast as lossless
// PNG frames with their timestamps (no video codec in between, so text stays crisp and the GIF palette stays clean),
// and moves the mouse with ease-in-out so the pointer reads as a hand, not a robot.
//   const cap = await open(url, {name, W, H});  await cap.start();  ...drive cap.page...;  await cap.stop(holdMs)
// Frames land in frames/<name>/ with list.txt for ffmpeg's concat reader; encode with ./encode.sh <name>.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
async function open(url, {name, W = 1000, H = 625, settle = 800} = {}){
  // VW/VH (window size) override a recorder's own size, for work styles whose rooms need more of the page to show the chart
  if (process.env.VW) W = +process.env.VW;
  if (process.env.VH) H = +process.env.VH;
  const dir = path.join(__dirname, 'frames', name);
  fs.rmSync(dir, {recursive: true, force: true}); fs.mkdirSync(dir, {recursive: true});
  const browser = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const ctx = await browser.newContext({viewport: {width: W, height: H}, deviceScaleFactor: 1});
  const page = await ctx.newPage(); const errs = [];
  page.on('pageerror', e => errs.push(e.message));
  // QUERY="style=cockpit&adaptrest=400" opens the page in a work style (and any other ?key=value) without saving it,
  // so the same recorder can take the clip in another look or with the adaptive layer tuned for the take
  if (process.env.QUERY){ const [u, h] = url.split('#'); url = u + (u.includes('?') ? '&' : '?') + process.env.QUERY + (h != null ? '#' + h : ''); }
  await page.goto(url); await page.waitForTimeout(settle);
  const cdp = await ctx.newCDPSession(page);
  const frames = []; let on = false, pos = {x: W/2, y: H/2};
  cdp.on('Page.screencastFrame', f => {
    cdp.send('Page.screencastFrameAck', {sessionId: f.sessionId}).catch(() => {});
    if (!on) return;
    const file = String(frames.length).padStart(5, '0') + '.png';
    fs.writeFileSync(path.join(dir, file), Buffer.from(f.data, 'base64'));
    frames.push({file, t: f.metadata.timestamp});
  });
  const cap = {page, W, H, errs, frames, dir,
    async start(){ on = true; await cdp.send('Page.startScreencast', {format: 'png', everyNthFrame: 1}); await page.waitForTimeout(150);
      // ADAPT_AT=<ms> (with QUERY=...adaptlevel=off): the adaptive layer wakes that far into the take, so the clip shows
      // the "For this task" strip arriving for what is on the shelves instead of opening with it already there
      if (process.env.ADAPT_AT) setTimeout(() => page.evaluate(() => { if (window.ADAPT){ ADAPT.level('suggest'); ADAPT.think(); } }).catch(() => {}), +process.env.ADAPT_AT); },
    // eased pointer move; ms scales with distance unless given
    async move(x, y, ms){
      const d = Math.hypot(x - pos.x, y - pos.y); ms = ms ?? Math.min(1100, 260 + d * 1.1);
      const n = Math.max(2, Math.round(ms / 16)), from = {...pos};
      for (let i = 1; i <= n; i++){ const k = ease(i / n); await page.mouse.move(from.x + (x - from.x) * k, from.y + (y - from.y) * k); await page.waitForTimeout(16); }
      pos = {x, y};
    },
    async glide(sel, o = {}){
      const el = typeof sel === 'string' ? await page.$(sel) : sel;
      if (o.scroll !== false) await el.evaluate(e => e.scrollIntoView({block: 'nearest'}));
      const b = await el.boundingBox(); await cap.move(b.x + (o.dx ?? b.width * .4), b.y + (o.dy ?? b.height / 2), o.ms); return b;
    },
    async click(sel, o = {}){ await cap.glide(sel, o); await page.waitForTimeout(o.pause ?? 180); await page.mouse.down(); await page.waitForTimeout(60); await page.mouse.up(); },
    wait: ms => page.waitForTimeout(ms),
    // keep only this element's box (plus pad) in the encoded clip, at 1:1; encode.sh reads crop.txt
    async cropTo(sel, pad = 0){
      const b = await (await page.$(sel)).boundingBox();
      const x = Math.max(0, Math.floor(b.x - pad)), y = Math.max(0, Math.floor(b.y - pad));
      const w = Math.min(W - x, Math.ceil(b.width + 2 * pad)) & ~1, h = Math.min(H - y, Math.ceil(b.height + 2 * pad)) & ~1;
      fs.writeFileSync(path.join(dir, 'crop.txt'), `${w}:${h}:${x}:${y}`); return {x, y, w, h};
    },
    // hold = how long the last frame stays before the loop restarts
    async stop(hold = 2200){
      await page.waitForTimeout(250); on = false; await cdp.send('Page.stopScreencast'); const end = Date.now() / 1000;
      const L = []; for (let i = 0; i < frames.length; i++){
        // the last frame lasts until the take stopped, then the hold: a page that went still keeps its full length,
        // so takes of the same script stay the same length and tile in sync
        const d = i + 1 < frames.length ? frames[i + 1].t - frames[i].t : Math.max(0, end - frames[i].t) + hold / 1000;
        L.push(`file '${frames[i].file}'`, `duration ${Math.max(d, .001).toFixed(4)}`);
      }
      L.push(`file '${frames[frames.length - 1].file}'`);
      fs.writeFileSync(path.join(dir, 'list.txt'), L.join('\n') + '\n');
      await browser.close();
      const secs = Math.max(end, frames[frames.length - 1].t) - frames[0].t + hold / 1000;
      console.log(name, frames.length, 'frames', secs.toFixed(1) + ' s', errs.length ? errs : 'no page errors');
    }};
  return cap;
}
module.exports = { open, ease };
