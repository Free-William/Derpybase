// Playwright checks for narrow-next Lane S (Studio suite):
//   node test_narrow.js
// Verifies: key-level gating from rows/objects.csv, Save as a key flag on ou-students & gb-students,
// browser profile + picks from embedded rows/signals.csv & rows/pick_rules.csv, constant-field refusal,
// small-number stop (<11 keys), Take A (loot drop right rail) & Take B (mission brief top drawer + flow lines),
// live take switching, reduced motion, FEEL-only sound (off by default), and "Your layer" kept/dropped + Studio scoping.
const path = require('path');
let chromium;
try { chromium = require('playwright').chromium; }
catch (e) { chromium = require('playwright-core').chromium; }
const CHROME = process.env.CHROME_PATH || (process.platform === 'win32' ? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe' : undefined);
const BASE = 'file://' + path.resolve(__dirname).replace(/\\/g, '/');
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };

async function run() {
  const b = await chromium.launch(CHROME && require('fs').existsSync(CHROME) ? { executablePath: CHROME } : {});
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

  // 5. Ghost / lift comparison minis in Take A and Take B (narrow-next-ghost)
  await p.goto(BASE + '/suite.html?ds=gb-students&viz=bar&enc=x=short_name;y=rows&look=desk&take=A');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const ghostCheck = await p.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk'));
    const gbhs = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBHS');
    SUITE_NARROW.saveFromMark(gbhs.__info, 'GBHS ghost check');
    const takeACards = Array.from(document.querySelectorAll('#narrow-rail .nn-card')).map(c => {
      const sv = c.querySelector('svg.nn-mini');
      return {
        rule: c.dataset.rule,
        compare: sv && sv.getAttribute('data-compare'),
        ghosts: sv ? sv.querySelectorAll('.nn-ghost, .nn-ghost-line, .nn-ghost-share').length : 0,
        sets: sv ? sv.querySelectorAll('.nn-set, .nn-set-line, .nn-zero-dot').length : 0,
        refs: sv ? sv.querySelectorAll('.nn-ref').length : 0,
        texts: sv ? Array.from(sv.querySelectorAll('text')).map(t => t.textContent) : []
      };
    });
    // Switch to Take B -> Next quests and verify identical ghost/lift mini comparisons
    SUITE_NARROW.setTake('B', true);
    const qTab = document.querySelector('#narrow-brief button[data-btab="quests"]');
    if (qTab) qTab.click();
    const takeBCards = Array.from(document.querySelectorAll('#narrow-brief .nn-quests .nn-card')).map(c => {
      const sv = c.querySelector('svg.nn-mini');
      return {
        rule: c.dataset.rule,
        compare: sv && sv.getAttribute('data-compare'),
        ghosts: sv ? sv.querySelectorAll('.nn-ghost, .nn-ghost-line, .nn-ghost-share').length : 0,
        sets: sv ? sv.querySelectorAll('.nn-set, .nn-set-line, .nn-zero-dot').length : 0
      };
    });
    // GBHS alone is a marginal effect. Select one different device per school
    // to witness a genuinely stronger joint lift in the same dataset.
    SUITE_NARROW.setTake('A', true);
    const devices = {GBHS:'Tablet', GBMS:'Laptop Computer', GBES:'Desktop Computer'};
    const paired = SUITE.D['gb-students'].filter(r => devices[r.short_name] === r.device_away_from_school);
    SUITE_NARROW.saveFromMark({rows:paired}, 'School and device');
    const heat = document.querySelector('#narrow-rail .nn-card[data-rule="P7"] svg.nn-mini');
    const pairCard = heat && {compare:heat.dataset.compare, ghosts:heat.querySelectorAll('.nn-ghost').length,
                              sets:heat.querySelectorAll('.nn-set').length};
    // Also select GBES + GBMS where P9 (gone_value) fires directly as a Take A card
    SUITE_NARROW.setTake('A', true);
    const gbes = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBES');
    const gbms = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GBMS');
    SUITE_SELECT.setMarks([gbes.__info, gbms.__info], false);
    SUITE_NARROW.saveFromSelection('GBES + GBMS ghost check');
    const goneCards = Array.from(document.querySelectorAll('#narrow-rail .nn-card')).map(c => {
      const sv = c.querySelector('svg.nn-mini');
      return {
        rule: c.dataset.rule,
        compare: sv && sv.getAttribute('data-compare'),
        ghosts: sv ? sv.querySelectorAll('.nn-ghost, .nn-gone-ghost').length : 0,
        sets: sv ? sv.querySelectorAll('.nn-zero-dot').length : 0
      };
    });
    const p0Mode = SUITE_NARROW.compareModeFor({ rule: 'P0', signal: 'size', slots: 'rows of the set' });
    const allModes = ['time_span', 'time_shift', 'over_value', 'measure_shift', 'rare_field', 'geo_spread', 'pairs', 'hierarchy', 'gone_value', 'size']
      .map(sig => [sig, SUITE_NARROW.compareModeFor({ signal: sig, slots: '' })]);
    return { pairCard, takeACards, takeBCards, goneCards, p0Mode, allModes };
  });
  const p3Card = ghostCheck.takeACards.find(c => c.rule === 'P3');
  const p7Card = ghostCheck.pairCard;
  ok(!ghostCheck.takeACards.some(c => c.rule === 'P7'), 'GBHS alone does not repeat marginal lift as a pair');
  const p9Card = ghostCheck.goneCards.find(c => c.rule === 'P9');
  ok(p3Card && p3Card.compare === 'lift-bar' && p3Card.ghosts >= 2 && p3Card.sets >= 2 && p3Card.refs >= 1 && p3Card.texts.some(t => /×/.test(t)),
    'Take A P3 (over_value) renders lift-bar against everyone ghost + 1x reference line (' + JSON.stringify(p3Card && p3Card.texts.slice(0, 6)) + ')');
  ok(p7Card && p7Card.compare === 'lift-heat' && p7Card.ghosts >= 1 && p7Card.sets >= 1,
    'Take A P7 (pairs) renders lift-heat against everyone baseline');
  ok(p9Card && p9Card.compare === 'gone-bar' && p9Card.ghosts >= 1 && p9Card.sets >= 1,
    'Take A P9 (gone_value) renders missing values as everyone ghost bars with 0% set markers');
  ok(ghostCheck.takeACards.every(c => c.rule === 'P0' || (c.ghosts > 0 && c.sets > 0)),
    'every non-P0 loot-drop card draws both set and everyone ghost/comparison marks');
  ok(ghostCheck.takeBCards.length === ghostCheck.takeACards.length && ghostCheck.takeBCards.every(c => c.rule === 'P0' || (c.ghosts > 0 && c.sets > 0)),
    'Take B Next-quests cards render the same set-vs-everyone ghost/lift minis');
  ok(ghostCheck.p0Mode === 'set-table' && ghostCheck.allModes.filter(([s, m]) => s !== 'size' && m === 'set-table').length === 0,
    'all 9 comparison signals map to dedicated ghost/lift modes while P0 stays set-table');

  // 6. PR 994 reopen-membership regression (codex-beast): filtered mark stays exact after clearing source filter (Take A & Take B)
  await p.goto(BASE + '/suite.html?ds=gb-students&viz=bar&enc=x=short_name;y=rows&look=desk&take=A');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const reopenCheck = await p.evaluate(() => {
    const A = SUITE_APP, N = SUITE_NARROW, ds = A.st.ds, all = SUITE.D[ds];
    const count = rs => rs.reduce((s, r) => s + Number(r.rows || 1), 0);
    const grade11 = all.find(r => r.short_name === 'GBHS').grade_level;
    A.st.filters = [['grade_level', grade11]];
    A.paint();
    const mark = Array.from(document.querySelectorAll('#view .mk')).find(m => m.__info && m.__info.filt && m.__info.filt[1] === 'GBHS');
    const rec = N.saveFromMark(mark.__info, 'one grade');
    const visible = count(A.last().rows.filter(r => r.short_name === 'GBHS'));
    // Clear filters, reopen in Take A, open top pick
    N.close();
    A.st.filters = [];
    A.paint();
    N.reopen(rec.flag.flag);
    N.openPick(N.state().picks[0], 0);
    const pickOpened = count(A.last().rows);
    const pickGrades = [...new Set(A.last().rows.map(r => r.grade_level))];
    // Clear filters again, reopen in Take B, then pause for flow lines
    N.close();
    A.st.filters = [];
    A.st.viz = 'bar';
    A.st.enc = { x: 'short_name', y: 'rows' };
    A.paint();
    N.setTake('B', true);
    N.reopen(rec.flag.flag);
    return {
      flag: rec.flag, visible, saved: rec.flag.key_count, profile: rec.profile.set_keys,
      pickOpened, pickGrades, grade11
    };
  });
  await p.waitForTimeout(120);
  const reopenPart2 = await p.evaluate(({ flag, grade11 }) => {
    const A = SUITE_APP, N = SUITE_NARROW, ds = A.st.ds;
    const count = rs => rs.reduce((s, r) => s + Number(r.rows || 1), 0);
    const flowCountB = document.querySelectorAll('#narrow-pins path.nn-flow').length;
    N.openLayer();
    const layerOpened = count(A.last().rows);
    const layerGrades = [...new Set(A.last().rows.map(r => r.grade_level))];
    const filterKind = A.st.filters[0] && A.st.filters[0][0];
    // Legacy mismatched flag (predicate wider than saved keys) must also bind to rid
    const legacy = Object.assign({}, flag, { filter: ['short_name', 'GBHS'] });
    const legacyFlt = N.membershipFilter(ds, legacy);
    // Combine rid + eq filter and check filters.js rowsLeft count badge matches rendered rows
    A.st.filters = [flag.filter, ['grade_level', grade11]];
    A.paint();
    const comboRows = A.last().rows.length;
    const badgeTxt = (document.querySelector('#filters .fcount') || {}).textContent || '';
    return {
      layerOpened, layerGrades, filterKind, flowCountB,
      legacyKind: legacyFlt && legacyFlt[0],
      comboRows, badgeMatches: badgeTxt.indexOf(comboRows.toLocaleString() + ' of ') === 0
    };
  }, { flag: reopenCheck.flag, grade11: reopenCheck.grade11 });
  ok(reopenCheck.visible === reopenCheck.saved && reopenCheck.saved === reopenCheck.profile && reopenCheck.pickOpened === reopenCheck.visible && reopenPart2.layerOpened === reopenCheck.visible,
    'filtered mark reopen keeps exact membership (' + reopenCheck.visible + ' students across mark, flag, profile, Take A openPick=' + reopenCheck.pickOpened + ', Take B openLayer=' + reopenPart2.layerOpened + ')');
  ok(reopenCheck.pickGrades.length === 1 && reopenPart2.layerGrades.length === 1 && reopenPart2.filterKind === 'rid' && reopenPart2.legacyKind === 'rid',
    'reopened layer stays on single saved grade (' + reopenPart2.layerGrades.join(',') + ') using exact rid snapshot (incl. legacy flag upgrade)');
  ok(reopenPart2.badgeMatches,
    'filters.js rowsLeft badge matches combined rid + eq filter (' + reopenPart2.comboRows + ' rows)');

  // 6b. Take B flow lines on a rid snapshot flag with signals (ou-students 2014 AAA + GGG)
  await p.goto(BASE + '/suite.html?ds=ou-students&viz=bar&enc=x=module;y=rows;color=-&look=desk&take=B');
  await p.waitForSelector('#view .mk');
  await p.waitForTimeout(150);
  const ridFlowSetup = await p.evaluate(() => {
    const mks = Array.from(document.querySelectorAll('#view .mk'));
    const aaa = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'AAA');
    const ggg = mks.find(n => n.__info && n.__info.filt && n.__info.filt[1] === 'GGG');
    SUITE_SELECT.setMarks([aaa.__info, ggg.__info], false);
    const out = SUITE_NARROW.saveFromSelection('Modules AAA + GGG Take B');
    return { filterKind: out.flag.filter[0], sigs: out.profile.signals.length };
  });
  await p.waitForSelector('#narrow-pins path.nn-flow', {state:'attached', timeout:3000});
  const ridFlowCount = await p.evaluate(() => document.querySelectorAll('#narrow-pins path.nn-flow').length);
  ok(ridFlowSetup.filterKind === 'rid' && ridFlowSetup.sigs >= 2 && ridFlowCount >= 1,
    'Take B flow lines still pin to marks for rid snapshot flags (' + ridFlowCount + ' flow lines on ' + ridFlowSetup.sigs + ' objectives)');

  // 6b. A flag saved under a view filter keeps the filtered keys after the filter is cleared (Codex BEAST, post-merge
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

  // 7. Reduced motion check (both Take A and Take B disable animations)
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
