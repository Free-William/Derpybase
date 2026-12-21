#!/usr/bin/env node
/**
 * Blind Gemini browser walk for 9 reopened terrain dead-ends:
 *   Groovy: terrain:g.2, terrain:g.2.2
 *   Studio: terrain:s.1, terrain:s.1.6, terrain:s.4, terrain:s.4.1, terrain:s.7, terrain:s.7.1, terrain:s.11
 *
 * Blind protocol: read only nodes.csv asks; never read finds.csv, runs/, or deadends.csv before completing walk.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const REPO = path.resolve(__dirname, '..', '..', '..', '..');
const GROOVY = path.join(REPO, 'modules', 'groovy', 'groovy.html');
const STUDIO = path.join(REPO, 'semantic-layer', 'ux', 'studio.html');
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const OUT_JSON = path.join(__dirname, 'terrain_walk_results.json');

async function walkGroovy(b) {
  const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + GROOVY);
  await p.waitForTimeout(800);

  // Inspect initial mixer / solo / mute state & whether a Drums group/bus exists
  const init = await p.evaluate(() => {
    const soloBtns = [...document.querySelectorAll('button[aria-label^="Solo "]')].map(b => ({
      label: b.getAttribute('aria-label'),
      pressed: b.getAttribute('aria-pressed'),
      cls: b.className,
    }));
    const drumGroupMention = [...document.querySelectorAll('button, h1, h2, h3, h4, label, span')]
      .filter(el => el.children.length === 0 && /\bdrums?\b/i.test(el.textContent))
      .map(el => ({ tag: el.tagName, cls: el.className, text: el.textContent.trim() }));
    return { soloBtns, drumGroupMention };
  });

  // g.2: "Can I hear just the bass and the kick on their own for a sec?"
  await p.click('button[aria-label="Solo Kick"]');
  await p.click('button[aria-label="Solo Bass"]');
  await p.waitForTimeout(200);
  const g2State = await p.evaluate(() => {
    const strips = [...document.querySelectorAll('.rw-strip')].map(s => {
      const name = (s.querySelector('.rw-sname, b, h4, .rw-strip-name, div') || s).textContent.trim().split(/\s+/)[0];
      const solo = s.querySelector('button[aria-label^="Solo "]');
      const mute = s.querySelector('button[aria-label^="Mute "]');
      return {
        label: solo ? solo.getAttribute('aria-label').replace('Solo ', '') : name,
        soloPressed: solo ? (solo.getAttribute('aria-pressed') === 'true' || solo.classList.contains('on') || solo.classList.contains('active')) : null,
        soloCls: solo ? solo.className : null,
        mutePressed: mute ? (mute.getAttribute('aria-pressed') === 'true' || mute.classList.contains('on')) : null,
        stripCls: s.className,
      };
    }).filter(x => x.soloPressed !== null);
    // Also check grid row solo buttons for sync
    const gridSoloOn = [...document.querySelectorAll('.rw-ms.on, button[aria-pressed="true"]')].map(b => b.getAttribute('aria-label') || b.title + ':' + b.textContent);
    return { strips, gridSoloOn };
  });

  // g.2.2: "Cool. Now just the drums together, without the bass."
  // Un-solo Bass, then solo the remaining 5 drum tracks (Snare, Clap, Hat, Open hat, Shaker) since Kick is already soloed.
  await p.click('button[aria-label="Solo Bass"]');
  for (const ch of ['Snare', 'Clap', 'Hat', 'Open hat', 'Shaker']) {
    await p.click(`button[aria-label="Solo ${ch}"]`);
  }
  await p.waitForTimeout(200);
  const g22State = await p.evaluate(() => {
    const strips = [...document.querySelectorAll('.rw-strip')].map(s => {
      const solo = s.querySelector('button[aria-label^="Solo "]');
      if (!solo) return null;
      return {
        ch: solo.getAttribute('aria-label').replace('Solo ', ''),
        soloOn: solo.getAttribute('aria-pressed') === 'true' || solo.classList.contains('on') || solo.classList.contains('active'),
        cls: solo.className,
      };
    }).filter(Boolean);
    return { strips };
  });

  await p.close();
  return { errs, init, g2State, g22State };
}

async function walkStudio(b) {
  const p = await b.newPage({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + STUDIO);
  await p.waitForFunction(() => window.DASH && window.DViz);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); });
  await p.waitForTimeout(400);

  const starterTiles = await p.evaluate(() => ({
    tab: state.tab,
    tileCount: document.querySelectorAll('#tiles .tile').length,
    titles: [...document.querySelectorAll('#tiles .tile h5')].map(h => h.textContent.trim()),
  }));

  // --- s.1: "Can I see this just for one insurer?" ---
  // Real user walk: click "+ Slicer" -> pick "Payer" -> pick "Heronwood Advantage"
  const beforeText = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile')].map(t => t.textContent.slice(0, 200)));
  await p.click('#dashslicers [data-dsladd]');
  await p.waitForTimeout(200);
  const slicerDims = await p.evaluate(() => [...document.querySelectorAll('#dslpop button, #dslpop [role="option"], #dslpop li')].map(e => e.textContent.trim()).filter(Boolean));
  // Pick Payer
  await p.locator('#dslpop').getByText('Payer', { exact: false }).first().click();
  await p.waitForTimeout(200);
  await p.locator('#dslpop').getByText('Heronwood', { exact: false }).first().click();
  await p.waitForTimeout(300);
  await p.keyboard.press('Escape');
  await p.waitForTimeout(200);
  const s1After = await p.evaluate(() => ({
    slicers: state.slicers,
    stripText: document.querySelector('#dashslicers').textContent.replace(/\s+/g, ' ').trim(),
    tileBadges: [...document.querySelectorAll('#tiles .tile')].map((t, i) => ({
      i,
      title: t.querySelector('h5')?.textContent.trim(),
      badges: [...t.querySelectorAll('.dsl-badge')].map(b => b.textContent.trim()),
      changedText: t.textContent.slice(0, 200),
    })),
  }));
  const s1ChangedCount = s1After.tileBadges.filter((t, i) => t.changedText !== beforeText[i]).length;

  // --- s.1.6: "Can I send this dashboard to a colleague for their review?" (child of s.1: filtered to one insurer) ---
  // Check ALL share/send/export/save/copy-link/HTML options in Studio while filtered to Heronwood Advantage!
  const s16Search = await p.evaluate(() => {
    const allControls = [...document.querySelectorAll('button, a, [role="menuitem"]')].map(el => ({
      text: (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80),
      title: (el.title || el.getAttribute('aria-label') || '').slice(0, 100),
      id: el.id || '',
      cls: (el.className || '').toString().slice(0, 40),
    }));
    const shareLike = allControls.filter(c => /share|send|colleague|review|copy link|permalink|url|snapshot|save|export|html|email|mail/i.test(c.text + ' ' + c.title + ' ' + c.id));
    const hasUrlHashSync = !!(location.hash && location.hash.length > 1);
    return { shareLike, hasUrlHashSync, currentUrl: location.href };
  });

  // Also test Export -> PDF while Heronwood slicer is active to see if exported review artifact preserves the s.1 filter!
  await p.locator('#v-dash button:has-text("Export")').first().click();
  await p.waitForTimeout(200);
  const [pdfDl] = await Promise.all([
    p.waitForEvent('download', { timeout: 30000 }),
    p.locator('.pr-menu button:has-text("PDF")').first().click(),
  ]);
  const pdfPath = path.join(__dirname, '_tmp_s16_check.pdf');
  await pdfDl.saveAs(pdfPath);
  const pdfBytes = fs.readFileSync(pdfPath);
  const pdfStr = pdfBytes.toString('latin1');
  const pdfCheck = {
    filename: pdfDl.suggestedFilename(),
    bytes: pdfBytes.length,
    isPdfHeader: pdfStr.startsWith('%PDF-'),
    mentionsHeronwood: /Heronwood/i.test(pdfStr),
    mentionsPayer: /Payer/i.test(pdfStr),
  };
  fs.unlinkSync(pdfPath);

  // Also check "Power BI · Tableau" tab to see what colleague-share/export options exist there
  const biBtn = p.locator('button:has-text("Power BI")').first();
  let biExports = [];
  if (await biBtn.count()) {
    await biBtn.click();
    await p.waitForTimeout(300);
    biExports = await p.evaluate(() => [...document.querySelectorAll('button, a')]
      .filter(el => el.getBoundingClientRect().width > 0)
      .map(el => ({ text: el.textContent.replace(/\s+/g, ' ').trim().slice(0, 80), title: el.title || '' }))
      .filter(x => /export|download|twb|pbip|tableau|power bi|html|share|send|copy|link/i.test(x.text + ' ' + x.title)));
    await p.evaluate(() => switchTab('dash'));
    await p.waitForTimeout(200);
  }

  // Clear slicer back to starter state for s.4, s.4.1, s.7, s.7.1, s.11
  await p.evaluate(() => { state.slicers = []; state.dashFocus = null; renderDash(); });
  await p.waitForTimeout(200);

  // --- s.4: "Can I get this into a slide for my board meeting?" ---
  await p.locator('#v-dash button:has-text("Export")').first().click();
  await p.waitForTimeout(200);
  const [pptxDl] = await Promise.all([
    p.waitForEvent('download', { timeout: 30000 }),
    p.locator('.pr-menu button:has-text("PowerPoint")').first().click(),
  ]);
  const pptxPath = path.join(__dirname, '_tmp_s4_check.pptx');
  await pptxDl.saveAs(pptxPath);
  const pptxBytes = fs.readFileSync(pptxPath);
  const pptxCheck = {
    filename: pptxDl.suggestedFilename(),
    bytes: pptxBytes.length,
    isZipHeader: pptxBytes[0] === 0x50 && pptxBytes[1] === 0x4b,
    hasSlidesXml: pptxBytes.includes(Buffer.from('ppt/slides/slide1.xml')),
    slideCountEstimate: [1, 2, 3, 4, 5, 6].filter(n => pptxBytes.includes(Buffer.from(`ppt/slides/slide${n}.xml`))).length,
  };
  fs.unlinkSync(pptxPath);

  // --- s.4.1: "Fine, can I at least print it?" ---
  // Spy on window.print() so Chrome doesn't open an interactive OS dialog
  await p.evaluate(() => {
    window.__printCalled = 0;
    window.__printHtmlLen = 0;
    window.__printSlides = 0;
    window.print = () => {
      window.__printCalled++;
      const pr = document.getElementById('prprint');
      window.__printHtmlLen = pr ? pr.innerHTML.length : 0;
      window.__printSlides = pr ? pr.querySelectorAll('.prp').length : 0;
    };
  });
  await p.locator('#v-dash button:has-text("Export")').first().click();
  await p.waitForTimeout(200);
  await p.locator('.pr-menu button:has-text("Print")').first().click();
  await p.waitForTimeout(400);
  const printExportCheck = await p.evaluate(() => ({
    printCalled: window.__printCalled,
    printHtmlLen: window.__printHtmlLen,
    printSlides: window.__printSlides,
    printingClass: document.body.classList.contains('pr-printing'),
  }));
  await p.evaluate(() => window.dispatchEvent(new Event('afterprint')));
  await p.waitForTimeout(150);

  // Also test "📰 Front page" printable one-page view!
  await p.locator('#v-dash button:has-text("Front page")').first().click();
  await p.waitForTimeout(400);
  const frontPageCheck = await p.evaluate(() => {
    const fp = document.querySelector('.fr-page');
    const stories = fp ? fp.querySelectorAll('section, .fr-story, article > *').length : 0;
    const hasPrintBtn = !!document.querySelector('[data-fr="print"]');
    return { open: !!fp && fp.getBoundingClientRect().height > 100, stories, hasPrintBtn };
  });
  await p.keyboard.press('Escape');
  await p.waitForTimeout(200);

  // --- s.7: "Can the dashboard tell my class the story, one chart at a time?" ---
  await p.locator('#v-dash button:has-text("Present")').first().click();
  await p.waitForTimeout(400);
  const presentSlide1 = await p.evaluate(() => ({
    title: document.querySelector('.pr-title')?.textContent.trim(),
    sentence: document.querySelector('.pr-sent')?.textContent.trim(),
    foot: document.querySelector('.pr-foot')?.textContent.trim(),
    hasChart: !!document.querySelector('.pr-chart svg, .pr-chart table'),
    dotCount: document.querySelectorAll('.pr-dots button').length,
  }));
  await p.keyboard.press('ArrowRight');
  await p.waitForTimeout(300);
  const presentSlide2 = await p.evaluate(() => ({
    title: document.querySelector('.pr-title')?.textContent.trim(),
    sentence: document.querySelector('.pr-sent')?.textContent.trim(),
    foot: document.querySelector('.pr-foot')?.textContent.trim(),
    hasChart: !!document.querySelector('.pr-chart svg, .pr-chart table'),
  }));
  await p.keyboard.press('Escape');
  await p.waitForTimeout(200);
  const presentClosed = await p.evaluate(() => !document.querySelector('.pr-slide') || getComputedStyle(document.querySelector('.pr-stage').parentElement).display === 'none' || !document.body.classList.contains('pr-on'));

  // --- s.7.1: "Can I make just one chart big for the projector?" ---
  const bigBtn = p.locator('#tiles .tile[data-ti="0"] button[title*="Make it big"]').first();
  await bigBtn.click();
  await p.waitForTimeout(300);
  const bigCheck = await p.evaluate(() => {
    const ov = [...document.querySelectorAll('[class*="full"], [class*="big"], [class*="light"], [class*="modal"], [class*="pr-"], #dfull, .dfull')]
      .filter(el => { const r = el.getBoundingClientRect(); return r.width > 900 && r.height > 500 && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden'; });
    const bigEl = ov[ov.length - 1];
    return {
      overlayCount: ov.length,
      bigCls: bigEl ? bigEl.className : null,
      bigId: bigEl ? bigEl.id : null,
      rect: bigEl ? { w: Math.round(bigEl.getBoundingClientRect().width), h: Math.round(bigEl.getBoundingClientRect().height) } : null,
      hasSvg: bigEl ? !!bigEl.querySelector('svg') : false,
      titleText: bigEl ? (bigEl.querySelector('h1,h2,h3,h4,h5,.title')?.textContent.trim() || bigEl.textContent.slice(0, 80)) : null,
    };
  });
  await p.keyboard.press('Escape');
  await p.waitForTimeout(200);
  const bigClosed = await p.evaluate(() => {
    const ov = [...document.querySelectorAll('#dfull, .dfull, .pr-stage')]
      .filter(el => el.getBoundingClientRect().width > 900 && getComputedStyle(el).display !== 'none');
    return ov.length === 0;
  });

  // --- s.11: "Pin the one number I need to watch in the corner, like a quest tracker in a game." ---
  // Real user walk: right-click a chart mark on tile 0 -> choose "Watch this number" -> verify corner HUD appears, shows value, and reacts to slicer!
  const markLoc = p.locator('#tiles .tile[data-ti="0"] [data-cfk]').first();
  const markRect = await markLoc.boundingBox();
  await p.mouse.click(markRect.x + markRect.width / 2, markRect.y + markRect.height / 2, { button: 'right' });
  await p.waitForTimeout(300);
  const ctxItems = await p.evaluate(() => [...document.querySelectorAll('.dk-menu button, [role="menu"] button, [class*="menu"] button')]
    .filter(b => b.getBoundingClientRect().width > 0)
    .map(b => b.textContent.trim()));
  const watchItem = p.locator('button:has-text("Watch this number")').first();
  let watchClicked = false;
  if (await watchItem.count()) {
    await watchItem.click();
    watchClicked = true;
    await p.waitForTimeout(300);
  }
  const watchAfterPin = await p.evaluate(() => {
    const box = document.getElementById('watchbox');
    const r = box ? box.getBoundingClientRect() : null;
    return {
      visible: !!box && !box.hidden && r.width > 0 && r.height > 0,
      rect: r ? { right: Math.round(r.right), bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) } : null,
      text: box ? box.textContent.replace(/\s+/g, ' ').trim() : '',
      rows: window.WATCH ? window.WATCH.rows() : [],
    };
  });
  // Now filter by a different payer to verify live/drift tracking in the quest tracker!
  await p.evaluate(() => DASH.addSlicer('payer', { values: ['HW'] }));
  await p.waitForTimeout(300);
  const watchAfterFilter = await p.evaluate(() => {
    const box = document.getElementById('watchbox');
    return box ? box.textContent.replace(/\s+/g, ' ').trim() : '';
  });

  await p.close();
  return {
    errs,
    starterTiles,
    s1: { slicerDims, s1ChangedCount, s1After },
    s16: { s16Search, pdfCheck, biExports },
    s4: { pptxCheck },
    s41: { printExportCheck, frontPageCheck },
    s7: { presentSlide1, presentSlide2, presentClosed },
    s71: { bigCheck, bigClosed },
    s11: { ctxItems, watchClicked, watchAfterPin, watchAfterFilter },
  };
}

(async () => {
  const b = await chromium.launch({ executablePath: CHROME });
  const groovy = await walkGroovy(b);
  const studio = await walkStudio(b);
  await b.close();
  const out = { groovy, studio };
  fs.writeFileSync(OUT_JSON, JSON.stringify(out, null, 2));
  console.log('Wrote', OUT_JSON);
  console.log('Groovy errs:', groovy.errs);
  console.log('Groovy g.2 soloed:', groovy.g2State.strips.filter(s => s.soloPressed).map(s => s.label));
  console.log('Groovy g.2.2 soloed:', groovy.g22State.strips.filter(s => s.soloOn).map(s => s.ch));
  console.log('Groovy drumGroupMention:', groovy.init.drumGroupMention);
  console.log('Studio errs:', studio.errs);
  console.log('Studio s.1 changed tiles:', studio.s1.s1ChangedCount, '/', studio.starterTiles.tileCount, '| strip:', studio.s1.s1After.stripText);
  console.log('Studio s.1.6 PDF:', studio.s16.pdfCheck, '| shareLike count:', studio.s16.s16Search.shareLike.length);
  console.log('Studio s.4 PPTX:', studio.s4.pptxCheck);
  console.log('Studio s.4.1 Print:', studio.s41.printExportCheck, '| Front page:', studio.s41.frontPageCheck);
  console.log('Studio s.7 Present:', studio.s7.presentSlide1.foot, '->', studio.s7.presentSlide2.foot, 'closed:', studio.s7.presentClosed);
  console.log('Studio s.7.1 Big:', studio.s71.bigCheck, 'closed:', studio.s71.bigClosed);
  console.log('Studio s.11 Watch:', studio.s11.watchClicked, studio.s11.watchAfterPin.visible, '| text:', studio.s11.watchAfterPin.text);
})().catch(e => { console.error(e); process.exit(1); });
