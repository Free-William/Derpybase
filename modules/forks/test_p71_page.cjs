// Run with Playwright and Chromium. Only the in-memory page receives synthetic incidents.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

(async () => {
  const browser = await chromium.launch({headless: true});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    const html = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
    await page.setContent(html.replace("const flagsBy =", `
      Object.defineProperty(window, "localStorage", { get() { throw new Error("unavailable"); } });
      const [linked, unrelated] = decisions;
      for (const id of [unrelated.id, "synthetic-incident"]) {
        DATA.incidents[id] = {decision: "fork:" + linked.id};
        DATA.flags.push({item:"incident:" + id, severity:"warn", check:"K8", says:"synthetic flag"});
      }
      const flagsBy =`));
    const cards = page.locator("#list .card");
    assert.ok(await cards.count() >= 2);
    assert.equal((await cards.nth(0).innerText()).split("synthetic flag").length, 3);
    assert.ok(!(await cards.nth(1).innerText()).includes("synthetic flag"));
    await page.locator("#snd").click();
    assert.equal(await page.locator("#snd").getAttribute("aria-pressed"), "true");
    await page.keyboard.press("m");
    assert.equal(await page.locator("#snd").getAttribute("aria-pressed"), "false");
    assert.deepEqual(errors, []);
    console.log("PASS", await cards.count(), "cards, incident links and unavailable storage");
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
