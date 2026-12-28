// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The snap kit on the explainer page (explain.html) and the whole road (pipeline.html), in a real browser, on the real
// kernel run, with real drag and drop:
//  - the kit's tooth is snap.js's tooth (same path), so the pages and Studio's Build tab are one piece language;
//  - the picture is the rule, checked against the rows: every column the reshape board lets you snap pivots without a
//    cell needing two values, for every grain and every as-of; a deliberately broken tooth is caught (known-bad);
//  - refusals leave the board as it was and offer a fix that works; pivot and unpivot conserve rows; turning a table
//    sideways transposes it; the as-of piece picks the version believed then;
//  - star and one big table agree on the total when the join is safe, and disagree, with a warning, when it isn't;
//  - the gate board's teeth are the kernel's verdicts, and its decisions release the same holds the Curate tab's gate
//    (itself checked against the kernel) releases;
//  - Curate's pieces and cards are one state; a choice's teeth are the holds it releases; Staging's declared format is a
//    piece whose removal reds exactly the columns the page gate's type check would refuse;
//  - keyboard, undo, and "Snap it together" handing back the same board.
// Run: node test_kit.js [explain.html] [pipeline.html]
'use strict';
const path = require('path'), fs = require('fs');
const {pathToFileURL} = require('url');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const EX = process.argv[2] || path.join(__dirname, '..', 'explain.html');
const PL = process.argv[3] || path.join(__dirname, '..', 'pipeline.html');
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };

async function dragTo(p, from, to){
  // the browser's own drag events, so the kit's real handlers run (the screencast can't see an OS drag image)
  await p.evaluate(([from, to]) => {
    const a = document.querySelector(from), b = document.querySelector(to); if (!a || !b) throw new Error('no ' + (a ? to : from));
    const dt = new DataTransfer(), r = b.getBoundingClientRect(), x = r.left + r.width - 8, y = r.top + r.height / 2;
    a.dispatchEvent(new DragEvent('dragstart', {bubbles: true, dataTransfer: dt}));
    b.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer: dt, clientX: x, clientY: y}));
    b.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: dt, clientX: x, clientY: y}));
    a.isConnected && a.dispatchEvent(new DragEvent('dragend', {bubbles: true, dataTransfer: dt}));
  }, [from, to]);
}

(async () => {
  const b = await chromium.launch();
  const errs = [];
  const open = async (file, w = 1440) => { const p = await b.newPage({viewport: {width: w, height: 1000}}); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); await p.goto(pathToFileURL(file).href); await p.waitForFunction(() => window.SnapKit); return p; };

  // 0. one tooth for the whole product: the kit draws snap.js's cup
  const snapSrc = fs.readFileSync(path.join(__dirname, 'snap.js'), 'utf8');
  const kitCup = await (async () => { const p = await open(EX); const c = await p.evaluate(() => SnapKit.cup(20)); await p.close(); return c; })();
  const snapCup = (snapSrc.match(/const cup = `([^`]+)`/) || [])[1];
  check('the kit\'s tooth is the same path as snap.js keySVG\'s', snapCup && kitCup === snapCup.replace(/\$\{x\+(\d+)\}/g, (m, d) => 20 + +d).replace(/\$\{x\}/g, 20), {kitCup, snapCup});

  const p = await open(EX);
  const S = (id) => p.evaluate(id => JSON.parse(JSON.stringify(BOARDS[id].state)), id);
  const setS = (id, st) => p.evaluate(([id, st]) => BOARDS[id].set(st), [id, st]);

  // 1. tall ⇄ wide: the picture is the rule, against the rows, for every grain × as-of × column
  const sound = () => p.evaluate(() => {
    const B = BOARDS.reshape, R = D.reshape, bad = [], seen = {ok: 0, refused: 0};
    const grains = ['g_member', 'g_claim', 'g_version'], asofs = [[]].concat(R.learned.map(d => ['a_' + d.slice(0, 10)]));
    for (const g of grains) for (const a of asofs) for (const attr of Object.keys(R.teeth)) {
      const st = {grain: [g], asof: a, cols: []}, F = B.spec.fit('c_' + attr, 'cols', st);
      if (F.ok){ seen.ok++; if (B.collision(attr, g, st)) bad.push([g, a.join(), attr]); } else seen.refused++;
    }
    return {bad, seen};
  });
  const s1 = await sound();
  check('every column the board lets you snap pivots without a cell needing two values (all grains, all as-ofs)', s1.bad.length === 0 && s1.seen.ok > 30 && s1.seen.refused > 10, s1);
  const kb = await p.evaluate(() => { const t = D.reshape.teeth.paid_total.slice(); BOARDS.reshape.spec.pieces.c_paid_total.teeth = ['member', 'claim']; const r = BOARDS.reshape.spec.fit('c_paid_total', 'cols', {grain: ['g_claim'], asof: [], cols: []}).ok && !!BOARDS.reshape.collision('paid_total', 'g_claim', {grain: ['g_claim'], asof: [], cols: []}); BOARDS.reshape.spec.pieces.c_paid_total.teeth = t; return r; });
  check('known-bad: drawing Paid total without its Version tab lets a two-value cell through, and the check sees it', kb);
  const asofSocket = await p.evaluate(() => { const B = BOARDS.reshape, a = 'a_' + D.reshape.learned.at(-1).slice(0, 10), st = {grain: ['g_claim'], asof: [a], cols: []};
    return [B.spec.fit('c_paid_total', 'cols', st).ok, SnapKit.teethOf(B.spec, 'g_claim', st).includes('version'), SnapKit.teethOf(B.spec, 'g_claim', {grain: ['g_claim'], asof: [], cols: []}).includes('version')]; });
  check('an as-of gives one row per claim a Version socket, so Paid total fits; without it, it has none', asofSocket.join() === 'true,true,false', asofSocket);
  const teethFromStore = await p.evaluate(() => D.reshape.teeth.paid_total.join() === 'member,claim,version' && D.reshape.teeth.dob.join() === 'member');
  check('teeth are measured: Paid total changes per version, birth date per member', teethFromStore);

  await setS('reshape', {grain: ['g_claim'], asof: [], cols: ['c_svc_from']});
  const before = await S('reshape');
  await dragTo(p, '#b-reshape .skit-tray .chip[data-id="c_paid_total"]', '#b-reshape .skit-rail[data-rail="cols"]');
  const r1 = await p.evaluate(() => ({pop: !!document.querySelector('#b-reshape .snappop'), text: (document.querySelector('#b-reshape .snappop') || {}).innerText || '', fixes: [...document.querySelectorAll('#b-reshape .snappop [data-fix]')].map(b => b.textContent)}));
  check('Paid total is refused at one row per claim with no as-of, with a real example and two fixes', r1.pop && /BB0024/.test(r1.text) && r1.fixes.length === 2, r1);
  check('a refusal leaves the board exactly as it was', JSON.stringify(await S('reshape')) === JSON.stringify(before));
  await p.click('#b-reshape .snappop [data-fix="0"]');
  const r2 = await S('reshape');
  check('the as-of fix snaps the latest as-of in and the column with it', r2.asof.length === 1 && r2.cols.includes('c_paid_total'), r2);
  check('the wide table has a column per snapped piece plus the row key', await p.evaluate(() => document.querySelector('#o-reshape table.wide tr').children.length === BOARDS.reshape.state.cols.length + 1));
  const eq = await p.evaluate(() => { const t = document.querySelector('#o-reshape .eq').innerText.match(/\d+/g).map(Number); return t; });
  check('pivot conserves rows: tall rows used = rows × columns = cells', eq[0] === eq[1] * eq[2] && eq[2] * eq[1] === eq[3], eq);
  const hoverOk = await p.evaluate(() => { const c = document.querySelector('#o-reshape td.cell'); c.dispatchEvent(new MouseEvent('mouseover', {bubbles: true})); return document.querySelectorAll('#o-reshape tr.hl').length === c.dataset.stmts.split(',').length; });
  check('hovering a wide cell lights the tall row it came from', hoverOk);
  await p.click('#b-reshape .skit-sentence [data-out="c_paid_total"]');
  const r3 = await S('reshape');
  check('unpivot: taking a column out folds it back (one column left)', r3.cols.join() === 'c_svc_from', r3);
  await setS('reshape', {grain: ['g_claim'], asof: ['a_' + (await p.evaluate(() => D.reshape.learned[0].slice(0, 10)))], cols: ['c_svc_from', 'c_paid_total']});
  const early = await p.evaluate(() => [...document.querySelectorAll('#o-reshape table.wide tr')].length - 1);
  check('as of the first learned date, only the claim known then has a row', early === 1, early);
  const wcols = await p.evaluate(() => { const tr = document.querySelectorAll('#o-reshape table.wide tr')[1]; return tr ? tr.querySelectorAll('td.cell').length : -1; });
  check('the wide table fills one cell per chosen field in each row (two chosen, two drawn)', wcols === 2, wcols);
  const believed = await p.evaluate(() => {
    const R = D.reshape, d = R.learned[0], known = R.versions.filter(v => R.rows.some(r => r.entity === v && r.learned_at <= d));
    const top = known.find(v => !R.replaces.some(([from, to]) => to === v && known.includes(from)));   // not replaced by anything known then
    return [(document.querySelector('#o-reshape table.wide td.cell.num') || {}).textContent, '$' + Number(R.rows.find(r => r.attr === 'paid_total' && r.entity === top).value).toFixed(2), known.length];
  });
  check('as of then, the claim shows the version believed then (the last re-send known by that date)', believed[0] === believed[1] && believed[2] > 1, believed);
  await p.evaluate(() => { window.matchMedia = () => ({matches: false}); });
  await p.click('#turn');
  const fl = await p.evaluate(() => ({anim: document.getAnimations().filter(x => x.effect && x.effect.target && x.effect.target.matches('td.cell')).length, cells: document.querySelectorAll('#o-reshape td.cell[data-ck]').length}));
  check('turning it sideways flies every cell to its new place', fl.anim === fl.cells && fl.cells > 0, fl);
  await p.evaluate(() => { window.matchMedia = () => ({matches: true}); document.getAnimations().forEach(a => a.finish()); });
  const turned = await p.evaluate(() => ({rows: document.querySelectorAll('#o-reshape table.wide tr').length - 1, cols: document.querySelector('#o-reshape table.wide tr').children.length - 1}));
  check('turning it sideways transposes the table (columns become rows)', turned.rows === 2 && turned.cols === 1, turned);
  await p.click('#turn');
  // taking the as-of out under a claim grain reds the clash and offers the fix
  await p.click('#b-reshape .skit-sentence [data-out^="a_"]');
  const cl = await p.evaluate(() => ({red: document.querySelectorAll('#o-reshape td.clash').length, tooth: document.querySelectorAll('#b-reshape .chip[data-id="c_paid_total"] .teeth .t.clash').length, fix: !!document.querySelector('#o-reshape [data-rfix]')}));
  check('removing the as-of reds the two-value cells and the Version tab, with a fix', cl.red > 0 && cl.tooth === 1 && cl.fix, cl);
  await p.click('#o-reshape [data-rfix]');
  check('the fix puts an as-of back', (await S('reshape')).asof.length === 1);
  // grain swap that clashes is refused, with a take-out fix
  await p.click('#b-reshape .skit-tray .chip[data-id="g_member"]');
  const gp = await p.evaluate(() => ({pop: (document.querySelector('#b-reshape .snappop') || {}).innerText || ''}));
  check('one row per member is refused while claim columns are on the board', /can.t hold/.test(gp.pop), gp);
  await p.keyboard.press('Escape');

  // keyboard: Enter snaps from the tray, Alt+arrow moves, Delete takes out
  await setS('reshape', {grain: ['g_claim'], asof: ['a_' + (await p.evaluate(() => D.reshape.learned.at(-1).slice(0, 10)))], cols: ['c_svc_from']});
  await p.focus('#b-reshape .skit-tray .chip[data-id="c_bill_kind"]'); await p.keyboard.press('Enter');
  let k = await S('reshape'); check('Enter on a tray piece snaps it in', k.cols.join() === 'c_svc_from,c_bill_kind', k);
  await p.focus('#b-reshape .skit-sentence .chip[data-id="c_bill_kind"]'); await p.keyboard.press('Alt+ArrowLeft');
  k = await S('reshape'); check('Alt+Left moves a piece', k.cols.join() === 'c_bill_kind,c_svc_from', k);
  await p.focus('#b-reshape .skit-sentence .chip[data-id="c_bill_kind"]'); await p.keyboard.press('Delete');
  k = await S('reshape'); check('Delete takes a piece out', k.cols.join() === 'c_svc_from', k);
  await p.click('#b-reshape .skit-undo');
  k = await S('reshape'); check('Undo brings it back', k.cols.join() === 'c_bill_kind,c_svc_from', k);
  check('pieces are tab stops with names that say what they need', await p.evaluate(() => { const c = document.querySelector('#b-reshape .chip[data-id="c_paid_total"]'); return c.tabIndex === 0 && /Paid total/.test(c.getAttribute('aria-label')); }));

  // replay hands back the same board
  await setS('reshape', {grain: ['g_version'], asof: [], cols: ['c_paid_total', 'c_svc_from', 'c_payer']});
  const want = JSON.stringify(await S('reshape'));
  await p.evaluate(() => { window.matchMedia = () => ({matches: true}); });     // reduced motion: no waits
  await p.evaluate(() => BOARDS.reshape.replay());
  check('▶ Snap it together hands back the same board', JSON.stringify(await S('reshape')) === want);

  // review fixes (code review on Sonnet, usability on Opus and Haiku)
  await setS('reshape', {grain: ['g_claim'], asof: ['a_' + (await p.evaluate(() => D.reshape.learned.at(-1).slice(0, 10)))], cols: ['c_sex', 'c_svc_from']});
  const cp = await p.evaluate(() => document.querySelector('#o-reshape .eq').innerText);
  check('a member fact on every claim row is called a repeat, not a blank', /repeat/.test(cp) && !/blank/.test(cp), cp);
  const ng = await p.evaluate(() => BOARDS.reshape.spec.fit('c_paid_total', 'cols', {grain: [], asof: [], cols: ['c_svc_from']}).fixes.map(f => f.label));
  check('with no grain, the fixes offer only grains that fit every column', ng.join() === 'One row per claim version', ng);
  const mf = await p.evaluate(() => { const st = {grain: ['g_claim'], asof: [], cols: ['c_svc_from']}; return BOARDS.reshape.spec.fit('g_member', 'grain', st).fixes.map(f => f.label); });
  check('a coarser grain offers to keep the columns or swap for ones that fit, not only to delete', mf.length === 2 && /Keep the columns/.test(mf[0]) && /Swap/.test(mf[1]), mf);
  await p.evaluate(() => { window.matchMedia = () => ({matches: false}); });
  await setS('reshape', {grain: ['g_version'], asof: [], cols: ['c_paid_total', 'c_svc_from', 'c_payer']});
  const tgt = JSON.stringify(await S('reshape'));
  await p.click('#b-reshape .skit-replay'); await p.waitForTimeout(700);
  await p.evaluate(() => { BOARDS.reshape.undo(); BOARDS.reshape.set({grain: [], asof: [], cols: []}); });
  await p.waitForFunction(() => !BOARDS.reshape.busy, null, {timeout: 30000});
  check('Undo and outside changes are ignored while a replay runs; the replay still ends on the same board', JSON.stringify(await S('reshape')) === tgt);
  const hist = await p.evaluate(() => { const h = BOARDS.reshape.history.length; return [h, JSON.stringify(BOARDS.reshape.history[h - 1]) === JSON.stringify(BOARDS.reshape.state)]; });
  check('a replay adds no undo step that does nothing', hist[1] === false, hist);
  await p.evaluate(() => { window.matchMedia = () => ({matches: true}); });

  // 2. star or one big table
  await setS('shape', {fact: ['f_versions'], join: ['j_member', 'j_payer'], as: ['s_obt']});
  const sb = await S('shape');
  await dragTo(p, '#b-shape .skit-tray .chip[data-id="j_lines"]', '#b-shape .skit-rail[data-rail="join"]');
  const fan = await p.evaluate(() => (document.querySelector('#b-shape .snappop') || {}).innerText || '');
  check('joining raw lines onto claim versions is refused, naming the repeated total', /lines/.test(fan) && /\$/.test(fan), fan);
  check('and the board is unchanged', JSON.stringify(await S('shape')) === JSON.stringify(sb));
  await p.click('#b-shape .snappop [data-fix="0"]');
  const roll = await p.evaluate(() => ({st: BOARDS.shape.state, last: BOARDS.shapeLast}));
  check('roll up first: the rolled-up lines join, and both shapes agree on the total', roll.st.join.includes('j_rolled') && roll.last.same, roll);
  const indep = await p.evaluate(() => { const T = BOARDS.shape.totals(BOARDS.shape.state); const byHand = D.shape.versions.reduce((a, v) => a + Number((D.shape.rows.find(r => r.entity === v && r.attr === 'paid_total') || {}).value || 0), 0); return Math.abs(T.starPaid - byHand) < .005 && Math.abs(T.obtPaid - byHand) < .005; });
  check('both totals equal the sum of each version\'s own paid total, read straight from the rows', indep);
  const rolledOk = await p.evaluate(() => { const t = [...document.querySelectorAll('#o-shape table.wide tr')]; const h = [...t[0].children].map(x => x.textContent); const i = h.indexOf('Σ line paid'); return t.slice(1).every(r => Number(r.children[i].textContent.replace('$', '')) === D.shape.lines.filter(l => l.attr === 'line_paid_total' && l.version === D.shape.versions[t.indexOf(r) - 1]).reduce((a, l) => a + Number(l.value), 0)); });
  check('each rolled-up cell is the sum of that version\'s own lines', rolledOk);
  const dup = await p.evaluate(() => BOARDS.shape.spec.fit('j_lines', 'join', BOARDS.shape.state).fixes.map(f => f.label));
  check('with lines already rolled up, the fan-out refusal doesn\'t offer to roll them up twice', !dup.some(l => /Roll/.test(l)), dup);
  const nf = await p.evaluate(() => BOARDS.shape.spec.fit('j_lines', 'join', {fact: [], join: [], as: []}).fixes.map(f => f.label));
  check('with no fact, raw lines are offered only the fact they fit (lines as the rows)', nf.length === 1 && /lines/.test(nf[0]), nf);
  await setS('shape', {fact: ['f_versions'], join: ['j_member'], as: ['s_obt']});
  await p.click('#b-shape .skit-tray .chip[data-id="j_lines"]'); await p.click('#b-shape .snappop [data-fix="1"]');
  const lf = await p.evaluate(() => ({last: BOARDS.shapeLast, rep: document.querySelectorAll('#o-shape td.rep').length, warn: document.querySelector('#o-shape .banner:not(.ok)') !== null}));
  check('make lines the fact: one big table repeats the version total per line, the totals disagree, and it warns', !lf.last.same && lf.last.obt > lf.last.star && lf.rep > 0 && lf.warn, lf);
  await setS('shape', {fact: ['f_versions'], join: ['j_member', 'j_payer'], as: ['s_star']});
  const star = await p.evaluate(() => ({svg: !!document.querySelector('#o-shape svg.starsvg'), boxes: document.querySelectorAll('#o-shape svg .box').length}));
  check('drawn as a star: the fact and one box per joined piece', star.svg && star.boxes === 3, star);

  // 3. the gate
  const g = await p.evaluate(() => {
    const B = BOARDS.gate, out = [];
    Object.entries(B.spec.pieces).filter(([, P]) => P.value).forEach(([id, P]) => {
      const t = SnapKit.teethOf(B.spec, id, {store: [], held: [], dec: []}), F = B.spec.fit(id, 'store', {store: [], held: [], dec: []});
      const n = D.gate.checks.length;
      const ok = P.value.held ? (!F.ok && t.length === n - 1 && !t.includes(P.value.check)) : (F.ok && t.length === n);
      if (!ok) out.push(id);
    });
    return out;
  });
  check('admitted values pass all checks and held values miss precisely the check named by the kernel', g.length === 0, g);
  const gs = await S('gate');
  const sexU = await p.evaluate(() => Object.entries(BOARDS.gate.spec.pieces).find(([, P]) => P.value && P.value.attr === 'sex' && P.value.held)[0]);
  check('the gate starts with all 15 kernel and 3 intake holds', gs.held.length === 18, gs);
  await dragTo(p, `#b-gate .skit-sentence .chip[data-id="${sexU}"]`, '#b-gate .skit-rail[data-rail="store"]');
  check('a held value is refused at the store, board unchanged', JSON.stringify(await S('gate')) === JSON.stringify(gs) && await p.evaluate(() => /HOLD-UNKNOWN-CODE/.test(document.querySelector('#b-gate .snappop').innerText)));
  await p.click('#b-gate .snappop [data-fix="0"]');
  let gst = await S('gate');
  check('the decision fix snaps "Add U to the sex domain" in and lets the value through', gst.dec.includes('d_sex_u') && gst.store.includes(sexU), gst);
  const specific = await p.evaluate(() => { const B = BOARDS.gate; const zip = Object.entries(B.spec.pieces).find(([, P]) => P.value && P.value.attr === 'zip' && P.value.code === 'HOLD-CONFLICT')[0]; return B.spec.fit(zip, 'store', B.state).ok; });
  check('a decision releases only its own holds: with U in sex on the record, the ZIP conflict is still held', specific === false, specific);
  await p.click('#b-gate .skit-sentence [data-out="d_sex_u"]');
  gst = await S('gate');
  check('taking the decision out walks the value back to the holds', !gst.store.includes(sexU) && gst.held.includes(sexU), gst);
  await p.click('#b-gate .skit-tray .chip[data-id="d_sex_u"]');
  gst = await S('gate');
  check('snapping the decision back in releases it from the holds again', gst.store.includes(sexU) && !gst.held.includes(sexU), gst);
  await setS('gate', {store: [], held: Object.keys(await p.evaluate(() => BOARDS.gate.spec.pieces)).filter(x => x.startsWith('v')), dec: []});
  await p.evaluate(() => { const B = BOARDS.gate; const id = Object.entries(B.spec.pieces).find(([, P]) => P.value && P.value.attr === 'ec_aid_category' && P.value.code === 'HOLD-BLANK')[0]; B.goHome(id); });
  await p.click('#b-gate .snappop [data-fix="0"]');
  const wf = await p.evaluate(() => { const B = BOARDS.gate; return Object.entries(B.spec.pieces).filter(([, P]) => P.value && P.value.release === 'aid_blank').map(([id]) => B.state.store.includes(id)); });
  check('a decision that lands through a fix releases every value it covers, not just the one asked about', wf.length === 4 && wf.every(Boolean), wf);
  const spans = await p.evaluate(() => {
    const b = BOARDS.gate;
    return Object.entries(b.spec.pieces).filter(([, P]) => P.value?.code === 'HOLD-REVERSED-SPAN')
      .map(([id]) => b.state.held.includes(id) && !b.fitOf(id).ok);
  });
  check('giving blanks a meaning cannot correct reversed dates on the same fields', spans.length === 3 && spans.every(Boolean), spans);
  check('a released value turns from red to green', await p.evaluate(() => { const c = [...document.querySelectorAll('#b-gate .skit-rail[data-rail="store"] .chip')].find(c => /ec_aid_category/.test(c.textContent) && /blank/.test(c.textContent)); return c && c.querySelector('.cb i').style.background.includes('29, 122, 79'); }));
  const release = await p.evaluate(() => D.gate.holds.map(h => [h.entity + '|' + h.attr + '|' + h.source_row, h.release]));

  // 4. two clocks
  const ck = await p.evaluate(() => { const out = []; for (const c of D.clocks.cutoffs){ BOARDS.clocks.set({asof: ['k_' + c.cutoff_id]}); const kpi = +document.querySelector('#o-clocks .skit-kpi b').textContent; const bars = document.querySelectorAll('#o-clocks rect.bar').length; const K = D.clocks.known[c.cutoff_id]; out.push([kpi === Object.values(K).reduce((a, b) => a + b, 0), bars === Object.values(K).filter(Boolean).length]); } return out; });
  check('each cutoff shows the kernel\'s own known counts, one bar per known month', ck.every(x => x[0] && x[1]), ck);
  await p.evaluate(() => BOARDS.clocks.set({asof: ['k_' + D.clocks.cutoffs[0].cutoff_id]}));
  await p.focus('#o-clocks .cutline'); await p.keyboard.press('ArrowRight');
  check('the cutoff line moves with the arrow keys, one cutoff at a time', await p.evaluate(() => BOARDS.clocks.state.asof[0] === 'k_' + D.clocks.cutoffs[1].cutoff_id && document.activeElement.classList.contains('cutline')));
  const dragged = await p.evaluate(() => {
    const g = document.querySelector('#o-clocks .cutline'), svg = g.ownerSVGElement, r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal.width;
    const x = r.right - 4, gb = g.getBoundingClientRect();     // the last cutoff (after every service month) sits at the right end
    const ev = (t, cx) => g.dispatchEvent(new PointerEvent(t, {bubbles: true, pointerId: 1, clientX: cx, clientY: gb.top + 40}));
    g.setPointerCapture = () => {}; ev('pointerdown', gb.left + gb.width / 2); ev('pointermove', x); ev('pointerup', x);
    return BOARDS.clocks.state.asof[0] === 'k_' + D.clocks.cutoffs.at(-1).cutoff_id;
  });
  check('dragging the cutoff line lands on the nearest cutoff', dragged);
  await p.close();

  // 5. the whole road: Curate and Staging
  const q = await open(PL, 1500);
  await q.click('[data-tab="curate"]'); await q.waitForTimeout(300);
  const teeth = await q.evaluate(() => ADJ_IDS.map(a => [a, SnapKit.teethOf(CSNAP.spec, a, {on: []}).join(), Object.keys(simulate([]).holds).filter(c => (simulate([a]).holds[c] || 0) < (simulate([]).holds[c] || 0) && simulate([a]).refusedUnits.length <= simulate([]).refusedUnits.length).join()]));
  check('a choice\'s tabs are exactly the kinds of hold the page gate says it releases', teeth.every(([, t, r]) => t.split(',').sort().join() === r.split(',').sort().join()), teeth);
  check('Undo D-PIPE-01 has no tabs: holds that vanish with a refused unit are not released', await q.evaluate(() => SnapKit.teethOf(CSNAP.spec, 'no_ec_format', {on: []}).length === 0));
  await dragTo(q, '#cursnap .skit-tray .chip[data-id="sex_u"]', '#cursnap .skit-rail[data-rail="on"]');
  check('snapping a choice turns its card on and re-runs the gate', await q.evaluate(() => CUR.on.join() === 'sex_u' && document.querySelector('#adjs .adj[data-adj="sex_u"]').classList.contains('on')));
  await q.click('#adjs .adj[data-adj="zip_pad"]');
  check('flipping a card puts its piece on the rail', await q.evaluate(() => CSNAP.state.on.join() === 'sex_u,zip_pad' && !!document.querySelector('#cursnap .skit-sentence .chip[data-id="zip_pad"]')));
  const h0 = await q.evaluate(() => CSNAP.history.length);
  await q.click('#adjs .adj[data-adj="aid_blank"]');
  await q.click('#cursnap .skit-undo');
  check('one Undo after a card flip undoes just that flip', await q.evaluate(() => CUR.on.join() === 'sex_u,zip_pad'), await q.evaluate(() => [CUR.on, CSNAP.history.length]));
  check('the card flips were each an undo step', h0 >= 2, h0);
  check('the evidence badge is neutral for a mix the kernel never ran', await q.evaluate(() => document.querySelector('#curside .wit').classList.contains('unv')));
  await q.click('#cursnap .skit-tray .chip[data-id="no_ec_format"]');
  const ref = await q.evaluate(() => ({on: CUR.on.join(), text: (document.querySelector('#cursnap .snappop') || {}).innerText || ''}));
  check('a choice that only blocks data is refused with what it breaks, the gate untouched', ref.on === 'sex_u,zip_pad' && /refuses \d+ more unit/.test(ref.text), ref);
  await q.click('#cursnap .snappop [data-fix="0"]');
  check('"snap it in anyway" applies it', await q.evaluate(() => CUR.on.includes('no_ec_format')));
  const curRel = await q.evaluate(rel => rel.map(([k, r]) => { const h = HOLDS.find(x => x.e + '|' + x.a + '|' + x.sr === k); return [k, r, h ? releasers({b: h.b, sr: h.sr, e: h.e, a: h.a}) : null]; }), release);
  check('the explainer\'s gate decisions release the same holds the Curate gate (checked against the kernel) releases', curRel.every(([, r, rs]) => rs && (r ? rs.includes(r) : rs.length === 0)), curRel);
  await q.click('#adjs .adj[data-adj="zip_pad"]'); await q.click('#adjs .adj[data-adj="zip_pad"]');
  const cardRef = await q.evaluate(() => ({on: CUR.on.join(), pop: !!document.querySelector('#cursnap .snappop')}));
  check('a card goes through the board\'s fit check: with D-PIPE-01 undone, ZIP padding has nothing to release and is refused', !cardRef.on.split(',').includes('zip_pad') && cardRef.pop, cardRef);
  await q.evaluate(() => { window.matchMedia = () => ({matches: true}); CUR.on = []; renderCurate(); CSNAP.set({on: ['sex_u', 'aid_blank']}); });
  await q.evaluate(() => CSNAP.replay());
  check('Curate\'s replay ends on the same choices, and the cards agree', await q.evaluate(() => CUR.on.join() === 'sex_u,aid_blank' && [...document.querySelectorAll('#adjs .adj.on')].map(x => x.dataset.adj).join() === 'sex_u,aid_blank'));

  await q.click('[data-tab="intake"]'); await q.click('[data-file="ec_claims_header_2024Q1.csv"]'); await q.waitForTimeout(200);
  const st0 = await q.evaluate(() => ({clash: document.querySelectorAll('#stagesnap .teeth .t.clash').length, on: document.querySelectorAll('#stagesnap .skit-sentence .chip').length}));
  check('East Calder, with the Curate choices just replayed (D-PIPE-01 not undone): every staged column fits', st0.clash === 0 && st0.on > 10, st0);
  await q.evaluate(() => { CUR.on = ['no_ec_format']; }); await q.click('[data-file="bb_claims_header_2024Q1.csv"]'); await q.click('[data-file="ec_claims_header_2024Q1.csv"]');
  const und = await q.evaluate(() => document.querySelectorAll('#stagesnap .skit-rail[data-rail="with"] .chip').length);
  check('with D-PIPE-01 undone on the Curate tab, Staging starts without the declared format', und === 0, und);
  await q.evaluate(() => { CUR.on = []; }); await q.click('[data-file="bb_claims_header_2024Q1.csv"]'); await q.click('[data-file="ec_claims_header_2024Q1.csv"]');
  const st1 = await q.evaluate(() => ({clash: document.querySelectorAll('#stagesnap .teeth .t.clash').length, decl: !!document.querySelector('#stagesnap .skit-sentence .chip[data-id="d:D-PIPE-01"]')}));
  check('...with the declared format snapped in, no column clashes', st1.decl && st1.clash === 0, st1);
  await q.click('#stagesnap [data-out="d:D-PIPE-01"]');
  const st2 = await q.evaluate(() => {
    const f = FILES.find(x => x.file === 'ec_claims_header_2024Q1.csv'), map = D.mappings.header.EC;
    const red = [...document.querySelectorAll('#stagesnap .skit-sentence .chip')].filter(c => c.querySelector('.teeth .t.clash')).map(c => c.dataset.id.slice(2)).sort();
    // the page gate's own type check over each column's sampled values, with no declared format
    const gateRefuses = f.cols.filter(c => map[c.name] && c.top.some(([v]) => !typeOk((D.gate_terms[map[c.name]] || {}).type, v))).map(c => c.name).sort();
    return {red, gateRefuses};
  });
  check('without the declared format, the red columns include every one the page gate\'s type check refuses', st2.gateRefuses.length > 0 && st2.gateRefuses.every(c => st2.red.includes(c)), st2);
  await q.click('[data-file="bb_claims_header_2024Q1.csv"]');
  const bb = await q.evaluate(() => ({clash: document.querySelectorAll('#stagesnap .teeth .t.clash').length, with: document.querySelectorAll('#stagesnap .skit-rail[data-rail="with"] .chip').length, on: document.querySelectorAll('#stagesnap .skit-sentence .chip').length}));
  check('Bluebonnet sends YYYY-MM-DD: no declared format needed, nothing clashes', bb.clash === 0 && bb.with === 0 && bb.on > 10, bb);
  await q.click('#stagesnap .skit-tray .chip[data-id="c:claim_id"]');
  check('a column with no dictionary key is refused: it stays in intake', await q.evaluate(() => /no dictionary key/.test((document.querySelector('#stagesnap .snappop') || {}).innerText || '')));
  await q.evaluate(() => { CUR.on = []; }); await q.click('[data-file="ec_eligibility.csv"]');
  const bl = await q.evaluate(() => ({inTray: !!document.querySelector('#stagesnap .skit-tray .chip[data-id="c:aid_category"]'), dod: !!document.querySelector('#stagesnap .skit-sentence .chip[data-id="c:dod"]')}));
  check('blanks fit only with a declared meaning: aid category waits in the tray (held), date of death snaps in', bl.inTray && bl.dod, bl);
  await q.evaluate(() => { CUR.on = ['aid_blank']; }); await q.click('[data-file="bb_eligibility.csv"]'); await q.click('[data-file="ec_eligibility.csv"]');
  check('with the blank declared on Curate, aid category snaps in', await q.evaluate(() => !!document.querySelector('#stagesnap .skit-sentence .chip[data-id="c:aid_category"]')));
  await q.close();

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(`${n - failed.length}/${n} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
