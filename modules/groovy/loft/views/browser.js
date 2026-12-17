// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, the browser: everything you can put into the song, as a tree whose folders are tables (the panel row's
// `tables` column says which). Each item is a row. Click to select it and hear it where it can be heard; drag it onto
// the arrangement or the mixer (dataTransfer type application/x-loft, JSON {kind, id}); Enter or the menu does the
// same from the keyboard. The tree is one tab stop: arrows move, Right and Left open and close, letters jump.
'use strict';
(function(){
const LOFT = window.LOFT; if (!LOFT) return;
const h = LOFT.h, FEEL = window.FEEL, MIME = 'application/x-loft', KEY = 'groovy-loft-browser';
// what each table's rows are called, how one is named, and the words under it
const KIND = {
  patterns: {kind: 'pattern', id: 'pattern', title: 'Patterns', hint: 'Drag onto a track',
    sub: r => { const n = LOFT.R.clips.filter(c => c.pattern === r.pattern).length; return r.steps + ' steps · ' + (n ? n + (n === 1 ? ' clip' : ' clips') : 'not used yet'); }, color: r => r.color},
  samples: {kind: 'sample', id: 'sample', title: 'Samples', hint: 'Recipes of partials', sub: r => r.about, color: () => null},
  instruments: {kind: 'instrument', id: 'instrument', title: 'Instruments', hint: 'Samplers', sub: r => 'plays ' + ((LOFT.find('channels', {channel: r.channel}) || {}).name || r.channel), color: r => (LOFT.find('channels', {channel: r.channel}) || {}).color},
  units: {kind: 'unit', id: 'unit', title: 'Effects', hint: 'Drag onto a mixer strip', sub: r => r.about, color: () => null},
  sounds: {kind: 'sound', id: 'sound', title: 'Sounds', hint: 'Drag onto a track of the same kind', sub: r => r.kind + ' · ' + r.about, color: r => (LOFT.R.channels.find(c => c.sound === r.sound) || {}).color},
};
const selKind = {pattern: 'pattern', sample: 'sample', instrument: 'instrument'};

LOFT.view('browser', body => {
  const panel = LOFT.find('panels', {panel: 'browser'}) || {}, tables = (panel.tables || 'patterns').split('|').filter(t => KIND[t] && LOFT.R[t]);
  let saved = {}; try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {} if (!saved || typeof saved !== 'object' || Array.isArray(saved)) saved = {};   // a damaged store reads as nothing kept
  const S = {open: Object.assign({patterns: true, instruments: true}, saved.open || {}), q: '', focus: null, typed: '', typedAt: 0};
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify({open: S.open})); } catch (e) {} };
  body.classList.add('br-body');
  const search = h('input.br-search', {type: 'search', placeholder: 'Find a pattern, sound, effect…', 'aria-label': 'Find in the browser', oninput: () => { S.q = search.value.trim().toLowerCase(); paint(); },
    onkeydown: e => { if (e.key === 'ArrowDown'){ e.preventDefault(); const f = tree.querySelector('[role=treeitem][tabindex="0"]') || tree.querySelector('[role=treeitem]'); if (f) f.focus(); } }});
  const count = h('div.br-count.lf-hint', {'aria-live': 'polite'}), tree = h('div.br-tree', {role: 'tree', 'aria-label': 'Everything you can put into the song'});
  body.appendChild(search); body.appendChild(count); body.appendChild(tree);
  if (LOFT.songs) body.appendChild(LOFT.songs.list());
  if (LOFT.listen) body.appendChild(LOFT.listen.shelf());
  if (LOFT.score) body.appendChild(h('button.br-open', {type: 'button', text: 'Open a score…', title: 'A MusicXML or MIDI file becomes the song, as rows, in one edit', onclick: () => LOFT.score.pick()})), body.appendChild(LOFT.score.button());

  const nameOf = (t, r) => r.name || r[KIND[t].id];
  const match = (t, r) => !S.q || (nameOf(t, r) + ' ' + (r.about || '') + ' ' + (r.kind || '')).toLowerCase().indexOf(S.q) >= 0;
  const selTrack = () => LOFT.sel.track || (LOFT.R.tracks.slice().sort((a, b) => a.order - b.order)[0] || {}).track;
  const chName = t => (LOFT.find('channels', {channel: t}) || {}).name || t;

  // hear a row where it can be heard: a sample or instrument through its channel, a sound through a channel that uses it
  function hear(t, r){ if (t === 'instruments'){ const ch = LOFT.find('channels', {channel: r.channel}); return ch && LOFT.audition(r.channel, LOFT.midi(ch.root), .8, .6); }
    if (t === 'samples'){ const z = LOFT.R.zones.find(x => x.sample === r.sample), i = z && LOFT.find('instruments', {instrument: z.instrument}); if (!i) return false; const lo = LOFT.midi(z.low), hi = LOFT.midi(z.high), root = LOFT.midi(r.root); return LOFT.audition(i.channel, LOFT.clamp(root, lo, hi), .8, .8); }
    if (t === 'sounds'){ const ch = LOFT.R.channels.find(c => c.sound === r.sound); return ch && LOFT.audition(ch.channel, ch.kind === 'drum' ? null : LOFT.midi(ch.root), .8, .4); }
    return false; }
  function pick(t, r, quiet){ const k = KIND[t]; if (selKind[k.kind]) LOFT.select(k.kind, r[k.id]); if (t === 'instruments') LOFT.select('track', r.channel);
    lensOf(t, r); if (!quiet && !hear(t, r)) FEEL.play('tick'); }
  function lensOf(t, r){ const k = KIND[t]; LOFT.lens({table: t, key: k.id + '=' + r[k.id], col: t === 'patterns' ? 'steps' : t === 'sounds' ? 'voice' : t === 'instruments' ? 'channel' : t === 'samples' ? 'root' : 'name', value: t === 'patterns' ? r.steps : t === 'sounds' ? r.voice : t === 'instruments' ? r.channel : t === 'samples' ? r.root : r.name, note: k.hint}); }
  // what Enter (and the menu) does with a row: the keyboard path for every drag
  function actions(t, r){ const k = KIND[t], tr = selTrack(), out = [];
    if (t === 'patterns'){ const bar = Math.floor(LOFT.pos() / 16) + 1;
      out.push({t: `Add to ${chName(tr)} at the playhead`, hint: 'bar ' + bar, off: !LOFT.arrange, why: 'The arrangement is not on this page', run: () => LOFT.arrange.addClip(r.pattern, tr, bar)});
      out.push({t: 'New clips play this pattern', tick: LOFT.sel.pattern === r.pattern, run: () => { LOFT.select('pattern', r.pattern); FEEL.play('tick'); }}); }
    else if (t === 'sounds'){ out.push({t: `Use on ${chName(tr)}`, off: !LOFT.arrange, why: 'The arrangement is not on this page', run: () => LOFT.arrange.setSound(tr, r.sound)}); out.push({t: 'Hear it', off: !LOFT.R.channels.some(c => c.sound === r.sound), why: 'No track plays this sound yet, so there is nothing to play it through', run: () => { if (!hear(t, r)) LOFT.toast('Sound is off'); }}); }
    else if (t === 'units'){ const st = LOFT.sel.strip || tr; out.push({t: `Add to the ${chName(st)} strip`, off: !(LOFT.mixer && LOFT.mixer.addUnit), why: 'Open the Mixer and drag this onto a strip', run: () => LOFT.mixer.addUnit(st, r.unit)}); }
    else if (t === 'instruments'){ out.push({t: 'Open in the Instrument panel', run: () => { pick(t, r, true); LOFT.openPanel('instrument'); }}); out.push({t: 'Hear it', run: () => { if (!hear(t, r)) LOFT.toast('Sound is off'); }}); }
    else if (t === 'samples'){ out.push({t: 'Open in the Instrument panel', run: () => { pick(t, r, true); const z = LOFT.R.zones.find(x => x.sample === r.sample); if (z) LOFT.select('instrument', z.instrument); LOFT.openPanel('instrument'); }}); out.push({t: 'Hear it', off: !LOFT.R.zones.some(x => x.sample === r.sample), why: 'No instrument plays this sample yet', run: () => { if (!hear(t, r)) LOFT.toast('Sound is off'); }}); }
    out.push('-'); out.push({t: 'See its row', run: () => { LOFT.openPanel('rows'); LOFT.emit('showtable', {table: t}); }});
    return {head: nameOf(t, r), items: out}; }

  function paint(){ const had = tree.contains(document.activeElement) ? S.focus : null; while (tree.firstChild) tree.removeChild(tree.firstChild); let shown = 0, total = 0;
    tables.forEach(t => { const k = KIND[t], rows = LOFT.R[t].filter(r => match(t, r)), open = S.q ? rows.length > 0 : !!S.open[t]; total += LOFT.R[t].length; shown += rows.length; if (S.q && !rows.length) return;
      const fid = 'f:' + t, folder = h('div.br-folder', {role: 'treeitem', 'aria-expanded': String(open), 'aria-level': 1, tabindex: -1, 'data-id': fid, 'data-folder': t, title: k.hint + '. The ' + t + ' table'},
        h('i.br-caret', {'aria-hidden': 'true'}), h('span.br-ftitle', {text: k.title}), h('small', {text: rows.length + (S.q ? ' of ' + LOFT.R[t].length : '')}));
      tree.appendChild(folder);
      if (!open) return; const group = h('div.br-group', {role: 'group', 'aria-label': k.title});
      rows.forEach(r => { const id = t + ':' + r[k.id], col = k.color(r), isSel = selKind[k.kind] && LOFT.sel[k.kind] === r[k.id];
        const item = h('div.br-item', {role: 'treeitem', 'aria-level': 2, 'aria-selected': String(!!isSel), tabindex: -1, draggable: 'true', 'data-id': id, 'data-table': t, 'data-key': r[k.id], title: (r.about ? r.about + '. ' : '') + k.hint},
          h('i.br-dot', {style: col ? {background: col} : null, class: 'br-dot' + (col ? '' : ' br-dot-' + k.kind)}), h('span.br-text', {}, h('b', {text: nameOf(t, r)}), h('small', {text: k.sub(r)})), h('i.br-grab', {'aria-hidden': 'true'}));
        if (isSel) item.classList.add('br-sel'); group.appendChild(item); });
      tree.appendChild(group); });
    count.textContent = S.q ? (shown ? shown + ' of ' + total + ' match' : 'Nothing matches “' + search.value.trim() + '”') : '';
    const items = [...tree.querySelectorAll('[role=treeitem]')], cur = items.find(i => i.dataset.id === S.focus) || items[0]; if (cur){ cur.tabIndex = 0; S.focus = cur.dataset.id; if (had) cur.focus({preventScroll: true}); } }
  const rowOf = el => { const t = el.dataset.table; return t ? LOFT.R[t].find(r => r[KIND[t].id] === el.dataset.key) : null; };
  function focusItem(el){ if (!el) return; tree.querySelectorAll('[tabindex="0"]').forEach(x => { x.tabIndex = -1; }); el.tabIndex = 0; S.focus = el.dataset.id; el.focus(); el.scrollIntoView({block: 'nearest'}); }
  function toggle(t, open){ S.open[t] = open == null ? !S.open[t] : open; keep(); S.focus = 'f:' + t; paint(); const f = tree.querySelector(`[data-id="f:${t}"]`); if (f) f.focus(); FEEL.play(S.open[t] ? 'open' : 'close'); }

  tree.addEventListener('click', e => { const f = e.target.closest('.br-folder'); if (f){ toggle(f.dataset.folder); return; } const it = e.target.closest('.br-item'); if (!it) return; const r = rowOf(it); S.focus = it.dataset.id; pick(it.dataset.table, r); paint(); const again = tree.querySelector(`[data-id="${CSS.escape(it.dataset.id)}"]`); if (again) again.focus({preventScroll: true}); });
  tree.addEventListener('dblclick', e => { const it = e.target.closest('.br-item'); if (!it) return; const a = actions(it.dataset.table, rowOf(it)).items[0]; if (a && a.run && !a.off) a.run(); else if (a && a.off) LOFT.toast(a.why); });
  tree.addEventListener('focusin', e => { const it = e.target.closest('.br-item'); if (it){ S.focus = it.dataset.id; lensOf(it.dataset.table, rowOf(it)); } else { const f = e.target.closest('.br-folder'); if (f){ S.focus = f.dataset.id; LOFT.lens({table: f.dataset.folder, key: LOFT.R[f.dataset.folder].length + ' rows', note: KIND[f.dataset.folder].hint}); } } });
  tree.addEventListener('pointerover', e => { const it = e.target.closest('.br-item'); if (it) lensOf(it.dataset.table, rowOf(it)); });
  tree.addEventListener('keydown', e => { const el = e.target.closest('[role=treeitem]'); if (!el || e.ctrlKey || e.metaKey || e.altKey) return; const items = [...tree.querySelectorAll('[role=treeitem]')], i = items.indexOf(el), folder = el.dataset.folder, k = e.key;
    if (k === 'ArrowDown'){ e.preventDefault(); focusItem(items[Math.min(items.length - 1, i + 1)]); }
    else if (k === 'ArrowUp'){ e.preventDefault(); if (i === 0) search.focus(); else focusItem(items[i - 1]); }
    else if (k === 'Home'){ e.preventDefault(); focusItem(items[0]); } else if (k === 'End'){ e.preventDefault(); focusItem(items[items.length - 1]); }
    else if (k === 'ArrowRight'){ e.preventDefault(); if (folder){ if (el.getAttribute('aria-expanded') !== 'true') toggle(folder, true); else focusItem(items[i + 1]); } }
    else if (k === 'ArrowLeft'){ e.preventDefault(); if (folder){ if (el.getAttribute('aria-expanded') === 'true') toggle(folder, false); } else focusItem(tree.querySelector(`[data-id="f:${el.dataset.table}"]`)); }
    else if (k === 'Enter'){ e.preventDefault(); if (folder) toggle(folder); else { const r = rowOf(el), a = actions(el.dataset.table, r).items[0]; pick(el.dataset.table, r, true); if (a.off){ LOFT.toast(a.why); FEEL.play('refuse'); } else a.run(); paint(); const again = tree.querySelector(`[data-id="${CSS.escape(el.dataset.id)}"]`); if (again) again.focus({preventScroll: true}); } }
    else if (k === ' '){ e.preventDefault(); e.stopPropagation(); if (folder) toggle(folder); else { pick(el.dataset.table, rowOf(el)); paint(); const again = tree.querySelector(`[data-id="${CSS.escape(el.dataset.id)}"]`); if (again) again.focus({preventScroll: true}); } }
    else if (k.length === 1 && /\S/.test(k)){ const now = performance.now(); S.typed = now - S.typedAt < 700 ? S.typed + k.toLowerCase() : k.toLowerCase(); S.typedAt = now; const from = S.typed.length > 1 ? i : i + 1;
      const hit = items.slice(from).concat(items.slice(0, from)).find(x => (x.querySelector('b, .br-ftitle').textContent || '').toLowerCase().indexOf(S.typed) === 0); if (hit){ e.preventDefault(); e.stopPropagation(); focusItem(hit); } } });
  LOFT.menuOn(tree, e => { const it = e.target.closest('.br-item'); if (!it) return null; return actions(it.dataset.table, rowOf(it)); });

  // dragging: the payload rides in dataTransfer, and in LOFT.dragging so a target can show where it will land
  tree.addEventListener('dragstart', e => { const it = e.target.closest('.br-item'); if (!it){ e.preventDefault(); return; } const t = it.dataset.table, d = {kind: KIND[t].kind, id: it.dataset.key};
    e.dataTransfer.setData(MIME, JSON.stringify(d)); e.dataTransfer.setData('text/plain', JSON.stringify(d)); e.dataTransfer.effectAllowed = 'copy'; LOFT.dragging = d; it.classList.add('br-dragging'); document.body.classList.add('br-drag-' + d.kind); FEEL.play('unsnap');
    if (selKind[d.kind]) LOFT.select(d.kind, d.id); });
  tree.addEventListener('dragend', e => { const it = e.target.closest('.br-item'); if (it) it.classList.remove('br-dragging'); if (LOFT.dragging) document.body.classList.remove('br-drag-' + LOFT.dragging.kind); LOFT.dragging = null; });

  LOFT.on('change', paint); LOFT.on('select', d => { if (selKind[d.kind]) paint(); });
  paint(); return {};
});
})();
