// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Sheet music in and out of Groovy, as MusicXML (the open score format; https://www.w3.org/2021/06/musicxml40/).
//
// In: a score becomes rows. Each part is a channel; each measure, all parts together, is a pattern (with its own
// steps-per-beat grid `div` when a measure holds triplets, quintuplets, sextuplets or 32nds), and measures that come
// out the same are one pattern played again; the measures in playing order (repeats, endings and D.C./D.S. jumps
// walked) are the song, with per-section tempo changes carried in song.bpm. Dynamics and accents go to velocity, note
// lengths to gate. Anything that still doesn't fit Groovy's grids is held, not rounded: a held note is left out and
// named on the receipt, with its measure, part and why. Compressed .mxl files are opened in the browser (DecompressionStream).
//
// Out: the song as a score: a part per channel, a measure per bar of the song, divisions matching each pattern's div
// (4 for sixteenths, 3 for triplets, 6 for sextuplets, 8 for 32nds, 5 for quintuplets, 12 for mixed sixteenths + triplets),
// and a metronome/sound direction wherever a song section changes tempo.
// Drums are written as unpitched notes on a percussion staff.
(function(){
'use strict';
const STEPS = [6, 8, 9, 12, 16, 18, 20, 24, 32, 36, 48];
const DIVS = [4, 3, 6, 8, 5, 12];
const DIV_NAME = {3: 'triplets (3/beat)', 4: 'sixteenths (4/beat)', 5: 'quintuplets (5/beat)', 6: 'sextuplets (6/beat)', 8: '32nds (8/beat)', 12: 'sixteenths + triplets (12/beat)'};
const DYN = {pppp: .15, ppp: .2, pp: .3, p: .42, mp: .55, mf: .65, f: .8, ff: .9, fff: .97, ffff: 1, sf: .9, sfz: .92, fz: .9, rf: .85, fp: .8};
const NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'], SEMI = {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11};
const COLORS = ['#5b45c9', '#bd2f63', '#93378a', '#2e7a3c', '#b8401f', '#22689e', '#9a5a00', '#1d7468'];
const kids = (el, tag) => el ? [...el.children].filter(c => c.localName === tag) : [];
const kid = (el, tag) => kids(el, tag)[0] || null;
const txt = (el, tag) => { const k = tag ? kid(el, tag) : el; return k ? k.textContent.trim() : ''; };
const nameOf = m => NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
const midiOf = n => { const m = /^([A-G])(#|b)?(-?\d)$/.exec(n || ''); return m ? 12 * (+m[3] + 1) + SEMI[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) : null; };
const slug = s => (String(s).toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'part').slice(0, 20);
const r3 = v => Math.round(v * 1000) / 1000;
// Pick the smallest steps-per-quarter-note grid in DIVS that fits the measure's notes (in quarter-note units).
// Straight sixteenths (4) always win when they fit all notes; otherwise choose the coarsest tuplet/32nd grid that
// gives a supported step count and fits strictly more notes cleanly.
function pickDiv(notesQ, beatsQ, tol4, tolAlt){
  if (!notesQ.length) return 4;
  const fit = (d, tol) => notesQ.reduce((a, q) => a + (Math.abs(q * d - Math.round(q * d)) <= tol ? 1 : 0), 0);
  const base = fit(4, tol4);
  if (base === notesQ.length) return 4;
  let bestD = 4, bestC = base;
  for (const d of [3, 6, 8, 5, 12]){
    const st = beatsQ * d, rs = Math.round(st);
    if (Math.abs(st - rs) > 1e-4 || !STEPS.includes(rs)) continue;
    const c = fit(d, tolAlt);
    if (c > bestC){ bestC = c; bestD = d; if (c === notesQ.length) break; }
  }
  return bestD;
}

// ------------------------------------------------------------------ .mxl: a zip whose META-INF/container.xml names the score
async function unzipScore(buf){
  const b = new Uint8Array(buf), v = new DataView(b.buffer, b.byteOffset, b.byteLength), files = {};
  let e = -1; for (let i = b.length - 22; i >= Math.max(0, b.length - 66000); i--) if (v.getUint32(i, true) === 0x06054b50){ e = i; break; }
  if (e < 0) throw new Error('not a zip file');
  let p = v.getUint32(e + 16, true); const n = v.getUint16(e + 10, true), dec = new TextDecoder();
  for (let k = 0; k < n; k++){ const method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true), xl = v.getUint16(p + 30, true), cl = v.getUint16(p + 32, true), off = v.getUint32(p + 42, true);
    const name = dec.decode(b.subarray(p + 46, p + 46 + nl)); p += 46 + nl + xl + cl;
    const lo = off + 30 + v.getUint16(off + 26, true) + v.getUint16(off + 28, true), raw = b.subarray(lo, lo + size);
    files[name] = async () => { if (method === 0) return dec.decode(raw); if (method !== 8 || typeof DecompressionStream === 'undefined') throw new Error('this browser cannot open compressed scores; save it as uncompressed .musicxml');
      const s = new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw')); return dec.decode(await new Response(s).arrayBuffer()); }; }
  let root = null;
  if (files['META-INF/container.xml']){ const m = /full-path="([^"]+)"/.exec(await files['META-INF/container.xml']()); if (m) root = m[1]; }
  if (!root) root = Object.keys(files).find(f => /\.(musicxml|xml)$/i.test(f) && !f.startsWith('META-INF'));
  if (!root || !files[root]) throw new Error('no score inside the .mxl file');
  return files[root]();
}

// ------------------------------------------------------------------ in
// base: the rows Groovy has now; sounds and effects come from them, and each new channel copies a channel of its kind.
function read(xml, base){
  const doc = new DOMParser().parseFromString(xml, 'application/xml'), receipt = [], held = (m, part, what, why) => receipt.push({measure: m, part, what, why});
  const top = doc.documentElement;
  if (!top || doc.getElementsByTagName('parsererror').length) return {bad: ['the file is not well-formed XML']};
  if (top.localName === 'score-timewise') return {bad: ['this is a timewise score; Groovy reads partwise MusicXML (most programs save partwise)']};
  if (top.localName !== 'score-partwise') return {bad: ['the file is not a MusicXML score (no score-partwise)']};
  const title = txt(kid(top, 'work'), 'work-title') || txt(top, 'movement-title') || 'Score';
  const names = {}; kids(kid(top, 'part-list'), 'score-part').forEach(sp => { names[sp.getAttribute('id')] = txt(sp, 'part-name') || sp.getAttribute('id'); });
  // percussion instruments: General MIDI keys from midi-unpitched (1-based), so notes that name an instrument map by key
  const inst = {}; kids(kid(top, 'part-list'), 'score-part').forEach(sp => kids(sp, 'midi-instrument').forEach(mi => { const u = +txt(mi, 'midi-unpitched'); if (u) inst[mi.getAttribute('id')] = u - 1; }));
  const parts = kids(top, 'part'); if (!parts.length) return {bad: ['the score has no parts']};
  let bpm = null; const counts = {};
  const count = (k, n) => { counts[k] = (counts[k] || 0) + (n || 1); };
  // every part, measure by measure: first collect raw notes in quarter-note time so we can pick each measure's step grid (div)
  const P = parts.map((part, pi) => {
    const id = part.getAttribute('id'), name = names[id] || id; let div = 1, beats = 4, type = 4, vel = .7, perc = false, trans = 0, curBpm = null, pendingBpm = null; const harm = [];
    const measures = [];
    const setTempo = (M, tv, pos) => {
      if (!(tv > 0)) return;
      if (bpm == null){ bpm = tv; curBpm = tv; M.bpm = tv; return; }
      if (curBpm == null) curBpm = bpm;
      if (Math.abs(tv - curBpm) <= .01) return;
      if (pos <= 0){
        if (M.bpm != null && Math.abs(M.bpm - tv) > .01) count('extra tempo changes inside the same bar');
        M.bpm = tv; curBpm = tv;
      } else {
        pendingBpm = tv; curBpm = tv;
        held(M.num, '', `tempo change to ${Math.round(tv)} bpm mid-bar`, 'a section has one tempo, so it starts on the next bar');
      }
    };
    kids(part, 'measure').forEach((mx, mi) => {
      const M = {i: mi, num: mx.getAttribute('number') || String(mi + 1), raw: [], notes: [], fwd: false, back: false, ending: null, endType: null, times: 2, jump: null, bpm: null};
      if (pendingBpm != null){ M.bpm = pendingBpm; pendingBpm = null; }
      let pos = 0, last = 0, maxPos = 0;
      for (const el of mx.children){
        const tag = el.localName;
        if (tag === 'attributes'){ if (kid(el, 'divisions')) div = +txt(el, 'divisions') || div; const t = kid(el, 'time'); if (t && kid(t, 'beats')){ beats = +txt(t, 'beats') || beats; type = +txt(t, 'beat-type') || type; }
          kids(el, 'clef').forEach(c => { if (txt(c, 'sign') === 'percussion') perc = true; });
          const tr = kid(el, 'transpose'); if (tr){ trans = (+txt(tr, 'chromatic') || 0) + 12 * (+txt(tr, 'octave-change') || 0); if (trans) held(M.num, name, `a transposing part (${trans > 0 ? '+' : ''}${trans} semitones)`, 'its written notes were moved to the pitch they sound at'); } }
        else if (tag === 'harmony'){ const rt = kid(el, 'root'), off = +txt(el, 'offset') || 0; if (rt) harm.push({m: mi, atQ: (pos + off) / div, root: SEMI[txt(rt, 'root-step')] + Math.round(+txt(rt, 'root-alter') || 0), kind: txt(el, 'kind') || 'major', bass: kid(el, 'bass') ? SEMI[txt(kid(el, 'bass'), 'bass-step')] + Math.round(+txt(kid(el, 'bass'), 'bass-alter') || 0) : null}); }
        else if (tag === 'direction'){ const s = kid(el, 'sound'); let gotTempo = false;
          const offEl = kid(el, 'offset'), dirOff = offEl && offEl.getAttribute('sound') === 'yes' ? (+txt(offEl) || 0) : 0;
          const sOffEl = s && kid(s, 'offset'), soundPos = Math.max(0, pos + (sOffEl ? (+txt(sOffEl) || 0) : dirOff));
          if (s){ flags(M, s); if (s.getAttribute('tempo')){ setTempo(M, +s.getAttribute('tempo'), soundPos); gotTempo = true; } }
          if (s && s.getAttribute('dynamics')) vel = Math.max(.05, Math.min(1, +s.getAttribute('dynamics') / 100 * .9));
          for (const dt of kids(el, 'direction-type')){ const mt = kid(dt, 'metronome'); if (mt && !gotTempo && kid(mt, 'per-minute')){ const q = {whole: 4, half: 2, quarter: 1, eighth: .5}[txt(mt, 'beat-unit')] || 1; setTempo(M, +txt(mt, 'per-minute') * q * (kid(mt, 'beat-unit-dot') ? 1.5 : 1), Math.max(0, pos + dirOff)); gotTempo = true; }
            if (kid(dt, 'wedge') && kid(dt, 'wedge').getAttribute('type') !== 'stop') count('crescendo and diminuendo wedges'); if (kid(dt, 'pedal')) count('pedal marks');
            const dy = kid(dt, 'dynamics'); if (dy && dy.children[0] && !(s && s.getAttribute('dynamics'))) vel = DYN[dy.children[0].localName] || vel;
            const w = kid(dt, 'words') ? txt(dt, 'words') : '';
            if (w){ if (/\bD\.?\s?C\.?(?=\s|$)|da capo/i.test(w)) M.dacapo = true; if (/\bD\.?\s?S\.?(?=\s|$)|dal segno/i.test(w)) M.dalsegno = true; if (/^\s*fine\s*$/i.test(w)) M.fine = true; if (/to coda/i.test(w)) M.tocoda = true; }
            if (kid(dt, 'segno')) M.segno = true; if (kid(dt, 'coda')) M.coda = true; } }
        else if (tag === 'backup'){ pos = Math.max(0, pos - (+txt(el, 'duration') || 0)); } // never before the measure starts
        else if (tag === 'sound'){ flags(M, el); if (el.getAttribute('tempo')){ const sOffEl = kid(el, 'offset'); setTempo(M, +el.getAttribute('tempo'), Math.max(0, pos + (sOffEl ? (+txt(sOffEl) || 0) : 0))); } }
        else if (tag === 'forward'){ pos += +txt(el, 'duration') || 0; maxPos = Math.max(maxPos, pos); }
        else if (tag === 'barline'){ const r = kid(el, 'repeat'), en = kid(el, 'ending'); if (kid(el, 'segno')) M.segno = true; if (kid(el, 'coda')) M.coda = true;
          if (r && r.getAttribute('direction') === 'forward') M.fwd = true; if (r && r.getAttribute('direction') === 'backward'){ M.back = true; if (r.getAttribute('times')) M.times = +r.getAttribute('times') || 2; }
          if (en){ M.ending = (en.getAttribute('number') || '1').split(/[,\s]+/).map(Number); if (en.getAttribute('type') !== 'start') M.endType = en.getAttribute('type'); } }
        else if (tag === 'note'){
          const chord = !!kid(el, 'chord'), dur = +txt(el, 'duration') || 0, at = chord ? last : pos;
          if (!chord){ last = pos; pos += dur; maxPos = Math.max(maxPos, pos); }
          if (kid(el, 'rest')) continue;
          const nt = kid(el, 'notations'); kids(el, 'lyric').length && count('lyrics', kids(el, 'lyric').length);
          if (nt){ if (kid(nt, 'slur')) count('slurs'); const orn = kid(nt, 'ornaments'); if (orn && [...orn.children].some(c => c.localName !== 'tremolo')) count('ornaments (trills, turns, mordents)'); if (kid(nt, 'fermata')) count('fermatas'); if (kid(nt, 'arpeggiate')) count('arpeggios (played together)'); if (kid(nt, 'glissando') || kid(nt, 'slide')) count('glides'); }
          const ties = kids(el, 'tie').map(t => t.getAttribute('type'));
          if (kid(el, 'grace')){ held(M.num, name, 'a grace note', 'it has no time of its own on a step grid'); continue; }
          if (kid(el, 'cue')) continue;
          const pitch = kid(el, 'pitch'), un = kid(el, 'unpitched');
          let midi = null, drum = null;
          if (pitch) midi = 12 * (+txt(pitch, 'octave') + 1) + SEMI[txt(pitch, 'step')] + Math.round(+txt(pitch, 'alter') || 0) + trans;
          else if (un){ perc = true; const ins = kid(el, 'instrument'), gm = ins ? inst[ins.getAttribute('id')] : undefined;
            if (gm != null && GM_KIT[gm]) drum = GM_KIT[gm];
            else if (gm != null){ held(M.num, name, `drum key ${gm}`, 'Groovy has no drum for it'); continue; }
            else { const ds = txt(un, 'display-step'), oc = +txt(un, 'display-octave'), dm = 12 * (oc + 1) + SEMI[ds], nh = txt(el, 'notehead');
              drum = nh === 'x' || nh === 'cross' ? (nh === 'x' && dm >= 81 ? 'ohat' : 'hat') : dm <= 65 ? 'kick' : dm <= 74 ? 'snare' : 'hat'; } }
          else continue;
          const atQ = at / div, durQ = dur / div;
          if (ties.includes('stop')){ // a tied continuation lengthens the note it continues
            const prev = [...measures.flatMap(x => x.raw), ...M.raw].reverse().find(n => n.midi === midi && n.drum === drum); if (prev){ prev.durQ += durQ; continue; } }
          let v = vel; const ar = nt && kid(nt, 'articulations'); if (ar && (kid(ar, 'accent') || kid(ar, 'strong-accent'))) v = Math.min(1, v + .15);
          if (el.getAttribute('dynamics')) v = Math.max(.05, Math.min(1, +el.getAttribute('dynamics') / 100 * .9));
          let lenQ = durQ; if (ar && kid(ar, 'staccatissimo')) lenQ = durQ * .25; else if (ar && (kid(ar, 'staccato') || kid(ar, 'spiccato'))) lenQ = durQ * .5;
          const orn = nt && kid(nt, 'ornaments'), tr = orn && kid(orn, 'tremolo');
          let trem = 0;
          if (tr && (tr.getAttribute('type') || 'single') === 'single') trem = +tr.textContent || 3;
          else if (tr) count('two-note tremolos (played as written)');
          M.raw.push({atQ, durQ: lenQ, midi, drum, vel: v, m: M.num, trem});
        }
      }
      M.beatsQ = beats * 4 / type; M.lenQ = maxPos / div;
      measures.push(M);
    });
    const out = [{id, name, measures, perc}];
    // chord symbols become a chords part of their own: each held until the next symbol or the end of its measure
    if (harm.length){ const KIND = {major: [0, 4, 7], minor: [0, 3, 7], augmented: [0, 4, 8], diminished: [0, 3, 6], dominant: [0, 4, 7, 10], 'major-seventh': [0, 4, 7, 11], 'minor-seventh': [0, 3, 7, 10],
        'diminished-seventh': [0, 3, 6, 9], 'half-diminished': [0, 3, 6, 10], 'augmented-seventh': [0, 4, 8, 10], 'major-minor': [0, 3, 7, 11], 'major-sixth': [0, 4, 7, 9], 'minor-sixth': [0, 3, 7, 9],
        'dominant-ninth': [0, 4, 7, 10, 14], 'major-ninth': [0, 4, 7, 11, 14], 'minor-ninth': [0, 3, 7, 10, 14], 'suspended-second': [0, 2, 7], 'suspended-fourth': [0, 5, 7], power: [0, 7], 'dominant-11th': [0, 4, 7, 10, 17], 'dominant-13th': [0, 4, 7, 10, 21]};
      const hm = measures.map(M => ({i: M.i, num: M.num, beatsQ: M.beatsQ, raw: [], notes: []}));
      harm.forEach((h, k) => { const iv = KIND[h.kind]; if (!iv){ if (h.kind !== 'none') held(measures[h.m].num, name, `a ${h.kind} chord symbol`, 'Groovy knows the common chord kinds; this one was left out'); return; }
        const nx = harm[k + 1], endQ = nx && nx.m === h.m ? nx.atQ : measures[h.m].beatsQ, durQ = Math.max(.25, endQ - h.atQ), root = 48 + ((h.root % 12) + 12) % 12;
        iv.forEach(x => hm[h.m].raw.push({atQ: h.atQ, durQ, midi: root + x, drum: null, vel: .55, m: measures[h.m].num, trem: 0, isHarm: true}));
        if (h.bass != null) hm[h.m].raw.push({atQ: h.atQ, durQ, midi: 36 + ((h.bass % 12) + 12) % 12, drum: null, vel: .55, m: measures[h.m].num, trem: 0, isHarm: true}); });
      out.push({id: id + '_chords', name: name + ' chords', measures: hm, perc: false}); }
    return out;
  }).flat();
  // second pass: choose each measure's step grid (div) across all parts together, resolve each measure's effective tempo in written order, then convert quarter-note times to steps
  const nMeasures = P[0].measures.length;
  let effBpm = bpm;
  for (let mi = 0; mi < nMeasures; mi++){
    const m0 = P[0].measures[mi], beatsQ = m0.beatsQ || 4;
    const allQ = P.flatMap(p => p.measures[mi] ? p.measures[mi].raw.map(r => r.atQ) : []);
    const pDiv = pickDiv(allQ, beatsQ, 1e-4, 1e-4);
    const mBpm = P.map(p => p.measures[mi] && p.measures[mi].bpm).find(v => v != null);
    if (mBpm != null) effBpm = mBpm;
    m0.bpm = effBpm != null ? effBpm : null;
    P.forEach(p => {
      const M = p.measures[mi]; if (!M) return;
      M.div = pDiv; M.steps = Math.round((M.beatsQ || beatsQ) * pDiv);
      M.raw.forEach(rn => {
        const s = rn.atQ * pDiv, g = rn.durQ * pDiv, label = rn.midi != null ? nameOf(rn.midi) : rn.drum;
        if (Math.abs(s - Math.round(s)) > 1e-4){
          if (!rn.isHarm) held(M.num, p.name, `${label} at beat ${r3(rn.atQ + 1)}`, 'it falls between two steps (finer than Groovy\'s grid)');
          return;
        }
        if (rn.trem){
          const sub = pDiv / Math.pow(2, rn.trem);
          if (sub >= 1 - 1e-6){ const stepBy = Math.round(sub); for (let k = 0; k < g - 1e-6; k += stepBy) M.notes.push({step: Math.round(s) + k, midi: rn.midi, drum: rn.drum, len: stepBy, vel: rn.vel, m: M.num}); }
          else for (let k = 0; k < g - 1e-6; k++) M.notes.push({step: Math.round(s) + k, midi: rn.midi, drum: rn.drum, len: 1, vel: rn.vel, m: M.num, ratchet: Math.min(4, Math.round(1 / sub))});
          return;
        }
        M.notes.push({step: Math.round(s), midi: rn.midi, drum: rn.drum, len: g, vel: rn.vel, m: M.num});
      });
    });
  }
  if (nMeasures && bpm != null && P[0].measures[0].bpm == null) P[0].measures[0].bpm = bpm;
  for (const k in counts) receipt.push({measure: '', part: '', what: `${counts[k]} ${k}`, why: 'rows don\'t carry them'});
  return build(P, order(P[0].measures, receipt), bpm, title, receipt, base);
}

// D.C., D.S., Fine and codas, from a sound element's attributes
function flags(M, el){ if (el.getAttribute('dacapo') === 'yes') M.dacapo = true; if (el.getAttribute('dalsegno')) M.dalsegno = true; if (el.getAttribute('segno')) M.segno = true;
  if (el.getAttribute('coda')) M.coda = true; if (el.getAttribute('tocoda')) M.tocoda = true; if (el.getAttribute('fine')) M.fine = true; }
// The playing order of measures: repeats (with times), first and later endings, then D.C. or D.S. back, Fine to stop
// and To Coda across to the coda. After a jump, repeats play once and the last ending is taken (the usual reading).
function order(ms, receipt){
  const out = [], n = ms.length, segnoAt = ms.findIndex(m => m.segno), codaAt = ms.findIndex((m, i) => m.coda && !m.tocoda && i > 0);
  let i = 0, start = 0, pass = 1, jumped = false, guard = 0;
  const endingOf = i => { for (let j = i; j >= start; j--){ if (j < i && ms[j].endType) return null; if (ms[j].ending) return ms[j].ending; } return null; };
  while (i < n && guard++ < 20000){
    const M = ms[i];
    if (M.fwd && i !== start){ start = i; pass = 1; }
    const en = endingOf(i);
    if (en){ let k = i; while (k < n - 1 && !ms[k].endType && !ms[k].back) k++; const goesBack = ms[k].back;
      if (jumped ? goesBack : !en.includes(pass)){ i++; continue; } }
    out.push(i);
    if (jumped && M.fine) break;
    if (jumped && M.tocoda && codaAt > i){ i = codaAt; start = i; pass = 1; continue; }
    if (M.back && !jumped && pass < M.times){ pass++; i = start; continue; }
    if (M.back || (M.endType && en)){ pass = 1; start = i + 1; }
    if (!jumped && (M.dacapo || M.dalsegno)){ const to = M.dacapo ? 0 : segnoAt; if (to >= 0){ jumped = true; i = to; start = to; pass = 1; continue; }
      receipt.push({measure: M.num, part: '', what: '"D.S."', why: 'no segno to go back to, so the score plays on'}); }
    i++;
  }
  if (out.length > ms.length) receipt.push({measure: '', part: '', what: `${out.length} bars played from ${ms.length} written`, why: 'repeats, endings and jumps were walked into the song order'});
  return out;
}

// parts (each with measures of notes {step, midi or drum, len, vel}) to Groovy's tables
function build(P, order, bpm, title, receipt, base, opt){
  const held = (m, part, what, why) => receipt.push({measure: m, part, what, why}), ms = P[0].measures;
  // channels: drum parts give a channel per drum; a pitched part with chords is chords, the lowest other part bass, the rest leads
  // Templates come from the current song, but an import replaces its channels, so a kind it lacks (a chords-only song,
  // then a drum file) falls back to the sound rows, which every song keeps: never to an undefined channel.
  const soundT = (kind, id) => { const s = base.sounds.find(x => x.sound === id) || base.sounds.find(x => x.sound === DRUM_SOUND[id]) || base.sounds.find(x => x.kind === kind) || base.sounds[0];
    return {sound: s.sound, channel: null}; };
  const tmpl = kind => base.channels.find(c => c.kind === kind) || soundT(kind);
  const drumT = id => { const ch = base.channels.find(c => c.channel === id); if (ch) return ch; const d = base.channels.find(c => c.kind === 'drum');
    if (base.sounds.some(x => x.sound === id)) return Object.assign({}, d || {}, {sound: id, channel: d ? d.channel : null});
    return d ? Object.assign({}, d, {sound: (soundT('drum', id)).sound}) : soundT('drum', id); };
  const T = {sounds: base.sounds.map(r => Object.assign({}, r)), channels: [], tones: [], mixer: [], effects: base.effects.map(r => Object.assign({}, r)), patterns: [], notes: [], song: []};
  const used = new Set(), chOf = {};
  const add = (key, kind, name, t, ext) => { let id = slug(name); while (used.has(id)) id = id + '2'; used.add(id); chOf[key] = id;
    T.channels.push(Object.assign({channel: id, name: String(name).slice(0, 24), kind, sound: t.sound, color: COLORS[T.channels.length % COLORS.length], poly: kind === 'chords' ? '1' : '0', root: '', low: '', high: '', order: String(T.channels.length + 1), swing: '1'}, ext || {}));
    const tr = base.tones.filter(x => x.channel === t.channel).sort((a, b) => +b.rev - +a.rev)[0] || TONE0(kind); T.tones.push(Object.assign({}, tr, {channel: id, rev: '1'}));
    const mx = base.mixer.find(x => x.channel === t.channel) || {level: .8, pan: 0, mute: 0, solo: 0, echo: 0, reverb: .1}; T.mixer.push(Object.assign({}, mx, {channel: id, mute: '0', solo: '0'})); };
  const pitched = P.filter(p => !p.perc), avg = p => { const a = p.measures.flatMap(m => m.notes).map(n => n.midi); return a.length ? a.reduce((x, y) => x + y, 0) / a.length : 60; };
  const lowest = pitched.filter(p => !p.measures.some(m => m.notes.some((n, i) => m.notes.some((o, j) => j !== i && o.step === n.step)))).sort((a, b) => avg(a) - avg(b))[0];
  P.forEach(p => {
    if (p.perc){ const ds = [...new Set(p.measures.flatMap(m => m.notes.map(n => n.drum)))]; ds.forEach(d => add(p.id + '|' + d, 'drum', DRUM_NAME[d] || d, drumT(d), {swing: d === 'kick' ? '0' : '1'})); return; }
    const notes = p.measures.flatMap(m => m.notes); if (!notes.length) return;
    const poly = p.measures.some(m => m.notes.some((n, i) => m.notes.some((o, j) => j !== i && o.step === n.step)));
    const kind = poly ? 'chords' : p === lowest && pitched.length > 1 && avg(p) < 57 ? 'bass' : 'lead';
    const lo = Math.min(...notes.map(n => n.midi)), hi = Math.max(...notes.map(n => n.midi));
    add(p.id, kind, p.name, tmpl(kind), {root: nameOf(notes[0].midi), low: nameOf(lo), high: nameOf(hi)});
  });
  if (!T.channels.length) return {bad: [P.some(p => p.measures.length) ? 'the score has only rests (or only notes Groovy holds), so there is nothing to play' : 'the score has no notes Groovy can play']};
  // patterns: one per distinct measure (all parts together); the song: runs of the same pattern + tempo merged into bars
  const clampBpm = v => Math.round(Math.max(40, Math.min(240, v)));
  const plays = bpm ? clampBpm(bpm) : null;
  const pats = {}, altDivs = new Set(); let pn = 0, cutBar = 0, tupletBars = 0, tempoChanges = 0, curBpm = plays;
  const clampedTempos = new Set();
  order.forEach(i => {
    const M0 = P[0].measures[i], pDiv = M0.div || 4;
    let steps = M0.steps, rows = [];
    if (!STEPS.includes(steps)){ const to = STEPS.find(s => s >= steps) || 48; held(M0.num, '', `a measure of ${steps} steps`, `Groovy's patterns are ${STEPS.join(', ')} steps; it was padded to ${to}`); steps = to; }
    if (pDiv !== 4){ tupletBars++; altDivs.add(DIV_NAME[pDiv] || (pDiv + '/beat')); }
    const maxGate = Math.max(16, steps);
    P.forEach(p => { const M = p.measures[i]; if (!M) return; M.notes.forEach(n => { if (n.step >= steps || n.step < 0) return; const ch = chOf[p.perc ? p.id + '|' + n.drum : p.id]; if (!ch) return;
      rows.push({channel: ch, step: n.step, pitch: n.midi != null ? nameOf(n.midi) : '', velocity: String(r3(Math.max(.05, n.vel))), semi: '0', gate: String(r3(Math.max(.1, Math.min(maxGate, (n.len > maxGate && cutBar++, n.len))))), chance: '1', ratchet: String(n.ratchet || 1)}); }); });
    // one note per channel per step, except chords
    const seen = new Set(); rows = rows.filter(r => { const c = T.channels.find(x => x.channel === r.channel), k = r.channel + '|' + r.step + (c.poly === '1' ? '|' + r.pitch : ''); if (seen.has(k)){ held(M0.num, c.name, `${r.pitch || c.name} at step ${r.step + 1}`, 'the channel already plays a note on that step (two voices in one part)'); return false; } seen.add(k); return true; });
    const key = pDiv + '/' + steps + '#' + rows.map(r => [r.channel, r.step, r.pitch, r.velocity, r.semi, r.gate, r.chance, r.ratchet].join(':')).sort().join(',');
    if (!pats[key]){ pn++; const id = 'm' + M0.num.replace(/[^0-9a-z]/gi, ''), pid = T.patterns.some(p => p.pattern === id) ? id + '_' + pn : id;
      pats[key] = pid; T.patterns.push({pattern: pid, name: 'Bar ' + M0.num, steps: String(steps), color: COLORS[(pn - 1) % COLORS.length], div: String(pDiv)});
      rows.forEach(r => T.notes.push(Object.assign({pattern: pid}, r))); }
    if (M0.bpm != null){
      const mb = clampBpm(M0.bpm);
      if (mb !== Math.round(M0.bpm) && !clampedTempos.has(Math.round(M0.bpm))){ clampedTempos.add(Math.round(M0.bpm)); receipt.push({measure: M0.num, part: '', what: `a tempo of ${Math.round(M0.bpm)} bpm`, why: `Groovy plays 40 to 240 bpm, so it plays at ${mb}`}); }
      if (curBpm != null && mb !== curBpm) tempoChanges++;
      curBpm = mb;
    }
    const secBpm = curBpm != null && plays != null && curBpm !== plays ? String(curBpm) : '';
    const pid = pats[key], lastS = T.song[T.song.length - 1];
    if (lastS && lastS.pattern === pid && (lastS.bpm || '') === secBpm && +lastS.bars < 64) lastS.bars = String(+lastS.bars + 1);
    else T.song.push({order: String(T.song.length + 1), pattern: pid, bars: '1', label: T.song.length ? 'Bar ' + M0.num : String(title).slice(0, 30), bpm: secBpm});
  });
  if (T.song.length > 999) return {bad: ['the score is longer than Groovy\'s song can hold']};
  const fx = (u, p, v) => { const r = T.effects.find(e => e.unit === u && e.param === p); if (r) r.value = String(v); };
  if (bpm){ fx('transport', 'bpm', plays); if (plays !== Math.round(bpm) && !clampedTempos.has(Math.round(bpm))) receipt.push({measure: '', part: '', what: `a tempo of ${Math.round(bpm)} bpm`, why: `Groovy plays 40 to 240 bpm, so it plays at ${plays}`}); }
  if (tempoChanges) receipt.push({measure: '', part: '', what: `${tempoChanges} tempo change${tempoChanges === 1 ? '' : 's'}`, why: 'followed: each tempo change starts a song section at its own bpm'});
  if (tupletBars) receipt.push({measure: '', part: '', what: `${tupletBars} bar${tupletBars === 1 ? '' : 's'} on ${[...altDivs].join(', ')}`, why: 'followed: each pattern keeps its own step grid (div)'});
  fx('transport', 'swing', (opt && opt.swing) || 50); fx('groove', 'humanize', 0); fx('song', 'loop', 0); fx('song', 'from', 1); fx('song', 'to', 1);
  if (cutBar) receipt.push({measure: '', part: '', what: `${cutBar} notes longer than a bar`, why: 'a gate holds at most one bar of the pattern, so longer tied notes are cut there'});
  return {T, receipt, title, bpm: plays, written: bpm, measures: ms.length, played: order.length};
}

// ------------------------------------------------------------------ in, from a Standard MIDI File (type 0 or 1)
// Each track and MIDI channel with notes is a part; channel 10 is General MIDI drums, mapped to Groovy's drums by key.
// Bars come from the first time signature. A note within a third of a step of the grid is moved onto it (swing and
// humanize live in the effects rows, not the notes) and counted on the receipt; one further off is held.
const GM_KIT = {35: 'kick', 36: 'kick', 37: 'snare', 38: 'snare', 40: 'snare', 39: 'clap', 42: 'hat', 44: 'hat', 46: 'ohat', 69: 'shaker', 70: 'shaker', 82: 'shaker',
  41: 'tom_low', 43: 'tom_low', 45: 'tom_mid', 47: 'tom_mid', 48: 'tom_high', 50: 'tom_high', 49: 'crash', 52: 'crash', 55: 'crash', 57: 'crash', 51: 'ride', 53: 'ride', 59: 'ride',
  56: 'cowbell', 60: 'conga', 61: 'conga', 62: 'conga', 63: 'conga', 64: 'conga', 54: 'tambourine', 75: 'clap'};
// a drum Groovy's shipped channels don't have gets a channel of its own, sounding the sound row of the same name
// the neutral tone dials (Groovy's shipped defaults) for a channel made from a sound row alone
const TONE0 = kind => ({tune: '0', decay: '1', cutoff: kind === 'drum' ? '4800' : kind === 'bass' ? '1900' : '3000', resonance: '0.7', drive: '0',
  attack: kind === 'drum' ? '' : '0.005', release: kind === 'drum' ? '' : kind === 'chords' ? '1.4' : '0.6'});
const DRUM_SOUND = {kick: 'kick_round', snare: 'snare_soft', clap: 'clap_triple', hat: 'hat_closed', ohat: 'hat_open', shaker: 'shaker'};
// out: the General MIDI key of a drum sound. A sound's own id says what it is (a tom reuses the kick's synth voice but
// is still a tom); the voice is only the fallback for a sound this list doesn't know.
const GM_OUT = {kick_round: 36, kick_deep: 36, snare_soft: 38, snare_tight: 38, clap_triple: 39, hat_closed: 42, hat_open: 46, shaker: 70,
  tom_low: 41, tom_mid: 47, tom_high: 50, crash: 49, ride: 51, cowbell: 56, conga: 63, tambourine: 54};
const GM_VOICE = {kick: 36, snare: 38, clap: 39, hat: 42, ohat: 46, shake: 70};
const gmKey = (R, soundId) => { const s = R.sounds.find(x => x.sound === soundId) || {}; return GM_OUT[soundId] || GM_VOICE[s.voice] || 38; };
const DRUM_NAME = {kick: 'Kick', snare: 'Snare', clap: 'Clap', hat: 'Hat', ohat: 'Open hat', shaker: 'Shaker', tom_low: 'Low tom', tom_mid: 'Mid tom', tom_high: 'High tom', crash: 'Crash', ride: 'Ride', cowbell: 'Cowbell', conga: 'Conga', tambourine: 'Tambourine'};
function readMidi(buf, base, fname){
  const b = new Uint8Array(buf), receipt = [], held = (m, part, what, why) => receipt.push({measure: m, part, what, why});
  const str = (o, n) => String.fromCharCode(...b.subarray(o, o + n)), u32 = o => (b[o] << 24 | b[o + 1] << 16 | b[o + 2] << 8 | b[o + 3]) >>> 0, u16 = o => b[o] << 8 | b[o + 1];
  if (b.length < 14 || str(0, 4) !== 'MThd') return {bad: ['the file is not a Standard MIDI File (no MThd header)']};
  const fmt = u16(8), ntr = u16(10), div = u16(12);
  if (fmt === 2) return {bad: ['this is a type 2 MIDI file (separate songs); Groovy reads types 0 and 1']};
  if (div & 0x8000) return {bad: ['this MIDI file counts time in SMPTE frames, not beats; Groovy needs beats to find the grid']};
  const ctl = {bends: 0, cc: {}, touch: 0, progs: 0};
  let p = 8 + u32(4), bpm = null; const tsList = [], tempoList = []; const notes = [], names = {}, progs = {};
  for (let t = 0; t < ntr && p + 8 <= b.length; t++){
    if (str(p, 4) !== 'MTrk') return {bad: [`track ${t + 1} is damaged (no MTrk)`]};
    const end = p + 8 + u32(p + 4); let q = p + 8, tick = 0, run = 0; const open = {};
    const vlq = () => { let n = 0, c; do { c = b[q++]; n = n * 128 + (c & 127); } while (c & 128 && q < end); return n; };
    while (q < end){
      tick += vlq(); let st = b[q];
      if (st & 0x80) q++; else st = run;
      if (st === 0xFF){ const ty = b[q++], len = vlq(), d = b.subarray(q, q + len); q += len;
        if (ty === 0x51){ const v = 60e6 / (d[0] << 16 | d[1] << 8 | d[2]); tempoList.push({tick, bpm: v}); }
        else if (ty === 0x58){ tsList.push({tick, n: d[0], d: Math.pow(2, d[1])}); }
        else if (ty === 0x03 && !names[t]) names[t] = new TextDecoder().decode(d).trim();
        continue; }
      if (st === 0xF0 || st === 0xF7){ const n = vlq(); q += n; continue; }
      run = st; const hi = st & 0xF0, ch = st & 15;
      if (hi === 0xE0) ctl.bends++; else if (hi === 0xB0) ctl.cc[b[q]] = (ctl.cc[b[q]] || 0) + 1; else if (hi === 0xA0 || hi === 0xD0) ctl.touch++;
      if (hi === 0xC0 || hi === 0xD0){ if (hi === 0xC0) progs[t + '|' + ch] = b[q]; q += 1; continue; }
      const k = b[q], v = b[q + 1]; q += 2;
      if (hi === 0x90 && v > 0){ (open[ch + '|' + k] = open[ch + '|' + k] || []).push({tick, vel: v}); }
      else if (hi === 0x80 || hi === 0x90){ const o = (open[ch + '|' + k] || []).shift(); if (o) notes.push({track: t, ch, key: k, on: o.tick, off: tick, vel: o.vel}); }
    }
    p = end;
  }
  if (!notes.length) return {bad: ['the MIDI file has no notes']};
  tempoList.sort((a, b) => a.tick - b.tick);
  if (tempoList.length) bpm = tempoList[0].bpm;
  const q16 = div / 4, lastOn = Math.max(...notes.map(n => n.on));
  // bars from the time signatures, each where it falls: a bar is beats x 4 / beat-type quarter notes
  tsList.sort((a, b) => a.tick - b.tick); const bars = []; let meters = 0;
  for (let t = 0, k = 0, cur = {n: 4, d: 4}; t <= lastOn && bars.length < 5000;){
    while (k < tsList.length && tsList[k].tick <= t){ if (bars.length && (tsList[k].n !== cur.n || tsList[k].d !== cur.d)) meters++; cur = tsList[k++]; }
    const beatsQ = cur.n * 4 / cur.d, st = Math.max(1, Math.round(beatsQ * 4)); bars.push({start: t, end: t + beatsQ * div, beatsQ, steps: st, div: 4, bpm: null}); t += beatsQ * div; }
  // attach per-bar tempos from tempoList; mid-bar tempo changes apply on the next bar and are noted on the receipt
  if (tempoList.length){
    let ti = 0, curT = tempoList[0].bpm, pendingT = null;
    bars.forEach((b, bi) => {
      let atStart = null;
      while (ti < tempoList.length && tempoList[ti].tick <= b.start){ atStart = tempoList[ti++].bpm; }
      if (atStart != null){ b.bpm = atStart; curT = atStart; pendingT = null; }
      else if (pendingT != null){ b.bpm = pendingT; curT = pendingT; pendingT = null; }
      else if (bi === 0){ b.bpm = curT; }
      while (ti < tempoList.length && tempoList[ti].tick < b.end){
        const ev = tempoList[ti++];
        if (Math.abs(ev.bpm - curT) > .01){
          pendingT = ev.bpm; curT = ev.bpm;
          held(String(bi + 1), '', `tempo change to ${Math.round(ev.bpm)} bpm mid-bar`, 'a section has one tempo, so it starts on the next bar');
        }
      }
    });
  }
  if (meters) receipt.push({measure: '', part: '', what: `${meters} time signature changes`, why: 'followed: each bar is a pattern of its own length'});
  const barAt = tick => { let lo = 0, hi = bars.length - 1; while (lo < hi){ const mid = (lo + hi + 1) >> 1; if (bars[mid].start <= tick) lo = mid; else hi = mid - 1; } return lo; };
  const nbars = bars.length;
  const groups = {}; notes.forEach(n => { (groups[n.track + '|' + n.ch] = groups[n.track + '|' + n.ch] || []).push(n); });
  // repeats of one key spread evenly inside a step are one note with a ratchet (how Groovy's own export writes them)
  let ratchets = 0;
  for (const g in groups){ const L = groups[g].sort((x, y) => x.on - y.on), out = [], used = new Set();
    L.forEach((n, i) => { if (used.has(i)) return; const s0 = n.on / q16, r0 = Math.round(s0);
      if (Math.abs(s0 - r0) <= 1 / 3){ const same = []; for (let j = i + 1; j < L.length && L[j].on < (r0 + 1) * q16 - q16 / 8; j++) if (L[j].key === n.key && !used.has(j)) same.push(j);
        for (let c = Math.min(4, same.length + 1); c >= 2; c--){ const pick = same.slice(0, c - 1), okk = pick.every((j, k) => Math.abs(L[j].on / q16 - (s0 + (k + 1) / c)) < .11) && !L.some((x, j) => j > i && x.key === n.key && !pick.includes(j) && x.on / q16 > s0 && x.on / q16 < r0 + 1 - .05 && !same.slice(c - 1).includes(j));
          if (okk){ pick.forEach(j => used.add(j)); out.push(Object.assign({}, n, {ratchet: c, off: n.on + (n.off - n.on) * c})); ratchets++; return; } } }
      out.push(n); });
    groups[g] = out; }
  if (ratchets) receipt.push({measure: '', part: '', what: `${ratchets} ratchets`, why: 'even repeats of one key inside a step became one note with a ratchet'});
  // swing: when most notes on the off sixteenths come late by about the same amount, that is Groovy's swing dial
  let swing = null; { const off = [], all = []; let evenOff = 0;
    for (const g in groups) groups[g].forEach(n => { const b = bars[barAt(n.on)], s = (n.on - b.start) / q16, k0 = Math.floor(s + 1e-9), early = s - k0 > .55, k = early ? k0 + 1 : k0, f = s - k; // a note just before a step belongs to it
      if (k % 2 === 1){ all.push(f); if (f > .04 && f <= .5) off.push(f); } else if (Math.abs(f) > .15) evenOff++; });
    if (off.length >= 4 && off.length >= .6 * all.length && evenOff <= .1 * off.length){ // (late notes on the downbeats too would be triplets, not swing)
      const med = off.slice().sort((a, b) => a - b)[off.length >> 1], near = off.filter(f => Math.abs(f - med) <= .1).length;
      if (near >= .8 * off.length){ swing = {f: med, pct: Math.round(Math.min(75, 50 * (1 + med)))}; receipt.push({measure: '', part: '', what: `swing ${swing.pct}%`, why: `the off sixteenths came about ${Math.round(med * 100)}% of a step late, so that became the swing dial and the notes sit on the grid`}); } } }
  // per-bar step grid (div): pick straight sixteenths (4) whenever all notes fit, otherwise the coarsest tuplet/32nd grid
  const barNotesQ = Array.from({length: nbars}, () => []);
  for (const g in groups) groups[g].forEach(n => {
    let m = barAt(n.on), s16 = (n.on - bars[m].start) / q16; const k = Math.floor(s16 + 1e-9);
    if (swing && k % 2 === 1 && Math.abs(s16 - k - swing.f) <= .1) s16 = k;
    barNotesQ[m].push(s16 / 4);
  });
  bars.forEach((b, m) => {
    b.div = pickDiv(barNotesQ[m], b.beatsQ, 1 / 3, .12);
    b.steps = Math.max(1, Math.round(b.beatsQ * b.div));
  });
  let moved = 0, maxMs = 0;
  const P = Object.keys(groups).map((g, gi) => { const [t, ch] = g.split('|').map(Number), perc = ch === 9;
    const name = (names[t] && Object.keys(groups).filter(x => x.startsWith(t + '|')).length === 1 ? names[t] : (names[t] ? names[t] + ' ' : '') + (perc ? 'Drums' : 'Ch ' + (ch + 1))) || 'Track ' + (t + 1);
    const measures = bars.map((b, m) => ({i: m, num: String(m + 1), steps: b.steps, div: b.div, bpm: b.bpm, notes: []}));
    groups[g].forEach(n => { let m = barAt(n.on), pDiv = bars[m].div, qStep = div / pDiv, s = (n.on - bars[m].start) / qStep;
      if (pDiv === 4 && swing){ const k = Math.floor(s + 1e-9); if (k % 2 === 1 && Math.abs(s - k - swing.f) <= .1) s = k; } // swung: on the grid, the dial plays it late
      let r = Math.round(s); if (r >= bars[m].steps && m + 1 < nbars){ s -= bars[m].steps; m++; pDiv = bars[m].div; qStep = div / pDiv; r = 0; }
      const drum = perc ? GM_KIT[n.key] : null; if (perc && !drum){ held(String(m + 1), name, `drum key ${n.key}`, 'Groovy has no drum for it'); return; }
      if (Math.abs(s - r) > 1 / 3){ held(String(m + 1), name, perc ? drum : nameOf(n.key), 'it falls between two steps (finer than Groovy\'s grid)'); return; }
      if (Math.abs(s - r) > 1e-6){ moved++; maxMs = Math.max(maxMs, Math.abs(s - r) * 60000 / (bars[m].bpm || bpm || 120) / pDiv); }
      if (!measures[m]) return;
      measures[m].notes.push({step: r, midi: perc ? null : n.key, drum, len: Math.max(.1, (n.off - n.on) / qStep), vel: n.vel / 127, m: String(m + 1), ratchet: n.ratchet || 1}); });
    return {id: 'T' + g.replace('|', 'c'), name, measures, perc}; });
  const CCN = {1: 'mod wheel', 7: 'volume', 10: 'pan', 11: 'expression', 64: 'sustain pedal', 91: 'reverb send', 93: 'chorus send'};
  if (ctl.bends) receipt.push({measure: '', part: '', what: `${ctl.bends} pitch bends`, why: 'notes keep their written pitch; Groovy has no bend'});
  const ccs = Object.keys(ctl.cc); if (ccs.length) receipt.push({measure: '', part: '', what: ccs.map(c => `${ctl.cc[c]} ${CCN[c] || 'controller ' + c}`).join(', '), why: 'controller moves are automation, which Groovy rows don\'t carry yet'});
  if (ctl.touch) receipt.push({measure: '', part: '', what: `${ctl.touch} aftertouch`, why: 'pressure after the attack is not carried'});
  if (moved) receipt.push({measure: '', part: '', what: `${moved} notes moved onto the grid`, why: `they were up to ${Math.round(maxMs)} ms off a step (swing or a human feel); Groovy keeps that as its swing and humanize dials instead`});
  const ord = []; for (let i = 0; i < nbars; i++) ord.push(i);
  return build(P, ord, bpm, String(fname || 'MIDI file').replace(/\.(mid|midi)$/i, ''), receipt, base, {swing: swing ? swing.pct : 50});
}

// ------------------------------------------------------------------ out
// R: Groovy's rows; list: the song as [{pattern, bars}]; esc for XML text.
function write(R, list, title, receipt){
  const lost = {ratchet: 0, chance: 0, tune: 0};
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '\'': '&apos;'}[c]));
  const bpm = +(R.effects.find(e => e.unit === 'transport' && e.param === 'bpm') || {value: 120}).value;
  const chans = R.channels.slice().sort((a, b) => +a.order - +b.order).filter(c => R.notes.some(n => n.channel === c.channel));
  // where each General MIDI drum sits on a percussion staff
  const DISP = {36: ['F', 4], 38: ['C', 5], 39: ['D', 5], 42: ['G', 5], 46: ['A', 5], 70: ['E', 5], 41: ['A', 4], 47: ['D', 5], 50: ['E', 5], 49: ['A', 5], 51: ['F', 5], 56: ['B', 4], 63: ['E', 4], 54: ['B', 5]};
  const toneOf = c => +((R.tones || []).filter(t => t.channel === c.channel).sort((a, b) => +b.rev - +a.rev)[0] || {tune: 0}).tune || 0;
  // note-value tables per pattern div: [duration_in_steps, type, dot, actual, normal]
  const TYPES_BY_DIV = {
    4: [[16, 'whole', 0], [12, 'half', 1], [8, 'half', 0], [6, 'quarter', 1], [4, 'quarter', 0], [3, 'eighth', 1], [2, 'eighth', 0], [1, '16th', 0]],
    3: [[12, 'whole', 0], [9, 'half', 1], [6, 'half', 0], [3, 'quarter', 0], [2, 'quarter', 0, 3, 2], [1, 'eighth', 0, 3, 2]],
    5: [[20, 'whole', 0], [15, 'half', 1], [10, 'half', 0], [5, 'quarter', 0], [2, 'eighth', 0, 5, 4], [1, '16th', 0, 5, 4]],
    6: [[24, 'whole', 0], [18, 'half', 1], [12, 'half', 0], [9, 'quarter', 1], [6, 'quarter', 0], [3, 'eighth', 0], [2, 'eighth', 0, 3, 2], [1, '16th', 0, 3, 2]],
    8: [[32, 'whole', 0], [24, 'half', 1], [16, 'half', 0], [12, 'quarter', 1], [8, 'quarter', 0], [6, 'eighth', 1], [4, 'eighth', 0], [3, '16th', 1], [2, '16th', 0], [1, '32nd', 0]],
    12: [[48, 'whole', 0], [36, 'half', 1], [24, 'half', 0], [18, 'quarter', 1], [12, 'quarter', 0], [9, 'eighth', 1], [6, 'eighth', 0], [4, 'eighth', 0, 3, 2], [3, '16th', 0], [2, '16th', 0, 3, 2], [1, '32nd', 0, 3, 2]],
  };
  const bars = []; list.forEach(s => { const sb = s.bpm !== '' && s.bpm != null && !isNaN(+s.bpm) ? +s.bpm : bpm; for (let b = 0; b < +s.bars; b++) bars.push({pid: s.pattern, bpm: sb}); });
  let out = `<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">\n<score-partwise version="4.0">\n  <work><work-title>${esc(title || 'Groovy song')}</work-title></work>\n  <identification><encoding><software>Groovy (DERPYBase)</software></encoding></identification>\n  <part-list>\n`;
  const gmOf = c => gmKey(R, c.sound);
  chans.forEach((c, i) => { out += c.kind === 'drum'
    ? `    <score-part id="P${i + 1}"><part-name>${esc(c.name)}</part-name><score-instrument id="P${i + 1}-I1"><instrument-name>${esc(c.name)}</instrument-name></score-instrument><midi-instrument id="P${i + 1}-I1"><midi-channel>10</midi-channel><midi-unpitched>${gmOf(c) + 1}</midi-unpitched></midi-instrument></score-part>\n`
    : `    <score-part id="P${i + 1}"><part-name>${esc(c.name)}</part-name></score-part>\n`; });
  out += '  </part-list>\n';
  // a run of steps written as tied note values that fit the pattern's div
  const pieces = (n, d) => { const T = TYPES_BY_DIV[d] || TYPES_BY_DIV[4], o = []; while (n > 0){ const t = T.find(x => x[0] <= n) || T[T.length - 1]; o.push(t); n -= t[0]; } return o; };
  const tmXML = t => t[3] ? `<time-modification><actual-notes>${t[3]}</actual-notes><normal-notes>${t[4]}</normal-notes></time-modification>` : '';
  const noteXML = (c, pitch, t, chord, tieS, tieE, vel) => { let body = ''; const insRef = c.kind === 'drum' ? `<instrument id="P${chans.indexOf(c) + 1}-I1"/>` : '';
    if (c.kind === 'drum'){ const d = DISP[gmOf(c)] || ['C', 5]; body = `<unpitched><display-step>${d[0]}</display-step><display-octave>${d[1]}</display-octave></unpitched>`; }
    else { const m = /^([A-G])(#|b)?(-?\d)$/.exec(pitch || c.root || 'C4') || /^([A-G])(#|b)?(-?\d)$/.exec('C4'); body = `<pitch><step>${m[1]}</step>${m[2] ? `<alter>${m[2] === '#' ? 1 : -1}</alter>` : ''}<octave>${m[3]}</octave></pitch>`; }
    return `<note${vel != null ? ` dynamics="${Math.round(vel / .9 * 100)}"` : ''}>${chord ? '<chord/>' : ''}${body}<duration>${t[0]}</duration>${tieE ? '<tie type="stop"/>' : ''}${tieS ? '<tie type="start"/>' : ''}${insRef}<voice>1</voice><type>${t[1]}</type>${t[2] ? '<dot/>' : ''}${tmXML(t)}${tieS || tieE ? `<notations>${tieE ? '<tied type="stop"/>' : ''}${tieS ? '<tied type="start"/>' : ''}</notations>` : ''}</note>`; };
  const rest = (len, d) => pieces(len, d).map(t => `<note><rest/><duration>${t[0]}</duration><voice>1</voice><type>${t[1]}</type>${t[2] ? '<dot/>' : ''}${tmXML(t)}</note>`).join('');
  chans.forEach((c, ci) => {
    out += `  <part id="P${ci + 1}">\n`; let lastSteps = 0, lastDiv = 0, lastBpm = null;
    bars.forEach((bar, bi) => {
      const pid = bar.pid, P = R.patterns.find(p => p.pattern === pid), n = +P.steps, d = +P.div || 4; let m = `    <measure number="${bi + 1}">`;
      if (n !== lastSteps || d !== lastDiv){ const beats = n % d === 0 ? n / d : n * 2 / d, btype = n % d === 0 ? 4 : 8;
        m += `<attributes><divisions>${d}</divisions>${bi === 0 ? '<key><fifths>0</fifths></key>' : ''}<time><beats>${beats}</beats><beat-type>${btype}</beat-type></time>${bi === 0 ? (c.kind === 'drum' ? '<clef><sign>percussion</sign></clef>' : +((/(-?\d)$/.exec(c.root || 'C4') || [0, 4])[1]) < 3 ? '<clef><sign>F</sign><line>4</line></clef>' : '<clef><sign>G</sign><line>2</line></clef>') : ''}</attributes>`; lastSteps = n; lastDiv = d; }
      if (ci === 0 && (bi === 0 || Math.abs(bar.bpm - lastBpm) > .01)){ m += `<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>${Math.round(bar.bpm)}</per-minute></metronome></direction-type><sound tempo="${Math.round(bar.bpm)}"/></direction>`; lastBpm = bar.bpm; }
      const ns = R.notes.filter(x => x.pattern === pid && x.channel === c.channel), on = [...new Set(ns.map(x => +x.step))].sort((a, b) => a - b);
      let at = 0;
      on.forEach((s, k) => { if (s > at) m += rest(s - at, d); const here = ns.filter(x => +x.step === s), next = k + 1 < on.length ? on[k + 1] : n;
        const len = Math.max(1, Math.min(next - s, Math.round(Math.min(...here.map(x => +x.gate || 1))) || 1));
        const ps = pieces(len, d); let first = true;
        // the pitch that plays: the written pitch, the step's semitones and the channel's whole-semitone tune
        const tune = toneOf(c), eff = x => { const by = (+x.semi || 0) + Math.round(tune), w = midiOf(x.pitch) != null ? x.pitch : (c.root || 'C4');
          return by ? nameOf(Math.max(0, Math.min(127, (midiOf(w) != null ? midiOf(w) : 60) + by))) : w; };   // unchanged pitches keep their spelling
        here.forEach(x => { if ((+x.ratchet || 1) > 1) lost.ratchet++; if (x.chance !== undefined && x.chance !== '' && +x.chance < 1) lost.chance++; });
        if (c.kind !== 'drum' && tune !== Math.round(tune)) lost.tune++;
        ps.forEach((t, pi) => { here.forEach((x, hi) => { m += noteXML(c, c.kind === 'drum' ? null : eff(x), t, hi > 0, pi < ps.length - 1, pi > 0, first ? +x.velocity : null); }); first = false; });
        at = s + len; });
      if (at < n) m += rest(n - at, d);
      out += m + '</measure>\n';
    });
    out += '  </part>\n';
  });
  if (receipt){
    if (lost.ratchet) receipt.push({measure: '', part: '', what: `${lost.ratchet} ratcheted steps`, why: 'written as one attack each: this MusicXML is on a sixteenth grid, so 2 to 4 hits inside one step don\'t fit'});
    if (lost.chance) receipt.push({measure: '', part: '', what: `${lost.chance} notes with a chance below 100%`, why: 'written as always playing; sheet music has no chance'});
    if (lost.tune) receipt.push({measure: '', part: '', what: 'a channel tuned between semitones', why: 'written at the nearest semitone'});
  }
  return out + '</score-partwise>\n';
}

window.GROOVY_MXL = {read, readMidi, write, unzipScore, midiOf, gmKey};
})();
