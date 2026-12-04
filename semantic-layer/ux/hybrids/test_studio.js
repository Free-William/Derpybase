// NODE_PATH=$(npm root -g) node test_studio.js [gallery.html] [shots dir]
// Playwright check of the "Build one yourself" workbench, keyboard only where a person would use the keyboard:
//  1. Tab from the prompt box reaches the first piece; Tab moves piece to piece.
//  2. Enter opens a piece's options, ArrowDown and Enter pick another, and the drawing changes.
//  3. A refused option leaves the board unchanged, says why, and its fix button (Enter) applies the fix.
//  4. A typed prompt replays steps into the board and lands on the planned recipe; "Show me how" ends where it began.
//  5. Every card's "Open in pieces" loads its form; no page errors; no sideways scroll at 400 px.
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs');
const [,, page = path.join(__dirname, 'gallery.html'), shots = ''] = process.argv;
(async () => {
  const b = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  let bad = 0; const ok = (c, m) => { console.log((c ? '  ok   ' : '  FAIL ') + m); if (!c) bad++; };
  if (shots) fs.mkdirSync(shots, {recursive: true});
  for (const [w, h, tag] of [[1360, 900, 'wide'], [400, 860, 'phone']]) {
    console.log(tag);
    const p = await b.newPage({viewport: {width: w, height: h}}); const errs = [];
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + path.resolve(page)); await p.waitForTimeout(1200);
    await p.evaluate(() => window.HSTUDIO.select('opus-scatter-net'));
    const drawSig = () => p.$eval('.hstudio .hs-draw', d => d.innerHTML.length + ':' + d.innerHTML.slice(0, 4000).replace(/\s+/g, ' ').length + ':' + [...d.querySelectorAll('text')].map(t => t.textContent).join('|').slice(0, 400));
    const focused = () => p.evaluate(() => { const a = document.activeElement; return a ? (a.dataset.path || a.className || a.tagName) : ''; });
    // 1. tab into the pieces
    await p.focus('.hstudio .hs-q');
    const seen = [];
    for (let i = 0; i < 12 && seen.length < 6; i++) { await p.keyboard.press('Tab'); const f = await focused(); if (/\./.test(f) && !seen.includes(f)) seen.push(f); }
    ok(seen.length === 6, `Tab walks the 6 pieces: ${seen.join(', ')}`);
    // 2. change "Linked by" with the keyboard
    await p.focus('.hstudio .hs-piece[data-path="links.via"]');
    const before = await drawSig(), recBefore = await p.evaluate(() => JSON.stringify(window.HSTUDIO.recipe()));
    await p.keyboard.press('Enter'); await p.waitForTimeout(100);
    ok(await p.$('.hstudio .hs-menu [role=option]:focus') != null, 'Enter opens the options with one focused');
    await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter'); await p.waitForTimeout(500);
    const rec = await p.evaluate(() => window.HSTUDIO.recipe()), after = await drawSig();
    ok(rec.links.via === 'dx', `ArrowDown and Enter set Linked by to ${rec.links.via}`);
    ok(after !== before, 'the drawing changed');
    ok(await focused() === 'links.via', 'focus is back on the piece');
    const live = await p.$eval('.hstudio .hs-live', d => d.textContent);
    ok(/Linked by is now shared diagnoses/.test(live), `the live region says: ${live}`);
    // 3. a refusal: set Across to paid while Up is paid
    await p.focus('.hstudio .hs-piece[data-path="place.x"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(80);
    const idx = await p.$$eval('.hstudio .hs-menu li', ls => ls.findIndex(l => /^paid/.test(l.textContent)));
    const curIdx = await p.$$eval('.hstudio .hs-menu li', ls => ls.findIndex(l => l.getAttribute('aria-selected') === 'true'));
    for (let i = curIdx; i < idx; i++) await p.keyboard.press('ArrowDown');
    const r0 = await p.evaluate(() => JSON.stringify(window.HSTUDIO.recipe())), d0 = await drawSig();
    await p.keyboard.press('Enter'); await p.waitForTimeout(250);
    const refusal = await p.$eval('.hstudio .hs-refuse', d => d.hidden ? '' : d.textContent);
    ok(/won’t fit/.test(refusal), `refused with a reason: ${refusal.slice(0, 110)}`);
    ok(r0 === await p.evaluate(() => JSON.stringify(window.HSTUDIO.recipe())) && d0 === await drawSig(), 'the board and drawing are unchanged');
    if (tag === 'wide' && shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-refusal.png`});
    ok(await p.evaluate(() => document.activeElement.classList.contains('hs-fix')), 'focus is on the fix button');
    await p.keyboard.press('Enter'); await p.waitForTimeout(400);
    const rf = await p.evaluate(() => window.HSTUDIO.recipe());
    ok(rf.place.x === 'paid' && rf.place.y === 'links', `the fix applied: across ${rf.place.x}, up ${rf.place.y}`);
    // undo twice returns to the start
    await p.click('.hstudio .hs-undo'); await p.click('.hstudio .hs-undo'); await p.waitForTimeout(200);
    ok(JSON.stringify(await p.evaluate(() => window.HSTUDIO.recipe())) === recBefore, 'Undo twice returns to the start');
    if (shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-before.png`});
    // 4. a prompt replay
    await p.fill('.hstudio .hs-q', 'Show doctors linked by shared diagnoses, at least two, claims against paid, as dots');
    await p.press('.hstudio .hs-q', 'Enter');
    await p.waitForTimeout(900);
    ok(await p.evaluate(() => window.HSTUDIO.busy()), 'the replay runs step by step');
    if (shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-during.png`});
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    await p.waitForTimeout(300);
    const pr = await p.evaluate(() => window.HSTUDIO.recipe());
    const want = await p.evaluate(() => HPlan.plan('Show doctors linked by shared diagnoses, at least two, claims against paid, as dots', HYBRIDS, HK).recipe);
    ok(JSON.stringify(pr) === JSON.stringify(want), `the prompt landed on the planned recipe: ${JSON.stringify(pr)}`);
    const nsteps = await p.$$eval('.hstudio .hs-steps li', l => l.length);
    ok(nsteps >= 7, `${nsteps} narrated steps under the board`);
    if (shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-after.png`});
    // a "same but" follow-up keeps the form
    await p.fill('.hstudio .hs-q', 'same but nodes are practices'); await p.press('.hstudio .hs-q', 'Enter');
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    const sb = await p.evaluate(() => ({f: window.HSTUDIO.form(), r: window.HSTUDIO.recipe()}));
    ok(sb.f === 'opus-scatter-net' && sb.r.nodes.by === 'practice' && sb.r.links.via === 'dx', `"same but" kept the form and changed one piece: ${JSON.stringify(sb.r)}`);
    // show me how ends where it began
    const r1 = JSON.stringify(sb.r);
    await p.click('.hstudio .hs-how'); await p.waitForTimeout(300);
    ok(await p.$$eval('.hstudio .hs-piece.hs-ghost', l => l.length) > 0, 'Show me how starts from empty pieces');
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    ok(JSON.stringify(await p.evaluate(() => window.HSTUDIO.recipe())) === r1, 'Show me how ends on the same recipe');
    // a prompt that lands on another form
    await p.fill('.hstudio .hs-q', 'Knock a doctor out of the network and see what the monthly paid chart loses'); await p.press('.hstudio .hs-q', 'Enter');
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    ok(await p.evaluate(() => window.HSTUDIO.form()) === 'rivet-knockout', 'a prompt can switch forms');
    // 5. every card's Open in pieces button
    const ids = await p.$$eval('[data-open]', bs => bs.map(x => x.dataset.open));
    let opened = 0;
    for (const id of ids) {
      await p.click(`[data-open="${id}"]`); await p.waitForTimeout(250);
      const f = await p.evaluate(() => window.HSTUDIO.form()), drew = await p.$eval('.hstudio .hs-draw', d => !!d.querySelector('svg,canvas') && !d.querySelector('.hs-err'));
      if (f === id && drew) opened++; else console.log(`    ${id}: form ${f}, drew ${drew}`);
    }
    ok(opened === ids.length, `Open in pieces loads and draws ${opened} of ${ids.length} forms`);
    const sw = await p.evaluate(() => document.documentElement.scrollWidth);
    ok(sw <= w, `no sideways scroll (${sw}px at ${w}px)`);
    ok(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
    await p.close();
  }
  await b.close();
  console.log(bad ? `${bad} problems` : 'workbench checks pass');
  process.exit(bad ? 1 : 0);
})();
