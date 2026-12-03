const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1400,height:900}});
  const errs = []; p.on('console', m => { if (m.type()==='error') errs.push(m.text()); }); p.on('pageerror', e => errs.push('PAGEERR '+e.message));
  p.on('dialog', d => d.accept('My saved search'));
  await p.goto('file://' + __dirname + '/index.html');
  const check = async (label, fn) => { try { await fn(); console.log('OK  ', label); } catch(e){ console.log('FAIL', label, e.message.split('\n')[0]); } };
  const txt = async () => await p.textContent('#view');
  await check('home', async () => { if (!(await txt()).includes('My tasks')) throw 0; });
  await check('global suggest', async () => { await p.fill('#q','revenue'); await p.waitForSelector('#suggest div[data-i]'); await p.keyboard.press('Enter'); await p.waitForSelector('.facets'); const t = await txt(); if (!/\d+ results/.test(t)) throw new Error(t.slice(0,200)); });
  await check('facet filter', async () => { const before = await p.textContent('#view .muted'); await p.click('input[data-f="type"][value="Table"]'); const after = await p.textContent('#view .muted'); if (before===after) throw new Error(before+'|'+after); });
  await check('save search', async () => { await p.click('#saveSearch'); });
  for (const r of ['browse','glossary','lineage','tasks','issues','issues?mode=list','quality','privacy','policies','insights','activity','browse/cm_fin','browse/cm_fin/d_fin_rep']) {
    await check('route '+r, async () => { await p.goto('file://' + __dirname + '/index.html#/'+r); await p.waitForTimeout(80); const t = await txt(); if (t.includes('Something went wrong')) throw new Error(t.slice(0,300)); });
  }
  // find FCT_ORDERS id
  const id = await p.evaluate(() => S.assets.find(a => a.name==='FCT_ORDERS').id);
  for (const tab of ['overview','columns','relations','lineage','quality','issues','discussion','history']) {
    await check('asset tab '+tab, async () => { await p.goto(`file://${__dirname}/index.html#/asset/${id}/${tab}`); await p.waitForTimeout(80); const t = await txt(); if (t.includes('Something went wrong')) throw new Error(t.slice(0,300)); });
  }
  await check('lineage nodes', async () => { await p.goto(`file://${__dirname}/index.html#/asset/${id}/lineage?impact=1`); await p.waitForTimeout(100); const n = await p.$$eval('.lin-node', x => x.length); if (n < 8) throw new Error('nodes '+n); const imp = await txt(); if (!imp.includes('Impact analysis')) throw 0; console.log('     lineage nodes', n); });
  await check('column lineage', async () => { await p.check('#lcols'); await p.waitForTimeout(100); const n = await p.$$eval('.lin-node', x => x.length); console.log('     col-level nodes', n); });
  await check('inline col edit', async () => { await p.goto(`file://${__dirname}/index.html#/asset/${id}/columns`); await p.click('.edesc >> nth=5'); await p.fill('.edesc input','Count of lines'); await p.keyboard.press('Enter'); const ok = await p.evaluate(() => S.assets.some(a => a.description==='Count of lines')); if(!ok) throw 0; });
  await check('comment', async () => { await p.goto(`file://${__dirname}/index.html#/asset/${id}/discussion`); await p.fill('#cmt','Test comment @Diego'); await p.click('#postC'); if (!(await txt()).includes('Test comment')) throw 0; });
  await check('rating', async () => { await p.goto(`file://${__dirname}/index.html#/asset/${id}`); await p.click('[data-r="3"]'); });
  await check('edit asset', async () => { await p.click('#editBtn'); await p.fill('#ede','Updated desc xyz'); await p.click('[data-ok]'); if (!(await txt()).includes('Updated desc xyz')) throw 0; });
  await check('new asset', async () => { await p.click('#newAssetBtn'); await p.fill('#en','TEST_TABLE'); await p.click('.modal [data-ok]'); await p.waitForTimeout(100); if (!(await txt()).includes('TEST_TABLE')) throw 0; });
  await check('certify blocked', async () => { await p.click('#moreBtn'); await p.click('.modal button:has-text("Certify asset")'); if (!(await p.textContent('.modal')).includes('Cannot certify')) throw 0; await p.click('.modal [data-x]'); });
  await check('add relation feeds', async () => { await p.click('#moreBtn'); await p.click('.modal button:has-text("Add relation")'); await p.selectOption('#rty','feeds|in'); await p.fill('#rq','STG_ORDERS'); await p.click('[data-t] >> nth=0'); const n = await p.evaluate(() => S.relations.filter(r => r.tgt === parseHash().arg && r.type==='feeds').length); if (n!==1) throw new Error(n); });
  await check('request access', async () => { const ds = await p.evaluate(() => S.assets.find(a => a.name==='Customer Master Data Set').id); await p.goto(`file://${__dirname}/index.html#/asset/${ds}`); await p.click('#reqAccess'); await p.fill('#rj','need it'); await p.click('.modal [data-ok]'); const n = await p.evaluate(() => S.tasks.length); if (n!==6) throw new Error(n); });
  await check('approve task', async () => { await p.goto(`file://${__dirname}/index.html#/tasks`); await p.click('[data-approve] >> nth=0'); const s = await p.evaluate(() => S.tasks.filter(t=>t.status==='Approved').length); if (s<2) throw new Error(s); });
  await check('switch user + tasks', async () => { await p.selectOption('#userSel','u3'); await p.goto(`file://${__dirname}/index.html#/tasks`); const t = await txt(); if (!t.includes('WF-2002')) throw 0; });
  await check('issue new', async () => { await p.goto(`file://${__dirname}/index.html#/issues`); await p.click('#ni'); await p.fill('#it','Test issue'); await p.click('.modal [data-ok]'); await p.waitForTimeout(100); if (!(await txt()).includes('Test issue')) throw 0; });
  await check('issue status change', async () => { await p.selectOption('#ist','In Progress'); if (!(await txt()).includes('Open → In Progress')) throw 0; });
  await check('kanban drag', async () => { await p.goto(`file://${__dirname}/index.html#/issues`); await p.dragAndDrop('[data-card="ISS-104"]','[data-col="Resolved"]'); const s = await p.evaluate(() => S.issues.find(i=>i.id==='ISS-104').status); if (s!=='Resolved') throw new Error(s); });
  await check('dq run', async () => { await p.goto(`file://${__dirname}/index.html#/quality`); await p.click('#runAll'); await p.waitForTimeout(100); });
  await check('privacy accept', async () => { await p.goto(`file://${__dirname}/index.html#/privacy`); const n = await p.$$eval('[data-acc]', x=>x.length); console.log('     suggestions', n); if (n) await p.click('[data-acc] >> nth=0'); });
  await check('glossary filter', async () => { await p.goto(`file://${__dirname}/index.html#/glossary`); await p.click('[data-l="C"]'); await p.waitForTimeout(80); const rows = await p.$$eval('tbody tr', x=>x.length); if (rows<2) throw new Error(rows); });
  await check('persist reload', async () => { await p.reload(); const n = await p.evaluate(() => S.assets.some(a=>a.name==='TEST_TABLE')); if(!n) throw 0; });
  await p.goto(`file://${__dirname}/index.html#/lineage`); await p.waitForTimeout(150); await p.screenshot({path:'shot-lineage.png'});
  await p.goto(`file://${__dirname}/index.html#/asset/${id}`); await p.waitForTimeout(150); await p.screenshot({path:'shot-asset.png'});
  await p.goto(`file://${__dirname}/index.html#/home`); await p.waitForTimeout(150); await p.screenshot({path:'shot-home.png'});
  console.log('ERRORS:', errs.length ? errs : 'none');
  await b.close();
})();
