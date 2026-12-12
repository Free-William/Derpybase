// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy inside a BI tool: the host's rows become Groovy's notes table, and everything the host doesn't send (sounds,
// channels, mixer, effects) comes from Groovy's own shipped rows. A note row the toy can't play is refused in words,
// never guessed: an unknown channel, a step outside its pattern, a pitch outside the channel's range. What the host did
// to the numbers (summed duplicates, 0-127 velocities) is said in a note, not hidden.
//
// fromHost(rows, roles, shipped) -> {tables, notes: [sentences], refused: [sentences], dropped: n}
//   rows    plain objects, one per host row (column name -> native value)
//   roles   {pattern?, channel, step, pitch?, velocity?} -> the column holding each; extras? -> a list of columns,
//           each read by its name as one of a step's dials: semi, gate, chance, ratchet
//   shipped Groovy's seven tables (GROOVY_ROWS)
(function (root) {
  'use strict';
  const STEPS = [8, 12, 16, 24, 32];
  const NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'], SEMI = {C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11};
  // a step's dials besides velocity, with Groovy's own ranges (modules/groovy/build.py STEPDIALS): [low, high, whole]
  const DIALS = {semi: [-12, 12, true], gate: [0.1, 16, false], chance: [0, 1, false], ratchet: [1, 4, true]};
  const PALETTE = ['#4b3fd1', '#b8401f', '#2e7a3c', '#93378a', '#22689e', '#9a5a00'];
  function midi(n) { const m = /^([A-G])(#|b)?(-?\d)$/.exec(String(n || '').trim()); return m ? 12 * (+m[3] + 1) + SEMI[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) : null; }
  // a pitch may arrive as a note name (A3) or a MIDI number (57): both are the same note
  function pitchName(v) {
    if (v == null || v === '') return '';
    if (typeof v === 'number' || /^\d+(\.0+)?$/.test(String(v).trim())) { const m = Math.round(+v); return NAMES[m % 12] + (Math.floor(m / 12) - 1); }
    return String(v).trim();
  }
  const clone = o => JSON.parse(JSON.stringify(o));
  // a host value as a number: null, blank, whitespace and booleans are not numbers (+null and +'' would be 0)
  const blank = v => v == null || (typeof v === 'string' && !v.trim());
  const num = v => (blank(v) || typeof v === 'boolean') ? NaN : Number(typeof v === 'string' ? v.trim() : v);
  const fmt = n => n.toLocaleString('en-US');

  // optional: how this host names the optional fields, for the empty-state line (Tableau puts Pattern and Pitch in Details)
  function fromHost(rows, roles, shipped, optional) {
    const T = clone(shipped), notes = [], refused = [];
    if (!roles || !roles.channel || !roles.step) {
      return {tables: null, notes, refused: ['Groovy needs at least a Channel and a Step field. Add them to the visual (' + (optional || 'Pattern, Pitch and Velocity are optional') + ').'], dropped: rows.length};
    }
    const ch = {}; T.channels.forEach(c => { ch[c.channel] = c; ch[String(c.name).toLowerCase()] = c; });
    const shippedPat = {}; T.patterns.forEach(p => { shippedPat[p.pattern] = p; });
    const val = (r, k) => roles[k] ? r[roles[k]] : undefined;
    // extras: a column counts as a dial when its name (without an aggregation like AVG(...) or "Sum of") is the dial's
    const dialCol = {};
    (roles.extras || []).forEach(c => { const b = String(c).replace(/^[A-Z]+\((.*)\)$/, '$1').replace(/^(?:(?:sum|average|minimum|maximum|min|max|median|count(?: \(distinct\))?|standard deviation|variance) of |(?:first|last|earliest|latest) )/i, '').trim().toLowerCase(); if (DIALS[b] && !dialCol[b]) dialCol[b] = c; });
    const unknownExtras = (roles.extras || []).filter(c => !Object.values(dialCol).includes(c));
    if (unknownExtras.length) notes.push(`Extras that aren't a step dial were left out: ${unknownExtras.join(', ')}. Groovy's dials are semi, gate, chance and ratchet.`);

    // velocity: the host may send 0-1, 0-127 (MIDI) or a sum of duplicates; say which, and scale once for the whole set
    // MIDI only when every velocity is a whole number up to 127: one stray 1.5 in a 0-1 song must not mute the rest
    const vels = roles.velocity ? rows.map(r => num(val(r, 'velocity'))).filter(v => isFinite(v)) : [];
    const vmax = vels.length ? Math.max(...vels) : 1;
    const scale = vmax > 1 && vmax <= 127 && vels.every(v => Number.isInteger(v)) ? 127 : 1;
    if (scale === 127) notes.push('Velocity looked like 0 to 127 (MIDI), so it was divided by 127.');
    else if (vmax > 1 && vmax <= 127) notes.push(`Some velocities were above 1 (up to ${fmt(vmax)}); those play at full volume. Groovy's velocity runs from 0 to 1.`);
    if (vmax > 127) notes.push(`Velocity went up to ${fmt(vmax)}, which looks like summed duplicates; values over 1 play at full volume. Set Velocity to Average (or Don't summarize) in the host.`);

    const used = new Map(), out = [], seen = new Set();
    let dropped = 0, drumPitch = 0;
    rows.forEach((r, i) => {
      const w = `Row ${i + 1}`;
      const pat = String(val(r, 'pattern') == null || val(r, 'pattern') === '' ? 'host' : val(r, 'pattern'));
      const cRaw = String(val(r, 'channel') == null ? '' : val(r, 'channel')).trim(), c = ch[cRaw] || ch[cRaw.toLowerCase()];
      const step = num(val(r, 'step'));
      if (!c) { dropped++; refused.push(`${w}: channel "${cRaw}" isn't one of Groovy's (${T.channels.map(x => x.channel).join(', ')}).`); return; }
      if (!Number.isInteger(step) || step < 0) { dropped++; refused.push(`${w}: step "${blank(val(r, 'step')) ? 'blank' : val(r, 'step')}" is not a whole number from 0.`); return; }
      const vr = val(r, 'velocity'); let v = blank(vr) ? 0.8 : num(vr) / scale;   // a blank velocity plays at the default
      if (!isFinite(v) || v <= 0) { dropped++; refused.push(`${w}: velocity "${val(r, 'velocity')}" is not above 0.`); return; }
      if (v > 1) v = 1;
      let pitch = '';
      if (c.kind === 'drum' && !blank(val(r, 'pitch'))) drumPitch++;
      if (c.kind !== 'drum') {
        pitch = pitchName(val(r, 'pitch')) || c.root;
        const m = midi(pitch);
        if (m == null || m < midi(c.low) || m > midi(c.high)) { dropped++; refused.push(`${w}: pitch "${pitch}" is outside ${c.channel}'s range (${c.low} to ${c.high}).`); return; }
      }
      const key = [pat, c.channel, step, c.poly === '1' ? pitch : ''].join('|');
      if (seen.has(key)) { dropped++; refused.push(`${w}: ${c.channel} already has a note at step ${step} in ${pat}; the first one plays.`); return; }
      seen.add(key);
      used.set(pat, Math.max(used.get(pat) || 0, step + 1));
      const note = {pattern: pat, channel: c.channel, step: String(step), pitch, velocity: String(Math.round(v * 1000) / 1000)};
      for (const k in dialCol) {
        const x = r[dialCol[k]];
        if (blank(x)) continue;
        const [lo, hi, whole] = DIALS[k], nx = num(x);
        if (!isFinite(nx) || nx < lo || nx > hi || (whole && !Number.isInteger(nx))) { refused.push(`${w}: ${k} "${x}" must be ${whole ? 'a whole number ' : ''}from ${lo} to ${hi}; the note plays without it.`); continue; }
        note[k] = String(nx);
      }
      out.push(note);
    });

    // patterns: a shipped pattern keeps its length and colour; a pattern only the host knows gets the shortest length
    // that holds its last step
    const pats = [];
    [...used.keys()].forEach((p, i) => {
      const need = used.get(p), s = shippedPat[p];
      if (s && +s.steps >= need) { pats.push(s); return; }
      const steps = STEPS.find(n => n >= need);
      if (!steps) { refused.push(`Pattern ${p}: step ${need - 1} is past Groovy's longest pattern (32 steps); its notes after step 31 were left out.`); }
      pats.push({pattern: p, name: s ? s.name : p, steps: String(steps || 32), color: s ? s.color : PALETTE[i % PALETTE.length]});
    });
    // in Groovy's own order (shipped patterns first, as shipped; then the host's own by name), not the host's row order:
    // the toy rests on the first one, which should be the song's opening and not whatever row the host sorted first
    // (Power BI sorted groove first, BEAST-Claude 557)
    const rank = p => { const k = T.patterns.findIndex(x => x.pattern === p.pattern); return k < 0 ? Infinity : k; };
    pats.sort((a, b) => rank(a) - rank(b) || String(a.pattern).localeCompare(String(b.pattern), 'en', {numeric: true}));
    const keep = out.filter(n => +n.step < +pats.find(p => p.pattern === n.pattern).steps);
    dropped += out.length - keep.length;
    T.patterns = pats; T.notes = keep;
    if (drumPitch) notes.push(`${fmt(drumPitch)} drum note${drumPitch === 1 ? '' : 's'} had a pitch; drums have none, so it was ignored.`);
    // the song: the shipped order where the host's patterns are the shipped ones, otherwise each pattern once, in
    // natural name order (so the same rows in another order make the same song)
    const inSong = T.song.filter(s => used.has(s.pattern));
    T.song = inSong.length && [...used.keys()].every(p => inSong.some(s => s.pattern === p))
      ? inSong.map((s, i) => Object.assign({}, s, {order: String(i + 1)}))
      : pats.slice().sort((a, b) => String(a.pattern).localeCompare(String(b.pattern), 'en', {numeric: true})).map((p, i) => ({order: String(i + 1), pattern: p.pattern, bars: '1', label: p.name}));
    if (!keep.length && !refused.length) refused.push('No rows arrived. Add Channel and Step (and the rows to play) to the visual.');
    if (refused.length > 6) { const n = refused.length - 5; refused.splice(5, refused.length, `…and ${n} more like these.`); }
    return {tables: keep.length ? T : null, notes, refused, dropped};
  }

  const api = {fromHost, pitchName, midi, STEPS, DIALS};
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.GroovyRows = api;
})(typeof window !== 'undefined' ? window : globalThis);
