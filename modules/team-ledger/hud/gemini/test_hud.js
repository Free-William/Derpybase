// SPDX-License-Identifier: Apache-2.0
// Real-browser verification + WCAG contrast audit + GPU/no-GPU fallback + screenshot generator
// for modules/team-ledger/hud/gemini.
// Run: NODE_PATH=.../node_modules CHROME="C:\Program Files\Google\Chrome\Application\chrome.exe" node test_hud.js [--screenshots]
'use strict';
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const HERE = __dirname;
const PAGE = path.resolve(HERE, 'index.html');
const PORT_PAGE = path.resolve(HERE, 'portability_demo.html');
const SHOTS = path.resolve(HERE, 'screenshots');
const TAKE_SHOTS = process.argv.includes('--screenshots');

let checks = 0;
let fails = 0;
function ok(cond, msg) {
  checks++;
  console.log((cond ? 'ok   ' : 'FAIL ') + msg);
  if (!cond) fails++;
}

function fileUrl(p, query) {
  return 'file:///' + p.replace(/\\/g, '/') + (query || '');
}

async function contrastAudit(page) {
  return page.evaluate(() => {
    function parseRgb(str) {
      const m = String(str || '').match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/);
      if (!m) return null;
      return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]];
    }
    function lum(rgb) {
      const a = rgb.slice(0, 3).map(v => {
        v /= 255;
        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
      });
      return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2];
    }
    function composite(fg, bg) {
      const a = fg[3];
      return [
        fg[0] * a + bg[0] * (1 - a),
        fg[1] * a + bg[1] * (1 - a),
        fg[2] * a + bg[2] * (1 - a),
        1
      ];
    }
    function effectiveBg(el) {
      const chain = [];
      let cur = el;
      while (cur && cur.nodeType === 1) {
        const bg = parseRgb(getComputedStyle(cur).backgroundColor);
        if (bg && bg[3] > 0.01) chain.push(bg);
        cur = cur.parentElement;
      }
      let out = [8, 16, 23, 1];
      for (let i = chain.length - 1; i >= 0; i--) out = composite(chain[i], out);
      return out;
    }
    const bad = [];
    let checked = 0;
    const nodes = document.querySelectorAll('h1,h2,h3,h4,p,a,button,span,label,summary,b,div.hud-who-what');
    for (const el of nodes) {
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) continue;
      const st = getComputedStyle(el);
      if (st.visibility === 'hidden' || st.display === 'none' || parseFloat(st.opacity) < 0.6) continue;
      const ownText = Array.from(el.childNodes).filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join('');
      if (!ownText) continue;
      const fg = parseRgb(st.color);
      if (!fg) continue;
      const bg = effectiveBg(el);
      const l1 = Math.max(lum(fg), lum(bg));
      const l2 = Math.min(lum(fg), lum(bg));
      const ratio = (l1 + 0.05) / (l2 + 0.05);
      const fsPx = parseFloat(st.fontSize) || 13;
      const bold = (parseInt(st.fontWeight, 10) || 400) >= 700;
      const minRatio = (fsPx >= 18 || (fsPx >= 14 && bold)) ? 3.0 : 4.5;
      checked++;
      if (ratio < minRatio) {
        bad.push({ tag: el.tagName, cls: el.className, text: ownText.slice(0, 32), ratio: +ratio.toFixed(2), min: minRatio, fg: st.color, bg: bg.slice(0, 3).map(Math.round) });
      }
    }
    return { checked, bad };
  });
}

(async () => {
  if (TAKE_SHOTS) fs.mkdirSync(SHOTS, { recursive: true });
  const launchOpts = {
    headless: true,
    args: ['--no-sandbox', '--enable-webgl', '--ignore-gpu-blocklist']
  };
  if (process.env.CHROME) launchOpts.executablePath = process.env.CHROME;

  const browser = await chromium.launch(launchOpts);
  const looks = ['tactical-vector', 'cartographer-astrolabe', 'orbital-holodeck', 'kinetic-prism'];

  // 1. Test all 4 looks in standard mode (WebGL2 enabled where applicable)
  for (const look of looks) {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('pageerror', e => errs.push(e.message));
    page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });

    await page.goto(fileUrl(PAGE, '?look=' + look));
    await page.waitForFunction(() => window.LEDGER_HUD && document.querySelectorAll('.hud-matrix-row').length > 10, null, { timeout: 15000 });
    await page.waitForTimeout(250);

    // Pick a rich 4-contributor task (PR 910 spans ChatGPT, Claude, Gemini & CI checks!)
    await page.evaluate(() => { window.LEDGER_HUD.pickEntity('task', 'PR 910'); });
    await page.waitForTimeout(250);

    const info = await page.evaluate(() => {
      const st = window.LEDGER_HUD.shell.getState();
      const stageRect = document.querySelector('#hud-stage').getBoundingClientRect();
      const drawerRect = document.querySelector('#hud-drawer').getBoundingClientRect();
      const gauges = document.querySelectorAll('.hud-gauge-dial-wrap').length;
      const radarPts = document.querySelectorAll('.hud-radar-host polygon').length;
      const mmCanvas = document.querySelector('.hud-minimap-host canvas');
      const mmPix = (() => {
        if (!mmCanvas) return 0;
        const d = mmCanvas.getContext('2d').getImageData(0, 0, mmCanvas.width, mmCanvas.height).data;
        let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i] > 0) n++; return n;
      })();
      const flowArcs = document.querySelectorAll('.hud-flow-arc').length;
      const rows = document.querySelectorAll('.hud-matrix-row').length;
      const pill = document.querySelector('#hud-renderer-pill').textContent;
      const soundPressed = document.querySelector('#hud-sound-btn').getAttribute('aria-pressed');
      return {
        st, stageRect: { w: stageRect.width, h: stageRect.height, x: stageRect.x },
        drawerRect: { w: drawerRect.width, x: drawerRect.x },
        gauges, radarPts, mmPix, flowArcs, rows, pill, soundPressed
      };
    });

    ok(errs.length === 0, `[${look}] zero console/page errors (${errs.join('; ')})`);
    ok(info.st.look === look, `[${look}] active look matches`);
    ok(info.stageRect.w > 900 && info.stageRect.h > 600, `[${look}] primary viz stage always visible (${Math.round(info.stageRect.w)}x${Math.round(info.stageRect.h)})`);
    ok(info.drawerRect.x >= info.stageRect.x + info.stageRect.w - 2, `[${look}] inspector drawer sits on the right`);
    ok(info.gauges === 3, `[${look}] 3 procedural cloud AI gauges rendered`);
    ok(info.radarPts >= 1, `[${look}] procedural role radar rendered`);
    ok(info.mmPix > 100, `[${look}] interactive spatial minimap has drawn pixels (${info.mmPix})`);
    ok(info.flowArcs >= 1, `[${look}] chronological handoff flow trajectories rendered (${info.flowArcs} arcs)`);
    ok(info.rows >= 30, `[${look}] task matrix rendered (${info.rows} rows)`);
    ok(info.soundPressed === 'false', `[${look}] sound is muted by default`);

    const audit = await contrastAudit(page);
    ok(audit.bad.length === 0, `[${look}] WCAG AA contrast passes (${audit.checked} text nodes, ${audit.bad.length} failures` + (audit.bad.length ? ': ' + JSON.stringify(audit.bad.slice(0, 3)) : '') + ')');

    if (TAKE_SHOTS) {
      await page.screenshot({ path: path.join(SHOTS, `${look}.png`) });
    }

    // Test folding the right drawer on the first look + capture folded shot
    if (look === 'tactical-vector') {
      await page.click('#hud-fold-btn');
      await page.waitForTimeout(260);
      const foldedInfo = await page.evaluate(() => ({
        stageW: document.querySelector('#hud-stage').getBoundingClientRect().width,
        drawerW: document.querySelector('#hud-drawer').getBoundingClientRect().width,
        folded: document.querySelector('.hud-workspace').classList.contains('drawer-folded')
      }));
      ok(foldedInfo.folded && foldedInfo.drawerW <= 50 && foldedInfo.stageW > 1350, `[${look}] right drawer folds cleanly to slim rail (drawer=${Math.round(foldedInfo.drawerW)}px, stage=${Math.round(foldedInfo.stageW)}px)`);
      if (TAKE_SHOTS) {
        await page.screenshot({ path: path.join(SHOTS, 'tactical-vector-folded.png') });
      }
      // Re-open with keyboard shortcut ]
      await page.keyboard.press(']');
      await page.waitForTimeout(200);
      ok(!(await page.evaluate(() => document.querySelector('.hud-workspace').classList.contains('drawer-folded'))), `[${look}] keyboard shortcut ] restores right drawer`);
    }

    // Test reduced motion on tactical-vector & orbital-holodeck
    if (look === 'tactical-vector' || look === 'orbital-holodeck') {
      await page.click('#hud-motion-btn');
      await page.waitForTimeout(150);
      const calm = await page.evaluate(() => ({
        bodyCalm: document.body.classList.contains('hud-calm'),
        sweeps: document.querySelectorAll('.hud-radar-sweep').length,
        animFlows: document.querySelectorAll('.hud-flow-animated').length
      }));
      ok(calm.bodyCalm && calm.sweeps === 0 && calm.animFlows === 0, `[${look}] Less Motion stops radar sweeps and animated flow dashes`);
    }

    await ctx.close();
  }

  // 2. Test explicit Software Fallback (?nogpu=1 AND real --disable-webgl browser!) for BOTH WebGL2 looks
  const noGpuBrowser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROME || undefined,
    args: ['--no-sandbox', '--disable-webgl', '--disable-webgl2', '--disable-gpu']
  });
  for (const look of ['orbital-holodeck', 'kinetic-prism']) {
    const ctx = await noGpuBrowser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('pageerror', e => errs.push(e.message));
    await page.goto(fileUrl(PAGE, '?look=' + look));
    await page.waitForFunction(() => window.LEDGER_HUD && document.querySelectorAll('.hud-matrix-row').length > 10, null, { timeout: 15000 });
    await page.evaluate(() => { window.LEDGER_HUD.pickEntity('task', 'PR 910'); });
    await page.waitForTimeout(200);
    const fb = await page.evaluate(() => {
      const backdropRenderer = document.querySelector('.hud-backdrop-canvas').getAttribute('data-renderer');
      const gaugeRenderers = Array.from(document.querySelectorAll('.hud-gauge-dial-wrap canvas')).map(c => c.getAttribute('data-renderer'));
      const inked = Array.from(document.querySelectorAll('.hud-gauge-dial-wrap canvas')).map(c => {
        const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
        let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i] > 0) n++; return n;
      });
      const pill = document.querySelector('#hud-renderer-pill').textContent;
      return { backdropRenderer, gaugeRenderers, inked, pill };
    });
    ok(errs.length === 0, `[${look} NO-GPU] zero errors with --disable-webgl2`);
    ok(fb.backdropRenderer === 'canvas2d-fallback', `[${look} NO-GPU] backdrop auto-fell back to canvas2d-fallback (${fb.backdropRenderer})`);
    ok(fb.gaugeRenderers.every(r => r === 'canvas2d-fallback'), `[${look} NO-GPU] all 3 gauges auto-fell back to canvas2d-fallback`);
    ok(fb.inked.every(n => n > 40), `[${look} NO-GPU] all 3 fallback gauges drew crisp pixels (${fb.inked.join(',')})`);
    if (TAKE_SHOTS && look === 'orbital-holodeck') {
      await page.screenshot({ path: path.join(SHOTS, 'orbital-holodeck-fallback.png') });
    }
    await ctx.close();
  }
  await noGpuBrowser.close();

  // 3. Test OS prefers-reduced-motion: reduce emulation
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
    const page = await ctx.newPage();
    await page.goto(fileUrl(PAGE, '?look=tactical-vector'));
    await page.waitForFunction(() => window.LEDGER_HUD);
    const reduced = await page.evaluate(() => ({
      calm: window.LEDGER_HUD.shell.getState().reducedMotion,
      bodyCalm: document.body.classList.contains('hud-calm'),
      sweeps: document.querySelectorAll('.hud-radar-sweep').length
    }));
    ok(reduced.calm && reduced.bodyCalm && reduced.sweeps === 0, '[OS reducedMotion] honors prefers-reduced-motion: reduce automatically');
    await ctx.close();
  }

  // 4. Test Second-View Studio Portability Proof (zero ledger code!)
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('pageerror', e => errs.push(e.message));
    await page.goto(fileUrl(PORT_PAGE, '?look=cartographer-astrolabe'));
    await page.waitForFunction(() => document.querySelectorAll('.hud-matrix-row').length === 6);
    const portInfo = await page.evaluate(() => ({
      hasLedger: typeof window.LEDGER !== 'undefined',
      gauges: document.querySelectorAll('.hud-gauge-dial-wrap').length,
      rows: document.querySelectorAll('.hud-matrix-row').length,
      title: document.querySelector('h1').textContent
    }));
    ok(errs.length === 0 && !portInfo.hasLedger && portInfo.gauges === 3 && portInfo.rows === 6, '[portability_demo] identical StudioHud components render unrelated Clinic Ops frame with zero ledger code');
    if (TAKE_SHOTS) {
      await page.screenshot({ path: path.join(SHOTS, 'portability-demo.png') });
    }
    await ctx.close();
  }

  await browser.close();
  console.log(`\nSummary: ${checks - fails}/${checks} checks passed, ${fails} failed.`);
  process.exit(fails ? 1 : 0);
})();
