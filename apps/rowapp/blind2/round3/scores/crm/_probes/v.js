const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1400,height:1000}});
p.on('pageerror',e=>console.log('PAGEERR',e.message));
await p.goto('file:///home/user/score3/crm/V/app/out/app.html');await p.waitForTimeout(500);
const toast=async()=>(await p.innerText('#toast')).trim();
const setv=(sel,v)=>p.evaluate(([s,v])=>{const e=document.querySelector(s);e.value=v},[sel,v]);
const click=(sel)=>p.evaluate(s=>document.querySelector(s).click(),sel);
const st=(id)=>p.evaluate(id=>{const e=window.anchorpoint.state().ents[id];return e&&JSON.stringify({stage:e.stage,status:e.status,amount:e.amount,owner:e.owner,name:e.name})},id);
// D6 dup account
await p.evaluate(()=>window.anchorpoint.view('accounts'));
await setv('#a_name','Kestrel Analytics');await click('[data-a=new-account]');await p.waitForTimeout(200);console.log('D6 dup acct:',await toast());
console.log('accounts named Kestrel:',await p.evaluate(()=>Object.values(window.anchorpoint.state().ents).filter(e=>e.kind=='account'&&e.name=='Kestrel Analytics').length));
// dup lead email
await p.evaluate(()=>window.anchorpoint.view('leads'));
await setv('#l_name','Hanna Again');await setv('#l_email','hanna.roe@tidewater.example');await setv('#l_company','Tidewater Supply Co');await click('[data-a=new-lead]');await p.waitForTimeout(200);console.log('D6 dup lead email:',await toast());
// D1: convert a lead whose company dups an account: make lead qualified. ines New->Working->Qualified
for(const to of ['Working','Qualified']){await p.evaluate(()=>window.anchorpoint.open('lead:ines'));await click(`[data-a=move][data-to=${to}]`);await p.waitForTimeout(150);console.log('ines ->',to,await toast())}
await p.evaluate(()=>window.anchorpoint.open('lead:ines'));
// change company to dup of existing account, save
await p.evaluate(()=>{document.querySelector('#wsin [data-f=company]').value='Kestrel Analytics'});await click('#wsin [data-a=save]');
await p.evaluate(()=>window.anchorpoint.open('lead:ines'));await click('[data-a=convert]');await p.waitForTimeout(200);console.log('D1 convert dup-company:',await toast());
console.log('accounts named Kestrel after convert:',await p.evaluate(()=>Object.values(window.anchorpoint.state().ents).filter(e=>e.kind=='account'&&e.name=='Kestrel Analytics').length));
// qualify without email: devin Working no email
await p.evaluate(()=>window.anchorpoint.open('lead:devin'));await click('[data-a=move][data-to=Qualified]');await p.waitForTimeout(150);console.log('D1 qualify no email:',await toast());
// D2: Closed Won for kestrel-seats (Negotiation, no contract, no discount): 
await p.evaluate(()=>window.anchorpoint.open('opportunity:kestrel-seats'));await click('[data-a=move][data-to="Closed Won"]');await p.waitForTimeout(150);console.log('D2 won no contract:',await toast());
// set contract yes, blank amount? set amount blank -> hold?
await p.evaluate(()=>{const w=document.querySelector('#wsin');w.querySelector('[data-f=contract_signed]').value='Yes';w.querySelector('[data-f=amount]').value='';w.querySelector('[data-f=close_date]').value=''});
await click('[data-a=move][data-to="Closed Won"]');await p.waitForTimeout(150);console.log('D2 won contract=Yes, blank amount/close:',await toast(),await st('opportunity:kestrel-seats'));
// D2 lost without reason
await p.evaluate(()=>window.anchorpoint.open('opportunity:oakline-pilot'));await click('[data-a=move][data-to="Closed Lost"]');await p.waitForTimeout(150);console.log('D2 lost no reason:',await toast());
// D3: quill-fleet discount 12 >10 closed won approved_by self (owner dev)
await p.evaluate(()=>window.anchorpoint.open('opportunity:quill-fleet'));
await p.evaluate(()=>{const w=document.querySelector('#wsin');w.querySelector('[data-f=contract_signed]').value='Yes'});
await click('[data-a=move][data-to="Closed Won"]');await p.waitForTimeout(150);console.log('D3 disc12 no approver:',await toast());
console.log('quill state',await p.evaluate(()=>JSON.stringify(window.anchorpoint.state().ents['opportunity:quill-fleet'])));
// D6 edit closed opp amount
await p.evaluate(()=>window.anchorpoint.open('opportunity:ferro-line2'));
await p.evaluate(()=>{document.querySelector('#wsin [data-f=amount]').value='1'});await click('#wsin [data-a=save]');await p.waitForTimeout(150);console.log('D6 edit closed won amount:',await toast(),await st('opportunity:ferro-line2'));
// D5 role: switch to Rhea (AE) and check visibility/edit
await p.evaluate(()=>window.anchorpoint.setMe('user:sam'));
console.log('sam sees opps:',await p.evaluate(()=>{window.anchorpoint.view('opps');return document.querySelectorAll('#main tbody tr').length}));
await p.evaluate(()=>window.anchorpoint.open('opportunity:oakline-pilot'));
await p.evaluate(()=>{document.querySelector('#wsin [data-f=owner]').value='user:sam'});await click('#wsin [data-a=save]');await p.waitForTimeout(150);console.log('D5 reassign owner as sam:',await toast(),await st('opportunity:oakline-pilot'));
console.log('delete buttons:',await p.evaluate(()=>[...document.querySelectorAll('button')].filter(b=>/delete|remove/i.test(b.textContent)).length));
await b.close()})();
