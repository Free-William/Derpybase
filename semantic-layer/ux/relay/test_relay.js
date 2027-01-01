// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Relay: a visitor's own AI chat does the ask box's planning by copy and paste, in a real browser on the real Studio
// page. No network and no model: the visitor's AI tab is a recorded window.open, and their paste is a real paste.
//  - the rows hang together (sites, looks, steps, tasks, where);
//  - the offer shows on the demo sites and with ?relay=1, never on a plain file, and one press makes it the planner;
//  - look 1 (three steps): a panel on the right that leaves the board visible, the sites from the rows, a copy of the
//    question with the field names and no data rows, the AI opened in a new tab, typed in when it fits;
//  - an answer that isn't a plan is refused in the panel (nothing built, the panel stays); a real answer, wrapped in
//    chat prose and a code block, builds through the same gates, which still hold a bad tile;
//  - look 2 (one button): a pill in the corner, one press opens the remembered AI, and Ctrl+V anywhere takes the answer;
//    a paste into the page's own text boxes stays theirs;
//  - Esc and the close button stop it with nothing built; reduced motion drops the animations.
// Run: node relay/test_relay.js [path/to/studio.html]
'use strict';
const path = require('path'), fs = require('fs');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const PAGE = process.argv[2] || path.join(__dirname, '..', 'studio.html');
const FILE = 'file://' + path.resolve(PAGE);
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 500) : ''); } };
const GOOD = {title: 'Where the money goes', tiles: [
  {title: 'PMPM by payer', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'PMPM is the approved headline cost.'},
  {title: 'Made-up field', rows: ['payer'], vals: ['not_a_field'], viz: 'bars', why: 'An invented id the reach gate must hold.'}]};
const CHATTY = "Sure! Here's a plan for your dashboard:\n\n```json\n" + JSON.stringify(GOOD, null, 2) + "\n```\n\nLet me know if you'd like changes.";

// ---------------------------------------------------------------- the rows
const csv = f => { const [h, ...rs] = fs.readFileSync(path.join(__dirname, f), 'utf8').trim().split('\n'); return rs.length; };
(async () => {
  const b = await chromium.launch();
  const errs = [];
  const fresh = async (q, o) => {
    const ctx = await b.newContext(Object.assign({viewport: {width: 1440, height: 1000}}, o || {}));
    await ctx.grantPermissions(['clipboard-read', 'clipboard-write']).catch(() => {});
    const p = await ctx.newPage();
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource|net::ERR/.test(m.text())) errs.push(m.text()); });
    p.on('popup', pp => pp.close().catch(() => {}));
    await ctx.route(/^https?:/, r => { p.fetched = (p.fetched || 0) + 1; r.abort(); });
    await p.goto(FILE + (q || '') + '#dash'); await p.waitForFunction(() => window.BYOM && window.RELAY && window.DViz);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); AG.speed = 8; window.__opened = []; window.open = (u, t, f) => { window.__opened.push(u); return null; }; });
    p.fetched = 0;
    return {ctx, p};
  };
  const titles = p => p.evaluate(() => state.dash.map(t => t.title));
  const logText = p => p.evaluate(() => document.getElementById('agentlog').innerText);
  const startAsk = async (p, text) => { await p.fill('#askq', text); await p.click('#askbtn'); await p.waitForSelector('.relay', {state: 'visible'}); };
  const settle = p => p.waitForFunction(() => !AG.running && !document.querySelector('#askbtn.byom-busy') && !document.querySelector('.relay'), null, {timeout: 30000}).then(() => p.waitForTimeout(150));
  const realPaste = (p, sel, text) => p.evaluate(([sel, text]) => { const el = sel ? document.querySelector(sel) : document.body; const dt = new DataTransfer(); dt.setData('text/plain', text);
    return el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }, [sel, text]);

  // 1. rows
  let {ctx, p} = await fresh();
  const R = await p.evaluate(() => RELAY.rows);
  check('every site row is drawn from rows', R.sites.length === csv('sites.csv') && R.sites.every(s => s.id && s.name && s.mark && s.about), R.sites);
  check('a site with a link has an https address', R.sites.every(s => !s.open_url || /^https:\/\//.test(s.open_url)) && R.sites.every(s => !s.prefill_url || (s.prefill_url.includes('{q}') && +s.prefill_max > 0)));
  check('exactly one default look', R.looks.filter(l => l.default === 'yes').length === 1 && R.looks.length === csv('looks.csv'));
  check('each look has its steps', ['card:pick', 'card:ask', 'card:ask_local', 'card:back', 'card:done', 'baton:go', 'baton:go_local', 'baton:wait', 'baton:done'].every(k => R.steps.some(s => s.look + ':' + s.key === k && s.title && s.say)));
  check('messages rows carry every recovery hint', R.messages.length === csv('messages.csv') && ['self_paste', 'truncated', 'empty_plan', 'too_big', 'clip_private', 'said_copy_fail', 'reopen_site'].every(id => R.messages.some(m => m.id === id && m.say)));
  check('the studio task has its words', (t => t && t.expect === 'json' && t.lead && t.tail && t.bad_say && +t.timeout_min >= 5)(R.tasks.find(t => t.id === 'studio-ask')));
  check('where rows are bare host names', R.where.every(w => w.host && !/[/:]/.test(w.host)));
  check('the relay provider row is ready', await p.evaluate(() => (r => r && r.status === 'ready' && r.api === 'relay' && r.key === 'no')(BYOM.providers.find(x => x.id === 'relay'))));

  // 2. where it's offered
  check('no offer on a plain file', !(await p.isVisible('#relayoffer')));
  check('offered on the demo sites (case-insensitive)', await p.evaluate(() => ['freewilliam-derpybase-sandbox.hf.space', 'Free-William.GitHub.IO', 'preview.derpybase.org'].every(h => RELAY.offered({hostname: h, search: ''})) && !RELAY.offered({hostname: 'example.com', search: ''})));
  check('linkFor types a short question in', await p.evaluate(() => { const s = RELAY.sites.find(x => x.id === 'chatgpt'); return RELAY.linkFor(s, 'hi there') === s.prefill_url.replace('{q}', 'hi%20there'); }));
  check('linkFor opens plain when too long, URL-expanded, non-https, or not supported', await p.evaluate(() => { const c = RELAY.sites.find(x => x.id === 'chatgpt'), g = RELAY.sites.find(x => x.id === 'gemini'), o = RELAY.sites.find(x => x.id === 'other');
    return RELAY.linkFor(c, 'x'.repeat(+c.prefill_max + 1)) === c.open_url && RELAY.linkFor(c, ('"a": "—"\n').repeat(380)) === c.open_url && RELAY.linkFor({open_url: 'javascript:alert(1)'}, 'hi') === '' && RELAY.linkFor(g, 'hi') === g.open_url && RELAY.linkFor(o, 'hi') === ''; }));
  check('parse handles curly quotes, JSONC comments, BOM/ZWSP, <think> and string-safe commas/backticks', await p.evaluate(() => {
    const curly = '{\u201ctitle\u201d:\u201cC\u201d,\u201ctiles\u201d:[{\u201ctitle\u201d:\u201cP\u201d,\u201crows\u201d:[\u201cpayer\u201d],\u201cvals\u201d:[\u201cpmpm\u201d],\u201cviz\u201d:\u201cbars\u201d,\u201cwhy\u201d:\u201cOk\u201d}]}';
    const jsonc = '<think>{"title":"d","tiles":[]}</think>\n```jsonc\n{"title":"C", // hi\n"tiles":[{"title":"P","rows":["payer"],"vals":["pmpm"],"viz":"bars","why":"Keep [a, ] and ```json```",}]}\n```';
    const p1 = BYOM.parse(curly), p2 = BYOM.parse(jsonc);
    const pr = BYOM.check({title: 'x', tiles: [{title: 't', rows: ['payer'], vals: ['toString'], viz: 'bars', why: 'ok'}]});
    return !!(p1 && p1.tiles && p1.tiles.length === 1 && p2 && p2.tiles && p2.tiles[0].why === 'Keep [a, ] and ```json```' && pr.held.some(h => h.gate === 'reach'));
  }));
  check('parse preserves literal <think> inside JSON strings across plain, fenced, leading-thought and curly replies', await p.evaluate(() => {
    const note = 'Retain <think>forecast</think> in this note';
    const obj = {title: 'T', tiles: [{title: 'P', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: note}]};
    const raw = JSON.stringify(obj);
    const fenced = '```json\n' + raw + '\n```';
    const lead = '<think>{"title":"draft","tiles":[{"title":"bad","rows":["payer"],"vals":["pmpm"],"viz":"bars","why":"old"}]}</think>\n' + raw;
    const leadFenced = 'Here is a 5" chart:\n<think>{"title":"draft","tiles":[]}</think>\n```json\n' + raw + '\n```';
    const escaped = JSON.stringify({title: 'T', tiles: [{title: 'P', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'Say "hi" } <think>forecast</think> ok'}]});
    const curly = '{\u201ctitle\u201d:\u201cC\u201d,\u201ctiles\u201d:[{\u201ctitle\u201d:\u201cP\u201d,\u201crows\u201d:[\u201cpayer\u201d],\u201cvals\u201d:[\u201cpmpm\u201d],\u201cviz\u201d:\u201cbars\u201d,\u201cwhy\u201d:\u201c' + note + '\u201d}]}';
    return [raw, fenced, lead, leadFenced, curly].every(s => { const o = BYOM.parse(s); return o && o.tiles && o.tiles[0].why === note; })
      && BYOM.parse(escaped).tiles[0].why === 'Say "hi" } <think>forecast</think> ok';
  }));
  check('parse rejects discarded, unclosed, nested, inline-code, and orphan </think> drafts while preserving literal tags in thoughts', await p.evaluate(() => {
    const draft = JSON.stringify({title: 'Draft', tiles: [{title: 'P', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'draft'}]});
    const fin = JSON.stringify({title: 'Final', tiles: [{title: 'P', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'final'}]});
    const litOpen = JSON.stringify({title: 'Lit', tiles: [{title: 'P', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'Show <think> tag'}]});
    const draftOpen = JSON.stringify({title: 'Draft', tiles: [{title: 'P', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: '<think>'}]});
    const alone = BYOM.parse('<think>' + draft + '</think>');
    const withNote = BYOM.parse('<think>' + draft + '</think>\nNo final plan.');
    const unclosed = BYOM.parse('<think>' + draft);
    const nested = BYOM.parse('<think>consider <think>example</think> ' + draft + '</think>');
    const nestedUnclosed = BYOM.parse('<think>consider <think>example</think> ' + draft);
    const nestedFollowed = BYOM.parse('<think>consider <think>example</think> ' + draft + '</think>\n' + fin);
    const followed = BYOM.parse('<think>' + draft + '</think>\n' + fin);
    const trailingUnclosed = BYOM.parse(fin + '\n<think>' + draft);
    const litUnclosed = BYOM.parse(litOpen);
    const codeCloseDraft = BYOM.parse('<think>example: `</think>`\n' + draft + '\n</think>');
    const codeCloseFollowed = BYOM.parse('<think>example: `</think>`\n' + draft + '\n</think>\n' + fin);
    const jsonOpenFollowed = BYOM.parse('<think>' + draftOpen + '</think>\n' + fin);
    const fencedCloseDraft = BYOM.parse('<think>\n```\n</think>\n```\n' + draft + '\n</think>');
    const orphanCloseDraft = BYOM.parse('<think>do not emit </think> yet\n' + draft + '\n</think>');
    const outsideCodeOpen = BYOM.parse('Note: avoid `<think>` tags.\n' + fin);
    return alone === null && withNote === null && unclosed === null && nested === null && nestedUnclosed === null
      && codeCloseDraft === null && fencedCloseDraft === null && orphanCloseDraft === null
      && !!(nestedFollowed && nestedFollowed.tiles && nestedFollowed.tiles[0].why === 'final')
      && !!(followed && followed.tiles && followed.tiles[0].why === 'final')
      && !!(trailingUnclosed && trailingUnclosed.tiles && trailingUnclosed.tiles[0].why === 'final')
      && !!(litUnclosed && litUnclosed.tiles && litUnclosed.tiles[0].why === 'Show <think> tag')
      && !!(codeCloseFollowed && codeCloseFollowed.tiles && codeCloseFollowed.tiles[0].why === 'final')
      && !!(jsonOpenFollowed && jsonOpenFollowed.tiles && jsonOpenFollowed.tiles[0].why === 'final')
      && !!(outsideCodeOpen && outsideCodeOpen.tiles && outsideCodeOpen.tiles[0].why === 'final');
  }));
  await ctx.close();

  ({ctx, p} = await fresh('?relay=1'));
  check('offered with ?relay=1', await p.isVisible('#relayoffer'));
  await p.click('#relayoffer');
  check('one press makes your own AI the planner', await p.evaluate(() => BYOM.cfg().provider) === 'relay');
  check('the offer steps aside once chosen', !(await p.isVisible('#relayoffer')));
  check('the picker dot says relay', await p.evaluate(() => document.getElementById('aiwho').dataset.kind) === 'relay');
  await p.click('#aiwho');
  check('the picker offers both looks', (await p.$$eval('input[name=ai_look]', xs => xs.map(x => x.value))).join() === R.looks.map(l => l.id).join());
  check('the picker has no address, key or Test', !(await p.$('#ai_u')) && !(await p.$('#ai_k')) && !(await p.$('#ai_t')));
  check('the picker says nothing is sent by the page', /Nothing is sent by this page/.test(await p.textContent('#aipop')));
  await p.click('#ai_ok');

  // 3. look 1: three steps
  await startAsk(p, 'cost by payer'); await p.waitForTimeout(400);
  const box = await p.evaluate(() => { const r = document.querySelector('.relay').getBoundingClientRect(); return {left: r.left, right: r.right, w: innerWidth, look: document.querySelector('.relay').className}; });
  check('card look by default', /relay-card/.test(box.look), box);
  check('the panel sits on the right and leaves the board visible', box.left > box.w / 2 && box.right <= box.w, box);
  check('step 1 is the one to do', await p.evaluate(() => document.querySelector('.relay-step.is-now').dataset.step) === 'pick');
  check('every site is a button', (await p.$$eval('.relay .relay-site', bs => bs.map(x => x.dataset.site))).join() === R.sites.slice().sort((a, b) => a.order - b.order).map(s => s.id).join());
  check('the ask button says who it waits on', /Waiting for your AI/.test(await p.textContent('#askbtn')));
  await p.click('.relay-site[data-site=chatgpt]');
  await p.waitForSelector('.relay.at-ask');
  const opened = await p.evaluate(() => window.__opened);
  check('your AI opens in a new tab', opened.length === 1 && opened[0].startsWith('https://chatgpt.com/'), opened);
  const clip = await p.evaluate(() => navigator.clipboard.readText()).catch(e => 'ERR ' + e.message);
  check('the question is copied', clip.includes('My question: cost by payer') && clip.includes('one code block'), clip.slice(0, 200));
  check('the question carries field ids, never data rows', clip.includes('pmpm |') && !/\b\d{4}-\d{2}-\d{2}\b/.test(clip), clip.slice(0, 200));
  const tooLong = clip.length > +R.sites.find(s => s.id === 'chatgpt').prefill_max;
  check('typed in only when it fits', tooLong ? opened[0] === 'https://chatgpt.com/' : opened[0].includes('?q='), {len: clip.length, url: opened[0].slice(0, 60)});
  check('step 1 ticks off and step 3 waits', await p.evaluate(() => document.querySelector('[data-step=pick]').classList.contains('is-done') && document.querySelector('[data-step=back]').classList.contains('is-now')));
  check('the site is remembered', await p.evaluate(() => RELAY.prefs().site) === 'chatgpt');
  // a wrong paste: refused in the panel, nothing built
  const before = await titles(p);
  await p.fill('.relay-in', clip);
  await p.waitForFunction(() => /question you copied/.test(document.querySelector('.relay-status').textContent));
  check('pasting the outgoing prompt back is refused in the panel', await p.isVisible('.relay') && (await titles(p)).join() === before.join());
  await p.fill('.relay-in', '{"title": "Empty", "tiles": []}');
  await p.waitForFunction(() => /empty plan/.test(document.querySelector('.relay-status').textContent));
  check('an empty plan with no refusals stays in the panel', await p.isVisible('.relay') && (await titles(p)).join() === before.join());
  await p.fill('.relay-in', 'Sure, I can help with that! What would you like to see?');
  await p.waitForFunction(() => /Copy button/.test(document.querySelector('.relay-status').textContent));
  check('an answer that is not a plan is refused in the panel', await p.isVisible('.relay') && (await titles(p)).join() === before.join());
  check('the refusal says what to do', /Copy button/.test(await p.textContent('.relay-status')));
  // the real answer, in chat prose and a code block
  await p.fill('.relay-in', CHATTY);
  await settle(p);
  const t1 = await titles(p);
  check('the chat answer builds its tile', t1.includes('PMPM by payer'), t1);
  check('the gates still hold an invented field', !t1.includes('Made-up field') && /reach gate/.test(await logText(p)), t1);
  check('the log names your own AI and the site', /Your own AI chat \(ChatGPT\)/.test(await logText(p)), (await logText(p)).slice(0, 300));
  check('nothing was fetched', p.fetched === 0, p.fetched);
  check('the ask button comes back', !(/Waiting/.test(await p.textContent('#askbtn'))));
  await ctx.close();

  // 4. look 2: one button, Ctrl+V anywhere
  ({ctx, p} = await fresh());
  await p.evaluate(() => { BYOM.save(Object.assign(BYOM.cfg(), {provider: 'relay'})); RELAY.setPrefs({look: 'baton', site: 'claude'}); });
  await startAsk(p, 'cost by payer');
  const pill = await p.evaluate(() => { const r = document.querySelector('.relay').getBoundingClientRect(); return {cls: document.querySelector('.relay').className, bottom: innerHeight - r.bottom, right: innerWidth - r.right, h: r.height, label: document.querySelector('.relay-go').textContent}; });
  check('baton look is a small pill in the corner', /relay-baton/.test(pill.cls) && pill.bottom < 40 && pill.right < 40 && pill.h < 90, pill);
  check('one press names the remembered AI', /Ask Claude/.test(pill.label), pill);
  await p.click('.relay-go');
  await p.waitForSelector('.relay.at-ask');
  check('it opened Claude', (await p.evaluate(() => window.__opened))[0].startsWith('https://claude.ai/'));
  check('the pill says what to do next', /Ctrl\+V anywhere/.test(await p.textContent('.relay')));
  const keep = await realPaste(p, '#askq', CHATTY);
  check('a paste into the ask box stays the visitor\'s', keep === true && await p.isVisible('.relay'));
  await realPaste(p, null, JSON.stringify(GOOD));
  await settle(p);
  check('Ctrl+V anywhere builds through the gates', (await titles(p)).includes('PMPM by payer') && /Your own AI chat \(Claude\)/.test(await logText(p)));
  // the other AIs from the menu
  await startAsk(p, 'claims by status');
  await p.click('.relay-more');
  check('the menu lists every AI', (await p.$$eval('.relay-menu .relay-site', bs => bs.length)) === R.sites.length);
  await p.click('.relay-menu .relay-site[data-site=gemini]'); await p.waitForSelector('.relay.at-ask');
  check('Gemini opens plain (it takes no typed-in question)', (await p.evaluate(() => window.__opened)).slice(-1)[0] === 'https://gemini.google.com/app', await p.evaluate(() => window.__opened));
  const revealed = await p.evaluate(async () => {
    const orig = navigator.clipboard && navigator.clipboard.readText;
    if (navigator.clipboard) navigator.clipboard.readText = () => Promise.reject(new Error('denied'));
    document.querySelector('.relay-paste').click();
    await new Promise(r => setTimeout(r, 30));
    const ta = document.querySelector('textarea.relay-in');
    const vis = !!(ta && !ta.classList.contains('relay-hidden'));
    if (navigator.clipboard && orig) navigator.clipboard.readText = orig;
    return vis;
  });
  check('baton reveals a visible paste box when clipboard read is denied', revealed);
  const oneDialog = await p.evaluate(() => {
    const p1 = RELAY.ask({task: 'studio-ask', system: 's', user: 'q1'}).catch(() => {});
    const p2 = RELAY.ask({task: 'studio-ask', system: 's', user: 'q2'}).catch(() => {});
    const n = document.querySelectorAll('.relay').length;
    document.querySelectorAll('.relay-x').forEach(b => b.click());
    return Promise.all([p1, p2]).then(() => n === 1);
  });
  check('a second RELAY.ask cleans up the prior dialog with no leak', oneDialog);
  await startAsk(p, 'claims by status');
  // 5. stop: the close button and Esc
  const t2 = await titles(p);
  await p.click('.relay .relay-x');
  await p.waitForFunction(() => !document.querySelector('.relay') && !document.querySelector('#askbtn.byom-busy'));
  check('the close button stops with nothing built', (await titles(p)).join() === t2.join());
  // a person carrying the question gets minutes, not a model's seconds
  await p.evaluate(() => { BYOM.limits.chosen = 50; });
  await startAsk(p, 'cost by payer'); await p.waitForTimeout(600);
  check('a person carrying it is not timed out like a model', await p.isVisible('.relay') && await p.evaluate(() => RELAY.limit('studio-ask') >= 5 * 60000));
  await p.keyboard.press('Escape');
  await p.waitForFunction(() => !document.querySelector('.relay') && !document.querySelector('#askbtn.byom-busy'));
  check('Esc stops with nothing built', (await titles(p)).join() === t2.join());
  await ctx.close();

  // 6. reduced motion
  ({ctx, p} = await fresh('', {reducedMotion: 'reduce'}));
  await p.evaluate(() => BYOM.save(Object.assign(BYOM.cfg(), {provider: 'relay'})));
  await startAsk(p, 'cost by payer');
  check('reduced motion: no animation', await p.evaluate(() => getComputedStyle(document.querySelector('.relay')).animationName) === 'none');
  await ctx.close();

  check('no page errors', !errs.length, errs);
  await b.close();
  console.log(failed.length ? `${failed.length} of ${n} checks FAILED` : `relay: all ${n} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
