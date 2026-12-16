// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// The voice demo: the room (you in the middle, the homes around you, a line that carries what you say and pulses back
// with the answer), the look switch, practice lines from rows/practice.csv for talking without a microphone, and an
// on-screen controller that mirrors the real pad (or a simulated one) so a clip shows what the hands are doing.
(function(){
'use strict';
const V = window.VOICE, R = window.VOICE_ROWS, NS = 'http://www.w3.org/2000/svg';
const $ = s => document.querySelector(s);
const svg = $('#room'), counts = {};
const homes = R.homes, pos = {};
function mk(tag, attrs, parent){ const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.append(n); return n; }
const links = mk('g', {}, svg), nodes = mk('g', {}, svg);
homes.forEach((h, i) => {
  const a = -Math.PI / 2 + i * 2 * Math.PI / homes.length, x = Math.cos(a) * 230, y = Math.sin(a) * 175;
  pos[h.id] = [x, y]; counts[h.id] = 0;
  const col = `var(--vx-${h.id}, ${h.light})`;
  const p = mk('path', {class: 'link', id: 'ln-' + h.id, d: `M0,0 Q${x * .35 + y * .15},${y * .35 - x * .15} ${x},${y}`, stroke: col}, links);
  void p;
  const g = mk('g', {class: 'node', id: 'nd-' + h.id, transform: `translate(${x},${y})`, tabindex: '0', role: 'button', 'aria-label': 'Talk to ' + h.speaker + ' of ' + h.place}, nodes);
  mk('circle', {class: 'halo', r: 38, stroke: col}, g);
  mk('circle', {class: 'dot', r: 26, fill: col}, g);
  mk('text', {class: 'n', y: 4}, g).textContent = '0';
  mk('text', {y: 56}, g).textContent = h.speaker;
  mk('text', {class: 'place', y: 70}, g).textContent = h.place;
  g.addEventListener('click', () => V.target(h.id));
  g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); V.target(h.id); } });
});
const you = mk('g', {class: 'you'}, nodes);
mk('circle', {r: 34}, you); mk('text', {y: 5}, you).textContent = 'You';
document.documentElement.style.cssText = homes.map(h => `--vx-${h.id}:light-dark(${h.light},${h.dark})`).join(';');

function paint(d){
  const to = V.to(), st = V.state();
  for (const h of homes) {
    const on = to === 'all' || to === h.id;
    $('#nd-' + h.id).classList.toggle('on', on);
    const l = $('#ln-' + h.id);
    l.classList.toggle('on', on && (st === 'heard' || st === 'thinking' || st === 'listening' || (st === 'speaking' && (d.from === h.id || d.from === 'all'))));
    l.classList.toggle('back', st === 'speaking');
  }
  const w = V.who[to];
  $('#legend').textContent = `Talking to ${w.speaker} (${w.place}). ` + (w.question ? `${w.place} asks: ${w.question}` : 'Everyone hears it; Chorus answers for the room.');
  document.body.style.setProperty('--now', `var(--vx-${to === 'all' ? 'all' : to})`);
}
addEventListener('derpy-voice-state', e => {
  const d = e.detail;
  if (d.state === 'speaking' && d.from) { const ids = d.from === 'all' ? homes.map(h => h.id) : [d.from]; for (const id of ids) { counts[id]++; $('#nd-' + id + ' .n').textContent = counts[id]; } }
  paint(d);
});

// look switch (rows/looks.csv)
const pick = $('#lookpick');
function paintLook(){ document.body.className = 'look-' + V.look(); for (const b of pick.children) b.setAttribute('aria-checked', String(b.dataset.look === V.look())); }
for (const l of R.looks) { const b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'radio'); b.dataset.look = l.look; b.textContent = l.name; b.title = l.about; b.onclick = () => { V.setLook(l.look); paintLook(); }; pick.append(b); }
addEventListener('derpy-voice-look', paintLook);

// practice lines: a stand-in engine that "hears" the next line word by word, so the whole flow runs with no microphone
let line = 0;
const practice = {
  id: 'practice', words: [], timer: 0,
  ready: () => Promise.resolve({ok: true}),
  start(lang, onWords){
    const text = R.practice[line % R.practice.length].line; line++;
    this.words = text.split(' '); let n = 0;
    clearInterval(this.timer);
    this.timer = setInterval(() => { if (n >= this.words.length) return clearInterval(this.timer); n++; this.heard = this.words.slice(0, n).join(' '); onWords(this.heard); }, 230);
    this.heard = ''; return Promise.resolve();
  },
  stop(){ clearInterval(this.timer); return Promise.resolve(this.words.join(' ')); },
  abort(){ clearInterval(this.timer); },
};
const pBtn = $('#practice');
function setPractice(on){ window.VOICE_TEST_ENGINE = on ? practice : null; pBtn.setAttribute('aria-pressed', String(on)); V.pickEngine(); }
pBtn.onclick = () => setPractice(pBtn.getAttribute('aria-pressed') !== 'true');
if (/[?&]practice=1/.test(location.search) || document.documentElement.dataset.practice === '1') setPractice(true);

// the on-screen controller: mirrors navigator.getGamepads() (a real pad, or the simulated one a recording installs)
const padBox = $('#pad');
padBox.innerHTML = `<svg viewBox="0 0 300 190">
  <path class="body" d="M60 40 Q150 22 240 40 Q290 52 292 120 Q294 178 252 180 Q224 182 206 148 L94 148 Q76 182 48 180 Q6 178 8 120 Q10 52 60 40Z"/>
  <rect class="b" id="pb-LT" x="34" y="4" width="62" height="20" rx="8"/><text x="65" y="18">LT · who</text>
  <rect class="b" id="pb-LB" x="30" y="26" width="70" height="16" rx="7"/><text x="65" y="38">LB · talk</text>
  <rect class="b" id="pb-RT" x="204" y="4" width="62" height="20" rx="8"/><text x="235" y="18">RT</text>
  <rect class="b" id="pb-RB" x="200" y="26" width="70" height="16" rx="7"/><text x="235" y="38">RB</text>
  <circle class="stick" cx="78" cy="86" r="24"/><circle class="knob" id="pb-LS" cx="78" cy="86" r="14"/>
  <circle class="stick" cx="190" cy="128" r="24"/><circle class="knob" id="pb-RS" cx="190" cy="128" r="14"/>
  <circle class="b" id="pb-Y" cx="232" cy="68" r="10"/><text x="232" y="72">Y</text>
  <circle class="b" id="pb-X" cx="212" cy="88" r="10"/><text x="212" y="92">X</text>
  <circle class="b" id="pb-B" cx="252" cy="88" r="10"/><text x="252" y="92">B</text>
  <circle class="b" id="pb-A" cx="232" cy="108" r="10"/><text x="232" y="112">A</text>
  <path class="b" d="M104 116 h14 v-14 h14 v14 h14 v14 h-14 v14 h-14 v-14 h-14z"/>
  <text class="cap" x="150" y="176">voice: hold LB to talk · hold LT + right stick to pick</text></svg>`;
const BTN = {LT: 6, LB: 4, RT: 7, RB: 5, Y: 3, X: 2, B: 1, A: 0};
let padRaf = 0;
function padTick(){
  padRaf = 0;
  const p = [...(navigator.getGamepads ? navigator.getGamepads() : [])].find(x => x && x.connected);
  if (p) {
    padBox.hidden = false; document.body.classList.add('pad-on');
    for (const k in BTN) { const b = p.buttons[BTN[k]]; $('#pb-' + k).classList.toggle('down', !!(b && (b.pressed || b.value > .5))); }
    $('#pb-LS').setAttribute('transform', `translate(${(p.axes[0] || 0) * 9},${(p.axes[1] || 0) * 9})`);
    $('#pb-RS').setAttribute('transform', `translate(${(p.axes[2] || 0) * 9},${(p.axes[3] || 0) * 9})`);
  }
  padRaf = requestAnimationFrame(padTick);
}
addEventListener('gamepadconnected', () => { if (!padRaf) padTick(); });
$('#padsim').onclick = () => { const on = padBox.hidden; padBox.hidden = !on; document.body.classList.toggle('pad-on', on); $('#padsim').setAttribute('aria-pressed', String(on)); if (on && !padRaf) padTick(); };

paintLook(); paint({});
if (/[?&]look=(\w+)/.test(location.search)) { V.setLook(RegExp.$1); paintLook(); }
})();
