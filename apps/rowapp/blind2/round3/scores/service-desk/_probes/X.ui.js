const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///home/user/score3/service-desk/X/app/index.html');
const log=m=>console.log(m);const open=async t=>{await p.click('nav a[data-v=list]');await p.click(`tr.row:has-text("${t}")`)};
const btns=async()=>p.$$eval('[data-st]',e=>e.map(x=>x.dataset.st));
await open('Monitor flickering');log('New ticket buttons: '+await btns());
// assign and resolve without comment
await p.selectOption('#e-asg','Tomas Weber');log('after assign state: '+await p.textContent('#d-state'));
await p.click('[data-st=Resolved]');log('resolve w/o comment: '+(await p.$('#msg')?await p.textContent('#msg'):'no msg')+' state='+await p.textContent('#d-state'));
await p.fill('#nt','x');await p.click('#addc');await p.click('[data-st=Resolved]');log('resolve with any comment "x" (no code): state='+await p.textContent('#d-state'));
log('Resolved buttons: '+await btns());
await p.click('[data-st="In Progress"]');log('reopen w/o reason: state='+await p.textContent('#d-state'));
await p.click('[data-st="On Hold"]');log('hold w/o reason: state='+await p.textContent('#d-state'));
await p.click('[data-st="In Progress"]');await p.click('[data-st=Resolved]');await p.click('[data-st=Closed]');log('close immediately: state='+await p.textContent('#d-state')+' buttons after close: ['+await btns()+']');
// change: any approval?
await open('Upgrade core switch firmware');log('Change buttons: '+await btns());await p.selectOption('#e-asg','Tomas Weber');log('change after assign state: '+await p.textContent('#d-state'));
await b.close()})();
