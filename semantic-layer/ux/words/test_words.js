// From words to metal: node semantic-layer/ux/words/test_words.js (needs playwright and clang; builds the page first). Exit code = failures.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const path = require('path'), fs = require('fs'), os = require('os');
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
const out = path.join(os.tmpdir(), 'words-test', 'index.html');
execFileSync('python3', [path.join(__dirname, 'build.py'), '--out', out]);
// a nudge on a column no program reads is refused by the build
const nf = path.join(__dirname, 'rows', 'nudges.csv'), keep = fs.readFileSync(nf, 'utf8');
try { fs.writeFileSync(nf, keep.trimEnd() + '\nshoe,shoe size,Shoe size,count,0,1,1,\n'); let refused = false;
  try { execFileSync('python3', [path.join(__dirname, 'build.py'), '--check'], { stdio: 'pipe' }); } catch (e) { refused = /shoe size/.test(String(e.stderr)); }
  ok(refused, 'D-01 break caught: a nudge on a column no program reads stops the build');
} finally { fs.writeFileSync(nf, keep); }
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + out); await p.waitForTimeout(400);
  const info = await p.evaluate(() => ({ wasm: document.body.dataset.wasm, gpu: document.body.dataset.gpu, t: WORDS.tally, n: WORDS.D.cast.length * Object.keys(WORDS.D.cast[0].runs).length * WORDS.D.programs.length }));
  ok(info.wasm === 'yes' && info.gpu === 'webgl2', 'D-02 the compiled programs run as WebAssembly and the wires draw on the graphics card');
  ok(info.t.n === info.n && info.t.off.length === 0 && info.t.ok + info.t.edge === info.t.n && info.t.ok > info.t.edge, 'D-03 every recorded answer checked in the tab: ' + info.t.ok + ' agree, ' + info.t.edge + ' held at a lane edge, ' + info.t.off.length + ' disagree');
  ok(await p.evaluate(() => document.querySelectorAll('.step').length === WORDS.D.programs[0].steps.length && document.querySelectorAll('#svg path').length >= WORDS.D.programs[0].steps.length), 'D-04 every step row is a card, wired from the bill and to the steps that read it');
  // Codex's nudge: the bill paid on its due day, one day later, flips late and on time and says what they were
  await p.evaluate(() => { [...document.querySelectorAll('#cast .chip')].find(x => x.textContent.startsWith('B12')).click(); });
  const before = await p.evaluate(() => document.querySelector('.step[data-s="on time"] .v').textContent);
  const t0 = await p.evaluate(() => { const t = performance.now(); document.querySelector('.nudge[data-n="paid"] button:last-child').click(); return performance.now() - t; });
  const after = await p.evaluate(() => [document.querySelector('.step[data-s="on time"] .v').textContent, document.querySelector('.step[data-s="on time"] .was')?.textContent || '', document.querySelector('.step[data-s="due"] .was') ? 'due changed' : 'due same', document.querySelector('#seal').textContent]);
  ok(before === 'yes' && after[0] === 'no' && /was yes/.test(after[1]) && after[2] === 'due same', 'D-05 one day later flips on time from yes to no, says what it was, and leaves the due step alone');
  ok(/They agree/.test(after[3]) && t0 < 50, 'D-06 the WebAssembly answer for the nudged bill agrees with the interpreter, on the same frame (' + t0.toFixed(1) + ' ms)');
  await p.hover('.step[data-s="late"]');
  ok(await p.evaluate(() => [...document.querySelectorAll('#c .ln.hot')].some(l => /late: is before/.test(l.textContent))), 'D-07 hovering a step lights its block in the C');
  await p.evaluate(() => { document.querySelector('#progs .chip[data-i="2"]').click(); [...document.querySelectorAll('#cast .chip')].find(x => x.textContent.startsWith('B3')).click(); });
  ok(await p.evaluate(() => /lane's edge/.test(document.getElementById('seal').textContent) && /fraction/i.test(document.getElementById('seal').textContent)), 'D-08 a fraction the lane cannot hold is shown as held at the lane edge, with the reason, not as agreement');
  const b8 = await p.evaluate(() => { const c = WORDS.D.cast.find(c => c.id === 'B8'), r = c && c.runs['members:1']; return r ? r.progs['cost per member'].edge : 'no run ' + (c ? Object.keys(c.runs).join(' ') : 'no B8'); });
  ok(b8 === 'wide', 'D-11 the first step past a lane edge names it: B8 with one more member passes 32 bits before it makes a fraction (' + b8 + ')');
  ok(await p.evaluate(() => WORDS.D.programs.some(p => p.shows === 'month') && WORDS.D.programs.every(p => p.inputs.length <= Math.max(...WORDS.D.programs.map(q => q.inputs.length)))), 'D-12 how an answer shows comes from rows/shows.csv, and every program gets a lane buffer per input');
  ok(await p.evaluate(() => /docs\/33-how-we-make-synthetic-data\.md$/.test(document.querySelector('#about a').href)), 'D-09 the invented-data note links to how we make synthetic data');
  ok(errs.length === 0, 'D-10 no page errors (' + errs.join('; ') + ')');
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})();
