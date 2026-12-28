// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, checked in a real browser on the built page. It builds the page first (and checks that bad rows stop
// the build, each named), then checks the whole thing together: every panel is drawn from rows; the rules refuse a bad
// edit and nothing changes; what the song plays is a pure reading of the rows; every edit is rows and undo walks them;
// the sound engine renders real, unclipped audio offline from the rows and follows mute, effects and automation; sound
// stays off (no audio context) until the person turns it on; the row lens names the row behind a dial; Studio's chart
// engine draws the song and says no in words; less motion is calm; text passes Studio's contrast audit in every theme;
// a phone gets no sideways scroll. Then it runs each view's own checks (views/test_*.js).
// Run: node modules/groovy/loft/test_loft.js            (LOFT_QUICK=1 skips the views' own files)
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'loft.html'), BUILD = path.join(HERE, 'build.py');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

// ---- 0. the build: good rows make the page; each kind of bad row stops it and is named
const built = spawnSync('python3', [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes loft.html from the rows', built.stdout + built.stderr);
function tableCsv(t){ return spawnSync('python3', [BUILD, '--table', t], {encoding: 'utf-8'}).stdout; }
function badBuild(table, edit){ const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'loft-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'); fs.writeFileSync(f, edit(tableCsv(table)));   /* the table drawn from the objects, edited, dropped in beside them */ const out = path.join(dir, 'out.html');
  const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_ROWS: dir, LOFT_OUT: out})}); const res = {code: r.status, text: r.stdout + r.stderr, wrote: fs.existsSync(out)}; fs.rmSync(dir, {recursive: true, force: true}); return res; }
for (const [table, edit, says, name] of [
  ['clips', s => s + 'c99,cowbell,drop,1,2,0\n', /cowbell/, 'a clip on a track that does not exist'],
  ['clips', s => s + 'c99,kick,chorus,1,2,0\n', /chorus/, 'a clip that plays a missing pattern'],
  ['clips', s => s.replace('c01,kick,intro,1,4,0', 'c01,kick,intro,0,4,0'), /whole bar from 1/, 'a clip that starts before bar 1'],
  ['clips', s => s + 'c01,kick,drop,40,1,0\n', /appears twice/, 'two clips with one id'],
  ['strips', s => s.replace(/^kick,Kick,channel,(#\w+),1,0\.9/m, 'kick,Kick,channel,$1,1,1.4'), /level runs from 0 to 1/, 'a strip level above 1'],
  ['routes', s => s.replace('kick,drums,main,1', 'kick,drums,sideways,1'), /main path or a send/, 'a route that is neither main nor send'],
  ['routes', s => s + 'kick,nowhere,send,0.2\n', /nowhere/, 'a route to a strip that does not exist'],
  ['inserts', s => s + 'kick,1,phaser,1\n', /phaser/, 'an effect that is not one of the units'],
  ['partials', s => s.replace('tine_low,1,sine', 'tine_low,1,square'), /sine or a band of noise/, 'a partial that is neither a sine nor noise'],
  ['zones', s => s.replace('keys,1,tine_low', 'keys,1,gong'), /gong/, 'a zone that plays a missing sample'],
  ['notes', s => s + 'drop,keys,2,A4,1.6,0,1,1,1\n', /velocity/, 'a velocity above 1'],
  ['rules', s => s + 'clips,bar,maybe,,\n', /not a kind of rule/, 'a rule row of a kind nobody knows'],
]){ const r = badBuild(table, edit); ok(r.code !== 0 && !r.wrote && says.test(r.text), 'the build refuses ' + name + ', and says so', r.text.slice(0, 300)); }
{ const sum = () => require('crypto').createHash('sha1').update(fs.readFileSync(PAGE)).digest('hex'), a = sum(); spawnSync('python3', [BUILD]); ok(a === sum(), 'building twice gives the same page, byte for byte'); }

(async () => {
  const browser = await chromium.launch(), errs = [];
  const open = async (opts, init) => { const ctx = await browser.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts || {})); if (init) await ctx.addInitScript(init); const p = await ctx.newPage();
    p.on('pageerror', e => errs.push('PAGEERR ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()); });
    await p.goto('file://' + PAGE); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]')); return p; };
  let p = await open(); const E = (f, a) => p.evaluate(f, a);

  // ---- 1. the page is drawn from rows
  const first = await E(() => ({problems: LOFT.problems(LOFT.R), tables: Object.keys(LOFT.COLS).length, rows: Object.keys(LOFT.COLS).reduce((n, t) => n + LOFT.R[t].length, 0),
    panels: [...document.querySelectorAll('[data-panel]')].map(x => x.dataset.panel).sort(), want: LOFT.R.panels.map(x => x.panel).sort(), tabs: [...document.querySelectorAll('.lf-tabs [role=tab]')].map(b => b.textContent), dock: LOFT.R.panels.filter(x => x.area === 'dock').sort((a, b) => a.order - b.order).map(x => x.title),
    song: document.querySelectorAll('.lf-transport .lf-ctl').length, songRows: LOFT.R.controls.filter(c => c.panel === 'song').length, graph: LOFT.graph === null, sound: FEEL.sound}));
  ok(first.problems.length === 0, 'the shipped rows pass every rule, the ones that span rows included', first.problems);
  ok(first.tables === 22 && first.rows > 700, 'the page holds 22 tables', [first.tables, first.rows]);
  ok(JSON.stringify(first.panels) === JSON.stringify(first.want) && JSON.stringify(first.tabs) === JSON.stringify(first.dock), 'the panels and the dock tabs are the panels rows, in their order', [first.panels, first.tabs]);
  ok(first.song === first.songRows && first.song >= 4, 'the transport dials are the control rows of panel "song"', [first.song, first.songRows]);
  ok(first.graph && !first.sound, 'sound is off on first open and nothing audio exists yet');
  for (const t of first.want){ await E(t => LOFT.openPanel(t), t); await p.waitForTimeout(150); const n = await E(t => { const b = LOFT.panelEl(t); return b.children.length && !/not built yet/.test(b.textContent) ? b.textContent.length : 0; }, t); ok(n > 40, 'the ' + t + ' panel is drawn', n); }
  { const b = await E(() => { const x = document.querySelector('[data-panel=arrange] .lf-badge'); return [x.textContent, LOFT.R.tracks.length + LOFT.R.clips.length + LOFT.R.automation.length]; }); ok(b[0] === b[1] + ' rows', 'a panel\'s badge counts the rows it is drawn from', b); }

  // ---- 2. the rules hold edits too: a refused edit changes nothing and says why
  const refuse = async (name, fn, says) => { const r = await E(new Function('return (' + fn + ')()')); ok(r.done === false && r.same && says.test(r.toast) && r.hist === 0, 'refused: ' + name, r); };
  const wrap = body => `() => { const before = JSON.stringify(LOFT.R), done = LOFT.edit('bad', R => { ${body} }); return {done, same: JSON.stringify(LOFT.R) === before, toast: document.querySelector('.lf-toast').textContent, hist: LOFT.history.head}; }`;
  await refuse('a route that sends the sound round in a circle', wrap(`R.routes.find(r => r.from === 'music' && r.to === 'master').to = 'drums'; R.routes.find(r => r.from === 'drums' && r.to === 'master').to = 'music';`), /circle/);
  await refuse('two clips at once on one track', wrap(`R.clips.find(c => c.clip === 'c01').bars = '9';`), /overlap/);
  await refuse('a send into a strip that is not a send', wrap(`R.routes.push({from: 'kick', to: 'music', kind: 'send', amount: '0.3'});`), /send strip/);
  await refuse('a dial past the end of its range', wrap(`R.params.find(x => x.owner === 'keys' && x.param === 'cutoff').value = '99999';`), /between 40 and 16000/);
  await refuse('a zone that ends before it starts', wrap(`R.zones[0].start = '0.9'; R.zones[0].end = '0.2';`), /start before it ends/);
  await refuse('a second master', wrap(`R.strips.push(Object.assign({}, R.strips.find(s => s.kind === 'master'), {strip: 'master2'}));`), /exactly one master/);

  // ---- 3. what the song plays is a pure reading of the rows
  const play = await E(() => { const all = () => { const o = []; for (let a = 0; a < LOFT.val('song', 'bars') * 16; a++) LOFT.notesAt(a).forEach(n => o.push([a, n.channel, n.pitch, n.vel.toFixed(4), n.at.toFixed(5)].join(','))); return o; };
    const a = all(), b = all(); const bar21 = []; for (let x = 320; x < 336; x++) LOFT.notesAt(x).forEach(n => bar21.push(n.channel));
    LOFT.edit('mute', R => { R.clips.filter(c => c.track === 'keys').forEach(c => c.mute = '1'); }); const noKeys = all().filter(s => s.split(',')[1] === 'keys').length; LOFT.undo();
    LOFT.edit('seed', R => { R.params.find(x => x.owner === 'song' && x.param === 'seed').value = '7'; }); const c = all(); LOFT.undo();
    const gap = []; for (let x = 16 * 16; x < 17 * 16; x++) LOFT.notesAt(x).forEach(n => gap.push(n.channel));
    return {n: a.length, same: JSON.stringify(a) === JSON.stringify(b), keys: a.filter(s => s.split(',')[1] === 'keys').length, noKeys, seedDiffers: JSON.stringify(a) !== JSON.stringify(c), back: JSON.stringify(all()) === JSON.stringify(a), bar21: [...new Set(bar21)].sort(), gap: [...new Set(gap)].sort()}; });
  ok(play.n > 1500 && play.same, 'the same rows play the same notes every time (chance and humanize are seeded)', play.n);
  ok(play.keys > 50 && play.noKeys === 0, 'muting a track\'s clips takes its notes out', [play.keys, play.noKeys]);
  ok(play.seedDiffers && play.back, 'another seed falls another way, and undo brings the first song back');
  ok(play.bar21.length === 11 && !play.gap.includes('kick') && play.gap.includes('pad'), 'bar 21 (the drop) plays all 11 tracks; bar 17 (the break) has the pad and no kick', [play.bar21, play.gap]);
  ok(await E(() => Math.abs(LOFT.autoAt(1)['bass#1|cutoff'] - 500) < 1e-6 && Math.abs(LOFT.autoAt(3)['bass#1|cutoff'] - 1200) < 1e-6 && Math.abs(LOFT.autoAt(40)['bass#1|cutoff'] - 400) < 1e-6), 'automation is a straight line between its points, and holds past the last one');

  // ---- 4. an edit is rows: one gesture, one entry; undo and redo walk it; the lens names the row
  await p.focus('.lf-transport .lf-knob[data-param=swing]'); await p.keyboard.press('ArrowUp');
  const ed = await E(() => ({v: LOFT.val('song', 'swing'), head: LOFT.history.head, label: LOFT.history.groups[0].label, ops: LOFT.history.groups[0].ops.map(o => [o.t, o.k, o.b.value, o.a.value]), lens: document.querySelector('.lf-lens').textContent, text: document.querySelector('.lf-transport .lf-knob[data-param=swing]').getAttribute('aria-valuetext'), csv: LOFT.editsCSV().trim().split('\n').length}));
  ok(ed.v === 57 && ed.head === 1 && JSON.stringify(ed.ops) === JSON.stringify([['params', 'song|swing', '56', '57']]), 'an arrow key on the swing dial writes one edit to one params row', ed);
  ok(/params/.test(ed.lens) && /owner=song/.test(ed.lens) && /57/.test(ed.lens) && ed.text === '57 %' && ed.csv === 2, 'the lens shows the row behind the dial, and the edit is one line of the edits CSV', ed);
  await p.keyboard.press('Control+z'); const un = await E(() => [LOFT.val('song', 'swing'), LOFT.history.head]); await p.keyboard.press('Control+Shift+z'); const re = await E(() => [LOFT.val('song', 'swing'), LOFT.history.head]);
  ok(un[0] === 56 && un[1] === 0 && re[0] === 57 && re[1] === 1, 'Ctrl+Z takes it back and Ctrl+Shift+Z brings it again', [un, re]);
  await p.reload(); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]')); ok(await E(() => LOFT.val('song', 'swing') === 57 && LOFT.history.head === 1), 'the edits are kept in this browser and come back on reload');
  await E(() => LOFT.reset()); ok(await E(() => LOFT.val('song', 'swing') === 56 && JSON.stringify(LOFT.R) === JSON.stringify(LOFT.SHIPPED)), '"Back to the shipped song" is the shipped rows again');
  // B35 L6 (loft-history-clone): mute, unmute, undo, undo, redo must restore mute='1', never alias live R rows
  { const l6 = await E(() => {
    LOFT.edit('Mute c01', R => { R.clips.find(c => c.clip === 'c01').mute = '1'; });
    LOFT.edit('Unmute c01', R => { R.clips.find(c => c.clip === 'c01').mute = '0'; });
    const g0a = LOFT.history.groups[0].ops[0].a.mute;
    LOFT.undo(); const u1 = LOFT.R.clips.find(c => c.clip === 'c01').mute;
    LOFT.undo(); const u2 = LOFT.R.clips.find(c => c.clip === 'c01').mute;
    LOFT.redo(); const r1 = LOFT.R.clips.find(c => c.clip === 'c01').mute;
    LOFT.reset();
    return {g0a, u1, u2, r1};
  });
  ok(l6.g0a === '1' && l6.u1 === '1' && l6.u2 === '0' && l6.r1 === '1', 'mute, unmute, undo, undo, redo restores mute=1 without mutating saved history', l6); }
  { const m = await E(() => { const b = document.querySelector('.lf-transport button[aria-haspopup=menu]'); b.click(); const it = [...document.querySelectorAll('.lf-menu button')]; const r = {n: it.length, focus: document.activeElement === it[0]}; return r; }); await p.keyboard.press('ArrowDown'); const second = await E(() => document.activeElement.textContent); await p.keyboard.press('Escape');
    ok(m.n >= 4 && m.focus && /edits/.test(second) && await E(() => !document.querySelector('.lf-menu')), 'the Files menu opens with focus inside, arrows move, Esc closes', [m, second]); }
  ok(await E(() => { const t = LOFT.toCSV('clips').trim().split('\n'); return t.length === LOFT.R.clips.length + 1 && t[0] === LOFT.COLS.clips.join(','); }), 'a table saves as CSV with its header and every row');

  await E(() => {
    const song = JSON.parse(JSON.stringify(LOFT.SHIPPED));
    song.clips.find(c => c.clip === 'c02').mute = '1';
    LOFT.load(song);
    LOFT.edit('Delete c01', r => r.clips.splice(r.clips.findIndex(c => c.clip === 'c01'), 1));
  });
  await p.reload(); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]'));
  ok(await E(() => LOFT.find('clips', {clip:'c02'}).mute === '1' && !LOFT.find('clips', {clip:'c01'}) &&
    LOFT.history.head === 1), 'reload keeps a loaded song and its subsequent deletion');
  await E(() => LOFT.reset());

  // ---- 5. the engine renders real sound from the rows, and follows them
  const snd = await E(async () => { const rms = async o => { const b = await LOFT.render(Object.assign({fromBar: 21, toBar: 21, tail: .4}, o)), d = b.getChannelData(0); let sq = 0, pk = 0; for (let i = 0; i < d.length; i++){ sq += d[i] * d[i]; pk = Math.max(pk, Math.abs(d[i])); } return {rms: Math.sqrt(sq / d.length), pk, n: d.length, sr: b.sampleRate}; };
    const out = {}; out.full = await rms({}); out.keys = await rms({only: 'keys'}); out.kick = await rms({only: 'kick'});
    LOFT.edit('mute keys', R => { R.strips.find(s => s.strip === 'keys').mute = '1'; }); out.keysMuted = await rms({only: 'keys'}); LOFT.undo();
    LOFT.edit('solo kick', R => { R.strips.find(s => s.strip === 'kick').solo = '1'; }); out.soloKick = await rms({}); LOFT.undo();
    LOFT.edit('dark keys', R => { R.params.find(x => x.owner === 'keys' && x.param === 'cutoff').value = '200'; R.params.find(x => x.owner === 'keys' && x.param === 'f_env').value = '0'; }); out.keysDark = await rms({only: 'keys'}); LOFT.undo();
    LOFT.edit('echo off', R => { R.inserts.find(x => x.strip === 'echo').on = '0'; }); out.noEcho = await rms({only: 'keys'}); LOFT.undo();
    LOFT.edit('thin recipe', R => { R.partials.filter(x => x.sample === 'tine_high' && x.partial !== '1').forEach(x => x.amp = '0'); R.partials.filter(x => x.sample === 'tine_low' && x.partial !== '1').forEach(x => x.amp = '0'); }); out.keysThin = await rms({only: 'keys'}); LOFT.undo();
    const bassAt = async hz => { LOFT.edit('ride', R => { R.automation.filter(x => x.owner === 'bass#1').forEach(x => x.value = String(hz)); }); const r = await rms({fromBar: 1, toBar: 1, only: 'bass'}); LOFT.undo(); return r.rms; }; out.auto = [await bassAt(60), await bassAt(12000)];
    const long = await LOFT.render({fromBar: 1, toBar: 8, tail: 1, rate: 22050}); out.long = [long.length, Math.ceil((8 * 16 * LOFT.stepDur() + 1) * 22050)]; const seams = []; const d = long.getChannelData(0), per = Math.round(4 * 16 * LOFT.stepDur() * 22050); let sq = 0; for (let i = per - 200; i < per + 200; i++) sq += d[i] * d[i]; out.seam = Math.sqrt(sq / 400);
    out.same = JSON.stringify(LOFT.R) === JSON.stringify(LOFT.SHIPPED); out.graph = LOFT.graph === null; return out; });
  ok(snd.full.rms > .03 && snd.full.pk < 1 && snd.full.sr === 44100, 'bar 21 renders to real sound that does not clip', snd.full);
  ok(snd.keys.rms > .005 && snd.kick.rms > .005 && snd.keys.rms < snd.full.rms, 'one track can be rendered alone (the sampler and a Groovy voice both sound)', [snd.keys.rms, snd.kick.rms]);
  ok(snd.keysMuted.rms < 1e-5, 'a muted strip is silent', snd.keysMuted.rms);
  ok(Math.abs(snd.soloKick.rms - snd.kick.rms) / snd.kick.rms < .25, 'solo leaves only that strip (and what its group and sends make of it)', [snd.soloKick.rms, snd.kick.rms]);
  ok(snd.keysDark.rms < snd.keys.rms * .8, 'closing the sampler\'s filter makes it quieter: the dial rows reach the sound', [snd.keysDark.rms, snd.keys.rms]);
  ok(Math.abs(snd.noEcho.rms - snd.keys.rms) > snd.keys.rms * .005, 'switching an effect off changes the sound: the inserts rows are the chain', [snd.noEcho.rms, snd.keys.rms]);
  ok(Math.abs(snd.keysThin.rms - snd.keys.rms) > snd.keys.rms * .01, 'changing a sample\'s partials changes the sound: the sample is rows', [snd.keysThin.rms, snd.keys.rms]);
  ok(snd.auto[1] > snd.auto[0] * 1.5, 'automation rides the bass filter: the same bar is louder with the line held open than held shut', snd.auto);
  ok(Math.abs(snd.long[0] - snd.long[1]) <= 2 && snd.seam > .001, 'a long render is laid end to end from four-bar pieces with no hole at the seam', [snd.long, snd.seam]);
  ok(snd.same && snd.graph, 'rendering offline changes no rows and starts no live sound');

  // ---- 6. the clock: silent until sound is on, then real
  await E(() => LOFT.play(0)); await p.waitForTimeout(900); const silent = await E(() => ({pos: LOFT.pos(), on: LOFT.playing, graph: LOFT.graph === null, quiet: !document.querySelector('.lf-quiet').hidden, pressed: document.querySelector('.lf-play').getAttribute('aria-pressed')})); await E(() => LOFT.stop());
  ok(silent.on && silent.pos > 2 && silent.graph && silent.quiet && silent.pressed === 'true', 'with sound off the song still runs, silently, and says so', silent);
  ok(await E(() => !LOFT.playing && LOFT.pos() % 16 === 0), 'Stop parks the playhead on a bar');
  await p.close(); p = await open({}, () => { try { localStorage.setItem('derpy-sound', 'on'); } catch (e) {} });
  await p.click('.lf-play'); await p.waitForTimeout(1600); const loud = await p.evaluate(() => { let pk = 0; const m = LOFT.meter('*'), k = LOFT.meter('kick'); return {sound: FEEL.sound, graph: !!LOFT.graph, state: LOFT.graph && LOFT.graph.C.state, pos: LOFT.pos(), m, k, spec: !!LOFT.spectrum()}; });
  await p.keyboard.press('Space'); const stopped = await p.evaluate(() => !LOFT.playing);
  ok(loud.sound && loud.graph && loud.pos > 4 && loud.m && loud.m.peak > 0 && loud.spec, 'with sound on, Play starts the audio graph and the master meter moves', loud);
  ok(stopped, 'Space stops it');
  { const r = await p.evaluate(async () => { const before = Object.keys(LOFT.graph.units).sort(); LOFT.edit('add', R => { R.inserts.push({strip: 'lead', slot: '1', unit: 'drive', on: '1'}); R.params.push({owner: 'lead#1', param: 'amount', value: '0.3'}, {owner: 'lead#1', param: 'tone', value: '8000'}); }); LOFT.audition('lead', 69, .8, .2); await new Promise(r => setTimeout(r, 60)); const after = Object.keys(LOFT.graph.units).sort(); LOFT.undo(); return [before.includes('lead#1'), after.includes('lead#1')]; }); ok(!r[0] && r[1], 'adding an insert row rebuilds the live graph with that unit in it', r); }
  await p.close(); p = await open();

  // ---- 7. Studio's chart engine on the song: it draws, and its refusals are words that are kept
  await p.evaluate(() => LOFT.openPanel('insight')); await p.waitForTimeout(300);
  const ch = await p.evaluate(() => { const cards = [...document.querySelectorAll('.in-card')].filter(c => !c.closest('.in-hands')), res = {drawn: cards.filter(c => c.querySelector('svg, table')).length, n: cards.length};
    const c = cards[0], s = c.querySelector('select'); s.value = 'hist'; s.dispatchEvent(new Event('change')); res.no = (c.querySelector('.lf-refused') || {}).textContent; res.kept = LOFT.refusals.some(r => r.mark === 'hist'); s.value = 'area'; s.dispatchEvent(new Event('change')); res.back = !!c.querySelector('svg') && !c.querySelector('.lf-refused');
    const tot = [...document.querySelectorAll('.in-stat')].map(x => x.textContent); let n = 0; for (let a = 0; a < LOFT.val('song', 'bars') * 16; a++) n += LOFT.notesAt(a).length; res.stat = tot.some(t => t.indexOf(String(n)) === 0); res.marks = s.options.length; return res; });
  ok(ch.n === 5 && ch.drawn >= 4 && ch.marks >= 12, 'four song charts are drawn by Studio\'s engine (the fifth waits to be measured), each offering every mark', ch);
  ok(/row-level values/.test(ch.no || '') && ch.kept && ch.back, 'a mark that can\'t draw these rows says why, the reason is kept, and the chart comes back', ch.no);
  ok(ch.stat, 'the notes-played tile is the count the engine would play');
  await p.evaluate(() => LOFT.openPanel('findings')); const fd = await p.evaluate(() => ({rows: document.querySelectorAll('.lf-find tbody tr').length, want: LOFT.R.findings.length, live: (document.querySelector('.lf-livefind') || {}).textContent || ''}));
  ok(fd.rows === fd.want && fd.want >= 20 && /hist/.test(fd.live), 'the Findings tab lists the findings rows and what the engine refused just now', fd);
  await p.evaluate(() => LOFT.openPanel('insight')); await p.click('.in-card:last-child button'); await p.waitForFunction(() => /Measured/.test(document.querySelector('.lf-toast').textContent), null, {timeout: 120000});
  ok(await p.evaluate(() => !!document.querySelector('.in-card:last-child svg') && !document.querySelector('.in-card:last-child .lf-refused')), 'the song is rendered from the rows, measured bar by bar, and drawn as a line');

  // ---- 8. keyboard: tabs, panel keys, shortcuts sheet
  await p.focus('.lf-tabs [role=tab][aria-selected=true]'); await p.keyboard.press('ArrowRight'); const tab2 = await p.evaluate(() => document.querySelector('.lf-tabs [aria-selected=true]').dataset.tab); await p.keyboard.press('Alt+m'); const tab3 = await p.evaluate(() => document.querySelector('.lf-tabs [aria-selected=true]').dataset.tab);
  ok(tab2 === 'rows' && tab3 === 'mixer', 'arrow keys move along the dock tabs and Alt+M opens the mixer', [tab2, tab3]);
  await p.keyboard.press('?'); ok(await p.evaluate(() => document.querySelector('.lf-keys').open), '? opens the shortcut sheet'); await p.keyboard.press('Escape');
  ok(await p.evaluate(() => [...document.querySelectorAll('.lf-ctl[role=slider]')].every(e => e.getAttribute('aria-label') && e.getAttribute('aria-valuetext') && e.tabIndex === 0)), 'every dial is a named slider with its value in words');

  // ---- 9. less motion is calm; contrast in every theme; a phone
  await p.close(); p = await open({reducedMotion: 'reduce'}); await p.evaluate(() => LOFT.play(0)); await p.waitForTimeout(700);
  const calm = await p.evaluate(() => ({calm: LOFT.calm(), cls: document.body.classList.contains('feel-calm'), beat: !!document.querySelector('.lf-play.lf-beat'), knob: getComputedStyle(document.querySelector('.lf-knob svg')).transitionDuration})); await p.evaluate(() => LOFT.stop());
  ok(calm.calm && calm.cls && !calm.beat && /^0s/.test(calm.knob), 'with less motion asked for, nothing pulses or eases', calm);
  await p.close(); p = await open(); const themes = await p.evaluate(() => window.FEEL_ROWS.themes.map(t => t.theme)), failing = [];
  for (const tab of ['mixer', 'instrument', 'routing', 'insight', 'rows', 'findings', 'prompts', 'balls']){ await p.evaluate(t => LOFT.openPanel(t), tab); await p.waitForTimeout(200);
    for (const t of themes){ await p.evaluate(t => FEEL.setTheme(t), t); await p.waitForTimeout(650); const a = await p.evaluate(() => FEEL.audit()); if (a.length) failing.push([tab, t, a.length, a[0]]); } }
  ok(themes.length >= 15 && !failing.length, `text passes Studio's contrast audit on every panel in all ${themes.length} themes`, failing.slice(0, 4));
  await p.close(); p = await open({viewport: {width: 390, height: 800}}); await p.waitForTimeout(300);
  const phone = []; for (const tab of ['mixer', 'instrument', 'routing', 'insight', 'rows', 'findings', 'prompts', 'balls']){ await p.evaluate(t => LOFT.openPanel(t), tab); await p.waitForTimeout(200); const w = await p.evaluate(() => document.documentElement.scrollWidth); if (w > 392) phone.push([tab, w]); }
  ok(!phone.length, 'at phone width no panel makes the page scroll sideways', phone);
  // AG-21 / B157-08. Keep the panel mounted across both directions of an edit.
  await p.close(); p = await open();
  const counts = await E(() => {
    LOFT.openPanel('objects');
    const hint = document.querySelector('#lf-objects .lf-hint');
    const read = () => [parseInt(hint.textContent), Number(document.querySelector('#lf-objects [data-kind="kind:note"] small').textContent),
      hint.textContent.includes('Nothing changed since the gate.')];
    const before = read();
    LOFT.edit('Remove note', r => r.notes.pop());
    const removed = read();
    LOFT.undo();
    const restored = read();
    LOFT.edit('Add note', r => r.notes.push({...r.notes.at(-1), step: '15'}));
    const added = read();
    LOFT.undo();
    return [before, removed, restored, added, read()];
  });
  const [total, notes] = counts[0];
  ok(JSON.stringify(counts) === JSON.stringify([[total, notes, true], [total-1, notes-1, false], [total, notes, true],
    [total+1, notes+1, false], [total, notes, true]]), 'Objects tracks live totals, notes and proposed deletions through undo', counts);
  ok(errs.length === 0, 'no page errors anywhere', errs.slice(0, 5));
  await browser.close();

  // ---- 10. each view's own checks
  if (!process.env.LOFT_QUICK) for (const f of fs.readdirSync(path.join(HERE, 'views')).filter(f => /^test_.*\.js$/.test(f)).sort()){ const r = spawnSync('node', [path.join(HERE, 'views', f)], {encoding: 'utf-8'}), m = /(\d+) passed, (\d+) failed/.exec(r.stdout || '');
    if (m){ pass += +m[1]; fail += +m[2]; console.log('  ' + f + ': ' + m[0]); if (+m[2]) console.log(r.stdout.split('\n').filter(l => /^FAIL/.test(l)).join('\n')); } else { fail++; console.log('FAIL ' + f + ' did not finish: ' + (r.stdout + r.stderr).slice(-400)); } }
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.error('CRASH', e); process.exit(1); });
