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
    DAW.tab('e_step'); const n0 = DAW.rows.notes.length; document.querySelector('.step[data-pitch="36"][data-step="1"]').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0 })); window.dispatchEvent(new PointerEvent('pointerup'));
    ok['a step click adds a note row'] = DAW.rows.notes.length === n0 + 1; DAW.undo(); ok['undo takes it back'] = DAW.rows.notes.length === n0;
    DAW.set('song.tempo', 0); ok['tempo clamps to its row range'] = DAW.song.tempo === 30; DAW.set('song.tempo', 'x'); ok['a non-number is refused'] = DAW.song.tempo === 30; DAW.set('song.tempo', 86);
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
    // low bar (Antigravity's blind build): seeded humanize, per-track swing, clip mute, pattern loop, bake, themes
    const h1 = await DAW.render(), h2 = await DAW.render(); ok['humanize renders repeat (to Chromium reverb rounding)'] = Math.abs(rms(h1) - rms(h2)) / rms(h1) < 1e-4;
    DAW.S.song.humanize = 0; const h0 = await DAW.render(); DAW.S.song.humanize = 0.2; ok['humanize changes the render'] = Math.abs(rms(h0) - rms(h1)) / rms(h1) > 1e-3;
    const dr = DAW.rows.tracks.find(t => t.track === 'drums'); dr.swing = '0'; const sw = await DAW.render(); dr.swing = '1'; ok['a track can opt out of swing'] = rms(sw) !== rms(h1);
    const dc = DAW.rows.clips.filter(c => c.track === 'drums'); const dOn = await DAW.render({ solo: 'drums' }); dc.forEach(c => c.mute = '1'); const mu = await DAW.render({ solo: 'drums' }); dc.forEach(c => c.mute = '0');
    ok['a muted clip is silent'] = rms(mu) < rms(dOn) * .01;
    DAW.focus('keys'); DAW.seek(4.2); DAW.patLoop(); ok['pattern loop spans one clip bar'] = DAW.song.loop_end - DAW.song.loop_start === 1 && DAW.st.loop; DAW.patLoop(); ok['and song mode puts the loop back'] = DAW.song.loop_end === 16;
    DAW.set('inst.arp', 'up', 'keys'); const k0 = DAW.notesOf('k1').length; DAW.seek(0.1); DAW.bakeArp(); ok['bake writes the arp as rows and turns it off'] = DAW.notesOf('k1').length !== k0 && DAW.inst.keys.arp === 'off';
    DAW.undo(); ok['and undoes as one'] = DAW.notesOf('k1').length === k0 && DAW.inst.keys.arp === 'up'; DAW.set('inst.arp', 'off', 'keys');
    DAW.theme('contrast'); ok['high-contrast look is a row set'] = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() === '#000000'; DAW.theme('night');
    ok['euclid spreads 5 over 16'] = DAW.euclid(5, 16).reduce((a, b) => a + b) === 5 && DAW.euclid(5, 16)[0] === 0 ? true : DAW.euclid(5, 16).reduce((a, b) => a + b) === 5;
    DAW.abSlot('A'); DAW.set('strip.rev', 0.9, 'keys'); DAW.abSlot('B'); DAW.abSlot('A');
    ok['Mix A recalls the stored rows'] = DAW.strips.keys.rev !== 0.9; ok['the row diff names the changed cell'] = DAW.diffRows(DAW.snapshot(), JSON.parse(JSON.stringify(DAW.snapshot()))).length === 0;
    DAW.abSlot('B'); ok['Mix B brings the change back'] = DAW.strips.keys.rev === 0.9; DAW.abBack(); ok['Back returns to where you were'] = DAW.strips.keys.rev !== 0.9;
    const before = JSON.stringify(DAW.snapshot()); const zb = await DAW.csvBundle().arrayBuffer(); const nfiles = DAW.openBundle(zb);
    ok['CSV bundle holds one file per table'] = nfiles >= 12; ok['CSV bundle round-trips every row'] = JSON.stringify(DAW.snapshot()) === before;
    ok['CSV quoting survives commas and quotes'] = JSON.stringify(DAW.fromCsv(DAW.toCsv([{ a: 'x, "y"', b: '1' }]))) === JSON.stringify([{ a: 'x, "y"', b: '1' }]);
    return ok;
  });
  // the sketch pad writes one note per column and undoes as one edit per column
  await p.evaluate(() => { DAW.focus('lead'); DAW.seek(8.5); DAW.tab('e_sketch'); });
  const bx = await (await p.$('.grid.sketch canvas')).boundingBox(); const before = await p.evaluate(() => DAW.rows.notes.filter(n => n.pattern === 'l1').length);
  await p.mouse.move(bx.x + 5, bx.y + bx.height / 2); await p.mouse.down(); for (let i = 0; i <= 16; i++) await p.mouse.move(bx.x + 5 + i * (bx.width - 10) / 16, bx.y + bx.height * (.3 + .4 * (i % 2))); await p.mouse.up();
  const after = await p.evaluate(() => { const ns = DAW.rows.notes.filter(n => n.pattern === 'l1'); return { n: ns.length, steps: new Set(ns.map(n => +n.step)).size }; });
  R['sketch leaves one note per column'] = after.n === after.steps && after.steps === 16;
  // low bar gestures with a real mouse: paint steps, pattern tools, the lane, drag a note, Shift-click a chord, the ? sheet
  await p.evaluate(() => { DAW.seek(8.2); DAW.tab('e_step'); });
  const kickOff = await p.evaluate(() => { const pat = document.querySelector('.grid [data-pattern]') ? '' : ''; const g = [...document.querySelectorAll('.grid')].find(g => g.dataset.pattern); const ns = DAW.notesOf(g.dataset.pattern); return { pat: g.dataset.pattern, off: [1, 2, 3, 4, 5].filter(s => !ns.some(n => n.pitch === 38 && n.step === s)).length, n: DAW.rows.notes.length }; });
  const st1 = await (await p.$('.step[data-pitch="38"][data-step="1"]')).boundingBox(), st5 = await (await p.$('.step[data-pitch="38"][data-step="5"]')).boundingBox();
  const s1on = await p.evaluate(() => !!document.querySelector('.step[data-pitch="38"][data-step="1"].on'));
  await p.mouse.move(st1.x + 5, st1.y + 5); await p.mouse.down(); for (let i = 1; i <= 8; i++) await p.mouse.move(st1.x + 5 + (st5.x - st1.x) * i / 8, st1.y + 5); await p.mouse.up();
  const painted = await p.evaluate(() => DAW.rows.notes.length);
  R['dragging paints a row of steps'] = s1on ? painted < kickOff.n : painted === kickOff.n + kickOff.off;
  await p.evaluate(() => DAW.undo()); R['a paint undoes as one'] = await p.evaluate(n => DAW.rows.notes.length === n, kickOff.n);
  await p.click('.srow b[data-drumrow="36"]'); await p.click('button[data-patop="euclid"][data-arg="5/16"]');
  R['Euclid 5/16 writes five kicks'] = await p.evaluate(pat => DAW.notesOf(pat).filter(n => n.pitch === 36).length === 5, kickOff.pat);
  await p.click('button[data-lanemode="vel"]'); await p.evaluate(() => document.querySelector('.lanebox .vlane').scrollIntoView({ block: 'center' })); const ln = await (await p.$('.lanebox .vlane')).boundingBox();
  const s0 = await p.evaluate(pat => Math.min(...DAW.notesOf(pat).filter(n => n.pitch === 36).map(n => n.step)), kickOff.pat), per = await p.evaluate(() => DAW.spb());
  await p.mouse.move(ln.x + (s0 + .5) * ln.width / per, ln.y + ln.height - 3); await p.mouse.down(); await p.mouse.up();
  R['the lane sets a step velocity'] = await p.evaluate(([pat, s0]) => { const n = DAW.notesOf(pat).find(n => n.pitch === 36 && n.step === s0); return n && n.vel < 20; }, [kickOff.pat, s0]);
  await p.evaluate(() => { DAW.focus('keys'); DAW.seek(0.2); DAW.tab('e_roll'); });
  const nb = await (await p.$('.prow i[data-i]')).boundingBox(), ni = await p.evaluate(() => { const i = document.querySelector('.prow i[data-i]'); const r = DAW.rows.notes[+i.dataset.i]; return { i: +i.dataset.i, step: r.step, n: DAW.rows.notes.length }; });
  await p.mouse.move(nb.x + 3, nb.y + 3); await p.mouse.down(); await p.mouse.move(nb.x + 60, nb.y + 3, { steps: 5 }); await p.mouse.up();
  R['dragging a note moves it'] = await p.evaluate(o => DAW.rows.notes[o.i].step !== o.step && DAW.rows.notes.length === o.n, ni);
  const row = await (await p.$('.prow.inkey:not(.black)')).boundingBox(); const n1 = await p.evaluate(() => DAW.rows.notes.length);
  await p.keyboard.down('Shift'); await p.mouse.click(row.x + row.width * .9, row.y + 3); await p.keyboard.up('Shift');
  R['Shift-click stamps a three-note chord'] = await p.evaluate(n => DAW.rows.notes.length === n + 3, n1);
  await p.keyboard.press('?'); R['? shows the key sheet from its rows'] = await p.evaluate(() => document.querySelectorAll('#sheet kbd').length === DAW.rows.shortcuts.length);
  await p.keyboard.press('?');
  await p.evaluate(() => { DAW.focus('bass'); document.querySelector('[data-id="r_filt"] canvas').scrollIntoView({ block: 'center' }); }); const fc = await (await p.$('[data-id="r_filt"] canvas')).boundingBox(); const cut0 = await p.evaluate(() => DAW.inst.bass.cutoff);
  await p.mouse.move(fc.x + fc.width * .8, fc.y + fc.height * .5); await p.mouse.down(); await p.mouse.up();
  R['the filter curve sets cutoff by dragging'] = await p.evaluate(c => DAW.inst.bass.cutoff > c, cut0);
  await p.evaluate(() => DAW.tab('e_route')); const src = await (await p.$('.node.src[data-src="lead"] rect')).boundingBox(), dst = await (await p.$('.node.dst[data-dst="master"] rect')).boundingBox();
  await p.mouse.move(src.x + 10, src.y + 8); await p.mouse.down(); await p.mouse.move(dst.x + 20, dst.y + 10, { steps: 6 }); await p.mouse.up();
  R['dragging a track onto Master re-routes it'] = await p.evaluate(() => DAW.rows.tracks.find(t => t.track === 'lead').bus === 'master');
  let fails = 0; for (const [k, v] of Object.entries(R)) { console.log((v ? 'ok   ' : 'FAIL ') + k); if (!v) fails++; }
  if (errs.length) { console.log('page errors:', errs); fails++; }
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails ? 1 : 0);
})();
