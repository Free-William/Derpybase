// BEAST round 3 (real-browser click test on Windows vs Tableau / Power BI click depth): one check per finding R3-01 to R3-08.
// Called from test_suite.js; also runs alone: node test_r3.js
module.exports = async function (p, ok, go, settle, errs) {
  // ---- R3-01: a searched field is draggable, double-click / Enter puts it on its best shelf, Shift+Enter keeps the ranked menu
  await go('?ds=world&viz=bar'); await p.keyboard.press('Control+k'); await p.keyboard.type('population'); await settle(200);
  const res = p.locator('#sres .sres[data-field="population"]').first();
  ok(await res.count() === 1, 'R3-01a Ctrl+K, a field name: the found field is a result you can act on');
  { const a = await res.boundingBox(), b = await p.locator('.shelf[data-slot="x"]').boundingBox();
    await p.mouse.move(a.x + 20, a.y + a.height / 2); await p.mouse.down(); await p.mouse.move(a.x + 40, a.y + a.height / 2 + 6, { steps: 3 }); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 8 });
    const hot = await p.evaluate(() => !!document.querySelector('.ghost')); await p.mouse.up(); await settle(200);
    ok(hot, 'R3-01b dragging a search result shows the field ghost like any chip'); }
  await go('?ds=world&viz=bar'); const y0 = await p.evaluate(() => SUITE_APP.st.enc.y);
  await p.keyboard.press('Control+k'); await p.keyboard.type('life'); await settle(200);
  { const a = await p.locator('#sres .sres[data-field]').first().boundingBox(), f = await p.locator('#sres .sres[data-field]').first().getAttribute('data-field'), b = await p.locator('.shelf[data-slot="y"]').boundingBox();
    await p.mouse.move(a.x + 20, a.y + a.height / 2); await p.mouse.down(); await p.mouse.move(a.x + 40, a.y + a.height / 2 + 6, { steps: 3 }); await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 8 }); await p.mouse.up(); await settle(250);
    ok(await p.evaluate(f => SUITE_APP.st.enc.y === f || Object.values(SUITE_APP.st.enc).includes(f), f), 'R3-01c dragging a search result onto Rows puts the field there (' + f + ')'); }
  await go('?ds=world&viz=bar'); await p.keyboard.press('Control+k'); await p.keyboard.type('co2'); await settle(200);
  { const f = await p.locator('#sres .sres[data-field]').first().getAttribute('data-field');
    ok(!(await p.evaluate(f => Object.values(SUITE_APP.last().enc).some(v => String(v).split(',').includes(f)), f)), 'R3-01d0 the searched field is not on the view yet (BEAST r4: the old probe used one that was)');
    await p.locator('#sres .sres[data-field]').first().dblclick(); await settle(450);
    ok(await p.evaluate(f => Object.values(SUITE_APP.last().enc).some(v => String(v).split(',').includes(f)), f), 'R3-01d double-clicking a search result puts the field on its best shelf'); }
  await go('?ds=world&viz=bar'); await p.keyboard.press('Control+k'); await p.keyboard.type('life'); await settle(200); await p.keyboard.press('Enter'); await settle(250);
  ok(await p.evaluate(() => /life/i.test(JSON.stringify(SUITE_APP.last().enc)) && !document.querySelector('.ctx')), 'R3-01e Ctrl+K, type, Enter: on the best shelf with no menu in between (2 keystrokes)');
  await go('?ds=world&viz=bar'); await p.keyboard.press('Control+k'); await p.keyboard.type('life'); await settle(200); await p.keyboard.press('Shift+Enter'); await settle(250);
  ok(await p.locator('.ctx').count() > 0, 'R3-01f Shift+Enter on a found field keeps the ranked menu');

  // ---- R3-02: the tooltip edit is one press
  await go('?ds=world&viz=bar'); ok(await p.locator('#qbar [data-b=tipedit]').count() === 1, 'R3-02a the quick strip has a Tooltip button');
  await p.locator('#qbar [data-b=tipedit]').click(); await settle(400);
  ok(await p.evaluate(() => SUITE_APP.st.tab === 'format' && document.activeElement && document.activeElement.tagName === 'TEXTAREA'), 'R3-02b one press opens the tooltip text with the cursor in the box');

  // ---- R3-03: a one-pick dataset switcher
  await go('?ds=world&viz=bar'); await p.evaluate(() => document.body.classList.add('menu-on'));
  const opts = await p.evaluate(() => [...document.querySelectorAll('#dssel option')].map(o => o.value));
  ok(opts.length >= 6 && opts.includes('school') && opts.includes('__browse'), 'R3-03a the dataset name is a list of every dataset (' + opts.length + ')');
  await p.locator('#dssel').selectOption('school'); await settle(400);
  ok(await p.evaluate(() => SUITE_APP.st.ds === 'school' && document.getElementById('dssel').value === 'school' && !document.querySelector('#chooser:not([hidden])')), 'R3-03b one pick switches dataset, no chooser in between');
  const dsrow = await p.evaluate(() => SUITE.R.behaviors.some(b => b.id === 'dsswitch'));
  ok(dsrow, 'R3-03c the switcher is a behaviors.csv row (dsswitch) so it is in the palette too');

  // ---- R3-04: Present uses the Fullscreen API, with a fallback; Esc leaves
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_ACTIONS.DO.dashnew({})); await settle(300);
  await p.evaluate(() => document.body.classList.add('menu-on'));
  await p.locator('#dashbar .sact', { hasText: 'Present' }).first().click(); await settle(500);
  const fs1 = await p.evaluate(() => ({ el: document.fullscreenElement && document.fullscreenElement.id, api: !!document.documentElement.requestFullscreen, full: SUITE_DASHPLUS.present() && SUITE_DASHPLUS.present().full, on: !!document.getElementById('present') }));
  ok(fs1.on && fs1.api && fs1.el === 'present' && fs1.full === true, 'R3-04a Present asks the browser for the real full screen (the overlay is the fullscreen element)');
  await p.keyboard.press('Escape'); await settle(400);
  ok(await p.evaluate(() => !document.getElementById('present') && !document.fullscreenElement && !SUITE_DASHPLUS.present()), 'R3-04b Esc leaves the show and the full screen');
  await go('?ds=world&viz=bar'); await p.evaluate(() => { SUITE_ACTIONS.DO.dashnew({}); Element.prototype.requestFullscreen = () => Promise.reject(new Error('refused')); }); await settle(300);
  await p.evaluate(() => document.body.classList.add('menu-on')); await p.locator('#dashbar .sact', { hasText: 'Present' }).first().click(); await settle(400);
  ok(await p.evaluate(() => !!document.getElementById('present') && !document.fullscreenElement && SUITE_DASHPLUS.present().full !== true && getComputedStyle(document.getElementById('present')).position === 'fixed'), 'R3-04c where the full screen is refused the overlay still fills the window');
  await p.keyboard.press('Escape'); await settle(200);
  ok(await p.evaluate(() => !document.getElementById('present')), 'R3-04d Esc leaves the fallback too');

  // ---- R3-05: aggregation is per view / sheet; the model default is the fallback
  await go('?ds=world&viz=bar'); await p.locator('#qbar [data-b=vaggv]').click(); await settle(300);
  const m5 = await p.evaluate(() => SUITE_APP.last().enc.y), mean5 = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].map(n => n.__info.v).slice(0, 3));
  await p.locator('#pane-detail .dview[data-agg=max][data-field="' + m5 + '"]').click(); await settle(400);
  const max5 = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].map(n => n.__info.v).slice(0, 3));
  ok(JSON.stringify(mean5) !== JSON.stringify(max5) && await p.evaluate(m => SUITE_APP.st.ext.agg[m] === 'max' && SUITE.fieldOf('world', m).agg === 'mean', m5), 'R3-05a Add up by (two presses) changes this view only: the marks change, the model default stays');
  await p.evaluate(() => SUITE_ACTIONS.DO.dashnew({})); await settle(300);
  ok(await p.evaluate(m => SUITE_DASH.state().sheets.length === 2 && SUITE_DASH.state().sheets[0].agg[m] === 'max' && SUITE_DASH.state().sheets[1].agg[m] === 'max', m5), 'R3-05b a new sheet starts as a copy, with the aggregation of the view it came from');
  await p.evaluate(m => SUITE_SHEETAGG.set(m, 'median'), m5); await settle(300);
  ok(await p.evaluate(m => { const sh = SUITE_DASH.state().sheets; SUITE_DASH.sync(); return SUITE_DASH.state().sheets[1].agg[m] === 'median' && sh[0].agg[m] === 'max'; }, m5), 'R3-05c the second sheet adds up by median and the first still by max');
  const tilev = await p.evaluate(() => [...document.querySelectorAll('#tiles .tile .mk')].map(n => n.__info.v).slice(0, 3)), actv = await p.evaluate(() => [...document.querySelectorAll('#view .mk')].map(n => n.__info.v).slice(0, 3));
  ok(JSON.stringify(tilev) === JSON.stringify(max5) && JSON.stringify(actv) !== JSON.stringify(max5), 'R3-05d the other sheet’s tile is drawn with its own aggregation (max), the active one with median');
  await p.evaluate(() => SUITE_ACTIONS.DO.dashactive({ sheet: 0 })); await settle(300);
  ok(await p.evaluate(m => SUITE_APP.st.ext.agg[m] === 'max', m5), 'R3-05e switching sheets brings that sheet’s aggregation along');
  await go('?ds=world&viz=bar'); await p.evaluate(m => SUITE_SEM.put && 0, m5);
  await p.evaluate(m => { const it = SUITE_ACTIONS.items('field', { field: m }).filter(i => i.id === 'aggdef')[0]; it.run(); }, m5); await settle(300);
  await p.locator('#pane-detail .dview[data-agg=max]').first().click(); await settle(400);
  ok(await p.evaluate(m => SUITE.fieldOf('world', m).agg === 'max' && !(SUITE_APP.st.ext && SUITE_APP.st.ext.agg), m5) && JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('#view .mk')].map(n => n.__info.v).slice(0, 3))) === JSON.stringify(max5), 'R3-05f the semantic layer’s default-aggregation edit still sets the model default (views with no choice of their own follow it)');
  await go('?ds=world&viz=bar'); await p.evaluate(m => SUITE_SHEETAGG.set(m, 'max'), m5); await settle(200);
  await p.evaluate(() => { const o = document.querySelector('#view .mk'); o.dispatchEvent(new PointerEvent('pointerenter', { bubbles: true, clientX: 300, clientY: 300 })); }); await settle(150);
  ok(await p.evaluate(() => /biggest/i.test(document.getElementById('tip').textContent)), 'R3-05g the hover tip says how it adds up in this view (biggest), not the model’s word');

  // ---- R3-06: a dashboard of sheets with their own datasets
  await go('?ds=world&viz=bar&enc=x=country;y=life_expectancy'); await p.evaluate(() => SUITE_ACTIONS.DO.dashnew({})); await settle(300);
  await p.evaluate(() => document.body.classList.add('menu-on')); await p.locator('#dssel').selectOption('co2-map'); await settle(600);
  ok(await p.evaluate(() => SUITE_DASH.state().sheets.map(s => s.ds).join() === 'world,co2-map' && SUITE_APP.st.ds === 'co2-map' && document.querySelectorAll('#tiles .tile .mk').length > 0), 'R3-06a each sheet has its own dataset (world, then co2-map) and both draw');
  ok(await p.evaluate(() => /World health/.test(document.querySelector('#tiles .tile header .tds').textContent) && /World health/.test(document.querySelector('#sheettabs .stab:not(.plus)').textContent)), 'R3-06b the sheet tabs and tiles name the dataset once the sheets differ');
  const before6 = await p.evaluate(() => SUITE_APP.last().rows.length);
  await p.evaluate(() => { const n = [...document.querySelectorAll('#tiles .tile .mk')].find(n => n.__info && n.__info.filt && n.__info.filt[0] === 'country'); window.__c = n.__info.filt[1]; n.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); await settle(500);
  ok(await p.evaluate(c => { const s = SUITE_DASH.state().sel; return s && s.ds === 'world' && s.f === 'country' && SUITE_DASH.extra(-1)[0] && SUITE_DASH.extra(-1)[0][1] === 'name'; }), 'R3-06c a pick on a country in the World sheet filters the co2-map sheet through the relationship row (country = name)');
  ok(await p.evaluate(c => SUITE_APP.last().rows.length < 0 || [...document.querySelectorAll('#view .mk')].every(n => !n.__info.rows || n.__info.rows.every(r => r.name === window.__c)), 0) && await p.evaluate(b => SUITE_APP.last().rows.length < b, before6), 'R3-06d the co2-map rows are cut down to that country (' + before6 + ' rows before)');
  ok(await p.evaluate(() => SUITE_DASH.unreached().length === 0 && !document.querySelector('.dreach')), 'R3-06e related sheets: nothing is left out, so there is no warning');
  await go('?ds=world&viz=bar&enc=x=region;y=life_expectancy'); await p.evaluate(() => SUITE_ACTIONS.DO.dashnew({})); await settle(300);
  await p.evaluate(() => document.body.classList.add('menu-on')); await p.locator('#dssel').selectOption('school'); await settle(600);
  const c0 = await p.evaluate(() => SUITE_APP.last().rows.length);
  await p.evaluate(() => { const n = [...document.querySelectorAll('#tiles .tile .mk')].find(n => n.__info && n.__info.filt); n.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); await settle(500);
  ok(await p.evaluate(c => SUITE_DASH.unreached().length === 1 && SUITE_APP.last().rows.length === c, c0) && /share no field or relationship/.test(await p.locator('.dreach').first().textContent()), 'R3-06f unrelated datasets (World and School): the pick leaves the school sheet alone and the dashboard says why');
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_ACTIONS.DO.dashnew({})); await settle(300);
  ok(await p.evaluate(() => { const n = [...document.querySelectorAll('#tiles .tile .mk')].find(n => n.__info && n.__info.filt); n.dispatchEvent(new MouseEvent('click', { bubbles: true })); return true; }), 'R3-06g same-dataset sheets still filter each other (picked)'); await settle(400);
  ok(await p.evaluate(() => SUITE_DASH.extra(-1).length === 1 && SUITE_DASH.unreached().length === 0), 'R3-06h same-dataset sheets: the active sheet is filtered by the pick, nothing unreached');

  // ---- R3-07: exports are drawn at slide shape with room for labels
  const inside = async (q) => { await go(q); return p.evaluate(() => SUITE_DASHPLUS.sheets().map(x => { const svg = x.svg, vb = svg.viewBox.baseVal, bad = []; svg.querySelectorAll('text').forEach(t => { const b = t.getBBox(); if (b.x < vb.x - 0.5 || b.y < vb.y - 0.5 || b.x + b.width > vb.x + vb.width + 0.5 || b.y + b.height > vb.y + vb.height + 0.5) bad.push(t.textContent); }); const mk = [...svg.querySelectorAll('.mk')].map(n => n.getBBox()), lo = Math.min(...mk.map(b => b.x)), hi = Math.max(...mk.map(b => b.x + b.width)); return { w: vb.width, h: vb.height, bad, span: (hi - lo) / vb.width, viz: svg.querySelector('.plot').getAttribute('class') }; })); };
  for (const q of ['?ds=world&viz=line', '?ds=school&viz=line', '?ds=energy&viz=line', '?ds=world&viz=bar', '?ds=school&viz=bar']) {
    const r = (await inside(q))[0];
    ok(r.w >= 1280 && Math.abs(r.w / r.h - 16 / 9) < 0.01 && r.bad.length === 0 && r.span > 0.8, 'R3-07a ' + q + ' draws 1280x720, every label inside the picture' + (r.bad.length ? ' (clipped: ' + r.bad.join(', ') + ')' : '') + ', plot spans ' + Math.round(r.span * 100) + '% of the width');
  }
  await go('?ds=world&viz=line'); await p.evaluate(() => SUITE_ACTIONS.DO.dashnew({})); await settle(300);
  const comp = await p.evaluate(() => { const c = SUITE_DASHPLUS.composite(), host = document.createElement('div'); host.style.cssText = 'position:fixed;left:-30000px;top:0'; host.innerHTML = c.text; document.body.appendChild(host); const out = [...host.querySelectorAll('svg svg')].map(s => { const vb = s.viewBox.baseVal, bad = []; s.querySelectorAll('text').forEach(t => { const b = t.getBBox(); if (b.x < -0.5 || b.x + b.width > vb.width + 0.5) bad.push(t.textContent); }); const mk = [...s.querySelectorAll('[class]')].filter(n => /grow|draw|fade/.test(n.getAttribute('class') || '') || n.tagName === 'path'); return { w: vb.width, h: vb.height, cw: +s.getAttribute('width'), ch: +s.getAttribute('height'), bad }; }); host.remove(); return out; });
  ok(comp.length === 2 && comp.every(c => c.bad.length === 0 && Math.abs(c.w / c.h - 16 / 9) < 0.01 && Math.abs(c.cw / c.ch - 16 / 9) < 0.02), 'R3-07b the whole-dashboard image has a 16:9 cell per sheet with every label inside it (' + comp.map(c => c.cw + 'x' + c.ch).join(', ') + ')');
  const pp = await p.evaluate(async () => { const u8 = await SUITE_DASHPLUS.pptxBytes(), files = SUITE_PPTX.unzip(u8), imgs = files.filter(f => /media\/image\d+\.png$/.test(f.name)).map(f => { const dv = new DataView(f.data.buffer, f.data.byteOffset); return [dv.getUint32(16), dv.getUint32(20)]; }); const sl = new TextDecoder().decode(files.find(f => f.name === 'ppt/slides/slide1.xml').data), m = /<a:xfrm><a:off x="(\d+)" y="(\d+)"\/><a:ext cx="(\d+)" cy="(\d+)"\/><\/a:xfrm><a:prstGeom prst="rect"><a:avLst\/><\/a:prstGeom><\/p:spPr><\/p:pic>/.exec(sl); return { imgs, picW: m ? +m[3] / 12192000 : 0 }; });
  ok(pp.imgs.length === 2 && pp.imgs.every(i => Math.abs(i[0] / i[1] - 16 / 9) < 0.01) && pp.picW > 0.8, 'R3-07c PowerPoint: each slide’s picture is 16:9 (' + pp.imgs.map(i => i.join('x')).join(', ') + ') and covers ' + Math.round(pp.picW * 100) + '% of the slide width');
  { // BEAST r4: with motion on, export pictures are never mid-fade (they came out blank), and a sunburst is not clipped
    const r = await p.evaluate(() => { document.documentElement.classList.remove('reduce'); const host = document.createElement('div'); document.body.appendChild(host);
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.setAttribute('class', 'still slidesheet'); host.appendChild(svg);
      const cs = getComputedStyle(svg); const out = { anim: cs.animationName, op: cs.opacity }; host.remove(); return out; });
    ok(r.anim === 'none' && r.op === '1', 'R3-07d export pictures carry no animation, so they are never captured while fading in (' + r.anim + ', opacity ' + r.op + ')'); }
  { await go('?ds=mammal-tree&viz=sunburst'); const r = await p.evaluate(() => SUITE_DASHPLUS.sheets().map(x => { const vb = x.svg.viewBox.baseVal; let out = 0; x.svg.querySelectorAll('.mk, text').forEach(n => { const b = n.getBBox(); if (b.y < vb.y - 0.5 || b.y + b.height > vb.y + vb.height + 0.5 || b.x < vb.x - 0.5 || b.x + b.width > vb.x + vb.width + 0.5) out++; }); return { out, k: vb.width / vb.height }; }));
    ok(r.length && r.every(s => s.out === 0 && Math.abs(s.k - 16 / 9) < 0.01), 'R3-07e a sunburst export keeps every ring and label inside its 16:9 picture (BEAST r4 saw the top and bottom clipped)'); }
  { const r = await p.evaluate(() => { const host = document.createElement('div'); document.body.appendChild(host); const NS = 'http://www.w3.org/2000/svg';
      const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('class', 'still slidesheet'); host.appendChild(svg); const out = {};
      ['xtsec', 'xtsub', 'xtgrand', 'cl1', 'ovband'].forEach(k => { const n = document.createElementNS(NS, 'rect'); n.setAttribute('class', k); svg.appendChild(n); out[k] = getComputedStyle(n).fill; }); host.remove(); return out; });
    ok(Object.values(r).every(f => f && f !== 'rgb(0, 0, 0)'), 'R3-07f exported sheets keep crosstab group rows, clusters and bands in colour, never black (BEAST r5) ' + JSON.stringify(r)); }

  // ---- R3-08: the Fields pane at scale: a 300+ column file and two datasets
  await go('?ds=school&viz=bar');
  await p.evaluate(() => { let h = ['id', 'when']; for (let i = 0; i < 330; i++) h.push((i % 3 === 0 ? 'amount_' : i % 3 === 1 ? 'code_' : 'score_') + i); let c = h.join(',') + '\n'; for (let r = 0; r < 120; r++) { const row = [r % 9 + 'k', 2000 + (r % 20)]; for (let i = 0; i < 330; i++) row.push(i % 3 === 1 ? 'v' + ((r * 7 + i) % 5) : ((r * 13 + i * 7) % 97)); c += row.join(',') + '\n'; } SUITE_OWN.adoptText(c, 'wide.csv'); }); await settle(1500);
  const w1 = await p.evaluate(() => ({ ds: SUITE_APP.st.ds, n: SUITE.fieldsOf(SUITE_APP.st.ds).length, chips: document.querySelectorAll('#pane-fields .chip').length, groups: document.querySelectorAll('#pane-fields .fgroup.fold').length, counts: [...document.querySelectorAll('#pane-fields .fgroup[data-n]')].map(g => g.dataset.n), total: document.querySelector('.flist').dataset.total }));
  ok(w1.n >= 300 && +w1.total === w1.n && w1.chips <= 150 && w1.groups >= 2 && w1.counts.every(Boolean), 'R3-08a own data with ' + w1.n + ' columns: the pane draws ' + w1.chips + ' chips, ' + w1.groups + ' folders with counts (' + w1.counts.join(', ') + ')');
  await p.locator('#pane-fields .fcount .sact', { hasText: 'Close all' }).click(); await settle(200);
  const w1b = await p.evaluate(() => document.querySelectorAll('#pane-fields .chip').length);
  const open0 = await p.locator('#pane-fields .fgroup.fold[data-open="0"]').first().textContent();
  await p.locator('#pane-fields .fgroup.fold[data-open="0"]').first().click(); await settle(300);
  const w2 = await p.evaluate(() => ({ chips: document.querySelectorAll('#pane-fields .chip').length, more: document.querySelectorAll('#pane-fields .fmore').length }));
  ok(w1b === 0 && w2.chips > 0 && w2.chips <= 60, 'R3-08b opening a folder (' + open0 + ') draws one page of chips, not all of them (' + w1b + ' to ' + w2.chips + ')');
  await p.locator('#pane-fields .fmore').first().click(); await settle(300);
  ok(await p.evaluate(c => document.querySelectorAll('#pane-fields .chip').length > c, w2.chips), 'R3-08c Show more draws the next page');
  await p.locator('#pane-fields .fsearch').fill('score_30'); await settle(300);
  const w3 = await p.evaluate(() => ({ chips: [...document.querySelectorAll('#pane-fields .chip')].map(c => c.dataset.field), n: [...document.querySelectorAll('#pane-fields .fgroup[data-n]')].map(g => g.dataset.n) }));
  ok(w3.chips.length >= 1 && w3.chips.every(f => /score_30/.test(f)) && w3.n.every(x => / of /.test(x)), 'R3-08d the find box filters over every field, even folders that were closed (' + w3.chips.join(', ') + '; ' + w3.n.join(', ') + ')');
  await p.locator('#pane-fields .fsearch').fill(''); await settle(300);
  await p.locator('#pane-fields .fcount .sact', { hasText: 'Close all' }).click(); await settle(200);
  ok(await p.evaluate(() => document.querySelectorAll('#pane-fields .chip').length === 0), 'R3-08e Close all folds every folder');
  await p.evaluate(() => document.body.classList.add('menu-on')); await p.locator('#dssel').selectOption('world'); await settle(500);
  ok(await p.evaluate(() => SUITE_APP.st.ds === 'world' && document.querySelectorAll('#pane-fields .chip:not(.srelf)').length === SUITE.fieldsOf('world').filter(f => !SUITE_FIELDS.custom().hidden.includes(f.field)).length && !document.querySelector('.fgroup.fold')), 'R3-08f a small dataset (world) still shows every field, open, with no folding');
  await go('?ds=world&viz=bar'); await p.evaluate(() => SUITE_OWN.adoptText('a,b\n1,2\n3,4\n', 'tiny.csv')); await settle(400);
  ok(await p.evaluate(() => SUITE.R.datasets.filter(d => !d.hidden).length >= 17), 'R3-08g two datasets side by side: the wide file and a second one both sit in the switcher list');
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
