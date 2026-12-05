/* Derpy CRM: the sales screens. Every record lives in the DERPYBase row store (engine/rowcore.js). Every user action
   is one change through core.commit(), so the dictionary, rules.csv and the gate decide whether it lands. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'derpy-crm-v1'});
core.replay();
const APP=DATA.app;
const STAGES=['Prospecting','Qualification','Needs analysis','Proposal','Negotiation','Closed won'];
const LEAD_NEXT={New:'Working',Working:'Qualified',Qualified:'Converted'};
const STATUS_PILL={'Closed won':'p-ok','Converted':'p-ok','Done':'p-ok','Qualified':'p-ok','Closed lost':'p-bad','Disqualified':'p-bad',
 'Negotiation':'p-amb','Working':'p-amb','Proposal':'p-vio','Needs analysis':'p-blue','Qualification':'p-blue','Prospecting':'','New':'','Planned':''};
let ME;try{ME=localStorage.getItem('derpy-crm-me')||'person:mina'}catch(e){ME='person:mina'}
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),RV={},Q='',DRAWER=null;
const money=v=>{if(v===''||v==null||isNaN(+v))return'';return '$'+Math.round(+v).toLocaleString('en-US')};
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,6);
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const name=id=>{const e=S.ents[id];return e?(e.name||e.subject||id):(id||'')};
const pill=(s,cls)=>s?`<span class="pill ${cls??STATUS_PILL[s]??''}">${esc(s)}</span>`:'';
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const accounts=()=>kind('account').sort((a,b)=>a.name.localeCompare(b.name));
const isOpenOpp=e=>e.open=='yes';
const passes=(view,e)=>{if(!view.filter)return true;try{return !!ev(X(view.filter),e,S)}catch(err){return false}};

/* one door: every user action is one change to the store, gated */
function act(rows,label){
 if(T!=null){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Derpy CRM page ('+name(ME)+')',origin:'supplied',me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(x=>!/^waits/.test(x.why))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
function refresh(){S=core.stateAt(T,ME);render();if(DRAWER)drawer()}
window.crmState=()=>S;window.crmCore=core;window.crmSetTime=t=>{T=t;refresh()};window.crmTimes=()=>core.times();

/* ---------- header and nav ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
function header(){const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');
 $('banner').innerHTML=T==null?'':`Viewing the pipeline as it was believed at <b>${esc(when(T))}</b>. Changes are disabled until you go back to Live.`;
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('derpy-crm-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
const NAV=[['dashboard','Dashboard'],['opps','Opportunities'],['accounts','Accounts'],['leads','Leads'],['activities','Activities'],['holds','Exceptions & holds'],['audit','Audit trail'],['rules','Rules & fields']];
function nav(){const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const cnt={opps:kind('opp').filter(isOpenOpp).length,leads:kind('lead').filter(l=>l.status!='Converted'&&l.status!='Disqualified').length,
  activities:kind('activity').filter(a=>a.status=='Planned').length,holds:holds.length};
 $('nav').innerHTML='<h4>Sales</h4>'+NAV.map(([id,l],i)=>(i==5?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='holds'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- main screens ---------- */
function render(){header();nav();const m=$('main');
 const f={dashboard,opps:()=>screenList('opp'),accounts:()=>screenList('account'),leads:()=>screenList('lead'),activities:()=>screenList('activity'),holds,audit,rules}[VIEW]||dashboard;
 m.innerHTML=f()}
function dashboard(){
 const opps=kind('opp'),open=opps.filter(isOpenOpp),won=opps.filter(o=>o.status=='Closed won'),lost=opps.filter(o=>o.status=='Closed lost');
 const sum=(a,k)=>a.reduce((s,x)=>s+num(x[k]),0);const num=v=>isNaN(+v)||v===''?0:+v;
 const closed=won.length+lost.length,rate=closed?Math.round(won.length*100/closed)+'%':'n/a';
 const overdue=opps.filter(o=>o.overdue);const planned=kind('activity').filter(a=>a.status=='Planned').sort((a,b)=>String(a.activity_date).localeCompare(String(b.activity_date)));
 const max=Math.max(1,...STAGES.map(s=>sum(opps.filter(o=>o.status==s),'amount')));
 return `<h1>Sales dashboard</h1><p class="sub">${esc(APP.subtitle)}. Figures come from the row store, as believed at ${esc(T?when(T):'now')}.</p>
 <div class="grid g4" style="margin-bottom:14px">
  <div class="card kpi"><div class="l">Open pipeline</div><div class="v">${money(sum(open,'amount'))}</div><div class="l">${open.length} open deals</div></div>
  <div class="card kpi"><div class="l">Weighted forecast</div><div class="v">${money(sum(open,'weighted'))}</div><div class="l">stage probability x amount</div></div>
  <div class="card kpi"><div class="l">Closed won</div><div class="v">${money(sum(won,'amount'))}</div><div class="l">${won.length} deals; win rate ${rate}</div></div>
  <div class="card kpi"><div class="l">Past close date</div><div class="v">${overdue.length}</div><div class="l">open deals to re-date</div></div>
 </div>
 <div class="grid g3">
  <div class="card"><h2>Pipeline by stage</h2><table><thead><tr><th>Stage</th><th class="n">Deals</th><th class="n">Amount</th><th style="width:30%"></th></tr></thead><tbody>
   ${STAGES.map(s=>{const d=opps.filter(o=>o.status==s),a=sum(d,'amount');return `<tr><td>${pill(s)}</td><td class="n">${d.length}</td><td class="n">${money(a)}</td><td><div class="bar"><i style="width:${Math.round(a*100/max)}%"></i></div></td></tr>`}).join('')}
  </tbody></table></div>
  <div class="card"><h2>Planned activities</h2>${planned.length?`<ul class="feed">${planned.slice(0,7).map(a=>`<li><b>${esc(a.subject)}</b> ${a.overdue?pill('Overdue','p-bad'):''}<br><small>${esc(a.activity_type)} on ${esc(a.activity_date)} - ${esc(a.regarding_name)}</small></li>`).join('')}</ul>`:'<div class="empty">Nothing planned</div>'}</div>
 </div>
 <div class="card" style="margin-top:14px"><h2>Past close date</h2>${overdue.length?`<table><tbody>${overdue.map(o=>`<tr class="click" data-open="${esc(o.id)}"><td>${esc(o.name)}</td><td>${pill(o.status)}</td><td class="n">${money(o.amount)}</td><td class="n">${esc(o.close_date)}</td><td>${esc(o.owner_name)}</td></tr>`).join('')}</tbody></table>`:'<div class="empty">No open deal is past its close date</div>'}</div>`}

/* a list screen for one kind of record, with the saved views from views.csv */
const COLS={
 opp:[['Opportunity',o=>`<b>${esc(o.name)}</b>`],['Account',o=>esc(o.account_name)],['Stage',o=>pill(o.status)],['Amount','n',o=>money(o.amount)],['Weighted','n',o=>money(o.weighted)],['Close date',o=>esc(o.close_date)],['Owner',o=>esc(o.owner_name)],['',o=>o.overdue?pill('Past close date','p-bad'):'']],
 account:[['Account',a=>`<b>${esc(a.name)}</b>`],['Industry',a=>esc(a.industry)],['Region',a=>esc(a.region)],['Open pipeline','n',a=>money(a.open_pipeline)],['Won','n',a=>money(a.won_value)],['Opps','n',a=>a.opp_count],['Contacts','n',a=>a.contact_count]],
 lead:[['Lead',l=>`<b>${esc(l.name)}</b>`],['Source',l=>esc(l.lead_source)],['Status',l=>pill(l.status)],['Email',l=>esc(l.email)],['Owner',l=>esc(l.owner_name)]],
 activity:[['Subject',a=>`<b>${esc(a.subject)}</b>`],['Type',a=>esc(a.activity_type)],['Regarding',a=>esc(a.regarding_name)],['Date',a=>esc(a.activity_date)],['Status',a=>pill(a.status)],['Owner',a=>esc(a.owner_name)],
   ['',a=>(a.status=='Planned'?`<button class="btn sm ghost" data-act="done" data-id="${esc(a.id)}">Mark done</button>`:'')+(a.overdue?' '+pill('Overdue','p-bad'):'')]]};
const KVIEW={opp:'opps',account:'accounts',lead:'leads',activity:'activities'};
const KNAME={opp:'Opportunities',account:'Accounts',lead:'Leads',activity:'Activities'};
function screenList(k){
 const views=DATA.views.filter(v=>v.entity_kind==k);const cur=RV[k]||views[0].id;const view=views.find(v=>v.id==cur)||views[0];
 const rows=kind(k).filter(e=>passes(view,e)).filter(e=>!Q||JSON.stringify([e.name,e.subject,e.account_name,e.owner_name]).toLowerCase().includes(Q.toLowerCase())).sort((a,b)=>String(a[view.sort]??'').localeCompare(String(b[view.sort]??'')));
 const cols=COLS[k];
 let extra='';
 if(k=='opp')extra=newOppForm();if(k=='lead')extra=newLeadForm();
 return `<h1>${KNAME[k]}</h1><p class="sub">${rows.length} shown. Saved view: ${esc(view.label)}.</p>
 <div class="tabs">${views.map(v=>`<button data-rv="${esc(k)}:${esc(v.id)}" class="${v.id==view.id?'on':''}">${esc(v.label)}</button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search" value="${esc(Q)}"><span class="sp"></span></div>
 ${extra}
 <div class="tbl"><table><thead><tr>${cols.map(c=>`<th class="${c.length==3?'n':''}">${esc(c[0])}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-open="${esc(e.id)}">${cols.map(c=>`<td class="${c.length==3?'n':''}">${c[c.length-1](e)}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="empty">No records in this view</td></tr>`}
 </tbody></table></div>`}
function newOppForm(){return `<div class="card" style="margin-bottom:12px"><h2>New opportunity</h2><div class="form">
 <label>Name<input id="no_name"></label><label>Account<select id="no_acct">${accounts().map(a=>`<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('')}</select></label>
 <label>Amount (USD)<input id="no_amt" inputmode="decimal"></label><label>Close date<input id="no_close" type="date" value="${esc(APP.today)}"></label>
 <div><button class="btn" data-act="newopp">Create opportunity</button></div></div><small class="sub">Starts at Prospecting, owned by the acting person.</small></div>`}
function newLeadForm(){return `<div class="card" style="margin-bottom:12px"><h2>New lead</h2><div class="form">
 <label>Name<input id="nl_name"></label><label>Source<select id="nl_src">${['Web','Referral','Trade show','Outbound','Partner'].map(s=>`<option>${s}</option>`).join('')}</select></label>
 <label>Email<input id="nl_mail"></label><div><button class="btn" data-act="newlead">Create lead</button></div></div></div>`}

function holds(){const hs=DATA.holds.filter(h=>!T||h.held_at<=T);
 return `<h1>Exceptions and holds</h1><p class="sub">Changes the gate held back. The rest of each batch still landed. ${hs.length} held.</p>
 <div class="tbl"><table><thead><tr><th>Held at</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Why</th></tr></thead><tbody>
 ${hs.map(h=>`<tr><td>${esc(when(h.held_at))}</td><td>${pill(h.code,'p-amb')}</td><td>${esc(name(h.entity))}<br><small>${esc(h.entity)}</small></td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.reason)}</td></tr>`).join('')||'<tr><td colspan="6" class="empty">No holds</td></tr>'}
 </tbody></table></div>`}
function audit(){const bs=DATA.batches.filter(b=>!T||b.learned_at<=T);
 return `<h1>Audit trail</h1><p class="sub">Each batch is one recorded moment. Replaced values are archived, not deleted.</p>
 <div class="tbl"><table><thead><tr><th>Batch</th><th>Recorded</th><th>Source</th><th class="n">Admitted</th><th class="n">Held</th></tr></thead><tbody>
 ${bs.map(b=>`<tr><td>${esc(b.batch)}</td><td>${esc(when(b.learned_at))}</td><td>${esc(b.source||b.label)}</td><td class="n">${b.admitted}</td><td class="n">${b.held}</td></tr>`).join('')}
 </tbody></table></div>`}
function rules(){return `<h1>Rules and fields</h1><p class="sub">Every field is in the dictionary. Every change of status follows a rule. Both are data, in the pack folder.</p>
 <h2>Rules (rules.csv)</h2><div class="tbl" style="margin-bottom:14px"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Requires</th><th>Message</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td><code>${esc(r.requires)}</code> ${r.mode=='guard'?pill('guard','p-blue'):''}</td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div>
 <h2>Fields (dictionary.csv)</h2><div class="tbl"><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc(d.allowed)}</td><td>${esc(d.blank_meaning)}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- the record drawer ---------- */
function openDrawer(id){DRAWER=id;$('ws').classList.add('open');drawer()}
function closeDrawer(){DRAWER=null;$('ws').classList.remove('open')}
function history(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')).sort((a,b)=>a.learned_at.localeCompare(b.learned_at)||a.id-b.id)}
function drawer(){const e=S.ents[DRAWER];if(!e){closeDrawer();return}
 const h=history(DRAWER);const ro=T!=null;const dis=ro?' disabled':'';
 let body='';
 if(e.kind=='opp'){
  const idx=STAGES.indexOf(e.status);const open=e.open=='yes';const acts=(S.incoming[e.id+'|about']||[]).map(a=>S.ents[a]).filter(Boolean);
  const people_=people();
  body=`<div class="stages">${STAGES.map((s,i)=>`<div class="${i<=idx?'done':''} ${i==idx?'cur':''}">${esc(s)}</div>`).join('')}</div>
  <h3>Deal</h3><dl class="facts"><dt>Account</dt><dd>${esc(e.account_name)}</dd><dt>Amount</dt><dd>${money(e.amount)||'not set'}</dd><dt>Probability</dt><dd>${e.probability}%</dd>
  <dt>Weighted</dt><dd>${money(e.weighted)}</dd><dt>Close date</dt><dd>${esc(e.close_date)} ${e.overdue?pill('Past close date','p-bad'):''}</dd><dt>Owner</dt><dd>${esc(e.owner_name)}</dd>
  <dt>Approver</dt><dd>${e.approver?esc(name(e.approver)):'none yet'}</dd><dt>Next step</dt><dd>${esc(e.next_step)}</dd><dt>Loss reason</dt><dd>${esc(e.loss_reason)||'-'}</dd></dl>
  <h3>Move the deal</h3><div class="tools">
   ${open&&idx<4?`<button class="btn" data-act="advance"${dis}>Advance to ${esc(STAGES[idx+1])}</button>`:''}
   ${open&&idx==4?`<button class="btn" data-act="won"${dis}>Mark closed won</button>`:''}
   ${open&&idx>0&&idx<=4?`<button class="btn ghost" data-act="back"${dis}>Move back to ${esc(STAGES[idx-1])}</button>`:''}
   ${e.status=='Closed lost'?`<button class="btn ghost" data-act="reopen"${dis}>Reopen as Qualification</button>`:''}
   ${open?`<span class="tools"><input class="s" id="lossr" placeholder="Loss reason"><button class="btn danger" data-act="lost"${dis}>Mark lost</button></span>`:''}
  </div>
  <h3>Owner, approver and details</h3><div class="form">
   <label>Owner<select id="f_owner">${people_.map(p=>`<option value="${esc(p.id)}" ${p.id==e.owner?'selected':''}>${esc(p.name)}</option>`).join('')}</select></label>
   <label>Approver<select id="f_appr"><option value="">none</option>${people_.map(p=>`<option value="${esc(p.id)}" ${p.id==e.approver?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}</select></label>
   <label>Amount (USD)<input class="s" id="f_amt" value="${esc(e.amount)}"></label>
   <label>Close date<input class="s" id="f_close" type="date" value="${esc(e.close_date)}"></label>
   <label>Next step<input class="s" id="f_next" value="${esc(e.next_step)}"></label>
   <div><button class="btn" data-act="savedeal"${dis}>Save details</button></div></div>
  <h3>Log an activity</h3><div class="form">
   <label>Type<select id="a_type">${['Call','Meeting','Email','Demo','Task'].map(s=>`<option>${s}</option>`).join('')}</select></label>
   <label>Subject<input class="s" id="a_subj"></label><label>Date<input class="s" id="a_date" type="date" value="${esc(APP.today)}"></label>
   <div><button class="btn" data-act="logact"${dis}>Log activity</button></div></div>
  <h3>Activities (${acts.length})</h3><ul class="feed">${acts.map(a=>`<li>${esc(a.subject)} <small>${esc(a.activity_type)} ${esc(a.activity_date)}</small> ${pill(a.status)} ${a.status=='Planned'?`<button class="btn sm ghost" data-act="done" data-id="${esc(a.id)}"${dis}>Mark done</button>`:''}</li>`).join('')||'<li class="empty">None yet</li>'}</ul>`;
 }else if(e.kind=='account'){
  const contacts=(S.incoming[e.id+'|works_at']||[]).map(c=>S.ents[c]).filter(Boolean);
  const opps=(S.incoming[e.id+'|at']||[]).map(c=>S.ents[c]).filter(Boolean);
  body=`<h3>Account</h3><dl class="facts"><dt>Industry</dt><dd>${esc(e.industry)}</dd><dt>Type</dt><dd>${esc(e.type)}</dd><dt>Region</dt><dd>${esc(e.region)}</dd>
  <dt>Annual revenue</dt><dd>${money(e.annual_revenue)||'unknown'}</dd><dt>Employees</dt><dd>${esc(e.employees)}</dd><dt>Website</dt><dd>${esc(e.website)}</dd>
  <dt>Open pipeline</dt><dd>${money(e.open_pipeline)}</dd><dt>Won</dt><dd>${money(e.won_value)}</dd></dl>
  <h3>Opportunities</h3><ul class="feed">${opps.map(o=>`<li><a href="#" data-open="${esc(o.id)}">${esc(o.name)}</a> ${pill(o.status)} ${money(o.amount)}</li>`).join('')||'<li class="empty">None</li>'}</ul>
  <h3>Contacts</h3><ul class="feed">${contacts.map(c=>`<li><b>${esc(c.name)}</b> - ${esc(c.title)}<br><small>${esc(c.email)}</small></li>`).join('')||'<li class="empty">None</li>'}</ul>`;
 }else if(e.kind=='lead'){
  const nxt=LEAD_NEXT[e.status];
  body=`<dl class="facts"><dt>Source</dt><dd>${esc(e.lead_source)}</dd><dt>Email</dt><dd>${esc(e.email)||'none'}</dd><dt>Owner</dt><dd>${esc(e.owner_name)}</dd></dl>
  <h3>Move the lead</h3><div class="tools">
   ${nxt?`<button class="btn" data-act="leadnext"${dis}>${esc(e.status=='Qualified'?'Convert':'Move to '+nxt)}</button>`:''}
   ${e.status!='Disqualified'&&e.status!='Converted'?`<button class="btn danger" data-act="disqualify"${dis}>Disqualify</button>`:''}
   ${e.status=='Disqualified'?`<button class="btn ghost" data-act="reopenlead"${dis}>Reopen as Working</button>`:''}
  </div>`;
 }else if(e.kind=='activity'){
  body=`<dl class="facts"><dt>Type</dt><dd>${esc(e.activity_type)}</dd><dt>Date</dt><dd>${esc(e.activity_date)} ${e.overdue?pill('Overdue','p-bad'):''}</dd><dt>Regarding</dt><dd>${esc(e.regarding_name)}</dd><dt>Owner</dt><dd>${esc(e.owner_name)}</dd><dt>Status</dt><dd>${pill(e.status)}</dd></dl>
  ${e.status=='Planned'?`<div class="tools"><button class="btn" data-act="done" data-id="${esc(e.id)}"${dis}>Mark done</button></div>`:''}`;
 }
 $('wsin').innerHTML=`<div class="wshead"><button class="x" data-act="close" aria-label="Close">&times;</button><div class="sub" style="margin:0">${esc(e.kind)} ${esc(e.id)}</div>
  <h2 style="font-size:20px;margin:4px 0 0">${esc(e.name||e.subject)}</h2>${ro?'<div class="sub" style="margin:6px 0 0;color:var(--amber)">Read-only: viewing the past</div>':''}</div>
  <div class="wsbody">${body}<div><h3>History (archived values stay)</h3><div class="hist">${h.map(r=>`<div class="${r.superseded_at?'old':''}"><b>${esc(r.attr)}</b> = ${esc(r.value)} <small>${esc(r.source)} - ${esc(when(r.learned_at))}${r.superseded_at?' (replaced)':''}</small></div>`).join('')}</div></div></div>`}

/* ---------- actions (each one is one change through the gate) ---------- */
function newId(prefix){return prefix+':'+uid()}
function edgeRows(eid,from,kindName,to){return [['from',from],['kind',kindName],['to',to],['rule','set by Derpy CRM page']].map(([a,v])=>({entity:eid,attr:a,value:v}))}
$('wsin').onclick=e=>{const b=e.target.closest('[data-act]');if(!b)return;const a=b.dataset.act;const id=b.dataset.id||DRAWER;const v=(x)=>($(x)||{}).value||'';
 const cur=S.ents[id];
 if(a=='close')return closeDrawer();
 if(a=='advance'){const i=STAGES.indexOf(cur.status);return act([{entity:id,attr:'status',value:STAGES[i+1]}],'Moved to '+STAGES[i+1])}
 if(a=='back'){const i=STAGES.indexOf(cur.status);return act([{entity:id,attr:'status',value:STAGES[i-1]}],'Moved back to '+STAGES[i-1])}
 if(a=='won')return act([{entity:id,attr:'status',value:'Closed won'}],'Marked closed won');
 if(a=='reopen')return act([{entity:id,attr:'status',value:'Qualification'}],'Reopened');
 if(a=='lost')return act([{entity:id,attr:'loss_reason',value:v('lossr').trim()},{entity:id,attr:'status',value:'Closed lost'}],'Marked lost');
 if(a=='savedeal'){const rows=[{entity:id,attr:'owner',value:v('f_owner')},{entity:id,attr:'approver',value:v('f_appr')},{entity:id,attr:'next_step',value:v('f_next')}];
   if(v('f_amt').trim())rows.push({entity:id,attr:'amount',value:v('f_amt').trim()});
   if(v('f_close'))rows.push({entity:id,attr:'close_date',value:v('f_close')});
   return act(rows,'Deal details saved')}
 if(a=='logact'){const subj=v('a_subj').trim();if(!subj)return toast('Give the activity a subject',true);const aid=newId('activity');
   return act([{entity:aid,attr:'kind',value:'activity'},{entity:aid,attr:'subject',value:subj},{entity:aid,attr:'activity_type',value:v('a_type')},
    {entity:aid,attr:'activity_date',value:v('a_date')},{entity:aid,attr:'status',value:'Planned'},{entity:aid,attr:'owner',value:ME},
    ...edgeRows('edge:about:'+aid,aid,'about',id)],'Activity logged')}
 if(a=='done')return act([{entity:b.dataset.id||id,attr:'status',value:'Done'}],'Marked done');
 if(a=='leadnext')return act([{entity:id,attr:'status',value:LEAD_NEXT[cur.status]}],'Lead moved to '+LEAD_NEXT[cur.status]);
 if(a=='disqualify')return act([{entity:id,attr:'status',value:'Disqualified'}],'Lead disqualified');
 if(a=='reopenlead')return act([{entity:id,attr:'status',value:'Working'}],'Lead reopened');
};
document.addEventListener('click',e=>{
 const r=e.target.closest('[data-rv]');if(r){const[k,v]=r.dataset.rv.split(':');RV[k]=v;render();return}
 const a=e.target.closest('#main [data-act]');if(a){const id=a.dataset.id;const v=k=>(document.getElementById(k)||{}).value||'';
   if(a.dataset.act=='done')return act([{entity:id,attr:'status',value:'Done'}],'Marked done');
   if(a.dataset.act=='newopp'){const nm=v('no_name').trim(),amt=v('no_amt').trim();if(!nm)return toast('Give the opportunity a name',true);const oid=newId('opp');
     const rows=[{entity:oid,attr:'kind',value:'opp'},{entity:oid,attr:'name',value:nm},{entity:oid,attr:'status',value:'Prospecting'},
      {entity:oid,attr:'close_date',value:v('no_close')},{entity:oid,attr:'owner',value:ME},...edgeRows('edge:at:'+oid,oid,'at',v('no_acct'))];
     if(amt)rows.push({entity:oid,attr:'amount',value:amt});
     return act(rows,'Opportunity created')}
   if(a.dataset.act=='newlead'){const nm=v('nl_name').trim();if(!nm)return toast('Give the lead a name',true);const lid=newId('lead');
     const rows=[{entity:lid,attr:'kind',value:'lead'},{entity:lid,attr:'name',value:nm},{entity:lid,attr:'lead_source',value:v('nl_src')},{entity:lid,attr:'status',value:'New'},{entity:lid,attr:'owner',value:ME}];
     if(v('nl_mail').trim())rows.push({entity:lid,attr:'email',value:v('nl_mail').trim()});
     return act(rows,'Lead created')}
 }
 const o=e.target.closest('[data-open]');if(o){e.preventDefault();openDrawer(o.dataset.open)}
});
document.addEventListener('input',e=>{if(e.target.id=='q'){Q=e.target.value;render();const q=$('q');if(q){q.focus();q.setSelectionRange(Q.length,Q.length)}}});
$('ws').addEventListener('click',e=>{if(e.target===$('ws'))closeDrawer()});
window.addEventListener('keydown',e=>{if(e.key=='Escape')closeDrawer()});
refresh();
