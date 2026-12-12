// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// node modules/groovy/corpus/run_corpus.js [dir or file ...] > report.json
// Runs every .mid/.midi/.musicxml/.xml/.mxl file given through Groovy's import in Chromium (after build.py), the same
// path the page uses, and prints what each made, what was held and why, and, for MusicXML, every element in the file
// that the importer neither reads nor knows to be layout only: the gap list. Files are only read, never copied.
'use strict';
const fs = require('fs'), path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); }
const PAGE = 'file://' + path.join(__dirname, '..', 'groovy.html');
// elements musicxml.js reads, and elements that only say how the page looks (fine to leave out of rows)
const READ = new Set('score-partwise part-list score-part part-name part measure attributes divisions time beats beat-type clef sign direction sound direction-type metronome per-minute beat-unit beat-unit-dot dynamics pppp ppp pp p mp mf f ff fff ffff sf sfz fz rf fp words segno coda backup forward duration barline repeat ending note chord rest pitch step alter octave unpitched display-step display-octave tie tied grace cue notations slur ornaments fermata lyric syllabic text articulations accent strong-accent instrument score-instrument instrument-name midi-instrument midi-unpitched midi-channel notehead work work-title movement-title harmony root root-step root-alter kind bass bass-step bass-alter offset transpose chromatic diatonic octave-change wedge pedal staccato staccatissimo spiccato tremolo arpeggiate glissando slide time-modification actual-notes normal-notes'.split(' '));
const LOOK = new Set('identification encoding software encoding-date supports encoder creator rights source defaults scaling millimeters tenths page-layout page-height page-width page-margins left-margin right-margin top-margin bottom-margin system-layout system-margins system-distance top-system-distance staff-layout staff-distance appearance line-width note-size distance glyph other-appearance music-font word-font lyric-font lyric-language credit credit-words credit-type credit-image print measure-layout measure-distance measure-numbering voice type dot stem beam accidental staff staves bar-style key fifths mode cancel key-step key-alter key-accidental part-abbreviation part-name-display part-abbreviation-display display-text group-name group-symbol group-barline part-group group-abbreviation staff-details staff-lines line instrument-sound virtual-instrument midi-device volume pan midi-program midi-bank elevation solo ensemble player player-name miscellaneous miscellaneous-field footnote level offset notations-placement system-dividers left-divider right-divider clef-octave-change measure-style multiple-rest slash beat-repeat measure-repeat technical fingering fret string hammer-on pull-off barre frame frame-strings frame-frets frame-note first-fret staff-tuning tuning-step tuning-octave tuning-alter group part-symbol staff-size bar-style-appearance bar-style-default-y bar-style-length extend instruments voice-direction voice-directions tuplet'.split(' '));
function elementsOf(xml){ const c = {}; for (const m of xml.matchAll(/<([a-zA-Z][\w.-]*)[\s>/]/g)) c[m[1]] = (c[m[1]] || 0) + 1; return c; }
function files(args){ const out = []; for (const a of args){ const st = fs.statSync(a); if (st.isDirectory()) fs.readdirSync(a).sort().forEach(f => out.push(...files([path.join(a, f)]))); else if (/\.(mid|midi|musicxml|xml|mxl)$/i.test(a) && !/catalog\.xml$/.test(a)) out.push(a); } return out; }
(async () => {
  const list = [...new Map(files(process.argv.slice(2)).map(f => [fs.realpathSync(f), f])).values()]; const b = await chromium.launch(), p = await b.newPage(); await p.goto(PAGE); await p.waitForFunction(() => window.GROOVY && window.GROOVY.parseScore);
  const res = [];
  for (const f of list){
    const buf = fs.readFileSync(f), isXml = /\.(musicxml|xml)$/i.test(f);
    const r = await p.evaluate(async ([b64, name]) => { const bin = atob(b64), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
      const r = await GROOVY.parseScore(u.buffer, name); return r.bad ? {bad: r.bad} : {channels: r.T.channels.map(c => c.kind).join(','), patterns: r.T.patterns.length, bars: r.T.song.reduce((a, s) => a + +s.bars, 0), notes: r.T.notes.length, bpm: r.bpm, receipt: r.receipt}; }, [buf.toString('base64'), path.basename(f)]);
    r.file = f; if (isXml){ const el = elementsOf(buf.toString('utf8')); r.unread = Object.keys(el).filter(k => !READ.has(k) && !LOOK.has(k)).sort(); }
    res.push(r);
  }
  await b.close(); process.stdout.write(JSON.stringify(res, null, 1) + '\n');
})();
