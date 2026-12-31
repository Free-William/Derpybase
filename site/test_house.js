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
  const p = path.join(__dirname, 'house', file), keep = fs.readFileSync(p, 'utf8'); let r = false;
  try { fs.writeFileSync(p, edit(keep)); try { execFileSync('python3', [path.join(__dirname, 'house.py'), '--check'], { stdio: 'pipe' }); } catch (e) { r = String(e.stderr).includes(says); } }
  finally { fs.writeFileSync(p, keep); }
  ok(r, name);
}
refuses('rooms.csv', t => t.replace('derpish,derpish,', 'derpish,derpishh,'), 'derpishh', 'H-01 break caught: a room holding a part that is not in parts.csv stops the build');
refuses('looks.csv', t => t.replace(',Paper,', ',,'), 'short name', 'H-02 break caught: a look with no short name for phones stops the build');
refuses('sprite.csv', t => t.replace(/\n([^\n]*)\n/, (m, a) => '\n' + a + 'Z\n'), 'equal widths', 'H-03 break caught: a sprite row of the wrong width or letter stops the build');
refuses('looks.csv', t => t.replace('https://en.wikipedia.org/wiki/Little_Computer_People', 'wikipedia'), 'https link', 'H-16 break caught: a tribute without an https link to its story stops the build');
const ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
(async () => {
  const b = await chromium.launch({ args: ARGS });
  for (const look of ['paper', 'night', 'pixel']) {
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
    const before = await p.evaluate(() => document.getElementById('house').getBoundingClientRect().width);
    await p.click('.room[data-room="studio"] .wall'); await p.waitForTimeout(500);
    const op = await p.evaluate(() => ({ open: HOUSE.state.open, src: document.querySelector('#room iframe')?.getAttribute('src'), on: document.querySelector('nav#parts button.on')?.dataset.room,
      cur: document.querySelector('nav#parts button[aria-current=true]')?.dataset.room, w: document.getElementById('house').getBoundingClientRect().width, hash: location.hash }));
    ok(op.open === 'studio' && op.src && op.on === 'studio' && op.cur === 'studio' && op.hash === '#studio', `H-08 ${look}: clicking a room opens its first demo (${op.src}) and selects it in the top menu`);
    ok(op.w < before * 0.6, `H-09 ${look}: the house shrinks when a room is open (${Math.round(before)} to ${Math.round(op.w)} px)`);
    await p.click('#room .tabs button[data-i="1"]'); await p.waitForTimeout(150);
    const tab = await p.evaluate(() => ({ src: document.querySelector('#room iframe').getAttribute('src'), want: HOUSE.D.rooms.find(r => r.room === 'studio').demos[1].src }));
    ok(tab.src === tab.want, `H-10 ${look}: a demo tab swaps the window (${tab.src})`);
    await p.keyboard.press('Escape'); await p.waitForTimeout(500);
    const back = await p.evaluate(() => ({ open: HOUSE.state.open, on: document.querySelectorAll('nav#parts button.on').length, card: getComputedStyle(document.getElementById('card')).display }));
    ok(back.open === null && back.on === 0 && back.card !== 'none', `H-11 ${look}: Escape folds the room away and brings the house and card back`);
    ok(errs.length === 0, `H-12 ${look}: no page errors (${errs.join('; ').slice(0, 120)})`);
    await p.close();
  }
  // the 8-bit look honours the game it tributes, by name and with a link, in its own words
  { const p = await b.newPage({ viewport: { width: 1440, height: 860 } }); await p.goto('file://' + out + '?look=paper'); await p.waitForTimeout(200);
    const none = await p.evaluate(() => !!document.querySelector('#card .tribute'));
    await p.click('.looks button[data-look="pixel"]'); await p.waitForTimeout(200);
    const t = await p.evaluate(() => { const e = document.querySelector('#card .tribute'); return e && { text: e.textContent, href: e.querySelector('a').href }; });
    ok(!none && t && /Little Computer People \(Activision, 1985\)/.test(t.text) && t.href.startsWith('https://'), 'H-17 switching to 8-bit credits its tribute with a link (' + (t ? t.href : 'none') + ')');
    await p.close(); }
  // the mascot wanders when idle, and keeps still for people who ask for less motion
  const walk = async (motion) => { const c = await b.newContext({ viewport: { width: 1440, height: 860 }, reducedMotion: motion }); const p = await c.newPage(); await p.goto('file://' + out + '?look=paper');
    await p.waitForTimeout(300); const a = await p.evaluate(() => ({ ...HOUSE.pos })); await p.waitForTimeout(4500); const z = await p.evaluate(() => ({ ...HOUSE.pos })); await c.close(); return Math.hypot(z.x - a.x, z.y - a.y); };
  const moved = await walk('no-preference'), still = await walk('reduce');
  ok(moved > 20, 'H-13 the tiger wanders the rooms when nobody is pointing (' + Math.round(moved) + ' px in 4.5 s)');
  ok(still === 0, 'H-14 with reduced motion the tiger stays put (' + Math.round(still) + ' px)');
  // a phone and a narrow window still get one screen with nothing sideways
  for (const [w, hgt, look] of [[390, 844, 'paper'], [390, 844, 'pixel'], [1000, 900, 'night'], [2560, 1080, 'paper']]) {
    const p = await b.newPage({ viewport: { width: w, height: hgt } }); await p.goto('file://' + out + '?look=' + look); await p.waitForTimeout(300);
    const f = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight, iw: innerWidth, ih: innerHeight }));
    ok(f.sw <= f.iw + 1 && f.sh <= f.ih + 1, `H-15 ${w}x${hgt} ${look}: one screen, nothing sideways (${f.sw}x${f.sh})`);
    await p.close();
  }
  await b.close();
  console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})().catch(e => { console.error(e); process.exit(1); });
