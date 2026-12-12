// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/groovy/test_scores.js   (after build.py, corpus/make_midi.py and scores/make_ode.py)
// Sheet music and MIDI files in and out of Groovy, in Chromium: the demo score, round trips of the shipped song through
// MIDI and MusicXML, the hard MIDI files in corpus/midi, refusals, and the import as a person does it.
'use strict';
const fs = require('fs'), path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const PAGE = 'file://' + path.join(__dirname, 'groovy.html'), HERE = __dirname;
let pass = 0, fail = 0;
const ok = (c, w, x) => { if (c) pass++; else { fail++; console.log('FAIL ' + w + (x !== undefined ? ' ' + JSON.stringify(x).slice(0, 400) : '')); } };
const b64 = f => fs.readFileSync(f).toString('base64');
(async () => {
  const b = await chromium.launch(), p = await b.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(PAGE); await p.waitForFunction(() => window.GROOVY && window.GROOVY_MXL);
  const parse = (file, name) => p.evaluate(async ([d, name]) => { const bin = atob(d), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    const r = await GROOVY.parseScore(u.buffer, name); if (r.bad) return {bad: r.bad};
    const T = r.T; return {T, receipt: r.receipt, bpm: r.bpm, bars: T.song.reduce((a, s) => a + +s.bars, 0), order: T.song.flatMap(s => Array(+s.bars).fill(s.pattern))}; }, [b64(file), name || path.basename(file)]);
  const why = (r, re) => (r.receipt || []).some(x => re.test(x.what + ' ' + x.why));

  // ---- the demo: Ode to Joy, encoded here
  const ode = await parse(path.join(HERE, 'scores', 'ode-to-joy.musicxml'));
  ok(!ode.bad, 'the demo score imports', ode.bad);
  ok(ode.T.channels.map(c => c.kind).join() === 'lead,bass,chords', 'parts become lead, bass and chords channels', ode.T.channels.map(c => c.kind));
  ok(ode.order.join() === 'm1,m2,m3,m4,m1,m2,m3,m5,m6,m7,m8,m9,m10,m11,m12,m13', 'the repeat with first and second endings is walked into the song order', ode.order);
  ok(ode.T.patterns.length === 13 && ode.bars === 16, '13 written bars make 13 patterns and 16 bars of song');
  ok(Math.round(ode.bpm) === 104 && ode.T.effects.find(e => e.param === 'bpm').value === '104', 'the metronome mark is the tempo row');
  const mel = n => ode.T.notes.filter(x => x.channel === 'melody' && x.pattern === n);
  ok(mel('m1').map(x => x.pitch).join() === 'F#4,F#4,G4,A4' && mel('m1').map(x => x.step).join() === '0,4,8,12', 'bar 1 of the melody: the right pitches on the right steps');
  ok(mel('m4').map(x => x.gate).join() === '6,2,8', 'a dotted quarter, an eighth and a half note keep their lengths as gates', mel('m4').map(x => x.gate));
  ok(+mel('m6')[0].velocity > +mel('m1')[0].velocity, 'forte in bar 6 plays harder than mezzo-forte in bar 1');
  ok(ode.T.notes.filter(x => x.channel === 'chords' && x.pattern === 'm1').length === 3, 'a chord is three notes on one step of the chords channel');
  ok(why(ode, /lyrics/), 'the words are named on the receipt as not carried');
  const mxl = await parse(path.join(HERE, 'scores', 'ode-to-joy.mxl'));
  ok(!mxl.bad && mxl.T.notes.length === ode.T.notes.length, 'the compressed .mxl opens to the same song', mxl.bad);

  // ---- round trips of the shipped song (straight, so the notes sit on the grid; every step plays)
  const rt = await p.evaluate(() => { const R = JSON.parse(JSON.stringify(GROOVY.rows())); const real = GROOVY.rows();
    const set = (u, k, v) => { real.effects.find(e => e.unit === u && e.param === k).value = v; }; set('transport', 'swing', '50'); set('groove', 'humanize', '0'); const ch0 = real.notes.map(n => n.chance); real.notes.forEach(n => { n.chance = '1'; });
    const key = (T, withR) => { const out = [], order = T.channels.slice().sort((a, b) => +a.order - +b.order).map(c => c.channel); let g = 0;
      T.song.forEach(s => { for (let k = 0; k < +s.bars; k++){ T.notes.filter(n => n.pattern === s.pattern).forEach(n => out.push([g, order.indexOf(n.channel), n.step, n.pitch].concat(withR ? [n.ratchet] : []).join(':'))); g++; } }); return out.sort().join('|'); };
    const m = GROOVY_MXL.readMidi(GROOVY.midiFile().bytes.buffer, real, 'rt.mid'), x = GROOVY_MXL.read(GROOVY_MXL.write(real, real.song, 'rt'), real);
    const res = {midi: !m.bad && key(m.T, true) === key(real, true), mxl: !x.bad && key(x.T) === key(real), mpats: m.T.patterns.length, rules: GROOVY.problems(m.T).concat(GROOVY.problems(x.T))};
    // swung and humanized: the swing comes back as the dial, the wobble is moved onto the grid and said so
    set('transport', 'swing', '58'); set('groove', 'humanize', '.4'); const s = GROOVY_MXL.readMidi(GROOVY.midiFile().bytes.buffer, real, 'swung.mid');
    res.swing = s.T.effects.find(e => e.param === 'swing').value; res.swungSame = key(s.T, true) === key(real, true); res.srec = s.receipt.map(r => r.what);
    real.notes.forEach((n, i) => { n.chance = ch0[i]; }); real.effects.splice(0, real.effects.length, ...R.effects); return res; });
  ok(rt.midi, 'MIDI out and back in: every note on the same bar, channel, step and pitch, with its ratchet');
  ok(rt.mxl, 'MusicXML out and back in: every note on the same bar, channel, step and pitch');
  ok(rt.mpats === 4, 'repeated bars come back as one pattern each (4 patterns, as shipped)', rt.mpats);
  ok(!rt.rules.length, 'what the round trips make passes every row rule', rt.rules);
  ok(Math.abs(+rt.swing - 58) <= 1 && rt.swungSame, 'a swung, humanized export comes back with its swing dial and its notes on the grid', rt);

  // ---- the hard MIDI files
  const M = f => parse(path.join(HERE, 'corpus', 'midi', f));
  const t0 = await M('type0-running-status.mid'); ok(!t0.bad && t0.T.notes.length === 16, 'type 0 with running status and note-on velocity 0 as note-off', t0.bad || t0.T.notes.length);
  const tc = await M('tempo-changes.mid'); ok(!tc.bad && Math.round(tc.bpm) === 90 && tc.T.song.map(s => (s.bpm || '90') + ':' + s.bars).join() === '90:2,120:2,160:2' && why(tc, /2 tempo changes.*followed/), 'tempo changes: carried as per-section bpm rows (90, 120, 160)', tc.T && tc.T.song);
  const mc = await M('meter-changes.mid'); ok(!mc.bad && mc.T.patterns.some(x => x.steps === '12') && why(mc, /time signature changes/) && why(mc, /padded to 16/), 'meter changes followed: a 3/4 bar is 12 steps, 7/8 padded and said so', mc.T && mc.T.patterns.map(x => x.steps));
  const ba = await M('bends-and-automation.mid'); ok(!ba.bad && why(ba, /pitch bends/) && why(ba, /sustain pedal/), 'pitch bends and controllers are named, not lost silently');
  const tr = await M('triplets-and-32nds.mid'); ok(!tr.bad && tr.T.patterns[0].div === '3' && tr.T.patterns[0].steps === '12' && tr.T.notes.filter(x => x.pattern === tr.T.patterns[0].pattern).length === 12 && why(tr, /triplets \(3\/beat\)/) && why(tr, /ratchets/) && !why(tr, /^swing/) && !why(tr, /between two steps/), 'triplets ride a 3/beat grid with zero held notes, 32nd repeats become ratchets, and triplets are not mistaken for swing', tr.receipt);
  const kit = await M('gm-full-kit.mid'); ok(!kit.bad && ['tom_low', 'tom_mid', 'tom_high', 'crash', 'ride', 'cowbell', 'conga', 'tambourine'].every(s => kit.T.channels.some(c => c.sound === s)), 'the General MIDI kit: toms, crash, ride, cowbell, conga and tambourine get sound rows', kit.T && kit.T.channels.map(c => c.sound));
  ok(why(kit, /drum key 76/), 'a drum with no sound row is held and named');
  const many = await M('many-tracks-channels.mid'); ok(!many.bad && many.T.channels.length >= 16, 'sixteen channels on ten tracks', many.T && many.T.channels.length);
  const long = await M('long-song-200-bars.mid'); ok(!long.bad && long.bars === 200 && long.T.patterns.length <= 8, '200 bars fold into a few patterns', long.T && long.T.patterns.length);
  const odd = await M('odd-notes.mid'); ok(!odd.bad, 'overlapping notes, a zero-length note and notes far out of range don\'t break it', odd.bad);
  const sx = await M('sysex-and-meta.mid'); ok(!sx.bad && sx.T.notes.length === 12, 'sysex and meta events are stepped over', sx.bad || sx.T.notes.length);
  for (const [f, re] of [['refuse-type2.mid', /type 2/], ['refuse-smpte.mid', /SMPTE/]]){ const r = await M(f); ok(r.bad && re.test(r.bad[0]), `${f} is refused in words`, r.bad); }

  // ---- MusicXML edge cases, written here
  const X = body => p.evaluate(x => { const r = GROOVY_MXL.read(x, GROOVY.rows()); return r.bad ? {bad: r.bad} : {T: r.T, receipt: r.receipt}; }, `<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>A</part-name></score-part></part-list><part id="P1">${body}</part></score-partwise>`);
  const att = '<attributes><divisions>4</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>', n = (st, oc, d, more) => `<note><pitch><step>${st}</step><octave>${oc}</octave></pitch><duration>${d}</duration>${more || ''}</note>`;
  const grace = await X(`<measure number="1">${att}<note><grace/><pitch><step>D</step><octave>4</octave></pitch></note>${n('C', 4, 16)}</measure>`);
  ok(!grace.bad && grace.T.notes.length === 1 && why(grace, /grace/), 'a grace note is held and named');
  const tri = await X(`<measure number="1"><attributes><divisions>6</divisions></attributes>${n('C', 4, 4)}${n('D', 4, 4)}${n('E', 4, 4)}${n('F', 4, 12)}</measure>`);
  ok(!tri.bad && tri.T.patterns[0].div === '3' && tri.T.patterns[0].steps === '12' && tri.T.notes.map(x => x.pitch + '@' + x.step).join() === 'C4@0,D4@2,E4@4,F4@6' && !why(tri, /between two steps/), 'quarter-note triplets land on a 3/beat pattern grid with zero notes held', tri.T && [tri.T.patterns[0], tri.T.notes.map(x => x.pitch + '@' + x.step)]);
  // mixed straight eighths + eighth-note triplets in 3/4 (like Apres un reve): div=6, steps=18
  const mixed34 = await X(`<measure number="1"><attributes><divisions>6</divisions><time><beats>3</beats><beat-type>4</beat-type></time></attributes>${n('C', 4, 3)}${n('D', 4, 3)}${n('E', 4, 2)}${n('F', 4, 2)}${n('G', 4, 2)}${n('A', 4, 6)}</measure>`);
  ok(!mixed34.bad && mixed34.T.patterns[0].div === '6' && mixed34.T.patterns[0].steps === '18' && mixed34.T.notes.map(x => x.step).join() === '0,3,6,8,10,12', 'mixed straight eighths and triplets in 3/4 use a 6/beat (18-step) grid', mixed34.T && [mixed34.T.patterns[0], mixed34.T.notes.map(x => x.step)]);
  // non-repeat 32nd-note scale run (like W3C beams-ties): div=8, steps=32
  const run32 = await X(`<measure number="1"><attributes><divisions>8</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>${['C', 'D', 'E', 'F', 'G', 'A', 'B'].map(s => n(s, 5, 1)).join('')}${n('C', 6, 25)}</measure>`);
  ok(!run32.bad && run32.T.patterns[0].div === '8' && run32.T.patterns[0].steps === '32' && run32.T.notes.length === 8 && run32.T.notes[7].gate === '25', 'non-repeat 32nd-note runs use an 8/beat (32-step) grid with full bar gate', run32.T && [run32.T.patterns[0], run32.T.notes.length]);
  // quintuplets: div=5, steps=20
  const quint = await X(`<measure number="1"><attributes><divisions>5</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>${['C', 'D', 'E', 'F', 'G'].map(s => n(s, 4, 1)).join('')}${n('A', 4, 15)}</measure>`);
  ok(!quint.bad && quint.T.patterns[0].div === '5' && quint.T.patterns[0].steps === '20' && quint.T.notes.map(x => x.step).join() === '0,1,2,3,4,5', 'quintuplets use a 5/beat (20-step) grid', quint.T && quint.T.patterns[0]);
  // mixed straight sixteenths + triplets in one 4/4 bar: div=12, steps=48
  const mix12 = await X(`<measure number="1"><attributes><divisions>12</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>${n('C', 4, 3)}${n('D', 4, 3)}${n('E', 4, 3)}${n('F', 4, 3)}${n('G', 4, 4)}${n('A', 4, 4)}${n('B', 4, 4)}${n('C', 5, 24)}</measure>`);
  ok(!mix12.bad && mix12.T.patterns[0].div === '12' && mix12.T.patterns[0].steps === '48' && mix12.T.notes.map(x => x.step).join() === '0,3,6,9,12,16,20,24', 'mixed sixteenths and triplets in one 4/4 bar use a 12/beat (48-step) grid', mix12.T && mix12.T.patterns[0]);
  // unrepresentable 7-tuplet is still held honestly, never rounded silently
  const sept = await X(`<measure number="1"><attributes><divisions>7</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>${['C', 'D', 'E', 'F', 'G', 'A', 'B'].map(s => n(s, 4, 1)).join('')}${n('C', 5, 21)}</measure>`);
  ok(!sept.bad && sept.T.notes.length === 2 && why(sept, /between two steps/), 'an unrepresentable 7-tuplet is still held and named, never rounded silently', sept.T && sept.T.notes.length);
  // MusicXML tempo changes (including mid-bar tempo note and repeat back to initial tempo)
  const xtc = await X(`<measure number="1">${att}<direction><sound tempo="90"/></direction>${n('C', 4, 16)}</measure><measure number="2"><direction><sound tempo="135"/></direction>${n('D', 4, 16)}</measure><measure number="3">${n('E', 4, 8)}<direction><sound tempo="180"/></direction>${n('F', 4, 8)}</measure><measure number="4">${n('G', 4, 16)}</measure>`);
  ok(!xtc.bad && xtc.T.song.map(s => (s.bpm || '90') + ':' + s.bars).join() === '90:1,135:1,135:1,180:1' && why(xtc, /mid-bar/) && why(xtc, /2 tempo changes.*followed/), 'MusicXML tempo changes become section bpm rows; a mid-bar tempo change moves to the next bar and says so', xtc.T && [xtc.T.song, xtc.receipt]);
  // repeat with tempo change restores bar 1's tempo on pass 2
  const rptT = await X(`<measure number="1">${att}<barline location="left"><repeat direction="forward"/></barline><direction><sound tempo="90"/></direction>${n('C', 4, 16)}</measure><measure number="2"><direction><sound tempo="140"/></direction>${n('D', 4, 16)}<barline location="right"><repeat direction="backward"/></barline></measure>`);
  ok(!rptT.bad && rptT.T.song.map(s => s.bpm || '90').join() === '90,140,90,140', 'repeating back to bar 1 restores bar 1\'s tempo', rptT.T && rptT.T.song);
  // Regression (PR 222 review): backward repeat to a measure with no tempo marking restores its written-order tempo (120,120,90,120,90)
  const rptMid = await X(`<measure number="1">${att}<direction><sound tempo="120"/></direction>${n('C', 4, 16)}</measure><measure number="2"><barline location="left"><repeat direction="forward"/></barline>${n('D', 4, 16)}</measure><measure number="3"><direction><sound tempo="90"/></direction>${n('E', 4, 16)}<barline location="right"><repeat direction="backward"/></barline></measure>`);
  ok(!rptMid.bad && rptMid.T.song.flatMap(s => Array(+s.bars).fill(s.bpm || '120')).join() === '120,120,90,120,90', 'backward repeat into a measure without its own tempo restores its written-order tempo (120,120,90,120,90)', rptMid.T && rptMid.T.song);
  // Regression (PR 222 review): direction <offset sound="yes"> moves a bar-start tempo mid-bar onto the next bar with a receipt
  const offSound = await X(`<measure number="1">${att}<direction><sound tempo="120"/></direction>${n('C', 4, 16)}</measure><measure number="2"><direction><offset sound="yes">8</offset><sound tempo="90"/></direction>${n('D', 4, 16)}</measure><measure number="3">${n('E', 4, 16)}</measure>`);
  ok(!offSound.bad && offSound.T.song.flatMap(s => Array(+s.bars).fill(s.bpm || '120')).join() === '120,120,90' && why(offSound, /mid-bar/), 'a bar-start tempo direction with <offset sound="yes">8</offset> shifts to the next bar with a mid-bar receipt (120,120,90)', offSound.T && [offSound.T.song, offSound.receipt]);
  // visual-only <offset> (sound omitted / "no") still applies at bar start without a mid-bar receipt
  const offVis = await X(`<measure number="1">${att}<direction><sound tempo="120"/></direction>${n('C', 4, 16)}</measure><measure number="2"><direction><offset>8</offset><sound tempo="90"/></direction>${n('D', 4, 16)}</measure><measure number="3">${n('E', 4, 16)}</measure>`);
  ok(!offVis.bad && offVis.T.song.flatMap(s => Array(+s.bars).fill(s.bpm || '120')).join() === '120,90,90' && !why(offVis, /mid-bar/), 'a visual-only <offset> without sound="yes" stays at bar start (120,90,90)', offVis.T && [offVis.T.song, offVis.receipt]);
  // two parts where Part 1 plays straight quarters and Part 2 plays triplets share one div=3 bar
  const twoP = await p.evaluate(() => {
    const xml = `<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Bass</part-name></score-part><score-part id="P2"><part-name>Lead</part-name></score-part></part-list>
      <part id="P1"><measure number="1"><attributes><divisions>4</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes><note><pitch><step>C</step><octave>3</octave></pitch><duration>4</duration></note><note><pitch><step>G</step><octave>2</octave></pitch><duration>12</duration></note></measure></part>
      <part id="P2"><measure number="1"><attributes><divisions>3</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes><note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration></note><note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration></note><note><pitch><step>C</step><octave>5</octave></pitch><duration>1</duration></note><note><pitch><step>E</step><octave>5</octave></pitch><duration>9</duration></note></measure></part></score-partwise>`;
    const r = GROOVY_MXL.read(xml, GROOVY.rows()); return r.bad ? {bad: r.bad} : {div: r.T.patterns[0].div, steps: r.T.patterns[0].steps, notes: r.T.notes.map(x => x.channel + ':' + x.pitch + '@' + x.step).sort(), held: r.receipt.filter(x => /between/.test(x.why))};
  });
  ok(!twoP.bad && twoP.div === '3' && twoP.steps === '12' && twoP.notes.length === 6 && !twoP.held.length && twoP.notes.includes('bass:G2@3'), 'straight part + triplet part share a 3/beat grid with zero held notes', twoP);
  // MusicXML + MIDI round trips of tuplets and tempo changes together
  const rtTT = await p.evaluate(() => {
    const base = JSON.parse(JSON.stringify(GROOVY.rows()));
    const xml = `<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Lead</part-name></score-part></part-list><part id="P1">
      <measure number="1"><attributes><divisions>3</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes><direction><sound tempo="90"/></direction><note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration></note><note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration></note><note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration></note><note><pitch><step>C</step><octave>5</octave></pitch><duration>9</duration></note></measure>
      <measure number="2"><attributes><divisions>4</divisions></attributes><direction><sound tempo="150"/></direction><note><pitch><step>D</step><octave>4</octave></pitch><duration>4</duration></note><note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration></note><note><pitch><step>A</step><octave>4</octave></pitch><duration>8</duration></note></measure></part></score-partwise>`;
    const a = GROOVY_MXL.read(xml, base);
    const outXml = GROOVY_MXL.write(a.T, a.T.song, 'tt');
    const b = GROOVY_MXL.read(outXml, base);
    // also verify GROOVY.score() and midiFile() round-trip when loaded into GROOVY
    const keep = JSON.stringify(GROOVY.rows());
    const R = GROOVY.rows(); Object.keys(a.T).forEach(k => { R[k] = JSON.parse(JSON.stringify(a.T[k])); });
    const sc = GROOVY.score();
    const mid = GROOVY_MXL.readMidi(GROOVY.midiFile().bytes.buffer, base, 'tt.mid');
    const back = JSON.parse(keep); Object.keys(back).forEach(k => { R[k] = back[k]; });
    return {
      aDivs: a.T.patterns.map(x => x.div + ':' + x.steps).join(),
      bDivs: b.T && b.T.patterns.map(x => x.div + ':' + x.steps).join(),
      mDivs: mid.T && mid.T.patterns.map(x => x.div + ':' + x.steps).join(),
      aSong: a.T.song.map(s => (s.bpm || a.bpm) + ':' + s.bars).join(),
      bSong: b.T && b.T.song.map(s => (s.bpm || b.bpm) + ':' + s.bars).join(),
      mSong: mid.T && mid.T.song.map(s => (s.bpm || mid.bpm) + ':' + s.bars).join(),
      aNotes: a.T.notes.map(x => x.pitch + '@' + x.step).join(),
      bNotes: b.T && b.T.notes.map(x => x.pitch + '@' + x.step).join(),
      mNotes: mid.T && mid.T.notes.map(x => x.pitch + '@' + x.step).join(),
      secs: +sc.seconds.toFixed(4),
      wantSecs: +(4 * 60 / 90 + 4 * 60 / 150).toFixed(4),
      rules: GROOVY.problems(a.T).concat(b.T ? GROOVY.problems(b.T) : ['bad b'], mid.T ? GROOVY.problems(mid.T) : ['bad m'])
    };
  });
  ok(!rtTT.rules.length && rtTT.aDivs === '3:12,4:16' && rtTT.bDivs === rtTT.aDivs && rtTT.mDivs === rtTT.aDivs && rtTT.aSong === '90:1,150:1' && rtTT.bSong === rtTT.aSong && rtTT.mSong === rtTT.aSong && rtTT.bNotes === rtTT.aNotes && rtTT.mNotes === rtTT.aNotes && Math.abs(rtTT.secs - rtTT.wantSecs) < .001, 'tuplets + tempo changes round-trip cleanly through both MusicXML and MIDI, with exact playback seconds', rtTT);
  const stac = await X(`<measure number="1">${att}${n('C', 4, 4, '<notations><articulations><staccato/></articulations></notations>')}${n('D', 4, 4, '<notations><articulations><accent/></articulations></notations>')}</measure>`);
  ok(!stac.bad && stac.T.notes[0].gate === '2' && +stac.T.notes[1].velocity > +stac.T.notes[0].velocity, 'staccato halves the gate; an accent plays harder');
  const trem = await X(`<measure number="1">${att}${n('C', 4, 4, '<notations><ornaments><tremolo type="single">2</tremolo></ornaments></notations>')}${n('D', 4, 4, '<notations><ornaments><tremolo type="single">3</tremolo></ornaments></notations>')}</measure>`);
  ok(!trem.bad && trem.T.notes.filter(x => x.pitch === 'C4').length === 4 && trem.T.notes.filter(x => x.pitch === 'D4').every(x => x.ratchet === '2'), 'a tremolo becomes repeated sixteenths, or ratchets when faster', trem.T && trem.T.notes.map(x => x.pitch + x.step + 'r' + x.ratchet));
  const tp = await X(`<measure number="1"><attributes><divisions>4</divisions><transpose><diatonic>-1</diatonic><chromatic>-2</chromatic></transpose></attributes>${n('D', 4, 16)}</measure>`);
  ok(!tp.bad && tp.T.notes[0].pitch === 'C4' && why(tp, /transposing/), 'a transposing part plays at concert pitch', tp.T && tp.T.notes[0].pitch);
  const hm = await X(`<measure number="1">${att}<harmony><root><root-step>A</root-step></root><kind>minor-seventh</kind></harmony>${n('E', 5, 8)}<harmony><root><root-step>D</root-step></root><kind>dominant</kind></harmony>${n('F', 5, 8)}</measure>`);
  ok(!hm.bad && hm.T.channels.some(c => c.kind === 'chords' && /chords/.test(c.name)) && hm.T.notes.filter(x => x.step === '8' || x.step === 8).length >= 5, 'chord symbols become a chords channel (Am7, then D7 on beat 3)', hm.T && hm.T.notes.map(x => x.pitch + '@' + x.step));
  const ds = await X(`<measure number="1">${att}<direction><direction-type><segno/></direction-type><sound segno="s"/></direction>${n('C', 4, 16)}</measure><measure number="2">${n('D', 4, 16)}<direction><direction-type><words>To Coda</words></direction-type><sound tocoda="c"/></direction></measure><measure number="3">${n('E', 4, 16)}<direction><direction-type><words>D.S. al Coda</words></direction-type><sound dalsegno="s"/></direction></measure><measure number="4"><direction><direction-type><coda/></direction-type><sound coda="c"/></direction>${n('F', 4, 16)}</measure>`);
  ok(!ds.bad && ds.T.song.flatMap(s => Array(+s.bars).fill(s.pattern)).join() === 'm1,m2,m3,m1,m2,m4', 'D.S. al Coda: back to the segno, then To Coda jumps to the coda', ds.T && ds.T.song.map(s => s.pattern));
  const dc = await X(`<measure number="1">${att}${n('C', 4, 16)}</measure><measure number="2">${n('D', 4, 16)}<direction><direction-type><words>Fine</words></direction-type><sound fine="yes"/></direction></measure><measure number="3">${n('E', 4, 16)}<direction><direction-type><words>D.C. al Fine</words></direction-type><sound dacapo="yes"/></direction></measure>`);
  ok(!dc.bad && dc.T.song.flatMap(s => Array(+s.bars).fill(s.pattern)).join() === 'm1,m2,m3,m1,m2', 'D.C. al Fine: back to the top, stop at Fine', dc.T && dc.T.song.map(s => s.pattern));
  const r3 = await X(`<measure number="1">${att}<barline location="left"><repeat direction="forward"/></barline>${n('C', 4, 16)}<barline location="right"><repeat direction="backward" times="3"/></barline></measure>`);
  ok(!r3.bad && +r3.T.song[0].bars === 3, 'a repeat played three times is three bars');
  for (const [x, re, w] of [['<score-timewise/>', /timewise/, 'a timewise score'], ['<nope>', /well-formed/, 'broken XML'], ['<html/>', /not a MusicXML/, 'not a score']]){
    const r = await p.evaluate(x => GROOVY_MXL.read(x, GROOVY.rows()), x); ok(r.bad && re.test(r.bad[0]), `${w} is refused in words`, r.bad); }

  // ---- meaning kept across entry points (Web ChatGPT's release review, 12-06): what plays is what comes out
  const smf = t => Buffer.from([77, 84, 104, 100, 0, 0, 0, 6, 0, 0, 0, 1, 1, 224, 77, 84, 114, 107, (t.length >>> 24) & 255, (t.length >>> 16) & 255, (t.length >>> 8) & 255, t.length & 255, ...t]);
  const vlq = n => { const a = [n & 127]; while (n >>= 7) a.unshift((n & 127) | 128); return a; };
  const mid = (bytes, name) => p.evaluate(async ([d, name]) => { const bin = atob(d), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    const r = GROOVY_MXL.readMidi(u.buffer, JSON.parse(JSON.stringify(GROOVY.rows())), name); return r.bad ? {bad: r.bad} : {T: r.T, receipt: r.receipt, bpm: r.bpm}; }, [bytes.toString('base64'), name]);
  // a second import uses the first song's rows as templates, as the page does; a kind the first lacked must not break it
  const seq = await p.evaluate(async ([a, b]) => { const u = d => { const bin = atob(d), x = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) x[i] = bin.charCodeAt(i); return x.buffer; };
    const out = []; for (const [f, g] of [[a, b], [b, a]]){ const one = GROOVY_MXL.readMidi(u(f), JSON.parse(JSON.stringify(GROOVY.rows())), '1.mid'); let two;
      try { two = GROOVY_MXL.readMidi(u(g), one.T, '2.mid'); } catch (e) { two = {bad: [String(e.message)]}; }
      out.push({first: one.T.channels.map(c => c.kind).join(), bad: two.bad || null, rules: two.T ? GROOVY.problems(two.T) : null, kinds: two.T ? [...new Set(two.T.channels.map(c => c.kind))].join() : ''}); }
    return out; }, [b64(path.join(HERE, 'corpus', 'midi', 'odd-notes.mid')), b64(path.join(HERE, 'corpus', 'midi', 'gm-full-kit.mid'))]);
  ok(seq[0].first === 'chords' && !seq[0].bad && seq[0].rules && !seq[0].rules.length && /drum/.test(seq[0].kinds), 'a drum file imports after a chords-only song (no channel to copy from)', seq[0]);
  ok(!seq[1].bad && seq[1].rules && !seq[1].rules.length && /chords/.test(seq[1].kinds), 'and a chords file imports after a drums-only song', seq[1]);
  // bar 1: two 32nd C4 hits (one note, ratchet 2); bar 2: one C4 sixteenth. They differ only in ratchet: two patterns.
  const alt = await mid(smf([0, 0x90, 60, 100, 60, 0x80, 60, 0, 0, 0x90, 60, 100, 60, 0x80, 60, 0, ...vlq(1800), 0x90, 60, 100, 120, 0x80, 60, 0, 0, 255, 47, 0]), 'alt.mid');
  const hits = alt.T ? alt.T.song.flatMap(x => Array(+x.bars).fill(x.pattern)).map(pid => alt.T.notes.filter(x => x.pattern === pid).reduce((a, x) => a + +x.ratchet, 0)) : [];
  ok(hits.join() === '2,1', 'bars that differ only in ratchet stay two patterns: 2 hits, then 1 (no extra hit)', hits);
  const fast = await mid(smf([0, 255, 81, 3, 3, 13, 64, 0, 0x90, 60, 100, 120, 0x80, 60, 0, 0, 255, 47, 0]), '300.mid');
  ok(fast.T && fast.bpm === 240 && fast.T.effects.find(e => e.param === 'bpm').value === '240' && why(fast, /300 bpm/), 'a 300 bpm file says it plays at 240, and the summary has the tempo that plays', fast.bpm);
  // export: the pitch that plays (semi), what MusicXML can't hold named, and each drum still itself
  const xo = await p.evaluate(() => { const R = JSON.parse(JSON.stringify(GROOVY.rows())), pat = R.patterns[0].pattern;
    R.song = [{order: '1', pattern: pat, bars: '1', label: 'w'}]; R.notes = [{pattern: pat, channel: 'lead', step: '0', pitch: 'C4', velocity: '.8', semi: '12', gate: '8', chance: '1', ratchet: '2'}];
    const lost = [], x = GROOVY_MXL.write(R, R.song, 'w', lost); const back = GROOVY_MXL.read(x, R);
    return {pitches: [...x.matchAll(/<pitch>(.*?)<\/pitch>/g)].map(m => m[1]), lost: lost.map(r => r.what + ' ' + r.why), backPitch: back.T && back.T.notes[0].pitch}; });
  ok(xo.pitches.length === 1 && /<step>C<\/step><octave>5<\/octave>/.test(xo.pitches[0]) && xo.backPitch === 'C5', 'a C4 played 12 semitones up is written as C5', xo);
  ok(xo.lost.some(w => /ratchet/.test(w)), 'a ratchet MusicXML can\'t hold is named on the export receipt, not dropped silently', xo.lost);
  const kx = await p.evaluate(d => { const bin = atob(d), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    const k = GROOVY_MXL.readMidi(u.buffer, JSON.parse(JSON.stringify(GROOVY.rows())), 'kit.mid'), x = GROOVY_MXL.write(k.T, k.T.song, 'kit'), back = GROOVY_MXL.read(x, k.T);
    const sounds = T => T.channels.filter(c => c.kind === 'drum').map(c => c.sound).sort().join();
    return {in: sounds(k.T), back: back.T ? sounds(back.T) : String(back.bad)}; }, b64(path.join(HERE, 'corpus', 'midi', 'gm-full-kit.mid')));
  ok(kx.in === kx.back && /tom_low/.test(kx.back) && /cowbell/.test(kx.back) && /ride/.test(kx.back), 'the General MIDI kit through MusicXML and back: toms stay toms, cowbell a cowbell, ride a ride', kx);

  // ---- as a person: the Export menu, a file, the receipt, Undo
  const before = await p.evaluate(() => GROOVY.rows().notes.length);
  await p.click('[data-act="xmenu"]'); ok(await p.isVisible('[data-act="xscore"]') && await p.isVisible('[data-act="xmxl"]'), 'the Export menu offers sheet music and MIDI import and MusicXML export');
  await p.setInputFiles('[data-xscore]', path.join(HERE, 'scores', 'ode-to-joy.musicxml')); await p.waitForTimeout(400);
  ok(await p.isVisible('.rw-receipt') && /3 channels, 13 patterns from 16 bars, 104 bpm/.test(await p.textContent('.rw-receipt-sum')), 'importing shows the receipt sheet with what it made', await p.textContent('.rw-receipt-sum'));
  ok(await p.locator('.rw-receipt-list tr').count() >= 2, 'the receipt lists what was held or changed');
  await p.click('[data-receiptclose]'); ok(!(await p.isVisible('.rw-receipt')), 'the receipt closes');
  ok(await p.evaluate(() => GROOVY.rows().channels.map(c => c.channel).join() === 'melody,bass,chords'), 'the song is the score now');
  await p.keyboard.press('Control+z'); await p.waitForTimeout(200);
  ok(await p.evaluate(n => GROOVY.rows().notes.length === n && GROOVY.rows().channels.length === 9, before), 'one Undo takes the whole import back');
  ok(!errs.length, 'no page errors', errs);
  await b.close(); console.log(`scores: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
