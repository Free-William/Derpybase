// The gate at work: node semantic-layer/ux/gate/test_gate.js (needs playwright; builds the page first). Exit code = failures.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path'), fs = require('fs'), os = require('os');
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
const out = path.join(os.tmpdir(), 'gate-test', 'index.html');
execFileSync('python3', [path.join(__dirname, 'build.py'), '--out', out]);
// a held row whose code has no row in codes.csv is refused by the build
const codes = path.join(__dirname, 'rows', 'codes.csv'), keep = fs.readFileSync(codes, 'utf8');
try { fs.writeFileSync(codes, keep.split('\n').filter(l => !l.startsWith('HOLD-DATES,')).join('\n')); let refused = false;
  try { execFileSync('python3', [path.join(__dirname, 'build.py'), '--check'], { stdio: 'pipe' }); } catch (e) { refused = /HOLD-DATES/.test(String(e.stderr)); }
  ok(refused, 'G-01 break caught: a held row whose code has no row in gate/rows/codes.csv stops the build');
} finally { fs.writeFileSync(codes, keep); }
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + out); await p.waitForTimeout(400);
  const info = await p.evaluate(() => ({ gpu: document.body.dataset.gpu, playing: GATE.state.playing, pins: document.querySelectorAll('#svg .pin').length, checks: GATE.D.checks.length, dots: document.querySelectorAll('#svg .held').length, held: GATE.D.held.length }));
  ok(info.gpu === 'webgl2', 'G-02 the stream draws on the graphics card (' + info.gpu + ')');
  ok(info.playing, 'G-03 it starts playing on its own');
  ok(info.pins === info.checks && info.dots === info.held, 'G-04 every check is a pin on the gate (' + info.pins + ') and every held or noted row is its own dot (' + info.dots + ')');
  await p.evaluate(() => GATE.seek(GATE.D.drops.length)); await p.waitForTimeout(100);
  const end = await p.evaluate(() => ({ shown: [...document.querySelectorAll('#svg .held')].filter(d => d.style.display !== 'none').length, w02: [...document.querySelectorAll('.w')][1].textContent }));
  ok(end.shown === info.held && /−2\.75%/.test(end.w02), 'G-05 after the last drop every held row sits in its pocket and paid reads −2.75% against the answer key (' + end.w02.slice(-8) + ')');
  // releasing the cents file: the answer lands on the next frame, before any animation
  const t0 = await p.evaluate(() => { const t = performance.now(); document.querySelector('.pocket[data-code="HOLD-UNITS"] button').click(); return [performance.now() - t, [...document.querySelectorAll('.w')][1].textContent, document.getElementById('what').textContent]; });
  ok(/\+91\.08%/.test(t0[1]) && /217 rows/.test(t0[2]), 'G-06 releasing the cents file moves paid to +91.08% and names the 217 rows (' + t0[1].slice(-8) + ')');
  ok(t0[0] < 50, 'G-07 the release answers in the same frame (' + t0[0].toFixed(1) + ' ms)');
  ok(await p.evaluate(() => [...document.querySelectorAll('#svg .held')].filter(d => d.style.display !== 'none').length) === info.held - 217, 'G-08 the released rows leave their pocket');
  await p.evaluate(() => document.querySelector('.pocket[data-code="HOLD-UNITS"] button').click());
  ok(/−2\.75%/.test(await p.evaluate(() => [...document.querySelectorAll('.w')][1].textContent)), 'G-09 holding them again puts paid back');
  const r = await p.evaluate(() => { const x = GATE.D.held.find(h => h.code === 'HOLD-DATES'); return [x.hx, x.hy + 52, x.file, String(x.line)]; });
  await p.mouse.click(r[0], r[1]); await p.waitForTimeout(150);
  const tip = await p.evaluate(() => [document.getElementById('tip').className, document.getElementById('tip').textContent, document.getElementById('clock').textContent]);
  ok(/pin/.test(tip[0]) && tip[1].includes(r[2]) && tip[1].includes('line ' + r[3]) && /K0[12]: nd\(clm_thru_dt\)/.test(tip[1]) && tip[2].includes('line ' + r[3]), 'G-10 clicking a held row pins its file, line, what it said and the check\'s SQL, and jumps the clock to that row');
  await p.click('#dtab'); await p.waitForTimeout(400); await p.hover('.obj[data-o="checks"]');
  ok(await p.evaluate(() => [...document.querySelectorAll('#svg .pin')].every(c => c.getAttribute('r') === '5.5')), 'G-11 hovering checks.csv in the rows drawer lights every pin it feeds');
  ok(await p.evaluate(() => /docs\/33-how-we-make-synthetic-data\.md$/.test(document.querySelector('#about a').href)), 'G-12 the invented-data note links to how we make synthetic data');
  const c = await b.newContext({ reducedMotion: 'reduce', viewport: { width: 1200, height: 800 } }); const q = await c.newPage(); q.on('pageerror', e => errs.push(e.message));
  await q.goto('file://' + out); await q.waitForTimeout(200);
  ok(await q.evaluate(() => !GATE.state.playing && GATE.state.t === GATE.D.drops.length), 'G-13 reduced motion: no playback, the finished load shows at once');
  ok(errs.length === 0, 'G-14 no page errors (' + errs.join('; ') + ')');
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})();
