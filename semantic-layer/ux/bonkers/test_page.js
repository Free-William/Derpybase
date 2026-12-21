// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// The page in a real browser: node test_page.js <bonkers.html> '<expected sums as JSON>'  (run by test_bonkers.py)
// Each check names what a broken page would do instead.
let chromium;
try { chromium = require('playwright').chromium; } catch (e) {
  try { chromium = require(require('child_process').execSync('npm root -g').toString().trim() + '/playwright').chromium; } catch (e2) { console.log('SKIP playwright not installed'); process.exit(0); }
}
const [page, expectJson] = process.argv.slice(2), expect = JSON.parse(expectJson || '{}');
const fails = [];
const ok = (cond, what) => { if (!cond) fails.push(what); };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({viewport: {width: 1440, height: 860}, acceptDownloads: true});
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + page);
  await p.waitForFunction(() => document.documentElement.dataset.ready === '1', null, {timeout: 60000});
  const E = (f, a) => p.evaluate(f, a);
  // the page's own sums equal DuckDB's
  const steps = await E(() => { const B = BONKERS; let s = 0; for (let i = 0; i < B.T.steps.n; i++) s += B.T.steps.steps[i]; return s; });
  ok(steps === expect.steps, `steps total ${steps} != ${expect.steps} (columns decoded wrong)`);
  const edIn = await E(() => { const B = BONKERS; const S = i => B.T.steps; const set = window.BONKERS_DATA.dicts.setting; const ed = set.indexOf('ed'), ip = set.indexOf('inpatient');
    const f = B.compile({link: {a: ed, b: ip, kind: 'in'}}); const v = B.scan(B.T.procs, f, 'lines', 1, () => 0); return v[0]; });
  ok(edIn === expect.ed_inpatient, `ED->hospital lines ${edIn} != ${expect.ed_inpatient} (link filter wrong)`);
  // clicking a flow link re-scopes the map
  const before = await E(() => BONKERS.net().tot);
  const link = await E(() => { const set = window.BONKERS_DATA.dicts.setting; return `#flow .link[data-a="${set.indexOf('ed')}"][data-b="${set.indexOf('inpatient')}"]`; });
  await p.click(link, {force: true}); await p.waitForTimeout(300);
  const after = await E(() => ({tot: BONKERS.net().tot, link: BONKERS.st.link, cap: document.querySelector('#netcap').textContent}));
  ok(after.link && after.link.kind === 'in', 'a link click sets the link filter');
  ok(after.tot < before && after.tot > 0, `the map shrinks to that move's care (${before} -> ${after.tot})`);
  ok(/Emergency dept → Hospital stay/.test(after.cap), 'the map says whose care it shows');
  // hover a map node: a tooltip with charts; clicking a bar inside it adds a filter
  const nd = await p.$('#net .nd.dx'); const bb = await nd.boundingBox();
  await p.mouse.move(bb.x + bb.width / 2, bb.y + bb.height / 2); await p.waitForTimeout(250);
  ok(await E(() => document.querySelector('#tip').classList.contains('show')), 'hover shows the tooltip');
  ok(await E(() => document.querySelectorAll('#tip svg.spark').length === 1 && document.querySelectorAll('#tip .bar').length > 1), 'the tooltip holds a sparkline and bars');
  const chips0 = await E(() => document.querySelectorAll('#chips .chip').length);
  await p.click('#tip .bar'); await p.waitForTimeout(250);
  ok(await E(() => document.querySelectorAll('#chips .chip').length) === chips0 + 1, 'a bar in a tooltip is a filter');
  // drag across a tooltip's sparkline: picks years
  const nd2 = await p.$('#net .nd'); const b2 = await nd2.boundingBox();
  await p.mouse.move(b2.x + b2.width / 2, b2.y + b2.height / 2); await p.waitForTimeout(250);
  const sp = await p.$('#tip svg.spark'), sb = await sp.boundingBox();
  await p.mouse.move(sb.x + sb.width * 0.5, sb.y + 20); await p.mouse.down(); await p.mouse.move(sb.x + sb.width * 0.8, sb.y + 20, {steps: 5}); await p.mouse.up();
  await p.waitForTimeout(250);
  const y = await E(() => BONKERS.st.y); const Y = await E(() => window.BONKERS_DATA.dicts.year);
  ok(y[0] > Y[0] && y[1] < Y[Y.length - 1] && y[1] - y[0] > 10, `dragging a sparkline picks years (${y})`);
  // undo walks back one pick at a time
  await p.mouse.move(5, 5); await p.waitForTimeout(450); await p.keyboard.press('z'); await p.waitForTimeout(150);
  ok((await E(() => BONKERS.st.y))[0] === Y[0], 'z undoes the last pick');
  // keyboard on the timeline: Shift+arrows stretch a range, Enter picks it
  await p.focus('#tl'); for (let i = 0; i < 3; i++) await p.keyboard.press('PageUp');
  await p.keyboard.down('Shift'); for (let i = 0; i < 2; i++) await p.keyboard.press('PageUp'); await p.keyboard.up('Shift');
  await p.keyboard.press('Enter'); await p.waitForTimeout(150);
  const ky = await E(() => BONKERS.st.y);
  ok(ky[0] === Y[0] + 30 && ky[1] === Y[0] + 50, `the keyboard picks a year range on the timeline (${ky})`);
  await p.keyboard.press('z'); await p.waitForTimeout(100);
  // keyboard: focus a flow node and press Enter
  const edSel = await E(() => `#flow .node[data-n="${window.BONKERS_DATA.dicts.setting.indexOf('ed')}"]`);
  await p.focus(edSel); await p.keyboard.press('Enter'); await p.waitForTimeout(200);
  ok(await E(() => BONKERS.st.setting === window.BONKERS_DATA.dicts.setting.indexOf('ed')), 'Enter on a focused setting picks it');
  await p.focus('#flow .node[data-n="0"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(100);
  ok(await E(() => BONKERS.st.setting === window.BONKERS_DATA.dicts.setting.indexOf('ed') && !!document.querySelector('.say')), 'Home is refused with a note, not turned into an empty map');
  await p.click('#chips [data-clear]'); await p.waitForTimeout(200);
  ok(await E(() => BONKERS.st.setting === -1 && !BONKERS.st.dx.size && !BONKERS.st.px.size), 'Clear all clears');
  // the other look moves tooltips into a dock
  await p.click('[data-panel="look"]'); await p.click('#panel [data-look="notebook"]'); await p.waitForTimeout(200);
  await p.keyboard.press('Escape');
  const nd3 = await p.$('#net .nd'); const b3 = await nd3.boundingBox(); await p.mouse.move(b3.x + b3.width / 2, b3.y + b3.height / 2); await p.waitForTimeout(300);
  ok(await E(() => document.querySelector('#tip').classList.contains('dock')), 'notebook look docks the tooltip');
  // Gephi export
  await p.mouse.move(5, 5); await p.click('[data-panel="exp"]');
  const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#gexf')]);
  const text = require('fs').readFileSync(await dl.path(), 'utf8');
  ok(/<gexf[\s\S]*<node [\s\S]*viz:position[\s\S]*<edge /.test(text), 'the .gexf has nodes, positions and edges');
  ok(errs.length === 0, 'no page errors: ' + errs.join(' | '));
  await b.close();
  if (fails.length) { console.log('FAIL\n' + fails.join('\n')); process.exit(1); }
  console.log('ok: all browser checks pass');
})().catch(e => { console.log('FAIL', e.stack, fails); process.exit(1); });
