// SPDX-License-Identifier: Apache-2.0
// Prompt routes for DERPYBase Studio's AI box: asks that name a chart type Studio already draws (crosstab, map, KPI cards,
// heatmap, box plot, histogram) or a hybrid form, answered before the word plan. Deterministic, in the page, no language model.
//
//   routePlan(ask, ctx) -> a plan in agentPlan's own shape ({title, tiles, preface, after?}), or null
//
// null means "not mine": agentPlan carries on, so its refusals (premiums, unknown words, time grains, Top N) still apply.
// A plan with no tiles and a reason in `preface` means "mine, and it can't be built": the same shape agentWordPlan uses for
// a refusal, with the engine's own reason, so nothing is swapped in for what was asked.
//
// Fields come from Studio's own resolver (ctx.words = agentWords, over the dictionary); nothing is invented. A word the
// resolver can't place, a time grain, a Top N, or a scripted-dashboard word sends the ask back to agentPlan (null).
// Small cells: ZIP3 is restricted, and the map and the crosstab already read it with cells under 11 members suppressed
// (DViz.suppress); this file only chooses those views, it never draws or counts anything.
//
// ctx (the page adapter below builds it from Studio's globals; a test can pass its own):
//   words(ask)         agentWords: {meas, dims, filters, hits:[{id, phrase}], payers, time, top, unmatched, intent, years, months}
//   FB                 field id -> field ({name, role, sensitivity})
//   dimOK(d, m), whyNot(d, m)   whether a dimension reaches a measure, and why not
//   check(tile)        null when the tile can be drawn as its view, else the engine's reason
//   years(W, notes)    agYears: the Year/Month slicer steps for years named in the ask ({after:[...]}) or {}
//   hybrid             {plan(ask) -> HPlan.plan result, forms: [{id, title}], score(ask) -> top form's score}  (optional)
(function (root) {
  'use strict';
  const norm = s => ' ' + String(s || '').toLowerCase().replace(/[^a-z0-9$%]+/g, ' ').trim() + ' ';
  const has = (q, re) => re.test(q);
  const list = xs => xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ' and ' + xs[xs.length - 1];

  // ---------------------------------------------------------------- what each route listens for
  const TRIG = {
    crosstab: /\b(cross ?tabs?|cross ?tabulations?|pivot(?: ?tables?)?|matrix|matrices)\b/,
    kpi: /\b(kpis?|headline (?:numbers?|figures?)|big numbers?|scorecards?|key (?:figures?|numbers?))\b/,
    heat: /\bheat ?maps?\b/,
    hist: /\b(histograms?|distributions? of)\b/,
    box: /\b(box ?plots?|box and (?:whisker|strip)|spread|distributions?)\b/,
    map: /\b(maps?|geograph\w*|where)\b/,
  };
  // words that name the route itself, so they are not "unmatched" fields
  const ROUTE_WORDS = new Set('crosstab crosstabs cross tab tabs crosstabulation pivot pivots matrix matrices kpi kpis headline big number numbers figure figures key scorecard scorecards heat heatmap heatmaps map maps box boxplot boxplots plot plots whisker strip spread distribution distributions histogram histograms geographic geographically geography where'.split(' '));
  // a hybrid is named by a word about links, networks or hand-offs: a score alone is not enough, because "cost per member by
  // payer" scores well on some forms just from the nouns it shares with them
  const HYBRID_CUE = /\b(link(?:s|ed|ing)?|networks?|webs?|knock(?:s|ed|ing)? ?outs?|knock(?:s|ed|ing)? \w+ out|take(?:s|n)? out|scatter(?:s|ed|plot)?|hand ?offs?|hand(?:s|ed)? off|saw them next|see them next|seen next|share[sd]? (?:the same )?(?:patients?|members?|diagnos\w+|codes?)|shared (?:patients?|members?|diagnos\w+|codes?)|connect(?:s|ed|ions?)|hubs?|chords?|arcs?|lanes?|twins?|care teams?|stray|spellings?|payer exit|corona|loom|threads?)\b/;
  // words of the scripted showcase dashboards and the Flows tab, which keep their own plans
  const NOT_HYBRID = /\b(both layers|two layers|layers?|sankey|alluvial|flows?)\b/;

  // ---------------------------------------------------------------- the hooks other tabs fill in
  // PLANROUTES.hooks.flows(ask, ctx) -> a plan or null. The Flows modes (map, bubbles, network, Sankey, alluvial, moving dots)
  // are not on this branch; when that tab lands, set it here and routePlan will ask it after the hybrids and before the charts.
  const hooks = {flows: null};

  // ---------------------------------------------------------------- fields from Studio's resolver
  function fieldsOf(ask, ctx) {
    const W = ctx.words(ask), n = norm(ask);
    const at = h => { const i = n.indexOf(norm(h.phrase)); return i < 0 ? 1e9 : i; };
    const order = ids => ids.map(id => ({id, i: Math.min(...W.hits.filter(h => h.id === id).map(at), 1e9)})).sort((a, b) => a.i - b.i).map(x => x.id);
    const stray = (W.unmatched || []).filter(w => !ROUTE_WORDS.has(w));
    return {W, stray, meas: order(W.meas || []), dims: order(W.dims || [])};
  }
  // a plan the router won't make: not its words, so agentPlan keeps them
  const clean = F => !F.stray.length && !(F.W.time || []).length && !F.W.top && !(F.W.intent || []).length;

  const name = (ctx, id) => ctx.FB[id].name;
  const tileTitle = (ctx, rows, vals, extra) => vals.map(m => name(ctx, m)).join(', ') + (rows.length ? ' by ' + rows.map(d => name(ctx, d)).join(' and ') : '') + (extra || '');
  const refusal = (title, notes) => ({title, tiles: [], preface: notes});

  // The part every chart route shares: the named fields, a default measure with a note, filters, payers, years.
  function base(ask, ctx, F, o) {
    const notes = [], W = F.W;
    let meas = F.meas.slice(), dims = F.dims.slice();
    if (!meas.length) {
      meas = o.defaultMeas.slice();
      notes.push(`You didn’t name a measure, so this uses ${list(meas.map(m => name(ctx, m)))}. Say “cost”, “PMPM” or “members” for others.`);
    }
    if (o.maxMeas && meas.length > o.maxMeas) {
      notes.push(`${o.label} takes ${o.maxMeas === 1 ? 'one measure' : 'up to ' + o.maxMeas + ' measures'}, so this uses ${list(meas.slice(0, o.maxMeas).map(m => name(ctx, m)))} and leaves out ${list(meas.slice(o.maxMeas).map(m => name(ctx, m)))}.`);
      meas = meas.slice(0, o.maxMeas);
    }
    return {notes, meas, dims, W};
  }
  // every named dimension must reach every measure, or the route says which one doesn't (nothing is dropped quietly)
  function reach(ctx, dims, meas) {
    for (const d of dims) for (const m of meas) if (!ctx.dimOK(d, m)) return ctx.whyNot(d, m) || `${name(ctx, d)} doesn’t reach ${name(ctx, m)}.`;
    return null;
  }
  function finish(ask, ctx, B, tile, extraNotes) {
    const notes = B.notes.concat(extraNotes || []);
    B.W.payers.forEach(p => notes.push(`“${p.phrase}” is a payer, but the dictionary has no predefined filter that keeps only it, so every payer is shown. Add a Payer slicer on the dashboard to keep only it.`));
    if (B.W.filters.length) { tile.filtersExtra = B.W.filters.slice(); tile.title += ` (${B.W.filters.map(f => name(ctx, f)).join(', ')})`; }
    const plan = {title: tile.title, tiles: [tile], preface: notes};
    const y = ctx.years ? ctx.years(B.W, notes) : null;
    if (y && y.after) plan.after = y.after;
    return plan;
  }
  function build(ask, ctx, B, tile, extraNotes) {
    const why = ctx.check(tile);
    if (why) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([`${tile.viz === 'kpi' ? 'KPI cards' : tile.viz} can’t draw this: ${why}. Nothing else was swapped in.`]));
    return finish(ask, ctx, B, tile, extraNotes);
  }

  // ---------------------------------------------------------------- the chart routes
  function crosstab(ask, ctx, F) {
    const B = base(ask, ctx, F, {label: 'A crosstab', defaultMeas: ['claim_events'], maxMeas: 3});
    if (!B.dims.length) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat(['A crosstab needs something down the side and something across: say “crosstab of paid by payer and specialty”.']));
    const dims = B.dims.slice(0, 4), cut = B.dims.slice(4);
    const bad = reach(ctx, dims, B.meas); if (bad) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([bad]));
    const across = dims.length > 1 ? dims[dims.length - 1] : null, down = across ? dims.slice(0, -1) : dims;
    const ex = [`Read the ask as a Crosstab: ${list(down.map(d => name(ctx, d)))} down the side${across ? ` and ${name(ctx, across)} across the top` : ''}, ${list(B.meas.map(m => name(ctx, m)))} in the cells.`];
    if (cut.length) ex.push(`A crosstab past four dimensions can’t be read, so ${list(cut.map(d => name(ctx, d)))} was left out.`);
    if (dims.some(d => ctx.FB[d].sensitivity === 'restricted')) ex.push('ZIP3 is restricted: its cells with fewer than 11 members are suppressed, and any total that would give one back is withheld.');
    return build(ask, ctx, B, {title: tileTitle(ctx, dims, B.meas, ' (crosstab)'), rows: dims, vals: B.meas, viz: 'crosstab', why: 'A crosstab puts one dimension down the side and the next across the top, with the measures in the cells.'}, ex);
  }
  function heat(ask, ctx, F) {
    const B = base(ask, ctx, F, {label: 'A heatmap', defaultMeas: ['claim_events'], maxMeas: 1});
    if (B.dims.length < 2) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat(['A heatmap shades a measure by two dimensions, rows and columns: say “heatmap of paid by payer and specialty”.']));
    const dims = B.dims.slice(0, 2);
    const ex = B.dims.length > 2 ? [`A heatmap has two dimensions, so ${list(B.dims.slice(2).map(d => name(ctx, d)))} was left out.`] : [];
    const bad = reach(ctx, dims, B.meas); if (bad) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([bad]));
    return build(ask, ctx, B, {title: tileTitle(ctx, dims, B.meas, ' (heatmap)'), rows: dims, vals: B.meas, viz: 'heat', why: 'A heatmap shades each cell of two dimensions by the measure; a cell with no eligible result stays hollow, never a zero.'},
      [`Read the ask as a Heatmap: ${name(ctx, dims[0])} down the side, ${name(ctx, dims[1])} across, shaded by ${name(ctx, B.meas[0])}.`].concat(ex));
  }
  function kpi(ask, ctx, F) {
    const B = base(ask, ctx, F, {label: 'KPI cards', defaultMeas: ['pmpm', 'paid', 'claim_events', 'mm_any'], maxMeas: 4});
    const time = B.dims.filter(d => d === 'month' || d === 'year'), other = B.dims.filter(d => !time.includes(d));
    if (other.length) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([`KPI cards take no dimension, or only a time dimension for the sparkline, so ${list(other.map(d => name(ctx, d)))} can’t go on them. Say “crosstab” or “bars” to split by it.`]));
    const bad = reach(ctx, time, B.meas); if (bad) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([bad]));
    // with a month the cards carry a sparkline and the change on the last complete month; a measure that can't be cut by month falls back to none
    for (const rows of time.length ? [time.slice(0, 1)] : [['month'], []]) {
      if (rows.length && !B.meas.every(m => ctx.dimOK(rows[0], m))) continue;
      const tile = {title: (B.meas.length > 1 ? 'Scorecard: ' : 'Headline: ') + tileTitle(ctx, [], B.meas, ''), rows, vals: B.meas, viz: 'kpi', why: 'KPI cards show each measure as one big number' + (rows.length ? ', with its month-by-month line and the change on the last complete month.' : '.')};
      if (!ctx.check(tile)) return finish(ask, ctx, B, tile, [`Read the ask as KPI cards: ${list(B.meas.map(m => name(ctx, m)))}${rows.length ? ', by month for the sparkline' : ''}.`]);
    }
    return build(ask, ctx, B, {title: tileTitle(ctx, [], B.meas, ' (KPI)'), rows: [], vals: B.meas, viz: 'kpi', why: ''});
  }
  function spread(kind) {
    return function (ask, ctx, F) {
      const label = kind === 'hist' ? 'A histogram' : 'A box plot';
      const B = base(ask, ctx, F, {label, defaultMeas: ['paid'], maxMeas: 1});
      const dims = B.dims.slice(0, 1), ex = B.dims.length > 1 ? [`${label} takes one dimension (one box or one histogram per value), so ${list(B.dims.slice(1).map(d => name(ctx, d)))} was left out.`] : [];
      const bad = reach(ctx, dims, B.meas); if (bad) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([bad]));
      const what = kind === 'hist' ? 'Histogram' : 'Box and strip';
      return build(ask, ctx, B, {title: tileTitle(ctx, dims, B.meas, kind === 'hist' ? ' (histogram)' : ' (spread)'), rows: dims, vals: B.meas, viz: kind === 'hist' ? 'hist' : 'box',
        why: kind === 'hist' ? 'A histogram counts the claim chains in each band of the measure: it needs row-level values, so a ratio is refused.' : 'A box and strip shows the spread of the claim chains’ values (median, quartiles, outliers): it needs row-level values, so a ratio is refused.'},
        [`Read the ask as a ${what}: how ${name(ctx, B.meas[0])} is spread over claim chains${dims.length ? `, one per ${name(ctx, dims[0])}` : ''}.`].concat(ex));
    };
  }
  function map(ask, ctx, F, q) {
    const geo = F.dims.filter(d => d === 'zip3'), other = F.dims.filter(d => d !== 'zip3');
    const B = base(ask, ctx, F, {label: 'A map', defaultMeas: ['claim_events'], maxMeas: 1});
    if (other.length) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([`A map shades one measure by a geographic dimension, and ZIP3 is the only one here, so ${list(other.map(d => name(ctx, d)))} can’t go on it. Say “crosstab” to cross ZIP3 with it.`]));
    const bad = reach(ctx, ['zip3'], B.meas); if (bad) return refusal(`nothing yet for “${ask.trim()}”`, B.notes.concat([bad]));
    const ex = [`Read the ask as a Map of ZIP3 areas, shaded by ${name(ctx, B.meas[0])}.${geo.length ? '' : ' ZIP3 is the only geography in the dictionary.'}`,
      'ZIP3 is restricted: an area with fewer than 11 members is suppressed (hatched, never zero), and the map hides more areas, smallest first, until no total gives one back. No area can be drilled.'];
    return build(ask, ctx, B, {title: tileTitle(ctx, ['zip3'], B.meas, ' (map)'), rows: ['zip3'], vals: B.meas, viz: 'map', why: 'A map shades each ZIP3 area by the measure, with areas under 11 members suppressed.'}, ex);
  }

  // ---------------------------------------------------------------- hybrids
  function hybrid(ask, ctx) {
    const H = ctx.hybrid, q = norm(ask);
    if (!H || has(q, NOT_HYBRID)) return null;
    const named = (H.forms || []).find(f => q.includes(norm(f.title)));
    if (!named && !has(q, HYBRID_CUE)) return null;
    if (!named && !(H.score(ask) >= 5)) return null;   // a cue word alone isn't enough: HPlan must score a form confidently
    const p = H.plan(ask);
    if (!p || !p.form || !p.steps) return null;
    const form = (H.forms || []).find(f => f.id === p.form), title = form ? form.title : p.form;
    return {title, tiles: [], preface: [`“${ask.trim()}” names a hybrid form, ${title}. Studio draws those on the Hybrids tab, so this opens it and builds the view there, piece by piece.`],
      hybrid: {ask, form: p.form, recipe: p.recipe, steps: p.steps, why: p.why}};
  }

  // ---------------------------------------------------------------- the router
  function routePlan(ask, ctx) {
    ask = String(ask || '');
    const q = norm(ask);
    if (!q.trim()) return null;
    const h = hybrid(ask, ctx); if (h) return h;
    if (hooks.flows) { const f = hooks.flows(ask, ctx); if (f) return f; }
    let run = null;
    if (has(q, TRIG.crosstab)) run = crosstab;
    else if (has(q, TRIG.kpi)) run = kpi;
    else if (has(q, TRIG.heat)) run = heat;
    else if (has(q, TRIG.hist)) run = spread('hist');
    else if (has(q, TRIG.box)) run = spread('box');
    else if (has(q, TRIG.map)) run = map;
    else {
      // "claims by zip": ZIP3 alone, with no other dimension, is a map
      const F0 = fieldsOf(ask, ctx);
      if (F0.dims.length === 1 && F0.dims[0] === 'zip3' && clean(F0)) run = map;
    }
    if (!run) return null;
    const F = fieldsOf(ask, ctx);
    if (!clean(F)) return null;
    // "where" and "map" alone are common words: they route only with a geographic field or a measure to shade
    if (run === map && !F.dims.includes('zip3') && !(has(q, /\bmaps?\b/) || (has(q, /\bwhere\b/) && F.meas.length && !F.dims.length))) return null;
    return run(ask, ctx, F, q);
  }

  // ---------------------------------------------------------------- the page adapter
  // Built from Studio's globals, which a later classic script can read. agentPlan calls route(ask) as its first line.
  function pageCtx() {
    const check = tile => {
      const keep = {rows: state.rows.slice(), vals: state.vals.slice(), filters: state.filters.slice(), keyset: state.keyset.slice(), viz: state.viz};
      try {
        state.rows = []; state.vals = []; state.filters = []; state.keyset = [];
        for (const st of agentSteps({title: '', tiles: [tile]})) {
          if (st.op === 'add_field' || st.op === 'set_filter') { const r = FB[st.id].role, shelf = r === 'measure' ? 'vals' : r === 'filter' ? 'filters' : 'rows'; if (!state[shelf].includes(st.id)) state[shelf].push(st.id); }
          else if (st.op === 'set_keyset') state.keyset.push(st.cond);
        }
        state.viz = tile.viz;
        const o = vizOptions(runQuery()).find(x => x[0] === tile.viz);
        return !o ? 'this build has no such view' : o[2] ? null : (o[3] || 'refused');
      } finally { Object.assign(state, keep); }
    };
    const H = root.HYBTAB && root.HYBRIDS && root.HPlan ? {
      forms: root.HYBRIDS.map(h => ({id: h.id, title: h.title})),
      score: ask => { const r = root.HPlan.scoreForms(ask, root.HYBRIDS); return r[0] ? r[0].score : 0; },
      plan: ask => root.HYBTAB.plan(ask),
    } : null;
    return {words: agentWords, FB, dimOK, whyNot, check, years: (W, notes) => agYears(W, notes), hybrid: H};
  }
  function route(ask) {
    try { return routePlan(ask, pageCtx()); }
    catch (e) { console.error('PLANROUTES', e); return null; }
  }

  // agentSteps names the views it knew when it was written; this names the new ones, so a step never reads "Show it as undefined"
  const SAY = {crosstab: 'a crosstab', kpi: 'KPI cards', heat: 'a heatmap', box: 'a box and strip', hist: 'a histogram', map: 'a map of ZIP3 areas (small cells suppressed)'};
  if (typeof agentSteps === 'function') {
    const base0 = agentSteps;
    agentSteps = plan => base0(plan).map(st => st.op === 'set_viz' && SAY[st.viz] ? Object.assign({}, st, {say: `Show it as ${SAY[st.viz]}.`}) : st);
  }

  const API = {routePlan, route, hooks, TRIG, HYBRID_CUE, ROUTE_WORDS};
  root.PLANROUTES = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
