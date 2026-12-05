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
    const p = await ctx.newPage(); if (opts.dark) await p.addInitScript(() => localStorage.setItem('fg-theme', 'dark'));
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
  ok('receipts', /line \d+/.test(rc) && rc.includes('BSD-3-Clause') && rc.includes('CC0') && /held/.test(rc) && /Not affiliated/.test(rc), 'receipts text');
  await p.keyboard.press('Escape');
  // F22 calm: reduced motion leaves no moving dashes or pulses
  const c = await page('eevee', {calm: true}); ok('calm', await c.$$eval('.anim, .pulse', n => n.length) === 0);
  const m = await page('eevee'); ok('calm', await m.$$eval('.anim', n => n.length) > 0, 'motion on by default');
  // F23 sound off until asked
  ok('sound_off', (await m.$eval('#soundBtn', e => e.getAttribute('aria-pressed'))) === 'false' && !(await m.evaluate(() => typeof AC !== 'undefined' && AC)));
  // F24 contrast: type chips in every state (none picked, picked, not picked) and muted text, light and dark; opacity must stay 1
  const contrast = q => q.evaluate(() => { const L = c => { const v = c.match(/[\d.]+/g).slice(0, 3).map(Number).map(x => x / 255).map(x => x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4)); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
    const cr = (a, b) => (Math.max(L(a), L(b)) + .05) / (Math.min(L(a), L(b)) + .05), bgOf = e => { const see = c => /transparent/.test(c) || (/rgba|color\(/.test(c) && +(c.match(/[\d.]+/g)[3] ?? 1) < 1); while (e && see(getComputedStyle(e).backgroundColor)) e = e.parentElement; return e ? getComputedStyle(e).backgroundColor : 'rgb(255,255,255)'; };
    const chips = () => [...document.querySelectorAll('#typeChips .tchip')].map(b => getComputedStyle(b).opacity === '1' ? cr(getComputedStyle(b).backgroundColor, getComputedStyle(b).color) : 0);
    const wait = () => new Promise(r => setTimeout(r, 400)); const a = chips(); document.querySelector('#typeChips .tchip').click(); return wait().then(() => { const b = chips(); document.querySelector('#typeChips .tchip').click();
    const muted = [...document.querySelectorAll('#list .sub, #count, footer')].map(e => cr(bgOf(e), getComputedStyle(e).color));
    return Math.min(...a, ...b, ...muted); }); });
  ok('contrast', (await contrast(m)) >= 4.5, 'light worst ' + (await contrast(m)).toFixed(2));
  const dk = await page('eevee', {dark: true}); ok('contrast', (await contrast(dk)) >= 4.5, 'dark worst ' + (await contrast(dk)).toFixed(2));
  // review fixes: bad hashes, hashchange resets, fully-evolved peers, line listing, drawer, menu focus, keys off
  const badh = await page('%E0%A4%A'); ok('hash', (await badh.$eval('#card .name', e => e.textContent)).length > 0, 'malformed hash renders');
  const odd = await page('pikachu?vs=pikachu,eevee,eevee&peers=foo'); ok('hash', JSON.stringify(await odd.evaluate(() => [FG.S.pins, FG.S.peers])) === '[[133],"all"]', 'dedupe + whitelist');
  const hc = await page('gengar?vs=alakazam,machamp&peers=type'); await hc.evaluate(() => { location.hash = '#eevee?peers=gen'; }); await hc.waitForTimeout(300);
  ok('hash', JSON.stringify(await hc.evaluate(() => [FG.S.pins.length, FG.S.peers, document.querySelector('#peers').value])) === '[0,"gen","gen"]' && /Gen 1/.test(await hc.$eval('#peerNote', e => e.textContent)), 'hashchange resets');
  const fe = await page('primeape?peers=final'); ok('peer_group', /423 fully evolved/.test(await fe.$eval('#peerNote', e => e.textContent)), await fe.$eval('#peerNote', e => e.textContent));
  await fe.click('#list li[data-id="56"]', {button: 'right'}); await fe.click('#ctx button:has-text("List its evolution line")'); ok('context_menu', (await fe.$$eval('#list li[data-id]', l => l.length)) === 2, 'line listed');
  await fe.focus('#list'); await fe.keyboard.press('Shift+F10'); await fe.keyboard.press('Escape'); ok('context_menu', await fe.evaluate(() => document.activeElement.id) === 'list', 'focus returns');
  const ph = await page('pikachu', {vp: {width: 390, height: 844}}); ok('layout_390', await ph.evaluate(() => document.querySelector('#browse').inert), 'closed drawer inert');
  await ph.click('#browseBtn'); ok('layout_390', !(await ph.evaluate(() => document.querySelector('#browse').inert))); await ph.keyboard.press('Escape'); await ph.waitForTimeout(50);
  ok('layout_390', await ph.evaluate(() => document.querySelector('#browse').inert && !document.querySelector('#browse').classList.contains('open')), 'Escape closes drawer');
  await m.evaluate(() => { document.querySelector('#keysOn').click(); document.activeElement.blur(); }); const pinsBefore = await m.evaluate(() => FG.S.pins.length); await m.keyboard.press('p');
  ok('keys_next', (await m.evaluate(() => FG.S.pins.length)) === pinsBefore, 'single keys can be turned off'); await m.evaluate(() => document.querySelector('#keysOn').click());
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
