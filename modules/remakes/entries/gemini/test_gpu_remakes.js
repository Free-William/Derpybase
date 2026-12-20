#!/usr/bin/env node
// Real-GPU verification & capture harness for Gemini's blind-remakes GPU flex addendum (cloud/250).
// Run: NODE_PATH=C:/Users/lears/DERPYBase/.sandbox/site-deps/node_modules node test_gpu_remakes.js --real-gpu
const path = require("path");
const fs = require("fs");
const http = require("http");
const { chromium } = require("playwright");

const HERE = __dirname;
const SHOTS = path.join(HERE, "gpu-shots");
fs.mkdirSync(SHOTS, { recursive: true });

const REAL_GPU = process.argv.includes("--real-gpu");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const MIME = { ".html": "text/html; charset=utf-8", ".js": "application/javascript", ".css": "text/css", ".png": "image/png" };

function startServer(rootDir) {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const clean = (req.url || "/").split("?")[0];
      const fp = path.join(rootDir, clean.replace(/^\/+/, ""));
      if (!fp.startsWith(rootDir) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); res.end("404"); return;
      }
      res.writeHead(200, { "Content-Type": MIME[path.extname(fp)] || "application/octet-stream" });
      fs.createReadStream(fp).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => resolve({ server, port: server.address().port }));
  });
}

let passed = 0, failed = 0;
function check(name, cond, detail = "") {
  if (cond) { passed++; console.log(`  PASS  ${name}${detail ? " — " + detail : ""}`); }
  else { failed++; console.error(`  FAIL  ${name}${detail ? " — " + detail : ""}`); }
}

const PIECES = [
  { id: "v01-patient-journeys", expectedMarks: 120000, shot: "2026-12-20-blind-remakes-gemini-gpu-v01.png" },
  { id: "v03-gapminder-bubbles", expectedMarks: 200000, shot: "2026-12-20-blind-remakes-gemini-gpu-v03.png" },
  { id: "v06-cedar-valley-pop-health", expectedMarks: 120000, shot: "2026-12-20-blind-remakes-gemini-gpu-v06.png" },
  { id: "personal-best", expectedMarks: 250000, shot: "2026-12-20-blind-remakes-gemini-gpu-pb-equity.png" },
];

(async () => {
  const { server, port } = await startServer(HERE);
  const launchOpts = {
    headless: !REAL_GPU,
    args: REAL_GPU
      ? ["--enable-unsafe-webgpu", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--window-size=1440,900"]
      : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--window-size=1440,900"],
  };
  if (REAL_GPU && fs.existsSync(CHROME_PATH)) launchOpts.executablePath = CHROME_PATH;

  const browser = await chromium.launch(launchOpts);
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });

  const summary = [];

  for (const piece of PIECES) {
    console.log(`\n=== Verifying ${piece.id} ===`);
    const page = await context.newPage();
    const consoleErrs = [], pageErrs = [], extReqs = [];
    page.on("console", (m) => { if (m.type() === "error") consoleErrs.push(m.text()); });
    page.on("pageerror", (e) => pageErrs.push(String(e)));
    page.on("request", (req) => {
      const u = req.url();
      if (!u.startsWith(`http://127.0.0.1:${port}`) && !u.startsWith("data:") && !u.startsWith("blob:")) extReqs.push(u);
    });

    await page.goto(`http://127.0.0.1:${port}/${piece.id}/index.html`, { waitUntil: "networkidle" });
    await page.waitForTimeout(550);

    const t0 = await page.evaluate(() => window.__GEMINI_GPU__);
    check(`${piece.id}: WebGL2 shader compiled & active`, t0 && t0.shaderCompiled && t0.active, `${t0?.backend} · ${t0?.renderer}`);
    if (REAL_GPU) {
      check(`${piece.id}: Real hardware GPU (software_gl=false)`, t0 && t0.software_gl === false, `renderer=${t0?.renderer}; webgpu=${t0?.webgpuAvailable} (${t0?.webgpuAdapter})`);
    }
    check(`${piece.id}: Mark count >= ${piece.expectedMarks.toLocaleString()}`, t0 && t0.markCount >= piece.expectedMarks * 0.98, `${t0?.markCount?.toLocaleString()} marks`);
    check(`${piece.id}: Frames rendered > 0`, t0 && t0.framesRendered > 0, `${t0?.framesRendered} frames, ${t0?.lastDrawMs}ms draw`);

    // Ensure Dark + Arcade Neon PR 684 shader look for crisp GPU captures
    const isLight = await page.evaluate(() => document.documentElement.dataset.theme !== "dark");
    if (isLight) await page.click("#btnTheme");
    await page.click("#btnShaderLook");
    await page.waitForTimeout(350);
    const tArcade = await page.evaluate(() => window.__GEMINI_GPU__);
    check(`${piece.id}: Arcade Neon shader look active`, tArcade && tArcade.look === "arcade", `treatment=${tArcade?.treatment}`);

    // Capture crisp real-GPU dark Arcade Neon hero shot
    if (piece.id === "v01-patient-journeys") {
      await page.screenshot({ path: path.join(SHOTS, piece.shot) });
    } else if (piece.id === "v03-gapminder-bubbles") {
      await page.screenshot({ path: path.join(SHOTS, piece.shot) });
    } else if (piece.id === "v06-cedar-valley-pop-health") {
      // Test Direct Age-Adjustment live GPU morph + capture
      await page.click("#btnQuickAge");
      await page.waitForTimeout(450);
      await page.screenshot({ path: path.join(SHOTS, piece.shot) });
      // Also test Quadrant & County Map lenses
      await page.click('[data-mode="quadrant"]');
      await page.waitForTimeout(250);
      await page.click('[data-mode="map"]');
      await page.waitForTimeout(250);
    } else if (piece.id === "personal-best") {
      await page.screenshot({ path: path.join(SHOTS, piece.shot) });
      // Lens 2 Claims + OOP Galaxy
      await page.click('[data-lens="claims"]');
      await page.waitForTimeout(400);
      await page.screenshot({ path: path.join(SHOTS, "2026-12-20-blind-remakes-gemini-gpu-pb-claims.png") });
      // Lens 3 Quarantine Barrier -> Toggle OFF to trigger live GPU Breach Shader!
      await page.click('[data-lens="busters"]');
      await page.waitForTimeout(350);
      await page.click("#btnToggleGateMain");
      await page.waitForTimeout(450);
      await page.screenshot({ path: path.join(SHOTS, "2026-12-20-blind-remakes-gemini-gpu-pb-breach.png") });
      // Restore Gate ON
      await page.click("#btnToggleGateMain");
      await page.waitForTimeout(250);
    }

    // Test Look B HUD Radial 6-wedge ring
    await page.click('[data-look-btn="hud"]');
    await page.waitForTimeout(200);
    await page.keyboard.press("r");
    await page.waitForTimeout(200);
    const radialOpen = await page.evaluate(() => document.getElementById("radialRing").classList.contains("open"));
    check(`${piece.id}: Look B HUD 6-wedge radial ring opens`, radialOpen);
    await page.keyboard.press("Escape");

    // Test No-GPU Simple Fallback toggle and restore
    await page.click("#btnGpuToggle");
    await page.waitForTimeout(200);
    const tFall = await page.evaluate(() => window.__GEMINI_GPU__);
    check(`${piece.id}: No-GPU Simple Fallback toggles cleanly`, tFall && tFall.fallback === true && tFall.active === false);
    await page.click("#btnGpuToggle");
    await page.waitForTimeout(200);
    const tRest = await page.evaluate(() => window.__GEMINI_GPU__);
    check(`${piece.id}: GPU flex restores cleanly`, tRest && tRest.active === true && tRest.fallback === false);

    // Test Calm mode & Accessible Table
    await page.click("#btnCalm");
    await page.waitForTimeout(150);
    const calmOn = await page.evaluate(() => document.documentElement.dataset.calm === "1");
    check(`${piece.id}: Calm / reduced-motion activates`, calmOn);
    await page.click("#btnTableTop");
    await page.waitForTimeout(150);
    const tableOpen = await page.evaluate(() => document.getElementById("modalBg").classList.contains("open") && document.querySelectorAll(".dt tbody tr").length > 0);
    check(`${piece.id}: Accessible Data Table renders rows`, tableOpen);

    check(`${piece.id}: Zero console/page errors & zero external network requests`, consoleErrs.length === 0 && pageErrs.length === 0 && extReqs.length === 0,
      `console=${consoleErrs.length} page=${pageErrs.length} net=${extReqs.length}`);
    if (consoleErrs.length) console.error("  consoleErrs:", consoleErrs);
    if (pageErrs.length) console.error("  pageErrs:", pageErrs);

    summary.push({ piece: piece.id, renderer: t0?.renderer, webgpu: t0?.webgpuAvailable, adapter: t0?.webgpuAdapter, marks: t0?.markCount, drawMs: t0?.lastDrawMs, software_gl: t0?.software_gl });
    await page.close();
  }

  await browser.close();
  server.close();
  console.log(`\n=== SUMMARY (${passed} PASS / ${failed} FAIL) ===`);
  console.log(JSON.stringify(summary, null, 2));
  process.exit(failed > 0 ? 1 : 0);
})();
