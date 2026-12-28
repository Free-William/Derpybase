// Screen zones (Will, 2026-12-28): the same object offers a different default list by the screen zone it sits in.
// node test_zones.js (needs playwright). Exit code is the number of failures.
const { chromium } = require('playwright');
const path = require('path');
const BASE = 'file://' + path.resolve(__dirname) + '/suite.html';
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };

const read = p => p.evaluate(() => {
  const m = document.querySelector('.ctx'); if (!m) return null;
  const txt = s => [...m.querySelectorAll(s)].map(x => x.textContent);
  return { zone: m.dataset.zone || '', big: txt('.citem.big .cl'), shown: txt(':scope > .citem .cl'), folded: txt('.cfolded .citem:not(.grey) .cl'),
    band: (m.querySelector('.czone.band') || {}).textContent || '', tabs: txt('.czt'), on: (m.querySelector('.czt.on') || {}).dataset ? m.querySelector('.czt.on').dataset.zone : '',
    lit: !!document.querySelector('.zone-lit'), peek: (m.querySelector('.czone.peek') || {}).textContent || '' };
});

(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } }); const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(BASE + '?ds=school&viz=bar&look=desk&zonecue=band'); await p.waitForTimeout(400);

  // the zones are rows: every zone has a label, a cue colour, a selector that finds something on the page
  const Z = await p.evaluate(() => SUITE_ACTIONS.zones.list.map(z => ({ id: z.id, cue: z.cue, sel: z.selector, found: !!document.querySelector(z.selector), leads: z.leads, folds: z.folds })));
  ok(Z.length >= 8, Z.length + ' zones read from rows/objects.csv');
  ok(Z.every(z => /^#[0-9a-f]{6}$/i.test(z.cue)), 'every zone has a cue colour');
  ok(Z.every(z => z.found), 'every zone selector finds a part of the page');
  ok(Z.every(z => !z.leads.some(g => z.folds.indexOf(g) >= 0)), 'no zone both leads and folds the same heading');

  // the same field, two zones: object pane vs semantic layer
  await p.click('#pane-fields .chip[data-field="school"]', { button: 'right' }); await p.waitForTimeout(250);
  const obj = await read(p); await p.keyboard.press('Escape');
  ok(obj && obj.zone === 'objects', 'a field chip in the object pane opens in the Object pane zone');
  ok(/Object pane/.test(obj.band), 'take A: the band names the zone (' + obj.band + ')');
  ok(obj.lit, 'the zone is outlined while its menu is open');
  ok(!obj.big.some(l => /^Rename|^Put .* in a folder|^Give .* a key/.test(l)), 'object pane: definition edits are not big');
  await p.click('#tabs [data-t=source]'); await p.waitForTimeout(250);
  await p.click('#pane-source tr[data-field="school"]', { button: 'right' }); await p.waitForTimeout(250);
  const sem = await read(p);
  ok(sem && sem.zone === 'semantic', 'the same field in the Source table opens in the Semantic layer zone');
  ok(sem.big.some(l => /^Rename School/.test(l)), 'semantic layer: Rename leads (brought from Edit while Using)');
  ok(sem.shown.concat(sem.big).some(l => /a key/.test(l)), 'semantic layer: keys are offered while Using');
  ok(!sem.big.concat(sem.shown).some(l => /^Put on |^Colour by |^Quick filter/.test(l)), 'semantic layer: putting the field to work folds under More');
  ok(sem.folded.some(l => /^Colour by |^Put on /.test(l)), '...and is still there under More (folded, never removed)');
  ok(JSON.stringify(obj.big) !== JSON.stringify(sem.big), 'the two zones give the same object different leading options');
  // a brought Edit option runs as a one-step edit and hands Using back
  await p.click('.ctx .citem.big >> text=Rename School'); await p.waitForTimeout(250);
  ok(await p.evaluate(() => SUITE_APP.st.mode === 'edit'), 'a brought option switches to Edit for one step');
  await p.keyboard.press('Escape'); await p.waitForTimeout(200);
  const cancel = await p.$('.tempx'); if (cancel) { await cancel.click(); await p.waitForTimeout(200); }
  ok(await p.evaluate(() => SUITE_APP.st.mode === 'use'), '...and gives Using back after');

  // a mark on the visualization
  await p.click('#view .mk', { button: 'right' }); await p.waitForTimeout(250);
  const cv = await read(p); await p.keyboard.press('Escape');
  ok(cv && cv.zone === 'canvas', 'a mark opens in the Visualization zone');
  ok(cv.big.length > 0 && cv.big.every(l => !/^Rename|key|^Certify/.test(l)), 'visualization: asking of the marks leads, definitions do not');

  // why this order names the zone
  const why = await p.evaluate(() => { const L = SUITE_ACTIONS.items('field', { field: 'school', _zone: 'semantic' }, true); const r = L.filter(i => /^Rename/.test(i.label))[0]; return r ? r.why.map(w => w[0]).join(' | ') : ''; });
  ok(/zone:semantic/.test(why), 'the score explains the zone boost (' + why.slice(0, 80) + '…)');
  const nz = await p.evaluate(() => SUITE_ACTIONS.items('field', { field: 'school' }, true).filter(i => i.zfold).length);
  ok(nz === 0, 'with no zone nothing is folded (callers outside a zone are unchanged)');

  // take B: lens tabs in the Arcade ring, peeking from another zone
  await p.goto(BASE + '?ds=school&viz=bar&look=arcade&zonecue=lens'); await p.waitForTimeout(400);
  await p.click('#view .mk', { button: 'right' }); await p.waitForTimeout(300);
  const ln = await read(p);
  ok(ln.tabs.length >= 7 && ln.on === 'canvas', 'take B: lens tabs, the Visualization one lit (' + ln.tabs.length + ' tabs)');
  const r = await p.evaluate(() => { const t = document.querySelector('.czone.lens').getBoundingClientRect(); return t.left >= 0 && t.right <= innerWidth && t.top >= 0 && t.bottom <= innerHeight; });
  ok(r, 'the lens strip stays on screen');
  await p.click('.czt[data-zone="semantic"]'); await p.waitForTimeout(300);
  const pk = await read(p);
  ok(pk.zone === 'semantic' && pk.on === 'semantic', 'pressing the Semantic tab re-ranks the same mark as seen from the semantic layer');
  ok(!pk.lit, 'a peek does not outline a zone the object is not in');
  ok(JSON.stringify(pk.big) !== JSON.stringify(ln.big), '...and the leading options change');
  await p.keyboard.press('Escape');

  // the cue is a remembered choice from the Look menu, and Off still filters
  await p.evaluate(() => SUITE_ACTIONS.zones.setCue('off'));
  await p.goto(BASE + '?ds=school&viz=bar&look=desk'); await p.waitForTimeout(400);
  await p.click('#pane-fields .chip[data-field="school"]', { button: 'right' }); await p.waitForTimeout(250);
  const off = await read(p);
  ok(off.zone === 'objects' && !off.band && !off.tabs.length, 'cue off: no band or tabs, the zone still filters');
  await p.evaluate(() => SUITE_ACTIONS.zones.setCue('band'));
  ok(await p.evaluate(() => [...document.querySelectorAll('#menubar .mi, #menubar button, #menubar *')].some(n => /Zone cue/.test(n.textContent))), 'Look menu offers the zone cue');

  // reduced motion: the zone outline does not animate
  await p.emulateMedia({ reducedMotion: 'reduce' }); await p.goto(BASE + '?ds=school&viz=bar&look=desk'); await p.waitForTimeout(400);
  await p.click('#view .mk', { button: 'right' }); await p.waitForTimeout(250);
  ok(await p.evaluate(() => { const n = document.querySelector('.zone-lit'); return !!n && getComputedStyle(n).animationName === 'none'; }), 'reduced motion: the outline is still, not pulsing');

  ok(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.join(' / ') : ''));
  await b.close(); process.exit(fails);
})();
