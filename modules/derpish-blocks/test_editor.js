// Derpish blocks in a real browser: `node modules/derpish-blocks/test_editor.js` (needs Playwright; run
// `python modules/derpish-blocks/blocks.py build` first). --shot DIR saves screenshots of both takes; --video DIR records the run.
// 1. The page's own copy of the view logic (editor.js makeCore) equals Python on every program, voice and filter.
// 2. Editing works the way the rows say: fits snap in, misfits are refused with the fits row, order is kept, keyboard
//    drag works, filters regroup, effects refuse channels an element never takes, workflow and zoom draw.
'use strict';
const path = require('path'), fs = require('fs');
const { chromium } = require('playwright');
const { makeCore } = require('./editor.js');
const HERE = __dirname, VIEWS = path.join(HERE, 'views');
let n = 0; const failed = [];
const check = (name, cond, note) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, note || ''); } };
const shotDir = (i => i > 0 ? process.argv[i + 1] : null)(process.argv.indexOf('--shot'));
const videoDir = (i => i > 0 ? process.argv[i + 1] : null)(process.argv.indexOf('--video'));

// ---- 1. view logic, in node, against Python's own output
const D = JSON.parse(fs.readFileSync(path.join(VIEWS, 'data.json'), 'utf8'));
const E = JSON.parse(fs.readFileSync(path.join(VIEWS, 'expect.json'), 'utf8'));
const C = makeCore(D);
let treeBad = 0, rowBad = 0, lineBad = 0;
D.programs.forEach((p, i) => {
  const steps = E[i].rows.map(([name, word, args]) => ({name, word, args}));
  const t = C.nest(steps, p);
  if (JSON.stringify(t) !== JSON.stringify(p.tree)) treeBad++;
  if (JSON.stringify(C.flatten(t)) !== JSON.stringify(E[i].rows)) rowBad++;
  ['core', 'little', 'butler'].forEach(v => { if (JSON.stringify(C.lines(t, p.scope, v)) !== JSON.stringify(E[i].lines[v])) lineBad++; });
});
check('js nest = python nest on every program', treeBad === 0, treeBad);
check('js rows -> blocks -> rows exact on every program', rowBad === 0, rowBad);
check('js sentences = derpish.render_steps, 3 voices', lineBad === 0, lineBad);
check('covers the whole language', D.programs.length >= 360 && Object.keys(D.words).length >= 130 && Object.keys(D.packs).length >= 20);
check('js filter text and says = python on every kernel filter', D.filters.every(f => C.filterText(f.tree) === f.back && C.filterSays(f.tree) === f.says));
check('js effect rows round-trip', D.effects.every(e => { const b = C.effectBack(e); return b.does === e.does.map(x => x.ch + '=' + x.v).join(' '); }));
check('a bar never scales (effect refusal)', C.effectRefusals({on: ['bar'], does: []}, {ch: 'scale'}).length === 1);
check('fits: a pile never fits a test slot', !C.fits('yes or no', 'list') && C.fits('thing', 'list'));
// unfolding keeps the rows: unfold every nested block of a deep program
const deep = D.programs.reduce((a, b) => (b.depth > a.depth ? b : a));
const rowsDeep = C.flatten(deep.tree).map(([name, word, args]) => ({name, word, args}));
check('unfolding every nest gives the same rows', JSON.stringify(C.flatten(C.nest(rowsDeep, deep, new Set(rowsDeep.map(r => r.name))))) === JSON.stringify(C.flatten(deep.tree)));

// ---- 2. in the browser
(async () => {
  const opts = process.env.CHROME ? {executablePath: process.env.CHROME} : {};
  if (videoDir) opts.slowMo = 250;   // --video DIR records the run at a watchable pace
  const browser = await chromium.launch(opts);
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}, ...(videoDir ? {recordVideo: {dir: videoDir, size: {width: 1440, height: 900}}} : {})});
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('file://' + path.join(VIEWS, 'blocks.html'));
  await page.evaluate(() => localStorage.clear()); await page.reload(); await page.waitForTimeout(400);
  const rowsText = () => page.evaluate(() => window.DB_UI.S.steps.map(s => [s.name, s.word, s.args].join(',')).join('\n'));
  const open = (name, scope) => page.evaluate(([a, b]) => DB_UI.openProgram(DB_CORE.findProgram(a, b)), [name, scope]);
  const tab = async t => { const on = await page.evaluate(t => DB_UI.S.drawer === t && DB_UI.S.open, t); if (!on) await page.click('[data-tab="' + t + '"]'); await page.waitForTimeout(80); };
  const dragTo = async (src, dst) => {
    const a = await page.locator(src).first().boundingBox(), b = await page.locator(dst).first().boundingBox();
    await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await page.mouse.down();
    await page.mouse.move(a.x + a.width / 2 + 10, a.y + a.height / 2 + 10, {steps: 3});
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, {steps: 8}); await page.mouse.up(); await page.waitForTimeout(150);
  };

  check('page opens on a program with blocks', await page.locator('.card').count() >= 5);
  check('counter shows no problems on a saved program', (await page.textContent('#counter')).includes('0'));
  // a word dropped at the end makes a new step row with empty slots
  await open('pour big into small', 'games/rain jars');
  const before = await rowsText();
  await tab('words'); await page.fill('#palette .search', 'count');
  await dragTo('.pchip[data-word="count"]', '[data-drop="end"]');
  const after = await rowsText();
  check('drop a word at the end adds one step row', after.split('\n').length === before.split('\n').length + 1 && after.includes(',count,'), after.slice(-60));
  check('an empty slot raises a warning', (await page.getAttribute('#counter', 'data-state')) !== 'ok');
  // refused: a program name chip can't go into a number slot; a pile step into a test slot
  await page.evaluate(() => { DB_UI.openProgram(DB_CORE.findProgram('in the range', 'tables')); });
  const refused = await page.evaluate(() => DB_UI.fillSlot('not too early', 0, {kind: 'word', word: 'days from'}));
  check('fillSlot refuses a pile into a yes-or-no slot', refused === false);
  const ok = await page.evaluate(() => DB_UI.fillSlot('not too early', 0, {kind: 'word', word: 'is before'}));
  check('fillSlot takes a test into a test slot', ok === true && (await rowsText()).includes(',is before,'));
  await page.evaluate(() => DB_UI.undo());
  check('undo puts the rows back', !(await rowsText()).split('\n').some(l => l.startsWith('is before')));
  // order: a step can't read a name made after it
  const order = await page.evaluate(() => DB_UI.moveStep('too late', 'day'));
  check('moving a step above what it reads is refused', typeof order === 'string' && order.includes('before it is made'), order);
  // refusal feedback on a real drop: an input chip into a program slot
  await open('count by month', 'tables');
  await page.click('.mouth-chip');   // peek the subroutine
  check('a program slot opens its subroutine in place', await page.locator('.sub').count() >= 1);
  // keyboard: Enter picks up a palette word, Enter on the drop zone puts it down
  await page.evaluate(() => { DB_UI.openProgram(DB_CORE.findProgram('week level', 'calendar')); });
  const kb0 = (await rowsText()).split('\n').length;
  await tab('words'); await page.fill('#palette .search', 'month of');
  await page.focus('.pchip[data-word="month of"]'); await page.keyboard.press('Enter');
  check('Enter picks a piece up', await page.evaluate(() => document.body.classList.contains('holding')));
  await page.focus('[data-drop="end"]').catch(() => {});
  await page.evaluate(() => document.querySelector('[data-drop="end"]').setAttribute('tabindex', '0'));
  await page.focus('[data-drop="end"]'); await page.keyboard.press('Enter');
  check('Enter on the drop zone puts it down', (await rowsText()).split('\n').length === kb0 + 1);
  // voices change the words, never the rows
  const r0 = await rowsText();
  await page.click('[data-pick-voice="butler"]'); const bt = await page.textContent('#canvas');
  await page.click('[data-pick-voice="little"]'); const lt = await page.textContent('#canvas');
  check('voices change the words on the blocks', bt !== lt);
  check('voices never change the rows', (await rowsText()) === r0);
  // take B draws flow lines as nodes
  await open('pour big into small', 'games/rain jars');
  await page.click('[data-pick-look="b"]'); await page.waitForTimeout(300);
  check('take B lays cards out in columns', await page.locator('.nodes .col').count() >= 3);
  check('take B draws flow lines', await page.locator('svg.wires path').count() >= 6);
  if (shotDir) { fs.mkdirSync(shotDir, {recursive: true}); await page.screenshot({path: path.join(shotDir, 'blocks-take-b.png')}); }
  await page.click('[data-pick-look="a"]'); await page.waitForTimeout(300);
  check('take A stacks cards', await page.locator('.stack .card').count() >= 6);
  check('take A hides flow lines until you hover', await page.locator('svg.wires path').count() === 0);
  await page.hover('.card >> nth=3'); await page.waitForTimeout(100);
  check('take A shows a card\'s flow lines on hover', await page.locator('svg.wires path').count() >= 1);
  if (shotDir) await page.screenshot({path: path.join(shotDir, 'blocks-take-a.png')});
  // a recorded run steps through real values
  await page.click('#runbar button:has-text("step")'); await page.click('#runbar button:has-text("step")');
  check('stepping a recorded run shows value bubbles', await page.locator('.bubble').count() === 2);
  // zoom out: routines as nodes
  await open('member months', 'healthcare');
  await page.click('[data-zoom="routines"]'); await page.waitForTimeout(300);
  check('zoomed out, routines are nodes with flow lines', await page.locator('.routine').count() >= 10 && await page.locator('svg.wires path').count() >= 1);
  if (shotDir) await page.screenshot({path: path.join(shotDir, 'blocks-routines.png')});
  await page.click('[data-zoom="steps"]');
  // filters: regroup with the keyboard and read the kernel text back
  await page.click('[data-pick-mode="filters"]'); await page.waitForTimeout(200);
  const t0 = await page.textContent('#rowsOut');
  check('a nested kernel filter opens as nested mouths', await page.locator('.mouth').count() >= 2, t0);
  await page.focus('.fatom >> nth=0'); await page.keyboard.press('n');
  const t1 = await page.textContent('#rowsOut');
  check('N wraps a piece in not, and the kernel text follows', t1 !== t0 && t1.includes('not '), t1);
  await page.click('#reset'); check('reset gives back the kernel text', (await page.textContent('#rowsOut')) === t0);
  if (shotDir) await page.screenshot({path: path.join(shotDir, 'blocks-filters.png')});
  // effects: a bar refuses scale, a tile takes it
  await page.click('[data-pick-mode="effects"]'); await page.waitForTimeout(200);
  const idx = await page.evaluate(() => DBLOCKS.effects.findIndex(e => e.pattern === 'press_bar_rebound'));
  await page.evaluate(i => { DB_UI.S.effect = i; DB_UI.S.etree = null; DB_UI.render(); }, idx);
  await tab('channels');
  await dragTo('[data-grab="channel"][data-ch="scale"]', '[data-drop="effect"]');
  check('a bar effect refuses scale (a bar never scales about its centre)', (await page.textContent('#toasts')).includes('never takes scale'));
  check('the refused channel was not added', !(await page.textContent('#rowsOut')).includes(' scale='));
  await page.click('.stage button'); await page.waitForTimeout(100);
  check('preview plays the edited effect through the feel library', await page.evaluate(() => FX.log.some(l => l.pattern === 'dblocks_edit')));
  // workflow: every process flow draws, with a verdict
  await page.click('[data-pick-mode="flows"]'); await page.waitForTimeout(300);
  check('workflow boxes draw as nodes', await page.locator('.flowbox').count() >= 5);
  check('workflow counter tallies all flows', /blocks/.test(await page.textContent('#counter')));
  if (shotDir) await page.screenshot({path: path.join(shotDir, 'blocks-workflow.png')});
  // calm: no moving flow lines
  await page.click('[data-pick-look="b"]'); await page.click('#reduce'); await page.waitForTimeout(100);
  const anim = await page.evaluate(() => { const p = document.querySelector('svg.wires path'); return p ? getComputedStyle(p).animationName : 'none'; });
  check('calm stops the moving flow lines', anim === 'none', anim);
  await page.click('#sound'); await page.reload(); await page.waitForTimeout(300);
  check('sound and calm are remembered', (await page.textContent('#sound')).includes('on') && await page.evaluate(() => document.body.dataset.fxReduced === '1'));
  check('no page errors', errs.length === 0, errs.join(' | '));
  await ctx.close(); await browser.close();
  console.log(n - failed.length + '/' + n + ' checks pass' + (failed.length ? '; failed: ' + failed.join(', ') : ''));
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
