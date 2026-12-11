// Homes and agents inside Studio. One card in Build's "Start from a source" picker (ADAPT.source.add); picking it turns
// Build into the homes workspace (ADAPT.kit) made from kit.csv: the village in the middle, who's-this on the left, and
// two trees in the dock (what happens next, and how this view was decided). Everything drawn is read from
// window.HOMES, the rows studio.py gathers. The page code only lays the rows out; it decides nothing.
(function(){
'use strict';
const A = window.ADAPT, H = window.HOMES;
if (!A || !A.source || !A.kit || !H) return;
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const calm = () => !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
const play = (n, el) => { try { window.FEEL && FEEL.play && FEEL.play(n, el ? {el} : undefined); } catch (e) {} };
const say = t => { try { A.say(t); } catch (e) {} };
const by = (list, k, v) => list.filter(x => x[k] === v);
const home = id => H.homes.find(h => h.home === id) || {};
const route = (h, p) => H.grid.find(g => g.home === h && g.profile === p) || {};
const routeRow = r => H.routes.find(x => x.route === r) || {};
const lum = c => { const m = String(c).match(/\d+(\.\d+)?/g); if (!m) return 1; const [r, g, b] = m.map(Number); return (0.299 * r + 0.587 * g + 0.114 * b) / 255; };
const dark = () => lum(getComputedStyle(document.body).backgroundColor) < 0.45;
const col = h => { const p = H.palette.find(x => x.community === h) || {}; return (dark() ? p.dark : p.light) || '#64748b'; };
const SVGNS = 'http://www.w3.org/2000/svg';
const st = {profile: (H.profiles.find(p => p.profile === 'big') || H.profiles[0]).profile, lens: H.lenses[0].lens, agents: 'free', pick: {kind: 'home', id: 'hearth'}};
const els = {};

// ---------------------------------------------------------------- the kit, from kit.csv
const K = H.kit, ws = K.find(r => r.row === 'workspace');
const ROWS = {
  kit: 'homes',
  workspaces: [{workspace: ws.id, title: ws.title, about: ws.about, main: (K.find(r => r.row === 'panel' && r.area === 'main') || {}).id}],
  panels: K.filter(r => r.row === 'panel').map(r => ({panel: r.id, title: r.title, area: r.area, order: r.order, shown: r.shown, about: r.about})),
  tools: K.filter(r => r.row === 'tool').map(r => ({tool: r.id, title: r.title, icon: r.icon, kind: r.kind, about: r.about})),
  rules: K.filter(r => r.row === 'rule').map(r => ({rule: r.id, when: r.when, op: 'add', tools: r.tools, place: r.place, weight: r.weight, reason: r.about}))
};
const AGENTS = [['resident', 'Residents'], ['free', 'Residents and free agents'], ['all', 'Everyone, companions too']];

// ---------------------------------------------------------------- the village
// The Green is the square everyone meets in, so it stands in the middle; the other homes keep homes.csv's order round it.
const W = 900, Hh = 640, CX = W / 2, CY = Hh / 2 + 6, RING = 215;
function layout(){
  const ring = H.homes.filter(h => h.home !== 'green'), pos = {green: [CX, CY]};
  ring.forEach((h, i) => { const a = -Math.PI / 2 + i * 2 * Math.PI / ring.length; pos[h.home] = [CX + RING * Math.cos(a), CY + RING * Math.sin(a) * 0.86]; });
  return pos;
}
function people(h){
  const m = by(H.members, 'community', h).filter(x => st.agents !== 'resident' || x.kind === 'resident');
  const c = st.agents === 'all' ? by(H.companions, 'community', h).map(x => Object.assign({kind: 'companion'}, x)) : [];
  return m.concat(c);
}
function wrap(t, n){ const out = []; let line = ''; String(t).split(' ').forEach(w => { if ((line + ' ' + w).trim().length > n){ out.push(line.trim()); line = w; } else line += ' ' + w; }); if (line.trim()) out.push(line.trim()); return out.slice(0, 3); }
function lensText(h){
  if (st.lens === 'craft') return wrap(home(h).question, 22);
  if (st.lens === 'game'){ const sys = (H.systems.find(s => s.status === 'active') || {}).system; const a = H.archetypes.find(x => x.home === h && x.system === sys && x.kind === 'class'); if (!a) return ['no archetype yet']; const m = a.value.match(/^(.*?)\s*\((.*)\)$/); return m ? [m[1], m[2], a.status] : [a.value, a.status]; }
  const r = route(h, st.profile), rr = routeRow(r.route); return [`${rr.glyph} ${rr.label}`];
}
function drawVillage(){
  const el = els.village; if (!el) return;
  const pos = layout(), still = calm();
  const svg = `<svg class="hv-svg" viewBox="0 0 ${W} ${Hh}" role="group" aria-label="The seven homes and their agents">
    <defs><radialGradient id="hvglow"><stop offset="0" stop-color="currentColor" stop-opacity=".18"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></radialGradient></defs>
    <g class="hv-lines">${flows(pos)}</g>
    ${H.homes.map((h, i) => homeG(h, pos[h.home], i)).join('')}
  </svg>`;
  el.querySelector('.hv-stage').innerHTML = svg;
  el.querySelector('.hv-stage').classList.toggle('hv-still', still);
  legend();
}
function flows(pos){
  // who speaks for whom: Hearth's lines to the homes it interprets for, the cloud's to the homes it carries
  if (st.lens !== 'voices') return H.homes.filter(h => h.home !== 'green').map(h => { const [x, y] = pos[h.home]; return `<line class="hv-spoke" x1="${CX}" y1="${CY}" x2="${x}" y2="${y}"/>`; }).join('');
  const out = [], [hx, hy] = pos.hearth;
  H.homes.forEach(h => {
    if (h.home === 'hearth') return; const r = route(h.home, st.profile), [x, y] = pos[h.home];
    if (r.route === 'hearth'){ const mx = (hx + x) / 2 + (CY - (hy + y) / 2) * 0.25, my = (hy + y) / 2 + ((hx + x) / 2 - CX) * 0.25; out.push(`<path class="hv-flow" style="--c:${col('hearth')}" d="M${hx},${hy} Q${mx},${my} ${x},${y}"><title>Hearth interprets for ${esc(h.home_name)} on ${esc(st.profile)}</title></path>`); }
    if (r.route === 'cloud') out.push(`<path class="hv-flow hv-cloudflow" d="M${CX},34 L${x},${y}"><title>The one cloud agent interprets for ${esc(h.home_name)}</title></path>`);
  });
  if (H.grid.some(g => g.profile === st.profile && g.route === 'cloud')) out.push(`<g class="hv-cloud"><text x="${CX}" y="30" text-anchor="middle">☁ one cloud agent</text></g>`);
  return out.join('');
}
function homeG(h, [x, y], i){
  const id = h.home, c = col(id), r = route(id, st.profile), rr = routeRow(r.route), ppl = people(id), on = st.pick.id === id || (st.pick.kind === 'agent' && (H.members.concat(H.companions).find(m => m.id === st.pick.id) || {}).community === id);
  const R = id === 'green' ? 40 : 34;
  const dots = ppl.map((m, j) => {
    const a = -Math.PI / 2 + (j + 0.5) * 2 * Math.PI / Math.max(ppl.length, 1), rad = m.kind === 'companion' ? R + 34 : R + 20, px = x + rad * Math.cos(a), py = y + rad * Math.sin(a);
    const cls = m.kind === 'companion' ? 'hv-comp' : m.kind === 'free-agent' ? 'hv-free' : 'hv-res', sel = st.pick.kind === 'agent' && st.pick.id === m.id;
    const shape = m.kind === 'companion' ? `<rect x="${px - 4}" y="${py - 4}" width="8" height="8" transform="rotate(45 ${px} ${py})"/>` : `<circle cx="${px}" cy="${py}" r="${sel ? 8 : 6}"/>`;
    return `<g class="hv-dot ${cls}${sel ? ' on' : ''}" data-hvagent="${esc(m.id)}" style="--c:${c}"><title>${esc(m.name)}: ${esc(m.role || m.what || '')}</title>${shape}</g>`;
  }).join('');
  // the lens label sits outside the ring, away from the Green, so labels never pile up in the middle
  const dx = x - CX, dy = y - CY, dl = Math.hypot(dx, dy) || 1, ux = id === 'green' ? 0 : dx / dl, uy = id === 'green' ? 1 : dy / dl, off = R + (st.agents === 'all' ? 46 : 32);
  const gy = id === 'green' ? -1 : uy, side = Math.abs(ux) > 0.5, anchor = side ? (ux > 0 ? 'start' : 'end') : 'middle';
  const lx = x + ux * (off + (side ? 4 : 0)), ly = y + gy * (off + (id === 'green' ? 8 : 0)) + (gy < -0.3 ? -26 : gy > 0.3 ? 10 : -6);
  const lines = lensText(id).map((t, k) => `<tspan x="${lx}" dy="${k ? 15 : 0}"${k ? ' class="hv-lens2"' : ''}>${esc(t)}</tspan>`).join('');
  const halo = st.lens === 'voices' ? `<circle class="hv-halo hv-r-${esc(r.route)}" cx="${x}" cy="${y}" r="${R + 9}" stroke="${c}" stroke-dasharray="${esc(rr.dash || '')}"/>` : '';
  return `<g class="hv-home${on ? ' on' : ''}" data-hvhome="${esc(id)}" tabindex="0" role="button" aria-pressed="${on}" style="--c:${c};--i:${i};transform-origin:${x}px ${y}px"
      aria-label="${esc(h.home_name)} (${esc(id)}): ${esc(h.question)} ${ppl.length} shown. ${esc(rr.label)} on ${esc(st.profile)}">
    <circle class="hv-glow" cx="${x}" cy="${y}" r="${R + 30}" fill="url(#hvglow)" style="color:${c}"/>
    ${halo}<circle class="hv-disc" cx="${x}" cy="${y}" r="${R}"/>
    <text class="hv-name" x="${x}" y="${y - 2}" text-anchor="middle">${esc(h.home_name)}</text>
    <text class="hv-sub" x="${x}" y="${y + 14}" text-anchor="middle">${esc(id)} · ${by(H.members, 'community', id).length}</text>
    ${dots}
    <text class="hv-lens" x="${lx}" y="${ly}" text-anchor="${anchor}">${lines}</text>
  </g>`;
}
function legend(){
  const l = els.village && els.village.querySelector('.hv-legend'); if (!l) return;
  const lens = H.lenses.find(x => x.lens === st.lens) || {};
  const counts = H.routes.map(r => [r, H.grid.filter(g => g.profile === st.profile && g.route === r.route).length]).filter(([, n]) => n);
  const prof = H.profiles.find(p => p.profile === st.profile) || {};
  l.innerHTML = `<b>${esc(lens.title)}</b> <span>${esc(lens.about)}</span>`
    + (st.lens === 'voices' ? `<div class="hv-chips">${counts.map(([r, n]) => `<span class="hv-chip"><i>${esc(r.glyph)}</i> ${esc(r.label)} <b>${n}</b></span>`).join('')}</div><small>On ${esc(prof.label || st.profile)} (${esc(prof.example || '')}). Routes from voice-grid.csv, folded by routes.csv.</small>` : '')
    + `<div class="hv-chips hv-key"><span class="hv-chip"><svg width="12" height="12"><circle cx="6" cy="6" r="5" class="hv-k-res"/></svg> resident</span><span class="hv-chip"><svg width="12" height="12"><circle cx="6" cy="6" r="4.5" class="hv-k-free"/></svg> free agent</span>${st.agents === 'all' ? '<span class="hv-chip"><svg width="12" height="12"><rect x="2.5" y="2.5" width="7" height="7" transform="rotate(45 6 6)" class="hv-k-comp"/></svg> companion</span>' : ''}</div>`;
}

// ---------------------------------------------------------------- who's this
function chip(t, extra){ return `<span class="hv-chip"${extra || ''}>${t}</span>`; }
function drawCard(){
  const el = els.card; if (!el) return;
  if (st.pick.kind === 'agent'){
    const m = H.members.find(x => x.id === st.pick.id), cp = !m && H.companions.find(x => x.id === st.pick.id), a = m || cp; if (!a) return;
    const h = home(a.community);
    el.innerHTML = `<button type="button" class="adib hv-back" data-hvhome="${esc(a.community)}">← ${esc(h.home_name)}</button>
      <h4 style="--c:${col(a.community)}">${esc(a.name)}</h4>
      <p class="hv-role">${esc(m ? m.role : cp.what)}</p>
      <dl class="hv-dl">${m ? `<dt>Kind</dt><dd>${esc(m.kind)}</dd><dt>Runs on</dt><dd><code>${esc(m.behind)}</code> (${esc(m.maker)}, ${esc(m.tier)})</dd><dt>Stage</dt><dd>${esc(m.stage)}</dd><dt>Licence</dt><dd>${esc(m.licence)} · ${esc(m.lane)}</dd><dt>Why</dt><dd>${esc(m.why)}</dd><dt>Status</dt><dd>${esc(m.status)}</dd>`
        : `<dt>Creature</dt><dd>${esc(cp.creature)}</dd><dt>Stage</dt><dd>${esc(cp.stage)}</dd>`}</dl>
      <small class="hv-src">From ${m ? 'roster.csv' : 'companions.csv'}, row ${esc(a.id)}.</small>`;
    return;
  }
  const id = st.pick.id, h = home(id), mem = by(H.members, 'community', id), cps = by(H.companions, 'community', id), vs = by(H.voices, 'community', id), sf = by(H.self, 'community', id);
  const sys = (H.systems.find(s => s.status === 'active') || {}), arch = H.archetypes.filter(a => a.home === id && a.system === sys.system);
  el.innerHTML = `<h4 style="--c:${col(id)}">${esc(h.home_name)} <small>${esc(id)}</small></h4>
    <p class="hv-q">“${esc(h.question)}”</p><p class="hv-keeps">${esc(h.keeps)}</p>
    <h5>Who can speak, by computer</h5><div class="hv-routes">${H.profiles.map(p => { const r = route(id, p.profile), rr = routeRow(r.route); return `<button type="button" class="hv-rt${p.profile === st.profile ? ' on' : ''}" data-hvprofile="${esc(p.profile)}" title="${esc(rr.about)}${r.evidence ? ' · ' + esc(r.evidence) : ''}${r.note ? ' · ' + esc(r.note) : ''}"><i>${esc(rr.glyph)}</i><span>${esc(p.profile)}</span><small>${esc(rr.label)}${r.model ? ' · ' + esc(r.model) : ''}</small></button>`; }).join('')}</div>
    ${vs.length ? `<h5>Speaker</h5><p>${vs.map(v => `${esc(v.speaker)} <code>${esc(v.model)}</code>${+v.min_gb ? ` on ${esc(v.min_gb)} GB+` : ' everyday'}`).join('<br>')}</p>` : ''}
    ${arch.length ? `<h5>${esc(sys.name)}</h5><p>${arch.map(a => `${esc(a.kind)}: <b>${esc(a.value)}</b> <span class="hv-st hv-st-${esc(a.status)}">${esc(a.status)}</span>`).join('<br>')}</p>` : ''}
    <h5>Members (${mem.length})</h5>${mem.length ? `<div class="hv-mem">${mem.map(m => `<button type="button" class="hv-m${m.kind === 'free-agent' ? ' free' : ''}" data-hvagent="${esc(m.id)}" style="--c:${col(id)}" title="${esc(m.role)}">${esc(m.name)}</button>`).join('')}</div>` : '<p class="hv-empty">None on the roster yet. The charter is here; the people aren’t. A finding, shown as it is.</p>'}
    ${cps.length ? `<h5>Companions (${cps.length})</h5><div class="hv-mem">${cps.map(m => `<button type="button" class="hv-m comp" data-hvagent="${esc(m.id)}" style="--c:${col(id)}" title="${esc(m.what)}">${esc(m.name)}</button>`).join('')}</div>` : ''}
    ${sf.length ? `<h5>Self holdings</h5><p>${sf.length} (${sf.filter(x => x.shared === 'yes').length} shared)</p>` : ''}
    <small class="hv-src">From homes.csv, roster.csv, companions.csv, voices.csv, voice-grid.csv, archetypes.csv, self.csv.</small>`;
}

// ---------------------------------------------------------------- trees
// One question per card: the trunk splits into its branches, each as thick as its probability. A sealed tree shows its
// lock and digest; once an outcome row exists the branch that happened lights and the error shows.
function sealOf(fid){ const i = H.futures.findIndex(f => f.id === fid) + 1; return H.seals.slice().sort((a, b) => a.rows - b.rows).find(s => +s.rows >= i); }
function treeCard(q){
  const kids = H.futures.filter(f => f.parent === q.id), sc = H.scores[q.id], seal = sealOf(q.id), out = H.outcomes.find(o => o.forecast === q.id);
  const n = kids.length, rowH = 34, h = Math.max(n * rowH + 8, 50), x0 = 8, x1 = 120, mid = h / 2;
  const br = kids.map((k, j) => { const y = 4 + rowH * j + rowH / 2, p = +k.p, hit = sc && sc.outcome === k.id, fade = sc && !hit;
    return `<path class="hv-br${hit ? ' hit' : ''}${fade ? ' fade' : ''}" d="M${x0 + 20},${mid} C${x1 - 50},${mid} ${x1 - 60},${y} ${x1},${y}" stroke-width="${(2 + 14 * p).toFixed(1)}" style="--i:${j}"/>
      <text class="hv-p" x="${x1 + 6}" y="${y + 4}">${Math.round(p * 100)}%</text>
      <foreignObject x="${x1 + 44}" y="${y - rowH / 2 + 2}" width="calc(100% - ${x1 + 50}px)" height="${rowH - 2}"><div xmlns="http://www.w3.org/1999/xhtml" class="hv-guess${hit ? ' hit' : ''}">${hit ? '★ ' : ''}${esc(k.guess)}</div></foreignObject>`; }).join('');
  return `<article class="hv-tc">
    <div class="hv-th"><b>${esc(q.guess)}</b><span class="hv-meta">${esc(q.author)} · ${esc(q.method)} guess · horizon: ${esc(q.horizon)}</span></div>
    <svg class="hv-tsvg" viewBox="0 0 640 ${h}" preserveAspectRatio="xMinYMid meet" height="${h}" role="img" aria-label="${esc(q.guess)}: ${kids.map(k => `${Math.round(k.p * 100)}% ${k.guess}`).join('; ')}">
      <circle class="hv-trunk" cx="${x0 + 12}" cy="${mid}" r="7"/>${br}</svg>
    <div class="hv-tf">${seal ? `<span class="hv-seal${seal.ok ? '' : ' bad'}" title="${esc(seal.note)}">🔒 sealed ${esc(seal.sealed_at.slice(5, 16).replace('T', ' '))}Z · <code>${esc(seal.sha256.slice(0, 10))}</code>${seal.ok ? '' : ' · edited after sealing!'}</span>` : '<span class="hv-seal bad">not sealed</span>'}
      ${sc ? `<span class="hv-score">happened: ${esc((kids.find(k => k.id === sc.outcome) || {}).guess)} · error ${sc.error} (0 best, 2 worst)${sc.evidence ? ` · ${esc(sc.evidence)}` : ''}</span>` : out && out.outcome === 'unknown' ? `<span class="hv-open">observed as unknown: ${esc(out.note)}</span>` : '<span class="hv-open">not revealed yet: no outcome row</span>'}</div>
  </article>`;
}
function routeTree(id){
  const h = home(id), rows = H.profiles.map(p => { const r = route(id, p.profile), rr = routeRow(r.route); return `<li class="hv-rl hv-r-${esc(r.route)}"><span>${esc(p.label)}</span><b><i>${esc(rr.glyph)}</i> ${esc(rr.label)}</b><small>${esc(r.evidence || r.note || rr.about)}</small></li>`; }).join('');
  return `<article class="hv-tc"><div class="hv-th"><b>Who speaks for ${esc(h.home_name)} on each kind of computer</b><span class="hv-meta">observed, not forecast: voice-grid.csv folded by routes.csv</span></div><ul class="hv-rlist">${rows}</ul></article>`;
}
function drawTree(){
  const el = els.tree; if (!el) return;
  const id = st.pick.kind === 'home' ? st.pick.id : (H.members.concat(H.companions).find(m => m.id === st.pick.id) || {}).community;
  const qs = H.futures.filter(f => !f.parent && f.tree === 'homes' && f.subject === id);
  el.innerHTML = `<p class="hv-intro">For <b style="color:${col(id)}">${esc(home(id).home_name)}</b>: what we know, then what we expect. Forecasts are sealed before the outcome and scored after (WD-20261210-futures); a missing outcome stays unknown, never a miss.</p>`
    + routeTree(id) + (qs.length ? qs.map(treeCard).join('') : '<p class="hv-empty">No forecasts about this home yet.</p>');
}
function drawProcess(){
  const el = els.process; if (!el) return;
  const qs = H.futures.filter(f => !f.parent && f.tree === 'process'), done = qs.filter(q => H.scores[q.id]);
  const mean = done.length ? (done.reduce((s, q) => s + H.scores[q.id].error, 0) / done.length).toFixed(2) : null;
  el.innerHTML = `<p class="hv-intro">The builder of this view wrote these guesses as rows and sealed them before writing any view code, then revealed them with the build. ${done.length ? `${done.length} of ${qs.length} revealed, mean error ${mean}.` : 'None revealed yet.'}</p>` + qs.map(treeCard).join('');
}
function drawAll(){ drawVillage(); drawCard(); drawTree(); drawProcess(); }

// ---------------------------------------------------------------- picking
function pick(kind, id, el){
  st.pick = {kind, id}; drawAll(); play('tab', el);
  const a = kind === 'agent' ? H.members.concat(H.companions).find(m => m.id === id) : null;
  say(a ? `${a.name}, ${home(a.community).home_name}` : `${home(id).home_name}: ${home(id).question}`);
}
document.addEventListener('click', e => {
  const t = e.target.closest && e.target.closest('[data-hvagent],[data-hvhome],[data-hvprofile]'); if (!t || !t.closest('#admain')) return;
  if (t.dataset.hvagent) return pick('agent', t.dataset.hvagent, t);
  if (t.dataset.hvhome) return pick('home', t.dataset.hvhome, t);
  if (t.dataset.hvprofile){ st.profile = t.dataset.hvprofile; drawAll(); play('snap', t); say(`Routes on ${st.profile}`); }
});
document.addEventListener('keydown', e => {
  const g = e.target.closest && e.target.closest('.hv-home'); if (!g) return;
  if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); pick('home', g.dataset.hvhome, g); focusHome(g.dataset.hvhome); }
  if (/^Arrow/.test(e.key)){ e.preventDefault(); const ids = H.homes.map(h => h.home), i = ids.indexOf(g.dataset.hvhome), d = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : -1; focusHome(ids[(i + d + ids.length) % ids.length]); }
});
function focusHome(id){ const g = els.village && els.village.querySelector(`.hv-home[data-hvhome="${id}"]`); g && g.focus(); }
// a tooltip that follows the pointer over homes and agents (the native title stays for screen readers)
document.addEventListener('pointerover', e => {
  const t = e.target.closest && e.target.closest('.hv-dot,.hv-home'); const tip = els.tip; if (!tip) return;
  if (!t || !t.closest('#admain')){ tip.hidden = true; return; }
  const m = t.dataset.hvagent && H.members.concat(H.companions).find(x => x.id === t.dataset.hvagent), h = !m && home(t.dataset.hvhome);
  tip.innerHTML = m ? `<b>${esc(m.name)}</b><br>${esc(m.role || m.what)}${m.behind ? `<br><code>${esc(m.behind)}</code>` : ''}` : `<b>${esc(h.home_name)}</b><br>${esc(h.question)}`;
  tip.hidden = false;
});
document.addEventListener('pointermove', e => { const tip = els.tip; if (tip && !tip.hidden){ tip.style.left = (e.clientX + 14) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; } });

// ---------------------------------------------------------------- the kit's hooks and the source card
const hooks = {
  mount: {
    village: el => { els.village = el; el.innerHTML = '<div class="hv-stage"></div><div class="hv-legend"></div>'; if (!els.tip){ els.tip = document.createElement('div'); els.tip.className = 'hv-tip'; els.tip.hidden = true; document.body.appendChild(els.tip); } drawVillage(); },
    card: el => { els.card = el; drawCard(); },
    tree: el => { els.tree = el; drawTree(); },
    process: el => { els.process = el; drawProcess(); }
  },
  run: {'hv-profile': v => { st.profile = v; drawAll(); }, 'hv-lens': v => { st.lens = v; drawVillage(); }, 'hv-agents': v => { st.agents = v; drawVillage(); }},
  state: {'hv-profile': () => st.profile, 'hv-lens': () => st.lens, 'hv-agents': () => st.agents},
  options: {'hv-profile': () => H.profiles.map(p => [p.profile, p.label]), 'hv-lens': () => H.lenses.map(l => [l.lens, l.title]), 'hv-agents': () => AGENTS},
  shown: {village: () => drawVillage()}
};
A.source.add({
  source: 'homes', title: 'Homes and agents (communities)', grain: 'one row per home, agent, route or forecast', kinds: ['home', 'agent', 'forecast'],
  about: `The ${H.homes.length} homes, ${H.members.length} agents and ${H.companions.length} companions from the communities rows, who can speak for each on which computer, and a probability tree of what we expect next`,
  start(){ const b = document.querySelector('button[data-tab="build"]'); if (b && !b.classList.contains('on')) b.click(); if (!A.TOOLS['hv-profile']) A.kit(ROWS, hooks); A.setWorkspace(ws.id); return true; }
});
window.HOMESTUDIO = {rows: ROWS, st, pick, draw: drawAll};
})();
