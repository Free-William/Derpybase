// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The front page: the whole dashboard as a newspaper's front page. A headline per tile, written from the tile's own
// rows by present/headlines.csv (so every claim in a headline is the slide's sentence said short, and the sentence
// sits under it with the numbers); the first tile is the lead story across the top, the rest share the columns below.
// The paper's name, motto, column count and footer are rows of present/front.csv. Ctrl P on the page prints it on
// one sheet. Found by the terrain crossing dashboard x newspaper (modules/terrain, node s.10): a teacher asked to "turn
// this dashboard into a front page, with a headline for each chart", and the tabletop gazettes already knew the shape.
'use strict';
(function(){
  if (!window.PRESENT) return;
  const P = window.PRESENT, R = P.rows || {}, F = Object.fromEntries((R.front || []).map(r => [r.key, r.value]));
  const E = s => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]));
  const calm = () => (window.FEEL && FEEL.calm) ? FEEL.calm() : matchMedia('(prefers-reduced-motion: reduce)').matches;
  const play = c => { try { if (window.FEEL && FEEL.play) FEEL.play(c); } catch (e) { /* sound is optional */ } };
  const FR = {on: false, back: null, stories: []};
  function el(){
    let o = document.getElementById('front'); if (o) return o;
    o = document.createElement('div'); o.id = 'front'; o.hidden = true; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true'); o.setAttribute('aria-label', 'Front page');
    o.innerHTML = `<div class="fr-bar" role="toolbar" aria-label="Front page controls"><button data-fr="print" title="Print it on one page (Ctrl P)">🖨 Print</button><button data-fr="present" title="Present these stories one at a time (P)">▶ Present</button><button data-fr="exit" title="Back to the dashboard (Esc)">✕ Esc</button></div><article class="fr-page" tabindex="-1"></article>`;
    document.body.appendChild(o);
    o.addEventListener('click', e => { const b = e.target.closest('[data-fr]'); if (b) act(b.dataset.fr); const s = e.target.closest('[data-frgo]'); if (s){ close(); P.open('present', +s.dataset.frgo); } });
    return o;
  }
  // a story: kicker (the tile's title), headline, deck (the sentence) and the chart drawn to the column's width
  function story(s, w, h, lead){
    const c = P.chartOf(s.t, w, h, false);
    return `<section class="fr-story${lead ? ' fr-lead' : ''}" aria-labelledby="fr-h${s.i}">
      <p class="fr-kicker">${E(F.kicker === 'title' ? s.title : '')}</p>
      <h${lead ? 2 : 3} class="fr-head" id="fr-h${s.i}"><button type="button" data-frgo="${s.i}" title="Present this story full screen">${E(s.headline || s.title)}</button></h${lead ? 2 : 3}>
      ${F.deck === 'sentence' ? `<p class="fr-deck">${E(s.sentence)}</p>` : ''}
      <div class="fr-chart${c.table ? ' fr-table' : ''}">${c.html}</div>
      <p class="fr-foot">${E(s.footer.replace(/\s*·\s*Invented data · DERPYBase Studio$/, ''))}</p></section>`;
  }
  function draw(){
    const o = el(), page = o.querySelector('.fr-page'), deck = P.deck(), cols = Math.max(1, +F.columns || 3);
    const leadAt = 0, lead = deck[leadAt], rest = deck.filter((s, i) => i !== leadAt);
    const W = Math.min(1180, (innerWidth || 1200) - 80), cw = Math.floor((W - (cols - 1) * 28) / cols);
    const cut = (lead && lead.t && lead.t.cutoff) || (typeof state === 'object' && state.cutoff) || '';
    const today = new Date().toLocaleDateString(undefined, {weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'});
    page.style.setProperty('--fr-cols', cols);
    page.innerHTML = `<div class="fr-mast" role="banner"><p class="fr-edition"><span>${E(today)}</span><span>${deck.length} ${deck.length === 1 ? 'story' : 'stories'}</span><span>${E(cut ? 'As of ' + cut : '')}</span></p>
      <h1 class="fr-name">${E(F.masthead || 'The Front Page')}</h1><p class="fr-motto">${E(F.motto || '')}</p></div>
      ${lead ? story(lead, Math.round(W * .62), 300, true) : ''}
      <div class="fr-cols">${rest.map(s => story(s, cw, 170, false)).join('')}</div>
      <div class="fr-end">${E(F.footer || '')}</div>`;
    FR.stories = deck.map(s => ({i: s.i, title: s.title, headline: s.headline, sentence: s.sentence}));
    return deck;
  }
  function open(){
    if (typeof state !== 'object' || !state.dash || !state.dash.length){ if (typeof toast === 'function') toast('Pin a view or ask the AI first: there is nothing on the dashboard to put on the front page.'); play('refuse'); return false; }
    FR.back = document.activeElement; FR.on = true; const o = el(); o.hidden = false; document.body.classList.add('fr-open'); const deck = draw();
    if (!calm()){ o.classList.remove('fr-in'); void o.offsetWidth; o.classList.add('fr-in'); }
    play('open'); const pg = o.querySelector('.fr-page'); pg.focus({preventScroll: true}); o.scrollTop = 0;
    const live = document.querySelector('.pr-sr'); if (live){ live.textContent = ''; setTimeout(() => { live.textContent = `Front page, ${deck.length} stories. Lead: ${deck[0].headline}.`; }, 30); }
    return true;
  }
  function close(){ if (!FR.on) return; FR.on = false; const o = el(); o.hidden = true; document.body.classList.remove('fr-open', 'fr-printing'); play('close'); if (FR.back && FR.back.focus) FR.back.focus({preventScroll: true}); }
  function print(){ document.body.classList.add('fr-printing'); const done = () => { document.body.classList.remove('fr-printing'); removeEventListener('afterprint', done); }; addEventListener('afterprint', done); play('tap'); setTimeout(() => window.print(), 30); }
  function act(a){ if (a === 'exit') close(); else if (a === 'print') print(); else if (a === 'present'){ close(); P.open('present', 0); } }
  // keys while it is open: Esc closes, Ctrl P prints the page (not the slides), P presents; the dashboard's P still means Present
  document.addEventListener('keydown', e => {
    if (!FR.on) return;
    if (e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); close(); return; }
    if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === 'p'){ e.preventDefault(); e.stopPropagation(); print(); return; }
    if (!e.ctrlKey && !e.metaKey && !e.altKey && e.key.toLowerCase() === 'p' && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName || '')){ e.preventDefault(); e.stopPropagation(); act('present'); return; }
    if (e.key === 'Tab'){ const f = [...el().querySelectorAll('button')], i = f.indexOf(document.activeElement); if (e.shiftKey && i <= 0){ e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && i === f.length - 1){ e.preventDefault(); f[0].focus(); } }
  }, true);
  addEventListener('resize', () => { if (FR.on) draw(); });
  window.FRONT = {open, close, draw, print, state: FR, rows: F};
})();
