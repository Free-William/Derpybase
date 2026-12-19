// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Runs the zoom path of zoom.csv on a running server.py (Z0 every patient -> Z1 county C17 -> Z2 duals with heart
// failure -> Z3 the cohort patient with most claims -> back out to Z0), records click-to-painted times, and checks
// what each level shows against truth.json from export_h2h.py.  Usage: node zoom_bench.js URL TRUTH.json OUT.json [A|B]
const fs = require("fs");
const { chromium } = require("playwright");
const [url, truthPath, out, take = "A"] = process.argv.slice(2);
const truth = JSON.parse(fs.readFileSync(truthPath, "utf8")).zoom;
const near = (a, b) => Math.abs(+a - +b) <= 0.01 * Math.max(1, Math.abs(+b)) * 1e-3 + 0.011;
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined, headless: !process.env.HEADED, args: ["--mute-audio"] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, reducedMotion: process.env.CALM ? "reduce" : "no-preference" });
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  await page.goto(url + (url.includes("?") ? "&" : "?") + "take=" + take);
  const idle = n => page.waitForFunction(k => window.__zoom.log.length >= k && !window.__zoom.busy, n, { timeout: 600000 });
  await idle(1);
  const z1 = await page.evaluate(() => window.__zoom.data.grid.rows.length);
  await page.evaluate(() => go("Z1", { county: "C17" })); await idle(2);
  const p1 = await page.evaluate(() => { const r = __zoom.data.patients.rows; return [r.length, r.reduce((a, x) => a + x[1], 0), r.reduce((a, x) => a + (x[2] || 0), 0)]; });
  await page.evaluate(() => go("Z2", { county: "C17" })); await idle(3);
  const p2 = await page.evaluate(() => { const r = __zoom.data.cells.rows; return [new Set(r.map(x => x[0])).size, r.length, r.reduce((a, x) => a + (x[2] || 0), 0)]; });
  const robot = truth.Z3[0][0];
  await page.evaluate(r => go("Z3", { robot: r }), robot); await idle(4);
  const p3 = await page.evaluate(() => { const d = __zoom.data; return [d.claims.rows.length, d.claims.rows.reduce((a, x) => a + x[3], 0), d.spans.rows.length, d.cap.rows.length, d.checks.rows.length]; });
  await page.waitForTimeout(500);
  await page.screenshot({ path: out.replace(/\.json$/, "") + "-patient-" + take + ".png" });
  await page.keyboard.press("Escape"); await idle(5); await page.keyboard.press("Escape"); await idle(6); await page.keyboard.press("Escape"); await idle(7);
  await page.waitForTimeout(500);
  await page.screenshot({ path: out.replace(/\.json$/, "") + "-every-" + take + ".png" });
  const log = await page.evaluate(() => __zoom.log);
  const check = {
    Z1: near(p1[0], truth.Z1[0][0]) && near(p1[1], truth.Z1[0][1]) && near(p1[2], truth.Z1[0][2]),
    Z2: near(p2[0], truth.Z2[0][0]) && near(p2[1], truth.Z2[0][1]) && near(p2[2], truth.Z2[0][2]),
    Z3: near(p3[0], truth.Z3[0][1]) && near(p3[1], truth.Z3[0][2]) && p3[2] === truth.Z3[0][3] && p3[3] === truth.Z3[0][4] && p3[4] === truth.Z3[0][5],
  };
  const res = { take, calm: !!process.env.CALM, log, shown: { Z0_cells: z1, Z1: p1, Z2: p2, Z3: p3 }, truth, check, errors };
  fs.writeFileSync(out, JSON.stringify(res, null, 1));
  console.log(JSON.stringify({ take, check, steps: log.map(l => [l.step, l.server_ms, l.total_ms, l.rows]), errors }));
  await browser.close(); process.exit(Object.values(check).every(Boolean) && !errors.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(1); });
