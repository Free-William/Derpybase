// Browser checks for the library page (Playwright + Chrome). Run: node modules/library/test_page.js
// Finds Playwright from NODE_PATH or the global install; CHROME overrides the browser path.
const path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { pw = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright')); }
const PAGE = 'file://' + path.join(__dirname, 'page.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL ' + m); } };
(async () => {
  const b = await pw.chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  const p = await b.newPage({viewport: {width: 1440, height: 1000}});
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(PAGE); await p.waitForTimeout(700);
  const count = s => p.$$eval(s, x => x.length);
  const press = s => p.$eval(s, e => e.dispatchEvent(new MouseEvent('click', {bubbles: true})));  // arcs are concave, so a click at the box centre can miss
  ok(errs.length === 0, 'no page errors: ' + errs.join('; '));
  ok(await count('.ds') === await p.evaluate(() => LIB.library.length), 'one shelf card per dataset row');
  ok(await count('.ds .chip.refused') >= 1, 'the non-commercial dataset shows point only');
  ok((await p.textContent('#ledger')).includes('refused'), 'the ledger shows the refused proposal');
  ok((await p.textContent('#detected')).includes('scientificname'), 'the taxon column was detected');
  // tree view: 21 of your species drawn, one held ring
  ok(await count('.lt-node.mine[data-id^="species:"]') === 21, 'tree: 21 of your species');
  ok(await count('.lt-heldring') === 1, 'tree: exactly one held ring (on the leaf, not its ancestors)');
  ok(await count('.lt-rank') >= 5, 'tree: rank columns labelled');
  for (const v of ['radial', 'icicle', 'sunburst']) {
    await p.click(`[data-view=${v}]`); await p.waitForTimeout(650);
    const n = v === 'radial' ? await count('.lt-node') : await count('.lt-cell');
    ok(n > 25, `${v}: draws marks (${n})`);
    ok(await p.getAttribute(`[data-view=${v}]`, 'aria-pressed') === 'true', `${v}: its button is pressed`);
  }
  // sunburst zoom: press a family, then press it again to step back
  ok(!!(await p.$('.lt-cell[data-id="family:Heteromyidae"]')), 'sunburst: Heteromyidae band');
  await press('.lt-cell[data-id="family:Heteromyidae"]'); await p.waitForTimeout(650);
  ok(await p.evaluate(() => LIBPAGE.tree.state.zoom) === 'family:Heteromyidae', 'sunburst: press zooms');
  ok(!(await p.$('.lt-cell[data-id="family:Cricetidae"]')), 'sunburst: zoom hides the other family');
  await press('.lt-cell[data-id="family:Heteromyidae"]'); await p.waitForTimeout(650);
  ok(await p.evaluate(() => LIBPAGE.tree.state.zoom) !== 'family:Heteromyidae', 'sunburst: second press steps back');
  // all mammals: lit, dim, legend by order
  await p.click('[data-scope=all]'); await p.waitForTimeout(800);
  ok(await p.evaluate(() => LIBPAGE.tree.root.species) > 6000, 'all mammals: over 6,000 species');
  ok(await count('.lt-cell.dim') > 100, 'all mammals: others dimmed');
  ok((await p.textContent('#legend')).includes('Rodentia'), 'all mammals: legend by order');
  // decision: move the deer mouse, check the tree and the rows, then undo
  await p.click('[data-scope=yours]'); await p.click('[data-view=tidy]'); await p.waitForTimeout(700);
  await p.click('[data-pick="Peromyscus sonoriensis"]'); await p.waitForTimeout(700);
  ok(!!(await p.$('.lt-node.mine[data-id="species:Peromyscus sonoriensis"]')), 'decide: sonoriensis now holds your animals');
  ok(!(await p.$('[data-id="species:Peromyscus maniculatus"]')), 'decide: maniculatus left your tree');
  ok(await count('.lt-heldring') === 0, 'decide: nothing held');
  await p.click('[data-rows=decisions]');
  ok((await p.textContent('#rowtable')).includes('Peromyscus sonoriensis'), 'decide: your decision is a row');
  await p.click('[data-undo]'); await p.waitForTimeout(700);
  ok(!!(await p.$('.lt-node.mine[data-id="species:Peromyscus maniculatus"]')) && await count('.lt-heldring') === 1, 'undo: back to held');
  // fold and open
  await p.click('.lt-node[data-id="genus:Dipodomys"]'); await p.waitForTimeout(650);
  ok(await count('.lt-node.folded[data-id="genus:Dipodomys"]') === 1 && !(await p.$('[data-id="species:Dipodomys ordii"]')), 'fold hides the kangaroo rats');
  await p.click('.lt-node[data-id="genus:Dipodomys"]'); await p.waitForTimeout(650);
  ok(!!(await p.$('[data-id="species:Dipodomys ordii"]')), 'press again opens them');
  // keyboard
  await p.focus('.lt-svg'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(100);
  ok(!!(await p.evaluate(() => LIBPAGE.tree.state.focus)), 'arrow keys move focus');
  // find
  await p.fill('#find', 'Platypus'); await p.press('#find', 'Enter'); await p.waitForTimeout(800);
  ok(await p.evaluate(() => LIBPAGE.tree.state.focus) === 'species:Ornithorhynchus anatinus', 'find: platypus');
  ok((await p.textContent('#crumbs')).includes('Monotremata'), 'find: lineage crumbs');
  // rows and CSV
  await p.click('[data-rows=lineage]');
  ok((await count('#rowtable tbody tr')) > 10, 'rows: lineage table');
  const [dl] = await Promise.all([p.waitForEvent('download'), p.click('[data-dl]')]);
  ok(dl.suggestedFilename() === 'lineage.csv', 'rows: CSV download');
  // sound toggle persists, theme toggles
  await p.click('#sound'); ok(await p.evaluate(() => localStorage.getItem('lib.sound')) === 'off', 'sound: mute persists');
  await p.click('#theme'); ok(['dark', 'light'].includes(await p.evaluate(() => document.documentElement.dataset.theme)), 'theme toggles');
  // credit is on the page for every fetched dataset
  const credit = await p.textContent('#credit');
  ok(credit.includes('Mammal Diversity Database') && credit.includes('CC-BY-4.0') && credit.includes('Portal Project'), 'credit and licence on the page');
  ok(!credit.includes('FrogID'), 'a point-only dataset is not credited as shown');
  // reduced motion
  const q = await b.newPage({reducedMotion: 'reduce'}); await q.goto(PAGE); await q.waitForTimeout(400);
  ok(await q.$eval('.lt-pulse', e => getComputedStyle(e).animationName) === 'none', 'reduced motion: no pulse');
  // creators: loved, lift-up, ask first
  const cr = await p.evaluate(() => LIB.creators);
  const feat = cr.loved.concat(cr.lift, cr.welcome || []);
  ok(await count('#mk .mk') === feat.length && cr.loved.length > 0 && cr.lift.length > 0, 'a card per featured creator, in every pass');
  ok(await count('#mk .mk.lift') === cr.lift.length, 'lift-up cards are marked');
  ok(await p.$$eval('#mk .mk', els => els.every(e => e.querySelector('.mk-thumb') && e.querySelector('.acts a[href^="https://"]') && e.querySelector('.credit'))), 'every card has a thumbnail or monogram, a link and a credit line');
  ok(await p.$$eval('#mk .mk .why a', els => els.length > 0 && els.every(a => a.href.startsWith('https://'))), 'every count links to its source');
  ok(await count('[data-ask=thefatrat]') === 1 && await count('#mk .mk[data-creator=thefatrat]') === 0, 'a creator who reserved AI use is not featured, and says how to ask');
  ok(await count('#mk .mk-check') === feat.length, 'every featured creator shows a passed Mister Rogers check');
  ok(await count('#mk .mk[data-creator=kenney]') === 0 && await count('[data-ask=kenney]') === 1, 'a creator who spoke up about AI waits until we know we are welcome');
  ok(await count('#mk .support') === feat.filter(c => c.support).length, 'support links where the creator has one');
  ok(await count('#mk .pl li') === cr.tracks.length && cr.tracks.length > 0, 'the playlist and kits show every track that passed');
  ok(await p.$$eval('#mk .pl li', els => els.every(e => e.querySelector('.credit') && e.querySelector('.credit').textContent.trim())), 'every track carries its credit line');
  ok(await count('#mk .pl[data-set=kit] li') > 0 && await count('#mk .pl li[data-track^=kenney]') === 0, 'drum kits are credited, and nobody we ask first appears in the playlist');
  // C23: shelf audience filter, multi-taxonomy switcher (US Colleges & UK Nonprofit Museums), and Join-Spine Matchmaker
  await p.click('[data-shelf-aud=schools]'); await p.waitForTimeout(150);
  ok(await count('#shelf .ds:not([hidden])') >= 8 && await count('#shelf .ds') === await p.evaluate(() => LIB.library.length), 'shelf filters to >=8 school datasets while keeping all rows');
  await p.click('[data-shelf-aud=all]'); await p.waitForTimeout(100);
  await p.click('[data-mm-aud=nonprofits]'); await p.click('[data-mm-kind=ein]'); await p.waitForTimeout(150);
  ok((await p.textContent('#mm-recipes')).includes('irs-eo-oregon') && (await p.textContent('#mm-recipes')).includes('irs-1023ez'), 'matchmaker surfaces IRS EIN nonprofit 2-table join recipe');
  await p.click('[data-tax=colleges]'); await p.waitForTimeout(750);
  ok(await count('.lt-node.mine[data-id^="species:"]') >= 75, 'colleges tree: >=75 linked Opportunity Insights colleges drawn');
  await p.click('[data-scope=all]'); await p.waitForTimeout(750);
  ok(await p.evaluate(() => LIBPAGE.tree.root.species) > 2500, 'colleges tree all scope: >2,500 US colleges and community colleges');
  await p.click('[data-scope=yours]'); await p.waitForTimeout(600);
  if (await p.$('[data-pick="Massachusetts Institute of Technology"]')) {
    await p.click('[data-pick="Massachusetts Institute of Technology"]'); await p.waitForTimeout(550);
    ok(!!(await p.$('.lt-node.mine[data-id="species:Massachusetts Institute of Technology"]')), 'colleges tree: human decision links MIT campus variant');
  }
  await p.click('[data-tax=museums]'); await p.waitForTimeout(750);
  await p.click('[data-scope=all]'); await p.waitForTimeout(750);
  ok(await p.evaluate(() => LIBPAGE.tree.root.species) > 4000, 'museums tree: >4,000 accredited and community UK museums');
  await p.click('[data-tax=mammals]'); await p.waitForTimeout(600);
  ok(errs.length === 0, 'no page errors after all of it: ' + errs.join('; '));
  await b.close();
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
