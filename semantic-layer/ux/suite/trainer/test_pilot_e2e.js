// End to end, nothing mocked: the sandbox gateway (modules/sandbox-mcp/space/gateway.py --no-model) serves Studio,
// an MCP conversation (as any cloud AI would hold) opens a pilot and sends steps, a browser tab opened on the link
// plays them on the real controls, and the conversation reads back what happened.
//   node test_pilot_e2e.js        (needs playwright and python3; CHROME=/path/to/chrome to use that browser)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const ROOT = path.resolve(__dirname, '../../../..');
const PORT = 17000 + Math.floor(Math.random() * 2000);
const BASE = 'http://127.0.0.1:' + PORT;
let fails = 0; const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function rpc(sid, method, params) {
  const r = await fetch(BASE + '/mcp', { method: 'POST', headers: Object.assign({ 'Content-Type': 'application/json', Accept: 'application/json' }, sid ? { 'Mcp-Session-Id': sid } : {}), body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }) });
  return { sid: r.headers.get('mcp-session-id'), body: await r.json() };
}
async function tool(sid, name, args) { const r = await rpc(sid, 'tools/call', { name, arguments: args || {} }); const x = r.body.result; return x.isError ? { error: x.content[0].text } : x.structuredContent.result; }

(async () => {
  const gw = spawn('python3', [path.join(ROOT, 'modules/sandbox-mcp/space/gateway.py'), '--no-model', '--port', String(PORT)], { stdio: ['ignore', 'pipe', 'pipe'] });
  let up = false; for (let i = 0; i < 50 && !up; i++) { await sleep(200); try { up = (await fetch(BASE + '/suite/suite.html')).ok; } catch (e) { } }
  ok(up, 'the gateway serves the suite');
  const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  try {
    const init = await rpc(null, 'initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'e2e', version: '0' } });
    const sid = init.sid; await rpc(sid, 'notifications/initialized');
    const o = await tool(sid, 'pilot_open', {});
    ok(/^[A-Z2-9]{3}-[A-Z2-9]{3}$/.test(o.code), 'pilot_open gives a code (' + o.code + ')');
    const link = BASE + '/suite/suite.html?pilot=' + o.code + '&ds=school&viz=line&look=desk';
    const p = await b.newPage({ viewport: { width: 1440, height: 900 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto(link); await sleep(2500);
    let r = await tool(sid, 'pilot_read', { code: o.code });
    ok(r.watching === 'yes' && r.tab && r.tab.dataset === 'school', 'pilot_read: the person is watching, on the school dataset');
    ok(r.tab && r.tab.fields.some(f => /^students:measure:/.test(f)), 'pilot_read lists the tab\'s fields for the AI');
    const s = await tool(sid, 'pilot_send', { code: o.code, from: 'E2E agent', say: 'Students by subject, only English', steps: [{ verb: 'show_view', viz: 'bar' }, { verb: 'put_field', field: 'students', shelf: 'y' }, { verb: 'put_field', field: 'subject', shelf: 'x' }, { verb: 'filter_to', field: 'subject', value: 'English' }] });
    ok(s.sent === 1, 'pilot_send queued the steps');
    for (let i = 0; i < 80; i++) { await sleep(250); r = await tool(sid, 'pilot_read', { code: o.code }); if (r.reports.length) break; }
    const rep = r.reports[0] || {};
    ok(rep.done && rep.steps.length === 4 && rep.steps.every(x => x.ok), 'the tab played all four steps and reported back');
    const st = await p.evaluate(() => ({ viz: SUITE_APP.st.viz, enc: SUITE_APP.st.enc, filters: SUITE_APP.st.filters }));
    ok(st.viz === 'bar' && st.enc.y === 'students' && st.enc.x === 'subject' && JSON.stringify(st.filters) === JSON.stringify([['in', 'subject', ['English']]]), 'the watched tab shows it');
    ok(await p.evaluate(() => TRAINER.cur().steps.every(x => x.moves.every(m => m.how === 'ui'))), 'every move went through the real controls');
    const bad = await tool(sid, 'pilot_send', { code: o.code, steps: [{ verb: 'run_sql', sql: 'drop table' }] });
    ok(bad.error && /unknown verb/.test(bad.error), 'a verb that is not a person\'s step is refused at the door');
    const other = await rpc(null, 'initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'x', version: '0' } });
    const steal = await tool(other.sid, 'pilot_send', { code: o.code, steps: [{ verb: 'clear_filters' }] });
    ok(steal.error && /Only the conversation/.test(steal.error), 'another conversation cannot drive the tab');
    // the tab-first door: a code from the coach's Pilot tab, joined by a conversation
    const p2 = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await p2.goto(BASE + '/suite/suite.html?ds=school&viz=line&look=desk'); await sleep(1200);
    await p2.evaluate(() => TRAINER.coach.tab('pilot')); await sleep(200);
    await p2.click('#coach .tr-door button:has-text("Let my AI pilot this tab")'); await sleep(800);
    const code2 = await p2.evaluate(() => new URL(location.href).searchParams.get('pilot'));
    ok(/^[A-Z2-9]{3}-[A-Z2-9]{3}$/.test(code2 || ''), 'the tab got its own code (' + code2 + ')');
    const j = await tool(other.sid, 'pilot_join', { code: code2 });
    ok(j.joined, 'a conversation joins the tab\'s code');
    await tool(other.sid, 'pilot_send', { code: code2, steps: [{ verb: 'show_view', viz: 'scatter' }] });
    for (let i = 0; i < 40; i++) { await sleep(250); if (await p2.evaluate(() => SUITE_APP.st.viz) === 'scatter') break; }
    ok(await p2.evaluate(() => SUITE_APP.st.viz) === 'scatter', 'its step played in that tab');
    ok(errs.length === 0, 'no page errors (' + errs.join(' | ') + ')');
    await p.screenshot({ path: path.join(__dirname, '..', '..', '..', '..', '_build', 'pilot-e2e.png') }).catch(() => { });
  } finally { await b.close(); gw.kill(); }
  console.log(fails ? fails + ' FAILED' : 'all passed'); process.exit(fails);
})();
