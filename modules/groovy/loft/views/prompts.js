// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft, prompts: the song built again from an empty studio by the eight prompts in receipt/prompts.md. The
// prompts were written down first; each went to a fresh agent that could only propose rows; the rows went through
// LOFT.propose (one edit, held to the rules) and what was accepted is kept in receipt/steps. This panel replays that:
// the studio is emptied, each prompt is typed, its rows land as one edit, and the panels redraw from the rows. It
// replays what happened; it does not call a model. The Loft's code was not built this way, and the panel says so.
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL, RUN = window.LOFT_BUILD; if (!LOFT || !RUN || !RUN.steps.length) return;
const h = LOFT.h, steps = RUN.steps, sleep = ms => new Promise(r => setTimeout(r, ms));
const rowsText = by => Object.keys(by).sort((a, b) => by[b] - by[a]).map(t => by[t] + ' ' + t).join(', ');
const total = by => Object.keys(by).reduce((n, t) => n + by[t], 0);
let at = -1, busy = false, halt = false, bar = null, paintList = () => {};   // at: -1 the shipped song (or your own), 0 the empty studio, n after prompt n

// the dock panel that draws the most of what a step added (params are a tall table and belong to whatever owns them)
function showFor(s){ const dock = LOFT.all('panels', {area: 'dock'}).slice().sort((a, b) => a.order - b.order); let best = null, n = 0;
  dock.forEach(p => (p.tables || '').split('|').forEach(t => { if (t !== 'params' && (s.rows[t] || 0) > n){ n = s.rows[t]; best = p.panel; } })); return best; }

function floatBar(){ if (bar) return bar; const el = h('div.pb-bar', {role: 'status', 'aria-live': 'polite'}), n = h('b.pb-n'), text = h('p.pb-text'), land = h('p.pb-land'), stop = h('button', {type: 'button', text: 'Stop', onclick: () => { halt = true; }}), play = h('button.pb-play', {type: 'button', text: '▶ Play it', hidden: true, onclick: () => { LOFT.seek && LOFT.seek(0); LOFT.play(); hide(); }}), close = h('button', {type: 'button', text: 'Close', hidden: true, onclick: () => hide()});
  el.appendChild(h('div.pb-head', {}, n, h('span.sp'), stop, play, close)); el.appendChild(text); el.appendChild(land); document.querySelector('.lf-app').appendChild(el);
  const hide = () => { el.hidden = true; };
  return (bar = {el, n, text, land, stop, play, close, hide}); }

function empty(){ if (LOFT.playing) LOFT.stop(); if (!LOFT.load(RUN.empty, 'An empty studio')) return false; at = 0; return true; }
function land(i){ const s = steps[i], r = LOFT.propose(s.ops, 'Prompt ' + s.n + ': ' + s.title); if (!r.ok){ LOFT.toast('Prompt ' + s.n + ' did not land: ' + r.why[0]); return null; }
  at = i + 1; const inst = (s.ops.add || []).find(a => a.table === 'instruments'); if (inst) LOFT.select('instrument', inst.row.instrument); return r; }

// replay from the empty studio up to prompt `to` (all of them by default). fast: no typing and no pauses (also what less motion gets)
async function run(o){ o = o || {}; if (busy) return false; const to = Math.min(o.to || steps.length, steps.length), fast = o.fast, quick = fast || FEEL.calm(); busy = true; halt = false;
  const B = floatBar(); B.el.hidden = !!fast; B.stop.hidden = false; B.play.hidden = B.close.hidden = true; B.land.textContent = ''; B.text.textContent = ''; B.n.textContent = 'An empty studio';
  let ok = empty(); paintList(); if (ok && !quick){ B.text.textContent = 'Groovy\'s sounds, channels and patterns, the Loft\'s rules and dials, one master strip. No tracks, clips, mixer, effects or instruments.'; await sleep(1600); }
  for (let i = 0; ok && i < to && !halt; i++){ const s = steps[i]; B.n.textContent = 'Prompt ' + s.n + ' of ' + steps.length + ': ' + s.title; B.land.textContent = ''; B.el.classList.remove('pb-landed');
    if (quick) B.text.textContent = s.prompt; else { const per = Math.max(2, Math.ceil(s.prompt.length / 150)); for (let c = 0; c <= s.prompt.length && !halt; c += per){ B.text.textContent = s.prompt.slice(0, c); await sleep(16); } B.text.textContent = s.prompt; await sleep(350); }
    if (halt) break; const r = land(i); if (!r){ ok = false; break; }
    B.land.textContent = '+ ' + rowsText(r.rows) + '. One edit; Undo takes it back.'; B.el.classList.add('pb-landed'); if (!fast){ FEEL.play('drop'); const p = showFor(s); if (p) LOFT.openPanel(p); }
    paintList(); if (!quick) await sleep(1900); }
  busy = false; B.stop.hidden = true; B.close.hidden = false; paintList();
  if (ok && !halt && at === steps.length){ B.n.textContent = 'Built by ' + steps.length + ' prompts'; B.text.textContent = 'Every prompt wrote rows and nothing else: ' + steps.reduce((n, s) => n + total(s.rows), 0) + ' rows in ' + steps.length + ' edits.'; B.land.textContent = ''; B.play.hidden = false; if (!fast) FEEL.play('done'); }
  else if (halt){ B.n.textContent = 'Stopped after ' + (at > 0 ? 'prompt ' + at : 'the empty studio'); B.land.textContent = ''; }
  return ok; }
LOFT.build = {steps, run, get at(){ return at; }, get busy(){ return busy; }, showFor};

LOFT.view('prompts', body => { body.classList.add('pb-body');
  const sum = steps.reduce((n, s) => n + total(s.rows), 0), refusals = steps.reduce((n, s) => n + s.refused.length, 0);
  body.appendChild(h('div.pb-intro', {},
    h('p', {}, h('b', {text: 'This song can be built again by prompts. '}), 'These ' + steps.length + ' prompts were written down before any was run. Each went to a fresh agent that could only propose rows, and the page\'s own rules accepted or refused them: ' + sum + ' rows, ' + (refusals ? refusals + ' refusals kept' : 'no refusals') + '. Replaying empties the studio and lands each answer as one edit.'),
    h('p.lf-hint', {text: 'What this is not: the Loft\'s code and the song it ships with were written by hand, by agents working from briefs. The replay shows the recorded answers; it does not call a model. Replaying replaces your own edits; "Back to the shipped song" brings the first song back.'}),
    h('div.pb-acts', {}, h('button.pb-go', {type: 'button', 'data-run': 'all', text: '▶ Replay the build', onclick: () => run()}), h('button', {type: 'button', 'data-run': 'fast', text: 'Build it at once', title: 'All eight prompts with no typing or pauses', onclick: () => run({fast: true}).then(() => { const B = floatBar(); B.el.hidden = false; })}), h('button', {type: 'button', 'data-run': 'back', text: 'Back to the shipped song', onclick: () => { if (busy) return; LOFT.reset(); at = -1; if (bar) bar.hide(); paintList(); }}))));
  const list = h('ol.pb-list'); body.appendChild(list);
  paintList = () => { while (list.firstChild) list.removeChild(list.firstChild);
    steps.forEach((s, i) => { const done = at > i, li = h('li', {class: done ? 'pb-done' : at === i ? 'pb-next' : null, 'data-step': s.n},
      h('div.pb-card', {}, h('h3', {}, h('span.pb-num', {text: s.n}), s.title, h('small', {text: done ? ' landed' : at === i ? ' next' : ''})), h('p.pb-words', {text: s.prompt}),
        h('p.pb-rows', {}, h('span', {text: '+ ' + rowsText(s.rows)}), h('small', {text: ' · accepted on try ' + s.tries + (s.refused.length ? ' · refused first: ' + s.refused.map(r => r[0]).join(' | ') : '')})),
        h('button', {type: 'button', 'data-to': s.n, text: 'Replay up to here', onclick: () => run({to: s.n})})));
      list.appendChild(li); }); };
  paintList(); LOFT.on('change', d => { if (!busy && d && d.label === 'Back to the shipped song'){ at = -1; paintList(); } });
  return {}; });
})();
