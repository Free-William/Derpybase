const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score/grc/Y/index.html');
console.log(await p.$$eval('nav button, [data-view]',x=>x.map(y=>y.textContent.trim()+':'+(y.dataset.view||''))));
p.on('dialog',d=>d.accept());
await p.click('[data-view="risks"]').catch(()=>{});
await p.click('#newRisk').catch(e=>console.log('newRisk?'));
await p.fill('input[name=title]','T');await p.fill('input[name=owner]','');
await p.selectOption('select[name=status]','Accepted');await p.click('#saveRisk');
console.log('empty owner:',await p.innerText('#formErr'));
await p.fill('input[name=owner]','Same Person');await p.click('#saveRisk');
console.log('accepted w/o rationale saved:',await p.locator('#formErr').innerText().catch(()=>'')=='' );
await p.click('[data-view="issues"]');await p.click('[data-close="ISS-001"]');
await p.click("#issueStatus,[data-filter=all]").catch(()=>{});console.log("ISS-001 still in active list:",await p.locator("tr[data-id=ISS-001]").count());
await p.click('[data-view="controls"]');await p.click('[data-test="CTL-001"]');await p.selectOption('select[name=eff]','Ineffective');await p.click('#saveTest');
console.log(await p.locator('tr[data-id="CTL-001"]').innerText());
await p.click('[data-test="CTL-001"]');await p.selectOption('select[name=eff]','Effective');await p.click('#saveTest');
console.log(await p.locator('tr[data-id="CTL-001"]').innerText());
await b.close()})()
