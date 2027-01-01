// The complete semantic layer on two rich sources (world data from Gapminder Fast Track + mledoze borders; Gearwell lite, synthetic):
// the network view, key flags (tall beside the star), the colour rule, the source band + grain tab + rich tooltip on objects.
// Called from test_suite.js; also alone: node test_layer.js
module.exports = async function (p, ok, go, settle, errs) {
  const st = () => p.evaluate(() => ({ ds: SUITE_APP.st.ds, viz: SUITE_APP.st.viz, enc: SUITE_APP.st.enc, filters: (SUITE_APP.st.filters || []).map(f => [f[0], f[1], f[2], Array.isArray(f[3]) ? f[3].length : f[3]]) }));
  const kept = () => p.evaluate(() => { const s = SUITE_APP.st, rows = window.SUITE.D[s.ds] || []; return [SUITE_FILTERS.apply(rows, (s.filters || []).filter(f => f.length !== 2)).length, rows.length]; });

  // ---- L-01: Studio opens on real data with depth (rows/rules.csv start_dataset)
  await go(''); await p.evaluate(() => { localStorage.clear(); sessionStorage.clear(); }); await go(''); await settle(1200);   /* a fresh visitor: nothing remembered */
  const s0 = await st(); ok(s0.ds === 'gw-month', 'L-01a Studio opens on the Gearwell star, the default layer (' + s0.ds + ')');
  await go('?ds=wd-year'); await settle(1200);   /* the world star still reads its years as years */
  const ticks = await p.evaluate(() => [...document.querySelectorAll('#view text')].map(t => t.textContent).filter(t => /^1,?9[6-9]\d$/.test(t)));
  ok(ticks.length > 0 && ticks.every(t => t.indexOf(',') < 0), 'L-01b years read as years on the time line (' + ticks.slice(0, 3).join(' ') + ')');

  // ---- L-02: the network view draws a link per pair (pairs listed both ways become one line) and colours by region
  await go('?ds=wd-borders&viz=network&enc=' + encodeURIComponent('from=country;to=neighbour;size=borders;color=region')); await settle(2500);
  const net = await p.evaluate(() => ({ links: document.querySelectorAll('#view .netlink').length, nodes: document.querySelectorAll('#view circle').length, legend: [...document.querySelectorAll('#view .lg text, #view text')].map(t => t.textContent).filter(t => /^(Asia|Europe|Africa|Americas)$/.test(t)).length }));
  ok(net.links > 250 && net.links <= 305, 'L-02a 610 border rows (each listed both ways) draw as about 305 links (' + net.links + ')');
  ok(net.nodes > 140 && net.nodes <= 184, 'L-02b every bordering country is a node (about 160 of 184 have a land border) (' + net.nodes + ')');
  ok(net.legend >= 4, 'L-02c the four regions are named');

  // ---- L-03: a key flag from the tall facts filters the year star by country (semi-join on the key)
  await go('?ds=wd-year&viz=line&flag=wd-women-top'); await settle(2500);
  const s3 = await st(), k3 = await kept();
  ok(s3.filters.some(f => f[0] === 'key' && f[2] === 'wd-women-top' && f[3] > 20 && f[3] < 60), 'L-03a ?flag= applies the key flag (' + JSON.stringify(s3.filters) + ')');
  ok(k3[0] > 0 && k3[0] < k3[1] / 2, 'L-03b the flag keeps only the flagged countries\' years (' + k3[0] + ' of ' + k3[1] + ')');
  ok(await p.locator('#pane-fields .kscard.on').count() === 1, 'L-03c the flag card shows as on');
  await p.locator('#pane-fields .kscard.on').click(); await settle(400);
  ok((await st()).filters.length === 0, 'L-03d pressing the card again takes the flag off');

  // ---- L-04: a flag reaches a table only through its key (gw-relative-hosp on months, from family rows)
  await go('?ds=gw-month&flag=gw-relative-hosp'); await settle(3000);
  const k4 = await kept(); ok(k4[0] > 0 && k4[0] < k4[1], 'L-04a a relative-in-hospital flag from family rows filters member months (' + k4[0] + ' of ' + k4[1] + ')');
  const c4 = (await st()).enc.color; ok(c4 !== 'member', 'L-04b an optional colour shelf never fills with 400 robots (rows/rules.csv colour_auto_max; got ' + c4 + ')');
  const sub = await p.evaluate(() => { const a = document.querySelector('#sub .synlink'); return { txt: document.querySelector('#sub').textContent, href: a && a.href }; });
  ok(/docs\/33-how-we-make-synthetic-data\.md$/.test(sub.href || '') && (sub.txt.match(/synthetic/gi) || []).length <= 2, 'L-04c synthetic data names itself once and links to how we make it');

  // ---- L-05: every object shows its source on top and its grain at the bottom, and a rich tooltip on hover
  await go('?ds=wd-year'); await settle(1500);
  const chips = await p.evaluate(() => [...document.querySelectorAll('#pane-fields .chip')].map(c => ({ band: !!c.querySelector('.srcband'), bg: (c.querySelector('.srcband') || {}).style ? c.querySelector('.srcband').style.background : '', grain: !!c.querySelector('.nub.grain') })));
  ok(chips.length > 10 && chips.every(c => c.band), 'L-05a every field has a source band on top (' + chips.length + ')');
  ok(chips.filter(c => c.bg).length > 10, 'L-05b the band carries the source colour from rows/origins.csv');
  ok(chips.filter(c => c.grain).length > 10, 'L-05c fields carry the grain tab at the bottom');
  await p.locator('#pane-fields .chip', { hasText: 'Women in parliament' }).first().hover(); await settle(800);
  const tip = await p.evaluate(() => { const t = document.querySelector('.ftip'); return t && { src: t.querySelector('.ftchip') && t.querySelector('.ftchip').textContent, svg: !!t.querySelector('svg.big'), from: (t.querySelector('.ftfrom') || {}).textContent, grain: (t.querySelector('.ftgr') || {}).textContent }; });
  ok(tip && /Gapminder/.test(tip.src) && tip.svg && /fasttrack/.test(tip.from) && /country/.test(tip.grain), 'L-05d the tooltip names source, lineage and grain, with a bigger graph (' + JSON.stringify(tip) + ')');
  await p.mouse.move(600, 500); await settle(200); ok(await p.locator('.ftip').count() === 0, 'L-05e the tooltip leaves with the pointer');
  await go('?ds=gw-month'); await settle(1500);
  ok(await p.evaluate(() => [...document.querySelectorAll('#pane-fields .chip .srcband')].every(b => b.classList.contains('synth'))), 'L-05f synthetic fields show a hatched band, not a badge on each');
  // ---- L-06: "flag what's left" keeps exactly the keys the view shows, key flags and one-value filters included (PR102 reviews: Codex, Antigravity AG-02)
  await go('?ds=wd-year&viz=line&flag=wd-women-top'); await settle(2500);
  await p.locator('#pane-fields .ksmake').click(); await settle(800);
  const m1 = await p.evaluate(() => { const f = SUITE_APP.st.filters.filter(x => x[0] === 'key' && /^mine-/.test(x[2])); return f.length ? f[f.length - 1][3].length : -1; });
  ok(m1 === 36, 'L-06a flagging what is left after a 36-country flag keeps 36 countries (' + m1 + ')');
  const lab1 = await p.evaluate(() => { const f = SUITE_APP.st.filters.filter(x => x[0] === 'key' && /^mine-/.test(x[2])); return f.length ? f[f.length - 1][4] : ''; });
  ok(/women in parliament/i.test(lab1) && !/^Everything/.test(lab1), 'L-06c the saved flag is named after what made it (' + lab1 + ')');
  await p.evaluate(() => { SUITE_APP.st.filters = SUITE_APP.st.filters.filter(x => x[2] !== 'wd-women-top'); SUITE_APP.paint(); }); await settle(500);
  const k6 = await p.evaluate(() => { const s = SUITE_APP.st, rows = SUITE.D[s.ds]; return new Set(SUITE_FILTERS.apply(rows, s.filters.filter(f => f.length !== 2)).map(r => r.country)).size; });
  ok(k6 === 36, 'L-06d the saved flag still holds the 36 after the original flag is taken off (' + k6 + ')');
  await p.evaluate(() => localStorage.removeItem('suite.keysets.mine')); await go('?ds=wd-year&viz=line&flag=wd-women-top'); await settle(2500);
  await p.evaluate(() => { SUITE_APP.st.filters.push(['region', 'Europe']); SUITE_APP.paint(); }); await settle(800);
  const want = await p.evaluate(() => new Set(SUITE_APP.last().rows.map(r => r.country)).size);
  await p.locator('#pane-fields .ksmake').click(); await settle(800);
  const m2 = await p.evaluate(() => { const f = SUITE_APP.st.filters.filter(x => x[0] === 'key' && /^mine-/.test(x[2])); return f.length ? f[f.length - 1][3].length : -1; });
  ok(want > 0 && want < 36 && m2 === want, 'L-06b with Europe on top of the flag it keeps the ' + want + ' countries on screen (' + m2 + ')');
  await p.evaluate(() => localStorage.removeItem('suite.keysets.mine'));

  // ---- L-07: network hover lights a node's own links only, never a name inside another name (AG-03); a node's colour counts its reverse rows (AG-04)
  await go('?ds=wd-borders&viz=network&enc=' + encodeURIComponent('from=country;to=neighbour;size=borders;color=region')); await settle(2500);
  const hv = await p.evaluate(() => { const n = [...document.querySelectorAll('#view .netnode')].find(c => c.__net && c.__net.name === 'Sudan'); n.dispatchEvent(new PointerEvent('pointerover', { bubbles: true }));
    const on = [...document.querySelectorAll('#view .netlink.on')].map(l => l.__info.say); return { on, bad: on.filter(t => !/(^|[↔→] )Sudan( [↔→]|$|:)/.test(t)) }; });
  ok(hv.on.length > 0 && hv.bad.length === 0, 'L-07a hovering Sudan lights only Sudan\'s own borders (' + hv.on.length + ' lit, stray: ' + hv.bad.join(' | ') + ')');
  const pal = await p.evaluate(() => { const rows = SUITE.D['wd-borders'] || []; const mine = [...new Set(rows.filter(r => r.country === 'Palestine').map(r => r.region))]; const n = [...document.querySelectorAll('#view .netnode')].find(c => c.__net && c.__net.name === 'Palestine'); return { mine, cat: n && n.__info.cat }; });
  ok(!pal.mine.length || (pal.mine.length === 1 && pal.cat === pal.mine[0]), 'L-07b a node takes its own region (Palestine: ' + JSON.stringify(pal) + ')');

  // ---- L-08: the tooltip is solid in the dark look (AG-01)
  await go('?ds=gw-month&look=arcade'); await settle(1500);
  await p.locator('#pane-fields .chip', { hasText: 'Paid' }).first().hover(); await settle(800);
  const bg = await p.evaluate(() => { const t = document.querySelector('.ftip'); return t ? getComputedStyle(t).backgroundColor : 'none'; });
  ok(bg !== 'none' && !/rgba\([^)]*,\s*0\)$/.test(bg) && bg !== 'transparent', 'L-08 the Arcade tooltip has a solid background (' + bg + ')')

  // ---- L-09: several semantic layers at once (rows/layers.csv), where they meet (rows/bridges.csv), side by side as one dashboard
  await go('?ds=wd-year&layers=gearwell'); await settle(2500);
  const ly = await p.evaluate(() => ({ chips: document.querySelectorAll('.lychip').length, on: [...document.querySelectorAll('.lychip.on')].map(c => c.textContent), tables: document.querySelectorAll('.lylayer .lytable').length, meet: [...document.querySelectorAll('.lybridge')].map(x => x.textContent), n: SUITE.R.layers.length }));
  ok(ly.chips === ly.n && ly.on.length === 2, 'L-09a every layer has a chip; ?layers= turns Gearwell on beside World (' + ly.on.join(' + ') + ')');
  const gwn = await p.evaluate(() => SUITE_LAYERS.tablesOf(SUITE_LAYERS.all().filter(l => l.id === 'gearwell')[0]).length);   /* the Gearwell layer's tables, from its rows (seven, plus the trail and its summary) */
  ok(ly.tables === gwn && gwn >= 7, 'L-09b the other layer shows every one of its tables with their grain (' + ly.tables + ' of ' + gwn + ')');
  ok(ly.meet.length === 1 && /calendar year/.test(ly.meet[0]), 'L-09c the bridge row names where the layers meet (' + ly.meet.join('; ') + ')');
  await p.locator('.lyside').click(); await settle(3500);
  const dsh = await p.evaluate(() => { const d = SUITE_APP.st.ext.dash; return { on: d.on, ds: d.sheets.map(s => s.ds), layers: SUITE_APP.st.ext.layers }; });
  ok(dsh.on && dsh.ds.join() === 'wd-year,gw-year', 'L-09d Side by side opens one sheet per layer, each on its table that carries the bridge (' + dsh.ds.join(', ') + ')');
  ok(await p.evaluate(() => SUITE_DASH.targetField('wd-year', 'year', 'gw-year') === 'year'), 'L-09e a year picked on the World sheet reaches the Gearwell sheet');
  await p.locator('.lylayer .lytable', { hasText: 'hospital stays' }).click(); await settle(2500);
  const s6 = await st(); ok(s6.ds === 'gw-stays' && (await p.evaluate(() => SUITE_LAYERS.active())).join() === 'gearwell,world', 'L-09f a table of another layer opens with one press and both layers stay on');
  await p.locator('.lychip', { hasText: 'World in numbers' }).click(); await settle(800);
  ok((await p.evaluate(() => SUITE_LAYERS.active())).join() === 'gearwell', 'L-09g pressing a layer chip turns it off again');
  await go('?ds=wd-year&layers=gearwell&side=1'); await settle(3500);   // the entry page's "Two layers meet" link, after another visit
  const sd = await p.evaluate(() => { const d = SUITE_APP.st.ext.dash || {}; return { on: d.on, ds: (d.sheets || []).map(s => s.ds) }; });
  ok(sd.on && sd.ds.join() === 'wd-year,gw-year', 'L-09h a link with &side=1 opens the layers side by side, even after the address was rewritten (' + sd.ds.join(', ') + ')');

  // ---- L-10: tall snapshot tables (wd-facts, gw-facts) never silently lock to max year (C108-F01)
  await go('?ds=gw-facts&viz=bar'); await settle(2200);
  const gwf = await p.evaluate(() => ({ total: (SUITE.D['gw-facts'] || []).length, drawn: (SUITE_APP.last().rows || []).length, tf: SUITE_APP.last().timeField }));
  ok(gwf.total > 5000 && gwf.drawn === gwf.total && !gwf.tf, 'L-10a gw-facts draws all rows without silent first_seen lock (' + gwf.drawn + ' of ' + gwf.total + ')');
  await go('?ds=wd-facts&viz=bar'); await settle(2200);
  const wdf = await p.evaluate(() => ({ total: (SUITE.D['wd-facts'] || []).length, drawn: (SUITE_APP.last().rows || []).length, tf: SUITE_APP.last().timeField }));
  ok(wdf.total > 15000 && wdf.drawn === wdf.total && !wdf.tf, 'L-10b wd-facts draws all rows without silent as_of lock (' + wdf.drawn + ' of ' + wdf.total + ')');

  // ---- L-11: shelf sockets in default grain scheme match the active table grain (no "no nub" fallback) (C108-F04)
  await go('?ds=wd-year'); await settle(1500);
  const sk = await p.evaluate(() => {
    const chipD = document.querySelector('#pane-fields .chip svg.nub path').getAttribute('d');
    const socks = [...document.querySelectorAll('#shelves .shelf .socks svg')].map(s => ({ d: s.querySelector('path').getAttribute('d'), t: s.querySelector('title').textContent }));
    return { chipD, n: socks.length, sameShape: socks.every(s => s.d === chipD), noNub: socks.filter(s => /no nub/i.test(s.t)).length };
  });
  ok(sk.n > 0 && sk.sameShape && sk.noNub === 0, 'L-11 shelf sockets match the active table grain shape with zero no-nub tooltips (' + JSON.stringify(sk) + ')');

  // ---- L-12: bipartite network filters to-only nodes on e.to, keyboard focus spotlights links, and mean measures average rather than sum (C108-F05)
  await go('?ds=gw-care&viz=network&enc=' + encodeURIComponent('from=member;to=care_team;color=role')); await settle(2500);
  const gc = await p.evaluate(() => {
    const rows = SUITE.D['gw-care'] || [], teams = new Set(rows.map(r => r.care_team));
    const n = [...document.querySelectorAll('#view .netnode')].find(c => c.__net && teams.has(c.__net.name));
    const f = n && n.__info.filt;
    return { name: n && n.__net.name, filt: f, matches: f ? rows.filter(r => r[f[0]] === f[1]).length : 0 };
  });
  ok(gc.filt && gc.filt[0] === 'care_team' && gc.matches > 0, 'L-12a clicking a care-team node in gw-care filters care_team with matching rows (' + JSON.stringify(gc) + ')');
  await go('?ds=wd-borders&viz=network&enc=' + encodeURIComponent('from=country;to=neighbour;size=life_gap;color=region')); await settle(2500);
  const wb = await p.evaluate(() => {
    const sudan = [...document.querySelectorAll('#view .netnode')].find(c => c.__net && c.__net.name === 'Sudan');
    sudan.focus();
    const lit = document.querySelectorAll('#view .netlink.on').length, hasCls = document.querySelector('#view g').classList.contains('netfocus');
    sudan.blur();
    const china = [...document.querySelectorAll('#view .netnode')].find(c => c.__net && c.__net.name === 'China');
    const gaps = SUITE.D['wd-borders'].filter(r => r.country === 'China').map(r => +r.life_gap);
    const expected = gaps.reduce((sum, v) => sum + v, 0) / gaps.length;
    return { lit, hasCls, expected, chinaV: china && china.__info.v, chinaSay: china && china.__info.say };
  });
  ok(wb.hasCls && wb.lit > 0, 'L-12b keyboard focus on a network node activates the link spotlight (' + wb.lit + ' lit)');
  ok(wb.chinaV != null && Math.abs(wb.chinaV - wb.expected) < 1e-8, 'L-12c mean measure life_gap averages across a node\'s borders instead of summing (' + wb.chinaSay + ')');

  // ---- L-13: unreachable key-flag buttons are disabled + active key flags persist across tables of the same source (C108-F08)
  await go('?ds=wd-indicators'); await settle(1500);
  const offBtn = await p.evaluate(() => document.querySelectorAll('#pane-fields .kscard.off').length > 0 && [...document.querySelectorAll('#pane-fields .kscard.off')].every(b => b.disabled && b.getAttribute('aria-disabled') === 'true'));
  ok(offBtn, 'L-13a unreachable key-flag cards on wd-indicators are disabled and aria-disabled');
  await go('?ds=wd-year&flag=wd-women-top'); await settle(2000);
  await p.evaluate(() => SUITE_APP.pickDataset('wd-country')); await settle(1500);
  const keptFlag = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, hasFlag: SUITE_APP.st.filters.some(f => f[0] === 'key' && f[2] === 'wd-women-top') }));
  ok(keptFlag.ds === 'wd-country' && keptFlag.hasFlag, 'L-13b active key flag stays on when moving to another table of the same source (' + JSON.stringify(keptFlag) + ')');

  // ---- L-14: cross-source derived border fields carry both source origins and Worked out here (C108-F07)
  await go('?ds=wd-borders'); await settle(1500);
  const orig = await p.evaluate(() => ['life_gap', 'income_ratio', 'crossing'].map(k => ({ k, os: SUITE_FIELDS.origins(SUITE.fieldOf('wd-borders', k)).map(o => o.origin) })));
  ok(orig.every(x => x.os.includes('mledoze') && x.os.includes('gapminder') && x.os.includes('built')), 'L-14 derived border fields attribute mledoze, gapminder, and built (' + JSON.stringify(orig) + ')');
};
if (require.main === module) {
  const { chromium } = require('playwright'), path = require('path'); let fails = 0;
  (async () => {
    const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1440, height: 900 } })).newPage(), errs = [];
    p.on('pageerror', e => errs.push(e.message)); const SU = 'file://' + path.resolve(__dirname) + '/suite.html', settle = n => p.waitForTimeout(n || 200);
    const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
    await module.exports(p, ok, async q => { await p.goto(SU + q); await settle(450); await p.evaluate(() => document.body.classList.remove('menu-on')); await p.mouse.move(700, 600); }, settle, errs);
    ok(errs.length === 0, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : '')); await b.close(); process.exit(fails);
  })();
}
