// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rowyard, checked in a real browser on the built page. It builds the page first (and checks that bad rows stop the
// build), then plays: belts by dragging, a sentence reworded through its controls, a word defined from the holding
// yard, a proposal typed in plain words and approved, the right-click menu, the keyboard, undo and replay, the build
// exported as rows and read back. Sound stays off (and no audio starts) until asked for; less motion stops the
// animation; a phone gets no sideways scroll; and every level's recorded answer wins when loaded as rows.
// Run: node modules/rowyard/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'rowyard.html'), BUILD = path.join(HERE, 'build.py'), C = require('./core.js');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 500) : '')); } };

// ---- 0. the build
const built = spawnSync('python3', [BUILD], {encoding: 'utf-8'});
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes rowyard.html from the rows', built.stdout + built.stderr);
ok(!/solutions/.test(fs.readFileSync(PAGE, 'utf-8').split('window.ROWYARD_ROWS')[1].split('</script>')[0]), 'the answers are not shipped in the page');
function badBuild(table, edit) { const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rowyard-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true});
  const f = path.join(dir, table + '.csv'); fs.writeFileSync(f, edit(fs.readFileSync(f, 'utf-8'))); const out = path.join(dir, 'out.html');
  const r = spawnSync('python3', [BUILD], {encoding: 'utf-8', env: Object.assign({}, process.env, {ROWYARD_ROWS: dir, ROWYARD_OUT: out})}); return {code: r.status, text: r.stdout + r.stderr, wrote: fs.existsSync(out)}; }
for (const [table, edit, says, name] of [
  ['tiles', s => s.replace('first,5,1,gate,E,', 'first,4,1,gate,E,'), /only door/, 'a gate that does not open onto the store'],
  ['tiles', s => s + 'first,9,1,dock,E,kites\n', /x must be/, 'a tile outside the yard'],
  ['tiles', s => s + 'first,2,2,dock,E,crates\n', /crates/, 'a dock with no rows to unload'],
  ['levels', s => s.replace('7,3,belt,1', '7,3,belt|laser,1'), /laser/, 'a level offering a tool that is not a machine'],
  ['orders', s => s + 'first,,9,weight,3\n', /weight/, 'an order for a column the dictionary never defines'],
  ['orders', s => s.replace(/^mind,2,.*\n/mg, ''), /delivery 2/, 'a delivery with no order'],
  ['verbs', s => s + 'sieve,mode,vaporise,zap\n', /zap/, 'a word whose meaning the engine does not have'],
  ['verbs', s => s.replace('picker,pick,earliest,min\n', ''), /two words/, 'a word slot with nothing to choose between'],
  ['machines', s => s.replace('{mode} rows where', '{mood} rows where'), /\{mode\}/, 'a sentence that loses a slot its words belong to'],
  ['source_rows', s => s + 'first,kites,3,9,kite,Late\n', /delivery/, 'a source row for a delivery the level does not have'],
  ['values', s => s + 'colour,teal,teal\n', /swatch/, 'a swatch that is not a colour'],
  ['solutions', s => s + 'first,9,place,2,2,joiner,E,,\n', /does not offer/, 'an answer that uses a tool the level does not offer'],
]) { const r = badBuild(table, edit); ok(r.code !== 0 && !r.wrote && says.test(r.text), 'the build refuses ' + name + ' and names it', r.text); }

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({viewport: {width: 1280, height: 900}});
  await ctx.addInitScript(() => { window.__audio = 0; const A = window.AudioContext; if (A) window.AudioContext = function () { window.__audio++; return new A(); }; });
  const page = await ctx.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto('file://' + PAGE); await page.waitForSelector('.cell');
  const cell = (x, y) => page.locator(`.cell[data-x="${x}"][data-y="${y}"]`);
  const R = fn => page.evaluate(fn);
  const caption = () => page.locator('#caption').textContent();
  const sol = id => C.parseCSV(fs.readFileSync(path.join(HERE, 'rows', 'solutions.csv'), 'utf-8')).filter(s => s.level === id);
  const waitRun = async () => { await page.waitForFunction(() => !window.ROWYARD.S.busy && window.ROWYARD.S.result, null, {timeout: 20000}); };
  const drag = async (from, to) => { const a = await cell(from[0], from[1]).boundingBox(), b = await cell(to[0], to[1]).boundingBox();
    await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2); await page.mouse.down(); await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, {steps: 14}); await page.mouse.up(); };

  // ---- 1. drawn from the rows, at rest
  ok(await page.locator('.lv').count() === 8, 'eight levels listed, from levels.csv');
  ok(await page.locator('#ltitle').textContent() === '1. First delivery', 'it opens on level 1');
  ok(await page.locator('.cell').count() === 21 && await cell(0, 1).evaluate(e => e.classList.contains('dock')) && await cell(6, 1).evaluate(e => e.classList.contains('store')), 'the yard is 7 by 3 with the dock and the store where tiles.csv puts them');
  ok(await page.locator('#order tr').count() === 4 && /Wanted 3 rows/.test(await page.locator('#order .sum').textContent()), 'the order is shown before anything runs');
  ok(await page.locator('#sound').getAttribute('aria-pressed') === 'false' && await R(() => window.__audio) === 0, 'sound starts off and no audio context exists');
  ok(await page.locator('.tool[aria-pressed="true"]').getAttribute('data-tool') === 'belt', 'a level with one tool opens with it in hand');

  // ---- 2. level 1 by hand: drag belts, run, win
  await drag([1, 1], [4, 1]);
  ok(await R(() => Object.keys(window.ROWYARD.state().tiles).length) === 4, 'dragging lays four belts', await R(() => window.ROWYARD.S.log));
  ok(await R(() => window.ROWYARD.S.log.every(e => e.act === 'place' && e.kind === 'belt' && e.dir === 'E')), 'each belt is one edit row pointing the way it was dragged');
  await page.click('#run'); ok(await R(() => window.ROWYARD.S.busy), 'the delivery plays as an animation'); await waitRun();
  ok(await R(() => window.ROWYARD.S.result.won) && /took the delivery/.test(await caption()) && await page.locator('#caption.good').count() === 1, 'the store takes it and says so', await caption());
  ok(await page.locator('.lv.won').count() === 1 && await page.locator('#next').isVisible(), 'the level is ticked and Next level appears');
  ok(await page.locator('#order .st.ok').count() === 3, 'each arrived row is marked against the order');
  await page.locator('#order .linkish').first().click(); ok(/Made from kites row 1/.test(await page.locator('#lineage').textContent()), 'an arrived row names the source row it came from');
  ok(await page.locator('.cell.lit').count() === 7 && await R(() => window.ROWYARD.S.log.length) === 4, 'selecting an arrived row lights the seven squares it passed through and writes no edit row');
  ok(await R(() => window.__audio) === 0, 'still no audio after a whole run with sound off');
  // undo, redo, replay, clear
  await page.keyboard.press('Control+z'); ok(await R(() => Object.keys(window.ROWYARD.state().tiles).length) === 3 && await R(() => window.ROWYARD.S.result) === null, 'Ctrl+Z takes back one edit and clears the old verdict');
  await page.click('#redo'); ok(await R(() => Object.keys(window.ROWYARD.state().tiles).length) === 4, 'Redo puts it back');
  await page.click('#replay'); await page.waitForFunction(() => /Replayed 4 edit rows/.test(document.getElementById('caption').textContent)); ok(await R(() => Object.keys(window.ROWYARD.state().tiles).length) === 4, 'Replay rebuilds the yard from empty, one edit row at a time');
  // keyboard on the board
  await cell(2, 1).focus(); await page.keyboard.press('r'); ok(await R(() => window.ROWYARD.state().tiles['2,1'].dir) === 'S', 'R turns the focused tile');
  await page.keyboard.press('ArrowRight'); ok(await page.evaluate(() => document.activeElement.dataset.x) === '3', 'arrow keys walk the yard');
  await page.keyboard.press('Delete'); ok(await R(() => !window.ROWYARD.state().tiles['3,1']), 'Delete removes the focused tile');
  await page.click('#run'); await waitRun(); ok(!(await R(() => window.ROWYARD.S.result.won)) && /fell off a belt/.test(await caption()) && await page.locator('#caption.bad').count() === 1, 'a belt that leads nowhere is refused, and the caption says rows fell off', await caption());
  await cell(0, 1).focus(); await page.keyboard.press('Delete'); ok(/stays where it is/.test(await caption()) && await cell(0, 1).evaluate(e => e.classList.contains('dock')), 'a fixed tile cannot be removed, and says why');

  // ---- 3. level 2: a sentence reworded through its controls
  await page.locator('.lv').nth(1).click();
  ok(await page.locator('.tool[aria-pressed="true"]').getAttribute('data-tool') === 'select', 'a level with several tools opens on Select');
  await page.keyboard.press('2'); await drag([1, 1], [2, 1]); await page.keyboard.press('3'); ok(await page.locator('.tool[aria-pressed="true"]').getAttribute('data-tool') === 'sieve', 'number keys pick tools');
  await cell(3, 1).hover(); ok(await cell(3, 1).getAttribute('data-ghost') === '▼', 'an empty square shows a ghost of the tool in hand');
  await cell(3, 1).click(); await page.keyboard.press('2'); await drag([4, 1], [5, 1]);
  await cell(3, 1).click();
  ok(await cell(3, 1).evaluate(e => e.classList.contains('unset')), 'a machine with a blank in its sentence is marked');
  ok(await page.locator('#slot-mode').inputValue() === 'drop' && await page.locator('#slot-col option').allTextContents().then(a => a.join()) === 'choose…,kite,colour', 'the sentence offers its words, and the columns that actually arrive', await page.locator('#slot-col option').allTextContents());
  await page.selectOption('#slot-col', 'colour'); ok((await page.locator('#slot-val option').allTextContents()).join() === 'choose…,red,grey,blue,green', 'choosing the column fills the words to match');
  await page.selectOption('#slot-val', 'grey'); ok(/Sieve now reads: drop rows where colour is grey\./.test(await caption()), 'each change is captioned as the new sentence', await caption());
  ok(/in 5 · out 3/.test(await page.locator('.ledger').textContent()) && /dropped 2/.test(await page.locator('.ledger').textContent()), 'the ledger reports in, out and dropped without judging', await page.locator('.ledger').textContent());
  ok(/If it read “keep”: out 2/.test(await page.locator('#preview').textContent()) && await R(() => window.ROWYARD.state().tiles['3,1'].set.mode) === undefined, 'before a word is changed, the sentence shows what the machine would send out under the other word', await page.locator('#preview').textContent());
  await page.click('#run'); await waitRun(); ok(await R(() => window.ROWYARD.S.result.won), 'level 2 is won by hand');
  ok(await cell(3, 1).locator('.badge').textContent() === '5›3', 'after a run each machine wears its in and out count');
  await page.selectOption('#slot-mode', 'keep'); await page.click('#run'); await waitRun();
  ok(!(await R(() => window.ROWYARD.S.result.won)) && await page.locator('#order tr.missing').count() === 3 && await page.locator('#order tr.extra').count() === 2, 'changing one word flips the machine: three missing, two not ordered');

  // ---- 4. level 3: the gate holds an undefined word; defining it changes what passes
  await page.locator('.lv').nth(2).click(); await drag([1, 1], [4, 1]); await page.click('#run'); await waitRun();
  ok(!(await R(() => window.ROWYARD.S.result.won)) && /The gate held 1 row/.test(await caption()), 'the gate holds the row and the caption points at the yard', await caption());
  ok(/"paused" is not a known status/.test(await page.locator('#held').textContent()), 'the holding yard gives the reason');
  await page.locator('#held button').click(); ok(await page.locator('.word.mine').textContent().then(t => /paused/.test(t)), 'defining the word adds it to the dictionary, marked as yours');
  await page.click('#run'); await waitRun(); ok(await R(() => window.ROWYARD.S.result.won), 'with the word defined the same belts win');
  await page.locator('.word.mine button').click(); await page.click('#run'); await waitRun(); ok(!(await R(() => window.ROWYARD.S.result.won)), 'retiring the definition brings the hold back');
  await cell(5, 1).click(); await page.selectOption('#slot-miss', 'refuse the whole delivery'); await page.click('#run'); await waitRun();
  ok(await page.locator('#held .heldrow').count() === 4 && await R(() => window.ROWYARD.S.result.deliveries[0].verdict.got) === 0, 'reword the gate to refuse the whole delivery and nothing is admitted');

  // ---- 5. level 4: say it, see a proposal, approve it
  await page.locator('.lv').nth(3).click(); await page.keyboard.press('2'); await drag([1, 1], [2, 1]);
  await cell(3, 1).click({button: 'right'}); ok(await page.locator('#menu').isVisible() && (await page.locator('#menu button').allTextContents()).join('|') === 'Place a belt here|Place a sieve here|Place a mapper here', 'right-click on an empty square offers the level\'s tools', await page.locator('#menu button').allTextContents());
  await page.locator('#menu button').nth(2).click(); await drag([4, 1], [5, 1]); await cell(3, 1).click();
  await page.fill('#sayit', 'where colour is bleu write blue'); await page.click('.say button');
  ok(await page.locator('.proposal').isVisible() && /where colour is bleu, write blue\./.test(await page.locator('.proposal').textContent()) && await R(() => window.ROWYARD.state().tiles['3,1'].set.col) === undefined, 'typed words become a proposal and nothing is applied yet', await page.locator('.proposal').textContent());
  await page.click('#approve'); ok(await R(() => { const s = window.ROWYARD.state().tiles['3,1'].set; return s.col + s.val + s.to; }) === 'colourbleublue', 'approving writes the words as edit rows');
  await page.click('#run'); await waitRun(); ok(await R(() => window.ROWYARD.S.result.won), 'level 4 is won from a spoken sentence');
  await page.locator('#order .linkish').nth(1).click(); ok(/rewritten in staging/.test(await page.locator('#lineage').textContent()), 'the rewritten row says it was rewritten in staging');
  await page.fill('#sayit', 'make it sparkle'); await page.click('.say button'); ok(/No word in that matched/.test(await page.locator('.proposal').textContent()), 'words the machine does not know are not guessed at');
  await cell(3, 1).click({button: 'right'}); ok((await page.locator('#menu button').allTextContents()).join('|') === 'Read its sentence|Turn it|Remove it', 'right-click on a machine offers read, turn and remove');
  await page.keyboard.press('Escape'); ok(await page.locator('#menu').isHidden(), 'Escape closes the menu');

  // ---- 6. every level's recorded answer, loaded as rows through the page, wins; two-delivery level stops at the surprise
  await page.click('#calm'); ok(await page.locator('#calm').getAttribute('aria-pressed') === 'true', 'less motion can be turned on');
  for (const L of ['first', 'sieve', 'define', 'staging', 'twelve', 'blanks', 'mind', 'count']) {
    await R(`window.ROWYARD.openLevel(window.ROWYARD.M.by.${L})`); await page.locator('#rowsbox summary').click().catch(() => {}); await page.locator('#rowsbox details').evaluate(d => { d.open = true; });
    await page.fill('#csv', C.toCSV(['act', 'x', 'y', 'kind', 'dir', 'key', 'value'], sol(L))); await page.click('#load'); await page.click('#run');
    ok(await R(() => !window.ROWYARD.S.busy && window.ROWYARD.S.result.won), L + ': its answer, pasted in as rows, wins (and with less motion the result is immediate)'); }
  ok(await page.locator('.lv.won').count() === 8, 'all eight levels are ticked');
  await page.fill('#csv', 'act,x,y\nexplode,1,1\n'); await page.click('#load'); ok(/were not loaded/.test(await caption()), 'rows with an unknown act are refused, with the reason');
  await R(() => window.ROWYARD.openLevel(window.ROWYARD.M.by.twelve)); await cell(3, 2).click();
  ok(/in 3 \(shelf 4\) · out 12/.test(await page.locator('.ledger').textContent()) && /made here 9/.test(await page.locator('.ledger b').textContent()), 'the joiner\'s ledger reads in 3, shelf 4, out 12, made here 9', await page.locator('.ledger').textContent());
  ok(/“only the first match”: out 3/.test(await page.locator('#preview').textContent()) && /“keep it with blanks”: out 12/.test(await page.locator('#preview').textContent()), 'the joiner previews both of its other words', await page.locator('#preview').textContent());
  await page.click('#calm');
  await R(() => { const Y = window.ROWYARD; Y.openLevel(Y.M.by.mind); Y.push({act: 'remove', x: 4, y: 2}); Y.push({act: 'place', x: 4, y: 2, kind: 'belt', dir: 'S'}); });
  await page.click('#run'); await waitRun();
  ok(/refused delivery 2, after taking the one before/.test(await caption()) && await page.locator('#dtabs .btn[aria-pressed="true"]').textContent() === 'Delivery 2' && await page.locator('#order tr.extra, #order tr.copied').count() === 1, 'the plain join is taken on delivery 1 and refused on delivery 2, with the extra row shown', await caption());
  ok(await cell(4, 3).locator('.badge.made').textContent() === '3›4', 'the joiner that used to send 3 now wears 3›4');

  // ---- 7. sound on request, remembered; less motion remembered
  await page.click('#sound'); ok(await page.locator('#sound').getAttribute('aria-pressed') === 'true' && await R(() => window.__audio) === 1 && await R(() => window.ROWYARD.audio.destination.channelCount > 0), 'turning sound on makes the one audio context');
  ok(await R(() => JSON.parse(localStorage.getItem('rowyard-v1')).sound) === true, 'the choice is remembered');
  await page.reload(); await page.waitForSelector('.cell'); ok(await page.locator('#sound').getAttribute('aria-pressed') === 'true' && await page.locator('#ltitle').textContent() === '7. The join that changed its mind' && await R(() => window.ROWYARD.S.log.length > 5), 'after a reload the level, the build and the sound choice are still there');
  await page.click('#sound');
  ok(errors.length === 0, 'no page errors', errors);

  // ---- Moving and inspecting a delivery with the playability controls
  await R(() => window.ROWYARD.openLevel(window.ROWYARD.M.by.first));
  await page.locator('.tool[data-tool="select"]').click();
  await drag([1, 1], [1, 0]);
  ok(await R(() => window.ROWYARD.state().tiles['1,0']?.dir === 'E' && !window.ROWYARD.state().tiles['1,1']), 'drag-move preserves the belt direction');
  await page.click('#multi'); await cell(2, 1).click(); await cell(3, 1).click();
  ok(await page.locator('.cell.multi').count() === 2, 'the multi-select toggle marks two tiles');
  await drag([2, 1], [3, 1]);
  ok(/Move blocked/.test(await caption()) && await R(() => window.ROWYARD.S.log.length) === 5, 'an occupied destination blocks the entire group without an edit');
  await drag([2, 1], [2, 2]);
  ok(await R(() => ['2,2', '3,2'].every(k => k in window.ROWYARD.state().tiles) && window.ROWYARD.S.log.at(-1).act === 'move'), 'dragging translates both selected tiles with one edit');
  await page.click('#undo');
  ok(await R(() => ['2,1', '3,1'].every(k => k in window.ROWYARD.state().tiles)), 'one undo restores the group');
  await page.click('#redo');
  ok(await R(() => ['2,2', '3,2'].every(k => k in window.ROWYARD.state().tiles)), 'one redo reapplies the group');
  await page.locator('#rowsbox details').evaluate(d => { d.open = true; });
  const movedCSV = await page.locator('#csv').inputValue();
  await page.click('#clear'); await page.fill('#csv', movedCSV); await page.click('#load');
  ok(await R(() => ['1,0', '2,2', '3,2'].every(k => k in window.ROWYARD.state().tiles)), 'the exported move rows reconstruct the yard');
  await cell(1, 0).focus(); await page.keyboard.press('Alt+ArrowRight');
  ok(await R(() => window.ROWYARD.state().tiles['2,0']?.dir === 'E'), 'keyboard movement uses the same edit');
  if (await page.locator('#multi').getAttribute('aria-pressed') === 'false') await page.click('#multi');
  await cell(2, 2).click(); await cell(3, 2).click();
  await cell(2, 2).focus(); await page.keyboard.press('Delete');
  ok(!(await cell(2, 2).evaluate(c => c.classList.contains('multi'))) && await page.locator('.cell.multi').count() === 1,
    'Delete removes just the deleted tile from the selected group');
  await cell(3, 2).focus(); await page.keyboard.press('Alt+ArrowUp');
  ok(await R(() => '3,1' in window.ROWYARD.state().tiles), 'the surviving selection can still move');
  await page.locator('.tool[data-tool="belt"]').click();
  ok(await page.locator('#multi').getAttribute('aria-pressed') === 'false' && await page.locator('.cell.multi').count() === 0,
    'switching tools clears multi-select');
  const beforeZoom = (await cell(1, 0).boundingBox()).width;
  await page.click('#zoomin');
  ok((await cell(1, 0).boundingBox()).width > beforeZoom, 'Zoom in enlarges the board cells');
  await page.click('#zoomreset');
  ok((await cell(1, 0).boundingBox()).width === beforeZoom, 'Fit restores the default zoom');
  await page.fill('#csv', C.toCSV(['act', 'x', 'y', 'kind', 'dir', 'key', 'value'], sol('first')));
  await page.click('#load');
  await page.click('#step'); await page.waitForTimeout(550);
  ok(await page.locator('#pause').textContent() === 'Resume' && /step 1/.test(await caption()) && await R(() => window.ROWYARD.S.busy), 'Step starts a delivery, advances once and waits');
  await page.click('#step');
  ok(/step 2.+Paused/.test(await caption()), 'Step advances a paused delivery by one more step');
  await page.click('#pause'); await page.click('#pause');
  ok(await page.locator('#pause').textContent() === 'Resume', 'a running delivery can be paused again');
  await page.click('#pause'); await waitRun();
  ok(await R(() => window.ROWYARD.S.result.won), 'resuming produces the same winning verdict');
  await cell(2, 1).focus(); await page.keyboard.press('r');
  await page.click('#undo'); // leave both undo and redo available before playback
  await page.click('#calm');
  await page.click('#step');
  const snapshot = () => R(() => document.querySelector('#fx').toDataURL());
  const blank = await R(() => {
    const canvas = document.querySelector('#fx'), empty = document.createElement('canvas');
    empty.width = canvas.width; empty.height = canvas.height;
    return empty.toDataURL();
  });
  await page.waitForFunction(blank => document.querySelector('#fx').toDataURL() !== blank, blank);
  const firstSnapshot = await snapshot();
  await page.waitForTimeout(150);
  ok(await snapshot() === firstSnapshot, 'Less motion shows a static snapshot while stepping');
  ok(await page.locator('#undo:disabled, #redo:disabled, #clear:disabled, #levels button:disabled').count()
    === 3 + await page.locator('#levels button').count(), 'history and level controls lock during delivery');
  await page.click('#step');
  await page.waitForFunction(first => document.querySelector('#fx').toDataURL() !== first, firstSnapshot);
  ok(await snapshot() !== blank, 'the next Less motion step shows a different snapshot');
  await page.click('#pause'); await waitRun();
  ok(await page.locator('#undo').isEnabled() && await page.locator('#redo').isEnabled() &&
    await page.locator('#clear').isEnabled() && await page.locator('#levels button:disabled').count() === 0,
    'history and level controls return after delivery');
  ok(errors.length === 0, 'no page errors after the playability controls', errors);

  // ---- 8. reduced motion from the system, a phone, dark theme
  const calmCtx = await browser.newContext({viewport: {width: 390, height: 800}, reducedMotion: 'reduce', colorScheme: 'dark', hasTouch: true}); const ph = await calmCtx.newPage(); await ph.goto('file://' + PAGE); await ph.waitForSelector('.cell');
  ok(await ph.evaluate(() => window.ROWYARD.calm) === true, 'a system that asks for less motion gets it without a click');
  for (const L of ['first', 'mind', 'count']) { await ph.evaluate(`window.ROWYARD.openLevel(window.ROWYARD.M.by.${L})`); const w = await ph.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth, document.getElementById('board').getBoundingClientRect().right]); ok(w[0] <= w[1] && w[2] <= w[1], L + ': no sideways scroll on a phone, and the whole yard fits', w); }
  const small = await ph.evaluate(() => Array.from(document.querySelectorAll('.btn, .tool, .lv, .cell')).filter(e => e.offsetParent && (e.getBoundingClientRect().height < 34 || e.getBoundingClientRect().width < 34)).map(e => e.className + ':' + e.textContent.slice(0, 12)));
  ok(small.length === 0, 'on a phone every button and square is at least 34px', small);
  const contrast = await ph.evaluate(() => { const lum = c => { const m = c.match(/[\d.]+/g).map(Number); const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(m[0]) + .7152 * f(m[1]) + .0722 * f(m[2]); };
    const bgOf = e => { while (e) { const b = getComputedStyle(e).backgroundColor; if (b && !/rgba\(0, 0, 0, 0\)|transparent/.test(b)) return b; e = e.parentElement; } return 'rgb(255,255,255)'; }; const bad = [];
    document.querySelectorAll('h1,h2,h3,p,button,th,td,.word,.attr,summary').forEach(e => { if (!e.offsetParent || !e.textContent.trim() || e.disabled) return; const a = lum(getComputedStyle(e).color), b = lum(bgOf(e)), r = (Math.max(a, b) + .05) / (Math.min(a, b) + .05); if (r < 4.5) bad.push(e.tagName + ':' + e.textContent.slice(0, 16) + ':' + r.toFixed(2)); }); return bad; });
  ok(contrast.length === 0, 'dark theme text passes 4.5:1', contrast);
  const light = await page.evaluate(() => { const lum = c => { const m = c.match(/[\d.]+/g).map(Number); const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(m[0]) + .7152 * f(m[1]) + .0722 * f(m[2]); };
    const bgOf = e => { while (e) { const b = getComputedStyle(e).backgroundColor; if (b && !/rgba\(0, 0, 0, 0\)|transparent/.test(b)) return b; e = e.parentElement; } return 'rgb(255,255,255)'; }; const bad = [];
    document.querySelectorAll('h1,h2,h3,p,button,th,td,.word,.attr,summary').forEach(e => { if (!e.offsetParent || !e.textContent.trim() || e.disabled) return; const a = lum(getComputedStyle(e).color), b = lum(bgOf(e)), r = (Math.max(a, b) + .05) / (Math.min(a, b) + .05); if (r < 4.5) bad.push(e.tagName + ':' + e.textContent.slice(0, 16) + ':' + r.toFixed(2)); }); return bad; });
  ok(light.length === 0, 'light theme text passes 4.5:1', light);
  if (process.env.ROWYARD_SHOTS) { await page.screenshot({path: path.join(process.env.ROWYARD_SHOTS, 'desk.png'), fullPage: true}); await ph.screenshot({path: path.join(process.env.ROWYARD_SHOTS, 'phone.png'), fullPage: true}); }
  await browser.close();
  console.log(pass + ' checks passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
})().catch(e => { console.log('FAIL the test itself threw', e); process.exit(1); });
