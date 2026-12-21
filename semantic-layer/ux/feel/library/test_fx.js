// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The feel library in a browser: `node test_fx.js` (needs Playwright; CHROME=/path/to/chrome to use a local one,
// --shot DIR to save screenshots of both looks). Exits non-zero on any failure.
'use strict';
const { chromium } = require('playwright'), path = require('path'), fs = require('fs'), http = require('http');
const ROOT = path.join(__dirname, '..', '..', '..', '..');
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const server = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, {'content-type': f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : 'text/plain'}); fs.createReadStream(f).pipe(r); });
const shotDir = (i => i > 0 ? process.argv[i + 1] : null)(process.argv.indexOf('--shot'));

// every running animation's keyframes, with what it animates
const ANIMS = () => document.getAnimations().map(a => ({kind: a.effect.target && a.effect.target.dataset ? a.effect.target.dataset.fx || a.effect.target.className.baseVal || a.effect.target.className : '', frames: a.effect.getKeyframes(), dur: a.effect.getTiming().duration, it: a.effect.getTiming().iterations, state: a.playState}));
const moves = f => f.some(k => (k.transform && k.transform !== 'none') || (k.left !== undefined));

(async () => {
  await new Promise(r => server.listen(0, r)); const base = `http://127.0.0.1:${server.address().port}/semantic-layer/ux/feel/library/index.html`;
  const browser = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {});
  const page = await browser.newPage({viewport: {width: 1400, height: 900}});
  const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  const settle = (ms = 60) => page.waitForTimeout(ms);
  const fire = (sel, trig) => page.evaluate(([s, t]) => FX.fire(document.querySelector(s), t), [sel, trig]);

  for (const look of ['desk', 'arcade']) {
    await page.goto(`${base}?look=${look}`); await settle(900);
    check(`${look}: the page loads with no errors`, errs.length === 0);
    check(`${look}: every element kind on the page is a row in elements.csv`, await page.evaluate(() => [...document.querySelectorAll('[data-fx]')].every(e => FX.E[e.dataset.fx])));
    // every pattern that may run plays on an element of each kind it names, without throwing
    const played = await page.evaluate(() => { const out = {ok: 0, bad: []}; FX.lib.patterns.filter(p => p.status !== 'refused').forEach(p => p.applies_to.split(/\s+/).forEach(k => {
      let el = document.querySelector(`main [data-fx="${k}"]`) || (k === 'panel' && document.querySelector('#lib')) || (k === 'focus_ring' && document.querySelector('.bar'));
      if (!el && k === 'toast') { el = document.createElement('div'); el.dataset.fx = 'toast'; el.textContent = 'x'; document.body.appendChild(el); }
      if (!el) return; try { FX.play(el, p.pattern); out.ok++; } catch (e) { out.bad.push(`${p.pattern} on ${k}: ${e.message}`); } })); return out; });
    check(`${look}: every pattern plays on every kind it names (${played.ok} plays): ${played.bad.join('; ')}`, played.bad.length === 0 && played.ok > 60);
    await settle(1200); await page.evaluate(() => document.getAnimations().forEach(a => a.cancel()));
    // hover a bar: rim light + dim the others; labels untouched
    await page.hover('#bars .bar'); await settle(30);
    const hov = await page.evaluate(ANIMS);
    check(`${look}: hovering a bar lights it and dims its siblings`, hov.some(a => a.kind === 'bar' && a.frames.some(f => f.filter && f.filter !== 'none')) && hov.filter(a => a.kind === 'bar' && a.frames.some(f => f.opacity !== undefined && +f.opacity < .5)).length >= 3);
    check(`${look}: a bar never scales about its centre on hover`, !hov.some(a => a.kind === 'bar' && a.frames.some(f => /scale\(/.test(f.transform || ''))));
    check(`${look}: labels are never animated`, !hov.some(a => a.kind === 'label'));
    check(`${look}: even asked directly, a label takes no pattern`, await page.evaluate(() => { const l = document.querySelector('[data-fx="label"]'), n0 = l.getAnimations().length; const r = FX.play(l, 'hover_rim'); return r === null && l.getAnimations().length === n0; }));
    await page.mouse.move(5, 880); await settle(400);
    check(`${look}: moving away plays the hover back: no bar left dimmed or lit`, await page.evaluate(() => [...document.querySelectorAll('.bar')].every(b => getComputedStyle(b).opacity === '1' && getComputedStyle(b).filter === 'none')));
    // Arcade stretches the swell; Desk plays it as written
    await page.evaluate(() => document.getAnimations().forEach(a => a.cancel()));
    await fire('#bub .bubble', 'hover'); const sw = await page.evaluate(ANIMS);
    const sc = (sw.find(a => a.kind === 'bubble' && a.frames.some(f => /scale/.test(f.transform || ''))) || {frames: []}).frames.map(f => f.transform).join(' ');
    check(`${look}: the bubble swell is ${look === 'arcade' ? '1.12 (Arcade gain)' : '1.08 (as written)'}: ${sc}`, sc.includes(look === 'arcade' ? 'scale(1.12)' : 'scale(1.08)'));
    await fire('#bub .bubble', 'unhover');
    // a press never sticks: down, leave, up somewhere else
    await page.hover('#refresh'); await page.mouse.down(); await settle(40); await page.mouse.move(5, 880); await page.mouse.up(); await settle(500);
    check(`${look}: a press that slides off its button comes back up`, await page.evaluate(() => getComputedStyle(document.querySelector('#refresh')).transform === 'none'));
    // focus ring glides to a keyboard-focused bar
    await page.focus('#refresh'); await page.keyboard.press('Tab'); await page.keyboard.press('Shift+Tab'); await settle(300);
    check(`${look}: keyboard focus puts the ring around the focused control`, await page.evaluate(() => { const r = document.querySelector('.fx-focus-ring'), b = document.activeElement.getBoundingClientRect(), q = r && r.getBoundingClientRect(); return r && r.dataset.on === '1' && Math.abs(q.left - (b.left - 4)) < 2 && Math.abs(q.width - (b.width + 8)) < 2; }));
    // a value change pulses twice, no faster than 3 a second
    await page.evaluate(() => document.getAnimations().forEach(a => a.cancel())); await page.click('#refresh'); await settle(30);
    const pul = await page.evaluate(ANIMS);
    const pulses = pul.filter(a => a.kind === 'bar' && a.it === 2);
    check(`${look}: a refreshed bar pulses twice, each beat at least 333 ms (3 a second at most)`, pulses.length >= 3 && pulses.every(a => a.dur >= 333));
    await page.mouse.move(5, 880); await settle(900);
    check(`${look}: a plain click comes back up`, await page.evaluate(() => getComputedStyle(document.querySelector('#refresh')).transform === 'none'));
    check(`${look}: the headline number rolls to its new value`, await page.evaluate(() => { const k = document.querySelector('#kpi'); return k.textContent.replace(/,/g, '') === String(k.dataset.fxTo); }));
    // the library panel's text keeps 4.5:1 or better on its see-through surface
    const con = await page.evaluate(() => { const lum = c => { const m = c.match(/[\d.]+/g).map(Number), f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(m[0]) + .7152 * f(m[1]) + .0722 * f(m[2]); };
      const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
      const cs = getComputedStyle(document.body), ink = getComputedStyle(document.querySelector('#libscroll')).color, card = cs.getPropertyValue('--card').trim(), hex = h => `rgb(${[1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(',')})`;
      // worst case behind the 12% see-through: pure black or pure white bleeding through
      const mix = (c, w) => { const m = hex(c).match(/\d+/g).map(Number); return `rgb(${m.map(v => Math.round(v * .88 + w * .12)).join(',')})`; };
      return Math.min(ratio(ink, mix(card, 0)), ratio(ink, mix(card, 255))); });
    check(`${look}: panel text keeps 4.5:1 even with black or white behind the glass (${con.toFixed(1)}:1)`, con >= 4.5);
    if (shotDir) { fs.mkdirSync(shotDir, {recursive: true}); await page.hover('#bub .bubble'); await settle(250); await page.screenshot({path: path.join(shotDir, `feel-library-${look}.png`)}); }
  }

  // ---- Calm: loops stop, entrances fade instead of grow
  await page.goto(`${base}?calm=1`); await settle(150);
  const calmEnter = await page.evaluate(ANIMS);
  check('calm: bars fade in rather than grow', calmEnter.filter(a => a.kind === 'bar').length >= 3 && !calmEnter.some(a => a.kind === 'bar' && moves(a.frames)));
  const live = await page.evaluate(() => { const c = document.querySelector('.chip'); const before = document.getAnimations().length; FX.play(c, 'live_beacon'); return document.getAnimations().length - before; });
  check('calm: a looping beacon does not start, and the log says Calm stopped it', live === 0 && await page.evaluate(() => FX.log[FX.log.length - 1].mode === 'calm-off'));

  // ---- Reduced motion: nothing moves, meaning survives
  await page.goto(`${base}?reduced=1`); await settle(150);
  await page.evaluate(() => { const q = s => document.querySelector(s); FX.fire(q('.tile'), 'hover'); FX.fire(q('#refresh'), 'press'); FX.fire(q('#bub .bubble'), 'hover'); FX.fire(q('#net .node'), 'drag'); FX.refuse(q('#bad')); FX.edge(q('#handle')); FX.enter(document.querySelectorAll('.bar')); FX.open(q('#lib')); });
  const red = await page.evaluate(ANIMS);
  check(`reduced motion: no animation moves, scales or tilts anything (${red.length} checked)`, red.length > 0 && !red.some(a => moves(a.frames)));
  check('reduced motion: a refusal still shows (outline and darker tone)', red.some(a => a.kind === 'button' && a.frames.some(f => /0px 0px 0px 2px/.test(f.boxShadow || '') || /brightness\(0\.9/.test(f.filter || ''))));
  check('reduced motion: even a row that slipped a move into its reduced form is drawn without it', await page.evaluate(() => { const t = document.querySelector('.tile');
    FX.P.__bad = Object.assign({}, FX.P.hover_lift, {pattern: '__bad', reduced: 'lift=3 outline=2'}); document.getAnimations().forEach(a => a.cancel()); FX.play(t, '__bad');
    const ok = t.getAnimations().length > 0 && t.getAnimations().every(a => a.effect.getKeyframes().every(k => !k.transform || k.transform === 'none')); delete FX.P.__bad; return ok; }));
  check('reduced motion: the number lands at once', await page.evaluate(() => { const k = document.querySelector('#kpi'); FX.changed(k, 100, 250); return k.textContent === '250'; }));

  // ---- solid panels for reduced transparency
  await page.goto(base); await settle(100);
  check('see-through panels fade the background only, never the text', await page.evaluate(() => { const l = document.querySelector('#lib'); return getComputedStyle(l).opacity === '1' && /color-mix|rgba|color\(/.test(getComputedStyle(l).backgroundColor + l.getAnimations().map(a => JSON.stringify(a.effect.getKeyframes())).join('')); }));
  await page.check('#opaque'); await settle(50);
  check('solid panels: no blur behind the library, and a solid background', await page.evaluate(() => { const c = getComputedStyle(document.querySelector('#lib')); return c.backdropFilter === 'none' && !/, 0\.\d+\)$/.test(c.backgroundColor); }));

  // ---- sound is off until switched on, and only plays through cues
  check('sound starts off (the remembered mute, default off)', await page.evaluate(() => FX.sound === false));
  check('every pattern sound is a feel cue', await page.evaluate(() => FX.lib.patterns.every(p => !p.sound || ['tap', 'mark', 'refuse', 'bonk', 'done', 'drop', 'open', 'close', 'wave', 'tab'].includes(p.sound))));

  // ---- the library panel: Desk drawer vs Arcade rail
  await page.goto(base); await settle(200);
  check('Desk: the library is a drawer at most 380 px wide on the right', await page.evaluate(() => { const r = document.querySelector('#lib').getBoundingClientRect(); return r.right >= innerWidth - 1 && r.width <= 380; }));
  check('every card credits at least one source with its licence', await page.evaluate(() => [...document.querySelectorAll('.card')].every(c => c.querySelector('.lic'))));
  await page.click('#libtoggle'); await settle(400);
  check('the drawer folds away to a 40 px tab, leaving the charts the room', await page.evaluate(() => innerWidth - document.querySelector('#lib').getBoundingClientRect().left <= 41));
  await page.goto(`${base}?look=arcade`); await settle(200);
  check('Arcade: the library is a rail under 100 px wide', await page.evaluate(() => document.querySelector('#lib').getBoundingClientRect().width < 100));
  await page.click('details.fam:nth-child(3) > summary'); await page.click('details.fam:nth-child(2) > summary'); await settle(400);
  check('Arcade: one card stack open at a time', await page.evaluate(() => document.querySelectorAll('details.fam[open]').length === 1));
  check('Arcade: an open card stack pushes the charts aside, covering none of them', await page.evaluate(() => { const c = document.querySelector('details.fam[open] .cards').getBoundingClientRect(); return [...document.querySelectorAll('main .tile')].every(t => t.getBoundingClientRect().right <= c.left); }));
  await page.click('details.fam[open] [data-play]'); await settle(100);
  check('Play on a card shows the pattern on the dashboard', await page.evaluate(() => FX.log.length > 0 && /<b>/.test(document.querySelector('#say').innerHTML)));

  check('no page errors anywhere: ' + errs.join(' | '), errs.length === 0);
  await browser.close(); server.close();
  console.log(`${n} checks, ${failed.length} failed`);
  process.exit(failed.length || !n ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
