// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Derpy Home in a browser: `node test_page.js` (needs Playwright; CHROME=/path/to/chrome to use a local one,
// --shot DIR to save screenshots of both looks). Exits non-zero on any failure.
'use strict';
const { chromium } = require('playwright'), path = require('path'), fs = require('fs'), http = require('http');
const ROOT = path.join(__dirname, '..', '..');
let n = 0; const failed = [];
const check = (name, cond) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name); } };
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.csv': 'text/csv', '.md': 'text/markdown' };
const server = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'text/plain' }); fs.createReadStream(f).pipe(r); });
const shotDir = (i => i > 0 ? process.argv[i + 1] : null)(process.argv.indexOf('--shot'));
const W = (() => { const s = fs.readFileSync(path.join(__dirname, 'window_rows.js'), 'utf8'); return JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf(';'))); })();

(async () => {
  await new Promise(r => server.listen(0, r));
  const url = `http://localhost:${server.address().port}/modules/home-window/index.html`;
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const open = async (opt) => {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: (opt && opt.reduced) ? 'reduce' : 'no-preference' });
    if (opt && opt.noGL) await ctx.addInitScript(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { return /webgl/.test(k) ? null : g.call(this, k, o); }; });
    if (opt && opt.profile) await ctx.addInitScript(p => localStorage.setItem('dh.profile', p), opt.profile);
    const page = await ctx.newPage(), errs = [];
    page.on('pageerror', e => errs.push(e.message)); page.on('console', m => { if (m.type() === 'error' && !/404|Failed to load/.test(m.text())) errs.push(m.text()); });
    await page.goto(url);
    const up = await page.waitForFunction(() => window.DH, null, { timeout: 15000 }).then(() => true, () => false);
    check('the window comes up' + (opt && opt.profile ? ' (' + opt.profile + ')' : ''), up || console.log(errs));
    if (!up) throw new Error('the window never came up: ' + errs.join(' | '));
    await page.waitForTimeout(400);
    return { page, ctx, errs };
  };
  const toast = page => page.evaluate(() => [...document.querySelectorAll('.toast')].map(t => t.textContent).join(' | '));

  // ---- the team's grounds, Midway look
  let { page, ctx, errs } = await open({ profile: 'team' });
  check('loads with no errors', errs.length === 0 || console.log(errs));
  check('map lights on the GPU (WebGL2)', await page.evaluate(() => document.documentElement.dataset.gpu) === 'webgl2');
  check('the lights loop while the page is still', await page.evaluate(() => DH.GLX.running()));
  check('every ride has a place on the map', await page.$$eval('#map [data-kind="ride"]', e => e.length) === W.rides.length);
  check('every Brain Carnival part is reachable as a ride', W.parts.every(p => W.rides.some(r => r.part === p)));
  check('six tabs on the rail', await page.$$eval('#tabs .tab', e => e.length) === W.tabs.length);
  check('fairground: nothing locked', await page.$$eval('#tabs .tab.locked', e => e.length) === 0);
  check('the Green sits in the middle with you', await page.evaluate(() => { const a = document.querySelector('#map [data-id="you"] circle').getAttribute('cx'), b = document.querySelector('#map [data-id="green"] circle').getAttribute('cx'); return a === b; }));
  // busters
  const over = await page.$eval('#map [data-id="chatgpt"] .ring', e => ({ pct: e.dataset.pct, dash: e.getAttribute('stroke-dasharray').split(' ').map(Number), r: +e.getAttribute('r') }));
  check('buster over-window: says over, never draws past the circle', over.pct === '104' && over.dash[0] <= 2 * Math.PI * over.r + .01 && await page.$eval('#map [data-id="chatgpt"]', e => e.textContent.includes('over')));
  check('buster stale-meter: drawn as old', await page.$eval('#map [data-id="fable"] .ring', e => e.dataset.stale === '1' && e.classList.contains('stale')));
  await page.keyboard.press('2'); await page.waitForTimeout(350);
  const usage = await page.$eval('#panel', e => e.textContent);
  check('buster mixed-units: seconds stay seconds', /seconds/.test(usage));
  check('buster local-no-window: local models say no window', /no window, runs here/.test(usage));
  check('stale meter labelled with its age', /last read 3\d h ago|last read 2 days ago/.test(usage));
  check('asleep AIs are not told to spend', !/Spend before it resets:[^.]*BEAST-Claude/.test(usage));
  check('energy beside tokens for a token meter (modules/green)', /Wh today \(F01/.test(usage));
  check('weekly games from the real cloud-trials rows', /This week's games/.test(usage) && /\d+\/\d+/.test(usage));
  check('invented rows link to how we make synthetic data', await page.$$eval('a.inv', e => e.length > 0 && e.every(a => /33-how-we-make-synthetic-data/.test(a.href))));
  check('usage tab lights the rings layer', await page.evaluate(() => DH.S.layers.has('rings')));
  await page.keyboard.press('3'); await page.waitForTimeout(350);
  const work = await page.$eval('#panel', e => e.textContent);
  check('buster absent-owner: owner asleep is flagged', /Owner asleep: Tableau Desktop click counts/.test(work));
  // the gate: the Tasks module's own moves
  await page.evaluate(() => DH.assign('w1', 'codex')); await page.waitForTimeout(150);
  check('gate refuses taking a claim from its awake owner, with the reason', /only the owner lets a claim go/.test(await toast(page)));
  await page.evaluate(() => DH.assign('w2', 'beast-claude')); await page.waitForTimeout(150);
  check('gate refuses handing work to an asleep AI', /asleep/.test(await toast(page)));
  // drag a ticket from the panel onto an AI on the map
  await page.dragAndDrop('#panel [data-kind="task"][data-id="w2"]', '#map [data-kind="agent"][data-id="antigravity"]');
  await page.waitForTimeout(250);
  check('drag and drop onto the map claims through the gate', await page.evaluate(() => DH.PS().work.find(w => w.item === 'w2').owner === 'antigravity' && DH.PS().work.find(w => w.item === 'w2').status === 'claimed'));
  check('a ticket appears beside its new owner', await page.$$eval('#map [data-id="antigravity"] .ticket', e => e.length) >= 2);
  await page.evaluate(() => DH.doVerb('handoff', 'agent', 'beast-claude')); await page.waitForTimeout(150);
  check('hand-off returns an asleep owner\'s claim to Up for grabs (P31)', await page.evaluate(() => DH.PS().work.find(w => w.item === 'w4').status === 'open'));
  // one action list: the same verbs on right-click, in a ring
  const agentVerbs = W.verbs.filter(v => v.applies_to.split(' ').includes('agent')).length;
  let box = await page.$eval('#map [data-id="codex"]', e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; });
  await page.mouse.click(box[0], box[1], { button: 'right' }); await page.waitForTimeout(250);
  check('right-click on an AI: a ring of every agent verb', await page.$eval('#menu', e => e.className) === 'ring' && await page.$$eval('#menu button', e => e.length) === agentVerbs);
  await page.keyboard.press('Escape');
  await page.mouse.move(box[0], box[1]); await page.waitForTimeout(150);
  check('the tooltip describes the object and counts the same list', await page.$eval('#tip', (e, k) => !e.hidden && e.textContent.includes('right-click for all ' + k) && /box/.test(e.textContent), agentVerbs));
  // talk: ask the room; answers side by side
  await page.keyboard.press('Escape'); await page.keyboard.press('1'); await page.waitForTimeout(300);
  check('buster orphan-reply: arrived on its own', await page.evaluate(() => { DH.S.thread = 't3'; DH.openTab('talk'); return /arrived on its own/.test(document.querySelector('#panel').textContent); }));
  await page.evaluate(() => { DH.S.room = new Set(['savant', 'codex', 'beast-claude']); DH.S.thread = null; });
  await page.evaluate(() => DH.sendMsg('What should we try first?', false)); await page.waitForTimeout(1800);
  const talk = await page.$eval('#panel', e => e.textContent);
  check('asking the room: answers side by side', /answers side by side/.test(talk));
  check('an asleep AI says so instead of pretending to answer', /BEAST-Claude is asleep; nothing was sent/.test(talk));
  check('demo replies say they are demo replies', /Demo reply/.test(talk));
  // keyboard
  await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
  await page.focus('#map [data-id="savant"]'); await page.keyboard.press('t'); await page.waitForTimeout(200);
  check('a focused AI takes its verb key (T talks)', await page.evaluate(() => DH.S.tab === 'talk' && DH.S.room.has('savant') && DH.S.room.size === 1));
  await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
  await page.keyboard.press('4'); await page.waitForTimeout(250);
  check('number keys open tabs (4 = Carnival)', await page.evaluate(() => DH.S.tab === 'carnival'));
  check('the Carnival lists every ride with where it lives', await page.$$eval('#panel [data-kind="ride"]', e => e.length) === W.rides.length && await page.$$eval('#panel .lives', e => e.every(x => x.children.length > 0)));
  // Studio: the window hands rows to the suite
  await page.keyboard.press('2'); await page.waitForTimeout(250);
  const [popup] = await Promise.all([ctx.waitForEvent('page'), page.click('text=Open usage in Studio')]);
  await popup.waitForLoadState('load'); await popup.waitForTimeout(1500);
  check('Open in Studio: the suite opens on the handed rows', /ds=own-derpy-home-usage/.test(popup.url()) && await popup.evaluate(() => (document.body.textContent || '').includes('Derpy Home usage')));
  await popup.close();
  // sound is off until asked, and remembered
  check('sound starts off', await page.$eval('#sound', e => e.getAttribute('aria-pressed')) === 'false');
  await page.click('#sound');
  check('sound switch is remembered', await page.evaluate(() => localStorage.getItem('derpy-sound')) === 'on');
  if (shotDir) await page.screenshot({ path: path.join(shotDir, 'midway.png') });

  // ---- the Ledger look: different stage, rail and menu, same rows
  await page.click('#looks button:nth-child(2)'); await page.waitForTimeout(400);
  check('Ledger draws lanes, not the grounds', await page.$$eval('#map [data-kind="agent"]', e => e.length) === W.agents.filter(a => a.profile === 'team').length && await page.evaluate(() => getComputedStyle(document.querySelector('#gl')).display) === 'none');
  check('Ledger keeps every ride (the strip along the bottom)', await page.$$eval('#map [data-kind="ride"]', e => e.length) === W.rides.length);
  await page.keyboard.press('3'); await page.waitForTimeout(300);
  check('Ledger rail is an accordion', await page.$$eval('#panel details', e => e.length) === W.tabs.length);
  box = await page.$eval('#panel [data-kind="task"]', e => { const r = e.getBoundingClientRect(); return [r.x + 30, r.y + 10]; });
  await page.mouse.click(box[0], box[1], { button: 'right' }); await page.waitForTimeout(200);
  check('Ledger right-click is a plain list of the same task verbs', await page.$eval('#menu', e => e.className) === 'list' && await page.$$eval('#menu button', e => e.length) === W.verbs.filter(v => v.applies_to.split(' ').includes('task')).length);
  check('gated moves are greyed with their reason', await page.$$eval('#menu button[aria-disabled="true"]', e => e.length > 0 && e.every(b => b.title.length > 4)));
  await page.keyboard.press('Escape');
  const contrast = await page.evaluate(() => { const c = s => s.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number).map(v => v / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
    const L = a => .2126 * a[0] + .7152 * a[1] + .0722 * a[2], b = getComputedStyle(document.body); const x = L(c(b.color)), y = L(c(b.backgroundColor)); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); });
  check('Ledger body text contrast at least 7:1', contrast >= 7);
  if (shotDir) await page.screenshot({ path: path.join(shotDir, 'ledger.png') });
  await ctx.close();

  // ---- day three: the grounds start small and grow as you use them
  ({ page, ctx, errs } = await open({ profile: 'starter' }));
  await page.evaluate(() => localStorage.removeItem('dh.p.starter'));
  check('day three starts as a tent', /tent/i.test(await page.$eval('#growchip', e => e.textContent)));
  check('day one opens at most three tabs', await page.$$eval('#tabs .tab:not(.locked)', e => e.length) <= 3);
  check('unopened rides are empty lots', await page.$$eval('#map .lot', e => e.length) > 10);
  check('buster held-row: a hold reads as a question back', W.talk.some(t => t.profile === 'starter' && /held that row/.test(t.text)));
  const lots0 = await page.$$eval('#map .lot', e => e.length);
  await page.evaluate(async () => { DH.S.room = new Set(['claude']); await DH.sendMsg('one more', false); await DH.sendMsg('and another', false); });
  await page.waitForTimeout(1200);
  check('asking grows the grounds into a stall', /stall/i.test(await page.$eval('#growchip', e => e.textContent)) && /grew/.test(await toast(page)));
  check('growing opens Usage and Work', await page.$$eval('#tabs .tab:not(.locked)', e => e.map(t => t.dataset.id)).then(ids => ids.includes('usage') && ids.includes('work')));
  check('growing fills empty lots with rides', await page.$$eval('#map .lot', e => e.length) < lots0);
  await page.click('#tabs .tab[data-id="backstage"]', { timeout: 5000 }).catch(() => {}); await page.waitForTimeout(250);
  check('a locked tab says when it opens and can open now', /opens when your grounds grow/.test(await page.$eval('#panel', e => e.textContent)));
  const openNow = await page.$('#panel >> text=Open it now'); if (openNow) await openNow.click(); await page.waitForTimeout(250);
  check('open it now: nothing is ever locked away', await page.$$eval('#tabs .tab[data-id="backstage"].locked', e => e.length) === 0);
  await page.keyboard.press('Escape');
  check('no errors while growing', errs.length === 0 || console.log(errs));
  await ctx.close();

  // ---- reduced motion: one still frame, no loop
  ({ page, ctx, errs } = await open({ profile: 'team', reduced: true }));
  await page.waitForTimeout(300);
  check('reduced motion: the lights hold still (no animation loop)', !(await page.evaluate(() => DH.GLX.running())));
  check('reduced motion: the lights are still drawn', await page.evaluate(() => DH.GLX.stats().scene && DH.GLX.stats().scene.glows > 0));
  await ctx.close();

  // ---- no WebGL: the simplified lights on a 2D canvas
  ({ page, ctx, errs } = await open({ profile: 'team', noGL: true }));
  await page.waitForTimeout(500);
  check('without a GPU the lights fall back to a 2D canvas', await page.evaluate(() => document.documentElement.dataset.gpu) === 'canvas');
  check('the fallback still draws lights', await page.evaluate(() => { const c = document.querySelector('#gl'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let k = 0; for (let i = 3; i < d.length; i += 4 * 97) if (d[i] > 0) k++; return k > 50; }));
  check('no errors without a GPU', errs.length === 0 || console.log(errs));
  await ctx.close();

  await browser.close(); server.close();
  console.log(`${n - failed.length}/${n} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => {
  // a page step that stops after checks have run is a failed check, not a broken suite;
  // with no check run yet it stays a crash (the page or the harness never came up)
  console.error(e);
  if (n > 0) { console.log('FAIL', 'stopped after ' + n + ' checks: ' + String(e && e.message || e).split('\n')[0]); process.exit(1); }
  process.exit(2);
});
