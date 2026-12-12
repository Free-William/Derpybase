// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy's other songs, checked in a real browser: the Browser lists them; picking one swaps the song's rows in as one
// edit that breaks no rule and that Undo takes back; each is the rows its run left (receipt/songs/<song>/state); each
// renders to real, unclipped sound in a busy bar; they open on the studio the talk run built too.
// Run: node modules/groovy/loft/views/test_songs.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), SD = path.join(LOFTDIR, 'receipt', 'songs'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'songs-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0; const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 500) : '')); } };
const WANT = {house: {bpm: 124, bars: 60, busy: 40}, techno: {bpm: 134, bars: 64, busy: 45}, dense: {bpm: 150, bars: 76, busy: 40}};
(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes the page with the songs inside', built.stdout + built.stderr);
  const browser = await chromium.launch(), p = await browser.newPage({viewport: {width: 1440, height: 900}}), errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + PAGE); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]'));
  const E = (f, a) => p.evaluate(f, a);
  ok(await E(() => [...document.querySelectorAll('#lf-browser .br-song')].map(b => b.dataset.song).join() === 'first,house,techno,dense,buzzer,mauiwowi,tectonic'), 'the Browser lists the first song, the three built by asking and the three by other people');
  const csvOf = () => E(() => { const o = {}; ['channels', 'tones', 'patterns', 'notes', 'tracks', 'clips', 'routes', 'inserts', 'instruments', 'samples', 'partials', 'zones', 'automation', 'strips', 'params'].forEach(t => o[t] = LOFT.toCSV(t)); return o; });
  const shipped = await csvOf(), sorted = s => s.trim().split('\n').sort().join('\n');
  for (const id of Object.keys(WANT)){ const w = WANT[id];
    await p.click('#lf-browser .br-song[data-song=' + id + ']'); await p.waitForTimeout(400);
    const st = await E(() => ({label: LOFT.history.groups[LOFT.history.head - 1].label, head: LOFT.history.head, bad: LOFT.problems(LOFT.R), bpm: +LOFT.val('song', 'bpm'), bars: +LOFT.val('song', 'bars'), tracks: LOFT.R.tracks.length, lanes: document.querySelectorAll('#lf-arrange .ar-clip').length, clips: LOFT.R.clips.length}));
    ok(/^Song: /.test(st.label) && st.bad.length === 0 && st.bpm === w.bpm && st.bars === w.bars, id + ' opens as one edit that breaks no rule, at its own tempo and length', st);
    ok(st.clips > 15 && st.lanes === st.clips, id + ': the arrangement draws every clip', st);
    const now = await csvOf(), differ = Object.keys(now).filter(t => sorted(now[t]) !== sorted(fs.readFileSync(path.join(SD, id, 'state', t + '.csv'), 'utf-8')));
    ok(!differ.length, id + ' is exactly the rows its run left in receipt/songs/' + id + '/state', differ);
    const snd = await E(async bar => { let n = 0; const bars = +LOFT.val('song', 'bars'); for (let a = 0; a < bars * 16; a++) n += LOFT.notesAt(a).length; const b = await LOFT.render({fromBar: bar, toBar: bar + 1, tail: .3}), d = b.getChannelData(0); let s = 0, pk = 0; for (let i = 0; i < d.length; i++){ s += d[i] * d[i]; pk = Math.max(pk, Math.abs(d[i])); } return {n, rms: +Math.sqrt(s / d.length).toFixed(4), pk: +pk.toFixed(3)}; }, w.busy);
    ok(snd.n > 1500 && snd.rms > .02 && snd.pk < 1, id + ' plays its notes and a busy bar renders to real, unclipped sound', snd); console.log('  ' + id + ': ' + JSON.stringify(snd));
    const disk = fs.readdirSync(path.join(SD, id, 'steps')).filter(f => /^\d\d\.json$/.test(f)).map(f => JSON.parse(fs.readFileSync(path.join(SD, id, 'steps', f), 'utf-8')));
    ok(disk.length >= 4 && disk.every(d => d.ops && d.tries[d.tries.length - 1].refused === null), id + ': every one of its asks was accepted in the end, tries kept'); }
  ok(await E(() => { LOFT.undo(); return +LOFT.val('song', 'bpm') === 134 && LOFT.R.tracks.length === 8; }), 'Undo brings the song before it back');
  await p.click('#lf-browser .br-song[data-song=first]'); await p.waitForTimeout(400);
  const back = await csvOf(); ok(Object.keys(back).every(t => sorted(back[t]) === sorted(shipped[t])), 'the first song comes back row for row', Object.keys(back).filter(t => sorted(back[t]) !== sorted(shipped[t])));
  // on the studio the talk run built: the panels stay, the song changes
  ok(await E(() => LOFT.build.run({fast: true})), 'the talk run replays'); const panels = await E(() => LOFT.R.panels.map(x => x.panel).join());
  const r = await E(() => { const r = LOFT.songs.open('dense'); return {ok: r.ok, why: r.why, bad: LOFT.problems(LOFT.R).length, panels: LOFT.R.panels.map(x => x.panel).join(), notes: LOFT.R.notes.length}; });
  ok(r.ok && r.bad === 0 && r.panels === panels && r.notes > 700, 'a song opens on the studio built by talking: its panels stay and the song is swapped', r);
  ok(await E(() => !LOFT.songs.open('polka').ok), 'a song that is not there is refused');
  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
