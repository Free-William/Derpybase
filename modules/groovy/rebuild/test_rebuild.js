#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Deterministic headless test & mutation suite for Groovy Rebuild (B38).
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const HERE = __dirname;
const ROOT = path.resolve(HERE, '..', '..', '..');
const E = require(path.join(HERE, 'engine.js'));
const S = require(path.join(HERE, 'scores.js'));
const ST = require(path.join(HERE, 'stage.js'));
const DV = require(path.join(ROOT, 'semantic-layer', 'ux', 'viz', 'viz.js'));

let passed = 0;
let failed = 0;
function check(name, fn) {
  try {
    fn();
    passed++;
  } catch (err) {
    failed++;
    console.error(`FAIL: ${name}\n  ${err.stack || err.message}`);
  }
}

const htmlPath = path.join(HERE, 'groovy-rebuild.html');
const html = fs.readFileSync(htmlPath, 'utf8');

// Extract embedded SUITE_OBJECTS and GROOVY_DATA cleanly from built HTML using sandboxed VM
function loadBuiltData() {
  const m1 = /window\.SUITE_OBJECTS=(\{[\s\S]*?\});\nwindow\.FEEL_ROWS=/.exec(html);
  const m2 = /window\.GROOVY_DATA=(\{[\s\S]*?\});\n/.exec(html);
  assert(m1, 'SUITE_OBJECTS payload present');
  assert(m2, 'GROOVY_DATA payload present');
  const suiteObjects = JSON.parse(m1[1]);
  const groovyData = JSON.parse(m2[1]);

  // Execute Studio's real objects.js against SUITE_OBJECTS in a lightweight VM
  const objSrc = fs.readFileSync(path.join(ROOT, 'semantic-layer', 'ux', 'suite', 'objects.js'), 'utf8');
  const sandbox = { window: { SUITE_OBJECTS: suiteObjects }, Date };
  vm.runInNewContext(objSrc, sandbox);
  const tables = {};
  Object.keys(sandbox.window.SUITE_OBJ.SP).forEach(name => {
    tables[name] = sandbox.window.SUITE_ROWS[name];
  });
  return { suiteObjects, groovyData, suiteObj: sandbox.window.SUITE_OBJ, tables };
}

const { suiteObjects, groovyData, suiteObj, tables } = loadBuiltData();

// 1. Pagekit & bundle integrity
check('pagekit: zero unreplaced slot markers', () => {
  const markers = ['/*STYLE_OBJVIEW*/', '/*STYLE_FEEL*/', '/*STYLE_REBUILD*/', '/*DATA_PAYLOAD*/',
    '/*SCRIPT_OBJECTS*/', '/*SCRIPT_OBJVIEW*/', '/*SCRIPT_VIZ*/', '/*SCRIPT_GEOMETRY*/',
    '/*SCRIPT_FEEL*/', '/*SCRIPT_ENGINE*/', '/*SCRIPT_SCORES*/', '/*SCRIPT_AUDIO*/', '/*SCRIPT_STAGE*/', '/*SCRIPT_UI*/'];
  markers.forEach(mk => assert(!html.includes(mk), 'Unreplaced marker: ' + mk));
});

check('pagekit: UTF-8 LF line endings (no CRLF)', () => {
  assert(!html.includes('\r\n'), 'Built HTML should use LF line endings');
});

check('objects foundation: real Studio objects.js projects all 22 spinoffs', () => {
  assert.strictEqual(Object.keys(suiteObj.SP).length, 22);
  assert.strictEqual(tables.rules.length, 91); // 85 single-row + 6 folded-in cross-row invariants
  assert.strictEqual(tables.balls.length, 8);
  assert.strictEqual(tables.panels.length, 11);
  assert.strictEqual(tables.channels.length, 11);
  assert.strictEqual(tables.sounds.length, 26);
  assert.strictEqual(suiteObjects.receipt.gate.length, 0);
});

check('objects foundation: SUITE_OBJ.follow() walks bidirectional relationships', () => {
  const kickSounds = suiteObj.follow('channel:kick', 'sounds_as');
  assert.deepStrictEqual(Array.from(kickSounds), ['sound:kick_round']);
  const revChannels = suiteObj.follow('sound:kick_round', 'channels');
  assert(revChannels.includes('channel:kick'), 'inverse follow should find channel:kick');
  const introNotes = suiteObj.follow('pattern:intro', 'contains');
  assert(introNotes.length > 0, 'pattern:intro contains notes');
});

// 2. 85-rule validation on default + all 3 credited songs + empty
check('rules: 0 violations on default Groovy studio', () => {
  const errs = E.validateTables(tables, tables.rules);
  assert.deepStrictEqual(errs, []);
});

check('rules: 0 violations on empty studio and credited songs', () => {
  const st = E.createState(tables);
  assert.strictEqual(E.loadSong(st, 'empty').ok, true);
  Object.keys(groovyData.songs).forEach(sid => {
    const st2 = E.createState(tables);
    const res = E.loadSong(st2, sid, groovyData.songs[sid].tables);
    assert.strictEqual(res.ok, true, `song ${sid} failed rules: ${JSON.stringify(res.errors && res.errors.slice(0, 3))}`);
  });
});

// 3. Adversarial rule-gate refusal tests (atomic: zero state corruption!)
check('gate refuses dangling ref (unknown channel on note) with zero state change', () => {
  const st = E.createState(tables);
  const beforeN = st.tables.notes.length;
  const res = E.toggleNote(st, 'groove', 'nonexistent_channel', 0, '');
  assert.strictEqual(res.ok, false);
  assert(res.errors.some(e => e.rule === 'ref' && e.table === 'notes'));
  assert.strictEqual(st.tables.notes.length, beforeN);
  assert.strictEqual(st.refusals.length, 1);
});

check('gate refuses out-of-range velocity (1.5 > 1) and negative ratchet', () => {
  const st = E.createState(tables);
  const n = st.tables.notes[0];
  const r1 = E.setNoteField(st, n.pattern, n.channel, n.step, n.pitch, 'velocity', 1.5);
  assert.strictEqual(r1.ok, false);
  assert(r1.errors.some(e => e.rule === 'range' && e.col === 'velocity'));
  const r2 = E.setNoteField(st, n.pattern, n.channel, n.step, n.pitch, 'ratchet', 2.5);
  assert.strictEqual(r2.ok, false, 'non-whole ratchet must be refused');
  assert(r2.errors.some(e => e.rule === 'range' && e.col === 'ratchet'));
});

check('gate refuses invalid enum (in rule) and duplicate primary key', () => {
  const st = E.createState(tables);
  const r1 = E.setStrip(st, 'kick', 'mute', '2');
  assert.strictEqual(r1.ok, false);
  assert(r1.errors.some(e => e.rule === 'in'));
  const dupClip = Object.assign({}, st.tables.clips[0]);
  const r2 = E.addClip(st, dupClip);
  assert.strictEqual(r2.ok, false);
  assert(r2.errors.some(e => e.rule === 'key'));
});

// 4. Transactions, undo/redo, and tone revision history
check('transactions: toggleNote + undo + redo preserve exact row state', () => {
  const st = E.createState(tables);
  const before = st.tables.notes.length;
  const r1 = E.toggleNote(st, 'intro', 'kick', 4, '');
  assert.strictEqual(r1.ok, true);
  assert.strictEqual(st.tables.notes.length, before + 1);
  assert.strictEqual(E.undo(st).ok, true);
  assert.strictEqual(st.tables.notes.length, before);
  assert.strictEqual(E.redo(st).ok, true);
  assert.strictEqual(st.tables.notes.length, before + 1);
});

check('tone history: setTone appends new rev without overwriting rev 1', () => {
  const st = E.createState(tables);
  const prevRevs = st.tables.tones.filter(t => t.channel === 'bass').length;
  const r = E.setTone(st, 'bass', { cutoff: '3200', drive: '0.2' });
  assert.strictEqual(r.ok, true);
  const nowRevs = st.tables.tones.filter(t => t.channel === 'bass');
  assert.strictEqual(nowRevs.length, prevRevs + 1);
  assert.strictEqual(nowRevs[nowRevs.length - 1].rev, String(prevRevs + 1));
  assert.strictEqual(nowRevs[0].rev, '1');
});

// 5. Deterministic sequencer & scheduler tests
check('scheduler: identical seed produces byte-identical events', () => {
  const a = E.scheduleSong(tables);
  const b = E.scheduleSong(tables);
  assert(a.events.length > 100, 'default song schedules >100 events');
  assert.deepStrictEqual(a.events, b.events);
});

check('scheduler: swing delays odd steps on hat (swing=1) but NOT kick (swing=0)', () => {
  const st = E.createState(tables);
  E.setParam(st, 'song', 'humanize', '0');
  E.setParam(st, 'song', 'swing', '65');
  E.toggleNote(st, 'groove', 'kick', 1, '');
  const s = E.scheduleSong(st.tables, { mode: 'pattern', pattern: 'groove' });
  const k1 = s.events.find(e => e.channel === 'kick' && e.step === 1);
  const h1 = s.events.find(e => e.channel === 'hat' && e.step === 1);
  assert(k1 && h1, 'both step-1 events present');
  assert(Math.abs(k1.time - s.stepSec) < 1e-6, 'kick should stay straight on odd step');
  assert(h1.time > s.stepSec + 0.02, 'hat should be delayed by swing on odd step');
});

check('scheduler: ratchet=3 emits 3 sub-hits inside one step', () => {
  const st = E.createState(tables);
  E.setParam(st, 'song', 'humanize', '0');
  E.toggleNote(st, 'intro', 'snare', 3, '', { ratchet: 3 });
  const s = E.scheduleSong(st.tables, { mode: 'pattern', pattern: 'intro' });
  const hits = s.events.filter(e => e.channel === 'snare' && e.step === 3);
  assert.strictEqual(hits.length, 3);
  assert(hits[1].time > hits[0].time && hits[2].time > hits[1].time);
});

check('scheduler: solo silences non-soloed channels; loop restricts bar range', () => {
  const st = E.createState(tables);
  E.setStrip(st, 'kick', 'solo', '1');
  const rt = E.computeRouting(st.tables);
  assert(rt.toMaster.kick > 0, 'soloed kick reaches master');
  assert.strictEqual(rt.toMaster.snare, 0, 'non-soloed snare muted');

  const st2 = E.createState(tables);
  E.setParam(st2, 'song', 'loop', '1');
  E.setParam(st2, 'song', 'loop_from', '5');
  E.setParam(st2, 'song', 'loop_to', '6');
  const s2 = E.scheduleSong(st2.tables, { respectLoop: true });
  assert.strictEqual(s2.totalBars, 2);
  assert(s2.events.every(e => e.bar >= 5 && e.bar <= 6));
});

check('automation: linear interpolation between bar points', () => {
  const v = E.sampleAutomation(tables.automation, 'bass#1', 'cutoff', 19);
  // bar 17 -> 700, bar 21 -> 4200 => midpoint bar 19 = 2450
  assert(Math.abs(v - 2450) < 1e-6, `expected 2450, got ${v}`);
});

check('routing: synthetic route cycle terminates cleanly without stack overflow', () => {
  const t = JSON.parse(JSON.stringify(tables));
  t.routes.push({ from: 'drums', to: 'music', kind: 'send', amount: '0.5' });
  t.routes.push({ from: 'music', to: 'drums', kind: 'send', amount: '0.5' });
  const rt = E.computeRouting(t);
  assert(rt.toMaster.kick > 0 && isFinite(rt.load.master));
});

// 6. Cross-panel highlighting (cross.csv)
check('cross.csv: picking a track keeps co-occurring tracks lit and never dims buses/master', () => {
  const cr = E.computeCross(tables, 'lead');
  assert.strictEqual(cr.dimTracks.lead, undefined);
  assert.strictEqual(cr.dimStrips.drums, undefined, 'group strip never dimmed');
  assert.strictEqual(cr.dimStrips.master, undefined, 'master strip never dimmed');
  assert(Object.keys(cr.activeBars).length > 0);
});

// 7. Studio DViz chart engine integration
check('DViz integration: all 4 Song Charts render valid SVG with honest none states', () => {
  groovyData.charts.forEach(c => {
    const f = E.buildChartFrame(tables, c, DV);
    const mark = DV.MARKS[c.mark] ? c.mark : 'bar';
    const res = DV.render(f, { mark, width: 320, height: 180 });
    assert(res && res.html && res.html.includes('<svg'), `chart ${c.chart} rendered SVG`);
  });
  // Empty song bar density must emit st='none', never fake 0
  const st = E.createState(tables);
  E.loadSong(st, 'empty');
  const fEmpty = E.buildChartFrame(st.tables, groovyData.charts[0], DV);
  assert(fEmpty.cells.every(c => c.st.hits === 'none' && c.v.hits === null));
});

// 8. MIDI + MusicXML + CSV score round-trips
check('scores: MIDI SMF Type 1 export -> import round-trip preserves BPM, drum map & pitches', () => {
  const sched = E.scheduleSong(tables, { mode: 'pattern', pattern: 'groove' });
  const bytes = S.exportMidi(sched, tables);
  assert.strictEqual(String.fromCharCode(...bytes.slice(0, 4)), 'MThd');
  const imp = S.importMidi(bytes);
  assert(Math.abs(imp.bpm - sched.bpm) < 0.5);
  assert(imp.notes.length >= sched.events.length - 5, `expected ~${sched.events.length}, got ${imp.notes.length}`);
  assert(imp.notes.some(n => n.channel === 'kick'), 'drum channel 10 GM kick mapped back');
  assert(imp.notes.some(n => n.pitch && n.pitch.length >= 2), 'melodic pitch preserved');
});

check('scores: MusicXML export -> import round-trip + tuplet + tempo change parsing', () => {
  const sched = E.scheduleSong(tables, { mode: 'pattern', pattern: 'intro' });
  const xml = S.exportMusicXML(sched, tables, 'Intro');
  assert(xml.includes('<score-partwise'));
  const imp = S.importMusicXML(xml);
  assert.strictEqual(imp.bpm, sched.bpm);
  assert(imp.notes.length > 0);
  // Explicit tuplet + tempo change check
  const tupletXml = `<score-partwise><part-list><score-part id="P1"><part-name>Lead</part-name></score-part></part-list>
    <part id="P1"><measure number="1"><attributes><divisions>6</divisions></attributes><direction><sound tempo="120"/></direction>
      <note dynamics="80"><pitch><step>C</step><octave>5</octave></pitch><duration>2</duration><time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes></time-modification></note>
      <note dynamics="80"><pitch><step>E</step><octave>5</octave></pitch><duration>2</duration><time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes></time-modification></note>
      <note dynamics="80"><pitch><step>G</step><octave>5</octave></pitch><duration>2</duration><time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes></time-modification></note>
    </measure><measure number="2"><direction><sound tempo="140"/></direction>
      <note dynamics="90"><pitch><step>A</step><octave>5</octave></pitch><duration>6</duration></note>
    </measure></part></score-partwise>`;
  const tImp = S.importMusicXML(tupletXml);
  assert.strictEqual(tImp.tempoChanges.length, 2);
  assert.strictEqual(tImp.tempoChanges[1].bpm, 140);
  assert.strictEqual(tImp.notes.filter(n => n.tuplet === '3:2').length, 3);
});

// 9. Stage rendering across all 8 balllook rows + all 8 wild.csv modes + interactive crossing game
check('stage: all 8 balllook rows and all 8 wild.csv modes render valid SVG', () => {
  const sched = E.scheduleSong(tables, { mode: 'pattern', pattern: 'groove' });
  tables.balls.forEach(look => {
    const svg = ST.renderStageSvg({ tables, schedule: sched, look, elapsed: 0.5 });
    assert(svg.startsWith('<svg') && svg.endsWith('</svg>'), `balllook ${look.look} failed`);
  });
  groovyData.wild.forEach(w => {
    const svg = ST.renderStageSvg({ tables, schedule: sched, look: w, elapsed: 0.5 });
    assert(svg.startsWith('<svg') && svg.endsWith('</svg>'), `wild ${w.wild} failed`);
  });
  assert.strictEqual(ST.togglePlank(3), true);
  const svgCross = ST.renderStageSvg({ tables, schedule: sched, look: groovyData.wild.find(w => w.wild === 'crossing'), elapsed: 0.5 });
  assert(svgCross.includes('1 laid'), 'crossing plank reflected in rendered SVG');
});

// 10. Built-in 10-mutant verification (proves our rule gate and checks catch real breaks)
check('mutations: 10/10 deliberate breaks caught by validateTables / scores', () => {
  const mutants = [
    ['dup_key', t => { t.patterns.push(Object.assign({}, t.patterns[0])); }],
    ['bad_ref_note_pat', t => { t.notes[0].pattern = 'ghost_pat'; }],
    ['bad_ref_note_ch', t => { t.notes[0].channel = 'ghost_ch'; }],
    ['bad_ref_clip_trk', t => { t.clips[0].track = 'ghost_trk'; }],
    ['bad_ref_route_strip', t => { t.routes[0].to = 'ghost_strip'; }],
    ['bad_range_vel', t => { t.notes[0].velocity = '0'; }],
    ['bad_range_semi_float', t => { t.notes[0].semi = '1.5'; }],
    ['bad_in_steps', t => { t.patterns[0].steps = '13'; }],
    ['bad_in_strip_kind', t => { t.strips[0].kind = 'magic'; }],
    ['bad_in_clip_mute', t => { t.clips[0].mute = 'yes'; }],
  ];
  let caught = 0;
  mutants.forEach(([name, mutate]) => {
    const copy = JSON.parse(JSON.stringify(tables));
    mutate(copy);
    const errs = E.validateTables(copy, copy.rules);
    assert(errs.length > 0, `Mutant ${name} escaped validateTables!`);
    caught++;
  });
  assert.strictEqual(caught, 10);
});

// 11. Loft fold-in verification (Will's go 2026-12-18: CRLF fix + 6 cross-row invariants in loft)
check('loft fold-in: loft.html, groovy.html, and toyview.js use pure LF (no CRLF)', () => {
  for (const rel of ['../loft/loft.html', '../groovy.html', '../toyview.js']) {
    const p = path.join(HERE, rel);
    assert(fs.existsSync(p), 'missing built file: ' + rel);
    const raw = fs.readFileSync(p, 'utf8');
    assert(!raw.includes('\r\n'), rel + ' contains CRLF line endings');
  }
});

check('loft fold-in: loft/build.py refuses all 6 cross-row invariants at build time from objects.csv', () => {
  const os = require('os');
  const { spawnSync } = require('child_process');
  const py = process.platform === 'win32' ? 'python' : 'python3';
  const loftDir = path.join(HERE, '..', 'loft');
  const loftBuild = path.join(loftDir, 'build.py');
  const tableCsv = t => spawnSync(py, [loftBuild, '--table', t], { encoding: 'utf8' }).stdout;
  const badBuild = (table, edit) => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'loft-inv-'));
    fs.cpSync(path.join(loftDir, 'rows'), dir, { recursive: true });
    fs.writeFileSync(path.join(dir, table + '.csv'), edit(tableCsv(table)), 'utf8');
    const out = path.join(dir, 'out.html');
    const r = spawnSync(py, [loftBuild], { encoding: 'utf8', env: Object.assign({}, process.env, { LOFT_ROWS: dir, LOFT_OUT: out }) });
    const res = { code: r.status, text: (r.stdout || '') + (r.stderr || ''), wrote: fs.existsSync(out) };
    fs.rmSync(dir, { recursive: true, force: true });
    return res;
  };
  const cases = [
    ['routes', s => s.replace('music,master,main,1', 'music,drums,main,1').replace('drums,master,main,1', 'drums,music,main,1'), /circle/, 'acyclic'],
    ['clips', s => s.replace('c01,kick,intro,1,4,0', 'c01,kick,intro,1,9,0'), /overlap/, 'no_overlap'],
    ['routes', s => s + 'kick,music,send,0.3\n', /send strip/, 'send_target'],
    ['params', s => s.replace(/^keys,cutoff,[^\n]+/m, 'keys,cutoff,99999'), /between 40 and 16000/, 'control_range'],
    ['zones', s => s.replace(/^keys,1,tine_low,([^,]+),([^,]+),[^,]+,[^,]+/m, 'keys,1,tine_low,$1,$2,0.9,0.2'), /start before it ends/, 'order_lt'],
    ['strips', s => s + 'master2,Master 2,master,#ffffff,1,0.8,0,0,0,0,0,0\n', /exactly one master/, 'exact_one'],
  ];
  for (const [tbl, edit, rx, name] of cases) {
    const r = badBuild(tbl, edit);
    assert(r.code !== 0 && !r.wrote && rx.test(r.text), `loft/build.py did not refuse ${name}: ${r.text.slice(0, 240)}`);
  }
});

console.log(`Groovy Rebuild test suite: ${passed} passed, ${failed} failed`);
if (failed > 0) process.exit(1);
