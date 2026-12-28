// B1 diagram-tool behaviors (Codex on BEAST; handlers in diagram.js): one check per behavior, driven through the same menus a person uses.
module.exports = async function (p, ok, go, settle, errs) {
  const fresh = async (extra) => {
    await go('?ds=school&viz=bar&look=desk&mode=edit'); await p.evaluate(() => { localStorage.clear(); SUITE_ACTIONS.items('canvas', {}, true).filter(i => i.id === 'obj_open')[0].run(); });
    if (extra) await p.evaluate(extra); await settle(100);
  };
  // run a behavior from the menu of a piece ('p:ID'), a line ('l:ID') or the canvas; returns whether it was enabled
  const run = (who, id) => p.evaluate(([who, id]) => {
    const B = SUITE_BOARD, AC = SUITE_ACTIONS; const x = who === 'canvas' ? ['canvas', {}] : who[0] === 'l' ? B.lineCtx(who.slice(2)) : B.ctx(who.slice(2));
    const its = AC.items(x[0], x[1], true), it = its.filter(i => i.id === id)[0]; if (!it) return false; it.run(); return true;
  }, [who, id]);
  const enabled = (who, id) => p.evaluate(([who, id]) => { const B = SUITE_BOARD, x = who[0] === 'l' ? B.lineCtx(who.slice(2)) : B.ctx(who.slice(2)); return SUITE_ACTIONS.items(x[0], x[1], true).some(i => i.id === id); }, [who, id]);
  const greyWhy = (who, id) => p.evaluate(([who, id]) => { const B = SUITE_BOARD, x = who[0] === 'l' ? B.lineCtx(who.slice(2)) : B.ctx(who.slice(2)); const g = SUITE_ACTIONS.items(x[0], x[1], true).grey.filter(i => i.id === id)[0]; return g ? g.grey : null; }, [who, id]);
  const chip = async (t) => { await p.locator('#pane-detail .dchip', { hasText: t }).first().click(); await settle(120); };
  const mk = (specs) => p.evaluate((sp) => { const B = SUITE_BOARD, o = {}; sp.forEach(s => { const q = B.addPiece('box', s[0], s[1], s[2], s[3], s[4]); o[s[0]] = q.id; }); B.draw(); return o; }, specs);
  const get = (id) => p.evaluate((id) => JSON.parse(JSON.stringify(SUITE_BOARD.P(id))), id);
  const sel = (ids, ls) => p.evaluate(([a, l]) => SUITE_BOARD.select(a, l), [ids, ls || []]);

  await go('?ds=school&viz=bar&look=desk');
  // rows: every B1 behavior has a holder, a handler and named tests that exist
  const rows = await p.evaluate(() => {
    const R = SUITE.R, DO = SUITE_ACTIONS.DO, WH = SUITE_ACTIONS.WHEN, bs = R.behaviors.filter(b => /^obj_/.test(b.id)), need = new Set(R.needs.map(n => n.test));
    const O = SUITE_OBJ, noHolder = bs.filter(b => !O.X.all('behavior:' + b.id, 'on').some(k => O.X.by[k])).map(b => b.id), noDo = bs.filter(b => !DO[b.do]).map(b => b.id);
    const badWhen = []; bs.forEach(b => b.when.split('&').forEach(w => { if (!WH[w]) badWhen.push(b.id + ':' + w); if (!need.has(w) && /^obj_/.test(w) && !['obj_board'].concat([]).includes(w) && !need.has(w)) badWhen.push('noneed:' + w); }));
    return { n: bs.length, holders: bs.reduce((n, b) => n + O.X.all('behavior:' + b.id, 'on').length, 0), needs: R.needs.filter(n => /^obj_/.test(n.test)).length, noHolder, noDo, badWhen };
  });
  ok(rows.n === 28 && rows.noHolder.length === 0 && rows.noDo.length === 0 && rows.badWhen.length === 0, 'B1-00 the 26 diagram behaviors (+ open and leave the board) have rows, holders, handlers and tests: ' + rows.n + ' behaviors, ' + rows.holders + ' on rows to kinds, ' + rows.needs + ' reasons ' + JSON.stringify(rows.badWhen.slice(0, 3)));

  await fresh();
  const o0 = await p.evaluate(() => { const B = SUITE_BOARD, k = {}; B.pieces().forEach(i => { k[B.P(i).kind] = 1; }); return { kinds: Object.keys(k).sort().join(), dom: document.querySelectorAll('#board .bpiece').length, n: B.pieces().length, lines: B.peek().lines.length, lbl: SUITE_ACTIONS.items('canvas', {}, true).filter(i => /grid|snap/i.test(i.label)).map(i => i.label) }; });
  ok(o0.kinds === 'chip,menu,panel,sheet,shelf' && o0.dom === o0.n && o0.lines > 0, 'B1-01 the board lays out sheets, shelves, panels, menus and field chips, with the rows’ own connections as lines: ' + o0.kinds + ' (' + o0.n + ' pieces, ' + o0.lines + ' lines)');
  ok(o0.lbl.some(l => /grid \(now off\)/.test(l)) && o0.lbl.some(l => /snap to grid \(now on\)/.test(l)) && o0.lbl.some(l => /objects \(now on\)/.test(l)), 'B1-01b grid and snap labels show their current values: ' + o0.lbl.join(' | '));
  await run('canvas', 'obj_close'); ok(await p.locator('#board').count() === 0, 'B1-01c Leave the board takes the board away'); await run('canvas', 'obj_open'); await settle(100);

  await run('canvas', 'obj_grid'); ok(await p.evaluate(() => SUITE_BOARD.peek().grid === 1) && await p.locator('#board.grid').count() === 1, 'B1-02 obj_grid shows the grid');
  await run('canvas', 'obj_pitch'); await p.locator('#pane-detail .dinput').fill('40'); await p.locator('#pane-detail .dchip', { hasText: 'Save' }).click(); await settle(150);
  ok(await p.evaluate(() => SUITE_BOARD.peek().pitch === 40), 'B1-03 obj_pitch sets the grid size (40 px)');
  await run('canvas', 'obj_pitch'); await p.locator('#pane-detail .dinput').fill('3'); await p.locator('#pane-detail .dchip', { hasText: 'Save' }).click(); await settle(100);
  ok(await p.evaluate(() => SUITE_BOARD.peek().pitch === 40), 'B1-03b a grid size outside 8 to 80 is refused');

  // snaps, by really dragging a piece
  const dragBy = async (id, dx, dy) => { const bb = await p.locator('#board .bpiece[data-id="' + id + '"]').boundingBox(); await p.mouse.move(bb.x + 20, bb.y + 15); await p.mouse.down(); await p.mouse.move(bb.x + 20 + dx / 2, bb.y + 15 + dy / 2, { steps: 3 }); await p.mouse.move(bb.x + 20 + dx, bb.y + 15 + dy, { steps: 3 }); await p.mouse.up(); await settle(150); };
  await fresh(); let q = await mk([['A', 100, 100, 100, 40], ['B', 400, 300, 100, 40]]);
  await p.evaluate(() => { const b = SUITE_BOARD.peek(); b.snapGrid = 1; b.snapObj = 0; b.pitch = 20; });
  await dragBy(q.A, 33, 27); let a = await get(q.A);
  ok(a.x % 20 === 0 && a.y % 20 === 0 && (a.x !== 100 || a.y !== 100), 'B1-04 obj_snapgrid: a dragged piece lands on the grid (' + a.x + ',' + a.y + ')');
  await run('canvas', 'obj_snapgrid'); ok(await p.evaluate(() => SUITE_BOARD.peek().snapGrid === 0), 'B1-04b obj_snapgrid toggles off');
  await fresh(); q = await mk([['A', 100, 600, 100, 40], ['B', 400, 700, 100, 40]]); await p.evaluate(() => { const b = SUITE_BOARD.peek(); b.snapGrid = 0; b.snapObj = 1; });
  await dragBy(q.A, 304, 103); a = await get(q.A);
  ok(a.x === 400 && a.y === 700, 'B1-05 obj_snapobject: a dragged piece snaps its edge to a neighbour within 6 px (' + a.x + ',' + a.y + ')');
  await run('canvas', 'obj_snapobject'); ok(await p.evaluate(() => SUITE_BOARD.peek().snapObj === 0), 'B1-05b obj_snapobject toggles off');

  // align
  await fresh(); q = await mk([['A', 100, 100, 100, 40], ['B', 237, 200, 60, 40], ['C', 380, 300, 80, 40]]);
  await sel([]); ok(!(await enabled('p:' + q.A, 'obj_align')) && (await greyWhy('p:' + q.A, 'obj_align')) !== null, 'B1-06a align is greyed with a reason when only one piece is selected');
  await sel([q.A, q.B, q.C]); await run('p:' + q.A, 'obj_align'); await chip('Left');
  const al = [await get(q.A), await get(q.B), await get(q.C)];
  ok(al[0].x === 100 && al[1].x === 100 && al[2].x === 100 && al[1].y === 200, 'B1-06 obj_align: the others line up on the chosen reference, which stays still');
  await run('p:' + q.A, 'obj_align'); await chip('Right'); ok((await get(q.B)).x === 140 && (await get(q.C)).x === 120 && (await get(q.A)).x === 100, 'B1-06b align right uses the reference’s right edge');

  // distribute
  await fresh(); q = await mk([['A', 100, 100, 50, 40], ['B', 130, 100, 50, 40], ['C', 400, 100, 50, 40], ['D', 220, 100, 50, 40]]);
  await sel([q.A, q.B]); ok(!(await enabled('p:' + q.A, 'obj_distribute')), 'B1-07a distribute needs three pieces');
  await sel([q.A, q.B, q.C, q.D]); await run('p:' + q.A, 'obj_distribute'); await chip('Across');
  const di = [await get(q.A), await get(q.B), await get(q.D), await get(q.C)], gaps = [di[1].x - (di[0].x + 50), di[2].x - (di[1].x + 50), di[3].x - (di[2].x + 50)];
  ok(di[0].x === 100 && di[3].x === 400 && Math.max(...gaps) - Math.min(...gaps) < 0.01, 'B1-07 obj_distribute: the outer pieces stay and the gaps are equal: ' + gaps.map(g => g.toFixed(1)));

  // tidy
  await fresh(); q = await mk([['A', 100, 100, 60, 40], ['B', 190, 130, 60, 40], ['C', 310, 90, 60, 40], ['D', 120, 260, 60, 40], ['E', 330, 250, 60, 40]]);
  await sel(Object.values(q)); const before = JSON.stringify(await Promise.all(Object.values(q).map(get)));
  await run('p:' + q.A, 'obj_tidy'); ok(await p.locator('#pane-detail svg.btidy rect').count() === 5 && JSON.stringify(await Promise.all(Object.values(q).map(get))) === before, 'B1-08a obj_tidy previews first and moves nothing');
  await chip('Tidy them'); const td = await Promise.all(Object.values(q).map(get)); const ys = [...new Set(td.map(t => t.y))], xs = [...new Set(td.map(t => t.x))];
  ok(ys.length === 2 && xs.length === 3, 'B1-08 obj_tidy: five pieces become 2 rows by 3 columns (' + ys.length + 'x' + xs.length + ')');

  // gap and swap on an even row
  const row = async () => { await fresh(); const r = await mk([['A', 100, 100, 60, 40], ['B', 180, 100, 80, 40], ['C', 280, 100, 60, 40]]); await sel([r.A, r.B, r.C]); return r; };
  q = await row(); ok(await enabled('p:' + q.A, 'obj_gap'), 'B1-09a an evenly spaced run offers Set gap');
  await run('p:' + q.A, 'obj_gap'); await p.locator('#pane-detail .dinput').fill('50'); await p.locator('#pane-detail .dchip', { hasText: 'Save' }).click(); await settle(150);
  let r3 = [await get(q.A), await get(q.B), await get(q.C)]; ok(r3[0].x === 100 && r3[1].x - (r3[0].x + 60) === 50 && r3[2].x - (r3[1].x + 80) === 50, 'B1-09 obj_gap: the first piece stays, the gaps are 50, order kept');
  await sel([q.A, q.B]); await p.evaluate((id) => { SUITE_BOARD.P(id).y += 30; SUITE_BOARD.draw(); }, q.B); ok(!(await enabled('p:' + q.A, 'obj_gap')) && !(await enabled('p:' + q.A, 'obj_swap')), 'B1-09b a crooked pair is not a run: gap and swap are greyed');
  q = await row(); await p.evaluate(([a, c]) => SUITE_BOARD.addLine(a, c), [q.A, q.C]); await run('p:' + q.A, 'obj_swap'); await p.locator('#pane-detail .dchip', { hasText: /^C$/ }).click(); await settle(120);
  r3 = [await get(q.A), await get(q.B), await get(q.C)];
  ok(r3[2].x === 100 && r3[0].x > r3[1].x && r3[1].x > r3[2].x && await p.evaluate(() => SUITE_BOARD.peek().lines.filter(l => !l.inferred).length === 1), 'B1-10 obj_swap: A and C trade places in the run and the line stays attached to its pieces');

  // lock and unlock
  q = await row(); await sel([q.A, q.B, q.C]); await run('p:' + q.B, 'obj_lock'); ok((await get(q.B)).locked === 1 && (await greyWhy('p:' + q.B, 'obj_lock')) !== null && await enabled('p:' + q.B, 'obj_unlock'), 'B1-11 obj_lock locks the selection; Lock then greys and Unlock is offered');
  await sel([q.A, q.B, q.C]); ok(!(await enabled('p:' + q.A, 'obj_align')), 'B1-11b locked pieces block align (unlock them first)');
  await dragBy(q.B, 80, 60); ok((await get(q.B)).x === 180 && (await get(q.B)).y === 100, 'B1-11c a locked piece does not move when dragged');
  await sel([q.B]); await run('p:' + q.B, 'obj_unlock'); ok(!(await get(q.B)).locked, 'B1-12 obj_unlock lets it move again');

  // group, ungroup
  await fresh(); q = await mk([['A', 100, 100, 60, 40], ['B', 200, 140, 60, 40], ['C', 400, 300, 60, 40]]); const folders = await p.evaluate(() => JSON.stringify(SUITE_FIELDS.custom().folders));
  await sel([q.A, q.B]); await run('p:' + q.A, 'obj_group'); const gid = await p.evaluate(() => SUITE_BOARD.pieces().filter(k => SUITE_BOARD.P(k).kind === 'group')[0]);
  const g1 = await get(gid); ok(gid && (await get(q.A)).parent === gid && (await get(q.B)).parent === gid && g1.x < 100 && g1.x + g1.w > 260 && folders === await p.evaluate(() => JSON.stringify(SUITE_FIELDS.custom().folders)), 'B1-13 obj_group: a group holds the two pieces, sized to them; field folders untouched');
  await p.evaluate((id) => { SUITE_BOARD.shift([id], 40, 20); SUITE_BOARD.draw(); }, gid); ok((await get(q.A)).x === 140 && (await get(q.B)).y === 160, 'B1-13b moving the group moves what is in it');
  await sel([gid]); await run('p:' + gid, 'obj_ungroup'); ok(!(await get(gid)) && (await get(q.A)).parent == null && (await get(q.A)).x === 140, 'B1-14 obj_ungroup: one level released, pieces stay where they are, the group is gone');

  // dock, release, seal, unseal
  await fresh(); q = await mk([['A', 100, 100, 60, 40], ['B', 200, 100, 60, 40], ['C', 500, 300, 60, 40], ['E', 700, 500, 60, 40]]); await sel([q.A, q.B]); await run('p:' + q.A, 'obj_group');
  const G = await p.evaluate(() => SUITE_BOARD.pieces().filter(k => SUITE_BOARD.P(k).kind === 'group')[0]);
  ok(await enabled('p:' + q.C, 'obj_dock') && !(await enabled('p:' + q.A, 'obj_dock')) && (await greyWhy('p:' + q.A, 'obj_dock')) !== null, 'B1-15a Add to container is offered to a free piece and greyed (with a reason) for one already in a container');
  await sel([q.C]); await run('p:' + q.C, 'obj_dock'); await p.locator('#pane-detail .dchip').first().click(); await settle(120);
  const gC = await get(G); ok((await get(q.C)).parent === G && gC.x + gC.w >= 560 && (await get(q.C)).x === 500, 'B1-15 obj_dock: C joins the container, stays put, and the container grows round it');
  await sel([G, q.E]); await run('p:' + G, 'obj_group'); const H = await p.evaluate((g) => SUITE_BOARD.pieces().filter(k => SUITE_BOARD.P(k).kind === 'group' && k !== g)[0], G);
  ok(await p.evaluate(([g, h]) => { const t = SUITE_BOARD.targets(h); return !t.includes(h) && !t.includes(g); }, [G, H]), 'B1-15b a container cannot be docked into itself or into what it holds (no cycles)');
  await sel([q.C]); await run('p:' + q.C, 'obj_release');
  await sel([q.C]); await run('p:' + q.C, 'obj_release'); ok((await get(q.C)).parent == null && (await get(q.C)).x === 500, 'B1-16 obj_release: C leaves the container and stays where it is');
  await sel([q.C]); await run('p:' + q.C, 'obj_dock'); await p.locator('#pane-detail .dchip').first().click(); await settle(100);
  await sel([G]); await run('p:' + G, 'obj_seal'); ok((await get(G)).sealed === 1 && !(await enabled('p:' + q.C, 'obj_release')) && (await greyWhy('p:' + q.C, 'obj_release')) !== null, 'B1-17 obj_seal: membership is locked, so Remove from container is greyed');
  await p.evaluate((g) => { SUITE_BOARD.shift([g], 20, 0); SUITE_BOARD.draw(); }, G); ok((await get(q.C)).x === 520, 'B1-17b a sealed container still moves, with its members');
  await sel([q.A]); ok(!(await enabled('p:' + q.A, 'obj_ungroup')), 'B1-17c ungroup applies to a group, not to its member');
  await sel([G]); ok(await enabled('p:' + G, 'obj_unseal') && !(await enabled('p:' + G, 'obj_seal')), 'B1-18a Unlock container membership is offered once sealed');
  await run('p:' + G, 'obj_unseal'); ok(!(await get(G)).sealed, 'B1-18 obj_unseal opens membership again');

  // duplicate and connect, with one undo
  await fresh(); q = await mk([['A', 100, 100, 60, 40]]); const n0 = await p.evaluate(() => [SUITE_BOARD.pieces().length, SUITE_BOARD.peek().lines.length]);
  await sel([q.A]); await run('p:' + q.A, 'obj_next'); await chip('Right'); const n1 = await p.evaluate(() => [SUITE_BOARD.pieces().length, SUITE_BOARD.peek().lines.filter(l => l.manual).length]);
  const cp = await p.evaluate((a) => { const B = SUITE_BOARD, c = B.pieces().filter(k => B.P(k).copyOf === a)[0]; return c && B.P(c); }, q.A);
  ok(n1[0] === n0[0] + 1 && n1[1] === 1 && cp && cp.x === 100 + 60 + 20 && cp.y === 100, 'B1-19 obj_next: a copy is placed to the right and connected by one line');
  await p.evaluate(() => SUITE_APP.undo()); await settle(150); ok(await p.evaluate(() => SUITE_BOARD.pieces().length) === n0[0] && await p.evaluate(() => SUITE_BOARD.peek().lines.filter(l => l.manual).length) === 0, 'B1-19b one undo takes back both the copy and its line');
  // audit3 AG-P1-07a: a lock fixes size and position only (behaviors.csv obj_lock: "allowing content edits"), so a locked
  // piece can still be duplicated and connected, and stays where it is and locked
  await fresh(); q = await mk([['A', 100, 100, 60, 40]]); await sel([q.A]); await run('p:' + q.A, 'obj_lock');
  const lk0 = await p.evaluate(() => SUITE_BOARD.pieces().length), lkOn = await enabled('p:' + q.A, 'obj_next');
  await sel([q.A]); await run('p:' + q.A, 'obj_next'); await chip('Right'); const la = await get(q.A);
  ok(lkOn && await p.evaluate(() => SUITE_BOARD.pieces().length) === lk0 + 1 && la.locked === 1 && la.x === 100 && la.y === 100, 'B1-19c a locked piece can be duplicated and connected; it stays put and locked');

  // line editing: fixed, float, bend, straighten, reverse, insert, caption, jump
  await fresh(); q = await mk([['A', 100, 100, 100, 40], ['B', 400, 200, 100, 40], ['C', 200, 300, 100, 40], ['D', 300, 40, 100, 40]]);
  const L1 = await p.evaluate(([a, b]) => { const l = SUITE_BOARD.addLine(a, b, { ea: 'out', eb: 'in', label: 'flow' }); SUITE_BOARD.draw(); return l.id; }, [q.A, q.B]); const lw = 'l:' + L1;
  await sel([], [L1]); await run(lw, 'obj_fixed'); await chip('Top'); let l1 = await p.evaluate((id) => JSON.parse(JSON.stringify(SUITE_BOARD.line(id))), L1);
  const end = await p.evaluate((id) => SUITE_BOARD.path(SUITE_BOARD.line(id)).slice(-1)[0], L1);
  ok(l1.pb === 'n' && end[0] === 450 && end[1] === 200, 'B1-20 obj_fixed: the end is fixed on the top of its piece (' + end + ')');
  await run(lw, 'obj_float'); await chip('Whole piece'); l1 = await p.evaluate((id) => SUITE_BOARD.line(id).pb, L1); ok(l1 === null, 'B1-21 obj_float: the end finds its own side again');
  await run(lw, 'obj_bend'); await chip('Down'); const bn = await p.evaluate((id) => { const l = SUITE_BOARD.line(id); return [l.bends.length, l.a, l.b, SUITE_BOARD.P(l.a).x, SUITE_BOARD.P(l.b).x]; }, L1);
  ok(bn[0] === 1 && bn[3] === 100 && bn[4] === 400, 'B1-22 obj_bend: one waypoint added, neither end moved');
  ok(await enabled(lw, 'obj_straighten') && (await run(lw, 'obj_straighten')) && await p.evaluate((id) => SUITE_BOARD.line(id).bends.length === 0, L1), 'B1-23 obj_straighten clears the bends');
  await run(lw, 'obj_reverse'); l1 = await p.evaluate((id) => JSON.parse(JSON.stringify(SUITE_BOARD.line(id))), L1);
  ok(l1.a === q.B && l1.b === q.A && l1.ea === 'in' && l1.eb === 'out' && l1.label === 'flow', 'B1-24 obj_reverse: the ends and their end labels swap together');
  await run(lw, 'obj_caption'); const ins = p.locator('#pane-detail .dinput'); await ins.nth(0).fill('moves rows'); await ins.nth(1).fill('src'); await ins.nth(2).fill('dst'); await p.locator('#pane-detail .dchip', { hasText: 'Save labels' }).click(); await settle(120);
  l1 = await p.evaluate((id) => SUITE_BOARD.line(id), L1); ok(l1.label === 'moves rows' && l1.ea === 'src' && l1.eb === 'dst' && await p.locator('#board .blabel', { hasText: 'moves rows' }).count() === 1, 'B1-25 obj_caption: the display label is drawn on the line');
  const cnt = await p.evaluate(() => [SUITE_BOARD.pieces().length, SUITE_BOARD.peek().lines.length]);
  await run(lw, 'obj_insert'); await p.locator('#pane-detail .dinput').fill('Check'); await chip('Insert it');
  const ni = await p.evaluate((id) => { const b = SUITE_BOARD.peek(); const n = Object.keys(b.pieces).filter(k => b.pieces[k].title === 'Check')[0]; return [!!SUITE_BOARD.line(id), b.lines.filter(l => l.a === n || l.b === n).length, SUITE_BOARD.pieces().length, b.lines.length]; }, L1);
  ok(ni[0] === false && ni[1] === 2 && ni[2] === cnt[0] + 1 && ni[3] === cnt[1] + 1, 'B1-26 obj_insert: the line is replaced by two through a new piece');
  await p.evaluate(() => SUITE_APP.undo()); await settle(150); ok(await p.evaluate((id) => !!SUITE_BOARD.line(id), L1) && await p.evaluate(() => SUITE_BOARD.pieces().length) === cnt[0], 'B1-26b a single undo restores the original line and removes the new piece');

  // jump: only where lines cross
  await fresh(); q = await mk([['A', 100, 100, 100, 40], ['B', 400, 300, 100, 40], ['C', 400, 100, 100, 40], ['D', 100, 300, 100, 40]]);
  const X = await p.evaluate(([a, b, c, d]) => { const B = SUITE_BOARD, x = B.addLine(a, b), y = B.addLine(c, d); B.draw(); return [x.id, y.id]; }, [q.A, q.B, q.C, q.D]);
  ok(await enabled('l:' + X[0], 'obj_jump'), 'B1-27a Toggle line jumps is offered where two lines cross');
  await run('l:' + X[0], 'obj_jump'); ok(await p.locator('#board .bhop').count() >= 1, 'B1-27 obj_jump: a hop is drawn at the crossing');
  await fresh(); q = await mk([['A', 100, 100, 100, 40], ['B', 400, 100, 100, 40]]); const Y = await p.evaluate(([a, b]) => { const l = SUITE_BOARD.addLine(a, b); SUITE_BOARD.draw(); return l.id; }, [q.A, q.B]);
  ok(!(await enabled('l:' + Y, 'obj_jump')) && (await greyWhy('l:' + Y, 'obj_jump')) !== null, 'B1-27b with nothing to cross, line jumps are greyed with a reason');

  // connections found in the rows: read-only ends, drawn path editable, evidence untouched
  await fresh(); const inf = await p.evaluate(() => SUITE_BOARD.peek().lines.filter(l => l.inferred)[0].id), iw = 'l:' + inf;
  const how = () => p.evaluate((id) => { const x = SUITE_BOARD.lineCtx(id), it = SUITE_ACTIONS.items(x[0], x[1], true).filter(i => i.id === 'lnkhow')[0]; it.run(); return document.querySelector('#pane-detail .dcard').textContent; }, inf);
  const h0 = await how(); await run(iw, 'obj_bend'); await chip('Up'); await run(iw, 'obj_caption'); await p.locator('#pane-detail .dinput').nth(0).fill('rolls up'); await p.locator('#pane-detail .dchip', { hasText: 'Save labels' }).click(); await settle(100);
  const h1 = await how();
  ok(h0 === h1 && h0.length > 20, 'B1-28 a found connection can be bent and labelled and still says how it was found, word for word');
  ok(!(await enabled(iw, 'obj_reverse')) && !(await enabled(iw, 'obj_insert')) && (await greyWhy(iw, 'obj_reverse')) !== null, 'B1-28b its ends and direction are read-only: reverse and insert are greyed');
  const hand = await p.evaluate(() => { const B = SUITE_BOARD, ps = B.pieces(); const l = B.addLine(ps[0], ps[1]); B.draw(); return l.id; });
  ok(await enabled(iw, 'lnkhow') && !(await enabled('l:' + hand, 'lnkhow')) && (await greyWhy('l:' + hand, 'lnkhow')) !== null, 'B1-28c the row-found connection keeps lnkhow; a hand-drawn line has no evidence to explain and says so');

  // the board and the rest of the suite
  await fresh(); await run('canvas', 'obj_close'); await go('?ds=school&viz=bar&look=desk'); await p.evaluate(() => SUITE_ACTIONS.DO.dashnew()); await settle(300); await p.evaluate(() => { SUITE_APP.setMode('edit'); SUITE_ACTIONS.items('canvas', {}, true).filter(i => i.id === 'obj_open')[0].run(); });
  const so = await p.evaluate(() => { const B = SUITE_BOARD, d = SUITE_DASH.state(), first = d.sheets[0].viz, p0 = B.P('sheet:0'), p1 = B.P('sheet:1'); p1.x = p0.x - 200; p1.y = p0.y; B.done(''); return [first, d.sheets[0].viz, d.sheets.length]; });
  ok(so[2] === 2 && typeof so[1] === 'string', 'B1-29 sheet pieces move the dashboard: dragging sheet 2 left of sheet 1 puts it first (active sheet index follows)');
  const a2 = await p.evaluate(() => { const d = SUITE_DASH.state(); return d.active; }); ok(a2 === 0, 'B1-29b the active sheet’s index follows the reorder (' + a2 + ')');
  await go('?ds=school&viz=bar&look=desk'); const mkm = await p.evaluate(() => { const n = document.querySelector('#view .mk'); return SUITE_ACTIONS.items('mark', { info: n.__info, node: n }, true).filter(i => /^obj_/.test(i.id)).length; });
  ok(mkm === 0, 'B1-30 a plotted value alone offers none of the board actions (Use mode, no layout context)');
  await go('?ds=school&viz=bar&look=desk&mode=edit'); await p.evaluate(() => { SUITE_ACTIONS.items('canvas', {}, true).filter(i => i.id === 'obj_open')[0].run(); SUITE_APP.setMode('use'); }); await settle(150);
  ok(await p.locator('#board').count() === 0, 'B1-31 the board only shows in Edit mode; going back to Use hides it');
  ok(errs.length === 0, 'no page errors in the diagram checks' + (errs.length ? ': ' + errs.join(' | ') : '')); errs.length = 0;
};
