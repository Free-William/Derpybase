// SPDX-License-Identifier: Apache-2.0
// CW-P2-7. Exercise the Home renderer without starting a server or opening a real intake plan.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, 'home', 'index.html'), 'utf8');
const escapeText = html.match(/^const esc = .*$/m)[0];
const render = html.match(/function renderSamples\(\) \{[\s\S]*?\n\}/)[0];
function plans(state) {
  const nodes = {'#samples': {}, '#plans': {}};
  vm.runInNewContext([escapeText, render, 'renderSamples()'].join('\n'), {
    S: {samples: [], plans: [], ...state}, $: key => nodes[key],
    document: {querySelectorAll: () => []}
  });
  return nodes['#plans'].innerHTML;
}
assert.match(plans({}), /None yet/);
const bad = {name: 'Old <plan>', error: 'Missing "column" & header'};
const warning = plans({plans_unreadable: [bad]});
assert.match(warning, /Old &lt;plan&gt;.*Missing &quot;column&quot; &amp; header/);
assert.doesNotMatch(warning, /None yet|data-plan=/);
const both = plans({plans: [{name: 'Orders'}], plans_unreadable: [bad]});
assert.match(both, /data-plan="Orders"/);
assert.ok(both.includes(warning));

// PR5B-R1. Use the real Home grid and theme, keeping the API bootstrap offline.
async function checkLayout() {
  const browser = await require('playwright').chromium.launch();
  try {
    const page = await browser.newPage();
    const error = 'C:\\plans\\' + 'x'.repeat(200) + '.csv';
    const content = plans({plans: [{name: 'Orders'}], plans_unreadable: [{...bad, error}]});
    await page.setContent(html.split('<script>')[0]);
    await page.locator('#plans').evaluate((el, value) => el.innerHTML = value, content);
    for (const colorScheme of ['light', 'dark']) {
      await page.emulateMedia({colorScheme});
      for (const width of [360, 768, 1440]) {
        await page.setViewportSize({width, height: 900});
        const result = await page.locator('#plans [role=status]').evaluate(el => {
          const card = el.closest('.card');
          const luminance = rgb => rgb.match(/\d+/g).map(Number).reduce((sum, n, i) => {
            const c = n / 255;
            return sum + [0.2126, 0.7152, 0.0722][i] *
              (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
          }, 0);
          const fg = luminance(getComputedStyle(el).color);
          const bg = luminance(getComputedStyle(card).backgroundColor);
          return {text: el.innerText, fits: el.clientHeight > 0 && el.scrollWidth <= el.clientWidth &&
            card.scrollWidth <= card.clientWidth && document.documentElement.scrollWidth <= innerWidth,
            contrast: (Math.max(fg, bg) + 0.05) / (Math.min(fg, bg) + 0.05)};
        });
        console.log(colorScheme, width, result.fits, result.contrast);
        assert.ok(result.text.includes(error) && result.fits && result.contrast >= 4.5);
      }
    }
  } finally {
    await browser.close();
  }
}
if (process.argv.includes('--browser')) checkLayout().catch(err => { console.error(err); process.exitCode = 1; });
