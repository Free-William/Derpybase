// The house front page: node site/test_house.js (needs playwright; builds the page first). Exit code = failures.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path'), fs = require('fs'), os = require('os');
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
const root = path.join(__dirname, '..'), dir = path.join(os.tmpdir(), 'house-test'), out = path.join(dir, 'index.html');
fs.rmSync(dir, { recursive: true, force: true });
execFileSync('python3', [path.join(__dirname, 'house.py'), '--out', out]);
fs.cpSync(path.join(root, 'semantic-layer', 'ux', 'feel'), path.join(dir, 'feel'), { recursive: true });
fs.mkdirSync(path.join(dir, 'images'), { recursive: true });
fs.copyFileSync(path.join(root, 'modules', 'hojak', 'out', 'favicon.svg'), path.join(dir, 'images', 'favicon.svg'));
// rows first: a room that holds no part, and a look with no phone name, are both refused before any page is drawn
function refuses(file, edit, says, name) {
  const p = file.includes('/') ? path.join(__dirname, file) : path.join(__dirname, 'house', file), keep = fs.readFileSync(p, 'utf8'); let r = false;
  try { fs.writeFileSync(p, edit(keep)); try { execFileSync('python3', [path.join(__dirname, 'house.py'), '--check'], { stdio: 'pipe' }); } catch (e) { r = String(e.stderr).includes(says); } }
  finally { fs.writeFileSync(p, keep); }
  ok(r, name);
}
refuses('card.csv', t => t.replace(/,\d+/, ',0'), 'switch delay', 'H-24 invalid card delay stops the build');
refuses('rooms.csv', t => t.replace('derpish,derpish,', 'derpish,derpishh,'), 'derpishh', 'H-01 break caught: a room holding a part that is not in parts.csv stops the build');
refuses('looks.csv', t => t.replace(',Paper,', ',,'), 'short name', 'H-02 break caught: a look with no short name for phones stops the build');
refuses('sprite.csv', t => t.replace(/\n([^\n]*)\n/, (m, a) => '\n' + a + 'Z\n'), 'equal widths', 'H-03 break caught: a sprite row of the wrong width or letter stops the build');
refuses('looks.csv', t => t.replace('https://en.wikipedia.org/wiki/Little_Computer_People', 'wikipedia'), 'https link', 'H-16 break caught: a tribute without an https link to its story stops the build');
// C103-F04: row contract holes that used to pass --check (and one that crashed the page at boot)
refuses('rooms.csv', t => t.replace('studio,studio,ground', 'studio,core,ground'), 'two rooms share part', 'H-18a break caught: two rooms holding one part stops the build');
refuses('rooms.csv', t => t.replace(',496,easel', ',banana,easel'), 'floor', 'H-18b break caught: a floor that is not the y the tiger stands on stops the build');
refuses('rooms.csv', t => t.replace('easel lamp', 'easel no_such_prop'), 'no_such_prop', 'H-18c break caught: a prop the page cannot draw stops the build');
refuses('rooms.csv', t => t.replace('rect 670 262 240 238', 'rect 670 262 0 0'), 'no area', 'H-18d break caught: a room with no area stops the build');
refuses('rooms.csv', t => t.replace('rect 450 262 220 238', 'rect 450 262 60 238').replace('rect 670 262 240 238', 'rect 590 262 320 238'), 'ladder', 'H-18e break caught: no ground room where the ladder stands stops the build');
refuses('garage.csv', t => t.replace('wreck/index.html', 'javascript:alert(1)'), 'https://', 'H-18f break caught: a shelf link that is neither on this site nor https stops the build');
refuses('sprite.csv', t => t.trimEnd() + '\n""\n', 'equal widths', 'H-18g break caught: an empty sprite row stops the build');
refuses('takes.csv', t => t.replace(/\nzoom,[^\n]*/, ''), 'two takes', 'H-18i break caught: a house without both takes stops the build');
refuses('entry/parts.csv', t => t.replace('#2a5bd7', '#25d'), '#rrggbb', 'H-18h break caught: a room colour the motes cannot read stops the build');
refuses('scenery.csv', t => t.replace(',cloud,', ',blimp,'), 'blimp', 'H-25a break caught: scenery the page cannot draw stops the build');
refuses('scenery.csv', t => t.replace('night,back,moon', 'dusk,back,moon'), 'dusk', 'H-25b break caught: scenery for a look that does not exist stops the build');
refuses('rooms.csv', t => t.replace('"rect 946 336 214 164"', '"rect 920 336 214 164"'), 'stand apart', 'H-26a break caught: a workshop built against the house stops the build');
refuses('shapes.csv', t => t.replace(',232,orb,', ',150,orb,'), 'floor', 'H-27a break caught: a look\'s redrawn room with a floor off its bottom edge stops the build');
refuses('shapes.csv', t => t.replace(',232,orb,', ',232,cauldron,'), 'cauldron', 'H-27b break caught: a redrawn room naming a prop the page cannot draw stops the build');
const ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
async function checkCard(p, look, zoom) {
  const cdp = look.startsWith('night') && process.env.HOUSE_CPU_RATE && await p.context().newCDPSession(p);
  if (cdp) await cdp.send('Emulation.setCPUThrottlingRate', { rate: Number(process.env.HOUSE_CPU_RATE) });
  // H-24: use the original link coordinates so a replaced card cannot send the click elsewhere.
  const link = p.locator('#card a[data-open="derpish"][data-i="1"]');
  await link.scrollIntoViewIfNeeded();
  const box = await link.boundingBox();
  await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 6 });
  const kept = await p.locator('#card a[data-open="derpish"]').count();
  const expected = await p.evaluate(() => HOUSE.D.rooms.find(r => r.room === 'derpish').demos.length);
  if (kept === expected) {
    await p.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    await p.waitForFunction(() => HOUSE.state.open === 'derpish' && HOUSE.state.demo === 1 && location.hash === '#derpish/1');
  }
  ok(kept === expected && await p.evaluate(() => location.hash === '#derpish/1' && HOUSE.state.demo === 1),
    `H-24 ${look}: crossing to the card keeps ${kept}/${expected} links and opens the chosen demo`);
  await p.keyboard.press('Escape');
  await p.waitForFunction(() => !HOUSE.state.open && HOUSE.state.near === 'derpish' && !HOUSE.state.zooming);
  if (!zoom) {
    await p.hover('.room[data-room="studio"] .wall');
    await p.waitForFunction(() => HOUSE.state.near === 'studio' && document.querySelector('#card [data-open="studio"]'));
    ok(await p.evaluate(() => HOUSE.state.near === 'studio'), `H-24 ${look}: pausing on a new room switches the preview`);
  }
  await p.click('#card [data-intro]');
  await p.waitForFunction(() => !HOUSE.state.near && !HOUSE.state.zooming && document.querySelector('#card a[href="all.html"]'));
  // Zoom's compact introduction shows only the heading and summary in the sky.
  const restored = zoom
    ? await p.locator('#card.intro h2').isVisible() && await p.locator('#card.intro .big').isVisible()
      && await p.evaluate(() => !HOUSE.state.zoom && document.getElementById('house').viewBox.baseVal.width === 1040)
    : await p.locator('#card a[href="all.html"]').isVisible();
  ok(restored, `H-24 ${look}: Front door restores the introduction`);
  if (cdp) await cdp.detach();
}

(async () => {
  const b = await chromium.launch({ args: ARGS });
  for (const look of ['paper', 'night', 'pixel', 'castle']) {
    const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + out + '?look=' + look); await p.waitForTimeout(400);
    const a = await p.evaluate(() => ({ rooms: document.querySelectorAll('.room').length, rows: HOUSE.D.rooms.length, look: document.documentElement.dataset.look, gpu: document.body.dataset.gpu,
      fit: document.documentElement.scrollHeight <= innerHeight + 1 && document.documentElement.scrollWidth <= innerWidth + 1 }));
    ok(a.rooms === a.rows && a.rows === 5 && a.look === look, `H-04 ${look}: every room row is a room in the house (${a.rooms} of ${a.rows})`);
    ok(a.fit, `H-05 ${look}: the whole page fits one 1440x860 screen with no scrolling`);
    if (look === 'night') ok(a.gpu === 'webgl2', 'H-06 night: the motes draw on the graphics card (' + a.gpu + ')');
    else ok(a.gpu === 'off', `H-06 ${look}: no graphics card work when the look has no motes (${a.gpu})`);
    await p.hover('.room[data-room="derpish"] .wall');
    const hov = await p.evaluate(() => ({ h: document.querySelector('#card h2').textContent, links: document.querySelectorAll('#card a').length, near: document.querySelector('nav#parts button.near')?.dataset.room }));
    ok(/Derpish/.test(hov.h) && hov.links >= 2 && hov.near === 'derpish', `H-07 ${look}: pointing at a room fills the big card with it and its links (${hov.h}, ${hov.links} links) and lights its menu entry`);
    await checkCard(p, look, false);
    const before = await p.evaluate(() => document.getElementById('house').getBoundingClientRect().width);
    await p.click('.room[data-room="studio"] .wall');
    await p.waitForFunction(() => HOUSE.state.open === 'studio' && document.querySelector('#room iframe'));
    const op = await p.evaluate(() => ({ open: HOUSE.state.open, src: document.querySelector('#room iframe')?.getAttribute('src'), on: document.querySelector('nav#parts button.on')?.dataset.room,
      cur: document.querySelector('nav#parts button[aria-current=true]')?.dataset.room, w: document.getElementById('house').getBoundingClientRect().width, hash: location.hash }));
    ok(op.open === 'studio' && op.src && op.on === 'studio' && op.cur === 'studio' && op.hash === '#studio/0', `H-08 ${look}: clicking a room opens its first demo (${op.src}) and selects it in the top menu`);
    ok(op.w < before * 0.6, `H-09 ${look}: the house shrinks when a room is open (${Math.round(before)} to ${Math.round(op.w)} px)`);
    await p.click('#room .tabs button[data-i="1"]'); await p.waitForTimeout(150);
    const tab = await p.evaluate(() => ({ src: document.querySelector('#room iframe').getAttribute('src'), want: HOUSE.D.rooms.find(r => r.room === 'studio').demos[1].src }));
    ok(tab.src === tab.want, `H-10 ${look}: a demo tab swaps the window (${tab.src})`);
    await p.keyboard.press('Escape'); await p.waitForFunction(() => !HOUSE.state.open);
    const back = await p.evaluate(() => ({ open: HOUSE.state.open, on: document.querySelectorAll('nav#parts button.on').length, card: getComputedStyle(document.getElementById('card')).display }));
    ok(back.open === null && back.on === 0 && back.card !== 'none', `H-11 ${look}: Escape folds the room away and brings the house and card back`);
    { // the chalkboard's words read on its board in every look (contrast of text fill on board fill)
      const c = await p.evaluate(() => { const L = x => { const v = x.match(/\d+(\.\d+)?/g).slice(0, 3).map(n => { n = +n / 255; return n <= .03928 ? n / 12.92 : ((n + .055) / 1.055) ** 2.4; }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
        const g = [...document.querySelectorAll('.room[data-room="derpish"] .prop')].find(e => e.querySelector('rect.k')); const bg = L(getComputedStyle(g.querySelector('rect.k')).fill);
        return Math.min(...[...g.querySelectorAll('text')].map(t => { const f = L(getComputedStyle(t).fill), [a, z] = f > bg ? [f, bg] : [bg, f]; return (a + .05) / (z + .05); })); });
      ok(c >= 4.5, `H-23 ${look}: the chalkboard's words read on the board (contrast ${c.toFixed(1)}:1)`);
    }
    { // each look is its own world: only its scenery shows, and in paper and night the sky and ground reach every edge (no letterbox)
      const sc = await p.evaluate(L => { const shown = [...document.querySelectorAll('.scene')].filter(g => getComputedStyle(g).display !== 'none').map(g => g.dataset.look);
        const w = document.getElementById('housewrap').getBoundingClientRect(), box = q => { const e = document.querySelector('.scene[data-look="' + L + '"] ' + q); return e && e.getBoundingClientRect(); };
        const sky = box('.sc-sky'), gr = box('.sc-ground');
        return { shown: [...new Set(shown)], rows: HOUSE.D.scenery.filter(r => r.look === L).length,
          sky: !!sky && sky.left <= w.left && sky.right >= w.right && sky.top <= w.top, ground: !gr || gr.bottom >= w.bottom }; }, look);
      ok(sc.shown.every(l => l === look) && (sc.rows === 0 || sc.shown.length === 1), `H-25c ${look}: only this look's scenery shows (${sc.shown.join(',') || 'none'}; ${sc.rows} rows)`);
      if (look !== 'pixel') ok(sc.sky && sc.ground, `H-25d ${look}: sky and ground reach the stage's edges, no letterbox (sky ${sc.sky}, ground ${sc.ground})`);
    }
    { // the workshop stands apart, fed by a line from each of the other four parts
      const w = await p.evaluate(() => { const gb = HOUSE.D.rooms.find(r => r.place === 'garage').box, shell = document.querySelector('.shell').getBBox();
        return { gap: gb.x - (shell.x + shell.width), lines: document.querySelectorAll('.feed line').length, feeders: HOUSE.D.rooms.filter(r => r.place !== 'garage').length }; });
      ok(w.gap >= 20 && w.lines === w.feeders && w.lines === 4, `H-26b ${look}: the workshop stands ${w.gap} apart, fed by ${w.lines} lines (one per other part)`);
    }
    ok(errs.length === 0, `H-12 ${look}: no page errors (${errs.join('; ').slice(0, 120)})`);
    await p.close();
  }
  { // the castle redraws the attic as a wizard's tower, and switching back restores the rows' own attic
    const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); await p.goto('file://' + out + '?look=castle'); await p.waitForTimeout(300);
    const at = () => p.evaluate(() => { const r = HOUSE.D.rooms.find(x => x.room === 'attic'), w = document.querySelector('.room[data-room="attic"] .wall');
      return { tag: w.tagName, hint: document.querySelector('.room[data-room="attic"] .hint').textContent, cone: getComputedStyle(document.querySelector('.sc-cone')).display !== 'none', box: r.box.w + 'x' + r.box.h }; });
    const c = await at(); await p.click('.looks button[data-look="paper"]'); await p.waitForTimeout(900); const q = await at();
    ok(c.tag === 'rect' && /wizard/.test(c.hint) && c.cone && q.tag === 'polygon' && /attic/.test(q.hint), `H-27c castle: the attic is a wizard's tower (${c.box}, ${c.hint}); back in paper it is the attic again (${q.box})`);
    await p.hover('.room[data-room="attic"] .wall'); const h = await p.evaluate(() => document.querySelector('#card h2').textContent);
    ok(/Brain Carnival/.test(h), 'H-27d the rebuilt attic still explains itself on hover (' + h + ')');
    await p.close(); }
  { // Enterprise's Studio windows open on Desk (parts.csv look), and on a phone the room you point at names itself in the menu
    const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); await p.goto('file://' + out); await p.waitForFunction(() => window.HOUSE);
    const k = await p.evaluate(() => HOUSE.D.rooms.find(r => r.room === 'garage').demos.findIndex(d => /^suite\//.test(d.src) && !/[?&]look=/.test(d.src)));
    await p.evaluate(k => { location.hash = '#garage/' + k; }, k); await p.waitForFunction(() => HOUSE.state.open === 'garage' && document.querySelector('#room iframe'));
    const src = await p.evaluate(() => document.querySelector('#room iframe').getAttribute('src'));
    ok(/^suite\//.test(src) && /[?&]look=desk(&|$)/.test(src), 'H-28a Enterprise opens its Studio windows on Desk (' + src.slice(0, 60) + '...)');
    await p.close();
    const q = await b.newPage({ viewport: { width: 390, height: 844 } }); await q.goto('file://' + out + '?look=paper'); await q.waitForFunction(() => window.HOUSE);
    await q.hover('nav#parts button[data-room="studio"]'); await q.waitForTimeout(150);
    const nm = await q.evaluate(() => { const b = document.querySelector('nav#parts button[data-room="studio"]'), o = document.querySelector('nav#parts button[data-room="core"]');
      return { on: parseFloat(getComputedStyle(b).fontSize), off: parseFloat(getComputedStyle(o).fontSize), fit: document.documentElement.scrollWidth <= innerWidth + 1 }; });
    ok(nm.on >= 11 && nm.off === 0 && nm.fit, `H-28b phone: the pointed room names itself in the menu (${nm.on}px), the rest stay dots, nothing sideways`);
    await q.close(); }
  // the 8-bit look honours the game it tributes, by name and with a link, in its own words
  { const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); await p.goto('file://' + out + '?look=paper'); await p.waitForTimeout(200);
    const none = await p.evaluate(() => !!document.querySelector('#card .tribute'));
    await p.click('.looks button[data-look="pixel"]'); await p.waitForTimeout(200);
    const t = await p.evaluate(() => { const e = document.querySelector('#card .tribute'); return e && { text: e.textContent, href: e.querySelector('a').href }; });
    ok(!none && t && /Little Computer People \(Activision, 1985\)/.test(t.text) && t.href.startsWith('https://'), 'H-17 switching to 8-bit credits its tribute with a link (' + (t ? t.href : 'none') + ')');
    await p.close(); }
  // C103-F01: the motes sit where the drawing is, at any window shape (the svg's viewBox does not start at 0,0)
  for (const [w, hgt] of [[1440, 860], [1412, 480], [1000, 900]]) {
    const p = await b.newPage({ viewport: { width: w, height: hgt } }); await p.goto('file://' + out + '?look=night'); await p.waitForTimeout(300);
    const off = await p.evaluate(() => { const svg = document.getElementById('house'), cv = document.getElementById('gl'), host = cv.getBoundingClientRect(), pr = HOUSE.proj(), m = svg.getScreenCTM();
      return Math.max(...HOUSE.D.rooms.map(r => { const bx = r.box, pt = new DOMPoint(bx.x + bx.w / 2, bx.y + bx.h / 2).matrixTransform(m);
        return Math.hypot(pr.ox + (bx.x + bx.w / 2) * pr.sc - (pt.x - host.left), pr.oy + (bx.y + bx.h / 2) * pr.sc - (pt.y - host.top)); })); });
    ok(off < 1, `H-19 ${w}x${hgt} night: every room's motes land on that room (worst ${off.toFixed(2)} px off)`);
    await p.close();
  }
  // C103-F03: the address says which room and which demo; Back leaves the room; bad numbers open the first demo
  { const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); await p.goto('file://' + out + '?look=paper'); await p.waitForTimeout(200);
    const at = () => p.evaluate(() => ({ open: HOUSE.state.open, demo: HOUSE.state.demo, src: document.querySelector('#room iframe')?.getAttribute('src'), hash: location.hash }));
    await p.click('.room[data-room="studio"] .wall'); await p.waitForTimeout(300);
    await p.click('#room .tabs button[data-i="2"]'); await p.waitForTimeout(100);
    const a = await at(); ok(a.hash === '#studio/2' && a.demo === 2, 'H-20a choosing a demo tab writes it into the address (' + a.hash + ')');
    await p.evaluate(() => history.back()); await p.waitForTimeout(400);
    const bk = await at(); ok(bk.open === null && bk.hash === '', 'H-20b Back from an open room returns to the house (' + JSON.stringify(bk) + ')');
    await p.evaluate(() => history.forward()); await p.waitForTimeout(400);
    const fw = await at(); ok(fw.open === 'studio' && fw.demo === 2, 'H-20c Forward opens the same room and demo again (' + fw.hash + ')');
    await p.evaluate(() => { location.hash = '#core/1'; }); await p.waitForTimeout(300);
    const sw = await at(); ok(sw.open === 'core' && sw.demo === 1 && sw.src === (await p.evaluate(() => HOUSE.D.rooms.find(r => r.room === 'core').demos[1].src)), 'H-20d a new address while a room is open switches room and demo');
    await p.evaluate(() => { location.hash = '#core/0'; }); await p.waitForTimeout(200);
    ok((await at()).demo === 0, 'H-20e a new demo number in the same room switches the demo');
    for (const bad of ['99', '-1', '1.5', 'abc']) {
      await p.evaluate(x => { location.hash = '#studio/' + x; }, bad); await p.waitForTimeout(250);
      const x = await at(); ok(x.open === 'studio' && x.demo === 0 && !!x.src && x.hash === '#studio/0', `H-20f #studio/${bad} opens the first demo, never a blank window (${x.src})`);
    }
    await p.evaluate(() => { location.hash = ''; }); await p.waitForTimeout(300);
    ok((await at()).open === null, 'H-20g clearing the address closes the room');
    await p.close(); }
  // C103-F06: the long page stays one click away on laptops; every demo is listed; the bubble stays in the drawing; tab keys
  { const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); await p.goto('file://' + out + '?look=paper'); await p.waitForTimeout(200);
    ok(await p.evaluate(() => getComputedStyle(document.querySelector('header .all')).display !== 'none'), 'H-21a at 1440 px the way to everything on one page stays in the header');
    await p.hover('.room[data-room="attic"] .wall'); await p.waitForTimeout(100);
    const c = await p.evaluate(() => ({ n: document.querySelectorAll('#card .cols li').length, want: HOUSE.D.rooms.find(r => r.room === 'attic').demos.length, say: document.querySelector('#card .cols h3:last-of-type').textContent }));
    ok(c.n === c.want, `H-21b the card lists every demo it counts (${c.n} of ${c.want})`);
    const bub = await p.evaluate(() => { const vb = document.getElementById('house').viewBox.baseVal, out = [];
      for (const x of [150, 1170]) { HOUSE.pos.x = x; HOUSE.speak('A fairly long thing the tiger says here'); const r = document.querySelector('#say rect'); out.push([+r.getAttribute('x'), +r.getAttribute('x') + +r.getAttribute('width')]); }
      return out.every(([a, z]) => a >= vb.x && z <= vb.x + vb.width); });
    ok(bub, 'H-21c the tiger\'s speech bubble stays inside the drawing at both walls');
    await p.click('.room[data-room="studio"] .wall'); await p.waitForTimeout(300);
    await p.focus('#room .tabs button[data-i="0"]'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(80);
    const k = await p.evaluate(() => ({ demo: HOUSE.state.demo, focus: document.activeElement.dataset.i, last: HOUSE.D.rooms.find(r => r.room === 'studio').demos.length - 1 }));
    await p.keyboard.press('End'); await p.waitForTimeout(80);
    const e = await p.evaluate(() => HOUSE.state.demo);
    ok(k.demo === 1 && k.focus === '1' && e === k.last, `H-21d demo tabs answer arrow keys and End (${k.demo}, ${e})`);
    await p.close(); }
  // C103-F06: Feel's own Less Motion switch (not only the system setting) keeps the tiger and the motes still
  { const c = await b.newContext({ viewport: { width: 1440, height: 860 } }); await c.addInitScript(() => localStorage.setItem('derpy-motion', 'less'));
    const p = await c.newPage(); await p.goto('file://' + out + '?look=night'); await p.waitForTimeout(300);
    const a = await p.evaluate(() => ({ ...HOUSE.pos })); await p.waitForTimeout(3000); const z = await p.evaluate(() => ({ ...HOUSE.pos, gpu: document.body.dataset.gpu }));
    ok(Math.hypot(z.x - a.x, z.y - a.y) === 0 && z.gpu === 'still', `H-22 Feel's Less Motion keeps the tiger still and the motes off (${z.gpu})`);
    await c.close(); }
  // the zoom take (takes.csv): the house fills the stage; pointing zooms into the room and puts its story on the wall
  for (const look of ['paper', 'night', 'pixel', 'castle']) {
    const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + out + '?look=' + look + '&take=zoom'); await p.waitForFunction(() => window.HOUSE && !HOUSE.state.zooming);
    const home = await p.evaluate(() => ({ vb: document.getElementById('house').getAttribute('viewBox'), take: document.documentElement.dataset.take, pressed: document.querySelector('.takes button[aria-pressed=true]').dataset.take,
      hw: document.getElementById('housewrap').getBoundingClientRect().width, iw: innerWidth }));
    ok(home.take === 'zoom' && home.pressed === 'zoom' && home.hw > home.iw * 0.9, `H-24a ${look} zoom: the house fills the stage (${Math.round(home.hw)} of ${home.iw} px)`);
    await p.hover('.room[data-room="studio"] .wall', { position: { x: 15, y: 40 } }); await p.waitForFunction(() => HOUSE.state.zoom === 'studio' && !HOUSE.state.zooming);
    const z = await p.evaluate(() => { const v = document.getElementById('house').viewBox.baseVal, c = document.getElementById('card').getBoundingClientRect(), w = document.getElementById('housewrap').getBoundingClientRect();
      return { w: v.width, cx: v.x + v.width / 2, h2: document.querySelector('#card h2').textContent, inside: c.left >= w.left - 1 && c.right <= w.right + 1 && c.top >= w.top - 1 && c.bottom <= w.bottom + 1, cw: c.width }; });
    ok(z.w < 700 && Math.abs(z.cx - 790) < 60 && /Studio/.test(z.h2) && z.inside && z.cw >= 280, `H-24b ${look} zoom: pointing zooms into the room (${Math.round(z.w)} units wide) and its story sits on the wall (${z.h2})`);
    await p.hover('#card'); await p.waitForFunction(() => document.querySelector('#card:hover') && !HOUSE.state.zooming);
    ok(await p.evaluate(() => HOUSE.state.near === 'studio' && document.getElementById('house').viewBox.baseVal.width < 700), `H-24c ${look} zoom: moving onto the wall card keeps the room`);
    await p.mouse.move(700, 20); await p.waitForFunction(() => !HOUSE.state.zoom && !HOUSE.state.zooming);
    const out2 = await p.evaluate(() => document.getElementById('house').getAttribute('viewBox'));
    ok(out2.split(' ').map(Number).every((n, i) => Math.abs(n - [140, 40, 1040, 480][i]) < 0.5), `H-24d ${look} zoom: leaving the house zooms back out (${out2})`);
    await p.hover('.room[data-room="derpish"] .wall', { position: { x: 15, y: 40 } });
    await p.waitForFunction(() => HOUSE.state.zoom === 'derpish' && !HOUSE.state.zooming);
    await checkCard(p, look + ' zoom', true);
    await p.hover('.room[data-room="core"] .wall', { position: { x: 15, y: 40 } }); await p.waitForFunction(() => HOUSE.state.zoom === 'core' && !HOUSE.state.zooming);
    await p.click('.room[data-room="core"] .wall', { position: { x: 15, y: 40 } }); await p.waitForFunction(() => HOUSE.state.open === 'core');
    const op = await p.evaluate(() => ({ open: HOUSE.state.open, vb: document.getElementById('house').getAttribute('viewBox'), card: getComputedStyle(document.getElementById('card')).display }));
    ok(op.open === 'core' && op.vb.startsWith('140') && op.card === 'none', `H-24e ${look} zoom: clicking opens the room as in the card take, the house whole again as its map`);
    await p.keyboard.press('Escape'); await p.waitForFunction(() => !HOUSE.state.open && !HOUSE.state.zooming);
    const fit = await p.evaluate(() => document.documentElement.scrollHeight <= innerHeight + 1 && document.documentElement.scrollWidth <= innerWidth + 1);
    ok(fit && errs.length === 0, `H-24f ${look} zoom: one screen and no page errors (${errs.join('; ').slice(0, 100)})`);
    await p.close();
  }
  { // switching takes is remembered, and less motion jumps straight to the room
    const c = await b.newContext({ viewport: { width: 1440, height: 860 }, reducedMotion: 'reduce' }); const p = await c.newPage(); await p.goto('file://' + out + '?look=paper'); await p.waitForFunction(() => window.HOUSE);
    const still = await p.evaluate(() => [...document.querySelectorAll('.sc-cloud path, .sc-sun .rays')].map(e => getComputedStyle(e).animationName));
    ok(still.length >= 4 && still.every(n => n === 'none'), 'H-25e with reduced motion the clouds and sun hold still (' + still.join(',') + ')');
    await p.click('.takes button[data-take="zoom"]'); await p.reload(); await p.waitForFunction(() => window.HOUSE);
    const kept = await p.evaluate(() => document.documentElement.dataset.take);
    await p.hover('.room[data-room="derpish"] .wall', { position: { x: 15, y: 40 } });
    const w = await p.evaluate(() => document.getElementById('house').viewBox.baseVal.width);
    ok(kept === 'zoom' && w < 700, `H-24g the zoom take is remembered, and with less motion it jumps to the room at once (${kept}, ${Math.round(w)})`);
    for (const [vw, vh] of [[390, 844], [1000, 900]]) {
      await p.setViewportSize({ width: vw, height: vh }); await p.hover('nav#parts button[data-room="core"]'); await p.waitForFunction(() => HOUSE.state.zoom === 'core');
      const f = await p.evaluate(() => ({ fit: document.documentElement.scrollWidth <= innerWidth + 1 && document.documentElement.scrollHeight <= innerHeight + 1, c: document.getElementById('card').getBoundingClientRect().right <= innerWidth + 1, core: HOUSE.state.zoom === 'core' }));
      ok(f.fit && f.c && f.core, `H-24h zoom at ${vw}x${vh}: one screen, the wall card on screen`);
    }
    await c.close(); }
  // the mascot wanders when idle, and keeps still for people who ask for less motion
  const walk = async (motion) => { const c = await b.newContext({ viewport: { width: 1440, height: 860 }, reducedMotion: motion }); const p = await c.newPage(); await p.goto('file://' + out + '?look=paper');
    await p.waitForTimeout(300); const a = await p.evaluate(() => ({ ...HOUSE.pos })); await p.waitForTimeout(4500); const z = await p.evaluate(() => ({ ...HOUSE.pos })); await c.close(); return Math.hypot(z.x - a.x, z.y - a.y); };
  const moved = await walk('no-preference'), still = await walk('reduce');
  ok(moved > 20, 'H-13 the tiger wanders the rooms when nobody is pointing (' + Math.round(moved) + ' px in 4.5 s)');
  ok(still === 0, 'H-14 with reduced motion the tiger stays put (' + Math.round(still) + ' px)');
  // a phone and a narrow window still get one screen with nothing sideways
  for (const [w, hgt, look] of [[390, 844, 'paper'], [390, 844, 'pixel'], [390, 844, 'castle'], [1000, 900, 'night'], [2560, 1080, 'castle']]) {
    const p = await b.newPage({ viewport: { width: w, height: hgt } }); await p.goto('file://' + out + '?look=' + look); await p.waitForTimeout(300);
    const f = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, iw: innerWidth, ih: innerHeight }));
    ok(f.sw <= f.iw + 1 && f.sh <= f.ih + 1, `H-15 ${w}x${hgt} ${look}: one screen, nothing sideways (${f.sw}x${f.sh})`);
    await p.close();
  }
  await b.close();
  console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})().catch(e => { console.error(e); process.exit(1); });
