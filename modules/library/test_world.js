// Browser checks for world.html (Playwright + Chrome). Run: node modules/library/test_world.js
const path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { pw = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright')); }
const PAGE = 'file://' + path.join(__dirname, 'world.html');
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL ' + m); } };
(async () => {
  const b = await pw.chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  const p = await b.newPage({viewport: {width: 1300, height: 950}});
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(PAGE); await p.waitForTimeout(600);
  const n = s => p.$$eval(s, x => x.length), V = f => p.evaluate(f);
  ok(errs.length === 0, 'no page errors: ' + errs.join('; '));
  ok(await n('[data-preset]') === await V(() => WORLD.presets.length), 'one button per preset row');
  ok(await n('#x option') === await V(() => WORLD.measures.length), 'every library measure is an axis choice');
  ok(await n('.wb-b') > 120, 'bubbles drawn in 1800: ' + await n('.wb-b'));
  await V(() => WORLDPAGE.view.year(2025)); ok(await n('.wb-b') > 180, '2025: about 190 countries');
  // values come from the rows: Japan's life expectancy in 2025 equals the series cell
  const j = await V(() => { const m = WORLD.measures.find(m => m.id === 'lex'), i = WORLD.countries.findIndex(c => c[0] === 'jpn'); return [WORLDPAGE.view.value('lex', 'jpn', 2025), m.series[i][2025 - m.from]]; });
  ok(j[0] === j[1] && j[0] > 80, 'a drawn value is the row value (Japan 2025: ' + j[0] + ')');
  const mid = await V(() => [WORLDPAGE.view.value('lex', 'jpn', 2000.5), WORLDPAGE.view.value('lex', 'jpn', 2000), WORLDPAGE.view.value('lex', 'jpn', 2001)]);
  ok(Math.abs(mid[0] - (mid[1] + mid[2]) / 2) < 1e-9, 'between years it interpolates');
  ok(await n('.wb-trail') === 4, 'four followed countries leave trails');
  await p.click('[data-preset=online]'); await p.waitForTimeout(200);
  ok(await V(() => WORLDPAGE.view.state.from) === 1990 && await p.inputValue('#y') === 'net_users_prc', 'preset sets axes and years');
  await p.selectOption('#x', 'co2_pcap_cons'); await p.waitForTimeout(150);
  ok(await V(() => WORLDPAGE.view.state.to) <= 2022, 'swapping an axis clips years to what both measures have');
  ok(await p.getAttribute('[data-preset=online]', 'aria-pressed') === 'false', 'a hand-picked axis clears the preset');
  await p.click('[data-region=europe]'); ok(await n('.wb-b.off') > 20, 'a region can be hidden');
  await p.click('[data-region=europe]'); ok(await n('.wb-b.off') === 0, 'and shown again');
  await p.fill('#find', 'Japan'); await p.press('#find', 'Enter'); ok(await V(() => WORLDPAGE.view.state.follow.has('jpn')), 'follow by name');
  ok(await n('[data-unfollow=jpn]') === 1, 'followed country gets a chip');
  await p.click('[data-unfollow=jpn]'); ok(!(await V(() => WORLDPAGE.view.state.follow.has('jpn'))), 'chip stops following');
  await p.click('[data-preset=wealth]'); await p.click('#playbtn'); await p.waitForTimeout(700);
  ok(await V(() => WORLDPAGE.view.state.year) > 1801, 'play moves the year'); await p.click('#playbtn');
  await p.click('#proj'); await V(() => WORLDPAGE.view.year(2050)); ok(await n('.wb-b.proj') > 100 && (await p.textContent('#yearlab')).includes('projected'), 'years after today are marked projected');
  ok((await p.textContent('#credit')).includes('GAPMINDER.ORG') && (await p.textContent('#credit')).includes('CC-BY'), 'credit worded as the licensor asks');
  ok(await n('#rows tr') === await V(() => WORLD.library.length) + 1, 'rows table lists every dataset');
  ok(await V(() => WORLD.library.every(d => d.sha256.length === 64)), 'every dataset was pinned by sha256');
  await p.click('#sound'); ok(await V(() => localStorage.getItem('world.sound')) === 'off', 'sound mute persists');
  const q = await b.newPage({reducedMotion: 'reduce'}); await q.goto(PAGE); await q.waitForTimeout(300); await q.click('#playbtn'); await q.waitForTimeout(200);
  ok(await q.evaluate(() => WORLDPAGE.view.state.playing) === false && await q.evaluate(() => WORLDPAGE.view.state.year) === 1810, 'reduced motion: play steps a decade instead of animating');
  ok(errs.length === 0, 'no page errors after all: ' + errs.join('; '));
  await b.close(); console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
