const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();p.on('dialog',d=>d.accept('x'));await p.goto('file:///home/user/score4/service-desk/V/app/index.html');
const ev=f=>p.evaluate(f);
console.log(await ev(()=>{const out=[];const id=DB.inc.find(i=>i.state=='New').id;incForm(id);
 // direct trans New->Closed w/ resolution method set
 $('#f-resmethod').value='Rebooted';trans(id,'Closed');out.push('New->Closed direct: '+DB.inc.find(i=>i.id==id).state);
 return out.join('\n')}));
console.log(await ev(()=>{const i=DB.inc.find(i=>i.state=='Closed');incForm(i.id);const out=[];trans(i.id,'In Progress');out.push('Closed->InProgress direct: '+DB.inc.find(x=>x.id==i.id).state);return out.join('\n')}));
console.log(await ev(()=>{const i=DB.inc.find(i=>i.state=='Resolved'&&i.id!='x');incForm(i.id);const out=[];trans(i.id,'In Progress');out.push('Resolved->InProgress (no reason): '+DB.inc.find(x=>x.id==i.id).state);return out.join('\n')}));
console.log(await ev(()=>{const i=DB.inc.find(i=>i.state=='In Progress');incForm(i.id);$('#f-resmethod').value='Rebooted';trans(i.id,'Resolved');return 'Resolve w/o notes, with method: '+DB.inc.find(x=>x.id==i.id).state+' notesField='+!!document.querySelector('#f-resnotes')}));
console.log(await ev(()=>{const i=DB.inc.find(i=>i.state=='In Progress');incForm(i.id);const before=i.prio;$('#f-prio').value='1';saveInc(i.id);return 'prio free edit: '+before+'->'+DB.inc.find(x=>x.id==i.id).prio+' history='+JSON.stringify((DB.inc.find(x=>x.id==i.id).history||[]).slice(-1))}));
console.log(await ev(()=>{const i=DB.inc.find(i=>i.state=='New');incForm(i.id);$('#f-hold').value='Awaiting Vendor';trans(i.id,'On Hold');return 'hold from New awaiting vendor: '+DB.inc.find(x=>x.id==i.id).state+' ; hold list '+HOLD_REASONS}));
console.log(await ev(()=>{const c=DB.chg.find(x=>x.state=='Scheduled');return 'chg fields: '+JSON.stringify(c)}));
await b.close()})()
