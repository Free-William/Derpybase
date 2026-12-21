// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// A scripted player for Play mode: wins each round of rounds.csv with the control the round names, in one take.
// Usage: node game_bot.js SITE_DIR [A|B]   prints {"won": n, "rounds": n, "times": [...]} and exits 1 on an unwon round.
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const [root, take = "A"] = process.argv.slice(2);
const types = { ".html": "text/html", ".wasm": "application/wasm", ".json": "application/json" };
const server = http.createServer((q, r) => {
  let f = path.join(root, decodeURIComponent(q.url.split("?")[0])); if (f.endsWith("/")) f += "index.html";
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r);
});
const wait = ms => new Promise(ok => setTimeout(ok, ms));
(async () => {
  await new Promise(ok => server.listen(0, "127.0.0.1", ok));
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1400, height: 850 } });
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  await page.goto(`http://127.0.0.1:${server.address().port}/?take=${take}&draw=canvas`);
  await page.waitForFunction(() => document.querySelector("#mchart rect"), null, { timeout: 120000 });
  await page.click("#play"); await wait(300);
  const rounds = await page.evaluate(() => M.rounds);
  for (let i = 0; i < rounds.length; i++) {
    const r = rounds[i];
    if (r.control === "months") await page.evaluate(async k => {      // try bars from the right; the chart redraws after each click
      const hit = b => { const bars = document.querySelectorAll("#mchart rect"); bars[bars.length - b].dispatchEvent(new MouseEvent("click", { bubbles: true })); };
      for (let b = 1; b < 80 && __game.i === k; b++) { hit(b); await new Promise(ok => setTimeout(ok, 30)); if (__game.i === k) hit(b); }
    }, i);
    else await page.evaluate(async ([k, r]) => {
      const go = () => __game.i === k, tick = () => new Promise(ok => setTimeout(ok, 10));
      if (r.control === "brush") {
        for (let y = .02; y < 1 && go(); y += .004) { setBrush(r.metric === "shown" ? [0, 1, 1 - y, 1] : [0, 1, Math.max(0, y - .04), y + .04]); await tick(); }
      } else {
        const lo = r.control === "raise" ? 0 : 1000, hi = r.control === "raise" ? 20000 : 2000000;
        if (r.op === "near") { let a = lo, b = hi; for (let j = 0; j < 40 && go(); j++) { const m = (a + b) / 2; sliders[r.control](m); if (last.game[r.metric] > +r.target) a = m; else b = m; await tick(); } }
        else for (let v = lo; v <= hi && go(); v += (hi - lo) / 80) { sliders[r.control](v); await tick(); }
      }
    }, [i, r]);
    await wait(900);
  }
  const g = await page.evaluate(() => ({ won: __game.times.filter(t => t < 99).length, rounds: M.rounds.length, times: __game.times }));
  console.log(JSON.stringify(Object.assign(g, { take, errors })));
  await browser.close(); server.close();
  process.exit(g.won === g.rounds && !errors.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(1); });
