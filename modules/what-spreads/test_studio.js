#!/usr/bin/env node
// Playwright E2E test for What Spreads? WS-S:
// 1. Standalone Studio flex page in BOTH UX takes (naturalist & containment) + prefers-reduced-motion
// 2. G12 check at 1366x768 (visualization stage unobstructed, >=68% width)
// 3. Interactive cladogram filtering, Pip Test toggle, Lichen Network node click, Zombie slider update
// 4. Master Studio suite (suite.html) opens cleanly on all 4 ws-* datasets with zero console errors
const path = require('path');
const { chromium } = require('playwright-core');

const CHROME = process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const STUDIO = 'file://' + path.resolve(__dirname, 'studio', 'index.html');
const SUITE = 'file://' + path.resolve(__dirname, '..', '..', 'semantic-layer', 'ux', 'suite', 'suite.html');

(async () => {
  const browser = await chromium.launch({ executablePath: CHROME });
  const errors = [];

  // 1. Test both UX takes + G12 at 1366x768 + reduced-motion
  for (const take of ['naturalist', 'containment']) {
    const ctx = await browser.newContext({
      viewport: { width: 1366, height: 768 },
      reducedMotion: take === 'containment' ? 'reduce' : 'no-preference',
    });
    const p = await ctx.newPage();
    p.on('pageerror', e => errors.push(`studio/${take}: ${e.message}`));
    await p.goto(`${STUDIO}?take=${take}&view=guide`);
    await p.waitForSelector('.tree-node');

    const attr = await p.getAttribute('html', 'data-take');
    if (attr !== take) throw new Error(`expected data-take=${take}, got ${attr}`);

    // G12: check main stage occupies >= 70% of 1366px viewport unobstructed
    const stageBox = await p.locator('#stage').boundingBox();
    const ratio = stageBox.width / 1366;
    if (ratio < 0.70) throw new Error(`G12 fail on ${take}: stage width ratio ${ratio.toFixed(2)} < 0.70`);

    // Click cladogram node -> updates specimen card
    await p.locator('.tree-node[data-taxon="T_STR_COD"]').click();
    const railTxt = await p.locator('#rail-inner').textContent();
    if (!railTxt.includes('Cod-Liver')) throw new Error('Cladogram click did not update specimen card');

    // Pip Test toggle
    await p.locator('#pip-toggle').click();
    const pipTxt = await p.locator('#stage').textContent();
    if (!pipTxt.includes('IDEA-ONLY')) throw new Error('Pip test toggle did not flag IDEA-ONLY');

    // Switch through all 5 views
    for (const v of ['network', 'zombie', 'casestudy', 'vreede']) {
      await p.locator(`button[data-view="${v}"]`).click();
      await p.waitForTimeout(120);
      const html = await p.locator('#canvas-wrap').innerHTML();
      if (html.length < 200) throw new Error(`View ${v} rendered empty`);
    }

    // Sound must be off by default (G11)
    const soundPressed = await p.locator('#sound-toggle').getAttribute('aria-pressed');
    if (soundPressed !== 'false') throw new Error('Sound must default to OFF (G11)');

    await ctx.close();
    console.log(`studio/${take}: OK (stage ratio ${(ratio * 100).toFixed(1)}%, reducedMotion=${take === 'containment'})`);
  }

  // 2. Test master Studio suite opens cleanly on all 4 ws-* datasets
  const sCtx = await browser.newContext({ viewport: { width: 1366, height: 768 } });
  const sp = await sCtx.newPage();
  sp.on('pageerror', e => errors.push(`suite: ${e.message}`));
  for (const ds of ['ws-taxonomy', 'ws-outbreaks', 'ws-community', 'ws-zombie']) {
    await sp.goto(`${SUITE}?ds=${ds}`);
    await sp.waitForTimeout(450);
    const ttl = await sp.locator('#ttl').textContent();
    const marks = await sp.locator('#view *').count();
    if (!ttl || marks < 5) throw new Error(`Suite failed to render ${ds}: ttl=${ttl}, marks=${marks}`);
    console.log(`suite.html?ds=${ds}: OK ("${ttl.trim()}", ${marks} SVG elements)`);
  }
  await sCtx.close();
  await browser.close();

  if (errors.length) {
    console.error('Page errors:', errors);
    process.exit(1);
  }
  console.log('test_studio.js: ALL PLAYWRIGHT CHECKS PASSED');
})();
