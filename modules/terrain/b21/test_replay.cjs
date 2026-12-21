// Run with Node and Playwright after python3 build.py.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const fs = require('node:fs');

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROME || process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH});
  try {
    const clips = fs.readFileSync(__dirname + '/../runs/g.13/state/clips.csv', 'utf8')
      .trim().split(/\r?\n/).slice(1).map(line => line.split(','));
    const page = await browser.newPage({viewport: {width: 360, height: 800}});
    await page.goto(pathToFileURL(__dirname + '/replay.html').href);
    const labels = page.locator('label');
    assert.equal(await labels.count(), 10);
    assert.deepEqual(await labels.allTextContents(),
      ['All', 'kick', 'snare', 'clap', 'hat', 'ohat', 'shaker', 'bass', 'chords', 'lead']);
    for (const width of [320, 360, 768, 1280]) {
      await page.setViewportSize({width, height: 800});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.ok(await labels.evaluateAll(ls => ls.every(l => l.getClientRects().length === 1)));
    }
    await page.emulateMedia({forcedColors: 'active'});
    assert.ok(await labels.first().evaluate(l => getComputedStyle(l).textDecorationLine.includes('underline')));
    await page.emulateMedia({forcedColors: 'none'});
    await page.setViewportSize({width: 360, height: 800});
    for (const label of await labels.all()) {
      await label.click();
      const name = await label.textContent();
      const section = page.locator('section:visible');
      assert.equal(await section.count(), 1);
      assert.ok((await section.locator('h3').first().textContent()).startsWith(name + ' ·'));
      if (name === 'chords') assert.match(await section.innerText(), /Plays in all 26 bars/);
      const seen = new Set();
      for (const [index, table] of (await section.locator('table').all()).entries()) {
        if (index) await section.locator('summary').click();
        assert.ok(await table.isVisible());
        for (const row of (await table.locator('tr').all()).slice(1)) {
          const [start, end = start] = (await row.locator('th').textContent()).split('–').map(Number);
          for (let bar = start; bar <= end; bar++) {
            assert.ok(!seen.has(bar));
            seen.add(bar);
            const expected = clips.filter(c => c[5] === '0' && +c[3] <= bar && bar < +c[3] + +c[4])
              .map(c => c[1]).sort();
            assert.equal(name === 'All' || expected.includes(name), index === 0);
            assert.deepEqual((await row.locator('td').textContent()).split(', ').sort(), expected);
          }
        }
      }
      assert.equal(seen.size, 26);
    }
    await labels.first().click();
    await page.keyboard.press('ArrowRight');
    assert.ok(await page.locator('#t1').isChecked());
    for (const summary of await page.locator('main > details summary').all()) await summary.click();
    assert.equal(await page.locator('main > details[open]').count(), 3);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({width: 1280, height: 900});
    await page.getByRole('link', {name: 'open Groovy Loft'}).click();
    await page.locator('.ar-head[data-track="kick"] .ar-name').click({timeout: 5000});
    await page.keyboard.press('x');
    assert.equal(await page.evaluate(() => window.LOFT.cross.track), 'kick');
    assert.ok(await page.locator('.lf-cf-src').count() > 0);
    await page.keyboard.press('Escape');
    assert.equal(await page.evaluate(() => window.LOFT.cross.track), null);
    assert.equal(await page.locator('.lf-cf-src, .lf-cf-dim').count(), 0);
    console.log('260 bar checks, four widths, forced colors, routes and Loft X/Escape passed');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
