// SPDX-License-Identifier: Apache-2.0
// Finer GPU times than gpu.html can show: Chrome rounds timestamps to 0.1 ms, and these shaders take microseconds.
// node fine_timing.js http://localhost:PORT/ OUT.json   (env CHROME; needs playwright)
// fine: gpu.html as it is, with Chrome's developer flag for unrounded timestamps (counts checked as usual).
// repeated: the same page with each timed pass dispatching 1,000 times, divided by 1,000, with ordinary timestamps.
const { chromium } = require("playwright"), fs = require("fs");
const [url, out] = process.argv.slice(2), REPS = 1000;
async function go(args, edit) {
  const b = await chromium.launch({ executablePath: process.env.CHROME, headless: false, args: ["--mute-audio", ...args] });
  try {
    const p = await b.newPage();
    if (edit) await p.route("**/gpu.html", async r => { const a = await r.fetch(); await r.fulfill({ response: a, body: edit(await a.text()) }); });
    await p.goto(url + "gpu.html"); await p.waitForFunction("window.RESULT", null, { timeout: 120000 });
    const r = await p.evaluate("window.RESULT"); if (r.error) throw new Error(r.error); return r.results;
  } finally { await b.close(); }
}
const swap = (s, a, b) => { if (s.split(a).length !== 2) throw new Error("gpu.html changed: " + a); return s.replace(a, b); };
(async () => {
  const fine = await go(["--enable-webgpu-developer-features"]);
  const many = await go([], s => swap(swap(s, "pass.dispatchWorkgroups(gx, gy);", `for (let z = 0; z < (timed ? ${REPS} : 1); z++) pass.dispatchWorkgroups(gx, gy);`),
    "ms = Number(t[1] - t[0]) / 1e6;", `ms = Number(t[1] - t[0]) / 1e6 / ${REPS};`));
  const r = fine.map((f, i) => ({ id: f.id, ok: f.ok, fine_us: +(f.gpu_ms * 1000).toFixed(2), repeated_us: +(many[i].gpu_ms * 1000).toFixed(2) }));
  fs.writeFileSync(out, JSON.stringify(r, null, 1) + "\n"); console.log(JSON.stringify(r));
})().catch(e => { console.error(e); process.exit(1); });