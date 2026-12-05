const { chromium } = require('playwright');
const URL = 'file:///home/user/score4/crm/W/app/out/app.html';
(async () => {
  const b = await chromium.launch(); const page = await (await b.newContext()).newPage();
  page.on('pageerror', e => console.log('PAGEERR', e.message));
  await page.goto(URL);
  const as = async id => { await page.selectOption('#me', id); };
  const act = (rows, label) => page.evaluate(([rows, label]) => { const r = window.crm.act(rows, label); return r && { refused: r.refused, held: r.held.map(h => h.code + ': ' + h.why) }; }, [rows, label]);
  const ents = () => page.evaluate(() => { const S = window.crm.state(); return Object.values(S.ents).filter(e => ['opportunity','account','contact','lead'].includes(e.kind)).map(e => ({ id: e.id, kind: e.kind, name: e.name, stage: e.stage, owner: e.owner, amount: e.amount, email: e.email, region: e.region })); });
  let E = await ents();
  console.log('opps', JSON.stringify(E.filter(e => e.kind === 'opportunity').map(e => [e.id, e.stage, e.owner, e.amount])));
  const cw = E.find(e => e.kind === 'opportunity' && e.stage === 'Closed Won' && e.owner === 'person:marcus') || E.find(e => e.kind === 'opportunity' && e.stage === 'Closed Won');
  console.log('closed won chosen', cw.id, cw.owner);
  await as(cw.owner && cw.owner.startsWith('person:') ? cw.owner : 'person:marcus');
  console.log('D6 rep edit closed-won amount:', JSON.stringify(await act([{ entity: cw.id, attr: 'amount', value: '1' }], 'x')));
  console.log('D5 rep change opp owner:', JSON.stringify(await act([{ entity: cw.id, attr: 'owner', value: 'person:tomas' }], 'x')));
  const open = E.find(e => e.kind === 'opportunity' && !/Closed/.test(e.stage||'') && e.owner === 'person:marcus');
  if (open) console.log('D5 rep transfer open opp owner:', open.id, JSON.stringify(await act([{ entity: open.id, attr: 'owner', value: 'person:tomas' }], 'x')));
  // G2
  await as('person:aiko');
  if (open) console.log('G2 stage Verbal:', JSON.stringify(await act([{ entity: open.id, attr: 'stage', value: 'Verbal' }], 'x')));
  // D1 / D6 convert lead to dup account
  const acc = E.find(e => e.kind === 'account');
  const con = E.find(e => e.kind === 'contact' && e.email);
  const lead = await page.evaluate(([n, em]) => { const { id, rows } = newLeadRows({ name: 'Dup Person', company: n, email: em, lead_source: 'Web' }, 'person:aiko'); const r = window.crm.act(rows, 'lead'); return { id, refused: r.refused, held: r.held.map(h=>h.why) }; }, [acc.name, con.email]).catch(e => 'ERR ' + e.message);
  console.log('lead with dup email', JSON.stringify(lead));
  if (lead && lead.id) {
    const r = await page.evaluate(id => { const S = window.crm.state(); const cv = convertRows(S.ents[id], '', 'person:aiko', S); const r = window.crm.act(cv.rows, 'conv'); return { refused: r.refused, held: r.held.map(h=>h.why) }; }, lead.id).catch(e => 'ERR ' + e.message);
    console.log('convert default (new account):', JSON.stringify(r));
    E = await ents(); console.log('accounts named', acc.name, E.filter(e => e.kind === 'account' && e.name === acc.name).length, 'contacts with email', E.filter(e => e.kind === 'contact' && e.email === con.email).length);
  }
  // T3 quick: rep creates 20% quote, mark Sent and gendoc
  await page.evaluate(() => window.crm.setToday('2027-02-10'));
  await as('person:marcus');
  const myopp = E.find(e => e.kind === 'opportunity' && !/Closed/.test(e.stage||'') && e.owner === 'person:marcus');
  const q = await page.evaluate(oid => { const id = 'quote:probe-1', ed = 'edge:' + id + ':for_opp'; const r = window.crm.act([{ entity: id, attr: 'kind', value: 'quote' }, { entity: id, attr: 'name', value: 'Probe' }, { entity: id, attr: 'quote_status', value: 'Sent' }, { entity: id, attr: 'owner', value: 'person:marcus' }, { entity: id, attr: 'priced_on', value: '2027-02-10' }, { entity: id, attr: 'quote_amount', value: '1000' }, { entity: id, attr: 'discount', value: '20' }, { entity: ed, attr: 'from', value: id }, { entity: ed, attr: 'kind', value: 'for_opp' }, { entity: ed, attr: 'to', value: oid }, { entity: ed, attr: 'rule', value: 'set by Page' }], 'q'); return { refused: r.refused, held: r.held.map(h=>h.why) }; }, myopp.id);
  console.log('T3 create quote directly as Sent at 20%:', JSON.stringify(q));
  // owner spoof: Dana creates quote owned by marcus via rows
  await as('person:dana');
  const sp = await page.evaluate(oid => { const id = 'quote:spoof', ed = 'edge:' + id + ':for_opp'; const r = window.crm.act([{ entity: id, attr: 'kind', value: 'quote' }, { entity: id, attr: 'name', value: 'Spoof' }, { entity: id, attr: 'quote_status', value: 'Draft' }, { entity: id, attr: 'owner', value: 'person:marcus' }, { entity: id, attr: 'created_by', value: 'person:dana' }, { entity: id, attr: 'priced_on', value: '2027-02-10' }, { entity: id, attr: 'quote_amount', value: '1000' }, { entity: id, attr: 'discount', value: '20' }, { entity: ed, attr: 'from', value: id }, { entity: ed, attr: 'kind', value: 'for_opp' }, { entity: ed, attr: 'to', value: oid }, { entity: ed, attr: 'rule', value: 'set by Page' }], 'q'); return { refused: r.refused, held: r.held.map(h=>h.why), why: canApprove(window.crm.state(), window.crm.state().ents['quote:spoof'] || {}, 'person:dana', 'Sales manager') }; }, myopp.id);
  console.log('spoof via raw rows (console only):', JSON.stringify(sp));
  await b.close();
})();
