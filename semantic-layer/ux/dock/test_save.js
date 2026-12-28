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
//    a damaged time falls back to the plain hint.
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
  // a second failure says the same thing and still keeps focus
  await p.keyboard.press('Control+s'); await p.waitForTimeout(60); const f2 = await look(p);
  check('a repeat failure keeps the same message and focus', f2.text === f1.text && f2.focus === 'tab1' && f2.fail, f2);
  // switching sheets repaints the tabs but keeps the warning
  await p.evaluate(() => DOCK.useSheet(0)); const f3 = await look(p);
  check('the warning stays through a tab repaint', f3.fail && f3.text === f1.text, f3);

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
      await q.evaluate(() => { const o = JSON.parse(localStorage.getItem('derpy-dock-workbook')); o.at = 'garbage'; localStorage.setItem('derpy-dock-workbook', JSON.stringify(o)); });
      await q.reload(); await q.waitForFunction(() => window.DOCK && window.PICKER); await q.waitForTimeout(150);
      const g = await q.evaluate(() => ({t: document.querySelector('#dsheets .dsaved').textContent, n: DOCK.WB.sheets.length}));
      check('a reopened workbook with a damaged time keeps its sheets and shows the plain hint', g.t === 'Ctrl+S saves the workbook in this browser' && g.n >= 1, g);
    }
    await c.close();
  }

  check('no page errors', !errs.length, errs.slice(0, 3));
  await b.close();
  console.log(`${n - failed.length}/${n} checks passed` + (failed.length ? '; failed: ' + failed.join('; ') : ''));
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('ERROR', e && e.stack || e); process.exit(1); });
