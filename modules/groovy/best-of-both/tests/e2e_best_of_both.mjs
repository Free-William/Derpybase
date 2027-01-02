// best-of-both: browser checks for everything this fork added on top of Antigravity's build.
// Run: NODE_PATH=<global node_modules> node tests/e2e_best_of_both.mjs   (needs Playwright + Chromium)
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const url = 'file://' + path.join(ROOT, 'index.html');

const results = [];
let failed = 0;
async function check(id, desc, fn) {
  try { const r = await fn(); results.push(`[PASS] ${id} ${desc}${r ? ' :: ' + r : ''}`); }
  catch (e) { failed++; results.push(`[FAIL] ${id} ${desc} :: ${e.message}`); }
}
function ok(c, m) { if (!c) throw new Error(m || 'assertion failed'); }

// a 1 s 440 Hz WAV to drop into the sampler
function wav(sec = 1) {
  const sr = 22050, n = Math.round(sr * sec), b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(sr, 24); b.writeUInt32LE(sr * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(Math.sin(2 * Math.PI * 440 * i / sr) * 12000), 44 + i * 2);
  return b;
}

const browser = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required'] });
const ctx = await browser.newContext({ viewport: { width: 1360, height: 900 }, permissions: ['microphone'] });
const page = await ctx.newPage();
const errors = [];
page.on('pageerror', e => errors.push(e.message + ' @ ' + (e.stack || '').split('\n').slice(1, 3).join(' ')));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(url);
await page.waitForTimeout(400);

const T = () => page.evaluate(() => window.__GROOVY_APP__.store.tables);
const render = (mut) => page.evaluate(async (mutSrc) => {
  const app = window.__GROOVY_APP__;
  const t = JSON.parse(JSON.stringify(app.store.tables));
  if (mutSrc) new Function('t', mutSrc)(t);
  const r = await window.GroovyAudio.renderOfflineWav(t, { sampleRate: 22050, tailSec: 0.5 });
  return { stats: r.stats, barRms: r.barRms };
}, mut || '');
const db = x => 20 * Math.log10(Math.max(1e-9, x));

await check('B01', 'Opens on Window seat with no errors', async () => {
  const title = await page.locator('.brand-sub').textContent();
  ok(title.includes('Window seat'), title);
  ok(!errors.length, errors.join(' | '));
  return title;
});
await check('B02', 'Whole song renders clean (no clipping, every bar sounds)', async () => {
  const r = await render();
  ok(r.stats.peakDb < 0, 'peak ' + r.stats.peakDb);
  ok(r.barRms.every(v => db(v) > -45), 'a silent bar: ' + r.barRms.map(v => db(v).toFixed(0)).join(','));
  return `${r.stats.bpm} BPM, ${r.stats.songSec}s, peak ${r.stats.peakDb} dB, RMS ${r.stats.rmsDb} dB, ${r.stats.eventCount} events`;
});
await check('B03', 'Kick duck (sidechain) pulls the music bus down on kick hits', async () => {
  const off = await render(`t.inserts.find(i=>i.insert_id==='ins08').params_json='{"key":"kick","depth":0,"release":0.2}'; t.tracks.forEach(x=>x.solo=(['chords','kick'].includes(x.track)?'1':'0')); t.strips.find(x=>x.strip==='kick').mute='1';`);
  const on = await render(`t.inserts.find(i=>i.insert_id==='ins08').params_json='{"key":"kick","depth":0.9,"release":0.2}'; t.tracks.forEach(x=>x.solo=(['chords','kick'].includes(x.track)?'1':'0')); t.strips.find(x=>x.strip==='kick').mute='1';`);
  const d = off.stats.rmsDb - on.stats.rmsDb;
  ok(d > 0.5, `duck made only ${d.toFixed(2)} dB difference`);
  return `keys alone (kick plays but its strip is muted, so only the duck is heard): ${off.stats.rmsDb} dB without duck, ${on.stats.rmsDb} dB with a deep duck`;
});
await check('B04', 'Sampler track (vowel chops) makes sound from its recipe sample', async () => {
  const r = await render(`t.tracks.forEach(x=>x.solo=(x.track==='chops'?'1':'0'));`);
  ok(db(r.barRms[12]) > -50 && db(r.barRms[2]) < -80, `bar13 ${db(r.barRms[12]).toFixed(1)} bar3 ${db(r.barRms[2]).toFixed(1)}`);
  return `chops bar 13 ${db(r.barRms[12]).toFixed(1)} dB, bar 3 silent`;
});
await check('B05', 'Audio takes play in bars 13-16 and comping changes what plays', async () => {
  const a = await render(`t.tracks.forEach(x=>x.solo=(x.track==='vox'?'1':'0'));`);
  const b = await render(`t.tracks.forEach(x=>x.solo=(x.track==='vox'?'1':'0')); t.takes.find(k=>k.take==='tk01').active='0'; t.takes.find(k=>k.take==='tk02').active='1';`);
  ok(db(a.barRms[12]) > -45 && db(a.barRms[4]) < -80, 'takes not where expected');
  ok(Math.abs(db(a.barRms[12]) - db(b.barRms[12])) > 0.2, 'comping A vs B made no difference');
  return `bar 13 take A ${db(a.barRms[12]).toFixed(2)} dB, take B ${db(b.barRms[12]).toFixed(2)} dB`;
});
await check('B06', 'A 3/4 bar shortens the song by 4 steps and lands in the MIDI file', async () => {
  const r = await page.evaluate(() => {
    const t = JSON.parse(JSON.stringify(window.__GROOVY_APP__.store.tables));
    const base = window.GroovyAudio.compileEvents(t, { mode: 'song' });
    t.meters.push({ bar: '5', steps: '12', label: '3/4' }, { bar: '6', steps: '16', label: '4/4' });
    const c = window.GroovyAudio.compileEvents(t, { mode: 'song' });
    const mid = Array.from(window.GroovyAudio.exportMidi(t));
    let sigs = 0; for (let i = 0; i < mid.length - 3; i++) if (mid[i] === 0xFF && mid[i + 1] === 0x58 && mid[i + 2] === 4) sigs++;
    const threeFour = mid.some((b, i) => b === 0xFF && mid[i + 1] === 0x58 && mid[i + 3] === 3 && mid[i + 4] === 2);
    return { diff: base.totalSec - c.totalSec, step: c.stepSec, sigs, threeFour, bar6: c.timeMap.barToSec(6) / c.stepSec };
  });
  ok(Math.abs(r.diff - 4 * r.step) < 1e-9, 'diff ' + r.diff);
  ok(r.sigs === 3 && r.threeFour, 'time signature events ' + r.sigs);
  ok(Math.abs(r.bar6 - 76) < 1e-9, 'bar 6 starts at step ' + r.bar6);
  return `song ${(r.diff).toFixed(3)} s shorter, bar 6 at step ${r.bar6}, ${r.sigs} time-signature events`;
});
await check('B07', 'Bend and mod lanes change the lead and export as MIDI bend / CC1', async () => {
  const a = await render(`t.tracks.forEach(x=>x.solo=(x.track==='lead'?'1':'0')); t.cc=[];`);
  const b = await render(`t.tracks.forEach(x=>x.solo=(x.track==='lead'?'1':'0')); t.cc=[{cc_id:'x',pattern:'l1',track:'lead',step:'0',lane:'bend',value:'1'}];`);
  ok(Math.abs(a.stats.rmsDb - b.stats.rmsDb) > 0.01 || Math.abs(a.barRms[9] - b.barRms[9]) > 1e-5, 'bend made no difference');
  const bends = await page.evaluate(() => { const m = Array.from(window.GroovyAudio.exportMidi(window.__GROOVY_APP__.store.tables)); let e = 0, cc = 0; for (let i = 0; i < m.length - 2; i++) { if ((m[i] & 0xF0) === 0xE0 && m[i + 1] < 128 && m[i + 2] < 128) e++; if ((m[i] & 0xF0) === 0xB0 && m[i + 1] === 1) cc++; } return { e, cc }; });
  ok(bends.e > 0 && bends.cc > 0, JSON.stringify(bends));
  return `lead RMS ${a.stats.rmsDb} vs ${b.stats.rmsDb} dB with a whole-tone bend; MIDI has ${bends.e} bend and ${bends.cc} mod messages`;
});

// ---------- UI ----------
const cvBox = async () => page.locator('#arrange-canvas').boundingBox();
const CH = await page.evaluate(() => document.getElementById('arrange-canvas').height);
const toPage = (box, x, y) => [box.x + x * box.width / 1260, box.y + y * box.height / CH];
const geom = async () => page.evaluate(() => {
  const t = window.__GROOVY_APP__.store.tables; const tracks = t.tracks.slice().sort((a, b) => a.order - b.order);
  let bars = 1; for (const c of t.clips) bars = Math.max(bars, +c.start_bar + +c.bars - 1);
  return { n: tracks.length, tracks: tracks.map(x => x.track), bars: Math.max(16, bars) };
});
const rowY = (g, track) => { const tracksTop = 40, tracksH = CH - tracksTop - 54, rowH = tracksH / g.n; return tracksTop + g.tracks.indexOf(track) * rowH + rowH / 2; };
const barX = (g, bar) => 148 + (bar - 1) * ((1260 - 148 - 12) / g.bars);

await check('B08', 'Alt+click the ruler sets a time signature from that bar (meters.csv row)', async () => {
  const box = await cvBox(); const g = await geom();
  const [x, y] = toPage(box, barX(g, 5) + 5, 30);
  await page.keyboard.down('Alt'); await page.mouse.click(x, y); await page.keyboard.up('Alt');
  const m = (await T()).meters.find(r => r.bar === '5');
  ok(m && m.label === '3/4', JSON.stringify((await T()).meters));
  await page.evaluate(() => window.__GROOVY_APP__.store.undo());
  return 'bar 5 -> 3/4, then undone';
});
await check('B09', 'Marquee-select several clips and move them together in one edit', async () => {
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.activeDock = 'rack'; });
  const box = await cvBox(); const g = await geom();
  // drag from empty space on the shaker row (it has no clips) up to the kick row: covers the drum clips from bar 9
  const [x0, y0] = toPage(box, barX(g, 12.5), rowY(g, 'perc'));
  const [x1, y1] = toPage(box, barX(g, 11), rowY(g, 'kick'));
  await page.mouse.move(x0, y0); await page.mouse.down(); await page.mouse.move(x1, y1, { steps: 6 }); await page.mouse.up();
  const sel = await page.evaluate(() => window.__GROOVY_APP__.bob.state.selClips);
  ok(sel.length >= 3, 'selected ' + sel.length);
  const before = (await T()).clips.filter(c => sel.includes(c.clip)).map(c => +c.start_bar);
  const edits0 = await page.evaluate(() => window.__GROOVY_APP__.store.editCursor);
  // drag the first selected clip one bar right
  const c0 = (await T()).clips.find(c => c.clip === sel[0]);
  const [cx, cy] = toPage(box, barX(g, +c0.start_bar + 0.5), rowY(g, c0.track));
  const [dx] = toPage(box, barX(g, +c0.start_bar + 1.5), 0);
  await page.mouse.move(cx, cy); await page.mouse.down(); await page.mouse.move(dx, cy, { steps: 5 }); await page.mouse.up();
  const after = (await T()).clips.filter(c => sel.includes(c.clip)).map(c => +c.start_bar);
  const edits1 = await page.evaluate(() => window.__GROOVY_APP__.store.editCursor);
  ok(after.every((v, i) => v === before[i] + 1), `before ${before} after ${after}`);
  ok(edits1 === edits0 + 1, 'not one edit: ' + JSON.stringify(await page.evaluate(n => window.__GROOVY_APP__.store.edits.slice(n).map(e => e.label), edits0)));
  await page.evaluate(() => window.__GROOVY_APP__.store.undo());
  const back = (await T()).clips.filter(c => sel.includes(c.clip)).map(c => +c.start_bar);
  ok(back.every((v, i) => v === before[i]), 'undo');
  return `${sel.length} clips moved +1 bar as one edit, undo restores`;
});
await check('B10', 'Click a take to comp it in; S splits takes at the playhead', async () => {
  const box = await cvBox(); const g = await geom();
  const y = rowY(g, 'vox') + 4; // lane 2 (lower half)
  const [x, py] = toPage(box, barX(g, 13.5), y);
  await page.mouse.click(x, py);
  let tk = (await T()).takes;
  ok(tk.find(t => t.take === 'tk02').active === '1' && tk.find(t => t.take === 'tk01').active === '0', JSON.stringify(tk.map(t => t.take + t.active)));
  await page.evaluate(() => { window.__GROOVY_APP__.audio.seek(14); });
  await page.keyboard.press('s');
  tk = (await T()).takes;
  ok(tk.length === 6, 'takes after split: ' + tk.length);
  const right = tk.find(t => t.start_bar === '14' && t.sample === 'hum_b');
  ok(right && Number(right.offset_sec) > 2.7 && Number(right.offset_sec) < 2.9, 'offset ' + (right && right.offset_sec));
  await page.evaluate(() => { const s = window.__GROOVY_APP__.store; s.undo(); s.undo(); window.__GROOVY_APP__.audio.seek(1); });
  return `tk02 comped in; split made 2 more takes, the right half starts ${right.offset_sec} s into the audio`;
});
await check('B11', 'MIDI keyboard: notes record into notes.csv, bend records into the lane', async () => {
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.recording = true; a.bob.state.selectedTrack = 'lead'; a.bob.state.selectedPattern = 'l1'; });
  const n0 = (await T()).notes.length, c0 = (await T()).cc.length;
  await page.evaluate(() => { const b = window.__GROOVY_APP__.bob; b.midiMessage([0x90, 65, 100]); b.midiMessage([0xE0, 0, 96]); });
  const t = await T();
  ok(t.notes.length === n0 + 1 && t.notes.at(-1).midi === '65', 'note not recorded');
  ok(t.cc.length === c0 + 1 && t.cc.at(-1).lane === 'bend' && Number(t.cc.at(-1).value) > 0.4, 'bend not recorded');
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.store.undo(); a.store.undo(); a.bob.state.recording = false; });
  return `F4 velocity ${t.notes.at(-1).velocity} at step ${t.notes.at(-1).step}; bend ${t.cc.at(-1).value}`;
});
await check('B12', 'MIDI Learn maps a controller knob to a studio knob, then turns it', async () => {
  await page.keyboard.press('5'); await page.waitForTimeout(100);
  await page.click('#learn-btn');
  await page.locator('[data-control-id="sy_cut"] svg').click();
  ok((await page.locator('#learn-btn').textContent()).includes('sy_cut'), 'learn did not arm');
  await page.evaluate(() => window.__GROOVY_APP__.bob.midiMessage([0xB0, 21, 10]));
  const map = (await T()).midimap.find(r => r.cc === '21');
  ok(map && map.control_id === 'sy_cut', 'no mapping row');
  const inst = await page.evaluate(() => { const a = window.__GROOVY_APP__; const tr = a.store.tables.tracks.find(t => t.track === a.bob.state.selectedTrack); return tr.instrument; });
  const before = await page.evaluate(i => window.__GROOVY_APP__.store.getParam(i, 'cutoff'), inst);
  await page.evaluate(() => window.__GROOVY_APP__.bob.midiMessage([0xB0, 21, 20]));
  const after = await page.evaluate(i => window.__GROOVY_APP__.store.getParam(i, 'cutoff'), inst);
  ok(before !== after, `cutoff stayed ${before}`);
  return `CC21 -> sy_cut (midimap.csv); CC21=20 moved ${inst} cutoff ${before} -> ${after}`;
});
await check('B13', 'Drop your own sound into the sampler', async () => {
  await page.evaluate(() => { window.__GROOVY_APP__.bob.state.selectedTrack = 'chops'; });
  await page.keyboard.press('1'); await page.keyboard.press('5'); await page.waitForTimeout(150);
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'bob-')), 'tone440.wav'); fs.writeFileSync(f, wav());
  await page.setInputFiles('#sample-file', f);
  await page.waitForTimeout(500);
  const s = await page.evaluate(() => window.__GROOVY_APP__.store.getParam('inst_chops', 'sample'));
  const row = (await T()).samples.find(r => r.sample === s);
  ok(s === 'tone440_wav' && row && row.source === 'file', 'sample ' + s);
  return `chops now plays ${s} (${row.seconds} s), row says where it came from`;
});
await check('B14', 'Record a take from the microphone (fake mic in the test browser)', async () => {
  await page.evaluate(() => window.__GROOVY_APP__.store.setCell('song', { param: 'sound_enabled' }, 'value', '1'));
  const n0 = (await T()).takes.length;
  await page.click('#mic-btn'); await page.waitForTimeout(2600); await page.click('#mic-btn');
  await page.waitForTimeout(900);
  const t = await T();
  ok(t.takes.length === n0 + 1, 'takes ' + t.takes.length);
  const tk = t.takes.at(-1); const smp = t.samples.find(r => r.sample === tk.sample);
  ok(tk.source === 'mic' && tk.active === '1' && smp && Number(smp.seconds) > 1.5, JSON.stringify(tk));
  await page.evaluate(() => window.__GROOVY_APP__.audio.stop(true));
  return `take ${tk.take} at bar ${tk.start_bar}, ${smp.seconds} s, lane ${tk.lane}`;
});
await check('B15', 'Walkthrough plays the studio from rows and steps back', async () => {
  await page.evaluate(() => window.__GROOVY_APP__.store.setCell('song', { param: 'sound_enabled' }, 'value', '0'));
  for (let i = 0; i < 8; i++) await page.evaluate(() => window.__GROOVY_APP__.bob.walkthrough('next'));
  const cap = await page.locator('#wt-caption').textContent();
  const tk = (await T()).takes.find(t => t.take === 'tk02');
  ok(cap.startsWith('Comp take B') && tk.active === '1', cap);
  await page.click('.wt-bar button[title="Step back"]');
  const cap2 = await page.locator('#wt-caption').textContent();
  ok(cap2.startsWith('Voice takes'), cap2);
  await page.evaluate(() => window.__GROOVY_APP__.bob.walkthrough('close'));
  return `step 8: "${cap.slice(0, 40)}..."; back: "${cap2.slice(0, 30)}..."`;
});
await check('B16', 'Makers view shows kept makers with consent receipts', async () => {
  await page.keyboard.press('8'); await page.waitForTimeout(150);
  const cards = await page.locator('.maker-card').count();
  const quotes = await page.locator('.maker-card[data-maker="kmac"] .maker-quote').count();
  ok(cards >= 4 && quotes >= 1, `${cards} cards, ${quotes} quotes`);
  return `${cards} makers, Kevin MacLeod has ${quotes} receipts`;
});

// ---------- fixes from Antigravity BEAST's audit of PR 295 (Discussions/groovy-best-of-both-audit-antigravity-beast.md) ----------
await check('B18', 'Audit BUG-01: after clicking a take, S still splits a pattern clip', async () => {
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.activeDock = 'rack'; a.audio.seek(1); });
  await page.waitForTimeout(100);
  const box = await cvBox(); const g = await geom();
  const [tx, ty] = toPage(box, barX(g, 13.5), rowY(g, 'vox') + 4);
  await page.mouse.click(tx, ty);
  ok(await page.evaluate(() => window.__GROOVY_APP__.bob.state.selTake) === 'tk02', 'take not selected');
  const n0 = (await T()).clips.length;
  const [cx, cy] = toPage(box, barX(g, 1.5), rowY(g, 'kick'));
  await page.mouse.click(cx, cy);
  await page.evaluate(() => window.__GROOVY_APP__.audio.seek(2));
  await page.keyboard.press('s');
  const t = await T();
  ok(t.clips.length === n0 + 1, `clips ${n0} -> ${t.clips.length}`);
  const c03 = t.clips.find(c => c.clip === 'c03');
  await page.evaluate(() => { const s = window.__GROOVY_APP__.store; s.undo(); s.undo(); window.__GROOVY_APP__.audio.seek(1); });
  return `take tk02 then clip c03: S split c03 to ${c03.bars} bar(s) + a new clip`;
});
await check('B19', 'Audit BUG-07: the Delete key deletes the selection; Del deletes a selected take', async () => {
  const box = await cvBox(); const g = await geom();
  const n0 = (await T()).clips.length;
  const [cx, cy] = toPage(box, barX(g, 1.5), rowY(g, 'kick'));
  await page.mouse.click(cx, cy);
  await page.keyboard.press('Delete');
  ok((await T()).clips.length === n0 - 1, 'Delete key did not delete the clip');
  await page.evaluate(() => window.__GROOVY_APP__.store.undo());
  const k0 = (await T()).takes.length;
  const [tx, ty] = toPage(box, barX(g, 13.5), rowY(g, 'vox') + 4);
  await page.mouse.click(tx, ty);
  await page.click('button:text-is("Del")');
  const k1 = (await T()).takes.length;
  ok(k1 === k0 - 1, `takes ${k0} -> ${k1}`);
  await page.evaluate(() => { const s = window.__GROOVY_APP__.store; s.undo(); s.undo(); });
  ok((await T()).takes.length === k0 && (await T()).clips.length === n0, 'undo');
  return `Delete key removed c03; Del removed a take; undo restores both`;
});
await check('B20', 'Audit BUG-02: MIDI Learn on a mixer strip knob turns that strip, also with the mixer closed', async () => {
  await page.keyboard.press('4'); await page.waitForTimeout(150);
  const strip = p => page.evaluate(p => { const t = window.__GROOVY_APP__.store.tables.strips; return { kick: t.find(s => s.strip === 'kick')[p], master: t.find(s => s.strip === 'master')[p] }; }, 'eq_low');
  const s0 = await strip();
  await page.click('#learn-btn');
  await page.locator('[data-knob-key="mx_low@kick"] svg').click();
  await page.evaluate(() => window.__GROOVY_APP__.bob.midiMessage([0xB0, 22, 64]));
  const map = (await T()).midimap.find(r => r.cc === '22');
  ok(map && map.control_id === 'mx_low' && map.target === 'kick', 'mapping ' + JSON.stringify(map));
  await page.evaluate(() => window.__GROOVY_APP__.bob.midiMessage([0xB0, 22, 127]));
  const s1 = await strip();
  ok(Number(s1.kick) === 12 && s1.master === s0.master, `on screen: kick ${s0.kick}->${s1.kick}, master ${s0.master}->${s1.master}`);
  await page.keyboard.press('2'); await page.waitForTimeout(100);
  await page.evaluate(() => window.__GROOVY_APP__.bob.midiMessage([0xB0, 22, 0]));
  const s2 = await strip();
  ok(Number(s2.kick) === -12 && s2.master === s0.master, `off screen: kick ${s2.kick}, master ${s2.master}`);
  return `CC22 -> mx_low on kick; kick Low ${s0.kick} -> ${s1.kick} -> ${s2.kick} (mixer closed), master stayed ${s0.master}`;
});
await check('B21', 'Audit BUG-08: the bend wheel bends played notes with Rec off', async () => {
  const got = await page.evaluate(() => {
    const a = window.__GROOVY_APP__; a.bob.state.recording = false;
    const orig = a.audio.auditionNote; let seen = null;
    a.audio.auditionNote = (tr, m, v, d, extra) => { seen = extra || null; };
    const c0 = a.store.tables.cc.length;
    a.bob.midiMessage([0xE0, 0, 120]); a.bob.midiMessage([0x90, 60, 90]);
    const bent = seen; a.bob.midiMessage([0xE0, 0, 64]); a.bob.midiMessage([0x90, 60, 90]);
    a.audio.auditionNote = orig;
    return { bent, centred: seen, ccAdded: a.store.tables.cc.length - c0 };
  });
  ok(got.bent && got.bent.bend && got.bent.bend[0][1] > 0.8, 'not bent: ' + JSON.stringify(got.bent));
  ok(!got.centred && got.ccAdded === 0, 'centre or lane write: ' + JSON.stringify(got));
  return `wheel up: note plays bent ${got.bent.bend[0][1].toFixed(2)}; wheel centred: plain; lane untouched`;
});
await check('B22', 'Audit BUG-03: the sampler shows its Slices dial; a re-dropped file updates its length', async () => {
  await page.evaluate(() => { window.__GROOVY_APP__.bob.state.selectedTrack = 'chops'; });
  await page.keyboard.press('1'); await page.keyboard.press('5'); await page.waitForTimeout(150);
  const dials = await page.locator('[data-control-id="sy_smp_sl"]').count();
  ok(dials === 1, 'Slices dials: ' + dials);
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'bob-')), 'tone440.wav'); fs.writeFileSync(f, wav(2));
  await page.setInputFiles('#sample-file', f);
  await page.waitForTimeout(500);
  const row = (await T()).samples.find(r => r.sample === 'tone440_wav');
  ok(row && row.seconds === '2.000', 'seconds ' + (row && row.seconds));
  return `Slices dial on screen; re-dropped tone440.wav is now ${row.seconds} s in samples.csv`;
});
await check('B23', 'Audit BUG-04: clicks stay on the beat after 7/8, 6/8 exports as 6/8, the clock counts 5/4', async () => {
  const r = await page.evaluate(() => {
    const G = window.GroovyAudio;
    const m = G.meterList({ meters: [{ bar: '1', steps: '14', label: '7/8' }, { bar: '2', steps: '16', label: '4/4' }] });
    const beats = []; let s = -0.01; for (let i = 0; i < 14; i++) { const b = G.nextBeat(m, s); beats.push(b.step + (b.downbeat ? '!' : '')); s = b.step; }
    const t = JSON.parse(JSON.stringify(window.__GROOVY_APP__.store.tables));
    t.meters.push({ bar: '5', steps: '12', label: '6/8' }, { bar: '6', steps: '20', label: '5/4' }, { bar: '7', steps: '16', label: '4/4' });
    const mid = Array.from(G.exportMidi(t)), sigs = [];
    for (let i = 0; i < mid.length - 4; i++) if (mid[i] === 0xFF && mid[i + 1] === 0x58 && mid[i + 2] === 4) sigs.push(`${mid[i + 3]}/${1 << mid[i + 4]}`);
    const m5 = G.meterList({ meters: [{ bar: '1', steps: '20', label: '5/4' }] });
    return { beats, sigs, bb: G.barBeat(m5, 1.8) };
  });
  ok(r.beats.join(' ') === '0! 2 4 6 8 10 12 14! 18 22 26 30! 34 38', 'beats ' + r.beats.join(' '));
  ok(r.sigs.join(' ') === '4/4 6/8 5/4 4/4', 'signatures ' + r.sigs.join(' '));
  ok(r.bb.bar === 1 && r.bb.beat === 5 && r.bb.sub === 1, 'clock ' + JSON.stringify(r.bb));
  return `7/8 then 4/4 clicks ${r.beats.slice(0, 10).join(' ')}…; MIDI ${r.sigs.join(', ')}; 5/4 step 16 reads beat ${r.bb.beat}`;
});
await check('B24', 'Audit BUG-05: a lane drag is one edit, MIDI re-centres the wheel, the sampler bends', async () => {
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.selectedTrack = 'lead'; a.bob.state.selectedPattern = 'l1'; });
  await page.keyboard.press('3'); await page.waitForTimeout(150);
  const b = await page.locator('#cc-canvas').boundingBox();
  const e0 = await page.evaluate(() => window.__GROOVY_APP__.store.editCursor);
  await page.mouse.move(b.x + b.width * 0.3, b.y + b.height * 0.12); await page.mouse.down();
  await page.mouse.move(b.x + b.width * 0.7, b.y + b.height * 0.12, { steps: 12 }); await page.mouse.up();
  const e1 = await page.evaluate(() => window.__GROOVY_APP__.store.editCursor);
  ok(e1 === e0 + 1, `drag made ${e1 - e0} edits`);
  await page.evaluate(() => window.__GROOVY_APP__.store.undo());
  const resets = await page.evaluate(() => { const m = Array.from(window.GroovyAudio.exportMidi(window.__GROOVY_APP__.store.tables)); let n = 0; for (let i = 0; i < m.length - 2; i++) if ((m[i] & 0xF0) === 0xE0 && m[i + 1] === 0 && m[i + 2] === 0x40) n++; return n; });
  ok(resets > 0, 'no bend centre messages');
  const a = await render(`t.cc = t.cc.filter(r => r.track !== 'chops'); for (const s of t.strips) if (s.strip !== 'chops' && s.kind === 'track') s.mute = '1';`);
  const bb = await render(`t.cc = t.cc.filter(r => r.track !== 'chops'); t.cc.push({ cc_id: 'zb', pattern: 'ch1', track: 'chops', step: '0', lane: 'bend', value: '1' }); for (const s of t.strips) if (s.strip !== 'chops' && s.kind === 'track') s.mute = '1';`);
  const diff = a.barRms.slice(12, 16).reduce((x, v, i) => x + Math.abs(v - bb.barRms[12 + i]), 0);
  ok(diff > 1e-4, 'sampler bend changed nothing: ' + diff);
  return `one edit for a ${12}-move drag; ${resets} bend-centre messages; sampler bars 13-16 differ by ${diff.toExponential(2)} RMS`;
});
await check('B25', 'Audit BUG-06: the duck has a Key picker, and Add FX can add a duck anywhere', async () => {
  await page.keyboard.press('4'); await page.waitForTimeout(150);
  await page.evaluate(() => { window.__GROOVY_APP__.bob.state.selectedInsert = 'ins08'; });
  await page.keyboard.press('2'); await page.keyboard.press('4'); await page.waitForTimeout(150);
  const keySel = page.locator('.ctrl-item:has(label:text-is("Key")) select');
  ok(await keySel.count() === 1, 'no Key picker');
  await keySel.selectOption('snare');
  const pj = JSON.parse((await T()).inserts.find(r => r.insert_id === 'ins08').params_json);
  ok(pj.key === 'snare', 'key ' + pj.key);
  const n0 = (await T()).inserts.length;
  await page.locator('select.add-fx').first().selectOption('duck');
  const t = await T();
  const added = t.inserts.at(-1);
  ok(t.inserts.length === n0 + 1 && added.unit === 'duck' && JSON.parse(added.params_json).depth !== undefined, JSON.stringify(added));
  await page.evaluate(() => { const s = window.__GROOVY_APP__.store; s.undo(); s.undo(); });
  return `ins08 key -> snare; Add FX put a duck on ${added.strip} (${added.params_json})`;
});

// ---------- fixes from Codex BEAST's audit at a06b4b5 (Discussions/groovy-best-of-both-audit-codex-beast-2.md) ----------
await check('B26', 'Codex F42: automation points add on click, move by drag (one edit), delete by right-click', async () => {
  await page.keyboard.press('2'); await page.waitForTimeout(100);
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.showAutomation = true; a.bob.state.autoTarget = 'inserts|ins04|cutoff'; a.store.setCell('song', { param: 'theme' }, 'value', 'studio-dark'); });
  await page.keyboard.press('2'); await page.waitForTimeout(100);
  const box = await cvBox(); const g = await geom();
  const laneY = CH - 54 + 54 * 0.45;
  const n = async () => (await T()).automation.length;
  const n0 = await n();
  const [ax, ay] = toPage(box, barX(g, 10.5), laneY);
  await page.mouse.click(ax, ay);
  ok(await n() === n0 + 1, 'click did not add');
  const id = (await T()).automation.at(-1).auto_id, bar0 = (await T()).automation.at(-1).bar;
  const e0 = await page.evaluate(() => window.__GROOVY_APP__.store.editCursor);
  const [bx, by] = toPage(box, barX(g, 12.5), laneY - 10);
  await page.mouse.move(ax, ay); await page.mouse.down(); await page.mouse.move(bx, by, { steps: 8 }); await page.mouse.up();
  const moved = (await T()).automation.find(a => a.auto_id === id);
  const e1 = await page.evaluate(() => window.__GROOVY_APP__.store.editCursor);
  ok(await n() === n0 + 1 && Number(moved.bar) > Number(bar0) + 1.5 && e1 === e0 + 1, `drag: rows ${await n()}, bar ${bar0} -> ${moved.bar}, edits +${e1 - e0}`);
  await page.mouse.click(bx, by, { button: 'right' });
  ok(await n() === n0, 'right-click did not delete: ' + await n());
  return `rows ${n0} -> ${n0 + 1} -> ${n0 + 1} (moved bar ${bar0} -> ${moved.bar}, one edit) -> ${n0}`;
});
await check('B27', 'Codex F33: soloing Music Bus silences the drums (same as muting them)', async () => {
  const solo = await render(`t.strips.find(s => s.strip === 'bus_music').solo = '1';`);
  const mutedDrums = await render(`for (const s of t.strips) if (['kick','snare','clap','hat','perc'].includes(s.strip)) s.mute = '1';`);
  const full = await render();
  const same = solo.barRms.every((v, i) => Math.abs(db(v) - db(mutedDrums.barRms[i])) < 0.05);
  const most = full.barRms.reduce((m, v, i) => Math.max(m, Math.abs(db(v) - db(solo.barRms[i]))), 0);
  ok(same && most > 1, `solo bars ${solo.barRms.map(v => db(v).toFixed(1)).join(',')} vs drums muted ${mutedDrums.barRms.map(v => db(v).toFixed(1)).join(',')}; biggest drop from full ${most.toFixed(2)} dB`);
  return `Music Bus solo matches drums muted in every bar; up to ${most.toFixed(1)} dB quieter than the full mix in a bar`;
});
await check('B28', 'Codex F26: typed notes record like clicked ones; T and K play notes in the Synth', async () => {
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.selectedTrack = 'lead'; a.bob.state.selectedPattern = 'l1'; a.bob.state.recording = true; });
  await page.keyboard.press('5'); await page.waitForTimeout(100);
  const bpm0 = await page.evaluate(() => window.__GROOVY_APP__.store.getSong('bpm')), met0 = await page.evaluate(() => window.__GROOVY_APP__.store.getSong('metronome'));
  const n0 = (await T()).notes.length;
  await page.keyboard.press('a'); await page.keyboard.press('t'); await page.keyboard.press('k');
  await page.locator('[data-key-midi="64"]').dispatchEvent('pointerdown');
  const t = await T();
  const added = t.notes.slice(n0).map(x => x.midi).join(' ');
  ok(added === '60 66 72 64', 'recorded ' + added);
  ok(await page.evaluate(() => window.__GROOVY_APP__.store.getSong('bpm')) === bpm0 && await page.evaluate(() => window.__GROOVY_APP__.store.getSong('metronome')) === met0, 'T or K changed tempo/click');
  await page.evaluate(() => { const a = window.__GROOVY_APP__; for (let i = 0; i < 4; i++) a.store.undo(); a.bob.state.recording = false; });
  return `A, T, K typed and E4 clicked recorded MIDI ${added}; tempo and click untouched`;
});
await check('B29', 'Codex F13: arm a track; with Rec on, notes land on the armed track', async () => {
  await page.keyboard.press('2'); await page.waitForTimeout(100);
  const arm0 = (await T()).tracks.map(x => x.armed).join('');
  await page.click('[data-arm="chords"]');
  ok((await T()).tracks.find(x => x.track === 'chords').armed === '1', 'chords not armed');
  await page.click('[data-arm="bass"]');
  const tr = (await T()).tracks;
  ok(tr.find(x => x.track === 'bass').armed === '1' && tr.find(x => x.track === 'chords').armed === '0', 'arming bass did not disarm chords');
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.selectedTrack = 'lead'; a.bob.state.recording = true; a.bob.midiMessage([0x90, 41, 100]); a.bob.state.recording = false; });
  const last = (await T()).notes.at(-1);
  ok(last.track === 'bass' && last.midi === '41', 'note went to ' + last.track);
  await page.evaluate(() => { const s = window.__GROOVY_APP__.store; s.undo(); s.undo(); s.undo(); });
  ok((await T()).tracks.map(x => x.armed).join('') === arm0, 'undo did not restore the arms');
  return `armed chords, then bass (chords let go); a MIDI note with lead selected landed on bass`;
});
await check('B30', 'Codex F18: Dup Pat makes an independent copy', async () => {
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.bob.state.selectedPattern = 'l1'; a.bob.state.selectedClip = null; });
  await page.keyboard.press('2'); await page.waitForTimeout(100);
  await page.click('button:text-is("Dup Pat")');
  const t = await T();
  const pid = await page.evaluate(() => window.__GROOVY_APP__.bob.state.selectedPattern);
  const orig = t.notes.filter(x => x.pattern === 'l1'), copy = t.notes.filter(x => x.pattern === pid);
  ok(pid !== 'l1' && t.patterns.some(p => p.pattern === pid) && copy.length === orig.length && copy.length > 0, `copy ${pid}: ${copy.length} vs ${orig.length}`);
  await page.evaluate(id => window.__GROOVY_APP__.store.setCell('notes', { note_id: id }, 'midi', '50'), copy[0].note_id);
  const o2 = (await T()).notes.find(x => x.note_id === orig[0].note_id);
  ok(o2.midi === orig[0].midi, 'original changed');
  await page.evaluate(() => { const s = window.__GROOVY_APP__.store; s.undo(); s.undo(); window.__GROOVY_APP__.bob.state.selectedPattern = 'l1'; });
  return `l1 -> ${pid} with ${copy.length} notes; editing the copy left l1 alone`;
});
await check('B31', 'Codex F39: drag a cable in the routing graph to patch a send', async () => {
  await page.evaluate(() => { window.__GROOVY_APP__.bob.state.routingMode = 'graph'; });
  await page.keyboard.press('6'); await page.waitForTimeout(150);
  const b = await page.locator('#routing-canvas').boundingBox();
  const L = await page.evaluate(() => { const c = document.getElementById('routing-canvas'); return { W: c.width, H: c.height, pos: window.__GROOVY_APP__.bob.routingLayout(c.width, c.height) }; });
  const at = p => [b.x + (p.x + p.w / 2) * b.width / L.W, b.y + (p.y + p.h / 2) * b.height / L.H];
  const r0 = (await T()).routes.length;
  const [x0, y0] = at(L.pos.snare), [x1, y1] = at(L.pos.fx_delay);
  await page.mouse.move(x0, y0); await page.mouse.down(); await page.mouse.move(x1, y1, { steps: 10 }); await page.mouse.up();
  const t = await T(); const r = t.routes.at(-1);
  ok(t.routes.length === r0 + 1 && r.from_strip === 'snare' && r.to_strip === 'fx_delay', `routes ${r0} -> ${t.routes.length}`);
  await page.evaluate(() => window.__GROOVY_APP__.store.undo());
  return `dragged Snare onto Tempo Echo: routes ${r0} -> ${r0 + 1} (${r.route}, send ${r.amount})`;
});
await check('B32', 'Codex F30: the oscilloscope draws the real master output', async () => {
  await page.keyboard.press('5'); await page.waitForTimeout(100);
  const silent = await page.locator('#osc-scope-canvas').getAttribute('data-peak');
  await page.evaluate(() => { const a = window.__GROOVY_APP__; a.store.setCell('song', { param: 'sound_enabled' }, 'value', '1'); a.audio.start(5, a.bob.state.selectedPattern); });
  await page.waitForTimeout(900);
  const playing = await page.locator('#osc-scope-canvas').getAttribute('data-peak');
  await page.evaluate(() => window.__GROOVY_APP__.audio.stop(true));
  ok(Number(playing) > 0.01 && Number(silent || 0) < 0.001, `silent ${silent}, playing ${playing}`);
  return `peak ${silent} before play, ${playing} while playing`;
});
await check('B33', 'Codex F47: every visible button and tab reads at 4.5:1 or better in all three themes', async () => {
  const bad = [];
  for (const th of ['studio-dark', 'paper-light', 'high-contrast']) {
    await page.evaluate(t => window.__GROOVY_APP__.store.setCell('song', { param: 'theme' }, 'value', t), th);
    for (const d of ['1', '2', '3', '4', '5', '6', '7', '8']) {
      await page.keyboard.press(d); await page.waitForTimeout(60);
      bad.push(...(await page.evaluate(() => {
        const lum = c => { const m = c.match(/[\d.]+/g).map(Number); const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
        const bgOf = el => { while (el) { const c = getComputedStyle(el).backgroundColor; if (c && c !== 'transparent' && !c.startsWith('rgba(0, 0, 0, 0)')) return c; el = el.parentElement; } return 'rgb(255,255,255)'; };
        const out = [];
        for (const el of document.querySelectorAll('button, .view-tab')) {
          if (!el.offsetParent || !el.textContent.trim()) continue;
          const cs = getComputedStyle(el); if (Number(cs.opacity) < 0.95) continue;
          const a = lum(cs.color), b = lum(bgOf(el)); const r = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
          if (r < 4.5) out.push(`${document.documentElement.dataset.theme}:${el.textContent.trim().slice(0, 14)} ${r.toFixed(2)}`);
        }
        return out;
      })));
    }
  }
  await page.evaluate(() => window.__GROOVY_APP__.store.setCell('song', { param: 'theme' }, 'value', 'studio-dark'));
  ok(!bad.length, [...new Set(bad)].join(' | '));
  return '3 themes x 8 views, every button at AA (faded helper buttons excepted)';
});
await check('B17', 'No page errors after all of that', async () => { ok(!errors.length, errors.join(' | ')); return '0 errors'; });

await browser.close();
console.log(results.join('\n'));
console.log(`\n${results.length - failed}/${results.length} best-of-both browser checks passed`);
process.exit(failed ? 1 : 0);
