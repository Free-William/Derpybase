const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file:///home/user/score3/crm/W/app/index.html#/opps');await p.waitForTimeout(300);
// edit o5 (Prospecting) -> Closed Won, no contacts/products
await p.click('tr:has-text("Halcyon - Press Upgrade") button:has-text("Edit")');
await p.selectOption('#rform [name=stage]','Closed Won');
await p.fill('#rform [name=amount]','0');
await p.click('#rform button[type=submit]');await p.waitForTimeout(200);
console.log('D2 ClosedWon amount0 direct from Prospecting:',await p.innerText('tr:has-text("Halcyon - Press Upgrade")'));
// edit closed opp
await p.click('tr:has-text("Summit Ridge - Patient Portal") button:has-text("Edit")');
await p.fill('#rform [name=amount]','1');await p.click('#rform button[type=submit]');await p.waitForTimeout(200);
console.log('closed edit:',await p.innerText('tr:has-text("Summit Ridge - Patient Portal")'));
// closed lost no reason
await p.click('tr:has-text("Lark & Vale - Office Fit-out") button:has-text("Edit")');
await p.selectOption('#rform [name=stage]','Closed Lost');await p.click('#rform button[type=submit]');await p.waitForTimeout(200);
console.log('lost:',await p.innerText('tr:has-text("Lark & Vale - Office Fit-out")'));
// duplicate account
await p.goto('file:///home/user/score3/crm/W/app/index.html#/accounts');
await p.click('button:has-text("New account")');await p.fill('#rform [name=name]','Bramblewood Foods');await p.click('#rform button[type=submit]');await p.waitForTimeout(200);
console.log('dup acct count:',(await p.innerText('body')).split('Bramblewood Foods').length-1);
await b.close()})();
