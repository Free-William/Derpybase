// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for the workbook save in dock/dock.js (box finding B41): Studio says "Saved" only when the browser kept it.
//  - rows: every word, outcome and cue the save uses is a row (dock/save_*.csv, feel/cues.csv), and the page carries them;
//  - a write the browser refuses (a real full quota, a thrown error, or a store that drops it silently) gives no "Saved",
//    no pin, keeps the last confirmed time, names the sheets that reopening would lose, and keeps the edits live;
//  - Ctrl+S keeps focus on the focused sheet tab, the status line is one node that only changes its text, and Retry
//    (keyboard too) saves once the browser has room, then hands focus back to the sheet;
//  - the saved time reads the same on save and after reopening, in New York, Kathmandu and UTC; another day says so;
//    a damaged time (not the exact ISO string a save writes) falls back to the plain hint;
//  - round 2: a deleted saved tab, a tab reorder and an unsnapshotted edit to the open sheet count as unsaved; a repeat
//    failure changes the live text ("Try 2: "); the warning follows edits made after it and a local midnight; a legacy
//    workbook missing newer sheet keys isn't flagged as unsaved.
//  - round 3: an empty or one-tile dashboard reopens as saved, with the right count; a two-sheet legacy workbook keeps
//    its second sheet clean; a pin after a failure shows at once; a damaged time doesn't claim nothing was saved;
//    Duplicate left of the open tab overwrites nothing (B41); a sheet id like toString isn't read as saved.
//    Reopening and deleting the open sheet keep the clock picker on the shown sheet's clock; open tab -1 and a retired
//    clock open Studio instead of stopping it (B41 S1, S2, S9).
//  - round 4: viewing the Dashboard isn't an edit (a tile's arrival mark is left out of the save comparison); an unknown
//    key on an unopened sheet isn't either, and a sheet saved without a name gets one.
// Not checked here (needs a person at a screen): how the cues sound, and what a real screen reader says.
// Run: node dock/test_save.js [path/to/studio.html]
'use strict';
const fs = require('fs');
const path = require('path');
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };

// ---- rows (no browser needed)
const csv = f => { const [h, ...rs] = fs.readFileSync(path.join(__dirname, f), 'utf8').trim().split(/\r?\n/); const cols = h.split(','); return rs.map(l => { const out = []; let cur = '', q = false; for (const c of l) { if (c === '"') q = !q; else if (c === ',' && !q) { out.push(cur); cur = ''; } else cur += c; } out.push(cur); return Object.fromEntries(cols.map((k, i) => [k, out[i]])); }); };
const words = new Set(csv('save_words.csv').map(r => r.key)), outs = csv('save_outcomes.csv');
const src = fs.readFileSync(path.join(__dirname, 'dock.js'), 'utf8');
const used = [...src.matchAll(/SAVE\.word\('(\w+)'/g)].map(m => m[1]).concat(outs.flatMap(o => [o.toast, o.status].filter(k => k !== 'when')), ['when_today', 'when_yesterday', 'when_older', 'saved_toast_dash', 'sheet_one', 'sheet_many']);
check('every word the save uses is a row in save_words.csv', used.every(k => words.has(k)), used.filter(k => !words.has(k)));
check('both outcomes are rows: ok and fail', ['ok', 'fail'].every(o => outs.some(r => r.outcome === o)), outs.map(r => r.outcome));
const cues = new Set(csv(path.join('..', 'feel', 'cues.csv')).map(r => r.cue));
check('each outcome plays a cue the feel rows know', outs.every(o => cues.has(o.cue)), outs.map(o => o.cue));
check('a failed save never plays the pin', outs.find(o => o.outcome === 'fail').cue !== 'pin');
check('the page carries the save rows', fs.readFileSync(PAGE, 'utf8').includes('window.DOCK_SAVE_ROWS='));

let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log(`${n - failed.length}/${n} row checks; SKIP the browser part: Playwright is not installed`); process.exit(failed.length ? 1 : 0); }
const URL = 'file://' + path.resolve(PAGE) + '#build';

(async () => {
  const b = await chromium.launch();
  const errs = [];
  const open = async (ctx) => {
    const p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message));
    await p.goto(URL); await p.waitForFunction(() => window.DOCK && window.PICKER && window.SNAP);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); switchTab('build');
      window.__cues = []; if (window.FEEL && FEEL.play){ const f = FEEL.play; FEEL.play = function(c){ window.__cues.push(c); return f.apply(this, arguments); }; }
      window.__toasts = []; const t = window.toast; window.toast = function(x){ window.__toasts.push(String(x)); return t.apply(this, arguments); }; });
    await p.waitForTimeout(150);
    return p;
  };
  const look = p => p.evaluate(() => { const s = document.querySelector('#dsheets .dsaved'), r = document.querySelector('#dsheets .dretry'), a = document.activeElement;
    return {text: s.textContent, fail: s.classList.contains('dfail'), live: s.getAttribute('aria-live'), retry: r && !r.hidden, focus: a && a.dataset ? (a.dataset.dsheet != null ? 'tab' + a.dataset.dsheet : a.className) : a && a.tagName,
      cues: window.__cues.slice(), toast: window.__toasts[window.__toasts.length - 1] || '', saved: DOCK.WB.saved, stored: localStorage.getItem('derpy-dock-workbook')}; });
  const local = p => p.evaluate(() => { const d = new Date(); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); });

  // 1. a plain save: local time, pin, and the toast leaves out an empty dashboard
  let ctx = await b.newContext({viewport: {width: 1440, height: 1000}}), p = await open(ctx);
  await p.evaluate(() => { state.dash = []; });
  const ok1 = await p.evaluate(() => DOCK.save()); const s1 = await look(p), t1 = await local(p);
  check('a save the browser keeps returns true, says Saved at the local time and plays the pin', ok1 === true && s1.text === 'Saved ' + t1 && s1.cues.includes('pin') && !s1.fail && !s1.retry, s1);
  check('the toast leaves out the dashboard when it has no tiles', /^Saved: 1 sheet in this browser$/.test(s1.toast), s1.toast);
  const base = s1.stored;

  // 2. edit two sheets, then the browser refuses the write (a real full quota), with focus on the second tab
  await p.evaluate(() => { DOCK.newSheet(); DOCK.renameSheet(1, 'After failure'); });
  await p.evaluate(() => { window.__pad = []; let k = 0; for (let sz = 1 << 22; sz >= 1; sz >>= 1){ const v = 'x'.repeat(sz); for (;;){ try { localStorage.setItem('pad' + k, v); window.__pad.push('pad' + k); k++; } catch (e) { break; } } } });
  const quota = await p.evaluate(() => { try { localStorage.setItem('probe', 'xx'); localStorage.removeItem('probe'); return false; } catch (e) { return e.name; } });
  check('the browser storage is really full for the test', !!quota, quota);
  const node0 = await p.evaluate(() => { window.__node = document.querySelector('#dsheets .dsaved'); window.__cues.length = 0; return true; });
  await p.focus('#dsheets [data-dsheet="1"]'); await p.keyboard.press('Control+s'); await p.waitForTimeout(100);
  const f1 = await look(p);
  check('a refused write shows no Saved toast and no pin', !/^Saved/.test(f1.toast) && !f1.cues.includes('pin') && f1.cues.includes('refuse'), f1);
  check('…keeps the last confirmed time and leaves the stored workbook as it was', f1.saved === 'Saved ' + t1 && f1.stored === base, {saved: f1.saved});
  check('…says it failed, names the unsaved sheets, and asks to keep the tab open', f1.fail && /Save failed\. Keep this tab open\./.test(f1.text) && /After failure/.test(f1.text) && /Retry with Ctrl\+S/.test(f1.text), f1.text);
  check('…announces assertively, offers Retry, and keeps focus on the sheet tab', f1.live === 'assertive' && f1.retry && f1.focus === 'tab1', f1);
  check('…and the status line is still the same node (not rebuilt)', node0 && await p.evaluate(() => document.querySelector('#dsheets .dsaved') === window.__node));
  check('…and the edits are still live in the tab', await p.evaluate(() => DOCK.WB.sheets.length === 2 && DOCK.WB.sheets[1].name === 'After failure'));
  // a second failure says the same thing, led by "Try 2: " so the live line changes and is announced again; focus stays
  await p.evaluate(() => { window.__muts = 0; new MutationObserver(m => { window.__muts += m.length; }).observe(document.querySelector('#dsheets .dsaved'), {childList: true, characterData: true, subtree: true}); });
  await p.keyboard.press('Control+s'); await p.waitForTimeout(60); const f2 = await look(p);
  check('a repeat failure says Try 2 with the same message, changes the live text, and keeps focus', f2.text === 'Try 2: ' + f1.text && f2.focus === 'tab1' && f2.fail && await p.evaluate(() => window.__muts > 0), f2);
  // switching sheets repaints the tabs but keeps the warning
  await p.evaluate(() => DOCK.useSheet(0)); const f3 = await look(p);
  check('the warning stays through a tab repaint', f3.fail && f3.text === f2.text, f3);

  // 3. room again: Retry by keyboard saves, hides itself and hands focus back to the sheet
  await p.evaluate(() => { window.__pad.forEach(k => localStorage.removeItem(k)); window.__cues.length = 0; });
  await p.focus('#dsheets .dretry'); await p.keyboard.press('Enter'); await p.waitForTimeout(100);
  const r1 = await look(p), t2 = await local(p);
  check('Retry saves once there is room: Saved at the local time, pin, Retry gone', r1.text === 'Saved ' + t2 && !r1.fail && !r1.retry && r1.cues.includes('pin') && r1.live === 'polite', r1);
  check('…and focus goes back to the open sheet, not the page', r1.focus === 'tab0', r1.focus);
  check('…and both sheets are stored', JSON.parse(r1.stored).sheets.map(s => s.name).join('|') === 'Sheet 1|After failure', JSON.parse(r1.stored).sheets.map(s => s.name));

  // 4. a store that drops the write without an error is caught by reading it back
  await p.evaluate(() => { DOCK.renameSheet(0, 'Dropped'); window.__set = Storage.prototype.setItem; Storage.prototype.setItem = function(k, v){ if (k !== 'derpy-dock-workbook') return window.__set.call(this, k, v); }; });
  const d1 = await p.evaluate(() => DOCK.save()); const d2 = await look(p);
  check('a write that silently doesn\'t stick is a failure, naming only the changed sheet', d1 === false && d2.fail && /Dropped/.test(d2.text) && !/After failure/.test(d2.text), d2.text);
  await p.evaluate(() => { Storage.prototype.setItem = window.__set; });
  // 5. a thrown error (private mode style), with nothing changed since the last save
  await p.evaluate(() => { DOCK.renameSheet(0, 'Sheet 1'); });
  await p.evaluate(() => { Storage.prototype.setItem = function(k, v){ if (k === 'derpy-dock-workbook') throw new DOMException('denied', 'SecurityError'); return window.__set.call(this, k, v); }; });
  const e1 = await p.evaluate(() => DOCK.save()); const e2 = await look(p);
  check('a thrown error with no changes says so without listing sheets', e1 === false && e2.fail && /Retry with Ctrl\+S/.test(e2.text) && !/Unsaved changes/.test(e2.text) && /Saved \d\d:\d\d\./.test(e2.text), e2.text);
  await p.evaluate(() => { Storage.prototype.setItem = window.__set; });
  // 5b. review round 2 (antigravity, PR 37): deleted tabs, edits after a failure, midnight, the open sheet, tab order
  const deny = () => p.evaluate(() => { Storage.prototype.setItem = function(k, v){ if (k === 'derpy-dock-workbook') throw new DOMException('full', 'QuotaExceededError'); return window.__set.call(this, k, v); }; });
  const allow = () => p.evaluate(() => { Storage.prototype.setItem = window.__set; });
  await p.evaluate(() => { DOCK.renameSheet(1, 'Budget'); DOCK.save(); });
  await p.evaluate(() => DOCK.delSheet(1)); await deny(); await p.evaluate(() => DOCK.save()); const g1 = await look(p);
  check('deleting a saved sheet then failing names it as deleted (reopening would bring it back)', g1.fail && /Unsaved changes on Budget \(deleted\)/.test(g1.text), g1.text);
  await p.evaluate(() => DOCK.renameSheet(0, 'Renamed later')); const g2 = await look(p);
  check('an edit after a failure shows in the warning (it is not frozen at the failed save)', g2.fail && /Renamed later/.test(g2.text) && /Budget \(deleted\)/.test(g2.text), g2.text);
  await allow(); await p.evaluate(() => DOCK.save());
  await p.evaluate(() => { const n = new Date(); DOCK.WB.savedAt = new Date(n.getFullYear(), n.getMonth(), n.getDate() - 1, 23, 55).toISOString(); }); await deny(); await p.evaluate(() => DOCK.save()); const g3 = await look(p);
  check('a failed save after local midnight reads the last save as yesterday', g3.saved === 'Saved yesterday 23:55' && /Saved yesterday 23:55\./.test(g3.text), {saved: g3.saved, text: g3.text});
  await allow(); await p.evaluate(() => DOCK.save());
  const g4 = await p.evaluate(() => { const was = state.viz; state.viz = was === 'line' ? 'bars' : 'line'; const u = DOCK.unsaved(); state.viz = was; return u; });
  check('DOCK.unsaved() sees an edit to the open sheet before any save snapshots it', g4.includes('Renamed later'), g4);
  const g5 = await p.evaluate(() => { DOCK.newSheet(); DOCK.save(); const W = DOCK.WB; W.sheets.reverse(); W.cur = W.sheets.length - 1 - W.cur; return DOCK.unsaved(); });
  check('reordering saved tabs counts as unsaved (the tab order)', g5.includes('the tab order'), g5);
  await p.evaluate(() => { const W = DOCK.WB; W.sheets.reverse(); W.cur = W.sheets.length - 1 - W.cur; });
  await allow();
  // 5c. review round 3 (antigravity R2-M1, codex-beast B41): pinning after a failure shows at once; Duplicate left of
  // the open tab neither overwrites another sheet nor the copy with the open sheet's edits
  await p.evaluate(() => DOCK.save()); await deny(); await p.evaluate(() => DOCK.save());
  await p.evaluate(() => { pin('Pinned after failure'); }); await p.waitForTimeout(30); const h1 = await look(p);
  check('pinning a tile after a failed save names the dashboard in the warning right away', h1.fail && /the dashboard/.test(h1.text), h1.text);
  await allow(); await p.evaluate(() => DOCK.save());
  const l1 = await p.evaluate(() => { DOCK.newSheet(); DOCK.WB.sheets[DOCK.WB.cur].id = 'toString'; const u = DOCK.unsaved(); DOCK.delSheet(DOCK.WB.cur); DOCK.save(); return u; });
  check('a new sheet whose id is toString is unsaved but is no change of tab order', l1.length === 1 && !l1.includes('the tab order'), l1);
  // the edit is a tooltip note: a line chart on an empty sheet falls back to a table, so a viz edit didn't survive the
  // snapshot and made this check fail on a correct page (codex on derpy, Chromium)
  const dup = await p.evaluate(() => { const W = DOCK.WB; while (W.sheets.length < 4) DOCK.newSheet(); W.sheets.forEach((s, i) => DOCK.renameSheet(i, 'T' + i));
    DOCK.useSheet(3); state.tipx = Object.assign({hide: []}, state.tipx, {note: 'Edited T3'}); const edited = state.tipx.note; DOCK.useSheet(3);
    const was = W.sheets.map(s => JSON.stringify(s.spec)); DOCK.useSheet(2); DOCK.useSheet(3); DOCK.newSheet(0); DOCK.useSheet(0);
    return {names: W.sheets.map(s => s.name), edited, specs: W.sheets.map(s => JSON.stringify(s.spec)), was}; });
  check('Duplicate left of the open tab keeps every sheet and the copy as they were (B41)', dup.names.join('|') === 'T0|T0 (copy)|T1|T2|T3' &&
    dup.specs[1] === dup.was[0] && dup.specs[2] === dup.was[1] && dup.specs[3] === dup.was[2] && dup.specs[4] === dup.was[3] && JSON.parse(dup.specs[4]).tipx.note === dup.edited, {names: dup.names, specs: dup.specs, was: dup.was});
  // round 4 (antigravity R3b-B1, codex on derpy): viewing the Dashboard after a save, with a freshly pinned tile, is no
  // edit; changing a tile still is. pin() alone never sets fresh (studio.html 9785); the AI playback (10124) and Flow
  // (14848) callers set it after pin, so the fixture does the same. A plain Build pin, with no fresh field, is checked too.
  const fr = await p.evaluate(() => { DOCK.save(); pin('Fresh tile'); state.dash[state.dash.length - 1].fresh = true; DOCK.save();
    const t = state.dash[state.dash.length - 1], had = t.fresh === true;
    switchTab('dash'); const u = DOCK.unsaved(); t.title = 'Renamed tile'; const u2 = DOCK.unsaved(); state.dash.pop(); DOCK.save(); switchTab('build');
    pin('Plain tile'); DOCK.save(); const t2 = state.dash[state.dash.length - 1], plain = !('fresh' in t2);
    switchTab('dash'); const u3 = DOCK.unsaved(); state.dash.pop(); DOCK.save(); switchTab('build');
    return {had, cleared: !t.fresh, u, u2, plain, u3}; });
  check('opening the Dashboard after saving a just-pinned tile is not an unsaved change; editing a tile is', fr.had && fr.cleared && !fr.u.length && fr.u2.includes('the dashboard'), fr);
  check('opening the Dashboard after saving a plain Build pin (no fresh field) is not an unsaved change', fr.plain && !fr.u3.length, fr);
  await ctx.close();

  // 6. the time reads the same after reopening, whatever the zone
  for (const tz of ['America/New_York', 'Asia/Kathmandu', 'UTC']){
    const c = await b.newContext({viewport: {width: 1440, height: 1000}, timezoneId: tz}), q = await open(c);
    await q.evaluate(() => DOCK.save()); const a = (await look(q)).text;
    await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
    const r = await q.evaluate(() => document.querySelector('#dsheets .dsaved').textContent);
    check(`reopening shows the same saved time (${tz})`, a === r && /^Saved \d\d:\d\d$/.test(r), {a, r});
    if (tz === 'Asia/Kathmandu'){
      const w = await q.evaluate(() => { const now = new Date(2026, 11, 28, 0, 5), y = new Date(2026, 11, 27, 23, 59), old = new Date(2026, 11, 20, 9, 30);
        return {y: DOCK.whenLabel(y.toISOString(), now), o: DOCK.whenLabel(old.toISOString(), now), bad: DOCK.whenLabel('not a time', now), none: DOCK.whenLabel(undefined, now)}; });
      check('a save from before local midnight says yesterday', w.y === 'Saved yesterday 23:59', w);
      check('an older save names its day', /^Saved .*20.* 09:30$/.test(w.o), w);
      check('a damaged or missing time gives no label (no Invalid Date)', w.bad === '' && w.none === '', w);
      const odd = await q.evaluate(() => { const now = new Date(2026, 11, 28, 0, 5); return [42, true, [2026], '0', '2026-02-30T00:00:00.000Z', '2026-12-27'].map(x => DOCK.whenLabel(x, now)); });
      check('a number, true, [2026], "0", a rolled-over date or a date-only string gives no label', odd.every(x => x === ''), odd);
      await q.evaluate(() => { const o = JSON.parse(localStorage.getItem('derpy-dock-workbook')); o.sheets.forEach(s => { delete s.spec.cutoff; delete s.spec.tipx; delete s.spec.vslicers; }); localStorage.setItem('derpy-dock-workbook', JSON.stringify(o)); });
      await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
      const leg = await q.evaluate(() => ({u: DOCK.unsaved(), live: Object.keys(DOCK.WB.sheets[DOCK.WB.cur].spec)}));
      check('an untouched workbook saved before newer sheet keys existed is not named as unsaved', leg.u.length === 0, leg);
      await q.evaluate(() => { const o = JSON.parse(localStorage.getItem('derpy-dock-workbook')); o.at = 'garbage'; localStorage.setItem('derpy-dock-workbook', JSON.stringify(o)); });
      await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
      const g = await q.evaluate(() => ({t: document.querySelector('#dsheets .dsaved').textContent, n: DOCK.WB.sheets.length}));
      check('a reopened workbook with a damaged time keeps its sheets and shows the plain hint', g.t === 'Ctrl+S saves the workbook in this browser' && g.n >= 1, g);
      // round 3 (antigravity R2-M2): a failed no-op save there doesn't claim nothing was ever saved
      const m2 = await q.evaluate(() => { const set = Storage.prototype.setItem; Storage.prototype.setItem = function(k, v){ if (k === 'derpy-dock-workbook') throw new DOMException('full', 'QuotaExceededError'); return set.call(this, k, v); };
        DOCK.save(); Storage.prototype.setItem = set; return document.querySelector('#dsheets .dsaved').textContent; });
      check('a failed save of a reopened workbook with a damaged time says the earlier save is still here', /Your earlier save is still in this browser\./.test(m2) && !/Nothing was saved/.test(m2), m2);
      // round 3 (antigravity R2-B2): a two-sheet legacy workbook; the untouched second sheet is not unsaved and doesn't
      // take the first sheet's values for the keys it lacks
      await q.evaluate(() => { DOCK.useSheet(0); while (DOCK.WB.sheets.length < 2) DOCK.newSheet(); DOCK.useSheet(0); state.tipx = {hide: [], note: 'only on sheet 1'}; DOCK.save();
        const o = JSON.parse(localStorage.getItem('derpy-dock-workbook')); o.cur = 0; ['cutoff', 'tipx', 'vslicers'].forEach(k => delete o.sheets[1].spec[k]); localStorage.setItem('derpy-dock-workbook', JSON.stringify(o)); });
      await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
      const b2 = await q.evaluate(() => { DOCK.useSheet(1); const a = {u: DOCK.unsaved(), note: (state.tipx || {}).note}; DOCK.useSheet(0); DOCK.useSheet(1); a.u2 = DOCK.unsaved(); return a; });
      check('switching to an untouched legacy second sheet: not unsaved, and no keys leak in from the first', !b2.u.length && !b2.u2.length && b2.note !== 'only on sheet 1', b2);
      // round 3 (antigravity R2-B1, codex on derpy): an empty dashboard stays empty after reopening, and the count is right
      for (const keep of [0, 1]){
        await q.evaluate(k => { DOCK.useSheet(0); state.dash = (state.dash || []).slice(0, k); if (k && !state.dash.length) pin('One tile'); DOCK.save(); }, keep);
        await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
        const dz = await q.evaluate(() => ({n: state.dash.length, badge: document.getElementById('dashn').textContent, u: DOCK.unsaved()}));
        check(`a saved dashboard of ${keep} tile${keep === 1 ? '' : 's'} reopens as ${keep}, with that count on the tab and nothing unsaved`, dz.n === keep && dz.badge === String(keep) && !dz.u.length, dz);
      }
      // round 3 (B41 S1, codex on beast and antigravity): a sheet saved at another knowledge clock reopens with the
      // picker on that clock, and deleting the open sheet moves the picker to the sheet now shown (S2)
      const cuts = await q.evaluate(() => Object.keys(M.cutoffs));
      if (cuts.length >= 2){
        const other = await q.evaluate(() => { const c = Object.keys(M.cutoffs).find(k => k !== document.getElementById('cutoff').value); while (DOCK.WB.sheets.length > 1) DOCK.delSheet(1); DOCK.useSheet(0);
          state.cutoff = c; DOCK.save(); return c; });
        await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
        const s1 = await q.evaluate(() => ({s: state.cutoff, p: document.getElementById('cutoff').value}));
        check('a sheet saved at another knowledge clock reopens with the picker on that clock', s1.s === other && s1.p === other, s1);
        const s2 = await q.evaluate(c => { DOCK.newSheet(); state.cutoff = c; DOCK.useSheet(0); DOCK.useSheet(1); DOCK.delSheet(1); return {s: state.cutoff, p: document.getElementById('cutoff').value}; }, cuts.find(k => k !== other));
        check('deleting the open sheet puts the picker on the clock of the sheet now shown', s2.s === other && s2.p === other, s2);
      }
      // round 3 (B41 S9): a damaged open-tab index and a retired clock open the workbook instead of stopping Studio
      await q.evaluate(() => { while (DOCK.WB.sheets.length < 2) DOCK.newSheet(); DOCK.save(); const o = JSON.parse(localStorage.getItem('derpy-dock-workbook'));
        o.cur = -1; o.sheets[1].spec.cutoff = 'CUT-RETIRED-TEST'; localStorage.setItem('derpy-dock-workbook', JSON.stringify(o)); });
      await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER, null, {timeout: 5000}).catch(() => {}); await q.waitForTimeout(150);
      const s9 = await q.evaluate(() => { if (!window.DOCK) return {dock: false}; const r = {dock: true, cur: DOCK.WB.cur, u: DOCK.unsaved()};
        // A retired cutoff crashes the render before the S9 assertion can report the broken recovery.
        if (!Object.prototype.hasOwnProperty.call(M.cutoffs, DOCK.WB.sheets[1].spec.cutoff)) return {...r, known: false};
        DOCK.useSheet(1); r.s = state.cutoff; r.p = document.getElementById('cutoff').value; r.known = r.s in M.cutoffs; return r; });
      check('a workbook saved with open tab -1 and a retired clock still opens Studio, on the first tab, at a clock it has', s9.dock && s9.cur === 0 && s9.known && s9.s === s9.p && !s9.u.length, s9);
      if (!s9.known) { await c.close(); continue; } // Do not reopen a known-broken sheet in the next fixture.
      // round 4 (antigravity R3b-M1, R3b-L1): a key this Studio doesn't know on an unopened sheet doesn't make it
      // unsaved when opened, and a sheet saved with no name gets one
      await q.evaluate(() => { DOCK.useSheet(0); DOCK.save(); const o = JSON.parse(localStorage.getItem('derpy-dock-workbook'));
        o.cur = 0; o.sheets[1].spec.futureKey = {x: 1}; delete o.sheets[1].name; localStorage.setItem('derpy-dock-workbook', JSON.stringify(o)); });
      await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
      const m1 = await q.evaluate(() => { const r = {u0: DOCK.unsaved(), name: DOCK.WB.sheets[1].name, tab: document.querySelector('#dsheets [data-dsheet="1"]').textContent}; DOCK.useSheet(1); r.u1 = DOCK.unsaved(); return r; });
      check('an unknown key on an unopened sheet and a missing sheet name: named, and nothing unsaved before or after opening it', m1.name === 'Sheet 2' && m1.tab === 'Sheet 2' && !m1.u0.length && !m1.u1.length, m1);
    }
    await c.close();
  }

  check('no page errors', !errs.length, errs.slice(0, 3));
  await b.close();
  console.log(`${n - failed.length}/${n} checks passed` + (failed.length ? '; failed: ' + failed.join('; ') : ''));
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('ERROR', e && e.stack || e); process.exit(1); });
