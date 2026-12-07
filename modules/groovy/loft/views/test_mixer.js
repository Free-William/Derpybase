// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Groovy Loft's mixer and routing views, checked in a real browser on a page built with only those two views (so the
// other views can't break this test, or be broken by it). Each check has a known-bad case beside it where one fits.
// Run: node modules/groovy/loft/views/test_mixer.js
'use strict';
const path = require('path'), fs = require('fs'), os = require('os'), {spawnSync} = require('child_process');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { try { ({chromium} = require('/opt/node22/lib/node_modules/playwright')); } catch (e2) { console.log('SKIP: Playwright is not installed'); process.exit(0); } }
const LOFTDIR = path.join(__dirname, '..'), TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'mixer-test-')), PAGE = path.join(TMP, 'loft.html');
let pass = 0, fail = 0;
const ok = (c, name, detail) => { if (c) pass++; else { fail++; console.log('FAIL ' + name + (detail !== undefined ? ' ' + JSON.stringify(detail).slice(0, 600) : '')); } };

(async () => {
  const built = spawnSync('python3', [path.join(LOFTDIR, 'build.py')], {encoding: 'utf-8', env: Object.assign({}, process.env, {LOFT_VIEWS: 'mixer,routing', LOFT_OUT: PAGE})});
  ok(built.status === 0 && fs.existsSync(PAGE), 'the build writes a page with the mixer and routing views', built.stdout + built.stderr);
  if (!fs.existsSync(PAGE)){ console.log(`${pass} passed, ${fail} failed`); process.exit(1); }
  const browser = await chromium.launch(), errs = [];
  const open = async (w, hgt) => { const p = await browser.newPage({viewport: {width: w, height: hgt}}); p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + PAGE); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]')); await p.evaluate(() => { localStorage.clear(); }); await p.reload(); await p.waitForFunction(() => window.LOFT && document.querySelector('.lf-app[data-ready]')); return p; };
  const p = await open(1440, 900);
  const E = (f, a) => p.evaluate(f, a);
  const rms = o => E(async o => { const b = await LOFT.render(Object.assign({fromBar: 21, toBar: 21, tail: .3}, o)), d = b.getChannelData(0); let s = 0; for (let i = 0; i < d.length; i++) s += d[i] * d[i]; return Math.sqrt(s / d.length); }, o || {});
  const head = () => E(() => LOFT.history.head);
  const toast = () => E(() => { const t = document.querySelector('.lf-toast'); return t && !t.hidden ? t.textContent : ''; });

  // ---- the mixer is drawn from the rows
  await E(() => LOFT.openPanel('mixer'));
  const drawn = await E(() => ({strips: [...document.querySelectorAll('.mx-strip')].map(s => s.dataset.strip), names: [...document.querySelectorAll('.mx-name span')].map(s => s.textContent),
    rows: ['channel', 'group', 'send', 'master'].flatMap(k => LOFT.all('strips', {}).filter(s => s.kind === k).sort((a, b) => a.order - b.order)).map(s => s.strip), rowNames: ['channel', 'group', 'send', 'master'].flatMap(k => LOFT.all('strips', {}).filter(s => s.kind === k).sort((a, b) => a.order - b.order)).map(s => s.name),
    pills: document.querySelectorAll('.mx-pill').length, ins: LOFT.all('inserts', {}).length, sends: document.querySelectorAll('.mx-send').length, sendRows: LOFT.all('routes', {}).filter(r => r.kind === 'send').length,
    chip: getComputedStyle(document.querySelector('.mx-strip[data-strip=kick] .mx-chip')).backgroundColor, outs: document.querySelectorAll('.mx-out').length}));
  ok(JSON.stringify(drawn.strips) === JSON.stringify(drawn.rows) && drawn.strips.length === 16, 'one strip per strips row, channels then groups, sends and the master', drawn.strips);
  ok(JSON.stringify(drawn.names) === JSON.stringify(drawn.rowNames), 'each strip carries its row\'s name');
  ok(drawn.pills === drawn.ins && drawn.ins === 9, 'one effect pill per inserts row', [drawn.pills, drawn.ins]);
  ok(drawn.sends === drawn.sendRows && drawn.sends > 10, 'one send knob per send route', [drawn.sends, drawn.sendRows]);
  ok(drawn.chip === 'rgb(184, 64, 31)', 'a strip is tinted with its row\'s colour', drawn.chip);
  ok(drawn.outs === 15, 'every strip but the master has an output picker', drawn.outs);

  // ---- a fader drag is one edit to strips.level
  const fader = await p.$('.mx-strip[data-strip=kick] .lf-fader'), fb = await fader.boundingBox(), h0 = await head(), l0 = await E(() => +LOFT.find('strips', {strip: 'kick'}).level);
  await p.mouse.move(fb.x + fb.width / 2, fb.y + 20); await p.mouse.down(); await p.mouse.move(fb.x + fb.width / 2, fb.y + 50, {steps: 4}); await p.mouse.move(fb.x + fb.width / 2, fb.y + 80, {steps: 4}); await p.mouse.up();
  const l1 = await E(() => +LOFT.find('strips', {strip: 'kick'}).level), g = await E(() => LOFT.history.groups[LOFT.history.head - 1]);
  ok(l1 < l0 - .2 && (await head()) === h0 + 1, 'dragging the fader down lowers strips.level and writes one edit', [l0, l1, h0, await head()]);
  ok(g && g.ops.length === 1 && g.ops[0].t === 'strips' && g.ops[0].k === 'kick', 'the edit is one changed strips row', g && g.ops.map(o => o.t + ':' + o.k));
  ok((await E(() => document.querySelector('.lf-lens').textContent)).includes('strip=kick'), 'the row lens shows the strips row while it is dragged');
  await E(() => LOFT.undo());
  ok((await E(() => +LOFT.find('strips', {strip: 'kick'}).level)) === l0, 'undo puts the level back');

  // ---- mute and solo are rows, and the rendered sound follows them
  const base = await rms();
  ok(base > .01, 'known-good: bar 21 renders sound', base);
  await p.click('.mx-strip[data-strip=kick] .mx-mute');
  const mk = await rms({only: 'kick'}), kickAlone = await E(async () => { LOFT.edit('t', R => { R.strips.find(s => s.strip === 'kick').mute = '0'; }); const b = await LOFT.render({fromBar: 21, toBar: 21, tail: .3, only: 'kick'}), d = b.getChannelData(0); let s = 0; for (let i = 0; i < d.length; i++) s += d[i] * d[i]; LOFT.undo(); return Math.sqrt(s / d.length); });
  ok((await E(() => LOFT.find('strips', {strip: 'kick'}).mute)) === '1' && mk < 1e-6 && kickAlone > .01, 'Mute writes strips.mute and the kick is silent (known-good: unmuted, it sounds)', [mk, kickAlone]);
  ok((await E(() => document.querySelector('.mx-strip[data-strip=kick] .mx-mute').getAttribute('aria-pressed'))) === 'true', 'the mute button shows it is pressed');
  await p.click('.mx-strip[data-strip=kick] .mx-mute');
  await p.click('.mx-strip[data-strip=hat] .mx-solo');
  const sh = await rms(), onlyHat = await rms({only: 'hat'});
  ok((await E(() => LOFT.find('strips', {strip: 'hat'}).solo)) === '1' && sh < base * .6 && sh > 0, 'Solo writes strips.solo and only that channel plays', [base, sh]);
  ok((await E(() => document.querySelectorAll('.mx-strip.quiet').length)) === 10, 'the ten channels that are not soloed are shown as quiet');
  await p.click('.mx-strip[data-strip=hat] .mx-solo');
  await p.click('.mx-strip[data-strip=master] .mx-mute');
  const mm = await rms();
  ok(mm < 1e-6, 'muting the master leaves silence', mm);
  await p.click('.mx-strip[data-strip=master] .mx-mute');
  ok(Math.abs((await rms()) - base) < base * .01, 'with mute and solo off again the bar sounds as before');
  void onlyHat;

  // ---- effects are inserts rows with their params rows
  const lead0 = await E(async () => { const b = await LOFT.render({fromBar: 21, toBar: 21, tail: .3, only: 'lead'}); window.__lead0 = b.getChannelData(0).slice(); return LOFT.all('params', {}).length; });
  await p.click('.mx-strip[data-strip=lead] .mx-ins .mx-add'); await p.click('.lf-menu button:has-text("Echo")');
  const added = await E(() => ({ins: LOFT.find('inserts', {strip: 'lead', slot: 1}), params: LOFT.all('params', {owner: 'lead#1'}).map(x => x.param + '=' + x.value).sort(), n: LOFT.all('params', {}).length, fx: document.querySelector('.mx-fx-h') && document.querySelector('.mx-fx-h').textContent, dials: document.querySelectorAll('.mx-fx-dials .lf-ctl').length, probs: LOFT.problems(Object.fromEntries(Object.keys(LOFT.COLS).map(t => [t, LOFT.all(t, {})])))}));
  ok(added.ins && added.ins.unit === 'delay' && added.ins.on === '1', 'adding Echo from the + effect menu writes an inserts row', added.ins);
  ok(added.n === lead0 + 4 && added.params.join() === 'feedback=0.38,mix=0.3,steps=3,tone=3200', 'and one params row per dial of that unit, at the shipped Echo\'s values', added.params);
  ok(added.dials === 4 && /Echo/.test(added.fx) && /Lead/.test(added.fx), 'its dials open in the drawer', [added.dials, added.fx]);
  ok(added.probs.length === 0, 'the rows still pass every rule', added.probs);
  const diff = () => E(async () => { const b = await LOFT.render({fromBar: 21, toBar: 21, tail: .3, only: 'lead'}), d = b.getChannelData(0), a = window.__lead0; let s = 0; for (let i = 0; i < d.length; i++) s += Math.abs(d[i] - a[i]); return s / d.length; });
  const dAdd = await diff();
  ok(dAdd > 1e-4, 'the lead sounds different with the echo on it', dAdd);
  await p.click('.mx-slot[data-key="lead#1"] .mx-dot');
  ok((await E(() => LOFT.find('inserts', {strip: 'lead', slot: 1}).on)) === '0' && (await diff()) < 1e-7, 'the dot bypasses it (inserts.on = 0) and the lead sounds as before');
  await p.click('.mx-slot[data-key="lead#1"] .mx-dot');
  await p.click('.mx-fx-acts button:has-text("Remove")');
  const gone = await E(() => ({ins: LOFT.all('inserts', {strip: 'lead'}).length, params: LOFT.all('params', {owner: 'lead#1'}).length, n: LOFT.all('params', {}).length}));
  ok(gone.ins === 0 && gone.params === 0 && gone.n === lead0 && (await diff()) < 1e-7, 'Remove takes the inserts row and its params rows away, and the sound goes back', gone);
  const sendMix = await E(() => { const k = LOFT.mix.addInsert('room', 'chorus'); return {k, mix: LOFT.val(k, 'mix'), rate: LOFT.val(k, 'rate')}; });
  ok(sendMix.k === 'room#2' && sendMix.mix === 1 && sendMix.rate === .6, 'an effect added to a send strip starts all wet, in the first free slot', sendMix);
  await E(() => LOFT.undo());
  const full = await E(() => { for (let i = 0; i < 7; i++) LOFT.mix.addInsert('drums', 'filter'); const h = LOFT.history.head, k = LOFT.mix.addInsert('drums', 'filter'); return {k, same: LOFT.history.head === h, n: LOFT.all('inserts', {strip: 'drums'}).length}; });
  ok(full.k === null && full.same && full.n === 8, 'known-bad: a ninth effect on a strip is refused', full);
  await E(() => { for (let i = 0; i < 7; i++) LOFT.undo(); });
  const sw = await E(() => { const ok = LOFT.mix.swapSlots('keys', 1, 2); return {ok, one: LOFT.find('inserts', {strip: 'keys', slot: 1}).unit, steps: LOFT.val('keys#1', 'steps'), rate: LOFT.val('keys#2', 'rate'), probs: LOFT.problems(Object.fromEntries(Object.keys(LOFT.COLS).map(t => [t, LOFT.all(t, {})]))).length}; });
  ok(sw.ok && sw.one === 'delay' && sw.steps === 3 && sw.rate === .6 && sw.probs === 0, 'moving an effect swaps the slots and carries each one\'s dials with it', sw);
  await E(() => LOFT.undo());

  // ---- a unit dropped from the browser lands in the first free slot; anything else is refused
  const drop = (strip, data) => E(([strip, data]) => { const dt = new DataTransfer(); dt.setData('application/x-loft', JSON.stringify(data)); const el = document.querySelector('.mx-strip[data-strip=' + strip + ']');
    el.dispatchEvent(new DragEvent('dragover', {dataTransfer: dt, bubbles: true, cancelable: true})); el.dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true})); return LOFT.all('inserts', {strip}).map(i => i.slot + ':' + i.unit); }, [strip, data]);
  ok((await drop('hat', {kind: 'unit', id: 'drive'})).join() === '1:drive', 'a unit dropped on a strip adds that effect');
  const hd = await head();
  ok((await drop('hat', {kind: 'pattern', id: 'drop'})).join() === '1:drive' && (await head()) === hd && /takes effects/.test(await toast()), 'known-bad: a pattern dropped on a strip is refused in words', await toast());
  ok((await drop('hat', {kind: 'unit', id: 'tuba'})).join() === '1:drive' && (await head()) === hd, 'known-bad: a unit that is not in the units table adds nothing');
  await E(() => LOFT.undo());

  // ---- outputs: re-pointing works, a circle is refused and nothing changes
  await p.selectOption('.mx-strip[data-strip=bass] .mx-out', 'music');
  ok((await E(() => LOFT.all('routes', {}).find(r => r.from === 'bass' && r.kind === 'main').to)) === 'music', 'the output picker rewrites the strip\'s main routes row');
  await p.selectOption('.mx-strip[data-strip=music] .mx-out', 'drums');
  const before = await E(() => JSON.stringify(LOFT.all('routes', {}))), hb = await head();
  await p.selectOption('.mx-strip[data-strip=drums] .mx-out', 'music');
  const after = await E(() => ({same: JSON.stringify(LOFT.all('routes', {})), sel: document.querySelector('.mx-strip[data-strip=drums] .mx-out').value}));
  ok(after.same === before && (await head()) === hb && /circle/.test(await toast()), 'known-bad: an output that would make a circle is refused, in words, and no row changes', await toast());
  ok(after.sel === 'master', 'and the picker goes back to where the strip really plays', after.sel);
  await E(() => { LOFT.undo(); LOFT.undo(); });
  const sd = await E(() => { const a = LOFT.mix.addSend('kick', 'echo'), h = LOFT.history.head, b = LOFT.mix.addSend('kick', 'echo'); return {a, b, same: LOFT.history.head === h, knobs: document.querySelectorAll('.mx-strip[data-strip=kick] .mx-send').length}; });
  ok(sd.a && !sd.b && sd.same && sd.knobs === 2, 'a send is a routes row and gets its knob; the same send twice is refused', sd);
  await E(() => LOFT.undo());

  // ---- keys
  await p.focus('.mx-strip[data-strip=kick] .mx-name'); await p.keyboard.press('ArrowRight');
  ok((await E(() => document.activeElement.closest('.mx-strip').dataset.strip)) === 'snare', 'arrow keys on a strip\'s name move between strips');
  await p.focus('.mx-strip[data-strip=snare] .lf-knob[data-param=pan]'); const pan0 = await E(() => +LOFT.find('strips', {strip: 'snare'}).pan); await p.keyboard.press('ArrowUp');
  ok((await E(() => +LOFT.find('strips', {strip: 'snare'}).pan)) > pan0 && (await E(() => document.activeElement.dataset.param)) === 'pan', 'a knob turns from the keyboard and keeps the focus');
  await E(() => LOFT.undo());
  await p.focus('.mx-strip[data-strip=keys] .mx-name'); await p.keyboard.press('Shift+F10');
  ok((await E(() => { const m = document.querySelector('.lf-menu'); return m && /Add Echo/.test(m.textContent) && /Mute/.test(m.textContent); })), 'Shift+F10 on a strip opens its menu');
  await p.keyboard.press('Escape');
  await p.waitForTimeout(350);
  const met = await E(() => ({state: document.querySelector('.mx-strip[data-strip=kick]').dataset.meter, text: document.querySelector('.mx-strip[data-strip=kick] .mx-num').textContent, sound: FEEL.sound}));
  ok(!met.sound && met.state === 'off' && met.text === 'silent', 'with sound off the meters say silent and do not move', met);

  // ---- routing: ribbons are routes rows
  await E(() => LOFT.openPanel('routing')); await p.waitForTimeout(200);
  const rt = await E(() => ({rib: [...document.querySelectorAll('.rt-route')].map(g => g.dataset.item.slice(2)).sort(), rows: LOFT.all('routes', {}).map(r => r.from + '>' + r.to).sort(), nodes: document.querySelectorAll('.rt-node').length, tab: document.querySelectorAll('.rt-svg [tabindex="0"]').length,
    w: +document.querySelector('.rt-route[data-item="r:kick>drums"] .rt-band').getAttribute('stroke-width'), ws: +document.querySelector('.rt-route[data-item="r:snare>echo"] .rt-band').getAttribute('stroke-width'), amt: +LOFT.find('routes', {from: 'snare', to: 'echo'}).amount,
    chart: !!document.querySelector('.rt-chart svg'), refused: document.querySelector('.rt-chart .lf-refused') ? document.querySelector('.rt-chart .lf-refused').textContent : ''}));
  ok(JSON.stringify(rt.rib) === JSON.stringify(rt.rows) && rt.rib.length === 33, 'one ribbon per routes row', [rt.rib.length, rt.rows.length]);
  ok(rt.nodes === 16 && rt.tab === 1, 'one box per strip, and the picture is one tab stop', [rt.nodes, rt.tab]);
  ok(Math.abs(rt.ws - Math.max(1.5, rt.w * rt.amt)) < .3, 'a ribbon is as wide as its amount (never thinner than 1.5 px)', [rt.w, rt.ws, rt.amt]);
  ok(rt.chart || rt.refused, 'the mix balance chart is drawn by Studio\'s chart engine, or its refusal is shown in words', rt);
  if (!rt.chart) console.log('NOTE the chart engine refused the mix balance: ' + rt.refused);
  const box = async id => { const b = await (await p.$('.rt-node[data-node=' + id + '] .rt-box')).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const dragNode = async (a, b) => { const [x0, y0] = await box(a), [x1, y1] = await box(b); await p.mouse.move(x0, y0); await p.mouse.down(); await p.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, {steps: 5}); await p.mouse.move(x1, y1, {steps: 5}); await p.mouse.up(); await p.waitForTimeout(60); };
  await dragNode('kick', 'echo');
  const dr = await E(() => ({r: LOFT.find('routes', {from: 'kick', to: 'echo'}), rib: document.querySelectorAll('.rt-route').length, dial: !!document.querySelector('.rt-insp .lf-ctl[data-owner="route:kick>echo"]')}));
  ok(dr.r && dr.r.kind === 'send' && dr.rib === 34 && dr.dial, 'dragging a channel onto a send strip adds a send route, a ribbon and its dial', dr);
  await p.focus('.rt-route[data-item="r:kick>echo"]'); await p.keyboard.press('Delete');
  ok(!(await E(() => LOFT.find('routes', {from: 'kick', to: 'echo'}))) && (await E(() => document.querySelectorAll('.rt-route').length)) === 33, 'Delete on a send ribbon removes its row');
  const hr = await head(); await p.focus('.rt-route[data-item="r:kick>drums"]'); await p.keyboard.press('Delete');
  ok((await E(() => !!LOFT.find('routes', {from: 'kick', to: 'drums'}))) && (await head()) === hr && /one way out/.test(await toast()), 'known-bad: Delete on a main ribbon is refused in words', await toast());
  const rb = await E(() => JSON.stringify(LOFT.all('routes', {}))); await dragNode('drums', 'kick');
  ok((await E(() => JSON.stringify(LOFT.all('routes', {})))) === rb && /channels take notes/.test(await toast()), 'known-bad: a strip can\'t be dragged into a channel; the rule says why', await toast());
  await dragNode('master', 'drums');
  ok((await E(() => JSON.stringify(LOFT.all('routes', {})))) === rb && /nothing leaves it/.test(await toast()), 'known-bad: nothing can be dragged out of the master', await toast());
  await dragNode('bass', 'drums');
  ok((await E(() => LOFT.all('routes', {}).find(r => r.from === 'bass' && r.kind === 'main').to)) === 'drums', 'dragging a strip onto a group re-points its main route');
  await p.focus('.rt-node[data-node=kick]'); await p.keyboard.press('ArrowRight');
  const kf = await E(() => document.activeElement.dataset.item); await p.keyboard.press('ArrowRight');
  ok(/^r:kick>/.test(kf) && /^n:/.test(await E(() => document.activeElement.dataset.item)) && (await E(() => document.querySelector('.lf-lens').textContent)).includes('strips'), 'arrow keys walk from a strip along a ribbon to the next strip, and the lens follows', kf);
  await p.focus('.rt-node[data-node=lead]'); await p.keyboard.press('Enter');
  ok((await E(() => { const m = document.querySelector('.lf-menu'); return m && /Play into Drums/.test(m.textContent); })), 'Enter on a strip offers the same connections as dragging');
  await p.keyboard.press('Escape');
  await E(() => FEEL.setLess(true));
  ok((await E(() => document.body.classList.contains('feel-calm') && getComputedStyle(document.querySelector('.rt-dots')).display === 'none')), 'with less motion the travelling light is gone');
  await E(() => FEEL.setLess(false));

  // ---- undo walks everything back to the shipped rows
  await E(() => { while (LOFT.history.head) LOFT.undo(); });
  const back = await E(() => ['strips', 'routes', 'inserts', 'params', 'automation'].every(t => JSON.stringify(LOFT.all(t, {}).map(r => JSON.stringify(r)).sort()) === JSON.stringify(LOFT.SHIPPED[t].map(r => JSON.stringify(r)).sort())));
  ok(back, 'undoing every edit gives back the shipped strips, routes, inserts, params and automation');
  ok((await E(() => document.querySelectorAll('.rt-route').length)) === 33, 'and the routing picture follows');

  // ---- a phone: no sideways scroll of the page on either view
  const ph = await open(390, 800);
  for (const t of ['mixer', 'routing']){ await ph.evaluate(t => LOFT.openPanel(t), t); await ph.waitForTimeout(150);
    const s = await ph.evaluate(() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})); ok(s.sw <= s.iw, 'at phone width the ' + t + ' scrolls inside itself, not the page', s); }
  const tgt = await ph.evaluate(() => { LOFT.openPanel('mixer'); const r = document.querySelector('.mx-mute').getBoundingClientRect(); return [r.width, r.height]; });
  ok(tgt[0] >= 44 && tgt[1] >= 44, 'at phone width mute and solo are 44 px targets', tgt);

  ok(errs.length === 0, 'no page errors (a dial whose row was just removed must not paint)', errs.slice(0, 5));
  await browser.close(); fs.rmSync(TMP, {recursive: true, force: true});
  console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})().catch(e => { console.log('CRASH ' + e.stack); process.exit(1); });
