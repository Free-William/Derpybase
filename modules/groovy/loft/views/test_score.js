// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, opening a score, checked in a real browser on the built page. A small two-part MusicXML score written here
// becomes the song in one edit: a track, a strip and a route per part, a clip wherever a part plays, the rules still
// hold, a bar renders to sound, and one Undo brings the old song back. A file that is not a score is refused in words.
// Run: node modules/groovy/loft/views/test_score.js
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
let pass = 0, fail = 0; const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };
const note = (step, oct, type, dur) => `<note><pitch><step>${step}</step><octave>${oct}</octave></pitch><duration>${dur}</duration><type>${type}</type></note>`;
const part = (id, bars) => `<part id="${id}">` + bars.map((b, i) => `<measure number="${i + 1}">${i ? '' : '<attributes><divisions>4</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>'}${b}</measure>`).join('') + '</part>';
const XML = `<?xml version="1.0"?><score-partwise version="4.0"><work><work-title>Two lines</work-title></work><part-list><score-part id="P1"><part-name>Upper</part-name></score-part><score-part id="P2"><part-name>Lower</part-name></score-part></part-list>`
  + part('P1', [note('C', 5, 'quarter', 4) + note('D', 5, 'quarter', 4) + note('E', 5, 'half', 8), note('G', 5, 'whole', 16), note('E', 5, 'half', 8) + note('C', 5, 'half', 8)])
  + part('P2', [note('C', 3, 'whole', 16), note('G', 2, 'whole', 16), note('C', 3, 'whole', 16)]) + '</score-partwise>';
(async () => { const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1280, height: 800}}); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.join(__dirname, '..', 'loft.html')); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]'));
  const open = (text, name) => p.evaluate(async o => { const r = await LOFT.score.open(new File([o.text], o.name)); return {ok: r.ok, why: r.why, title: r.title, parts: r.parts, bars: r.bars, notes: r.notes}; }, {text, name});
  const before = await p.evaluate(() => ({clips: LOFT.R.clips.length, head: LOFT.history.head, tracks: LOFT.R.tracks.length}));
  ok(await p.evaluate(() => !!document.querySelector('#lf-browser .br-open')), 'the Browser has an Open a score button');
  const bad = await open('this is not a score', 'notes.xml'); ok(!bad.ok && bad.why && bad.why.length && await p.evaluate(n => LOFT.R.clips.length === n, before.clips), 'a file that is not a score is refused in words and nothing changes', bad);
  const r = await open(XML, 'two-lines.musicxml'); ok(r.ok && r.parts === 2 && r.bars === 3 && r.notes === 9 && r.title === 'Two lines', 'a two-part score opens: 2 parts, 3 bars, 9 notes, its title kept', r);
  const s = await p.evaluate(() => ({tracks: LOFT.R.tracks.map(t => t.track), strips: LOFT.R.strips.map(x => x.kind).sort().join(), mains: LOFT.R.routes.filter(x => x.kind === 'main').length, clips: LOFT.R.clips.length, inst: LOFT.R.instruments.length + LOFT.R.inserts.length + LOFT.R.automation.length, bars: LOFT.find('params', {owner: 'song', param: 'bars'}).value, loop: LOFT.find('params', {owner: 'song', param: 'loop'}).value, problems: LOFT.problems(LOFT.R), label: LOFT.history.groups[LOFT.history.head - 1].label, head: LOFT.history.head}));
  ok(s.tracks.length === 2 && s.strips === 'channel,channel,master' && s.mains === 2, 'each part gets a track, a strip and a route to the master', s);
  ok(s.clips === 6 && s.inst === 0, 'a clip wherever a part plays a bar, and the old song\'s instruments, effects and automation are gone', s);
  ok(s.bars === '3' && s.loop === '0', 'the song is as long as the score and does not loop', s);
  ok(s.problems.length === 0, 'the studio\'s rules still hold', s.problems.slice(0, 3));
  ok(s.head === before.head + 1 && s.label === 'Opened Two lines', 'it is one edit, named for the score', s);
  const peak = await p.evaluate(async () => { const buf = await LOFT.render({fromBar: 1, toBar: 1, tail: 0}), d = buf.getChannelData(0); let pk = 0; for (let i = 0; i < d.length; i += 5) pk = Math.max(pk, Math.abs(d[i])); return pk; });
  ok(peak > 0.01, 'its first bar renders to sound', peak);
  await p.evaluate(() => LOFT.undo()); ok(await p.evaluate(o => LOFT.R.clips.length === o.clips && LOFT.R.tracks.length === o.tracks, before), 'one Undo brings the old song back');
  // tuplets + tempo changes: patterns keep div, tempo changes become song|bpm automation rows
  const ttXml = `<?xml version="1.0"?><score-partwise version="4.0"><work><work-title>Triplet Tempo</work-title></work><part-list><score-part id="P1"><part-name>Lead</part-name></score-part></part-list><part id="P1">`
    + `<measure number="1"><attributes><divisions>3</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes><direction><sound tempo="90"/></direction>${note('C', 4, 'eighth', 1)}${note('E', 4, 'eighth', 1)}${note('G', 4, 'eighth', 1)}${note('C', 5, 'half', 9)}</measure>`
    + `<measure number="2"><attributes><divisions>4</divisions></attributes><direction><sound tempo="150"/></direction>${note('D', 4, 'whole', 16)}</measure></part></score-partwise>`;
  const rTT = await open(ttXml, 'tt.musicxml');
  const sTT = await p.evaluate(() => ({steps: LOFT.R.patterns.map(x => x.steps).join(), auto: LOFT.R.automation.filter(a => a.owner === 'song' && a.param === 'bpm').map(a => a.bar + ':' + a.value).join(), problems: LOFT.problems(LOFT.R)}));
  ok(rTT.ok && sTT.steps === '12,16' && sTT.auto === '1:90,2:150' && !sTT.problems.length, 'tuplets keep pattern steps and tempo changes become song bpm automation rows in Studio', sTT);
  await p.evaluate(() => LOFT.undo());
  ok(await p.evaluate(() => document.querySelector('#lf-browser .br-lib').hidden), 'with no pieces folder beside the page, the library button stays hidden');
  // the library: the same page served beside a pieces folder (an index and one file, written here)
  const http = require('http'), fs = require('fs'), html = fs.readFileSync(path.join(__dirname, '..', 'loft.html'));
  const files = {'/loft.html': html, '/pieces/index.csv': 'dataset,path,title,key,meter,voices,bars,format,file\nt,x,"Two lines, again",C major,4/4,2,3,musicxml,t/two.musicxml\nt,y,A reel,D,4/4,1,16,abc,t/reel.abc\n', '/pieces/t/two.musicxml': XML};
  const srv = http.createServer((q, s) => { const f = files[q.url.split('?')[0]]; if (f == null){ s.writeHead(404); s.end(); } else { s.writeHead(200); s.end(f); } }); await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const p2 = await b.newPage({viewport: {width: 1280, height: 800}}); p2.on('pageerror', e => errs.push(e.message)); await p2.goto('http://127.0.0.1:' + srv.address().port + '/loft.html'); await p2.waitForFunction(() => document.querySelector('.lf-app[data-ready]') && LOFT.score.library.rows.length === 2);
  ok(await p2.evaluate(() => { const x = document.querySelector('#lf-browser .br-lib'); return !x.hidden && /\(2\)/.test(x.textContent); }), 'beside a pieces folder, the Browser offers the library and counts its pieces');
  await p2.click('#lf-browser .br-lib'); const opts = await p2.evaluate(() => [...document.querySelectorAll('.sc-piece')].map(x => ({t: x.querySelector('b').textContent, off: x.disabled})));
  ok(opts.length === 2 && opts[0].t === 'Two lines, again' && !opts[0].off && opts[1].off, 'the list shows each piece, and a format with no reader is listed but cannot be opened', opts);
  await p2.fill('.sc-lib input', 'reel'); ok(await p2.evaluate(() => document.querySelectorAll('.sc-piece').length === 1), 'typing narrows the list');
  await p2.fill('.sc-lib input', ''); await p2.locator('.sc-piece').first().click(); await p2.waitForFunction(() => !document.querySelector('.sc-lib'));
  ok(await p2.evaluate(() => LOFT.history.groups[LOFT.history.head - 1].label === 'Opened Two lines, again' && LOFT.R.tracks.length === 2 && LOFT.problems(LOFT.R).length === 0), 'picking a piece fetches it and opens it as one edit under its library title');
  srv.close();
  ok(errs.length === 0, 'no page errors', errs.slice(0, 3));
  await b.close(); console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0); })();
