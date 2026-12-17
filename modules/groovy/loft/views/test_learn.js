// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, go learn, checked in a real browser on the built page. The plain studio holds no music. An ask in basic Derpish
// learns nothing; an ask with music words beyond basic Derpish learns the music pack, and its whole kit (rows, panels,
// the electric piano behind the piano keyboard) lands as one edit that the rules accept and one Undo takes back.
// Run: node modules/groovy/loft/views/test_learn.js
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
let pass = 0, fail = 0; const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };
(async () => { const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1280, height: 800}, reducedMotion: 'reduce'}); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + path.join(__dirname, '..', 'loft.html')); await p.waitForFunction(() => document.querySelector('.lf-app[data-ready]'));
  const panels = () => p.evaluate(() => LOFT.R.panels.map(r => r.panel).sort().join());
  ok(await p.evaluate(() => !!(LOFT.learn && window.LOFT_DERPISH && LOFT_DERPISH.core.length > 100)), 'the page carries basic Derpish and LOFT.learn');
  ok(await p.locator('.ln-ask').count() === 0, 'no ask box while the shipped song is in');
  ok(await p.evaluate(() => LOFT.learn.plain()), 'the studio goes plain');
  ok(await panels() === 'prompts,rows' && await p.evaluate(() => !LOFT.R.sounds.length && !LOFT.R.instruments.length), 'the plain studio holds no music: two panels, no sounds, no instruments', await panels());
  ok(await p.locator('.ln-ask').count() === 1, 'the plain studio shows an ask box');
  const u = await p.evaluate(() => LOFT.learn.understand('lay out a digital audio workstation with a kick'));
  ok(u.packs.length === 1 && ['audio', 'kick', 'workstation'].every(w => u.unknown.includes(w)) && !u.unknown.includes('with'), 'understand: music words are not basic Derpish and one pack covers them', u);
  const none = await p.evaluate(async () => { const r = await LOFT.learn.ask('show me the rows'); return {l: r.learned, say: document.querySelector('.ln-say').textContent}; });
  ok(none.l === null && /basic Derpish/.test(none.say) && await panels() === 'prompts,rows', 'an ask in basic Derpish learns nothing and says why', none);
  const head = await p.evaluate(() => LOFT.history.head);
  const r = await p.evaluate(async () => { const r = await LOFT.learn.ask('Lay out a fancy digital audio workstation for me with a kick and a piano'); return {l: r.learned, rows: r.rows, refused: r.refused}; });
  ok(r.l && !r.refused && r.rows && r.rows.rules > 0 && r.rows.instruments === 1 && r.rows.clips > 0, 'an ask with music words learns the pack: rules, an instrument and clips come in', r);
  const after = await p.evaluate(() => ({panels: LOFT.R.panels.map(x => x.panel), head: LOFT.history.head, problems: LOFT.problems(LOFT.R), label: LOFT.history.groups[LOFT.history.head - 1].label, kits: [...document.querySelectorAll('.ln-kit')].map(k => k.dataset.kit), lit: [...document.querySelectorAll('.ln-pack')].map(c => c.textContent.toLowerCase())}));
  ok(after.head === head + 1 && /^Learned the /.test(after.label), 'the whole kit lands as one edit', after);
  ok(['instrument', 'arrange', 'mixer'].every(x => after.panels.includes(x)), 'the kit brings the piano keyboard, step grid and mixer panels', after.panels);
  ok(!after.problems.length, 'the rules still hold after learning', after.problems);
  ok(after.kits.includes('piano-keyboard') && after.lit.includes('kick') && !after.lit.includes('fancy'), 'the card lists the kits and lights only the pack\'s words', after);
  await p.waitForTimeout(100);
  ok(await p.evaluate(() => !!document.querySelector('#lf-instrument .in-keys, .in-keys')), 'the piano keyboard is on screen');
  ok(await p.locator('.ln-ask').count() === 0, 'the ask box goes once the music is in');
  const again = await p.evaluate(async () => (await LOFT.learn.ask('add a kick')).learned);
  ok(await p.evaluate(h => LOFT.history.head === h, head + 1), 'asking again does not land the kit twice', again);
  await p.evaluate(() => LOFT.undo()); await p.waitForTimeout(50);
  ok(await panels() === 'prompts,rows' && await p.evaluate(() => !LOFT.R.sounds.length), 'one Undo takes the whole kit back');
  ok(!errs.length, 'no page errors', errs);
  await b.close(); console.log(pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0); })();
