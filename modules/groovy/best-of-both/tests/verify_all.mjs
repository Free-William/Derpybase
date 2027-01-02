import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const require = createRequire(import.meta.url);
const Store = require(path.join(ROOT, 'src', 'csv_store.js'));
const Audio = require(path.join(ROOT, 'src', 'audio_engine.js'));

function loadInitial() {
  const rowsDir = path.join(ROOT, 'rows');
  const headers = {}, tables = {};
  for (const f of fs.readdirSync(rowsDir).sort()) {
    if (!f.endsWith('.csv')) continue;
    const p = Store.parseCSV(fs.readFileSync(path.join(rowsDir, f), 'utf8'));
    const name = f.slice(0, -4);
    headers[name] = p.headers;
    tables[name] = p.rows;
  }
  const sc = Store.parseCSV(fs.readFileSync(path.join(ROOT, 'scorecard.csv'), 'utf8'));
  headers.scorecard = sc.headers;
  tables.scorecard = sc.rows;
  return { headers, tables };
}

const report = { wick: [], rivet: [], patch: [] };
function check(group, id, desc, fn) {
  try {
    const detail = fn();
    report[group].push({ id, desc, status: 'PASS', detail: detail || '' });
  } catch (e) {
    report[group].push({ id, desc, status: 'FAIL', detail: String(e.message || e) });
  }
}

const init = loadInitial();

// WICK
check('wick', 'W01', 'Exact song-tempo 16th step & 16-bar duration math', () => {
  // best-of-both: the default song is now Window seat at 86 BPM, so read the tempo from song.csv
  const bpm = Number(init.tables.song.find(r => r.param === 'bpm').value);
  const s = Audio.stepDurationSec(bpm);
  assert(Math.abs(s - 60 / bpm / 4) < 1e-12);
  const comp = Audio.compileEvents(init.tables, { mode: 'song' });
  assert.equal(comp.totalBars, 16);
  assert(Math.abs(comp.totalSec - 16 * 16 * s) < 1e-9);
  return `step=${s.toFixed(6)}s, song=${comp.totalSec.toFixed(4)}s, events=${comp.events.length}`;
});
check('wick', 'W02', 'Swing offset math (50% straight, 56% odd delay, kick opt-out)', () => {
  const step = Audio.stepDurationSec(120);
  assert.equal(Audio.swingOffsetSec(1, 50, step, true), 0);
  assert.equal(Audio.swingOffsetSec(0, 56, step, true), 0);
  assert(Math.abs(Audio.swingOffsetSec(1, 56, step, true) - 0.12 * step) < 1e-12);
  assert.equal(Audio.swingOffsetSec(1, 56, step, false), 0);
  return 'kick opt-out=0ms, odd 56%=+12% step';
});
check('wick', 'W03', 'MIDI to Hz tuning accuracy (A4=440, A2=110, C4=261.6256)', () => {
  assert(Math.abs(Audio.midiToHz(69) - 440) < 1e-9);
  assert(Math.abs(Audio.midiToHz(45) - 110) < 1e-9);
  assert(Math.abs(Audio.midiToHz(60) - 261.6255653) < 1e-5);
  return 'A4=440.000Hz, C4=261.626Hz';
});
check('wick', 'W04', 'Automation exponential & linear interpolation accuracy', () => {
  const pts = init.tables.automation.filter(a => a.target_key === 'ins04' && a.param === 'cutoff');
  assert.equal(Audio.evalAutomation(pts, 1.0), 2200);
  assert.equal(Audio.evalAutomation(pts, 7.5), 1100);
  const mid = Audio.evalAutomation(pts, 8.25);
  assert(Math.abs(mid - Math.sqrt(1100 * 16000)) < 1e-6);
  return `bar 8.25 exp mid=${mid.toFixed(2)}Hz`;
});
check('wick', 'W05', 'Deterministic seeded PRNG event compilation (2x identical)', () => {
  const c1 = Audio.compileEvents(init.tables, { mode: 'song' });
  const c2 = Audio.compileEvents(init.tables, { mode: 'song' });
  assert.equal(JSON.stringify(c1.events), JSON.stringify(c2.events));
  return `${c1.events.length} events identical across 2 runs`;
});
check('wick', 'W06', 'Honest scorecard.csv schema & counts', () => {
  const sc = init.tables.scorecard;
  const counts = { built: 0, partial: 0, held: 0 };
  for (const r of sc) {
    assert(r.feature && r.area && r.name && r.logic && r.fl && r.note);
    assert(['built', 'partial', 'held'].includes(r.ours));
    counts[r.ours]++;
  }
  return `total=${sc.length} (built=${counts.built}, partial=${counts.partial}, held=${counts.held})`;
});

// RIVET
check('rivet', 'R01', 'Zero/empty song tables compile & MIDI export without crashing', () => {
  const empty = JSON.parse(JSON.stringify(init));
  empty.tables.clips = []; empty.tables.notes = []; empty.tables.tracks = [];
  const comp = Audio.compileEvents(empty.tables, { mode: 'song' });
  assert.equal(comp.events.length, 0);
  const mid = Audio.exportMidi(empty.tables);
  assert.equal(String.fromCharCode(...mid.slice(0, 4)), 'MThd');
  return `0 events, valid ${mid.length}B MIDI`;
});
check('rivet', 'R02', 'Circular mixer routing refused by R23 with zero state mutation', () => {
  const st = Store.createStore(init);
  const before = st.exportBundleText();
  const r1 = st.addRow('routes', { route: 'r_cyc1', from_strip: 'bus_drums', to_strip: 'kick', kind: 'send', amount: '0.5', pre_fader: '0' }, ['route']);
  assert.equal(r1.ok, false);
  const r2 = st.addRow('routes', { route: 'r_cyc2', from_strip: 'master', to_strip: 'kick', kind: 'send', amount: '0.5', pre_fader: '0' }, ['route']);
  assert.equal(r2.ok, false);
  assert.equal(st.exportBundleText(), before);
  return `refused 2-hop & 3-hop cycles`;
});
check('rivet', 'R03', 'Out-of-range, NaN, and broken foreign-key edits refused cleanly', () => {
  const st = Store.createStore(init);
  const bads = [
    st.setCell('song', { param: 'bpm' }, 'value', 'NaN'),
    st.setCell('song', { param: 'bpm' }, 'value', '999'),
    st.setCell('song', { param: 'bpm' }, 'value', '-10'),
    st.setCell('song', { param: 'swing' }, 'value', '100'),
    st.addRow('notes', { note_id: 'nbad', pattern: 'no_such_pat', track: 'kick', step: '0', midi: '60', dur_steps: '1', velocity: '0.5', gate: '0.8', chance: '1', ratchet: '1' }, ['note_id']),
    // best-of-both (audit R03): a pattern that exists, so only the pitch rule (R13) can refuse it
    st.addRow('notes', { note_id: 'nbad2', pattern: 'l1', track: 'kick', step: '0', midi: '200', dur_steps: '1', velocity: '0.5', gate: '0.8', chance: '1', ratchet: '1' }, ['note_id']),
  ];
  assert(bads.every(b => b.ok === false));
  assert(bads[5].errors.length === 1 && /^R13 /.test(bads[5].errors[0]), 'nbad2 refused by R13 alone: ' + bads[5].errors.join('; '));
  assert.equal(st.validate().length, 0);
  return `6/6 bad mutations refused`;
});
check('rivet', 'R04', 'Commas, quotes & XSS payloads survive CSV round-trip safely', () => {
  const st = Store.createStore(init);
  const evil = 'Kick, "Heavy" <img src=x onerror=alert(1)></script>';
  assert.equal(st.setCell('tracks', { track: 'kick' }, 'name', evil).ok, true);
  const st2 = Store.createStore(init);
  assert.equal(st2.importBundleText(st.exportBundleText()).ok, true);
  assert.equal(st2.tables.tracks.find(t => t.track === 'kick').name, evil);
  return 'exact string preserved';
});
check('rivet', 'R05', '100 rapid edits + 100 undo + 100 redo byte-identical symmetry', () => {
  const st = Store.createStore(init);
  const base = st.exportBundleText();
  for (let i = 0; i < 100; i++) assert.equal(st.setCell('song', { param: 'bpm' }, 'value', String(80 + (i % 120))).ok, true);
  const peak = st.exportBundleText();
  for (let i = 0; i < 100; i++) assert.equal(st.undo(), true);
  assert.equal(st.exportBundleText(), base);
  for (let i = 0; i < 100; i++) assert.equal(st.redo(), true);
  assert.equal(st.exportBundleText(), peak);
  return '100x edit/undo/redo exact';
});
check('rivet', 'R06', 'Scale stress: 64 bars compile & MIDI export fast', () => {
  const big = JSON.parse(JSON.stringify(init));
  for (let b = 17; b <= 64; b++) big.tables.clips.push({ clip: 'cb' + b, track: 'lead', pattern: 'l1', start_bar: String(b), bars: '1', offset_step: '0', muted: '0', label: 'Scale' });
  const t0 = performance.now();
  const comp = Audio.compileEvents(big.tables, { mode: 'song' });
  const mid = Audio.exportMidi(big.tables);
  const ms = performance.now() - t0;
  assert.equal(comp.totalBars, 64);
  assert(comp.events.length > 400 && ms < 250); // best-of-both: Window seat is sparser than Midnight Ledger
  return `${comp.events.length} events, ${mid.length}B MIDI in ${ms.toFixed(1)}ms`;
});
check('rivet', 'R07', 'Solo-wins-over-mute semantics exact', () => {
  const st = Store.createStore(init);
  st.setCell('tracks', { track: 'kick' }, 'muted', '1');
  st.setCell('tracks', { track: 'kick' }, 'solo', '1');
  const comp = Audio.compileEvents(st.tables, { mode: 'song' });
  assert(comp.events.length > 0 && comp.events.every(e => e.track === 'kick'));
  return `${comp.events.length} kick events only`;
});

// PATCH
check('patch', 'P01', 'Full CSV Bundle export -> import -> export byte-identical', () => {
  const st1 = Store.createStore(init);
  const b1 = st1.exportBundleText();
  const st2 = Store.createStore(init);
  assert.equal(st2.importBundleText(b1).ok, true);
  assert.equal(st2.exportBundleText(), b1);
  return `${Object.keys(init.tables).length} tables, ${b1.length}B identical`;
});
check('patch', 'P02', 'Tall EAV objects.csv round-trip lossless across all tables', () => {
  const st1 = Store.createStore(init);
  const eav = st1.exportEAV();
  const st2 = Store.createStore(init);
  assert.equal(st2.importEAV(eav).ok, true);
  assert.equal(st2.exportBundleText(), st1.exportBundleText());
  return `${eav.split('\n').length - 2} triples identical`;
});
check('patch', 'P03', 'Edit Ledger replay from empty reproduces heterogeneous edit session (incl. batch snapshot)', () => {
  const st = Store.createStore(init);
  const baseBundle = st.exportBundleText();
  st.setCell('song', { param: 'bpm' }, 'value', '126');
  const sRes = st.applySnapshot('club_punch');
  assert.equal(sRes.ok, true);
  const punchBpm = init.tables.snapshots.find(r => r.snapshot === 'club_punch' && r.param === 'bpm').value; // best-of-both
  assert.equal(st.getSong('bpm'), punchBpm);
  assert.equal(st.tables.strips.find(s => s.strip === 'kick').level, '1.05');
  st.setCell('strips', { strip: 'lead' }, 'pan', '-0.45');
  const after = st.exportBundleText();
  assert.notEqual(after, baseBundle);
  st.replayFromEmpty();
  assert.equal(st.exportBundleText(), after);
  assert.equal(st.getSong('bpm'), punchBpm);
  assert.equal(st.tables.strips.find(s => s.strip === 'kick').level, '1.05');
  while (st.undo()) {}
  assert.equal(st.exportBundleText(), baseBundle);
  return `${st.edits.length} edits (incl. 8-op batch) replayed & undone exact`;
});
check('patch', 'P04', 'MIDI SMF Type 1 binary parse-back matches every note event', () => {
  const comp = Audio.compileEvents(init.tables, { mode: 'song' });
  const mid = Audio.exportMidi(init.tables);
  assert.equal(String.fromCharCode(...mid.slice(0, 4)), 'MThd');
  const ntrks = (mid[10] << 8) | mid[11];
  let off = 14, noteOns = 0, noteOffs = 0;
  for (let t = 0; t < ntrks; t++) {
    const len = (mid[off + 4] << 24) | (mid[off + 5] << 16) | (mid[off + 6] << 8) | mid[off + 7];
    off += 8;
    const end = off + len;
    while (off < end) {
      while (mid[off++] & 0x80) {}
      const st = mid[off++];
      if (st === 0xFF) { off++; let ml = 0, b; do { b = mid[off++]; ml = (ml << 7) | (b & 0x7F); } while (b & 0x80); off += ml; }
      else if ((st & 0xF0) === 0x90) { noteOns++; off += 2; }
      else if ((st & 0xF0) === 0x80) { noteOffs++; off += 2; }
      else if ((st & 0xF0) === 0xE0 || (st & 0xF0) === 0xB0) { off += 2; } // best-of-both: bend and mod lanes
      else throw new Error('Unexpected status');
    }
  }
  const noteEvents = comp.events.filter(e => e.kind !== 'take').length; // best-of-both: audio takes are not MIDI
  assert.equal(noteOns, noteEvents);
  assert.equal(noteOffs, noteEvents);
  return `SMF Type 1, ${noteOns} noteOn == ${noteOffs} noteOff`;
});
check('patch', 'P05', 'All controls.csv rows bind to existing tables & valid numeric bounds', () => {
  for (const c of init.tables.controls) {
    assert(init.tables[c.target_table]);
    assert(Number(c.hi) >= Number(c.lo));
  }
  return `${init.tables.controls.length}/${init.tables.controls.length} controls valid`;
});

let failed = 0;
for (const [grp, list] of Object.entries(report)) {
  console.log(`\n=== ${grp.toUpperCase()} ===`);
  for (const r of list) {
    console.log(`[${r.status}] ${r.id} ${r.desc} :: ${r.detail}`);
    if (r.status !== 'PASS') failed++;
  }
}
process.exit(failed ? 1 : 0);
