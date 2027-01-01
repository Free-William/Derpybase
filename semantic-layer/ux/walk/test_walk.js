// The walk: node semantic-layer/ux/walk/test_walk.js (needs playwright; builds the page first). Exit code = failures.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path'), fs = require('fs'), os = require('os');
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
const out = path.join(os.tmpdir(), 'walk-test', 'index.html');
execFileSync('python3', [path.join(__dirname, 'build.py'), '--out', out]);
// a call with no row here is refused by the build
const rows = path.join(__dirname, 'rows', 'calls.csv'), keep = fs.readFileSync(rows, 'utf8');
try { fs.writeFileSync(rows, keep.split('\n').filter(l => !l.startsWith('dropped,')).join('\n')); let refused = false;
  try { execFileSync('python3', [path.join(__dirname, 'build.py'), '--check'], { stdio: 'pipe' }); } catch (e) { refused = /dropped/.test(String(e.stderr)); }
  ok(refused, 'W-01 break caught: a call with no row in walk/rows/calls.csv stops the build');
} finally { fs.writeFileSync(rows, keep); }
const gs = path.join(__dirname, '..', '..', '..', 'modules', 'terrain', 'rows', 'gem_scores.csv'), gkeep = fs.readFileSync(gs, 'utf8');
try { fs.writeFileSync(gs, gkeep.trimEnd() + '\ns.11,breaker,maybe,x,y,z\n'); let refused = false;
  try { execFileSync('python3', [path.join(__dirname, 'build.py'), '--check'], { stdio: 'pipe' }); } catch (e) { refused = /maybe/.test(String(e.stderr)); }
  ok(refused, 'W-14 break caught: a gem score that is not yes, later or no stops the build');
} finally { fs.writeFileSync(gs, gkeep); }
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + out); await p.waitForTimeout(300);
  const info = await p.evaluate(() => ({ gpu: document.body.dataset.gpu, walked: WALK.D.nodes.filter(n => n.walk >= 0).length, rows: WALK.D.nodes.length, dots: document.querySelectorAll('#svg circle.node').length, playing: WALK.state.playing }));
  ok(info.gpu === 'webgl2', 'W-02 the glow and walkers draw on the graphics card (' + info.gpu + ')');
  ok(info.dots === info.rows, 'W-03 every node row is a mark on the stage (' + info.dots + ' of ' + info.rows + ')');
  ok(info.playing, 'W-04 it starts playing on its own');
  await p.evaluate(() => WALK.seek(WALK.D.nodes.filter(n => n.walk >= 0).length));
  const end = await p.evaluate(() => ({ clock: document.getElementById('clock').textContent, lit: [...document.querySelectorAll('#svg circle.node')].filter(c => c.getAttribute('fill') === '#38e1c4').length }));
  ok(new RegExp('^' + info.walked + ' of ' + info.walked + ' walks').test(end.clock) && end.lit === info.walked, 'W-05 at the end every walked branch is lit (' + end.lit + ') and the clock agrees (' + end.clock.slice(0, 40) + ')');
  const finds = await p.evaluate(() => [...document.querySelectorAll('#kinds .n')].map(e => +e.textContent).slice(0, -1).reduce((a, b) => a + b, 0));
  const want = await p.evaluate(() => WALK.D.nodes.reduce((s, n) => s + (n.finds.length), 0));
  ok(finds === want, 'W-06 the linked panel counts every find including the roots (' + finds + ' of ' + want + ')');
  const n = await p.evaluate(() => { const x = WALK.D.nodes.find(n => n.bubble && n.walk >= 0); return [x.x, x.y + 52, x.bubble]; });
  await p.mouse.move(n[0], n[1]); await p.waitForTimeout(200);
  ok(await p.evaluate(b => document.getElementById('tip').classList.contains('on') && document.getElementById('tip').textContent.includes(b), n[2]), 'W-07 hovering a branch shows its thought bubble in plain English');
  // what if (Gemini): switch an asker off and stop the walks shallower; the missed finds are counted on the same frame
  const wi = await p.evaluate(() => { const v = document.querySelector('#voices .chip'); const excluded = new Set(WALK.D.nodes.filter(n => n.walk >= 0 && (n.persona || 'asker') === v.dataset.v).map(n=>n.id));
    for (const n of [...WALK.D.nodes].sort((a,b)=>a.depth-b.depth)) if (excluded.has(n.parent)) excluded.add(n.id);
    const want = WALK.D.nodes.filter(n => n.walk >= 0 && excluded.has(n.id)).reduce((a, n) => a + n.finds.length, 0); v.click(); return [want, document.getElementById('missed').textContent, v.dataset.v]; });
  ok(wi[0] > 0 && wi[1].startsWith(wi[0] + ' finds missed'), 'W-12 switching off the ' + wi[2] + ' asker counts its ' + wi[0] + ' finds as missed (' + wi[1].slice(0, 40) + ')');
  await p.evaluate(() => { document.querySelector('#voices .chip').click(); const d = document.getElementById('depth'); d.value = 1; d.dispatchEvent(new Event('input')); });
  const deep = await p.evaluate(() => [WALK.D.nodes.filter(n => n.walk >= 0 && n.depth > 1).reduce((a, n) => a + n.finds.length, 0), document.getElementById('missed').textContent, [...document.querySelectorAll('#svg circle.node')].filter(c => c.getAttribute('stroke') === '#ff4d4d').length]);
  ok(deep[1].startsWith(deep[0] + ' finds missed') && deep[2] > 0, 'W-13 stopping at depth 1 misses every deeper find (' + deep[0] + ') and rings the lost walks red (' + deep[2] + ')');
  await p.evaluate(() => { const d = document.getElementById('depth'); d.value = d.max; d.dispatchEvent(new Event('input')); });
  const g = await p.evaluate(() => { const x = WALK.D.nodes.find(n => n.id === 's.11'); return [x.x, x.y + 52, x.gem.scores.length, x.dot.getAttribute('stroke')]; });
  await p.mouse.move(g[0], g[1]); await p.waitForTimeout(200);
  const gt = await p.evaluate(() => document.getElementById('tip').textContent);
  ok(g[2] >= 3 && g[3] === '#c78bff' && gt.includes('Crossing idea: Watched number') && gt.includes('codex@beast-r12: yes') && gt.includes('Break it first: Pin East'), 'W-15 a gem branch wears a violet ring and its tip shows every blind score and the first break test (' + g[2] + ' scores)');
  await p.mouse.move(5, 5);
  await p.click('.chip[data-t="groovy"]'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => WALK.D.nodes.filter(n => n.vis).every(n => n.tree === 'groovy') && document.querySelectorAll('#svg circle.node').length === WALK.D.nodes.filter(n => n.tree === 'groovy').length), 'W-08 a tree chip shows that tree alone');
  await p.click('#dtab'); await p.waitForTimeout(400);
  await p.hover('.obj[data-o="late"]');
  ok(await p.evaluate(() => [...document.querySelectorAll('#svg circle.node')].some(c => c.getAttribute('stroke') === '#fff')), 'W-09 hovering a row object in the drawer lights the marks it feeds');
  const c = await b.newContext({ reducedMotion: 'reduce', viewport: { width: 1200, height: 800 } }); const q = await c.newPage(); q.on('pageerror', e => errs.push(e.message));
  await q.goto('file://' + out); await q.waitForTimeout(200);
  ok(await q.evaluate(() => !WALK.state.playing && WALK.state.t === WALK.D.nodes.filter(n => n.walk >= 0).length), 'W-10 reduced motion: no playback, the finished walk shows at once');
  ok(errs.length === 0, 'W-11 no page errors (' + errs.join('; ') + ')');
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})();
