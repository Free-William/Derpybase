// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for adapt/adapt.js: Build's workspace as rows.
//  - as shipped (the "Everything out" workspace) nothing is folded, nothing is copied and no home has moved;
//  - the Focus workspace folds only what the parity floor allows, the chart rises, and every folded tool still runs in
//    two actions from the Tools bar with a real effect;
//  - the rule engine reads the task (a date on by, a ratio on Show, held chains) and puts copies on the one strip, at
//    most three at a time, each with a reason and its signals; a copy works; a copy leaves when its reason does;
//  - the gates refuse their known-bad proposals (floor, reach, yours, steady, room, reason) and keep them as rows;
//  - dismiss, keep, undo and reset; a dismissed copy does not come back; undo puts the placement rows back as they were;
//  - presentations switch in one press and are remembered; the workspace is remembered across a reload;
//  - keyboard (Ctrl+., Esc, Delete), the live region, reduced motion, and "Ask first" and "Off";
//  - a kit's panel mounts through ADAPT.addPanel.
// Run: node adapt/test_adapt.js [path/to/studio.html]     (CHROME=/path/to/chrome to choose the browser)
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE);
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); if (process.env.ADAPT_FAILFAST) process.exit(1); } };

(async () => {
  const b = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME, args: ['--no-sandbox']} : {});
  const errs = [];
  const fresh = async (query, opts) => {
    const ctx = (opts && opts.ctx) || await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, opts && opts.ctxOpts)), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message + ' @ ' + String(e.stack).split('\n').slice(1, 4).join(' | ').replace(/file:\S+studio\.html/g, ''))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL + (query || '') + '#build'); await p.waitForFunction(() => window.DOCK && window.ADAPT);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); });
    await p.waitForTimeout(150);
    return {ctx, p};
  };
  const vis = (p, s) => p.evaluate(s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }, s);
  const chartTop = p => p.evaluate(() => Math.round(document.querySelector('#vizbox .vchart').getBoundingClientRect().top));
  const atRest = p => p.evaluate(() => [...document.querySelectorAll('header button,header select,header a,.pane.left .treehead button,.pane.left .treehead select,.pane.left .treehead input,.pane.left .treehead summary,#buildpane .bar button,#buildpane .bar select,#buildpane .bar input,#keyset button,#vizbox .vctl button,#vizbox .vctl select,#vizbox .vctl summary')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }).length);
  const think = async p => { const r = await p.evaluate(() => { const r = ADAPT.think(); return r && {ok: r.ok, proposal: r.proposal}; }); await p.waitForTimeout(60); return r; };

  // ---- 1. as shipped: nothing folded, nothing copied, the homes where they were
  let {ctx, p} = await fresh();
  const T = await p.evaluate(() => ADAPT.ROWS.tools.filter(t => !t.tab).map(t => t.tool));
  check('32 tools are rows', T.length >= 30, T.length);
  check('classic is the workspace a new browser gets', await p.evaluate(() => ADAPT.S.ws) === 'classic');
  check('classic folds nothing', await p.evaluate(() => document.getElementById('adfold').textContent) === '');
  check('classic: every tool that has a home control shows it', await p.evaluate(() => ADAPT.ROWS.tools.filter(t => { const e = document.querySelector(t.selector); return e && !e.closest('details:not([open]) > :not(summary)') && !(e.getBoundingClientRect().width > 0); }).map(t => t.tool)).then(a => a.length === 0 || a));
  const top0 = await chartTop(p), rest0 = await atRest(p);
  await think(p); await think(p);
  check('classic: the engine copies nothing, because every home is showing', (await p.evaluate(() => ADAPT.onStrip())).length === 0);
  check('classic: no strip in the page', !(await vis(p, '#adstrip')));
  check('classic: the chart is where it was', await chartTop(p) === top0, [top0, await chartTop(p)]);
  check('the Tools tab is there, and is a button with a name', await p.evaluate(() => { const t = document.getElementById('adtab'); return t.tagName === 'BUTTON' && /Tools/.test(t.getAttribute('aria-label')) && t.getBoundingClientRect().width >= 24 && t.getBoundingClientRect().height >= 44; }));
  check('the Tools tab is only on the tabs that have a workspace (tabs.csv)', await p.evaluate(() => { switchTab('map'); const h = getComputedStyle(document.getElementById('adtab')).display === 'none'; switchTab('build'); return h && getComputedStyle(document.getElementById('adtab')).display !== 'none'; }));

  // ---- 2. the gates and their known-bad proposals (still in classic, so nothing else moves)
  const G = (pr, who) => p.evaluate(([pr, who]) => { const r = ADAPT.propose(pr, who); return {ok: r.ok, gate: r.gate, why: r.why}; }, [pr, who || 'outside']);
  const sig0 = await p.evaluate(() => ADAPT.sig());
  let r = await G({changes: [{op: 'fold', tool: 'labels'}], reason: 'tidy', signals: ['always']}, 'you');
  check('floor: Data labels cannot fold (Tableau has it at one action)', !r.ok && r.gate === 'floor' && /F07/.test(r.why), r);
  r = await G({changes: [{op: 'fold', tool: 'refavg'}], reason: 'tidy', signals: ['always']}, 'you');
  check('floor: a reference line cannot fold', !r.ok && r.gate === 'floor', r);
  r = await G({changes: [{op: 'fold', tool: 'calc'}], reason: 'tidy', signals: ['always']});
  check('steady: nobody but you moves a home', !r.ok && r.gate === 'steady', r);
  r = await G({changes: [{op: 'add', tool: 'nosuch'}], reason: 'x', signals: ['always']});
  check('reach: an unknown tool is refused', !r.ok && r.gate === 'reach', r);
  r = await G({changes: [{op: 'explode', tool: 'calc'}], reason: 'x', signals: ['always']});
  check('reach: an unknown change is refused', !r.ok && r.gate === 'reach', r);
  r = await G({changes: [], reason: 'x', signals: ['always']});
  check('reach: an empty proposal is refused', !r.ok && r.gate === 'reach', r);
  r = await G({changes: [{op: 'add', tool: 'calc'}, {op: 'add', tool: 'table'}, {op: 'add', tool: 'topn'}, {op: 'add', tool: 'replay'}], reason: 'x', signals: ['always']});
  check('steady: four changes at once are refused', !r.ok && r.gate === 'steady', r);
  r = await G({changes: [{op: 'add', tool: 'calc'}], signals: ['time']});
  check('reason: no reason is refused', !r.ok && r.gate === 'reason', r);
  r = await G({changes: [{op: 'add', tool: 'calc'}], reason: 'because'});
  check('reason: no signal is refused', !r.ok && r.gate === 'reason', r);
  check('refused proposals changed nothing', await p.evaluate(() => ADAPT.sig()) === sig0);
  check('refused proposals are kept as rows, with their gate', await p.evaluate(() => ADAPT.S.proposals.filter(x => x.status === 'refused' && x.gate && x.why).length) >= 9);
  check('every focus fold passes the floor', await p.evaluate(() => ADAPT.ROWS.placements.filter(x => x.workspace === 'focus').every(x => ADAPT.floorOf(x.tool) >= 2)));
  check('a workspace that folds a floor-1 tool is refused whole, and kept as a refused row', await p.evaluate(() => { ADAPT.kit({kit: 'badkit', workspaces: [{workspace: 'bad', title: 'Bad', about: 'Folds Sort, which the floor does not allow'}], placements: [{workspace: 'bad', tool: 'sort', place: 'toolsbar', order: '1'}]}); const ok = ADAPT.workspace('bad'); return ok === false && ADAPT.S.ws === 'classic' && ADAPT.S.proposals.some(x => x.who === 'workspace' && x.gate === 'floor' && /F03/.test(x.why)); }));
  await ctx.close();

  // ---- 3. Focus: what folds, what it gives back, and every folded tool still two actions away
  ({ctx, p} = await fresh());
  await p.click('#adtab'); await p.waitForTimeout(80);
  check('one press opens the Tools bar, focus in its search', await vis(p, '#adbar') && await p.evaluate(() => document.activeElement.id === 'adq'));
  check('the bar lists every tool with what it is for', await p.evaluate(() => document.querySelectorAll('#adbar .adrow[data-adrow] .adabout').length) >= T.length);
  check('the bar pops over the page without moving it', await chartTop(p) === top0 && await p.evaluate(() => document.querySelector('.app').getBoundingClientRect().right >= innerWidth - 1));
  await p.click('#adbar [data-adws="focus"]'); await p.waitForTimeout(250);
  const folded = await p.evaluate(() => ADAPT.ROWS.tools.filter(t => ADAPT.folded(t.tool)).map(t => t.tool));
  check('Focus folds 14 tools', folded.length === 14, folded);
  check('Focus: folded homes are not showing', await p.evaluate(f => f.filter(t => { const e = document.querySelector(ADAPT.TOOLS[t].selector); return e && e.getBoundingClientRect().width > 0; }), folded).then(a => a.length === 0 || a));
  check('Focus: floor-1 tools and the ones the probe measures at home keep their homes', await p.evaluate(() => ['undo', 'labels', 'tooltip', 'swap', 'full', 'refavg', 'layout', 'table', 'exportcsv'].filter(t => { const e = document.querySelector(ADAPT.TOOLS[t].selector); return !e || !(e.getBoundingClientRect().width > 0); })).then(a => a.length === 0 || a));
  await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  check('Esc closes the bar and gives focus back to the tab', !(await vis(p, '#adbar')) && await p.evaluate(() => document.activeElement.id === 'adtab'));
  const top1 = await chartTop(p), rest1 = await atRest(p);
  check('Focus: the chart starts higher', top1 <= top0 - 30, [top0, top1]);
  check('Focus: at least 15 fewer controls at rest', rest1 <= rest0 - 15, [rest0, rest1]);
  check('a tool at home still runs from the bar (Data table)', await p.evaluate(() => { ADAPT.run('table', 'bar'); const on = state.vzTable === true; ADAPT.run('table', 'bar'); return on && state.vzTable === false; }));
  console.log(`   measured at 1440x900: chart top ${top0} -> ${top1} px, controls at rest ${rest0} -> ${rest1}`);
  // two actions: open the bar, press the tool. With an effect on the page.
  await p.keyboard.press('Control+.'); await p.waitForTimeout(80);
  check('Ctrl+. opens the bar', await vis(p, '#adbar'));
  await p.selectOption('#adbar [data-adrow="calc"] select', 'running'); await p.waitForTimeout(120);
  check('Calculation runs from the bar in two actions', await p.evaluate(() => state.vz.calc) === 'running');
  check('the bar shows the state of the home', await p.evaluate(() => document.querySelector('#adbar [data-adrow="calc"] select').value) === 'running');
  await p.selectOption('#adbar [data-adrow="calc"] select', ''); await p.waitForTimeout(80);
  await p.click('#adbar [data-adrow="wiring"] [data-adtool]'); await p.waitForTimeout(80);
  const w1 = await p.evaluate(() => state.wiring); await p.click('#adbar [data-adrow="wiring"] [data-adtool]'); await p.waitForTimeout(80);
  check('Wiring lines toggles from the bar', w1 !== await p.evaluate(() => state.wiring));
  await p.evaluate(() => { ADAPT.S.uses = {}; });
  await p.click('#adbar [data-adrow="viewopts"] [data-adtool]'); await p.waitForTimeout(100);
  check('List view options shows its own panel at its home while you use it', await vis(p, '#viewopts') && await p.evaluate(() => document.getElementById('viewopts').open));
  await p.click('#adbar [data-adrow="viewopts"] [data-adtool]'); await p.waitForTimeout(80);
  check('and folds again', !(await vis(p, '#viewopts')));
  await p.click('#adbar [data-adrow="keyset"] [data-adtool]'); await p.waitForTimeout(120);
  check('a folded row with something in it shows itself (key set)', await p.evaluate(() => state.keyset.length === 1) && await vis(p, '#keyset'));
  await p.evaluate(() => { state.keyset = []; renderBuild(); });
  check('tools never tried are marked, tried ones are not', await p.evaluate(() => document.querySelector('#adbar [data-adrow="replay"]').classList.contains('adnew') && !document.querySelector('#adbar [data-adrow="wiring"]').classList.contains('adnew')));
  await p.fill('#adq', 'download'); await p.waitForTimeout(80);
  check('search narrows the bar by what a tool is for', await p.evaluate(() => [...document.querySelectorAll('#adbar .adrow[data-adrow]')].map(e => e.dataset.adrow).sort().join()) === 'exportcsv,exportpng,exportsvg');
  check('search keeps focus while you type', await p.evaluate(() => document.activeElement.id === 'adq'));
  await p.fill('#adq', ''); await p.keyboard.press('Escape'); await p.waitForTimeout(60);

  // ---- 4. the engine: reads the task, proposes copies, three at a time, each with a reason
  await p.evaluate(() => { ADAPT.S.uses = {}; });
  const before = await p.evaluate(() => ADAPT.sig());
  r = await think(p);
  let strip = await p.evaluate(() => ADAPT.onStrip());
  check('a date on by brings Calculation and Compare cutoffs', r && r.ok && strip.join() === 'calc,compare', strip);
  check('the strip is in the view bar, marked and named', await p.evaluate(() => { const s = document.getElementById('adstrip'); return !!s && !!s.closest('#vizbox .vctl') && s.getAttribute('role') === 'toolbar' && /For this task/.test(s.textContent); }));
  check('the change is announced once, with its reason', await p.evaluate(() => /added Calculation, Compare cutoffs\. A date is on by/.test(ADAPT.S.said)), await p.evaluate(() => ADAPT.S.said));
  await p.waitForTimeout(60);
  check('the live region is polite and holds the announcement', await p.evaluate(() => { const l = document.getElementById('adlive'); return l.getAttribute('aria-live') === 'polite' && /A date is on by/.test(l.textContent); }));
  check('a new copy arrives with a pulse', await p.evaluate(() => document.querySelectorAll('#adstrip .adcopy.arrive').length) === 2);
  check('a line shows where it came from', await p.evaluate(() => !!document.querySelector('#adline path')));
  await think(p); await think(p); await think(p);
  strip = await p.evaluate(() => ADAPT.onStrip());
  check('a ratio brings the wiring lines, held chains bring sources', strip.join() === 'calc,compare,wiring,sources', strip);
  check('each change is in the ledger with its rule and signals', await p.evaluate(() => ADAPT.S.ledger.filter(l => l.status === 'applied' && l.changes.length).every(l => l.rule && l.reason && l.signals.length)) && await p.evaluate(() => ADAPT.S.ledger.filter(l => l.status === 'applied' && l.changes.length).length) === 3);
  check('the engine never proposes more than three changes', await p.evaluate(() => ADAPT.S.proposals.filter(x => x.who === 'rule').every(x => x.changes.length <= 3)));
  check('a copy has its reason on it', await p.evaluate(() => /A date is on by/.test(document.querySelector('#adstrip [data-adcopy="calc"]').title)));
  check('homes did not move: the folded set is the same', await p.evaluate(() => ADAPT.ROWS.tools.filter(t => ADAPT.folded(t.tool)).length) === 14);
  // a copy works, and a use from the strip is counted as such
  await p.selectOption('#adstrip [data-adcopy="calc"] select', 'pop'); await p.waitForTimeout(150);
  check('the copy of Calculation changes the chart', await p.evaluate(() => state.vz.calc) === 'pop');
  check('the copy shows the state of its home', await p.evaluate(() => document.querySelector('#adstrip [data-adcopy="calc"] select').value) === 'pop');
  check('the use is counted from the strip', await p.evaluate(() => (ADAPT.S.uses.calc || {}).strip) === 1);
  await p.selectOption('#adstrip [data-adcopy="calc"] select', ''); await p.waitForTimeout(80);
  await p.click('#adstrip [data-adcopy="wiring"] .adtool'); await p.waitForTimeout(120);
  check('the copy of Wiring lines works and shows the state of its home', await p.evaluate(() => String(state.wiring) === document.querySelector('#adstrip [data-adcopy="wiring"] .adtool').getAttribute('aria-pressed') && document.querySelector('#wiretoggle').classList.contains('on') === state.wiring));
  await p.click('#adstrip [data-adcopy="wiring"] .adtool'); await p.waitForTimeout(80);
  check('strip targets are at least 24 px tall', await p.evaluate(() => [...document.querySelectorAll('#adstrip .adtool')].every(e => e.getBoundingClientRect().height >= 24)));

  // ---- 5. a copy leaves when its reason does; yours stay
  await p.evaluate(() => ADAPT.propose({changes: [{op: 'pin', tool: 'compare'}]}, 'you'));
  await p.evaluate(() => { state.rows = state.rows.filter(d => d !== 'month'); renderBuild(); }); await p.waitForTimeout(80);
  r = await think(p); strip = await p.evaluate(() => ADAPT.onStrip());
  check('the date comes off: Calculation leaves, Compare stays because you keep it', r && r.ok && !strip.includes('calc') && strip.includes('compare'), strip);
  check('the leaving is announced with why', await p.evaluate(() => /Took Calculation off the strip\. What called for it is gone/.test(ADAPT.S.said)), await p.evaluate(() => ADAPT.S.said));
  r = await G({changes: [{op: 'remove', tool: 'compare'}], reason: 'tidy', signals: ['always']});
  check('yours: nobody else takes a copy you keep', !r.ok && r.gate === 'yours', r);
  await think(p); strip = await p.evaluate(() => ADAPT.onStrip());
  check('a small category (<=5 values) with no date does not clutter the strip with Top N', !strip.includes('topn'), strip);
  await p.evaluate(() => { state.rows = ['plan']; renderBuild(); }); await p.waitForTimeout(80);
  await think(p); strip = await p.evaluate(() => ADAPT.onStrip());
  check('a long category (6+ values) with no date brings Top N', strip.includes('topn'), strip);
  r = await G({changes: [{op: 'add', tool: 'replay'}, {op: 'add', tool: 'synth'}, {op: 'add', tool: 'legend'}], reason: 'more', signals: ['always']});
  check('room: the strip holds five', !r.ok && r.gate === 'room', [r, strip]);

  // ---- 6. dismiss, undo, reset
  await p.hover('#adstrip [data-adcopy="topn"]'); await p.click('#adstrip [data-addismiss="topn"]'); await p.waitForTimeout(80);
  check('× takes a copy off', !(await p.evaluate(() => ADAPT.onStrip())).includes('topn'));
  await think(p); await think(p);
  check('a copy you sent away does not come back', !(await p.evaluate(() => ADAPT.onStrip())).includes('topn'));
  r = await G({changes: [{op: 'add', tool: 'topn'}], reason: 'again', signals: ['category']});
  check('yours: an outside proposer cannot bring it back either', !r.ok && r.gate === 'yours', r);
  await p.click('#adstrip [data-adwhy]'); await p.waitForTimeout(100);
  check('"why?" opens the ledger', await vis(p, '#adledger') && await p.evaluate(() => document.getElementById('adledger').open));
  check('the ledger shows each signal with its value and where it came from', await p.evaluate(() => /signals: .*=.*\(/.test(document.getElementById('adledger').textContent)));
  check('the ledger shows refused proposals with the gate', await p.evaluate(() => /Refused: .*yours gate|Refused: .*room gate/.test(document.getElementById('adledger').textContent.replace(/\s+/g, ' '))));
  const sigA = await p.evaluate(() => ADAPT.sig());
  const lid = await p.evaluate(() => { const r = ADAPT.propose({changes: [{op: 'add', tool: 'replay'}], reason: 'try it', signals: ['always']}, 'outside'); return r.ok && r.proposal; });
  check('an outside proposer that passes the gates is applied', !!lid && (await p.evaluate(() => ADAPT.onStrip())).includes('replay'));
  await p.click(`#adbar [data-adundo="${lid}"]`); await p.waitForTimeout(80);
  check('undo takes it off again', !(await p.evaluate(() => ADAPT.onStrip())).includes('replay'));
  check('after undo the placements are as they were, plus your "no" to that copy', await p.evaluate(() => ADAPT.sig()) === (sigA + ' take:replay:strip:you').split(' ').sort().join(' '), [sigA, await p.evaluate(() => ADAPT.sig())]);
  await p.evaluate(() => { document.getElementById('adrows').open = true; });
  check('the rows behind it are on the page: signals, placements, proposals, rules', await p.evaluate(() => document.querySelectorAll('#adrows table').length) === 4);
  await p.click('#adbar [data-adreset]'); await p.waitForTimeout(250);
  check('reset: nothing folded, nothing on the strip, classic', await p.evaluate(() => ADAPT.S.ws === 'classic' && ADAPT.onStrip().length === 0 && document.getElementById('adfold').textContent === ''));
  check('reset: every home shows again', await p.evaluate(() => ['#wiretoggle', '#compare', '#sort', '#viewopts', '#legendbtn', '#keyset', '#vizbox [data-vztable]', '#vizbox .vexp'].filter(s => { const e = document.querySelector(s); return !e || !(e.getBoundingClientRect().width > 0); })).then(a => a.length === 0 || a));
  await ctx.close();

  // ---- 7. used twice from the bar; put back home; presentations; remembered across a reload
  ({ctx, p} = await fresh('?adapt=focus'));
  check('?adapt=focus opens in Focus', await p.evaluate(() => ADAPT.S.ws) === 'focus');
  await p.evaluate(() => { state.rows = []; state.vals = ['paid']; renderBuild(); }); await think(p); await think(p);
  await p.click('#adtab'); await p.waitForTimeout(80);
  await p.click('#adbar [data-adrow="synth"] [data-adtool]'); await p.click('#adbar [data-adrow="live"] [data-adtool]'); await p.click('#adbar [data-adrow="synth"] [data-adtool]'); await p.click('#adbar [data-adrow="live"] [data-adtool]'); await p.waitForTimeout(60);
  await think(p);
  check('a tool run twice from the bar gets a copy', (await p.evaluate(() => ADAPT.onStrip())).includes('synth'), await p.evaluate(() => ADAPT.onStrip()));
  await p.click('#adbar [data-adrow="legend"] [data-adhome]'); await p.waitForTimeout(150);
  check('⌂ puts a tool back at its home, as yours', await vis(p, '#legendbtn') && !(await p.evaluate(() => ADAPT.folded('legend'))));
  await p.click('#adbar [data-adrow="listsort"] [data-adadd]'); await p.waitForTimeout(80);
  check('＋ puts a copy on the strip yourself', (await p.evaluate(() => ADAPT.onStrip())).includes('listsort'));
  await p.click('#adbar .adh [data-adpres="toolbuttons"]'); await p.waitForTimeout(60);
  check('tool buttons: one press switches words to icons, and names stay for screen readers', await p.evaluate(() => { const s = document.getElementById('adstrip'), t = s.querySelector('.adtool .adt'), i = s.querySelector('.adtool .adi'); return s.dataset.adpres === 'icons' && t.getBoundingClientRect().width <= 1 && i.getBoundingClientRect().width > 0 && !!s.querySelector('.adtool').getAttribute('aria-label'); }));
  await p.click('#adbar [data-adzoom="grid"]'); await p.waitForTimeout(60);
  check('the Tools bar: one press switches the list to a grid', await p.evaluate(() => document.getElementById('adbar').dataset.pres === 'grid' && getComputedStyle(document.querySelector('#adbar .adgroup')).display === 'grid'));
  await p.click('#adbar [data-addock]'); await p.waitForTimeout(200);
  check('📌 keeps the bar open beside the page, and the page makes room', await vis(p, '#adbar') && await p.evaluate(() => document.querySelector('.main').getBoundingClientRect().right <= innerWidth - 300));
  const p2 = await ctx.newPage(); await p2.goto(URL + '#build'); await p2.waitForFunction(() => window.ADAPT); await p2.waitForTimeout(200);
  check('a reload remembers the workspace, your placements, the presentations and the docked bar', await p2.evaluate(() => ADAPT.S.ws === 'focus' && !ADAPT.folded('legend') && ADAPT.onStrip().includes('listsort') && ADAPT.S.pres.toolbuttons === 'icons' && ADAPT.S.pres.toolsbar === 'grid' && ADAPT.S.dock === true));
  check('a reload does not remember the engine\'s copies: it reads the task again', !(await p2.evaluate(() => ADAPT.onStrip())).includes('synth'));
  await ctx.close();

  // ---- 8. keyboard on the strip; reduced motion; ask first; off; the card for Focus
  ({ctx, p} = await fresh('?adapt=focus', {ctxOpts: {reducedMotion: 'reduce'}}));
  await think(p);
  check('reduced motion: no pulse and no line, a steady outline instead', await p.evaluate(() => document.querySelectorAll('#adstrip .adcopy.arrive').length === 0 && document.querySelectorAll('#adstrip .adcopy.steady').length === 2 && !document.querySelector('#adline')));
  await p.focus('#adstrip [data-adcopy="compare"] select'); await p.keyboard.press('Tab');
  check('every copy and its × are in the tab order', await p.evaluate(() => document.activeElement.dataset.addismiss) === 'compare');
  await p.keyboard.press('Delete'); await p.waitForTimeout(80);
  check('Delete on a copy takes it off, and focus stays on the strip', !(await p.evaluate(() => ADAPT.onStrip())).includes('compare') && await p.evaluate(() => !!document.activeElement.closest('#adstrip')));
  await p.evaluate(() => { ADAPT.level('ask'); state.vals = ['paid', 'mm_any', 'pmpm']; renderBuild(); });
  const s8 = await p.evaluate(() => ADAPT.onStrip()); await think(p);
  check('ask first: nothing arrives, a card asks', (await p.evaluate(() => ADAPT.onStrip())).join() === s8.join() && await vis(p, '#adcard') && await p.evaluate(() => /Add .* for this task\?/.test(document.getElementById('adcard').textContent)));
  await p.click('#adcard [data-adno]'); await think(p);
  check('"Not now" is kept as a declined row and the rule does not ask again', !(await vis(p, '#adcard')) && await p.evaluate(() => ADAPT.S.proposals.some(x => x.status === 'declined')));
  await p.evaluate(() => { ADAPT.S.cardOff = {}; }); await think(p); await p.click('#adcard [data-adyes]'); await p.waitForTimeout(80);
  check('"Add" on the card applies it', (await p.evaluate(() => ADAPT.onStrip())).length > s8.length);
  await p.evaluate(() => ADAPT.level('off')); const s9 = await p.evaluate(() => ADAPT.onStrip()); await think(p);
  r = await G({changes: [{op: 'add', tool: 'replay'}], reason: 'x', signals: ['always']});
  check('off: the engine and outside proposers change nothing', (await p.evaluate(() => ADAPT.onStrip())).join() === s9.join() && !r.ok && r.gate === 'level');
  await ctx.close();
  ({ctx, p} = await fresh());
  await p.evaluate(() => { ['undo', 'redo', 'sort', 'swap', 'labels', 'full'].forEach(t => { ADAPT.S.uses[t] = {home: 1}; }); });
  await think(p);
  check('in classic, after six uses that leave most tools untouched, a card offers Focus', await vis(p, '#adcard') && await p.evaluate(() => /Try the Focus workspace\?/.test(document.getElementById('adcard').textContent)) && await p.evaluate(() => ADAPT.S.ws) === 'classic');
  await p.click('#adcard [data-adyes]'); await p.waitForTimeout(250);
  check('accepting the card changes the homes, and only then', await p.evaluate(() => ADAPT.S.ws) === 'focus' && await p.evaluate(() => ADAPT.ROWS.tools.filter(t => ADAPT.folded(t.tool)).length) === 14);
  // nothing appears under a moving hand
  await p.evaluate(() => { ADAPT.resting.wait = 120; }); await p.mouse.move(700, 600); await p.mouse.down(); await p.evaluate(() => ADAPT.resting.soon()); await p.waitForTimeout(400);
  const held = await p.evaluate(() => ADAPT.onStrip().length); await p.mouse.up(); await p.waitForTimeout(500);
  check('nothing arrives while the pointer is down, and it does at the next rest', held === 0 && (await p.evaluate(() => ADAPT.onStrip())).length > 0, [held, await p.evaluate(() => ADAPT.onStrip())]);
  // an ask in words is a signal
  await p.evaluate(() => { ADAPT.resting.wait = 1e7; ADAPT.seed({asks: ['get this ready for my slide deck']}); }); await think(p); await think(p); await think(p);
  check('asking to present brings the replay', (await p.evaluate(() => ADAPT.onStrip())).includes('replay'), await p.evaluate(() => ADAPT.onStrip()));
  // a kit's panel
  check('a kit mounts a panel from a row', await p.evaluate(() => { let m = 0; const ok = ADAPT.addPanel({panel: 'demo', title: 'Demo panel', area: 'dock', order: 1, about: 'A panel a kit brought'}, el => { m++; el.textContent = 'hello from a kit'; }); ADAPT.showPanel('demo', true); ADAPT.showPanel('demo', false); ADAPT.showPanel('demo', true); return ok && m === 1 && /hello from a kit/.test(document.getElementById('addock').textContent) && !ADAPT.addPanel({panel: 'demo', title: 'x'}, () => {}); }));
  await ctx.close();

  // ---- 9. a kit: a module's rows turn Build into its own workspace, panel by panel, through the same gates
  ({ctx, p} = await fresh());
  const kitOk = await p.evaluate(() => {
    window.K = {beats: 0, loop: false, tempo: 120, ran: [], mounts: {}, events: []};
    document.addEventListener('adapt:change', e => K.events.push(e.detail));
    return ADAPT.kit({kit: 'demo',
      workspaces: [{workspace: 'demo', title: 'Demo kit', about: 'A kit used by the checks', main: 'stage', tuck: 1}],
      panels: [{panel: 'shelf', title: 'Shelf', area: 'left', order: 1, about: 'Things to drag', shown: 1}, {panel: 'stage', title: 'Stage', area: 'main', order: 1, about: 'The main view', shown: 1}, {panel: 'desk', title: 'Desk', area: 'dock', order: 1, about: 'Levels'}, {panel: 'wires', title: 'Wires', area: 'dock', order: 2, about: 'Where it goes'}],
      tools: [{tool: 'd_play', title: 'Play', icon: '▶', kind: 'action', about: 'Play it'}, {tool: 'd_loop', title: 'Loop', icon: '⟳', kind: 'toggle', about: 'Go round'}, {tool: 'd_tempo', title: 'Tempo', kind: 'select', about: 'How fast'}, {tool: 'd_meter', title: 'Level', kind: 'view', about: 'A tool drawn as a small chart'}],
      placements: [{workspace: 'demo', tool: 'd_play', place: 'strip'}],
      rules: [{rule: 'D-DESK', when: 'beats>=2', op: 'show', tools: 'desk', reason: 'Two beats are in, so their levels need a desk'}, {rule: 'D-LOOP', when: 'beats>=1', op: 'add', tools: 'd_loop|d_meter', reason: 'A beat is in, so looping and its level apply'}]
    }, {
      mount: {shelf: el => { K.mounts.shelf = (K.mounts.shelf || 0) + 1; el.textContent = 'shelf'; }, stage: el => { K.mounts.stage = (K.mounts.stage || 0) + 1; el.innerHTML = '<input id="kin">'; }, desk: el => { K.mounts.desk = (K.mounts.desk || 0) + 1; el.textContent = 'desk'; }, wires: el => { K.mounts.wires = (K.mounts.wires || 0) + 1; el.textContent = 'wires'; }},
      run: {d_play: () => K.ran.push('play'), d_loop: () => { K.loop = !K.loop; }, d_tempo: v => { K.tempo = +v; }},
      state: {d_loop: () => K.loop, d_tempo: () => K.tempo}, options: {d_tempo: () => [[90, '90'], [120, '120'], [140, '140']]},
      view: {d_meter: el => { el.innerHTML = '<svg width="60" height="16" role="img" aria-label="level"><rect width="' + (10 + K.beats * 10) + '" height="16"></rect></svg>'; }},
      shown: {desk: el => { K.deskW = el.getBoundingClientRect().width; K.deskShown = (K.deskShown || 0) + 1; }},
      signals: () => ({beats: K.beats})
    });
  });
  check('a kit registers after the page has loaded', kitOk === true && await p.evaluate(() => !ADAPT.kit({kit: 'demo'})));
  check('the kit changes nothing until its workspace is chosen', await p.evaluate(() => ADAPT.S.ws === 'classic' && !document.getElementById('admain') && Object.keys(K.mounts).length === 0) && Math.abs(await chartTop(p) - top0) <= 1);
  await p.evaluate(() => ADAPT.workspace('demo')); await p.waitForTimeout(250);
  check('choosing it shows its panels in place of the BI view, drawn from rows', await vis(p, '#admain [data-adkp="stage"]') && await vis(p, '#admain .adleft [data-adkp="shelf"]') && !(await vis(p, '#vizbox')) && !(await vis(p, '#buildpane .shelves')));
  check('a panel the rows do not show yet is not mounted', await p.evaluate(() => K.mounts.shelf === 1 && K.mounts.stage === 1 && !K.mounts.desk));
  check('mount gets an element with real size', await p.evaluate(() => ADAPT.place('stage').getBoundingClientRect().width > 300));
  check('the workspace row tucks the Data panel away', await p.evaluate(() => document.body.classList.contains('dtuck')));
  check('the kit\'s default copy is on the strip, and runs the kit\'s hook', (await p.evaluate(() => ADAPT.onStrip())).join() === 'd_play' && await vis(p, '#admain #adstrip'));
  await p.click('#adstrip [data-adcopy="d_play"] .adtool'); check('a kit tool runs through its hook', await p.evaluate(() => K.ran.join()) === 'play');
  await think(p); check('with no beats the engine proposes nothing', (await p.evaluate(() => ADAPT.onStrip())).join() === 'd_play' && !(await p.evaluate(() => ADAPT.shown('desk'))));
  await p.fill('#kin', 'kept');
  check('nothing is proposed while you are typing', (await p.evaluate(() => { K.beats = 1; return ADAPT.think(); })) === null);
  await p.evaluate(() => document.activeElement.blur()); r = await think(p);
  check('a kit signal brings kit tools to the strip with the kit\'s reason', r && r.ok && (await p.evaluate(() => ADAPT.onStrip())).join() === 'd_play,d_loop,d_meter' && await p.evaluate(() => /A beat is in/.test(ADAPT.S.said)));
  check('a tool can be a small visualization', await p.evaluate(() => !!document.querySelector('#adstrip [data-adview="d_meter"] svg rect')));
  await p.click('#adstrip [data-adcopy="d_loop"] .adtool'); await p.waitForTimeout(60);
  check('a kit toggle shows its state', await p.evaluate(() => K.loop === true && document.querySelector('#adstrip [data-adcopy="d_loop"] .adtool').getAttribute('aria-pressed') === 'true'));
  await p.evaluate(() => { K.beats = 2; }); r = await think(p); await p.waitForTimeout(60);
  check('a kit rule opens a panel through the gates, with its reason', r && r.ok && await p.evaluate(() => ADAPT.shown('desk')) && await vis(p, '#admain .adkdock [data-adkp="desk"]') && await p.evaluate(() => /Opened Desk\. Two beats are in/.test(ADAPT.S.said)), await p.evaluate(() => ADAPT.S.said));
  check('panels already open were moved, not drawn again, and kept what they held', await p.evaluate(() => K.mounts.stage === 1 && K.mounts.shelf === 1 && K.mounts.desk === 1 && document.getElementById('kin').value === 'kept'));
  check('the panel\'s arrival is in the ledger with rule and signal', await p.evaluate(() => { const l = ADAPT.S.ledger[ADAPT.S.ledger.length - 1]; return l.rule === 'D-DESK' && l.signals.join() === 'beats' && l.changes[0].op === 'show'; }));
  check('an open panel is a signal and an event', await p.evaluate(() => ADAPT.signals().desk_open === 1 && ADAPT.signals().wires_open === 0 && K.events[K.events.length - 1].panels.includes('desk')));
  r = await G({changes: [{op: 'show', tool: 'panel:wires'}], reason: 'You asked for the wires', signals: ['ask']}, 'demo kit');
  check('a prompt can land a panel row through the gate', r.ok && await p.evaluate(() => ADAPT.shown('wires')) && await vis(p, '#admain [data-adkp="wires"]'), r);
  check('the newest dock panel is in front, and tabs switch', await p.evaluate(() => { const before = document.querySelector('#admain [data-adkp="desk"]').hidden; document.querySelector('#admain [data-adkdock="desk"]').click(); return before && !document.querySelector('#admain [data-adkp="desk"]').hidden && document.querySelector('#admain [data-adkp="wires"]').hidden; }));
  check('a panel is told each time it comes into view, with real size', await p.evaluate(() => K.deskShown >= 2 && K.deskW > 300), await p.evaluate(() => [K.deskShown, K.deskW]));
  r = await G({changes: [{op: 'show', tool: 'calc'}], reason: 'x', signals: ['beats']});
  check('reach: show is only for panels', !r.ok && r.gate === 'reach', r);
  const wl = await p.evaluate(() => ADAPT.S.ledger.filter(l => l.changes.some(c => c.tool === 'panel:wires')).pop().id);
  await p.evaluate(id => ADAPT.undo(id), wl); await p.waitForTimeout(60);
  check('undo closes the panel again', !(await p.evaluate(() => ADAPT.shown('wires'))) && !(await vis(p, '#admain [data-adkp="wires"]')));
  r = await G({changes: [{op: 'show', tool: 'panel:wires'}], reason: 'again', signals: ['ask']}, 'demo kit');
  check('yours: a panel you closed is not opened again for you', !r.ok && r.gate === 'yours', r);
  await p.keyboard.press('Control+.'); await p.waitForTimeout(80);
  check('the Tools bar lists the kit\'s tools and panels, not the BI tools', await p.evaluate(() => { const ids = [...document.querySelectorAll('#adbar .adrow[data-adrow]')].map(e => e.dataset.adrow); return ids.includes('d_tempo') && !ids.includes('calc') && document.querySelectorAll('#adbar [data-adkpanel]').length === 4; }));
  await p.selectOption('#adbar [data-adrow="d_tempo"] select', '140'); check('a kit select runs with its value', await p.evaluate(() => K.tempo) === 140);
  await p.click('#adbar [data-adkpanel="wires"]'); await p.waitForTimeout(60);
  check('you can open a panel yourself from the bar', await p.evaluate(() => ADAPT.shown('wires')));
  await p.keyboard.press('Escape');
  await p.evaluate(() => ADAPT.workspace('classic')); await p.waitForTimeout(300);
  check('going back restores Studio as it was', !(await p.evaluate(() => !!document.getElementById('admain'))) && await vis(p, '#vizbox') && await vis(p, '#buildpane .shelves') && !(await p.evaluate(() => document.body.classList.contains('dtuck'))) && Math.abs(await chartTop(p) - top0) <= 1, [top0, await chartTop(p)]);
  check('and the kit\'s copies do not follow you there', !(await vis(p, '#adstrip')) || !(await p.evaluate(() => !!document.querySelector('#adstrip [data-adcopy="d_loop"]'))));
  await ctx.close();

  // ---- 10. a small window
  ({ctx, p} = await fresh('?adapt=focus', {ctxOpts: {viewport: {width: 1280, height: 800}}}));
  await think(p); await think(p);
  check('1280x800: the strip stays inside the view bar and on screen', await p.evaluate(() => { const s = document.getElementById('adstrip').getBoundingClientRect(), v = document.querySelector('#vizbox').getBoundingClientRect(); return s.left >= v.left && s.right <= v.right + 1 && s.right <= innerWidth; }));
  await ctx.close();

  // ---- 11. C21 fast task adaptation, fewer wrong panels/tools (intent rows, task epochs, panel retraction, chaining, headroom)
  ({ctx, p} = await fresh('?adapt=focus'));
  // analytical "Show ..." ask must NOT fire ask_share; audience-facing "show the team" MUST
  await p.evaluate(() => { state.rows = ['plan']; state.vals = ['mm_any']; state.filters = ['f_mature']; state.viz = 'bars'; renderBuild(); ADAPT.seed({asks: ['Show member months by plan']}); });
  await think(p); await think(p);
  check('intents.csv: analytical "Show ..." ask does not bring replay', !(await p.evaluate(() => ADAPT.onStrip())).includes('replay') && await p.evaluate(() => ADAPT.signals().ask_share === 0 && ADAPT.signals().cat_values === 12), await p.evaluate(() => [ADAPT.onStrip(), ADAPT.signals().ask_share, ADAPT.signals().cat_values]));
  await p.evaluate(() => { ADAPT.seed({asks: ['show the team this chart']}); });
  await think(p);
  check('intents.csv: audience-facing "show the team" brings replay', (await p.evaluate(() => ADAPT.onStrip())).includes('replay') && await p.evaluate(() => ADAPT.signals().ask_share === 1));
  // task-epoch reset on Clear retires prior-task R-USED and R-ASK-SHARE while keeping pinned copies
  await p.evaluate(() => { ADAPT.seed({uses: {synth: {bar: 2}}}); });
  await think(p);
  await p.evaluate(() => ADAPT.propose({changes: [{op: 'pin', tool: 'wiring'}]}, 'you'));
  check('before Clear: synth (R-USED), replay (R-ASK-SHARE), and pinned wiring are on the strip', await p.evaluate(() => ['synth', 'replay', 'wiring'].every(t => ADAPT.onStrip().includes(t))), await p.evaluate(() => ADAPT.onStrip()));
  await p.click('#clear'); await p.waitForTimeout(40);
  await p.evaluate(() => { state.rows = ['sex']; state.vals = ['mm_any']; state.filters = ['f_mature']; state.viz = 'bars'; renderBuild(); });
  await think(p); await think(p); await think(p);
  check('after Clear: prior-task synth, replay, and topn leave; pinned wiring stays', await p.evaluate(() => { const s = ADAPT.onStrip(); return !s.includes('synth') && !s.includes('replay') && !s.includes('topn') && s.includes('wiring'); }), await p.evaluate(() => ADAPT.onStrip()));
  // dead copy retraction when home control disappears (table view has no Top N)
  await p.evaluate(() => { state.rows = ['plan']; state.vals = ['mm_any']; state.viz = 'bars'; renderBuild(); });
  await think(p);
  const hadTopn = await p.evaluate(() => ADAPT.onStrip().includes('topn'));
  await p.evaluate(() => { state.viz = 'table'; renderBuild(); });
  await think(p);
  check('a strip copy whose home control disappears leaves cleanly', hadTopn && !(await p.evaluate(() => ADAPT.onStrip())).includes('topn'), [hadTopn, await p.evaluate(() => ADAPT.onStrip())]);
  await ctx.close();

  // weight-based headroom eviction when strip is full (never touches pinned)
  ({ctx, p} = await fresh('?adapt=focus'));
  await p.evaluate(() => {
    state.rows = ['payer', 'month']; state.vals = ['paid', 'pmpm']; state.viz = 'bars'; renderBuild();
    ADAPT.propose({changes: [{op: 'pin', tool: 'legend'}, {op: 'pin', tool: 'listsort'}]}, 'you');
    ADAPT.propose({rule: 'R-HELD', reason: 'Held', signals: ['held'], changes: [{op: 'add', tool: 'sources', rule: 'R-HELD'}]}, 'rule');
    ADAPT.propose({rule: 'R-RATIO', reason: 'Ratio', signals: ['ratio'], changes: [{op: 'add', tool: 'wiring', rule: 'R-RATIO'}]}, 'rule');
    ADAPT.propose({rule: 'R-ASK-SHARE', reason: 'Share', signals: ['ask_share'], changes: [{op: 'add', tool: 'replay', rule: 'R-ASK-SHARE'}]}, 'rule');
    ADAPT.seed({asks: ['get this ready for my slide deck']});
  });
  await think(p); await think(p);
  check('headroom: higher-weight R-TIME evicts lowest-weight proposed sources, keeps pinned tools, and adds calc', await p.evaluate(() => { const s = ADAPT.onStrip(); return s.length === 5 && s.includes('legend') && s.includes('listsort') && !s.includes('sources') && (s.includes('calc') || s.includes('compare')); }), await p.evaluate(() => ADAPT.onStrip()));
  await ctx.close();

  // post-gone fast follow-up chain + kit stale panel retraction (op: hide) in 1 realistic user rest
  ({ctx, p} = await fresh('?adapt=focus&adaptrest=80'));
  await p.evaluate(() => { ADAPT.resting.wait = 80; ADAPT.resting.soon(); });
  await p.waitForTimeout(260);
  await p.evaluate(() => { state.rows = ['sex']; state.vals = ['pmpm']; state.filters = ['f_mature']; state.viz = 'bars'; renderBuild(); });
  await p.waitForTimeout(320);
  check('1-rest follow-up: removing stale time tools chains into adding ratio+held without stalling', await p.evaluate(() => { const s = ADAPT.onStrip(); return !s.includes('calc') && !s.includes('compare') && !s.includes('topn') && s.includes('wiring') && s.includes('sources'); }), await p.evaluate(() => ADAPT.onStrip()));
  await p.evaluate(() => {
    window.CK = {a: 1, b: 0};
    ADAPT.kit({
      kit: 'c21kit',
      workspaces: [{workspace: 'c21k', title: 'C21 Kit', about: 'Panel retraction check', main: 'mainp', tuck: 1}],
      panels: [{panel: 'mainp', title: 'Main', area: 'main', order: 1, shown: 1}, {panel: 'ap', title: 'Audit', area: 'dock', order: 1}, {panel: 'bp', title: 'Summary', area: 'dock', order: 2}],
      tools: [{tool: 'k_a', title: 'KA', kind: 'action', about: 'A'}],
      rules: [
        {rule: 'CK-A', when: 'a>=1', op: 'show', tools: 'ap', place: 'surface', reason: 'Audit active', weight: 3},
        {rule: 'CK-B', when: 'b>=1', op: 'show', tools: 'bp', place: 'surface', reason: 'Summary active', weight: 3}
      ]
    }, {mount: (el, pn) => { el.textContent = pn.title; }, signals: () => ({a: CK.a, b: CK.b})});
    ADAPT.workspace('c21k');
  });
  await p.waitForTimeout(260);
  const openedA = await p.evaluate(() => ADAPT.shown('ap') && !ADAPT.shown('bp'));
  await p.evaluate(() => { CK.a = 0; CK.b = 1; ADAPT.rest(); });
  await p.waitForTimeout(320);
  check('kit panel retraction: stale proposed panel closes (op: hide) and new task panel opens in 1 rest', openedA && await p.evaluate(() => ADAPT.shown('mainp') && !ADAPT.shown('ap') && ADAPT.shown('bp')), [openedA, await p.evaluate(() => [ADAPT.shown('mainp'), ADAPT.shown('ap'), ADAPT.shown('bp')])]);
  await ctx.close();
  check('no page errors', errs.length === 0, errs.slice(0, 5));

  await b.close();
  console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
