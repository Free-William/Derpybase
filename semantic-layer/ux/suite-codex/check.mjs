// Run with playwright installed in the test environment. No server required.
import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch();
try {
  const p = await browser.newPage({
    viewport: { width: 1400, height: 900 },
    reducedMotion: "reduce",
  });
  p.setDefaultTimeout(4000);
  const errors = [];
  p.on("pageerror", (error) => errors.push(error.message));
  await p.goto(new URL("index.html", import.meta.url).href);
  const op = (k) => p.locator('[data-op="' + k + '"]'),
    click = (k) => op(k).click(),
    load = (k) => p.selectOption("#dataset", k),
    total = () => p.locator("article b").allTextContents();
  for (const [key, count] of [
    ["rides", 5],
    ["shop", 6],
    ["hunt", 5],
  ]) {
    await load(key);
    await click("gallery");
    assert.equal(await p.locator(".card").count(), count);
    for (const id of await p
      .locator(".card")
      .evaluateAll((nodes) => nodes.map((n) => n.dataset.op))) {
      await click(id);
      assert.equal(await p.locator(".plot svg,.plot table").count(), 1);
      assert.doesNotMatch(await p.locator(".plot").innerHTML(), /NaN|Infinity/);
      if (key === "shop" && id === "open-bar")
        assert.match(
          await p.locator(".plot").textContent(),
          /Ceramics.*-3,400/,
        );
      await click("undo");
      await click("gallery");
    }
    await click("suite");
  }
  assert.match(
    (await total())[0],
    /120 entrants overall · 148 transitions shown/,
  );
  await load("rides");
  await click("Filters");
  await p.selectOption('[data-select="filter-3"]', "Member");
  await click("layer");
  await click("Views");
  await click("view-bar");
  const before = await p.locator("article").allTextContents();
  assert.deepEqual(await total(), Array(2).fill("Trips · 7,562 rides"));
  for (const key of ["theme-signal", "reset"]) {
    await p.keyboard.press("Alt+m");
    await op(key).press("Enter");
    assert.deepEqual(await p.locator("article").allTextContents(), before);
  }
  await load("hunt");
  assert.equal((await total()).length, 1);
  await load("rides");
  assert.deepEqual(await p.locator("article").allTextContents(), before);
  await click("Fields");
  await p
    .locator(".field")
    .filter({ hasText: "Trips" })
    .dragTo(p.locator("[data-drop=x]"));
  assert.match(await p.locator("footer").textContent(), /Incompatible/);
  assert.deepEqual(await p.locator("article").allTextContents(), before);
  await p.keyboard.press("Alt+m");
  await op("sound").press("Enter");
  await p.reload();
  assert.equal(await op("sound").textContent(), "Sound on");
  assert.deepEqual(errors, []);
  console.log(
    "16 gallery routes, signed loss, flow totals, recovery, invalid drop, resume and sound preference passed",
  );
} finally {
  await browser.close();
}
