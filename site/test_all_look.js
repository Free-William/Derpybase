// The long page (all.html): its look comes only from the two it draws, windows get one look= each, and a guide stop
// that is no window's tab never leaves a Plain | GPU curtain behind (C103-F05). node site/test_all_look.js
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path'), fs = require('fs'), os = require('os');
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'all-look-')), out = path.join(dir, 'all.html');
fs.writeFileSync(out, execFileSync('python3', ['-c', "import sys; sys.path.insert(0, 'site'); import entry; print(entry.pagekit.fill(open('site/index.html', encoding='utf-8').read(), entry.html(), 'site/index.html'))"],
  { cwd: path.join(__dirname, '..'), maxBuffer: 64 << 20 }));
(async () => {
  const b = await chromium.launch();
  const page = async (q) => { const c = await b.newContext({ viewport: { width: 1440, height: 900 } }); const p = await c.newPage(); await p.goto('file://' + out + q); await p.waitForTimeout(300); return [c, p]; };
  // A-01: a look outside desk|arcade is ignored, not stored, and never reaches a window's address
  { const [c, p] = await page('?look=desk%26ds%3Dbc-prs%26gpu%3D0');
    await p.waitForTimeout(300);
    const a = await p.evaluate(() => ({ look: document.documentElement.dataset.look, stored: localStorage.getItem('entry.look'), srcs: [...document.querySelectorAll('iframe[src]')].map(f => f.getAttribute('src')) }));
    ok(a.look === 'desk' && a.stored !== 'desk&ds=bc-prs&gpu=0' && a.srcs.length && a.srcs.every(s => !/ds=bc-prs&gpu=0|%26ds/.test(s) && (s.match(/[?&]look=/g) || []).length <= 1),
      'A-01 a look smuggling other settings is ignored and stays out of every window (' + a.look + ', ' + a.srcs[0] + ')');
    await c.close(); }
  // A-02: a stored look that isn't one of the two is ignored too
  { const c = await b.newContext(); await c.addInitScript(() => localStorage.setItem('entry.look', 'desk&gpu=0')); const p = await c.newPage(); await p.goto('file://' + out); await p.waitForTimeout(200);
    ok(await p.evaluate(() => document.documentElement.dataset.look) === 'desk', 'A-02 a stored look that is not desk or arcade falls back to desk');
    await c.close(); }
  // A-03: a demo that names its own look keeps it, with no second look= after it
  { const [c, p] = await page('?look=arcade');
    const srcs = [];
    for (const id of ['hero-made', 'carnival-prs', 'derpish-steps']) {
      await p.click('.wtab[data-demo="' + id + '"]'); await p.waitForTimeout(80);
      srcs.push(await p.evaluate(id => document.querySelector('.wtab[data-demo="' + id + '"]').closest('.win').querySelector('iframe').getAttribute('src'), id));
    }
    ok(srcs.every(s => (s.match(/[?&]look=/g) || []).length === 1) && !srcs.some(s => /look=arcade/.test(s)), 'A-03 pinned demo looks stay single (' + srcs.map(s => s.split('look=')[1]).join(', ') + ')');
    await c.close(); }
  // A-04: a guide stop that is not one of the windows' tabs clears the hero's Plain | GPU curtain
  { const [c, p] = await page('');
    await p.click('.wtab[data-demo="hero-forks"]'); await p.waitForTimeout(100);
    await p.click('.hero .wcmp'); await p.waitForTimeout(100);
    const on = await p.evaluate(() => !!document.querySelector('.hero .wplain'));
    await p.evaluate(() => { const t = document.createElement('button'); t.dataset.stop = 'gw-feeds'; document.body.append(t); t.click(); });
    await p.waitForTimeout(100); await p.click('.gshow'); await p.waitForTimeout(150);
    const a = await p.evaluate(() => ({ plain: document.querySelectorAll('.hero .wplain,.hero .wcut').length, btn: document.querySelector('.hero .wcmp').hidden, src: document.querySelector('.hero iframe').getAttribute('src') }));
    ok(on && a.plain === 0 && a.btn && /gm-feeds/.test(a.src), 'A-04 a guide stop outside the tabs drops the curtain and its button (' + JSON.stringify(a) + ')');
    await c.close(); }
  await b.close(); fs.rmSync(dir, { recursive: true, force: true });
  console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})().catch(e => { console.error(e); process.exit(1); });
