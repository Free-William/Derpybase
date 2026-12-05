// SPDX-License-Identifier: Apache-2.0
// Field Guide page probes: every row of floor.csv names a probe here, and each probe checks an effect, not just an element.
// Run: NODE_PATH=$(npm root -g) node test_page.js   (needs playwright with chromium)
'use strict';
const fs = require('fs'), path = require('path');
const {chromium} = require('playwright');
const URL = 'file://' + path.join(__dirname, 'index.html');
const floor = fs.readFileSync(path.join(__dirname, 'floor.csv'), 'utf8').trim().split('\n').slice(1).map(l => l.split(',').pop());
const results = {};
const ok = (name, cond, why) => { results[name] = results[name] === false ? false : !!cond; if (!cond) console.log('FAIL', name, why || ''); };

(async () => {
  const b = await chromium.launch();
  const errors = [];
  const page = async (hash, opts = {}) => {
    const ctx = await b.newContext({viewport: opts.vp || {width: 1440, height: 1000}, reducedMotion: opts.calm ? 'reduce' : 'no-preference', acceptDownloads: true});
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(e.message)); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(URL + (hash ? '#' + hash : '')); await p.waitForTimeout(450);
    return p;
  };
  const p = await page('bulbasaur');
  const calmFocus = () => p.evaluate(() => document.activeElement && document.activeElement.blur());
  const listed = () => p.$$eval('#list li[data-id]', ls => ls.length);
  const selName = () => p.$eval('#card .name', e => e.textContent);

  // F01 search
  await p.fill('#q', 'char'); ok('search', await listed() === await p.evaluate(() => FG.P.filter(x => x.kind === 'default' && x.disp.toLowerCase().includes('char')).length) && await listed() >= 3, 'char'); await p.fill('#q', '#025'); ok('search', (await p.$eval('#list li[data-id]', e => e.textContent)).includes('Pikachu'));
  await p.press('#q', 'Enter'); ok('search', await selName() === 'Pikachu', 'Enter opens first');
  await p.fill('#q', ''); await p.dispatchEvent('#q', 'input');
  // F02 type filter
  await p.click('#typeChips .tchip[data-t="9"]'); // fire
  ok('type_filter', await p.$$eval('#list li[data-id] .sub', s => s.length > 0 && s.every(x => /Fire/.test(x.textContent))), 'all fire');
  await p.click('#clearF');
  // F03 generation
  await p.click('#genChips button[data-g="7"]'); ok('gen_filter', await listed() === 81, 'gen 7 -> 81'); await p.click('#clearF');
  // F04 sort by speed, highest first
  await p.selectOption('#sort', 'speed'); ok('sort_stat', (await p.$eval('#list li[data-id]', e => +e.dataset.id)) === await p.evaluate(() => FG.P.filter(x => x.kind === 'default').sort((a, b) => b.s[5] - a.s[5] || a.id - b.id)[0].id), 'fastest first'); await p.selectOption('#sort', 'id');
  // F05 keys
  await p.evaluate(() => FG.open(1)); await calmFocus(); await p.keyboard.press('ArrowDown'); ok('keys_next', await selName() === 'Ivysaur');
  // F06/F07 card + radar
  ok('card_stats', (await p.$eval('#card', e => e.textContent)).includes('405'), 'ivysaur total 405');
  ok('radar', await p.$$eval('#radar polygon', ps => ps.length) >= 7 && (await p.$eval('#radarDesc', e => e.textContent)).includes('HP 60'));
  // F08 table
  await p.click('#tableBtn'); ok('table', await p.isVisible('#stable') && (await p.$eval('#stable', e => e.textContent)).includes('Sp. Atk')); await p.click('#tableBtn');
  // F09 matchups: charizard takes 4x from rock, 0 from ground
  await p.evaluate(() => FG.open(6));
  const mt = await p.$eval('#mtext', e => e.textContent); ok('matchups', /4×\s*Rock/.test(mt) && /0\s*Ground/.test(mt), mt);
  // F10 evolution: three nodes, Right walks down? (charizard is the end) -> Left goes to charmeleon
  ok('evolution', await p.$$eval('#evoSvg .enode[data-id="4"], #evoSvg .enode[data-id="5"], #evoSvg .enode[data-id="6"]', n => n.length) === 3);
  await p.keyboard.press('ArrowLeft'); ok('evolution', await selName() === 'Charmeleon', 'Left walks back');
  // F11 forms
  await p.check('#forms'); ok('forms', await listed() === 949); await p.fill('#q', 'mega'); ok('forms', await listed() === await p.evaluate(() => FG.P.filter(x => x.disp.toLowerCase().includes('mega') || x.name.includes('mega')).length) && (await p.$$eval('#list li[data-id]', l => l.map(e => e.textContent).join())).includes('Charizard (Mega X)'), 'mega forms listed'); await p.fill('#q', ''); await p.dispatchEvent('#q', 'input'); await p.uncheck('#forms');
  // F12 pin + compare
  await p.evaluate(() => FG.open(9)); await calmFocus(); await p.keyboard.press('p'); await p.evaluate(() => FG.open(3));
  ok('pin_compare', (await p.$eval('#cmp', e => e.textContent)).includes('Blastoise') && await p.$$eval('#legend span', s => s.length) >= 3);
  // F13 type edge: venusaur (grass) vs blastoise (water): grass hits water 2x
  ok('type_edge', /Grass hits for 2×/.test(await p.$eval('#cmp', e => e.textContent)), await p.$eval('#cmp', e => e.textContent));
  // refusing a fifth pin
  await p.evaluate(() => { FG.S.pins = [1, 4, 7, 25]; FG.togglePin(150); }); ok('pin_compare', (await p.evaluate(() => FG.S.pins.length)) === 4, 'fifth pin refused');
  await calmFocus(); await p.keyboard.press('x'); ok('pin_compare', (await p.evaluate(() => FG.S.pins.length)) === 0, 'X clears');
  // F14/F15 percentile + peer group
  await p.click('[data-scale="pct"]'); ok('percentile', (await p.$eval('#radar', e => e.textContent)).includes('75th'));
  const before = await p.$eval('#peerNote', e => e.textContent); await p.keyboard.press('2');
  ok('peer_group', (await p.$eval('#peerNote', e => e.textContent)) !== before && /sharing a type/.test(await p.$eval('#peerNote', e => e.textContent)));
  await p.keyboard.press('1'); await p.click('[data-scale="points"]');
  // F16 twins: Charizard and Typhlosion have identical stats
  await p.evaluate(() => FG.open(6)); ok('twins', (await p.$eval('#twins .twin', e => e.textContent)).includes('Typhlosion'));
  await p.click('#twins .twin'); ok('twins', await selName() === 'Typhlosion', 'click opens');
  // F17 atlas axes
  await p.selectOption('#ax', 'weight'); ok('atlas_axes', (await p.$eval('#atlasSvg', e => e.textContent)).includes('Weight'));
  await p.click('#atlasSvg .dot >> nth=10', {force: true}); ok('atlas_axes', await selName() !== 'Typhlosion', 'dot click opens');
  // F18 context menu by right-click and Shift+F10, and its action runs
  await p.click('#list li[data-id="25"]', {button: 'right'}); ok('context_menu', await p.isVisible('#ctx'));
  await p.click('#ctx button:has-text("Pin to compare")'); ok('context_menu', (await p.evaluate(() => FG.S.pins)).includes(25), 'menu pins');
  await p.focus('#list'); await p.keyboard.press('Shift+F10'); ok('context_menu', await p.isVisible('#ctx'), 'Shift+F10'); await p.keyboard.press('Escape'); ok('context_menu', !(await p.isVisible('#ctx')));
  // F19 csv
  const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#csvList')]);
  const csv = fs.readFileSync(await dl.path(), 'utf8'); ok('csv', csv.split('\n').length === 804 && csv.startsWith('id,name'), csv.split('\n').length);
  // F20 hash round trip
  const h = await p.evaluate(() => location.hash); const p2 = await page(h.slice(1));
  ok('hash', (await p2.$eval('#card .name', e => e.textContent)) === (await selName()) && (await p2.evaluate(() => FG.S.pins)).includes(25), h);
  // F21 receipts: source row and licences; a held generation says held
  await p.evaluate(() => FG.open(10034)); await p.click('#receiptsBtn'); const rc = await p.$eval('#receipts', e => e.textContent);
  ok('receipts', /row \d+/.test(rc) && rc.includes('BSD-3-Clause') && rc.includes('CC0') && /held/.test(rc) && /Not affiliated/.test(rc), 'receipts text');
  await p.keyboard.press('Escape');
  // F22 calm: reduced motion leaves no moving dashes or pulses
  const c = await page('eevee', {calm: true}); ok('calm', await c.$$eval('.anim, .pulse', n => n.length) === 0);
  const m = await page('eevee'); ok('calm', await m.$$eval('.anim', n => n.length) > 0, 'motion on by default');
  // F23 sound off until asked
  ok('sound_off', (await m.$eval('#soundBtn', e => e.getAttribute('aria-pressed'))) === 'false' && !(await m.evaluate(() => typeof AC !== 'undefined' && AC)));
  // F24 contrast of type chips
  const worst = await m.evaluate(() => { const L = h => { const v = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(c => c <= .03928 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4)); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
    return Math.min(...[...document.querySelectorAll('#typeChips .tchip')].map(b => { const bg = getComputedStyle(b).backgroundColor.match(/\d+/g).map(Number), fg = getComputedStyle(b).color.match(/\d+/g).map(Number);
      const hx = a => '#' + a.slice(0, 3).map(x => x.toString(16).padStart(2, '0')).join(''); const a = L(hx(bg)), z = L(hx(fg)); return (Math.max(a, z) + .05) / (Math.min(a, z) + .05); })); });
  ok('contrast', worst >= 4.5, 'worst chip contrast ' + worst.toFixed(2));
  // IP guard and layout at three widths
  const page_html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
  ok('ip_guard', !/bulbagarden|HybridShivam|\.png|<img/i.test(page_html), 'no image links');
  for (const w of [390, 1280, 1920]){ const q = await page('pikachu', {vp: {width: w, height: 900}});
    const over = await q.evaluate(() => document.documentElement.scrollWidth - innerWidth); ok('layout_' + w, over <= 1, 'horizontal overflow ' + over); }
  ok('no_errors', errors.length === 0, errors.join(' | '));
  await b.close();
  const missing = floor.filter(f => !(f in results));
  if (missing.length) console.log('FAIL floor rows with no probe:', missing.join(', '));
  const names = Object.keys(results), bad = names.filter(n => !results[n]);
  console.log(`${names.length - bad.length}/${names.length} probes pass; floor rows covered ${floor.length - missing.length}/${floor.length}`);
  process.exit(bad.length || missing.length ? 1 : 0);
})();
