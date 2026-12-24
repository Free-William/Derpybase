// Playwright checks for narrow-next Lane S (Studio suite):
//   node test_narrow.js
// Verifies: key-level gating from rows/objects.csv, Save as a key flag on ou-students & gb-students,
// browser profile + picks from embedded rows/signals.csv & rows/pick_rules.csv, constant-field refusal,
// small-number stop (<11 keys), Take A (loot drop right rail) & Take B (mission brief top drawer + flow lines),
// live take switching, reduced motion, FEEL-only sound (off by default), and "Your layer" kept/dropped + Studio scoping.
const { chromium } = require('playwright');
const path = require('path');
const BASE = 'file://' + path.resolve(__dirname);
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };

async function run() {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));

  // 1. Embedded narrow-next rows & key-level gating (school is NOT key-level)
  await p.goto(BASE + '/suite.html?ds=school&viz=bar&look=desk');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const embedded = await p.evaluate(() => {
    const nn = window.SUITE_ROWS && window.SUITE_ROWS.narrow_next;
    return nn ? {
      signals: nn.signals.length,
      pick_rules: nn.pick_rules.length,
      mart_rules: nn.mart_rules.length,
      takes: nn.takes.length,
      schoolKeyKind: SUITE_NARROW.keyKind('school'),
      ouKeyKind: SUITE_NARROW.keyKind('ou-students'),
      gbKeyKind: SUITE_NARROW.keyKind('gb-students'),
      soundDefault: !!(window.FEEL && window.FEEL.sound)
    } : null;
  });
  ok(embedded && embedded.signals >= 10 && embedded.pick_rules >= 10 && embedded.mart_rules >= 8 && embedded.takes === 2,
    'build.py embeds narrow-next signals, pick_rules, mart_rules and takes into rows.js');
  ok(embedded && embedded.schoolKeyKind === '' && embedded.ouKeyKind === 'student' && embedded.gbKeyKind === 'student',
    'key_kind object rows mark ou-students & gb-students as key-level and leave school off');
  ok(embedded && embedded.soundDefault === false, 'FEEL sound is off by default');

  // Verify selection menu on non-key-level dataset (school) hides Save as a key flag
  const schoolHasSaveFlag = await p.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk')).filter(n => n.__info);
    const uniq = [];
    const seen = {};
    for (const n of mks) {
      const k = SUITE_SELECT.keyOf(n.__info);
      if (!seen[k]) { seen[k] = 1; uniq.push(n.__info); }
      if (uniq.length >= 2) break;
    }
    SUITE_SELECT.setMarks(uniq, false);
    const ctx = SUITE_SELECT.ctx();
    if (!ctx) return 'NO_CTX';
    const items = SUITE_ACTIONS.items('selection', ctx);
    return items.some(i => i.id === 'selflag');
  });
  ok(schoolHasSaveFlag === false, 'non-key-level dataset (school) does not offer Save as a key flag');

  // 2. gb-students: multi-mark selection -> Save as a key flag -> Take A (loot drop)
  await p.goto(BASE + '/suite.html?ds=gb-students&viz=bar&enc=x=short_name;y=rows&look=desk&take=A');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const gbMenu = await p.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk'));
    const gbes = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBES');
    const gbms = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBMS');
    if (gbes && gbms) SUITE_SELECT.setMarks([gbes.__info, gbms.__info], false);
    const items = SUITE_ACTIONS.items('selection', SUITE_SELECT.ctx());
    const sf = items.find(i => i.id === 'selflag');
    const barBtns = Array.from(document.querySelectorAll('#seltools button')).map(b => b.textContent);
    return { hasSelflag: !!sf, label: sf && sf.label, barBtns };
  });
  ok(gbMenu.hasSelflag && /Save as a key flag/.test(gbMenu.label),
    'gb-students selection menu gains Save as a key flag from rows/objects.csv (' + gbMenu.label + ')');

  // Trigger single-mark narrowing on GBHS (causes level='High' to become constant -> M4 drop, short_name -> M8 drop, grade_level over_value + gone_value!)
  const gbRes = await p.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk'));
    const gbhs = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBHS');
    return SUITE_NARROW.saveFromMark(gbhs.__info, 'GBHS students');
  });
  await p.waitForTimeout(300);
  ok(gbRes && gbRes.flag.origin === 'narrowing' && gbRes.flag.approval === 'proposed' && gbRes.flag.kind === 'student',
    'saved key flag carries origin=narrowing, approval=proposed, kind=student');
  ok(gbRes && gbRes.flag.key_count > 100 && gbRes.profile.signals.length >= 2,
    'gb-students GBHS profile finds real signals (' + (gbRes ? gbRes.profile.signals.map(s => s.signal).join(', ') : '') + ')');
  ok(gbRes && gbRes.picks.length >= 2 && gbRes.picks.every(pk => pk.rule && /\d/.test(pk.why)),
    'picks come from pick_rules.csv with rule ids and numbers in why (' + (gbRes ? gbRes.picks.map(x => x.rule).join(', ') : '') + ')');
  const gbDropped = gbRes ? Object.fromEntries(gbRes.mart.dropped.map(d => [d.field, d.rule])) : {};
  ok(gbDropped.short_name === 'M8' && gbDropped.level === 'M4',
    'mart_rules drops short_name (M8 fixed by narrowing) and level (M4 constant in set): ' + JSON.stringify(gbDropped));
  ok(gbRes && gbRes.picks.every(pk => pk.field !== 'short_name' && pk.field !== 'level'),
    'no pick rule fires on a constant field (short_name, level excluded)');

  // Verify Take A (loot drop right rail) renders live mini-viz cards and keeps #view visible
  const takeA = await p.evaluate(() => {
    const rail = document.getElementById('narrow-rail');
    const brief = document.getElementById('narrow-brief');
    const cards = Array.from(rail.querySelectorAll('.nn-card'));
    const svgsWithMarks = cards.filter(c => c.querySelectorAll('svg.nn-mini .mk, svg.nn-mini rect, svg.nn-mini path, svg.nn-mini circle, svg.nn-mini text').length > 0).length;
    const vr = document.getElementById('view').getBoundingClientRect();
    const rr = rail.getBoundingClientRect();
    return {
      railVisible: !rail.hidden && rr.width > 250,
      briefHidden: brief.hidden,
      cardCount: cards.length,
      svgsWithMarks,
      viewVisible: vr.width > 400 && vr.height > 200
    };
  });
  ok(takeA.railVisible && takeA.briefHidden && takeA.cardCount >= 2 && takeA.svgsWithMarks >= 2 && takeA.viewVisible,
    'Take A (loot drop right rail) shows ' + takeA.cardCount + ' live mini-viz cards while keeping #view visible');

  // Switch live to Take B (mission brief top drawer) via switcher button
  await p.locator('#narrow-rail .nn-take-sw button[data-take="B"]').click();
  await p.waitForTimeout(250);
  const takeB = await p.evaluate(() => {
    const rail = document.getElementById('narrow-rail');
    const brief = document.getElementById('narrow-brief');
    const pins = document.getElementById('narrow-pins');
    const br = brief.getBoundingClientRect();
    const vr = document.getElementById('view').getBoundingClientRect();
    return {
      railHidden: rail.hidden,
      briefVisible: !brief.hidden && br.height > 80 && br.height < window.innerHeight * 0.55,
      viewVisibleBelow: vr.bottom > br.bottom + 120,
      objectives: brief.querySelectorAll('.nn-obj').length,
      flowPaths: pins.querySelectorAll('path.nn-flow').length
    };
  });
  ok(takeB.railHidden && takeB.briefVisible && takeB.viewVisibleBelow && takeB.objectives >= 2 && takeB.flowPaths >= 1,
    'Take B (mission brief top drawer) opens half-height with ' + takeB.objectives + ' objectives, ' + takeB.flowPaths + ' flow lines, view visible below');

  // Switch to "Your layer" tab in Take B and open the custom layer in Studio
  await p.locator('#narrow-brief button[data-btab="layer"]').click();
  await p.waitForTimeout(150);
  const layerTab = await p.evaluate(() => ({
    keptRows: document.querySelectorAll('#narrow-brief .nn-layer-col:nth-child(1) .nn-layer-row').length,
    droppedRows: document.querySelectorAll('#narrow-brief .nn-layer-col:nth-child(2) .nn-layer-row').length
  }));
  ok(layerTab.keptRows >= 3 && layerTab.droppedRows >= 2,
    'Your layer tab lists kept (' + layerTab.keptRows + ') and dropped (' + layerTab.droppedRows + ') fields with reasons');

  const fullFieldCount = await p.evaluate(() => SUITE.fieldsOf('gb-students').length);
  await p.locator('#narrow-brief button.nn-btn.pri').click();
  await p.waitForTimeout(300);
  const scoped = await p.evaluate(() => {
    const chips = Array.from(document.querySelectorAll('#pane-fields .chip')).map(c => c.dataset.field);
    const martBar = document.querySelector('#pane-fields .nn-mart-bar');
    return {
      chips,
      hasMartBar: !!martBar,
      filters: SUITE_APP.st.filters,
      martKept: SUITE_APP.st.ext && SUITE_APP.st.ext.mart && SUITE_APP.st.ext.mart.kept
    };
  });
  ok(scoped.hasMartBar && scoped.chips.length > 0 && scoped.chips.length < fullFieldCount && scoped.filters.length >= 1,
    'Open your layer scopes Fields pane to ' + scoped.chips.length + ' of ' + fullFieldCount + ' fields with flag applied');
  ok(scoped.chips.indexOf('short_name') < 0 && scoped.chips.indexOf('level') < 0,
    'dropped constant/fixed fields (short_name, level) are absent from the scoped Fields pane');

  // Exit layer restores full Fields pane
  await p.locator('#pane-fields .nn-mart-bar button', { hasText: 'Exit layer' }).click();
  await p.waitForTimeout(200);
  const restoredCount = await p.evaluate(() => document.querySelectorAll('#pane-fields .flist .chip').length);
  ok(restoredCount === fullFieldCount, 'Exit layer restores all ' + restoredCount + ' fields');

  // 3. gb-students M5 near-empty drop: internet_at_home = 1 makes internet_barrier 0% filled -> M5 drop!
  await p.goto(BASE + '/suite.html?ds=gb-students&viz=bar&enc=x=internet_at_home;y=rows&look=desk&take=A');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const m5Check = await p.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk'));
    const hasNet = mks.find(n => n.__info && n.__info.filt && String(n.__info.filt[1]) === '1');
    const r = SUITE_NARROW.saveFromMark(hasNet.__info, 'Has home internet');
    const barDrop = r.mart.dropped.find(d => d.field === 'internet_barrier');
    return { barDrop };
  });
  ok(m5Check.barDrop && m5Check.barDrop.rule === 'M5',
    'internet_barrier (0% filled when internet_at_home=1) is dropped with rule M5 (coverage < 5%)');

  // 4. ou-students: multi-mark selection + small-number stop (< 11 keys -> P0 table, zero lifts)
  await p.goto(BASE + '/suite.html?ds=ou-students&viz=bar&enc=x=module;y=rows;color=-&look=desk&take=A');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const ouRes = await p.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk'));
    const aaa = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'AAA');
    const ggg = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GGG');
    SUITE_SELECT.setMarks([aaa.__info, ggg.__info], false);
    const out = SUITE_NARROW.saveFromSelection('Modules AAA + GGG');
    // Small-number stop test: pick 1 tiny row with rows < 11
    const all = SUITE.D['ou-students'];
    const tinyIdx = all.findIndex(r => Number(r.rows) <= 3);
    const smallFlag = { flag: 'tiny_test', label: 'Tiny set', kind: 'student', expr: 'keys(1)', filter: ['rid', '', [tinyIdx]], keys: [tinyIdx], key_count: Number(all[tinyIdx].rows), all_keys: 32593, narrow_fields: [], fixed_fields: [] };
    const smallProf = SUITE_NARROW.profile('ou-students', smallFlag);
    const smallPicks = SUITE_NARROW.picks('ou-students', smallProf);
    return {
      ouKeys: out.flag.key_count,
      ouSignals: out.profile.signals.map(s => s.signal),
      ouPicks: out.picks.map(x => ({ rule: x.rule, viz: x.viz, why: x.why })),
      smallStop: smallProf.small_stop,
      smallSignals: smallProf.signals.map(s => s.signal),
      smallPickRule: smallPicks[0] && smallPicks[0].rule,
      smallPickViz: smallPicks[0] && smallPicks[0].viz
    };
  });
  ok(ouRes.ouKeys > 1000 && ouRes.ouSignals.length >= 2 && ouRes.ouPicks.length >= 2,
    'ou-students multi-mark flag (' + ouRes.ouKeys + ' students) profiles & picks: ' + ouRes.ouPicks.map(x => x.rule + ':' + x.viz).join(', '));
  ok(ouRes.smallStop && ouRes.smallSignals.length === 1 && ouRes.smallSignals[0] === 'size' && ouRes.smallPickRule === 'P0' && ouRes.smallPickViz === 'table',
    'small-number stop (<11 keys) emits only size -> P0 table with zero lifts');

  // 4b. A flag saved under a view filter keeps the filtered keys after the filter is cleared (Codex BEAST, post-merge
  //     finding on PR 994: a 79-student flag reopened as 320)
  await p.goto(BASE + '/suite.html?ds=gb-students&viz=bar&enc=x=short_name;y=rows&look=desk&take=A');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const viewScoped = await p.evaluate(() => {
    const st = SUITE_APP.st, S = window.SUITE;
    const grades = Array.from(new Set(S.D['gb-students'].map(r => r.grade_level))).sort();
    st.filters.push(['in', 'grade_level', [grades[0]]]);
    SUITE_APP.paint();
    const gbhs = Array.from(document.querySelectorAll('#view .mk')).find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBHS')
      || Array.from(document.querySelectorAll('#view .mk')).find(n => n.__info && n.__info.filt);
    const want = S.D['gb-students'].filter(r => r.grade_level === grades[0] && r[gbhs.__info.filt[0]] === gbhs.__info.filt[1]).length;
    const sel = SUITE_NARROW.saveFromMark(gbhs.__info, 'Scoped by grade');
    const saved = SUITE_NARROW.flags('gb-students').filter(f => f.label === 'Scoped by grade')[0];
    st.filters.length = 0; SUITE_APP.paint();
    SUITE_NARROW.reopen(saved.flag); SUITE_NARROW.openLayer();
    const rows = S.D['gb-students'].length ? (window.SUITE_FILTERS ? SUITE_FILTERS.apply(S.D['gb-students'], st.filters).length : -1) : -1;
    return { nkeys: saved.keys.length, markRows: (gbhs.__info.rows||[]).length, want, key_count: saved.key_count, after: rows, expr: saved.expr, view_filters: (saved.view_filters || []).length };
  });
  ok(viewScoped.want > 0 && viewScoped.nkeys === viewScoped.want && viewScoped.after === viewScoped.want && /grade_level in/.test(viewScoped.expr) && viewScoped.view_filters === 1,
    'flag saved under a grade filter reopens as the same ' + viewScoped.want + ' rows after the filter is cleared (' + JSON.stringify(viewScoped) + ')');

  // 5. Reduced motion check (both Take A and Take B disable animations)
  const ctxCalm = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const pCalm = await ctxCalm.newPage();
  await pCalm.goto(BASE + '/suite.html?ds=gb-students&viz=bar&enc=x=short_name;y=rows&look=desk&take=A');
  await pCalm.waitForSelector('#view .mk');
  await pCalm.waitForTimeout(150);
  const calmCheck = await pCalm.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk'));
    const gbhs = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBHS');
    SUITE_NARROW.saveFromMark(gbhs.__info, 'GBHS calm');
    const cardAnim = getComputedStyle(document.querySelector('#narrow-rail .nn-card')).animationName;
    SUITE_NARROW.setTake('B', true);
    const briefAnim = getComputedStyle(document.getElementById('narrow-brief')).animationName;
    return { calm: document.body.dataset.calm, cardAnim, briefAnim };
  });
  ok(calmCheck.calm === '1' && calmCheck.cardAnim === 'none' && calmCheck.briefAnim === 'none',
    'reduced motion sets data-calm=1 and disables animations on both Take A and Take B');
  await ctxCalm.close();

  ok(errs.length === 0, 'zero page errors' + (errs.length ? ': ' + errs.join('; ') : ''));
  await b.close();
  console.log('\n' + (fails ? fails + ' FAILED' : 'ALL NARROW-NEXT LANE S CHECKS PASSED'));
  process.exit(fails);
}

run().catch(e => { console.error(e); process.exit(1); });
