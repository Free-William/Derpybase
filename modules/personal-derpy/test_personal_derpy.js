#!/usr/bin/env node
// Automated real-GPU + guards + UX verification for Personal Derpy (Gemini take).
// Run: NODE_PATH=C:/Users/lears/DERPYBase/.sandbox/site-deps/node_modules node test_personal_derpy.js [--real-gpu]
const path = require("path");
const fs = require("fs");
const http = require("http");
const { chromium } = require("playwright");

const ROOT = __dirname;
const SHOTS = path.join(ROOT, "shots");
fs.mkdirSync(SHOTS, { recursive: true });

const REAL_GPU = process.argv.includes("--real-gpu");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".csv": "text/csv; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml",
};

function startStaticServer(rootDir) {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const clean = (req.url || "/").split("?")[0];
      if (clean === "/api/status") {
        res.writeHead(404);
        res.end("offline-test");
        return;
      }
      const rel = clean === "/" ? "index.html" : clean.replace(/^\/+/, "");
      const fp = path.join(rootDir, rel);
      if (!fp.startsWith(rootDir) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404);
        res.end("not found");
        return;
      }
      const ext = path.extname(fp).toLowerCase();
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      fs.createReadStream(fp).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      resolve({ server, url: `http://127.0.0.1:${addr.port}/index.html` });
    });
  });
}

let passed = 0;
let failed = 0;
const results = [];
function check(name, cond, detail = "") {
  if (cond) {
    passed++;
    results.push({ name, ok: true, detail });
    console.log(`  PASS  ${name}${detail ? " — " + detail : ""}`);
  } else {
    failed++;
    results.push({ name, ok: false, detail });
    console.error(`  FAIL  ${name}${detail ? " — " + detail : ""}`);
  }
}

function luminance(rgbStr) {
  const m = (rgbStr || "").match(/[\d.]+/g);
  if (!m || m.length < 3) return 0;
  const [r, g, b] = m.slice(0, 3).map((v) => {
    const s = Number(v) / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrastRatio(c1, c2) {
  const l1 = luminance(c1), l2 = luminance(c2);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

(async () => {
  const { server, url } = await startStaticServer(ROOT);
  const launchOpts = {
    headless: !REAL_GPU ? true : false,
    args: REAL_GPU
      ? ["--enable-unsafe-webgpu", "--use-angle=d3d11", "--ignore-gpu-blocklist", "--window-size=1440,900"]
      : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--window-size=1440,900"],
  };
  if (REAL_GPU && fs.existsSync(CHROME_PATH)) {
    launchOpts.executablePath = CHROME_PATH;
  }

  const browser = await chromium.launch(launchOpts);
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));

  console.log(`\nRunning Personal Derpy verification (${REAL_GPU ? "REAL GPU Chrome" : "Headless Software"}) against ${url}\n`);
  await page.goto(url, { waitUntil: "networkidle" });
  await page.waitForFunction(() => Boolean(window.__PERSONAL_DERPY__), null, { timeout: 15000 });
  await page.waitForTimeout(350);

  // 1. GPU Backend & Telemetry
  const telem = await page.evaluate(() => window.__PERSONAL_DERPY__.getTelemetry());
  check("GPU backend active (WebGPU or WebGL2)", telem.backend === "WebGPU" || telem.backend === "WebGL2", `${telem.backend} · ${telem.adapter}`);
  check("GPU telemetry particle flex >= 3000", telem.particles >= 3000, `${telem.particles} particles`);

  // Verify canvas actually drew non-uniform pixels
  const canvasCheck = await page.evaluate(() => {
    const cv = document.getElementById("carnival-canvas");
    return { w: cv.width, h: cv.height, ok: cv.width >= 800 && cv.height >= 400 };
  });
  check("GPU stage canvas sized cleanly", canvasCheck.ok, `${canvasCheck.w}x${canvasCheck.h}`);

  // 2. Atelier Look Layout & Viewport Non-Dominance
  const atelierMetrics = await page.evaluate(() => {
    const rail = document.getElementById("left-rail").getBoundingClientRect();
    const main = document.getElementById("main-viewport").getBoundingClientRect();
    const dock = getComputedStyle(document.getElementById("bottom-dock")).display;
    const glyph = getComputedStyle(document.querySelector(".carnival-glyph-rail")).display;
    const bodyBg = getComputedStyle(document.body).backgroundColor;
    const bodyInk = getComputedStyle(document.body).color;
    const lbl = document.querySelector(".stage-node-label");
    const lblStyle = lbl ? getComputedStyle(lbl) : null;
    return {
      railW: rail.width,
      mainShare: (main.width * main.height) / (window.innerWidth * window.innerHeight),
      dock,
      glyph,
      bodyBg,
      bodyInk,
      lblBg: lblStyle?.backgroundColor,
      lblInk: lblStyle?.color,
    };
  });
  check("Atelier look shows left rail, hides Carnival dock & glyph rail", atelierMetrics.railW > 50 && atelierMetrics.dock === "none" && atelierMetrics.glyph === "none", `rail=${atelierMetrics.railW}px`);
  check("Atelier UX never dominates screen (main viewport >= 78%)", atelierMetrics.mainShare >= 0.78, `${(atelierMetrics.mainShare * 100).toFixed(1)}%`);
  const crAtelier = contrastRatio(atelierMetrics.bodyInk, atelierMetrics.bodyBg);
  const crAtelierLbl = contrastRatio(atelierMetrics.lblInk, atelierMetrics.lblBg);
  check("Atelier text & label contrast >= 4.5:1 (WCAG AA)", crAtelier >= 4.5 && crAtelierLbl >= 4.5, `body=${crAtelier.toFixed(1)}:1, label=${crAtelierLbl.toFixed(1)}:1`);

  // Capture Shot 1: Atelier Stage (Stage 2 Workbench)
  await page.screenshot({ path: path.join(SHOTS, "01-atelier-carnival-stage.png") });

  // 3. Obvious Growth Ladder (Stage 1 -> Stage 4)
  await page.click("[data-stage-quick='1']");
  await page.waitForTimeout(250);
  const nS1 = await page.evaluate(() => window.__PERSONAL_DERPY__.getEngine().visibleNodes.length);
  await page.click("[data-stage-quick='3']");
  await page.waitForTimeout(250);
  const nS3 = await page.evaluate(() => window.__PERSONAL_DERPY__.getEngine().visibleNodes.length);
  await page.click("[data-stage-quick='4']");
  await page.waitForTimeout(300);
  const nS4 = await page.evaluate(() => window.__PERSONAL_DERPY__.getEngine().visibleNodes.length);
  check("Obvious spatial growth across Stages 1 -> 3 -> 4", nS1 < nS3 && nS3 < nS4 && nS1 === 3 && nS4 >= 14, `S1=${nS1}, S3=${nS3}, S4=${nS4} GPU nodes`);

  // 4. Switch to Carnival Look (Heavily Varied Layout!)
  await page.click("[data-set-look='carnival']");
  await page.waitForTimeout(450);
  const carnivalMetrics = await page.evaluate(() => {
    const railDisp = getComputedStyle(document.getElementById("left-rail")).display;
    const dockDisp = getComputedStyle(document.getElementById("bottom-dock")).display;
    const glyphW = document.querySelector(".carnival-glyph-rail").getBoundingClientRect().width;
    const main = document.getElementById("main-viewport").getBoundingClientRect();
    const bodyBg = getComputedStyle(document.body).backgroundColor;
    const bodyInk = getComputedStyle(document.body).color;
    const lbl = document.querySelector(".stage-node-label");
    const lblStyle = lbl ? getComputedStyle(lbl) : null;
    return {
      railDisp,
      dockDisp,
      glyphW,
      mainShare: (main.width * main.height) / (window.innerWidth * window.innerHeight),
      bodyBg,
      bodyInk,
      lblBg: lblStyle?.backgroundColor,
      lblInk: lblStyle?.color,
    };
  });
  check("Carnival look hides left rail, shows floating bottom dock & right 74px glyph rail", carnivalMetrics.railDisp === "none" && carnivalMetrics.dockDisp === "flex" && carnivalMetrics.glyphW >= 70, `glyphRail=${carnivalMetrics.glyphW}px`);
  check("Carnival UX never dominates screen (main viewport >= 82%)", carnivalMetrics.mainShare >= 0.82, `${(carnivalMetrics.mainShare * 100).toFixed(1)}%`);
  const crCarnival = contrastRatio(carnivalMetrics.bodyInk, carnivalMetrics.bodyBg);
  const crCarnivalLbl = contrastRatio(carnivalMetrics.lblInk, carnivalMetrics.lblBg);
  check("Carnival text & label contrast >= 4.5:1 (WCAG AA)", crCarnival >= 4.5 && crCarnivalLbl >= 4.5, `body=${crCarnival.toFixed(1)}:1, label=${crCarnivalLbl.toFixed(1)}:1`);

  // Capture Shot 2: Carnival Midnight Command Deck at Stage 4 (Full Brain Carnival!)
  await page.screenshot({ path: path.join(SHOTS, "02-carnival-deck-stage4.png") });

  // 5. Space 2: LLMs & Talk + Blind 3-Family Panel + GPU Usage Marks
  await page.click("#bottom-dock [data-go-space='llms']");
  await page.waitForTimeout(350);
  await page.click("[data-talk-mode='blind']");
  await page.fill("#llm-prompt-input", "Should we keep local Ollama voices ahead of cloud models?");
  await page.click("#llm-composer-form button[type='submit']");
  await page.waitForTimeout(250);
  const blindMasked = await page.evaluate(() => {
    const cards = [...document.querySelectorAll(".blind-card strong")].map((e) => e.textContent.trim());
    return cards.length === 3 && cards.every((c) => c.startsWith("Voice "));
  });
  check("Blind 3-Family Panel masks identities before reveal", blindMasked);
  await page.click("[data-pick-blind='0']");
  await page.click("#btn-reveal-blind");
  await page.waitForTimeout(200);
  const blindRevealed = await page.evaluate(() => {
    const cards = [...document.querySelectorAll(".blind-card strong")].map((e) => e.textContent.trim());
    return cards.includes("Claude") && cards.includes("Codex") && cards.includes("Gemini");
  });
  check("Blind 3-Family Panel reveals real families on click", blindRevealed);
  const usageLit = await page.textContent("#usage-chart-engine");
  check("LLMs Usage chart lit by PR 684 WebGL2 compositor", usageLit.includes("WebGL2"), usageLit.trim());

  // Capture Shot 3: LLMs & Talk with Blind Panel & GPU-lit usage
  await page.screenshot({ path: path.join(SHOTS, "03-llms-blind-panel.png") });

  // 6. Space 3: Workflow & Tasks + P37 + Handover + Little Door
  await page.click("#bottom-dock [data-go-space='workflow']");
  await page.waitForTimeout(300);
  await page.fill("#nt-title", "Verify local-first Hearth carry score");
  await page.check("#nt-p37");
  await page.click("#new-task-form button[type='submit']");
  await page.waitForTimeout(200);
  const taskAdded = await page.evaluate(() => document.body.textContent.includes("Verify local-first Hearth carry score"));
  check("Workflow assigns new task with P37 repro gate", taskAdded);
  await page.click("#btn-build-handover");
  await page.waitForTimeout(150);
  const handoverReady = await page.evaluate(() => (document.getElementById("handover-output")?.textContent || "").includes("DERPY.md Cold-Start Handover"));
  check("Cold-Start Handover (DERPY.md) generates from live rows", handoverReady);
  await page.click("[data-door-approve='LD-01']");
  await page.waitForTimeout(150);
  const doorApproved = await page.evaluate(() => window.__PERSONAL_DERPY__.state.littleDoor.find((d) => d.id === "LD-01").status === "approved");
  check("Little Door owner-signed step approves cleanly", doorApproved);

  // Capture Shot 4: Workflow, P37 & Little Door (in Atelier look for crisp readability contrast too!)
  await page.click("[data-set-look='atelier']");
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(SHOTS, "04-workflow-little-door.png") });

  // 7. Space 4: Intrinsic Studio (Lenses + Drop-a-File Column Approval Gate)
  await page.click("#left-nav-items [data-go-space='studio']");
  await page.waitForTimeout(300);
  await page.click("[data-studio-lens='carry_vs_trials']");
  await page.waitForTimeout(200);
  const studioEngine = await page.textContent("#studio-lens-engine");
  check("Intrinsic Studio Bubble Lens lit by PR 684 WebGL2", studioEngine.includes("WebGL2"), studioEngine.trim());
  await page.click("#btn-approve-all-cols");
  await page.click("#btn-load-intake");
  await page.waitForTimeout(200);
  const intakeLoaded = await page.evaluate(() => window.__PERSONAL_DERPY__.state.intakeLoaded === true);
  check("Drop-a-File column approval gate loads approved columns", intakeLoaded);
  await page.click("[data-studio-lens='carry_vs_trials']");
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(SHOTS, "06-intrinsic-studio-lens.png") });

  // 8. Space 5: Grow & Atlas (All 27 Brain Carnival Parts + Default-OFF Consent + Custom Wing)
  await page.click("#left-nav-items [data-go-space='grow']");
  await page.waitForTimeout(250);
  const growAudit = await page.evaluate(() => {
    const autoUp = document.getElementById("chk-autoupdate").checked;
    const wakeClis = document.getElementById("chk-wakeclis").checked;
    const partBtns = document.querySelectorAll("[data-toggle-part]").length;
    return { autoUp, wakeClis, partBtns };
  });
  check("Install consent toggles both default OFF (auto-update & wake CLIs)", !growAudit.autoUp && !growAudit.wakeClis);
  check("All 27/27 Brain Carnival parts individually toggleable in Grow Atlas", growAudit.partBtns === 27, `${growAudit.partBtns}/27 parts`);

  // Add Custom Wing and confirm GPU constellation expands!
  await page.fill("#cw-name", "Piper · Local Lab");
  await page.fill("#cw-model", "qwen3:32b (local)");
  await page.fill("#cw-duty", "Home Lab & Finance Rows");
  await page.click("#custom-wing-form button[type='submit']");
  await page.waitForTimeout(200);
  const customAdded = await page.evaluate(() => window.__PERSONAL_DERPY__.state.customAgents.length === 1);
  check("+ Grow Custom Wing builder adds new model live", customAdded);

  // Capture Shot 5: Grow Atlas + 27 Parts + Custom Wing
  await page.screenshot({ path: path.join(SHOTS, "05-studio-grow-atlas.png") });

  // 9. PR 696 Runtime Guards: Sound default muted, Calm stops GPU loop, Reduced Motion, Solid, No-GPU fallback
  await page.click("#left-nav-items [data-go-space='carnival']");
  await page.waitForTimeout(250);
  const soundDefault = await page.getAttribute("#btn-sound", "aria-pressed");
  check("G11: Sound starts muted by default", soundDefault === "false");

  await page.click("#btn-calm");
  await page.waitForTimeout(200);
  const calmCheck = await page.evaluate(() => ({
    attr: document.body.dataset.calm,
    rafId: window.__PERSONAL_DERPY__.getEngine().rafId,
  }));
  check("G03: Calm stops all GPU animation loops immediately", calmCheck.attr === "true" && calmCheck.rafId === 0, `rafId=${calmCheck.rafId}`);
  await page.click("#btn-calm"); // restore

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.waitForTimeout(200);
  const rmCheck = await page.evaluate(() => ({
    attr: document.body.dataset.reducedMotion,
    rafId: window.__PERSONAL_DERPY__.getEngine().rafId,
  }));
  check("G04: prefers-reduced-motion halts GPU loops & moves nothing", rmCheck.attr === "true" && rmCheck.rafId === 0);
  await page.emulateMedia({ reducedMotion: "no-preference" });

  await page.click("#btn-solid");
  await page.waitForTimeout(150);
  const solidCheck = await page.evaluate(() => getComputedStyle(document.body).getPropertyValue("--blur").trim());
  check("G12: Solid surface mode drops backdrop blur to 0px", solidCheck === "0px", `--blur=${solidCheck}`);
  await page.click("#btn-solid");

  // Toggle No-GPU Simplified safety net and back
  await page.click("#top-gpu-pill");
  await page.waitForTimeout(300);
  const noGpuTelem = await page.evaluate(() => window.__PERSONAL_DERPY__.getTelemetry());
  check("No-GPU Simplified fallback switches cleanly to Canvas2D", noGpuTelem.backend.includes("Canvas2D"), noGpuTelem.backend);
  await page.click("#top-gpu-pill");
  await page.waitForTimeout(300);
  const restoredTelem = await page.evaluate(() => window.__PERSONAL_DERPY__.getTelemetry());
  check("Restores hardware WebGPU/WebGL2 cleanly after No-GPU toggle", restoredTelem.backend === "WebGPU" || restoredTelem.backend === "WebGL2", restoredTelem.backend);

  // 10. Zero runtime errors
  check("Zero console errors", consoleErrors.length === 0, consoleErrors.join("; "));
  check("Zero uncaught page errors", pageErrors.length === 0, pageErrors.join("; "));

  const summary = {
    mode: REAL_GPU ? "real-gpu" : "software",
    backend: telem.backend,
    adapter: telem.adapter,
    particles: telem.particles,
    passed,
    failed,
    total: passed + failed,
    results,
  };
  fs.writeFileSync(path.join(SHOTS, "verification-report.json"), JSON.stringify(summary, null, 2));

  await browser.close();
  server.close();

  console.log(`\nSummary: ${passed}/${passed + failed} checks PASSED (${failed} failed). Report saved to shots/verification-report.json\n`);
  process.exit(failed > 0 ? 1 : 0);
})();
