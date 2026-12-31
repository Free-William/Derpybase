// SPDX-License-Identifier: Apache-2.0
// Browser checks for the report-breaker page, on a small fixture cut from a sample build (test_fixture.json):
// it draws with no errors, one card per patient, both lineage looks, both care-path looks, the retro chart, the tall
// rows filter and search, keyboard selection, the address options, and reduced motion.
//   node test_page.js
const { execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { chromium } = require("playwright");

const here = __dirname;
const out = path.join(os.tmpdir(), "cast_test_page.html");
execFileSync("python3", [path.join(here, "build_page.py"), "--data", path.join(here, "test_fixture.json"), "--out", out]);
const D = JSON.parse(fs.readFileSync(path.join(here, "test_fixture.json"), "utf8"));
let fails = 0, n = 0;
function ok(cond, what) { n++; if (!cond) { fails++; console.log("FAIL " + what); } else console.log("ok   " + what); }

(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1400, height: 1000 } });
  const errs = [];
  page.on("pageerror", e => errs.push(e.message));
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  await page.goto("file://" + out);
  await page.waitForTimeout(300);
  ok(errs.length === 0, "no page errors " + JSON.stringify(errs));
  ok(await page.locator(".card").count() === D.people.length, "one card per patient");
  ok(await page.locator("#lineage svg .cell").count() === Object.keys(D.people[0].feeds).length, "one lineage row per feed");
  ok(await page.locator("#flow svg rect").count() > 10, "care path draws the grey tide");
  ok(await page.locator("#retro > svg").count() === 1, "retro chart draws");
  ok(await page.locator("#tall tr").count() === D.people[0].tall.length, "tall rows for the first patient");
  const lede = await page.locator("#lede").textContent();
  ok(/patients/.test(lede) && !/robot/i.test(lede), "the page says patients");
  ok(/33-how-we-make-synthetic-data\.md$/.test(await page.locator("#lede a").getAttribute("href")), "synthetic links to how it is made");

  await page.click("#look button[data-v=ladder]");
  ok(await page.locator("#lineage svg circle, #lineage svg path").count() > 0, "ladder look draws beads");
  ok(/top to bottom/.test(await page.locator("#lin-hint").textContent()), "ladder explains how to read it");
  await page.click("#fmode button[data-v=steps]");
  ok(/joined in order/.test(await page.locator("#flow-hint").textContent()), "steps look for one patient");

  const feed = Object.keys(D.people[0].feeds)[0];
  await page.locator("#lineage svg .cell").first().click();
  ok(await page.locator("#rows pre").count() === 1, "clicking a source shows its staged rows");
  const want = D.people[0].tall.filter(t => t.feed === feed).length;
  ok(await page.locator("#tall tr").count() === Math.max(1, want), "and filters the tall rows to it");

  await page.click("#tallf button >> nth=0");
  await page.fill("#tallf input", "zzzz-no-such");
  ok((await page.locator("#tall tr").first().textContent()).includes("No rows match"), "search says when nothing matches");

  await page.locator(".card").first().focus();
  await page.keyboard.press("ArrowRight");
  ok(await page.evaluate(() => window.CAST.state.p) === 1, "arrow keys move between patients");
  ok(await page.evaluate(() => document.activeElement.classList.contains("card")), "focus stays on a card");

  await page.goto("file://" + out + "?p=" + D.people[1].member_id + "&look=ladder&flow=steps");
  await page.waitForTimeout(200);
  ok(await page.evaluate(() => window.CAST.state.p) === 1, "?p= picks the patient");
  ok(await page.locator("#look button.on").getAttribute("data-v") === "ladder", "?look= lights its toggle");

  const rm = await b.newPage({ viewport: { width: 1400, height: 1000 }, reducedMotion: "reduce" });
  await rm.goto("file://" + out + "?flow=steps");
  await rm.waitForTimeout(100);
  ok(await rm.evaluate(() => getComputedStyle(document.querySelector(".card")).transitionDuration.split(",").every(x => parseFloat(x) === 0)),
    "reduced motion turns transitions off");
  ok(await rm.evaluate(() => !document.querySelector("#lineage svg").style.opacity || document.querySelector("#lineage svg").style.opacity === "1"),
    "reduced motion skips the fade-in");

  const tiny = await b.newPage({ viewport: { width: 420, height: 900 } });
  const tinyErrs = [];
  tiny.on("pageerror", e => tinyErrs.push(e.message));
  await tiny.goto("file://" + out);
  ok(tinyErrs.length === 0, "a phone-width window draws with no errors");

  await b.close();
  console.log(n - fails + " of " + n + " checks pass");
  process.exit(fails ? 1 : 0);
})();
