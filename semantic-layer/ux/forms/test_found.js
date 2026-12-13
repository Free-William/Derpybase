// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Search results (family "found", challenge round C04 synthesis). The rules under test: while the search box holds words,
// every found field renames in one press; the pencil takes no width from the name and no height from the row, in every
// field form; Enter on it renames and never adds the field to the chart; after Escape, focus is back on the very row that
// was pressed, even when the same field is listed twice; the plain form and an empty search show no pencil.
const {chromium} = require('playwright'); const path = require('path');
const URL = 'file://' + path.resolve(__dirname, '..', 'studio.html');
let pass = 0, total = 0; const check = (name, ok, got) => { total++; if (ok) { pass++; console.log('ok   ' + name); } else console.log('FAIL ' + name, got === undefined ? '' : JSON.stringify(got)); };
(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {}); const errs = [];
  const p = await (await b.newContext({viewport: {width: 1280, height: 800}})).newPage(); p.on('pageerror', e => errs.push(e.message));
  await p.goto(URL + '?adaptlevel=off#build'); await p.waitForFunction(() => window.FORMS && FORMS.found && window.DOCK);
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build'); }); await p.waitForTimeout(400);
  const look = () => p.evaluate(() => [...document.querySelectorAll('#tree .obj[data-id]')].map(o => ({id: o.dataset.id, h: Math.round(o.getBoundingClientRect().height * 10) / 10, nm: Math.round(o.querySelector('.nm').getBoundingClientRect().width)})));
  const search = async t => { await p.fill('#q', t); await p.waitForTimeout(250); };

  check('no search: no pencils', await p.evaluate(() => FORMS.found.count()) === 0);
  for (const fields of ['rich', 'name', 'card']){
    await p.evaluate(f => { FORMS.set('fields', f, true); FORMS.set('found', 'plain', true); }, fields); await search('age'); const before = await look();
    check(`${fields}: plain form shows no pencil`, await p.evaluate(() => FORMS.found.count()) === 0);
    await p.evaluate(() => FORMS.set('found', 'rename', true)); await p.waitForTimeout(150); const after = await look();
    check(`${fields}: every found field has a pencil`, await p.evaluate(() => FORMS.found.count()) === after.length && after.length > 0, after.length);
    check(`${fields}: rows keep their height`, after.every((r, i) => r.h === before[i].h), [before.map(r => r.h), after.map(r => r.h)]);
    check(`${fields}: names keep their width`, after.every((r, i) => r.nm === before[i].nm), [before.map(r => r.nm), after.map(r => r.nm)]);
  }
  await p.evaluate(() => FORMS.set('fields', 'rich', true)); await search('age');
  // the second age_band row: hover shows its pencil, press renames that row
  const rows = await p.$$('#tree .obj[data-id="age_band"]'); check('age_band is listed twice', rows.length === 2, rows.length);
  await rows[1].hover(); await p.waitForTimeout(200);
  check('hover shows the pencil', await p.evaluate(() => getComputedStyle(document.querySelectorAll('#tree .obj[data-id="age_band"]')[1].querySelector('.fm-found')).opacity === '1'));
  check('the pencil says what it renames', await p.evaluate(() => /^Rename /.test(document.querySelectorAll('#tree .obj[data-id="age_band"]')[1].querySelector('.fm-found').getAttribute('aria-label'))));
  const shelves = () => p.evaluate(() => JSON.stringify(['rows', 'vals', 'filters'].map(k => state[k])));
  const s0 = await shelves();
  await p.evaluate(() => document.querySelectorAll('#tree .obj[data-id="age_band"]')[1].querySelector('.fm-found').focus());
  await p.keyboard.press('Enter'); await p.waitForTimeout(150);
  check('Enter on the pencil opens rename on that row', await p.evaluate(() => { const r = document.querySelectorAll('#tree .obj[data-id="age_band"]'); return !!r[1].querySelector('.dren') && !r[0].querySelector('.dren'); }));
  check('Enter on the pencil adds nothing to the chart', await shelves() === s0);
  await p.keyboard.press('Escape'); await p.waitForTimeout(150);
  check('Escape: focus is back on the same (second) row', await p.evaluate(() => document.activeElement === document.querySelectorAll('#tree .obj[data-id="age_band"]')[1]));
  // click, type a name, Enter: saved, focus stays on that row
  await rows[1].hover().catch(() => {}); const r2 = (await p.$$('#tree .obj[data-id="age_band"]'))[1]; await r2.hover(); await p.waitForTimeout(150);
  await (await r2.$('.fm-found')).click(); await p.waitForTimeout(100);
  await p.keyboard.type('Age group'); await p.keyboard.press('Enter'); await p.waitForTimeout(200);
  check('click, type, Enter: renamed', await p.evaluate(() => FB.age_band.caption === 'Age group'));
  check('click, type, Enter: adds nothing to the chart', await shelves() === s0);
  await p.evaluate(() => DOCK.setName('age_band', ''));
  // F2 on the second row also comes back to it
  await search('age'); await p.evaluate(() => document.querySelectorAll('#tree .obj[data-id="age_band"]')[1].focus()); await p.keyboard.press('F2'); await p.waitForTimeout(100); await p.keyboard.press('Escape'); await p.waitForTimeout(150);
  check('F2 then Escape: focus is back on the same row', await p.evaluate(() => document.activeElement === document.querySelectorAll('#tree .obj[data-id="age_band"]')[1]));
  await search(''); check('clearing the search takes the pencils away', await p.evaluate(() => FORMS.found.count()) === 0);
  check('no page errors', errs.length === 0, errs);
  console.log(`\n${pass}/${total} passed`); await b.close(); process.exit(pass === total ? 0 : 1);
})();
