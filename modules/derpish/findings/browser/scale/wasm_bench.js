// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Serves wasm.html with DuckDB-WASM (npm @duckdb/duckdb-wasm), the Parquet sources and q.json, runs it in Chrome.
// Usage: node wasm_bench.js NODE_MODULES_DIR DATA_DIR OUT.json scale ...   (SOURCE=csv loads DATA_DIR/<scale>/*.csv;
// by default the page generates the data itself and DATA_DIR only needs q.json from export.py)
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const [nm, data, out, ...scales] = process.argv.slice(2);
// COI=1 enables two query threads. Keep the default single-thread comparison unchanged.
const isolated = process.env.COI === "1";
const roots = { "/dist/": path.join(nm, "@duckdb/duckdb-wasm/dist/"), "/arrow/": path.join(nm, "apache-arrow/"), "/tslib/": path.join(nm, "tslib/"),
  "/flatbuffers/": path.join(nm, "flatbuffers/"), "/data/": data + "/" };
const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".wasm": "application/wasm" };
const server = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split("?")[0]); let f = null;
  if (u === "/") f = path.join(__dirname, "wasm.html"); else if (u === "/q.json") f = path.join(data, "q.json");
  else for (const k in roots) if (u.startsWith(k)) f = path.join(roots[k], u.slice(k.length));
  if (!f || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  if (isolated) {
    r.setHeader("Cross-Origin-Opener-Policy", "same-origin");
    r.setHeader("Cross-Origin-Embedder-Policy", "require-corp");
  }
  r.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r);
});
(async () => {
  await new Promise(ok => server.listen(0, "127.0.0.1", ok));
  const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--enable-precise-memory-info"] });
  const all = [];
  for (const s of scales) {
    const page = await browser.newPage();
    page.on("console", m => { if (m.type() === "error") console.error("page:", m.text()); });
    await page.goto(`http://127.0.0.1:${server.address().port}/?scale=${s}&source=${process.env.SOURCE || "gen"}${isolated ? "&coi=1" : ""}`);
    await page.waitForFunction(() => window.__bench && (window.__bench.done || window.__bench.error), null, { timeout: 900000 });
    const b = await page.evaluate(() => window.__bench); b.scale = +s; all.push(b);
    console.log(s, b.error || "", "load", b.load_ms, "snap", b.snap_ms, "fold", b.fold_ms, "duckdb MB", b.duckdb_mb);
    await page.close();
  }
  fs.writeFileSync(out, JSON.stringify(all, null, 1)); await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
