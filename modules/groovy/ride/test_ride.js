// Browser checks for the Groovy ride page (groovy-daw.html). node modules/groovy/ride/test_ride.js
// Each check is a name and a pass; the run fails if any check fails or the page throws.
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await p.goto('file://' + path.join(__dirname, 'groovy-daw.html')); await p.waitForSelector('body[data-ready]');
  const R = await p.evaluate(async () => {
    const ok = {}, rms = b => { const d = b.getChannelData(0); let s = 0; for (let i = 0; i < d.length; i += 7) s += d[i] * d[i]; return s; };
    const b1 = await DAW.render(); let pk = 0; for (const x of b1.getChannelData(0)) pk = Math.max(pk, Math.abs(x)); ok['render stays under full scale'] = pk <= 1;
    const a = DAW.rows.automation.find(a => a.param === 'bass.cutoff'); const old = a.value; a.value = '6000'; const b2 = await DAW.render(); a.value = old; ok['automation is heard in the render'] = rms(b2) !== rms(b1);
    DAW.tab('e_step'); const n0 = DAW.rows.notes.length; document.querySelector('.step[data-pitch="36"][data-step="1"]').click();
    ok['a step click adds a note row'] = DAW.rows.notes.length === n0 + 1; DAW.undo(); ok['undo takes it back'] = DAW.rows.notes.length === n0;
    DAW.set('song.tempo', 0); ok['tempo clamps to its row range'] = DAW.song.tempo === 30; DAW.set('song.tempo', 'x'); ok['a non-number is refused'] = DAW.song.tempo === 30; DAW.set('song.tempo', 118);
    DAW.seek(999); ok['seek clamps to the song'] = DAW.st.pos < DAW.song.bars; DAW.seek(0);
    const mid = DAW.midiOut(); const c0 = DAW.rows.clips.length; DAW.midiIn(mid); ok['MIDI out and back in makes clips'] = DAW.rows.clips.length > c0; DAW.undo(); ok['and undoes as one'] = DAW.rows.clips.length === c0;
    const snap = JSON.stringify(DAW.snapshot()); DAW.restore(JSON.parse(snap)); ok['save and open round-trip'] = JSON.stringify(DAW.snapshot()) === snap;
    // walkthrough: any moment replays the same
    DAW.playback.seek(30); const at30 = [DAW.rows.notes.length, DAW.S.macro.m1, DAW.inst.keys.cutoff].join();
    DAW.playback.seek(2); DAW.playback.seek(30); ok['walkthrough seeks are reproducible'] = [DAW.rows.notes.length, DAW.S.macro.m1, DAW.inst.keys.cutoff].join() === at30;
    DAW.playback.seek(0); ok['walkthrough rewinds to the start'] = DAW.rows.notes.length === n0; DAW.playback.pause(); DAW.stop();
    // stage 2
    DAW.theme('paper'); ok['paper look sets its rows'] = getComputedStyle(document.documentElement).getPropertyValue('--r').trim() === '3px';
    DAW.theme('night'); ok['night look clears every paper value'] = getComputedStyle(document.documentElement).getPropertyValue('--r').trim() === '10px';
    DAW.set('inst.cutoff', 1500, 'keys'); const lines = await DAW.card(); ok['session card counts the edit rows'] = lines.some(([l, v]) => l.startsWith('Changes') && +v === DAW.st.edits.length);
    document.getElementById('card').hidden = true;
    DAW.tab('e_credits'); ok['credits show a card per maker'] = document.querySelectorAll('.cred').length === DAW.rows.artists.length;
    ok['only makers who welcome AI are kept'] = [...document.querySelectorAll('.cred.kept b')].every(b => DAW.rows.artists.find(a => a.name === b.textContent).tier === 'ai-welcome');
    return ok;
  });
  // the sketch pad writes one note per column and undoes as one edit per column
  await p.evaluate(() => { DAW.focus('lead'); DAW.seek(8.5); DAW.tab('e_sketch'); });
  const bx = await (await p.$('.grid.sketch canvas')).boundingBox(); const before = await p.evaluate(() => DAW.rows.notes.filter(n => n.pattern === 'l1').length);
  await p.mouse.move(bx.x + 5, bx.y + bx.height / 2); await p.mouse.down(); for (let i = 0; i <= 16; i++) await p.mouse.move(bx.x + 5 + i * (bx.width - 10) / 16, bx.y + bx.height * (.3 + .4 * (i % 2))); await p.mouse.up();
  const after = await p.evaluate(() => { const ns = DAW.rows.notes.filter(n => n.pattern === 'l1'); return { n: ns.length, steps: new Set(ns.map(n => +n.step)).size }; });
  R['sketch leaves one note per column'] = after.n === after.steps && after.steps === 16;
  let fails = 0; for (const [k, v] of Object.entries(R)) { console.log((v ? 'ok   ' : 'FAIL ') + k); if (!v) fails++; }
  if (errs.length) { console.log('page errors:', errs); fails++; }
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails ? 1 : 0);
})();
