// SPDX-License-Identifier: Apache-2.0
// Records one gallery clip from its row in clips.json: the real page, driven by a short list of steps, captured as
// lossless frames (capture.js) and encoded to docs/images/<id>.gif.
//   node record_clip.js <id> [--root <checkout>]      root defaults to this repository; a clip of a feature still in
//   review names its branch in clips.json and is recorded from a checkout of that branch.
// pre: steps run before recording starts. Steps: ["wait", ms] · ["click", selector|{text}] · ["hover", selector] · ["move", x, y] · ["type", selector, text]
//        ["until", "js that turns true", maxMs] · ["scroll", y, ms] · ["eval", "js"] · ["drag", fromSelector, toSelector] · ["slide", rangeSelector, from 0..1, to 0..1, ms] · ["key", "Enter"]
const path = require('path'), fs = require('fs'), {execFileSync} = require('child_process');
const {open, FRAMES} = require('./capture');
const repo = path.resolve(__dirname, '..', '..', '..');
const clips = JSON.parse(fs.readFileSync(path.join(__dirname, 'clips.json'), 'utf8'));
const args = process.argv.slice(2), id = args[0], ri = args.indexOf('--root');
const clip = clips[id]; if (!clip) { console.error('no clip', id, 'in clips.json'); process.exit(2); }
const root = ri > 0 ? path.resolve(args[ri + 1]) : repo;
const find = async (p, s) => {
  if (typeof s === 'string') return p.$(s);
  const loc = p.locator(s.in || 'button, a, [role=tab], [role=button], summary, label, .tab, .chip').filter({hasText: s.text}).nth(s.nth || 0);
  return loc.elementHandle({timeout: 3000});
};
(async () => {
  if (clip.page[0] === '$') clip.page = process.env[clip.page.slice(1)] || '';   // a page served live, e.g. Derpy Home: DERPY_HOME_URL=http://127.0.0.1:8765/?t=...
  // query: "style=storyteller" opens the page in a work style (or any ?key=value) through capture.js's QUERY
  if (clip.query) process.env.QUERY = clip.query + (process.env.QUERY ? '&' + process.env.QUERY : '');
  const url = /^https?:/.test(clip.page) ? clip.page : 'file://' + path.join(root, clip.page.split('#')[0]) + (clip.page.includes('#') ? '#' + clip.page.split('#')[1] : '');
  const cap = await open(url, {name: id, W: clip.w || 1200, H: clip.h || 750, settle: clip.settle || 1500});
  const p = cap.page;
  const run = async steps => {
  for (const st of steps || []) {
      const [op, a, b] = st;
      try {
        if (op === 'wait') await cap.wait(a);
        else if (op === 'click') { const e = await find(p, a); if (!e) throw new Error('not found'); await cap.click(e, b || {}); }
        else if (op === 'hover') { const e = await find(p, a); if (!e) throw new Error('not found'); await cap.glide(e, b || {}); }
        else if (op === 'move') await cap.move(a, b);
        else if (op === 'type') { const e = await find(p, a); await cap.click(e); await p.keyboard.type(b, {delay: 45}); }
        else if (op === 'until') { const t0 = Date.now(); while (Date.now() - t0 < (b || 30000)) { if (await p.evaluate(a)) break; await cap.wait(200); } }
        else if (op === 'slide') { const [, sel, from, to, ms] = st; const n = Math.max(2, Math.round((ms || 3000) / 60));
          for (let i = 0; i <= n; i++) { await p.evaluate(([q, f]) => { const e = document.querySelector(q), lo = +e.min || 0, hi = +e.max || 100; e.value = Math.round(lo + (hi - lo) * f);
            e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }, [sel, from + (to - from) * i / n]); await cap.wait(60); } }
        else if (op === 'key') await p.keyboard.press(a);
        else if (op === 'scroll') { const n = Math.max(2, Math.round((b || 900) / 16)); const y0 = await p.evaluate(() => scrollY);
          for (let i = 1; i <= n; i++) { const k = i / n, e = k < .5 ? 4*k*k*k : 1 - Math.pow(-2*k + 2, 3) / 2; await p.evaluate(y => scrollTo(0, y), y0 + (a - y0) * e); await cap.wait(16); } }
        else if (op === 'eval') await p.evaluate(a);
        else if (op === 'drag') { const f = await find(p, a), t = await find(p, b); await cap.glide(f); await p.mouse.down(); await cap.wait(120);
          const tb = await t.boundingBox(); await cap.move(tb.x + tb.width / 2, tb.y + tb.height / 2, 900); await cap.wait(150); await p.mouse.up(); }
        else throw new Error('unknown step');
      } catch (e) { console.error('STEP FAILED', JSON.stringify(st), e.message.split('\n')[0]); process.exitCode = 1; }
    }
  };
  if (clip.setup) await p.evaluate(clip.setup);
  await run(clip.pre);   // steps taken before the recording starts, so the clip opens on the right view
  await cap.wait(400);
  if (clip.crop) await cap.cropTo(clip.crop, clip.pad || 0);
  await cap.move(clip.w ? clip.w - 30 : 1170, 60, 30);
  await cap.start(); await cap.wait(clip.lead ?? 700);
  await run(clip.steps);
  await cap.stop(clip.hold ?? 2200);
  if (cap.errs.length) console.error('page errors', cap.errs.slice(0, 3));
  const dir = path.join(FRAMES, id), out = path.join(repo, 'docs', 'images', (clip.out || id) + '.gif');
  const crop = fs.existsSync(path.join(dir, 'crop.txt')) ? 'crop=' + fs.readFileSync(path.join(dir, 'crop.txt'), 'utf8').trim() + ',' : '';
  const width = clip.width || 880, fps = clip.fps || 10, colours = clip.colours || 112;
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(dir, 'list.txt'), '-vf',
    `${clip.trim ? `trim=start=${clip.trim},setpts=PTS-STARTPTS,` : ''}fps=${fps},${crop}scale=${width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=${colours}:stats_mode=diff[p];[b][p]paletteuse=dither=${clip.dither || 'none'}:diff_mode=rectangle`, out]);
  console.log(out, (fs.statSync(out).size / 1e6).toFixed(2) + ' MB');
})();
