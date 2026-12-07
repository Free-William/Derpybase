// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Host rows -> Groovy tables (core/groovy_rows.js), no browser: the shipped song sent through a host comes back as the
// same song, and every row the toy can't play is refused in words instead of guessed. `node test_groovy_rows.js`
'use strict';
const fs = require('fs'), path = require('path');
const R = require('./core/groovy_rows.js');
const DIR = path.join(__dirname, '..', 'groovy', 'rows');
function csv(file) {
  const lines = fs.readFileSync(path.join(DIR, file), 'utf8').trim().split(/\r?\n/), split = l => {
    const out = []; let cur = '', q = false;
    for (const ch of l) { if (ch === '"') q = !q; else if (ch === ',' && !q) { out.push(cur); cur = ''; } else cur += ch; }
    out.push(cur); return out;
  };
  const head = split(lines[0]);
  return lines.slice(1).map(l => { const v = split(l), o = {}; head.forEach((h, i) => { o[h] = v[i] === undefined ? '' : v[i]; }); return o; });
}
const SHIPPED = {}; ['sounds', 'channels', 'mixer', 'effects', 'patterns', 'notes', 'song'].forEach(t => { SHIPPED[t] = csv(t + '.csv'); });
let pass = 0, fail = 0;
const check = (name, ok) => { if (ok) pass++; else { fail++; console.log('FAIL ' + name); } };
const ROLES = {pattern: 'Pattern', channel: 'Channel', step: 'Step', pitch: 'Pitch', velocity: 'Velocity', extras: ['semi', 'AVG(gate)', 'chance', 'Sum of ratchet']};
// what a host hands over: renamed columns, numbers as numbers, blanks as null
const hostRows = SHIPPED.notes.map(n => ({Pattern: n.pattern, Channel: n.channel, Step: +n.step, Pitch: n.pitch || null, Velocity: +n.velocity, semi: +n.semi, 'AVG(gate)': +n.gate, chance: +n.chance, 'Sum of ratchet': +n.ratchet}));
const key = n => [n.pattern, n.channel, n.step, n.pitch, (+n.velocity).toFixed(3), +n.semi, +n.gate, +n.chance, +n.ratchet].join('|');

let r = R.fromHost(hostRows, ROLES, SHIPPED);
check('shipped notes round-trip: no refusals', r.refused.length === 0 && r.dropped === 0);
check('shipped notes round-trip: same notes, every step dial included (semi, gate, chance, ratchet)', JSON.stringify(r.tables.notes.map(key).sort()) === JSON.stringify(SHIPPED.notes.map(key).sort()));
check('shipped notes round-trip: same song', JSON.stringify(r.tables.song.map(s => [s.pattern, s.bars])) === JSON.stringify(SHIPPED.song.map(s => [s.pattern, s.bars])));
// a host that sorts its rows another way (Power BI put groove's rows first): the toy still rests on the song's opening
const sorted = hostRows.slice().sort((x, y) => (x.Pattern === 'groove' ? -1 : 0) - (y.Pattern === 'groove' ? -1 : 0) || String(x.Channel).localeCompare(String(y.Channel)));
check('patterns come in Groovy\'s order, whatever order the host sorts its rows', JSON.stringify(R.fromHost(sorted, ROLES, SHIPPED).tables.patterns.map(p => p.pattern)) === JSON.stringify(SHIPPED.patterns.map(p => p.pattern)));
check('shipped notes round-trip: shipped patterns keep length and colour', r.tables.patterns.every(p => { const s = SHIPPED.patterns.find(x => x.pattern === p.pattern); return s && s.steps === p.steps && s.color === p.color; }));
check('sounds, channels, mixer and effects come from the shipped rows', ['sounds', 'channels', 'mixer', 'effects'].every(t => JSON.stringify(r.tables[t]) === JSON.stringify(SHIPPED[t])));

r = R.fromHost(hostRows.map(h => Object.assign({}, h, {Velocity: Math.round(h.Velocity * 127)})), ROLES, SHIPPED);
check('0-127 velocities are scaled and said', /127/.test(r.notes.join(' ')) && r.tables.notes.every(n => +n.velocity > 0 && +n.velocity <= 1));
r = R.fromHost([{Channel: 'kick', Step: 0, Velocity: 900}], ROLES, SHIPPED);
check('summed velocities are said and capped at 1', /summed/.test(r.notes.join(' ')) && r.tables.notes[0].velocity === '1');

r = R.fromHost([{Channel: 'tuba', Step: 0}], ROLES, SHIPPED);
check('an unknown channel is refused in words, naming the real ones', r.tables === null && /tuba/.test(r.refused[0]) && /kick/.test(r.refused[0]));
r = R.fromHost([{Channel: 'bass', Step: 2, Pitch: 'C7'}], ROLES, SHIPPED);
check('a pitch outside the channel range is refused', r.tables === null && /outside bass/.test(r.refused[0]));
r = R.fromHost([{Channel: 'bass', Step: 2, Pitch: 45}], ROLES, SHIPPED);
check('a MIDI number pitch is read as its note (45 = A2)', r.tables.notes[0].pitch === 'A2');
r = R.fromHost([{Channel: 'kick', Step: 1.5}], ROLES, SHIPPED);
check('a fractional step is refused', r.tables === null && /whole number/.test(r.refused[0]));
r = R.fromHost([{Channel: 'Kick', Step: 0}, {Channel: 'kick', Step: 0}], ROLES, SHIPPED);
check('a channel by display name works, and a second note on the same step is refused', r.tables.notes.length === 1 && /already has a note/.test(r.refused[0]));
r = R.fromHost([{Channel: 'kick', Step: 0}, {Channel: 'snare', Step: 20}], {channel: 'Channel', step: 'Step'}, SHIPPED);
check('no Pattern field: one "host" pattern, long enough for its last step (24)', r.tables.patterns.length === 1 && r.tables.patterns[0].steps === '24' && r.tables.song.length === 1);
check('no Velocity field: notes play at 0.8', r.tables.notes.every(n => n.velocity === '0.8'));
r = R.fromHost([{Channel: 'kick', Step: 40}], {channel: 'Channel', step: 'Step'}, SHIPPED);
check('a step past 32 is refused, not wrapped', r.tables === null && /32 steps/.test(r.refused.join(' ')));
r = R.fromHost([{Channel: 'kick', Step: 20, Pattern: 'intro'}], ROLES, SHIPPED);
check('a shipped pattern too short for the host grows to fit', r.tables.patterns[0].steps === '24');
r = R.fromHost([{Channel: 'kick', Step: 0, semi: 30, chance: 0.5}], {channel: 'Channel', step: 'Step', extras: ['semi', 'chance', 'Region']}, SHIPPED);
check('a dial out of range is refused in words, the note still plays without it', r.tables.notes.length === 1 && !('semi' in r.tables.notes[0]) && r.tables.notes[0].chance === '0.5' && /semi "30"/.test(r.refused.join(' ')));
check('an extra that is not a dial is named as left out', /Region/.test(r.notes.join(' ')));
r = R.fromHost([null, '', ' ', true].map(v => ({Channel: 'kick', Step: v})), {channel: 'Channel', step: 'Step'}, SHIPPED);
check('a blank, whitespace or true step is refused, never played at step 0', r.tables === null && r.refused.length === 4);
r = R.fromHost([{Channel: 'kick', Step: 0, Velocity: 0.8}, {Channel: 'kick', Step: 1, Velocity: 1.5}], ROLES, SHIPPED);
check('one velocity a little over 1 is capped and said, not read as MIDI (the rest stay loud)', r.tables.notes[0].velocity === '0.8' && r.tables.notes[1].velocity === '1' && /above 1/.test(r.notes.join(' ')));
r = R.fromHost([{Channel: 'kick', Step: 0, Pitch: 'C3'}], ROLES, SHIPPED);
check('a drum note with a pitch plays, and the ignored pitch is said', r.tables.notes[0].pitch === '' && /drum note/.test(r.notes.join(' ')));
r = R.fromHost([{Channel: 'kick', Step: 0, Pattern: 'b2'}, {Channel: 'kick', Step: 0, Pattern: 'b10'}, {Channel: 'kick', Step: 0, Pattern: 'a'}], ROLES, SHIPPED);
check("patterns only the host knows make a song in natural name order, with Groovy's bars column", r.tables.song.map(x => x.pattern).join() === 'a,b2,b10' && r.tables.song.every(x => x.bars === '1'));
r = R.fromHost([{x: 1}], {channel: 'Channel'}, SHIPPED);
check('missing Step role: says which fields to add', r.tables === null && /Channel and a Step/.test(r.refused[0]));
r = R.fromHost(Array.from({length: 9}, (_, i) => ({Channel: 'nope', Step: i})), ROLES, SHIPPED);
check('many refusals are summarised, not listed forever', r.refused.length === 6 && /4 more/.test(r.refused[5]));

// One contract for a step's dials: the host adapter's ranges are Groovy's own (modules/groovy/build.py STEPDIALS). They
// drifted once (Groovy's gate went to 16 and the adapter kept 4), so a long note lost its gate in Tableau and Power BI.
{
  const py = fs.readFileSync(path.join(__dirname, '..', 'groovy', 'build.py'), 'utf8'), m = /STEPDIALS = \{([^}]*)\}/.exec(py), groovy = {};
  for (const d of (m ? m[1] : '').matchAll(/'(\w+)': \(([-\d.]+), ([-\d.]+), (True|False)\)/g)) groovy[d[1]] = [+d[2], +d[3], d[4] === 'True'];
  check("the adapter's step dials are Groovy's own (names, ranges, whole numbers)", Object.keys(groovy).length === 4 && JSON.stringify(R.DIALS) === JSON.stringify(groovy));
  for (const g of [8, 16]) {
    const x = R.fromHost([{Channel: 'lead', Step: 0, Pitch: 'C4', Velocity: .8, gate: g}], {channel: 'Channel', step: 'Step', pitch: 'Pitch', velocity: 'Velocity', extras: ['gate']}, SHIPPED);
    check(`a gate of ${g} (a long note Groovy plays) passes through the adapter whole`, x.refused.length === 0 && x.tables.notes[0] && x.tables.notes[0].gate === String(g));
  }
  const over = R.fromHost([{Channel: 'lead', Step: 0, Pitch: 'C4', Velocity: .8, gate: 17}], {channel: 'Channel', step: 'Step', pitch: 'Pitch', velocity: 'Velocity', extras: ['gate']}, SHIPPED);
  check('a gate past a whole bar (17) is still not passed as if it played', !(over.tables && over.tables.notes[0] && over.tables.notes[0].gate === '17'));
}

console.log(`${pass}/${pass + fail} groovy row checks passed`);
process.exit(fail ? 1 : 0);
