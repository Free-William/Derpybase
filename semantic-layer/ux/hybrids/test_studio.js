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
    const fixText = await p.$eval('.hstudio .hs-fix', b => b.textContent);
    ok(/^Put paid across and move links up$/.test(fixText), `the fix button says exactly what changes: “${fixText}”`);
    ok(r0 === await p.evaluate(() => JSON.stringify(window.HSTUDIO.recipe())) && d0 === await drawSig(), 'the board and drawing are unchanged');
    if (tag === 'wide' && shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-refusal.png`});
    ok(await p.evaluate(() => document.activeElement.classList.contains('hs-fix')), 'focus is on the fix button');
    await p.keyboard.press('Enter'); await p.waitForTimeout(400);
    const rf = await p.evaluate(() => window.HSTUDIO.recipe());
    ok(rf.place.x === 'paid' && rf.place.y === 'links', `the fix applied: across ${rf.place.x}, up ${rf.place.y}`);
    // undo twice returns to the start
    await p.click('.hstudio .hs-undo'); await p.click('.hstudio .hs-undo'); await p.waitForTimeout(200);
    ok(JSON.stringify(await p.evaluate(() => window.HSTUDIO.recipe())) === recBefore, 'Undo twice returns to the start');
    // 8. a locked option with no useful fix: disabled in the menu with its reason, and choosing it changes nothing
    await p.evaluate(() => window.HSTUDIO.select('opus-scatter-net'));
    const rBefore8 = await p.evaluate(() => JSON.stringify(window.HSTUDIO.recipe()));
    await p.focus('.hstudio .hs-piece[data-path="links.via"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(80);
    const dead = await p.$$eval('.hstudio .hs-menu li', ls => ls.filter(l => l.getAttribute('aria-disabled') === 'true').map(l => l.textContent));
    ok(dead.some(t => /shared providers/.test(t)) && dead.every(t => /won’t fit/.test(t)), `a locked option with no useful fix is disabled with its reason: ${dead.join(' | ')}`);
    await p.keyboard.press('Escape');
    await p.evaluate(() => window.HSTUDIO.set('links.via', 'provider')); await p.waitForTimeout(150);
    ok(await p.$('.hstudio .hs-fix') == null && await p.evaluate(() => JSON.stringify(window.HSTUDIO.recipe())) === rBefore8, 'no fix button that changes nothing, and the board is unchanged');
    await p.click('.hstudio .hs-leave').catch(() => {});
    if (shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-before.png`});
    // 4. a prompt replay
    await p.fill('.hstudio .hs-q', 'Show doctors linked by shared diagnoses, at least two, claims against paid, as dots');
    await p.press('.hstudio .hs-q', 'Enter');
    await p.waitForTimeout(120);
    ok(await p.evaluate(() => window.HSTUDIO.busy()), 'the replay runs step by step');
    // 11. the flying piece never sits over the typed text
    const flyTops = [];
    for (let i = 0; i < 10; i++) { const r = await p.evaluate(() => { const f = document.querySelector('.hstudio .hs-fly'), q = document.querySelector('.hstudio .hs-q').getBoundingClientRect(); if (!f) return null; const b = f.getBoundingClientRect(); return b.top < q.bottom - 2 && b.bottom > q.top && b.left < q.right && b.right > q.left && b.top < q.bottom - 2 ? 'over' : 'clear'; }); if (r) flyTops.push(r); await p.waitForTimeout(40); }
    ok(!flyTops.includes('over'), `the flying piece stays off the typed text (${flyTops.length} samples)`);
    if (shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-during.png`});
    const tBuild = Date.now();
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    ok(Date.now() - tBuild < 3000, `the build finishes in under 3 s (${Date.now() - tBuild} ms left after the first step)`);
    await p.waitForTimeout(300);
    const pr = await p.evaluate(() => window.HSTUDIO.recipe());
    const want = await p.evaluate(() => HPlan.plan('Show doctors linked by shared diagnoses, at least two, claims against paid, as dots', HYBRIDS, HK).recipe);
    ok(JSON.stringify(pr) === JSON.stringify(want), `the prompt landed on the planned recipe: ${JSON.stringify(pr)}`);
    const nsteps = await p.$$eval('.hstudio .hs-steps li', l => l.length);
    ok(nsteps >= 4, `${nsteps} narrated steps under the board`);
    if (shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-after.png`});
    // a "same but" follow-up keeps the form
    await p.fill('.hstudio .hs-q', 'same but nodes are practices'); await p.press('.hstudio .hs-q', 'Enter');
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    const sb = await p.evaluate(() => ({f: window.HSTUDIO.form(), r: window.HSTUDIO.recipe()}));
    ok(sb.f === 'opus-scatter-net' && sb.r.nodes.by === 'practice' && sb.r.links.via === 'dx', `"same but" kept the form and changed one piece: ${JSON.stringify(sb.r)}`);
    // show me how ends where it began
    const r1 = JSON.stringify(sb.r);
    await p.click('.hstudio .hs-how'); await p.waitForTimeout(100);
    ok(await p.$$eval('.hstudio .hs-piece.hs-ghost', l => l.length) > 0, 'Show me how starts from empty pieces');
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    ok(JSON.stringify(await p.evaluate(() => window.HSTUDIO.recipe())) === r1, 'Show me how ends on the same recipe');
    // on an untouched form it is still the full replay: one numbered step per slot, plus the form step
    await p.evaluate(() => window.HSTUDIO.select('opus-scatter-net'));
    const nSlots = await p.evaluate(() => HYBRIDS.find(h => h.id === 'opus-scatter-net').slots.length);
    const tH = Date.now(); await p.click('.hstudio .hs-how'); await p.waitForTimeout(100);
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000}); const dH = Date.now() - tH;
    const nums = await p.$$eval('.hstudio .hs-steps li:not(.hs-note) .hs-n', l => l.length);
    ok(nums === nSlots + 1, `Show me how on an untouched form shows one step per slot (${nums} steps for ${nSlots} slots + the form), in ${dH} ms`);
    ok(/usual start/.test(await p.$eval('.hstudio .hs-steps', e => e.textContent)), 'defaults get a "the usual start" sentence');
    // 10. Esc (and a click on the board) skips to the end, on the planned recipe
    for (const how of ['Escape', 'click']) {
      await p.evaluate(() => window.HSTUDIO.select('opus-scatter-net'));
      const wantR = await p.evaluate(() => JSON.stringify(HPlan.plan('Show practices linked by shared diagnoses, at least 3, claims against paid, as dots', HYBRIDS, HK).recipe));
      await p.fill('.hstudio .hs-q', 'Show practices linked by shared diagnoses, at least 3, claims against paid, as dots'); await p.press('.hstudio .hs-q', 'Enter');
      await p.waitForTimeout(80);
      if (how === 'Escape') await p.keyboard.press('Escape'); else await p.click('.hstudio .hs-title');
      const t0 = Date.now(); await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 3000}); 
      ok(Date.now() - t0 < 700 && JSON.stringify(await p.evaluate(() => window.HSTUDIO.recipe())) === wantR, `${how} skips to the end on the planned recipe (${Date.now() - t0} ms)`);
    }
    // 12. the teeth are filled snap teeth, attached to the piece
    const teeth = await p.evaluate(() => { const a = document.querySelector('.hstudio .hs-teeth .t.need'), b = document.querySelector('.hstudio .hs-teeth .s.reach'); const cs = e => e && getComputedStyle(e); return {need: a && cs(a).fill, notch: b && cs(b).fill, kinds: [...document.querySelectorAll('.hstudio .hs-piece')].map(x => x.dataset.kind).join()}; });
    ok(teeth.need && teeth.need !== 'none' && teeth.need !== 'rgba(0, 0, 0, 0)' && teeth.notch && teeth.notch !== 'none' && teeth.need !== teeth.notch, `teeth are filled (tab ${teeth.need}, notch ${teeth.notch})`);
    // 14. the form tabs fit at this width with no sideways scroller
    const strip = await p.$eval('.hstudio .hs-forms', e => ({sw: e.scrollWidth, cw: e.clientWidth, cols: getComputedStyle(e).display}));
    ok(strip.sw <= strip.cw + 1, `the form tabs have no hidden part (${strip.cols}, ${strip.sw}px in ${strip.cw}px)`);
    if (shots) await (await p.$('#build')).screenshot({path: `${shots}/bench-${tag}-tabs.png`});
    // a prompt that lands on another form
    await p.fill('.hstudio .hs-q', 'Knock a doctor out of the network and see what the monthly paid chart loses'); await p.press('.hstudio .hs-q', 'Enter');
    await p.waitForFunction(() => !window.HSTUDIO.busy(), null, {timeout: 15000});
    ok(await p.evaluate(() => window.HSTUDIO.form()) === 'rivet-knockout', 'a prompt can switch forms');
    // 5. every card's Open in pieces button
    const ids = await p.$$eval('[data-open]', bs => bs.map(x => x.dataset.open));
    let opened = 0;
    for (const id of ids) {
      await p.click(`[data-open="${id}"]`); await p.waitForTimeout(250);
      if (opened === 1) {   // 13. feedback on Open in pieces: flash, heading in view, a way back
        const flash = await p.evaluate(() => document.querySelector('.hstudio .hs-board').classList.contains('hs-flash'));
        await p.waitForTimeout(1000);
        const hd = await p.$eval('#build-h', e => e.getBoundingClientRect().top), back = await p.$eval('.hstudio .hs-back', e => !e.hidden);
        ok(flash && back && hd >= 0 && hd < 160, `Open in pieces flashes the board (${flash}), shows the heading (top ${Math.round(hd)}px) and a Back link (${back})`);
        if (shots) await p.screenshot({path: `${shots}/bench-${tag}-opened.png`});
        await p.click('.hstudio .hs-back'); await p.waitForTimeout(1000);
        const ct = await p.$eval(`#${id}`, e => e.getBoundingClientRect().top);
        ok(ct > -20 && ct < 200, `Back to the card scrolls to it (top ${Math.round(ct)}px)`);
      }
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
