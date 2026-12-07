// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, prompts: the studio built again from a plain one. It starts with no music at all: two panels (the rows
// and this one) and no other row. A kit of rows lands first (Groovy's sounds and patterns, the studio's rules, dials and
// panels; the panels are rows, so the music panels appear when their rows do). Then the eight prompts in
// receipt/prompts.md land, each as the rows a fresh agent proposed for it, through LOFT.propose (one edit, held to
// the rules). Then it is yours: every drag and turn shows here as the row it changes. The replay shows recorded
// answers; it does not call a model. The studio's code was not built this way, and the panel says so.
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL, RUN = window.LOFT_BUILD; if (!LOFT || !RUN || !RUN.steps.length) return;
const h = LOFT.h, steps = RUN.steps, sleep = ms => new Promise(r => setTimeout(r, ms));
const rowsText = by => Object.keys(by).sort((a, b) => by[b] - by[a]).map(t => by[t] + ' ' + t).join(', ');
const total = by => Object.keys(by).reduce((n, t) => n + by[t], 0);
const KIT = {kit: true, title: 'The music kit', ops: RUN.kit, rows: RUN.kit.add.reduce((by, a) => { by[a.table] = (by[a.table] || 0) + 1; return by; }, {}),
  prompt: 'Not a prompt: a kit of rows. Groovy\'s sounds, channels, patterns and notes, and the studio\'s rules, dials, effect kinds, findings and panels. The panels are rows too, so the music panels arrive with them.'};
const seq = [KIT].concat(steps);   // what lands, in order
let at = -1, busy = false, halt = false, bar = null, hands = false, paintList = () => {};   // at: -1 the shipped song (or your own), 0 the plain studio, 1 the kit is in, n + 1 after prompt n

// the dock panel that draws the most of what a step added (params are a tall table and belong to whatever owns them)
function showFor(s){ if (s.kit) return null; const dock = LOFT.all('panels', {area: 'dock'}).slice().sort((a, b) => a.order - b.order); let best = null, n = 0;
  dock.forEach(p => (p.tables || '').split('|').forEach(t => { if (t !== 'params' && (s.rows[t] || 0) > n){ n = s.rows[t]; best = p.panel; } })); return best; }

function floatBar(){ if (bar) return bar; const el = h('div.pb-bar', {role: 'status', 'aria-live': 'polite'}), n = h('b.pb-n'), text = h('p.pb-text'), land = h('p.pb-land'), stop = h('button', {type: 'button', text: 'Stop', onclick: () => { halt = true; }}), play = h('button.pb-play', {type: 'button', text: '▶ Play it', hidden: true, onclick: () => { if (LOFT.playing) LOFT.stop(); else { LOFT.seek(0); LOFT.play(); } }}), close = h('button', {type: 'button', text: 'Close', hidden: true, onclick: () => hide()});
  el.appendChild(h('div.pb-head', {}, n, h('span.sp'), stop, play, close)); el.appendChild(text); el.appendChild(land); document.querySelector('.lf-app').appendChild(el);
  const hide = () => { el.hidden = true; hands = false; };
  return (bar = {el, n, text, land, stop, play, close, hide}); }

// one row edit in words: the table, the row's key, and what changed
function opText(o){ if (!o.b) return '+ ' + o.t + ' · ' + o.k; if (!o.a) return '− ' + o.t + ' · ' + o.k;
  const cols = Object.keys(o.a).filter(c => String(o.a[c]) !== String(o.b[c])); return o.t + ' · ' + o.k + ': ' + cols.slice(0, 3).map(c => c + ' ' + o.b[c] + ' → ' + o.a[c]).join(', ') + (cols.length > 3 ? ', …' : ''); }
const opsText = ops => ops.length ? opText(ops[0]) + (ops.length > 1 ? '  (and ' + (ops.length - 1) + ' more row' + (ops.length > 2 ? 's' : '') + ')' : '') : '';
// by hand: the bar shows each move as the row it changes, while it is being made (live) and once it is one edit
function handsOn(){ const B = floatBar(); hands = true; B.el.hidden = false; B.el.classList.remove('pb-landed'); B.el.classList.add('pb-hands'); B.stop.hidden = true; B.play.hidden = B.close.hidden = false;
  B.n.textContent = 'Now by hand'; B.text.textContent = 'Drag a clip. Pull a fader. Turn a dial. Drag one strip onto another. Every move is a row edit, and it shows here as you make it.'; B.land.textContent = ''; }
LOFT.on('live', () => { if (!hands || busy) return; const t = opsText(LOFT.changing()); if (t){ bar.land.textContent = t; bar.el.classList.add('pb-live'); } });
LOFT.on('change', d => { if (!hands || busy || !d) return; bar.el.classList.remove('pb-live'); const H = LOFT.history, g = H.groups[H.head - 1];
  if (d.refused) bar.land.textContent = 'Refused, nothing changed: ' + d.refused; else if (d.label && /^Undo: /.test(d.label)) bar.land.textContent = 'Undone. ' + d.label.slice(6) + ' is taken back, row for row.'; else if (g && d.label === g.label) bar.land.textContent = g.label + '  =  ' + opsText(g.ops); });

function plain(){ if (LOFT.playing) LOFT.stop(); hands = false; if (bar) bar.el.classList.remove('pb-hands', 'pb-live'); if (!LOFT.load(RUN.bare, 'A plain studio')) return false; at = 0; return true; }
function land(i){ const s = seq[i], r = LOFT.propose(s.ops, s.kit ? s.title : 'Prompt ' + s.n + ': ' + s.title); if (!r.ok){ LOFT.toast(s.title + ' did not land: ' + r.why[0]); return null; }
  at = i + 1; const inst = (s.ops.add || []).find(a => a.table === 'instruments'); if (inst) LOFT.select('instrument', inst.row.instrument); return r; }

// replay from the plain studio up to prompt `to` (all of them by default; 0 is the kit alone). fast: no typing and no pauses (also what less motion gets)
async function run(o){ o = o || {}; if (busy) return false; const to = Math.min(o.to == null ? steps.length : o.to, steps.length) + 1,   // to: -1 stops at the plain studio
    fast = o.fast, quick = fast || FEEL.calm(); busy = true; halt = false;
  const B = floatBar(); B.el.hidden = !!fast; B.stop.hidden = false; B.play.hidden = B.close.hidden = true; B.land.textContent = ''; B.text.textContent = ''; B.n.textContent = 'A plain studio';
  let ok = plain(); paintList(); if (ok && !quick){ B.text.textContent = 'Nothing here is about music. Two panels, the rows and the prompts, and no other row.'; await sleep(2400); }
  for (let i = 0; ok && i < to && !halt; i++){ const s = seq[i]; B.n.textContent = s.kit ? s.title : 'Prompt ' + s.n + ' of ' + steps.length + ': ' + s.title; B.land.textContent = ''; B.el.classList.remove('pb-landed'); B.el.classList.toggle('pb-kit', !!s.kit);
    if (quick || s.kit){ B.text.textContent = s.prompt; if (!quick) await sleep(2200); } else { const per = Math.max(2, Math.ceil(s.prompt.length / 150)); for (let c = 0; c <= s.prompt.length && !halt; c += per){ B.text.textContent = s.prompt.slice(0, c); await sleep(16); } B.text.textContent = s.prompt; await sleep(350); }
    if (halt) break; const r = land(i); if (!r){ ok = false; break; }
    B.land.textContent = '+ ' + rowsText(r.rows) + '. One edit; Undo takes it back.'; B.el.classList.add('pb-landed'); if (!fast){ FEEL.play('drop'); const p = showFor(s); if (p) LOFT.openPanel(p); }
    paintList(); if (!quick) await sleep(s.kit ? 2600 : 1900); }
  busy = false; B.el.classList.remove('pb-kit'); B.stop.hidden = true; B.close.hidden = false; paintList();
  if (ok && !halt && at === seq.length){ B.n.textContent = 'Built by ' + steps.length + ' prompts'; B.text.textContent = 'A kit of rows, then ' + steps.length + ' prompts that wrote rows and nothing else: ' + steps.reduce((n, s) => n + total(s.rows), 0) + ' rows in ' + steps.length + ' edits.'; B.land.textContent = ''; B.el.classList.remove('pb-landed'); if (!fast) FEEL.play('done'); if (!quick) await sleep(2600); if (!fast || o.hands) handsOn(); }
  else if (halt){ B.n.textContent = 'Stopped ' + (at > 1 ? 'after prompt ' + (at - 1) : at === 1 ? 'after the kit' : 'at the plain studio'); B.land.textContent = ''; }
  return ok; }
// loft.html?start=plain opens on the plain studio (for a clip, or to see the start without replaying)
if (/[?&]start=plain\b/.test(location.search)){ const go = () => { plain(); paintList(); }; if (document.querySelector('.lf-app[data-ready]')) go(); else LOFT.on('ready', go); }
LOFT.build = {steps, seq, run, handsOn, opText, get at(){ return at; }, get busy(){ return busy; }, get hands(){ return hands; }, showFor};

LOFT.view('prompts', body => { body.classList.add('pb-body');
  const sum = steps.reduce((n, s) => n + total(s.rows), 0), refusals = steps.reduce((n, s) => n + s.refused.length, 0);
  body.appendChild(h('div.pb-intro', {},
    h('p', {}, h('b', {text: 'This studio can be built again from a plain one. '}), 'It starts with nothing about music. A kit of rows brings the sounds, rules, dials and panels. Then ' + steps.length + ' prompts, written down before any was run, each went to a fresh agent that could only propose rows, and the page\'s own rules accepted or refused them: ' + sum + ' rows, ' + (refusals ? refusals + ' refusals kept' : 'no refusals') + '. Then it is yours to work by hand.'),
    h('p.lf-hint', {text: 'What this is not: the studio\'s code, the kit and the song it ships with were written by hand, by agents working from briefs. The replay shows the recorded answers; it does not call a model. Replaying replaces your own edits; "Back to the shipped song" brings the first song back.'}),
    h('div.pb-acts', {}, h('button.pb-go', {type: 'button', 'data-run': 'all', text: '▶ Replay the build', onclick: () => run()}), h('button', {type: 'button', 'data-run': 'fast', text: 'Build it at once', title: 'The kit and all eight prompts with no typing or pauses', onclick: () => run({fast: true, hands: true})}), h('button', {type: 'button', 'data-run': 'back', text: 'Back to the shipped song', onclick: () => { if (busy) return; LOFT.reset(); at = -1; if (bar) bar.hide(); paintList(); }}))));
  const list = h('ol.pb-list'); body.appendChild(list);
  paintList = () => { while (list.firstChild) list.removeChild(list.firstChild);
    seq.forEach((s, i) => { const done = at > i, li = h('li', {class: (done ? 'pb-done' : at === i ? 'pb-next' : '') + (s.kit ? ' pb-kitcard' : '') || null, 'data-step': s.kit ? 'kit' : s.n},
      h('div.pb-card', {}, h('h3', {}, h('span.pb-num', {text: s.kit ? '▦' : s.n}), s.title, h('small', {text: done ? ' landed' : at === i ? ' next' : ''})), h('p.pb-words', {text: s.prompt}),
        h('p.pb-rows', {}, h('span', {text: '+ ' + rowsText(s.rows)}), s.kit ? null : h('small', {text: ' · accepted on try ' + s.tries + (s.refused.length ? ' · refused first: ' + s.refused.map(r => r[0]).join(' | ') : '')})),
        h('button', {type: 'button', 'data-to': s.kit ? 0 : s.n, text: 'Replay up to here', onclick: () => run({to: s.kit ? 0 : s.n})})));
      list.appendChild(li); }); };
  paintList(); LOFT.on('change', d => { if (!busy && d && d.label === 'Back to the shipped song'){ at = -1; paintList(); } });
  return {}; });
})();
