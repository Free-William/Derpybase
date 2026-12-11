// SPDX-License-Identifier: Apache-2.0
// Real Chromium Playwright verification for Village Dispatch & Futures Atlas inside DERPYBase Studio.
const fs = require('fs');
const path = require('path');

let pw;
const candidates = [
  'playwright',
  path.resolve(__dirname, '..', '..', '..', '..', '..', '..', 'tagline-browser', 'node_modules', 'playwright')
];
for (const c of candidates) {
  try { pw = require(c); break; } catch (e) {}
}
if (!pw) { console.error('Playwright not found'); process.exit(2); }

const STUDIO = path.resolve(__dirname, '..', '..', '..', '..', 'semantic-layer', 'ux', 'studio.html');
const URL = 'file:///' + STUDIO.replace(/\\/g, '/') + '#build';
const CHROME = process.env.CHROME || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const SHOT_DIR = process.env.SHOT_DIR || path.resolve(__dirname, '..', '..', '..', '..', '..', '..', 'atlas-shots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

let pass = 0, fail = 0;
const findings = [];
function ok(cond, msg) {
  if (cond) { pass++; }
  else { fail++; console.log('FAIL:', msg); findings.push(msg); }
}

(async () => {
  const browser = await pw.chromium.launch({ executablePath: CHROME, headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = [];
  page.on('pageerror', e => errs.push(e.message));

  await page.goto(URL, { waitUntil: 'load' });
  await page.waitForFunction(() => window.ADAPT && ADAPT.source && window.COMM_ATLAS_STUDIO, null, { timeout: 60000 });

  // Check BF-07 hypothesis honestly: is crypto.subtle available on file:// in Chromium?
  const hasSubtle = await page.evaluate(() => !!(window.crypto && window.crypto.subtle));
  console.log('OBSERVED crypto.subtle on file://:', hasSubtle);

  // 1. Source card appears in Studio "Start from a source" picker
  ok(await page.evaluate(() => ADAPT.source.list().some(s => s.source === 'comm:village-atlas')), 'comm:village-atlas is registered in ADAPT.source');
  await page.evaluate(() => ADAPT.source.open());
  await page.waitForTimeout(250);
  const card = await page.$('#adsrc [data-adsrc="comm:village-atlas"]');
  ok(!!card, 'source card renders inside #adsrc picker');

  // 2. Picking it opens the village-atlas workspace & fires ADAPT rules
  await page.click('#adsrc [data-adsrc="comm:village-atlas"]');
  await page.waitForTimeout(1100);
  ok(await page.evaluate(() => ADAPT.workspace()) === 'village-atlas', 'picking source opens village-atlas workspace');
  const stripTools = await page.evaluate(() => ADAPT.onStrip());
  console.log('OBSERVED strip tools on open:', stripTools.join(','));
  ok(['va-lens', 'va-profile', 'va-tier'].every(t => stripTools.includes(t)), 'R-VA-BASE populated strip tools: ' + stripTools.join(','));

  // 3. Constellation lens checks (7 homes, honest gaps, no clipping, zero dropped SVG labels, zero FEEL.audit WCAG errors)
  const homeNodes = await page.$$eval('#admain .va-node-g', xs => xs.length);
  ok(homeNodes === 7, `Constellation draws all 7 homes (got ${homeNodes})`);
  const hiddenSvgLabels = await page.$$eval('#admain .va-const-svg text', xs => xs.filter(t => t.getAttribute('visibility') === 'hidden' || t.dataset.fitDrop === '1').map(t => t.textContent));
  ok(hiddenSvgLabels.length === 0, `Zero Constellation SVG labels hidden by Studio LABEL_MIN_PX guard (hidden: ${hiddenSvgLabels.join(', ')})`);
  const wcagConst = await page.evaluate(() => window.FEEL && FEEL.audit ? FEEL.audit(document.querySelector('#admain')) : []);
  ok(wcagConst.length === 0, `Zero WCAG contrast errors on Constellation (got ${wcagConst.length})`);
  const railText = await page.textContent('#admain [data-adkp="homes-rail"]');
  ok(railText.includes('0 members') && railText.includes('Hearth interprets'), 'Left rail shows Mend 0 members and Hearth interprets gaps honestly');
  const overflow1440 = await page.evaluate(() => {
    const m = document.querySelector('#admain');
    return m ? m.scrollWidth - m.clientWidth : 999;
  });
  ok(overflow1440 <= 4, `No horizontal overflow at 1440x900 (delta=${overflow1440})`);
  await page.screenshot({ path: path.join(SHOT_DIR, '01-constellation-1440.png') });

  // 4. Focus Mend -> Inspector shows 0 members, 0 Self, Hearth interpreting footer, C15 coach-only Druid
  await page.click('#admain [data-adkp="homes-rail"] [data-vahome="mend"]');
  await page.waitForTimeout(200);
  const inspText = await page.textContent('#admain [data-adkp="inspector"]');
  ok(inspText.includes('0 Self rows recorded') && inspText.includes('Interpreted by Hearth') && inspText.includes('Druid'), 'Inspector shows Mend honest gap, Hearth interpreting footer, and C15 coach-only Druid');

  // Clear focus
  await page.click('#admain [data-vareset]');
  await page.waitForTimeout(150);

  // 5. Switch to Voice & Box Matrix lens (7 homes x 4 profiles = 28 cells; Hearth never "interprets for Ember")
  await page.click('#admain [data-valens="matrix"]');
  await page.waitForTimeout(250);
  const cellCount = await page.$$eval('#admain .va-cell-btn', xs => xs.length);
  ok(cellCount === 28, `Voice & Box Matrix has 28 cells (7x4, got ${cellCount})`);
  const hearthSmallCpu = await page.textContent('#admain [data-vacell="hearth@small-cpu"]');
  ok(!hearthSmallCpu.includes('Hearth interprets') && hearthSmallCpu.includes('open (own home)'), 'Hearth small-cpu cell shows open (own home), never Hearth interpreting for Ember');
  const wcagMatrix = await page.evaluate(() => window.FEEL && FEEL.audit ? FEEL.audit(document.querySelector('#admain')) : []);
  ok(wcagMatrix.length === 0, `Zero WCAG contrast errors on Matrix (got ${wcagMatrix.length})`);
  await page.screenshot({ path: path.join(SHOT_DIR, '02-matrix-1440.png') });

  // 6. Switch to Roster & Workflows lens (check 60 agents + 20 companions = 80 cards + Mend banner)
  await page.click('#admain [data-valens="roster"]');
  await page.waitForTimeout(250);
  const cardCount = await page.$$eval('#admain .va-agent-card', xs => xs.length);
  const stageText = await page.textContent('#admain .va-stage');
  ok(cardCount === 80, `Roster shows all 60 agents + 20 companions = 80 cards (got ${cardCount})`);
  ok(stageText.includes('0 roster members and 0 Self rows'), 'Roster shows honest empty-state banner for Mend');

  // 7. Switch to Probability Tree lens -> R-VA-TREE fires, pure-JS SHA-256 seal verifies, tamper catches, SSE scores
  await page.click('#admain [data-valens="tree"]');
  await page.waitForTimeout(1100);
  const stripTree = await page.evaluate(() => ADAPT.onStrip());
  ok(stripTree.includes('va-tree-src'), 'R-VA-TREE added va-tree-src to strip: ' + stripTree.join(','));
  const treeHeader = await page.textContent('#admain .va-tree-header');
  ok(treeHeader.includes('SHA-256 SEAL VERIFIED'), 'Community forecast SHA-256 seal verified live in browser');

  // Test tamper catch
  await page.click('#admain [data-vatamper]');
  await page.waitForTimeout(150);
  ok((await page.textContent('#admain .va-tree-header')).includes('SEAL MISMATCH'), 'Tamper demo caught immediately by SHA-256 verifier');
  await page.click('#admain [data-vatamper]');
  await page.waitForTimeout(150);
  ok((await page.textContent('#admain .va-tree-header')).includes('SHA-256 SEAL VERIFIED'), 'Restored sealed bytes verify again');

  // Simulate outcome on CG-TELLAPART (CF-06 instead of CF-05) -> CG-COACH-T2 must become unreachable
  await page.click('#admain [data-vasim="CG-TELLAPART::CF-06"]');
  await page.waitForTimeout(200);
  const t2Class = await page.getAttribute('#admain [data-vagroup="CG-COACH-T2"]', 'class');
  ok(t2Class && t2Class.includes('unreachable'), 'Child group CG-COACH-T2 marked unreachable when parent CF-05 did not happen');
  ok((await page.textContent('#admain .va-tree-header')).includes('Mean SSE:'), 'Live Mean SSE rendered after simulating outcome');
  await page.screenshot({ path: path.join(SHOT_DIR, '03-probability-tree-1440.png') });

  // Switch to Build Process Forecasts track
  await page.click('#admain [data-vatrack="build"]');
  await page.waitForTimeout(200);
  const buildHeader = await page.textContent('#admain .va-tree-header');
  ok(buildHeader.includes('build_forecasts.csv') && buildHeader.includes('SHA-256 SEAL VERIFIED'), 'Build process forecasts track verifies its SHA-256 seal');

  // 8. Check 1024x768 viewport with Constellation lens & docked Tools bar (testing BF-02/BF-03)
  await page.setViewportSize({ width: 1024, height: 768 });
  await page.click('#admain [data-valens="constellation"]');
  await page.waitForTimeout(300);
  const overflow1024 = await page.evaluate(() => {
    const m = document.querySelector('#admain');
    return m ? m.scrollWidth - m.clientWidth : 999;
  });
  console.log('OBSERVED overflow delta at 1024x768:', overflow1024);
  ok(overflow1024 <= 4, `No horizontal overflow at 1024x768 (delta=${overflow1024})`);

  // 9. Check reduced motion + mute toggle + Dock tabs (Futures & Rows X-Ray)
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const animName = await page.evaluate(() => getComputedStyle(document.querySelector('.va-bridge')).animationName);
  ok(animName === 'none', `prefers-reduced-motion disables bridge animation (got ${animName})`);

  await page.click('#admain [data-vamute]');
  await page.waitForTimeout(100);
  ok(await page.evaluate(() => COMM_ATLAS_STUDIO.state.muted === true && localStorage.getItem('derpy-va-mute') === '1'), 'Mute toggle persists in localStorage');

  await page.click('#admain [data-adkdock="rows-xray"]');
  await page.waitForTimeout(150);
  ok((await page.textContent('#admain [data-adkp="rows-xray"]')).includes('C15 archetypes: PASS'), 'Rows X-Ray dock tab opens and shows C15 PASS');

  ok(errs.length === 0, 'Zero page errors: ' + errs.join('; '));

  await browser.close();
  console.log(`studio_e2e: ${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
