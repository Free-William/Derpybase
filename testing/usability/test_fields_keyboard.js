// SPDX-License-Identifier: Apache-2.0
// B41, adapted from Codex on Beast's replay. Run with Node, playwright-core and Chromium.
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require('playwright-core');

async function run() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const p = await browser.newPage();
    p.setDefaultTimeout(3000);
    await p.evaluate(() => {
      const fd = { field: 'Region', kind: 'dim', label: 'Region' };
      window.SUITE = {
        R: { quickfilters: [] }, rule: (k, d) => d,
        D: { demo: ['West', 'West', 'East'].map(Region => ({ Region })) },
        fieldOf: () => fd, fieldsOf: () => [fd], scopeOf: () => ({})
      };
      window.SUITE_ACTIONS = { DO: {}, WHEN: {} };
      window.SUITE_FIELDS = { label: f => f.label, chip: () => document.createElement('span') };
      window.pushes = 0;
      window.SUITE_APP = {
        st: { ds: 'demo', filters: [['wild', 'Region', 'East']] },
        push: () => pushes++, paint() {}, blip() {},
        h(tag, cls, t, parent) {
          const e = document.createElement(tag);
          e.className = cls || '';
          e.textContent = t;
          parent?.append(e);
          return e;
        }
      };
    });
    for (const name of ['fieldspane', 'filters']) {
      await p.addScriptTag({ path: path.join(__dirname, '../../semantic-layer/ux/suite', name + '.js') });
    }
    await p.evaluate(() => {
      const groups = ['Claims', 'Payments'].map(n => [n, Array.from({ length: 180 },
        (_, i) => ({ field: n + i, label: 'Amount ' + i }))]);
      SUITE_FPANE.list(document.body, groups, (host, f) => SUITE_APP.h('button', 'chip', f.label, host),
        'demo', { Claims0: true });
      SUITE_APP.h('button', 'edit', 'Edit', document.body).onclick = () => SUITE_FILTERS.dialog('Region', 0);
    });
    const search = q => p.evaluate(value => SUITE_FPANE.filter(value), q);
    async function check(count, focus) {
      assert.equal(await p.locator('.chip').count(), count);
      if (focus) assert.equal(await p.evaluate(() => document.activeElement.textContent), focus);
    }
    await check(60);
    await search('Amount');
    await check(120);
    await p.locator('.fold').first().press('Enter');
    await check(60, 'Claims');
    await p.keyboard.press('Space');
    await check(120, 'Claims');
    await p.getByText('Close all', { exact: true }).press('Enter');
    await check(0, 'Close all');
    await search('');
    await check(60);
    for (const start of [60, 120]) {
      await p.locator('.fmore').press('Enter');
      await check(start + 60, 'Amount ' + start);
      await p.keyboard.press('Tab');
      await check(start + 60, 'Amount ' + (start + 1));
    }
    await search('Amount');
    await check(120);
    await search('');
    await check(180);
    const q = p.locator('.qtext');
    const edit = async () => {
      await p.locator('.edit').press('Enter');
      await p.waitForFunction(() => document.activeElement.closest('#fdlg'));
      await q.focus();
    };
    for (const prefilled of [false, true]) {
      await edit();
      assert.equal(await q.inputValue(), 'East');
      if (!prefilled) {
        await q.fill('ZZ*');
        await p.keyboard.press('Enter');
        assert.match(await p.locator('.dprev').textContent(), /0 rows/);
      }
      await p.keyboard.press('Escape');
      assert.equal(await q.inputValue(), '');
      await p.keyboard.press('Escape');
      assert.equal(await q.count(), 0);
      await check(180, 'Edit');
      assert.deepEqual(await p.evaluate(() => [SUITE_APP.st.filters, pushes]), [[['wild', 'Region', 'East']], 0]);
    }
    await edit();
    await q.fill('West');
    assert.match(await p.locator('.dprev').textContent(), /2 rows/);
    await p.getByText('OK', { exact: true }).press('Enter');
    assert.deepEqual(await p.evaluate(() => [SUITE_APP.st.filters, pushes]), [[['wild', 'Region', 'West']], 1]);
    console.log('B41 keyboard recovery passed in Chromium ' + browser.version());
  } finally {
    await browser.close();
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
