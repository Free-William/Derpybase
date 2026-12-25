// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// What the tiles count, checked against their own controls (the W3 hostile read, 2026-12-18, as tests):
//  1 the big-bill slider's native value is the value the label shows and the rule uses, before and after a key press
//  2 the big tile says how many bills it holds apart; the notes tile counts any-of's own-rule yeses apart and its chips
//    add up to every bill shown
//  3 picking the "no paid day" pile leaves bars in both sparklines (the extra piles are drawn, not sliced off)
//  4 switching takes after a slider moved never reports a difference from the interpreter
// Usage: node tile_check.js SITE_DIR
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const root = process.argv[2];
const types = { ".html": "text/html", ".wasm": "application/wasm", ".json": "application/json" };
const server = http.createServer((q, r) => {
  let f = path.join(root, decodeURIComponent(q.url.split("?")[0])); if (f.endsWith("/")) f += "index.html";
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": types[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r);
});
(async () => {
  await new Promise(ok => server.listen(0, "127.0.0.1", ok));
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1400, height: 850 } });
  const errors = []; page.on("pageerror", e => errors.push(String(e)));
  await page.goto(`http://127.0.0.1:${server.address().port}/?take=A&draw=canvas`);
  await page.waitForFunction(() => document.querySelector("#check.ok, #check.bad"), null, { timeout: 60000 }).catch(async e => { console.log(errors, await page.evaluate(() => [document.querySelector("#status").textContent, __bench.error])); throw e; });
  const out = {}, fail = [];
  // A lost known bit on a settled answer must turn the check red, even if the counts still sum.
  out.forced_hold = await page.evaluate(async () => {
    const name = "on time or noted", at = prog[name].known >> 2, words = u32();
    const saved = words[at];
    if (!saved || M.check < 32) throw new Error("need a known answer in the first checked word");
    words[at] = saved & (saved - 1);
    try {
      await check();
      return { wrong: __bench.check[name].wrong, red: document.querySelector("#check").classList.contains("bad") };
    } finally {
      words[at] = saved;
      await check();
    }
  });
  if (out.forced_hold.wrong !== 1 || !out.forced_hold.red) fail.push("unexpected hold counted as lane edge");
  const grid = () => page.evaluate(() => { const el = document.querySelector("#c-bigline"); return { native: +el.value, rule: M.scenario["big line"] }; });
  out.slider_load = await grid(); await page.focus("#c-bigline"); await page.keyboard.press("ArrowRight"); await page.waitForTimeout(200); out.slider_key = await grid();
  for (const k of ["slider_load", "slider_key"]) if (out[k].native !== out[k].rule) fail.push(k);
  out.tiles = await page.evaluate(() => {
    const chipsum = [...document.querySelectorAll("#nchips b")].reduce((a, b) => a + +b.textContent.replace(/,/g, ""), 0);
    return { big_note: document.querySelector("#bnote").textContent, notes_chips: [...document.querySelectorAll("#nchips span")].map(s => s.textContent), notes_sum: chipsum, shown: last.shown };
  });
  if (!/held apart/.test(out.tiles.big_note)) fail.push("big tile hides its holds");
  if (!out.tiles.notes_chips.some(t => /own rule/.test(t)) || out.tiles.notes_sum !== out.tiles.shown) fail.push("notes chips");
  out.extra = await page.evaluate(() => { const bars = document.querySelectorAll("#mchart rect"); bars[bars.length - 1].dispatchEvent(new MouseEvent("click", { bubbles: true }));
    const nz = sel => [...document.querySelectorAll(sel + " rect")].filter(r => +r.getAttribute("height") > 0).length; return { whatif_bars: nz("#wchart"), big_bars: nz("#bchart") }; });
  if (!out.extra.whatif_bars || !out.extra.big_bars) fail.push("sparklines drop the extra piles");
  await page.click("#take"); await page.waitForTimeout(1500);
  out.after_take = await page.evaluate(() => ({ text: document.querySelector("#check").textContent, wrong: Object.values(__bench.check).reduce((s, r) => s + (r.wrong || 0), 0) }));
  if (out.after_take.wrong) fail.push("take switch reports differences");
  console.log(JSON.stringify(Object.assign(out, { fail, errors }), null, 1));
  await browser.close(); server.close(); process.exit(fail.length || errors.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
