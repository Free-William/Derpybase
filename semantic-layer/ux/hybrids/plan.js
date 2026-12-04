// HPlan: turn a typed ask into a hybrid form, a recipe and the piece steps that build it.
// Deterministic and in the page: no network, no language model. A word it can't place is left alone, never guessed.
//
// HPlan.plan(ask, hybrids, K, ctx?) -> {form, recipe, steps, why}
//   ctx = {form, recipe}: the workbench's current view, so "same but linked by diagnosis" keeps the form.
//   steps = [{op:'form'|'slot'|'note', path, value, say, fix?}]. A slot step with fix:{path, value} sets both pieces
//   at once, because fits() refused the change on its own and offered that fix.
// The seam for a real model later: replace HPlan.plan with an async function that returns the same shape.
// HPlan.explain(h, recipe, K) -> the steps that rebuild a recipe piece by piece ("Show me how").
// HPlan.phrase(value, path, K) -> the plain words for a piece's value ("shared patients", "payer rings").
(function (root) {
  // ---------------------------------------------------------------- words
  // phrases that mean one concept, longest first when matched. Concepts that are recipe keys or measures start with @.
  const CONCEPTS = {
    '@chapter': ['diagnosis chapters', 'diagnosis chapter', 'chapters', 'chapter', 'body systems', 'body system'],
    '@dx': ['diagnosis codes', 'diagnosis code', 'icd codes', 'icd code', 'icd 10', 'icd', 'diagnoses', 'diagnosis', 'codes', 'code', 'dx', 'conditions', 'condition'],
    '@member': ['patients', 'patient', 'members', 'member', 'people', 'persons', 'person'],
    '@provider': ['providers', 'provider', 'doctors', 'doctor', 'clinicians', 'clinician', 'physicians', 'physician', 'docs'],
    '@payer': ['health plans', 'health plan', 'payers', 'payer', 'insurers', 'insurer', 'insurance', 'plans'],
    '@specialty': ['specialties', 'specialty', 'specialities', 'speciality'],
    '@practice': ['practices', 'practice', 'clinics', 'clinic'],
    '@month': ['over time', 'monthly', 'months', 'month', 'timeline', 'time'],
    '@kind': ['bill kinds', 'bill kind', 'kinds of care', 'type of care', 'settings of care'],
    '@paid': ['paid amount', 'paid', 'pays', 'pay', 'spending', 'spend', 'spent', 'costs', 'cost', 'dollars', 'dollar', 'money'],
    '@avg': ['paid per claim', 'cost per claim', 'per claim', 'average', 'avg'],
    '@claims': ['claims', 'claim', 'visits', 'visit', 'volume'],
    '@links': ['how many others', 'how many other', 'number of links', 'how connected', 'most linked', 'connections', 'degree', 'links'],
    '@held': ['held chains', 'held claims', 'held'],
    '@er': ['emergency room', 'emergency', 'er', 'ed'],
  };
  const KEY_OF = {'@provider': 'provider', '@practice': 'practice', '@specialty': 'specialty', '@dx': 'dx', '@chapter': 'chapter', '@payer': 'payer', '@member': 'member', '@month': 'month', '@kind': 'kind'};
  const MEAS_OF = {'@paid': 'paid', '@member': 'patients', '@claims': 'claims', '@avg': 'avg', '@links': 'links', '@held': 'held'};
  // a mark or chart option and the words that ask for it
  const MARKS = {ring: ['ring', 'rings', 'donut', 'donuts', 'pie', 'pies', 'payer rings'], dot: ['dot', 'dots', 'circle', 'circles', 'point', 'points', 'bubble', 'bubbles', 'plain dots'],
    spark: ['spark', 'sparks', 'sparkline', 'sparklines'], bars: ['bar', 'bars'], card: ['card', 'cards'], unit: ['unit', 'units', 'a dot per patient'], lane: ['lane', 'lanes']};
  const NUM = {one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10};
  const STOP = new Set(('a an the and or of to in on for with by me my i it its their them they this that these those show draw plot make give let ' +
    'want see view chart how what who which each every all as at is are be was were from into over per one same but please can you would like then ' +
    'also just do does so get put use using up down next than more most less any some there here whose when where while let us we our have has had ' +
    'not no only much many other others').split(' '));
  const ALL_PHRASES = Object.entries(CONCEPTS).flatMap(([c, ps]) => ps.map(p => [p, c])).sort((a, b) => b[0].split(' ').length - a[0].split(' ').length || b[0].length - a[0].length);
  const stem = w => w.length > 4 && w.endsWith('ies') ? w.slice(0, -3) + 'y' : w.length > 4 && /(ss|sh|ch|x)es$/.test(w) ? w.slice(0, -2) : w.length > 3 && w.endsWith('s') && !w.endsWith('ss') ? w.slice(0, -1) : w;
  const norm = s => ' ' + String(s || '').toLowerCase().replace(/[’']/g, '').replace(/\$/g, ' dollars ').replace(/[^a-z0-9]+/g, ' ').trim() + ' ';

  // tokens: [{t, s}] where t is a concept (@member) or a stemmed word, and s is what the person wrote
  function tokens(text) {
    const words = norm(text).trim().split(' ').filter(Boolean), out = [];
    for (let i = 0; i < words.length;) {
      let hit = null;
      for (const [p, c] of ALL_PHRASES) { const pw = p.split(' '); if (pw.every((w, j) => words[i + j] === w)) { hit = [pw.length, c]; break; } }
      if (hit) { out.push({t: hit[1], s: words.slice(i, i + hit[0]).join(' '), i: out.length}); i += hit[0]; }
      else { out.push({t: words[i] in NUM ? String(NUM[words[i]]) : stem(words[i]), s: words[i], i: out.length}); i++; }
    }
    return out;
  }
  const bag = text => new Set(tokens(text).map(x => x.t).filter(t => !STOP.has(t) && t.length > 1));

  // ---------------------------------------------------------------- the plain words for a piece's value
  function phrase(v, path, K) {
    const last = String(path || '').split('.').pop();
    const KE = K && K.KEYS && K.KEYS[v], ME = K && K.MEAS && K.MEAS[v];
    if (last === 'ticks') return v === 'none' ? 'no claim ticks' : v === 'claims' ? 'claim ticks' : String(v);
    if (last === 'mark') return ({ring: 'payer rings', dot: 'dots', spark: 'sparklines', bars: 'bars', card: 'cards', unit: 'a dot per patient', lane: 'lanes'})[v] || String(v).replace(/[-_]/g, ' ');
    if (last === 'one' && KE) return KE.one;
    if (last === 'via' && KE) return 'shared ' + KE.many;
    if ((last === 'stack' || (last === 'by' && path !== 'nodes.by')) && KE) return KE.one;   // "by month", "stacked by payer"
    if (KE) return KE.many;
    if (ME) return ME.label.toLowerCase();
    if (v === 'team') return 'care team size';
    if (last === 'from' && /^window/.test(path) && typeof v === 'number' && K && K.months) return K.mLab(Math.max(0, Math.min(K.NM - 1, v)));
    if (last === 'to' && /^window/.test(path) && typeof v === 'number' && K && K.months) return K.mLab(Math.max(0, Math.min(K.NM - 1, v)));
    if (last === 'days' && typeof v === 'number') return v + ' days';
    if (last === 'after') return ({er: 'an ER visit', inpatient: 'a hospital stay', nursing: 'a nursing facility stay', ed: 'an ER visit'})[v] || String(v);
    if (last === 'upto' && typeof v === 'number') return v === 0 ? 'nobody' : v === 1 ? 'the top one' : `the top ${v}`;
    if (last === 'merge') return v === 'on' ? 'merged' : v === 'off' ? 'kept apart' : String(v);
    if (v === 'none') return 'nothing';
    if (v === 'forces') return 'the pull of the links';
    if (v === null) return 'nothing';
    return String(v).replace(/[-_]/g, ' ');
  }
  const slotLabel = s => s.label || s.path;

  // ---------------------------------------------------------------- choosing the form
  function docOf(h) {
    const P = bag(h.prompt), W = bag((h.words || []).join(' ')), T = bag(h.title), F = bag(h.finding), all = new Set([...P, ...W, ...T, ...F]);
    const phrases = (h.words || []).map(w => norm(w)).filter(w => w.trim().includes(' '));
    return {P, W, T, F, all, phrases};
  }
  function scoreForms(ask, hybrids) {
    const A = bag(ask), na = norm(ask), docs = hybrids.map(docOf), N = hybrids.length;
    const df = t => docs.filter(d => d.all.has(t)).length;
    return hybrids.map((h, k) => {
      const d = docs[k]; let score = 0; const hits = [];
      for (const t of A) {
        if (!d.all.has(t)) continue;
        const idf = Math.log(1 + N / df(t)), w = idf * ((d.P.has(t) ? 1.6 : 0) + (d.W.has(t) ? 1.4 : 0) + (d.T.has(t) ? .8 : 0) + (d.F.has(t) ? .4 : 0));
        score += w; hits.push([t, w]);
      }
      for (const p of d.phrases) if (na.includes(p)) { score += 2.5; hits.push([p.trim(), 2.5]); }
      return {h, score, hits: hits.sort((a, b) => b[1] - a[1])};
    }).sort((a, b) => b.score - a.score || hybrids.indexOf(a.h) - hybrids.indexOf(b.h));
  }
  const surfaceOf = (ask, t) => { const x = tokens(ask).find(z => z.t === t); return x ? x.s : t; };

  // ---------------------------------------------------------------- reading piece values from the ask
  const LINKW = new Set(['linked', 'link', 'connected', 'connect', 'joined', 'join', 'via', 'through', 'sharing', 'share', 'shared', 'tied', 'tie', 'common', 'follow', 'following']);
  const SKIP = new Set(['by', 'with', 'the', 'a', 'same', 'common', 'in', 'on', 'their', 'any', 'they']);
  const NODEV = new Set(['show', 'draw', 'plot', 'map', 'chart', 'lay', 'give', 'put', 'see', 'compare', 'rank', 'cluster', 'node', 'nodes', 'use', 'make', 'want', 'try', 'into', 'about']);
  const NODESKIP = new Set(['the', 'each', 'every', 'all', 'my', 'our', 'me', 'them', 'just', 'out', 'only', 'a', 'it', 'by', 'of', 'as', 'with', 'one', 'dot', 'per']);
  function cues(ask) {
    const T = tokens(ask), used = new Set(), c = {};
    const isKey = t => t in KEY_OF, isMeas = t => t in MEAS_OF;
    // links: a key after a linking word ("linked by diagnosis", "that share patients"), or "<key> in common"
    for (let i = 0; i < T.length; i++) {
      if (LINKW.has(T[i].t) || T[i].t === 'link' || T[i].t === 'connected') {
        let j = i + 1; while (j < T.length && j <= i + 3 && SKIP.has(T[j].t)) j++;
        if (T[j] && isKey(T[j].t)) { c.via = c.via || {v: KEY_OF[T[j].t], s: T.slice(i, j + 1).map(x => x.s).join(' ')}; used.add(j); }
      }
      if (isKey(T[i].t) && T[i + 1] && T[i + 1].t === 'in' && T[i + 2] && T[i + 2].t === 'common') { c.via = c.via || {v: KEY_OF[T[i].t], s: T[i].s + ' in common'}; used.add(i); }
    }
    // at least n: "at least 3", "3 or more", "more than 2", "minimum 2"
    const na = norm(ask).replace(/\b(one|two|three|four|five|six|seven|eight|nine|ten)\b/g, w => NUM[w]);
    let m = na.match(/ (?:at least|minimum of|minimum|min) (\d+) /) || na.match(/ (\d+) or more /);
    if (m) c.min = {v: +m[1], s: m[0].trim()};
    else if ((m = na.match(/ more than (\d+) /))) c.min = {v: +m[1] + 1, s: m[0].trim()};
    // size: "sized by X", "size by X"
    for (let i = 0; i < T.length; i++) if (/^size/.test(T[i].t)) { let j = i + 1; while (T[j] && (T[j].t === 'by' || T[j].t === 'the' || T[j].t === 'to')) j++; if (T[j] && isMeas(T[j].t)) { c.size = {v: MEAS_OF[T[j].t], s: T.slice(i, j + 1).map(x => x.s).join(' ')}; used.add(j); } }
    // axes: "X across", "across X", "x axis X", "X on the x axis", and up / vertical / y the same way
    const measAt = j => T[j] && !used.has(j) && (isMeas(T[j].t) || isKey(T[j].t)) ? T[j] : null;
    const axisWords = {x: ['across', 'horizontal', 'horizontally', 'x', 'sideway'], y: ['up', 'vertical', 'vertically', 'y', 'height', 'tall']};
    for (const ax of ['x', 'y']) for (let i = 0; i < T.length && !c[ax]; i++) {
      if (!axisWords[ax].includes(T[i].t)) continue;
      // "paid across" reads first, then "across paid" ("x axis paid")
      let k = i - 1; while (T[k] && ['on', 'the', 'go', 'goe', 'run', 'put'].includes(T[k].t)) k--;
      let hit = measAt(k);
      if (!hit) { let j = i + 1; while (T[j] && ['axi', 'axis', 'is', 'by', 'the', 'show', 'as', 'of', 'for', 'on', 'goe', 'go'].includes(T[j].t)) j++; hit = measAt(j); }
      if (hit) { c[ax] = {v: hit.t, s: hit.s + ' ' + (ax === 'x' ? 'across' : 'up')}; used.add(hit.i); }
    }
    // "A against B", "A versus B": A across, B up (the reading the scatter's own prompt uses)
    for (let i = 0; i < T.length; i++) if (['against', 'versu', 'versus', 'vs'].includes(T[i].t)) {
      let a = null, b = null;
      for (let k = i - 1; k >= Math.max(0, i - 10) && !a; k--) if (!used.has(k) && isMeas(T[k].t)) a = T[k];
      for (let k = i + 1; k <= Math.min(T.length - 1, i + 8) && !b; k++) if (!used.has(k) && isMeas(T[k].t)) b = T[k];
      if (a && b) { if (!c.x) { c.x = {v: a.t, s: a.s + ' against ' + b.s}; used.add(a.i); } if (!c.y) { c.y = {v: b.t, s: a.s + ' against ' + b.s}; used.add(b.i); } }
    }
    // "by <key>" for a companion chart or a grouping ("paid by specialty"), unless it belongs to links or size
    for (let i = 0; i < T.length; i++) if (T[i].t === 'by' && T[i + 1] && isKey(T[i + 1].t) && !used.has(i + 1) && !(T[i - 1] && (LINKW.has(T[i - 1].t) || /^size|^sort|^colou?r/.test(T[i - 1].t)))) { c.by = c.by || {v: KEY_OF[T[i + 1].t], s: 'by ' + T[i + 1].s}; used.add(i + 1); }
    // nodes: a key right after a verb ("plot practices", "give each provider"), or before a linking word or "as nodes"
    const nodeKeys = [];
    for (let i = 0; i < T.length; i++) {
      if (!isKey(T[i].t) || used.has(i)) continue;
      let k = i - 1; while (T[k] && NODESKIP.has(T[k].t)) k--;
      const after = T[i + 1] && (LINKW.has(T[i + 1].t) || T[i + 1].t === 'as' && T[i + 2] && /^node/.test(T[i + 2].t) || T[i + 1].t === 'who' || T[i + 1].t === 'that');
      const before = (T[k] && NODEV.has(T[k].t)) || (T[i - 1] && /^node/.test(T[i - 1].t)) || (T[i - 2] && /^node/.test(T[i - 2].t) && ['are', 'is', 'be'].includes(T[i - 1].t)) || k < 0;
      const strong = (T[i + 1] && T[i + 1].t === 'as' && T[i + 2] && /^node/.test(T[i + 2].t)) || (T[i - 1] && /^node/.test(T[i - 1].t)) || (T[i - 2] && /^node/.test(T[i - 2].t));
      if (before || after) nodeKeys.push({v: KEY_OF[T[i].t], s: T[i].s, strong, i});
    }
    c.nodeKeys = nodeKeys;
    c.keysSeen = new Set(T.filter(x => isKey(x.t)).map(x => KEY_OF[x.t]));
    c.loose = T.filter(x => isKey(x.t) && !used.has(x.i)).map(x => ({v: KEY_OF[x.t], s: x.s}));
    // marks and other named options come after "as", "with", "using" ("drawn as dots", "with sparklines")
    c.named = [];
    for (let i = 0; i < T.length; i++) if (['as', 'with', 'using', 'use', 'into', 'to'].includes(T[i].t)) for (let j = i + 1; j <= i + 3 && j < T.length; j++) c.named.push({w: T[j].s, t: T[j].t, s: T.slice(i, j + 1).map(x => x.s).join(' ')});
    c.tokens = T; c.norm = na;
    return c;
  }

  // the value a cue gives one slot, or null. h.slots options are the only values a piece can take.
  function valueFor(slot, c, h, recipe, K) {
    const p = slot.path, last = p.split('.').pop(), has = v => slot.options.some(o => JSON.stringify(o) === JSON.stringify(v));
    const def = K.get(recipe, p);
    if (p === 'nodes.by') {
      const strong = c.nodeKeys.find(n => n.strong && has(n.v));
      if (strong) return strong;
      if (c.keysSeen.has(def)) return c.nodeKeys.find(n => n.v === def) || null;
      const n = c.nodeKeys.find(n => has(n.v)) || (c.same ? c.loose.find(n => has(n.v)) : null);
      return n || null;
    }
    if (last === 'via') return c.via && has(c.via.v) ? c.via : null;
    if (last === 'min') return c.min && has(c.min.v) ? c.min : null;
    if (p === 'size' || last === 'size') return c.size && has(c.size.v) ? c.size : null;
    if (p === 'place.x' || p === 'place.y') {
      const q = c[p.slice(-1)]; if (!q) return null;
      for (const v of [MEAS_OF[q.v], KEY_OF[q.v]]) if (v && has(v)) return {v, s: q.s};
      return null;
    }
    if (last === 'by' && p !== 'nodes.by' && !slot.options.every(o => K.MEAS[o])) return c.by && has(c.by.v) ? c.by : null;
    if (last === 'mark') {
      for (const n of c.named) for (const [opt, ws] of Object.entries(MARKS)) if (has(opt) && (ws.includes(n.w) || ws.includes(n.t))) return {v: opt, s: n.s};
      return null;
    }
    if (last === 'of') { // a companion chart's measure: "bars of claims", "chart of patients"
      for (let i = 0; i < c.tokens.length; i++) if (c.tokens[i].t === 'of' && c.tokens[i + 1] && MEAS_OF[c.tokens[i + 1].t] && has(MEAS_OF[c.tokens[i + 1].t])) return {v: MEAS_OF[c.tokens[i + 1].t], s: 'of ' + c.tokens[i + 1].s};
      return null;
    }
    if (last === 'stack') { // "stacked by bill kind"
      for (let i = 0; i < c.tokens.length; i++) if (/^stack/.test(c.tokens[i].t) && c.tokens[i + 1] && c.tokens[i + 1].t === 'by' && c.tokens[i + 2]) {
        const t = c.tokens[i + 2], v = KEY_OF[t.t] || (t.t === 'nothing' ? 'none' : null); if (v && has(v)) return {v, s: 'stacked by ' + t.s}; }
      return null;
    }
    if (last === 'days') { const m = c.norm.match(/ (\d+) days? /); return m && has(+m[1]) ? {v: +m[1], s: m[0].trim()} : null; }
    if (last === 'after') { // the event a window starts from
      const ws = c.norm, pick = ws.match(/ (er|ed|emergency) /) ? 'er' : ws.match(/ (inpatient|hospital stay|hospital stays|admission|admissions|hospitalization) /) ? 'inpatient' : ws.match(/ (nursing|snf|skilled nursing) /) ? 'nursing' : null;
      return pick && has(pick) ? {v: pick, s: (ws.match(/ (er|ed|emergency|inpatient|hospital stays?|admissions?|hospitalization|nursing|snf|skilled nursing) /) || [])[1]} : null;
    }
    if (last === 'upto') { const m = c.norm.match(/ (?:top|first|biggest|largest) (\d+) /) || c.norm.match(/ (?:take out|remove|knock out|drop) (\d+) /); return m && has(+m[1]) ? {v: +m[1], s: m[0].trim()} : null; }
    if (p === 'window.from' || p === 'window.to') { // "from Jul 2024", "since January 2025"
      const MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
      const re = p === 'window.from' ? / (?:from|since|starting|after|start in|starting in) ([a-z]{3})[a-z]* (\d{4}) / : / (?:to|until|through|thru|before) ([a-z]{3})[a-z]* (\d{4}) /;
      const m = c.norm.match(re); if (!m || MON.indexOf(m[1]) < 0) return null;
      const v = K.months.indexOf(m[2] + '-' + String(MON.indexOf(m[1]) + 1).padStart(2, '0'));
      return v >= 0 && has(v) ? {v, s: m[0].trim()} : null;
    }
    if (last === 'by' && slot.options.every(o => K.MEAS[o])) { // "remove the most linked first": the first measure after a removing word
      const T = c.tokens, i = T.findIndex(x => ['remove', 'take', 'knock', 'drop', 'pull', 'removing', 'taking'].includes(x.t));
      if (i < 0) return null;
      for (let j = i + 1; j < T.length; j++) if (MEAS_OF[T[j].t] && has(MEAS_OF[T[j].t]) && T[j].t !== '@member') return {v: MEAS_OF[T[j].t], s: T.slice(i, j + 1).map(x => x.s).join(' ')};
      return null;
    }
    // anything else: an option named right after "as", "with" or "using" ("as a waterfall", "using lanes")
    for (const n of c.named) for (const o of slot.options) {
      if (o == null || JSON.stringify(o) === JSON.stringify(def)) continue;
      const ow = norm(phrase(o, p, K)).trim(), os = norm(String(o)).trim();
      if (n.w === os || stem(n.w) === stem(os) || n.w === ow || stem(n.w) === stem(ow)) return {v: o, s: n.s};
    }
    return null;
  }

  // ---------------------------------------------------------------- sentences for the narration
  const quote = s => '“' + s + '”';
  function sayFor(slot, v, cue, K, isDefault) {
    const p = slot.path, ph = phrase(v, p, K), because = cue ? (p === 'nodes.by' ? `, because you asked about ${cue.s}` : `, because you said ${quote(cue.s)}`) : '';
    if (p === 'nodes.by') return `Nodes are ${ph}${because || ', as this view starts'}.`;
    if (p.endsWith('.via')) return `Links are ${ph}${because || ', as this view starts'}.`;
    if (p.endsWith('.min')) return `A link needs at least ${ph} in common${because || ', as this view starts'}.`;
    if (p === 'place.x') return `Across goes ${ph}${because || ', as this view starts'}.`;
    if (p === 'place.y') return `Up goes ${ph}${because || ', as this view starts'}.`;
    if (p.endsWith('mark')) return `Each node is drawn as ${ph}${because || ', as this view starts'}.`;
    if (p === 'size') return `Size shows ${ph}${because || ', as this view starts'}.`;
    return `${slotLabel(slot)} is ${ph}${because || (isDefault ? ', as this view starts' : '')}.`;
  }

  // ---------------------------------------------------------------- plan
  const SAME = /^\s*(same|now|instead|and|but|make it|change|switch|also|then|this time|ok|okay)\b|\b(same view|same but|same thing|same as before|instead)\b/i;
  function plan(ask, hybrids, K, ctx) {
    ask = String(ask || '').trim();
    const steps = [], list = hybrids.filter(Boolean);
    if (!ask) return {form: null, recipe: null, steps: [{op: 'note', say: 'Type what you want to see, such as “providers linked by shared patients, paid against links”.'}], why: 'Nothing was asked.'};
    const ranked = scoreForms(ask, list), same = !!(ctx && ctx.form && SAME.test(ask));
    let h, why;
    if (same) { h = list.find(x => x.id === ctx.form) || ranked[0].h; why = `You said ${quote(ask.split(/\s+/).slice(0, 2).join(' '))}, so this keeps ${h.title} and changes only the pieces you named.`; }
    else {
      const top = ranked[0];
      if (!top || top.score < 1) return {form: ctx && ctx.form || null, recipe: ctx && ctx.recipe || null, why: 'None of those words match a form here.',
        steps: [{op: 'note', say: `None of those words match one of the ${list.length} forms, so nothing changed. Try naming what the nodes are and how they link, such as “doctors linked by shared patients”.`}]};
      h = top.h;
      const words = [...new Set(top.hits.slice(0, 3).map(([t]) => t.startsWith('@') ? surfaceOf(ask, t) : (tokens(ask).find(z => z.t === t) || {s: t}).s))];
      why = `${h.title} matches your words best: ${words.map(quote).join(', ')}.`;
    }
    steps.push({op: 'form', value: h.id, say: same ? `Keep ${h.title}.` : `This is ${h.title}, because you said ${listWords(top3(ranked[0], ask))}.`});
    let recipe = JSON.parse(JSON.stringify(same && ctx.recipe ? ctx.recipe : h.recipe));
    if (!h.slots || !h.slots.length) {
      steps.push({op: 'note', say: `Pieces for ${h.title} are coming, so this is its view as drawn in the gallery.`});
      return {form: h.id, recipe, steps, why};
    }
    const c = cues(ask); c.same = same;
    for (const slot of h.slots) {
      const cur = K.get(recipe, slot.path), cue = valueFor(slot, c, h, recipe, K);
      const v = cue ? cue.v : cur;
      if (JSON.stringify(v) === JSON.stringify(cur)) {
        if (!same) steps.push({op: 'slot', path: slot.path, value: cur, say: sayFor(slot, cur, cue, K, true)});
        continue;
      }
      const r2 = K.set(recipe, slot.path, v), f = h.fits ? h.fits(r2, K) : null;
      if (!f) { steps.push({op: 'slot', path: slot.path, value: v, say: sayFor(slot, v, cue, K)}); recipe = r2; continue; }
      const fix = f.fix, r3 = fix ? K.set(r2, fix.path, fix.value) : null, fs = fix ? labelOf(h, fix.path) : '';
      if (fix && !(h.fits(r3, K))) {
        if (fix.path === slot.path) {
          steps.push({op: 'note', say: `${slotLabel(slot)} ${phrase(v, slot.path, K)} won’t fit: ${f.why} So it is ${phrase(fix.value, fix.path, K)} instead.`});
          steps.push({op: 'slot', path: slot.path, value: fix.value, say: `${slotLabel(slot)} is ${phrase(fix.value, fix.path, K)}, the fix the board offers.`});
          recipe = r3;
        } else {
          steps.push({op: 'note', say: `${slotLabel(slot)} ${phrase(v, slot.path, K)} won’t fit on its own: ${f.why}`});
          steps.push({op: 'slot', path: slot.path, value: v, fix: {path: fix.path, value: fix.value}, say: `${sayFor(slot, v, cue, K).replace(/\.$/, '')}, and ${fs} becomes ${phrase(fix.value, fix.path, K)} so it fits.`});
          recipe = r3;
        }
      } else steps.push({op: 'note', say: `${slotLabel(slot)} ${phrase(v, slot.path, K)} won’t fit: ${f.why} I left it as ${phrase(cur, slot.path, K)}.`});
    }
    if (same && steps.length === 1) steps.push({op: 'note', say: 'I found no piece to change in that, so the view stays as it was.'});
    return {form: h.id, recipe, steps, why};
  }
  const labelOf = (h, path) => { const s = (h.slots || []).find(x => x.path === path); return s ? s.label : path; };
  function top3(r, ask) { return [...new Set(r.hits.slice(0, 3).map(([t]) => t.startsWith('@') ? surfaceOf(ask, t) : (tokens(ask).find(z => z.t === t) || {s: t}).s))]; }
  function listWords(ws) { const q = ws.map(quote); return q.length < 2 ? q.join('') : q.slice(0, -1).join(', ') + ' and ' + q[q.length - 1]; }

  // ---------------------------------------------------------------- show me how
  function explain(h, recipe, K) {
    recipe = recipe || h.recipe;
    const steps = [{op: 'form', value: h.id, say: `Start from ${h.title}.`}];
    if (!h.slots || !h.slots.length) { steps.push({op: 'note', say: `Pieces for ${h.title} are coming, so this is its view as drawn in the gallery.`}); return steps; }
    for (const slot of h.slots) {
      const v = K.get(recipe, slot.path), d = K.get(h.recipe, slot.path), changed = JSON.stringify(v) !== JSON.stringify(d);
      steps.push({op: 'slot', path: slot.path, value: v, say: sayFor(slot, v, null, K, !changed).replace(', as this view starts', changed ? ', changed from how the view starts' : ', as this view starts')});
    }
    return steps;
  }

  root.HPlan = {plan, explain, phrase, tokens, cues, scoreForms};
})(typeof window !== 'undefined' ? window : globalThis);
