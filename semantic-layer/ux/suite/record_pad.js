// Record a scripted game-controller session, with the drawn controller showing what is pressed, in either look:
//   node record_pad.js [OUT.mp4] [arcade|desk]   (default /mnt/project-files/studio-suite/pad-demo-<look>.mp4; needs playwright and ffmpeg)
// LB holds to talk (the voice kit, ../voice): what is said runs the suite object it names (voicehost.js).
// No real controller: navigator.getGamepads is a fake whose buttons and sticks this script moves over time, the way
// hands would (the sticks are steered toward their targets, never teleported). Frames are made by screenshot stepping:
// the page's clock (timers, requestAnimationFrame, performance.now) is Playwright's fake clock, moved on 1/30 s per frame,
// and CSS transitions are slowed to match how long a screenshot takes, so the video runs at true speed at 30 fps.
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs'), { execFileSync } = require('child_process');
const LOOK = process.argv[3] || 'arcade';
const OUT = process.argv[2] && process.argv[2] !== '-' ? process.argv[2] : '/mnt/project-files/studio-suite/pad-demo-' + LOOK + '.mp4';
const TMP = '/tmp/pad-demo-frames-' + LOOK;
const FAKE = (look) => {
  window.__pad = { connected: true, mapping: 'standard', id: 'demo pad', index: 0, timestamp: 0, axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })) };
  window.__padOn = false; navigator.getGamepads = () => window.__padOn ? [window.__pad] : [null, null, null, null];
  localStorage.setItem('suite.look', look);
  /* no microphone in a recording: a stand-in engine (the voice kit's own test hook) hears whatever the script puts in __say */
  window.__say = ''; window.VOICE_TEST_ENGINE = { id: 'recording', ready: () => Promise.resolve({ ok: true }), start: () => Promise.resolve(), stop: () => Promise.resolve(window.__say), abort() { } };
};
const A = 0, B = 1, X = 2, Y = 3, LB = 4, RB = 5, RT = 7, VIEW = 8, START = 9;

(async () => {
  fs.rmSync(TMP, { recursive: true, force: true }); fs.mkdirSync(TMP, { recursive: true });
  const b = await chromium.launch(), ctx = await b.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 }), p = await ctx.newPage();
  await p.addInitScript(FAKE, LOOK); await p.clock.install(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.resolve(__dirname, 'suite.html') + '?ds=school&viz=line&look=' + LOOK); await p.waitForTimeout(900);
  await p.evaluate(() => { document.body.classList.remove('menu-on');
    const c = document.createElement('div'); c.id = 'demosay'; c.style.cssText = 'position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:130;pointer-events:none;background:rgba(13,15,30,.86);color:#eef0ff;border:1px solid #38e1c4;box-shadow:0 0 14px rgba(56,225,196,.45);padding:6px 16px;border-radius:99px;font:600 15px "Trebuchet MS",system-ui,sans-serif;transition:opacity .25s;opacity:0';
    document.body.appendChild(c); });

  // ---- the camera: one screenshot per 1/30 s of page time
  const cdp = await ctx.newCDPSession(p); await cdp.send('Animation.enable'); await cdp.send('Animation.setPlaybackRate', { playbackRate: 0.5 });
  await p.clock.pauseAt(new Date(Date.now() + 1000));
  let n = 0; const t0 = Date.now(), FPS = 30;
  async function frame() { await p.clock.runFor(Math.round(1000 / FPS)); await p.screenshot({ path: path.join(TMP, 'f' + String(n).padStart(5, '0') + '.png') }); n++; }

  // ---- the hands
  async function W(ms) { for (let k = Math.max(1, Math.round(ms * FPS / 1000)); k > 0; k--) await frame(); }
  const say = t => (console.log((n / FPS).toFixed(1) + 's', t), 0) || p.evaluate(t => { const c = document.getElementById('demosay'); c.textContent = t; c.style.opacity = t ? 1 : 0; }, t);
  const set = (i, v) => p.evaluate(([i, v]) => { __pad.buttons[i] = { pressed: !!v, value: v ? 1 : 0 }; }, [i, v]);
  const tap = async (i, hold = 160) => { await set(i, 1); await W(hold); await set(i, 0); await W(200); };
  const axes = a => p.evaluate(a => { __pad.axes = a; }, a);
  const centre = async sel => { const r = await p.locator(sel).first().boundingBox(); return [r.x + r.width / 2, r.y + r.height / 2]; };
  async function steer(to, slow = 1) {   /* lean the left stick toward a point, easing off as it gets close */
    for (let k = 0; k < 400; k++) {
      const q = await p.evaluate(() => SUITE_PAD.pointer()), dx = to[0] - q.x, dy = to[1] - q.y, d = Math.hypot(dx, dy); if (d < 9) break;
      const m = Math.max(.6, Math.min(slow, d / 140)); await axes([dx / d * m, dy / d * m, 0, 0]); await frame();
    }
    await axes([0, 0, 0, 0]); await W(150);
  }
  async function wedge(label, run) {   /* lean the right stick at a wedge, hold, then let go (letting go runs it) or press A */
    const v = await p.evaluate(l => { const w = [...document.querySelectorAll('.ctx.radial .citem')].find(x => (x.dataset.act && x.dataset.act === l) || (x.querySelector('.cl') || x).textContent.indexOf(l) === 0); if (!w) return null; const dx = parseFloat(w.style.getPropertyValue('--dx')), dy = parseFloat(w.style.getPropertyValue('--dy')), m = Math.hypot(dx, dy); return [dx / m, dy / m]; }, label);
    if (!v) { console.log('no wedge', label); return; }
    for (const k of [.35, .7, 1]) { await axes([0, 0, v[0] * k, v[1] * k]); await W(66); }
    await W(380);
    if (run === 'A') { await tap(A); await axes([0, 0, 0, 0]); } else { await axes([0, 0, 0, 0]); }
    await W(450);
  }
  async function drag(from, to, msg) { await say(msg); await steer(await centre(from)); await W(150); await tap(A); await W(250); await steer(await centre(to), .9); await W(200); await tap(A); await W(700); }

  // 0. a controller wakes up
  await say('A game controller: the drawing bottom right lights up what the hands do'); await W(400);
  await p.evaluate(() => { __padOn = true; dispatchEvent(new Event('gamepadconnected')); }); await W(900);
  await steer([520, 380]); await W(150);
  // 1. Start: the top menu as a ring; pick a dataset
  await say('Start opens the top menu as a ring; the right stick picks'); await tap(START); await W(500);
  await wedge('Data'); await wedge('Choose a dataset', 'A'); await W(300);
  await say('Choosing a dataset: stick, then A'); await steer(await centre('.dscard:has-text("World health")')); await W(250); await tap(A); await W(1100);
  // 2. drag fields onto shelves with the stick and A
  await drag('#pane-fields .chip[data-field="babies_per_woman"]', '.shelf[data-slot="y"]', 'A picks a field up, the stick carries it, A drops it on Rows');
  await drag('#pane-fields .chip[data-field="decade"]', '.shelf[data-slot="color"]', 'Decade onto Colour');
  // 3. X: the ranked menu of a bar, as a ring
  await say('X on a mark: its ranked menu, as a ring'); await steer(await centre('#view .mk >> nth=1')); await W(300); await tap(X); await W(700);
  await wedge('keep', 'A'); await W(700);
  await say('View/Back undoes'); await tap(VIEW); await W(800);
  // 3b. LB: hold to talk; what is said runs the suite object it names, and the reply says what ran
  await say('Hold LB to talk: say what you want, the suite runs it and says what it did'); await p.evaluate(() => { __say = 'show me the bubbles'; }); await set(LB, 1); await W(1600); await set(LB, 0); await W(3000);
  await say('A dataset, a field or a menu item works too'); await p.evaluate(() => { __say = 'undo'; }); await set(LB, 1); await W(1000); await set(LB, 0); await W(2400);
  // 4. a second sheet, swap its view, RB between sheets
  await say('A new sheet, then swap its view from the Views panel (RT)'); await steer(await centre('#sheettabs .plus')); await tap(A); await W(700);
  await tap(RT); await W(600);
  const vz = await p.evaluate(() => { const cs = [...document.querySelectorAll('#pane-views .vcard[data-viz]')].map(c => c.dataset.viz).filter(v => v !== SUITE_APP.st.viz); return cs.includes('line') ? 'line' : cs[0]; });
  await drag('#pane-views .vcard[data-viz="' + vz + '"]', '#view', 'Carry a view card onto the canvas: the sheet swaps its view');
  await say('RB switches sheets'); await tap(RB); await W(1000); await tap(RB); await W(1000);
  // 5. Y: Use and Edit; a ring in Edit mode
  await say('Y switches to Edit mode: the ring offers editing'); await tap(Y); await W(600);
  await steer(await centre('#view .mk >> nth=0')); await tap(X); await W(1100); await tap(B); await W(400);
  await tap(Y); await W(600);
  await say('B closes, the mouse takes over whenever it moves'); await steer([640, 420]); await W(900); await say(''); await W(400);

  await b.close();
  const tmpOut = path.join(TMP, 'pad-demo-' + LOOK + '.mp4');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(TMP, 'f%05d.png'), '-vf', 'format=yuv420p', '-c:v', 'libx264', '-crf', '20', '-movflags', '+faststart', tmpOut]);
  fs.mkdirSync(path.dirname(OUT), { recursive: true }); fs.copyFileSync(tmpOut, OUT);
  console.log(n + ' frames, ' + (n / FPS).toFixed(1) + ' s at ' + FPS + ' fps (made in ' + ((Date.now() - t0) / 1000).toFixed(0) + ' s) -> ' + OUT + (errs.length ? '; page errors: ' + errs.join(' | ') : '; no page errors'));
})();
