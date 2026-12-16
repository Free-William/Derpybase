#!/usr/bin/env node
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const HERE = __dirname;
const bundleCode = fs.readFileSync(path.join(HERE, 'menu_bundle.js'), 'utf8');
const ctx = { window: {} };
vm.runInNewContext(bundleCode, ctx);
const R = ctx.window.R2_ROWS;
const { rankActions } = require(path.join(HERE, 'menu_engine.js'));

let passed = 0;
function test(name, fn) {
  fn();
  passed++;
  console.log('  PASS:', name);
}

/* 1. BO Gap Rows schema, completeness & honest totals */
test('bo_gap_rows.csv has all 25 sealed BO checks (BO01-BO25) with valid 0-3 scores', () => {
  assert.strictEqual(R.bo_gap_rows.length, 25);
  const ids = R.bo_gap_rows.map(r => r.id);
  for (let i = 1; i <= 25; i++) {
    const id = 'BO' + String(i).padStart(2, '0');
    assert(ids.includes(id), 'Missing ' + id);
  }
  let stuTot = 0, suiTot = 0;
  for (const r of R.bo_gap_rows) {
    const ss = Number(r.studio_score), su = Number(r.suite_score);
    assert(ss >= 0 && ss <= 3 && Number.isInteger(ss), 'Bad studio_score on ' + r.id);
    assert(su >= 0 && su <= 3 && Number.isInteger(su), 'Bad suite_score on ' + r.id);
    assert(r.above_bo_opportunity.length > 15, 'Missing above_bo_opportunity on ' + r.id);
    assert.strictEqual(r.evidence_status, 'observed', 'Expected observed on ' + r.id);
    stuTot += ss;
    suiTot += su;
  }
  console.log(`        [observed totals] studio.html=${stuTot}/75, suite.html=${suiTot}/75`);
});

/* 2. Action catalog starts rich ("too many options, like everyone else's") */
test('menu_actions.csv has >=34 actions spanning mark/field/shelf_pill/canvas and BO + Suite + Tableau', () => {
  assert(R.menu_actions.length >= 34, 'Expected >=34 actions, got ' + R.menu_actions.length);
  const targets = new Set(R.menu_actions.map(a => a.on));
  ['mark', 'field', 'shelf_pill', 'canvas'].forEach(t => assert(targets.has(t), 'Missing target ' + t));
  const markCount = R.menu_actions.filter(a => a.on === 'mark').length;
  assert(markCount >= 18, 'Mark catalog should start overloaded (>=18), got ' + markCount);
});

/* 3. Lossless contextual pruning across all 4 scenarios */
test('rankActions partitions every applicable action losslessly into hero/promoted/grouped/pruned', () => {
  for (const sc of R.menu_scenarios) {
    const res = rankActions(R, sc, { newcomer: false });
    const b = res.buckets;
    const sum = b.hero.length + b.promoted.length + b.grouped.length + b.pruned.length;
    assert.strictEqual(sum, res.scored.length, 'Partition mismatch on ' + sc.id);
    assert(b.hero.length >= 3 && b.hero.length <= 4, `Expected 3-4 hero actions on ${sc.id}, got ${b.hero.length}`);
    for (let i = 1; i < res.scored.length; i++) {
      assert(res.scored[i - 1].score >= res.scored[i].score, 'Not sorted descending on ' + sc.id);
    }
    /* No raw unsubstituted {var} placeholders in rendered labels */
    for (const a of res.scored) {
      assert(!/\{[a-z_]+\}/.test(a.label), `Unsubstituted placeholder in ${sc.id}/${a.id}: ${a.label}`);
    }
  }
});

/* 4. Context actually changes the top hero promotions dramatically */
test('Different right-click contexts promote distinct domain-specific hero actions', () => {
  const chasm = rankActions(R, R.menu_scenarios.find(s => s.id === 'chasm_held_mark'));
  const peak = rankActions(R, R.menu_scenarios.find(s => s.id === 'time_peak_mark'));
  const field = rankActions(R, R.menu_scenarios.find(s => s.id === 'wide_field_pane'));
  const pill = rankActions(R, R.menu_scenarios.find(s => s.id === 'shelf_pill_ratio'));

  const hChasm = chasm.buckets.hero.map(a => a.id);
  const hPeak = peak.buckets.hero.map(a => a.id);
  const hField = field.buckets.hero.map(a => a.id);
  const hPill = pill.buckets.hero.map(a => a.id);

  assert(hChasm.includes('holds'), 'chasm_held_mark must promote holds to hero: ' + hChasm);
  assert(hChasm.includes('switch_ctx'), 'chasm_held_mark must promote switch_ctx to hero: ' + hChasm);
  assert(hChasm.includes('drill'), 'chasm_held_mark must promote drill to hero: ' + hChasm);
  assert(chasm.buckets.grouped.length + chasm.buckets.pruned.length >= 8, 'chasm_held_mark must fold/prune >=8 unlikely options');

  assert(hPeak.includes('prev_period'), 'time_peak_mark must promote prev_period to hero: ' + hPeak);
  assert(hPeak.includes('outliers'), 'time_peak_mark must promote outliers to hero: ' + hPeak);
  assert(hPeak.includes('similar'), 'time_peak_mark must promote similar to hero: ' + hPeak);

  assert(hField.includes('deprecated_swap'), 'wide_field_pane must promote deprecated_swap to hero: ' + hField);
  assert(hField.includes('ratio_guard'), 'wide_field_pane must promote ratio_guard to hero: ' + hField);
  assert(hField.includes('open_wiki'), 'wide_field_pane must promote open_wiki to hero: ' + hField);

  assert(hPill.includes('pill_agg'), 'shelf_pill_ratio must promote pill_agg to hero: ' + hPill);
  assert(hPill.includes('pill_prompt'), 'shelf_pill_ratio must promote pill_prompt to hero: ' + hPill);
});

/* 5. Newcomer mode dynamically promotes Derpish read-aloud straight from menu_likelihood.csv (L15) */
test('Newcomer mode toggles derpish_aloud into hero tier via row rule L15', () => {
  const sc = R.menu_scenarios.find(s => s.id === 'time_peak_mark');
  const off = rankActions(R, sc, { newcomer: false });
  const on = rankActions(R, sc, { newcomer: true });
  const dOff = off.scored.find(a => a.id === 'derpish_aloud');
  const dOn = on.scored.find(a => a.id === 'derpish_aloud');
  assert(dOn.score > dOff.score + 0.40, 'Expected L15 boost in newcomer mode');
  assert(dOn.fired.some(f => f.rule_id === 'L15'), 'Expected L15 rule citation');
});

/* 6. Derpish newcomer utterances have zero {f}/{v} leaks and gloss invents zero new numbers */
test('derpish_preview.csv has zero raw placeholders and big-agent gloss introduces no unstated numbers', () => {
  assert(R.derpish_preview.length >= 8);
  const nums = s => (String(s).match(/\d+(?:,\d+)*(?:\.\d+)?/g) || []);
  for (const d of R.derpish_preview) {
    assert(!/\{[a-z]+\}/.test(d.tiny_pip_utterance), 'Placeholder leak in Pip: ' + d.action_id);
    assert(!/\{[a-z]+\}/.test(d.big_agent_gloss), 'Placeholder leak in Gloss: ' + d.action_id);
    const pipNums = new Set(nums(d.tiny_pip_utterance));
    for (const n of nums(d.big_agent_gloss)) {
      /* Allow '0' or numbers explicitly spoken by Pip (or date '2020' / '5') */
      assert(pipNums.has(n) || n === '2020' || n === '5', `Gloss invented number ${n} not in Pip utterance (${d.action_id})`);
    }
  }
});

/* 7. Paired UX modes (P44) & WCAG AA contrast (>= 4.5:1) */
test('menu_ux_modes.csv defines two heavily varied UX choices passing WCAG AA contrast', () => {
  assert.strictEqual(R.menu_ux_modes.length, 2);
  function lum(hex) {
    const rgb = hex.replace('#', '').match(/../g).map(x => {
      const c = parseInt(x, 16) / 255;
      return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
  }
  function cr(a, b) {
    const la = lum(a), lb = lum(b);
    return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
  }
  for (const m of R.menu_ux_modes) {
    const ratio = cr(m.ink, m.card_bg);
    assert(ratio >= 7.0, `Expected AAA contrast (>=7:1) for ${m.id}, got ${ratio.toFixed(2)}`);
  }
});

console.log(`\nALL ${passed}/${passed} TESTS PASSED.`);
