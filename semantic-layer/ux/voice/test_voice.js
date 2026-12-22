// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// The voice kit in a real browser on its demo page. Microphones, recognizers, voices and controllers are stand-ins
// installed before the page loads, so these checks need no hardware and no network. They check:
//  - nothing listens until a talk control is held, and a held control is let go of by the timeout row;
//  - the privacy ladder: the on-computer recognizer is tried first with processLocally on; the cloud recognizer is
//    never started without the person's yes, and is once they give it; online voices likewise;
//  - hold, speak, let go sends to who is picked; "talk to Rivet ..." picks Workshop and sends the rest;
//  - phrases said on their own (never mind, say that again) act and send nothing; too-short speech sends nothing;
//  - the stand-in repeats what it heard and never claims work was done; a host that takes the message answers instead;
//  - the controller: LB talks, LT + right stick picks a wedge on release, LT while talking drops it; a host's pad loop
//    (padButton) turns the kit's own button reading off;
//  - Alt+V and Alt+W, typed messages, both looks, and reduced motion.
//  - challenge C47 (Antigravity, 12-21): no default or online voice without a yes; the cloud yes stays shown and taking it
//    back stops cloud now; processLocally must stick; the mic is closed after any let-go (Alt first, blur, hidden tab,
//    pointercancel, a mic granted late); a sentence ends on the engine it began on; Whisper isn't fetched when not needed
//    and a failed load can be retried; "everyone knows" is a message; the panel closes; tap mode says so.
// Run: node semantic-layer/ux/voice/test_voice.js
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = 'file://' + path.resolve(__dirname, 'demo.html');
let pass = 0, fail = 0;
function ok(cond, what){ if (cond) { pass++; console.log('ok   ' + what); } else { fail++; console.log('FAIL ' + what); } }

// Installed before any page script: a recognizer, voices and a gamepad we can drive from the test.
const STUBS = `
window.__sr = {started: 0, local: [], words: '', avail: 'unavailable', aborted: 0, sticky: true};
class FakeSR {
  constructor(){ this._pl = false; }
  get processLocally(){ return this._pl; }
  set processLocally(v){ if (window.__sr.sticky) this._pl = v; }   // sticky false: a browser that ignores it
  static available(o){ return Promise.resolve(window.__sr.avail); }
  static install(){ window.__sr.avail = 'available'; return Promise.resolve(true); }
  start(){ window.__sr.started++; window.__sr.local.push(this.processLocally); window.__sr.live = this; }
  say(t){ this.onresult({results: [Object.assign([{transcript: t}], {isFinal: true})]}); }
  stop(){ setTimeout(() => this.onend && this.onend(), 10); }
  abort(){ window.__sr.aborted++; setTimeout(() => this.onend && this.onend(), 10); }
}
if (!window.__noSR) window.SpeechRecognition = FakeSR;
window.__spoken = [];
const V = window.__V || [{name: 'Local One', lang: 'en-US', localService: true}, {name: 'Local Two', lang: 'en-US', localService: true}, {name: 'Local Three', lang: 'en-US', localService: true}, {name: 'Cloud Nice', lang: 'en-US', localService: false}];
window.__noMic = false;
if (!navigator.mediaDevices) Object.defineProperty(navigator, 'mediaDevices', {value: {}});
navigator.mediaDevices.enumerateDevices = () => Promise.resolve(window.__noMic ? [{kind: 'audiooutput'}] : [{kind: 'audioinput'}, {kind: 'audiooutput'}]);
Object.defineProperty(window, 'speechSynthesis', {value: {getVoices: () => V, speaking: false, cancel(){}, addEventListener(){},
  speak(u){ window.__spoken.push({text: u.text, voice: u.voice && u.voice.name, local: !!(u.voice && u.voice.localService), pitch: u.pitch}); setTimeout(() => u.onend && u.onend(), 20); }}});
window.SpeechSynthesisUtterance = function(t){ this.text = t; };
window.__pad = {connected: true, id: 'stand-in pad', buttons: Array.from({length: 17}, () => ({pressed: false, value: 0})), axes: [0, 0, 0, 0]};
window.__padOn = false;
navigator.getGamepads = () => window.__padOn ? [window.__pad] : [];
`;

(async () => {
  const browser = await chromium.launch();
  async function open(q, extra){
    const ctx = await browser.newContext({viewport: {width: 1280, height: 760}, reducedMotion: (extra && extra.reduced) ? 'reduce' : 'no-preference'});
    if (extra && extra.pre) await ctx.addInitScript(extra.pre);
    await ctx.addInitScript(STUBS);
    if (extra && extra.route) await ctx.route(extra.route.url, extra.route.handler);
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(PAGE + (q || ''));
    await page.waitForFunction(() => window.VOICE);
    page.errors = errors;
    return page;
  }
  const settle = (p, ms) => p.waitForTimeout(ms || 60);
  const state = p => p.evaluate(() => VOICE.state());
  const log = p => p.evaluate(() => VOICE.log.map(e => ({from: e.from, to: e.to, text: e.text})));

  console.log('nothing listens until asked');
  let p = await open();
  await settle(p, 300);
  ok(await p.evaluate(() => window.__sr.started) === 0, 'no recognizer started on load');
  ok(await state(p) === 'idle', 'idle on load');

  console.log('privacy ladder');
  await p.evaluate(() => VOICE.hold()); await settle(p, 150);
  ok(await p.evaluate(() => window.__sr.started) === 0, 'cloud recognizer not started without a yes');
  ok(await state(p) === 'blocked', 'blocked, with a reason, when no engine may run');
  ok(await p.evaluate(() => VOICE.status().cloud && VOICE.status().cloud.offer === 'yes'), 'cloud engine offers a yes box');
  ok(await p.isVisible('.vx-panel'), 'settings open to show why');
  await p.evaluate(() => { window.__sr.avail = 'available'; return VOICE.pickEngine(); });
  ok(await p.evaluate(() => VOICE.engine()) === 'device', 'on-computer recognizer chosen once available');
  ok(await p.evaluate(() => [...document.querySelectorAll('.vx-eng')].every(li => !li.querySelector('button') || li.dataset.id !== 'device')), 'the engine in use offers no "Use this"');
  await p.evaluate(() => VOICE.hold()); await settle(p, 80);
  ok(await p.evaluate(() => window.__sr.local[0] === true), 'it runs with processLocally on');
  ok(await state(p) === 'listening', 'listening while held');
  await p.evaluate(() => window.__sr.live.say('Can you look at the payer chart')); await settle(p, 40);
  ok((await p.textContent('.vx-cap')).includes('payer chart'), 'words appear in the caption as they are heard');
  await p.evaluate(() => VOICE.release()); await settle(p, 1400);
  let L = await log(p);
  ok(L[0] && L[0].from === 'you' && L[0].text === 'Can you look at the payer chart' && L[0].to === 'all', 'let go: sent to who is picked');
  ok(L[1] && /stand-in/.test(L[1].text) && /Can you look at the payer chart/.test(L[1].text), 'stand-in repeats what it heard and says it is a stand-in');
  ok(!/\b(I've|I have) (done|sent|scheduled|fixed)\b/i.test(L[1].text), 'stand-in claims no work');
  let spoken = await p.evaluate(() => window.__spoken);
  ok(spoken.length === 1 && /^Local /.test(spoken[0].voice), 'reply spoken with an on-computer voice only');
  const cast = await p.evaluate(async () => { const out = []; for (const id of VOICE.ring) { await VOICE.answer('hi', id); out.push(window.__spoken[window.__spoken.length - 1].voice); } return out; });
  ok(cast.every(v => v !== 'Cloud Nice'), 'no home is ever given an online voice without the yes');

  console.log('mic problems show at once');
  await p.evaluate(() => { window.__noMic = true; VOICE.hold(); }); await settle(p, 150);
  ok(await state(p) === 'blocked' && /No microphone/.test(await p.textContent('.vx-state')), 'no microphone: blocked before listening, says so');
  ok(await p.evaluate(() => window.__sr.started) === 1, 'and the recognizer was never started');
  await p.evaluate(() => { window.__noMic = false; VOICE.hold(); }); await settle(p, 120);
  ok(await state(p) === 'listening', 'mic back: listening');
  await p.evaluate(() => window.__sr.live.onerror({error: 'audio-capture'})); await settle(p, 60);
  ok(await state(p) === 'blocked' && /isn't giving any sound/.test(await p.textContent('.vx-state')), 'audio-capture while held: blocked at once with the row\'s reason');
  await p.evaluate(() => VOICE.release()); await settle(p, 100);
  await p.close();

  p = await open();
  await p.evaluate(() => localStorage.setItem('derpy-voice-yes-cloud', 'yes'));
  await p.reload(); await p.waitForFunction(() => window.VOICE);
  await p.evaluate(() => VOICE.pickEngine());
  ok(await p.evaluate(() => VOICE.engine()) === 'cloud', 'cloud recognizer used after the yes');
  await p.evaluate(() => VOICE.hold()); await settle(p, 80);
  ok(await p.evaluate(() => window.__sr.local[0] === false), 'and it is not told to stay local (honest label)');
  await p.evaluate(() => { VOICE.cancel(); localStorage.clear(); });
  await p.close();

  console.log('phrases, targets and the stand-in');
  p = await open('?practice=1');
  const say = async t => { await p.evaluate(t => VOICE.say(t), t); await settle(p, 1300); };
  await say('talk to Rivet can you break the filter panel');
  L = await log(p);
  ok(await p.evaluate(() => VOICE.to()) === 'workshop', '"talk to Rivet" picks Workshop');
  ok(L[0] && L[0].text === 'can you break the filter panel' && L[0].to === 'workshop', 'and sends the rest to Rivet');
  ok(L[1] && L[1].from === 'workshop' && /Rivet here/.test(L[1].text), 'Rivet (stand-in) answers');
  await say('talk to ribbit is the panel ready');
  ok(await p.evaluate(() => VOICE.to()) === 'workshop' && (await log(p)).slice(-2)[0].text === 'is the panel ready', 'a sound-alike ("ribbit") still reaches Rivet');
  await p.evaluate(() => VOICE.log.splice(2));
  await say('hey kite');
  ok(await p.evaluate(() => VOICE.to()) === 'kite', '"hey kite" alone switches to Kite and sends nothing');
  ok((await log(p)).length === 2, 'nothing sent for a bare switch');
  await say('never mind');
  ok(await state(p) === 'dropped' && (await log(p)).length === 2, '"never mind" drops and sends nothing');
  await say('say that again');
  ok((await log(p)).length === 2 && /Rivet here/.test(await p.textContent('.vx-cap')), '"say that again" re-reads the last reply');
  await say('k');
  ok(await state(p) === 'missed' && (await log(p)).length === 2, 'too short: missed, nothing sent');
  await p.evaluate(() => addEventListener('derpy-voice-say', e => { e.preventDefault(); setTimeout(() => VOICE.answer('Host answer for ' + e.detail.to, e.detail.to), 50); }));
  await say('what colour for the payers');
  L = await log(p);
  ok(L.length === 4 && L[3] && L[3].text === 'Host answer for kite', 'a host that takes the message answers instead of the stand-in');

  console.log('contrast and voices');
  for (const look of ['nova', 'walkie']) {
    await p.evaluate(l => VOICE.setLook(l), look);
    for (const id of await p.evaluate(() => VOICE.ring)) {
      const r = await p.evaluate(id => { VOICE.target(id); const b = document.querySelector('.vx-type button'), s = document.querySelector('.vx-seg') || b;
        const rgb = c => (c.match(/[\d.]+/g) || []).slice(0, 3).map(Number), lum = c => { const L = rgb(c).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * L[0] + .7152 * L[1] + .0722 * L[2]; };
        const probe = document.createElement('i'); probe.style.color = 'var(--vx-now)'; document.querySelector('#vx').append(probe); const bg = getComputedStyle(probe).color; probe.style.color = 'var(--vx-now-ink)'; const fg = getComputedStyle(probe).color; probe.remove();
        const a = lum(bg), c = lum(fg); return (Math.max(a, c) + .05) / (Math.min(a, c) + .05); }, id);
      if (r < 4.5) ok(false, look + ': text on ' + id + ' colour reads at ' + r.toFixed(2) + ':1');
    }
    ok(true, look + ': text on every home colour reads at 4.5:1 or better');
  }
  const voicesUsed = await p.evaluate(async () => { const out = []; for (const id of ['hearth', 'mend', 'workshop']) { VOICE.target(id); await VOICE.answer('hi', id); out.push(window.__spoken[window.__spoken.length - 1].voice); } return out; });
  ok(new Set(voicesUsed).size === 3, 'three local voices go to three different homes before any repeat');

  console.log('practice engine, hold and release');
  await p.evaluate(() => VOICE.target('all'));
  await p.evaluate(() => VOICE.hold()); await settle(p, 1100);
  ok(await state(p) === 'listening' && (await p.locator('.vx-cap .vx-new').count()) > 0, 'new words animate in while listening');
  await p.close();

  console.log('controller');
  p = await open('?practice=1');
  await p.evaluate(() => { window.__padOn = true; dispatchEvent(new Event('gamepadconnected')); });
  await settle(p, 100);
  ok(await p.evaluate(() => document.querySelector('#vx').classList.contains('vx-pad')), 'pad seen; hints switch to pad buttons');
  ok((await p.textContent('.vx-hints')).includes('LB'), 'hints name LB');
  await p.evaluate(() => { __pad.buttons[6] = {pressed: true, value: 1}; }); await settle(p, 80);
  ok(await p.isVisible('.vx-wheel'), 'LT opens the wheel');
  const target = await p.evaluate(() => { const i = VOICE.ring.indexOf('lantern'), R = VOICE.rows.looks.find(l => l.look === VOICE.look()); const a = +R.arc_from, b = +R.arc_to, n = VOICE.ring.length; const ang = (a + (b - a) * (Math.abs(b - a) >= 360 ? i / n : (i + .5) / n)) * Math.PI / 180; __pad.axes = [0, 0, Math.cos(ang), Math.sin(ang)]; return 'lantern'; });
  await settle(p, 80);
  await p.evaluate(() => { __pad.buttons[6] = {pressed: false, value: 0}; __pad.axes = [0, 0, 0, 0]; }); await settle(p, 80);
  ok(await p.evaluate(() => VOICE.to()) === target, 'right stick + release picks the wedge it points at');
  ok(!(await p.isVisible('.vx-wheel')), 'wheel closes on release');
  await p.evaluate(() => { __pad.buttons[4] = {pressed: true, value: 1}; }); await settle(p, 400);
  ok(await state(p) === 'listening', 'LB held: listening');
  await p.evaluate(() => { __pad.buttons[6] = {pressed: true, value: 1}; }); await settle(p, 80);
  ok(await state(p) === 'dropped', 'LT while talking drops it');
  await p.evaluate(() => { __pad.buttons[6] = {pressed: false, value: 0}; __pad.buttons[4] = {pressed: false, value: 0}; }); await settle(p, 80);
  ok(!(await p.isVisible('.vx-wheel')), 'and the cancelling LT does not open the wheel');
  await p.evaluate(() => { __pad.buttons[4] = {pressed: true, value: 1}; }); await settle(p, 1200);
  await p.evaluate(() => { __pad.buttons[4] = {pressed: false, value: 0}; }); await settle(p, 1500);
  ok((await log(p)).some(e => e.from === 'you'), 'LB released: sent');
  await p.evaluate(() => { window.VOICE_TEST_ENGINE = {id: 'fixed', ready: () => Promise.resolve({ok: true}), start: () => Promise.resolve(), stop: () => Promise.resolve('host pad check'), abort(){}}; return VOICE.pickEngine(); });
  await p.evaluate(() => VOICE.padButton('LB', false)); const n0 = (await log(p)).length;
  await p.evaluate(() => { __pad.buttons[4] = {pressed: true, value: 1}; }); await settle(p, 200);
  ok(await state(p) !== 'listening', 'with a host pad loop, the kit stops reading buttons itself');
  await p.evaluate(() => VOICE.padButton('LB', true)); await settle(p, 300);
  ok(await state(p) === 'listening', 'and the host drives it through padButton');
  await p.evaluate(() => VOICE.padButton('LB', false)); await settle(p, 1500);
  ok((await log(p)).length > n0, 'host release sends');
  await p.close();

  console.log('keys, typing, looks, motion');
  p = await open('?practice=1');
  await p.keyboard.down('Alt'); await p.keyboard.down('KeyV'); await settle(p, 900);
  ok(await state(p) === 'listening', 'Alt+V held: listening');
  await p.keyboard.up('KeyV'); await p.keyboard.up('Alt'); await settle(p, 1500);
  ok((await log(p)).length >= 1, 'Alt+V let go: sent');
  await p.keyboard.down('Alt'); await p.keyboard.down('KeyW'); await settle(p, 60);
  ok(await p.isVisible('.vx-wheel'), 'Alt+W opens the wheel');
  await p.keyboard.press('ArrowRight'); await p.keyboard.up('KeyW'); await p.keyboard.up('Alt'); await settle(p, 60);
  ok(!(await p.isVisible('.vx-wheel')), 'and closes on release');
  await p.fill('.vx-type input', 'typed hello'); await p.press('.vx-type input', 'Enter'); await settle(p, 1300);
  ok((await log(p)).some(e => e.text === 'typed hello'), 'typing works the same way');
  for (const look of ['walkie', 'nova']) {
    await p.evaluate(l => VOICE.setLook(l), look); await settle(p, 300);
    ok(await p.evaluate(l => document.querySelector('#vx').classList.contains('vx-' + l), look), look + ' look applied');
    ok(await p.isVisible('.vx-mic'), look + ': talk button visible');
    const box = await p.locator('.vx-mic').boundingBox();
    ok(box && box.x + box.width <= 1280 && box.y + box.height <= 760, look + ': talk button inside the window');
  }
  ok(p.errors.length === 0, 'no page errors' + (p.errors.length ? ': ' + p.errors.join('; ') : ''));
  await p.close();
  p = await open('?practice=1', {reduced: true});
  await p.evaluate(() => VOICE.hold()); await settle(p, 700);
  const anim = await p.evaluate(() => getComputedStyle(document.querySelector('.vx-r0')).animationName);
  ok(anim === 'none', 'reduced motion: rings stay still');
  await p.close();

  await c47(open, settle, state, log);
  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);

  // Challenge C47 (Antigravity, 12-21): each privacy or UX hole it found, held shut.
  async function c47(open, settle, state, log){
    console.log('C47: nothing speaks without a voice you allowed');
    const cloudOnly = `window.__V = [{name: 'Cloud Nice', lang: 'en-US', localService: false}];`;
    let p = await open('', {pre: cloudOnly});
    await p.evaluate(() => VOICE.answer('only online voices here', 'workshop')); await settle(p, 200);
    ok(await p.evaluate(() => window.__spoken.length) === 0, 'P1a only online voices, no yes: nothing spoken (no default voice)');
    ok((await p.textContent('.vx-cap')).includes('only online voices here'), 'P1b the caption carries the reply instead');
    await p.evaluate(() => VOICE.openPanel(true));
    await p.check('input[aria-label="Use Online voices"]');
    await p.evaluate(() => VOICE.answer('now with the yes', 'kite')); await settle(p, 200);
    ok(await p.evaluate(() => window.__spoken.length === 1 && window.__spoken[0].voice === 'Cloud Nice'), 'P1c after the yes, the online voice speaks');
    await p.uncheck('input[aria-label="Use Online voices"]');
    await p.evaluate(() => VOICE.answer('and after taking it back', 'kite')); await settle(p, 200);
    ok(await p.evaluate(() => window.__spoken.length) === 1, 'P1d taking the yes back stops the online voice at once');
    ok(await p.evaluate(() => localStorage.getItem('derpy-voice-yes-cloud-voices')) === 'no', 'P1e and the no is remembered');
    await p.close();
    p = await open('', {pre: `window.__V = [];`});
    await p.evaluate(() => VOICE.answer('no voices at all', 'all')); await settle(p, 200);
    ok(await p.evaluate(() => window.__spoken.length) === 0, 'P1f no voices: captions only');
    await p.close();
    p = await open('', {pre: `window.__V = [{name: 'Upper Local', lang: 'EN-us', localService: true}];`});
    await p.evaluate(() => VOICE.answer('case of the tag', 'all')); await settle(p, 200);
    ok(await p.evaluate(() => window.__spoken[0] && window.__spoken[0].voice === 'Upper Local'), 'P1g a local voice tagged EN-us still matches en-US');
    await p.close();

    console.log('C47: the cloud yes can be taken back');
    p = await open();
    await p.evaluate(() => { localStorage.setItem('derpy-voice-yes-cloud', 'yes'); localStorage.setItem('derpy-voice-in', 'cloud'); });
    await p.reload(); await p.waitForFunction(() => window.VOICE);
    await p.evaluate(() => VOICE.pickEngine());
    ok(await p.evaluate(() => VOICE.engine()) === 'cloud', 'cloud in use after the yes');
    await p.evaluate(() => VOICE.openPanel(true)); await settle(p, 100);
    const box = p.locator('.vx-eng[data-id="cloud"] input[type=checkbox]');
    ok(await box.count() === 1 && await box.isChecked(), 'P2a the yes box is still shown, ticked, while cloud is in use');
    await p.evaluate(() => VOICE.hold()); await settle(p, 100);
    ok(await state(p) === 'listening', 'listening on the cloud recognizer');
    await box.uncheck(); await settle(p, 150);
    ok(await state(p) === 'dropped' && await p.evaluate(() => window.__sr.aborted) === 1, 'P2b unticking mid-sentence stops the cloud recognizer now');
    ok(await p.evaluate(() => VOICE.engine()) !== 'cloud', 'P2c and cloud is no longer the engine');
    ok(await p.evaluate(() => localStorage.getItem('derpy-voice-yes-cloud') === 'no' && !localStorage.getItem('derpy-voice-in')), 'P2d the no is remembered and the cloud preference cleared');
    await p.evaluate(() => VOICE.hold()); await settle(p, 100);
    ok(await p.evaluate(() => window.__sr.started) === 1, 'P2e the next press does not reach the cloud');
    await p.evaluate(() => VOICE.cancel());
    await box.check(); await p.evaluate(() => VOICE.pickEngine());
    const before = await p.evaluate(() => window.__sr.started);
    await p.evaluate(() => { document.querySelector('.vx-eng[data-id="cloud"] input[type=checkbox]').click(); VOICE.hold(); });   // same tick: the engine is not re-picked yet
    await settle(p, 150);
    ok(await p.evaluate(() => window.__sr.started) === before, 'P7b a press in the same instant as the no still never reaches the cloud');
    await p.close();

    console.log('C47: on-computer means on the computer');
    p = await open();
    await p.evaluate(() => { window.__sr.sticky = false; window.__sr.avail = 'available'; return VOICE.pickEngine(); });
    await p.evaluate(() => VOICE.hold()); await settle(p, 150);
    ok(await p.evaluate(() => window.__sr.started) === 0 && await state(p) === 'blocked', 'P7 a browser that drops processLocally is refused, not used');
    await p.close();

    console.log('C47: the engine a sentence started on finishes it');
    p = await open();
    await p.evaluate(() => { window.__sr.avail = 'available'; return VOICE.pickEngine(); });
    await p.evaluate(() => VOICE.hold()); await settle(p, 100);
    await p.evaluate(() => window.__sr.live.say('hello from the device'));
    await p.evaluate(() => { window.__sr.avail = 'unavailable'; VOICE.setLang('fr-FR'); return VOICE.pickEngine(); });
    await p.evaluate(() => VOICE.release()); await settle(p, 200);
    ok((await log(p)).some(e => e.text === 'hello from the device'), 'P4 a re-check or language change mid-sentence still sends it');
    ok(p.errors.length === 0, 'P4 no page errors' + (p.errors.length ? ': ' + p.errors.join('; ') : ''));
    await p.close();

    console.log('C47: releases always end listening');
    p = await open('?practice=1');
    await p.keyboard.down('Alt'); await p.keyboard.down('KeyV'); await settle(p, 300);
    await p.keyboard.up('Alt'); await settle(p, 100);
    ok(await state(p) !== 'listening', 'P5a Alt let go first ends key talk');
    await p.keyboard.up('KeyV'); await settle(p, 1500);
    await p.keyboard.down('Alt'); await p.keyboard.down('KeyV'); await settle(p, 300);
    await p.evaluate(() => dispatchEvent(new Event('blur'))); await settle(p, 60);
    ok(await state(p) === 'dropped', 'P5b the window losing focus drops it');
    await p.keyboard.up('KeyV'); await p.keyboard.up('Alt'); await settle(p, 100);
    await p.keyboard.down('Alt'); await p.keyboard.down('KeyV'); await settle(p, 300);
    await p.evaluate(() => { Object.defineProperty(document, 'hidden', {value: true, configurable: true}); document.dispatchEvent(new Event('visibilitychange')); }); await settle(p, 60);
    ok(await state(p) === 'dropped', 'P5f switching away from the tab drops it');
    await p.evaluate(() => { Object.defineProperty(document, 'hidden', {value: false, configurable: true}); });
    await p.keyboard.up('KeyV'); await p.keyboard.up('Alt'); await settle(p, 100);
    const mic = await p.locator('.vx-mic').boundingBox();
    await p.mouse.move(mic.x + mic.width / 2, mic.y + mic.height / 2);
    await p.mouse.down({button: 'right'}); await settle(p, 100);
    ok(await state(p) !== 'listening', 'P5c a right click does not open the mic');
    await p.mouse.up({button: 'right'});
    await p.mouse.down(); await settle(p, 400);
    ok(await state(p) === 'listening', 'held with the pointer: listening');
    await p.keyboard.down('Alt'); await p.keyboard.down('KeyV'); await p.keyboard.up('KeyV'); await p.keyboard.up('Alt'); await settle(p, 60);
    ok(await state(p) === 'listening', 'P5d a key let go does not end a pointer hold');
    await p.evaluate(() => document.querySelector('.vx-mic').dispatchEvent(new PointerEvent('pointercancel', {bubbles: true}))); await settle(p, 60);
    ok(await state(p) === 'dropped', 'P5e a cancelled pointer drops it');
    await p.mouse.up(); await settle(p, 60);
    ok(await state(p) === 'dropped', 'and the late pointerup sends nothing');
    await p.close();

    console.log('C47: Whisper loads only when needed, can retry, and lets go of the mic');
    const FAKE_TJS = 'export async function pipeline(){ return async () => ({text: "whisper words"}); }';
    let hits = 0, failFirst = true;
    const route = {url: '**/@huggingface/transformers@3*', handler: r => { hits++; if (failFirst) { failFirst = false; return r.fulfill({status: 500, body: 'no'}); } return r.fulfill({status: 200, contentType: 'text/javascript', headers: {'access-control-allow-origin': '*'}, body: FAKE_TJS}); }};
    const gum = `window.__gum = {stopped: 0}; window.MediaRecorder = class { constructor(){} start(){} stop(){ setTimeout(() => this.onstop && this.onstop(), 5); } };`;
    p = await open('', {route, pre: gum});
    await p.evaluate(() => { navigator.mediaDevices.getUserMedia = () => new Promise(res => { window.__gumRes = () => res({getTracks: () => [{stop(){ window.__gum.stopped++; }}]}); }); });
    await p.evaluate(() => { localStorage.setItem('derpy-voice-have-tab', 'yes'); window.__sr.avail = 'available'; return VOICE.pickEngine(); }); await settle(p, 200);
    ok(hits === 0 && await p.evaluate(() => VOICE.status().tab.offer === 'install'), 'P6a with the on-computer engine ready, Whisper is not fetched; a Load offer instead');
    await p.evaluate(() => VOICE.openPanel(true)); await settle(p, 100);
    await p.click('.vx-eng[data-id="tab"] button'); await settle(p, 300);
    ok(hits === 1 && /Failed/.test(await p.textContent('.vx-eng[data-id="tab"]')), 'P6b a failed load says so');
    await p.evaluate(() => VOICE.openPanel(false)); await p.evaluate(() => VOICE.openPanel(true)); await settle(p, 100);
    await p.click('.vx-eng[data-id="tab"] button'); await settle(p, 500);
    ok(hits === 2 && await p.evaluate(() => VOICE.status().tab.ok), 'P6c and loading again works (the failure is not kept)');
    await p.evaluate(() => { localStorage.setItem('derpy-voice-in', 'tab'); return VOICE.pickEngine(); });
    ok(await p.evaluate(() => VOICE.engine()) === 'tab', 'Whisper picked');
    await p.evaluate(() => { VOICE.hold(); }); await settle(p, 100);   // not awaited: the mic question is still open
    await p.evaluate(() => VOICE.cancel()); await settle(p, 50);
    await p.evaluate(() => window.__gumRes()); await settle(p, 100);
    ok(await p.evaluate(() => window.__gum.stopped) === 1 && await state(p) === 'dropped', 'P3 the mic granted after letting go is closed at once');
    await p.evaluate(() => { window.MediaRecorder = class { constructor(){ throw new Error('no recorder'); } }; navigator.mediaDevices.getUserMedia = () => Promise.resolve({getTracks: () => [{stop(){ window.__gum.stopped++; }}]}); });
    await p.evaluate(() => VOICE.hold()); await settle(p, 100);
    ok(await state(p) === 'blocked' && await p.evaluate(() => window.__gum.stopped) === 2, 'R1 a recorder that fails to start closes the mic it was given');
    ok(p.errors.length === 0, 'no page errors' + (p.errors.length ? ': ' + p.errors.join('; ') : ''));
    await p.close();

    console.log('PR 844 review (Codex): more let-go and consent gaps');
    p = await open();
    await p.evaluate(() => { window.__sr.avail = 'available'; return VOICE.pickEngine(); });
    await p.evaluate(() => { VOICE.hold(); VOICE.release(); VOICE.hold(); }); await settle(p, 150);
    ok(await p.evaluate(() => window.__sr.started) === 1 && await state(p) === 'listening', 'R2 let go and press again quickly: one recognizer, not two');
    await p.evaluate(() => VOICE.release()); await settle(p, 100);
    await p.close();
    p = await open('', {pre: `window.__V = [{name: 'Same Name', lang: 'en-US', localService: false}];`});
    await p.evaluate(() => VOICE.openPanel(true));
    await p.check('input[aria-label="Use Online voices"]');
    await p.evaluate(() => VOICE.answer('online first', 'kite')); await settle(p, 200);
    await p.uncheck('input[aria-label="Use Online voices"]');
    await p.evaluate(() => { window.__V[0] = {name: 'Same Name', lang: 'en-US', localService: true}; });
    await p.evaluate(() => VOICE.answer('now local', 'kite')); await settle(p, 200);
    ok(await p.evaluate(() => window.__spoken.length === 2 && window.__spoken[0].local === false && window.__spoken[1].local === true), 'R3 after the no, a local voice with the same name is used, not the cached online one');
    await p.close();
    p = await open('?practice=1');
    await p.evaluate(() => { window.__padOn = true; dispatchEvent(new Event('gamepadconnected')); }); await settle(p, 100);
    await p.evaluate(() => { __pad.buttons[4] = {pressed: true, value: 1}; }); await settle(p, 400);
    ok(await state(p) === 'listening', 'LB held: listening');
    await p.evaluate(() => { window.__padOn = false; dispatchEvent(new Event('gamepaddisconnected')); }); await settle(p, 100);
    ok(await state(p) === 'dropped', 'R4 the controller unplugged while LB is held drops it');
    await p.evaluate(() => { __pad.buttons[4] = {pressed: false, value: 0}; window.__padOn = true; dispatchEvent(new Event('gamepadconnected')); }); await settle(p, 100);
    await p.evaluate(() => { __pad.buttons[4] = {pressed: true, value: 1}; }); await settle(p, 400);
    ok(await state(p) === 'listening', 'R4 plugged back in, LB works again');
    await p.close();

    console.log('C47: smaller UX holes');
    p = await open('?practice=1');
    ok(await p.evaluate(() => VOICE.parse('everyone knows the chart is wrong').action) === 'say', 'U1 "everyone knows..." is a message, not a switch');
    ok(await p.evaluate(() => VOICE.parse('everyone').action) === 'target', 'U1 "everyone" alone still switches');
    ok(await p.evaluate(() => { const c = VOICE.parse('talk to everyone about the chart'); return c.action === 'target' && c.arg === 'all' && c.rest === 'about the chart'; }), 'U1 "talk to everyone ..." still switches and sends');
    await p.evaluate(() => VOICE.openPanel(true));
    await p.click('button[aria-label="Close voice settings"]');
    ok(!(await p.isVisible('.vx-panel')), 'U2 the panel has a close button');
    await p.evaluate(() => VOICE.openPanel(true)); await p.keyboard.press('Escape');
    ok(!(await p.isVisible('.vx-panel')), 'U2 Escape closes the panel');
    await p.evaluate(() => VOICE.setMode('toggle'));
    ok((await p.textContent('.vx-state')) === 'Tap to talk', 'U4 tap mode says "Tap to talk"');
    await p.evaluate(() => VOICE.setMode('hold'));
    ok((await p.textContent('.vx-state')) === 'Hold to talk', 'U4 hold mode says "Hold to talk"');
    await p.close();
    p = await open('', {pre: `window.VOICE_TEST_ENGINE = {id: 'refuser', start: () => Promise.reject(new Error('Refused here')), stop: async () => '', abort(){}};`});
    await p.click('.vx-mic'); await settle(p, 150);
    ok(await state(p) === 'blocked' && await p.getAttribute('.vx-mic', 'aria-pressed') === 'false', 'U3 a refused start leaves the button up');
    await p.click('.vx-mic'); await settle(p, 150);
    ok(await state(p) === 'blocked' && /Refused here/.test(await p.textContent('.vx-state')), 'U3 the next tap tries again instead of being swallowed');
    await p.close();
  }
})().catch(e => { console.log('FAIL the run stopped: ' + (e && e.message)); process.exit(2); });
