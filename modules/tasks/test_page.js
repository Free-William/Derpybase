// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Tasks, checked in a real browser on the built page. It builds the page (and checks that bad rows stop the build),
// then: the page's fold equals tasks.py's fold on the same log, item by item and held row by held row; answering an
// ask writes one answer row and clears it from Needs you; the gate holds a move with its reason (owner, needs, no
// road) and says so before you drop; a drag moves a card through the gate; the radial menu, palette and quick add
// write the rows they say; undo pops your last batch; exported rows go back in through tasks.py import; sound stays
// off and silent until turned on, and the choice is remembered; less motion stops every animation; text passes a
// contrast audit in light and dark; a phone gets no sideways scroll; there are no page errors.
// Run: node modules/tasks/test_page.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const HERE = __dirname, PAGE = path.join(HERE, 'tasks.html'), PY = path.join(HERE, 'tasks.py');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };
const py = (args, env) => spawnSync('python3', [PY].concat(args), {encoding: 'utf-8', env: Object.assign({}, process.env, env || {})});

// ---- 0. the build: good rows make the page; each kind of bad row stops it and is named
const built = py(['build']);
ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes tasks.html from the rows', built.stdout + built.stderr);
function tmpRows(table, edit){ const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tasks-')); fs.cpSync(path.join(HERE, 'rows'), dir, {recursive: true}); if (table){ const f = path.join(dir, table + '.csv'); fs.writeFileSync(f, edit(fs.readFileSync(f, 'utf-8'))); } return dir; }
for (const [table, edit, says, name] of [
  ['log', s => s + '2026-12-08T00:00:00Z,mallory,tasks,title,x\n', /mallory/, 'a row by someone not in people.csv'],
  ['log', s => s + '2026-12-08T00:00:00Z,will,tasks,colour,red\n', /colour/, 'an attribute Tasks does not know'],
  ['log', s => s + '2026-12-08T00:00:00Z,will,tasks,status,finished\n', /finished/, 'a status that is not a lane'],
  ['log', s => s + '2026-12-08,will,tasks,note,x\n', /time/, 'a time that is not ISO UTC'],
  ['log', s => s + '2026-12-08T00:00:00Z,claude,tasks,status,checked\n', /held/, 'a shipped row the gate holds (owner checks own work)'],
  ['moves', s => s + 'open,shipped,anyone,,claim,,\n', /shipped/, 'a move to a lane that does not exist'],
  ['moves', s => s + 'open,done,owner,,done,,\n', /why_not/, 'a limited move with no reason to give'],
  ['moves', s => s + 'open,done,anyone,result,done,,\n', /needs_why/, 'a move that needs a row with no reason to give'],
  ['cues', s => s + 'boom,kaboom,,boom\n', /kaboom/, 'a sound that is not one of feel.js\'s voices'],
  ['lanes', s => s.replace('#dc2626', 'red'), /colour/, 'a lane colour that is not #rrggbb'],
  ['views', s => s + 'gantt,Gantt,6,gantt,,,,x\n', /gantt/, 'a view form the page cannot draw'],
]){
  const dir = tmpRows(table, edit), out = path.join(dir, 'out.html');
  const r = py(['build'], {TASKS_ROWS: dir, TASKS_OUT: out});
  ok(r.status !== 0 && !fs.existsSync(out) && says.test(r.stdout + r.stderr), 'the build refuses ' + name, r.stdout + r.stderr);
}

(async () => {
  const browser = await chromium.launch();
  const errors = [];
  const open = async (q, vp) => {
    const ctx = await browser.newContext({viewport: vp || {width: 1440, height: 900}});
    const p = await ctx.newPage(); p.on('pageerror', e => errors.push(e.message)); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto('file://' + PAGE + '?fresh=1&now=2026-12-08T00:00:00Z' + (q || '')); await p.waitForSelector('#main .vhead'); return p;
  };

  // ---- 1. the page's fold is tasks.py's fold
  const pyFold = JSON.parse(py(['fold', '--json']).stdout);
  let p = await open();
  const jsFold = await p.evaluate(() => { const f = TASKS.fold(TASKS.rows()); return {items: f.items, held: f.held}; });
  const keys = ['status', 'owner', 'needs', 'answer', 'title', 'area', 'guild', 'link', 'after', 'step', 'stepdone', 'result', 'closed', 'poster', 'touched'];
  const ids = Object.keys(pyFold.items);
  ok(ids.length === Object.keys(jsFold.items).length && ids.length > 70, 'both folds see the same items', [ids.length, Object.keys(jsFold.items).length]);
  const diff = ids.flatMap(id => keys.filter(k => JSON.stringify(pyFold.items[id][k] ?? null) !== JSON.stringify(jsFold.items[id] && jsFold.items[id][k] !== undefined ? jsFold.items[id][k] : null)).map(k => id + '.' + k));
  ok(diff.length === 0, 'every item folds the same in Python and in the page', diff.slice(0, 8));
  // a log with held rows of every kind folds the same too
  const tricky = [
    ['2026-12-08T01:00:00Z', 'will', 'x1', 'title', 'Tricky'], ['2026-12-08T01:00:00Z', 'will', 'x1', 'area', 'team'], ['2026-12-08T01:00:00Z', 'will', 'x1', 'status', 'done'],
    ['2026-12-08T01:00:01Z', 'will', 'x1', 'status', 'open'], ['2026-12-08T01:00:02Z', 'codex', 'x1', 'status', 'claimed'], ['2026-12-08T01:00:03Z', 'claude', 'x1', 'status', 'running'],
    ['2026-12-08T01:00:04Z', 'codex', 'x1', 'status', 'done'], ['2026-12-08T01:00:05Z', 'codex', 'x1', 'status', 'running'], ['2026-12-08T01:00:06Z', 'codex', 'x1', 'result', 'it works'],
    ['2026-12-08T01:00:07Z', 'codex', 'x1', 'status', 'done'], ['2026-12-08T01:00:08Z', 'codex', 'x1', 'status', 'checked'], ['2026-12-08T01:00:09Z', 'claude', 'x1', 'owner', 'claude'],
    ['2026-12-08T01:00:10Z', 'will', 'x1', 'answer', 'Yes'], ['2026-12-08T01:00:11Z', 'claude', 'x1', 'needs', 'will'], ['2026-12-08T01:00:12Z', 'claude', 'x1', 'answer', 'Yes'],
    ['2026-12-08T01:00:13Z', 'antigravity', 'x1', 'status', 'checked'], ['2026-12-08T01:00:14Z', 'antigravity', 'x1', 'status', 'dropped'], ['2026-12-08T01:00:15Z', 'will', 'x1', 'note', 'enough'],
    ['2026-12-08T01:00:16Z', 'will', 'x1', 'status', 'dropped'], ['2026-12-08T01:00:17Z', 'will', 'x1', 'step', 'a'], ['2026-12-08T01:00:18Z', 'will', 'x1', 'stepdone', 'a'], ['2026-12-08T01:00:19Z', 'will', 'x1', 'stepdone', '-a'],
    ['2026-12-08T01:00:20Z', 'will', 'x2', 'title', 'Released'], ['2026-12-08T01:00:20Z', 'will', 'x2', 'area', 'team'], ['2026-12-08T01:00:20Z', 'will', 'x2', 'status', 'open'],
    ['2026-12-08T01:00:21Z', 'claude', 'x2', 'status', 'claimed'], ['2026-12-08T01:00:22Z', 'claude', 'x2', 'status', 'open'], ['2026-12-08T01:00:23Z', 'codex', 'x2', 'status', 'claimed'], ['2026-12-08T01:00:24Z', 'codex', 'x2', 'status', 'running'],
  ];
  const dir = tmpRows('log', s => s + tricky.map(r => r.join(',')).join('\n') + '\n');
  const pyT = JSON.parse(py(['fold', '--json'], {TASKS_ROWS: dir}).stdout);
  const jsT = await p.evaluate(rows => { const f = TASKS.fold(TASKS.rows().concat(rows.map(r => ({at: r[0], by: r[1], item: r[2], attr: r[3], value: r[4]})))); return {x1: f.items.x1, x2: f.items.x2, held: f.held}; }, tricky);
  ok(JSON.stringify(pyT.held.map(h => h.why)) === JSON.stringify(jsT.held.map(h => h.why)) && pyT.held.length >= 8, 'held rows and their reasons match on a tricky log', [pyT.held.map(h => h.why), jsT.held.map(h => h.why)]);
  ok(keys.every(k => JSON.stringify(pyT.items.x1[k] ?? null) === JSON.stringify(jsT.x1[k] ?? null)) && jsT.x1.status === 'dropped' && jsT.x1.stepdone.length === 0, 'the tricky item ends the same in both', jsT.x1);
  ok(keys.every(k => JSON.stringify(pyT.items.x2[k] ?? null) === JSON.stringify(jsT.x2[k] ?? null)) && jsT.x2.owner === 'codex' && jsT.x2.status === 'running', 'a released claim passes to the next claimant in both folds', [pyT.items.x2.owner, jsT.x2.owner]);

  // ---- 2. Needs you: the real asks, answered with one row
  const n0 = await p.$$eval('.ask', a => a.length);
  ok(n0 === 6, 'Needs you shows the six asks waiting on Will', n0);
  ok(await p.textContent('#tab-inbox .badge') === '6', 'the tab badge counts them');
  await p.click('.ask[data-id="rogers"] [data-answer="Merge"]');
  await p.waitForFunction(() => !document.querySelector('.ask[data-id="rogers"]'));
  const ans = await p.evaluate(() => ({rows: TASKS.rows().slice(-1)[0], it: TASKS.items.rogers}));
  ok(ans.rows.attr === 'answer' && ans.rows.value === 'Merge' && ans.rows.by === 'will' && ans.it.needs === '' && ans.it.answer === 'Merge', 'answering writes one answer row by Will and clears the ask', ans);
  ok(await p.textContent('#tab-inbox .badge') === '5', 'the badge counts down');
  // keyboard: focus an ask and press Enter for its first option
  await p.focus('.ask[data-id="library"]'); await p.keyboard.press('Enter');
  await p.waitForFunction(() => TASKS.items.library.answer === 'Merge');
  ok(true, 'Enter on a focused ask picks its first option');
  // acting as someone else: the ask is not theirs
  await p.selectOption('#actor', 'claude');
  ok(await p.$$eval('.ask', a => a.length) === 0 && /Inbox zero/.test(await p.textContent('main')), 'acting as Claude, Will\'s asks are not in the inbox');
  const notMine = await p.evaluate(() => { TASKS.state.you = 'claude'; return TASKS.commit([{at: '2026-12-08T00:00:00Z', by: 'claude', item: 'readme', attr: 'answer', value: 'Replace'}]); });
  ok(notMine === false && /only will can answer/.test(await p.textContent('#captions')), 'an answer by the wrong person is held with its reason');
  await p.selectOption('#actor', 'will');

  // ---- 3. the gate, in the drawer and on the board
  await p.click('#tab-board');
  const lanes = await p.$$eval('.lane', ls => ls.map(l => l.dataset.lane));
  ok(lanes.join() === 'open,claimed,running,blocked,done,checked,dropped', 'the board draws one column per lane row', lanes);
  // Will may not finish Claude's work (only the owner can)
  await p.click('.board .card[data-id="tasks"]');
  ok(await p.getAttribute('#drawer [data-move="done"]', 'aria-disabled') === 'true', 'the drawer shows an owner-only move as unavailable, with the reason', await p.getAttribute('#drawer [data-move="done"]', 'title'));
  ok(/only the owner finishes it/.test(await p.getAttribute('#drawer [data-move="done"]', 'title')), 'the reason is the who rule, not the needs rule');
  await p.click('#drawer [data-move="done"]', {force: true});
  ok(/Held: only the owner finishes it/.test(await p.textContent('#captions')), 'pressing it anyway is held with that reason');
  await p.keyboard.press('Escape');
  // drag: as Claude, drag its own item to Blocked; the needed "waits on" is asked for, then the move lands
  await p.selectOption('#actor', 'claude');
  const src = await p.$('.board .card[data-id="tasks"]'), b = await src.boundingBox(), dst = await (await p.$('.lane[data-lane="blocked"]')).boundingBox();
  await p.mouse.move(b.x + 40, b.y + 20); await p.mouse.down(); await p.mouse.move(b.x + 80, b.y + 40, {steps: 4});
  await p.mouse.move(dst.x + 60, dst.y + 60, {steps: 8});
  const pre = await p.evaluate(() => ({ok: [...document.querySelectorAll('.lane.ok')].map(l => l.dataset.lane), no: [...document.querySelectorAll('.lane.no')].map(l => [l.dataset.lane, l.querySelector('.why').textContent]), slot: !!document.querySelector('.lane[data-lane="blocked"] .ghost-slot')}));
  ok(pre.ok.includes('blocked') && pre.ok.includes('done') && pre.slot, 'while dragging, the lanes the gate allows glow and a ghost slot waits', pre);
  ok(pre.no.some(([l, w]) => l === 'claimed' && /no road/.test(w)) && pre.no.some(([l, w]) => l === 'dropped' && /poster or our human/.test(w)), 'and the lanes it refuses say why before you drop', pre.no);
  await p.mouse.up();
  await p.waitForSelector('#pin');
  await p.fill('#pin', 'Waiting for Will to look'); await p.keyboard.press('Enter');
  await p.waitForFunction(() => TASKS.items.tasks.status === 'blocked');
  const last2 = await p.evaluate(() => TASKS.rows().slice(-2).map(r => r.attr + '=' + r.value + ':' + r.by));
  ok(last2[0] === 'blocked_on=Waiting for Will to look:claude' && last2[1] === 'status=blocked:claude', 'the drop wrote the needed row, then the move', last2);
  // a drop onto a refused lane springs back, held
  const src2 = await p.$('.board .card[data-id="tasks"]'), b2 = await src2.boundingBox(), dst2 = await (await p.$('.lane[data-lane="checked"]')).boundingBox();
  await p.mouse.move(b2.x + 40, b2.y + 20); await p.mouse.down(); await p.mouse.move(dst2.x + 60, dst2.y + 60, {steps: 10}); await p.mouse.up();
  await p.waitForTimeout(100);
  ok(await p.evaluate(() => TASKS.items.tasks.status) === 'blocked' && /Held: /.test(await p.textContent('#captions')), 'a drop the gate refuses is held, and the card stays');

  // ---- 4. undo pops your own last batch (both rows of that move)
  const before = await p.evaluate(() => TASKS.rows().length);
  await p.keyboard.press('Control+z');
  ok(await p.evaluate(() => TASKS.rows().length) === before - 2 && await p.evaluate(() => TASKS.items.tasks.status) === 'running', 'undo takes back the whole move');

  // ---- 5. the radial menu (s), keyboard only
  await p.selectOption('#actor', 'will');
  await p.click('#tab-list'); await p.focus('.row[data-id="purgego"]'); await p.keyboard.press('s');
  await p.waitForSelector('.radial button');
  const radial = await p.$$eval('.radial [data-to]', bs => bs.map(b => [b.dataset.to, b.getAttribute('aria-disabled')]));
  ok(radial.length === 6 && radial.find(r => r[0] === 'claimed')[1] === null && radial.find(r => r[0] === 'checked')[1] === 'true', 'the radial offers every other lane, the gate\'s refusals greyed', radial);
  const focused = await p.evaluate(() => document.activeElement.dataset.to);
  await p.keyboard.press('ArrowRight'); const next = await p.evaluate(() => document.activeElement.dataset.to);
  ok(focused !== next, 'arrow keys walk round the ring');
  await p.keyboard.press('Escape'); ok(!(await p.$('.radial')), 'Escape closes it');
  await p.click('.row[data-id="purgego"]', {button: 'right'}); await p.click('.radial [data-to="claimed"]');
  await p.waitForFunction(() => TASKS.items.purgego.status === 'claimed');
  ok(await p.evaluate(() => TASKS.items.purgego.owner) === 'will', 'right-click, Claimed: Will now owns it');

  // ---- 6. palette and quick add
  await p.keyboard.press('Control+k'); await p.waitForSelector('#pq');
  await p.keyboard.type('groovy credit'); const top = await p.textContent('#pl li[aria-selected=true]');
  ok(/credited artists/.test(top), 'the palette finds an item by fuzzy words', top);
  await p.keyboard.press('Enter'); await p.waitForSelector('#drawer h2');
  ok(/credited artists/.test(await p.textContent('#drawer h2')), 'Enter opens it');
  await p.keyboard.press('Escape'); await p.keyboard.press('c'); await p.waitForSelector('#nq');
  await p.keyboard.type('Try Tasks on BEAST #team @beast after:tasks');
  const toks = await p.textContent('#ntok');
  ok(/Team and how we work/.test(toks) && /asks BEAST-Claude/.test(toks) && /after Build a far better/.test(toks), 'quick add shows its tokens as you type', toks);
  await p.keyboard.press('Enter');
  const made = await p.evaluate(() => TASKS.items['try-tasks-on-beast']);
  ok(made && made.title === 'Try Tasks on BEAST' && made.area === 'team' && made.needs === 'beast-claude' && made.after[0] === 'tasks' && made.status === 'open', 'and writes the item, its ask and its dependency as rows', made);

  // ---- 7. steps tick, pin to tracker
  await p.evaluate(() => {}); await p.click('#tab-list'); await p.click('.row[data-id="tasks"]');
  await p.check('#drawer [data-step="Tasks as rows"]');
  ok(await p.evaluate(() => TASKS.items.tasks.stepdone.includes('Tasks as rows')), 'ticking a step writes stepdone');
  await p.click('[data-pin]'); ok(await p.isVisible('#tracker') && /Tasks as rows/.test(await p.textContent('#tracker')), 'the pinned item shows in the tracker with its steps');

  // ---- 8. export and import: the page's rows go back in through tasks.py's gate
  const csv = await p.evaluate(() => TASKS.exportCsv());
  const ed = tmpRows(); fs.writeFileSync(path.join(ed, 'changes.csv'), csv);
  const im = py(['import', path.join(ed, 'changes.csv')], {TASKS_ROWS: ed});
  ok(im.status === 0 && /appended \d+ row/.test(im.stdout), 'tasks.py imports what the page exported', im.stdout + im.stderr);
  const after = JSON.parse(py(['fold', '--json'], {TASKS_ROWS: ed}).stdout);
  ok(after.items['try-tasks-on-beast'] && after.items.rogers.answer === 'Merge' && after.items.purgego.owner === 'will' && after.held.length === 0, 'and folds to the same state there', after.held);
  const bad = path.join(ed, 'bad.csv'); fs.writeFileSync(bad, 'at,by,item,attr,value\n2026-12-08T02:00:00Z,will,tasks,status,done\n');
  const imBad = py(['import', bad], {TASKS_ROWS: ed});
  ok(imBad.status !== 0 && /held/.test(imBad.stderr), 'and holds an imported row the gate refuses', imBad.stderr);
  // the CLI's own moves go through the same gate
  const mv = py(['move', 'clips', 'checked', '--by', 'claude'], {TASKS_ROWS: ed});
  ok(mv.status !== 0 && /can't check their own/.test(mv.stderr), 'tasks.py move refuses what the page refuses', mv.stderr);

  // ---- 9. sound: off and silent until turned on, remembered, every sound captioned
  p = await open();
  ok(await p.evaluate(() => TASKS.sounds.every(s => !s.sounded)) && await p.getAttribute('#soundBtn', 'aria-pressed') === 'false', 'sound starts off and nothing sounds');
  await p.click('#soundBtn');
  ok(await p.evaluate(() => localStorage.getItem('derpy-sound')) === 'on' && await p.evaluate(() => TASKS.sounds.slice(-1)[0].sounded) === true, 'M or ♪ turns it on, remembered under Studio\'s own key');
  await p.reload(); await p.waitForSelector('#main .vhead');
  ok(await p.getAttribute('#soundBtn', 'aria-pressed') === 'true', 'and it stays on after a reload');
  await p.click('#soundBtn');
  ok(await p.evaluate(() => TASKS.sounds.every(s => !!s.caption)), 'every sound has a caption');

  // ---- 10. less motion: nothing animates
  p = await open('&motion=less&view=board');
  const anim = await p.evaluate(() => [...document.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e); return (s.animationName !== 'none' && parseFloat(s.animationDuration) > 0) || parseFloat(s.transitionDuration) > 0; }).length);
  ok(anim === 0, 'with less motion, nothing animates or transitions', anim);

  // ---- 11. contrast, light and dark (text against the nearest solid background)
  for (const theme of ['light', 'dark']) for (const view of ['inbox', 'board', 'list']){
    p = await open('&theme=' + theme + '&view=' + view + '&open=adapt');
    const low = await p.evaluate(() => {
      const rgb = s => (s.match(/[\d.]+/g) || []).map(Number), lum = c => { const a = c.slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]; };
      const bg = el => { for (let e = el; e; e = e.parentElement){ const c = rgb(getComputedStyle(e).backgroundColor); if (c.length >= 3 && (c.length < 4 || c[3] > .9)) return c; } return [255, 255, 255]; };
      const out = [];
      document.querySelectorAll('main *, #drawer *, header *, aside *').forEach(e => { if (!e.childNodes.length || ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return; const s = getComputedStyle(e); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity < .6 || e.closest('[aria-disabled=true],.lane.no,.closedlane,.done')) return;
        const f = rgb(s.color), b = bg(e), L1 = lum(f), L2 = lum(b), r = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05); const big = parseFloat(s.fontSize) >= 18.66 || (parseFloat(s.fontSize) >= 14 && +s.fontWeight >= 700);
        if (r < (big ? 3 : 4.5)) out.push([e.textContent.trim().slice(0, 30), r.toFixed(2)]); });
      return out;
    });
    ok(low.length === 0, `text passes contrast (${theme}, ${view})`, low.slice(0, 6));
  }

  // ---- 12. a phone: no sideways scroll, the work still there
  for (const view of ['inbox', 'board', 'list', 'timeline']){
    p = await open('&view=' + view, {width: 400, height: 800});
    const sw = await p.evaluate(() => document.documentElement.scrollWidth);
    ok(sw <= 400, 'a 400 px phone gets no sideways scroll (' + view + ')', sw);
  }
  ok(errors.length === 0, 'no page errors', errors.slice(0, 5));
  await browser.close();
  console.log(`tasks page: ${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.log('FAIL crashed', e); process.exit(1); });
