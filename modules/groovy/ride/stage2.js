// Stage 2 additions that sit on the DAW's public face (window.DAW): looks from themes.csv, and the session card from
// card.csv. Both are rows: a look is CSS variables, a card line is a named measure over the edit rows.
(function () {
  const D = window.DAW; if (!D) return;
  const R = D.rows, root = document.documentElement;
  // looks
  const looks = [...new Set((R.themes || []).map(r => r.theme))];
  function theme(name) {
    if (!looks.length) return; name = name || looks[(looks.indexOf(D.look) + 1) % looks.length];
    for (const r of R.themes) root.style.removeProperty(r.var);   // back to the stylesheet first
    for (const r of R.themes.filter(r => r.theme === name)) root.style.setProperty(r.var, r.value);
    D.look = name; document.body.dataset.look = name; try { localStorage.setItem('groovy-look', name); } catch (e) {}
    D.say('Look: ' + name + ' (themes.csv)'); D.changed('look');
  }
  D.look = looks[0]; D.theme = theme;
  try { const saved = localStorage.getItem('groovy-look'); if (saved && saved !== looks[0] && looks.includes(saved)) theme(saved); } catch (e) {}

  // minutes playing: the transport's own state, sampled
  let played = 0, last = performance.now();
  setInterval(() => { const now = performance.now(); if (D.st.playing) played += now - last; last = now; }, 500);

  const flat = ops => ops.flatMap(o => o.op === 'group' ? flat(o.ops) : [o]);
  const MEASURE = {
    top_control() { const n = {}; for (const o of flat(D.st.edits)) if (o.op === 'set' && o.what && /\./.test(o.what)) n[o.what] = (n[o.what] || 0) + 1;
      const top = Object.entries(n).sort((a, b) => b[1] - a[1])[0]; return top ? top[0] + ' (' + top[1] + ' turns)' : 'none yet'; },
    notes_added: () => flat(D.st.edits).filter(o => o.op === 'add' && o.table === 'notes').length,
    notes_removed: () => flat(D.st.edits).filter(o => o.op === 'del' && o.table === 'notes').length,
    edits: () => D.st.edits.length,
    play_minutes: () => (played / 60000).toFixed(1),
    async lufs() { const v = await D.loudness(await D.render()); return isFinite(v) ? v.toFixed(1) + ' LUFS' : 'quiet'; },
  };
  async function card() {
    let box = document.getElementById('card');
    if (!box) { box = document.createElement('div'); box.id = 'card'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Session card'); document.body.appendChild(box);
      box.addEventListener('click', e => { if (e.target.closest('[data-x]')) box.hidden = true; }); }
    box.hidden = false; box.innerHTML = '<div class="cd"><b>Your session</b><p>Counting the rows…</p></div>';
    const lines = []; for (const r of R.card || []) { const f = MEASURE[r.measure]; lines.push([r.label, f ? await f() : 'no measure ' + r.measure]); }
    const t = (R.song.find(r => r.key === 'title') || {}).value || 'Untitled';
    box.innerHTML = `<div class="cd"><small>Groovy · session card</small><b>${esc(t)}</b>${lines.map(([a, b]) => `<div class="cl"><span>${esc(a)}</span><em>${esc(String(b))}</em></div>`).join('')}` +
      `<p>Every number is counted from this session's edit rows; nothing is guessed.</p><button class="btn" data-x>Close</button></div>`;
    D.cardLines = lines; return lines;
  }
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  D.card = card;
})();
