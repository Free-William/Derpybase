// SPDX-License-Identifier: Apache-2.0
// Records the switchboard page as HD video with its own sound. Chromium's screencast gives lossless-ish frames
// with timestamps; the page logs every sound it plays (SND.log); afterwards the same voices are rendered offline
// (window.renderSound) into a WAV that lines up with the frames, and ffmpeg muxes the two into an MP4.
//   node record.js <switchboard.html> <outdir> [night|closeup|both]
// Headless Chromium draws no pointer, so the page gets a drawn one (a hand-sized dot with a click ring).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [page_, outdir, which = 'both'] = process.argv.slice(2);
const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
const POINTER = `addEventListener('DOMContentLoaded',()=>{const d=document.createElement('div');d.id='rec-pointer';
 d.style.cssText='position:fixed;left:0;top:0;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;background:rgba(31,26,20,.78);border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.35);z-index:99;pointer-events:none;transition:transform .12s';
 document.body.appendChild(d);addEventListener('mousemove',e=>{d.style.left=e.clientX+'px';d.style.top=e.clientY+'px'},true);
 addEventListener('mousedown',e=>{d.style.transform='scale(.75)';const r=document.createElement('div');r.style.cssText='position:fixed;left:'+e.clientX+'px;top:'+e.clientY+'px;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;border:2px solid #c2410c;z-index:98;pointer-events:none';document.body.appendChild(r);r.animate([{transform:'scale(1)',opacity:1},{transform:'scale(3.4)',opacity:0}],{duration:520,easing:'ease-out'}).onfinish=()=>r.remove()},true);
 addEventListener('mouseup',()=>d.style.transform='',true)});`;

async function clip(name, {W, H, dsf}, script){
  const frames = path.join(outdir, 'frames-' + name); fs.rmSync(frames, {recursive: true, force: true}); fs.mkdirSync(frames, {recursive: true});
  const browser = await chromium.launch({args: ['--autoplay-policy=no-user-gesture-required']});
  const ctx = await browser.newContext({viewport: {width: W, height: H}, deviceScaleFactor: dsf});
  await ctx.addInitScript(() => { localStorage.setItem('sb-sound', 'on'); localStorage.removeItem('sb-coached'); });
  await ctx.addInitScript(POINTER);
  const page = await ctx.newPage(); const errs = [];
  page.on('pageerror', e => errs.push(e.message));
  await page.goto('file://' + path.resolve(page_)); await page.waitForTimeout(900);
  const cdp = await ctx.newCDPSession(page); const shots = []; let on = false, pos = {x: W/2, y: H*.7};
  cdp.on('Page.screencastFrame', f => {
    cdp.send('Page.screencastFrameAck', {sessionId: f.sessionId}).catch(() => {});
    if (!on) return; const file = String(shots.length).padStart(5, '0') + '.jpg';
    fs.writeFileSync(path.join(frames, file), Buffer.from(f.data, 'base64')); shots.push({file, t: f.metadata.timestamp});
  });
  const cam = {page, W, H,
    wait: ms => page.waitForTimeout(ms),
    async move(x, y, ms){ const d = Math.hypot(x - pos.x, y - pos.y); ms = ms ?? Math.min(1100, 280 + d); const n = Math.max(2, Math.round(ms / 16)), from = {...pos};
      for (let i = 1; i <= n; i++){ const k = ease(i / n); await page.mouse.move(from.x + (x - from.x) * k, from.y + (y - from.y) * k); await page.waitForTimeout(16); } pos = {x, y}; },
    async to(sel, dx = .5, dy = .5, ms){ const b = await (await page.$(sel)).boundingBox(); await cam.move(b.x + b.width * dx, b.y + b.height * dy, ms); return b; },
    async click(sel, dx, dy){ await cam.to(sel, dx, dy); await page.waitForTimeout(160); await page.mouse.down(); await page.waitForTimeout(70); await page.mouse.up(); },
    async key(k, hold = 0){ await page.keyboard.press(k); if (hold) await page.waitForTimeout(hold); },
    // smooth scroll so the element's top sits just under the sticky clock
    async scrollTo(sel, ms = 1400, off = 86){ const y0 = await page.evaluate(() => scrollY), y1 = await page.evaluate(([s, o]) => document.querySelector(s).getBoundingClientRect().top + scrollY - o, [sel, off]);
      const n = Math.round(ms / 16); for (let i = 1; i <= n; i++){ const k = ease(i / n); await page.evaluate(y => scrollTo(0, y), y0 + (y1 - y0) * k); await page.waitForTimeout(16); } },
  };
  await page.mouse.move(pos.x, pos.y);
  on = true; await cdp.send('Page.startScreencast', {format: 'jpeg', quality: 92, maxWidth: W * dsf, maxHeight: H * dsf, everyNthFrame: 1}); await page.waitForTimeout(200);
  await script(cam);
  await page.waitForTimeout(400); on = false; await cdp.send('Page.stopScreencast');
  const t0 = shots[0].t, secs = shots[shots.length - 1].t - t0 + .5;
  const log = (await page.evaluate(() => SND.log)).map(e => ({...e, t: e.t - t0}));
  const wav = await page.evaluate(([l, s]) => renderSound(l, s), [log, secs]);
  fs.writeFileSync(path.join(frames, 'sound.wav'), Buffer.from(wav, 'base64'));
  const L = []; shots.forEach((s, i) => { L.push(`file '${s.file}'`, `duration ${Math.max(.001, (i + 1 < shots.length ? shots[i + 1].t - s.t : .5)).toFixed(4)}`); });
  L.push(`file '${shots[shots.length - 1].file}'`); fs.writeFileSync(path.join(frames, 'list.txt'), L.join('\n') + '\n');
  await browser.close();
  const mp4 = path.join(outdir, `switchboard-${name}.mp4`);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(frames, 'list.txt'), '-i', path.join(frames, 'sound.wav'),
    '-vf', `fps=30,scale=${W*dsf}:${H*dsf}:flags=lanczos,format=yuv420p`, '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high',
    '-af', 'volume=9dB,alimiter=limit=0.95', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', mp4]);
  console.log(name, shots.length, 'frames,', secs.toFixed(1), 's,', log.length, 'sounds,', errs.length ? errs : 'no page errors', '->', mp4);
}

// The whole night, at 1080p: replay it with sound, and let the camera walk the page while it happens.
const night = async c => {
  await c.wait(1600);                                   // the coach mark says what to do
  await c.click('#play'); await c.wait(9000);           // the village wakes: packets fly to the square, homes ping
  await c.scrollTo('#boxes', 1500, 150); await c.move(c.W * .5, c.H * .55); await c.wait(7000);   // the boxes, pulses and the bus
  await c.scrollTo('#board', 1500, 120); await c.wait(13000);  // work cards slide between columns, flash, shake when held
  await c.scrollTo('#villagewrap', 1500, 110); await c.wait(9000);
  await c.wait(1500);
  const b = await c.to('#marks', .62, .5, 900); await c.wait(700);   // the timeline: click a moment to jump back to it
  await c.page.mouse.down(); await c.page.mouse.up(); await c.wait(1200);
  for (let i = 0; i < 4; i++) await c.key('ArrowRight', 650);
  await c.key('End', 1400);
};
// A closer look: stepping the clock by hand, the board and the log, speed, keys and the sound switch.
const closeup = async c => {
  await c.wait(800); await c.click('#play'); await c.wait(400); await c.click('#play');   // dismiss the coach, pause
  await c.key('Home', 600);
  await c.scrollTo('#board', 1200, 112);
  for (let i = 0; i < 18; i++) await c.key('ArrowRight', 750);                // one moment at a time
  await c.click('#spd'); await c.click('#spd'); await c.wait(300);            // 4x
  await c.to('#play'); await c.key(' '); await c.wait(6500);                  // zip through the rest of the night
  await c.scrollTo('#villagewrap', 1200, 110); await c.key('Home', 300); await c.click('#spd'); await c.key(' '); await c.wait(9000);
  await c.click('#snd'); await c.wait(1600); await c.click('#snd'); await c.wait(2400);   // sound off, then on
  await c.key('?', 2600); await c.key('Escape', 600);
  await c.key(' '); await c.wait(500);
};
(async () => {
  fs.mkdirSync(outdir, {recursive: true});
  if (which === 'night' || which === 'both') await clip('night', {W: 1440, H: 810, dsf: 4/3}, night);
  if (which === 'closeup' || which === 'both') await clip('closeup', {W: 1280, H: 720, dsf: 1.5}, closeup);
})();
