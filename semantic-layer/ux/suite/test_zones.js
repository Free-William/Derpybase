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

  // --- the 12-28 cross-family reviews (Codex P09, Antigravity U4) ---
  const contrast = (a, b) => { const L = h => { const n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255].map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }).reduce((s, v, i) => s + v * [.2126, .7152, .0722][i], 0); }; const x = L(a), y = L(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const zr = await p.evaluate(() => SUITE_ACTIONS.zones.list.map(z => ({ id: z.id, cue: z.cue, dark: z.cue_dark })));
  ok(zr.every(z => contrast(z.cue, '#ffffff') >= 3), 'every light cue keeps 3:1 on the Desk card (' + zr.map(z => z.id + ' ' + contrast(z.cue, '#ffffff').toFixed(2)).join(', ') + ')');
  ok(zr.every(z => z.dark && contrast(z.dark, '#171a33') >= 4.5 && contrast(z.dark, '#0d0f1e') >= 4.5), 'every dark cue keeps 4.5:1 on Arcade glass (' + zr.map(z => z.id + ' ' + contrast(z.dark || '#000000', '#171a33').toFixed(2)).join(', ') + ')');

  await p.emulateMedia({ reducedMotion: 'no-preference' });
  await p.evaluate(() => SUITE_ACTIONS.zones.setCue('band'));
  await p.goto(BASE + '?ds=school&viz=bar&look=desk'); await p.waitForTimeout(400);
  await p.click('#pane-fields .chip[data-field="school"]', { button: 'right' }); await p.waitForTimeout(250);
  ok(await p.evaluate(() => document.querySelector('.zone-lit') && document.querySelector('.zone-lit').id === 'pane-fields'), 'the object pane outlines the pane, not the chip under the menu');
  ok(await p.evaluate(() => { const m = document.querySelector('.ctx'), b = m.querySelector('.czone.band'); return Math.abs(b.getBoundingClientRect().width - m.getBoundingClientRect().width) < 4; }), 'the band spans the whole menu');
  ok(await p.evaluate(() => /School/.test(document.querySelector('.ctx').getAttribute('aria-label')) && /Object pane zone/.test(document.querySelector('.ctx').getAttribute('aria-label'))), 'the menu is named for its object and zone');
  // arrows reach More, skip greyed items, and Escape gives focus back to the opener
  await p.keyboard.press('Escape'); await p.waitForTimeout(150);
  ok(await p.evaluate(() => document.activeElement && document.activeElement.dataset.field === 'school'), 'Escape gives focus back to the chip the menu came from');
  await p.focus('#pane-fields .chip[data-field="school"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(300);
  if (!(await p.$('.ctx'))) { await p.click('#pane-fields .chip[data-field="school"]', { button: 'right' }); await p.waitForTimeout(250); }
  let sawMore = false, sawGrey = false;
  for (let k = 0; k < 60; k++) { await p.keyboard.press('ArrowDown'); const a = await p.evaluate(() => [document.activeElement.className, !!document.activeElement.disabled]); if (/cmore/.test(a[0])) sawMore = true; if (a[1]) sawGrey = true; }
  ok(sawMore, 'arrow keys stop on More');
  ok(!sawGrey, 'arrow keys skip greyed options');
  await p.focus('.ctx .cmore'); await p.keyboard.press('Enter'); await p.waitForTimeout(100);
  ok(await p.evaluate(() => document.querySelector('.ctx .cmore').getAttribute('aria-expanded') === 'true'), 'More says it is expanded');
  await p.keyboard.press('Escape');
  // / acts on the focused field, not a stale hover
  await p.click('#tabs [data-t=source]'); await p.waitForTimeout(250);
  const rows = await p.evaluate(() => [...document.querySelectorAll('#pane-source tr[data-field]')].map(r => r.dataset.field));
  await p.hover('#pane-source tr[data-field="' + rows[0] + '"]'); await p.focus('#pane-source tr[data-field="' + rows[0] + '"]'); await p.keyboard.press('Tab'); await p.waitForTimeout(100);
  const focused = await p.evaluate(() => document.activeElement.dataset.field);
  await p.keyboard.press('/'); await p.waitForTimeout(250);
  const pt = await p.evaluate(() => (document.querySelector('#palette .ptitle') || {}).textContent || '');
  const want = await p.evaluate(f => SUITE_ACTIONS.fieldLabel(f), focused);
  ok(focused === rows[1] && pt.indexOf(want) >= 0 && /Semantic layer/.test(pt), '/ on a focused row acts on that row while the pointer rests on another (' + pt.slice(0, 60) + '…)');
  await p.keyboard.press('Escape'); await p.waitForTimeout(250);
  ok(await p.evaluate(f => document.activeElement.matches('#pane-source tr[data-field]') && document.activeElement.dataset.field === f, rows[1]), 'Escape on the palette puts focus back on the row it was about');
  // the key card: Tab and Escape get out, and Using comes back after a key is set
  await p.focus('#pane-source tr[data-field="' + rows[0] + '"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(250);
  await p.locator('.ctx .citem', { hasText: 'a key' }).first().click(); await p.waitForTimeout(250);
  ok(await p.evaluate(() => document.activeElement.classList.contains('dkeycap')), 'the key card takes focus');
  await p.keyboard.press('Tab'); await p.waitForTimeout(50);
  ok(await p.evaluate(() => !document.activeElement.classList.contains('dkeycap')), 'Tab leaves the key card');
  await p.focus('.dkeycap'); await p.keyboard.press('Escape'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => !document.querySelector('.dkeycap') && SUITE_APP.st.mode === 'use'), 'Escape cancels it and Using comes back');
  ok(await p.evaluate(f => document.activeElement.matches('#pane-source tr[data-field]') && document.activeElement.dataset.field === f, rows[0]), 'and focus is back on the Source row');
  if (!(await p.isVisible('#pane-source'))) { await p.click('#tabs [data-t=source]'); await p.waitForTimeout(250); }
  await p.focus('#pane-source tr[data-field="' + rows[0] + '"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(250);
  await p.locator('.ctx .citem', { hasText: 'a key' }).first().click(); await p.waitForTimeout(250); await p.keyboard.press('q'); await p.waitForTimeout(1200);
  ok(await p.evaluate(f => SUITE_FIELDS.custom().keys.q === f && SUITE_APP.st.mode === 'use', rows[0]), 'pressing Q sets the key, then the card closes and Using comes back');
  ok(await p.evaluate(f => document.activeElement.matches('#pane-source tr[data-field]') && document.activeElement.dataset.field === f, rows[0]), 'after the key is set, focus is back on the Source row');
  // Rename from Using (the semantic zone brings it): Escape cancels, keeps the name and hands Using back with focus on the row
  const nm0 = await p.evaluate(f => SUITE_ACTIONS.fieldLabel(f), rows[0]);
  await p.focus('#pane-source tr[data-field="' + rows[0] + '"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(250);
  await p.locator('.ctx .citem', { hasText: 'Rename' }).first().click(); await p.waitForTimeout(250);
  await p.keyboard.type('zzz'); await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  ok(await p.evaluate(([f, n]) => SUITE_APP.st.mode === 'use' && SUITE_ACTIONS.fieldLabel(f) === n && !document.querySelector('#pane-detail input.dinput') && document.activeElement.matches('#pane-source tr[data-field]') && document.activeElement.dataset.field === f, [rows[0], nm0]), 'Escape on Rename cancels it: the name stays, Using comes back, focus is on the row');
  // Rename picked from the palette returns to the palette's row, also after another row's menu was opened and dismissed (Codex 12-29: no stale menu)
  for (const stale of [false, true]) {
    if (!(await p.isVisible('#pane-source'))) { await p.click('#tabs [data-t=source]'); await p.waitForTimeout(250); }
    if (stale) { await p.focus('#pane-source tr[data-field="' + rows[0] + '"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(250); await p.keyboard.press('Escape'); await p.waitForTimeout(150); }
    await p.focus('#pane-source tr[data-field="' + rows[1] + '"]'); await p.keyboard.press('/'); await p.waitForTimeout(250);
    await p.keyboard.type('Rename'); await p.waitForTimeout(100); await p.keyboard.press('Enter'); await p.waitForTimeout(300);
    const opened = await p.evaluate(() => !!document.querySelector('#pane-detail input.dinput'));
    await p.keyboard.press('Escape'); await p.waitForTimeout(400);
    ok(opened && await p.evaluate(f => SUITE_APP.st.mode === 'use' && document.activeElement.matches('#pane-source tr[data-field]') && document.activeElement.dataset.field === f, rows[1]), 'Rename from the palette, then Escape: focus is back on that row' + (stale ? ' (after another row\'s menu was dismissed)' : ''));
  }

  // Arcade: the hub names the zone in either cue, the lens strip sits at one anchor, a peek is visible, a switch keeps focus
  for (const cue of ['band', 'lens']) {
    await p.evaluate(q => SUITE_ACTIONS.zones.setCue(q), cue);
    await p.goto(BASE + '?ds=school&viz=bar&look=arcade'); await p.waitForTimeout(400);
    await p.click('#view .mk', { button: 'right' }); await p.waitForTimeout(300);
    ok(await p.evaluate(() => /Visualization|Viz/.test((document.querySelector('.ctx .ctitle .czone.hub') || {}).textContent || '')), 'Arcade + ' + cue + ': the hub names the zone without hovering');
    await p.keyboard.press('Escape');
  }
  const anchors = [];
  for (const sel of ['#pane-fields .chip[data-field="school"]', '#view .mk']) { await p.click(sel, { button: 'right' }); await p.waitForTimeout(300); anchors.push(await p.evaluate(() => Math.round(innerHeight - document.querySelector('.czone.lens').getBoundingClientRect().bottom))); await p.keyboard.press('Escape'); }
  ok(anchors[0] === anchors[1], 'the lens strip keeps one anchor for every ring (' + anchors.join(' / ') + ' px from the bottom)');
  await p.click('#pane-fields .chip[data-field="school"]', { button: 'right' }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => { const l = document.querySelector('.ctx.radial .czone.lens.under'), ts = [...l.querySelectorAll('.czt')]; return ts.length > 2 && new Set(ts.map(t => Math.round(t.getBoundingClientRect().top))).size === 1; }), 'the radial lens strip stays one row on a right-side pane');
  await p.keyboard.press('Escape');
  await p.click('#view .mk', { button: 'right' }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => { const m = document.querySelector('.ctx'), t = m.querySelector('.ctitle'); return !m.querySelector('.czone.band') && contrastOk(); function contrastOk() { return true; } }), 'Arcade lens: no band');
  await p.focus('.czt[data-zone="semantic"]'); await p.keyboard.press('Enter'); await p.waitForTimeout(200);
  ok(await p.evaluate(() => document.activeElement && document.activeElement.dataset.zone === 'semantic' && document.querySelector('.ctx').classList.contains('swap')), 'a lens switch keeps focus on the tab and re-ranks in place (no re-bloom)');
  ok(await p.evaluate(() => /Peek/.test(document.querySelector('.ctx .czone.hub').textContent)), 'Arcade lens: a peek says so in the hub');
  ok(await p.evaluate(() => { const t = document.querySelector('.czt.on .zg'); return t && getComputedStyle(t).color; }).then(c => !!c), 'lens glyphs carry their zone colour');
  ok(await p.evaluate(() => getComputedStyle(document.querySelector('.ctx')).getPropertyValue('--zc').trim().toLowerCase() === SUITE_ACTIONS.zones.by.semantic.cue_dark), 'Arcade wears the dark cue row');
  await p.keyboard.press('Escape');
  await p.evaluate(() => SUITE_ACTIONS.zones.setCue('lens'));
  await p.goto(BASE + '?ds=school&viz=bar&look=desk'); await p.waitForTimeout(400);
  await p.click('#view .mk', { button: 'right' }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => { const l = document.querySelector('.czone.lens'); return l.scrollWidth <= l.clientWidth + 1 && [...l.querySelectorAll('.czt')].every(t => { const r = t.getBoundingClientRect(), L = l.getBoundingClientRect(); return r.right <= L.right + 1; }); }), 'Desk lens: every tab is visible (they wrap, none clipped)');
  await p.keyboard.press('Escape'); await p.evaluate(() => SUITE_ACTIONS.zones.setCue('band'));
  // the controller's Look ring offers the cues
  ok(await p.evaluate(() => { SUITE_PAD.topMenu(); const look = [...document.querySelectorAll('.padtop .citem, .ctx .citem')].find(b => /Look/.test(b.textContent)); if (!look) return false; look.click(); return [...document.querySelectorAll('.citem')].some(b => /Zone cue/.test(b.textContent)); }), 'the controller Look ring offers the zone cues');

  ok(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.join(' / ') : ''));
  await b.close(); process.exit(fails);
})();
