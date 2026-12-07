// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft, routing: where the sound goes, drawn from routes and strips rows. Channels on the left, groups and sends
// in the middle, the master on the right; a ribbon is one routes row and is as wide as its amount. Studio's own flow
// piece (flow/loops.js, FlowLoops) was tried first and could not draw this: it lays every step on one line and its
// words are about one plant (findings M01 to M03), so the picture is the Loft's own SVG. Edits go through the same
// row edits as the mixer (LOFT.mix); the rules refuse a circle or a channel as a target, in words.
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL; if (!LOFT || !LOFT.mix) return;
// rows are read through LOFT.all, which always sees the live tables (a refused edit swaps the store's tables for the old ones)
const T = t => LOFT.all(t, {});
const h = LOFT.h, MX = LOFT.mix, S = id => LOFT.find('strips', {strip: id});
const amtText = a => +a >= 1 ? 'all of it' : Math.round(+a * 100) + '%';

// ---- the layout: pure, from rows to boxes and ribbons (LOFT.routingLayout, so a test can ask without a page)
function layout(R, W, availH){
  const strips = R.strips.slice().sort((a, b) => a.order - b.order), by = {}; strips.forEach(s => by[s.strip] = {id: s.strip, s, ins: [], outs: []});
  const routes = R.routes.filter(r => by[r.from] && by[r.to]).map(r => ({key: r.from + '>' + r.to, r, a: by[r.from], b: by[r.to], amt: +r.amount}));
  routes.forEach(l => { l.a.outs.push(l); l.b.ins.push(l); });
  const depth = {}, dep = (n, seen) => { if (depth[n.id] != null) return depth[n.id]; if (seen.has(n.id)) return 0; seen.add(n.id); const d = n.outs.length ? 1 + Math.max(...n.outs.map(l => dep(l.b, seen))) : 0; return (depth[n.id] = d); };
  const nodes = strips.map(s => by[s.strip]); nodes.forEach(n => dep(n, new Set()));
  const deep = Math.max(1, ...nodes.filter(n => n.s.kind !== 'channel').map(n => depth[n.id])), ncol = deep + 1;
  nodes.forEach(n => { n.col = n.s.kind === 'channel' ? 0 : ncol - depth[n.id]; n.units = Math.max(n.ins.reduce((t, l) => t + l.amt, 0), n.outs.reduce((t, l) => t + l.amt, 0), .3); });
  const cols = []; nodes.forEach(n => (cols[n.col] = cols[n.col] || []).push(n));
  const gapOf = c => c === 0 ? 7 : 22, need = c => (cols[c] || []).reduce((t, n) => t + n.units, 0), worst = cols.reduce((m, col, c) => Math.max(m, need(c)), 1);
  const gaps = cols.reduce((m, col, c) => Math.max(m, ((col || []).length - 1) * gapOf(c)), 0);
  const U = LOFT.clamp(((availH || 300) - gaps - 34) / worst, 7, 18), bw = 12, left = 78, right = 76;
  const H = Math.max(40, ...Array.from(cols, (col, c) => (col || []).reduce((t, n) => t + Math.max(14, n.units * U), 0) + ((col || []).length - 1) * gapOf(c))) + 34;
  const X = c => left + c * (W - left - right - bw) / ncol;
  cols.forEach((col, c) => { if (!col) return; const tot = col.reduce((t, n) => t + Math.max(14, n.units * U), 0) + (col.length - 1) * gapOf(c); let y = (H - tot) / 2 + (c ? 8 : 0);
    col.forEach(n => { n.x = X(c); n.y = y; n.h = Math.max(14, n.units * U); y += n.h + gapOf(c); }); });
  const mid = n => n.y + n.h / 2;
  nodes.forEach(n => { let o = 0; const os = n.outs.slice().sort((p, q) => mid(p.b) - mid(q.b) || (p.r.kind === 'main' ? -1 : 1)), tot = os.reduce((t, l) => t + l.amt * U, 0); o = (n.h - tot) / 2; os.forEach(l => { l.y0 = n.y + o + l.amt * U / 2; o += l.amt * U; });
    let i = 0; const is = n.ins.slice().sort((p, q) => mid(p.a) - mid(q.a)), ti = is.reduce((t, l) => t + l.amt * U, 0); i = (n.h - ti) / 2; is.forEach(l => { l.y1 = n.y + i + l.amt * U / 2; i += l.amt * U; }); });
  routes.forEach(l => { l.x0 = l.a.x + bw; l.x1 = l.b.x; l.w = Math.max(1.5, l.amt * U); const dx = (l.x1 - l.x0) * .5; l.d = `M${l.x0.toFixed(1)} ${l.y0.toFixed(1)} C${(l.x0 + dx).toFixed(1)} ${l.y0.toFixed(1)} ${(l.x1 - dx).toFixed(1)} ${l.y1.toFixed(1)} ${l.x1.toFixed(1)} ${l.y1.toFixed(1)}`; });
  return {W, H, U, bw, ncol, nodes, routes, by}; }
LOFT.routingLayout = layout;

LOFT.view('routing', body => {
  body.classList.add('rt-body');
  const stage = h('div.rt-stage'), side = h('aside.rt-side', {'aria-label': 'The route you picked'}), insp = h('div.rt-insp'), chartEl = h('div.rt-chart'), live = h('p.rt-live.lf-hint');
  body.appendChild(stage); body.appendChild(side); side.appendChild(insp); side.appendChild(h('h3', {text: 'Mix balance'})); side.appendChild(chartEl); side.appendChild(live);
  let P = null, picked = null, focusKey = null, E = {}, hitE = {}, dots = [], drag = null, chartSig = '';
  const items = () => [...stage.querySelectorAll('[data-item]')];
  const key = el => el && el.dataset.item;

  function lensOf(k){ if (!k) return; if (k[0] === 'n'){ const s = S(k.slice(2)); if (s) LOFT.lens({table: 'strips', key: 'strip=' + s.strip, col: 'level', value: s.level, note: s.kind + (MX.audible(s) ? '' : ', muted')}); }
    else { const [from, to] = k.slice(2).split('>'), r = LOFT.find('routes', {from, to}); if (r) LOFT.lens({table: 'routes', key: 'from=' + from + ' · to=' + to, col: 'amount', value: r.amount, note: r.kind === 'main' ? 'main route' : 'send'}); } }
  function hot(k){ const svg = stage.querySelector('svg'); if (!svg) return; svg.classList.toggle('rt-lit', !!k);
    svg.querySelectorAll('[data-item]').forEach(g => { const it = g.dataset.item; let on = it === k;
      if (k && !on){ if (k[0] === 'n' && it[0] === 'r'){ const [a, b] = it.slice(2).split('>'); on = a === k.slice(2) || b === k.slice(2); } else if (k[0] === 'r' && it[0] === 'n'){ const [a, b] = k.slice(2).split('>'); on = it.slice(2) === a || it.slice(2) === b; } }
      g.classList.toggle('on', on); }); }
  function connect(from, to){ const a = S(from), b = S(to); if (!a || !b || from === to) return false;
    if (a.kind === 'master'){ LOFT.toast('The master is the end; nothing leaves it'); FEEL.play('refuse'); return false; }
    const ok = b.kind === 'send' && a.kind !== 'send' ? MX.addSend(from, to) : MX.setOutput(from, to); if (ok) pick('r:' + from + '>' + to); return ok; }
  function nodeMenu(id){ const s = S(id), sends = T('strips').filter(x => x.kind === 'send' && x.strip !== id && !LOFT.find('routes', {from: id, to: x.strip})), main = T('routes').find(r => r.from === id && r.kind === 'main');
    if (s.kind === 'master') return {head: s.name, items: [{t: 'Nothing leaves the master', off: true, why: 'The master is the end; nothing leaves it'}]};
    return {head: s.name, items: (s.kind === 'send' ? [] : sends.map(x => ({t: 'Send to ' + x.name, run: () => connect(id, x.strip)})).concat(sends.length ? ['-'] : []))
      .concat(T('strips').filter(x => x.kind !== 'channel' && x.strip !== id).map(x => ({t: 'Play into ' + x.name, tick: main && main.to === x.strip, run: () => connect(id, x.strip)})))}; }
  function pick(k){ picked = k; paintInsp(); stage.querySelectorAll('[data-item]').forEach(g => g.classList.toggle('picked', g.dataset.item === k)); }
  function paintInsp(){ while (insp.firstChild) insp.removeChild(insp.firstChild);
    if (picked && picked[0] === 'r'){ const [from, to] = picked.slice(2).split('>'), r = LOFT.find('routes', {from, to});
      if (r){ const a = S(from), b = S(to); insp.style.setProperty('--c', a.color);
        insp.appendChild(h('div.rt-insp-h', {}, h('b', {text: a.name + ' → ' + b.name}), h('span.rt-kind', {text: r.kind === 'main' ? 'main route' : 'send'})));
        const c = T('controls').find(x => x.panel === 'route' && x.param === 'amount');
        insp.appendChild(h('div.rt-insp-row', {}, LOFT.control(Object.assign({}, c, {label: 'Amount'}), 'route:' + from + '>' + to, {who: a.name + ' to ' + b.name}),
          r.kind === 'send' ? h('button', {type: 'button', onclick: () => { if (MX.removeRoute(from, to)) pick(null); }}, 'Remove send') : h('p.lf-hint', {text: 'A strip keeps one main route. Drag ' + a.name + ' onto another strip, or use its menu, to point it elsewhere.'})));
        return; } picked = null; }
    if (picked && picked[0] === 'n'){ const s = S(picked.slice(2)); if (s){ insp.style.setProperty('--c', s.color); const sp = nodeMenu(s.strip);
        insp.appendChild(h('div.rt-insp-h', {}, h('b', {text: s.name}), h('span.rt-kind', {text: s.kind})));
        insp.appendChild(h('div.rt-insp-acts', {}, sp.items.filter(it => it && it !== '-').map(it => h('button', {type: 'button', 'aria-pressed': it.tick != null ? String(!!it.tick) : null, 'aria-disabled': it.off ? 'true' : null, onclick: () => it.off ? LOFT.toast(it.why) : it.run()}, it.t)))); return; } picked = null; }
    insp.appendChild(h('p.lf-hint', {text: 'Each ribbon is a routes row, as wide as its amount. Press one for its dial. Drag a strip onto another to connect them, or press Enter on a strip for the same choices.'})); }

  function draw(){ const W = Math.max(520, stage.clientWidth || 700), availH = Math.max(220, (body.clientHeight || 320) - 20); P = layout({strips: T('strips'), routes: T('routes')}, W, availH);
    const had = focusKey; while (stage.firstChild) stage.removeChild(stage.firstChild); dots = [];
    const svg = h('svg.rt-svg', {viewBox: `0 0 ${P.W} ${P.H}`, width: P.W, height: P.H, role: 'group', 'aria-label': 'Routing: ' + P.nodes.length + ' strips and ' + P.routes.length + ' routes. Arrow keys move; Enter picks; Delete removes a send.'});
    const gR = h('g.rt-ribbons'), gD = h('g.rt-dots', {'aria-hidden': 'true'}), gN = h('g.rt-nodes'), temp = h('path.rt-temp', {'aria-hidden': 'true'});
    P.routes.slice().sort((a, b) => (a.r.kind === 'send') - (b.r.kind === 'send')).forEach(l => { const path = h('path.rt-band', {d: l.d, 'stroke-width': l.w.toFixed(1), stroke: l.a.s.color});
      const g = h('g.rt-route', {'data-item': 'r:' + l.key, 'data-kind': l.r.kind, tabindex: -1, role: 'button', 'aria-label': `${l.a.s.name} to ${l.b.s.name}, ${l.r.kind === 'main' ? 'main route' : 'send'}, ${amtText(l.r.amount)}`}, path, h('path.rt-hit', {d: l.d, 'stroke-width': Math.max(12, l.w + 4).toFixed(1)}), h('title', {text: `${l.a.s.name} → ${l.b.s.name}: ${amtText(l.r.amount)}${l.r.kind === 'send' ? ' (send)' : ''}`}));
      gR.appendChild(g); const cs = [0, .5].map(off => { const c = h('circle', {r: LOFT.clamp(l.w / 3, 1.4, 3.6), fill: l.a.s.color}); gD.appendChild(c); return {c, off}; }); dots.push({l, path, len: 0, cs}); });
    P.nodes.forEach(n => { const c = n.col, lab = c === 0 ? {x: n.x - 6, y: n.y + n.h / 2 + 4, a: 'end'} : c === P.ncol ? {x: n.x + P.bw + 6, y: n.y + n.h / 2 + 4, a: 'start'} : {x: n.x - 2, y: n.y - 5, a: 'start'};
      gN.appendChild(h('g.rt-node', {'data-item': 'n:' + n.id, 'data-node': n.id, tabindex: -1, role: 'button', 'aria-label': `${n.s.name}, ${n.s.kind}. ${n.ins.length} in, ${n.outs.length} out.`},
        h('rect.rt-pad', {x: n.x - 4, y: n.y - 3, width: P.bw + 8, height: n.h + 6, rx: 5}), h('rect.rt-box', {x: n.x, y: n.y, width: P.bw, height: n.h, rx: 3, fill: n.s.color}),
        h('text.rt-name', {x: lab.x, y: lab.y, 'text-anchor': lab.a}, n.s.name), h('text.rt-db', {x: c === 0 ? n.x + P.bw + 5 : lab.x, y: c === 0 ? lab.y - 1 : lab.y + (c < P.ncol ? 0 : 11), dx: c > 0 && c < P.ncol ? 46 : 0, 'text-anchor': c === 0 ? 'start' : lab.a, 'aria-hidden': 'true'}))); });
    svg.appendChild(gR); svg.appendChild(gD); svg.appendChild(gN); svg.appendChild(temp); stage.appendChild(svg);
    dots.forEach(d => { try { d.len = d.path.getTotalLength(); } catch (e) { d.len = 0; } });
    const its = items(), keep = its.find(g => g.dataset.item === had) || its[0]; if (keep){ keep.tabIndex = 0; focusKey = keep.dataset.item; }
    P.nodes.forEach(n => { const g = svg.querySelector('[data-item="n:' + n.id + '"]'); g.classList.toggle('quiet', !MX.audible(n.s)); });
    its.forEach(g => g.classList.toggle('picked', g.dataset.item === picked));
    LOFT.menuOn(svg, e => { const g = e.target.closest && e.target.closest('[data-item]'); if (!g) return null; const k = g.dataset.item; if (k[0] === 'n') return nodeMenu(k.slice(2));
      const [from, to] = k.slice(2).split('>'), r = LOFT.find('routes', {from, to}); return {head: MX.nameOf(from) + ' → ' + MX.nameOf(to), items: [{t: 'Show its dial', run: () => pick(k)}, {t: 'Remove', off: r.kind === 'main', why: 'A strip needs one main route. Point it somewhere else instead', run: () => MX.removeRoute(from, to)}]}; });
    return svg; }

  // pointer and keys, bound once to the stage (the SVG inside is rebuilt)
  const over = e => { const g = e.target.closest && e.target.closest('[data-item]'); if (g){ hot(g.dataset.item); lensOf(g.dataset.item); } };
  stage.addEventListener('pointerover', over);
  stage.addEventListener('pointerleave', () => { if (!drag) hot(stage.contains(document.activeElement) ? key(document.activeElement) : null); });
  stage.addEventListener('focusin', e => { const g = e.target.closest('[data-item]'); if (!g) return; items().forEach(x => { x.tabIndex = x === g ? 0 : -1; }); focusKey = g.dataset.item; hot(focusKey); lensOf(focusKey); });
  stage.addEventListener('focusout', e => { if (!stage.contains(e.relatedTarget)) hot(null); });
  stage.addEventListener('click', e => { const g = e.target.closest('[data-item]'); if (!g || (drag && drag.moved)) return; g.focus({preventScroll: true}); pick(g.dataset.item); FEEL.play('tick'); if (g.dataset.item[0] === 'n') LOFT.select('strip', g.dataset.item.slice(2)); });
  stage.addEventListener('pointerdown', e => { const g = e.target.closest('.rt-node'); if (!g || e.button) return; const n = P.by[g.dataset.node], svg = stage.querySelector('svg'); drag = {from: n.id, x: n.x + P.bw, y: n.y + n.h / 2, moved: false, sx: e.clientX, sy: e.clientY, over: null}; try { svg.setPointerCapture(e.pointerId); } catch (err) {} });
  stage.addEventListener('pointermove', e => { if (!drag) return; if (Math.abs(e.clientX - drag.sx) + Math.abs(e.clientY - drag.sy) < 5 && !drag.moved) return; drag.moved = true;
    const svg = stage.querySelector('svg'), r = svg.getBoundingClientRect(), x = (e.clientX - r.left) * P.W / r.width, y = (e.clientY - r.top) * P.H / r.height, t = svg.querySelector('.rt-temp');
    t.setAttribute('d', `M${drag.x} ${drag.y} C${(drag.x + x) / 2} ${drag.y} ${(drag.x + x) / 2} ${y} ${x} ${y}`); t.classList.add('on');
    const el = document.elementFromPoint(e.clientX, e.clientY), g = el && el.closest && el.closest('.rt-node'), id = g && g.dataset.node !== drag.from ? g.dataset.node : null;
    if (id !== drag.over){ drag.over = id; svg.querySelectorAll('.rt-node').forEach(nn => nn.classList.toggle('target', nn.dataset.node === id)); if (id){ const b = S(id), a = S(drag.from); LOFT.lens({table: 'routes', key: 'from=' + drag.from + ' · to=' + id, note: a.kind === 'master' ? 'nothing leaves the master' : b.kind === 'send' && a.kind !== 'send' ? 'let go to add a send' : b.kind === 'channel' ? 'a channel takes notes, not other strips' : 'let go to play ' + a.name + ' into ' + b.name}); FEEL.play('tick'); } } });
  const drop = () => { if (!drag) return; const d = drag; const svg = stage.querySelector('svg'); if (svg){ const t = svg.querySelector('.rt-temp'); t.classList.remove('on'); t.removeAttribute('d'); svg.querySelectorAll('.rt-node.target').forEach(n => n.classList.remove('target')); }
    setTimeout(() => { drag = null; }, 0); if (d.moved && d.over) connect(d.from, d.over); };
  stage.addEventListener('pointerup', drop); stage.addEventListener('pointercancel', drop);
  stage.addEventListener('keydown', e => { const g = e.target.closest('[data-item]'); if (!g) return; const k = g.dataset.item, its = items(), go = t => { if (t){ e.preventDefault(); t.focus(); } }, q = s => stage.querySelector('[data-item="' + s + '"]');
    const same = its.filter(x => x.dataset.item[0] === k[0]), i = same.indexOf(g);
    if (e.key === 'ArrowDown') go(same[Math.min(same.length - 1, i + 1)]); else if (e.key === 'ArrowUp') go(same[Math.max(0, i - 1)]);
    else if (e.key === 'Home') go(same[0]); else if (e.key === 'End') go(same[same.length - 1]);
    else if (e.key === 'ArrowRight'){ if (k[0] === 'n'){ const n = P.by[k.slice(2)], l = n.outs.slice().sort((a, b) => a.y0 - b.y0)[0]; go(l && q('r:' + l.key)); } else go(q('n:' + k.slice(2).split('>')[1])); }
    else if (e.key === 'ArrowLeft'){ if (k[0] === 'n'){ const n = P.by[k.slice(2)], l = n.ins.slice().sort((a, b) => a.y1 - b.y1)[0]; go(l && q('r:' + l.key)); } else go(q('n:' + k.slice(2).split('>')[0])); }
    else if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); pick(k); if (k[0] === 'n'){ const r = g.getBoundingClientRect(); LOFT.menu(r.right + 4, r.top, nodeMenu(k.slice(2))); } else { const d = insp.querySelector('.lf-ctl'); if (d) d.focus(); } }
    else if (e.key === 'Delete' || e.key === 'Backspace'){ if (k[0] === 'r'){ e.preventDefault(); const [from, to] = k.slice(2).split('>'), near = same[i + 1] || same[i - 1]; if (MX.removeRoute(from, to)){ if (picked === k) pick(null); const t = near && q(near.dataset.item); if (t) t.focus(); } } } });

  // light along the ribbons while the song plays: a strip's meter (or, with sound off, its hits) times the route's amount
  on('step', d => { (d.hits || []).forEach(x => { hitE[x.channel] = Math.max(hitE[x.channel] || 0, x.vel || .6); }); });
  function on(e, f){ return LOFT.on(e, f); }
  let lastNum = 0;
  function energy(){ const order = P.nodes.slice().sort((a, b) => a.col - b.col); E = {};
    order.forEach(n => { const m = LOFT.meter(n.id); if (m) E[n.id] = LOFT.clamp((20 * Math.log10(Math.max(m.rms, 1e-5)) + 50) / 44, 0, 1) * (m.rms > .0008 ? 1 : 0);
      else if (n.s.kind === 'channel') E[n.id] = MX.audible(n.s) ? (hitE[n.id] || 0) * +n.s.level : 0; else E[n.id] = MX.audible(n.s) ? Math.min(1, n.ins.reduce((t, l) => t + (E[l.a.id] || 0) * l.amt, 0) * .6) : 0; });
    for (const k in hitE) hitE[k] *= .93; }
  on('frame', d => { if (!P || !body.offsetParent) return; const svg = stage.querySelector('svg'); if (!svg) return; const calm = LOFT.calm(), now = performance.now();
    if (!d.on){ if (svg.classList.contains('rt-run')){ svg.classList.remove('rt-run'); svg.querySelectorAll('.rt-db').forEach(t => { t.textContent = ''; }); live.textContent = ''; } return; }
    svg.classList.add('rt-run'); energy();
    if (!calm) dots.forEach(D => { const e = (E[D.l.a.id] || 0) * Math.min(1, D.l.amt + .15); D.cs.forEach(o => { if (e < .03 || !D.len){ o.c.style.opacity = 0; return; } const t = ((now / 1300) + o.off) % 1, p = D.path.getPointAtLength(t * D.len); o.c.setAttribute('cx', p.x.toFixed(1)); o.c.setAttribute('cy', p.y.toFixed(1)); o.c.style.opacity = (.25 + .75 * e).toFixed(2); }); });
    if (now - lastNum > 250){ lastNum = now; let loud = null; P.nodes.forEach(n => { const g = svg.querySelector('[data-item="n:' + n.id + '"]'), m = LOFT.meter(n.id), t = g.querySelector('.rt-db');
        t.textContent = m ? (m.peak < .0005 ? '' : MX.dbText(m.peak)) : (E[n.id] > .05 ? 'playing' : ''); if (!calm) g.querySelector('.rt-box').style.opacity = (.55 + .45 * (E[n.id] || 0)).toFixed(2); if (n.s.kind === 'channel' && (!loud || (E[n.id] || 0) > (E[loud.id] || 0))) loud = n; });
      live.textContent = calm ? 'Less motion is on, so the ribbons stay still and each strip shows its level in numbers.' + (FEEL.sound ? '' : ' Sound is off: strips that are playing say so.') : (loud && E[loud.id] > .05 ? 'Loudest channel now: ' + loud.s.name : ''); } });

  // the mix balance, by Studio's chart engine: level by strip, coloured by kind
  function chart(){ const rows = T('strips').slice().sort((a, b) => a.order - b.order).map(s => ({strip: s.name, kind: s.kind, level: MX.audible(s) ? +s.level : 0})), sg = JSON.stringify(rows) + (chartEl.clientWidth || 0);
    if (sg === chartSig) return; chartSig = sg;
    const kc = {channel: '#5b45c9', group: '#8a4a1c', send: '#1d7468', master: '#33333c'};
    LOFT.chart(chartEl, rows, {dims: ['strip', 'kind'], meas: ['level'], fields: {strip: {name: 'Strip', order: rows.map(r => r.strip)}, kind: {name: 'Kind', order: ['channel', 'group', 'send', 'master']}, level: {name: 'Level', fmt: v => (+v).toFixed(2)}}},
      {mark: 'bar', x: 'strip', color: 'kind', y: ['level'], stack: true}, {width: Math.max(260, chartEl.clientWidth || 300), height: 176, color: (dim, v) => dim === 'kind' ? kc[v] : null}); }

  let rz = 0; const redraw = () => { draw(); paintInsp(); if (body.offsetParent) chart(); };
  redraw();
  on('change', d => { const t = d && d.tables; if (!t || !t.has || t.has('routes') || t.has('strips')) redraw(); });
  on('live', d => { if (d && d.tables && (d.tables.includes('routes'))){ const had = stage.contains(document.activeElement) ? focusKey : null; draw(); if (had){ const g = stage.querySelector('[data-item="' + had + '"]'); if (g) g.focus({preventScroll: true}); } } });
  on('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (body.offsetParent) redraw(); }, 120); });
  on('select', d => { if (d.kind === 'strip' && d.id && body.offsetParent){ stage.querySelectorAll('.rt-node').forEach(g => g.classList.toggle('sel', g.dataset.node === d.id)); } });
  return {show(){ chartSig = ''; redraw(); }, pick, connect, get layout(){ return P; }};
});
})();
