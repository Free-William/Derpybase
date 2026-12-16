// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Checks for adapt/canvas.js: the workspace drawn as one chart of its own rows, where the chart is the control.
//  - the map: every tool is one mark in the lane its placement rows say; pressing a mark runs the tool; arrow keys and
//    a real drag move it through ADAPT.propose; a move the floor refuses changes nothing and says why;
//  - ghosts: resting on a button that would change the workspace shows what would happen first, and a drag in flight
//    shows the gate's answer before the drop;
//  - cards: a card opens on a copy, locks, nests three deep along adapt/peeks.csv, and Esc peels one at a time;
//  - X-ray labels every home in view with its depth and floor, the copies with their rule, and announces itself;
//  - zoom: the four presentations in order, down to rows; Ctrl + wheel steps; the choice is remembered;
//  - reduced motion, no page errors.
// Run: node adapt/test_canvas.js [path/to/studio.html]     (CHROME=/path/to/chrome to choose the browser)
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
  const fresh = async (query, ctxOpts) => {
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 900}}, ctxOpts)), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(URL + (query || '') + '#build'); await p.waitForFunction(() => window.DOCK && window.ADAPT && ADAPT.canvas);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); ADAPT.resting.wait = 1e7; switchTab('build'); });
    await p.waitForTimeout(150);
    return {ctx, p};
  };
  const vis = (p, s) => p.evaluate(s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }, s);
  const sig = p => p.evaluate(() => ADAPT.sig());
  const center = (p, s) => p.evaluate(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }, s);
  const lanes = p => p.evaluate(() => Object.fromEntries([...document.querySelectorAll('#admap .adlane')].map(l => [l.dataset.adlane, [...l.querySelectorAll('.admark')].map(m => m.dataset.admark)])));

  // ---- 1. zoom: the presentations in order, one press each
  let {ctx, p} = await fresh('?adapt=focus');
  await p.keyboard.press('Control+.'); await p.waitForTimeout(100);
  check('the zoom control lists the four presentations in zoom order', JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('#adbar .adzoom [data-adzoom]')].map(b => b.dataset.adzoom))) === JSON.stringify(['map', 'grid', 'guide', 'rows']));
  check('the list with guidance is where a new browser starts', await p.evaluate(() => document.querySelector('#adbar .adzoom [aria-pressed="true"]').dataset.adzoom) === 'guide');
  await p.click('#adbar [data-adzoom="rows"]'); await p.waitForTimeout(80);
  check('zoomed all the way in, a tool shows its own row and its placement rows', await p.evaluate(() => { const r = document.querySelector('#adbar [data-adrow="calc"] .adrowrows'); return !!r && /viewbar/.test(r.textContent) && /toolsbar/.test(r.textContent) && /F12/.test(r.textContent); }));
  check('the zoom press keeps focus on the control', await p.evaluate(() => document.activeElement && document.activeElement.dataset.adzoom) === 'rows');
  await p.hover('#adbody'); await p.keyboard.down('Control'); await p.mouse.wheel(0, 100); await p.keyboard.up('Control'); await p.waitForTimeout(80);
  check('Ctrl + wheel over the bar steps the zoom out one level', await p.evaluate(() => ADAPT.S.pres.toolsbar) === 'guide');
  await p.click('#adbar [data-adzoom="map"]'); await p.waitForTimeout(80);

  // ---- 2. the map: one mark per tool, in the lane its rows say
  const tools = await p.evaluate(() => ADAPT.ROWS.tools.filter(t => !t.kit && !t.tab && t.kind !== 'panel').map(t => t.tool));
  let L = await lanes(p);
  check('the map draws every tool exactly once', [].concat(L.home, L.strip, L.bar).sort().join() === tools.slice().sort().join(), L);
  check('in Focus the folded tools are in the Tools bar lane and the rest at home', L.bar.length === 14 && L.strip.length === 0 && L.bar.includes('calc') && L.home.includes('table'), [L.home.length, L.strip.length, L.bar.length]);
  check('in the map the list of groups steps aside and the ledger stays', !(await vis(p, '#adbar .adgroup')) && await vis(p, '#adledger'));
  check('each mark has a name a screen reader can say', await p.evaluate(() => [...document.querySelectorAll('#admap .admark')].every(m => /\. (At home|For this task|Tools)\./.test(m.getAttribute('aria-label')))));
  const before = await p.evaluate(() => state.wire === true || document.querySelector('#wiretoggle').classList.contains('on'));
  await p.click('#admap [data-admark="wiring"]'); await p.waitForTimeout(150);
  check('pressing a mark runs its tool (two actions from rest: open the bar, press the mark)', await p.evaluate(() => state.wire === true || document.querySelector('#wiretoggle').classList.contains('on')) !== before);
  check('a tool you ran is a bigger mark', await p.evaluate(() => { const a = document.querySelector('#admap [data-admark="wiring"]').offsetWidth, b = document.querySelector('#admap [data-admark="sources"]').offsetWidth; return a > b; }));

  // ---- 3. moving a mark is a proposal: keyboard
  await p.focus('#admap [data-admark="sources"]'); await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(100);
  L = await lanes(p);
  check('arrow left moves a mark from the Tools bar to the strip, as a copy you keep', L.strip.includes('sources') && (await p.evaluate(() => ADAPT.onStrip())).includes('sources') && await p.evaluate(() => ADAPT.at('sources', 'strip').origin) === 'you');
  check('the move is in the ledger, with one press to undo', await p.evaluate(() => { const e = ADAPT.S.ledger[ADAPT.S.ledger.length - 1]; return e.who === 'you' && e.status === 'applied' && /Sources/.test(e.reason); }));
  check('focus stays on the mark that moved', await p.evaluate(() => document.activeElement && document.activeElement.dataset.admark) === 'sources');
  await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(150);
  L = await lanes(p);
  check('arrow left again sends it home: the copy leaves and its home shows', L.home.includes('sources') && !(await p.evaluate(() => ADAPT.folded('sources'))) && await vis(p, '#srctoggle'));
  await p.focus('#admap [data-admark="sources"]'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(150);
  L = await lanes(p);
  check('two arrows right fold it again', L.bar.includes('sources') && !(await vis(p, '#srctoggle')));
  // tools that share a fold move together
  await p.focus('#admap [data-admark="exportcsv"]'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(150);
  L = await lanes(p);
  const fl = await p.evaluate(() => ADAPT.floorOf('exportcsv'));
  if (fl >= 2) check('tools that share one fold move together', ['exportcsv', 'exportsvg', 'exportpng'].every(t => L.bar.includes(t)) && !(await vis(p, '#vizbox .vexp')), L.bar);
  else check('a shared fold the floor forbids stays whole', ['exportcsv', 'exportsvg', 'exportpng'].every(t => !L.bar.includes(t)) && await vis(p, '#vizbox .vexp'), L);
  // the floor holds for a person too
  // no shipped tool has both a fold and a floor of one action, so the check gives Data labels a fold to try the gate
  await p.evaluate(() => { ADAPT.TOOLS.labels.fold = '#vizbox [data-vzlabels]'; });
  const v = await p.evaluate(() => ADAPT.canvas.verdict('labels', 'bar'));
  check('the verdict for folding a tool the floor keeps at one action is a refusal by the floor gate, with the floor row', v.ok === false && v.gate === 'floor' && /F07/.test(v.text), v);
  await p.focus('#admap [data-admark="labels"]'); await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(120);
  check('a move the floor refuses changes no row', await p.evaluate(() => !ADAPT.folded('labels')) && await vis(p, '#vizbox [data-vzlabels]'));
  check('the refusal is said aloud', /floor gate/.test(await p.evaluate(() => ADAPT.S.said)));
  check('a tool with no fold says it always stays in view', await p.evaluate(() => { const v = ADAPT.canvas.verdict('undo', 'bar'); return v.ok === false && /always stays in view/.test(v.text); }));

  // ---- 4. a real drag, with the gate's answer in flight
  let [x, y] = await center(p, '#admap [data-admark="labels"]'), [bx, by] = await center(p, '#admap [data-adlane="bar"]');
  await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(x + 10, y + 4); await p.mouse.move(bx, by, {steps: 6}); await p.waitForTimeout(60);
  check('in flight over a lane the floor forbids, the lane and the ghost say held before the drop', await p.evaluate(() => document.querySelector('#admap [data-adlane="bar"]').classList.contains('adnope') && !document.getElementById('adghost').hidden && document.getElementById('adghost').className === 'adno' && /floor gate/.test(document.getElementById('adghost').textContent)));
  check('proposals wait while a mark is in the air', await p.evaluate(() => ADAPT.resting.busy()));
  const s1 = await sig(p);
  await p.mouse.up(); await p.waitForTimeout(100);
  check('letting go on a refusal changes nothing and clears the ghost', await sig(p) === s1 && await p.evaluate(() => document.getElementById('adghost').hidden && !document.getElementById('addrag')));
  [x, y] = await center(p, '#admap [data-admark="compare"]'); const [sx, sy] = await center(p, '#admap [data-adlane="strip"]');
  await p.mouse.move(x, y); await p.mouse.down(); await p.mouse.move(x - 8, y + 6); await p.mouse.move(sx, sy, {steps: 6}); await p.waitForTimeout(60);
  check('in flight over the strip lane, the ghost says what would happen and the page shows a ghost copy', await p.evaluate(() => document.querySelector('#admap [data-adlane="strip"]').classList.contains('adok') && document.getElementById('adghost').className === 'adyes' && /copy on the strip/.test(document.getElementById('adghost').textContent)));
  check('nothing has changed while the mark is still held', !(await p.evaluate(() => ADAPT.onStrip())).includes('compare'));
  await p.mouse.up(); await p.waitForTimeout(120);
  check('dropping it makes the change', (await p.evaluate(() => ADAPT.onStrip())).includes('compare') && await vis(p, '#adstrip [data-adcopy="compare"]'));
  { const wire = () => p.evaluate(() => document.querySelector('#wiretoggle').classList.contains('on') || document.querySelector('#wiretoggle').getAttribute('aria-pressed') === 'true'), w0 = await wire(), [wx, wy] = await center(p, '#admap [data-admark="wiring"]');
    await p.mouse.move(wx, wy); await p.mouse.down(); await p.mouse.move(wx + 30, wy + 30, {steps: 3}); await p.mouse.move(wx, wy, {steps: 3}); await p.mouse.up(); await p.waitForTimeout(120);
    check('a mark picked up and put back where it was is not pressed', await wire() === w0); }
  await p.click('#admap [data-admark="compare"]'); await p.waitForTimeout(100);
  check('a drag is not also a press, and pressing a mark that is a list opens its card with the list in it', await p.evaluate(() => { const k = ADAPT.canvas.peeked(); return !!k && k.tool === 'compare' && k.locked && !!document.querySelector('#adpeek .adpkctl select'); }));
  await p.keyboard.press('Escape'); await p.waitForTimeout(60);
  check('Esc closes the card and leaves the Tools bar open', !(await p.evaluate(() => ADAPT.canvas.peeked())) && await vis(p, '#adbar'));

  // ---- 5. ghosts on buttons that change the workspace
  await p.hover('#adbar [data-adws="classic"]'); await p.waitForTimeout(60);
  check('resting on a workspace says how many tools would move before you press', await p.evaluate(() => { const g = document.getElementById('adghost'); return !g.hidden && /tools would come back to their homes/.test(g.textContent) && document.querySelector('#adbar [data-adws="classic"]').getAttribute('aria-describedby') === 'adghost'; }), await p.evaluate(() => document.getElementById('adghost').textContent));
  await p.hover('#adq'); await p.waitForTimeout(60);
  check('the ghost leaves with the pointer', await p.evaluate(() => document.getElementById('adghost').hidden && !document.querySelector('[aria-describedby="adghost"]')));
  await p.click('#adbar [data-adzoom="guide"]'); await p.waitForTimeout(80);
  await p.hover('#adbar [data-adrow="synth"] [data-adadd]'); await p.waitForTimeout(60);
  check('resting on ＋ draws a ghost copy on the strip and counts the room', await p.evaluate(() => !!document.querySelector('#adstrip .adghostcopy') && /of 5/.test(document.getElementById('adghost').textContent)));
  check('the ghost copy is not a placement', !(await p.evaluate(() => ADAPT.onStrip())).includes('synth'));
  await p.focus('#adbar [data-adreset]').catch(() => {}); await p.evaluate(() => { document.getElementById('adledger').open = true; document.querySelector('#adbar [data-adreset]').focus(); }); await p.waitForTimeout(60);
  check('keyboard focus shows the same ghost: Reset says what would leave', await p.evaluate(() => /would leave the strip/.test(document.getElementById('adghost').textContent) && !document.getElementById('adghost').hidden));
  await p.evaluate(() => ADAPT.setWorkspace('classic')); await p.waitForTimeout(150);
  await p.hover('#adbar [data-adws="focus"]'); await p.waitForTimeout(60);
  check('before Focus is chosen, the homes that would fold are outlined on the page', await p.evaluate(() => /#wiretoggle/.test(document.getElementById('adghostsheet').textContent) && /would fold into the Tools bar/.test(document.getElementById('adghost').textContent)));
  await p.hover('#adq'); await p.waitForTimeout(40);
  check('and the outline goes when the pointer does', await p.evaluate(() => document.getElementById('adghostsheet').textContent) === '');
  await ctx.close();

  // ---- 6. cards that lock and nest
  ({ctx, p} = await fresh('?adapt=focus'));
  await p.evaluate(() => { state.rows = ['month']; state.vals = state.vals.length ? state.vals : ['paid']; renderBuild(); }); await p.waitForTimeout(100);
  await p.evaluate(() => ADAPT.think()); await p.waitForTimeout(150);
  check('a date on by brings Calculation to the strip (the rule engine, unchanged)', (await p.evaluate(() => ADAPT.onStrip())).includes('calc'));
  await p.hover('#adstrip [data-adcopy="calc"] .adt'); await p.waitForTimeout(550);
  check('resting on a copy opens its card, not yet locked', await p.evaluate(() => { const k = ADAPT.canvas.peeked(); return !!k && k.tool === 'calc' && !k.locked && /Percent of total/.test(document.querySelector('#adpeek .adpk').textContent); }));
  await p.waitForTimeout(800);
  check('staying on it locks the card', await p.evaluate(() => ADAPT.canvas.peeked().locked && document.getElementById('adpeek').classList.contains('adlocked')));
  await p.hover('#foot').catch(() => {}); await p.mouse.move(700, 700); await p.waitForTimeout(350);
  check('a locked card stays when the pointer leaves', await vis(p, '#adpeek .adpk'));
  check('the first card offers Why, Parity floor and Its row, from peeks.csv', JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('#adpeek .adpk[data-adlvl="0"] [data-adchip]')].map(c => c.dataset.adchip))) === JSON.stringify(['why', 'floor', 'row']));
  await p.click('#adpeek [data-adchip="why"]'); await p.waitForTimeout(60);
  check('Why opens a second card with the reason and the next chips', await p.evaluate(() => document.querySelectorAll('#adpeek .adpk').length === 2 && /A date is on by/.test(document.querySelector('#adpeek .adpk[data-adlvl="1"]').textContent) && !!document.querySelector('#adpeek .adpk[data-adlvl="1"] [data-adchip="rule"]') && !!document.querySelector('#adpeek .adpk[data-adlvl="1"] [data-adchip="gates"]')));
  await p.click('#adpeek [data-adchip="rule"]'); await p.waitForTimeout(60);
  check('the rule card shows the rule row', await p.evaluate(() => { const c = document.querySelector('#adpeek .adpk[data-adlvl="2"]'); return !!c && /R-TIME/.test(c.textContent) && /time>=1/.test(c.textContent); }));
  await p.click('#adpeek [data-adchip="signals"]'); await p.waitForTimeout(60);
  check('three cards deep, the signal row says what the page showed', await p.evaluate(() => { const c = document.querySelector('#adpeek .adpk[data-adlvl="3"]'); return document.querySelectorAll('#adpeek .adpk').length === 4 && /time/.test(c.textContent) && /on by/.test(c.textContent); }));
  check('every card is on screen', await p.evaluate(() => [...document.querySelectorAll('#adpeek .adpk')].every(c => { const r = c.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight; })));
  await p.keyboard.press('Escape'); await p.waitForTimeout(40);
  check('Esc peels one card', await p.evaluate(() => document.querySelectorAll('#adpeek .adpk').length) === 3);
  await p.click('#adpeek .adpk[data-adlvl="1"] [data-adchip="gates"]'); await p.waitForTimeout(60);
  check('the gates card lists the seven gates in order, each passed, and they fire one after another', await p.evaluate(() => { const li = [...document.querySelectorAll('#adpeek .adgates li')]; return li.length === 7 && li.map(l => l.querySelector('b').textContent).join() === 'reach,floor,yours,steady,room,reason,undo' && li.every(l => l.classList.contains('pass')) && document.querySelector('#adpeek .adgates').classList.contains('adfire') && getComputedStyle(li[3]).animationDelay !== getComputedStyle(li[0]).animationDelay; }));
  check('choosing a sibling chip swaps the branch instead of stacking', await p.evaluate(() => JSON.stringify(ADAPT.canvas.peeked().path)) === JSON.stringify(['why', 'gates']));
  await p.click('#adpeek .adpk[data-adlvl="0"] [data-adchip="floor"]'); await p.waitForTimeout(60);
  check('the floor card names the floor row and says it is met', await p.evaluate(() => /F12/.test(document.querySelector('#adpeek .adpk[data-adlvl="1"]').textContent) && /meets the floor/.test(document.querySelector('#adpeek .adpk[data-adlvl="1"]').textContent)));
  await p.click('#adpeek [data-adchip="row"]'); await p.click('#adpeek [data-adchip="log"]'); await p.waitForTimeout(60);
  check('Its row, then Placement rows: the card ends at the rows', await p.evaluate(() => { const c = document.querySelector('#adpeek .adpk[data-adlvl="2"]'); return /proposed/.test(c.textContent) && /strip/.test(c.textContent); }));
  await p.click('#adpeek [data-adpin="calc"]'); await p.waitForTimeout(100);
  check('Keep it here on the card works, and the card redraws without the offer', await p.evaluate(() => ADAPT.at('calc', 'strip').origin === 'you' && !document.querySelector('#adpeek [data-adpin]') && !!ADAPT.canvas.peeked()));
  await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); await p.waitForTimeout(60);
  check('Esc all the way out closes the card', !(await p.evaluate(() => ADAPT.canvas.peeked())) && !(await vis(p, '#adpeek')));
  await p.focus('#adstrip [data-adcopy="calc"] select'); await p.keyboard.press('?'); await p.waitForTimeout(80);
  check('the question mark key opens the card locked, with focus inside it', await p.evaluate(() => { const k = ADAPT.canvas.peeked(); return !!k && k.locked && document.getElementById('adpeek').contains(document.activeElement); }));
  await p.keyboard.press('Enter'); await p.waitForTimeout(60);
  check('Enter on a chip opens the next card and keeps focus on the chip', await p.evaluate(() => ADAPT.canvas.peeked().path.length === 1 && document.activeElement.dataset.adchip === 'why'));
  await p.keyboard.press('Escape'); await p.keyboard.press('Escape'); await p.waitForTimeout(60);
  check('closing by keyboard puts focus back on the copy', await p.evaluate(() => !!document.activeElement.closest('#adstrip [data-adcopy="calc"]')));

  // ---- 7. X-ray
  await p.evaluate(() => ADAPT.canvas.xray(true, true)); await p.waitForTimeout(60);
  const xr = await p.evaluate(() => ({homes: document.querySelectorAll('#adxray .adxb.home').length, copies: document.querySelectorAll('#adxray .adxb.copy').length, tab: (document.querySelector('#adxray .adxb.tab b') || {}).textContent, sort: [...document.querySelectorAll('#adxray .adxb.home b')].map(b => b.textContent), copy: [...document.querySelectorAll('#adxray .adxb.copy b')].map(b => b.textContent), said: ADAPT.S.said, hidden: document.getElementById('adxray').getAttribute('aria-hidden'), pe: getComputedStyle(document.getElementById('adxray')).pointerEvents}));
  check('X-ray labels the homes in view with their depth, and the floor where there is one', xr.homes >= 6 && xr.sort.some(t => /^1 · home · floor 1$/.test(t)) && xr.sort.every(t => /^1 · home( · floor \d)?$/.test(t)), xr);
  check('X-ray labels each copy with who put it there', xr.copies >= 1 && xr.copy.includes('copy · you'), xr.copy);
  check('X-ray counts what waits behind the Tools tab', /folded · 2/.test(xr.tab || ''), xr.tab);
  check('X-ray is said aloud, never takes a press, and is hidden from the reading order', /X-ray on\. \d+ tools at home/.test(xr.said) && xr.pe === 'none' && xr.hidden === 'true');
  await p.keyboard.press('Control+.'); await p.waitForTimeout(120);
  check('X-ray does not label a home the open Tools bar covers', await p.evaluate(() => { const bl = document.getElementById('adbar').getBoundingClientRect().left; return [...document.querySelectorAll('#adxray .adxb.home')].every(x => { const r = x.getBoundingClientRect(); return r.left + r.width / 2 < bl; }); }));
  await p.keyboard.press('Escape'); await p.waitForTimeout(80);
  await p.evaluate(() => ADAPT.canvas.xray(false)); await p.waitForTimeout(40);
  await p.focus('#undo').catch(() => {});
  await p.keyboard.down('Alt'); await p.waitForTimeout(420); const bareAltOn = await vis(p, '#adxray'); await p.keyboard.up('Alt'); await p.waitForTimeout(60);
  check('bare Alt never turns X-ray on (avoids Windows Chrome/Edge menu focus steal)', !bareAltOn && !(await vis(p, '#adxray')));
  check('bare Alt leaves focus where it was', await p.evaluate(() => document.activeElement && document.activeElement.id) === 'undo');
  await p.evaluate(() => { window._xrayDef = []; document.addEventListener('keydown', e => { if (e.altKey && (e.code === 'KeyX' || (e.key || '').toLowerCase() === 'x')) window._xrayDef.push(e.defaultPrevented); }); });
  const xk = await p.evaluate(() => ({xkey: (ADAPT.ROWS.xray.find(b => b.on === 'key') || {}).text, active: ADAPT.canvas.xrayKey}));
  check('X-ray shortcut comes from xray.csv and is not bare Alt', !!xk.xkey && /\+/.test(xk.xkey) && xk.active === xk.xkey, xk);
  await p.keyboard.press('Alt+KeyX'); await p.waitForTimeout(60);
  check('Alt+X turns X-ray on, prevents default, and keeps focus on the page control', await vis(p, '#adxray .adxb') && await p.evaluate(() => document.activeElement && document.activeElement.id === 'undo' && window._xrayDef.slice(-1)[0] === true && /X-ray on\./.test(ADAPT.S.said)));
  await p.keyboard.press('Alt+KeyX'); await p.waitForTimeout(60);
  check('Alt+X again turns X-ray off and keeps focus on the page control', !(await vis(p, '#adxray')) && await p.evaluate(() => document.activeElement && document.activeElement.id === 'undo' && ADAPT.S.said === 'X-ray off'));
  await p.keyboard.press('Control+Alt+KeyX'); await p.waitForTimeout(60);
  check('Ctrl+Alt+X (AltGr) does not trigger X-ray', !(await vis(p, '#adxray')));
  await p.keyboard.press('Alt+KeyX'); await p.waitForTimeout(60);
  await p.keyboard.press('Escape'); await p.waitForTimeout(60);
  check('Esc turns X-ray off when no card or Tools bar is open', !(await vis(p, '#adxray')));
  await p.keyboard.press('Control+.'); await p.waitForTimeout(100);
  await p.focus('#adq'); await p.keyboard.press('Alt+KeyX'); await p.waitForTimeout(60);
  check('Alt+X does not hijack typing inside a text input', !(await vis(p, '#adxray')) && await p.evaluate(() => document.activeElement && document.activeElement.id === 'adq'));
  check('the X-ray button tooltip names the row-driven shortcut, not hold Alt', await p.evaluate(() => { const t = document.querySelector('#adbar [data-adxray]').getAttribute('title') || ''; return t.includes(ADAPT.canvas.xrayKey) && !/hold Alt/i.test(t); }));
  await p.click('#adbar [data-adxray]'); await p.waitForTimeout(60);
  check('the X-ray button keeps it on without holding a key', await vis(p, '#adxray .adxb') && await p.evaluate(() => document.querySelector('#adbar [data-adxray]').getAttribute('aria-pressed')) === 'true');
  await ctx.close();

  // ---- 8. remembered, and calm
  ({ctx, p} = await fresh('?adapt=focus'));
  await p.keyboard.press('Control+.'); await p.click('#adbar [data-adzoom="map"]'); await p.waitForTimeout(60);
  const p2 = await ctx.newPage(); await p2.goto(URL + '#build'); await p2.waitForFunction(() => window.ADAPT && ADAPT.canvas);
  check('the zoom you chose is remembered', await p2.evaluate(() => ADAPT.S.pres.toolsbar) === 'map');
  await ctx.close();
  ({ctx, p} = await fresh('?adapt=focus', {reducedMotion: 'reduce'}));
  await p.evaluate(() => { state.rows = ['month']; state.vals = state.vals.length ? state.vals : ['paid']; renderBuild(); }); await p.waitForTimeout(100);
  await p.evaluate(() => ADAPT.think()); await p.waitForTimeout(150);
  await p.evaluate(() => { ADAPT.canvas.peek('calc', document.querySelector('#adstrip [data-adcopy="calc"]'), true); }); await p.click('#adpeek [data-adchip="why"]'); await p.click('#adpeek [data-adchip="gates"]'); await p.waitForTimeout(60);
  check('with reduced motion the gates are listed and do not animate', await p.evaluate(() => document.querySelectorAll('#adpeek .adgates li').length === 7 && !document.querySelector('#adpeek .adgates').classList.contains('adfire')));
  await ctx.close();

  check('no page errors', errs.length === 0, errs.slice(0, 4));
  await b.close();
  console.log(`${n - failed.length} of ${n} checks pass`);
  process.exit(failed.length ? 1 : 0);
})();
