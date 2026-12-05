// SPDX-License-Identifier: Apache-2.0
// Records Studio sessions in HD with sound. The screen comes from capture.js (lossless frames). The sound comes from
// the page: with sound on, feel.js logs every cue it plays, and FEEL.wav() renders that log with the same voices, so
// the soundtrack is what the page played, cue for cue. ffmpeg puts the two together.
//   node record_feel.js session     a long dashboard session in the default theme (slicers, cross-filter, a refusal,
//                                   hear-a-chart, snap pieces, Flows and its hybrids, themes per tile)
//   node record_feel.js 8bit        the same kind of session in the 8-bit theme, whose sounds are a small voice's play noises
//   node record_feel.js themes      every theme in turn on one dashboard
//   node record_feel.js toy         the Music toy: beats that are rows of notes, as a step mixer and as a flow
// Writes out/feel-<name>.mp4 (1920x1080, H.264 + AAC) and out/feel-<name>.wav.
const path = require('path'), fs = require('fs'), {spawnSync} = require('child_process');
const {open} = require('./capture');
const W = 1920, H = 1080;
const which = process.argv[2] || 'session';

async function begin(name, theme, opts){
  const url = 'file://' + path.resolve(__dirname, '..', 'studio.html') + '?cursor=1#dash';
  const cap = await open(url, {name: 'feel-' + name, W, H, settle: 1800});
  const p = cap.page;
  await p.evaluate(theme => { localStorage.clear(); const w = document.getElementById('welcome'); w && w.remove(); FEEL.setTheme(theme); FEEL.captions = true; FEEL.log.length = 0; }, theme);
  if (opts && opts.extras) await p.evaluate(() => { FEEL.setTrick('tile_notes', true); FEEL.setTrick('stream_auto', true); FEEL.log.length = 0; });
  await cap.move(1500, 420, 30); await p.evaluate(() => clearLinks()); await cap.wait(500);
  return cap;
}
// the sound of the take, cut to the frames
async function finish(cap, name, hold){
  const p = cap.page;
  const clock = await p.evaluate(() => Date.now() / 1000 - FEEL.now()); // the wall-clock second at which FEEL's clock read 0
  const f0 = cap.frames[0].t, f1 = cap.frames[cap.frames.length - 1].t + hold / 1000;
  const wav = await p.evaluate(([a, b]) => FEEL.wav(a, b), [f0 - clock, f1 - clock + .4]);
  const cues = await p.evaluate(() => FEEL.log.length);
  const dir = cap.dir; await cap.stop(hold);
  const out = path.join(__dirname, 'out'); fs.mkdirSync(out, {recursive: true});
  const wavFile = path.join(out, `feel-${name}.wav`), mp4 = path.join(out, `feel-${name}.mp4`);
  fs.writeFileSync(wavFile, Buffer.from(wav, 'base64'));
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', path.join(dir, 'list.txt'), '-i', wavFile, '-vf', 'fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'slow', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', mp4], {encoding: 'utf8'});
  if (r.status !== 0) console.log('ffmpeg', r.stderr);
  console.log(name, cues, 'cues in the soundtrack', mp4, (fs.statSync(mp4).size / 1e6).toFixed(1) + ' MB');
}
const el = async (p, sel, i = 0) => (await p.$$(sel))[i];
async function hwBar(p){ const bars = await p.$$('#tiles .tile[data-ti="0"] [data-dv][data-cfd="payer"][data-cfv="HW"]'); return bars[Math.floor(bars.length * .55)]; }
const gutter = async cap => { await cap.move(958, 300); }; // between the two tile columns, so the pointer crosses no field chip

// ---- the shared middle of a session: Dashboard, Build, Flows
async function dashboard(cap, o = {}){
  const p = cap.page;
  // sound on, from the header (the first thing you hear is the switch itself)
  await cap.click('#feelsound'); await cap.wait(900);
  // a slicer: the wave leaves the chip and lands on all four tiles, one note each
  await cap.click('[data-dsladd]'); await cap.wait(900);
  await cap.click('[data-dslpick="payer"]'); await cap.wait(800);
  await cap.click('.dsl-list [data-dslv="HW"]'); await cap.wait(1700);
  await cap.click('.dsl-list [data-dslv="EC"]'); await cap.wait(1700);
  await cap.move(1500, 150); await p.keyboard.press('Escape'); await cap.wait(900);
  // a click on a bar cross-filters the other tiles: payer and month
  await gutter(cap); await cap.click(await hwBar(p), {scroll: false, dy: 6}); await cap.wait(2600);
  // a specialty block: member months don't carry Specialty, so two tiles refuse, and say so
  await gutter(cap); const blk = await p.$('#tiles .tile[data-ti="1"] [data-cfd="specialty"]'), kb = await blk.boundingBox();
  await cap.click(blk, {scroll: false, dx: kb.width - 8, dy: kb.height * .5}); // clear of the block's label await cap.wait(1500);
  const badge = await p.$('#tiles .tile[data-ti="0"] [data-dslnot="cf"]'); if (badge){ await cap.glide(badge, {scroll: false}); await cap.wait(2200); }
  await p.keyboard.press('Escape'); await cap.wait(1300);
  // remove the slicer, then listen to a chart
  await cap.click('[data-dslx="payer"]'); await cap.wait(1500);
  await cap.click('#tiles .tile[data-ti="0"] [data-feeltile]'); await cap.wait(900);
  await cap.click('#feeltile [data-feelhear]'); await cap.move(1500, 150, 500); await cap.wait(o.hear || 4600);
}
async function build(cap){
  const p = cap.page;
  await cap.click('#tabs [data-tab="build"]'); await cap.wait(1400);
  // the sentence builds itself, piece by piece, then the chart draws
  await cap.click('#snapreplay'); await cap.wait(7200);
  // one more piece that fits
  await cap.click('.snapnext button'); await cap.wait(1500);
  // and one that can't: drag a field whose teeth don't fit, and the board refuses it, says why and offers the fix
  const no = await p.evaluate(() => { const pick = ['provider', 'specialty', ...FIELDS.map(f => f.id)].find(id => { const F = SNAP.fit(id); return F && !F.ok && !F.dup && (F.clashes || []).length; });
    if (!pick) return null; state.q = ''; state.open = {}; renderTree(); const el = document.querySelector(`#tree .obj[data-id="${pick}"]`); if (!el) return null; el.scrollIntoView({block: 'center'}); return pick; });
  if (no){ await cap.wait(500); await cap.glide(`#tree .obj[data-id="${no}"]`, {scroll: false}); await cap.wait(250); await p.mouse.down(); await cap.wait(120);
    const t = await (await p.$('#sh-rows')).boundingBox(); await cap.move(t.x + t.width * .5, t.y + t.height * .5, 900); await cap.wait(250); await p.mouse.up(); await cap.wait(3200);
    await cap.move(1500, 900, 400); await p.mouse.down(); await p.mouse.up(); await p.keyboard.press('Escape'); await cap.wait(700); }
  else console.log('no refusable piece found on this board');
  await cap.click('#pin'); await cap.wait(1800);
}
async function flows(cap, o = {}){
  const p = cap.page;
  await cap.click('#tabs [data-tab="flows"]'); await cap.wait(3200);
  // the same rows as a map, bubbles, a network, back to a Sankey: each change morphs, and the streams show direction
  for (const m of ['network', 'bubbles', 'sankey']){ await cap.click(`[data-flmode="${m}"]`); await cap.wait(2700); }
  // hover a band: its stream runs the way its members go; then pick it, and the linked charts follow
  const band = await p.evaluate(() => { const ls = [...document.querySelectorAll('.fl-canvas g.fl-links > path.fl-link')].filter(l => !l.style.pointerEvents && !l.classList.contains('back')); let best = null, w = 0; ls.forEach(l => { const c = FEEL.centre(l.getAttribute('d')); if (c && c.w > w){ w = c.w; best = l; } }); if (!best) return null; const g = best.getBoundingClientRect(); best.dataset.feelrec = '1'; return [g.left + g.width * .5, g.top + g.height * .5]; });
  if (band){ const pt = await p.evaluate(() => { const l = document.querySelector('.fl-link[data-feelrec="1"]'), c = document.createElementNS('http://www.w3.org/2000/svg', 'path'); c.setAttribute('d', FEEL.centre(l.getAttribute('d')).d); l.parentNode.appendChild(c); const q = c.getPointAtLength(c.getTotalLength() * .5), m = l.getScreenCTM(); c.remove(); return [q.x * m.a + m.e, q.y * m.d + m.f]; });
    await cap.move(pt[0], pt[1]); await cap.wait(1800); await p.mouse.down(); await cap.wait(60); await p.mouse.up(); await cap.wait(1600);
    await p.evaluate(() => { const t = document.querySelector('.fl-linked'); t && t.scrollIntoView({block: 'end', behavior: 'smooth'}); }); await cap.wait(2600);
    await p.keyboard.press('Escape'); await p.evaluate(() => document.querySelector('.fl-top').scrollIntoView({block: 'start', behavior: 'smooth'})); await cap.wait(1500); }
  // a hybrid: snap "Paid by payer" on and every node becomes a small bar chart on one scale
  await cap.click('[data-flmode="network"]'); await cap.wait(2400);
  const g = await p.$('.fl-board .chip[data-id="g_payer"]'); if (g){ await cap.click(g); await cap.wait(3200); }
  // members and dates: dots that move between the nodes, with the journey strip under them
  await cap.click('[data-flmode="dots"]'); await cap.wait(600);
  await cap.wait(o.dots || 6500); const pause = await p.$('.fl-play'); if (pause && /Pause/.test(await pause.getAttribute('aria-label') || '')){ await cap.click(pause); await cap.wait(700); }
  await cap.click('[data-flmode="sankey"]'); await cap.wait(2600);
  await cap.click('[data-flpin]'); await cap.wait(1600);
}
async function finale(cap, themes){
  const p = cap.page;
  await cap.click('#tabs [data-tab="dash"]'); await cap.wait(2200);
  // each tile can carry its own theme
  for (const [ti, th] of themes){ const b = await p.$(`#tiles .tile[data-ti="${ti}"] [data-feeltile]`); if (!b) continue; await cap.click(b); await cap.wait(800); await cap.click(`#feeltile [data-feelpick="${th}"]`); await cap.wait(1500); }
  await gutter(cap); await cap.click(await hwBar(p), {scroll: false, dy: 6}); await cap.wait(2800);
  await p.keyboard.press('Escape'); await cap.wait(1500);
}

const SCENES = {
  async session(){
    const cap = await begin('session', 'studio'); await cap.start(); await cap.wait(900);
    await dashboard(cap); await build(cap); await flows(cap); await finale(cap, [[1, 'amber'], [3, 'fuzzy']]);
    await finish(cap, 'session', 2200);
  },
  async '8bit'(){
    const cap = await begin('8bit', 'eightbit'); await cap.start(); await cap.wait(900);
    await dashboard(cap, {hear: 5200}); await build(cap); await flows(cap, {dots: 5000}); await finale(cap, [[1, 'arcade']]);
    await finish(cap, '8bit', 2200);
  },
  // the music toy: beats are rows of notes, played as a step mixer and drawn as a flow
  async toy(){
    const cap = await begin('toy', 'musictoy'); const p = cap.page; await cap.start(); await cap.wait(900);
    await cap.click('#feelsound'); await cap.wait(900);
    await cap.click('[data-toyplay]'); await cap.move(900, 880, 400); await cap.wait(6500);
    // mute the lead, bring it back, then write a snare into the beat: each click is a row
    await cap.click('[data-toymute="Lead"]'); await cap.wait(3800); await cap.click('[data-toymute="Lead"]'); await cap.wait(2200);
    for (const s of [4, 12]){ await cap.click(`.toy-cell[data-pad="snare"][data-step="${s}"]`); await cap.wait(900); }
    await cap.move(900, 880, 400); await cap.wait(5200);
    for (const beat of ['boombap', 'bossa', 'waltz', 'musicbox']){ await cap.move(1090, 104, 300); await p.selectOption('[data-toypat]', beat); await cap.wait(6200); }
    await cap.click('.toy-rows summary'); await cap.wait(3500);
    await cap.click('[data-toyplay]'); await cap.wait(1200);
    await finish(cap, 'toy', 1800);
  },
  async themes(){
    const cap = await begin('themes', 'studio'); const p = cap.page; await cap.start(); await cap.wait(700);
    await cap.click('#feelsound'); await cap.wait(700);
    const ids = await p.evaluate(() => FEEL.rows.themes.map(t => t.theme).filter(t => t !== 'studio'));
    for (const t of ids){
      await cap.click('#feelopen', {pause: 80}); await cap.wait(450);
      if (!(await p.evaluate(() => document.querySelector('#feelmenu details.feel-fun').open))){ await cap.click('#feelmenu details.feel-fun summary', {pause: 80}); await cap.wait(300); }
      await cap.click(`#feelmenu input[name=feeltheme][value="${t}"]`, {pause: 80}); await cap.wait(900);
      await p.keyboard.press('Escape'); await cap.wait(200);
      if (t === 'musictoy'){ await cap.click('[data-toyplay]', {pause: 80}); await cap.wait(4200); await cap.click('[data-toyplay]', {pause: 80}); await cap.wait(300); continue; }
      await cap.click(await hwBar(p), {scroll: false, dy: 6, pause: 80}); await cap.wait(1700);
      await p.keyboard.press('Escape'); await cap.wait(450);
    }
    await cap.click('#feelopen'); await cap.wait(600); await cap.click('#feelmenu input[name=feeltheme][value="studio"]'); await cap.wait(1200); await p.keyboard.press('Escape');
    await finish(cap, 'themes', 2000);
  },
};
(async () => { if (!SCENES[which]){ console.log('scenes:', Object.keys(SCENES).join(', ')); process.exit(1); } await SCENES[which](); })();
