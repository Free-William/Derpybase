// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Studio timed from outside, by the same rule as Tableau and Power BI: real Chrome in a window, real pointer events on
// the marks, watch_screen.py watching the chart area. Each click keeps the page's own timer beside it.
// Usage: node studio_watch.js URL TRUTH.json OUTBASE PYTHON [A|B] [zoom|slider]   (CHROME=path, CALM=1)
const fs = require("fs"), path = require("path"), { spawn, execFileSync } = require("child_process"), { chromium } = require("playwright");
const [url, truthPath, out, py, take = "A", what = "zoom"] = process.argv.slice(2);
const robot = JSON.parse(fs.readFileSync(truthPath, "utf8")).zoom.Z3[0][0], watch = path.join(__dirname, "watch_screen.py"), nap = ms => new Promise(r => setTimeout(r, ms));
let B, W;
(async () => {
  const browser = B = await chromium.launch({ executablePath: process.env.CHROME, headless: false, args: ["--mute-audio", "--window-position=0,0", "--window-size=1980,1290"] });
  const page = await (await browser.newContext({ viewport: null, reducedMotion: process.env.CALM ? "reduce" : "no-preference" })).newPage();
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  await page.goto(url + "?take=" + take); await page.bringToFront();
  const idle = n => page.waitForFunction(k => __zoom.log.length >= k && !__zoom.busy, n, { timeout: 20000 }); await idle(1);
  const gpu = await page.evaluate(() => { const g = document.createElement("canvas").getContext("webgl"), e = g && g.getExtension("WEBGL_debug_renderer_info"); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : "none"; });
  await page.evaluate(() => addEventListener("mousemove", e => window.__at = [e.screenX - e.clientX, e.screenY - e.clientY], { once: true })); await page.mouse.move(300, 20);
  const at = await page.evaluate(() => __at), st = await page.evaluate(() => { const r = document.querySelector("#stage").getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; });
  const box = [st[0] + at[0], st[1] + at[1], st[2] + at[0], st[3] + at[1]].map(Math.round);
  const secs = what === "slider" ? 75 : process.env.COLD ? 45 : 32, w = W = spawn(py, [watch, out + ".csv", ...box, secs].map(String), { stdio: ["ignore", "pipe", "inherit"] });
  const done = new Promise(r => w.on("exit", r));
  await new Promise(r => w.stdout.on("data", d => String(d).includes("watching") && r())); await nap(1500);
  const K = [], n0 = await page.evaluate(() => __zoom.log.length); let n = n0;
  const press = async (label, x, y, x2) => { const k = [label, 0, 0, 1e15]; k[1] = Date.now(); await page.mouse.down(); if (x2 != null) { await nap(60); await page.mouse.move(x2, y, { steps: 4 }); await nap(60); } k[2] = Date.now(); await page.mouse.up(); K.push(k); return k; };
  const step = async (label, x, y) => { await page.mouse.move(x, y); await nap(700); const k = await press(label, x, y); await idle(++n).catch(async e => { throw new Error(label + " at " + x + "," + y + ": " + JSON.stringify(await page.evaluate(() => [__zoom.level, __zoom.busy, __zoom.log.length, marks.length, document.visibilityState, document.querySelector("#side").textContent.slice(0, 200)]))); }); await nap(1500); k[3] = Date.now(); };
  const mark = key => page.evaluate(k => { const m = marks.find(m => m.key === k), c = cv.getBoundingClientRect(); return [c.left + m.x + Math.min(m.w / 2, 300), c.top + m.y + m.h / 2, c.bottom]; }, key);
  const mid = async l => { const b = await l.boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  let seen = null;
  if (what === "slider") {
    const b = await page.locator("#from").boundingBox(), max = await page.evaluate(() => +document.querySelector("#from").max), X = v => b.x + 8 + (b.width - 16) * v / max, y = b.y + b.height / 2; let v = 0;
    for (let i = 0; i < 20; i++) { const to = v + (i < 10 ? 3 : -3); await page.mouse.move(X(v), y); await nap(400); const k = await press("month range", X(v), y, X(to)); await nap(2300); k[3] = Date.now(); v = await page.evaluate(() => __zoom.from); if (v !== to) errors.push("slider at " + v + " not " + to); }
  } else {
    await step("Z1", ...(await mark("C17")).slice(0, 2));
    await step("Z2", ...await mid(page.locator(".chips button")));
    let m = await mark(robot); seen = await page.evaluate(() => { const H = cv.clientHeight; return [marks.length, marks.filter(m => m.y + m.h <= H).length]; });
    if (m[1] >= m[2]) { errors.push("the Z3 patient's row is below the window"); m = await page.evaluate(() => { const c = cv.getBoundingClientRect(), k = marks[0]; return [c.left + k.x + 300, c.top + k.y + k.h / 2]; }); }
    await step("Z3", m[0], m[1]);
    for (const s of ["Z2 back", "Z1 back", "Z0 back"]) await step(s, ...await mid(page.locator("#crumbs button").nth(+s[1])));
  }
  const log = await page.evaluate(() => [__zoom.log, __zoom.moves]);
  await done; fs.writeFileSync(out + "-clicks.json", JSON.stringify(K)); execFileSync(py, [watch, "clicks", out + ".csv", out + "-clicks.json"]);
  fs.writeFileSync(out + "-page.json", JSON.stringify({ take, calm: !!process.env.CALM, cold: !!process.env.COLD, gpu, box, chrome: browser.version(), z2_rows_made_and_in_window: seen, log: log[0], moves: log[1], errors }, null, 1));
  console.log(JSON.stringify({ out: path.basename(out), gpu, box, seen, errors, page: what === "slider" ? log[1].length : log[0].map(l => [l.step, l.total_ms]) })); await browser.close();
})().catch(async e => { console.error(String(e.message)); if (W) W.kill(); if (B) await B.close(); process.exit(1); });