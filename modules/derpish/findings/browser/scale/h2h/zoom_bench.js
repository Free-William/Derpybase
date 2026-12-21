// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Runs the zoom path of zoom.csv on a running server.py (Z0 every patient -> Z1 county C17 -> Z2 duals with heart
// failure -> Z3 the cohort patient with most claims -> back out to Z0), records click-to-painted times, and checks
// what each level shows against truth.json from export_h2h.py.  Usage: node zoom_bench.js URL TRUTH.json OUT.json [A|B]
const fs = require("fs");
const { chromium } = require("playwright");
const [url, truthPath, out, take = "A"] = process.argv.slice(2);
const truth = JSON.parse(fs.readFileSync(truthPath, "utf8")).zoom;
// exact: counts equal, money in whole cents equal (Codex review 12-19: "near" let a grid total drift by dollars)
const cents = v => (v == null ? 0 : Math.round(+v * 100));
const want = { Z0: truth.Z0[0], Z1: truth.Z1[0], Z2: truth.Z2[0] };
const READ = {   // what the page holds at each level, in the answer key's columns
  Z0: () => { const r = __zoom.data.grid.rows; return [r.length, r.reduce((a, x) => a + (x[3] || 0), 0), r.reduce((a, x) => a + Math.round((x[4] || 0) * 100), 0)]; },
  Z1: () => { const r = __zoom.data.patients.rows; return [r.length, r.reduce((a, x) => a + x[1], 0), r.reduce((a, x) => a + Math.round((x[2] || 0) * 100), 0)]; },
  Z2: () => { const r = __zoom.data.cells.rows; return [new Set(r.map(x => x[0])).size, r.length, r.reduce((a, x) => a + Math.round((x[2] || 0) * 100), 0)]; },
  Z3: () => { const d = __zoom.data; return [d.claims.rows.length, d.claims.rows.reduce((a, x) => a + Math.round(x[3] * 100), 0), d.spans.rows.length, d.cap.rows.length, d.checks.rows.length]; },
};
const same = (step, got) => step === "Z3"
  ? got[0] === truth.Z3[0][1] && got[1] === cents(truth.Z3[0][2]) && got[2] === truth.Z3[0][3] && got[3] === truth.Z3[0][4] && got[4] === truth.Z3[0][5]
  : got[0] === want[step][0] && got[1] === want[step][1] && got[2] === cents(want[step][2]);
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined, headless: !process.env.HEADED, args: ["--mute-audio"] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, reducedMotion: process.env.CALM ? "reduce" : "no-preference" });
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  await page.goto(url + (url.includes("?") ? "&" : "?") + "take=" + take);
  const idle = n => page.waitForFunction(k => window.__zoom.log.length >= k && !window.__zoom.busy, n, { timeout: 600000 });
  await idle(1);
  const shown = [], check = {};
  const look = async () => { const step = await page.evaluate(() => __zoom.level); const got = await page.evaluate(`(${READ[step]})()`);
    shown.push([step, got]); check[shown.length - 1 + ":" + step] = same(step, got); };
  await look();
  await page.evaluate(() => go("Z1", { county: "C17" })); await idle(2); await look();
  await page.evaluate(() => go("Z2", { county: "C17" })); await idle(3); await look();
  const robot = truth.Z3[0][0];   // a known-ID drill; finding the patient by clicking is timed on the desktop pass
  await page.evaluate(r => go("Z3", { robot: r }), robot); await idle(4); await look();
  await page.waitForTimeout(500);
  await page.screenshot({ path: out.replace(/\.json$/, "") + "-patient-" + take + ".png" });
  for (const n of [5, 6, 7]) { await page.keyboard.press("Escape"); await idle(n); await look(); }   // every level on the way back too
  check.trail = await page.evaluate(r => __zoom.seen.county.has("C17") && __zoom.seen.robot.has(r), robot);
  await page.waitForTimeout(500);
  await page.screenshot({ path: out.replace(/\.json$/, "") + "-every-" + take + ".png" });
  const log = await page.evaluate(() => __zoom.log);
  const res = { take, calm: !!process.env.CALM, log, shown, truth, check, errors };
  fs.writeFileSync(out, JSON.stringify(res, null, 1));
  console.log(JSON.stringify({ take, check, steps: log.map(l => [l.step, l.server_ms, l.total_ms, l.rows]), errors }));
  await browser.close(); process.exit(Object.values(check).every(Boolean) && !errors.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(1); });
