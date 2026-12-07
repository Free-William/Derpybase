// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy, who made this: a song somebody else wrote says so, loudly. The credits are rows (songs/credits.csv: the
// artist, the licence, where the original lives, what Groovy changed) and so are the things worth knowing about the
// artist (songs/facts.csv, one source a fact, nothing without one). The card opens the moment such a song becomes
// the song and whenever "Who made this?" is asked; the artist's picture and name sit in every chart's header; and
// while the song plays, facts pop up over the chart, silently, and go away by themselves.
'use strict';
(function(){
const LOFT = window.LOFT, D = window.LOFT_CREDITS; if (!LOFT || !D || !D.credits || !D.credits.length) return;
const h = LOFT.h, by = id => D.credits.find(c => c.song === String(id).replace(/~ear$/, '')) /* a song rebuilt by ear is still its artist's */, quotes = D.quotes || [],
  // what pops up about a song: its facts, and what listeners said about it in their own words, turn and turn about
  factsOf = id => { const F = D.facts.filter(f => f.song === id), Q = quotes.filter(q => q.song === id).map(q => ({song: id, quote: q.quote, who: q.who, source: q.source})), out = [];
    for (let i = 0; i < Math.max(F.length, Q.length); i++){ if (F[i]) out.push(F[i]); if (Q[i]) out.push(Q[i]); } return out; },
  say = (box, f, lead) => { box.textContent = ''; if (!f) return; if (f.quote) box.append(h('q', {text: f.quote}), ' ' + f.who + '. ', link('Source', f.source)); else box.append(h('b', {text: lead}), f.fact + ' ', link('Source', f.source)); };
// which credited song is the song right now: the one whose channels are exactly the channels here
function now(){ const S = (LOFT.songs && LOFT.songs.all) || [], here = LOFT.R.channels.map(c => c.channel).join('|');
  const s = S.find(s => by(s.song) && s.rows.channels.map(c => c.channel).join('|') === here && s.rows.notes.length === LOFT.R.notes.length); if (!s) return null; const c = by(s.song);   // by ear, the notes are the studio's guess, and the card must say so
  return /~ear$/.test(s.song) ? Object.assign({}, c, {ear: true, cheer: 'This is ' + c.artist + '\'s song. What you hear here is only the studio\'s rough guess at it: go and hear the real one.', changes: 'Rebuilt by ear: the studio listened to the recording and wrote down the notes it could make out. They are its best guess, not the artist\'s own notes, and the sounds are Groovy\'s.'}) : c; }
// the picture: the artist's own when a row gives one, else a cover drawn from the song's rows (its clips, bar by bar) with their initials
function cover(c, size){ const S = LOFT.songs.all.find(s => s.song === c.song) || LOFT.songs.all.find(s => by(s.song) === c), bars = Math.max(1, ...S.rows.clips.map(k => +k.bar + +k.bars - 1)), tr = S.rows.tracks.map(t => t.track), col = {};
  S.rows.channels.forEach(ch => { col[ch.channel] = ch.color; }); const W = 72, H = 72, px = size || 72, rh = H / Math.max(1, tr.length);
  const svg = h('svg', {viewBox: `0 0 ${W} ${H}`, width: px, height: px, role: 'img', 'aria-label': 'A cover drawn from the song\'s own clips'}); svg.appendChild(h('rect', {width: W, height: H, rx: 8, fill: '#16161d'}));
  S.rows.clips.forEach(k => { const y = tr.indexOf(k.track); if (y < 0) return; svg.appendChild(h('rect', {x: (+k.bar - 1) / bars * W, y: y * rh, width: Math.max(.6, +k.bars / bars * W), height: Math.max(.8, rh - .4), fill: col[k.track] || '#888', opacity: .9})); });
  const t = h('text', {x: W / 2, y: H / 2 + 9, 'text-anchor': 'middle', 'font-size': 26, 'font-weight': 800, fill: '#fff', stroke: '#16161d', 'stroke-width': 4, 'paint-order': 'stroke'}); t.textContent = c.artist.replace(/[^A-Za-z0-9 ]/g, '').split(/\s+/).map(w => w[0]).join('').slice(0, 2).toUpperCase(); svg.appendChild(t);
  if (!c.thumbnail) return svg; const img = h('img', {src: c.thumbnail, alt: c.artist, width: px, height: px, loading: 'lazy'}); img.onerror = () => img.replaceWith(svg); return img; }
const link = (text, url) => h('a', {href: url, target: '_blank', rel: 'noopener', text});
let el = null, at = {}, hideT = 0;
function close(){ if (el){ el.remove(); el = null; } clearTimeout(hideT); }
// the card. brief: just the song, the artist and one fact, for a few seconds (what pops up when the song starts playing)
function show(o){ o = o || {}; const c = o.song ? by(o.song) : now(); close();
  if (!c){ LOFT.toast && LOFT.toast('This song was written here, by the people and agents the README names'); return null; }
  const F = factsOf(c.song), i = at[c.song] = ((at[c.song] == null ? -1 : at[c.song]) + 1) % Math.max(1, F.length), fact = F[i];
  const factEl = h('p.cr-fact', {'aria-live': 'polite'}), put = f => say(factEl, f, 'Did you know? ');
  put(fact);
  el = h('aside.cr-card' + (o.brief ? '.cr-brief' : ''), {role: 'dialog', 'aria-label': 'Who made this song', 'data-song': c.song},
    h('div.cr-top', {}, cover(c),
      h('div.cr-who', {}, h('small', {text: 'Now playing the work of'}), h('strong.cr-artist', {text: c.artist + (c.name ? ' (' + c.name + ')' : '')}), h('span.cr-title', {text: '“' + c.title + '”'})),
      h('button.cr-x', {type: 'button', 'aria-label': 'Close', text: '×', onclick: close})),
    o.brief ? null : h('p.cr-cheer', {text: c.cheer}), factEl,
    o.brief ? null : h('div.cr-links', {}, link('Hear and get the original', c.source_url), c.artist_url && c.artist_url !== c.source_url ? link('The artist\'s own words', c.artist_url) : null, link('Licence: ' + c.licence, c.licence_url),
      c.video ? link(c.video_says || 'See the artist in their own video', c.video) : null,   // only their own music videos, public interviews or music pages, linked and never copied
      F.length > 1 ? h('button', {type: 'button', text: 'Another one', onclick: () => { at[c.song] = (at[c.song] + 1) % F.length; put(F[at[c.song]]); }}) : null),
    o.brief ? null : h('p.cr-changes', {text: c.changes}));
  (document.querySelector('.lf-app') || document.body).appendChild(el); if (o.brief) hideT = setTimeout(close, 9000); return el; }
// the Browser's "Who made this?" and the artist under each song's name
function ask(){ return h('button.cr-ask', {type: 'button', title: 'The artist, their pages, the licence and what Groovy changed', text: 'Who made this?', onclick: () => show()}); }
// in the charts by default: the artist's picture and name sit in the header of each chart panel, where they take no room
const CHARTS = ['arrange', 'balls', 'insight', 'mixer'];
function badges(){ const c = now(); CHARTS.forEach(id => { const sec = document.getElementById('lf-' + id); if (!sec) return; let head = sec.querySelector('.lf-panel-h');
  if (head && getComputedStyle(head).display === 'none'){ const kit = sec.closest('.adkp'), first = kit && kit.firstElementChild; head = first && !first.contains(sec) ? first : null; }   // inside Studio the kit draws the panel's header
  if (!head) return; const old = head.querySelector('.cr-badge');
  if (old && (!c || old.dataset.song !== c.song)) old.remove(); else if (old) return; if (!c) return;
  head.appendChild(h('button.cr-badge', {type: 'button', 'data-song': c.song, title: 'Who made this? ' + c.artist + ', ' + c.licence, onclick: () => show()}, cover(c, 16), h('span', {text: '“' + c.title + '” by ' + c.artist}))); }); }
// pop-up facts: while a credited song plays, a small silent bubble floats over the chart every few bars and goes away by itself
const SPOTS = [[.62, .12], [.08, .55], [.55, .6], [.1, .1]]; let popEl = null, popT = 0, popN = 0;
function unpop(){ if (popEl){ popEl.remove(); popEl = null; } clearTimeout(popT); }
function pop(){ const c = now(); unpop(); if (!c) return null; const F = factsOf(c.song); if (!F.length) return null; const i = at[c.song] = ((at[c.song] == null ? -1 : at[c.song]) + 1) % F.length, f = F[i];
  const host = CHARTS.map(id => document.querySelector('#lf-' + id + ' .lf-panel-b')).find(e => e && e.getBoundingClientRect().height > 60) || document.querySelector('.lf-app'), r = host.getBoundingClientRect(), sp = SPOTS[popN++ % SPOTS.length];
  const body = h('p'); say(body, f, c.artist + ': '); popEl = h('div.cr-pop', {role: 'note', 'data-song': c.song}, cover(c, 30), body);
  popEl.style.left = Math.round(Math.min(innerWidth - 320, Math.max(8, r.left + sp[0] * r.width))) + 'px'; popEl.style.top = Math.round(Math.min(innerHeight - 120, Math.max(8, r.top + sp[1] * Math.max(120, r.height)))) + 'px';
  document.body.appendChild(popEl); popT = setTimeout(unpop, 7000); return popEl; }
LOFT.credits = {all: D.credits, facts: D.facts, quotes, factsOf, by, now, show, close, ask, pop, unpop, badges};
let last = '';
LOFT.on('change', () => { const c = now(), id = c ? c.song : ''; if (id !== last){ last = id; unpop(); if (c) show(); else close(); } badges(); });
LOFT.on('panel', badges); LOFT.on('ready', badges);
LOFT.on('play', () => { if (now()){ close(); pop(); } });   // the card steps aside for the music; the pop-ups carry on
LOFT.on('step', d => { if (d && d.abs % 128 === 64 && now() && !el) pop(); });
LOFT.on('stop', () => { popT = setTimeout(unpop, 2500); });
})();
