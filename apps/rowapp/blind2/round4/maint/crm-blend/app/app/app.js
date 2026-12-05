/* Larkspur Sales: the CRM screens (accounts, contacts, opportunities, tasks, holds, audit, rules).
   Every change goes through core.commit(), so the dictionary, rules.csv, the conflict rule and the holds decide it.
   Business rules live in pack/ (dictionary, rules, computed, views); this file only draws and wires buttons. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
try{const t=localStorage.getItem('larkspur-today');if(t)DATA.today=t}catch(e){}
const core=RowCore(DATA,{storageKey:'larkspur-sales-v1',check:allChecks});
const APP=DATA.app;
const STAGE_ROWS=DATA.stages.slice().sort((a,b)=>a.order-b.order);
const STAGES=STAGE_ROWS.filter(x=>x.status=='current').map(x=>x.stage);
const OPEN_STAGES=STAGE_ROWS.filter(x=>x.open=='yes').map(x=>x.stage);
const LEGACY=Object.fromEntries(STAGE_ROWS.filter(x=>x.status=='legacy').map(x=>[x.stage,x.maps_to]));
const STAGE_PROB=Object.fromEntries(STAGE_ROWS.map(x=>[x.stage,+x.probability]));
const probOf=o=>o.probability_override!==undefined&&o.probability_override!==''?+o.probability_override:(STAGE_PROB[o.stage]??'');
const TASK_STATES=['Open','In progress','Done'];
let ME=(()=>{try{return localStorage.getItem('larkspur-me')||'person:marcus'}catch(e){return'person:marcus'}})();
let T=null,S=null,VIEW=location.hash.slice(1)||'home',RV='all',Q='',OPEN=null;
const isLive=()=>T==null;
const dis=()=>isLive()&&!RO?'':'disabled';
const money=v=>{if(v===''||v==null||isNaN(+v))return'';return'$'+Math.round(+v).toLocaleString('en-US')};
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k&&canSee(S,e,ME));
const vis=id=>{const e=S.ents[id];return !e||canSee(S,e,ME)};
let RO=false;
const people=()=>kind('user').sort((a,b)=>a.name.localeCompare(b.name));
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const pill=(s,cls)=>s?`<span class="pill ${cls||''}">${esc(s)}</span>`:'';
const stagePill=s=>pill(s,{'Closed Won':'p-ok','Closed Lost':'p-bad','Negotiation':'p-amb','Proposal':'p-vio','Solution Design':'p-blue','Discovery':'p-blue','Qualification':'p-blue'}[s]||'');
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
const holdsNow=()=>DATA.holds.filter(h=>(!T||h.held_at<=T)&&vis(h.entity));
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
const NAV=[['home','Home'],['leads','Leads'],['accounts','Accounts'],['opps','Opportunities'],['pipeline','Pipeline as of'],['reports','Commission and revenue'],['regions','Region review'],['approvals','Approvals'],['exceptions_p','Pricing exceptions'],['fasttrack','Fast-track review'],['tasks','Tasks'],['import','Import leads'],['enrich','Enrichment feed'],['exceptions','Holds and conflicts'],['audit','Audit trail'],['rules','Rules and dictionary']];
function nav(){const cnt={exceptions:holdsNow().filter(h=>!(h.code=='HOLD-CONFLICT'&&resolved(h))).length,opps:kind('opportunity').filter(o=>OPEN_STAGES.includes(o.stage)).length,tasks:kind('task').filter(t=>t.task_status!='Done').length,approvals:approvalQueue().length,leads:kind('lead').filter(l=>l.lead_status!='Converted').length};
 $('nav').innerHTML='<h4>Sales</h4>'+NAV.map(([id,l],i)=>(id=='exceptions'?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id||(VIEW=='account'&&id=='accounts')||(VIEW=='opp'&&id=='opps')||(VIEW=='lead'&&id=='leads')||(VIEW=='quote'&&id=='opps')||(VIEW=='contact'&&id=='accounts')?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;go(b.dataset.v)};
function go(v,id){VIEW=v;OPEN=id||null;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render();window.scrollTo(0,0)}

/* ---------- shared pieces ---------- */
function fieldHTML(e,f,label){const d=core.DIC[f]||{};const v=e[f]??'';const src=e._meta?.[f]?.source||'';
 let inp;
 if(f=='loss_reason'&&e.kind=='opportunity')inp=`<select class="s" data-field="loss_reason"><option value="">(none)</option>${(LOSS_REASONS.includes(v)||!v?LOSS_REASONS:LOSS_REASONS.concat([v])).map(o=>`<option ${o==v?'selected':''}>${esc(o)}</option>`).join('')}</select>`;
 else if(f=='owner'||f=='approver')inp=`<select class="s" data-field="${f}"><option value="">(none)</option>${people().map(p=>`<option value="${esc(p.id)}" ${p.id==v?'selected':''}>${esc(p.name)}</option>`).join('')}</select>`;
 else if(d.type=='code')inp=`<select class="s" data-field="${f}"><option value="">(blank)</option>${core.allowed(f).map(o=>`<option ${o==v?'selected':''}>${esc(o)}</option>`).join('')}</select>`;
 else inp=`<input class="s" data-field="${f}" type="${d.type=='date'?'date':d.type=='integer'||d.type=='decimal'?'number':'text'}" value="${esc(v)}">`;
 return `<label>${esc(label||f.replace(/_/g,' '))}${src?` <small class="sub">from ${esc(src)}</small>`:''}${inp}</label>`}
function pendingForm(id,formId){const rows=[];document.querySelectorAll(`#${formId} [data-field]`).forEach(el=>{const a=el.dataset.field,v=el.value,old=S.ents[id]?.[a]??'';if(v!==String(old))rows.push({entity:id,attr:a,value:v})});return rows}
function saveFields(id,formId){const rows=[];document.querySelectorAll(`#${formId} [data-field]`).forEach(el=>{const a=el.dataset.field,v=el.value,old=S.ents[id]?.[a]??'';
 if(v!==String(old))rows.push({entity:id,attr:a,value:v})});
if(!rows.length){toast('Nothing changed');return}
 const qe=S.ents[id];if(qe&&qe.kind=='quote'&&rows.some(r=>r.attr=='quote_amount'||r.attr=='discount')){rows.push({entity:id,attr:'priced_on',value:DATA.today});if(qe.quote_status=='Sent')rows.push({entity:id,attr:'quote_status',value:'Draft'})}
 act(rows,'Saved '+rows.map(r=>r.attr.replace(/_/g,' ')).join(', '))}
function holdCards(id){const hs=holdsOn(id).map(h=>({h,i:DATA.holds.indexOf(h)}));
 if(!hs.length)return'';
 return hs.map(({h,i})=>{const isC=h.code=='HOLD-CONFLICT'&&!resolved(h);const cur=S.ents[h.entity]?.[h.attr]??'';
  if(h.code=='HOLD-CONFLICT'&&resolved(h))return'';
  return `<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr.replace(/_/g,' '))} ${isC?'':''}: ${esc(h.reason)}<br><small>from ${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small>
  ${isC&&isLive()?`<div class="tools" style="margin:8px 0 0"><button class="btn sm" data-a="resolve" data-idx="${i}" data-how="held">Use held value (${esc(h.value)})</button><button class="btn sm ghost" data-a="resolve" data-idx="${i}" data-how="current">Keep current (${esc(cur)})</button></div>`:''}</div>`}).join('')}
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id)
 .map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);const mig=/^Stage migration/.test(r.source);const shown=r.attr=='stage'&&LEGACY[r.value]?`${r.value} (retired stage; now ${LEGACY[r.value]})`:/balance|amount|revenue/.test(r.attr)?money(r.value):(r.attr.match(/approver|owner|signed_by|created_by/)?name(r.value):r.value);
  return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(shown??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''} · ${esc(when(r.learned_at))}${old?' · replaced':''}</span></div>`}).join('')||'<p class="sub">Nothing recorded yet.</p>'}
const notFound=()=>`<h1>Not in the store at this time</h1><p class="sub">This record did not exist at the moment you are viewing.</p>`;

/* ---------- home ---------- */
function home(){const opps=kind('opportunity');const open=opps.filter(o=>OPEN_STAGES.includes(o.stage));
 const pipe=open.reduce((s,o)=>s+num(o.amount),0),won=opps.filter(o=>o.stage=='Closed Won'),lost=opps.filter(o=>o.stage=='Closed Lost');
 const restated=opps.filter(o=>o.restated),overdue=opps.filter(o=>o.overdue),conf=openConflicts();
 const holds=holdsNow().filter(h=>h.code!='HOLD-CONFLICT'||!resolved(h));
 const recent=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&!r.entity.startsWith('task:')&&vis(r.entity)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,8);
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
 ${STAGES.concat(Object.keys(LEGACY).filter(x=>opps.some(o=>o.stage==x))).map(s=>{const l=opps.filter(o=>o.stage==s);return`<tr><td>${stagePill(s)}${LEGACY[s]?` <span class="sub">retired stage, now ${esc(LEGACY[s])}</span>`:''}</td><td class="n">${l.length}</td><td class="n">${money(l.reduce((t,o)=>t+num(o.amount),0))}</td></tr>`}).join('')}</tbody></table></div>`}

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
  <div class="card"><h2>Account details</h2><div class="form" id="acctForm">${[['name','Name'],['industry','Industry'],['employees','Employees'],['annual_revenue','Annual revenue'],['website','Website'],['tier','Tier'],['owner','Owner']].map(([f,l])=>fieldHTML(a,f,l)).join('')}</div>
   <div class="tools" style="margin-top:10px"><button class="btn" data-a="savefields" data-id="${esc(id)}" data-form="acctForm" ${dis()}>Save changes</button></div>
   ${holdCards(id)}
   <h3>Territory: ${esc(a.region||'none')}</h3>${S.ents[ME]?.role=='Sales ops'&&isLive()?`<div class="tools"><select class="s" id="mv-terr">${core.allowed('region').map(o=>`<option ${o==a.region?'selected':''}>${esc(o)}</option>`).join('')}</select><button class="btn sm" data-a="moveterr" data-id="${esc(id)}">Move account to this territory</button></div>`:'<p class="sub">Only Sales Operations can move an account between territories.</p>'}</div>
  <div class="card"><h2>Totals</h2><table><tbody>
   <tr><td>Open pipeline</td><td class="n">${money(a.open_pipeline)}</td></tr><tr><td>Closed won</td><td class="n">${money(a.won)}</td></tr>
   <tr><td>Contacts</td><td class="n">${a.contacts}</td></tr><tr><td>Deals</td><td class="n">${a.opps}</td></tr></tbody></table>
   <h3>Contacts</h3><ul class="feed">${cons.map(c=>`<li><a href="#" data-open="${esc(c.id)}"><b>${esc(c.name)}</b></a> · ${esc(c.title)}<br><span class="sub">${esc(c.email)} · ${esc(c.phone)}${c.mobile?' · mobile '+esc(c.mobile):''}</span></li>`).join('')||'<li class="sub">No contacts yet.</li>'}</ul></div>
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
 const si=STAGES.indexOf(LEGACY[o.stage]||o.stage);
 const isOps=S.ents[ME]?.role=='Sales ops';const closedNow=isClosed(o.stage);
 const moves=closedNow?(isOps?`<button class="btn ghost sm" data-a="reopen" data-id="${esc(id)}">Reopen deal</button>`:'<span class="sub">Closed. Only Sales Operations can reopen it.</span>'):STAGES.filter(s=>s!=o.stage).map(s=>`<button class="btn ghost sm" data-a="stage" data-id="${esc(id)}" data-to="${esc(s)}" ${dis()}>${esc(s)}</button>`).join('');
 const signed=o.signed_by?`<div class="card" style="border-color:var(--ok)"><h2>Signed off</h2><div class="kpi"><div class="l">Signed value</div><div class="v" style="font-size:20px">${money(o.signed_amount)}</div><div class="d">by ${esc(name(o.signed_by))}${o.approver!=o.signed_by&&o.approver?' · approver '+esc(name(o.approver)):''}</div></div>${o.restated?`<div class="verdict bad">Current value is ${money(o.amount)}, changed after sign-off. The signed value stays here and in the audit trail.</div>`:'<div class="verdict ok">Current value matches the signed value.</div>'}</div>`:'';
 return `<p><a href="#" data-go="opps">← All deals</a></p><h1>${esc(o.name)} ${stagePill(o.stage)} ${o.restated?pill('Restated','p-bad'):''}</h1>
 <p class="sub">${esc(o.account_name)} · owner ${esc(o.owner_name||'unassigned')} · close ${esc(o.close_date||'not set')} · <span id="prob">win probability ${esc(probOf(o))}%${o.probability_override!==undefined&&o.probability_override!==''?' (set by hand)':''}</span> · ${o.overdue?'close date has passed':''}</p>
 <div class="steps">${STAGES.map((s,i)=>`<div class="${i<si&&o.stage!='Closed Lost'?'done':''} ${i==si?'cur':''}">${esc(s)}</div>`).join('')}</div>
 <div class="tools" style="margin-top:12px">${isLive()?`${closedNow?'':'<span class="sub">Move to:</span>'}${moves}`:'<span class="sub">Read-only: viewing an earlier moment.</span>'}</div>
 <div class="tools">${isLive()&&o.stage=='Negotiation'?`<button class="btn" data-a="signoff" data-id="${esc(id)}">Sign off as Closed Won (as ${esc(name(ME))})</button>`:''}</div>
 <div id="verdict"></div>
 <div class="grid g2">
  <div><div class="card"><h2>Deal details</h2><div class="form" id="oppForm">${[['name','Name'],['amount','Amount (USD)'],['close_date','Close date'],['lead_source','Lead source'],['owner','Owner'],['probability_override','Win probability override (%)'],['business_unit','Business unit'],['po_number','Customer PO number (commercial)'],['award_reference','Contract award reference (Public Sector)'],['loss_reason','Loss reason'],['competitor','Competitor (if lost to one)']].map(([f,l])=>fieldHTML(o,f,l)).join('')}</div>
   <div class="tools" style="margin-top:10px"><button class="btn" data-a="savefields" data-id="${esc(id)}" data-form="oppForm" ${dis()}>Save changes</button></div>
   ${o.stage=='Closed Lost'?`<p class="sub" id="lostwhy">Lost because: ${esc(o.loss_reason)}${o.competitor?' (to '+esc(o.competitor)+')':''}</p>`:''}${o.reopened_by?`<p class="sub" id="reopened">Reopened by ${esc(name(o.reopened_by))} on ${esc(o.reopened_at)}</p>`:''}</div>
   ${holdCards(id)}
   ${territoryCard(o)}
   ${legalCard(o)}
   ${quotesCard(o)}
   <div class="card" style="margin-top:14px"><h2>Tasks and notes</h2><ul class="feed">${tasks.map(t=>`<li>${esc(t.subject)} <span class="sub">· ${esc(t.task_status)} · due ${esc(t.due)}</span></li>`).join('')}${notes.map(n=>`<li><b>${esc(name(n.created_by))}</b>: ${esc(n.body)}</li>`).join('')}</ul></div>
  </div>
  <div>${signed}${leadCard(leadOf(id))}<div class="card" style="margin-top:14px"><h2>Where each value came from</h2><div class="hist">${hist(id)}</div></div></div>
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
 const conf=hs.filter(x=>x.h.code=='HOLD-CONFLICT'&&!resolved(x.h)),done=hs.filter(x=>x.h.code=='HOLD-CONFLICT'&&resolved(x.h)).map(x=>({h:x.h,res:DATA.store.filter(r=>r.entity==x.h.entity&&r.attr==x.h.attr&&/^Resolved by /.test(r.source)&&r.learned_at>x.h.held_at&&(!T||r.learned_at<=T)).sort((a,b)=>a.learned_at.localeCompare(b.learned_at))[0]})).filter(x=>x.res),other=hs.filter(x=>x.h.code!='HOLD-CONFLICT');
 const strip=s=>String(s||'').replace(/^CONFLICT: /,'');
 return `<h1>Holds and conflicts</h1><p class="sub">Nothing reaches the store until it passes the gate. When two sources disagree about a fact, neither silently wins: a person picks one below.</p>
 <h2>Waiting for a person (${conf.length})</h2>
 ${conf.map(({h,i})=>`<div class="card" style="margin-bottom:10px;border-color:var(--amber)"><b>${esc(name(h.entity))}</b> · ${esc(h.attr.replace(/_/g,' '))}
  <div class="verdict bad" style="margin:8px 0">${esc(strip(h.reason))}</div>
  <div class="sub">Currently stored: <b>${esc(S.ents[h.entity]?.[h.attr]??'')}</b> from ${esc(S.ents[h.entity]?._meta?.[h.attr]?.source||'')} · held value <b>${esc(h.value)}</b> from ${esc(h.source)} · ${esc(when(h.held_at))}</div>
  ${isLive()?`<div class="tools" style="margin:8px 0 0"><button class="btn sm" data-a="resolve" data-idx="${i}" data-how="held">Use held value</button><button class="btn sm ghost" data-a="resolve" data-idx="${i}" data-how="current">Keep current value</button></div>`:''}</div>`).join('')||'<p class="sub">No conflicts are waiting.</p>'}
 <h2 style="margin-top:18px">Resolved conflicts (${done.length})</h2>
 <div class="tbl"><table id="resolved-list"><thead><tr><th>Record</th><th>Field</th><th>Held value (and source)</th><th>Decision</th><th>Decided by</th><th>When</th></tr></thead><tbody>${done.map(({h,res})=>`<tr><td>${esc(name(h.entity))}</td><td>${esc(h.attr.replace(/_/g,' '))}</td><td>${esc(h.value)} <span class="sub">${esc(h.source)}</span></td><td>${res.value==h.value?'Used the held value':'Kept the current value ('+esc(res.value)+')'}</td><td>${esc(res.source.replace('Resolved by ',''))}</td><td>${esc(when(res.learned_at))}</td></tr>`).join('')||'<tr><td colspan="6" class="empty">None yet.</td></tr>'}</tbody></table></div>
 <h2 style="margin-top:18px">Held at the gate (${other.length})</h2>
 <div class="tbl"><table><thead><tr><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Why</th><th>From</th><th>When</th></tr></thead><tbody>
 ${other.map(({h})=>`<tr><td>${pill(h.code,'p-bad')}</td><td>${esc(name(h.entity))}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(strip(h.reason))}</td><td>${esc(h.source||h.source_row)}</td><td>${esc(when(h.held_at))}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">Nothing held.</td></tr>'}</tbody></table></div>`}

/* ---------- audit and rules ---------- */
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&!r.entity.startsWith('term:')&&vis(r.entity)).filter(r=>!Q||(name(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(Q.toLowerCase())).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,400);
 return `<h1>Audit trail</h1><p class="sub">Every stored value with its source, origin, approval and the time it was learned. Replaced values stay here.</p>
 <div class="tools"><input class="s" id="q" placeholder="Filter by record, field or source" value="${esc(Q)}" style="width:320px" aria-label="Filter audit"><span class="sub">${rows.length} shown (newest 400)</span></div>
 <div class="tbl"><table><thead><tr><th>Learned</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>State</th></tr></thead><tbody>
 ${rows.map(r=>`<tr><td>${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${esc(r.approval)}</td><td>${r.superseded_at&&(!T||r.superseded_at<=T)?'<span class="sub">replaced</span>':'<b>current</b>'}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules and dictionary</h1><p class="sub">The business rules are rows. Edit pack/rules.csv and pack/dictionary.csv and rebuild; nothing here is hard-coded.</p>
 <div class="grid g2"><div class="card"><h2>Stage and status rules (${DATA.rules.length})</h2><div class="tbl" style="max-height:60vh"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Requires</th><th>Mode</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td class="sub">${esc(r.requires||'-')}${r.message?'<br>'+esc(r.message):''}</td><td>${esc(r.mode||'path')}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card"><h2>Fields (${DATA.dictionary.length})</h2><div class="tbl" style="max-height:60vh"><table><thead><tr><th>Field</th><th>Type</th><th>Allowed values</th><th>If two sources disagree</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b><br><span class="sub">${esc(d.meaning)}</span></td><td>${esc(d.type)}</td><td class="sub">${esc(d.allowed||'-')}</td><td>${DATA.disagree.includes(d.attr)?pill('Held for a person','p-amb'):'-'}</td></tr>`).join('')}</tbody></table></div></div></div>`}


/* ---------- quotes and approvals (MAINT T3) ---------- */
const quotesOf=oid=>(S.incoming[oid+'|for_opp']||[]).map(i=>S.ents[i]).filter(q=>q&&canSee(S,q,ME));
const apPill=qa=>pill(qa.status,qa.ok?'p-ok':qa.status=='Rejected'?'p-bad':'p-amb');
function quotesCard(o){const qs=quotesOf(o.id);
 return `<div class="card" style="margin-top:14px"><h2>Quotes</h2><ul class="feed">${qs.map(q=>{const qa=quoteApproval(S,q);return `<li><a href="#" data-open="${esc(q.id)}"><b>${esc(q.name)}</b></a> ${money(q.quote_amount)} · ${esc(q.discount||0)}% discount · ${esc(q.quote_status)} ${apPill(qa)}</li>`}).join('')||'<li class="sub">No quotes yet.</li>'}</ul>
 ${isLive()?`<div class="form"><label>Quote name<input class="s" id="q-name"></label><label>Quote value (USD)<input class="s" id="q-amt" type="number" min="0"></label><label>Overall discount (%)<input class="s" id="q-disc" type="number" min="0" max="100" step="any"></label><label>Reason for the discount<input class="s" id="q-reason"></label></div>
 <div class="tools" style="margin-top:10px"><button class="btn" data-a="newquote" data-id="${esc(o.id)}">Create quote</button></div>`:''}</div>`}
function approvalQueue(){return kind('quote').map(q=>({q,qa:quoteApproval(S,q)})).filter(({q,qa})=>qa.pending&&!canApprove(S,q,ME,qa.pending))}
function quote(id){const q=S.ents[id];if(!q)return notFound();const qa=quoteApproval(S,q);const opp=S.ents[quoteOpp(S,q)];
 const reason=qa.pending?canApprove(S,q,ME,qa.pending):'';const can=qa.pending&&!reason;
 const optionalOk=!qa.steps.length&&!qa.approvals.length&&q.discount&&numv(q.discount)>0&&!canApprove(S,q,ME,'Sales manager');
 const sendBlock=qa.ok?'':qa.status;
 return `<p><a href="#" data-open="${esc(opp?.id||'')}">← ${esc(opp?.name||'Deal')}</a></p><h1>${esc(q.name)} ${apPill(qa)} ${pill(q.quote_status)}</h1>
 <p class="sub">${esc(name(quoteAccount(S,q)))} · ${esc(opp?.name||'')} · rep ${esc(name(q.owner))} · priced ${esc(q.priced_on)} · policy in force: discount above ${esc(qa.policy.mgr_over)}% needs a manager${qa.policy.vp_over?`, above ${esc(qa.policy.vp_over)}% also a Regional VP`:''}</p>
 <div class="grid g2"><div><div class="card"><h2>Quote</h2><div class="form" id="quoteForm">${[['name','Name'],['quote_amount','Quote value (USD)'],['discount','Overall discount (%)'],['discount_reason','Reason for the discount']].map(([f,l])=>fieldHTML(q,f,l)).join('')}</div>
  <div class="tools" style="margin-top:10px"><button class="btn" data-a="savefields" data-id="${esc(id)}" data-form="quoteForm" ${dis()}>Save changes</button></div>
  <p class="sub">Changing the price or discount cancels earlier approvals: the quote goes back to awaiting approval.</p>${holdCards(id)}</div>
  <div class="card" style="margin-top:14px"><h2>Customer</h2><div class="tools">
   ${q.quote_status=='Draft'?`<button class="btn" data-a="qstatus" data-id="${esc(id)}" data-to="Sent" ${dis()}>Mark as Sent</button>`:''}${q.quote_status=='Sent'?`<button class="btn" data-a="qstatus" data-id="${esc(id)}" data-to="Accepted" ${dis()}>Customer accepted</button><button class="btn ghost" data-a="qstatus" data-id="${esc(id)}" data-to="Declined" ${dis()}>Customer declined</button>`:''}
   <button class="btn ghost" data-a="gendoc" data-id="${esc(id)}" ${dis()}>Generate customer document</button></div>
   ${qa.approvals.some(a=>a.via==FAST)?`<div class="verdict" id="ft-banner"><b>${FAST}</b>: approved in one step by ${esc(name(qa.approvals.find(a=>a.via==FAST).decided_by))} at ${esc(qa.approvals.find(a=>a.via==FAST).decided_at)} on behalf of the whole chain. Finance reviews it afterwards.</div>`:''}
 ${sendBlock?`<div class="verdict bad" id="sendblock">Cannot be sent or issued: ${esc(sendBlock.toLowerCase())}.</div>`:''}
   ${q.document_at?`<div class="verdict ok" id="doc"><b>Quote for ${esc(name(quoteAccount(S,q)))}</b><br>${esc(q.name)}: ${money(q.quote_amount)}${numv(q.discount)?` after ${esc(q.discount)}% discount`:''}. Issued ${esc(q.document_at)}.</div>`:''}</div></div>
 <div><div class="card"><h2>Approval</h2><table><tbody><tr><td>Discount</td><td class="n"><b>${esc(q.discount||0)}%</b></td></tr><tr><td>Deal size</td><td class="n">${money(q.quote_amount)}</td></tr><tr><td>Rep's reason</td><td>${esc(q.discount_reason||'(none given)')}</td></tr><tr><td>Steps needed</td><td>${qa.steps.length?qa.steps.map(esc).join(' then '):'none'}</td></tr></tbody></table>
  ${qa.exception?`<div class="verdict" id="exc-note" style="margin-top:8px"><b>Pricing exception:</b> ${esc(qa.exception.name)}. Authorised by ${esc(name(qa.exception.authorised_by))}, expires ${esc(qa.exception.expires_on)}; up to ${esc(qa.exception.limit_pct)}% needs only manager approval.</div>`:''}
  <h3>Decisions</h3><table id="decisions"><thead><tr><th>Step</th><th>Decision</th><th>By</th><th>Date</th><th>Comment</th></tr></thead><tbody>${qa.approvals.map(a=>`<tr><td>${esc(a.step)}${a.via?'<br>'+pill(a.via,'p-vio'):''}</td><td>${pill(a.decision,a.decision=='Approved'?'p-ok':'p-bad')}</td><td>${esc(name(a.decided_by))}</td><td>${esc(a.decided_on)}</td><td>${esc(a.comment)}</td></tr>`).join('')||'<tr><td colspan="5" class="empty">No decisions on the current terms.</td></tr>'}</tbody></table>
  ${ftPanel(q,qa)}
  ${isLive()&&(can||optionalOk)?`<div class="form" style="margin-top:10px"><label>Comment<input class="s" id="ap-comment"></label></div><div class="tools" style="margin-top:8px"><button class="btn" data-a="decide" data-id="${esc(id)}" data-step="${esc(qa.pending||'Sales manager')}" data-decision="Approved">Approve as ${esc(qa.pending||'Sales manager')}</button><button class="btn ghost" data-a="decide" data-id="${esc(id)}" data-step="${esc(qa.pending||'Sales manager')}" data-decision="Rejected">Reject</button></div>`:(qa.pending&&isLive()?`<p class="sub" id="why-not">You cannot decide this step: ${esc(reason)}.</p>`:'')}</div>
  <div class="card" style="margin-top:14px"><h2>Where each value came from</h2><div class="hist">${hist(id)}</div></div></div></div>`}
function approvals(){const rows=approvalQueue();
 return `<h1>Approvals</h1><p class="sub">Quotes waiting for your decision. You see the discount, the deal size and the rep's reason.</p>
 <div class="tbl"><table><thead><tr><th>Quote</th><th>Account</th><th>Rep</th><th class="n">Discount</th><th class="n">Deal size</th><th>Reason</th><th>Step</th></tr></thead><tbody>
 ${rows.map(({q,qa})=>`<tr class="click" data-open="${esc(q.id)}"><td><b>${esc(q.name)}</b></td><td>${esc(name(quoteAccount(S,q)))}</td><td>${esc(name(q.owner))}</td><td class="n">${esc(q.discount)}%</td><td class="n">${money(q.quote_amount)}</td><td>${esc(q.discount_reason)}</td><td>${esc(qa.pending)}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">Nothing is waiting for you.</td></tr>'}</tbody></table></div>`}

/* ---------- pipeline as of a date (MAINT T8) ---------- */
let PIPE={a:'',b:''};
function pipelineView(){const a=PIPE.a||DATA.today,b=PIPE.b||'';
 const A=pipelineAt(core,a,ME),B=b?pipelineAt(core,b,ME):pipelineAt(core,'9999-12-31',ME);const cmpList=comparePipeline(A,B);
 const tot=A.groups.reduce((t,g)=>({count:t.count+g.count,amount:t.amount+g.amount}),{count:0,amount:0});
 const lab=s=>LEGACY[s]?`${s} (retired stage, now ${LEGACY[s]})`:s;
 return `<h1>Pipeline as of a date</h1><p class="sub">The pipeline as it was recorded at close of business on the chosen date: stages, amounts and territories as they stood then, not as they look today. Opportunities created later are not included.</p>
 <div class="tools"><label>As of <input class="s" type="date" id="pa-a" value="${esc(a)}"></label><label>Compare with <input class="s" type="date" id="pa-b" value="${esc(b)}"></label><span class="sub">blank = today's live pipeline</span></div>
 <div class="card"><h2>By territory and stage, as of ${esc(a)}</h2><table id="pipe-groups"><thead><tr><th>Territory</th><th>Stage</th><th class="n">Opportunities</th><th class="n">Total amount</th></tr></thead><tbody>
 ${A.groups.map(g=>`<tr><td>${esc(g.territory)}</td><td>${esc(lab(g.stage))}</td><td class="n">${g.count}</td><td class="n">${money(g.amount)}</td></tr>`).join('')||'<tr><td colspan="4" class="empty">No opportunities existed on that date.</td></tr>'}
 <tr><td colspan="2"><b>Total</b></td><td class="n" id="pipe-total-count"><b>${tot.count}</b></td><td class="n" id="pipe-total-amount"><b>${money(tot.amount)}</b></td></tr></tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>The opportunities behind those figures (${A.opps.length})</h2><div class="tbl"><table id="pipe-opps"><thead><tr><th>Opportunity</th><th>Account</th><th>Territory</th><th>Stage</th><th class="n">Amount</th><th>Close date</th></tr></thead><tbody>
 ${A.opps.sort((x,y)=>x.territory.localeCompare(y.territory)||x.name.localeCompare(y.name)).map(o=>`<tr><td>${esc(o.name)}</td><td>${esc(o.account)}</td><td>${esc(o.territory)}</td><td>${esc(lab(o.stage))}</td><td class="n">${money(o.amount)}</td><td>${esc(o.close_date)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>What slipped between ${esc(a)} and ${esc(b||'today')}</h2><p class="sub">Opportunities whose close date moved out of the quarter that contained ${esc(a)} (${esc(quarterOf(a))}), or whose amount dropped.</p>
 <div class="tbl"><table id="pipe-compare"><thead><tr><th>Opportunity</th><th>Territory</th><th>Close date then</th><th>Close date now</th><th class="n">Amount then</th><th class="n">Amount now</th><th>Stage then</th><th>Stage now</th><th>Why listed</th></tr></thead><tbody>
 ${cmpList.map(c=>`<tr><td>${esc(c.a.name)}</td><td>${esc(c.a.territory)}</td><td>${esc(c.a.close_date)}</td><td>${esc(c.b.close_date)}</td><td class="n">${money(c.a.amount)}</td><td class="n">${money(c.b.amount)}</td><td>${esc(lab(c.a.stage))}</td><td>${esc(lab(c.b.stage))}</td><td>${esc(c.flags.join('; '))}</td></tr>`).join('')||'<tr><td colspan="9" class="empty">Nothing slipped.</td></tr>'}</tbody></table></div></div>`}

/* ---------- pricing exceptions (MAINT T9) ---------- */
function pricingExceptions(){const list=kind('exception').sort((a,b)=>(b.expires_on||'').localeCompare(a.expires_on||''));const isCro=S.ents[ME]?.role=='CRO';
 return `<h1>Pricing exceptions</h1><p class="sub">Special arrangements that change the normal approval chain. Each lists the quotes that went through under it. Only the CRO can authorise one.</p>
 <div class="tbl"><table id="exc-list"><thead><tr><th>Exception</th><th>Account</th><th class="n">Limit</th><th>Authorised by</th><th>Authorised</th><th>Valid</th><th>Status</th><th>Quotes that used it</th></tr></thead><tbody>
 ${list.map(x=>{const active=x.starts_on<=DATA.today&&DATA.today<=x.expires_on;const uses=exceptionUses(S,x);return `<tr><td><b>${esc(x.name)}</b><br><span class="sub">${esc(x.discount_reason||'')}</span></td><td>${esc(name(x.exception_account))}</td><td class="n">${esc(x.limit_pct)}%</td><td>${esc(name(x.authorised_by))}</td><td>${esc(x.authorised_on)}</td><td>${esc(x.starts_on)} to ${esc(x.expires_on)}</td><td>${pill(active?'Active':'Expired',active?'p-ok':'p-bad')}</td><td>${uses.map(q=>`<a href="#" data-open="${esc(q.id)}">${esc(q.name)}</a> (${esc(q.discount)}%, ${money(q.quote_amount)})`).join('<br>')||'<span class="sub">none yet</span>'}</td></tr>`}).join('')||'<tr><td colspan="8" class="empty">No exceptions.</td></tr>'}</tbody></table></div>
 ${isCro&&isLive()?`<div class="card" style="margin-top:14px"><h2>Authorise an exception</h2><div class="form"><label>Name<input class="s" id="x-name"></label><label>Account<select class="s" id="x-acc">${kind('account').sort((a,b)=>a.name.localeCompare(b.name)).map(a=>`<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('')}</select></label><label>Highest discount (%)<input class="s" id="x-limit" type="number"></label><label>Starts<input class="s" id="x-from" type="date"></label><label>Expires<input class="s" id="x-to" type="date"></label><label>Reason<input class="s" id="x-why"></label></div><div class="tools" style="margin-top:10px"><button class="btn" data-a="newexc">Authorise</button></div></div>`:''}`}

function legalCard(o){if(!isPS(o))return'';const lr=o.legal_review;const isLegal=S.ents[ME]?.role=='Legal reviewer';
 return `<div class="card" style="margin-top:14px" id="legal"><h2>Legal review (Public Sector)</h2>${lr?`<p>${pill(lr,lr=='Approved'?'p-ok':'p-bad')} by ${esc(name(o.legal_reviewer))} on ${esc(o.legal_reviewed_at)}${o.legal_comment?': '+esc(o.legal_comment):''}</p>`:'<p class="sub">Not yet reviewed. The deal cannot move to Proposal until a legal reviewer approves.</p>'}
 ${isLegal&&isLive()?`<div class="form"><label>Comment<input class="s" id="lg-comment"></label></div><div class="tools" style="margin-top:8px"><button class="btn" data-a="legal" data-id="${esc(o.id)}" data-d="Approved">Record approval</button><button class="btn ghost" data-a="legal" data-id="${esc(o.id)}" data-d="Rejected">Reject</button></div>`:''}</div>`}

/* ---------- Sales Territory, Booking Entity, reports (MAINT T11) ---------- */
function territoryCard(o){const rm=regionMeaning(S,o);const isFin=S.ents[ME]?.role=='Finance';const be=bookingEntity(S,o);
 return `<div class="card" style="margin-top:14px" id="terr"><h2>Territory and booking</h2><table><tbody><tr><td>Sales Territory <span class="sub">(follows the account)</span></td><td id="sales-territory"><b>${esc(salesTerritory(S,o)||'not set')}</b></td></tr>
 <tr><td>Booking Entity <span class="sub">(Finance)</span></td><td id="booking-entity"><b>${esc(be||'not set')}</b></td></tr>
 ${o.region?`<tr><td>Original Region value</td><td id="orig-region">${esc(o.region)} <span class="sub">${rm?esc(rm.note):''}</span></td></tr>`:''}</tbody></table>
 ${isFin&&isLive()?`<div class="form" style="margin-top:8px"><label>Booking Entity (country of the legal entity)<input class="s" id="bk-input" value="${esc(o.booking_entity||'')}"></label></div><div class="tools" style="margin-top:8px"><button class="btn" data-a="savebook" data-id="${esc(o.id)}">Save Booking Entity</button></div>`:'<p class="sub">Only Finance can change the Booking Entity.</p>'}</div>`}
function reportsView(){const won=kind('opportunity').filter(o=>o.stage=='Closed Won');
 const group=fn=>{const g={};for(const o of won){const k=fn(o)||'(not set)';const x=g[k]??={key:k,count:0,amount:0,deals:[]};x.count++;x.amount+=num(o.signed_amount||o.amount);x.deals.push(o.name)}return Object.values(g).sort((a,b)=>a.key.localeCompare(b.key))};
 const tbl=(id,rows)=>`<table id="${id}"><thead><tr><th>${id=='rep-commission'?'Sales Territory':'Booking Entity'}</th><th class="n">Won deals</th><th class="n">Amount</th><th>Deals</th></tr></thead><tbody>${rows.map(g=>`<tr><td>${esc(g.key)}</td><td class="n">${g.count}</td><td class="n">${money(g.amount)}</td><td class="sub">${esc(g.deals.join(', '))}</td></tr>`).join('')||'<tr><td colspan="4" class="empty">No won deals.</td></tr>'}</tbody></table>`;
 return `<h1>Commission and revenue</h1><p class="sub">Closed Won deals you can see. Commission groups by the rep's Sales Territory; revenue groups by the Booking Entity Finance set. A deal can sit under different values in each.</p>
 <div class="grid g2"><div class="card"><h2>Commission report: by Sales Territory</h2>${tbl('rep-commission',group(o=>salesTerritory(S,o)))}</div><div class="card"><h2>Revenue report: by Booking Entity</h2>${tbl('rep-revenue',group(o=>bookingEntity(S,o)))}</div></div>`}
function regionReview(){const rows=kind('opportunity').map(o=>({o,m:regionMeaning(S,o)})).filter(x=>x.m);const rev=rows.filter(x=>x.m.kind=='review');
 return `<h1>Region review</h1><p class="sub">The old shared "Region" field on opportunities was used for two things. Values last set by Finance are shown as the Booking Entity; values last set by Sales Ops that match the account are shown as the Sales Territory. The original value and its history are kept. Anything unclear is listed here for Sales Ops and Finance.</p>
 <h2>Needs review (${rev.length})</h2><div class="tbl"><table id="region-review"><thead><tr><th>Opportunity</th><th>Old Region</th><th>Last set by</th><th>Why it needs a person</th></tr></thead><tbody>${rev.map(({o,m})=>`<tr class="click" data-open="${esc(o.id)}"><td><b>${esc(o.name)}</b></td><td>${esc(m.value)}</td><td>${esc(m.by)} ${esc(when(m.when))}</td><td>${esc(m.note)}</td></tr>`).join('')||'<tr><td colspan="4" class="empty">Nothing needs review.</td></tr>'}</tbody></table></div>
 <h2 style="margin-top:18px">Sorted automatically (${rows.length-rev.length})</h2><div class="tbl"><table><thead><tr><th>Opportunity</th><th>Old Region</th><th>Treated as</th><th>Basis</th></tr></thead><tbody>${rows.filter(x=>x.m.kind!='review').map(({o,m})=>`<tr class="click" data-open="${esc(o.id)}"><td>${esc(o.name)}</td><td>${esc(m.value)}</td><td>${m.kind=='booking'?'Booking Entity':'Sales Territory'}</td><td>${esc(m.note)}</td></tr>`).join('')||'<tr><td colspan="4" class="empty">None.</td></tr>'}</tbody></table></div>`}

/* ---------- quarter-end fast-track (MAINT T12) ---------- */
function ftPanel(q,qa){const u=S.ents[ME];if(!u||u.role!='CRO'||!qa.pending)return'';
 const w=inFastWindow(DATA.today);
 return `<div class="form" style="margin-top:10px" id="ft-panel"><p class="sub">${w?`Today is one of the last two business days of the quarter (${lastTwoBusinessDays(DATA.today).join(' and ')}): you can approve this quote in one step on behalf of the whole chain. Finance will review it afterwards.`:`Quarter-end fast-track is only available on the last two business days of the quarter (${lastTwoBusinessDays(DATA.today).join(' and ')}). Today the normal chain applies.`}</p>
 ${w&&isLive()?`<label>Comment<input class="s" id="ft-comment"></label><div class="tools" style="margin-top:8px"><button class="btn" data-a="fasttrack" data-id="${esc(q.id)}">Approve in one step (${FAST})</button></div>`:''}</div>`}
function fastTrackView(){const fts=kind('fasttrack').map(f=>({f,q:S.ents[f.ft_quote]})).sort((a,b)=>(a.f.ft_at||'').localeCompare(b.f.ft_at||''));const isFin=S.ents[ME]?.role=='Finance';
 const pend=fts.filter(x=>x.f.review_status=='Pending');
 const quarters=[...new Set(fts.map(x=>x.f.ft_quarter))].sort();
 return `<h1>Fast-track review</h1><p class="sub">Quotes the CRO approved in one step on the last two business days of a quarter. Finance reviews each by 10 business days after quarter-end (weekends skipped; the app has no holiday calendar) and records Accepted or Queried.</p>
 <h2>Waiting for Finance review (${pend.length})</h2><div class="tbl"><table id="ft-pending"><thead><tr><th>Quote</th><th>Quarter</th><th class="n">Discount</th><th class="n">Amount</th><th>CRO approved</th><th>Review due</th><th></th></tr></thead><tbody>
 ${pend.map(({f,q})=>`<tr><td><b>${esc(q?.name||f.ft_quote)}</b><br><span class="sub">${esc(name(quoteAccount(S,q||{id:''})))}</span></td><td>${esc(f.ft_quarter)}</td><td class="n">${esc(f.approved_discount)}%</td><td class="n">${money(f.approved_quote_amount)}</td><td>${esc(name(f.ft_by))}, ${esc(f.ft_at)}</td><td>${esc(f.review_due)}${DATA.today>f.review_due?' '+pill('Overdue','p-bad'):''}</td>
 <td>${isFin&&isLive()?`<input class="s" id="rv-${esc(f.id)}" placeholder="Comment" style="width:160px"> <button class="btn sm" data-a="review" data-id="${esc(f.id)}" data-d="Accepted">Accepted</button> <button class="btn sm ghost" data-a="review" data-id="${esc(f.id)}" data-d="Queried">Queried</button>`:''}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">Nothing waiting.</td></tr>'}</tbody></table></div>
 <h2 style="margin-top:18px">Report by quarter</h2>
 ${quarters.map(qt=>`<div class="card" style="margin-bottom:10px"><h3>${esc(qt)}</h3><table class="ft-report" data-quarter="${esc(qt)}"><thead><tr><th>Quote</th><th class="n">Discount</th><th class="n">Amount</th><th>CRO approval date</th><th>Finance review</th></tr></thead><tbody>${fts.filter(x=>x.f.ft_quarter==qt).map(({f,q})=>`<tr><td>${esc(q?.name||f.ft_quote)}</td><td class="n">${esc(f.approved_discount)}%</td><td class="n">${money(f.approved_quote_amount)}</td><td>${esc(f.decided_on)}</td><td>${pill(f.review_status,f.review_status=='Accepted'?'p-ok':f.review_status=='Queried'?'p-bad':'p-amb')}${f.review_by?' '+esc(name(f.review_by))+' '+esc(f.review_at):''}${f.review_comment?'<br>'+esc(f.review_comment):''}</td></tr>`).join('')}</tbody></table></div>`).join('')||'<p class="sub">No fast-tracked quotes yet.</p>'}`}

/* ---------- marketing enrichment feed (MAINT T13) ---------- */
let ENR=null;
function runEnrichment(text){const recs=parseCsv(text);const res=[];
 for(const r of recs){const c=findContact(S,r);
  if(!c){res.push({who:r.name||r.email,field:'',value:'',stored:'',outcome:'No matching contact',cls:'p-amb'});continue}
  for(const f of ENRICH_FIELDS){const v=(r[f]||'').trim();if(!v)continue;const stored=S.ents[c.id][f]||'';
   if(stored==v){res.push({who:c.name,id:c.id,field:f,value:v,stored,outcome:'Agrees with the stored value',cls:''});continue}
   if(openConflicts().some(h=>h.entity==c.id&&h.attr==f&&h.value==v)){res.push({who:c.name,id:c.id,field:f,value:v,stored,outcome:'Held for a person to decide (already waiting)',cls:'p-amb'});continue}
   const out=core.commit([{entity:c.id,attr:f,value:v}],{source:ENRICH_SOURCE,origin:'inferred',me:ME,label:'Enrichment feed: '+c.name+' '+f});
   S=core.stateAt(T,ME);
   if(out.refused.length)res.push({who:c.name,id:c.id,field:f,value:v,stored,outcome:'Refused: '+out.refused[0],cls:'p-bad'});
   else if(out.held.length)res.push({who:c.name,id:c.id,field:f,value:v,stored,outcome:'Held for a person to decide',cls:'p-amb',stored_source:(S.ents[c.id]._meta[f]||{}).source});
   else res.push({who:c.name,id:c.id,field:f,value:v,stored,outcome:stored?'Updated':'Filled an empty field',cls:'p-ok'})}}
 return res}
function enrichView(){const r=ENR;
 return `<h1>Marketing enrichment feed</h1><p class="sub">Load the weekly enrichment file (email, name, title, phone, mobile). The feed never silently overwrites a value that is already held: if it disagrees, the change waits on <a href="#" data-go="exceptions">Holds and conflicts</a> for a person, with both values and where each came from. Rows that agree, or fill an empty field, load normally. A correction typed by a rep replaces what the feed or an import said.</p>
 <div class="card"><textarea class="s" id="enr-text" rows="7" style="width:100%;font-family:monospace" placeholder="Paste the enrichment CSV here"></textarea>
 <div class="tools" style="margin-top:10px"><button class="btn" data-a="enrich" ${dis()}>Load feed</button><button class="btn ghost" data-a="enrichsample">Fill with this week's sample file</button></div></div>
 ${r?`<div class="card" style="margin-top:14px"><h2>Result: ${r.filter(x=>x.cls=='p-ok').length} loaded, ${r.filter(x=>x.outcome.startsWith('Agrees')).length} agreed, ${r.filter(x=>x.outcome.startsWith('Held')).length} held for a person, ${r.filter(x=>x.outcome.startsWith('No match')).length} unmatched</h2>
 <div class="tbl"><table id="enr-result"><thead><tr><th>Contact</th><th>Field</th><th>Feed says</th><th>Stored</th><th>Outcome</th></tr></thead><tbody>${r.map(x=>`<tr><td>${esc(x.who)}</td><td>${esc(x.field)}</td><td>${esc(x.value)}</td><td>${esc(x.stored)}</td><td>${pill(x.outcome,x.cls)}</td></tr>`).join('')}</tbody></table></div></div>`:''}`}

/* ---------- leads, contacts, import (MAINT T1, T2) ---------- */
const leadCard=l=>l?`<div class="card" style="margin-top:14px"><h2>Converted from lead <a href="#" data-open="${esc(l.id)}">${esc(l.name)}</a></h2><table><tbody>${LEAD_FIELDS.map(([f,lb])=>l[f]?`<tr><td>${lb}</td><td>${esc(f=='annual_revenue'?money(l[f]):l[f])}</td></tr>`:'').join('')}</tbody></table><p class="sub">Everything captured on the lead is kept here, including fields with no home on the contact or deal.</p></div>`:'';
const leadOf=id=>{const e=(S.outgoing[id]||[]).find(l=>l.kind=='converted_from');return e?S.ents[e.to]:null};
function leads(){const rows=kind('lead').sort((a,b)=>(a.lead_status==b.lead_status?0:a.lead_status=='New'?-1:1)||a.name.localeCompare(b.name));
 return `<h1>Leads</h1><p class="sub">${rows.length} leads. Convert a qualified lead to create the account, contact and opportunity in one step.</p>
 <div class="tbl"><table><thead><tr><th>Lead</th><th>Company</th><th>Email</th><th>Phone</th><th>Source</th><th>Country</th><th>Team</th><th class="n">Annual revenue</th><th>Status</th></tr></thead><tbody>
 ${rows.map(l=>`<tr class="click" data-open="${esc(l.id)}"><td><b>${esc(l.name)}</b></td><td>${esc(l.company)}</td><td>${esc(l.email)}</td><td>${esc(l.phone)}</td><td>${esc(l.lead_source)}</td><td>${esc(l.country)}</td><td>${esc(l.territory)}</td><td class="n">${l.annual_revenue?Number(l.annual_revenue).toLocaleString('en-US'):''}</td><td>${pill(l.lead_status,l.lead_status=='Converted'?'p-ok':'')}</td></tr>`).join('')||'<tr><td colspan="9" class="empty">No leads yet.</td></tr>'}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>New lead</h2><div class="form">
  <label>Name<input class="s" id="l-name"></label><label>Company<input class="s" id="l-company"></label><label>Email<input class="s" id="l-email"></label>
  <label>Phone<input class="s" id="l-phone"></label><label>Mobile<input class="s" id="l-mobile"></label><label>Title<input class="s" id="l-title"></label>
  <label>Lead source<select class="s" id="l-source"><option value="">(unknown)</option>${core.allowed('lead_source').map(o=>`<option>${esc(o)}</option>`).join('')}</select></label>
  <label>Country<input class="s" id="l-country"></label><label>Notes<input class="s" id="l-notes"></label></div>
  <div class="tools" style="margin-top:10px"><button class="btn" data-a="newlead" ${dis()}>Add lead</button></div></div>`}
function lead(id){const l=S.ents[id];if(!l)return notFound();
 const con=(S.outgoing[id]||[]).find(x=>x.kind=='converted_to');
 return `<p><a href="#" data-go="leads">← All leads</a></p><h1>${esc(l.name)} ${pill(l.lead_status,l.lead_status=='Converted'?'p-ok':'')}</h1><p class="sub">${esc(l.company)} · ${esc(l.email)}</p>
 <div class="grid g2"><div class="card"><h2>Lead details</h2><div class="form" id="leadForm">${LEAD_FIELDS.filter(([f])=>f!='lead_status').map(([f,lb])=>fieldHTML(l,f,lb)).join('')}</div>
  <div class="tools" style="margin-top:10px"><button class="btn" data-a="savefields" data-id="${esc(id)}" data-form="leadForm" ${dis()}>Save changes</button></div>${holdCards(id)}</div>
  <div class="card"><h2>Convert</h2>${l.lead_status=='Converted'?`<p>Converted. ${con?`<a href="#" data-open="${esc(con.to)}">Open the contact</a>`:''}</p>`:`
   <div class="form"><label>Account<select class="s" id="cv-acc"><option value="">Create a new account for ${esc(l.company)}</option>${kind('account').sort((a,b)=>a.name.localeCompare(b.name)).map(a=>`<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('')}</select></label></div>
   <div class="tools" style="margin-top:10px"><button class="btn" data-a="convert" data-id="${esc(id)}" ${dis()}>Convert to account, contact and opportunity</button></div>`}</div></div>
 <div class="card" style="margin-top:14px"><h2>Where each value came from</h2><div class="hist">${hist(id)}</div></div>`}
function contact(id){const c=S.ents[id];if(!c)return notFound();
 const acc=(S.outgoing[id]||[]).find(x=>x.kind=='works_at');const a=acc&&S.ents[acc.to];
 return `<p><a href="#" data-go="accounts">← All accounts</a></p><h1>${esc(c.name)}</h1><p class="sub">${esc(c.title)} · ${a?`<a href="#" data-open="${esc(a.id)}">${esc(a.name)}</a>`:'no account'}</p>
 <div class="grid g2"><div class="card"><h2>Contact details</h2><div class="form" id="conForm">${[['name','Name'],['title','Title'],['email','Email'],['phone','Phone'],['mobile','Mobile']].map(([f,l])=>fieldHTML(c,f,l)).join('')}</div>
  <div class="tools" style="margin-top:10px"><button class="btn" data-a="savefields" data-id="${esc(id)}" data-form="conForm" ${dis()}>Save changes</button></div>${holdCards(id)}</div>
  <div>${leadCard(leadOf(id))}</div></div>
 <div class="card" style="margin-top:14px"><h2>Where each value came from</h2><div class="hist">${hist(id)}</div></div>`}
let IMPORT=null;
function importView(){const r=IMPORT;
 const tbl=(h,rows)=>`<div class="tbl"><table><thead><tr>${h.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows||`<tr><td colspan="${h.length}" class="empty">None.</td></tr>`}</tbody></table></div>`;
 return `<h1>Import leads</h1><p class="sub">Paste a CSV (first_name, last_name, company, email, phone, lead_source, country, annual_revenue_usd, notes). Rows are matched on email, ignoring letter case, against contacts and leads already held; matches are never overwritten. Rows that cannot be loaded come back with a reason.</p>
 <div class="card"><textarea class="s" id="imp-text" rows="8" style="width:100%;font-family:monospace" placeholder="Paste CSV here"></textarea>
 <div class="tools" style="margin-top:10px"><button class="btn" data-a="import" ${dis()}>Import</button><button class="btn ghost" data-a="sample">Fill with the Retail Expo list</button></div></div>
 ${r?`<div class="card" style="margin-top:14px"><h2>Result: ${r.loaded.length} loaded, ${r.duplicates.length} already held, ${r.review.length} for review, ${r.rejected.length} rejected</h2>
 <h3>Loaded as leads</h3>${tbl(['Line','Name','Company','Team'],r.loaded.map(x=>`<tr><td>${x.line}</td><td><a href="#" data-open="${esc(x.id)}">${esc(x.who)}</a></td><td>${esc(x.company)}</td><td>${esc(x.territory)}</td></tr>`).join(''))}
 <h3 id="imp-review">For review by a person (not loaded)</h3>${tbl(['Line','Name','Company on row','Why'],r.review.map(x=>`<tr><td>${x.line}</td><td>${esc(x.who)}</td><td>${esc(x.company)}</td><td>${esc(x.reason)}</td></tr>`).join(''))}
 <h3 id="imp-dups">Already held (skipped, nothing overwritten)</h3>${tbl(['Line','Name','Why'],r.duplicates.map(x=>`<tr><td>${x.line}</td><td>${esc(x.who)}</td><td>${esc(x.reason)}</td></tr>`).join(''))}
 <h3 id="imp-rejected">Rejected rows</h3>${tbl(['Line','Name','Company','Reason'],r.rejected.map(x=>`<tr><td>${x.line}</td><td>${esc(x.who)}</td><td>${esc(x.company)}</td><td>${esc(x.reason)}</td></tr>`).join(''))}</div>`:''}`}

/* ---------- render and wiring ---------- */
const DENIED=`<h1>Access denied</h1><p class="sub">This record is outside your territory or role, so it is not shown to you.</p>`;
function render(){const m=$('main');
 const rec=['account','opp','contact','quote'].includes(VIEW)&&OPEN?S.ents[OPEN]:null;RO=false;
 if(rec&&!canSee(S,rec,ME)){m.innerHTML=DENIED;header();nav();return}
 if(rec)RO=!canEdit(S,rec,ME);
 const views={home,enrich:enrichView,fasttrack:fastTrackView,reports:reportsView,regions:regionReview,exceptions_p:pricingExceptions,pipeline:pipelineView,approvals,quote:()=>quote(OPEN),leads,import:importView,accounts,opps,tasks,exceptions,audit,rules,account:()=>account(OPEN),opp:()=>opp(OPEN),lead:()=>lead(OPEN),contact:()=>contact(OPEN)};
 m.innerHTML=(RO?`<div class="verdict" id="readonly">Read-only: your role cannot edit this record.</div>`:'')+(views[VIEW]||home)();header();nav();}
$('main').onclick=e=>{
 const rv=e.target.closest('[data-rv]');if(rv){RV=rv.dataset.rv;render();return}
 const g=e.target.closest('[data-go]');if(g){e.preventDefault();go(g.dataset.go);return}
 const op=e.target.closest('[data-open]');if(op){e.preventDefault();const id=op.dataset.open;go(id.startsWith('account:')?'account':id.startsWith('contact:')?'contact':id.startsWith('lead:')?'lead':id.startsWith('quote:')?'quote':'opp',id);return}
 const b=e.target.closest('[data-a]');if(!b)return;
 const a=b.dataset.a;
 if(a=='stage'){const rows=pendingForm(b.dataset.id,'oppForm');rows.push({entity:b.dataset.id,attr:'stage',value:b.dataset.to});act(rows,'Stage: '+b.dataset.to)}
 else if(a=='reopen'){const o=S.ents[b.dataset.id];const to=o.stage=='Closed Won'?'Negotiation':'Prospecting';act([{entity:o.id,attr:'stage',value:to},{entity:o.id,attr:'reopened_by',value:ME},{entity:o.id,attr:'reopened_at',value:new Date().toISOString().slice(0,16).replace('T',' ')}],'Reopened as '+to)}
 else if(a=='signoff'){const o=S.ents[b.dataset.id];act([{entity:o.id,attr:'stage',value:'Closed Won'},{entity:o.id,attr:'approver',value:ME},{entity:o.id,attr:'signed_by',value:ME},{entity:o.id,attr:'signed_amount',value:String(o.amount||'')}],'Signed off as Closed Won')}
 else if(a=='savefields'){saveFields(b.dataset.id,b.dataset.form)}
 else if(a=='newlead'){const v=k=>$('l-'+k).value.trim();if(!v('name')){toast('Give the lead a name',true);return}
  const {id,rows}=newLeadRows({name:v('name'),company:v('company'),email:v('email').toLowerCase(),phone:v('phone'),mobile:v('mobile'),title:v('title'),lead_source:v('source'),country:v('country'),notes:v('notes')},ME);
  const r=act(rows,'New lead '+v('name'));if(r&&!r.refused.length&&!r.held.length)go('lead',id)}
 else if(a=='convert'){const l=S.ents[b.dataset.id];const cv=convertRows(l,$('cv-acc').value,ME,S);
  const r=act(cv.rows,'Converted lead '+l.name);if(r&&!r.refused.length&&!r.held.length)go('contact',cv.contact)}
 else if(a=='sample'){$('imp-text').value=DATA.samples.retail_expo}
 else if(a=='import'){const plan=planImport($('imp-text').value,S,ME);IMPORT=plan;
  if(plan.rows.length)act(plan.rows,'Imported '+plan.loaded.length+' leads',{source:'Import: lead list'});else toast('Nothing to load');
  IMPORT=plan;render()}
 else if(a=='newquote'){const o=S.ents[b.dataset.id];const nm=$('q-name').value.trim()||('Quote for '+o.name);const id='quote:'+slug(nm)+'-'+uid36(),ed='edge:'+id+':for_opp';
  const rows=[{entity:id,attr:'kind',value:'quote'},{entity:id,attr:'name',value:nm},{entity:id,attr:'quote_status',value:'Draft'},{entity:id,attr:'owner',value:ME},{entity:id,attr:'created_by',value:ME},{entity:id,attr:'priced_on',value:DATA.today},
   {entity:id,attr:'quote_amount',value:$('q-amt').value||'0'},{entity:id,attr:'discount',value:$('q-disc').value||'0'},
   {entity:ed,attr:'from',value:id},{entity:ed,attr:'kind',value:'for_opp'},{entity:ed,attr:'to',value:o.id},{entity:ed,attr:'rule',value:'set by Page'}];
  if($('q-reason').value.trim())rows.push({entity:id,attr:'discount_reason',value:$('q-reason').value.trim()});
  const r=act(rows,'New quote '+nm);if(r&&!r.refused.length&&!r.held.length)go('quote',id)}
 else if(a=='qstatus'){act([{entity:b.dataset.id,attr:'quote_status',value:b.dataset.to}],'Quote '+b.dataset.to)}
 else if(a=='gendoc'){act([{entity:b.dataset.id,attr:'document_at',value:DATA.today}],'Customer document generated')}
 else if(a=='decide'){const q=S.ents[b.dataset.id];act(decisionRows(q,ME,b.dataset.step,b.dataset.decision,($('ap-comment')||{}).value||'',S),b.dataset.decision+' as '+b.dataset.step)}
 else if(a=='moveterr'){act([{entity:b.dataset.id,attr:'region',value:$('mv-terr').value}],'Territory moved to '+$('mv-terr').value,{source:'Territory change by '+name(ME),resolve:true})}
 else if(a=='newexc'){const nm=$('x-name').value.trim();if(!nm||!$('x-limit').value||!$('x-from').value||!$('x-to').value){toast('Name, limit and both dates are needed',true);return}
  const id='exception:'+slug(nm)+'-'+uid36();act([{entity:id,attr:'kind',value:'exception'},{entity:id,attr:'name',value:nm},{entity:id,attr:'exception_account',value:$('x-acc').value},{entity:id,attr:'limit_pct',value:$('x-limit').value},{entity:id,attr:'starts_on',value:$('x-from').value},{entity:id,attr:'expires_on',value:$('x-to').value},{entity:id,attr:'authorised_by',value:ME},{entity:id,attr:'authorised_on',value:DATA.today},{entity:id,attr:'discount_reason',value:$('x-why').value}],'Pricing exception '+nm)}
 else if(a=='legal'){const rows=[{entity:b.dataset.id,attr:'legal_review',value:b.dataset.d},{entity:b.dataset.id,attr:'legal_reviewer',value:ME},{entity:b.dataset.id,attr:'legal_reviewed_at',value:new Date().toISOString().slice(0,16).replace('T',' ')}];
  const c=($('lg-comment')||{}).value;if(c)rows.push({entity:b.dataset.id,attr:'legal_comment',value:c});act(rows,'Legal review '+b.dataset.d)}
 else if(a=='savebook'){act([{entity:b.dataset.id,attr:'booking_entity',value:$('bk-input').value.trim()}],'Booking Entity saved')}
 else if(a=='fasttrack'){const q=S.ents[b.dataset.id];act(fastTrackRows(q,ME,S,($('ft-comment')||{}).value||'',DATA.today),FAST+' approval')}
 else if(a=='review'){const c=($('rv-'+b.dataset.id)||{}).value||'';const rows=[{entity:b.dataset.id,attr:'review_status',value:b.dataset.d},{entity:b.dataset.id,attr:'review_by',value:ME},{entity:b.dataset.id,attr:'review_at',value:new Date().toISOString().slice(0,16).replace('T',' ')}];if(c)rows.push({entity:b.dataset.id,attr:'review_comment',value:c});act(rows,'Fast-track '+b.dataset.d)}
 else if(a=='enrichsample'){$('enr-text').value=DATA.samples.enrichment}
 else if(a=='enrich'){ENR=runEnrichment($('enr-text').value);refresh()}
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
$('main').onchange=e=>{if(e.target.id=='pa-a'){PIPE.a=e.target.value;render()}else if(e.target.id=='pa-b'){PIPE.b=e.target.value;render()}};
core.replay();
refresh();
/* test hook: read-only access to the page's state for test.js (no business logic here) */
window.crm={core,data:DATA,state:()=>S,times:()=>core.times(),act,go,setToday:d=>{DATA.today=d;try{localStorage.setItem('larkspur-today',d)}catch(_){};refresh()}};
