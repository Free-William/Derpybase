// Playback: a walkthrough is rows (rows/daw/playback.csv: t, act, target, track, value, say), played by the DAW's own
// engine, so you see the controls move and hear the result. Pause, scrub back, change speed: rewinding restores the
// song as it was at t=0 and re-applies every row up to the new time without sound, so any moment is reproducible.
// acts: chapter (a named mark), say (a caption), set (a bind to a value, the control lights up), tab, focus, seek,
// play, stop, loop (a bar range like 8-16, or off), scene, note (add a note row: value = pattern:step:pitch:len:vel), undo.
(function () {
  const D = window.DAW; if (!D || !D.rows.playback || !D.rows.playback.length) return;
  const rows = D.rows.playback.map((r, i) => ({ ...r, i, t: +r.t })).filter(r => isFinite(r.t)).sort((a, b) => a.t - b.t || a.i - b.i);
  const end = rows.length ? rows[rows.length - 1].t + 2 : 0;
  const pb = { t: 0, on: false, speed: 1, next: 0, base: null, last: 0, raf: 0 };

  function light(r) {
    const w = D.widgets.find(w => w.row.binds === r.target && (!r.track || !w.el.dataset.track || w.el.dataset.track === r.track))
      || D.widgets.find(w => w.row.id === r.target);
    if (!w) return; w.el.classList.add('pb-lit'); clearTimeout(w.pbT); w.pbT = setTimeout(() => w.el.classList.remove('pb-lit'), 900);
  }
  function apply(r, live) {
    const v = r.value;
    if (r.act === 'set') { D.set(r.target, isNaN(+v) ? v : +v, r.track || undefined); if (live) light(r); }
    else if (r.act === 'tab') D.tab(r.target);
    else if (r.act === 'focus') D.focus(r.target);
    else if (r.act === 'scene') D.scene(r.target || null);
    else if (r.act === 'seek') D.seek(+v);
    else if (r.act === 'play') { if (live) D.start(); }
    else if (r.act === 'stop') D.stop();
    else if (r.act === 'undo') D.undo();
    else if (r.act === 'loop') { if (v === 'off' || !v) D.st.loop = false; else { const [a, b] = String(v).split('-').map(Number);
      D.edit({ op: 'group', ops: [{ op: 'set', obj: D.song, attr: 'loop_start', from: D.song.loop_start, to: a }, { op: 'set', obj: D.song, attr: 'loop_end', from: D.song.loop_end, to: b }], what: 'loop' }, true); D.st.loop = true; } D.changed('loop'); }
    else if (r.act === 'note') { const [pattern, step, pitch, len, vel] = String(v).split(':');
      D.edit({ op: 'add', table: 'notes', row: { pattern, step: +step, pitch: +pitch, len: +len || 1, vel: +vel || 100, prob: 1, ratchet: 1 }, what: 'notes' }); }
    if (live && (r.say || r.act === 'chapter')) caption(r);
  }
  function caption(r) { const c = bar.querySelector('.pb-cap'); c.textContent = r.say || r.target; c.classList.remove('pb-new'); void c.offsetWidth; c.classList.add('pb-new'); }
  function seekTo(t) {
    const was = pb.on; pause(); D.stop();
    D.restore(JSON.parse(JSON.stringify(pb.base))); Object.assign(D.S.macro, pb.macro); Object.assign(D.play, pb.hands); D.st.loop = pb.loop; D.changed('all');
    pb.t = Math.max(0, Math.min(end, t)); pb.next = 0;
    let lastCap = null;
    while (pb.next < rows.length && rows[pb.next].t <= pb.t) { const r = rows[pb.next++]; apply(r, false); if (r.say || r.act === 'chapter') lastCap = r; }
    if (lastCap) caption(lastCap); draw(); if (was) resume();
  }
  function tick(now) {
    if (!pb.on) return; pb.t += (now - pb.last) / 1000 * pb.speed; pb.last = now;
    while (pb.next < rows.length && rows[pb.next].t <= pb.t) apply(rows[pb.next++], true);
    draw(); if (pb.t >= end) { pause(); D.stop(); return; } pb.raf = requestAnimationFrame(tick);
  }
  function resume() { if (pb.t >= end) return seekTo(0), resume(); pb.on = true; pb.last = performance.now();
    if (rows.some(r => r.act === 'play' && r.t <= pb.t) && !rows.some(r => r.act === 'stop' && r.t <= pb.t && r.t > lastPlay())) D.start();
    pb.raf = requestAnimationFrame(tick); draw(); }
  function lastPlay() { let t = -1; for (const r of rows) if (r.act === 'play' && r.t <= pb.t) t = r.t; return t; }
  function pause() { pb.on = false; cancelAnimationFrame(pb.raf); D.stop(true); draw(); }

  // the bar: play/pause, chapters on a scrubber, speed, caption. Rows decide the chapters; nothing here is per-walkthrough.
  const bar = document.createElement('div'); bar.id = 'pb'; bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', 'Playback');
  bar.innerHTML = '<button class="pb-go" aria-label="Play the walkthrough">▶</button><div class="pb-track"><div class="pb-fill"></div></div>' +
    '<button class="pb-sp" aria-label="Speed">1×</button><span class="pb-time">0:00</span><div class="pb-cap" aria-live="polite"></div>';
  (document.getElementById('a-editor') || document.body).appendChild(bar);
  const trk = bar.querySelector('.pb-track');
  for (const r of rows.filter(r => r.act === 'chapter')) { const m = document.createElement('button'); m.className = 'pb-ch'; m.style.left = (100 * r.t / end) + '%';
    m.title = r.target; m.setAttribute('aria-label', 'Chapter: ' + r.target); m.addEventListener('click', e => { e.stopPropagation(); seekTo(r.t); }); trk.appendChild(m); }
  trk.addEventListener('pointerdown', e => { const b = trk.getBoundingClientRect(); seekTo(end * (e.clientX - b.left) / b.width); });
  bar.querySelector('.pb-go').addEventListener('click', () => pb.on ? pause() : resume());
  bar.querySelector('.pb-sp').addEventListener('click', e => { pb.speed = pb.speed === 1 ? 2 : pb.speed === 2 ? 0.5 : 1; e.target.textContent = pb.speed + '×'; });
  function draw() { bar.classList.toggle('pb-idle', !pb.on); bar.querySelector('.pb-fill').style.width = (100 * pb.t / end) + '%'; bar.querySelector('.pb-go').textContent = pb.on ? '❚❚' : '▶';
    const s = Math.floor(pb.t); bar.querySelector('.pb-time').textContent = Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }

  pb.base = JSON.parse(JSON.stringify(D.snapshot())); pb.macro = { ...D.S.macro }; pb.hands = { ...D.play }; pb.loop = D.st.loop;   // macros and hands are not project rows
  D.playback = { rows, get t() { return pb.t; }, end, play: resume, pause, seek: seekTo, get on() { return pb.on; }, set speed(v) { pb.speed = v; } };
  draw();
})();
