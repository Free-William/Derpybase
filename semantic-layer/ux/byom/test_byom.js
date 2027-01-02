// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Bring your own AI, in a real browser on the real Studio page. Model servers are stand-ins (Playwright routes), so
// these checks need no network and no model: they check what Studio sends, what it accepts, and what it refuses.
//  - with the built-in rules (the default) the ask box works exactly as before and nothing is fetched;
//  - the picker lists the provider rows by kind, the Savant slot shows as coming, and the choice is remembered;
//  - an OpenAI-compatible reply builds its tiles through the same steps as the rules, and is named in the log;
//  - what is sent is the ask, the contract rows and field names and meanings: no data rows;
//  - each gate in gates.csv has a known-bad tile it must hold, while good tiles in the same reply still build;
//  - an unreadable reply, an unreachable server and a refusal each do the right thing;
//  - the Anthropic call carries the browser header, and a key is kept only for the tab unless you tick remember;
//  - Esc stops a slow model and nothing is built; a tile's replay never calls the model;
//  - a small model in this tab (WebLLM, a stand-in module): never holds up an ask while it downloads, says when the
//    browser has no WebGPU, and once loaded plans through the same gates with nothing fetched;
//  - reduced motion drops the animations.
// Run: node byom/test_byom.js [path/to/studio.html]
'use strict';
const path = require('path');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('NOT RUN: Playwright is not installed, so nothing was checked'); process.exit(2); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const URL = 'file://' + path.resolve(PAGE) + '#dash';
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };
const oa = content => ({status: 200, contentType: 'application/json', headers: {'access-control-allow-origin': '*'}, body: JSON.stringify({choices: [{message: {role: 'assistant', content}}]})});
const GOOD = {title: 'Where the money goes', tiles: [
  {title: 'PMPM by payer', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'PMPM is the approved headline cost.'},
  {title: 'Claims by status', rows: ['payer', 'claim_status'], vals: ['claim_events'], viz: 'sankey', why: 'Where volume ends up.', topN: 5}]};

(async () => {
  const b = await chromium.launch();
  const errs = [];
  const fresh = async (o) => {
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 1000}}, o || {})), p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource|net::ERR/.test(m.text())) errs.push(m.text()); });
    const calls = []; p.calls = calls;
    await ctx.route(/^https?:\/\/(localhost|127\.0\.0\.1|api\.|openrouter|generativelanguage)/, r => { const u = r.request().url(); calls.push({url: u, headers: r.request().headers(), body: r.request().postData()}); if (/127\.0\.0\.1:8701/.test(u)) return (p.savant || (rt => rt.abort('connectionrefused')))(r); return (p.reply || (rt => rt.fulfill(oa(JSON.stringify(GOOD)))))(r); });
    await p.goto(URL); await p.waitForFunction(() => window.BYOM && window.DViz);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); AG.speed = 8; });
    return {ctx, p};
  };
  const use = (p, c) => p.evaluate(c => BYOM.save(Object.assign({base_url: undefined, model: undefined}, BYOM.cfg(), c)), c);
  const askFor = async (p, text) => { await p.fill('#askq', text); await p.click('#askbtn'); await p.waitForFunction(() => !AG.running && !document.querySelector('#askbtn.byom-busy'), null, {timeout: 60000}); await p.waitForTimeout(150); };
  const logText = p => p.evaluate(() => document.getElementById('agentlog').innerText);
  const titles = p => p.evaluate(() => state.dash.map(t => t.title));

  // 1. the default is the built-in rules: same as before, nothing fetched
  let {ctx, p} = await fresh();
  check('default is the rules', await p.evaluate(() => BYOM.cfg().provider) === 'rules');
  check('picker says Built-in rules', (await p.textContent('#aiwho')).includes('Built-in rules'));
  await askFor(p, 'cost overview');
  check('rules build tiles', (await titles(p)).length > 0);
  check('rules fetch nothing', p.calls.length === 0, p.calls);

  // 2. the picker: provider rows by kind, the Savant slot coming, choice remembered
  await p.click('#aiwho');
  check('picker opens', await p.isVisible('#aipop'));
  const groups = await p.$$eval('#ai_p optgroup', gs => gs.map(g => [g.label, [...g.querySelectorAll('option')].map(o => o.value)]));
  check('groups in kind order', groups.map(g => g[0].match(/^\w+/)[0]).join() === 'Built,Your,In,On,On,Cloud,Anything', groups);
  check('every provider row is offered', groups.flatMap(g => g[1]).length === await p.evaluate(() => BYOM.providers.length));
  check('savant is offered as built in', groups[0][1].includes('savant') && await p.$eval('#ai_p option[value=savant]', o => !o.disabled));
  check('rules: nothing leaves the page', (await p.textContent('#aipop')).includes('Nothing leaves the page'));
  await p.selectOption('#ai_p', 'ollama');
  check('ollama fills its address', await p.inputValue('#ai_u') === 'http://localhost:11434/v1');
  check('local needs no key box', !(await p.$('#ai_k')));
  check('says what is sent', /No data rows/.test(await p.textContent('#aipop .sent')));
  check('origin note shown', /OLLAMA_ORIGINS/.test(await p.textContent('#aipop')));
  await p.click('#ai_ok');
  check('picker closes on Done', !(await p.isVisible('#aipop')));
  check('choice saved', await p.evaluate(() => JSON.parse(localStorage.getItem('derpybase.ai')).provider) === 'ollama');
  check('picker shows the model', /Ollama · llama3\.2/.test(await p.textContent('#aiwho')));
  check('local dot', await p.getAttribute('#aiwho', 'data-kind') === 'local');
  await p.reload(); await p.waitForFunction(() => window.BYOM);
  check('choice back after reload', /Ollama/.test(await p.textContent('#aiwho')));
  await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); AG.speed = 8; });

  // 3. a good reply builds through the same steps, named in the log
  await askFor(p, 'where does the money go?');
  const t3 = await titles(p);
  check('model tiles built', t3.includes('PMPM by payer') && t3.includes('Claims by status'), t3);
  const l3 = await logText(p);
  check('log names the model', /Planned by Ollama \(llama3\.2\), the AI you chose/.test(l3) && !/rule-based planner/.test(l3), l3.slice(0, 300));
  check('log title is the plan title', /Where the money goes/.test(l3));
  check('the rules planner is back after a model build', await p.evaluate(() => !/r\.plan/.test(String(agentPlan))));
  check('topN went through', await p.evaluate(() => state.dash.find(t => t.title === 'Claims by status').steps.some(s => s.op === 'set_topn' && s.n === 5)));
  check('dictionary pairs still apply', await p.evaluate(() => state.dash.find(t => t.title === 'PMPM by payer').steps.length >= 4));
  const chat0 = p.calls.find(c => /chat\/completions$/.test(c.url)), req = JSON.parse(chat0.body);
  check('called chat/completions', /localhost:11434\/v1\/chat\/completions$/.test(chat0.url));
  check('temperature 0 and model', req.temperature === 0 && req.model === 'llama3.2');
  check('no key sent for local', !chat0.headers.authorization);
  const sys = req.messages[0].content;
  check('prompt built from contract rows', await p.evaluate(s => BYOM.rows.contract.every(r => s.includes('- ' + r.key + ' (')), sys));
  check('prompt lists every usable field in the project set', await p.evaluate(s => FIELDS.filter(f => (f.role !== 'measure' || !['deprecated', 'not_built'].includes(f.status)) && PICKER.shows(f.id)).every(f => s.includes('\n' + f.id + ' | ')), sys));
  { const out = await p.evaluate(s => [FIELDS.length, FIELDS.filter(f => !PICKER.shows(f.id)).filter(f => s.includes('\n' + f.id + ' | ')).length, FIELDS.filter(f => !PICKER.shows(f.id)).length, s.length], sys);
    check('prompt leaves out fields outside the project set', out[1] === 0 && out[2] > 0, out);
    check('prompt small enough for a small local model', out[3] < 12000, out[3]); }
  check('prompt leaves out unbuilt measures, even when they are in the project set', await p.evaluate(() => { PICKER.all(); const s = BYOM.prompt(), un = FIELDS.filter(f => f.role === 'measure' && ['not_built', 'deprecated'].includes(f.status)); const r = un.length > 0 && un.every(f => PICKER.shows(f.id) && !s.includes('\n' + f.id + ' | ')); PICKER.starter(); return r; }));
  check('prompt says ids are quoted text, not positions', /never positions or numbers/.test(sys) && /text before the first " \| "/.test(sys));
  check('ask is the user message', req.messages[1].content === 'where does the money go?');
  const leak = await p.evaluate(s => { const names = new Set(); for (const r of (typeof factRows === 'function' ? factRows('member_month') : []).slice(0, 400)) for (const k of ['member_name', 'name', 'member_key']) if (r[k] && String(r[k]).length > 5) names.add(String(r[k])); return [...names].filter(x => s.includes(x)); }, sys + req.messages[1].content);
  check('no data rows sent', leak.length === 0, leak);

  // 4. each gate holds its known-bad tile, and the good tile beside it still builds
  const BAD = {title: 'Mixed', tiles: [
    {title: 'Fine one', rows: ['payer'], vals: ['paid'], viz: 'table', why: 'Settled money.'},
    {title: 'Wrong shelf', rows: ['f_mature'], vals: ['paid'], viz: 'bars', why: 'x'},
    {title: 'Unbuilt', rows: ['payer'], vals: [await p.evaluate(() => FIELDS.find(f => f.role === 'measure' && f.status === 'not_built').id)], viz: 'bars', why: 'x'},
    {title: 'Odd chart, no reason', rows: ['payer'], vals: ['paid'], viz: 'radar'},
    {title: 'Avoided pair', rows: ['provider'], vals: ['pmpm'], viz: 'bars', why: 'x'},
    {title: 'Too many, top 3', rows: ['payer'], vals: ['paid', 'pmpm', 'mm_any', 'claim_events', 'happiness'], viz: 'table', why: 'x', topN: 9},
  ]};
  p.reply = r => r.fulfill(oa('Sure! Here is the plan:\n```json\n' + JSON.stringify(BAD) + '\n```'));
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'mixed bag');
  const t4 = await titles(p), l4 = await logText(p);
  check('good tile beside bad ones builds', t4.length === 1 && t4[0] === 'Fine one', t4);
  for (const g of ['reach', 'role', 'built', 'choice', 'size', 'reason', 'pairs', 'claims']) check('gate ' + g + ' holds its tile', l4.includes(`Held by the ${g} gate`), g);
  check('fenced JSON with prose read', /Planned by/.test(l4));
  check('every gate row is exercised', await p.evaluate(() => BYOM.rows.gates.map(g => g.gate).sort().join()) === 'built,choice,claims,pairs,reach,reason,role,shape,size');
  check('pairs gate quotes the dictionary reason', /attribution rule/.test(l4));
  check('prompt carries the avoid pairs', /- pmpm by provider: /.test(sys));
  const unit = await p.evaluate(() => [BYOM.check(null).held[0].gate, BYOM.check({tiles: 'no'}).held[0].gate, BYOM.check([]).held[0].gate, BYOM.check({title: 't', tiles: Array(7).fill({title: 'a', vals: ['paid'], viz: 'table', why: 'w'})}).held[0].gate]);
  check('shape gate on null, non-list and array, size on 7 tiles', unit.join() === 'shape,shape,shape,size', unit);

  // 4b. a measure in rows and a dimension in vals (llama3.2:3b's habit on BEAST, Habitat 588) go to their own shelves, and the log says so
  p.reply = r => r.fulfill(oa(JSON.stringify({title: 'Swapped', tiles: [{title: 'Paid by payer', rows: ['paid'], vals: ['payer'], viz: 'bars', why: 'Money by insurer.'}]})));
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'paid by payer');
  { const t = await titles(p), l = await logText(p), sp = await p.evaluate(() => state.dash[0] && {rows: state.dash[0].rows, vals: state.dash[0].vals});
    check('misplaced fields are moved and the tile builds', t.length === 1 && sp && sp.rows.join() === 'payer' && sp.vals.join() === 'paid', sp);
    check('the move is said in the log', /moved Paid amount.* to the numbers/.test(l) && /moved Payer to the categories/.test(l), l.slice(0, 500)); }

  // 4b2. shelf aliases (categories / measures from contract.csv) normalize cleanly and prompt names both shelves
  check('prompt labels rows as categories and vals as measures', /rows \(categories\) and vals \(measures\)/.test(sys));
  p.reply = r => r.fulfill(oa('Here is a plan using {payer} and {paid}:\n' + '{"title": "Aliases", "tiles": [{"title": "Paid by payer", "categories": ["payer"], "measures": ["paid"], "viz": "bars", "why": "Money by insurer.",}],}'));
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'paid by payer');
  { const t = await titles(p), l = await logText(p), sp = await p.evaluate(() => state.dash[0] && {rows: state.dash[0].rows, vals: state.dash[0].vals});
    check('categories/measures aliases and prose braces + trailing commas build the tile', t.length === 1 && sp && sp.rows.join() === 'payer' && sp.vals.join() === 'paid', {t, sp, l: l.slice(0, 400)});
    check('alias normalization is noted in the log', /read categories as the categories shelf/i.test(l) && /read measures as the measures shelf/i.test(l), l.slice(0, 500)); }

  // 4b3. an empty silent plan (tiles: [], no refusals) is held by shape and falls back instead of leaving a blank board
  p.reply = r => r.fulfill(oa(JSON.stringify({title: 'Nothing', tiles: [], refusals: []})));
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'cost overview');
  { const t = await titles(p), l = await logText(p);
    check('empty silent plan falls back to rules instead of blank board', t.length > 0 && /wasn't a plan Studio can read/.test(l), {t, l: l.slice(0, 300)}); }

  // 4c. the model name isn't installed (Ollama reads llama3.2 as llama3.2:latest): Studio reads /models and uses the closest chat model
  p.reply = r => { const u = r.request().url();
    if (/\/models$/.test(u)) return r.fulfill({status: 200, contentType: 'application/json', headers: {'access-control-allow-origin': '*'}, body: JSON.stringify({data: [{id: 'nomic-embed-text:latest'}, {id: 'paraphrase-multilingual:latest'}, {id: 'llama3.2:3b'}, {id: 'gemma3:4b'}]})});
    const m = JSON.parse(r.request().postData() || '{}').model;
    if (m === 'llama3.2:3b') return r.fulfill(oa(JSON.stringify(GOOD)));
    return r.fulfill({status: 404, contentType: 'application/json', headers: {'access-control-allow-origin': '*'}, body: JSON.stringify({error: {message: `model '${m}' not found`}})}); };
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'where does the money go?');
  { const t = await titles(p), l = await logText(p), sent = p.calls.filter(c => /chat\/completions$/.test(c.url)).slice(-2).map(c => JSON.parse(c.body).model);
    check('closest installed model used', t.includes('PMPM by payer') && sent.join() === 'llama3.2,llama3.2:3b', sent);
    check('the swap is said in the log', /llama3\.2 isn't installed, so Studio used llama3\.2:3b/i.test(l), l.slice(0, 400));
    check('an embedding model is never picked', !sent.includes('nomic-embed-text:latest') && !sent.includes('paraphrase-multilingual:latest')); }
  await p.click('#aiwho');
  await p.waitForFunction(() => document.querySelectorAll('#ai_ml option').length > 0, null, {timeout: 5000}).catch(() => {});
  check('Model box offers the installed chat models', (await p.$$eval('#ai_ml option', os => os.map(o => o.value))).join() === 'llama3.2:3b,gemma3:4b');
  await p.click('#ai_t'); await p.waitForSelector('#ai_s.good, #ai_s.bad');
  check('Test names the installed models when the name is wrong', /isn't installed\. This server has: llama3\.2:3b, gemma3:4b/.test(await p.textContent('#ai_s')), await p.textContent('#ai_s'));
  await p.keyboard.press('Escape');

  // 4d. empty local model reads /models first instead of failing with "model is required"
  await use(p, {provider: 'ollama', model: ''});
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'where does the money go?');
  { const t = await titles(p), l = await logText(p), last = JSON.parse(p.calls.filter(c => /chat\/completions$/.test(c.url)).slice(-1)[0].body);
    check('empty local model reads /models and skips embedding models', t.includes('PMPM by payer') && last.model === 'llama3.2:3b', {t, model: last.model});
    check('log notes the /models pick', /No model was set, so Studio used llama3\.2:3b from \/models/.test(l), l.slice(0, 400)); }
  await use(p, {provider: 'ollama', model: 'llama3.2'});

  // 5. an unreadable reply falls back to the rules, and says so
  p.reply = r => r.fulfill(oa('I think you should look at costs by payer.'));
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'cost overview');
  check('unreadable reply: rules build', (await titles(p)).length > 0);
  { const l5 = await logText(p); check('unreadable reply: log says so', /wasn't a plan Studio can read/.test(l5)); check('fallback log says the rules planned it', /rule-based planner/.test(l5) && !/the AI you chose/.test(l5)); }

  // 6. an unreachable server falls back to the rules, with the origin hint
  p.reply = r => r.abort('connectionrefused');
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'cost overview');
  check('unreachable: rules build', (await titles(p)).length > 0);
  { const l6 = await logText(p); check('unreachable: log gives the hint', /could not reach it.*OLLAMA_ORIGINS/s.test(l6)); check('unreachable: savant tried too, then rules', /Savant \(savant\) didn't answer.*built-in rules planned/s.test(l6), l6.slice(0, 400)); }
  p.reply = r => r.fulfill({status: 404, contentType: 'application/json', headers: {'access-control-allow-origin': '*'}, body: JSON.stringify({error: {message: 'model "llama3.2" not found, try pulling it first'}})});
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'cost overview');
  check('server error message passed on', /not found, try pulling it first/.test(await logText(p)));

  // 6b. the chosen model fails and Savant on this computer answers: Savant's plan, saying why
  p.reply = r => r.abort('connectionrefused');
  p.savant = r => r.fulfill(oa(JSON.stringify({title: 'Paid by payer', tiles: [{title: 'Paid by payer', rows: ['payer'], vals: ['paid'], viz: 'bars', why: 'Savant heard paid and payer.'}]})));
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'paid by payer');
  { const t = await titles(p), l = await logText(p), sv = p.calls.filter(c => /127\.0\.0\.1:8701\/v1\/chat\/completions$/.test(c.url));
    check('savant fallback builds its plan', t.length === 1 && t[0] === 'Paid by payer', t);
    check('savant fallback says why', /Planned by Savant \(savant\), the small fallback model on this computer, because Ollama \(llama3\.2\) didn't answer/.test(l), l.slice(0, 300));
    check('savant gets the same contract prompt', sv.length >= 1 && JSON.parse(sv[sv.length - 1].body).messages[0].content === JSON.parse(p.calls.find(c => /11434\/v1\/chat/.test(c.url)).body).messages[0].content); }
  // 6c. the AI you chose times out: Savant gets its own clock, not the spent one (Codex on BEAST, PR 172 review)
  let hang; p.reply = r => new Promise(res => { hang = () => { r.abort('timedout').catch(() => {}); res(); }; });
  p.savant = r => r.fulfill(oa(JSON.stringify({title: 'Paid by payer', tiles: [{title: 'Paid by payer', rows: ['payer'], vals: ['paid'], viz: 'bars', why: 'Savant heard paid and payer.'}]})));
  await p.evaluate(() => { state.dash = []; BYOM.limits.chosen = 1500; BYOM.limits.fallback = 4000; });
  await askFor(p, 'paid by payer'); hang && hang();
  { const t = await titles(p), l = await logText(p);
    check('after a timeout, savant still answers', t.length === 1 && t[0] === 'Paid by payer', [t, l.slice(0, 300)]);
    check('the timeout is named for the AI you chose, not savant', /because Ollama \(llama3\.2\) didn't answer: it took longer than 1\.5 s/.test(l) && !/Savant \(savant\) didn't answer/.test(l), l.slice(0, 400)); }
  // Esc during the fallback still stops the whole ask
  let hang2; p.reply = r => new Promise(res => { hang = () => { r.abort('timedout').catch(() => {}); res(); }; });
  p.savant = r => new Promise(res => { hang2 = () => { r.abort('timedout').catch(() => {}); res(); }; });
  await p.evaluate(() => { state.dash = []; BYOM.limits.chosen = 800; BYOM.limits.fallback = 20000; });
  await p.fill('#askq', 'paid by payer'); await p.click('#askbtn');
  await p.waitForFunction(() => /Savant/.test(document.getElementById('askbtn').textContent), null, {timeout: 10000}).catch(() => {});
  await p.keyboard.press('Escape');
  const stopped2 = await p.waitForFunction(() => !document.querySelector('#askbtn.byom-busy'), null, {timeout: 4000}).then(() => true, () => false);
  hang && hang(); hang2 && hang2(); await p.waitForTimeout(600);
  check('Esc during the fallback stops the whole ask', stopped2 && (await titles(p)).length === 0 && !(await p.evaluate(() => AG.running)));
  await p.evaluate(() => { BYOM.limits.chosen = 90000; BYOM.limits.fallback = 15000; });
  p.savant = null;

  // 7. a refusal is respected: nothing built, the reason shown
  p.reply = r => r.fulfill(oa(JSON.stringify({title: 'Provider PMPM', tiles: [], refusals: ['PMPM by provider needs attribution, which is stage C.']})));
  await p.evaluate(() => { state.dash = []; });
  await askFor(p, 'pmpm by provider');
  check('refusal: nothing built', (await titles(p)).length === 0);
  check('refusal: reason shown', /attribution, which is stage C/.test(await logText(p)));

  // 8. the picker's Test button
  p.reply = r => r.fulfill(oa('{"ok": true}'));
  await p.click('#aiwho'); await p.click('#ai_t'); await p.waitForSelector('#ai_s.good, #ai_s.bad');
  check('test: success with time', /✓ Answered in/.test(await p.textContent('#ai_s')));
  p.reply = r => r.abort('connectionrefused');
  await p.click('#ai_t'); await p.waitForSelector('#ai_s.bad');
  check('test: failure says how to fix', /Couldn't reach it.*OLLAMA_ORIGINS/.test(await p.textContent('#ai_s')));
  await p.keyboard.press('Escape');
  check('Esc closes the picker and gives focus back', !(await p.isVisible('#aipop')) && await p.evaluate(() => document.activeElement.id) === 'aiwho');

  // 9. Esc stops a slow model, and nothing is built
  let release; p.reply = r => new Promise(res => { release = () => { r.fulfill(oa(JSON.stringify(GOOD))).catch(() => {}); res(); }; });
  await p.evaluate(() => { state.dash = []; });
  await p.fill('#askq', 'slow one'); await p.click('#askbtn');
  await p.waitForSelector('#askbtn.byom-busy');
  check('busy label says how to stop', /Esc stops/.test(await p.textContent('#askbtn')));
  await p.keyboard.press('Escape'); const stopped = await p.waitForFunction(() => !document.querySelector('#askbtn.byom-busy'), null, {timeout: 5000}).then(() => true, () => false);
  check('Esc stops the wait at once', stopped); release && release(); await p.waitForFunction(() => !document.querySelector('#askbtn.byom-busy') && !AG.running, null, {timeout: 60000}).catch(() => {}); await p.waitForTimeout(500);
  check('Esc: nothing built', (await titles(p)).length === 0 && !(await p.evaluate(() => AG.running)));
  check('Esc: button label back', /Build it in front of me/.test(await p.textContent('#askbtn')));

  // 10. a replay never calls the model
  p.reply = r => r.fulfill(oa(JSON.stringify(GOOD)));
  await askFor(p, 'again');
  const before = p.calls.filter(c => /chat\/completions$/.test(c.url)).length;
  await p.click('#tiles [data-treplay]'); await p.waitForFunction(() => !AG.running, null, {timeout: 60000});
  check('replay: no model call', p.calls.filter(c => /chat\/completions$/.test(c.url)).length === before);
  await ctx.close();

  // 11. Anthropic: the browser header, the key kept for the tab only unless remembered
  ({ctx, p} = await fresh());
  p.reply = r => r.fulfill({status: 200, contentType: 'application/json', headers: {'access-control-allow-origin': '*'}, body: JSON.stringify({content: [{type: 'text', text: JSON.stringify(GOOD)}]})});
  await p.click('#aiwho'); await p.selectOption('#ai_p', 'anthropic');
  check('cloud asks for a key', !!(await p.$('#ai_k')));
  await p.fill('#ai_k', 'sk-test-123'); await p.click('#ai_ok');
  check('key in the tab only', await p.evaluate(() => sessionStorage.getItem('derpybase.ai.key') === 'sk-test-123' && !localStorage.getItem('derpybase.ai.key') && !/sk-test/.test(localStorage.getItem('derpybase.ai'))));
  await askFor(p, 'where does the money go?');
  const ah = p.calls[0].headers, ab = JSON.parse(p.calls[0].body);
  check('anthropic url', /api\.anthropic\.com\/v1\/messages$/.test(p.calls[0].url));
  check('anthropic headers', ah['x-api-key'] === 'sk-test-123' && ah['anthropic-dangerous-direct-browser-access'] === 'true' && !!ah['anthropic-version'], ah);
  check('anthropic body', ab.model === 'claude-haiku-5-5' && typeof ab.system === 'string' && ab.messages[0].role === 'user');
  check('anthropic tiles built', (await titles(p)).includes('PMPM by payer'));
  check('cloud dot', await p.getAttribute('#aiwho', 'data-kind') === 'cloud');
  await p.click('#aiwho'); await p.check('#ai_r'); await p.click('#ai_ok');
  check('remember moves the key', await p.evaluate(() => localStorage.getItem('derpybase.ai.key') === 'sk-test-123' && !sessionStorage.getItem('derpybase.ai.key')));
  await p.evaluate(() => localStorage.setItem('derpybase.ai', JSON.stringify({provider: 'nope'})));
  check('an unknown provider falls back to rules', await p.evaluate(() => BYOM.cfg().provider) === 'rules');
  await ctx.close();

  // 11b. a small model inside this tab: the WebLLM module is a stand-in served for esm.run, WebGPU is stubbed per context
  const FAKE_WL = `export async function CreateMLCEngine(model, o){
    o.initProgressCallback({progress: 0.4}); window.__wlModel = model;
    await new Promise(r => { window.__wlGo = r; if (window.__wlReady) r(); });
    o.initProgressCallback({progress: 1});
    const reply = {choices: [{message: {role: 'assistant', content: window.__wlReply}, finish_reason: 'stop'}]};
    return {interruptGenerate(){ window.__wlInterrupted = (window.__wlInterrupted || 0) + 1; window.__wlRelease && window.__wlRelease(); },
            chat: {completions: {create: async req => { window.__wlReq = req; if (window.__wlHang) return new Promise(res => { window.__wlRelease = () => res(reply); }); return reply; }}}};
  }`;
  const inTab = async gpu => {
    const r = await fresh();
    if (!gpu) await r.p.evaluate(() => { BYOM.gpu.has = () => false; });
    else await r.p.evaluate(g => { BYOM.gpu.has = () => true; BYOM.gpu.adapter = async () => g !== 'no adapter'; }, gpu);
    await r.ctx.route(/esm\.run/, rt => { r.p.calls.push({url: rt.request().url()}); return rt.fulfill({status: 200, contentType: 'text/javascript', headers: {'access-control-allow-origin': '*'}, body: FAKE_WL}); });
    await r.p.evaluate(g => { window.__wlReply = g; }, JSON.stringify(GOOD));
    return r;
  };
  ({ctx, p} = await inTab(false));
  await p.click('#aiwho'); await p.selectOption('#ai_p', 'webllm');
  { const t = await p.textContent('#aipop');
    check('browser: nothing leaves the page', t.includes('Nothing leaves the page') && !t.includes('What is sent'));
    check('browser: size from the model rows', /about 1\.1 GB/.test(t), t.slice(0, 400));
    check('browser: says when there is no WebGPU', t.includes('no WebGPU')); }
  check('browser: model list is the browser_models rows', (await p.$$eval('#ai_ml option', os => os.map(o => o.value))).join() === (await p.evaluate(() => BYOM.rows.browser_models.map(m => m.model).join())));
  await p.click('#ai_ok');
  check('browser: purple dot kind', await p.getAttribute('#aiwho', 'data-kind') === 'browser');
  await askFor(p, 'cost overview');
  { const l = await logText(p); check('no WebGPU: rules plan it and the log says why', /no WebGPU/.test(l) && /rule-based planner/.test(l), l.slice(0, 400)); }
  check('no WebGPU: the module is never fetched', !p.calls.some(c => /esm\.run/.test(c.url)), p.calls);
  check('no WebGPU: tiles still built', (await titles(p)).length > 0);
  await ctx.close();

  ({ctx, p} = await inTab(true));
  await use(p, {provider: 'webllm', base_url: 'https://esm.run/@mlc-ai/web-llm@0.2.89', model: 'Qwen3.5-2B-q4f16_1-MLC'});
  { let waited = false; await p.fill('#askq', 'cost overview'); await p.click('#askbtn');
    try { await p.waitForFunction(() => !AG.running && !document.querySelector('#askbtn.byom-busy'), null, {timeout: 20000}); } catch (e) { waited = true; }
    check('downloading: the ask does not wait for the download', !waited);
    if (waited){ await p.evaluate(() => { window.__wlReady = true; window.__wlGo && window.__wlGo(); }); await p.waitForFunction(() => !AG.running && !document.querySelector('#askbtn.byom-busy'), null, {timeout: 60000}); }
    await p.waitForTimeout(150); }
  { const l = await logText(p); check('downloading: the ask is not held up, the rules plan it', /still downloading its model \(\d+%\)/.test(l) && /rule-based planner/.test(l), l.slice(0, 400)); }
  check('downloading: the button shows progress', /40%/.test(await p.textContent('#aiwho')));
  check('downloading: the right model is loading', await p.evaluate(() => window.__wlModel) === 'Qwen3.5-2B-q4f16_1-MLC');
  await p.evaluate(() => { window.__wlReady = true; window.__wlGo && window.__wlGo(); });
  await p.waitForFunction(() => BYOM.engine.engine);
  check('ready: the progress leaves the button', !/%/.test(await p.textContent('#aiwho')));
  await p.evaluate(() => { state.dash = []; }); const callsBefore = p.calls.length;
  await askFor(p, 'where does the money go');
  { const l = await logText(p), t = await titles(p);
    check('ready: tiles from the in-tab model', t.includes('PMPM by payer'), t);
    check('ready: log names the in-tab model', /Planned by A small model in this browser \(Qwen3\.5-2B-q4f16_1-MLC\), the AI you chose/.test(l), l.slice(0, 300)); }
  { const req = await p.evaluate(() => window.__wlReq);
    check('ready: system prompt from the contract rows, thinking off', /Reply with ONE JSON object/.test(req.messages[0].content) && req.extra_body.enable_thinking === false && req.temperature === 0); }
  check('ready: nothing is fetched once the model is in the tab', p.calls.length === callsBefore && p.calls.filter(c => /esm\.run/.test(c.url)).length === 1, p.calls.map(c => c.url));
  // audit3 AG-P1-01: Esc stops the model in the tab itself (interruptGenerate), not only Studio's wait for it
  await p.evaluate(() => { state.dash = []; window.__wlHang = true; window.__wlInterrupted = 0; });
  await p.fill('#askq', 'a slow one'); await p.click('#askbtn');
  await p.waitForFunction(() => window.__wlReq && document.querySelector('#askbtn.byom-busy'));
  await p.keyboard.press('Escape');
  { const stopped = await p.waitForFunction(() => !document.querySelector('#askbtn.byom-busy'), null, {timeout: 5000}).then(() => true, () => false);
    await p.waitForTimeout(300);
    check('in the tab: Esc interrupts the model', stopped && await p.evaluate(() => window.__wlInterrupted) === 1, await p.evaluate(() => window.__wlInterrupted));
    check('in the tab: Esc builds nothing', (await titles(p)).length === 0); }
  await p.evaluate(() => { window.__wlHang = false; });
  await ctx.close();
  ({ctx, p} = await inTab('no adapter'));
  await use(p, {provider: 'webllm', base_url: 'https://esm.run/@mlc-ai/web-llm@0.2.89', model: 'Qwen3.5-2B-q4f16_1-MLC'});
  await askFor(p, 'cost overview'); await p.waitForFunction(() => BYOM.engine.error, null, {timeout: 5000}).catch(() => {});
  check('WebGPU with no adapter: says so, and the module is never fetched', /no graphics adapter/.test(await p.evaluate(() => BYOM.engine.error)) && !p.calls.some(c => /esm\.run/.test(c.url)), await p.evaluate(() => BYOM.engine.error));
  await ctx.close();

  // 11b2. audit3 AG-P0-9a: import() loads only the pinned module address a webllm provider row names
  ({ctx, p} = await inTab(true));
  await ctx.route(/evil\.example/, rt => { p.calls.push({url: rt.request().url()}); return rt.fulfill({status: 200, contentType: 'text/javascript', headers: {'access-control-allow-origin': '*'}, body: 'window.__pwned = 1; ' + FAKE_WL}); });
  { const r = await p.evaluate(async () => {
      const out = {};
      for (const u of ['data:text/javascript,window.__pwned=1;export const CreateMLCEngine=()=>0', 'https://evil.example/web-llm.js',
                       'https://esm.run/@mlc-ai/web-llm', 'https://esm.run/@mlc-ai/web-llm@0.2.89?x=1']){
        try { BYOM.load({provider: 'webllm', base_url: u, model: 'Qwen3.5-2B-q4f16_1-MLC'}); out[u] = 'loaded'; } catch (e) { out[u] = e.message; }
      }
      await new Promise(r => setTimeout(r, 300));
      return {out, pwned: !!window.__pwned};
    });
    check('module allowlist: every address but the pinned row is refused', Object.values(r.out).every(m => /only from the pinned module address/.test(m)), r.out);
    check('module allowlist: nothing refused is imported', !r.pwned && !p.calls.some(c => /evil\.example/.test(c.url)), p.calls); }
  await use(p, {provider: 'webllm', base_url: 'https://evil.example/web-llm.js', model: 'Qwen3.5-2B-q4f16_1-MLC'});
  await askFor(p, 'cost overview');
  { const l = await logText(p); check('module allowlist: a stored bad address falls back to the rules and says why', /pinned module address/.test(l) && /rule-based planner/.test(l), l.slice(0, 400)); }
  check('module allowlist: the bad address is never fetched', !p.calls.some(c => /evil\.example/.test(c.url)) && !(await p.evaluate(() => window.__pwned)), p.calls);
  await ctx.close();

  // 11c. what the live browser-model run on BEAST found (12-16): plain synonyms, and titles that promise what the tile won't show
  ({ctx, p} = await fresh());
  { const r = await p.evaluate(() => {
      const t = (title, x) => Object.assign({title, rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'A reason.'}, x || {});
      const one = tile => BYOM.check({title: 'x', tiles: [tile]});
      const a = one(t('Cost by payer', {viz: 'bar'})), b = one(t('Cost by payer', {viz: 'Column'})), c = one(t('Cost by payer', {viz: 'scatter'}));
      const d = one(t('Top 5 payers by cost')), e = one(t('Payers, sorted descending')), f = one(t('Top 5 payers by cost', {topN: 12}));
      const g = one(t('Top 5 payers by cost', {topN: 5})), h = one(t('Cost by payer, sorted ascending', {sort: 'descending'}));
      return {a: [a.plan.tiles[0] && a.plan.tiles[0].viz, a.plan.moved.join()], b: b.plan.tiles[0] && b.plan.tiles[0].viz, c: c.held.map(x => x.gate),
              d: [d.plan.tiles[0].topN, d.plan.moved.join()], e: e.plan.tiles[0].sort, f: [f.plan.tiles.length, f.held.map(x => x.gate), f.held.map(x => x.say).join()],
              g: [g.plan.tiles[0].topN, g.held.length], h: h.held.map(x => x.gate)};
    });
    check('alias: "bar" is read as bars, and the log says so', r.a[0] === 'bars' && /read viz “bar” as “bars”/.test(r.a[1]), r.a);
    check('alias: case-insensitive ("Column" is bars)', r.b === 'bars', r.b);
    check('alias: an unknown chart is still held', r.c.join() === 'choice', r.c);
    check('claims: "Top 5" with no topN becomes topN 5, and the log says so', r.d[0] === 5 && /title says “Top 5”/.test(r.d[1]), r.d);
    check('claims: "sorted descending" with no sort becomes desc', r.e === 'desc', r.e);
    check('claims: "Top 5" with topN 12 is held by the claims gate', r.f[0] === 0 && r.f[1].join() === 'claims' && /says one thing in its title/.test(r.f[2]), r.f);
    check('claims: a title that matches its settings passes untouched', r.g[0] === 5 && r.g[1] === 0, r.g);
    check('claims: "ascending" with sort "descending" (read as desc) is held', r.h.join() === 'claims', r.h); }
  await ctx.close();

  // 11d. audit3 (2026-12-26): every call states its thinking and its cap, a cut-off says so, and thinking is never the answer
  ({ctx, p} = await fresh());
  { const r = await p.evaluate(() => ({
      a: BYOM.parse('<think>{"tiles":[{}]}</think>{"tiles":[{"vals":["a"]}]}'),
      b: BYOM.parse('<think>I will write {"tiles": []} now'),
      c: BYOM.parse('so {"tiles":[{"vals":["x"]}]}</think>{"tiles":[{"vals":["b"]}]}'),
      d: BYOM.check({title: 'x', tiles: [{title: 'Top 99 payers by cost', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'A reason.'}]})}));
    check('think: a draft inside <think> is not the answer', JSON.stringify(r.a) === '{"tiles":[{"vals":["a"]}]}', r.a);
    check('think: an unclosed <think> is no answer', r.b === null, r.b);
    check('think: what comes before a lone </think> is thinking', JSON.stringify(r.c) === '{"tiles":[{"vals":["b"]}]}', r.c);
    check('claims: "Top 99" with no topN is held by the size gate', r.d.plan.tiles.length === 0 && r.d.held.map(x => x.gate).join() === 'size', r.d.held); }
  const lastChat = () => JSON.parse(p.calls.filter(c => /chat\/completions$/.test(c.url)).slice(-1)[0].body);
  await use(p, {provider: 'llamacpp', base_url: 'http://localhost:8080/v1', model: 'qwen3'});
  await askFor(p, 'where does the money go?');
  { const b = lastChat(); check('llama.cpp: thinking off, cap and temperature sent', b.chat_template_kwargs && b.chat_template_kwargs.enable_thinking === false && b.max_tokens === 1200 && b.temperature === 0, b); }
  await use(p, {provider: 'ollama', base_url: 'http://localhost:11434/v1', model: 'qwen3.5:4b'});
  await askFor(p, 'where does the money go?');
  { const b = lastChat(); check('Ollama: thinking off as reasoning_effort none, and the cap', b.reasoning_effort === 'none' && b.max_tokens === 1200 && !b.chat_template_kwargs, b); }
  await use(p, {provider: 'openai', base_url: 'https://api.openai.com/v1', model: 'o4-mini', key: 'k'});
  await askFor(p, 'where does the money go?');
  { const b = lastChat(); check('OpenAI o-series: the cap as max_completion_tokens, no temperature', b.max_completion_tokens === 4000 && !('max_tokens' in b) && !('temperature' in b), b); }
  const cut = content => r => r.fulfill({status: 200, contentType: 'application/json', headers: {'access-control-allow-origin': '*'},
    body: JSON.stringify({choices: [{message: {role: 'assistant', content}, finish_reason: 'length'}], usage: {completion_tokens: 1200}})});
  await use(p, {provider: 'llamacpp', base_url: 'http://localhost:8080/v1', model: 'qwen3'});
  p.reply = cut('');
  await askFor(p, 'where does the money go?');
  { const l = await logText(p); check('cut off with nothing to show: the log says so', /cut off after 1200 tokens before it wrote an answer/.test(l) && /rule-based planner/.test(l), l.slice(0, 400)); }
  p.reply = cut('<think>Let me think about payers and');
  await askFor(p, 'where does the money go?');
  { const l = await logText(p); check('cut off mid-thought is a cut-off too', /cut off after 1200 tokens before it wrote an answer/.test(l), l.slice(0, 400)); }
  p.reply = cut('{"title": "Where the money goes", "tiles": [{"title": "PMPM');
  await askFor(p, 'where does the money go?');
  { const l = await logText(p); check('cut off mid-plan: the log says cut, not unreadable', /reply was cut off after 1200 tokens, so it wasn't a whole plan/.test(l), l.slice(0, 400)); }
  await ctx.close();

  // 12. reduced motion: no pop-in, no sweep
  ({ctx, p} = await fresh({reducedMotion: 'reduce'}));
  await p.click('#aiwho');
  check('reduced motion: picker has no animation', await p.$eval('#aipop', e => getComputedStyle(e).animationName) === 'none');
  await ctx.close();

  check('no page errors', errs.length === 0, errs);
  await b.close();
  console.log(failed.length ? `${failed.length} of ${n} checks FAILED` : `all ${n} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
