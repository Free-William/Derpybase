// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Railway's gate: one engine for the page, the build and the tests. build.py runs this same file with node, so the
// timetable is checked by exactly the code that checks it in the browser (no second copy to drift).
//
//   RailGate.runs(T)          every train's runs between stations: {train, from, to, enter, exit, dir, tracks, km}
//   RailGate.problems(T)      every problem rules.csv finds, as {rule, severity, text, trains, at, from, to, station}
//
// A rule is a row of rules.csv: its kind is one of the readers below; its number, how serious it is and what it says
// come from the row. Times are "HH:MM" in the rows and minutes inside.
(function(root){
'use strict';
const mins = s => { const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '').trim()); return m ? +m[1] * 60 + +m[2] : null; };
const hm = m => String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(Math.round(m) % 60).padStart(2, '0');
const say = (msg, v) => String(msg).replace(/\{(\w+)\}/g, (x, k) => (v[k] != null ? v[k] : x));
const by = (rows, k) => { const m = {}; (rows || []).forEach(r => { m[r[k]] = r; }); return m; };

function index(T){
  const st = by(T.stations, 'station'), tr = by(T.trains, 'train'), sv = by(T.services, 'service');
  const order = (T.stations || []).slice().sort((a, b) => +a.km - +b.km).map(s => s.station);
  const seg = {}; (T.segments || []).forEach(s => { seg[s.from + '>' + s.to] = s; seg[s.to + '>' + s.from] = s; });
  const stops = {}; (T.stops || []).forEach(s => { (stops[s.train] = stops[s.train] || []).push(s); });
  Object.values(stops).forEach(a => a.sort((x, y) => +x.seq - +y.seq));
  return {st, tr, sv, order, seg, stops};
}
const nameOf = (I, id) => (I.tr[id] ? I.tr[id].name : id);
const stName = (I, id) => (I.st[id] ? I.st[id].name : id);

function runs(T, I){
  I = I || index(T); const out = [];
  Object.entries(I.stops).forEach(([train, ss]) => { const t = I.tr[train]; if (!t) return;
    for (let i = 0; i + 1 < ss.length; i++){ const a = ss[i], b = ss[i + 1], s = I.seg[a.station + '>' + b.station];
      out.push({train, from: a.station, to: b.station, enter: mins(a.depart), exit: mins(b.arrive), dir: t.direction, tracks: s ? +s.tracks : 0,
        km: I.st[a.station] && I.st[b.station] ? Math.abs(+I.st[b.station].km - +I.st[a.station].km) : 0, key: s ? s.from + '>' + s.to : ''}); } });
  return out;
}

const READ = {
  ref(T, I, r, push){ const [l, rr] = r.param.split('>'), [lt, lc] = l.split('.'), [rt, rc] = rr.split('.'), ok = new Set((T[rt] || []).map(x => x[rc]));
    (T[lt] || []).forEach(x => { if (!ok.has(x[lc])) push({train: nameOf(I, x.train), value: x[lc]}, [x.train]); }); },
  route(T, I, r, push){ Object.entries(I.stops).forEach(([train, ss]) => { for (let i = 0; i + 1 < ss.length; i++) if (!I.seg[ss[i].station + '>' + ss[i + 1].station])
    push({train: nameOf(I, train), from: stName(I, ss[i].station), to: stName(I, ss[i + 1].station)}, [train]); }); },
  order(T, I, r, push){ Object.entries(I.stops).forEach(([train, ss]) => ss.forEach((s, i) => {
    const a = mins(s.arrive), d = mins(s.depart), prev = i ? mins(ss[i - 1].depart) : null;
    if (a == null || d == null || d < a) push({train: nameOf(I, train), station: stName(I, s.station), arrive: s.arrive, depart: s.depart}, [train], {station: s.station, at: d});
    else if (prev != null && a <= prev) push({train: nameOf(I, train), station: stName(I, s.station), arrive: s.arrive, depart: ss[i - 1].depart}, [train], {station: s.station, at: a}); })); },
  speed(T, I, r, push){ runs(T, I).forEach(x => { const t = I.tr[x.train], sv = t && I.sv[t.service]; if (!sv || x.exit == null || x.enter == null || x.exit <= x.enter) return;
    const kmh = x.km / ((x.exit - x.enter) / 60); if (kmh > +sv.max_kmh + .01) push({train: t.name, from: stName(I, x.from), to: stName(I, x.to), kmh: Math.round(kmh), service: sv.name.toLowerCase(), max: sv.max_kmh}, [x.train], {from: x.from, to: x.to, at: x.enter}); }); },
  meet(T, I, r, push){ const gap = +r.param || 0, R = runs(T, I).filter(x => x.tracks === 1);
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++){ const a = R[i], b = R[j];
      if (a.key !== b.key || a.dir === b.dir || a.train === b.train) continue;
      if (a.enter < b.exit + gap && b.enter < a.exit + gap){ const at = Math.max(a.enter, b.enter);
        push({a: nameOf(I, a.train), b: nameOf(I, b.train), from: stName(I, a.from < a.to ? a.from : a.to), to: stName(I, a.from < a.to ? a.to : a.from), at: hm(at)}, [a.train, b.train], {from: a.from, to: a.to, at}); } } },
  follow(T, I, r, push){ const gap = +r.param || 0, R = runs(T, I);
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++){ let a = R[i], b = R[j];
      if (a.key !== b.key || a.dir !== b.dir || a.train === b.train) continue;
      if ((a.enter - b.enter) * (a.exit - b.exit) < 0) continue; // an overtake: the next rule's
      if (b.enter < a.enter){ const t = a; a = b; b = t; }
      const g = Math.min(Math.abs(b.enter - a.enter), Math.abs(b.exit - a.exit));
      if (g < gap) push({a: nameOf(I, a.train), b: nameOf(I, b.train), from: stName(I, a.from), to: stName(I, a.to), gap: g, param: gap}, [a.train, b.train], {from: a.from, to: a.to, at: b.enter}); } },
  overtake(T, I, r, push){ const R = runs(T, I);
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++){ let a = R[i], b = R[j];
      if (a.key !== b.key || a.dir !== b.dir || a.train === b.train) continue;
      if ((a.enter - b.enter) * (a.exit - b.exit) < 0){ if (b.enter < a.enter){ const t = a; a = b; b = t; }
        push({a: nameOf(I, a.train), b: nameOf(I, b.train), from: stName(I, a.from), to: stName(I, a.to)}, [a.train, b.train], {from: a.from, to: a.to, at: b.exit}); } } },
  platforms(T, I, r, push){ const at = {};
    Object.entries(I.stops).forEach(([train, ss]) => ss.forEach((s, i) => { const a = mins(s.arrive), d = mins(s.depart); if (a == null || d == null || d <= a) return; (at[s.station] = at[s.station] || []).push({train, a, d}); }));
    Object.entries(at).forEach(([station, xs]) => { const cap = I.st[station] ? +I.st[station].platforms : 0, seen = new Set();
      xs.forEach(x => { const here = xs.filter(y => y.a <= x.a && y.d > x.a); if (here.length > cap){ const k = here.map(y => y.train).sort().join(); if (seen.has(k)) return; seen.add(k);
        push({n: here.length, station: stName(I, station), at: hm(x.a), platforms: cap}, here.map(y => y.train), {station, at: x.a}); } }); }); },
};

function problems(T){
  const I = index(T), out = [];
  (T.rules || []).forEach(r => { const rd = READ[r.kind];
    if (!rd){ out.push({rule: r.rule, severity: 'hold', text: 'rules.csv: ' + r.rule + ' has a kind, ' + r.kind + ', that Railway cannot read', trains: []}); return; }
    rd(T, I, r, (v, trains, where) => out.push(Object.assign({rule: r.rule, severity: r.severity, text: say(r.message, Object.assign({param: r.param}, v)), trains: trains || []}, where || {}))); });
  return out;
}

const RailGate = {problems, runs: T => runs(T), index, mins, hm, KINDS: Object.keys(READ)};
if (typeof module === 'object' && module.exports) module.exports = RailGate; else root.RailGate = RailGate;
})(typeof window !== 'undefined' ? window : this);
