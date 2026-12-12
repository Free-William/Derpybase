// SPDX-License-Identifier: Apache-2.0
// Two headline videos of the adaptive interface, in HD with the page's own (muted) sounds, made the same way as
// record_feel.js: lossless frames from capture.js, the soundtrack rendered from FEEL.log, ffmpeg puts them together.
//   node record_adaptive_videos.js people   "Your interface, your way": six people ask Studio the same question.
//                                            Each picks a work style (feel/work_styles.csv: room, theme, menus, shapes,
//                                            workspace), adds the same date, and the For this task strip
//                                            fills in that person's interface. It ends on all six side by side.
//   node record_adaptive_videos.js task     "It grows with the task": one session. Start from a data source, Focus
//                                            folds what the task doesn't need, each change of question brings its
//                                            tools with a reason and takes the old ones away, your × wins, a model
//                                            outside Studio is refused by the gates, the ledger undoes in one press,
//                                            the workspace map and X-ray show what is where and why.
// Writes out/adaptive-<name>.mp4 (1280x720, H.264 + AAC) and .wav. The 720p copies for sharing raise the muted
// soundtrack only to a -20 dB peak, as shrink_feel.sh does.
// The titles on screen are the recorder's own layer (#vtitle), not part of Studio.
const path = require('path'), fs = require('fs'), {spawnSync} = require('child_process');
const {open} = require('./capture');
const W = 1280, H = 720; // native 720p: headless screencast frames come at CSS size, so a device scale factor would not raise them
const which = process.argv[2] || 'people';
const URL0 = q => 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?adaptrest=700&adaptlevel=off' + (q || '') + '#build';

async function begin(name, q){
  const cap = await open(URL0(q), {name: 'adaptive-' + name, W, H, settle: 1800}), p = cap.page;
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove();
    ['derpy-adapt', 'derpy-style', 'derpy-feel'].forEach(k => { try { localStorage.removeItem(k); } catch (e) {} });
    switchTab('build'); FEEL.setStyle('studio'); Object.assign(state, {rows: [], vals: ['paid'], filters: [], viz: 'bars', wiring: false}); renderAll();
    FEEL.setSound(true); FEEL.captions = false;
    const s = document.createElement('style'); s.textContent = `
      #vtitle{position:fixed;left:50%;bottom:36px;transform:translate(-50%,12px);z-index:99999;pointer-events:none;opacity:0;
        transition:opacity .45s ease,transform .45s ease;background:rgba(20,22,30,.86);color:#fff;border-radius:14px;padding:12px 22px;
        font:600 22px/1.25 Inter,system-ui,sans-serif;text-align:center;box-shadow:0 10px 40px rgba(0,0,0,.25);max-width:900px}
      #vtitle small{display:block;font-weight:400;font-size:15px;opacity:.82;margin-top:6px}
      #vtitle.on{opacity:1;transform:translate(-50%,0)}
      #vtitle.big{bottom:auto;top:50%;transform:translate(-50%,-46%);font-size:38px;padding:26px 40px}
      #vtitle.big.on{transform:translate(-50%,-50%)}
      #vtitle.big small{font-size:19px}
      #vgrid{position:fixed;inset:0;z-index:99998;background:#14161e;display:grid;grid-template-columns:repeat(3,1fr);gap:12px;padding:22px 22px 100px;
        opacity:0;transition:opacity .6s ease}
      #vgrid.on{opacity:1} #vgrid figure{margin:0;color:#fff;font:600 15px Inter,system-ui,sans-serif}
      #vgrid img{width:100%;border-radius:10px;display:block;box-shadow:0 6px 24px rgba(0,0,0,.4);transform:scale(.96);opacity:0;transition:transform .5s ease,opacity .5s ease}
      #vgrid figure.on img{transform:none;opacity:1} #vgrid figcaption{margin-top:8px;opacity:.9}
      @media (prefers-reduced-motion: reduce){#vtitle,#vgrid,#vgrid img{transition:none}}`;
    document.head.appendChild(s); const t = document.createElement('div'); t.id = 'vtitle'; document.body.appendChild(t); });
  cap.title = async (text, sub, ms = 2600, big = false) => {
    await p.evaluate(([t, s, b]) => { const e = document.getElementById('vtitle'); e.className = b ? 'big' : ''; e.innerHTML = t + (s ? `<small>${s}</small>` : ''); requestAnimationFrame(() => e.classList.add('on')); }, [text, sub || '', big]);
    if (ms){ await cap.wait(ms); await cap.untitle(); }
  };
  cap.untitle = async () => { await p.evaluate(() => document.getElementById('vtitle').classList.remove('on')); await cap.wait(450); };
  cap.wake = () => p.evaluate(() => ADAPT.level('suggest'));
  await cap.move(870, 520, 30); await p.evaluate(() => FEEL.log.length = 0); await cap.wait(400);
  return cap;
}
async function finish(cap, name, hold){
  const p = cap.page;
  const clock = await p.evaluate(() => Date.now() / 1000 - FEEL.now());
  const f0 = cap.frames[0].t, f1 = cap.frames[cap.frames.length - 1].t + hold / 1000;
  const wav = await p.evaluate(([a, b]) => FEEL.wav(a, b), [f0 - clock, f1 - clock + .4]);
  const cues = await p.evaluate(() => FEEL.log.length);
  const dir = cap.dir; await cap.stop(hold);
  const out = path.join(__dirname, 'out'); fs.mkdirSync(out, {recursive: true});
  const wavFile = path.join(out, `adaptive-${name}.wav`), mp4 = path.join(out, `adaptive-${name}.mp4`);
  fs.writeFileSync(wavFile, Buffer.from(wav, 'base64'));
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(dir, 'list.txt'), '-i', wavFile, '-vf', 'fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'slow', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', mp4], {encoding: 'utf8'});
  if (r.status !== 0) console.log('ffmpeg', r.stderr);
  console.log(name, cues, 'cues', mp4, (fs.statSync(mp4).size / 1e6).toFixed(1) + ' MB', cap.errs.length ? cap.errs : '');
  return mp4;
}
function join(parts, name){
  const out = path.join(__dirname, 'out'), list = path.join(out, `adaptive-${name}.txt`), mp4 = path.join(out, `adaptive-${name}.mp4`);
  fs.writeFileSync(list, parts.map(f => `file '${f}'`).join('\n'));
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', mp4], {encoding: 'utf8'});
  if (r.status !== 0) console.log('ffmpeg join', r.stderr);
  console.log('joined', mp4, (fs.statSync(mp4).size / 1e6).toFixed(1) + ' MB');
}
// double-click a field in the object panel, the way a person adds it to the shelves
async function add(cap, id){ const p = cap.page;
  await p.evaluate(id => document.querySelector(`#tree .obj[data-id="${id}"]`).scrollIntoView({block: 'center'}), id); await cap.wait(250);
  const b = await cap.glide(`#tree .obj[data-id="${id}"]`, {dx: 60, scroll: false}); await cap.wait(300);
  await p.mouse.dblclick(b.x + 60, b.y + b.height / 2); await cap.wait(250); await p.evaluate(() => openDrawer(false)); await cap.move(1268, 640, 350); await untip(cap); await p.keyboard.press('Escape'); await cap.wait(150); }
const untip = cap => cap.page.evaluate(() => { try { clearTimeout(TIP.t); TIP.over = false; document.getElementById('tip').classList.remove('on'); if (state.drawer) openDrawer(false); } catch (e) {} });
// the first match that a person could see, scrolled into view; null if none
const vis = async (cap, sel) => { for (const e of await cap.page.$$(sel)){ const ok = await e.evaluate(el => { const r = el.getBoundingClientRect(); if (!r.width || !r.height || el.closest('[hidden]')) return false; el.scrollIntoView({block: 'nearest'}); return true; }); if (ok) return e; } return null; };
const rest = async (cap, ms) => { await cap.move(1268, 640); await untip(cap); await cap.wait(ms); await untip(cap); };

const PEOPLE = [
  ['learner', 'New to dashboards', 'Learner: the Field guide room on Chalkboard. Numbered steps, fields as cards with their meaning, every tool out and named.'],
  ['storyteller', 'Writing the quarterly story', 'Storyteller: the Storybook room on Paper. Chapters down the side, quiet lines, Focus folds the rest.'],
  ['cockpit', 'Power user, every panel in view', 'Cockpit: the Pilot room on Terminal. A tool rail, actions beside the thing, details open deep.'],
  ['tinkerer', 'Likes to build by hand', 'Tinkerer: the Workshop room on Amber. A workbench of slots, tools on a belt, menus as tiles.'],
  ['pasta', 'Here for lunch', 'Pasta bar: the Pasta room on Trattoria. Angel-hair wiring, bars as flat pasta, a menu of what is in play.'],
  ['bonkers', 'Way too far, on purpose', 'Bonkers: rainbow rivers for wiring, a ring menu, Focus. Everything still works.'],
];
const SCENES = {
  // each person is a fresh session (a new page), as they would be: the adaptive layer's memory of one person's
  // session (what left the strip and why) must not carry into the next. Segments are joined at the end.
  people: async () => {
    const shots = [], parts = [];
    for (let i = 0; i < PEOPLE.length; i++){
      const [style, who, what] = PEOPLE[i];
      const cap = await begin('people-' + i), p = cap.page;
      await cap.start(); await cap.wait(400);
      if (i === 0) await cap.title('Same question. Six people.', 'Each gets the interface they are comfortable in, and it still adapts to the task.', 3600, true);
      await cap.title(who, what, 0);
      await cap.click('#feelopen'); await cap.wait(650);
      await cap.glide(`#feelmenu input[name=feelstyle][value="${style}"]`, {dx: 30}); await cap.wait(350);
      await cap.click(`#feelmenu input[name=feelstyle][value="${style}"]`, {dx: 30, scroll: false}); await cap.wait(450);
      await p.keyboard.press('Escape'); await p.evaluate(() => { try { FEEL.openMenu(false); } catch (e) {} }); await cap.wait(900);
      await rest(cap, 400); await cap.untitle();
      await cap.wake(); await add(cap, 'month');
      await rest(cap, 2000);
      const copy = await p.$('#adstrip [data-adcopy="compare"] .adt');
      if (copy){ await cap.title('For this task: tools for a date arrive', 'Copies with a reason. Their homes stay put.', 0); await cap.glide(copy); await cap.wait(2200); await rest(cap, 500); await cap.untitle(); }
      else await cap.wait(1600);
      shots.push([who, (await p.screenshot({type: 'jpeg', quality: 72})).toString('base64')]);
      parts.push(await finish(cap, 'people-' + i, 300));
    }
    // the end card is its own small page (Studio's page is too heavy to fade six full-size shots smoothly)
    const dir = path.join(__dirname, 'frames', 'adaptive-endcard'); fs.mkdirSync(dir, {recursive: true});
    shots.forEach(([, b], i) => fs.writeFileSync(path.join(dir, `s${i}.jpg`), Buffer.from(b, 'base64')));
    fs.writeFileSync(path.join(dir, 'end.html'), `<!doctype html><meta charset="utf-8"><style>
      body{margin:0;background:#14161e;color:#fff;font-family:Inter,system-ui,sans-serif;height:100vh;overflow:hidden}
      .g{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding:20px 24px 0}
      figure{margin:0;opacity:0;transform:scale(.96);animation:in .5s ease forwards}
      img{width:100%;display:block;border-radius:8px;box-shadow:0 6px 24px rgba(0,0,0,.45)} figcaption{font:600 15px/1.3 inherit;margin-top:6px;opacity:.9}
      .t{position:absolute;left:24px;right:24px;bottom:22px;opacity:0;animation:in .6s ease 2.6s forwards}
      .t b{display:block;font-size:27px;line-height:1.2} .t span{display:block;font-size:16px;opacity:.8;margin-top:8px}
      @keyframes in{to{opacity:1;transform:none}}
      @media (prefers-reduced-motion: reduce){figure,.t{animation-duration:.01s}}</style>
      <div class="g">${shots.map(([w], i) => `<figure style="animation-delay:${.3 + i * .4}s"><img src="s${i}.jpg" alt=""><figcaption>${w}</figcaption></figure>`).join('')}</div>
      <div class="t"><b>Same rows, same answer, six interfaces</b><span>A work style is one row in feel/work_styles.csv: a room, a theme, menus, drill depth, shapes, a workspace.</span></div>`);
    const end = await open('file://' + path.join(dir, 'end.html'), {name: 'adaptive-people-end', W, H, settle: 300});
    await end.start(); await end.page.waitForTimeout(6800);
    const edir = end.dir; await end.stop(4200);
    const emp4 = path.join(__dirname, 'out', 'adaptive-people-end.mp4');
    const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(edir, 'list.txt'), '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-vf', 'fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'slow', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', emp4], {encoding: 'utf8'});
    if (r.status !== 0) console.log('ffmpeg end', r.stderr);
    parts.push(emp4);
    join(parts, 'people');
  },
  task: async () => {
    const cap = await begin('task'), p = cap.page;
    await cap.start(); await cap.wait(600);
    await cap.title('It grows with the task', 'One session in DERPYBase Studio. Nothing moves without a reason, and one press undoes.', 3600, true);
    if (process.env.DEBUG) console.log('step 1');
    // 1. start from a source
    await cap.title('Start from a data source', 'Studio builds a first view from it', 0);
    await cap.click('#adtab'); await cap.wait(900);
    await cap.click('#adbar .adsrcbtn'); await cap.wait(1500);
    await cap.glide('#adsrc [data-adsrc="claim_event"]'); await cap.wait(900);
    await p.mouse.down(); await cap.wait(60); await p.mouse.up(); await cap.wait(2400);
    await cap.untitle();
    if (process.env.DEBUG) console.log('step 2');
    // 2. Focus, chosen with a ghost of what it folds
    await cap.title('Focus folds what this task does not need', 'You choose it. Studio never folds a tool by itself.', 0);
    const ws = await p.$('#adbar [data-adws="focus"]');
    if (!ws || !(await ws.isVisible())){ await cap.click('#adtab'); await cap.wait(900); }
    await p.evaluate(() => { const b = document.querySelector('#adbar [data-adws="focus"]'); b && b.scrollIntoView({block: 'nearest'}); }); await cap.wait(200);
    await cap.glide('#adbar [data-adws="focus"]'); await cap.wait(2000);
    await p.mouse.down(); await cap.wait(60); await p.mouse.up(); await cap.wait(1600);
    await cap.untitle();
    if (process.env.DEBUG) console.log('step 3');
    // 3. the question changes shape: a date
    await p.evaluate(() => { ADAPT.level('off'); Object.assign(state, {rows: [], vals: ['paid'], filters: [], viz: 'bars'}); renderAll(); }); await cap.wait(500);
    await cap.wake();
    await cap.title('Add a date, and date tools arrive', 'Copies on the For this task strip. Their homes stay put.', 0);
    await add(cap, 'month'); await rest(cap, 2600);
    await cap.glide('#adstrip [data-adcopy="compare"]'); await cap.wait(1900);
    await cap.untitle();
    if (process.env.DEBUG) console.log('step 4');
    // 4. swap the date for a payer: the date's tools leave with their reason, Top N comes
    await cap.title('Change the question, and the strip follows', 'The date tools leave, saying why. A category brings Top N.', 0);
    await cap.click('#sh-rows [data-rm="month"]'); await cap.wait(500);
    await add(cap, 'payer'); await rest(cap, 2800);
    await cap.untitle();
    if (process.env.DEBUG) console.log('step 5');
    // 5. a ratio brings wiring lines
    await cap.title('A ratio brings the wiring lines', 'So you can see what PMPM is made of', 0);
    await add(cap, 'pmpm'); await rest(cap, 2800);
    await cap.untitle();
    if (process.env.DEBUG) console.log('step 6');
    // 6. yours wins
    const x = await vis(cap, '#adstrip [data-addismiss="topn"]');
    if (x){ await cap.title('Say no once, and it stays away', 'Your × is a row too', 0); await cap.click(x); await cap.wait(1800); await cap.untitle(); }
    if (process.env.DEBUG) console.log('step 7');
    // 7. a model outside Studio asks for changes, with the Tools bar open on its ledger
    const bar = async () => { if (!(await p.evaluate(() => ADAPT.S.open))){ await cap.click('#adtab'); await cap.wait(900); } };
    await bar();
    await cap.title('A model outside Studio asks for changes', 'Every ask is a row, checked by gates before anything moves', 0);
    await p.evaluate(() => { const d = document.getElementById('adledger'); if (d){ d.open = true; d.scrollIntoView({block: 'center'}); } }); await cap.wait(900);
    const ask = (pr, ms) => p.evaluate(pr => ADAPT.propose(pr, 'outside'), pr).then(() => cap.wait(ms));
    await ask({changes: [{op: 'fold', tool: 'calc'}], reason: 'Tidy the view bar', signals: ['always']}, 2600);
    await ask({changes: [{op: 'fold', tool: 'labels'}], reason: 'Data labels are rarely used', signals: ['always']}, 2600);
    await ask({changes: [{op: 'add', tool: 'table'}], reason: 'The numbers behind PMPM are worth a look', signals: ['category']}, 2400);
    await cap.untitle();
    await cap.title('Two refused by the gates, with their reasons. One let through.', 'Moving a home breaks Steady. Folding data labels breaks the parity floor.', 3400);
    if (process.env.DEBUG) console.log('step 8');
    // 8. undo in one press: the last change the model made
    const u = await vis(cap, '#adledger [data-adundo]');
    if (u){ await cap.title('One press undoes it', '', 0); await cap.click(u); await cap.wait(2000); await cap.untitle(); }
    if (process.env.DEBUG) console.log('step 9', !!u);
    // 9. the map and X-ray
    const z = await vis(cap, '#adbar [data-adzoom="map"]');
    if (z){ await cap.title('See where every tool lives', 'The workspace map: homes, the strip, the Tools bar', 0); await cap.click(z); await cap.wait(600); await p.evaluate(() => { const m = document.getElementById('admap'); m && m.scrollIntoView({block: 'center', behavior: 'smooth'}); }); await cap.wait(2800); await cap.untitle(); }
    const xr = await vis(cap, '#adbar [data-adxray]');
    if (xr){ await cap.title('X-ray: why each thing is where it is', '', 0); await cap.click(xr); await cap.wait(2800); await cap.click(xr); await cap.wait(500); await cap.untitle(); }
    { const g = await vis(cap, '#adbar [data-adzoom="grid"]'); if (z && g){ await cap.click(g); await cap.wait(700); } }
    if (process.env.DEBUG) console.log('end', !!z, !!xr);
    await cap.title('An interface that fits the person and the task', 'Workspaces, rules and gates are rows: semantic-layer/ux/adapt/', 3800, true);
    await finish(cap, 'task', 1500);
  },
};
(async () => { await SCENES[which](); })();
