/* Anchorpoint Sales Cloud: the screens only. Accounts, leads, opportunities, cases, activities, their history, the
   stage and status rules, saved list filters and the expression language all come from the DERPYBase row store
   (pack CSVs, rowcore.js). Every change goes through core.commit(), so the dictionary, rules.csv and the kernel's
   holds decide what is stored and what is held. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const APP=DATA.app;
const core=RowCore(DATA,{storageKey:'anchorpoint-crm-v1'});
const replayed=core.replay();
const VDEF=Object.fromEntries(DATA.views.map(v=>[v.id,v]));
const STAGES=['Prospecting','Qualification','Proposal','Negotiation','Closed Won','Closed Lost'];
const PILL={'New':'p-blue','Working':'p-amb','Qualified':'p-ok','Converted':'p-ok','Disqualified':'p-bad','Open':'p-blue','Waiting':'p-amb','Resolved':'p-ok','Closed':'','Done':'p-ok','Customer':'p-ok','Prospect':'p-blue','Churned':'p-bad','Closed Won':'p-ok','Closed Lost':'p-bad','Prospecting':'','Qualification':'p-blue','Proposal':'p-amb','Negotiation':'p-amb','Critical':'p-bad','High':'p-amb'};
let ME;try{ME=localStorage.getItem('anchorpoint-me')||'user:rhea'}catch(e){ME='user:rhea'}
let S=null,VIEW=location.hash.slice(1)||'dashboard',OPEN=null,HOLDF='',LF={opps:'opps_open',leads:'leads_active',cases:'open',acts:'open'};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const nm=id=>{const e=S.ents[id];return e?(e.name||e.subject||id):(id||'')};
const money=v=>v===''||v==null||isNaN(+v)?'':'$'+Math.round(+v).toLocaleString('en-US');
const pill=s=>s?`<span class="pill ${PILL[s]??''}">${esc(s)}</span>`:'';
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const sumOf=(xs,f)=>xs.reduce((s,x)=>s+(+x[f]||0),0);
const inc=(id,k)=>(S.incoming[id+'|'+k]||[]).map(x=>S.ents[x]).filter(Boolean);
const users=()=>kind('user').sort((a,b)=>a.name.localeCompare(b.name));
const userOpts=(sel,blank)=>(blank?`<option value="">${esc(blank)}</option>`:'')+users().map(u=>`<option value="${u.id}"${u.id==sel?' selected':''}>${esc(u.name)}</option>`).join('');
const opts=(list,sel,blank)=>(blank!=null?`<option value="">${esc(blank)}</option>`:'')+list.map(x=>`<option${x==sel?' selected':''}>${esc(x)}</option>`).join('');
const allowedOf=(attr)=>(DATA.dictionary.find(d=>d.attr==attr)?.allowed||'').split('|').filter(Boolean);
const nextStates=(attr,cur)=>{const t=[];DATA.rules.forEach(r=>{if(r.attr==attr&&r.from!='(new)'&&(r.from==cur||r.from=='*')&&r.to!='*'&&r.to!=cur&&!t.includes(r.to))t.push(r.to)});return t};
const val=id=>($(id)?.value??'').trim();
const field=(f,label,html)=>`<label>${label}${html}</label>`;
const input=(f,label,v,type='text')=>field(f,label,`<input data-f="${f}" type="${type}" value="${esc(v??'')}">`);
const select=(f,label,options)=>field(f,label,`<select data-f="${f}">${options}</select>`);
const table=(heads,rows)=>`<table><thead><tr>${heads.map(h=>`<th class="${h[1]?'num':''}">${h[0]}</th>`).join('')}</tr></thead><tbody>${rows.length?rows.join(''):`<tr><td colspan="${heads.length}" class="muted">Nothing here yet.</td></tr>`}</tbody></table>`;
const row=(id,cells)=>`<tr data-o="${esc(id)}">${cells.map(c=>`<td class="${c[1]?'num':''}">${c[0]}</td>`).join('')}</tr>`;
function refresh(){S=core.stateAt(null,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4800)}
/* one door: every action is one change to the store, decided by the gate */
function act(rows,label){
 const r=core.commit(rows,{source:'Anchorpoint page ('+nm(ME)+')',me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(x=>!x.why.startsWith('waits'))||r.held[0];toast('Held at the gate ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
function newId(prefix,base){const s=String(base||'record').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,28)||'record';
 let id=prefix+':'+s,n=2;while(S.ents[id]||DATA.store.some(r=>r.entity==id))id=prefix+':'+s+'-'+n++;return id}
const rowsOf=(id,obj)=>Object.entries(obj).filter(([k,v])=>v!==''&&v!=null).map(([a,v])=>({entity:id,attr:a,value:String(v)}));
const linkRows=(from,kindName,to)=>{const e='edge:'+kindName+':'+from;return[{entity:e,attr:'from',value:from},{entity:e,attr:'kind',value:kindName},{entity:e,attr:'to',value:to},{entity:e,attr:'rule',value:'set by Anchorpoint page'}]};
/* the fields of the open record that the user changed (inputs marked data-f) */
function changed(id){const e=S.ents[id]||{};return[...document.querySelectorAll('#wsin [data-f]')].map(i=>({entity:id,attr:i.dataset.f,value:i.value.trim(),cur:e[i.dataset.f]??''})).filter(x=>x.value!==String(x.cur)).map(({entity,attr,value})=>({entity,attr,value}))}

/* ---------- screens ---------- */
function dashboard(){
 const opps=kind('opportunity'),open=opps.filter(o=>o.is_open=='yes'),won=opps.filter(o=>o.stage=='Closed Won');
 const cases=kind('case').filter(c=>c.is_open=='yes'),leads=kind('lead').filter(l=>['New','Working','Qualified'].includes(l.status));
 const overdue=open.filter(o=>o.overdue),approve=opps.filter(o=>o.discount_flag&&o.is_open=='yes');
 const acts=kind('activity').filter(a=>a.overdue);
 const max=Math.max(1,...STAGES.map(s=>sumOf(opps.filter(o=>o.stage==s),'amount')));
 const tiles=[['Open pipeline',money(sumOf(open,'amount')),open.length+' open deals'],['Weighted forecast',money(sumOf(open,'weighted')),'by stage probability'],
  ['Won',money(sumOf(won,'amount')),won.length+' won deals'],['Open cases',cases.length,cases.filter(c=>c.sla_flag).length+' to escalate'],
  ['Active leads',leads.length,'new, working or qualified'],['Overdue deals',overdue.length,'close date has passed']];
 const funnel=STAGES.map(s=>{const xs=opps.filter(o=>o.stage==s);return `<tr><td>${pill(s)}</td><td class="num">${xs.length}</td><td class="num">${money(sumOf(xs,'amount'))}</td><td style="width:40%"><div class="bar" style="width:${Math.round(100*sumOf(xs,'amount')/max)}%"></div></td></tr>`}).join('');
 const item=(id,t)=>`<li><a href="#" data-o="${esc(id)}">${esc(nm(id))}</a> <span class="muted">${esc(t)}</span></li>`;
 const att=[...overdue.map(o=>item(o.id,'deal past its close date, '+money(o.amount))),...approve.map(o=>item(o.id,'discount over the limit, needs a sales manager')),
  ...cases.filter(c=>c.sla_flag).map(c=>item(c.id,'case to escalate ('+c.priority+')')),...acts.map(a=>item(a.id,'activity overdue'))];
 return `<h1>Dashboard</h1><p class="sub">Live from the row store. Rules, forecast probabilities and the discount limit come from the pack (app.csv, rules.csv, computed.csv).</p>
 <div class="tiles">${tiles.map(t=>`<div class="tile"><span>${t[0]}</span><b>${t[1]}</b><span>${t[2]}</span></div>`).join('')}</div>
 <h3>Pipeline by stage</h3>${table([['Stage'],['Deals',1],['Amount',1],['']],funnel?[funnel]:[])}
 <h3>Needs attention</h3><div class="card"><ul class="plain">${att.join('')||'<li class="muted">Nothing needs attention.</li>'}</ul></div>`}

function accounts(){
 const xs=Object.values(S.ents).filter(e=>e.kind=='account').sort((a,b)=>a.name.localeCompare(b.name));
 const rows=xs.map(a=>row(a.id,[[esc(a.name)],[esc(a.industry)],[pill(a.lifecycle)],[esc(nm(a.owner))],[a.contacts,1],[money(a.open_pipeline),1],[money(a.won_total),1],[a.open_cases,1]]));
 return `<h1>Accounts</h1><p class="sub">Companies we sell to. Click a row for its contacts, deals and cases.</p>
 <details class="newform"><summary>New account</summary><div class="grid">
  ${field('a_name','Name',`<input id="a_name">`)}${field('a_ind','Industry',`<select id="a_ind">${opts(allowedOf('industry'),'','not recorded')}</select>`)}
  ${field('a_tier','Tier',`<select id="a_tier">${opts(allowedOf('tier'),'','no tier')}</select>`)}${field('a_city','City',`<input id="a_city">`)}
  ${field('a_owner','Owner',`<select id="a_owner">${userOpts(ME,'unassigned')}</select>`)}
 </div><div class="btns"><button class="primary" data-a="new-account">Create account</button></div></details>
 ${table([['Account'],['Industry'],['Lifecycle'],['Owner'],['Contacts',1],['Open pipeline',1],['Won',1],['Open cases',1]],rows)}`}

function leads(){
 const xs=vlist(LF.leads==='leads_all'?'leads_all':'leads_active');
 const rows=xs.map(l=>row(l.id,[[esc(l.name)],[esc(l.company)],[pill(l.status)],[esc(l.lead_source||'')],[esc(nm(l.owner))]]));
 return `<h1>Leads</h1><p class="sub">People who might buy. A lead must have an email address before it can be qualified, and it converts into an account and contact.</p>
 <div class="filters"><button data-lf="leads" data-val="leads_active" class="${LF.leads=='leads_active'?'on':''}">Active</button><button data-lf="leads" data-val="leads_all" class="${LF.leads=='leads_all'?'on':''}">All</button></div>
 <details class="newform"><summary>New lead</summary><div class="grid">
  ${field('l_name','Name',`<input id="l_name">`)}${field('l_company','Company',`<input id="l_company">`)}${field('l_email','Email',`<input id="l_email">`)}
  ${field('l_source','Source',`<select id="l_source">${opts(allowedOf('lead_source'),'','source not recorded')}</select>`)}
  ${field('l_owner','Owner',`<select id="l_owner">${userOpts(ME,'unassigned')}</select>`)}
 </div><div class="btns"><button class="primary" data-a="new-lead">Create lead</button></div></details>
 ${table([['Name'],['Company'],['Status'],['Source'],['Owner']],rows)}`}

function opps(){
 const xs=vlist(LF.opps);
 const rows=xs.map(o=>row(o.id,[[esc(o.name)],[esc(nm(o.account))],[pill(o.stage)],[money(o.amount),1],[money(o.weighted),1],[esc(o.close_date||'')],[esc(nm(o.owner))],[(o.overdue?pill('overdue'):'')+(o.discount_flag?pill('needs approval'):'')]]));
 const f=[['opps_open','Open'],['opps_overdue','Overdue'],['opps_approval','Needs discount approval'],['opps_won','Won'],['opps_all','All']];
 return `<h1>Opportunities</h1><p class="sub">Deals moving through the stages. A deal moves only along the paths in rules.csv, and a guard names what is missing.</p>
 <div class="filters">${f.map(x=>`<button data-lf="opps" data-val="${x[0]}" class="${LF.opps==x[0]?'on':''}">${x[1]}</button>`).join('')}</div>
 <details class="newform"><summary>New opportunity</summary><div class="grid">
  ${field('o_name','Name',`<input id="o_name">`)}${field('o_account','Account',`<select id="o_account">${accountOpts('')}</select>`)}
  ${field('o_amount','Amount (USD)',`<input id="o_amount" type="number" step="0.01">`)}${field('o_close','Close date',`<input id="o_close" type="date">`)}
  ${field('o_owner','Owner',`<select id="o_owner">${userOpts(ME,'unassigned')}</select>`)}
 </div><div class="btns"><button class="primary" data-a="new-opp">Create opportunity (starts at Prospecting)</button></div></details>
 ${table([['Opportunity'],['Account'],['Stage'],['Amount',1],['Weighted',1],['Close'],['Owner'],['Flags']],rows)}`}

function cases(){
 const xs=vlist(LF.cases==='open'?'cases_open':'all:case');
 const rows=xs.map(c=>row(c.id,[[esc(c.subject)],[esc(nm(c.account))],[pill(c.priority)],[pill(c.status)],[esc(nm(c.owner))],[c.sla_flag?pill('escalate'):'']]));
 return `<h1>Cases</h1><p class="sub">Support cases. A case needs a resolution before it can be resolved.</p>
 <div class="filters"><button data-lf="cases" data-val="open" class="${LF.cases=='open'?'on':''}">Open</button><button data-lf="cases" data-val="all" class="${LF.cases=='all'?'on':''}">All</button></div>
 <details class="newform"><summary>New case</summary><div class="grid">
  ${field('c_subject','Subject',`<input id="c_subject">`)}${field('c_account','Account',`<select id="c_account">${accountOpts('')}</select>`)}
  ${field('c_priority','Priority',`<select id="c_priority">${opts(allowedOf('priority'),'Medium')}</select>`)}
  ${field('c_owner','Owner',`<select id="c_owner">${userOpts(ME,'unassigned')}</select>`)}
 </div><div class="btns"><button class="primary" data-a="new-case">Open case</button></div></details>
 ${table([['Subject'],['Account'],['Priority'],['Status'],['Owner'],['Flags']],rows)}`}

function activities(){
 const xs=vlist(LF.acts==='all'?'all:activity':'acts_open');
 const rows=xs.map(a=>row(a.id,[[esc(a.subject)],[esc(a.activity_type)],[esc(a.due||'')],[pill(a.status)],[esc(nm(a.regarding))],[a.overdue?pill('overdue'):'']]));
 const about=Object.values(S.ents).filter(e=>e.kind=='opportunity'||e.kind=='account').map(e=>`<option value="${e.id}">${esc(e.name)}</option>`).join('');
 return `<h1>Activities</h1><p class="sub">Calls, emails, meetings and tasks, each about one account or deal.</p>
 <div class="filters"><button data-lf="acts" data-val="open" class="${LF.acts=='open'?'on':''}">Open</button><button data-lf="acts" data-val="all" class="${LF.acts=='all'?'on':''}">All</button></div>
 <details class="newform"><summary>Log activity</summary><div class="grid">
  ${field('v_subject','Subject',`<input id="v_subject">`)}${field('v_type','Type',`<select id="v_type">${opts(allowedOf('activity_type'),'Call')}</select>`)}
  ${field('v_due','Due',`<input id="v_due" type="date">`)}${field('v_about','About',`<select id="v_about"><option value="">choose</option>${about}</select>`)}
  ${field('v_owner','Owner',`<select id="v_owner">${userOpts(ME,'unassigned')}</select>`)}
 </div><div class="btns"><button class="primary" data-a="new-act">Save activity</button></div></details>
 ${table([['Subject'],['Type'],['Due'],['Status'],['About'],['Flags']],rows)}`}

function holds(){
 const codes=[...new Set(DATA.holds.map(h=>h.code))].sort();
 const hs=DATA.holds.filter(h=>!HOLDF||h.code==HOLDF).slice().reverse();
 const rows=hs.map(h=>`<tr><td>${esc(h.held_at?.replace('T',' ').replace('Z',''))}</td><td>${esc(h.entity)}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td><code>${esc(h.code)}</code></td><td>${esc(h.reason)}</td></tr>`);
 return `<h1>Held changes</h1><p class="sub">Changes the gate would not store. Nothing is lost: each one is kept with its reason, and the record stays as it was.</p>
 <div class="filters"><select id="holdf"><option value="">All codes (${DATA.holds.length})</option>${codes.map(c=>`<option${c==HOLDF?' selected':''}>${esc(c)}</option>`).join('')}</select></div>
 ${table([['Recorded'],['Record'],['Field'],['Value'],['Code'],['Reason']],rows)}`}

function historyView(){
 const rows=DATA.store.slice().sort((a,b)=>b.id-a.id).slice(0,200).map(r=>`<tr><td>${esc(when(r.learned_at))}</td><td>${esc(r.entity)}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.superseded_at?'<span class="muted">archived</span>':'current'}</td></tr>`);
 return `<h1>History</h1><p class="sub">Every fact, link and change in the store, newest first. A change replaces the current value and keeps the old row (${DATA.store.filter(r=>r.superseded_at).length} archived). ${replayed?replayed+' page changes were replayed from this browser.':''}</p>
 ${table([['Recorded'],['Record'],['Field'],['Value'],['Source'],['Origin'],['State']],rows)}`}

function rulesView(){
 const rr=DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td><code>${esc(r.requires||'')}</code></td><td>${esc(r.mode||'path')}</td><td>${esc(r.message||'')}</td></tr>`);
 const dd=DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc(d.allowed||'')}</td></tr>`);
 return `<h1>Rules and dictionary</h1><p class="sub">The business rules are rows in the pack (rules.csv, dictionary.csv). The page and the build run the same gate over them.</p>
 <h3>Transition rules (${DATA.rules.length})</h3>${table([['Field'],['From'],['To'],['Requires'],['Mode'],['Message']],rr)}
 <h3>Dictionary (${DATA.dictionary.length} attributes)</h3>${table([['Attribute'],['Meaning'],['Type'],['Allowed values']],dd)}`}

const VIEWS={dashboard,accounts,leads,opps,cases,activities,holds,history:historyView,rules:rulesView};

/* saved lists: a views.csv filter, or every record of a kind ("all:<kind>") */
function vlist(id){
 let kindName,filter=null,sort='name';
 if(id.startsWith('all:')){kindName=id.slice(4);sort=kindName=='case'?'subject':kindName=='activity'?'due':'name'}
 else{const v=VDEF[id];kindName=v.entity_kind;filter=v.filter;sort=v.sort||'name'}
 let xs=Object.values(S.ents).filter(e=>e.kind==kindName);
 if(filter)xs=xs.filter(e=>{try{return !!ev(X(filter),e,S)}catch(_){return false}});
 return xs.sort((a,b)=>String(a[sort]??a.name??'').localeCompare(String(b[sort]??b.name??''))||a.id.localeCompare(b.id));
}
const accountOpts=sel=>`<option value="">choose an account</option>`+Object.values(S.ents).filter(e=>e.kind=='account').sort((a,b)=>a.name.localeCompare(b.name)).map(a=>`<option value="${a.id}"${a.id==sel?' selected':''}>${esc(a.name)}</option>`).join('');

/* ---------- workspace (the open record) ---------- */
function wsHead(e,extra){return `<div class="wshead"><h2>${esc(e.name||e.subject)}</h2>${extra||''}<button class="x" data-a="close" title="Close">×</button></div>`}
function wsAccount(e){
 const opps=inc(e.id,'opp_of'),cs=inc(e.id,'case_of'),ct=inc(e.id,'works_at');
 const moves=nextStates('lifecycle',e.lifecycle).map(t=>`<button data-a="move" data-id="${e.id}" data-attr="lifecycle" data-to="${t}">Set to ${t}</button>`).join('');
 return wsHead(e,pill(e.lifecycle))+`<div class="kpis"><span>Open pipeline <b>${money(e.open_pipeline)}</b></span><span>Won <b>${money(e.won_total)}</b></span><span>Open cases <b>${e.open_cases}</b></span><span>Contacts <b>${e.contacts}</b></span></div>
 <div class="grid">${input('name','Name',e.name)}${select('industry','Industry',opts(allowedOf('industry'),e.industry,'not recorded'))}${select('tier','Tier',opts(allowedOf('tier'),e.tier,'no tier'))}${input('city','City',e.city)}${select('owner','Owner',userOpts(e.owner,'unassigned'))}</div>
 <div class="btns"><button class="primary" data-a="save" data-id="${e.id}">Save changes</button></div>
 <h3>Lifecycle</h3><div class="btns">${moves||'<span class="muted">No further lifecycle changes.</span>'}</div>
 <h3>Contacts</h3><ul class="plain">${ct.map(c=>`<li><a href="#" data-o="${c.id}">${esc(c.name)}</a> <span class="muted">${esc(c.title||'')}</span></li>`).join('')||'<li class="muted">None yet.</li>'}</ul>
 <details class="newform"><summary>Add contact</summary><div class="grid"><label>Name<input id="k_name"></label><label>Title<input id="k_title"></label><label>Email<input id="k_email"></label></div><div class="btns"><button class="primary" data-a="add-contact" data-id="${e.id}">Add contact</button></div></details>
 <h3>Opportunities</h3><ul class="plain">${opps.map(o=>`<li><a href="#" data-o="${o.id}">${esc(o.name)}</a> ${pill(o.stage)} ${money(o.amount)}</li>`).join('')||'<li class="muted">None yet.</li>'}</ul>
 <h3>Cases</h3><ul class="plain">${cs.map(c=>`<li><a href="#" data-o="${c.id}">${esc(c.subject)}</a> ${pill(c.status)}</li>`).join('')||'<li class="muted">None yet.</li>'}</ul>
 <h3>History</h3>${histList(e.id)}`}
function wsOpp(e){
 const acct=S.ents[e.account]||{};
 const moves=nextStates('stage',e.stage).map(t=>`<button data-a="move" data-id="${e.id}" data-attr="stage" data-to="${t}">${t=='Closed Lost'?'Close as lost':'Move to '+t}</button>`).join('');
 return wsHead(e,pill(e.stage))+`<div class="kpis"><span>Account <b><a href="#" data-o="${acct.id||''}">${esc(acct.name||'none')}</a></b></span><span>Probability <b>${e.prob}%</b></span><span>Weighted <b>${money(e.weighted)}</b></span><span>${e.forecast}</span></div>
 <div class="grid">${input('name','Name',e.name)}${input('amount','Amount (USD)',e.amount,'number')}${input('close_date','Close date',e.close_date,'date')}${input('next_step','Next step',e.next_step)}
 ${input('discount_pct','Discount %',e.discount_pct,'number')}${select('contract_signed','Contract signed',opts(allowedOf('contract_signed'),e.contract_signed,'not signed'))}
 ${select('approved_by','Discount approved by',userOpts(e.approved_by,'no approver'))}${select('loss_reason','Loss reason',opts(allowedOf('loss_reason'),e.loss_reason,'no loss reason'))}${select('owner','Owner',userOpts(e.owner,'unassigned'))}</div>
 <div class="btns"><button class="primary" data-a="save" data-id="${e.id}">Save changes</button></div>
 <h3>Move the deal</h3><div class="btns">${moves||'<span class="muted">This deal is closed.</span>'}</div>
 <p class="tag">A move saves the fields above in the same change, so a guard can see them. Example: fill in the next step, then move to Negotiation.</p>
 <h3>History</h3>${histList(e.id)}`}
function wsLead(e){
 const moves=nextStates('status',e.status).filter(t=>t!='Converted').map(t=>`<button data-a="move" data-id="${e.id}" data-attr="status" data-to="${t}">Set to ${t}</button>`).join('');
 const conv=e.status=='Qualified'?`<h3>Convert</h3><p class="tag">Creates an account and a contact from this lead, links them, and marks the lead Converted, all as one change.</p><div class="grid">${field('cv_ind','Industry of the new account',`<select id="cv_ind">${opts(allowedOf('industry'),'Software')}</select>`)}</div><div class="btns"><button class="primary" data-a="convert" data-id="${e.id}">Convert lead</button></div>`:'';
 return wsHead(e,pill(e.status))+`<div class="kpis"><span>Company <b>${esc(e.company)}</b></span><span>Source <b>${esc(e.lead_source||'')}</b></span></div>
 <div class="grid">${input('name','Name',e.name)}${input('company','Company',e.company)}${input('email','Email',e.email,'email')}${select('owner','Owner',userOpts(e.owner,'unassigned'))}</div>
 <div class="btns"><button class="primary" data-a="save" data-id="${e.id}">Save changes</button></div>
 <h3>Status</h3><div class="btns">${moves||'<span class="muted">No further status changes.</span>'}</div>${conv}
 <h3>History</h3>${histList(e.id)}`}
function wsCase(e){
 const acct=S.ents[e.account]||{};
 const moves=nextStates('status',e.status).map(t=>`<button data-a="move" data-id="${e.id}" data-attr="status" data-to="${t}">${t=='Resolved'?'Resolve':'Set to '+t}</button>`).join('');
 return wsHead(e,pill(e.status))+`<div class="kpis"><span>Account <b><a href="#" data-o="${acct.id||''}">${esc(acct.name||'none')}</a></b></span><span>Priority ${pill(e.priority)}</span></div>
 <div class="grid">${input('subject','Subject',e.subject)}${select('priority','Priority',opts(allowedOf('priority'),e.priority))}${select('owner','Owner',userOpts(e.owner,'unassigned'))}${input('resolution','Resolution',e.resolution&&e.resolution!='no resolution yet'?e.resolution:'')}</div>
 <div class="btns"><button class="primary" data-a="save" data-id="${e.id}">Save changes</button></div>
 <h3>Status</h3><div class="btns">${moves||'<span class="muted">Closed.</span>'}</div>
 <p class="tag">Resolve saves the resolution you typed above, then moves the case, as one change.</p>
 <h3>History</h3>${histList(e.id)}`}
function wsAct(e){
 const about=S.ents[e.regarding]||{};
 const moves=nextStates('status',e.status).map(t=>`<button data-a="move" data-id="${e.id}" data-attr="status" data-to="${t}">${t=='Done'?'Mark done':'Reopen'}</button>`).join('');
 return wsHead(e,pill(e.status))+`<div class="kpis"><span>About <b><a href="#" data-o="${about.id||''}">${esc(about.name||'none')}</a></b></span><span>${esc(e.activity_type)} ${e.overdue?pill('overdue'):''}</span></div>
 <div class="grid">${input('subject','Subject',e.subject)}${input('due','Due',e.due,'date')}${select('owner','Owner',userOpts(e.owner,'unassigned'))}</div>
 <div class="btns"><button class="primary" data-a="save" data-id="${e.id}">Save changes</button></div>
 <h3>Status</h3><div class="btns">${moves||'<span class="muted">No further changes.</span>'}</div>
 <h3>History</h3>${histList(e.id)}`}
function histList(id){
 const rs=DATA.store.filter(r=>r.entity==id&&!r.entity.startsWith('edge:')).sort((a,b)=>b.id-a.id).slice(0,40);
 return `<ul class="plain">${rs.map(r=>`<li><span class="muted">${esc(when(r.learned_at))}</span> ${esc(r.attr)} = <b>${esc(r.value??'(blank)')}</b> <span class="tag">${esc(r.source)} (${esc(r.origin)})${r.superseded_at?', archived':''}</span></li>`).join('')||'<li class="muted">No history.</li>'}</ul>`}
function drawWs(){
 const e=OPEN&&S.ents[OPEN];
 if(!e){$('ws').className='ws';$('wsin').innerHTML='';return}
 const fn={account:wsAccount,opportunity:wsOpp,lead:wsLead,case:wsCase,activity:wsAct}[e.kind];
 $('wsin').innerHTML=fn?fn(e):wsHead(e)+'<p>This record cannot be shown.</p>';
 $('ws').className='ws open';
}
function openWs(id){OPEN=id;drawWs()}

/* ---------- actions ---------- */
const ACT={
 close(){OPEN=null;drawWs()},
 'new-account'(){const n=val('a_name');if(!n)return toast('An account needs a name',true);const id=newId('account',n);
  act([...rowsOf(id,{kind:'account',name:n,industry:val('a_ind'),tier:val('a_tier'),city:val('a_city'),owner:val('a_owner'),lifecycle:'Prospect'})],'Account created')},
 'new-lead'(){const n=val('l_name');if(!n)return toast('A lead needs a name',true);const id=newId('lead',n);
  act(rowsOf(id,{kind:'lead',name:n,company:val('l_company'),email:val('l_email'),lead_source:val('l_source'),owner:val('l_owner'),status:'New'}),'Lead created')},
 'new-opp'(){const n=val('o_name');if(!n)return toast('An opportunity needs a name',true);const a=val('o_account');if(!a)return toast('Choose the account first',true);
  const id=newId('opportunity',n);act([...rowsOf(id,{kind:'opportunity',name:n,stage:'Prospecting',amount:val('o_amount'),close_date:val('o_close'),owner:val('o_owner')}),...linkRows(id,'opp_of',a)],'Opportunity created')},
 'new-case'(){const s=val('c_subject');if(!s)return toast('A case needs a subject',true);const a=val('c_account');if(!a)return toast('Choose the account first',true);
  const id=newId('case',s);act([...rowsOf(id,{kind:'case',subject:s,priority:val('c_priority'),owner:val('c_owner'),status:'Open'}),...linkRows(id,'case_of',a)],'Case opened')},
 'new-act'(){const s=val('v_subject');if(!s)return toast('An activity needs a subject',true);const id=newId('activity',s);
  const rows=rowsOf(id,{kind:'activity',subject:s,activity_type:val('v_type'),due:val('v_due'),owner:val('v_owner'),status:'Open'});
  if(val('v_about'))rows.push(...linkRows(id,'about',val('v_about')));act(rows,'Activity saved')},
 save(d){const rows=changed(d.id);if(!rows.length)return toast('Nothing changed');act(rows,'Saved')},
 move(d){act([{entity:d.id,attr:d.attr,value:d.to},...changed(d.id)],'Moved to '+d.to)},
 'add-contact'(d){const n=val('k_name');if(!n)return toast('A contact needs a name',true);const id=newId('contact',n);
  act([...rowsOf(id,{kind:'contact',name:n,title:val('k_title'),email:val('k_email')}),...linkRows(id,'works_at',d.id)],'Contact added')},
 convert(d){const lead=S.ents[d.id];const aid=newId('account',lead.company||lead.name);const cid=newId('contact',lead.name);
  const rows=[...rowsOf(aid,{kind:'account',name:lead.company||lead.name,industry:val('cv_ind'),tier:'SMB',owner:lead.owner,lifecycle:'Prospect'}),
   ...rowsOf(cid,{kind:'contact',name:lead.name,email:lead.email}),...linkRows(cid,'works_at',aid),...linkRows(d.id,'converted_to',aid),{entity:d.id,attr:'status',value:'Converted'}];
  act(rows,'Lead converted')},
};

/* ---------- rendering and wiring ---------- */
function render(){
 $('title').textContent=APP.title;$('entity').textContent=APP.entity_name;document.title=APP.title;
 $('me').innerHTML=users().map(u=>`<option value="${u.id}"${u.id==ME?' selected':''}>${esc(u.name)}</option>`).join('');
 $('holdcnt').textContent=DATA.holds.length;
 if(!VIEWS[VIEW])VIEW='dashboard';
 document.querySelectorAll('nav button').forEach(b=>b.className=b.dataset.v==VIEW?'on':'');
 $('main').innerHTML=VIEWS[VIEW]();
 drawWs();
}
document.addEventListener('click',e=>{
 const a=e.target.closest('[data-a]');if(a){e.preventDefault();const h=ACT[a.dataset.a];if(h)h(a.dataset);return}
 const v=e.target.closest('[data-v]');if(v){e.preventDefault();VIEW=v.dataset.v;history.replaceState(null,'','#'+VIEW);OPEN=null;render();return}
 const f=e.target.closest('[data-lf]');if(f){LF[f.dataset.lf]=f.dataset.val;render();return}
 const o=e.target.closest('[data-o]');if(o&&o.dataset.o){e.preventDefault();openWs(o.dataset.o);return}
});
document.addEventListener('change',e=>{
 if(e.target.id=='me'){ME=e.target.value;try{localStorage.setItem('anchorpoint-me',ME)}catch(_){}refresh();toast('Now acting as '+nm(ME));return}
 if(e.target.id=='holdf'){HOLDF=e.target.value;render()}
});
refresh();
window.anchorpoint={core,state:()=>S,ME:()=>ME,setMe:m=>{ME=m;refresh()},open:id=>openWs(id),view:v=>{VIEW=v;render()}};
