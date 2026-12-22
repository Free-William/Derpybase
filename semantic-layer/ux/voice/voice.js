// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Talk to the agents by voice: hold a button (controller LB, Alt+V, or the mic), say it, let go, and it goes to the
// home you picked on the wheel (controller LT + right stick, Alt+W, or the who chip). Replies are spoken in each
// home's own voice and always captioned. Everything it does comes from rows.js (built from rows/*.csv):
// engines (the privacy ladder), speakers, bindings, phrases, states, looks, replies and settings.
//
// Privacy: nothing listens unless a talk control is held or tapped on. The first speech engine tried keeps audio on
// the computer; the browser's cloud recognizer and online voices are used only after the person ticks the box.
//
// A host page owns the conversation by listening for 'derpy-voice-say' and calling preventDefault(), then
// VOICE.answer(text, from). Without a host, a stand-in answers from replies.csv and never claims work was done.
// A host with its own gamepad loop calls VOICE.padButton('LB'|'LT', down) and this kit stops reading buttons.
(function(){
'use strict';
if (window.VOICE) return;
const R = window.VOICE_ROWS;
if (!R) { console.warn('voice: rows.js is not loaded'); return; }
const SET = R.settings;
const store = {
  get(k, d){ try { const v = localStorage.getItem('derpy-voice-' + k); return v == null ? d : v; } catch (e) { return d; } },
  set(k, v){ try { localStorage.setItem('derpy-voice-' + k, v); } catch (e) { /* private mode: not remembered */ } },
};
const WHO = {all: R.everyone};
for (const h of R.homes) WHO[h.id] = h;
const RING = ['all'].concat(R.homes.map(h => h.id));
const LOOK = {}; for (const l of R.looks) LOOK[l.look] = l;
const STATE = {}; for (const s of R.states) STATE[s.state] = s;
const ENG = R.engines.slice().sort((a, b) => +a.order - +b.order);
const ERR = {}; for (const e of R.errors) ERR[e.code] = e.why;
const why = code => ERR[code] || ERR['not-allowed'];
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const reduced = () => (window.FEEL && FEEL.calm && FEEL.calm()) || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);

const S = {
  state: 'idle', to: WHO[store.get('to', SET.default_to)] ? store.get('to', SET.default_to) : 'all',
  look: LOOK[store.get('look', '')] ? store.get('look', '') : R.looks[0].look,
  mode: store.get('mode', SET.mode) === 'toggle' ? 'toggle' : 'hold',
  speak: store.get('speak', SET.speak_replies) !== 'off', rate: +store.get('rate', 0) || 0,
  yes: {cloud: store.get('yes-cloud', 'no') === 'yes', 'cloud-voices': store.get('yes-cloud-voices', 'no') === 'yes'},
  talking: false, wheel: false, aim: -1, interim: '', last: null, log: [], hosted: false, engine: null,
  status: {}, padOn: false, prev: {}, raf: 0, timer: 0, downAt: 0, latched: false, lang: SET.lang,
};

// ---------- the speech engines (rows/engines.csv, tried in order) ----------
function webSpeech(id, local){
  let rec = null, fin = '', all = '', done = null, err = '';
  return {
    id,
    async ready(lang){
      if (!SR) return {ok: false, why: 'This browser has no speech recognizer'};
      if (!local) return S.yes.cloud ? {ok: true} : {ok: false, why: 'Needs your yes: your voice would go to the browser maker', offer: 'yes'};
      if (!SR.available) return {ok: false, why: "This browser can't keep speech on the computer"};
      try {
        const a = await SR.available({langs: [lang], processLocally: true});
        if (a === 'available') return {ok: true};
        if (a === 'downloadable' || a === 'downloading') return {ok: false, why: 'Speech for ' + lang + ' needs a one-time download', offer: 'install'};
        return {ok: false, why: 'No on-computer speech for ' + lang};
      } catch (e) { return {ok: false, why: 'The on-computer check failed'}; }
    },
    install(lang){ return SR && SR.install ? SR.install({langs: [lang], processLocally: true}) : Promise.resolve(false); },
    start(lang, onWords, onErr){
      fin = ''; all = ''; err = '';
      if (!local && !S.yes.cloud) return Promise.reject(new Error(why('service-not-allowed')));   // never without the yes, even if picked earlier
      if (rec) { try { rec.abort(); } catch (e) { /* gone */ } }   // one recognizer at a time, ever
      rec = new SR(); rec.lang = lang; rec.interimResults = true; rec.continuous = true;
      if (local) { rec.processLocally = true; if (rec.processLocally !== true) { rec = null; return Promise.reject(new Error(why('service-not-allowed'))); } }   // the browser must keep it on the computer
      rec.onresult = e => { let f = '', m = ''; for (const r of e.results) { if (r.isFinal) f += r[0].transcript; else m += r[0].transcript; } fin = f; all = (f + ' ' + m).trim(); onWords(all); };
      rec.onerror = e => { err = e.error || 'error'; if (err !== 'no-speech' && err !== 'aborted' && onErr) onErr(why(err)); };
      done = new Promise(res => { rec.onend = () => res(); });
      rec.start();
      return Promise.resolve();
    },
    async stop(){ if (!rec) return ''; try { rec.stop(); } catch (e) { /* already stopped */ } rec = null; await done; if (err && err !== 'no-speech' && err !== 'aborted') throw new Error(why(err)); return (fin || all).trim(); },
    abort(){ if (rec) { try { rec.abort(); } catch (e) { /* gone */ } rec = null; } },
  };
}
function whisper(row){
  let asr = null, loading = null, mr = null, chunks = [], stream = null, gen = 0;
  const drop = () => { if (stream) stream.getTracks().forEach(t => t.stop()); stream = null; };
  return {
    id: row.id,
    async ready(lang, earlier, pref){
      if (!navigator.mediaDevices || !window.MediaRecorder) return {ok: false, why: 'No microphone access in this browser'};
      if (asr) return {ok: true};
      if (store.get('have-' + row.id) === 'yes' && earlier && pref !== row.id) return {ok: false, why: 'Whisper is downloaded but not loaded (an earlier engine is ready)', offer: 'install', load: true};   // no fetch while it isn't needed
      if (store.get('have-' + row.id) === 'yes') { this.install().then(() => pickEngine(), () => store.set('have-' + row.id, 'no')); return {ok: false, why: 'Loading Whisper from this browser…'}; }
      return {ok: false, why: 'Whisper needs a one-time download (' + (row.size || 'size not measured yet') + ')', offer: 'install'};
    },
    install(){
      if (!loading) loading = import(row.lib).then(m => m.pipeline('automatic-speech-recognition', row.model, {device: navigator.gpu ? 'webgpu' : 'wasm'})).then(p => { asr = p; store.set('have-' + row.id, 'yes'); return true; }, e => { loading = null; throw e; });   // a failed load can be tried again
      return loading;
    },
    async start(lang, onWords){
      const my = ++gen; let st;
      try { st = await navigator.mediaDevices.getUserMedia({audio: true}); }
      catch (e) { throw new Error(why(e && e.name === 'NotFoundError' ? 'no-mic' : e && e.name === 'NotReadableError' ? 'audio-capture' : 'not-allowed')); }
      if (my !== gen) { st.getTracks().forEach(t => t.stop()); return; }   // let go before the mic said yes: close it at once
      stream = st; chunks = [];
      try { mr = new MediaRecorder(stream); mr.ondataavailable = e => chunks.push(e.data); mr.start(250); }
      catch (e) { mr = null; drop(); throw new Error(why('audio-capture')); }   // the recorder failed: the mic must not stay open behind "blocked"
      onWords('');
    },
    async stop(){
      gen++;
      if (!mr) { drop(); return ''; }
      const ended = new Promise(r => { mr.onstop = r; }); mr.stop(); await ended; drop(); mr = null;
      const buf = await new Blob(chunks).arrayBuffer();
      const audio = await new OfflineAudioContext(1, 16000, 16000).decodeAudioData(buf);   // decoding only, resampled to 16 kHz
      const out = await asr(audio.getChannelData(0));
      return ((out && out.text) || '').trim();
    },
    abort(){ gen++; if (mr) { try { mr.stop(); } catch (e) { /* gone */ } mr = null; } drop(); },
  };
}
const ENGINES = {};
for (const e of ENG) {
  if (e.dir !== 'in') continue;
  if (e.id === 'device') ENGINES.device = webSpeech('device', true);
  else if (e.id === 'cloud') ENGINES.cloud = webSpeech('cloud', false);
  else if (e.id === 'tab') ENGINES.tab = whisper(e);
}
async function pickEngine(){
  if (window.VOICE_TEST_ENGINE) { S.engine = window.VOICE_TEST_ENGINE; return S.engine; }
  const pref = store.get('in', '');
  let chosen = null;   // decided first, then set once: a session already talking keeps the engine it started on (S.active)
  for (const row of ENG) {
    if (row.dir !== 'in' || !ENGINES[row.id]) continue;
    const st = await ENGINES[row.id].ready(S.lang, !!chosen, pref);
    S.status[row.id] = st;
    if (st.ok && (!chosen || row.id === pref)) chosen = ENGINES[row.id];
  }
  S.engine = chosen;
  paintPanel();
  return S.engine;
}

// ---------- states, captions, the log ----------
function fill(t, o){ return String(t || '').replace(/\{(\w+)\}/g, (m, k) => o && o[k] != null ? o[k] : m); }
function set(state, o){
  S.state = state;
  const row = STATE[state === 'idle' && S.mode === 'toggle' && STATE['idle-tap'] ? 'idle-tap' : state] || {};
  const who = WHO[(o && o.from) || S.to];
  ui.root.dataset.state = state;
  clearTimeout(S.fold);
  if (S.popped && (state === 'idle' || state === 'dropped' || state === 'missed')) S.fold = setTimeout(() => { if (S.popped && !S.talking && !ui.root.matches(':hover,:focus-within')) { S.popped = false; openDrawer(false); } }, +SET.fold_ms || 6000);
  ui.state.textContent = fill(row.caption, Object.assign({who: who.speaker}, o || {}));
  if (row.cue) cue(row.cue);
  dispatchEvent(new CustomEvent('derpy-voice-state', {detail: {state, to: S.to, from: o && o.from, why: o && o.why}}));
}
function cue(name, p){ if (window.FEEL && FEEL.play) FEEL.play(name, p); }
function caption(from, text, live){
  const who = from === 'you' ? null : WHO[from];
  ui.cap.textContent = '';
  if (!text) { ui.cap.hidden = true; return; }
  ui.cap.hidden = false;
  const b = document.createElement('b'); b.textContent = who ? who.speaker + ': ' : 'You → ' + WHO[S.to].speaker + ': ';
  if (who) b.style.color = 'var(--vx-' + who.id + ')';
  ui.cap.append(b);
  const words = String(text).split(/(\s+)/), seen = live ? S.capWords || 0 : 1e9;
  let n = 0;
  for (const w of words) { const s = document.createElement('span'); s.textContent = w; if (/\S/.test(w) && n++ >= seen) s.className = 'vx-new'; ui.cap.append(s); }
  S.capWords = live ? n : 0;
  ui.cap.classList.toggle('vx-live', !!live);
}
// the listening HUD: bars around the mic (Nova) or along the talk bar (Walkie) jump with each new word and settle
const BARS = 28;
function kick(v){ S.level = Math.max(S.level || 0, v); if (!S.meter) S.meter = requestAnimationFrame(meter); }
function meter(t){
  S.meter = 0;
  const live = S.state === 'listening' || S.state === 'speaking';
  S.level = (S.level || 0) * .9;
  const calm = reduced();
  ui.bars.forEach((b, i) => {
    const wob = calm ? .35 : .25 + .75 * Math.abs(Math.sin(t / 170 + i * 1.7) * Math.cos(t / 410 + i * .6));
    b.style.setProperty('--h', live ? (.12 + (calm ? .4 : S.level) * wob).toFixed(3) : '0');
  });
  ui.root.style.setProperty('--vx-level', (live ? S.level : 0).toFixed(3));
  if (live || S.level > .02) S.meter = requestAnimationFrame(meter);
}
function mark(charIndex){   // highlight the word being spoken
  let n = 0;
  for (const s of ui.cap.querySelectorAll('span')) { s.classList.toggle('vx-said', n <= charIndex); n += s.textContent.length; }
}
function addLog(from, to, text){
  const e = {at: new Date().toISOString(), from, to, text};
  S.log.push(e);
  const li = document.createElement('li');
  li.className = 'vx-line vx-' + (from === 'you' ? 'me' : 'them');
  const who = from === 'you' ? 'You → ' + WHO[to].speaker : WHO[from].speaker;
  const b = document.createElement('b'); b.textContent = who;
  if (from !== 'you') li.style.setProperty('--vx-c', 'var(--vx-' + from + ')');
  const p = document.createElement('span'); p.textContent = text;
  li.append(b, p);
  ui.log.append(li);
  ui.log.scrollTop = ui.log.scrollHeight;
  return e;
}

// ---------- talking ----------
function rumble(strong){
  if (SET.rumble !== 'on' || !navigator.getGamepads) return;
  for (const p of navigator.getGamepads() || []) if (p && p.vibrationActuator && p.vibrationActuator.playEffect) p.vibrationActuator.playEffect('dual-rumble', {duration: strong ? 60 : 35, weakMagnitude: .35, strongMagnitude: strong ? .3 : 0}).catch(() => {});
}
async function talkDown(src){
  if (S.talking) return;
  hush();
  S.talking = true; S.src = src; S.downAt = performance.now(); S.interim = '';
  const my = S.press = (S.press || 0) + 1, live = () => S.talking && S.press === my;   // let go and pressed again while this one waited: this one is over
  ui.root.classList.add('vx-hot'); ui.mic.setAttribute('aria-pressed', 'true');
  clearTimeout(S.fold);
  if (!ui.root.classList.contains('vx-open')) { S.popped = true; openDrawer(true); }   // pops out while in use
  const e = S.engine || await pickEngine();
  if (!live()) return;
  if (!e) { S.talking = false; ui.root.classList.remove('vx-hot'); ui.mic.setAttribute('aria-pressed', 'false'); set('blocked', {why: blockedWhy()}); openPanel(true); return; }
  if (e.id !== 'practice' && !window.VOICE_TEST_ENGINE && !(await hasMic())) { if (!live()) return; S.talking = false; ui.root.classList.remove('vx-hot'); ui.mic.setAttribute('aria-pressed', 'false'); set('blocked', {why: why('no-mic')}); return; }
  if (!live()) return;
  rumble(false);
  set('listening');
  clearTimeout(S.timer); S.timer = setTimeout(() => talkUp('timeout'), (+SET.max_listen_s || 45) * 1000);
  S.capWords = 0; caption('you', '', true); kick(.5);
  S.active = e;
  const failed = msg => { if (!live()) return; S.talking = false; S.latched = false; clearTimeout(S.timer); ui.root.classList.remove('vx-hot'); ui.mic.setAttribute('aria-pressed', 'false'); e.abort(); S.active = null; caption('you', ''); set('blocked', {why: msg}); };
  try { await e.start(S.lang, words => { if (!live()) return; const grew = words.length > S.interim.length; S.interim = words; caption('you', words, true); if (grew) { kick(1); breathe(); } }, failed); }
  catch (err) { if (!live()) return; S.talking = false; S.latched = false; clearTimeout(S.timer); S.active = null; ui.root.classList.remove('vx-hot'); ui.mic.setAttribute('aria-pressed', 'false'); caption('you', ''); set('blocked', {why: err.message || 'The microphone was refused'}); }
}
async function hasMic(){   // labels need permission, but the kinds are listed without it
  try { const d = await navigator.mediaDevices.enumerateDevices(); return d.some(x => x.kind === 'audioinput'); } catch (e) { return true; }
}
function blockedWhy(){
  for (const row of ENG) if (row.dir === 'in' && S.status[row.id] && S.status[row.id].offer) return S.status[row.id].why;
  return 'No speech engine here; type instead';
}
async function talkUp(){
  if (!S.talking) return;
  S.talking = false; S.latched = false; clearTimeout(S.timer);
  ui.root.classList.remove('vx-hot'); ui.mic.setAttribute('aria-pressed', 'false');
  rumble(true);
  let t = '';
  const e = S.active; S.active = null;
  if (!e) return;
  try { t = await e.stop(); } catch (err) { set('blocked', {why: err.message}); return; }
  heard(t || S.interim);
}
function cancel(){
  if (S.talking) { S.talking = false; S.latched = false; clearTimeout(S.timer); ui.root.classList.remove('vx-hot'); ui.mic.setAttribute('aria-pressed', 'false'); if (S.active) S.active.abort(); S.active = null; caption('you', ''); set('dropped'); return true; }
  if (S.state === 'speaking') { hush(); return true; }
  return false;
}
function breathe(){ if (reduced()) return; ui.ring.classList.remove('vx-pulse'); void ui.ring.getBoundingClientRect(); ui.ring.classList.add('vx-pulse'); }

// phrases.csv: commands said on their own, and "talk to X ..." said first
const NAMES = {};
for (const id of RING) { const w = WHO[id]; for (const n of [id, w.speaker, w.place, w.place.replace(/^the /i, '')].concat(w.sounds_like || [])) NAMES[n.toLowerCase()] = id; }
const NAME_RX = Object.keys(NAMES).sort((a, b) => b.length - a.length).map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|');
const PHRASES = R.phrases.map(p => ({row: p, alts: p.say.split('|').map(a => new RegExp('^' + a.trim().replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace('\\{home\\}', '{home}').replace('{home}', '(' + NAME_RX + ')') + '\\b[\\s,.:;!?-]*', 'i'))}));
function parse(text){
  const t = String(text || '').trim().replace(/[.!?]+$/, '');
  for (const {row, alts} of PHRASES) for (const rx of alts) {
    const m = rx.exec(t);
    if (!m) continue;
    const rest = t.slice(m[0].length).trim();
    if (row.action === 'target' && row.arg !== '{home}' && rest && !/\s/.test(m[0].trim())) continue;   // "everyone knows..." is a message, not a switch
    if (row.action === 'target') return {action: 'target', arg: row.arg === '{home}' ? NAMES[m[1].toLowerCase()] : row.arg, rest};
    if (!rest) return {action: row.action, arg: row.arg, rest: ''};
  }
  return {action: 'say', rest: t};
}
function heard(text, typed){
  const c = parse(text);
  if (c.action === 'cancel') { caption('you', ''); set('dropped'); return; }
  if (c.action === 'repeat') { if (S.last) answer(S.last.text, S.last.from, true); else set('missed'); return; }
  if (c.action === 'hush') { hush(); set('idle'); return; }
  if (c.action === 'rate') { setRate(S.rate + +c.arg); set('idle'); return; }
  if (c.action === 'target') { target(c.arg); if (!c.rest) { set('idle'); return; } }
  const said = c.rest;
  if (said.length < (+SET.min_chars || 2)) { caption('you', ''); set('missed'); return; }
  send(said, typed);
}
function send(said, typed){
  const to = S.to;
  addLog('you', to, said);
  caption('you', said);
  set('heard');
  const ev = new CustomEvent('derpy-voice-say', {detail: {text: said, to, typed: !!typed, home: WHO[to]}, cancelable: true});
  dispatchEvent(ev);
  setTimeout(() => { if (S.state === 'heard') set('thinking'); }, 220);
  if (!ev.defaultPrevented) setTimeout(() => standIn(said, to), +SET.stand_in_ms || 900);
}
function standIn(said, to){
  const who = WHO[to], o = {speaker: who.speaker, place: who.place, said, question: who.question};
  const lines = R.replies.filter(r => (to === 'all' ? r.when === 'all' : r.when === 'any')).map(r => fill(r.text, o));
  answer(lines.join(' '), to);
}

// ---------- speaking replies ----------
let voices = [];
function loadVoices(){ voices = window.speechSynthesis ? speechSynthesis.getVoices() : []; }
if (window.speechSynthesis) { loadVoices(); speechSynthesis.addEventListener && speechSynthesis.addEventListener('voiceschanged', loadVoices); }
function voiceFor(who){   // each home gets its hinted voice if free, else the next unused one; only when voices run out do homes share
  const ok = voices.filter(v => (v.localService || S.yes['cloud-voices']) && v.lang && v.lang.slice(0, 2).toLowerCase() === S.lang.slice(0, 2).toLowerCase());
  if (!ok.length) return null;
  const key = ok.map(v => v.name + '/' + v.lang + '/' + (v.localService ? 'local' : 'online')).join('|');
  if (S.castKey !== key || !ok.includes(S.cast[who.id])) {   // a cast voice must still be one of the allowed objects
    S.castKey = key; S.cast = {};
    const used = new Set();
    for (const id of RING) {
      const w = WHO[id]; let pick = null;
      for (const h of (w.voice_hint || '').split('|').filter(Boolean)) { pick = ok.find(x => (x.name.indexOf(h) >= 0 || x.lang === h) && !used.has(x.name)); if (pick) break; }
      if (!pick) pick = ok.find(x => !used.has(x.name)) || ok[RING.indexOf(id) % ok.length];
      used.add(pick.name); S.cast[id] = pick;
    }
  }
  return S.cast[who.id];
}
function hush(){ clearInterval(S.karaoke); if (window.speechSynthesis) speechSynthesis.cancel(); if (S.state === 'speaking') set('idle'); }
function answer(text, from, again){
  from = WHO[from] ? from : 'all';
  const who = WHO[from];
  if (!again) addLog(from, S.to, text);
  S.last = {text, from};
  set('speaking', {from});
  caption(from, text);
  cue(who.earcon); kick(.7);
  return new Promise(done => {
    let over = false;
    const end = () => { if (over) return; over = true; clearInterval(S.karaoke); if (S.state === 'speaking') { mark(1e9); set('idle'); } done(); };
    const read = () => {   // no voice: the caption carries it, lit word by word at reading pace
      const per = 60000 / 170 / 5.5, t0 = performance.now();
      clearInterval(S.karaoke);
      S.karaoke = setInterval(() => { const c = (performance.now() - t0) / per; mark(c); if (c % 40 < 2) kick(.5); if (c > text.length + 30) end(); }, 80);
    };
    const v = S.speak && window.speechSynthesis && window.SpeechSynthesisUtterance ? voiceFor(who) : null;
    if (!v) { read(); return; }   // no voice you allowed: captions only, never the browser's default (it may be an online one)
    const u = new SpeechSynthesisUtterance(text);
    u.voice = v;
    u.lang = S.lang; u.pitch = who.pitch; u.rate = Math.max(.5, Math.min(2, who.rate * (1 + S.rate)));
    u.onboundary = e => { mark(e.charIndex); kick(.8); };
    u.onend = end; u.onerror = end;
    setTimeout(() => { if (S.state === 'speaking' && !speechSynthesis.speaking && !over) read(); }, 1500);   // the voice never started: captions carry it
    speechSynthesis.speak(u);
  });
}
function setRate(r){ S.rate = Math.max(-.5, Math.min(.8, Math.round(r * 100) / 100)); store.set('rate', S.rate); paintPanel(); }

// ---------- who you're talking to: the wheel ----------
function target(id){
  if (!WHO[id]) return false;
  S.to = id; store.set('to', id);
  paintWho();
  dispatchEvent(new CustomEvent('derpy-voice-state', {detail: {state: S.state, to: id}}));
  return true;
}
function arc(){ const l = LOOK[S.look]; return [+l.arc_from, +l.arc_to]; }
function wedgeAngle(i){ const [a, b] = arc(), full = Math.abs(b - a) >= 360, n = RING.length; return a + (b - a) * (full ? i / n : (i + .5) / n); }
function openWheel(on){
  if (S.wheel === !!on) return;
  S.wheel = !!on;
  ui.wheel.hidden = !on;
  ui.root.classList.toggle('vx-wheeling', !!on);
  if (on) { S.aim = RING.indexOf(S.to); drawWheel(); cue('open'); }
  else { if (S.aim >= 0 && RING[S.aim] !== S.to) { target(RING[S.aim]); cue('snap'); } else cue('close'); }
}
function aimAt(x, y){
  const dz = +SET.wheel_deadzone || .45;
  if (Math.hypot(x, y) < dz) return;
  let ang = Math.atan2(y, x) * 180 / Math.PI;
  let best = -1, bd = 1e9;
  RING.forEach((id, i) => { let d = Math.abs(((ang - wedgeAngle(i)) % 360 + 540) % 360 - 180); if (d < bd) { bd = d; best = i; } });
  if (best !== S.aim) { S.aim = best; drawWheel(); cue('tick'); }
}
function stepAim(d){ S.aim = (S.aim + d + RING.length) % RING.length; drawWheel(); cue('tick'); }
function drawWheel(){
  const NS = 'http://www.w3.org/2000/svg', r0 = 46, r1 = 118, c = 130;
  const svg = ui.wheelSvg; while (svg.firstChild) svg.firstChild.remove();
  const n = RING.length, [a, b] = arc(), full = Math.abs(b - a) >= 360, span = (b - a) / n;
  RING.forEach((id, i) => {
    const w = WHO[id], mid = wedgeAngle(i), s = (mid - span / 2 + .8) * Math.PI / 180, e = (mid + span / 2 - .8) * Math.PI / 180;
    const P = (r, t) => (c + r * Math.cos(t)).toFixed(1) + ',' + (c + r * Math.sin(t)).toFixed(1);
    const big = Math.abs(span) > 180 ? 1 : 0;
    const g = document.createElementNS(NS, 'g');
    g.setAttribute('class', 'vx-wedge' + (i === S.aim ? ' vx-aim' : '') + (id === S.to ? ' vx-cur' : ''));
    g.setAttribute('role', 'menuitemradio'); g.setAttribute('aria-checked', String(id === S.to));
    g.setAttribute('aria-label', w.speaker + ', ' + w.place); g.dataset.id = id;
    g.style.setProperty('--vx-c', 'var(--vx-' + id + ')'); g.style.setProperty('--vx-c-ink', 'var(--vx-ink-' + id + ')');
    const path = document.createElementNS(NS, 'path');
    path.setAttribute('d', 'M' + P(r0, s) + ' L' + P(r1, s) + ' A' + r1 + ',' + r1 + ' 0 ' + big + ' 1 ' + P(r1, e) + ' L' + P(r0, e) + ' A' + r0 + ',' + r0 + ' 0 ' + big + ' 0 ' + P(r0, s) + 'Z');
    const lab = document.createElementNS(NS, 'text'), t = mid * Math.PI / 180, lr = (r0 + r1) / 2;
    lab.setAttribute('x', (c + lr * Math.cos(t)).toFixed(1)); lab.setAttribute('y', (c + lr * Math.sin(t)).toFixed(1));
    lab.textContent = w.speaker;
    const sub = document.createElementNS(NS, 'text');
    sub.setAttribute('class', 'vx-sub'); sub.setAttribute('x', lab.getAttribute('x')); sub.setAttribute('y', (c + lr * Math.sin(t) + 12).toFixed(1));
    sub.textContent = w.place;
    g.append(path, lab, sub);
    g.addEventListener('click', () => { S.aim = i; openWheel(false); });
    svg.append(g);
  });
  const hub = document.createElementNS(NS, 'text');
  hub.setAttribute('class', 'vx-hub'); hub.setAttribute('x', c); hub.setAttribute('y', c + 4);
  hub.textContent = S.aim >= 0 ? WHO[RING[S.aim]].speaker : '';
  svg.append(hub);
  void full;
}

// ---------- controls: pad, keys, pointer ----------
const PAD = {}; for (const b of R.bindings) if (b.source === 'pad') PAD[b.control] = b;
function padButton(name, down){
  S.hosted = true;
  press(name, down);
}
function press(name, down){
  if (S.prev[name] === down) return;
  S.prev[name] = down;
  paintPad();
  if (name === 'LB') { if (down) talkDown('pad'); else talkUp(); }
  else if (name === 'LT') {
    if (down && S.talking) { cancel(); S.ltCancel = true; return; }
    if (!down && S.ltCancel) { S.ltCancel = false; return; }
    openWheel(down);
  }
}
function padStick(x, y){ if (S.wheel) aimAt(x, y); S.stick = [x, y]; paintPad(); }
function readPad(){ const l = navigator.getGamepads ? navigator.getGamepads() : []; for (const p of l || []) if (p && p.connected) return p; return null; }
function padGone(){   // unplugged or out of battery: nothing will ever let go of LB, so drop what it held
  S.padOn = false; ui.root.classList.remove('vx-pad');
  S.prev.LB = false; S.prev.LT = false; S.ltCancel = false;
  if (S.talking && S.src === 'pad') cancel();
  if (S.wheel) openWheel(false);
}
function tick(){
  S.raf = 0;
  const p = readPad();
  if (!p) { if (S.padOn) padGone(); return; }
  if (!S.padOn) { S.padOn = true; ui.root.classList.add('vx-pad'); paintHints(); }
  if (!S.hosted) {
    const lb = p.buttons[+PAD.LB.index], lt = p.buttons[+PAD.LT.index];
    press('LB', !!(lb && lb.pressed));
    press('LT', !!(lt && (lt.pressed || lt.value > .5)));
  }
  const ax = (PAD['Right stick'].index || '2|3').split('|').map(Number);
  padStick(p.axes[ax[0]] || 0, p.axes[ax[1]] || 0);
  S.raf = requestAnimationFrame(tick);
}
function poll(){ if (!S.raf) S.raf = requestAnimationFrame(tick); }
addEventListener('gamepadconnected', poll);
addEventListener('gamepaddisconnected', () => { if (!readPad()) { padGone(); paintHints(); } });

const KEYS = {}; for (const b of R.bindings) if (b.source === 'key') KEYS[b.index] = b;
addEventListener('keydown', e => {
  const b = KEYS[e.code];
  if (!b) return;
  if (b.control.indexOf('Alt+') === 0 && !e.altKey) return;
  if (b.action === 'cancel') { if (ui.panel && !ui.panel.hidden && !S.talking && !S.wheel) { openPanel(false); ui.gear.focus(); e.preventDefault(); return; } if (S.wheel) { S.aim = RING.indexOf(S.to); openWheel(false); e.preventDefault(); } else if (cancel()) e.preventDefault(); return; }
  e.preventDefault();
  if (e.repeat) return;
  if (b.action === 'talk') talkDown('key');
  if (b.action === 'wheel') openWheel(true);
}, true);
addEventListener('keyup', e => {
  const b = KEYS[e.code];
  if (b && b.action === 'talk' && S.src === 'key' && !S.latched) talkUp();
  if (b && b.action === 'wheel') openWheel(false);
  if (e.key === 'Alt') { if (S.wheel) openWheel(false); if (S.talking && S.src === 'key' && !S.latched) talkUp(); }   // Alt up first: V's keyup may never come
}, true);
addEventListener('blur', () => { if (S.talking) cancel(); });   // focus gone, key and button releases go elsewhere: stop listening
document.addEventListener('visibilitychange', () => { if (document.hidden && S.talking) cancel(); });
addEventListener('keydown', e => {
  if (!S.wheel) return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { stepAim(1); e.preventDefault(); }
  if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { stepAim(-1); e.preventDefault(); }
  if (e.key === 'Enter') { openWheel(false); e.preventDefault(); }
}, true);

// ---------- the UI (all text from rows) ----------
const ui = {};
function el(tag, cls, attrs){ const n = document.createElement(tag); if (cls) n.className = cls; for (const k in attrs || {}) n.setAttribute(k, attrs[k]); return n; }
function build(){
  const root = ui.root = el('div', 'vx vx-' + S.look, {id: 'vx', 'data-state': 'idle', role: 'region', 'aria-label': 'Talk to the agents'});
  const colours = R.homes.concat([R.everyone]).map(h => '--vx-' + h.id + ':light-dark(' + h.light + ',' + h.dark + ')').join(';');
  root.setAttribute('style', colours);
  ui.cap = el('div', 'vx-cap', {'aria-live': 'polite', hidden: ''});
  const dock = ui.dock = el('div', 'vx-dock');
  ui.mic = el('button', 'vx-mic', {type: 'button', 'aria-pressed': 'false', 'aria-label': hint('pointer', 'talk')});
  ui.ring = el('span', 'vx-ring', {'aria-hidden': 'true'});
  const icon = el('span', 'vx-icon', {'aria-hidden': 'true'});
  icon.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26"><rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  const hud = el('span', 'vx-hud', {'aria-hidden': 'true'});
  ui.bars = [];
  for (let i = 0; i < BARS; i++) { const b = el('i', 'vx-bar'); b.style.setProperty('--i', i); b.style.setProperty('--n', BARS); hud.append(b); ui.bars.push(b); }
  const rings = el('span', 'vx-rings', {'aria-hidden': 'true'});
  for (let i = 0; i < 3; i++) rings.append(el('i', 'vx-r' + i));
  const rec = el('span', 'vx-rec', {'aria-hidden': 'true'}); rec.textContent = 'REC';
  ui.mic.append(rings, hud, ui.ring, icon, rec);
  ui.state = el('span', 'vx-state', {'aria-live': 'polite'});
  ui.who = el('button', 'vx-who', {type: 'button', 'aria-haspopup': 'menu', title: hint('pointer', 'wheel')});
  ui.gear = el('button', 'vx-gear', {type: 'button', 'aria-label': 'Voice settings', 'aria-expanded': 'false'}); ui.gear.textContent = '⚙';
  ui.tab = el('button', 'vx-tab', {type: 'button', 'aria-label': 'Open the conversation', 'aria-expanded': 'false'}); ui.tab.textContent = 'Talk';
  ui.hints = el('div', 'vx-hints');
  ui.wheel = el('div', 'vx-wheel', {role: 'menu', 'aria-label': 'Who you are talking to', hidden: ''});
  ui.wheelSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); ui.wheelSvg.setAttribute('viewBox', '0 0 260 260');
  ui.wheel.append(ui.wheelSvg);
  ui.drawer = el('div', 'vx-drawer');
  ui.log = el('ol', 'vx-log', {'aria-label': 'Conversation'});
  const form = el('form', 'vx-type');
  ui.input = el('input', '', {type: 'text', placeholder: 'Or type to ' + WHO[S.to].speaker + '…', 'aria-label': 'Type a message'});
  const go = el('button', '', {type: 'submit'}); go.textContent = 'Send';
  form.append(ui.input, go);
  form.addEventListener('submit', e => { e.preventDefault(); const t = ui.input.value.trim(); if (!t) return; ui.input.value = ''; heard(t, true); });
  ui.panel = el('div', 'vx-panel', {hidden: '', role: 'dialog', 'aria-label': 'Voice settings'});
  ui.drawer.append(ui.log, form);
  dock.append(ui.wheel, ui.who, ui.mic, ui.state, ui.gear, ui.hints);
  root.append(ui.tab, ui.drawer, dock, ui.panel, ui.cap);
  document.body.append(root);

  let quick = false;
  ui.mic.addEventListener('pointerdown', e => {
    if (e.button !== 0) return;   // right or middle click: not a press of the mic
    e.preventDefault(); ui.mic.setPointerCapture && ui.mic.setPointerCapture(e.pointerId);
    if (S.talking && (S.latched || S.mode === 'toggle')) { talkUp(); quick = true; return; }
    quick = false; talkDown('pointer');
  });
  ui.mic.addEventListener('pointercancel', () => { if (S.talking && S.src === 'pointer' && !S.latched) cancel(); });
  ui.mic.addEventListener('pointerup', e => {
    if (e.button !== 0) return;
    if (quick || !S.talking || S.src !== 'pointer') return;
    if (S.mode === 'toggle' || performance.now() - S.downAt < 250) { S.latched = true; return; }   // a tap: keep listening until the next tap
    talkUp();
  });
  ui.mic.addEventListener('keydown', e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat) { if (S.talking) talkUp(); else { talkDown('key'); S.latched = true; } } } });
  ui.who.addEventListener('click', () => openWheel(!S.wheel));
  ui.gear.addEventListener('click', () => openPanel(ui.panel.hidden));
  ui.tab.addEventListener('click', () => openDrawer(!root.classList.contains('vx-open')));
  paintInks(); paintWho(); paintHints(); set('idle');
  if (S.look === 'nova') openDrawer(true);
}
function hint(source, action){ const b = R.bindings.find(x => x.source === source && x.action === action); return b ? b.hint : ''; }
function openDrawer(on){ ui.root.classList.toggle('vx-open', !!on); ui.tab.setAttribute('aria-expanded', String(!!on)); cue(on ? 'open' : 'close'); }
function inkOn(colourVar){   // dark or white text, whichever reads on this home's colour in the current look
  const probe = el('i'); probe.style.cssText = 'position:absolute;width:0;height:0;color:' + colourVar; ui.root.append(probe);
  const m = getComputedStyle(probe).color.match(/[\d.]+/g) || [0, 0, 0]; probe.remove();
  const L = m.slice(0, 3).map(v => { v = v / 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); });
  const lum = .2126 * L[0] + .7152 * L[1] + .0722 * L[2];
  return (lum + .05) / .05 > 1.05 / (lum + .05) ? '#0b1020' : '#ffffff';
}
function paintInks(){ for (const id of RING) ui.root.style.setProperty('--vx-ink-' + id, inkOn('var(--vx-' + id + ')')); }
function paintWho(){
  const w = WHO[S.to];
  ui.who.textContent = '';
  const dot = el('i', 'vx-dot'); dot.style.background = 'var(--vx-' + w.id + ')';
  const t = el('span'); t.textContent = w.speaker;
  const p = el('small'); p.textContent = w.place;
  ui.who.append(dot, t, p);
  ui.who.setAttribute('aria-label', 'Talking to ' + w.speaker + ' of ' + w.place + '. ' + hint('pointer', 'wheel'));
  ui.root.style.setProperty('--vx-now', 'var(--vx-' + w.id + ')');
  ui.root.style.setProperty('--vx-now-ink', 'var(--vx-ink-' + w.id + ')');
  if (ui.input) ui.input.placeholder = 'Or type to ' + w.speaker + '…';
}
function paintHints(){
  const src = S.padOn ? 'pad' : 'key';
  ui.hints.textContent = '';
  for (const b of R.bindings.filter(x => x.source === src && (x.action === 'talk' || x.action === 'wheel'))) {
    const k = el('kbd', 'vx-k vx-k-' + b.control.replace(/\W+/g, '')); k.textContent = b.control;
    const s = el('span'); s.textContent = b.action === 'talk' ? 'talk' : 'who';
    ui.hints.append(k, s);
  }
}
function paintPad(){ if (!ui.hints) return; for (const k of ui.hints.querySelectorAll('kbd')) { const name = k.textContent; k.classList.toggle('vx-down', !!S.prev[name]); } }
function openPanel(on){ ui.panel.hidden = !on; ui.gear.setAttribute('aria-expanded', String(!!on)); if (on) { paintPanel(); pickEngine(); } cue(on ? 'open' : 'close'); }
function row(label, control){ const r = el('label', 'vx-row'); const s = el('span'); s.textContent = label; r.append(s, control); return r; }
function choice(options, cur, onPick){
  const g = el('div', 'vx-seg', {role: 'radiogroup'});
  for (const [v, t] of options) { const b = el('button', '', {type: 'button', role: 'radio', 'aria-checked': String(v === cur)}); b.textContent = t; b.addEventListener('click', () => { onPick(v); cue('toggle'); paintPanel(); }); g.append(b); }
  return g;
}
function paintPanel(){
  const P = ui.panel; if (!P || P.hidden) return;
  P.textContent = '';
  const h = el('h3'); h.textContent = 'Voice';
  const x = el('button', 'vx-x', {type: 'button', 'aria-label': 'Close voice settings'}); x.textContent = '×'; x.addEventListener('click', () => { openPanel(false); ui.gear.focus(); });
  P.append(x, h);
  P.append(row('Talk button', choice([['hold', 'Hold to talk'], ['toggle', 'Tap on, tap off']], S.mode, setMode)));
  P.append(row('Look', choice(R.looks.map(l => [l.look, l.name]), S.look, setLook)));
  P.append(row('Read replies aloud', choice([['on', 'On'], ['off', 'Captions only']], S.speak ? 'on' : 'off', v => { S.speak = v === 'on'; store.set('speak', v); if (!S.speak) hush(); })));
  P.append(row('Voice speed', choice([[-.15, 'Slower'], [0, 'Normal'], [.15, 'Faster']], S.rate, setRate)));
  const ins = el('ul', 'vx-engines');
  for (const e of ENG.filter(x => x.dir === 'in')) {
    const li = el('li', 'vx-eng vx-where-' + e.where);
    const st = e.id === 'typed' ? {ok: true} : S.status[e.id] || {ok: false, why: 'Not checked yet'};
    const using = S.engine && S.engine.id === e.id;
    li.dataset.id = e.id;
    const b = el('b'); b.textContent = (using ? '● ' : '') + e.name;
    const w = el('small'); w.textContent = e.where === 'cloud' ? 'leaves this computer' : e.where === 'tab' ? 'stays in this tab' : 'stays on this computer';
    const why = el('span'); why.textContent = st.ok ? (using ? 'In use' : 'Ready') : st.why;
    li.title = e.about;
    li.append(b, w, why);
    if (st.ok && !using && ENGINES[e.id]) { const u = el('button', '', {type: 'button'}); u.textContent = 'Use this'; u.addEventListener('click', () => { store.set('in', e.id); pickEngine(); cue('snap'); }); li.append(u); }
    if (e.opt_in === 'yes') { const c = el('input', '', {type: 'checkbox', 'aria-label': 'Let ' + e.name + ' hear me'}); c.checked = !!S.yes[e.id]; c.addEventListener('change', () => consent(e.id, c.checked)); const l = el('label', 'vx-yes'); l.append(c, document.createTextNode(' Yes, send my voice there')); li.append(l); }   // shown while ticked too, so the yes can be taken back
    if (st.offer === 'install') { const d = el('button', '', {type: 'button'}); d.textContent = st.load ? 'Load' : 'Download'; d.addEventListener('click', async () => { d.disabled = true; d.textContent = st.load ? 'Loading…' : 'Downloading…'; try { await ENGINES[e.id].install(S.lang); } catch (err) { d.textContent = 'Failed: ' + err.message; return; } pickEngine(); }); li.append(d); }
    ins.append(li);
  }
  const hi = el('h4'); hi.textContent = 'Hearing you (tried in this order)'; P.append(hi, ins);
  const outs = R.engines.filter(x => x.dir === 'out' && x.opt_in === 'yes');
  for (const o of outs) { const c = el('input', '', {type: 'checkbox', 'aria-label': 'Use ' + o.name}); c.checked = !!S.yes[o.id]; c.addEventListener('change', () => consent(o.id, c.checked)); const l = el('label', 'vx-yes'); l.title = o.about; l.append(c, document.createTextNode(' ' + o.name + ' (leave this computer)')); P.append(l); }
  const keys = el('p', 'vx-keys'); keys.textContent = R.bindings.filter(b => b.source !== 'pointer').map(b => b.control + ': ' + b.hint).join(' · ');
  P.append(keys);
}
function setMode(m){ S.mode = m === 'toggle' ? 'toggle' : 'hold'; store.set('mode', S.mode); if (S.state === 'idle') set('idle'); }
function consent(id, on){   // a yes from rows/engines.csv opt_in=yes; taking it back stops that engine now, not next time
  S.yes[id] = !!on; store.set('yes-' + id, on ? 'yes' : 'no');
  if (!on) {
    if (store.get('in', '') === id) store.set('in', '');
    if (S.talking && S.active && S.active.id === id) cancel();
    if (S.state === 'speaking' && id !== 'cloud') hush();
  }
  pickEngine(); cue(on ? 'snap' : 'unsnap');
}
function setLook(id){
  if (!LOOK[id]) return false;
  S.popped = false;
  ui.root.classList.remove('vx-' + S.look); S.look = id; store.set('look', id); ui.root.classList.add('vx-' + id); paintInks();
  if (S.wheel) drawWheel();
  openDrawer(id === 'nova');
  dispatchEvent(new CustomEvent('derpy-voice-look', {detail: {look: id}}));
  return true;
}

window.VOICE = {
  rows: R, who: WHO, ring: RING, log: S.log, parse,
  state: () => S.state, to: () => S.to, look: () => S.look, engine: () => S.engine && S.engine.id, status: () => S.status,
  hold: () => talkDown('api'), release: talkUp, cancel, target, wheel: openWheel, aim: aimAt, padButton, padStick,
  answer, say: t => heard(t, true), hush, setLook, setMode,
  setLang: l => { S.lang = l; S.engine = null; }, pickEngine, openPanel, openDrawer,
};
if (document.body) build(); else addEventListener('DOMContentLoaded', build);
poll();
})();
