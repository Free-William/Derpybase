// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Opens the built page (python build.py) in a real Chrome tab, runs its scripted bench (?bench=1: the same
// handlers a person uses), and writes the numbers plus a screenshot of each interface take.
// Usage: node bench.js SITE_DIR OUT_DIR [repeat ...]    (needs playwright and a Chrome; CHROME=path to pick one,
// TAKES=A,B which interface takes, EXTRA="&tally=keyed&draw=canvas" more page options)
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const [site, outDir, ...reps] = process.argv.slice(2);
const types = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".wasm": "application/wasm" };
const server = http.createServer((q, r) => {
  const f = path.join(path.resolve(site), "." + decodeURIComponent(q.url.split("?")[0]).replace(/^\/$/, "/index.html"));
  if (!f.startsWith(path.resolve(site)) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r);
});
(async () => {
  await new Promise(ok => server.listen(0, "127.0.0.1", ok));
  const port = server.address().port;
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined,
    args: ["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-precise-memory-info", "--js-flags=--max-old-space-size=8192"] });
  fs.mkdirSync(outDir, { recursive: true });
  const all = [];
  for (const rep of (reps.length ? reps : ["1"])) {
    for (const take of (process.env.TAKES || "A,B").split(",")) {
      const page = await browser.newPage({ viewport: { width: 1440, height: 860 } });
      page.on("console", m => { if (m.type() === "error") console.error("page:", m.text()); });
      await page.goto(`http://127.0.0.1:${port}/?bench=1&repeat=${rep}&take=${take}${process.env.EXTRA || ""}`);
      await page.waitForFunction(() => window.__bench && (window.__bench.done || window.__bench.error), null, { timeout: 600000 });
      const b = await page.evaluate(() => window.__bench);
      b.take = take; b.gpu = await page.evaluate(() => { const g = document.createElement("canvas").getContext("webgl2"); if (!g) return "none";
        const d = g.getExtension("WEBGL_debug_renderer_info"); return d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER); });
      if (rep === "1") await page.screenshot({ path: path.join(outDir, `take-${take}.png`) });
      all.push(b); console.log(take, rep, JSON.stringify(b.load), b.error || "");
      await page.close();
    }
  }
  fs.writeFileSync(path.join(outDir, "bench.json"), JSON.stringify(all, null, 1));
  await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
