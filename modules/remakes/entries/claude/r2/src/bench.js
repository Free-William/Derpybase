// ---- Bench: sockets, a deck of layer cards, drag with live preview, and the fan. Shared by V03, V06 and PB. ----
// cfg = { socks:[{key,label,glyph}], items:[{id,label,kind2,...}], enc:{}, accepts(key,x)->{ok,why}, color(x), card(x)->{glyph,role,meta,more},
//         groups:[[colorKey,label,items]], fixed:[keys that can't be cleared], change(preview), sockText(key,x) }
const Bench = cfg => {
  const $ = s => document.querySelector(s);
  const el = (t, c, h) => { const e = document.createElement(t); if (c) e.className = c; if (h !== undefined) e.innerHTML = h; return e; };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches, enc = cfg.enc, wrap = $('#mapwrap');
  const sockEls = {}, cards = {};
  for (const s of cfg.socks) {
    const e = el('div', 'sock', `<div class="well">${s.glyph}</div><div class="what"><span class="enc">${s.label}</span><span class="fld"></span></div>${(cfg.fixed || []).includes(s.key) ? '' : '<span class="x" title="Clear">✕</span>'}<div class="stripe"></div>`);
    e.tabIndex = 0; e.dataset.sock = s.key; e.setAttribute('role', 'button'); e.setAttribute('aria-label', s.label + ' socket');
    $('#sockets').append(e); sockEls[s.key] = e;
    e.onclick = ev => { if (ev.target.classList.contains('x')) { set(s.key, null, e); SND.tick(); return; } openFan(s.key); };
    e.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); openFan(s.key); } };
    e.onmouseenter = () => SND.hover();
  }
  const legbar = el('div', 'legbar'); $('#sockets').append(legbar);
  function refresh() {
    for (const s of cfg.socks) {
      const e = sockEls[s.key], x = enc[s.key];
      e.querySelector('.fld').innerHTML = cfg.sockText ? cfg.sockText(s.key, x) : x ? esc(x.label) : '<span class="gen">none</span>';
      e.querySelector('.stripe').style.background = x ? cfg.color(x) : 'transparent'; e.classList.toggle('empty', !x);
    }
    for (const [id, c] of Object.entries(cards)) { const used = cfg.socks.filter(s => enc[s.key] && enc[s.key].id === id).map(s => s.label); c.classList.toggle('bound', used.length > 0); c.querySelector('.used').textContent = used.length ? ' → ' + used.join(', ') : ''; }
  }
  function set(key, x, fromEl, preview) {
    enc[key] = x; cfg.change(!!preview, key); refresh();
    if (fromEl && !preview) { fromEl.classList.remove('snap'); void fromEl.offsetWidth; fromEl.classList.add('snap'); }
  }
  // the deck
  function cardFor(x) {
    const k = cfg.card(x), e = el('div', 'card'); e.tabIndex = 0; e.style.setProperty('--lay', cfg.color(x)); cards[x.id] = e;
    e.innerHTML = `<span class="g">${k.glyph}</span><span class="nm">${esc(x.label)}<span class="used"></span></span><span class="role">${esc(k.role)}</span><span class="meta">${esc(k.meta || '')}</span><div class="more">${k.more || ''}</div>`;
    e.title = 'Drag onto a socket, or press 1–' + cfg.socks.length + ' (' + cfg.socks.map(s => s.label).join(', ') + ')';
    bindDrag(e, x); return e;
  }
  function renderDeck(q) {
    const box = $('#cards'); box.innerHTML = ''; q = (q || '').toLowerCase();
    const m = x => !q || (x.label + ' ' + (x.meaning || x.about || '') + ' ' + x.id).toLowerCase().includes(q);
    for (const [col, lab, list] of cfg.groups) { const l = list.filter(m); if (!l.length) continue; box.append(el('div', 'grp', `<span class="dot" style="background:${col}"></span>${esc(lab)} <span class="dim">${l.length}</span>`)); for (const x of l) box.append(cardFor(x)); }
    refresh();
  }
  $('#deckfind').oninput = e => renderDeck(e.target.value);
  $('#deckpin').onclick = () => { $('#stage').classList.toggle('folded'); setTimeout(() => dispatchEvent(new Event('resize')), 470); };
  // drag
  const ghost = $('#ghost'), why = $('#dropwhy'), svg = $('#cables'); let drag = null;
  function bindDrag(e, x) {
    e.addEventListener('pointerdown', ev => {
      if (ev.button !== 0) return; ev.preventDefault(); e.focus({ preventScroll: true }); const s0 = [ev.clientX, ev.clientY]; let on = false;
      const mv = m => { if (!on && Math.hypot(m.clientX - s0[0], m.clientY - s0[1]) > 5) { on = true; start(e, x); } if (on) move(m); };
      const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); if (on) end(); else { e.classList.toggle('open'); SND.tick(); } };
      addEventListener('pointermove', mv); addEventListener('pointerup', up);
    });
    e.addEventListener('keydown', ev => { const k = +ev.key; if (k >= 1 && k <= cfg.socks.length) { const s = cfg.socks[k - 1], r = cfg.accepts(s.key, x); if (r.ok) { set(s.key, x, sockEls[s.key]); SND.snap(); } else { SND.no(); flashWhy(sockEls[s.key], r.why); } } if (ev.key === 'Enter') e.classList.toggle('open'); });
  }
  function start(card, x) {
    SND.pick(); card.classList.add('dragging'); ghost.style.setProperty('--lay', cfg.color(x));
    ghost.innerHTML = `<span>${esc(x.label)}</span><span class="role">${esc(cfg.card(x).role)}</span>`; ghost.hidden = false;
    drag = { card, x, prev: { ...enc }, hot: null, gx: 0, gy: 0, mx: 0, my: 0, vx: 0 };
    for (const s of cfg.socks) { const r = cfg.accepts(s.key, x); sockEls[s.key].classList.toggle('yes', r.ok); sockEls[s.key].classList.toggle('no', !r.ok); }
  }
  function move(ev) {
    drag.vx = ev.clientX - drag.mx; drag.mx = ev.clientX; drag.my = ev.clientY; if (!drag.gx) { drag.gx = ev.clientX; drag.gy = ev.clientY; }
    let best = null, bd = 90; for (const s of cfg.socks) { const r = sockEls[s.key].getBoundingClientRect(), d = Math.hypot(ev.clientX - r.left - r.width / 2, ev.clientY - r.top - r.height / 2) - r.width / 2 + 20; if (d < bd) { bd = d; best = s.key; } }
    if (best !== drag.hot) {
      if (drag.hot) { sockEls[drag.hot].classList.remove('hot'); Object.assign(enc, drag.prev); cfg.change(true, drag.hot); refresh(); }
      drag.hot = best; why.hidden = !best;
      if (best) { const r = cfg.accepts(best, drag.x); sockEls[best].classList.add('hot'); why.textContent = (r.ok ? '✓ ' : '✕ ') + r.why; if (r.ok) { SND.yes(); set(best, drag.x, null, true); } else SND.no(); }
    }
    why.style.left = ev.clientX + 16 + 'px'; why.style.top = ev.clientY + 18 + 'px';
  }
  function end() {
    const { card, x, hot } = drag; card.classList.remove('dragging'); why.hidden = true; for (const s of cfg.socks) sockEls[s.key].classList.remove('yes', 'no', 'hot');
    if (hot && cfg.accepts(hot, x).ok) { set(hot, x, sockEls[hot]); SND.snap(); } else { Object.assign(enc, drag.prev); cfg.change(true); refresh(); }
    ghost.hidden = true; svg.innerHTML = ''; drag = null;
  }
  function animGhost(dt) {
    if (!drag || !drag.gx) return; const k = RM ? 1 : Math.min(1, dt * 18);
    let tx = drag.mx + 12, ty = drag.my + 10; if (drag.hot && cfg.accepts(drag.hot, drag.x).ok) { const r = sockEls[drag.hot].getBoundingClientRect(); tx = lerp(tx, r.left + 10, .45); ty = lerp(ty, r.top + 6, .45); }
    drag.gx += (tx - drag.gx) * k; drag.gy += (ty - drag.gy) * k; drag.vx *= .85;
    ghost.style.transform = `translate(${drag.gx}px,${drag.gy}px) rotate(${clamp(drag.vx * .9, -14, 14)}deg)`;
    const r = drag.card.getBoundingClientRect(), a = [r.left, r.top + r.height / 2], b = [drag.gx, drag.gy + 14], dx = Math.abs(b[0] - a[0]) * .5, col = cfg.color(drag.x);
    const d = `M${a[0]},${a[1]} C${a[0] - dx},${a[1]} ${b[0]},${b[1] + 80} ${b[0]},${b[1]}`;
    svg.innerHTML = `<path class="glow" d="${d}" stroke="${col}"/><path class="core" d="${d}" stroke="${col}"/>`;
  }
  function flashWhy(s, t) { const r = s.getBoundingClientRect(); why.textContent = '✕ ' + t; why.hidden = false; why.style.left = r.left + 'px'; why.style.top = r.bottom + 8 + 'px'; setTimeout(() => why.hidden = true, 2200); }
  // the fan
  let fan = null;
  function openFan(key) {
    closeFan(); const box = $('#fan'), sr = sockEls[key].getBoundingClientRect(), wr = wrap.getBoundingClientRect(), VW = wr.width;
    const fits = cfg.items.filter(x => cfg.accepts(key, x).ok), nope = cfg.items.filter(x => !cfg.accepts(key, x).ok);
    box.hidden = false; box.innerHTML = ''; const cx = sr.left + sr.width / 2 - wr.left, cy = sr.bottom - wr.top + 12;
    const sc = el('div', 'scrim'); sc.style.setProperty('--fx', cx + 'px'); sc.style.setProperty('--fy', cy + 'px'); box.append(sc); sc.onclick = () => closeFan();
    const n = fits.length, spread = Math.min(56, 6 + n * 3.4), half = Math.sin(Math.max(1, spread) / 2 * Math.PI / 180), Rr = Math.min(1500, Math.max(300, Math.min(VW - 320, n * 78) / (2 * half))), ax = clamp(cx, 130 + half * Rr, VW - 130 - half * Rr) || VW / 2;
    fan = { key, prev: { ...enc }, cards: [], kb: -1 };
    fits.forEach((x, k) => {
      const ang = n === 1 ? 0 : (k / (n - 1) - .5) * spread, rad = ang * Math.PI / 180, px = ax + Math.sin(rad) * Rr - 75, py = cy + 46 + (1 - Math.cos(rad)) * Rr;
      const ck = cfg.card(x), c = el('div', 'fc' + (enc[key] && enc[key].id === x.id ? ' cur' : ''), `<div class="rl">${esc(ck.role)}</div><div class="nm">${esc(x.label)}</div><div class="ab">${esc(x.meaning || x.about || '')}<br><span class="dim">${esc(cfg.accepts(key, x).why)}</span></div>`);
      c.style.setProperty('--lay', cfg.color(x)); c.style.left = px + 'px'; c.style.top = py + 'px';
      const rest = `rotate(${ang}deg)`, up = 'translateY(-34px) scale(1.12)'; c.style.transform = RM ? rest : `translate(${cx - px - 75}px,${cy - py}px) scale(.3)`; c.style.opacity = RM ? 1 : 0;
      setTimeout(() => { c.style.transform = rest; c.style.opacity = 1; }, RM ? 0 : 20 + k * 22);
      c.onmouseenter = () => { c.style.transform = up; SND.hover(); set(key, x, null, true); };
      c.onmouseleave = () => { c.style.transform = rest; };
      c.onclick = ev => { ev.stopPropagation(); fan.commit = true; set(key, x, sockEls[key]); SND.snap(); closeFan(); };
      fan.cards.push({ c, x, rest, up }); box.append(c);
    });
    const hint = el('div', 'fanhint', `${n} fit ${esc(cfg.socks.find(s => s.key === key).label)}${nope.length ? ` · ${nope.length} don't, e.g. ${esc(nope.slice(0, 2).map(x => x.label + ': ' + cfg.accepts(key, x).why).join(' · '))}` : ''} · hover to preview, click to keep, Esc to cancel`);
    hint.style.left = Math.max(8, cx - 40) + 'px'; hint.style.top = cy - 2 + 'px'; box.append(hint); SND.pick();
  }
  function closeFan() {
    const box = $('#fan'); if (fan && !fan.commit) { Object.assign(enc, fan.prev); cfg.change(true); refresh(); }
    fan = null; box.hidden = true; box.innerHTML = '';
  }
  addEventListener('keydown', ev => {
    if (!fan) return; const k = ev.key;
    if (k === 'Escape') { closeFan(); return; }
    if (k === 'Enter' && fan.kb >= 0) { ev.preventDefault(); fan.cards[fan.kb].c.click(); return; }
    if (k === 'ArrowLeft' || k === 'ArrowRight') { ev.preventDefault(); fan.cards.forEach(q => q.c.style.transform = q.rest); fan.kb = clamp(fan.kb + (k === 'ArrowLeft' ? -1 : 1), 0, fan.cards.length - 1); const q = fan.cards[fan.kb]; q.c.style.transform = q.up; set(fan.key, q.x, null, true); }
  });
  return { refresh, renderDeck, openFan, closeFan, animGhost, set, sockEls, legbar, busy: () => !!(drag || fan) };
};
