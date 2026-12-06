// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Rowdy inside a host (Tableau viz extension or Power BI visual). The host's rows become Rowdy's notes
// (core/rowdy_rows.js) and the toy itself is modules/rowdy/toyview.js, unchanged. This file only decides what the
// host can do:
//   - Sound starts on a click inside the visual, never on load (hosts and browsers block sound without a click).
//     If the host still keeps sound off, the toy plays visually and the bar says so in words.
//   - A host redraws often (resize, hover, a filter elsewhere). The toy keeps playing unless the notes themselves
//     changed, so a resize never stops the beat.
//   - Less motion: the system setting, as the host passes it through.
// RowdyHost.render(el, rows, roles, {source, shipped, mode: 'song'|'pattern', bpm}) -> {toy, tables, refused, notes}
(function (root) {
  'use strict';
  let last = null;
  const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  function bar(source, r) {
    const b = make('div', 'rh-bar');
    const n = r.tables ? r.tables.notes.length : 0;
    b.appendChild(make('span', 'rh-src', `${n.toLocaleString('en-US')} notes from ${source}`));
    const said = r.notes.concat(r.refused);
    if (said.length) {
      const d = make('details', 'rh-said'), s = make('summary', null, r.refused.length ? `${r.dropped} row${r.dropped === 1 ? '' : 's'} not played` : 'How the rows were read');
      d.appendChild(s); const ul = make('ul'); said.forEach(t => ul.appendChild(make('li', null, t))); d.appendChild(ul); b.appendChild(d);
    }
    b.appendChild(make('span', 'rh-sound', ''));
    return b;
  }
  function soundNote(el, text) { const s = el.querySelector('.rh-sound'); if (s) s.textContent = text; }

  function render(el, rows, roles, o) {
    const r = root.RowdyRows.fromHost(rows, roles, o.shipped);
    const mode = o.mode === 'pattern' ? 'pattern' : 'song', bpm = +o.bpm > 0 ? +o.bpm : undefined;
    // sorted: a host that sends the same rows in another order (a sort elsewhere) hasn't changed the song; what the bar
    // says (refusals, scaling notes) is part of it, so a newly refused row always shows
    const sig = (r.tables ? r.tables.patterns.map(x => JSON.stringify(x)).sort().join() + r.tables.notes.map(x => JSON.stringify(x)).sort().join() + JSON.stringify(r.tables.song) : 'none') + '|' + r.notes.concat(r.refused).join('|') + '|' + mode + '|' + (bpm || '');
    if (last && last.el === el && last.sig === sig && el.isConnected && el.querySelector('.rh-stage')) return last.out;
    if (last && last.out.toy && last.out.toy.destroy) { try { last.out.toy.destroy(); } catch (e) { /* the old toy is going anyway */ } }
    const top = bar(o.source, r), stage = make('div', 'rh-stage');
    el.replaceChildren(top, stage);
    let toy = null;
    if (!r.tables) {
      stage.appendChild(make('div', 'rh-refused', r.refused[0] || 'Nothing to play.'));
    } else {
      const reduced = !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
      const canSound = typeof root.AudioContext === 'function' || typeof root.webkitAudioContext === 'function';
      soundNote(el, canSound ? 'Click Play to hear it.' : 'This host has no sound engine, so the beat plays visually.');
      toy = root.ToyView.draw(stage, r.tables, {
        audio: canSound ? 'on-click' : null, reducedMotion: reduced, mode, bpm,
        // the toy reports sound's state right after the first click; a context can still be starting then, so a
        // 'suspended' answer is read again a moment later before the bar says the host kept sound off
        onSound: state => {
          const said = st => soundNote(el, st === 'running' ? '' : 'This host kept sound off, so the beat plays visually.');
          if (state === 'running') return said(state);
          setTimeout(() => said(toy && toy.state ? toy.state.sound : state), 700);
        },
      });
    }
    const out = {toy, tables: r.tables, refused: r.refused, notes: r.notes};
    last = {el, sig, out};
    root.__rowdy = out;
    return out;
  }
  root.RowdyHost = {render};
})(typeof window !== 'undefined' ? window : globalThis);
