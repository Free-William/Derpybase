// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, prompts: the studio built again from a plain one, by talking. It starts with no music at all: two panels
// (the rows and this one) and no other row. A kit of rows lands first (Groovy's sounds and patterns, the studio's rules
// and dials; no music panel). Then the asks in receipt/talk/prompts.md land, the way a person would say them: vague at
// first, then asking for more and correcting what came back. Each lands as the rows a fresh agent proposed for it,
// through LOFT.propose (one edit, held to the rules). A panel is a row, so a panel appears when someone asks for it. Then it is yours: every drag and turn shows here as the row it changes. The replay shows recorded
// answers; it does not call a model. The studio's code was not built this way, and the panel says so.
'use strict';
(function(){
const LOFT = window.LOFT, FEEL = window.FEEL, RUN = window.LOFT_BUILD; if (!LOFT || !RUN || !RUN.steps.length) return;
const h = LOFT.h, steps = RUN.steps, sleep = ms => new Promise(r => setTimeout(r, ms));
const rowsText = by => Object.keys(by).sort((a, b) => by[b] - by[a]).map(t => by[t] + ' ' + t).join(', ');
const total = by => Object.keys(by).reduce((n, t) => n + by[t], 0);
const KIT = {kit: true, title: 'The music kit', ops: RUN.kit, rows: RUN.kit.add.reduce((by, a) => { by[a.table] = (by[a.table] || 0) + 1; return by; }, {}),
  prompt: 'Not an ask: a kit of rows. Groovy\'s sounds, channels, patterns and notes, and the studio\'s rules, dials and effect kinds. No music panel yet: a panel is a row too, and each one arrives when it is asked for.'};
const seq = [KIT].concat(steps);   // what lands, in order
let at = -1, busy = false, halt = false, bar = null, hands = false, paintList = () => {}, next = null;   // at: -1 the shipped song (or your own), else how many of seq have landed (0 is the plain studio)
const landed = new Set();   // which of seq are in. They land in order in a replay, but a card can be landed out of turn; the rules decide if it fits

// the dock panel that draws the most of what a step added (params are a tall table and belong to whatever owns them)
function showFor(s){ if (s.kit) return null; const own = (s.ops.add || []).filter(a => a.table === 'panels').pop(); if (own) return own.row.panel; const dock = LOFT.all('panels', {area: 'dock'}).slice().sort((a, b) => a.order - b.order); let best = null, n = 0;
  dock.forEach(p => (p.tables || '').split('|').forEach(t => { if (t !== 'params' && (s.rows[t] || 0) > n){ n = s.rows[t]; best = p.panel; } })); return best; }

function floatBar(){ if (bar) return bar; const el = h('div.pb-bar', {role: 'status', 'aria-live': 'polite'}), n = h('b.pb-n'), text = h('p.pb-text'), land = h('p.pb-land'), stop = h('button', {type: 'button', text: 'Stop', onclick: () => { halt = true; if (next) next(); }}), more = h('button.pb-more', {type: 'button', text: 'Next ask ▸', hidden: true, onclick: () => { if (next) next(); }}), play = h('button.pb-play', {type: 'button', text: '▶ Play it', hidden: true, onclick: () => { if (LOFT.playing) LOFT.stop(); else { LOFT.seek(0); LOFT.play(); } }}), close = h('button', {type: 'button', text: 'Close', hidden: true, onclick: () => hide()});
  el.appendChild(h('div.pb-head', {}, n, h('span.sp'), more, stop, play, close)); el.appendChild(text); el.appendChild(land); document.querySelector('.lf-app').appendChild(el);
  const hide = () => { el.hidden = true; hands = false; };
  return (bar = {el, n, text, land, stop, more, play, close, hide}); }

// one row edit in words: the table, the row's key, and what changed
function opText(o){ if (!o.b) return '+ ' + o.t + ' · ' + o.k; if (!o.a) return '− ' + o.t + ' · ' + o.k;
  const cols = Object.keys(o.a).filter(c => String(o.a[c]) !== String(o.b[c])); return o.t + ' · ' + o.k + ': ' + cols.slice(0, 3).map(c => c + ' ' + o.b[c] + ' → ' + o.a[c]).join(', ') + (cols.length > 3 ? ', …' : ''); }
const opsText = ops => ops.length ? opText(ops[0]) + (ops.length > 1 ? '  (and ' + (ops.length - 1) + ' more row' + (ops.length > 2 ? 's' : '') + ')' : '') : '';
// by hand: the bar shows each move as the row it changes, while it is being made (live) and once it is one edit
function handsOn(){ const B = floatBar(); hands = true; B.el.hidden = false; B.el.classList.remove('pb-landed'); B.el.classList.add('pb-hands'); B.stop.hidden = true; B.play.hidden = B.close.hidden = false;
  B.n.textContent = 'Now by hand'; B.text.textContent = 'Drag a clip. Pull a fader. Turn a dial. Drag one strip onto another. Every move is a row edit, and it shows here as you make it.'; B.land.textContent = ''; }
LOFT.on('live', () => { if (!hands || (busy && !next)) return; const t = opsText(LOFT.changing()); if (t){ bar.land.textContent = t; bar.el.classList.add('pb-live'); } });
LOFT.on('change', d => { if (!hands || (busy && !next) || !d) return; bar.el.classList.remove('pb-live'); const H = LOFT.history, g = H.groups[H.head - 1];
  if (d.refused) bar.land.textContent = 'Refused, nothing changed: ' + d.refused; else if (d.label && /^Undo: /.test(d.label)) bar.land.textContent = 'Undone. ' + d.label.slice(6) + ' is taken back, row for row.'; else if (g && d.label === g.label) bar.land.textContent = g.label + '  =  ' + opsText(g.ops); });

function plain(){ if (LOFT.playing) LOFT.stop(); hands = false; if (bar) bar.el.classList.remove('pb-hands', 'pb-live'); if (!LOFT.load(RUN.bare, 'A plain studio')) return false; at = 0; landed.clear(); return true; }
function land(i){ const s = seq[i]; if (i && !landed.has(0)){ LOFT.toast('The music kit goes first: there are no rules or tables to hold an answer\'s rows yet'); return null; } const r = LOFT.propose(s.ops, s.kit ? s.title : 'Ask ' + s.n + ': ' + s.title); if (!r.ok){ LOFT.toast(s.title + ' did not land: ' + r.why[0]); return null; }
  landed.add(i); at = landed.size; const inst = (s.ops.add || []).find(a => a.table === 'instruments'); if (inst) LOFT.select('instrument', inst.row.instrument); return r; }

// replay from the plain studio up to prompt `to` (all of them by default; 0 is the kit alone). fast: no typing and no pauses (also what less motion gets)
async function run(o){ o = o || {}; if (busy) return false; const to = Math.min(o.to == null ? steps.length : o.to, steps.length) + 1,   // to: -1 stops at the plain studio
    fast = o.fast, quick = fast || FEEL.calm(); busy = true; halt = false;
  const B = floatBar(); B.el.hidden = !!fast; B.stop.hidden = false; B.play.hidden = B.close.hidden = true; B.land.textContent = ''; B.text.textContent = ''; B.n.textContent = 'A plain studio';
  const keep = o.keep && at >= 0;   // keep: go on from the studio as it stands (inside a host page, where the kit is already in)
  let ok = keep || plain(); paintList(); if (ok && !quick && !keep){ B.text.textContent = 'Nothing here is about music. Two panels, the rows and the asks, and no other row.'; await sleep(2400); }
  for (let i = 0; ok && i < to && !halt; i++){ if (landed.has(i)) continue; const s = seq[i]; hands = false; B.more.hidden = true; B.el.classList.remove('pb-hands', 'pb-live'); B.n.textContent = s.kit ? s.title : 'Ask ' + s.n + ' of ' + steps.length + ': ' + s.title; B.land.textContent = ''; B.el.classList.remove('pb-landed'); B.el.classList.toggle('pb-kit', !!s.kit);
    if (quick || s.kit){ B.text.textContent = s.prompt; if (!quick) await sleep(2200); } else { const per = Math.max(2, Math.ceil(s.prompt.length / 150)); for (let c = 0; c <= s.prompt.length && !halt; c += per){ B.text.textContent = s.prompt.slice(0, c); await sleep(16); } B.text.textContent = s.prompt; await sleep(350); }
    if (halt) break; const r = land(i); if (!r){ ok = false; break; }
    B.land.textContent = '+ ' + rowsText(r.rows) + '. ' + (s.kit ? 'One edit; Undo takes it back.' : 'One edit, and a best guess: let me know if you had something else in mind.'); B.el.classList.add('pb-landed'); if (!fast){ FEEL.play('drop'); const p = showFor(s); if (p) LOFT.openPanel(p); }
    paintList(); if (!quick) await sleep(s.kit ? 2600 : 2500);   // long enough to read what the answer made
    if (o.step && i < to - 1 && !halt){ hands = true; B.el.classList.add('pb-hands'); B.el.classList.remove('pb-landed'); B.more.hidden = false; B.n.textContent = (s.kit ? s.title : 'Ask ' + s.n) + ' is in. Your move'; B.text.textContent = 'Move, add or change anything by hand, then ask for the next thing. A card below can be landed out of turn; the rules say if it fits.'; await new Promise(r => { next = r; }); next = null; B.more.hidden = true; } }
  busy = false; hands = false; B.more.hidden = true; B.el.classList.remove('pb-kit', 'pb-hands'); B.stop.hidden = true; B.close.hidden = false; paintList();
  if (ok && !halt && landed.size === seq.length){ B.n.textContent = 'Built by talking: ' + steps.length + ' asks'; B.text.textContent = 'A kit of rows, then ' + steps.length + ' asks whose answers wrote rows and nothing else: ' + steps.reduce((n, s) => n + total(s.rows), 0) + ' rows in ' + steps.length + ' edits.'; B.land.textContent = ''; B.el.classList.remove('pb-landed'); if (!fast) FEEL.play('done'); if (!quick) await sleep(2600); if (!fast || o.hands) handsOn(); }
  else if (halt){ B.n.textContent = 'Stopped ' + (at > 1 ? 'after ' + (at - 1) + (at === 2 ? ' ask' : ' asks') : at === 1 ? 'after the kit' : 'at the plain studio'); B.land.textContent = ''; }
  return ok; }
// loft.html?start=plain opens on the plain studio (for a clip, or to see the start without replaying)
if (/[?&]start=plain\b/.test(location.search)){ const go = () => { plain(); paintList(); }; if (document.querySelector('.lf-app[data-ready]')) go(); else LOFT.on('ready', go); }
// land one card now, whatever its turn (a person asking for something as they think of it). The gate decides
function landNow(i){ if (landed.has(i) || at < 0) return false; const B = floatBar(), s = seq[i], r = land(i); if (!r){ FEEL.play('refuse'); return false; } B.el.hidden = false; if (!busy){ B.stop.hidden = true; B.close.hidden = false; B.n.textContent = s.kit ? s.title : 'Ask ' + s.n + ': ' + s.title; B.text.textContent = s.prompt; B.el.classList.toggle('pb-kit', !!s.kit); B.el.classList.add('pb-landed'); } B.land.textContent = (s.kit ? s.title : 'Ask ' + s.n + ', ' + s.title) + ': + ' + rowsText(r.rows) + '. One edit.'; FEEL.play('drop'); const p = showFor(s); if (p) LOFT.openPanel(p); paintList(); return true; }
LOFT.build = {steps, seq, run, plain, landNow, handsOn, opText, get at(){ return at; }, get busy(){ return busy; }, get hands(){ return hands; }, showFor};

const hosted = () => !!document.querySelector('.lf-app.lf-hosted');
LOFT.view('prompts', body => { body.classList.add('pb-body');
  const sum = steps.reduce((n, s) => n + total(s.rows), 0), refusals = steps.reduce((n, s) => n + s.refused.length, 0);
  body.appendChild(h('div.pb-intro', {},
    h('p', {}, h('b', {text: 'This studio can be built again from a plain one. '}), 'It starts with nothing about music. A kit of rows brings the sounds, rules and dials. Then ' + steps.length + ' asks, said the way a person would say them: vague at first, then asking for more and correcting what came back. Each went to a fresh agent that could only propose rows, and the page\'s own rules accepted or refused them: ' + sum + ' rows, ' + (refusals ? refusals + ' refusals kept' : 'no refusals') + '. Then it is yours to work by hand.'),
    h('p.lf-hint', {text: 'What this is not: the studio\'s code, the kit and the song it ships with were written by hand, by agents working from briefs. The replay shows the recorded answers; it does not call a model. Replaying replaces your own edits; "Back to the shipped song" brings the first song back.'}),
    h('div.pb-acts', {}, h('button.pb-go', {type: 'button', 'data-run': 'all', text: '▶ Replay the build', onclick: () => run({keep: hosted()})}), h('button', {type: 'button', 'data-run': 'step', text: 'One ask at a time', title: 'Land the kit, then stop after each ask so you can work by hand before the next', onclick: () => run({step: true, keep: hosted()})}), h('button', {type: 'button', 'data-run': 'fast', text: 'Build it at once', title: 'The kit and every ask with no typing or pauses', onclick: () => run({fast: true, hands: true})}), h('button', {type: 'button', 'data-run': 'back', text: 'Back to the shipped song', onclick: () => { if (busy) return; LOFT.reset(); at = -1; landed.clear(); if (bar) bar.hide(); paintList(); }}))));
  const list = h('ol.pb-list'); body.appendChild(list);
  paintList = () => { while (list.firstChild) list.removeChild(list.firstChild);
    const upNext = seq.findIndex((s, i) => !landed.has(i)); seq.forEach((s, i) => { const done = at >= 0 && landed.has(i), li = h('li', {class: (done ? 'pb-done' : at >= 0 && upNext === i ? 'pb-next' : '') + (s.kit ? ' pb-kitcard' : '') || null, 'data-step': s.kit ? 'kit' : s.n},
      h('div.pb-card', {}, h('h3', {}, h('span.pb-num', {text: s.kit ? '▦' : s.n}), s.title, h('small', {text: done ? ' landed' : at >= 0 && upNext === i ? ' next' : ''})), h('p.pb-words', {text: s.prompt}),
        h('p.pb-rows', {}, h('span', {text: '+ ' + rowsText(s.rows)}), s.kit ? null : h('small', {text: ' · accepted on try ' + s.tries + (s.refused.length ? ' · refused first: ' + s.refused.map(r => r[0]).join(' | ') : '')})),
        h('div.pb-cardacts', {}, h('button', {type: 'button', 'data-to': s.kit ? 0 : s.n, text: 'Replay up to here', onclick: () => run({to: s.kit ? 0 : s.n})}), at >= 0 && !done ? h('button', {type: 'button', 'data-now': s.kit ? 0 : s.n, text: 'Land this now', onclick: () => landNow(i)}) : null)));
      list.appendChild(li); }); };
  paintList(); LOFT.on('change', d => { if (!busy && d && d.label === 'Back to the shipped song'){ at = -1; landed.clear(); paintList(); } });
  return {}; });
})();
