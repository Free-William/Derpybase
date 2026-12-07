// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft's Instrument panel, checked in a real browser on a page built with only this view. Every dial is drawn
// once from its control row; envelope points, recipe bars, zone flags and key ranges write the rows they stand for
// (and a bad edit is refused with nothing changed); a partial's row changes the wave; the keyboard plays through the
// engine and never throws with sound off; a lower cutoff makes the rendered sound duller; undo walks it all back.
// Run: node modules/groovy/loft/views/test_instrument.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'instrument-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 500) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_VIEWS: 'instrument', LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes a page with only the instrument view', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const browser = await chromium.launch(), errs = [];
  const open = async (w, h, opts) => { const p = await browser.newPage(Object.assign({viewport: {width: w, height: h}}, opts || {})); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + PAGE); await p.evaluate(() => { localStorage.clear(); }); await p.reload();
    await p.evaluate(() => { document.querySelector('.lf-app').style.setProperty('--dock-h', '520px'); LOFT.openPanel('instrument'); LOFT.emit('resize'); }); await p.waitForTimeout(150); return p; };
  const p = await open(1440, 900);
  const centre = async sel => { const b = await p.locator(sel).first().boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const dragBy = async (sel, dx, dy) => { await p.locator(sel).first().scrollIntoViewIfNeeded(); const [x, y] = await centre(sel); await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(x + dx / 2, y + dy / 2, {steps: 3}); await p.mouse.move(x + dx, y + dy, {steps: 3}); await p.mouse.up(); await p.waitForTimeout(40); };
  const ev = f => p.evaluate(f), head = () => ev(() => LOFT.history.head);

  // ---- 1. every dial is a control row, drawn once, owned by the chosen instrument
  const dials = await ev(() => LOFT.all('controls', {}).filter(c => c.panel === 'sampler').map(c => ({p: c.param, n: document.querySelectorAll('#lf-instrument .lf-ctl[data-param="' + c.param + '"][data-owner="keys"]').length})));
  ok(dials.length === 31 && dials.every(d => d.n === 1), 'each of the 31 sampler control rows is drawn exactly once for Tine keys', dials.filter(d => d.n !== 1));
  ok(await ev(() => document.querySelectorAll('#lf-instrument .lf-ctl[data-param="glide"]').length) === 0, 'known-bad: a dial with no control row (glide) is not drawn');
  ok(await ev(() => ['Wave', 'Recipe', 'Pitch', 'Filter', 'Loudness', 'Wobble (LFO)'].every(t => document.querySelector('#lf-instrument .in-card[aria-label="' + t + '"]'))), 'the cards are Wave, Recipe, Pitch, Filter, Loudness and Wobble');
  ok(await ev(() => document.querySelectorAll('#lf-instrument .in-fx').length) === 2 && await ev(() => !!document.querySelector('.in-fx .lf-ctl[data-owner="keys#1"]') && !!document.querySelector('.in-fx .lf-ctl[data-owner="keys#2"]')), 'the effects are the keys strip\'s two insert rows, with their dials');

  // ---- 2. an envelope point writes its params row, and the fader agrees (both ways)
  let h0 = await head(); const fa0 = await ev(() => LOFT.val('keys', 'f_a'));
  await dragBy('[data-env="f"] [data-h="a"]', 22, 0);
  const fa1 = await ev(() => LOFT.val('keys', 'f_a'));
  ok(fa1 > fa0 && await head() === h0 + 1, 'dragging the filter envelope\'s attack point right lengthens f_a, as one edit', {fa0, fa1});
  ok(await ev(() => +document.querySelector('.lf-ctl[data-param="f_a"]').getAttribute('aria-valuenow')) === fa1, 'the attack fader shows the same value as the row');
  const fs0 = await ev(() => LOFT.val('keys', 'f_s')); await dragBy('[data-env="f"] [data-h="s"]', 0, -14);
  ok(await ev(() => LOFT.val('keys', 'f_s')) > fs0, 'dragging the sustain point up raises f_s');
  const x0 = await ev(() => document.querySelector('[data-env="a"] [data-h="r"]').dataset.x);
  await p.locator('.lf-ctl[data-param="a_r"]').focus(); await p.keyboard.press('PageUp');
  ok(await ev(() => document.querySelector('[data-env="a"] [data-h="r"]').dataset.x) !== x0, 'turning the release fader moves the release point in the picture', x0);
  await p.locator('[data-env="p"] [data-h="d"]').focus(); const pd0 = await ev(() => LOFT.val('keys', 'p_d')); await p.keyboard.press('ArrowRight');
  ok(await ev(() => LOFT.val('keys', 'p_d')) > pd0, 'an envelope point answers the arrow keys');
  ok(await ev(() => document.querySelector('.lf-lens').textContent.includes('p_d')), 'the row lens shows the params row behind the point');
  h0 = await head(); await p.mouse.click(...(await centre('[data-env="a"] [data-h="a"]')));
  ok(await head() === h0, 'known-bad: a click that does not move a point writes no edit');

  // ---- 3. the filter curve follows cutoff, and its dot is the cutoff and resonance rows
  const d0 = await ev(() => document.querySelector('.in-fcurve').dataset.d), c0 = await ev(() => LOFT.val('keys', 'cutoff'));
  await dragBy('.in-fcurve [data-h="cut"]', -40, 6);
  const c1 = await ev(() => LOFT.val('keys', 'cutoff'));
  ok(c1 < c0 && await ev(() => document.querySelector('.in-fcurve').dataset.d) !== d0, 'dragging the curve\'s dot left lowers the cutoff and redraws the curve', {c0, c1});

  // ---- 4. a lower cutoff makes the rendered sound duller (energy of the keys alone, bar 21)
  const energy = () => ev(async () => { const b = await LOFT.render({fromBar: 21, toBar: 21, tail: .3, only: 'keys'}), d = b.getChannelData(0); let s = 0; for (let i = 0; i < d.length; i++) s += d[i] * d[i]; return Math.sqrt(s / d.length); });
  const e0 = await energy(); await p.locator('.lf-ctl[data-param="cutoff"]').focus(); await p.keyboard.press('Home'); const e1 = await energy();
  ok(await ev(() => LOFT.val('keys', 'cutoff')) === 40 && e1 < e0 * .7 && e0 > .001, 'with the cutoff at 40 Hz the keys render much quieter', {e0, e1});
  await ev(() => LOFT.undo());

  // ---- 5. the recipe: a partial's row changes the wave and its picture
  const sumW = () => ev(() => { const d = LOFT.wave('tine_low'); let s = 0; for (let i = 0; i < d.length; i += 7) s += Math.abs(d[i]); return +s.toFixed(4); });
  const w0 = await sumW(), sig0 = await ev(() => document.querySelector('.in-wave').dataset.sig);
  await p.locator('.in-ptable tr[data-row="2"] input[data-col="amp"]').fill('0.95'); await p.keyboard.press('Tab'); await p.waitForTimeout(60);
  ok(await ev(() => LOFT.find('partials', {sample: 'tine_low', partial: 2}).amp) === '0.95' && await sumW() !== w0, 'typing a partial\'s loudness writes its row and changes the rendered wave', w0);
  ok(await ev(() => document.querySelector('.in-wave').dataset.sig) !== sig0, 'the drawn wave changes with it', sig0);
  const amp0 = await ev(() => +LOFT.find('partials', {sample: 'tine_low', partial: 1}).amp); h0 = await head();
  await dragBy('.in-part[data-partial="1"] .in-head', 0, 30);
  ok(await ev(() => +LOFT.find('partials', {sample: 'tine_low', partial: 1}).amp) < amp0 && await head() === h0 + 1, 'dragging a recipe bar down lowers that partial\'s amp, as one edit', amp0);
  const n0 = await ev(() => LOFT.all('partials', {sample: 'tine_low'}).length); await p.locator('.in-recipecard .in-add').click(); await p.waitForTimeout(60);
  ok(await ev(() => LOFT.all('partials', {sample: 'tine_low'}).length) === n0 + 1 && await ev(() => document.querySelectorAll('.in-part').length) === n0 + 1, 'adding a partial adds a row and a bar');
  await ev(() => { for (let i = 0; i < 12; i++){ const x = document.querySelector('.in-ptable .in-x'); if (x) x.click(); } }); await p.waitForTimeout(60);
  ok(await ev(() => LOFT.all('partials', {sample: 'tine_low'}).length) === 1, 'known-bad: the last partial can\'t be removed (a sample with none is silence); one row stays', await ev(() => LOFT.all('partials', {sample: 'tine_low'}).length));
  await p.locator('[data-rectab="chart"]').click(); await p.waitForTimeout(120);
  ok(await ev(() => !!document.querySelector('.in-dv svg')), 'Studio\'s chart engine draws the same partials as bars');
  ok(await ev(() => LOFT.refusals.some(r => r.mark === 'area' && /negative/i.test(r.why))) && await ev(() => document.querySelectorAll('.in-dv')[1].dataset.area) === 'refused', 'its refusal to draw the wave as an area (negative values) is kept as a finding');
  await p.locator('[data-rectab="values"]').click();

  // ---- 6. zone flags and key ranges
  h0 = await head(); await dragBy('.in-flag[data-flag="start"]', 60, 0);
  const st = await ev(() => +LOFT.find('zones', {instrument: 'keys', zone: 1}).start);
  ok(st > .1 && st < .5 && await head() === h0 + 1, 'dragging the start flag writes zones.start, as one edit', st);
  h0 = await head(); await dragBy('.in-flag[data-flag="end"]', -400, 0);
  ok(await ev(() => +LOFT.find('zones', {instrument: 'keys', zone: 1}).end) === 1 && await ev(() => +LOFT.find('zones', {instrument: 'keys', zone: 1}).start) === st && await head() === h0, 'known-bad: an end dragged before the start is refused and nothing changes');
  ok(await ev(() => !document.querySelector('.lf-toast').hidden && /start before it ends/.test(document.querySelector('.lf-toast').textContent)), 'and the refusal says why, in words');
  await dragBy('.in-zbar[data-zone="1"] [data-end="high"]', -48, 0);
  const hi = await ev(() => LOFT.find('zones', {instrument: 'keys', zone: 1}).high);
  ok(hi !== 'B3' && await ev(() => LOFT.midi(LOFT.find('zones', {instrument: 'keys', zone: 1}).high)) < 59, 'dragging the end of a zone\'s key bar changes zones.high', hi);
  await p.locator('.in-zbar[data-zone="2"] [data-end="low"]').focus(); await p.keyboard.press('ArrowLeft');
  ok(await ev(() => LOFT.find('zones', {instrument: 'keys', zone: 2}).low) === 'B3', 'an arrow key on the bar\'s end moves it one key');
  const z0 = await ev(() => LOFT.all('zones', {instrument: 'keys'}).length); await p.locator('.in-zonebar .in-add').click(); await p.locator('.lf-menu button').first().click(); await p.waitForTimeout(60);
  ok(await ev(() => LOFT.all('zones', {instrument: 'keys'}).length) === z0 + 1 && await ev(() => document.querySelectorAll('.in-zbar').length) === z0 + 1, 'adding a zone adds a row, a zone button and a key bar');

  // ---- 7. the keyboard
  const kb = await ev(() => ({all: document.querySelectorAll('.in-key').length, white: document.querySelectorAll('.in-key.w').length, lo: document.querySelector('.in-key').dataset.midi, stops: document.querySelectorAll('.in-key[tabindex="0"]').length}));
  ok(kb.all === 61 && kb.white === 36 && kb.lo === '36' && kb.stops === 1, 'the keyboard has 61 keys from C2 to C7 (36 white) and is one tab stop', kb);
  await ev(() => FEEL.setSound(false)); await p.locator('.in-key[data-midi="64"]').click({position: {x: 8, y: 60}});
  const last = await ev(() => document.querySelector('.in-root').dataset.last);
  ok(/^64\|/.test(last) && /silent$/.test(last) && await ev(() => document.querySelector('.in-key[data-midi="64"]').classList.contains('on')), 'with sound off a pressed key lights, says it is silent and throws nothing', last);
  ok(+last.split('|')[1] > .8, 'pressing low on the key is a hard note', last);
  await p.locator('.in-key[data-midi="64"]').click({position: {x: 8, y: 4}});
  ok(+(await ev(() => document.querySelector('.in-root').dataset.last)).split('|')[1] < .5, 'pressing high on the key is a soft one');
  await p.keyboard.press('ArrowRight'); await p.keyboard.press('Enter');
  ok(/^65\|/.test(await ev(() => document.querySelector('.in-root').dataset.last)), 'arrow keys move the focused key and Enter plays it');
  await p.keyboard.press('a'); ok(/^60\|/.test(await ev(() => document.querySelector('.in-root').dataset.last)), 'the letter A plays C4');
  await p.keyboard.press('x'); await p.keyboard.press('w'); ok(/^73\|/.test(await ev(() => document.querySelector('.in-root').dataset.last)), 'X goes up an octave and W plays C sharp there');
  ok(await ev(() => LOFT.playing) === false, 'the letter keys do not start the song (the panel keeps them)');
  await ev(() => FEEL.setSound(true)); await p.locator('.in-key[data-midi="60"]').click(); await p.waitForTimeout(80);
  ok(/^60\|/.test(await ev(() => document.querySelector('.in-root').dataset.last)), 'with sound on a key still plays without error');
  await ev(() => { LOFT.emit('step', {abs: 0, hits: [{channel: 'keys', midi: 69, vel: .7, semi: 0}, {channel: 'bass', midi: 45, vel: .7}]}); });
  ok(await ev(() => document.querySelector('.in-key[data-midi="69"]').classList.contains('song') && !document.querySelector('.in-key[data-midi="45"]').classList.contains('song')), 'a note the song plays on this channel lights its key; another channel\'s does not');
  await ev(() => FEEL.setSound(false));

  // ---- 8. effects, the wobble, another instrument, a channel with no sampler
  await p.locator('.in-onoff[data-fx="keys#1"]').click();
  ok(await ev(() => LOFT.find('inserts', {strip: 'keys', slot: 1}).on) === '0' && await ev(() => document.querySelector('.in-onoff[data-fx="keys#1"]').getAttribute('aria-pressed')) === 'false', 'the effect\'s switch writes inserts.on');
  await p.locator('.lf-ctl[data-param="l_wave"] select').selectOption('2');
  ok(await ev(() => document.querySelector('.in-lfo').dataset.wave) === '2', 'the wobble picture follows its shape row');
  await p.locator('[data-inst="pad"]').click(); await p.waitForTimeout(80);
  const owners = await ev(() => [...new Set([...document.querySelectorAll('#lf-instrument .lf-ctl')].map(c => c.dataset.owner))].sort());
  ok(JSON.stringify(owners) === JSON.stringify(['pad', 'pad#1', 'pad#2']), 'choosing Glass pad swaps every dial\'s owner', owners);
  ok(await ev(() => document.querySelector('.in-wave').dataset.sample) === 'glass' && await ev(() => document.querySelectorAll('.in-zbar').length) === 2, 'and the wave and zones are the pad\'s');
  await ev(() => LOFT.select('track', 'kick')); await p.waitForTimeout(60);
  ok(await ev(() => { const v = document.querySelector('.in-voice'); return !!v && /kick_round/.test(v.textContent) && !document.querySelector('.in-kb'); }), 'a channel with no instrument says so and names its sounds row');
  await ev(() => LOFT.select('track', 'keys')); await p.waitForTimeout(60);
  ok(await ev(() => !!document.querySelector('.lf-ctl[data-owner="keys"]') && !document.querySelector('.in-voice')), 'selecting the keys track brings its sampler back');

  // ---- 9. undo walks everything back to the shipped rows
  ok(await ev(() => { let n = 0; while (LOFT.history.head && n++ < 200) LOFT.undo(); const norm = rs => JSON.stringify(rs.map(r => JSON.stringify(r)).sort()); return ['params', 'zones', 'partials', 'inserts'].every(t => norm(LOFT.all(t, {})) === norm(LOFT.SHIPPED[t])); }), 'undo restores params, zones, partials and inserts to the shipped rows');
  ok(await ev(() => { const T = {}; for (const t in LOFT.COLS) T[t] = LOFT.all(t, {}); return LOFT.problems(T).length; }) === 0, 'and the rows still pass every rule');
  ok(await ev(() => document.querySelectorAll('.in-part').length) === 6 && await ev(() => +document.querySelector('.lf-ctl[data-param="f_a"]').getAttribute('aria-valuenow')) === fa0, 'and the pictures and dials are back too');
  ok(await ev(() => !document.querySelector('#lf-instrument').innerHTML.includes('undefined') && !document.querySelector('#lf-instrument').innerHTML.includes('NaN')), 'nothing on the panel reads undefined or NaN');
  await p.close();

  // ---- 10. reduced motion, a short dock, a phone
  const q = await open(1440, 900, {reducedMotion: 'reduce'});
  const still = await q.evaluate(async () => { const d = document.querySelector('.in-lfodot'), a = d.getAttribute('cx'); await new Promise(r => setTimeout(r, 300)); return {calm: LOFT.calm(), same: d.getAttribute('cx') === a}; });
  ok(still.calm && still.same, 'with reduced motion the wobble preview stays still', still);
  await q.evaluate(() => { document.querySelector('.lf-app').style.setProperty('--dock-h', '380px'); LOFT.emit('resize'); }); await q.waitForTimeout(150);
  const fit = await q.evaluate(() => { const b = document.querySelector('#lf-instrument .lf-panel-b').getBoundingClientRect(), k = document.querySelector('.in-kb').getBoundingClientRect(), f = document.querySelector('.in-sec[data-sec="pitch"] .lf-fader').getBoundingClientRect(), r = document.querySelector('.in-row').getBoundingClientRect(); return {kb: k.bottom <= b.bottom + 1, dial: f.bottom <= r.bottom + 1}; });
  ok(fit.kb && fit.dial, 'in a 380px dock the keyboard and the dials are not cut off', fit);
  await q.close();
  const m = await open(390, 800);
  const ph = await m.evaluate(() => ({w: document.documentElement.scrollWidth, cards: document.querySelectorAll('.in-card').length, pick: document.querySelector('.in-pick button').getBoundingClientRect().height}));
  ok(ph.w <= 390 && ph.cards >= 8 && ph.pick >= 44, 'at phone width there is no sideways page scroll, every card is there and the picker is 44px tall', ph);
  await m.close();

  ok(errs.length === 0, 'no page errors', errs.slice(0, 5));
  await browser.close(); try { fs.rmSync(TMP, {recursive: true, force: true}); } catch (e) {}
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.log('CRASH ' + (e && e.stack || e)); process.exit(1); });
