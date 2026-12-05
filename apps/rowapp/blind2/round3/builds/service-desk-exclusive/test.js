// Playwright checks for Northgate Service Desk: flows, the gate's holds, history, time travel, persistence, parity.
// Run: node test.js   (rebuilds out/app.html first with python3 build.py)
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
execFileSync('python3', [path.join(__dirname, 'build.py')], { stdio: 'inherit' });
const URL = 'file://' + path.join(__dirname, 'out', 'app.html');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) { pass++; console.log('  ok   ' + m) } else { fail++; console.log('  FAIL ' + m) } };

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 950 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) });
  await page.goto(URL);
  const ent = id => page.evaluate(id => { const e = window.rowappState().ents[id]; return e ? Object.fromEntries(Object.entries(e).filter(([k]) => k !== '_meta')) : null }, id);
  const goto = v => page.click(`nav button[data-v=${v}]`);
  const toast = async () => (await page.textContent('#toast')).trim();
  const openTicket = async (kind, id) => { await goto('tickets'); await page.click(`button[data-k=${kind}]`); if (kind === 'incident') await page.click('button[data-iv=all]'); await page.fill('#q', id.split(':')[1]); await page.click(`tr[data-r="${id}"]`); await page.waitForSelector('#ws.open'); };
  const closeWs = async () => { await page.keyboard.press('Escape'); };
  const holdsCount = () => page.evaluate(() => window.northgate.DATA.holds.length);

  console.log('Dashboard and navigation');
  ok((await page.title()) === 'Northgate Service Desk', 'title comes from app.csv');
  const main = await page.textContent('main');
  ok(main.includes('Open incidents') && main.includes('SLA breached'), 'dashboard KPIs render');
  ok(main.includes('Most urgent open incidents') && await page.locator('main tr.click').count() > 0, 'dashboard lists urgent incidents');
  for (const v of ['tickets', 'new', 'cmdb', 'kb', 'exceptions', 'audit', 'rules', 'dashboard']) {
    await goto(v);
    ok((await page.locator('main h1').count()) === 1, `view ${v} renders`);
  }
  const py = require('./out/computed.json');
  const diffs = await page.evaluate(py => { const S = window.rowappState(); const out = []; let n = 0;
    for (const [id, f] of Object.entries(py)) for (const [k, v] of Object.entries(f)) { n++; const b = S.ents[id] && S.ents[id][k];
      const same = (typeof v === 'number' || typeof b === 'number') ? Math.abs(Number(v) - Number(b)) < 1e-6 : String(v) === String(b);
      if (!same) out.push(id + '.' + k + ' py=' + v + ' js=' + b) } return { n, out } }, py);
  ok(diffs.out.length === 0 && diffs.n > 300, `browser and Python agree on all ${diffs.n} computed values` + (diffs.out.length ? ': ' + diffs.out.slice(0, 5).join('; ') : ''));

  console.log('Tickets, views and computed fields');
  await goto('tickets');
  const nOpen = await page.locator('tbody tr.click').count();
  ok(nOpen > 5, `open incidents view lists ${nOpen} tickets`);
  await page.click('button[data-iv=breach]');
  const nBreach = await page.locator('tbody tr.click').count();
  ok(nBreach > 0 && nBreach < nOpen, `SLA breached/at risk view is a subset (${nBreach})`);
  ok(await page.locator('tbody .p-bad:text("Breached"), tbody .p-amb:text("At risk")').count() > 0, 'SLA pills show');
  await page.click('button[data-iv=unassigned]');
  ok(await page.locator('tbody tr.click').count() >= 1, 'unassigned view has tickets');
  for (const k of ['request', 'change', 'problem', 'incident']) { await page.click(`button[data-k=${k}]`); ok(await page.locator('tbody tr.click').count() > 0, `${k} list shows rows`) }
  await page.click('button[data-iv=all]');
  await page.fill('#q', 'VPN');
  ok(await page.locator('tbody tr.click').count() >= 1, 'search filters by summary');
  await page.fill('#q', 'zzzz-none');
  ok((await page.textContent('main')).includes('Nothing here'), 'search with no match shows empty state');
  const pri = await page.evaluate(() => { const s = window.rowappState(); return Object.values(s.ents).filter(e => e.kind === 'incident').every(e => { const sc = e.iscore + e.uscore; return e.priority === (sc <= 2 ? 'P1' : sc === 3 ? 'P2' : sc === 4 ? 'P3' : 'P4') }) });
  ok(pri, 'priority is derived from impact and urgency for every incident');

  console.log('Create an incident and walk it through the rules');
  await goto('new');
  await page.fill('#n_short', ''); await page.click('#n_go');
  ok((await toast()).includes('HOLD-BLANK'), 'blank summary is held: ' + (await toast()).slice(0, 60));
  await page.fill('#n_short', 'Depot scanner cradle not charging');
  await page.selectOption('#n_cat', 'Hardware'); await page.selectOption('#n_imp', 'High'); await page.selectOption('#n_urg', 'High');
  await page.selectOption('#n_ci', 'ci:lt-pool'); await page.selectOption('#n_grp', 'g:endpoint');
  await page.click('#n_go');
  await page.waitForSelector('#ws.open');
  const id = await page.evaluate(() => Object.keys(window.rowappState().ents).filter(k => k.startsWith('incident:INC')).sort().pop());
  const e0 = await ent(id);
  ok(e0.status === 'New' && e0.priority === 'P1' && e0.target_h === 4, `new incident ${id.split(':')[1]} is New, P1, 4 h target`);
  ok((await page.textContent('#wsTitle')).includes('Depot scanner'), 'workspace opens on the new ticket');
  // move to In progress without an assignee
  await page.click('button[data-to="In progress"]');
  ok((await page.textContent('#verdict')).includes('assign the incident'), 'cannot start without an assignee');
  ok((await ent(id)).status === 'New', 'status unchanged after hold');
  // wrong group
  await page.selectOption('#f_assignee', 'person:carlos'); await page.click('button[data-to="In progress"]');
  ok((await page.textContent('#verdict')).includes('assignee must belong'), 'assignee outside the assignment group is held');
  ok((await ent(id)).assignee === '', 'assignee unchanged after hold');
  // right group, one batch: assignee + status
  await page.selectOption('#f_assignee', 'person:nadia'); await page.click('button[data-to="In progress"]');
  ok((await ent(id)).status === 'In progress' && (await ent(id)).assignee === 'person:nadia', 'assignee and status accepted together');
  // hold without a reason
  await page.click('button[data-to="On hold"]');
  ok((await page.textContent('#verdict')).includes('hold reason'), 'on hold needs a reason');
  await page.selectOption('#f_hold_reason', 'Awaiting vendor'); await page.click('button[data-to="On hold"]');
  ok((await ent(id)).status === 'On hold' && (await ent(id)).sla === 'paused', 'on hold with reason pauses the SLA');
  await page.click('button[data-to="In progress"]');
  ok((await ent(id)).status === 'In progress', 'resumed');
  // resolve: needs code+notes; P1 needs cause
  await page.click('button[data-to="Resolved"]');
  ok((await page.textContent('#verdict')).includes('resolution code'), 'resolve needs a code and notes');
  await page.selectOption('#f_resolution_code', 'Fixed'); await page.fill('#f_resolution_notes', 'Replaced the cradle'); await page.click('button[data-to="Resolved"]');
  ok((await page.textContent('#verdict')).includes('P1 incident needs its cause'), 'P1 resolve needs a cause');
  await page.fill('#f_cause', 'Worn charging contacts'); await page.click('button[data-to="Resolved"]');
  const e1 = await ent(id);
  ok(e1.status === 'Resolved' && e1.resolved_at, 'resolved with code, notes, cause and a time stamp');
  ok(['met', 'breached'].includes(e1.sla), 'SLA is computed on resolution: ' + e1.sla);
  await page.click('button[data-to="Closed"]');
  ok((await page.textContent('#verdict')).includes('requester must confirm'), 'close needs confirmation or the auto-close wait');
  await page.selectOption('#f_confirmed', 'Yes'); await page.click('button[data-to="Closed"]');
  ok((await ent(id)).status === 'Closed', 'closed after the requester confirmed');
  ok(await page.locator('#wsin .steps .done').count() >= 3, 'progress steps show');
  ok(await page.locator('#wsin .hist div').count() > 15, 'history lists every row');
  ok(await page.locator('button[data-a=go]').count() === 0, 'a closed ticket offers no further moves');
  // comment
  await page.fill('#cbody', 'Confirmed working after the swap'); await page.click('button[data-a=comment]');
  ok((await page.textContent('#wsin')).includes('Confirmed working after the swap'), 'comment is added through the gate');
  await closeWs();

  console.log('Requests, changes and problems');
  const pick = (kind, status) => page.evaluate(([k, s]) => Object.values(window.rowappState().ents).find(e => e.kind === k && e.status === s)?.id, [kind, status]);
  const rq = await pick('request', 'Awaiting approval');
  const rqe = await ent(rq);
  const g1 = await page.evaluate(([id, who]) => window.northgate.core.gate([{ entity: id, attr: 'approver', value: who }, { entity: id, attr: 'status', value: 'Approved' }], 'person:ines'), [rq, rqe.requester]);
  ok(!g1.ok && g1.held.some(h => h.why.includes('cannot approve their own')), 'a requester cannot approve their own request');
  const gate2 = who => page.evaluate(([id, w]) => window.northgate.core.gate([{ entity: id, attr: 'approver', value: w }, { entity: id, attr: 'status', value: 'Approved' }], 'person:ines'), [rq, who]);
  const cost = Number(rqe.cost);
  ok((await gate2('person:hana')).ok, `a Manager can approve a request of ${cost}`);
  const lead = await gate2('person:omar');
  ok(cost > 1000 ? !lead.ok && lead.held.some(h => h.why.includes('needs a Manager')) : lead.ok, `a Group lead ${cost > 1000 ? 'cannot' : 'can'} approve a request of ${cost}`);
  await openTicket('request', rq);
  await page.selectOption('#f_approver', 'person:viktor'); await page.click('button[data-to="Approved"]');
  ok((await ent(rq)).status === 'Approved', 'a Manager approves the request');
  await page.click('button[data-to="In progress"]');
  ok((await page.textContent('#verdict')).includes('assign a fulfiller'), 'approved request needs a fulfiller to start');
  await page.selectOption('#f_assignee', 'person:ines'); await page.click('button[data-to="In progress"]');
  await page.click('button[data-to="Fulfilled"]');
  ok((await ent(rq)).status === 'Fulfilled' && (await ent(rq)).fulfilled_at, 'fulfilled stamps the time');
  await closeWs();
  const ch = await pick('change', 'Authorize');
  await openTicket('change', ch);
  await page.selectOption('#f_approver', (await ent(ch)).requester); await page.click('button[data-to="Scheduled"]');
  ok((await page.textContent('#verdict')).includes('someone other than the requester'), 'change approver cannot be its requester');
  await page.selectOption('#f_approver', 'person:grace'); await page.fill('#f_planned_start', '2026-12-10'); await page.fill('#f_planned_end', '2026-12-09');
  await page.click('button[data-to="Scheduled"]');
  ok((await page.textContent('#verdict')).includes('end on or after'), 'schedule end must not precede start');
  await page.fill('#f_planned_end', '2026-12-11'); await page.click('button[data-to="Scheduled"]');
  ok((await ent(ch)).status === 'Scheduled', 'change scheduled once the rules are met');
  await page.click('button[data-to="Implement"]');
  ok((await page.textContent('#verdict')).includes('cannot start before its planned start'), 'cannot implement before the planned start');
  await closeWs();
  const pb = await pick('problem', 'Investigating');
  await openTicket('problem', pb);
  await page.fill('#f_root_cause', 'Example root cause'); await page.click('button[data-to="Resolved"]');
  ok((await ent(pb)).status === 'Resolved' || (await page.textContent('#verdict')).includes('linked incident'), 'problem resolution checks root cause and linked incidents');
  await closeWs();

  console.log('Planted holds, exceptions and time travel');
  await goto('exceptions');
  const exc = await page.locator('tbody tr.click').count();
  ok(exc >= 9, `exceptions list shows the planted causes (${exc})`);
  for (const code of ['HOLD-UNKNOWN-CODE', 'HOLD-BLANK', 'HOLD-TRANSITION']) ok((await page.textContent('main')).includes(code), `${code} appears`);
  await page.click('button[data-hf=HOLD-BLANK]');
  ok(await page.locator('tbody tr.click').count() >= 1, 'hold filter works');
  const st = await page.evaluate(() => window.rowappState().ents['incident:INC0010999']);
  ok(!st, 'a held new record (unknown category) is not in the live state');
  await goto('dashboard');
  const before = await page.textContent('main');
  await page.evaluate(() => { const s = document.getElementById('asof'); s.value = 150; s.dispatchEvent(new Event('input')) });
  ok((await page.textContent('#banner')).includes('as it was believed'), 'time travel shows the banner');
  ok((await page.textContent('main')) !== before, 'dashboard differs as of an earlier time');
  await goto('tickets'); await page.click('tbody tr.click'); await page.waitForSelector('#ws.open');
  ok(await page.locator('button[data-a=save]').count() === 0, 'no editing while time travelling');
  await closeWs(); await page.click('#live');
  ok(!(await page.textContent('#banner')).trim(), 'back to live clears the banner');

  console.log('Audit, rules, persistence');
  await goto('audit'); await page.fill('#aq', id.split(':')[1]);
  ok(await page.locator('tbody tr.click').count() > 10, 'audit trail filters by record');
  await goto('rules');
  ok((await page.textContent('main')).includes('a P1 incident needs its cause'), 'rules page shows the rows that decide things');
  const n1 = await holdsCount();
  await page.reload();
  const e2 = await ent(id);
  ok(e2 && e2.status === 'Closed', 'page changes persist across reload (replayed through the gate)');
  ok((await holdsCount()) >= n1 - 0, 'holds replayed too');
  await goto('audit');
  await page.click('#reset');
  await page.waitForLoadState();
  ok(!(await ent(id)), 'reset demo removes page changes');
  ok(errors.length === 0, 'no page errors' + (errors.length ? ': ' + errors.slice(0, 3).join('; ') : ''));

  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1) });
