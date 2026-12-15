// "Slices and their trees": how the team's work runs, drawn from its own rows. Each slice of work (a thread, on its own branch)
// is a lane; every decision it recorded with modules/forks grows a small tree on that lane: the options it named, sketched, tried,
// built or shipped, the one it took, and the ones it saved with a reason to come back. Slices join master through the old methods
// (a pull request, other model families checking, our human's go), and the trees join with them, so a later step can ask the forest
// which saved roads came back, or which are waiting on work that has since landed.
// Data: K.PROC, made by build.py's process_data() from modules/forks/rows/log.csv and semantic-layer/ux/rows/process.
// "Build it" replays the slices growing left to right. With prefers-reduced-motion the picture is simply final.
(function () {
  const DEPTH = {named: 1, sketched: 2, tried: 3, built: 4, shipped: 5};
  const VC = {chosen: '#0072B2', saved: '#b7791f', data: '#9a98a4', dropped: '#7d7a86', open: '#5d6b82'};   // Okabe-Ito blue and orange, so taken and saved part for every eye
  const PICK = '#c2338a', CHECK = '#1d7a4f';
  const t = s => Date.parse(s.length === 17 ? s.replace('Z', ':00Z') : s);   // the log writes some times without seconds
  const memo = new WeakMap();

  // Everything the scene shows, computed from the rows.
  function facts(P) {
    if (memo.has(P)) return memo.get(P);
    const lanes = P.slices.map(s => ({...s, mergedT: t(s.merged), decs: []})), byLane = new Map(lanes.map(l => [l.lane, l]));
    const decs = P.decisions.filter(d => byLane.has(d.by)).map(d => {
      const opts = d.opts.map(o => {
        const vs = (o.verdicts || []).map(([at, v]) => ({at: t(at), v})), last = vs.length ? vs[vs.length - 1].v : 'open';
        return {id: o.id, label: o.label || o.id, depth: DEPTH[o.depth] || 1, depthWord: o.depth || 'named', v: ['chosen', 'saved', 'data', 'dropped'].includes(last) ? last : 'open', vs, revisit: o.revisit_if || '', at: t(o.at)};
      });
      // the road first taken, and the road taken now: when they differ, a different option came back
      const firsts = opts.map(o => ({o, at: (o.vs.find(x => x.v === 'chosen') || {}).at})).filter(x => x.at != null).sort((a, b) => a.at - b.at);
      const first = firsts.length ? firsts[0].o : null, now = opts.find(o => o.v === 'chosen') || null;
      const back = first && now && first !== now ? {from: first, to: now, at: now.vs.filter(x => x.v === 'chosen').pop().at,
        by: d.picked_by && d.human_pick === now.id ? 'person' : 'slice', why: d.human_why || d.why || ''} : null;
      const x = {id: d.id, lane: byLane.get(d.by), at: t(d.at), ask: d.ask || d.id, opts, origin: d.origin || 'live', human: !!d.picked_by, back};
      x.lane.decs.push(x); return x;
    });
    lanes.forEach(l => { l.decs.sort((a, b) => a.at - b.at); l.start = l.decs.length ? l.decs[0].at : l.mergedT; });
    lanes.sort((a, b) => a.start - b.start || a.mergedT - b.mergedT);
    const all = decs.flatMap(d => d.opts), n = v => all.filter(o => o.v === v).length;
    const optOf = id => { const [did, oid] = id.replace(/^fork:/, '').split('/'); const d = decs.find(x => x.id === did); return d && {d, o: d.opts.find(o => o.id === oid)}; };
    // a saved option whose reason to come back names another slice: ready once that slice has joined master after it was saved
    const waits = P.waits.map(w => { const f = optOf(w.option), to = byLane.get(w.lane); if (!f || !f.o || !to) return null;
      return {d: f.d, o: f.o, to, said: w.said, quoted: f.o.revisit.includes(w.said), ready: to.mergedT > f.o.at}; }).filter(Boolean);
    const F = {lanes, decs, opts: all.length, chosen: n('chosen'), saved: n('saved'), data: n('data'), dropped: n('dropped'), open: n('open'),
      revisit: all.filter(o => o.v === 'saved' && o.revisit).length, human: decs.filter(d => d.human).length,
      backs: decs.filter(d => d.back), waits, checked: lanes.filter(l => l.checks).length, said: lanes.filter(l => l.go).length,
      t0: Math.min(...lanes.map(l => l.start)), t1: Math.max(...lanes.map(l => l.mergedT))};
    memo.set(P, F); return F;
  }

  // the rows for one kind of work: its slices, the decisions they wrote, the waits between them and its lookahead trees
  const subs = new WeakMap();
  function sub(P, kind) {
    if (kind === 'all' || !P.kinds) return P;
    if (!subs.has(P)) subs.set(P, {});
    const c = subs.get(P); if (c[kind]) return c[kind];
    const of = new Map(P.kinds.map(k => [k.lane, k.kind])), keep = l => of.get(l) === kind;
    const slices = P.slices.filter(x => keep(x.lane)), lanes = new Set(slices.map(x => x.lane));
    const ahead = P.ahead ? {trees: P.ahead.trees.filter(tr => keep('terrain:' + tr.tree)), links: P.ahead.links.filter(l => lanes.has(l.lane) && keep('terrain:' + l.tree))} : null;
    return c[kind] = {...P, slices, decisions: P.decisions.filter(d => lanes.has(d.by)), waits: P.waits.filter(w => lanes.has(w.lane) && P.decisions.some(d => lanes.has(d.by) && w.option.startsWith('fork:' + d.id + '/'))), ahead};
  }
  // what one kind's trees look like: options per decision, how far the options went, how many were saved
  const profile = F => { const per = F.decs.length ? F.opts / F.decs.length : 0, deep = F.decs.flatMap(d => d.opts).filter(o => o.depth >= 4).length;
    return {per, deep: F.opts ? deep / F.opts : 0, saved: F.opts ? F.saved / F.opts : 0}; };
  const pct = x => Math.round(x * 100) + '%';
  const KIND = {routing: 'routing work (how the team runs)', enterprise: 'enterprise work (business tooling)', play: 'play (game-like interfaces and music)'};

  const day = ms => new Date(ms).toLocaleDateString('en-US', {month: 'short', day: 'numeric', timeZone: 'UTC'});
  const hm = ms => new Date(ms).toISOString().slice(11, 16);
  const gap = ms => { const m = Math.round(ms / 60000); return m < 90 ? `${m} min` : m < 60 * 36 ? `${Math.round(m / 60)} hours` : `${Math.round(m / 1440)} days`; };

  const PH = {
    'story.upto': {slices: 'the slices', trees: 'their trees', joins: 'the joins', later: 'later steps'},
    'sprigs.show': {all: 'every option', chosen: 'the roads taken', saved: 'the saved roads'},
    'axis.as': {steps: 'one step per event', clock: 'the clock'},
    'later.which': {all: 'every road that changed or waits', picked: 'decisions that changed road', waiting: 'saved roads waiting on other work'},
    'ahead.show': {faint: 'faint, ahead of the work', off: 'hidden'},
    'work.kind': {all: 'every kind of work', routing: 'routing work', enterprise: 'enterprise work', play: 'play'},
  };

  HYBRIDS.push({
    id: 'scene-forest',
    title: 'Slices and their trees',
    facts,   // for check_scenes.js
    data: 'process',
    by: {agent: 'Claude (Opus)', community: 'Pipeline scenes', model: 'claude-opus-5-5'},
    finding: 'Fifteen slices of work grew 56 decision trees with 161 options: 58 taken, 40 saved (39 with a reason to come back), 30 kept as data and 12 dropped. Four decisions later changed road, three of them by our human’s pick, and three saved roads wait on slices that have since joined master.',
    prompt: 'Show how the team works: each slice of work as a lane with the decision trees it grew, how the slices join master, and which saved options later steps can pick up.',
    words: ['slices', 'trees', 'decision trees', 'forks', 'decision forks', 'process', 'how we work', 'how the team works', 'exploration', 'saved options', 'saved roads', 'lanes', 'threads', 'joins', 'merges', 'later steps', 'came back', 'waiting', 'forest'],
    hint: '“the slices up to their trees, spaced by the clock” or “same but only the saved roads”.',
    glyph: '<path d="M2 6 H24 M2 13 H24" stroke="currentColor" stroke-width="1.4" opacity=".5"/><path d="M7 6 l3 -4 M7 6 l4 -1.5 M16 13 l2 -4 M16 13 l4 -3 M16 13 l4 -1" stroke="currentColor" stroke-width="1.3" fill="none"/><path d="M24 6 C26 6 26 19 22 19 H2" stroke="currentColor" stroke-width="1.2" fill="none" opacity=".7"/>',
    recipe: {data: 'process', story: {upto: 'later'}, sprigs: {show: 'all'}, axis: {as: 'steps'}, later: {which: 'all'}, ahead: {show: 'faint'}, work: {kind: 'all'}},
    slots: [
      {path: 'story.upto', label: 'Show up to', options: ['slices', 'trees', 'joins', 'later']},
      {path: 'sprigs.show', label: 'On each tree', options: ['all', 'chosen', 'saved']},
      {path: 'axis.as', label: 'Spaced by', options: ['steps', 'clock']},
      {path: 'later.which', label: 'Later steps find', options: ['all', 'picked', 'waiting']},
      {path: 'ahead.show', label: 'Lookahead trees', options: ['faint', 'off']},
      {path: 'work.kind', label: 'Kind of work', options: ['all', 'routing', 'enterprise', 'play']},
    ],
    pl: {
      ph: PH,
      ask: {'story.upto': (v, ph) => 'up to ' + ph, 'sprigs.show': (v, ph) => 'showing ' + ph, 'axis.as': (v, ph) => 'spaced by ' + ph, 'later.which': (v, ph) => 'finding ' + ph, 'ahead.show': v => v === 'off' ? 'without the lookahead trees' : 'with the lookahead trees', 'work.kind': (v, ph) => v === 'all' ? 'for every kind of work' : 'for ' + ph + ' only'},
      say: {'story.upto': (v, ph) => `The story goes up to ${ph}`, 'sprigs.show': (v, ph) => `Each tree shows ${ph}`, 'axis.as': (v, ph) => `Spaced by ${ph}`, 'later.which': (v, ph) => `Later steps find ${ph}`, 'ahead.show': v => v === 'off' ? 'The lookahead trees are hidden' : 'The lookahead trees show faint, ahead of the work', 'work.kind': (v, ph) => v === 'all' ? 'Every kind of work is shown' : `Only ${ph} is shown`},
      cue: {
        'story.upto': n => { let m;
          if ((m = n.match(/ (?:up )?(?:to|until|through|as far as) (?:the |their )?(slices?|lanes?|trees?|forks?|joins?|merges?|later steps?|reuse) /))) { const w = m[1]; return [/slice|lane/.test(w) ? 'slices' : /tree|fork/.test(w) ? 'trees' : /join|merge/.test(w) ? 'joins' : 'later', m[0].trim()]; }
          return null; },
        'sprigs.show': n => { let m;
          // "only" or "just" makes it a filter; "which saved options later steps pick up" only names them
          if ((m = n.match(/ (?:only|just|showing) (?:the )?(?:saved (?:roads?|options?)|roads? (?:not taken|saved)) /)) || (m = n.match(/ (?:the )?saved (?:roads?|options?) only /))) return ['saved', m[0].trim()];
          if ((m = n.match(/ (?:only|just|showing) (?:the )?(?:roads? taken|chosen (?:roads?|options?)|choices) /)) || (m = n.match(/ (?:the )?(?:roads? taken|chosen (?:roads?|options?)) only /))) return ['chosen', m[0].trim()];
          if ((m = n.match(/ (?:every|all(?: the)?) options? /))) return ['all', m[0].trim()];
          return null; },
        'axis.as': n => { let m;
          if ((m = n.match(/ (?:spaced |laid out )?(?:by|on|in) (?:the )?(?:clock|real time|time|hours?|dates?) /))) return ['clock', m[0].trim()];
          if ((m = n.match(/ (?:spaced |laid out )?(?:by|in|as) (?:one )?(?:steps?|order|events?)(?: per event)? /))) return ['steps', m[0].trim()];
          return null; },
        'work.kind': n => { let m;
          if ((m = n.match(/ (?:for |only )?(?:the )?(routing|enterprise|business|play|game|games|gaming)(?: work)?(?: only)? /))) return [/rout/.test(m[1]) ? 'routing' : /enter|busi/.test(m[1]) ? 'enterprise' : 'play', m[0].trim()];
          if ((m = n.match(/ (?:for )?(?:every|all|each) kinds? of work /))) return ['all', m[0].trim()];
          return null; },
        'ahead.show': n => { let m;
          if ((m = n.match(/ (?:without|no|hide|hiding) (?:the )?(?:lookahead|look ahead|forecast)(?: trees?)? /))) return ['off', m[0].trim()];
          if ((m = n.match(/ (?:with|show|showing) (?:the )?(?:lookahead|look ahead|forecast)(?: trees?)? /))) return ['faint', m[0].trim()];
          return null; },
        'later.which': n => { let m;
          if ((m = n.match(/ (?:what |roads? (?:that )?|options? (?:that )?|decisions? (?:that )?)?(?:came back|changed road|changed course) /))) return ['picked', m[0].trim()];
          if ((m = n.match(/ (?:what is |roads? |options? )?wait(?:s|ing)?(?: on [a-z ]*?work)? /))) return ['waiting', m[0].trim()];
          return null; },
      }},
    fits(r, K) {
      const fixes = [], why = [];
      const up = ['slices', 'trees', 'joins', 'later'].indexOf(r.story.upto);
      if (up < 1 && r.sprigs.show !== 'all') { fixes.push({path: 'story.upto', value: 'trees'}); why.push('The trees grow after the slices start, and the picture stops before them.'); }
      else if (up < 3 && r.later.which !== 'all') { fixes.push({path: 'story.upto', value: 'later'}); why.push('Later steps come after the joins, and the picture stops before them.'); }
      if (r.later.which === 'waiting' && r.sprigs.show === 'chosen') { fixes.push({path: 'sprigs.show', value: 'all'}); why.push('The roads waiting on other work are saved roads, and showing only the roads taken would hide them.'); }
      if (!fixes.length) return null;
      return fixes.length === 1 ? {why: why[0], fix: fixes[0]} : {why: why.join(' '), label: 'Show up to the trees and every option', fix: {set: fixes}};
    },
    needs: ['data: the forks log (decisions, options, verdict history) and the process slices rows, not claim rows', 'mark: a tree per decision, its branches as long as the option went (named to shipped)', 'join: a lane dropping into master at its merge, with who checked it and the go', 'link: a saved option to the slice its revisit condition waits on', 'replay: grow the lanes from the left, respecting reduced motion'],
    height: 840,
    wide: true,
    render(el, K, recipe) {
      const r = recipe || this.recipe, S = K.scene;
      if (!K.PROC) { K.mount(el, '<p style="padding:12px;color:var(--held)">This form needs the forks log and process rows (window.PROC).</p>'); return; }
      const kind = (r.work || {}).kind || 'all', PK = sub(K.PROC, kind), F = facts(PK), up = ['slices', 'trees', 'joins', 'later'].indexOf(r.story.upto), show = r.sprigs.show, which = r.later.which, clock = r.axis.as === 'clock';
      const uid = 'fo' + Math.random().toString(36).slice(2, 7);
      const backs = up >= 3 && which !== 'waiting' ? F.backs : [], waits = up >= 3 && which !== 'picked' ? F.waits.filter(w => w.ready && w.quoted) : [];
      const lit = new Set([...backs.map(d => d.id), ...waits.map(w => w.d.id)]);
      let caption = [
        `${F.lanes.length} slices of work, each on its own branch, from ${day(F.t0)} to ${day(F.t1)}`,
        `${F.lanes.length} slices grew ${F.decs.length} decision trees: ${F.opts} options, ${F.chosen} taken, ${F.saved} saved (${F.revisit} with a reason to come back), ${F.data} kept as data, ${F.dropped} dropped`,
        `Every slice joined master through a pull request; ${F.checked} were checked by another model family first, and our human's go is on record for ${F.said}`,
        `A later step asks the forest: ${F.backs.length} decisions changed road later (${F.backs.filter(d => d.back.by === 'person').length} by our human's pick), and ${F.waits.filter(w => w.ready).length} saved roads wait on slices that have since joined`][up];
      if (kind !== 'all') { const pf = profile(F), pa = profile(facts(K.PROC));
        caption = `${KIND[kind]}: ${F.lanes.length} slices, ${pf.per.toFixed(1)} options per decision (all work ${pa.per.toFixed(1)}), ${pct(pf.deep)} of options built or shipped (all ${pct(pa.deep)}), ${pct(pf.saved)} saved (all ${pct(pa.saved)}). ` + caption; }
      let prog = 1, cancel = null;
      const svg = K.stage(el, (svg, W, H0) => {
        const narrow = W < 700, m = 12, LW = narrow ? 92 : 172, px = narrow ? 10 : 11.5;
        const AH = (r.ahead || {}).show === 'faint' && PK.ahead && PK.ahead.trees.length ? PK.ahead : null, G = AH ? 74 : 0;
        const cap = S.wrap(caption, W - 2 * m - 110, 12.5 * 1.12), y0 = 22 + cap.length * 16 + 22 + G, yT = y0 - G;
        const cardsH = up >= 3 ? (narrow ? 0 : 184) : 0, keyH = 58, H = el.__h0 || (el.__h0 = H0);
        const laneH = Math.max(16, Math.min(38, (H - y0 - 70 - cardsH - keyH) / F.lanes.length));
        const yL = i => y0 + i * laneH + laneH * .62, trunkY = y0 + F.lanes.length * laneH + 22, x0 = m + LW, x1 = W - m - 26;
        // x: one step per event (decisions and merges in time order), or the clock
        const evs = [...new Set(F.decs.map(d => d.at).concat(F.lanes.map(l => l.mergedT), F.backs.map(d => d.back.at), AH ? AH.trees.map(tr => t(tr.sealed)) : []))].sort((a, b) => a - b), rank = new Map(evs.map((e, i) => [e, i]));
        const X = ms => clock ? x0 + (x1 - x0) * (ms - F.t0) / (F.t1 - F.t0) : x0 + (x1 - x0) * (rank.has(ms) ? rank.get(ms) : evs.filter(e => e < ms).length) / (evs.length - 1);
        const dim = id => up >= 3 && lit.size && !lit.has(id) ? .32 : 1;
        let s = `<defs><clipPath id="${uid}c"><rect class="fo-clip" x="0" y="0" width="${W}" height="${H}"/></clipPath>`
          + `<marker id="${uid}a" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L8 4 L0 8z" fill="#b7791f"/></marker>`
          + `<style>.fo-tree{cursor:help}.fo-tree:hover path{stroke-width:3.2}.fo-tree:hover circle{stroke-width:2.2}.fo-join{cursor:help}.fo-join:hover path{opacity:1;stroke-width:2}</style>`
          + `<marker id="${uid}p" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L8 4 L0 8z" fill="${PICK}"/></marker></defs>`;
        cap.forEach((l, i) => { s += S.text(K, m, 22 + i * 16, l, {px: 12.5, w: 700, c: 'var(--ink)'}); });
        // day marks along the top: where the date changes
        let lastDay = '', lastX = -99;
        for (const e of evs) { const d = day(e), xx = X(e); if (d !== lastDay && xx - lastX > (narrow ? 34 : 46)) { s += `<line x1="${xx.toFixed(1)}" x2="${xx.toFixed(1)}" y1="${yT - 10}" y2="${trunkY}" stroke="var(--line)" stroke-dasharray="2 4"/>` + S.text(K, xx + 3, yT - 4, d, {px: 9.5, w: 600, c: 'var(--muted)'}); lastX = xx; } lastDay = d; }
        // the lanes and their trees
        let lanes = '', joins = '', labels = '';
        F.lanes.forEach((l, i) => {
          const y = yL(i), xs = X(l.start), xe = X(l.mergedT);
          labels += S.text(K, m, y + 1, narrow ? S.wrap(l.title, LW - 6, 10)[0] : l.title, {px, w: 700, c: 'var(--ink)'});
          if (!narrow && laneH >= 27) labels += S.text(K, m, y + 12, `PR ${l.pr} · ${l.decs.length} ${l.decs.length === 1 ? 'tree' : 'trees'}`, {px: 9.5, w: 500, c: 'var(--muted)'});
          lanes += `<line x1="${xs.toFixed(1)}" x2="${xe.toFixed(1)}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" stroke="var(--ink2)" stroke-width="2.2" stroke-linecap="round" opacity="${up >= 3 && lit.size ? .45 : .8}"/>`;
          if (up >= 1) l.decs.forEach(d => {
            const xx = X(d.at), opts = d.opts.filter(o => show === 'all' || o.v === show), n = d.opts.length, reach = laneH * 1.05;
            let g = `<g class="fo-tree" data-x="${xx.toFixed(1)}" opacity="${dim(d.id)}"><title>${K.esc(`${d.ask} (${d.opts.length} options${d.origin === 'reconstructed' ? ', written afterwards from notes' : ''})`)}</title>`;
            opts.forEach(o => {
              const k = d.opts.indexOf(o), a = (-150 + (n === 1 ? 60 : 120 * k / (n - 1))) * Math.PI / 180, len = reach * (.38 + .124 * o.depth);
              const ex = xx + Math.cos(a) * len * .8, ey = y + Math.sin(a) * len, cx = xx + Math.cos(a) * len * .1, cy = y + Math.sin(a) * len * .7;
              const c = VC[o.v], w = o.v === 'chosen' ? 2.4 : o.v === 'saved' ? 1.7 : 1.1, hot = show === 'saved' && o.v === 'saved';
              g += `<path d="M${xx.toFixed(1)} ${y.toFixed(1)} Q${cx.toFixed(1)} ${cy.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}" fill="none" stroke="${c}" stroke-width="${hot ? 2.2 : w}" stroke-linecap="round"${o.v === 'saved' ? ' stroke-dasharray="3 2.2"' : o.v === 'dropped' ? ' stroke-dasharray="1 2.4"' : ''}/>`;
              g += o.v === 'saved' ? `<circle cx="${ex.toFixed(1)}" cy="${ey.toFixed(1)}" r="2.4" fill="var(--panel)" stroke="${c}" stroke-width="1.4"/>` : o.v === 'chosen' ? `<circle cx="${ex.toFixed(1)}" cy="${ey.toFixed(1)}" r="2.3" fill="${c}"/>` : '';
            });
            g += `<circle cx="${xx.toFixed(1)}" cy="${y.toFixed(1)}" r="3" fill="${d.origin === 'reconstructed' ? 'var(--panel)' : 'var(--ink2)'}" stroke="var(--ink2)" stroke-width="1.2"/>`;
            if (d.human) g += `<circle cx="${xx.toFixed(1)}" cy="${y.toFixed(1)}" r="5.6" fill="none" stroke="${PICK}" stroke-width="1.5"/>`;
            lanes += g + '</g>';
          });
          // the join: the lane drops into master at its merge, with who checked it and the go
          if (up >= 2) {
            const yy = trunkY;
            joins += `<g class="fo-join" opacity="${up >= 3 && lit.size ? .45 : 1}"><title>${K.esc(`PR ${l.pr} merged ${day(l.mergedT)} ${hm(l.mergedT)} UTC as ${l.commit}${l.checks ? '. Checked: ' + l.checks : ''}${l.go ? '. Our human: “' + l.go + '”' : ''}`)}</title>`
              + `<path d="M${xe.toFixed(1)} ${y.toFixed(1)} C${(xe + 14).toFixed(1)} ${y.toFixed(1)} ${(xe + 4).toFixed(1)} ${yy.toFixed(1)} ${(xe + 14).toFixed(1)} ${yy.toFixed(1)}" fill="none" stroke="var(--ink2)" stroke-width="1.1" opacity=".55"/>`
              + `<path d="M${(xe + 14).toFixed(1)} ${(yy - 4).toFixed(1)} l4 4 l-4 4 l-4 -4z" fill="var(--ink2)"/>`;
            let bx = xe - 4;
            if (l.go) { joins += `<rect x="${(bx - 8).toFixed(1)}" y="${(y - 13).toFixed(1)}" width="9" height="7" rx="2" fill="${PICK}"/><path d="M${(bx - 6).toFixed(1)} ${(y - 6).toFixed(1)} l0 3 l3 -3z" fill="${PICK}"/>`; bx -= 12; }
            if (l.checks) joins += `<circle cx="${(bx - 4).toFixed(1)}" cy="${(y - 9).toFixed(1)}" r="4.3" fill="${CHECK}"/><path d="M${(bx - 6).toFixed(1)} ${(y - 9).toFixed(1)} l1.6 1.7 l3 -3.3" fill="none" stroke="#fff" stroke-width="1.3"/>`;
            joins += '</g>';
          }
        });
        // the lookahead trees: sealed forecasts of likely next asks, walked a few levels deep before the work, drawn faint and pointing forward
        if (AH) {
          const gy = yT + G / 2 + 2, dx = narrow ? 12 : 20;
          labels += S.text(K, m, gy - 2, 'Lookahead', {px, w: 700, c: 'var(--ink2)'}) + (narrow ? '' : S.text(K, m, gy + 11, 'sealed forecasts, walked', {px: 9.5, w: 500, c: 'var(--muted)'}));
          let ghost = `<g class="fo-ahead">`;
          // each tree's root sits at its seal time; when two would overlap, the earlier one steps left, so time still runs forward
          let left = 1e9; const rootX = new Map(), span = tr => Math.max(Math.max(...tr.nodes.map(n => n.depth)) * dx, narrow ? 40 : 118);
          AH.trees.slice().sort((a, b) => t(b.sealed) - t(a.sealed)).forEach(tr => { const xr = Math.min(X(t(tr.sealed)), left - span(tr) - 26); left = xr; rootX.set(tr.tree, xr); });
          AH.trees.forEach(tr => {
            const xr = rootX.get(tr.tree); rootX.set(tr.tree, xr);
            const kids = id => tr.nodes.filter(n => n.parent === id), pos = new Map();
            // lay the tree out sideways: depth goes right, leaves share the band's height in order
            let leaf = 0; const nLeaves = tr.nodes.filter(n => !kids(n.id).length).length;
            const place = n => { const ks = kids(n.id); if (!ks.length) { pos.set(n.id, (leaf++ + .5) / nLeaves); return pos.get(n.id); } const v = ks.map(place).reduce((a, b) => a + b, 0) / ks.length; pos.set(n.id, v); return v; };
            const rootN = tr.nodes.find(n => !n.parent); place(rootN);
            const P = n => [xr + n.depth * dx, yT + 8 + pos.get(n.id) * (G - 16)];
            tr.nodes.filter(n => n.parent).forEach(n => { const par = tr.nodes.find(q => q.id === n.parent); if (!par) return; const [x1_, y1_] = P(par), [x2, y2] = P(n);
              ghost += `<path d="M${x1_.toFixed(1)} ${y1_.toFixed(1)} C${(x1_ + dx * .6).toFixed(1)} ${y1_.toFixed(1)} ${(x2 - dx * .6).toFixed(1)} ${y2.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="var(--ink2)" stroke-width="${(.6 + n.p * 4).toFixed(2)}" opacity="${n.walked ? .55 : .2}"><title>${K.esc(`p ${n.p}: ${n.ask}${n.walked ? ' (walked)' : ' (forecast only)'}`)}</title></path>`;
              if (n.late) ghost += `<path d="M${x2.toFixed(1)} ${(y2 - 3.5).toFixed(1)} l3 3.5 l-3 3.5 l-3 -3.5z" fill="#b7791f" opacity=".9"><title>${K.esc(`${n.late} late ${n.late === 1 ? 'find' : 'finds'}: no forecast above it saw ${n.late === 1 ? 'it' : 'them'} coming`)}</title></path>`; });
            const [rx, ry] = P(rootN);
            ghost += `<circle cx="${rx.toFixed(1)}" cy="${ry.toFixed(1)}" r="3" fill="var(--panel)" stroke="var(--ink2)" stroke-width="1.2"/>` + (narrow ? '' : S.text(K, rx - 2, yT + 4, `${tr.tree === 'studio' ? 'Studio' : 'Groovy'}: ${tr.nodes.length} asks, ${tr.late} late`, {px: 9.5, w: 650, c: 'var(--muted)'}));
          });
          // a find that started a slice: from the tree's root to the lane it started
          (AH.links || []).filter(l => l.found).forEach(l => { const tr = AH.trees.find(q => q.tree === l.tree), i = F.lanes.findIndex(q => q.lane === l.lane); if (!tr || i < 0) return;
            const xa = rootX.get(tr.tree) + 3 * dx, ya = yT + G - 6, xb = X(F.lanes[i].start), yb = yL(i) - 4;
            ghost += `<path class="fo-arc" d="M${xa.toFixed(1)} ${ya.toFixed(1)} C${xa.toFixed(1)} ${(ya + 60).toFixed(1)} ${(xb - 40).toFixed(1)} ${yb.toFixed(1)} ${(xb - 6).toFixed(1)} ${yb.toFixed(1)}" fill="none" stroke="#b7791f" stroke-width="1.4" stroke-dasharray="2 3" marker-end="url(#${uid}a)"><title>${K.esc(`A late find on the lookahead walk started this slice: “${l.said}”`)}</title></path>`; });
          lanes = ghost + '</g>' + lanes;
        }
        s += labels + `<g clip-path="url(#${uid}c)">${lanes}</g>`;
        if (up >= 2) {
          s += `<g class="fo-trunk"><line x1="${x0}" x2="${x1 + 18}" y1="${trunkY}" y2="${trunkY}" stroke="var(--ink)" stroke-width="3" stroke-linecap="round"/>`
            + S.text(K, m, trunkY + 4, 'master', {px: px + 1, w: 800, c: 'var(--ink)'})
            + S.text(K, x0, trunkY + 18, narrow ? 'what every later step starts from' : `what every later step starts from: the code, and all ${F.decs.length} trees with it`, {px: 10.5, w: 600, c: 'var(--muted)'}) + joins + '</g>';
        }
        // later steps: roads that came back, and saved roads whose condition names a slice that has since joined
        let later = '', cardSvg = '';
        if (up >= 3) {
          backs.forEach(d => {
            const i = F.lanes.indexOf(d.lane), y = yL(i), xa = X(d.at), xb = X(d.back.at), top = y - laneH * .9;
            later += `<g class="fo-later"><path d="M${xa.toFixed(1)} ${(y - 6).toFixed(1)} C${xa.toFixed(1)} ${top.toFixed(1)} ${xb.toFixed(1)} ${top.toFixed(1)} ${xb.toFixed(1)} ${(y - 6).toFixed(1)}" fill="none" stroke="${PICK}" stroke-width="1.8" marker-end="url(#${uid}p)" class="fo-arc"/>`
              + `<circle cx="${xb.toFixed(1)}" cy="${y.toFixed(1)}" r="4" fill="${PICK}"/></g>`;
          });
          waits.forEach(w => {
            const i = F.lanes.indexOf(w.d.lane), j = F.lanes.indexOf(w.to), xa = X(w.d.at), ya = yL(i) - 4, xb = X(w.to.mergedT), yb = yL(j);
            later += `<g class="fo-later"><path d="M${xa.toFixed(1)} ${ya.toFixed(1)} C${(xa + 30).toFixed(1)} ${ya.toFixed(1)} ${(xb - 30).toFixed(1)} ${yb.toFixed(1)} ${(xb - 6).toFixed(1)} ${yb.toFixed(1)}" fill="none" stroke="#b7791f" stroke-width="1.6" stroke-dasharray="4 3" marker-end="url(#${uid}a)" class="fo-arc"/>`
              + `<circle cx="${xb.toFixed(1)}" cy="${yb.toFixed(1)}" r="6" fill="none" stroke="#b7791f" stroke-width="1.6">${S.reduced(K) ? '' : '<animate attributeName="r" values="6;10;6" dur="1.8s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;.35;1" dur="1.8s" repeatCount="indefinite"/>'}</circle></g>`;
          });
          // the cards: what the later step found, in words
          if (!narrow) {
            const cards = [];
            if (which !== 'picked') { const by = new Map(); waits.forEach(w => { const k = w.to.lane; by.set(k, (by.get(k) || []).concat(w)); });
              by.forEach(ws => cards.push({c: '#b7791f', h: `Ready to look again: ${ws[0].to.title} has joined`, b: `${ws[0].d.lane.title} saved ${ws.map(w => w.o.id).join(' and ')} until “${ws[0].said}”. That slice joined master ${day(ws[0].to.mergedT)} (PR ${ws[0].to.pr}).`})); }
            if (which !== 'waiting') backs.slice().sort((x, y) => (y.back.by === 'person') - (x.back.by === 'person')).forEach(d => cards.push({c: PICK, h: `Changed road: ${d.ask}`, b: `${d.back.from.label} was taken first; ${d.back.by === 'person' ? 'our human picked' : 'the slice switched to'} ${d.back.to.label} ${gap(d.back.at - d.at)} later.`}));
            const cy0 = trunkY + 40, n = Math.min(cards.length, 5), cw = (W - 2 * m - (n - 1) * 10) / Math.max(1, n);
            cards.slice(0, 5).forEach((c, k) => {
              const cx = m + k * (cw + 10), hl = S.wrap(c.h, cw - 26, 11.5 * 1.12).slice(0, 3), bl = S.wrap(c.b, cw - 26, 10.5 * 1.12).slice(0, 9 - hl.length);   // room fonts can run wider than the default: wrap with room to spare
              cardSvg += `<g class="fo-card"><rect x="${cx.toFixed(1)}" y="${cy0}" width="${cw.toFixed(1)}" height="${cardsH - 22}" rx="10" fill="var(--panel)" stroke="${c.c}" stroke-width="1.5"/><rect x="${cx.toFixed(1)}" y="${cy0 + 8}" width="4" height="${cardsH - 38}" rx="2" fill="${c.c}"/>`
                + hl.map((h, q) => S.text(K, cx + 13, cy0 + 20 + q * 14, h, {px: 11.5, w: 750, c: 'var(--ink)'})).join('')
                + bl.map((b, q) => S.text(K, cx + 13, cy0 + 24 + hl.length * 14 + q * 13, b, {px: 10.5, w: 500, c: 'var(--ink2)'})).join('') + '</g>';
            });
          }
          s += later + cardSvg;
        }
        // the key
        const ky = H - 32, items = [['taken', VC.chosen, 'line'], ['saved, with a reason to come back', VC.saved, 'dash'], ['kept as data', VC.data, 'line'], ['dropped', VC.dropped, 'dots'], ['still open', VC.open, 'line'], ['our human picked', PICK, 'ring']]
          .concat(up >= 2 ? [['checked by another family', CHECK, 'dot'], ['our human said go', PICK, 'box']] : []);
        let kx = m, ky2 = ky; s += S.text(K, kx, ky - 16, up >= 1 ? (narrow ? 'Longer branch: the option went further.' : 'Longer branch: the option went further (named to shipped). Hollow stem: written later from notes.') : 'Each lane runs from a slice’s first recorded decision to the moment it joined master.', {px: 10.5, w: 500, c: 'var(--muted)'});
        if (up >= 1) for (const [label, c, kind] of items) {
          const w = 22 + label.length * 6.6; if (kx + w > W - m && kx > m) { kx = m; ky2 += 17; }
          const mk = kind === 'ring' ? `<circle cx="${kx + 6}" cy="${ky2 - 4}" r="5" fill="none" stroke="${c}" stroke-width="1.5"/>` : kind === 'dot' ? `<circle cx="${kx + 6}" cy="${ky2 - 4}" r="4.3" fill="${c}"/>` : kind === 'box' ? `<rect x="${kx + 1}" y="${ky2 - 8}" width="10" height="7" rx="2" fill="${c}"/>`
            : `<line x1="${kx}" x2="${kx + 13}" y1="${ky2 - 4}" y2="${ky2 - 4}" stroke="${c}" stroke-width="2.2"${kind === 'dash' ? ' stroke-dasharray="3 2"' : kind === 'dots' ? ' stroke-dasharray="1 2.4" stroke-linecap="round"' : ''}/>`;
          s += mk + S.text(K, kx + 18, ky2, label, {px: 10.5, w: 500, c: 'var(--ink2)'}); kx += w + 6;
        }
        K.mount(svg, s);
        svg.setAttribute('role', 'img');
        svg.setAttribute('aria-label', caption + '. ' + (up >= 1 ? `Each decision is a small tree on its slice's lane; branches are options, solid blue for taken, dashed orange for saved, grey for kept as data, dotted for dropped.` : ''));
        svg._geo = {x0, x1, W};
        apply(svg);
      });
      // build it: the lanes grow from the left, the trees appear as the edge passes them, then the joins and the later arcs
      function apply(svg) {
        const g = svg._geo; if (!g) return;
        const P = S.clamp, e = S.ease, grow = e(P(prog / .62)), edge = g.x0 + (g.x1 - g.x0 + 40) * grow;
        const c = svg.querySelector('.fo-clip'); if (c) c.setAttribute('width', prog >= 1 ? g.W : edge);
        svg.querySelectorAll('.fo-tree').forEach(n => { const x = +n.dataset.x; n.style.opacity = prog >= 1 ? '' : String(P((edge - x) / 30) * (+n.getAttribute('opacity') || 1)); });
        svg.querySelectorAll('.fo-trunk').forEach(n => { n.style.opacity = prog >= 1 ? '' : String(P((prog - .6) / .12)); });
        svg.querySelectorAll('.fo-later').forEach(n => { n.style.opacity = prog >= 1 ? '' : String(P((prog - .78) / .08)); });
        svg.querySelectorAll('.fo-arc').forEach(n => { const L = n.getTotalLength ? n.getTotalLength() : 0; if (!L) return; const q = P((prog - .78) / .14); n.style.strokeDasharray = prog >= 1 ? '' : `${L} ${L}`; n.style.strokeDashoffset = prog >= 1 ? '' : String(L * (1 - q)); });
        svg.querySelectorAll('.fo-card').forEach((n, k) => { n.style.opacity = prog >= 1 ? '' : String(P((prog - .88 - k * .02) / .06)); });
      }
      const play = () => { if (cancel) cancel(); cancel = S.animate(6400, p => { prog = p; apply(svg); }, () => { prog = 1; apply(svg); }); };
      S.replayButton(el, K, play);
      const sig = r.story.upto + '|' + r.axis.as, was = S.last[this.id]; S.last[this.id] = sig;
      if (!S.reduced(K) && was !== sig) play();
    },
  });
})();
