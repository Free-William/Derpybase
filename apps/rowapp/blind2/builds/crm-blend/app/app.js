/* Larkspur Sales: the CRM screens (accounts, contacts, opportunities, tasks, holds, audit, rules).
   Every change goes through core.commit(), so the dictionary, rules.csv, the conflict rule and the holds decide it.
   Business rules live in pack/ (dictionary, rules, computed, views); this file only draws and wires buttons. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'larkspur-sales-v1'});
core.replay();
const APP=DATA.app;
const STAGES=['Prospecting','Qualification','Proposal','Negotiation','Closed Won','Closed Lost'];
const OPEN_STAGES=STAGES.slice(0,4);
const TASK_STATES=['Open','In progress','Done'];
let ME=(()=>{try{return localStorage.getItem('larkspur-me')||'person:marcus'}catch(e){return'person:marcus'}})();
let T=null,S=null,VIEW=location.hash.slice(1)||'home',RV='all',Q='',OPEN=null;
const isLive=()=>T==null;
const dis=()=>isLive()?'':'disabled';
const money=v=>{if(v===''||v==null||isNaN(+v))return'';return'$'+Math.round(+v).toLocaleString('en-US')};
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const people=()=>kind('user').sort((a,b)=>a.name.localeCompare(b.name));
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const pill=(s,cls)=>s?`<span class="pill ${cls||''}">${esc(s)}</span>`:'';
const stagePill=s=>pill(s,{'Closed Won':'p-ok','Closed Lost':'p-bad','Negotiation':'p-amb','Proposal':'p-vio','Qualification':'p-blue'}[s]||'');
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4800)}
function refresh(){S=core.stateAt(T,ME);render()}

/* one door: every user action is one change to the store, gated */
function act(rows,label,opt={}){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:opt.source||('Page: '+name(ME)),me:ME,label,resolve:!!opt.resolve});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(x=>!x.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}

/* holds and conflicts: a conflict is open until someone resolves it with a row whose source is "Resolved by ..." */
const holdsNow=()=>DATA.holds.filter(h=>!T||h.held_at<=T);
const resolved=h=>DATA.store.some(r=>r.entity==h.entity&&r.attr==h.attr&&/^Resolved by /.test(r.source)&&r.learned_at>h.held_at&&(!T||r.learned_at<=T));
const openConflicts=()=>holdsNow().filter(h=>h.code=='HOLD-CONFLICT'&&!resolved(h));
const holdsOn=id=>holdsNow().filter(h=>h.entity==id);
const openHold=id=>holdsOn(id).some(h=>h.code!='HOLD-CONFLICT'||!resolved(h));

/* ---------- header and navigation ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');
 $('banner').innerHTML=T==null?'':`Viewing the pipeline as it was known at <b>${esc(when(T))}</b>. Values, stages and holds are replayed from the store's two clocks; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('');
}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('larkspur-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};
const NAV=[['home','Home'],['accounts','Accounts'],['opps','Opportunities'],['tasks','Tasks'],['exceptions','Holds and conflicts'],['audit','Audit trail'],['rules','Rules and dictionary']];
function nav(){const cnt={exceptions:holdsNow().filter(h=>!(h.code=='HOLD-CONFLICT'&&resolved(h))).length,opps:kind('opportunity').filter(o=>OPEN_STAGES.includes(o.stage)).length,tasks:kind('task').filter(t=>t.task_status!='Done').length};
 $('nav').innerHTML='<h4>Sales</h4>'+NAV.map(([id,l],i)=>(i==5?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id||(VIEW=='account'&&id=='accounts')||(VIEW=='opp'&&id=='opps')?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;go(b.dataset.v)};
function go(v,id){VIEW=v;OPEN=id||null;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render();window.scrollTo(0,0)}

/* ---------- shared pieces ---------- */
function fieldHTML(e,f,label){const d=core.DIC[f]||{};const v=e[f]??'';const src=e._meta?.[f]?.source||'';
 let inp;
 if(f=='owner'||f=='approver')inp=`<select class="s" data-field="${f}"><option value="">(none)</option>${people().map(p=>`<option value="${esc(p.id)}" ${p.id==v?'selected':''}>${esc(p.name)}</option>`).join('')}</select>`;
 else if(d.type=='code')inp=`<select class="s" data-field="${f}"><option value="">(blank)</option>${core.allowed(f).map(o=>`<option ${o==v?'selected':''}>${esc(o)}</option>`).join('')}</select>`;
 else inp=`<input class="s" data-field="${f}" type="${d.type=='date'?'date':d.type=='integer'||d.type=='decimal'?'number':'text'}" value="${esc(v)}">`;
 return `<label>${esc(label||f.replace(/_/g,' '))}${src?` <small class="sub">from ${esc(src)}</small>`:''}${inp}</label>`}
function saveFields(id,formId){const rows=[];document.querySelectorAll(`#${formId} [data-field]`).forEach(el=>{const a=el.dataset.field,v=el.value,old=S.ents[id]?.[a]??'';
 if(v!==String(old))rows.push({entity:id,attr:a,value:v})});
 if(!rows.length){toast('Nothing changed');return}
 act(rows,'Saved '+rows.map(r=>r.attr.replace(/_/g,' ')).join(', '))}
function holdCards(id){const hs=holdsOn(id).map(h=>({h,i:DATA.holds.indexOf(h)}));
 if(!hs.length)return'';
 return hs.map(({h,i})=>{const isC=h.code=='HOLD-CONFLICT'&&!resolved(h);const cur=S.ents[h.entity]?.[h.attr]??'';
  if(h.code=='HOLD-CONFLICT'&&resolved(h))return'';
  return `<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr.replace(/_/g,' '))} ${isC?'':''}: ${esc(h.reason)}<br><small>from ${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small>
  ${isC&&isLive()?`<div class="tools" style="margin:8px 0 0"><button class="btn sm" data-a="resolve" data-idx="${i}" data-how="held">Use held value (${esc(h.value)})</button><button class="btn sm ghost" data-a="resolve" data-idx="${i}" data-how="current">Keep current (${esc(cur)})</button></div>`:''}</div>`}).join('')}
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id)
 .map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);const shown=/balance|amount|revenue/.test(r.attr)?money(r.value):(r.attr.match(/approver|owner|signed_by|created_by/)?name(r.value):r.value);
  return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(shown??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''} · ${esc(when(r.learned_at))}${old?' · replaced':''}</span></div>`}).join('')||'<p class="sub">Nothing recorded yet.</p>'}
const notFound=()=>`<h1>Not in the store at this time</h1><p class="sub">This record did not exist at the moment you are viewing.</p>`;

/* ---------- home ---------- */
function home(){const opps=kind('opportunity');const open=opps.filter(o=>OPEN_STAGES.includes(o.stage));
 const pipe=open.reduce((s,o)=>s+num(o.amount),0),won=opps.filter(o=>o.stage=='Closed Won'),lost=opps.filter(o=>o.stage=='Closed Lost');
 const restated=opps.filter(o=>o.restated),overdue=opps.filter(o=>o.overdue),conf=openConflicts();
 const holds=holdsNow().filter(h=>h.code!='HOLD-CONFLICT'||!resolved(h));
 const recent=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&!r.entity.startsWith('task:')).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,8);
 return `<h1>Good day, ${esc(name(ME))}</h1><p class="sub">${esc(APP.entity_name)} · today ${esc(DATA.today)} · ${open.length} open deals, ${won.length} won, ${lost.length} lost</p>
 <div class="grid g4">
  <div class="card kpi"><div class="l">Open pipeline</div><div class="v">${money(pipe)}</div><div class="d">${open.length} deals in the four open stages</div></div>
  <div class="card kpi"><div class="l">Closed won</div><div class="v">${money(won.reduce((s,o)=>s+num(o.signed_amount||o.amount),0))}</div><div class="d">${won.length} signed off by a manager</div></div>
  <div class="card kpi"><div class="l">Waiting for a person</div><div class="v" style="color:${conf.length?'var(--warn)':'inherit'}">${conf.length}</div><div class="d">conflicting sources, held unresolved</div></div>
  <div class="card kpi"><div class="l">Restated after sign-off</div><div class="v" style="color:${restated.length?'var(--warn)':'inherit'}">${restated.length}</div><div class="d">signed value kept beside the current one</div></div>
 </div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Needs attention</h2><ul class="feed">
  ${restated.map(o=>`<li><a href="#" data-open="${esc(o.id)}">${pill('Restated','p-bad')} <b>${esc(o.name)}</b> signed at ${money(o.signed_amount)}, now ${money(o.amount)}</a></li>`).join('')}
  ${conf.map(h=>`<li><a href="#" data-go="exceptions">${pill('Conflict','p-amb')} <b>${esc(name(h.entity))}</b> ${esc(h.attr.replace(/_/g,' '))}: ${esc(h.reason.split(';')[0])}</a></li>`).join('')}
  ${overdue.map(o=>`<li><a href="#" data-open="${esc(o.id)}">${pill('Overdue','p-amb')} <b>${esc(o.name)}</b> close date ${esc(o.close_date)} has passed</a></li>`).join('')}
  ${holds.filter(h=>h.code!='HOLD-CONFLICT').length?`<li><a href="#" data-go="exceptions">${holds.filter(h=>h.code!='HOLD-CONFLICT').length} change(s) held at the gate</a></li>`:''}
 </ul></div>
 <div class="card"><h2>Recent activity</h2><ul class="feed">${recent.map(r=>`<li><b>${esc(name(r.entity))}</b> ${esc(r.attr.replace(/_/g,' '))} → ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>
 <div class="card" style="margin-top:14px"><h2>Pipeline by stage</h2><table><thead><tr><th>Stage</th><th class="n">Deals</th><th class="n">Amount</th></tr></thead><tbody>
 ${STAGES.map(s=>{const l=opps.filter(o=>o.stage==s);return`<tr><td>${stagePill(s)}</td><td class="n">${l.length}</td><td class="n">${money(l.reduce((t,o)=>t+num(o.amount),0))}</td></tr>`}).join('')}</tbody></table></div>`}

/* ---------- accounts ---------- */
function accounts(){const rows=kind('account').filter(a=>!Q||[a.name,a.industry,a.region,name(a.owner)].join(' ').toLowerCase().includes(Q.toLowerCase())).sort((a,b)=>a.name.localeCompare(b.name));
 return `<h1>Accounts</h1><p class="sub">${kind('account').length} accounts. Each value shows where it came from; a second source that disagrees waits for a person.</p>
 <div class="tools"><input class="s" id="q" placeholder="Search accounts, industry, owner" value="${esc(Q)}" style="width:300px" aria-label="Search accounts"><span class="sub">${rows.length} shown</span></div>
 <div class="tbl"><table><thead><tr><th>Account</th><th>Industry</th><th>Region</th><th class="n">Employees</th><th class="n">Revenue</th><th>Tier</th><th>Owner</th><th class="n">Contacts</th><th class="n">Open pipeline</th><th class="n">Closed won</th></tr></thead><tbody>
 ${rows.map(a=>`<tr class="click" data-open="${esc(a.id)}"><td><b>${esc(a.name)}</b>${openHold(a.id)?' '+pill('Held','p-bad'):''}</td><td>${esc(a.industry)}</td><td>${esc(a.region)}</td><td class="n">${esc(a.employees)}</td><td class="n">${money(a.annual_revenue)}</td><td>${esc(a.tier)}</td><td>${esc(name(a.owner))}</td><td class="n">${a.contacts}</td><td class="n">${money(a.open_pipeline)}</td><td class="n">${money(a.won)}</td></tr>`).join('')||'<tr><td colspan="10" class="empty">No accounts match.</td></tr>'}</tbody></table></div>`}
function account(id){const a=S.ents[id];if(!a)return notFound();
 const opps=(S.incoming[id+'|for_account']||[]).map(x=>S.ents[x]).filter(Boolean);
 const cons=(S.incoming[id+'|works_at']||[]).map(x=>S.ents[x]).filter(Boolean);
 return `<p><a href="#" data-go="accounts">← All accounts</a></p><h1>${esc(a.name)}</h1><p class="sub">${esc(a.industry)} · ${esc(a.region)} · owner ${esc(name(a.owner))} · ${a.contacts} contacts · ${a.opps} deals</p>
 <div class="grid g2">
  <div class="card"><h2>Account details</h2><div class="form" id="acctForm">${[['name','Name'],['industry','Industry'],['region','Region'],['employees','Employees'],['annual_revenue','Annual revenue'],['website','Website'],['tier','Tier'],['owner','Owner']].map(([f,l])=>fieldHTML(a,f,l)).join('')}</div>
   <div class="tools" style="margin-top:10px"><button class="btn" data-a="savefields" data-id="${esc(id)}" data-form="acctForm" ${dis()}>Save changes</button></div>
   ${holdCards(id)}</div>
  <div class="card"><h2>Totals</h2><table><tbody>
   <tr><td>Open pipeline</td><td class="n">${money(a.open_pipeline)}</td></tr><tr><td>Closed won</td><td class="n">${money(a.won)}</td></tr>
   <tr><td>Contacts</td><td class="n">${a.contacts}</td></tr><tr><td>Deals</td><td class="n">${a.opps}</td></tr></tbody></table>
   <h3>Contacts</h3><ul class="feed">${cons.map(c=>`<li><b>${esc(c.name)}</b> · ${esc(c.title)}<br><span class="sub">${esc(c.email)} · ${esc(c.phone)}</span></li>`).join('')||'<li class="sub">No contacts yet.</li>'}</ul></div>
 </div>
 <div class="card" style="margin-top:14px"><h2>Deals</h2>${oppTable(opps)}</div>
 <div class="card" style="margin-top:14px"><h2>Where each value came from</h2><div class="hist">${hist(id)}</div></div>`}

/* ---------- opportunities ---------- */
const VIEWS_OPP=()=>DATA.views.filter(v=>v.entity_kind=='opportunity');
function oppTable(list){return `<div class="tbl"><table><thead><tr><th>Deal</th><th>Account</th><th>Stage</th><th class="n">Amount</th><th>Close</th><th>Owner</th><th>Flags</th></tr></thead><tbody>
 ${list.map(o=>`<tr class="click" data-open="${esc(o.id)}"><td><b>${esc(o.name)}</b></td><td>${esc(o.account_name)}</td><td>${stagePill(o.stage)}</td><td class="n">${money(o.amount)}</td><td>${esc(o.close_date)}</td><td>${esc(o.owner_name)}</td>
 <td>${o.restated?pill('Restated','p-bad')+' ':''}${o.overdue?pill('Overdue','p-amb')+' ':''}${openHold(o.id)?pill('Held','p-bad'):''}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">No deals in this view.</td></tr>'}</tbody></table></div>`}
function opps(){const v=DATA.views.find(x=>x.id==RV)||DATA.views[0];
 const list=kind('opportunity').filter(o=>!v.filter||ev(X(v.filter),o,S)).filter(o=>!Q||[o.name,o.account_name,o.stage,o.owner_name].join(' ').toLowerCase().includes(Q.toLowerCase())).sort((a,b)=>v.sort=='amount'?num(b.amount)-num(a.amount):String(a[v.sort]??a.name).localeCompare(String(b[v.sort]??b.name)));
 return `<h1>Opportunities</h1><p class="sub">Saved views are rows in views.csv. Stage moves follow rules.csv: a move that breaks a rule is held with its reason.</p>
 <div class="tabs">${VIEWS_OPP().map(x=>`<button data-rv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${kind('opportunity').filter(o=>!x.filter||ev(X(x.filter),o,S)).length}</span></button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search deals, accounts, owners" value="${esc(Q)}" style="width:300px" aria-label="Search deals"><span class="sub">${list.length} shown</span></div>
 ${oppTable(list)}
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>New deal</h2><div class="form">
  <label>Deal name<input class="s" id="n-name"></label>
  <label>Account<select class="s" id="n-acc">${kind('account').sort((a,b)=>a.name.localeCompare(b.name)).map(a=>`<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('')}</select></label>
  <label>Amount (USD)<input class="s" id="n-amt" type="number" min="0"></label>
  <label>Close date<input class="s" id="n-cd" type="date"></label>
  <label>Lead source<select class="s" id="n-lead"><option value="">(unknown)</option>${core.allowed('lead_source').map(o=>`<option>${esc(o)}</option>`).join('')}</select></label>
 </div><div class="tools" style="margin-top:10px"><button class="btn" data-a="newopp" ${dis()}>Create deal as Prospecting</button></div></div></div>`}
function opp(id){const o=S.ents[id];if(!o)return notFound();
 const tasks=(S.incoming[id+'|about']||[]).map(x=>S.ents[x]).filter(Boolean);const notes=(S.incoming[id+'|on']||[]).map(x=>S.ents[x]).filter(Boolean);
 const si=STAGES.indexOf(o.stage);
 const moves=STAGES.filter(s=>s!=o.stage).map(s=>`<button class="btn ghost sm" data-a="stage" data-id="${esc(id)}" data-to="${esc(s)}" ${dis()}>${esc(s)}</button>`).join('');
 const signed=o.signed_by?`<div class="card" style="border-color:var(--ok)"><h2>Signed off</h2><div class="kpi"><div class="l">Signed value</div><div class="v" style="font-size:20px">${money(o.signed_amount)}</div><div class="d">by ${esc(name(o.signed_by))}${o.approver!=o.signed_by&&o.approver?' · approver '+esc(name(o.approver)):''}</div></div>${o.restated?`<div class="verdict bad">Current value is ${money(o.amount)}, changed after sign-off. The signed value stays here and in the audit trail.</div>`:'<div class="verdict ok">Current value matches the signed value.</div>'}</div>`:'';
 return `<p><a href="#" data-go="opps">← All deals</a></p><h1>${esc(o.name)} ${stagePill(o.stage)} ${o.restated?pill('Restated','p-bad'):''}</h1>
 <p class="sub">${esc(o.account_name)} · owner ${esc(o.owner_name||'unassigned')} · close ${esc(o.close_date||'not set')} · ${o.overdue?'close date has passed':''}</p>
 <div class="steps">${STAGES.map((s,i)=>`<div class="${i<si&&o.stage!='Closed Lost'?'done':''} ${i==si?'cur':''}">${esc(s)}</div>`).join('')}</div>
 <div class="tools" style="margin-top:12px">${isLive()?`<span class="sub">Move to:</span>${moves}`:'<span class="sub">Read-only: viewing an earlier moment.</span>'}</div>
 <div class="tools">${isLive()&&o.stage=='Negotiation'?`<button class="btn" data-a="signoff" data-id="${esc(id)}">Sign off as Closed Won (as ${esc(name(ME))})</button>`:''}</div>
 <div id="verdict"></div>
 <div class="grid g2">
  <div><div class="card"><h2>Deal details</h2><div class="form" id="oppForm">${[['name','Name'],['amount','Amount (USD)'],['close_date','Close date'],['lead_source','Lead source'],['owner','Owner']].map(([f,l])=>fieldHTML(o,f,l)).join('')}</div>
   <div class="tools" style="margin-top:10px"><button class="btn" data-a="savefields" data-id="${esc(id)}" data-form="oppForm" ${dis()}>Save changes</button></div>
   ${o.stage=='Closed Lost'?`<p class="sub">Lost because: ${esc(o.loss_reason)}</p>`:''}</div>
   ${holdCards(id)}
   <div class="card" style="margin-top:14px"><h2>Tasks and notes</h2><ul class="feed">${tasks.map(t=>`<li>${esc(t.subject)} <span class="sub">· ${esc(t.task_status)} · due ${esc(t.due)}</span></li>`).join('')}${notes.map(n=>`<li><b>${esc(name(n.created_by))}</b>: ${esc(n.body)}</li>`).join('')}</ul></div>
  </div>
  <div>${signed}<div class="card" style="margin-top:14px"><h2>Where each value came from</h2><div class="hist">${hist(id)}</div></div></div>
 </div>`}

/* ---------- tasks ---------- */
function tasks(){const list=kind('task').sort((a,b)=>String(a.due).localeCompare(String(b.due)));
 const nexts={'Open':'In progress','In progress':'Done','Done':'Open'};const labels={'Open':'Start','In progress':'Complete','Done':'Reopen'};
 return `<h1>Tasks</h1><p class="sub">Follow-ups on deals. Status moves follow rules.csv.</p>
 <div class="tbl"><table><thead><tr><th>Task</th><th>About</th><th>Owner</th><th>Due</th><th>Status</th><th></th></tr></thead><tbody>
 ${list.map(t=>`<tr><td><b>${esc(t.subject)}</b>${t.overdue?' '+pill('Overdue','p-amb'):''}</td><td>${esc(t.about_name)}</td><td>${esc(name(t.owner))}</td><td>${esc(t.due)}</td><td>${pill(t.task_status,t.task_status=='Done'?'p-ok':t.task_status=='In progress'?'p-amb':'')}</td>
 <td>${isLive()?`<button class="btn sm ghost" data-a="task" data-id="${esc(t.id)}" data-to="${esc(nexts[t.task_status])}">${labels[t.task_status]}</button>`:''}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>New task</h2><div class="form">
  <label>Subject<input class="s" id="t-subj"></label>
  <label>About deal<select class="s" id="t-opp">${kind('opportunity').sort((a,b)=>a.name.localeCompare(b.name)).map(o=>`<option value="${esc(o.id)}">${esc(o.name)}</option>`).join('')}</select></label>
  <label>Due<input class="s" id="t-due" type="date"></label></div>
  <div class="tools" style="margin-top:10px"><button class="btn" data-a="newtask" ${dis()}>Add task</button></div></div>`}

/* ---------- holds and conflicts ---------- */
function exceptions(){const hs=holdsNow().map(h=>({h,i:DATA.holds.indexOf(h)}));
 const conf=hs.filter(x=>x.h.code=='HOLD-CONFLICT'&&!resolved(x.h)),other=hs.filter(x=>x.h.code!='HOLD-CONFLICT');
 const strip=s=>String(s||'').replace(/^CONFLICT: /,'');
 return `<h1>Holds and conflicts</h1><p class="sub">Nothing reaches the store until it passes the gate. When two sources disagree about a fact, neither silently wins: a person picks one below.</p>
 <h2>Waiting for a person (${conf.length})</h2>
 ${conf.map(({h,i})=>`<div class="card" style="margin-bottom:10px;border-color:var(--amber)"><b>${esc(name(h.entity))}</b> · ${esc(h.attr.replace(/_/g,' '))}
  <div class="verdict bad" style="margin:8px 0">${esc(strip(h.reason))}</div>
  <div class="sub">Currently stored: <b>${esc(S.ents[h.entity]?.[h.attr]??'')}</b> from ${esc(S.ents[h.entity]?._meta?.[h.attr]?.source||'')} · held value <b>${esc(h.value)}</b> from ${esc(h.source)} · ${esc(when(h.held_at))}</div>
  ${isLive()?`<div class="tools" style="margin:8px 0 0"><button class="btn sm" data-a="resolve" data-idx="${i}" data-how="held">Use held value</button><button class="btn sm ghost" data-a="resolve" data-idx="${i}" data-how="current">Keep current value</button></div>`:''}</div>`).join('')||'<p class="sub">No conflicts are waiting.</p>'}
 <h2 style="margin-top:18px">Held at the gate (${other.length})</h2>
 <div class="tbl"><table><thead><tr><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Why</th><th>From</th><th>When</th></tr></thead><tbody>
 ${other.map(({h})=>`<tr><td>${pill(h.code,'p-bad')}</td><td>${esc(name(h.entity))}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(strip(h.reason))}</td><td>${esc(h.source||h.source_row)}</td><td>${esc(when(h.held_at))}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">Nothing held.</td></tr>'}</tbody></table></div>`}

/* ---------- audit and rules ---------- */
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&!r.entity.startsWith('term:')).filter(r=>!Q||(name(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(Q.toLowerCase())).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,400);
 return `<h1>Audit trail</h1><p class="sub">Every stored value with its source, origin, approval and the time it was learned. Replaced values stay here.</p>
 <div class="tools"><input class="s" id="q" placeholder="Filter by record, field or source" value="${esc(Q)}" style="width:320px" aria-label="Filter audit"><span class="sub">${rows.length} shown (newest 400)</span></div>
 <div class="tbl"><table><thead><tr><th>Learned</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>State</th></tr></thead><tbody>
 ${rows.map(r=>`<tr><td>${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${esc(r.approval)}</td><td>${r.superseded_at&&(!T||r.superseded_at<=T)?'<span class="sub">replaced</span>':'<b>current</b>'}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules and dictionary</h1><p class="sub">The business rules are rows. Edit pack/rules.csv and pack/dictionary.csv and rebuild; nothing here is hard-coded.</p>
 <div class="grid g2"><div class="card"><h2>Stage and status rules (${DATA.rules.length})</h2><div class="tbl" style="max-height:60vh"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Requires</th><th>Mode</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td class="sub">${esc(r.requires||'-')}${r.message?'<br>'+esc(r.message):''}</td><td>${esc(r.mode||'path')}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card"><h2>Fields (${DATA.dictionary.length})</h2><div class="tbl" style="max-height:60vh"><table><thead><tr><th>Field</th><th>Type</th><th>Allowed values</th><th>If two sources disagree</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b><br><span class="sub">${esc(d.meaning)}</span></td><td>${esc(d.type)}</td><td class="sub">${esc(d.allowed||'-')}</td><td>${DATA.disagree.includes(d.attr)?pill('Held for a person','p-amb'):'-'}</td></tr>`).join('')}</tbody></table></div></div></div>`}

/* ---------- render and wiring ---------- */
function render(){const m=$('main');
 const views={home,accounts,opps,tasks,exceptions,audit,rules,account:()=>account(OPEN),opp:()=>opp(OPEN)};
 m.innerHTML=(views[VIEW]||home)();header();nav();}
$('main').onclick=e=>{
 const rv=e.target.closest('[data-rv]');if(rv){RV=rv.dataset.rv;render();return}
 const g=e.target.closest('[data-go]');if(g){e.preventDefault();go(g.dataset.go);return}
 const op=e.target.closest('[data-open]');if(op){e.preventDefault();const id=op.dataset.open;go(id.startsWith('account:')?'account':'opp',id);return}
 const b=e.target.closest('[data-a]');if(!b)return;
 const a=b.dataset.a;
 if(a=='stage')act([{entity:b.dataset.id,attr:'stage',value:b.dataset.to}],'Stage: '+b.dataset.to);
 else if(a=='signoff'){const o=S.ents[b.dataset.id];act([{entity:o.id,attr:'stage',value:'Closed Won'},{entity:o.id,attr:'approver',value:ME},{entity:o.id,attr:'signed_by',value:ME},{entity:o.id,attr:'signed_amount',value:String(o.amount||'')}],'Signed off as Closed Won')}
 else if(a=='savefields'){saveFields(b.dataset.id,b.dataset.form)}
 else if(a=='task'){act([{entity:b.dataset.id,attr:'task_status',value:b.dataset.to}],'Task: '+b.dataset.to)}
 else if(a=='resolve'){const h=DATA.holds[+b.dataset.idx];const v=b.dataset.how=='held'?h.value:(S.ents[h.entity]?.[h.attr]??'');
  act([{entity:h.entity,attr:h.attr,value:v}],'Resolved '+h.attr.replace(/_/g,' ')+' on '+name(h.entity),{source:'Resolved by '+name(ME),resolve:true})}
 else if(a=='newopp'){const nm=$('n-name').value.trim();if(!nm){toast('Give the deal a name',true);return}
  const id='opportunity:'+nm.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')+'-'+Date.now().toString(36).slice(-4),acc=$('n-acc').value,ed='edge:'+id+':for_account';
  const rows=[{entity:id,attr:'kind',value:'opportunity'},{entity:id,attr:'name',value:nm},{entity:id,attr:'stage',value:'Prospecting'},{entity:id,attr:'owner',value:ME},{entity:id,attr:'created_by',value:ME},
   {entity:ed,attr:'from',value:id},{entity:ed,attr:'kind',value:'for_account'},{entity:ed,attr:'to',value:acc},{entity:ed,attr:'rule',value:'set by Page'}];
  if($('n-amt').value)rows.push({entity:id,attr:'amount',value:$('n-amt').value});if($('n-cd').value)rows.push({entity:id,attr:'close_date',value:$('n-cd').value});
  if($('n-lead').value)rows.push({entity:id,attr:'lead_source',value:$('n-lead').value});
  const r=act(rows,'New deal '+nm);if(r&&!r.refused.length&&!r.held.length)go('opp',id)}
 else if(a=='newtask'){const subj=$('t-subj').value.trim();if(!subj){toast('Give the task a subject',true);return}
  const id='task:'+subj.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')+'-'+Date.now().toString(36).slice(-4),ed='edge:'+id+':about';
  const rows=[{entity:id,attr:'kind',value:'task'},{entity:id,attr:'subject',value:subj},{entity:id,attr:'task_status',value:'Open'},{entity:id,attr:'owner',value:ME},{entity:id,attr:'created_by',value:ME},
   {entity:ed,attr:'from',value:id},{entity:ed,attr:'kind',value:'about'},{entity:ed,attr:'to',value:$('t-opp').value},{entity:ed,attr:'rule',value:'set by Page'}];
  if($('t-due').value)rows.push({entity:id,attr:'due',value:$('t-due').value});
  act(rows,'Task added')}
};
$('main').oninput=e=>{if(e.target.id=='q'){Q=e.target.value;render();const q=$('q');q.focus();q.setSelectionRange(Q.length,Q.length)}};
$('main').onchange=e=>{};
refresh();
/* test hook: read-only access to the page's state for test.js (no business logic here) */
window.crm={core,data:DATA,state:()=>S,times:()=>core.times()};
