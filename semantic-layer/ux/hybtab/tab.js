// SPDX-License-Identifier: Apache-2.0
// The Hybrids tab in DERPYBase Studio: the hybrids workbench (hybrids/studio.js) mounted on Studio's own claims.
//
// Runs after hybrids/kit.js, the forms, plan.js, studio.js and studio_rows.js, and after app.html's script. Nothing is
// computed a new way: HStudioRows.fromModel(M, state.cutoff) turns the page's model into the rows the kit draws, so the
// caption on a scatter ("21 providers, 79 links") is counted from the rows of the cutoff in the header, never typed.
//
// HYBTAB.mount()          lazily mounts the workbench the first time the tab opens; when the cutoff has changed since,
//                         rebuilds it on the new rows and keeps the form that was open. app.html calls this from renderAll.
// HYBTAB.kit()            the kit initialised on the current cutoff's rows (without mounting anything), for the prompt router.
// HYBTAB.plan(ask)        HPlan.plan on the current rows, with no side effects: {form, recipe, steps, why}.
// HYBTAB.runPlan(plan, ask)  what the AI box does for a routed hybrid ask: open the tab, say so in Studio's log, and
//                         replay the plan there piece by piece.
// HYBTAB.state            {K, bench, cutoff, builds}  (builds counts mounts, so a test can see a rebuild).
'use strict';
(function () {
  if (typeof state === 'undefined' || !window.HStudio || !window.HStudioRows || !window.HK) return;
  const T = window.HYBTAB = {state: {K: null, bench: null, cutoff: null, builds: 0}};
  const ID = 'hybrids';

  // The kit is one object that HK.init refills, so it is rebuilt only when the cutoff changes.
  let kitFor = null;
  function kit() {
    const cut = state.cutoff;
    if (T.state.K && kitFor === cut) return T.state.K;
    const K = HK.init(HStudioRows.fromModel(M, cut));
    // scene forms read the repo's pipeline counts, clips and figures, inlined by embed.py from hybrids/build.py
    K.PIPE = window.PIPE; K.HD = window.HD; K.TWO = window.TWO; K.EXPL = window.EXPL; K.WORLDS = window.WORLDS; K.PROC = window.PROC;
    T.state.K = K; kitFor = cut;
    return K;
  }
  T.kit = kit;
  T.plan = ask => HPlan.plan(ask, HYBRIDS, kit(), null);

  function mount() {
    const host = document.getElementById('hybmount');
    if (!host) return null;
    const S = T.state;
    if (S.bench && S.cutoff === state.cutoff) return S;
    const keep = S.bench && S.bench.form ? S.bench.form() :'opus-scatter-net';   // a rebuild keeps the open form
    let K;
    try { K = kit(); } catch (e) { host.replaceChildren(Object.assign(document.createElement('div'), {className: 'hyb-err', textContent: 'The Hybrids tab needs claim rows at this cutoff: ' + (e && e.message || e)})); return null; }
    const wrap = document.createElement('div'); wrap.className = 'hyb-wrap';
    const top = document.createElement('div'); top.className = 'hyb-top';
    const h = document.createElement('h2'); h.textContent = 'Hybrids'; const tag = document.createElement('span'); tag.className = 'hyb-tag'; tag.textContent = 'network and chart in one view'; h.appendChild(tag);
    const lede = document.createElement('p'); lede.className = 'hyb-lede';
    lede.textContent = 'Each form puts a network and an ordinary chart in the same space. Pick a form, click any piece of its sentence to change it, or describe the view you want and watch the pieces snap in. It draws from this page’s own claims.';
    top.append(h, lede);
    const mountEl = document.createElement('div'); mountEl.id = 'hybstudio';
    const asof = document.createElement('p'); asof.className = 'hyb-asof'; asof.id = 'hybasof';
    asof.textContent = `Claims as of ${state.cutoff}: ${K.R.filter(r => !r.held).length} settled chains and ${K.R.filter(r => r.held).length} held, voids dropped. Held chains are never counted as paid. Change “As of” in the header and this view is drawn again.`;
    wrap.append(top, mountEl, asof);
    [S.tuck, S.bench && S.bench.tuck].forEach(t => t && t.dispose());   // a rebuild drops the old parts' Esc and click hooks
    host.replaceChildren(wrap);
    try {
      S.bench = HStudio.mount(mountEl, {K, hybrids: HYBRIDS, start: keep});
      S.cutoff = state.cutoff; S.builds++;
      // the tab's own intro waits in a chip beside its heading (hybrids/tuck.csv, scope tab)
      if (window.TUCK) S.tuck = TUCK.parts(wrap, (window.HTUCK || []).filter(r => r.scope === 'tab'), {bare: true});
    } catch (e) {
      S.bench = null; S.cutoff = null;
      mountEl.replaceChildren(Object.assign(document.createElement('div'), {className: 'hyb-err', textContent: 'The Hybrids workbench failed to load: ' + (e && e.message || e)}));
      console.error(e);
    }
    return S;
  }
  T.mount = mount;

  // ------------------------------------------------------------ the AI box: a routed hybrid ask
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  async function runPlan(plan, ask) {
    const hy = plan.hybrid, log = document.getElementById('agentlog');
    AG.running = true; AG.stop = false;
    const say = [{say: plan.preface && plan.preface[0] || `This is a hybrid form, so it opens on the Hybrids tab.`}]
      .concat(hy.steps.filter(s => s.say && s.op !== 'note').map(s => ({say: s.say})), hy.steps.filter(s => s.op === 'note').map(s => ({say: s.say})));
    log.classList.add('on');
    log.innerHTML = `<div class="hd"><b>AI is building “${esc(plan.title)}” on the Hybrids tab</b><span class="small" style="color:#9a9ab0">${say.length} steps</span><button id="agstop">Stop</button></div>`
      + `<div class="small" style="color:#9a9ab0;margin-bottom:4px">Planned in the page from your words, with no language model. The same pieces you click are the ones it moves.</div><div id="agsteps"></div>`;
    document.getElementById('agstop').onclick = () => { AG.stop = true; };
    document.getElementById('agsteps').insertAdjacentHTML('beforeend', say.map((st, i) => `<div class="st now"><span class="n">${i + 1}</span><span>${esc(st.say)}</span></div>`).join(''));
    log.scrollTop = log.scrollHeight;
    try {
      switchTab(ID);
      const S = mount();
      if (S && S.bench) {
        const done = S.bench.ask(ask);
        const watch = setInterval(() => { if (AG.stop) { const b = document.querySelector('#hybstudio .hs-board'); b && b.click(); } }, 60);
        try { await done; } finally { clearInterval(watch); }
      }
    } finally {
      AG.running = false;
      document.getElementById('agsteps').insertAdjacentHTML('beforeend', `<div class="st"><span class="n">✓</span><span>${AG.stop ? 'Stopped. The view is on the Hybrids tab as far as it got.' : 'Done. The pieces above are the ones on the board: click any to change it.'}</span></div>`);
      log.scrollTop = log.scrollHeight;
      if (AG.next != null) { const nx = AG.next; AG.next = null; AG.stop = false; setTimeout(() => runAgent(nx), 400); }
      else setTimeout(() => log.classList.toggle('on', false), 9000);
    }
  }
  T.runPlan = runPlan;

  // The AI box calls runAgent by name. A plan that carries a hybrid opens the Hybrids tab; every other plan, a replay or a
  // build already running goes to Studio's own runAgent unchanged.
  if (typeof runAgent === 'function' && typeof agentPlan === 'function') {
    const base = runAgent;
    runAgent = function (ask, replay) {
      if (replay || AG.running) return base(ask, replay);
      const plan = agentPlan(ask || 'cost and utilization overview');
      return plan && plan.hybrid ? runPlan(plan, ask) : base(ask, replay);
    };
  }
  // ------------------------------------------------------------ Ctrl K: every form, every part that tucks, both looks, and
  // the forest's facts (each slice and each decision, by name, PR, option or quote), so nothing tucked is ever lost
  function open(id) { switchTab(ID); const S = mount(); if (S && S.bench && id && S.bench.form() !== id) S.bench.select(id); return S; }
  function light(fact) { open('scene-forest'); setTimeout(() => { const c = document.querySelector('#hybstudio .hs-canvas'); if (c && c.__forest) c.__forest.light(fact); }, 250); }
  window.CMDS = window.CMDS || [];
  window.CMDS.push(() => {
    const out = [], when = ms => new Date(ms).toISOString().slice(0, 10);
    HYBRIDS.forEach(h => out.push({k: 'Hybrid', t: `Open ${h.title}`, d: 'a form on the Hybrids tab', w: h.id, run: () => open(h.id)}));
    (window.HTUCK || []).forEach(r => out.push({k: 'Show', t: `${r.title} (Hybrids)`, d: r.why, w: r.part + ' ' + r.chip, run: () => {
      const S = r.scope === 'forest' ? open('scene-forest') : open(); if (!S || !S.bench) return;
      setTimeout(() => { const c = document.querySelector('#hybstudio .hs-canvas'), t = r.scope === 'tab' ? S.tuck : r.scope === 'forest' ? c && c.__forest && c.__forest.tuck : S.bench.tuck; t && t.pop(r.part, true); }, 60); }}));
    (window.HTUCK_LOOKS || []).forEach(L => out.push({k: 'Look', t: `Hybrids look: ${L.title}`, d: L.about, run: () => { const S = open(); S && S.bench && S.bench.setLook(L.look); }}));
    const f = HYBRIDS.find(h => h.id === 'scene-forest'), K = T.state.K || (window.PROC && {PROC: window.PROC});
    if (f && f.facts && K && K.PROC) {
      const F = f.facts(K.PROC);
      F.lanes.forEach(l => out.push({k: 'Fact', t: `Slice: ${l.title}`, d: `PR ${l.pr}, ${l.decs.length} ${l.decs.length === 1 ? 'tree' : 'trees'}, joined master ${when(l.mergedT)}${l.checks ? ', checked: ' + l.checks : ''}${l.go ? ', our human: “' + l.go + '”' : ''}`,
        w: `${l.lane} ${l.family || ''} ${l.commit || ''}`, run: () => light('lane:' + l.lane)}));
      F.decs.forEach(d => { const taken = d.opts.filter(o => o.v === 'chosen').map(o => o.label), saved = d.opts.filter(o => o.v === 'saved');
        out.push({k: 'Fact', t: `Decision: ${d.ask}`, d: `${d.lane.title}: ${d.opts.length} options${taken.length ? ', took ' + taken.join(', ') : ''}${saved.length ? ', saved ' + saved.length : ''}${d.back ? ', changed road later' : ''}`,
          w: `fork:${d.id} ${d.opts.map(o => o.id + ' ' + o.label + ' ' + o.revisit).join(' ')}`, run: () => light(d.id)}); });
    }
    return out;
  });

  // #hybrids in the link: the page's first switchTab ran before this script, so mount now
  if (state.tab === ID) mount();
})();
