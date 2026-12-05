// HPlan: turn a typed ask into a hybrid form, a recipe and the piece steps that build it.
// Deterministic and in the page: no network, no language model. A word it can't place is left alone, never guessed.
//
// HPlan.plan(ask, hybrids, K, ctx?) -> {form, recipe, steps, why}
//   ctx = {form, recipe}: the workbench's current view, so "same but linked by diagnosis" keeps the form.
//   steps = [{op:'form'|'slot'|'slots'|'note', path, value, items, say, fix?}]. A 'slots' step sets several pieces at once (the ones that keep their defaults).
//   A slot step's fix is {path, value} or {set: [{path, value}, ...]}, applied with it, because fits() refused the change on its own.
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
    '@team': ['care team size', 'care team', 'team size', 'team'],
  };
  const KEY_OF = {'@provider': 'provider', '@practice': 'practice', '@specialty': 'specialty', '@dx': 'dx', '@chapter': 'chapter', '@payer': 'payer', '@member': 'member', '@month': 'month', '@kind': 'kind'};
  const MEAS_OF = {'@paid': 'paid', '@member': 'patients', '@claims': 'claims', '@avg': 'avg', '@links': 'links', '@held': 'held', '@team': 'team'};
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
  // the scene forms (data: 'pipeline'): their pieces have their own words
  const SCENE_PH = {
    'stage.upto': {intake: 'intake rows', tags: 'tags', table: 'tall rows', reports: 'report columns'},
    'tag.by': {none: 'nothing', source: 'source', origin: 'kind of file', time: 'date learned', approval: 'gate result'},
    'scale.per': {1: 'one mark per row', 100: 'one block per 100 rows', 1000: 'one block per 1000 rows'},
    'scene.as': {tower: 'a tower', bags: 'baggage tags', cards: 'index cards'},
    'layers.show': {whole: 'the whole thing', in: 'the input half', neck: 'the neck', out: 'the output half'},
    'width.by': {rows: 'rows', fields: 'fields', sources: 'sources'},
    'gate.show': {hide: 'only what passes', held: 'the held rows', both: 'held and refused rows'},
    'orient.is': {horizontal: 'left to right', vertical: 'top to bottom'},
  };
  const SCENE_ASK = {
    'stage.upto': v => 'stacked up to ' + SCENE_PH['stage.upto'][v], 'tag.by': v => v === 'none' ? 'with no colour' : 'coloured by ' + SCENE_PH['tag.by'][v],
    'scale.per': v => SCENE_PH['scale.per'][v], 'scene.as': v => 'drawn as ' + SCENE_PH['scene.as'][v], 'layers.show': v => 'showing ' + SCENE_PH['layers.show'][v] + ' of the hourglass',
    'width.by': v => 'width showing ' + v, 'gate.show': v => 'the gate showing ' + SCENE_PH['gate.show'][v], 'orient.is': v => 'running ' + SCENE_PH['orient.is'][v],
  };
  // A form may carry its own words: pl: {ph, ask, say, cue}, each keyed by slot path (paths are unique across forms).
  // They are read from the loaded entries at call time, so the planner needs no edit per form.
  const SCENE_SAY = {}, SCENE_CUES = {};
  let regN = -1;
  function reg() {
    const L = (root.HYBRIDS || []); if (L.length === regN) return; regN = L.length;
    for (const h of L) if (h.pl) {
      Object.assign(SCENE_PH, h.pl.ph || {});
      for (const [p, f] of Object.entries(h.pl.ask || {})) SCENE_ASK[p] = v => f(v, (SCENE_PH[p] || {})[v]);
      for (const [p, f] of Object.entries(h.pl.say || {})) SCENE_SAY[p] = v => f(v, (SCENE_PH[p] || {})[v]);
      Object.assign(SCENE_CUES, h.pl.cue || {});
    }
  }
  function phrase(v, path, K) {
    reg();
    if (SCENE_PH[path] && SCENE_PH[path][v] != null) return SCENE_PH[path][v];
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


  // a fix is one change, {path, value}, or several at once, {set: [{path, value}, ...], label?}: always read it as a list
  const fixList = fix => !fix ? [] : Array.isArray(fix.set) ? fix.set.filter(x => x && x.path) : fix.path ? [{path: fix.path, value: fix.value}] : [];
  const applyList = (K, r, list) => list.reduce((q, x) => K.set(q, x.path, x.value), r);

  // ---------------------------------------------------------------- choosing the form
  const MONTH_RE = '(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*';
  const DATE_RE = new RegExp(' (?:from|since|starting in|starting|after|start in|to|until|through|thru|before) ' + MONTH_RE + ' \\d{4} ', 'g');
  // words that name a form's shape: a bare "after" or "linked" must not outweigh them
  const SHAPE = new Set(['bar', 'open', 'drill', 'lane', 'handoff', 'timeline', 'scatter', 'waterfall', 'chord', 'radial', 'loom']);
  const EVENT_AFTER = / after (?:an? |the |they |their )?(?:er|ed|emergency|hospital|inpatient|discharge|admit|admission|nursing|snf|stay|visit)/;
  function docOf(h) {
    const P = bag(h.prompt), W = bag((h.words || []).join(' ')), T = bag(h.title), F = bag(h.finding), all = new Set([...P, ...W, ...T, ...F]);
    const phrases = (h.words || []).map(w => norm(w)).filter(w => w.trim().includes(' '));
    return {P, W, T, F, all, phrases};
  }
  function scoreForms(ask, hybrids) {
    // "after January 2025" is a date, not an event: it leaves the scoring
    const clean = norm(ask).replace(DATE_RE, ' '), A = bag(clean), na = clean, docs = hybrids.map(docOf), N = hybrids.length;
    const bareAfter = !EVENT_AFTER.test(na);
    const df = t => docs.filter(d => d.all.has(t)).length;
    return hybrids.map((h, k) => {
      const d = docs[k]; let score = 0; const hits = [];
      for (const t of A) {
        if (!d.all.has(t)) continue;
        let w = Math.log(1 + N / df(t)) * ((d.P.has(t) ? 1.6 : 0) + (d.W.has(t) ? 1.4 : 0) + (d.T.has(t) ? .8 : 0) + (d.F.has(t) ? .4 : 0));
        if (SHAPE.has(t)) w *= 2.2;
        if (t === 'after' && bareAfter) w *= .25;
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
  const NODEV = new Set(['show', 'draw', 'plot', 'map', 'chart', 'lay', 'give', 'put', 'see', 'compare', 'rank', 'cluster', 'node', 'nodes', 'use', 'make', 'want', 'try', 'into', 'about',
    'of', 'for', 'between', 'each', 'every', 'out', 'scatter', 'network', 'ring', 'rings', 'bar', 'bars', 'knock', 'take', 'remove', 'drop', 'pull', 'row', 'rows', 'lane', 'lanes', 'a', 'open']);
  const NODESKIP = new Set(['the', 'each', 'every', 'all', 'my', 'our', 'me', 'them', 'just', 'out', 'only', 'a', 'it', 'by', 'of', 'as', 'with', 'one', 'dot', 'per', 'one-by-one', 'at', 'time']);
  const TO_BEFORE = new Set(['to', 'next', 'by', 'into', 'between', 'for', 'pay', 'pays', 'paid', 'see', 'sees', 'saw', 'go', 'goes', 'went', 'of', 'a', 'each']);
  const FROM_BEFORE = new Set(['from', 'split', 'come', 'comes', 'start', 'starts', 'each']);
  const MONS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
  const MEMBER_OK = new Set(['by', 'most', 'biggest', 'largest', 'highest', 'many', 'with', 'fewest']);   // "the most patients", "by patients": the measure, not a node key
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
    // at least n: "at least 3", "3 or more", "more than 2", "minimum 2", "3 in common", "3 shared"
    const na = norm(ask).replace(/\b(one|two|three|four|five|six|seven|eight|nine|ten)\b/g, w => NUM[w]);
    let m = na.match(/ (?:at least|minimum of|minimum|min) (\d+) /) || na.match(/ (\d+) or more /) || na.match(/ (\d+) (?:in common|shared|sharing|common) /) || na.match(/ (?:sharing|share|shared) (\d+) /);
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
      if (!hit) { let j = i + 1; while (T[j] && ['axi', 'axis', 'is', 'the', 'show', 'as', 'on', 'goe', 'go'].includes(T[j].t)) j++; hit = measAt(j); }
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
    c.byKeys = [];
    for (let i = 0; i < T.length; i++) if (T[i].t === 'by' && T[i + 1] && isKey(T[i + 1].t) && !used.has(i + 1) && !(T[i - 1] && (LINKW.has(T[i - 1].t) || /^size|^sort|^colou?r|^stack/.test(T[i - 1].t)))) {
      const b = {v: KEY_OF[T[i + 1].t], s: 'by ' + T[i + 1].s, i: i + 1}; c.by = c.by || b; c.byKeys.push(b); used.add(i + 1); }
    // a key after "stacked by" belongs to the stack, not to the nodes
    for (let i = 0; i < T.length; i++) if (/^stack/.test(T[i].t) && T[i + 1] && T[i + 1].t === 'by' && T[i + 2] && isKey(T[i + 2].t)) used.add(i + 2);
    // nodes: any key no other cue claimed. A key after a verb or "of / for / between / each / a / out", or before "as nodes", reads first.
    const nodeKeys = [];
    for (let i = 0; i < T.length; i++) {
      if (!isKey(T[i].t) || used.has(i)) continue;
      if (T[i].t === '@member' && T[i - 1] && MEMBER_OK.has(T[i - 1].t) && !(T[i + 1] && /^node/.test(T[i + 1].t))) continue;
      let k = i - 1; while (T[k] && NODESKIP.has(T[k].t)) k--;
      const after = T[i + 1] && (LINKW.has(T[i + 1].t) || T[i + 1].t === 'as' && T[i + 2] && /^node/.test(T[i + 2].t) || T[i + 1].t === 'who' || T[i + 1].t === 'that');
      const before = (T[k] && NODEV.has(T[k].t)) || (T[i - 1] && /^node/.test(T[i - 1].t)) || (T[i - 2] && /^node/.test(T[i - 2].t) && ['are', 'is', 'be'].includes(T[i - 1].t)) || k < 0;
      const strong = (T[i + 1] && T[i + 1].t === 'as' && T[i + 2] && /^node/.test(T[i + 2].t)) || (T[i - 1] && /^node/.test(T[i - 1].t)) || (T[i - 2] && /^node/.test(T[i - 2].t));
      nodeKeys.push({v: KEY_OF[T[i].t], s: T[i].s, strong: !!strong, lead: !!(before || after), i, prev: T[k] && T[k].t, prev1: T[i - 1] && T[i - 1].t});
    }
    c.nodeKeys = nodeKeys;
    c.loose = nodeKeys;
    // "over the last 6 months", "last year", "within a month"
    c.norm = na;
    c.lastMonths = (m = na.match(/ (?:last|past|previous) (\d+) months? /)) ? +m[1] : / (?:last|past|previous) year /.test(na) ? 12 : / (?:last|past) (?:twelve|12) months /.test(na) ? 12 : null;
    c.lastS = (m = na.match(/ (?:last|past|previous) (?:\d+ months?|year) /)) ? m[0].trim() : '';
    c.withinDays = (m = na.match(/ (?:within|in|over|inside|during) (?:the next |the following |the )?(?:(\d+|a|an|one) )?(day|week|month)s? /)) ? (/^\d/.test(m[1] || '') ? +m[1] : 1) * ({day: 1, week: 7, month: 30})[m[2]] : (m = na.match(/ (\d+) days? /)) ? +m[1] : null;
    c.withinS = (m = na.match(/ (?:within|in|over|inside|during) (?:the next |the following |the )?(?:(?:\d+|a|an|one) )?(?:day|week|month)s? /) || na.match(/ \d+ days? /)) ? m[0].trim() : '';
    // marks and other named options come after "as", "with", "using" ("drawn as dots", "with sparklines")
    c.named = [];
    for (let i = 0; i < T.length; i++) if (['as', 'with', 'using', 'use', 'into', 'to', 'drawn', 'draw', 'show', 'shown', 'make', 'a', 'in'].includes(T[i].t)) for (let j = i + 1; j <= i + 4 && j < T.length; j++) c.named.push({w: T[j].s, t: T[j].t, s: T.slice(i, j + 1).map(x => x.s).join(' '), text: T.slice(j, j + 4).map(x => x.s).join(' ') + ' '});
    c.tokens = T;
    return c;
  }

  const nearest = (slot, n) => { const xs = slot.options.filter(o => typeof o === 'number'); return xs.length ? xs.reduce((b, o) => Math.abs(o - n) < Math.abs(b - n) ? o : b) : null; };
  // the value a cue gives one slot, or null. h.slots options are the only values a piece can take.
  // the scene forms read their pieces from plain phrases, not from keys and measures
  Object.assign(SCENE_CUES, {
    'stage.upto': n => { const re = /(?:up to|up through|through|into|to|until|as far as|onto) (?:the )?(intake rows?|intake|tags?|tall rows?|tall table|report columns?|reports?) /g; let m, last = null; while ((m = re.exec(n))) last = m;
      if (last) return [/^intake/.test(last[1]) ? 'intake' : /^tag/.test(last[1]) ? 'tags' : /^tall/.test(last[1]) ? 'table' : 'reports', last[0].trim()];
      const j = n.match(/ (?:just|only) (?:the )?(intake|tags?|tall rows?|tall table) /); return j ? [/^intake/.test(j[1]) ? 'intake' : /^tag/.test(j[1]) ? 'tags' : 'table', j[0].trim()] : null; },
    'tag.by': n => { let m;
      if ((m = n.match(/ (?:no colou?rs?|uncolou?red|not colou?red|colou?rs? off|without colou?r) /))) return ['none', m[0].trim()];
      m = n.match(/ (?:colou?r(?:ed|ing)?|split|tagged?|shaded|tinted|coloured|painted|grouped) (?:it |them |the rows |rows )?(?:by|on) (?:the )?(source family|source|sources|payer|who sent it|kind of file|file kind|origin|date learned|learned date|when it was learned|time|approval|gate result|outcome|approved) /);
      if (!m) return null; const w = m[1];
      return [/source|payer|who sent/.test(w) ? 'source' : /kind|origin/.test(w) ? 'origin' : /date|learned|time/.test(w) ? 'time' : 'approval', m[0].trim()]; },
    'scale.per': n => { let m;
      if ((m = n.match(/ (?:one|1|a|each) (?:block|mark|bag|card|dot|square)? ?(?:per|for every|for each|of) (?:1000|1 000|a thousand) rows? /)) || (m = n.match(/ (?:per|blocks? of|bags? of|cards? of) (?:1000|1 000|a thousand) /))) return [1000, m[0].trim()];
      if ((m = n.match(/ (?:per|blocks? of|bags? of|cards? of|for every|for each) (?:100|a hundred) (?!0)/))) return [100, m[0].trim()];
      if ((m = n.match(/ (?:every row|each row|one mark per row|a mark per row|one per row|row by row) /))) return [1, m[0].trim()];
      return null; },
    'scene.as': n => { let m; if ((m = n.match(/ (?:index cards?|cards?|drawers?) /))) return ['cards', m[0].trim()]; if ((m = n.match(/ (?:baggage tags?|baggage|luggage|bags?|carousel) /))) return ['bags', m[0].trim()]; if ((m = n.match(/ (?:a )?tower /))) return ['tower', m[0].trim()]; return null; },
    'layers.show': n => { let m;
      if ((m = n.match(/ (?:output half|output side|store out|fan(?:s|ning)? out|store to (?:the )?(?:reports?|readers|tools|outputs)) /))) return ['out', m[0].trim()];
      if ((m = n.match(/ (?:input half|input side|inputs?|messy in|files to (?:the )?store|from (?:the )?files to (?:the )?store) /))) return ['in', m[0].trim()];
      if ((m = n.match(/ (?:neck|narrow part|narrowest part|middle) /))) return ['neck', m[0].trim()];
      if ((m = n.match(/ (?:whole|entire|end to end|everything|all of it|all the layers|from (?:the )?(?:sources|files) to (?:the )?(?:reports?|readers|outputs|tools)) /))) return ['whole', m[0].trim()];
      return null; },
    'width.by': n => { const m = n.match(/ (?:width|widths|wide|sized|sizing|measured)(?: (?:shows?|showing|by|is|as|in|of|means?|measures?|the number of|number of|the))* (rows?|fields?|sources?) /);
      return m ? [m[1].replace(/s$/, '') + 's', m[0].trim()] : null; },
    'gate.show': n => { let m;
      if ((m = n.match(/ (?:held and refused|refused and held|held or refused|both held and refused) /))) return ['both', m[0].trim()];
      if ((m = n.match(/ (?:only what passes|just what passes|passed only|only the passed|(?:hide|hiding|without|skip|no) (?:the )?(?:held|refused)(?: rows?)?) /))) return ['hide', m[0].trim()];
      if ((m = n.match(/ (?:the )?held rows? /))) return ['held', m[0].trim()];
      return null; },
    'orient.is': n => { let m; if ((m = n.match(/ (?:horizontal(?:ly)?|left to right|sideways) /))) return ['horizontal', m[0].trim()]; if ((m = n.match(/ (?:vertical(?:ly)?|top to bottom|upright|downward|portrait) /))) return ['vertical', m[0].trim()]; return null; },
  });
  function valueFor(slot, c, h, recipe, K, claimed) {
    reg();
    if (h.data) {
      const f = SCENE_CUES[slot.path], r = f && f(c.norm); if (!r) return null;
      const v = r[0], ok = slot.options.some(o => JSON.stringify(o) === JSON.stringify(v));
      return ok ? {v, s: r[1]} : null;
    }
    const p = slot.path, last = p.split('.').pop(), has = v => slot.options.some(o => JSON.stringify(o) === JSON.stringify(v));
    const def = K.get(recipe, p), free = n => !claimed || !claimed.has(n.i);
    const keyCands = list => list.filter(n => has(n.v) && free(n));
    if (p === 'nodes.by') {
      const cs = keyCands(c.nodeKeys), pick = cs.find(n => n.strong) || cs.find(n => n.lead) || cs[0] || (!(h.slots || []).some(s => /\.by$/.test(s.path) && s.path !== 'nodes.by') ? keyCands(c.byKeys)[0] : null) || null;
      return pick;
    }
    if (/^links\.(to|from)$/.test(p)) { // a two-sided link: "seen next by practice", "paid to specialties", "split by bill kind"
      const before = p === 'links.to' ? TO_BEFORE : FROM_BEFORE, all = c.nodeKeys.concat(c.byKeys.map(b => ({...b, lead: true, prev: 'by'})));
      const cs = keyCands(all).sort((a, b) => a.i - b.i), lead = cs.filter(n => before.has(n.prev) || before.has(n.prev1));
      if (p === 'links.to') return (lead.length ? lead[lead.length - 1] : cs[cs.length - 1]) || null;
      const toLead = n => TO_BEFORE.has(n.prev) && !FROM_BEFORE.has(n.prev) || TO_BEFORE.has(n.prev1) && !FROM_BEFORE.has(n.prev1);
      return lead[0] || cs.find(n => !toLead(n)) || null;
    }
    if (last === 'via') return c.via && has(c.via.v) ? c.via : null;
    if (last === 'min') { if (!c.min) return null; const v = has(c.min.v) ? c.min.v : nearest(slot, c.min.v); return v == null ? null : {v, s: c.min.s}; }
    if (p === 'size' || last === 'size') return c.size && has(c.size.v) ? c.size : null;
    if (p === 'place.x' || p === 'place.y') {
      const q = c[p.slice(-1)]; if (!q) return null;
      for (const v of [MEAS_OF[q.v], KEY_OF[q.v]]) if (v && has(v)) return {v, s: q.s};
      return null;
    }
    if (last === 'by' && p !== 'nodes.by' && !slot.options.every(o => K.MEAS[o])) {
      const b = c.byKeys.find(x => has(x.v) && free(x)) || (c.by && has(c.by.v) ? c.by : null);
      if (b) return b;
      for (let i = 0; i < c.tokens.length; i++) if (['chart', 'bars', 'bar', 'grouped', 'group', 'split'].includes(c.tokens[i].t) && c.tokens[i + 1] && c.tokens[i + 1].t === 'by' && c.tokens[i + 2] && KEY_OF[c.tokens[i + 2].t] && has(KEY_OF[c.tokens[i + 2].t])) return {v: KEY_OF[c.tokens[i + 2].t], s: 'by ' + c.tokens[i + 2].s};
      return null;
    }
    if (last === 'mark') {
      // the longest named phrase that starts what follows "as", "with" or "using" ("a dot per patient" before "dot")
      const opts = Object.entries(MARKS).filter(([o]) => has(o)).flatMap(([o, ws]) => ws.map(w => [o, w])).sort((a, b) => b[1].length - a[1].length);
      for (const n of c.named) for (const [o, w] of opts) if (n.text.startsWith(w + ' ')) return {v: o, s: n.s};
      return null;
    }
    if (last === 'of') { // a measure: "bars of claims", "chart of patients", "measured by claims", "bar length claims"
      for (let i = 0; i < c.tokens.length; i++) {
        const t = c.tokens[i], nx = c.tokens[i + 1];
        const ok = t.t === 'of' || t.t === 'measured' || (t.t === 'length') || t.t === 'show' || t.t === 'shows' || (t.t === 'by' && c.tokens[i - 1] && c.tokens[i - 1].t === 'measured');
        let j = i + 1; if (t.t === 'measured' && nx && nx.t === 'by') j++;
        const m = ok && c.tokens[j] && MEAS_OF[c.tokens[j].t];
        if (m && has(m)) return {v: m, s: c.tokens.slice(i, j + 1).map(x => x.s).join(' ')};
      }
      return null;
    }
    if (last === 'stack') { // "stacked by bill kind"
      for (let i = 0; i < c.tokens.length; i++) if (/^stack/.test(c.tokens[i].t) && c.tokens[i + 1] && c.tokens[i + 1].t === 'by' && c.tokens[i + 2]) {
        const t = c.tokens[i + 2], v = KEY_OF[t.t] || (t.t === 'nothing' || t.t === 'none' ? 'none' : null); if (v && has(v)) return {v, s: 'stacked by ' + t.s}; }
      if (has('none') && / (?:not stacked|no stack|unstacked) /.test(c.norm)) return {v: 'none', s: 'not stacked'};
      return null;
    }
    if (last === 'ticks') {
      if (/ no (?:claim )?ticks | without (?:claim )?ticks | hide (?:the )?ticks /.test(c.norm) && has('none')) return {v: 'none', s: 'no ticks'};
      if (/ claim ticks | ticks /.test(c.norm) && has('claims')) return {v: 'claims', s: 'claim ticks'};
      return null;
    }
    if (last === 'merge') {
      if (/ (?:kept apart|keep apart|not merged|unmerged|dont merge|do not merge|no merge|separate|apart) /.test(c.norm) && has('off')) return {v: 'off', s: 'kept apart'};
      if (/ (?:merged|merge) /.test(c.norm) && has('on')) return {v: 'on', s: 'merged'};
      return null;
    }
    if (last === 'days') { if (c.withinDays == null) return null; const v = has(c.withinDays) ? c.withinDays : nearest(slot, c.withinDays); return v == null ? null : {v, s: c.withinS}; }
    if (last === 'after') { // the event a window starts from
      const ws = c.norm, EV = '(er|ed|emergency|inpatient|hospital stays?|hospitals?|hospitali[sz]ation|admissions?|admitted|discharged?|nursing|snf|skilled nursing)',
        m = ws.match(new RegExp(' ' + EV + ' ')); if (!m) return null;
      const pick = /^(er|ed|emergency)$/.test(m[1]) ? 'er' : /^(nursing|snf|skilled nursing)$/.test(m[1]) ? 'nursing' : 'inpatient';
      return has(pick) ? {v: pick, s: m[1]} : null;
    }
    if (last === 'upto') {
      let m = c.norm.match(/ (?:top|first|biggest|largest) (\d+) /) || c.norm.match(/ (?:take out|remove|knock out|drop|pull) (?:the )?(?:top |first )?(\d+) /);
      if (m) { const n = +m[1], v = has(n) ? n : nearest(slot, n); return v == null ? null : {v, s: m[0].trim()}; }
      if (has(0) && / (?:take out|remove|knock out|drop) (?:nobody|no one|none|nothing) /.test(c.norm)) return {v: 0, s: 'take out nobody'};
      return null;
    }
    if (p === 'window.from' || p === 'window.to') {
      const re = p === 'window.from' ? / (?:from|since|starting|after|start in|starting in) ([a-z]{3})[a-z]* (\d{4}) / : / (?:to|until|through|thru|before) ([a-z]{3})[a-z]* (\d{4}) /;
      const m = c.norm.match(re);
      if (m && MONS.indexOf(m[1]) >= 0) {   // "from Jul 2024", "since January 2025"
        const v = K.months.indexOf(m[2] + '-' + String(MONS.indexOf(m[1]) + 1).padStart(2, '0'));
        if (v >= 0) { const w = has(v) ? v : nearest(slot, v); return w == null ? null : {v: w, s: m[0].trim()}; }
      }
      if (p === 'window.from' && c.lastMonths != null) { const w = nearest(slot, Math.max(0, K.NM - c.lastMonths)); return w == null ? null : {v: w, s: c.lastS}; }   // "last 6 months" starts at NM - 6
      return null;
    }
    if (last === 'by' && slot.options.every(o => K.MEAS[o])) { // "remove the most linked first": the first measure after a removing word
      const T = c.tokens, i = T.findIndex(x => ['remove', 'take', 'knock', 'drop', 'pull', 'removing', 'taking'].includes(x.t));
      if (i < 0) return null;
      for (let j = i + 1; j < T.length; j++) {
        const m = MEAS_OF[T[j].t]; if (!m || !has(m)) continue;
        const pj = T[j - 1] && T[j - 1].t === 'the' ? T[j - 2] : T[j - 1];
        if (T[j].t === '@member' && !(pj && MEMBER_OK.has(pj.t))) continue;
        return {v: m, s: T.slice(i, j + 1).map(x => x.s).join(' ')};
      }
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

  // ---------------------------------------------------------------- the words a person would type to ask for one option
  // The planner reads every one of these back (test_plan.js walks them): it is the list of ways to reach each piece.
  function askFor(slot, v, K) {
    reg();
    if (SCENE_ASK[slot.path]) return SCENE_ASK[slot.path](v);
    const p = slot.path, last = p.split('.').pop(), ph = phrase(v, p, K), KE = K.KEYS[v];
    if (p === 'nodes.by') return `nodes are ${ph}`;
    if (last === 'via') return `linked by ${ph}`;
    if (last === 'min') return `at least ${v} in common`;
    if (p === 'place.x') return `${ph} across`;
    if (p === 'place.y') return `${ph} up`;
    if (last === 'size') return `sized by ${ph}`;
    if (last === 'mark') return `drawn as ${ph}`;
    if (last === 'of') return /^links/.test(p) ? `measured by ${ph}` : `bars of ${ph}`;
    if (last === 'stack') return v === 'none' ? 'not stacked' : `stacked by ${ph}`;
    if (last === 'ticks') return v === 'none' ? 'with no claim ticks' : 'with claim ticks';
    if (last === 'merge') return v === 'on' ? 'stray spellings merged' : 'stray spellings kept apart';
    if (last === 'after') return `after ${ph}`;
    if (last === 'days') return `within ${v} days`;
    if (p === 'window.from') return `from ${typeof v === 'number' ? K.mLab(v) : ph}`;
    if (last === 'upto') return v === 0 ? 'take out nobody' : `take out the top ${v}`;
    if (p === 'remove.by') return `remove by ${ph}`;
    if (p === 'links.to') return `links go to ${ph}`;
    if (p === 'links.from') return `links come from ${ph}`;
    if (last === 'by' && KE) return `chart by ${KE.one}`;
    return `${slotLabel(slot).toLowerCase()} ${ph}`;
  }

  // ---------------------------------------------------------------- sentences for the narration
  const quote = s => '“' + s + '”';
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
  // one correct sentence per kind of piece; `because` ends it when the ask named it
  function sayFor(slot, v, cue, K) {
    const p = slot.path, last = p.split('.').pop(), ph = phrase(v, p, K), n = typeof v === 'number' ? v : null;
    const because = cue ? (p === 'nodes.by' ? `, because you asked about ${quote(cue.s)}` : `, because you said ${quote(cue.s)}`) : '';
    let s;
    reg();
    if (SCENE_SAY[p]) s = SCENE_SAY[p](v);
    else if (p === 'stage.upto') s = `The stack goes up to ${ph}`;
    else if (p === 'tag.by') s = v === 'none' ? 'Rows are not coloured' : `Rows are coloured by ${ph}`;
    else if (p === 'scale.per') s = v === 1 ? 'Every row is its own mark' : `Rows are grouped, ${ph}`;
    else if (p === 'scene.as') s = `Drawn as ${ph}`;
    else if (p === 'layers.show') s = `The picture shows ${ph}`;
    else if (p === 'width.by') s = `Width shows ${ph}`;
    else if (p === 'gate.show') s = `The gate shows ${ph}`;
    else if (p === 'orient.is') s = `It runs ${ph}`;
    else if (p === 'nodes.by') s = `The nodes are ${ph}`;
    else if (last === 'merge') s = v === 'on' ? 'Stray spellings are merged' : 'Stray spellings are kept apart';
    else if (last === 'via') s = `Links follow ${ph}`;
    else if (last === 'min') s = `A link needs at least ${ph} in common`;
    else if (p === 'links.to') s = `Links go to ${ph}`;
    else if (p === 'links.from') s = `Links start from ${ph}`;
    else if (last === 'of' && /^links/.test(p)) s = `Links are measured by ${ph}`;
    else if (last === 'of' && /^draw/.test(p)) s = `Bar length shows ${ph}`;
    else if (last === 'of') s = `The chart shows ${ph}`;
    else if (p === 'place.x') s = `${cap(ph)} goes across`;
    else if (p === 'place.y') s = `${cap(ph)} goes up`;
    else if (last === 'mark') s = `Each node is drawn as ${ph}`;
    else if (last === 'size') s = `Size shows ${ph}`;
    else if (last === 'stack') s = v === 'none' ? 'Bars are not stacked' : `Bars are stacked by ${ph}`;
    else if (last === 'ticks') s = v === 'none' ? 'No claim ticks are drawn' : 'Claims are drawn as ticks';
    else if (last === 'after') s = `The window starts after ${ph}`;
    else if (last === 'days') s = `It follows them for ${ph}`;
    else if (p === 'window.from') s = `The window starts in ${ph}`;
    else if (p === 'window.to') s = `The window ends in ${ph}`;
    else if (last === 'upto') s = v === 0 ? 'Nothing is taken out' : `${cap(ph)} come${n === 1 ? 's' : ''} out first`;
    else if (p === 'remove.by') s = `Removal goes by ${ph}, biggest first`;
    else if (last === 'by') s = `The chart is split by ${ph}`;
    else s = `${slotLabel(slot)}: ${ph}`;
    return s + because + '.';
  }
  const shortOf = (slot, v, K) => `${slotLabel(slot).toLowerCase()}: ${phrase(v, slot.path, K)}`;
  const restLine = (slots, recipe, K) => `The rest stays as this view starts: ${slots.map(s => shortOf(s, K.get(recipe, s.path), K)).join('; ')}.`;
  const labelOf = (h, path) => { const s = (h.slots || []).find(x => x.path === path); return s ? s.label.toLowerCase() : path; };

  // ---------------------------------------------------------------- plan
  // "same", "make it", "this time" always keep the open form. "now", "instead", "also", "and", "but" keep it unless the ask clearly names another.
  const SAME_HARD = /^\s*(same|make it|change|switch|this time)\b|\b(same view|same but|same thing|same as before)\b/i;
  const SAME_SOFT = /^\s*(now|instead|and|but|also|then|ok|okay)\b|\binstead\b/i;
  // apply one slot's cue to a recipe: the steps it takes and the recipe after
  function applySlot(h, slot, c, recipe, K, same, claimed) {
    const cur = K.get(recipe, slot.path), cue = valueFor(slot, c, h, recipe, K, claimed);
    if (cue && cue.i != null && claimed) claimed.add(cue.i);
    const v = cue ? cue.v : cur;
    if (JSON.stringify(v) === JSON.stringify(cur)) return {recipe, steps: [], cue, plain: true, changed: false};
    const r2 = K.set(recipe, slot.path, v), f = h.fits ? h.fits(r2, K) : null;
    if (!f) return {recipe: r2, steps: [{op: 'slot', path: slot.path, value: v, say: sayFor(slot, v, cue, K)}], cue, changed: true};
    const fl = fixList(f.fix), r3 = fl.length ? applyList(K, r2, fl) : null;
    if (r3 && !h.fits(r3, K)) {
      const own = fl.find(x => x.path === slot.path), others = fl.filter(x => x.path !== slot.path);
      if (own && !others.length) return {recipe: r3, changed: true, cue, steps: [
        {op: 'note', say: `${slotLabel(slot)} ${phrase(v, slot.path, K)} won’t fit: ${f.why} So it is ${phrase(own.value, slot.path, K)} instead.`},
        {op: 'slot', path: slot.path, value: own.value, say: `${slotLabel(slot)}: ${phrase(own.value, slot.path, K)}, the fix the board offers.`}]};
      const nv = own ? own.value : v;
      const tail = others.map(o => `${labelOf(h, o.path)} becomes ${phrase(o.value, o.path, K)}`).join(' and ');
      return {recipe: r3, changed: true, cue, steps: [
        {op: 'note', say: `${slotLabel(slot)} ${phrase(v, slot.path, K)} won’t fit on its own: ${f.why}`},
        {op: 'slot', path: slot.path, value: nv, fix: {set: others}, say: `${sayFor(slot, nv, cue, K).replace(/\.$/, '')}, and ${tail} so it fits.`}]};
    }
    return {recipe, changed: false, cue, steps: [{op: 'note', say: `${slotLabel(slot)} ${phrase(v, slot.path, K)} won’t fit: ${f.why} I left it as ${phrase(cur, slot.path, K)}.`}]};
  }
  // read every piece of one form from the cues
  function build(h, recipe, c, same, K) {
    const steps = [], rest = [], claimed = new Set(); let changed = 0, noted = 0;
    for (const slot of h.slots) {
      const a = applySlot(h, slot, c, recipe, K, same, claimed);
      recipe = a.recipe;
      if (a.plain && !(a.cue && !same)) { if (!same) rest.push(slot); continue; }
      if (a.plain) { steps.push({op: 'slot', path: slot.path, value: K.get(recipe, slot.path), say: sayFor(slot, K.get(recipe, slot.path), a.cue, K)}); continue; }
      if (a.changed) changed++; else noted++;
      steps.push(...a.steps);
    }
    if (rest.length) steps.push({op: 'slots', items: rest.map(s => ({path: s.path, value: K.get(recipe, s.path)})), say: restLine(rest, recipe, K)});
    return {steps, recipe, changed, noted, cues: h.slots.some(s => valueFor(s, c, h, h.recipe, K))};
  }
  // what the open form can change, in the person's words
  function listPieces(h, K) {
    const ex = (h.slots.find(s => s.path === 'links.via') || h.slots[0]);
    const alt = ex.options.find(o => JSON.stringify(o) !== JSON.stringify(K.get(h.recipe, ex.path)));
    return `This view’s pieces are: ${h.slots.map(s => s.label.toLowerCase()).join(', ')}; try ${quote('same but ' + askFor(ex, alt, K))}.`;
  }
  function plan(ask, hybrids, K, ctx) {
    reg();
    ask = String(ask || '').trim();
    const steps = [], list = hybrids.filter(Boolean);
    if (!ask) return {form: null, recipe: null, steps: [{op: 'note', say: 'Type what you want to see, such as “providers linked by shared patients, paid against links”.'}], why: 'Nothing was asked.'};
    const ranked = scoreForms(ask, list), top = ranked[0], open = ctx && ctx.form && list.find(x => x.id === ctx.form);
    const scoreOf = id => (ranked.find(r => r.h.id === id) || {score: 0}).score;
    let same = !!(open && SAME_HARD.test(ask));
    if (open && !same && SAME_SOFT.test(ask)) {
      // stay when the ask names a piece this form has (other than the node key); leave when another form clearly fits better
      const here = open.slots && open.slots.length ? build(open, open.recipe, cues(ask), true, K) : null;
      const names = here && open.slots.some(sl => sl.path !== 'nodes.by' && valueFor(sl, cues(ask), open, open.recipe, K));
      same = !!names || !(top.h.id !== open.id && top.score >= 1 && top.score >= 1.3 * scoreOf(open.id));
    }
    let h, why;
    if (same) { h = open; why = `This keeps ${h.title} and changes only the pieces you named.`; }
    else {
      if (!top || top.score < 1) return {form: ctx && ctx.form || null, recipe: ctx && ctx.recipe || null, why: 'None of those words match a form here.',
        steps: [{op: 'note', say: `None of those words match one of the ${list.length} forms, so nothing changed. Try naming what the nodes are and how they link, such as “doctors linked by shared patients”.`}]};
      h = top.h;
      why = `${h.title} matches your words best: ${top3(top, ask).map(quote).join(', ')}.`;
    }
    steps.push({op: 'form', value: h.id, say: same ? `Staying on ${h.title}, changing only the pieces you named.` : `This is ${h.title}, because you said ${listWords(top3(top, ask))}.`});
    let recipe = JSON.parse(JSON.stringify(same && ctx.recipe ? ctx.recipe : h.recipe));
    if (!h.slots || !h.slots.length) {
      steps.push({op: 'note', say: `Pieces for ${h.title} are coming, so this is its view as drawn in the gallery.`});
      return {form: h.id, recipe, steps, why};
    }
    const c = cues(ask), b = build(h, recipe, c, same, K);
    if (same && !b.changed && !b.noted) {
      // nothing in the open form matches: another form may, or the person is told what this one can change
      const others = list.filter(x => x.id !== h.id && x.slots && x.slots.length && (build(x, x.recipe, c, false, K).cues));
      if (others.length === 1 && !b.cues) return plan(ask, [others[0]], K, null);
      const named = others.slice(0, 4).map(x => x.title);
      const more = others.length ? ` To ask for that, switch to one of: ${named.join(', ')}${others.length > 4 ? ' or others' : ''}.` : '';
      steps.push({op: 'note', say: `${listPieces(h, K)}${b.cues ? '' : more}`});
      return {form: h.id, recipe, steps, why};
    }
    steps.push(...b.steps); recipe = b.recipe;
    // a plan never ends on a recipe fits() refuses: apply the board's own fix until it fits
    for (let g = 0; g < 4 && h.fits && h.fits(recipe, K); g++) {
      const f = h.fits(recipe, K), fl = fixList(f.fix); if (!fl.length) break;
      recipe = applyList(K, recipe, fl);
      steps.push({op: 'note', say: `${f.why} So ${fl.map(x => `${labelOf(h, x.path)} becomes ${phrase(x.value, x.path, K)}`).join(' and ')}.`}, {op: 'slot', path: fl[0].path, value: fl[0].value, fix: fl.length > 1 ? {set: fl.slice(1)} : undefined, say: 'That is the fix the board offers.'});
    }
    if (same && steps.length === 1) steps.push({op: 'note', say: 'I found no piece to change in that, so the view stays as it was.'});
    return {form: h.id, recipe, steps, why};
  }
  function top3(r, ask) { return [...new Set(r.hits.slice(0, 3).map(([t]) => t.startsWith('@') ? surfaceOf(ask, t) : (tokens(ask).find(z => z.t === t) || {s: t}).s))]; }
  function listWords(ws) { const q = ws.map(quote); return q.length < 2 ? q.join('') : q.slice(0, -1).join(', ') + ' and ' + q[q.length - 1]; }

  // ---------------------------------------------------------------- show me how
  function explain(h, recipe, K) {
    recipe = recipe || h.recipe;
    const steps = [{op: 'form', value: h.id, say: `Start from ${h.title}.`}];
    if (!h.slots || !h.slots.length) { steps.push({op: 'note', say: `Pieces for ${h.title} are coming, so this is its view as drawn in the gallery.`}); return steps; }
    const rest = [];
    for (const slot of h.slots) {
      const v = K.get(recipe, slot.path), d = K.get(h.recipe, slot.path);
      if (JSON.stringify(v) === JSON.stringify(d)) { rest.push(slot); continue; }
      steps.push({op: 'slot', path: slot.path, value: v, say: sayFor(slot, v, null, K).replace(/\.$/, '') + ', changed from how the view starts.'});
    }
    if (rest.length) steps.push({op: 'slots', items: rest.map(s => ({path: s.path, value: K.get(recipe, s.path)})), say: restLine(rest, recipe, K)});
    return steps;
  }

  root.HPlan = {plan, explain, phrase, tokens, cues, scoreForms, askFor, fixList, applyList};
})(typeof window !== 'undefined' ? window : globalThis);
