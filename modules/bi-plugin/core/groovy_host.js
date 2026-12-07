// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy inside a host (Tableau viz extension or Power BI visual). The host's rows become Groovy's notes
// (core/groovy_rows.js) and the toy itself is modules/groovy/toyview.js, unchanged. This file only decides what the
// host can do:
//   - One sound engine (AudioContext) per visual, made suspended and handed to every toy it draws, so it survives a
//     redraw. It starts on a click inside the visual, never on load (hosts and browsers block sound without a click);
//     the toy says in its own bar when sound is off, and plays visually.
//   - A host redraws often (resize, hover, a filter elsewhere). The toy keeps playing unless the notes changed; when
//     they do (a filter while it plays), the new notes go into the running toy (toy.setRows) so the beat carries on.
//   - Less motion: the system setting, as the host passes it through.
// GroovyHost.render(el, rows, roles, {source, shipped, mode: 'song'|'pattern', bpm}) -> {toy, tables, refused, notes}
// GroovyHost.dispose(el): stop and drop the toy (Power BI calls it when the visual is removed).
(function (root) {
  'use strict';
  const states = new WeakMap();   // el -> {sig, out, ctx, mode}
  const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const clampBpm = b => (+b > 0 ? Math.min(240, Math.max(40, Math.round(+b))) : undefined);
  function bar(source, r) {
    const b = make('div', 'rh-bar');
    if (r.tables) b.appendChild(make('span', 'rh-src', `${r.tables.notes.length.toLocaleString('en-US')} notes · ${source}`));
    const said = r.notes.concat(r.refused);
    if (said.length && r.tables) {
      const lead = r.dropped ? `${r.dropped.toLocaleString('en-US')} row${r.dropped === 1 ? '' : 's'} not played` : (r.refused.length ? 'Some values not used' : 'How the rows were read');
      const d = make('details', 'rh-said'), s = make('summary', null, lead);
      d.appendChild(s); const ul = make('ul'); said.forEach(t => ul.appendChild(make('li', null, t))); d.appendChild(ul); b.appendChild(d);
    }
    return b;
  }
  function engine(st) {
    if (st.ctx !== undefined) return st.ctx;
    const AC = root.AudioContext || root.webkitAudioContext;
    try { st.ctx = AC ? new AC() : null; } catch (e) { st.ctx = null; }   // made suspended; the first click inside resumes it
    return st.ctx;
  }

  function render(el, rows, roles, o) {
    const st = states.get(el) || {};
    states.set(el, st);
    const r = root.GroovyRows.fromHost(rows, roles, o.shipped, o.optional);
    if (o.note) r.notes.push(o.note);   // what the host itself said (Power BI: only the first rows were sent)
    // one pattern has no song to step through: loop it
    const mode = o.mode === 'pattern' || !r.tables || r.tables.song.length < 2 ? 'pattern' : 'song', bpm = clampBpm(o.bpm);
    // sorted, and without row numbers: the same rows in another order (a sort elsewhere) are the same song
    const said = r.notes.concat(r.refused).map(t => t.replace(/^Row \d+: /, '')).sort();
    const notesSig = r.tables ? r.tables.patterns.map(x => JSON.stringify(x)).sort().join() + r.tables.notes.map(x => JSON.stringify(x)).sort().join() + JSON.stringify(r.tables.song) : 'none';
    const sig = notesSig + '|' + said.join('|') + '|' + mode + '|' + (bpm || '');
    if (st.out && st.sig === sig && el.isConnected && el.querySelector('.rh-stage')) return st.out;

    const old = st.out && st.out.toy, wasPlaying = !!(old && old.state && old.state.playing);
    // same visual, new notes, and the toy can take them: swap them in and keep the clock, the step and the sound
    if (old && r.tables && typeof old.setRows === 'function' && st.mode === mode) {
      old.setRows(r.tables);
      if (bpm && old.setTempo) old.setTempo(bpm);
      el.replaceChild(bar(o.source, r), el.querySelector('.rh-bar'));
      st.sig = sig; st.out = {toy: old, tables: r.tables, refused: r.refused, notes: r.notes};
      root.__groovy = st.out;
      return st.out;
    }
    if (old && old.destroy) { try { old.destroy(); } catch (e) { /* the old toy is going anyway */ } }
    const top = bar(o.source, r), stage = make('div', 'rh-stage');
    el.replaceChildren(top, stage);
    let toy = null;
    if (!r.tables) {
      const msg = make('div', 'rh-refused', r.refused[0] || 'Nothing to play.'); msg.setAttribute('role', 'status');
      stage.appendChild(msg);
    } else {
      const reduced = !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
      toy = root.ToyView.draw(stage, r.tables, {audio: engine(st), reducedMotion: reduced, mode, bpm});
      // the notes changed while it played (a filter): carry on playing
      if (wasPlaying && toy.play) toy.play();
    }
    st.sig = sig; st.mode = mode;
    st.out = {toy, tables: r.tables, refused: r.refused, notes: r.notes};
    root.__groovy = st.out;
    return st.out;
  }
  function dispose(el) {
    const st = states.get(el);
    if (!st) return;
    if (st.out && st.out.toy && st.out.toy.destroy) { try { st.out.toy.destroy(); } catch (e) { /* going anyway */ } }
    if (st.ctx && st.ctx.close) { try { st.ctx.close(); } catch (e) { /* already closed */ } }
    states.delete(el);
  }
  root.GroovyHost = {render, dispose};
})(typeof window !== 'undefined' ? window : globalThis);
