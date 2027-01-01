// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Studio link end to end: the real gateway (modules/sandbox-mcp/space/gateway.py --no-model) serves Studio and /mcp;
// a real browser opens Studio and presses Connect; an MCP client (plain HTTP, as Claude's connector sends it) uses the
// pairing code to look, plan and change the board. Checks:
//  - the offer shows only where /link is served; the panel shows a code, the connector address and the message;
//  - studio_look reads the page's board and how a plan must look (field ids, no data rows);
//  - studio_plan builds through the gates in front of the visitor and the result comes back (built and held);
//  - studio_do say / remove_tile / clear_board change only that page; an unknown action or code is refused;
//  - the page side refuses a foreign Origin, a wrong token, and works only with its own token;
//  - Disconnect ends the code.
// Run: node relay/test_link.js   (starts and stops the gateway itself; needs Python 3 and Playwright)
'use strict';
const path = require('path'), {spawn} = require('child_process'), http = require('http');
let chromium; try { ({chromium} = require('playwright')); } catch (e) { console.log('SKIP: Playwright is not installed'); process.exit(0); }
const ROOT = path.resolve(__dirname, '..', '..', '..'), PORT = 7800 + Math.floor(Math.random() * 150), BASE = `http://127.0.0.1:${PORT}`;
let n = 0; const failed = [];
const check = (name, cond, extra) => { n++; if (!cond) { failed.push(name); console.log('FAIL', name, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ''); } };
const req = (p, body, headers) => new Promise((res, rej) => {
  const data = JSON.stringify(body || {});
  const r = http.request(BASE + p, {method: 'POST', headers: Object.assign({'content-type': 'application/json', 'content-length': Buffer.byteLength(data)}, headers || {})}, rs => {
    let b = ''; rs.on('data', d => b += d); rs.on('end', () => { let j = null; try { j = JSON.parse(b); } catch (e) {} res({status: rs.statusCode, headers: rs.headers, body: j}); }); });
  r.on('error', rej); r.end(data); });
let sid = null, rid = 0;
const mcp = async (method, params) => { const r = await req('/mcp', {jsonrpc: '2.0', id: ++rid, method, params: params || {}}, sid ? {'mcp-session-id': sid} : {}); if (r.headers['mcp-session-id']) sid = r.headers['mcp-session-id']; return r.body; };
const tool = async (name, args) => { const r = await mcp('tools/call', {name, arguments: args}); const t = r.result.content[0].text; return {err: r.result.isError, text: t, out: r.result.isError ? null : JSON.parse(t)}; };
const GOOD = {title: 'Where the money goes', tiles: [
  {title: 'PMPM by payer', rows: ['payer'], vals: ['pmpm'], viz: 'bars', why: 'PMPM is the approved headline cost.'},
  {title: 'Made-up field', rows: ['payer'], vals: ['not_a_field'], viz: 'bars', why: 'An invented id the reach gate must hold.'}]};
const until = async (f, ms) => { const end = Date.now() + (ms || 30000); while (Date.now() < end){ const v = await f(); if (v) return v; await new Promise(r => setTimeout(r, 300)); } return null; };

(async () => {
  const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
  const gw = spawn(PY, ['-u', path.join(ROOT, 'modules/sandbox-mcp/space/gateway.py'), '--no-model', '--port', String(PORT)], {stdio: ['ignore', 'pipe', 'pipe']});
  let up = false; gw.stdout.on('data', d => { if (/on port/.test(String(d))) up = true; }); gw.stderr.on('data', d => process.stderr.write(d));
  await until(() => up, 15000);
  const b = await chromium.launch(process.env.PLAYWRIGHT_CHROME ? {executablePath: process.env.PLAYWRIGHT_CHROME} : {}), errs = [];
  try {
    const ctx = await b.newContext({viewport: {width: 1440, height: 1000}}); await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], {origin: BASE});
    const p = await ctx.newPage(); p.on('pageerror', e => errs.push(e.message));
    await p.goto(BASE + '/studio.html#dash'); await p.waitForFunction(() => window.BYOM && window.LINK && window.DViz);
    check('no offer without ?link=1 on a host with no link row', !(await p.$('#linkoffer')));
    check('linkable rows: the Space yes, Pages no, a file no', await p.evaluate(() => LINK.linkable({protocol: 'https:', hostname: 'freewilliam-derpybase-sandbox.hf.space', search: ''}) && !LINK.linkable({protocol: 'https:', hostname: 'free-william.github.io', search: ''}) && !LINK.linkable({protocol: 'file:', hostname: '', search: '?link=1'})));
    await p.goto(BASE + '/studio.html?link=1#dash'); await p.waitForFunction(() => window.BYOM && window.LINK && window.DViz);
    await p.evaluate(() => { const w = document.getElementById('welcome'); w && w.remove(); AG.speed = 8; });
    check('the offer shows where /link is served', await p.isVisible('#linkoffer'));
    await p.click('#linkoffer'); await p.waitForSelector('.relay-pair .link-code');
    const code = (await p.textContent('.link-code')).trim();
    check('a readable pairing code', /^[2-9A-HJKMNP-Z]{4}-[2-9A-HJKMNP-Z]{4}$/.test(code), code);
    check('initial connect keeps string look id (not click event)', await p.evaluate(() => LINK.look === 'card'));
    check('the panel names the connector address', (await p.textContent('.link-url')).trim() === BASE + '/mcp');
    check('the message carries the code', (await p.textContent('.link-msg')).includes(code));
    const panel = await p.evaluate(() => { const r = document.querySelector('.relay-pair').getBoundingClientRect(); return {left: r.left, w: innerWidth}; });
    check('the panel sits on the right', panel.left > panel.w / 2, panel);
    const look2 = await p.evaluate(() => { const el = document.querySelector('.relay-pair'), cs = getComputedStyle(el), h = getComputedStyle(el.querySelector('.relay-steps p')); return {bg: cs.backgroundColor, under: h.textDecorationLine}; });
    check('the panel is a solid card, not link-styled text over the board', look2.bg !== 'rgba(0, 0, 0, 0)' && look2.bg !== 'transparent' && look2.under === 'none', look2);

    await mcp('initialize');
    const names = (await mcp('tools/list')).result.tools.map(t => t.name);
    check('the studio tools are listed', ['studio_look', 'studio_plan', 'studio_do'].every(x => names.includes(x)), names);
    const look = await until(async () => { const r = await tool('studio_look', {code}); return r.out && r.out.page ? r : null; }, 10000);
    check('studio_look reads the page', look && Array.isArray(look.out.page.board) && look.out.page.how_to_plan.includes('pmpm |'), look && look.text.slice(0, 300));
    check('studio_look lists the actions from rows', look && look.out.actions.map(a => a.action).join() === require('fs').readFileSync(path.join(ROOT, 'modules/sandbox-mcp/rows/studio_actions.csv'), 'utf8').trim().split('\n').slice(1).map(l => l.split(',')[0]).join());
    check('a lower-case code without the dash still works', !(await tool('studio_look', {code: code.toLowerCase().replace('-', '')})).err);
    check('an unknown code is refused', (await tool('studio_look', {code: 'ZZZZ-ZZZZ'})).err);
    const before = look.out.page.board.length;

    const sent = await tool('studio_plan', {code, plan: GOOD, ask: 'where does the money go'});
    check('studio_plan is accepted', !sent.err && sent.out.sent === 'plan', sent.text);
    const after = await until(async () => { const r = await tool('studio_look', {code}); return r.out.your_last_results.length ? r : null; }, 60000);
    const res = after && after.out.your_last_results.slice(-1)[0];
    check('the result comes back: the good tile built', res && res.built.includes('PMPM by payer'), res);
    check('the gates still hold an invented field', res && res.held.some(h => h.gate === 'reach') && !res.built.includes('Made-up field'), res);
    check('the board now shows it to the AI', after && after.out.page.board.length === before + 1 && after.out.page.board.includes('PMPM by payer'), after && after.out.page.board);
    check('the visitor saw it built (the log names your own AI)', /your own AI \(through the sandbox connector\)/.test(await p.evaluate(() => document.getElementById('agentlog').innerText)));

    await tool('studio_do', {code, action: 'say', text: 'Hello from your AI'});
    await until(async () => (await p.textContent('.link-log')).includes('Hello from your AI'), 10000);
    check('say shows on the page', (await p.textContent('.link-log')).includes('Your AI says: Hello from your AI'));
    const result = async (sent) => until(async () => { const r = await tool('studio_look', {code}); const x = r.out.your_last_results.slice(-1)[0]; return x && x.id === sent.out.id ? x : null; }, 15000);
    const tileOf = async t => (await tool('studio_look', {code})).out.page.tiles.find(x => x.title === t);
    check('studio_look shows each tile: chart, fields, layers', (await tileOf('PMPM by payer')).chart === 'bars' && (await tileOf('PMPM by payer')).layers.length >= 1);
    check('studio_look lists charts, filters and focus fields', await (async () => { const pg = (await tool('studio_look', {code})).out.page; return pg.charts.includes('pie') && pg.filters.some(f => f.id === 'f_mature') && pg.focus_fields.some(f => f.id === 'payer') && !pg.focus_fields.some(f => f.id === 'dx'); })());
    let r1 = await result(await tool('studio_do', {code, action: 'change_chart', tile: 'PMPM by payer', viz: 'table'}));
    check('change_chart redraws the tile', r1 && r1.done && (await tileOf('PMPM by payer')).chart === 'table', r1);
    check('the changed tile glows', await p.evaluate(() => !!document.querySelector('#tiles .tile.link-glow')));
    r1 = await result(await tool('studio_do', {code, action: 'change_chart', tile: 'PMPM by payer', viz: 'radar'}));
    check('a chart Studio does not draw is refused with the list', r1 && r1.done === false && r1.charts.includes('bars'), r1);
    r1 = await result(await tool('studio_do', {code, action: 'change_chart', tile: 'PMPM by payer', viz: 'pie'}));
    check("a chart the chart menu won't draw for these fields is refused with its reason (no donut of a ratio)", r1 && r1.done === false && /won't draw/.test(r1.why) && (await tileOf('PMPM by payer')).chart === 'table', r1);
    r1 = await result(await tool('studio_do', {code, action: 'filter_tile', tile: 'pmpm by payer', filter: 'f_paid_only'}));
    check('filter_tile switches a filter on (title matched without case)', r1 && r1.done && r1.on === true && (await tileOf('PMPM by payer')).filters.includes('f_paid_only'), r1);
    r1 = await result(await tool('studio_do', {code, action: 'filter_tile', tile: 'PMPM by payer', filter: 'f_paid_only'}));
    check('and off again', r1 && r1.on === false && !(await tileOf('PMPM by payer')).filters.includes('f_paid_only'), r1);
    r1 = await result(await tool('studio_do', {code, action: 'filter_tile', tile: 'PMPM by payer', filter: 'f_made_up'}));
    check('an unknown filter is refused', r1 && r1.done === false, r1);
    r1 = await result(await tool('studio_do', {code, action: 'focus_board', field: 'payer', value: 'Heronwood Advantage'}));
    check('focus_board cross-filters the board (payer by name)', r1 && r1.done && await p.evaluate(() => state.dashFocus && state.dashFocus.value === 'HW' && /Cross-filter/.test(document.getElementById('dashfocus').innerText)), r1);
    check('studio_look reports the focus', JSON.stringify((await tool('studio_look', {code})).out.page.focus) === JSON.stringify({field: 'payer', value: 'Heronwood Advantage'}));
    r1 = await result(await tool('studio_do', {code, action: 'focus_board', field: 'payer', value: 'Nobody Mutual'}));
    check('a value no member has is refused', r1 && r1.done === false && /No member/.test(r1.why), r1);
    r1 = await result(await tool('studio_do', {code, action: 'focus_board', field: 'dx', value: 'E11'}));
    check('a field the board cannot focus on is refused', r1 && r1.done === false, r1);
    r1 = await result(await tool('studio_do', {code, action: 'clear_focus'}));
    check('clear_focus takes it off', r1 && r1.done && await p.evaluate(() => !state.dashFocus));
    // the second look
    await p.evaluate(() => LINK.setLook('pill'));
    const pill = await p.evaluate(() => { const el = document.querySelector('.link-pill'); if (!el) return null; const r = el.getBoundingClientRect(); return {mid: r.left + r.width / 2, w: innerWidth, bottom: innerHeight - r.bottom, h: r.height, code: el.querySelector('.link-code').textContent, card: !!document.querySelector('.relay-pair')}; });
    check('the pill look: a small bar at the bottom centre, same code, no panel', pill && Math.abs(pill.mid - pill.w / 2) < 4 && pill.bottom < 40 && pill.h < 70 && pill.code === code && !pill.card, pill);
    await tool('studio_do', {code, action: 'say', text: 'Pill hello'});
    check('a note pops up in the pill bubble', !!(await until(async () => p.evaluate(() => { const b = document.querySelector('.link-bubble'); return b && b.classList.contains('is-on') && b.textContent.includes('Pill hello'); }), 10000)));
    await p.click('.link-cs');
    const setup = await p.evaluate(() => navigator.clipboard.readText());
    check('Copy setup copies one message with the address and the code', setup.includes(code) && setup.includes(BASE + '/mcp'), setup.slice(0, 200));
    check('the look is remembered', await p.evaluate(() => localStorage.getItem('derpy.link.look')) === 'pill');
    await p.click('.link-more');
    check('Show steps brings the card back with the history', await p.evaluate(() => !!document.querySelector('.relay-pair') && !document.querySelector('.link-pill') && /Pill hello/.test(document.querySelector('.link-log').innerText)));
    // a page can't inject markup through a plan title
    await result(await tool('studio_plan', {code, plan: {title: '<img src=x onerror="window.__x=1">', tiles: [{title: '<img src=x onerror="window.__x=1">', rows: ['payer'], vals: ['paid'], viz: 'bars', why: 'markup test'}]}}));
    check('plan titles are shown as text, never markup', await p.evaluate(() => !window.__x && !document.querySelector('#tiles img, #agentlog img, .relay img')));
    await tool('studio_do', {code, action: 'remove_tile', tile: 'PMPM by payer'});
    const gone = await until(async () => { const r = await tool('studio_look', {code}); return !r.out.page.board.includes('PMPM by payer') ? r : null; }, 10000);
    check('remove_tile takes it off', !!gone);
    const miss = await tool('studio_do', {code, action: 'remove_tile', tile: 'No such tile'});
    const missRes = await until(async () => { const r = await tool('studio_look', {code}); const x = r.out.your_last_results.slice(-1)[0]; return x && x.id === miss.out.id ? x : null; }, 10000);
    check('a missing tile is answered, not guessed', missRes && missRes.done === false && /No tile titled/.test(missRes.why), missRes);
    await tool('studio_do', {code, action: 'clear_board'});
    check('clear_board empties it', !!(await until(async () => (await tool('studio_look', {code})).out.page.board.length === 0, 10000)));
    check('an unknown action is refused', (await tool('studio_do', {code, action: 'drop_database'})).err);
    check('remove_tile needs a tile', (await tool('studio_do', {code, action: 'remove_tile'})).err);
    check('say is capped', (await tool('studio_do', {code, action: 'say', text: 'x'.repeat(281)})).err);
    check('studio_do refuses action=plan', (await tool('studio_do', {code, action: 'plan'})).err);
    check('studio_do refuses extra unused args', (await tool('studio_do', {code, action: 'clear_board', text: 'junk'})).err);
    check('studio_do refuses whitespace-only say', (await tool('studio_do', {code, action: 'say', text: '   '})).err);

    // C111 gate-escape & parity regression checks
    r1 = await result(await tool('studio_do', {code, action: 'focus_board', field: 'payer', value: '*any*'}));
    check('focus_board refuses internal wildcard *any*', r1 && r1.done === false && await p.evaluate(() => !state.dashFocus), r1);
    r1 = await result(await tool('studio_plan', {code, plan: {title: 'Proto', tiles: [{title: 'Proto', rows: ['toString'], vals: ['constructor'], viz: 'bars', why: 'proto'}]}}));
    check('prototype keys hit reach gate, not Object.prototype', r1 && r1.held && r1.held.length === 2 && r1.held.every(h => h.gate === 'reach'), r1);
    r1 = await result(await tool('studio_plan', {code, plan: {title: 'Top 99 payers', tiles: [{title: 'Top 99 payers', rows: ['payer'], vals: ['paid'], viz: 'bars', why: 'bounds'}]}}));
    check('title_claims respects contract topN 1..50 bound', r1 && r1.built.length === 0 && r1.held.some(h => h.gate === 'size'), r1);
    r1 = await result(await tool('studio_plan', {code, plan: {title: 'Top 5 paid', tiles: [{title: 'Top 5 paid', rows: [], vals: ['paid'], viz: 'bars', why: 'no rows'}]}}));
    check('topN with empty rows is held cleanly without deadlocking AG.running', r1 && r1.built.length === 0 && r1.held.some(h => h.gate === 'claims') && await p.evaluate(() => !AG.running), r1);
    r1 = await result(await tool('studio_plan', {code, plan: {title: 'Long id', tiles: [{title: 'Long id', rows: ['payer'], vals: ['x'.repeat(420)], viz: 'bars', why: 'cap'}]}}));
    check('long held reason is truncated to link_shape cap instead of HTTP 400 blackout', r1 && r1.held && r1.held.length === 1 && r1.held[0].why.length <= 400, r1);
    // One-click first-time setup in default card look + code rotation
    await p.click('.link-fast');
    const fastSetup = await p.evaluate(() => navigator.clipboard.readText());
    check('card look offers one-click setup (address + code) and ticks steps 1-2', fastSetup.includes(code) && fastSetup.includes(BASE + '/mcp') && await p.evaluate(() => document.querySelector('[data-lstep=connector]').classList.contains('is-done') && document.querySelector('[data-lstep=tell]').classList.contains('is-done')), fastSetup.slice(0, 200));
    let trapped = false, watchCode = null, armed = true, delayed404 = false;
    await p.route('**/link/next', async route => {
      let body = null; try { body = route.request().postDataJSON(); } catch (e) {}
      if (armed && body && body.code && body.code !== code) {
        trapped = true;
        try {
          const resp = await route.fetch();
          if (watchCode && body.code === watchCode && resp.status() === 404) { await new Promise(r => setTimeout(r, 150)); delayed404 = true; }
          await route.fulfill({response: resp});
        } catch (e) {}
        return;
      }
      await route.continue();
    });
    await p.click('.link-new');
    const rotated = await until(async () => { const c = (await p.textContent('.link-code')).trim(); return c && c !== code ? c : null; }, 5000);
    check('New code rotates pairing code and revokes the old one', !!rotated && (await tool('studio_look', {code})).err && !(await until(async () => { const r = await tool('studio_look', {code: rotated}); return r.out && r.out.page ? r : null; }, 5000)).err, rotated);
    // Delayed 404 from the old /link/next long-poll must not tear down the rotated link
    const prevCode = rotated || code;
    await until(() => trapped, 5000);
    watchCode = prevCode; armed = false;
    await p.click('.link-new');
    const rotated2 = await until(async () => { const el = await p.$('.link-code'); const c = el ? (await el.textContent()).trim() : ''; return c && c !== prevCode ? c : null; }, 5000);
    await until(() => delayed404, 5000);
    await p.waitForTimeout(100);
    await p.unroute('**/link/next');
    check('delayed 404 from old long-poll does not tear down rotated link', delayed404 && !!rotated2 && await p.evaluate(c => LINK.code === c && !!document.querySelector('.link-code'), rotated2), {delayed404, rotated2});
    const activeCode = rotated2 || prevCode;

    // the page side
    check('a foreign page may not link', (await req('/link/new', {}, {origin: 'https://evil.example'})).status === 403);
    check('Sec-Fetch-Site: cross-site may not link', (await req('/link/new', {}, {'sec-fetch-site': 'cross-site'})).status === 403);
    check('text/plain is refused', (await new Promise(res => { const r = http.request(BASE + '/link/new', {method: 'POST', headers: {'content-type': 'text/plain', origin: BASE}}, rs => res(rs.statusCode)); r.end('{}'); })) === 415);
    check('a wrong token reads nothing', (await req('/link/next', {code: activeCode, token: 'nope'}, {origin: BASE})).status === 404);
    const own = (await req('/link/new', {}, {origin: BASE})).body;
    check('a page may only send the keys and sizes the shape rows allow', (await req('/link/state', {code: own.code, token: own.token, state: {orders: 'hi'}}, {origin: BASE})).status === 400);
    check('nested shape objects reject unknown keys', (await req('/link/state', {code: own.code, token: own.token, state: {focus: {field: 'payer', value: 'HW', orders: 'hi'}}}, {origin: BASE})).status === 400);
    check('a wrong token learns nothing about the shape rows', (await req('/link/state', {code: own.code, token: 'x', state: {orders: 'hi'}}, {origin: BASE})).status === 404);
    check('a wrong token can not answer for the page', (await req('/link/state', {code: activeCode, token: 'nope', state: {board: ['fake']}}, {origin: BASE})).status === 404);

    await p.click('.link-off');
    check('Disconnect closes the panel', !(await p.$('.relay-pair')));
    check('Disconnect ends the code', !!(await until(async () => (await tool('studio_look', {code: activeCode})).err, 5000)));
    check('no page errors', !errs.length, errs);
  } finally { await b.close(); gw.kill(); }
  console.log(failed.length ? `${failed.length} of ${n} checks FAILED` : `link: all ${n} checks passed`);
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.stack); process.exit(1); });
