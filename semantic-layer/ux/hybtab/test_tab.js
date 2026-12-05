// SPDX-License-Identifier: Apache-2.0
// The Hybrids tab inside Studio: it opens, lists every form in hybrids/order.json (the hybrids and the scene forms), draws a scatter whose caption is counted from Studio's own
// rows, redraws when a piece changes, replays a typed prompt, rebuilds when the cutoff changes, has no page errors and no
// sideways scroll at 400 px. Each check has a known-bad twin run on a page with the fault put in.
// Run: NODE_PATH=$(npm root -g) node hybtab/test_tab.js [studio.html] [shots dir]
const path = require('path'), fs = require('fs');
const {chromium} = require('playwright');
const url = 'file://' + path.resolve(__dirname, '..', process.argv[2] || 'studio.html');
const shots = process.argv[3] || '';
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
const CAP = /^(\d+) providers, (\d+) links/;
const NFORMS = require(path.resolve(__dirname, '..', 'hybrids', 'order.json')).length;
// the scatter's caption as drawn on the open tab
const caption = p => p.evaluate(() => { const t = [...document.querySelectorAll('#hybstudio .hs-draw text')].map(x => x.textContent).find(x => /providers?, \d+ links?/.test(x)); return t || ''; });
const sig = p => p.$eval('#hybstudio .hs-draw', d => d.innerHTML.length + ':' + [...d.querySelectorAll('text')].map(t => t.textContent).join('|'));
const setCutoff = async (p, c) => { await p.selectOption('#cutoff', c); await p.waitForTimeout(500); };

(async () => {
  const b = await chromium.launch();
  if (shots) fs.mkdirSync(shots, {recursive: true});

  // ---------------------------------------------------------------- 1360 wide
  {
    const ctx = await b.newContext({viewport: {width: 1360, height: 900}}), p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(url); await p.waitForTimeout(1200);
    // lazy: nothing is mounted until the tab is opened
    ok(await p.evaluate(() => HYBTAB.state.builds === 0 && !document.querySelector('#hybstudio')), 'the workbench is not mounted before the tab opens');
    ok(await p.evaluate(() => !!document.querySelector('#tabs button[data-tab="hybrids"]')), 'a Hybrids tab button is in the tab bar');
    await p.click('#tabs button[data-tab="hybrids"]'); await p.waitForTimeout(900);
    const open = await p.evaluate(() => ({on: document.querySelector('#tabs button.on').dataset.tab, view: document.getElementById('v-hybrids').classList.contains('on'), hash: location.hash, builds: HYBTAB.state.builds}));
    ok(open.on === 'hybrids' && open.view, `the tab opens (on ${open.on})`);
    ok(open.hash === '#hybrids', `the link says #hybrids (got ${open.hash})`);
    ok(open.builds === 1, `mounted once on first open (builds ${open.builds})`);
    const forms = await p.$$eval('#hybstudio .hs-tab', ts => ts.map(t => t.textContent.trim()));
    ok(forms.length === NFORMS, `${NFORMS} forms are listed (got ${forms.length})`);
    ok(new Set(forms).size === NFORMS, `the ${NFORMS} forms have ${NFORMS} different names`);
    // the scene forms draw from the pipeline counts, clips and figures embed.py inlines; each must draw in Studio, and a
    // scene without its data must fail here (known-bad: drawing one with its data taken away throws or draws nothing)
    const scenes = await p.evaluate(async () => {
      const K = HYBTAB.kit(), out = [];
      const draw = (h, KK) => { const d = document.createElement('div'); d.style.cssText = 'position:absolute;left:-5000px;width:900px;height:' + (h.height || 480) + 'px'; document.body.appendChild(d); let r; try { h.render(d, KK, h.recipe); r = d.querySelectorAll('svg *, canvas').length; } catch (e) { r = -1; } d.remove(); return r; };
      for (const h of HYBRIDS.filter(x => x.data)) out.push({id: h.id, n: draw(h, K)});
      const h0 = HYBRIDS.find(x => x.data), bare = Object.assign(Object.create(K), {PIPE: undefined, HD: undefined, TWO: undefined, EXPL: undefined, WORLDS: undefined});
      return {out, bare: draw(h0, bare)};
    });
    ok(scenes.out.length >= 7 && scenes.out.every(x => x.n > 20), `every scene form draws inside Studio (${scenes.out.map(x => x.id + ':' + x.n).join(' ')})`);
    ok(scenes.bare <= 20, `known-bad: a scene with its data taken away does not draw (${scenes.bare})`);
    const cap = await caption(p), m = CAP.exec(cap);
    ok(cap.startsWith('21 providers, 79 links'), `the default scatter caption reads "21 providers, 79 links" (got "${cap}")`);
    ok(!(m && +m[2] === 78), 'known-bad: the caption would not pass if it read 78 links');

    // the caption comes from Studio's rows: it matches a count made here from the model, not from the kit
    const own = await p.evaluate(() => {
      const ce = M.facts.claim_event[state.cutoff].filter(r => r.status !== 'void'), ch = (M.facts.claim_held[state.cutoff] || []).filter(r => r.status !== 'void');
      const rows = ce.concat(ch), byMember = new Map();
      rows.forEach(r => { if (!byMember.has(r.member_key)) byMember.set(r.member_key, new Set()); byMember.get(r.member_key).add(r.provider); });
      const pairs = new Set(); let provs = new Set(rows.map(r => r.provider));
      for (const s of byMember.values()) { const a = [...s].sort(); for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) pairs.add(a[i] + '|' + a[j]); }
      return {providers: provs.size, links: pairs.size};
    });
    ok(m && +m[1] === own.providers && +m[2] === own.links, `the caption equals a count made from the model's claims (${own.providers} providers, ${own.links} links; drawn ${m && m[1]}, ${m && m[2]})`);

    // changing one piece redraws
    const before = await sig(p), recB = await p.evaluate(() => JSON.stringify(HYBTAB.state.bench.recipe()));
    await p.click('#hybstudio .hs-piece[data-path="links.via"]'); await p.waitForTimeout(150);
    await p.click('#hybstudio .hs-menu li:nth-child(2)'); await p.waitForTimeout(600);
    const after = await sig(p), recA = await p.evaluate(() => JSON.stringify(HYBTAB.state.bench.recipe()));
    ok(recA !== recB, 'a piece change moved the recipe');
    ok(after !== before, 'changing one piece redraws the picture');
    ok(!(recA === recB && after !== before), 'known-bad: a redraw with no change of piece is not accepted as one');

    // a typed prompt replays
    await p.fill('#hybstudio .hs-q', 'knock out the hospital'); await p.click('#hybstudio .hs-go');
    await p.waitForFunction(() => !HYBTAB.state.bench.busy(), null, {timeout: 20000});
    const typed = await p.evaluate(() => ({form: HYBTAB.state.bench.form(), steps: document.querySelectorAll('#hybstudio .hs-steps li').length, sel: document.querySelector('#hybstudio .hs-tab[aria-selected="true"]').textContent.trim()}));
    ok(typed.form === 'rivet-knockout', `a typed prompt lands on its form (${typed.form})`);
    ok(typed.steps >= 3, `the replay wrote its steps (${typed.steps})`);
    ok(typed.form !== 'opus-scatter-net', 'known-bad: the prompt did not leave the board on the form it started with');

    // a cutoff change rebuilds on that cutoff's rows and keeps the form open
    await p.evaluate(() => HYBTAB.state.bench.select('opus-scatter-net'));
    const capFinal = await caption(p), buildsB = await p.evaluate(() => HYBTAB.state.builds);
    await setCutoff(p, 'CUT-2024-YE');
    const capYE = await caption(p), builds2 = await p.evaluate(() => HYBTAB.state.builds), form2 = await p.evaluate(() => HYBTAB.state.bench.form());
    ok(builds2 === buildsB + 1, `a cutoff change rebuilds the tab (builds ${buildsB} -> ${builds2})`);
    ok(capYE !== capFinal, `the caption follows the cutoff ("${capFinal}" -> "${capYE}")`);
    ok(form2 === 'opus-scatter-net', 'the open form survives the rebuild');
    const ownYE = await p.evaluate(() => {
      const rows = M.facts.claim_event[state.cutoff].filter(r => r.status !== 'void').concat((M.facts.claim_held[state.cutoff] || []).filter(r => r.status !== 'void'));
      return new Set(rows.map(r => r.provider)).size;
    });
    const mYE = CAP.exec(capYE);
    ok(mYE && +mYE[1] === ownYE, `at CUT-2024-YE the caption counts that cutoff's providers (${ownYE}; drawn ${mYE && mYE[1]})`);
    await setCutoff(p, 'CUT-2025-H1');
    ok((await caption(p)) === capFinal, 'back on the first cutoff, the first caption returns');
    if (shots) await p.screenshot({path: `${shots}/hybrids-1360-light.png`});
    ok(errs.length === 0, `no page errors at 1360 (${errs.join('; ').slice(0, 300)})`);
    await ctx.close();
  }

  // ---------------------------------------------------------------- known-bad: a rows adapter that ignores the cutoff
  // The caption must come from the live rows. Here fromModel is made to read one fixed cutoff whatever the header says;
  // the same "caption follows the cutoff" check has to fail on it.
  {
    const ctx = await b.newContext({viewport: {width: 1360, height: 900}}), p = await ctx.newPage();
    await p.goto(url + '#hybrids'); await p.waitForTimeout(1200);
    await p.evaluate(() => { const real = HStudioRows.fromModel; HStudioRows.fromModel = (m, c) => real(m, 'CUT-2025-H1'); });
    const c1 = await caption(p);
    await setCutoff(p, 'CUT-2024-YE');
    const c2 = await caption(p);
    const followsCutoff = c1 !== c2;
    ok(c1.startsWith('21 providers, 79 links'), 'known-bad page: starts on the same caption');
    ok(!followsCutoff, `known-bad: with the adapter pinned to one cutoff the caption stays "${c2}", so the follow-the-cutoff check fails on it`);
    await ctx.close();
  }
  // and a page whose cutoff really is different must not still say 79
  {
    const ctx = await b.newContext({viewport: {width: 1360, height: 900}}), p = await ctx.newPage();
    await p.goto(url); await p.waitForTimeout(800);
    await setCutoff(p, 'CUT-2024-YE');
    await p.click('#tabs button[data-tab="hybrids"]'); await p.waitForTimeout(900);
    const c = await caption(p);
    ok(!/, 79 links/.test(c), `opened first on another cutoff the caption is not the 79-link one ("${c}")`);
    await ctx.close();
  }

  // ---------------------------------------------------------------- the link, and a returning visitor
  {
    const ctx = await b.newContext({viewport: {width: 1280, height: 800}}), p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto(url + '#hybrids'); await p.waitForTimeout(1200);
    const s = await p.evaluate(() => ({on: document.querySelector('#tabs button.on').dataset.tab, n: document.querySelectorAll('#hybstudio .hs-tab').length}));
    ok(s.on === 'hybrids' && s.n === NFORMS, `#hybrids opens the tab on a first visit, mounted (${s.on}, ${s.n} forms)`);
    ok(s.on !== 'dash', 'known-bad: #hybrids on a first visit is not sent to the dashboard');
    ok(errs.length === 0, `no page errors from the #hybrids link (${errs.join('; ')})`);
    await ctx.close();
  }

  // ---------------------------------------------------------------- 400 px
  {
    const ctx = await b.newContext({viewport: {width: 400, height: 860}}), p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(url + '#hybrids'); await p.waitForTimeout(1500);
    const wide = () => p.evaluate(() => { const v = document.getElementById('v-hybrids'); return {doc: document.documentElement.scrollWidth, win: innerWidth, view: v.scrollWidth, cw: v.clientWidth, body: document.body.scrollWidth}; });
    let w = await wide();
    ok(w.doc <= w.win && w.view <= w.cw + 1, `no sideways scroll at 400 px (document ${w.doc}/${w.win}, view ${w.view}/${w.cw})`);
    // after a piece change, a typed prompt and the longest forms
    for (const id of ['skye-loom', 'skye-corona', 'bramble-payer-exit', 'ember-patient-threads']) { await p.evaluate(i => HYBTAB.state.bench.select(i), id); await p.waitForTimeout(250); w = await wide(); ok(w.doc <= w.win && w.view <= w.cw + 1, `no sideways scroll at 400 px on ${id} (${w.view}/${w.cw})`); }
    await p.fill('#hybstudio .hs-q', 'doctors linked by shared diagnoses'); await p.click('#hybstudio .hs-go');
    await p.waitForFunction(() => !HYBTAB.state.bench.busy(), null, {timeout: 20000}); w = await wide();
    ok(w.doc <= w.win && w.view <= w.cw + 1, `no sideways scroll at 400 px after a prompt (${w.view}/${w.cw})`);
    // known-bad: the check does see a page that is too wide
    await p.evaluate(() => { const d = document.createElement('div'); d.id = 'wideprobe'; d.style.cssText = 'width:900px;height:4px'; document.getElementById('hybstudio').appendChild(d); });
    w = await wide();
    ok(!(w.view <= w.cw + 1), `known-bad: a 900 px element is seen as sideways scroll (${w.view}/${w.cw})`);
    await p.evaluate(() => document.getElementById('wideprobe').remove());
    if (shots) { await p.evaluate(() => HYBTAB.state.bench.select('opus-scatter-net')); await p.waitForTimeout(400); await p.screenshot({path: `${shots}/hybrids-400-light.png`, fullPage: true}); }
    ok(errs.length === 0, `no page errors at 400 (${errs.join('; ').slice(0, 300)})`);
    await ctx.close();
  }

  // ---------------------------------------------------------------- dark: Studio has no dark theme, so the tab stays on Studio's own colours
  for (const [w, h, tag] of [[1360, 900, '1360'], [400, 860, '400']]) {
    const ctx = await b.newContext({viewport: {width: w, height: h}, colorScheme: 'dark'}), p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto(url + '#hybrids'); await p.waitForTimeout(1300);
    const c = await p.evaluate(() => { const a = getComputedStyle(document.querySelector('#hybstudio')).backgroundColor, v = getComputedStyle(document.body).backgroundColor, t = getComputedStyle(document.querySelector('#hybstudio .hs-title')).color; return {panel: a, body: v, ink: t}; });
    // the workbench's panel must be the page's own --panel (white here), not a dark light-dark() value on a light page
    // the page is Studio's light default, or the light lilac tint the feel layer gives the Hybrids tab (feel/surfaces.csv)
    ok(c.panel === 'rgb(255, 255, 255)' && (c.body === 'rgb(246, 245, 242)' || c.body === 'rgb(239, 234, 250)'), `dark scheme: the tab keeps Studio's colours (panel ${c.panel}, page ${c.body})`);
    ok(errs.length === 0, `dark ${tag}: no page errors`);
    if (shots) await p.screenshot({path: `${shots}/hybrids-${tag}-dark.png`, fullPage: w < 500});
    await ctx.close();
  }

  await b.close();
  console.log(`${pass}/${pass + fail} hybrids tab checks passed`); process.exit(fail ? 1 : 0);
})();
