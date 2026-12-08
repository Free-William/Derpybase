// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The blocks demo: a house's heating, held as rows (rooms, hours, controls, rules) and worked with the shared blocks.
// Nothing here is about music, and nothing in blocks.js is about heating. The store is forty lines: begin takes a
// copy, commit checks the rule rows and either keeps the change as one edit or puts the copy back and says why.
'use strict';
(function(){
const B = window.BLOCKS, R = JSON.parse(JSON.stringify(window.DEMO_ROWS)), SHIPPED = window.DEMO_ROWS, H = [];
const $ = s => document.querySelector(s), el = (t, a, ...k) => { const e = document.createElement(t); for (const n in a || {}){ if (n === 'text') e.textContent = a[n]; else e.setAttribute(n, a[n]); } k.forEach(x => x != null && e.appendChild(x instanceof Node ? x : document.createTextNode(x))); return e; };
let pending = null, changed = null;
const spec = p => R.controls.find(c => c.param === p);
function problems(T){ const bad = [];
  T.controls.forEach(c => T.rooms.forEach(r => { const v = +r[c.param]; if (isNaN(v) || v < +c.lo || v > +c.hi) bad.push(`${r.name}: ${c.label.toLowerCase()} runs from ${c.lo} to ${c.hi} (it is ${r[c.param]})`); }));
  T.rules.forEach(u => { if (u.rule === 'cap_when_away') T.rooms.forEach(r => { if (+r.mode === 2 && +r[u.col] > +u.arg) bad.push(u.says + ' (' + r.name + ' is at ' + r[u.col] + ')'); });
    if (u.rule === 'total_hours'){ const n = T.hours.filter(x => +x[u.col]).length; if (n > +u.arg) bad.push(u.says + ' (that would be ' + n + ')'); } });
  return bad; }
const begin = () => { if (!pending) pending = JSON.stringify({rooms: R.rooms, hours: R.hours}); };
const cancel = () => { pending = null; };
function diff(a, b){ for (const t of ['rooms', 'hours']) for (let i = 0; i < a[t].length; i++) for (const c in a[t][i]) if (String(a[t][i][c]) !== String(b[t][i][c])) return {t, key: t === 'rooms' ? b[t][i].room : b[t][i].room + ' ' + b[t][i].hour + ':00', col: c, from: a[t][i][c], to: b[t][i][c]}; return null; }
function live(){ const d = pending && diff(JSON.parse(pending), R); say(d, 'live'); paint(); }
function commit(label){ if (!pending) return false; const before = JSON.parse(pending); pending = null; const d = diff(before, R); if (!d) return false;
  const bad = problems(R); if (bad.length){ R.rooms = before.rooms; R.hours = before.hours; say(null, 'no', 'Refused, nothing changed: ' + bad[0]); paint(); return false; }
  H.push({label, before}); say(d, 'done', label); paint(); return true; }
function undo(){ const g = H.pop(); if (!g) return; R.rooms = g.before.rooms; R.hours = g.before.hours; say(null, 'done', 'Undone: ' + g.label); B.repaint(document); paint(); }
function say(d, state, label){ const o = $('#edit'); o.dataset.state = state; changed = d; o.textContent = (label ? label + (d ? '  =  ' : '') : '') + (d ? d.t + ' · ' + d.key + ': ' + d.col + ' ' + d.from + ' → ' + d.to : ''); }

function paint(){ B.repaint($('#meter')); $('#undo').disabled = !H.length; $('#edits').textContent = H.length + (H.length === 1 ? ' edit' : ' edits');
  const tb = $('#rows tbody'); while (tb.firstChild) tb.removeChild(tb.firstChild);
  R.rooms.forEach(r => { const tr = el('tr'); Object.keys(r).forEach(c => { const td = el('td', {text: r[c]}); if (changed && changed.t === 'rooms' && changed.key === r.room && changed.col === c) td.className = 'hit'; tr.appendChild(td); }); tb.appendChild(tr); }); }

const house = $('#house');
R.rooms.forEach((r0, i) => { const row = () => R.rooms[i], card = el('section', {class: 'room', 'data-room': r0.room, 'aria-label': r0.name}, el('h2', {text: r0.name})), ctl = el('div', {class: 'ctl'});
  R.controls.slice().sort((a, b) => a.order - b.order).forEach(c => { const b = B.make(Object.assign({}, c, {name: r0.name + ' ' + c.label.toLowerCase()}), {get: () => row()[c.param], set: v => { row()[c.param] = String(v); }, begin, live, commit, cancel, reset: () => SHIPPED.rooms[i][c.param]}); b.dataset.param = c.param; ctl.appendChild(b); });
  card.appendChild(ctl);
  const cells = R.hours.map((x, j) => x.room === r0.room ? B.cell({name: r0.name + ' heat at ' + x.hour + ':00', label: +x.hour % 6 === 0 ? x.hour : '', data: {hour: x.hour}}, {get: () => R.hours[j].heat, set: v => { R.hours[j].heat = String(v); }, begin, live, commit, cancel}) : null).filter(Boolean);
  card.appendChild(el('p', {class: 'hint', text: 'Heat on, hour by hour (press, or press and drag across)'})); card.appendChild(B.cells(cells, {label: r0.name + ' heating hours', cols: 24, style: {'--cols': 24}}));
  house.appendChild(card); });
const total = R.rules.find(u => u.rule === 'total_hours');
$('#meter').appendChild(B.meter({label: 'Room-hours of heat', lo: 0, hi: +total.arg, step: 1, unit: 'of ' + total.arg, warn: +total.arg - 1}, () => R.hours.filter(x => +x.heat).length));
$('#undo').addEventListener('click', undo);
const th = $('#rows thead tr'); Object.keys(R.rooms[0]).forEach(c => th.appendChild(el('th', {scope: 'col', text: c})));
paint(); window.DEMO = {R, H, problems, undo};
})();
