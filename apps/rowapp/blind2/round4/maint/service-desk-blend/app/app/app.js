/* Beacon Service Desk: the app-specific screens. All business data and state live in the row store (rowcore.js);
   every change goes through core.commit(), so the dictionary, rules.csv, conflict holds and the kernel's holds decide it. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'beacon-servicedesk-v1'});
const replayed=core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('beacon-me')||'person:camille'}catch(e){return'person:camille'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),Q='',SORT={},OPEN=null,HOLDF='',AQ='';
const RV={incident:'all',request:'rall',change:'call',ci:'call2'};
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const short=id=>{const e=S.ents[id];return e&&e.name?e.name.split(' ')[0]:(id?String(id).split(':').pop():'')};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const money=v=>{if(v===''||v==null||isNaN(+v))return'';return(+v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})};
const CLABEL=Object.fromEntries(DATA.computed.map(c=>[c.name,c.label]));
const FIELDLABEL=a=>CLABEL[a]||a.replace(/_/g,' ');
/* SERVICEDESK T4: partner (managed-service) agents see only tickets assigned to Partner Desktop, the items linked to them, and people.
   NOTE: this is enforced in this page only. The page carries the whole store, so it is not a security boundary on its own. */
const PARTNER_GROUP='Partner Desktop';
let PARTNER=false;const isPartner=()=>PARTNER;
function partnerView(c){const keep={};const tick=Object.values(c.ents).filter(e=>(e.kind=='incident'||e.kind=='request')&&e.assignment_group==PARTNER_GROUP);
 for(const e of Object.values(c.ents))if(e.kind=='person'||e.kind=='kb')keep[e.id]=e;
 for(const t of tick){keep[t.id]=t;const ci=t.ci||((c.outgoing[t.id]||[]).find(l=>l.kind=='affects')||{}).to;if(ci&&c.ents[ci])keep[ci]=c.ents[ci]}
 for(const e of Object.values(c.ents))if(e.kind=='comment'&&(c.outgoing[e.id]||[]).some(l=>l.kind=='on'&&keep[l.to]&&keep[l.to].kind!='person'))keep[e.id]=e;
 return{...c,ents:keep}}
const PARTNER_NAV=['dashboard','incidents','requests','cmdb','kb'];
function permit(rows){if(!isPartner())return'';const cur=core.stateAt(null,ME);
 for(const r of rows){const ent=r.entity.startsWith('edge:')?(rows.find(x=>x.entity==r.entity&&x.attr=='from')||{}).value:r.entity;const e=cur.ents[ent]||{};
  const k=e.kind||(rows.find(x=>x.entity==ent&&x.attr=='kind')||{}).value;
  if(k=='change'||k=='ci')return'partner agents cannot change '+(k=='ci'?'configuration items':'changes');
  if(['approved_by','cab_approved_by','cab_secondary','emergency_approver'].includes(r.attr))return'partner agents cannot approve';
  if((k=='incident'||k=='request')&&e.kind&&e.assignment_group!=PARTNER_GROUP)return'this ticket is not assigned to Partner Desktop';
  if(r.attr=='assignment_group'&&r.value!=PARTNER_GROUP)return'partner agents can only assign within Partner Desktop'}
 return''}
function refresh(){S=core.stateAt(T,ME);const live=T==null?S:core.stateAt(null,ME);PARTNER=(live.ents[ME]||{}).role=='Partner agent';if(PARTNER)S=partnerView(S);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
const srcName=()=>'Beacon page ('+name(ME)+')';
/* one door: every user action is one change to the store, gated */
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const no=permit(rows);if(no){toast('Not allowed: '+no,true);return{refused:['Not allowed: '+no],held:[],keep:[]}}
 const r=core.commit(rows,{source:srcName(),me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
/* only send fields that differ from what is stored, so a save never rewrites the provenance of a value it did not change */
const changed=(id,obj)=>Object.entries(obj).filter(([a,v])=>(S.ents[id]?.[a]??'')!==v).map(([entity,v])=>({entity:id,attr:entity,value:v}));
const STATUS_PILL={'Closed':'p-ok','Resolved':'p-ok','Fulfilled':'p-ok','Completed':'p-ok','CAB approved':'p-blue','Fulfilling':'p-blue','Pending approval':'p-vio','Awaiting manager approval':'p-vio','Pending CAB':'p-vio','CAB review':'p-vio',
 'In progress':'p-amb','Implementing':'p-amb','On hold':'p-vio','Declined':'p-bad','Rejected':'p-bad','New':'p-blue','Requested':'p-blue','Draft':''};
const pill=(s,cls)=>s?`<span class="pill ${cls??STATUS_PILL[s]??''}">${esc(s)}</span>`:'';
const prioPill=p=>pill(p,p=='P1'?'p-bad':p=='P2'?'p-amb':p=='P3'?'p-blue':'');
const slaPill=s=>s?pill(s,s=='breached'?'p-bad':s=='at risk'?'p-amb':s=='met'?'p-ok':''):'';
const healthPill=h=>pill(h,h=='at risk'?'p-bad':h=='watch'?'p-amb':h=='retired'?'':'p-ok');
const flag=(e,w)=>e.amended?' '+pill(w,'p-bad'):'';

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the service desk as it was believed at <b>${esc(when(T))}</b>. Values, statuses and holds are replayed from the store's two clocks; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 const opts=Object.values(core.stateAt(null,ME).ents).filter(e=>e.kind=='person').sort((a,b)=>a.name.localeCompare(b.name));
 $('me').innerHTML=opts.map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('beacon-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};

/* ---------- nav ---------- */
const NAV=[['dashboard','Dashboard'],['incidents','Incidents'],['requests','Service requests'],['changes','Change management'],['cmdb','CMDB'],['kb','Knowledge'],['reports','Reports'],
 ['exceptions','Exceptions & conflicts'],['approvalexc','Approval exceptions'],['audit','Audit trail'],['rules','Rules & dictionary']];
const openHolds=()=>DATA.holds.filter(h=>(!T||h.held_at<=T)&&!h.reason.startsWith('waits')&&!(h.resolved&&(!T||h.resolved.at<=T)));
const isOpen=e=>e.status!='Resolved'&&e.status!='Closed';
function nav(){if(isPartner()&&!PARTNER_NAV.includes(VIEW))VIEW='dashboard';const cnt={incidents:kind('incident').filter(isOpen).length,requests:kind('request').filter(r=>r.status=='Pending approval'||r.status=='Awaiting manager approval').length,
  changes:kind('change').filter(c=>c.status=='Pending CAB'||c.status=='CAB review').length,exceptions:openHolds().length};
 $('nav').innerHTML='<h4>Service</h4>'+NAV.filter(([id])=>!isPartner()||PARTNER_NAV.includes(id)).map(([id,l],i)=>(id=='exceptions'?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- dashboard ---------- */
function trend(){return core.times().map(t=>{const c=core.stateAt(t);const r=Object.values(c.ents).filter(e=>e.kind=='incident');return{t,n:r.length,o:r.filter(isOpen).length}})}
function lineChart(pts){const W=560,H=180,L=34,B=24,R=10,Tp=10;const n=Math.max(1,...pts.map(p=>p.n));const x=i=>L+(W-L-R)*(pts.length<2?.5:i/(pts.length-1)),y=v=>H-B-(H-B-Tp)*v/n;
 const path=k=>pts.map((p,i)=>(i?'L':'M')+x(i).toFixed(1)+','+y(p[k]).toFixed(1)).join('');const cur=T==null?pts.length-1:pts.findIndex(p=>p.t==T);
 return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Incidents known and still open over recorded time">
 ${[0,.5,1].map(f=>`<line x1="${L}" x2="${W-R}" y1="${y(n*f)}" y2="${y(n*f)}" stroke="currentColor" opacity=".12"/><text x="${L-6}" y="${y(n*f)+4}" font-size="10" text-anchor="end" opacity=".6">${Math.round(n*f)}</text>`).join('')}
 <path d="${path('n')}" fill="none" stroke="var(--violet)" stroke-width="2" stroke-dasharray="4 3"/><path d="${path('o')}" fill="none" stroke="var(--acc)" stroke-width="2.5"/>
 ${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.o)}" r="${i==cur?5:2.5}" fill="var(--acc)"><title>${esc(when(p.t))}: ${p.n} incidents known, ${p.o} open</title></circle>`).join('')}
 ${pts.map((p,i)=>i%3==0?`<text x="${x(i)}" y="${H-6}" font-size="10" text-anchor="middle" opacity=".6">${esc(p.t.slice(5,10))}</text>`:'').join('')}</svg>
 <div class="sub" style="margin:4px 0 0"><span style="color:var(--acc)">━</span> open incidents &nbsp; <span style="color:var(--violet)">┅</span> all incidents known. Each point is recomputed from the rows as they stood at that recorded time.</div>`}
function dashboard(){const inc=kind('incident'),open=inc.filter(isOpen),chg=kind('change'),req=kind('request');
 const p12=open.filter(i=>i.priority=='P1'||i.priority=='P2'),breached=open.filter(i=>i.sla=='breached'),unassigned=open.filter(i=>i.status=='New'&&!i.assigned_to);
 const amended=[...chg.filter(c=>c.amended),...inc.filter(i=>i.amended)],conflicts=openHolds().filter(h=>h.code=='HOLD-CONFLICT');
 const proposed=DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T)&&S.ents[r.entity]);
 const pts=trend();const by={};for(const i of open){const k=i.assigned_to||'';(by[k]??={n:0,p:0,b:0}).n++;if(i.priority=='P1'||i.priority=='P2')by[k].p++;if(i.sla=='breached')by[k].b++}
 return `<h1>Service desk overview</h1><p class="sub">${esc(APP.entity_name)} · ${inc.length} incidents, ${req.length} requests, ${chg.length} changes · as of ${esc(when(T||DATA.today))}</p>
 <div class="grid g4">
 <div class="card kpi"><div class="l">Open incidents</div><div class="v" id="k-open">${open.length}</div><div class="d">${unassigned.length} unassigned · ${open.filter(i=>i.status=='On hold').length} on hold</div></div>
 <div class="card kpi"><div class="l">Open P1 / P2</div><div class="v" style="color:${p12.length?'var(--warn)':'inherit'}">${p12.length}</div><div class="d">${open.filter(i=>i.priority=='P1').length} P1</div></div>
 <div class="card kpi"><div class="l">SLA breached</div><div class="v" id="k-breach" style="color:${breached.length?'var(--warn)':'inherit'}">${breached.length}</div><div class="d">targets in app.csv: P1 ${APP.sla_p1}h (${APP.sla_p1_before}h if opened before ${esc(APP.sla_p1_effective)}) · P2 ${APP.sla_p2}h · P3 ${APP.sla_p3}h · P4 ${APP.sla_p4}h</div></div>
 <div class="card kpi"><div class="l">Awaiting a decision</div><div class="v">${req.filter(r=>r.status=='Pending approval').length+chg.filter(c=>c.status=='Pending CAB').length}</div><div class="d">${req.filter(r=>r.status=='Pending approval').length} requests · ${chg.filter(c=>c.status=='Pending CAB').length} changes at CAB</div></div></div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Incidents over recorded time</h2>${lineChart(pts)}</div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">
  ${amended.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill(r.kind=='change'?'Amended after approval':'Amended after close','p-bad')} <b>${esc(r.name)}</b> ${esc(r.short_description)}</li>`).join('')}
  ${breached.slice(0,4).map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('SLA breached','p-bad')} <b>${esc(r.name)}</b> ${prioPill(r.priority)} ${esc(r.short_description)}</li>`).join('')}
  ${proposed.map(p=>`<li data-r="${esc(p.entity)}" style="cursor:pointer">${pill('Proposed','p-vio')} <b>${esc(name(p.entity))}</b>: ${esc(p.source)} suggests ${esc(p.attr)}</li>`).join('')}
  ${isPartner()?'':`<li><a href="#exceptions" data-go="exceptions">${conflicts.length} open conflict${conflicts.length==1?'':'s'} waiting for a person</a></li>
  <li><a href="#exceptions" data-go="exceptions">${openHolds().length} change${openHolds().length==1?'':'s'} held at the gate</a></li>`}</ul></div></div>
 <div class="grid g2" style="margin-top:14px">
 <div class="card"><h2>Workload by assignee</h2><table><thead><tr><th>Assignee</th><th class="n">Open</th><th class="n">P1/P2</th><th class="n">Breached</th><th style="width:30%">Load</th></tr></thead><tbody>
 ${Object.entries(by).sort().map(([p,v])=>`<tr><td>${p?esc(name(p)):'<span class="sub">Unassigned</span>'}</td><td class="n">${v.n}</td><td class="n">${v.p||''}</td><td class="n">${v.b||''}</td><td><div class="bar"><i style="width:${v.n/open.length*100}%;background:var(--acc)"></i></div></td></tr>`).join('')}</tbody></table></div>
 <div class="card"><h2>Configuration item health</h2><table><thead><tr><th>Item</th><th>Class</th><th class="n">Open</th><th>Health</th></tr></thead><tbody>
 ${kind('ci').filter(c=>c.health!='healthy').sort((a,b)=>b.open_incidents-a.open_incidents).map(c=>`<tr class="click" data-r="${esc(c.id)}"><td>${esc(c.name)}</td><td>${esc(c.ci_class)}</td><td class="n">${c.open_incidents}</td><td>${healthPill(c.health)}</td></tr>`).join('')}</tbody></table>
 <h3>Recent activity</h3><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&r.attr=='status'&&S.ents[r.entity]).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,7).map(r=>`<li><b>${esc(name(r.entity))}</b> ${esc(r.attr)} → ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

/* ---------- generic list ---------- */
function listView(k,title,blurb,cols,form){const vs=DATA.views.filter(v=>v.entity_kind==k);const v=vs.find(x=>x.id==RV[k])||vs[0];
 const all=kind(k);const sc=SORT[k]||{c:v.sort||'name',d:-1};
 let rows=all.filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(e=>!Q||cols.map(c=>c[3]?c[3](e,true):e[c[0]]).join(' ').toLowerCase().includes(Q.toLowerCase()));
 rows.sort((a,b)=>{const x=a[sc.c]??'',y=b[sc.c]??'';return(typeof x=='number'?x-y:String(x).localeCompare(String(y)))*sc.d});
 return `<h1>${title}</h1><p class="sub">${blurb}</p>${form||''}
 <div class="tabs">${vs.map(x=>`<button data-rv="${esc(x.id)}" data-rk="${k}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${all.filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</span></button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search" value="${esc(Q)}" aria-label="Search ${title}" style="width:280px"><span class="sub">${rows.length} shown</span></div>
 <div class="tbl"><table id="ltable"><thead><tr>${cols.map(([c,l,cl])=>`<th class="${cl||''}" data-sort="${c}" data-sk="${k}">${l}${sc.c==c?(sc.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}">${cols.map(([c,l,cl,fn])=>`<td class="${cl||''}">${fn?fn(e):esc(e[c])}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="empty">Nothing in this view.</td></tr>`}</tbody></table></div>`}
const sel=(id,opts,cur,blank)=>`<select id="${id}" class="s">${blank?`<option value="">${blank}</option>`:''}${opts.map(o=>{const [v,l]=Array.isArray(o)?o:[o,o];return`<option value="${esc(v)}" ${v==cur?'selected':''}>${esc(l)}</option>`}).join('')}</select>`;
const codes=a=>core.allowed(a);
/* SERVICEDESK T5: two-level category. The pairs live in lookups.csv (table subcategory); old values map through table legacy_category. */
const CAT_MAIN=[...new Set((DATA.lookups||[]).filter(r=>r.table=='subcategory').map(r=>r.a))];
const subsOf=c=>(DATA.lookups||[]).filter(r=>r.table=='subcategory'&&r.a==c).map(r=>r.b);
function bindSub(catId,subId){const c=$(catId),s=$(subId);if(!c||!s)return;const fill=()=>{const cur=s.value;const o=subsOf(c.value);
  s.innerHTML=`<option value="">${c.value?'(choose)':'(choose a category first)'}</option>`+o.map(x=>`<option ${x==cur?'selected':''}>${esc(x)}</option>`).join('')};c.addEventListener('change',fill);fill()}
const staff=()=>people().filter(p=>p.role!='Employee'&&p.role!='Manager'&&p.role!='Change manager');
const personOpts=()=>people().map(p=>[p.id,p.name+' ('+p.role+')']);
const ciOpts=()=>kind('ci').sort((a,b)=>a.name.localeCompare(b.name)).map(c=>[c.id,c.name]);
const dis=()=>isLive()?'':'disabled';

function incidents(){const form=isPartner()?'':`<details class="card" style="margin-bottom:12px"><summary><b>New incident</b></summary><div class="form" style="margin-top:8px">
  <label>Summary<input class="s" id="n_desc"></label><label>Category${sel('n_cat',CAT_MAIN,'','(choose)')}</label><label>Subcategory${sel('n_sub',[],'','(choose a category first)')}</label><label>Impact${sel('n_imp',codes('impact'),'Medium')}</label>
  <label>Urgency${sel('n_urg',codes('urgency'),'Medium')}</label><label>Channel${sel('n_chan',codes('channel'),'Phone')}</label><label>Affected item${sel('n_ci',ciOpts(),'','(none)')}</label>
  <label>Caller${sel('n_caller',personOpts(),ME)}</label><button class="btn" id="ncreate" ${dis()}>Create incident</button></div></details>`;
 return listView('incident','Incidents','Priority and SLA are computed from impact and urgency (computed.csv, targets in app.csv). Saved views are rows in views.csv.',
 [['name','Number'],['short_description','Summary','',e=>`<b>${esc(e.short_description)}</b>${flag(e,'Amended')}`],['priority','Priority','',e=>prioPill(e.priority)],['status','Status','',e=>pill(e.status)],
  ['sla','SLA','',e=>slaPill(e.sla)],['assigned_to','Assigned to','',(e,t)=>esc(short(e.assigned_to))],['ci','Item','',(e,t)=>esc(name(e.ci))],['opened_at','Opened','',e=>esc(when(e.opened_at))]],form)}
function requests(){const form=isPartner()?'':`<details class="card" style="margin-bottom:12px"><summary><b>New request</b></summary><div class="form" style="margin-top:8px">
  <label>Item${sel('r_item',codes('item'),'New laptop')}</label><label>Application (Application Access only)${sel('r_app',codes('application'),'','(not an application)')}</label><label>For${sel('r_for',personOpts(),ME)}</label><label>Cost (USD)<input class="s" id="r_cost" placeholder="blank = no cost"></label>
  <button class="btn" id="rcreate" ${dis()}>Create request</button></div></details>`;
 return listView('request','Service requests','Approvals follow rules.csv: nobody approves their own request, and a request over the manager limit needs a manager.',
 [['name','Number'],['item','Item','',e=>`<b>${esc(e.item)}</b>`],['requested_for','For','',e=>esc(short(e.requested_for))],['cost','Cost','n',e=>money(e.cost)],['status','Status','',e=>pill(e.status)],
  ['needs_manager','','',e=>e.needs_manager?pill('Manager needed','p-amb'):''],['waiting_h','Waiting (h)','n',e=>e.waiting_h===''?'':Math.round(e.waiting_h)]],form)}
function changes(){const form=`<details class="card" style="margin-bottom:12px"><summary><b>New change</b></summary><div class="form" style="margin-top:8px">
  <label>Summary<input class="s" id="c_desc"></label><label>Type${sel('c_type',codes('change_type'),'Normal')}</label><label>Risk${sel('c_risk',codes('risk'),'Medium')}</label><label>Item${sel('c_ci',ciOpts(),'')}</label>
  <label>Window start<input class="s" id="c_start" placeholder="YYYY-MM-DDTHH:MM"></label><label>Window end<input class="s" id="c_end" placeholder="YYYY-MM-DDTHH:MM"></label>
  <label>Plan<input class="s" id="c_plan"></label><label>Backout plan<input class="s" id="c_back"></label><button class="btn" id="ccreate" ${dis()}>Create change</button></div></details>`;
 return listView('change','Change management','Approval is signed off by a change manager. If a plan, window or risk changes afterwards, the change is flagged and the signed values stay visible.',
 [['name','Number'],['short_description','Summary','',e=>`<b>${esc(e.short_description)}</b>${flag(e,'Amended after approval')}`],['change_type','Type'],['risk','Risk','',e=>pill(e.risk,e.risk=='High'?'p-bad':e.risk=='Medium'?'p-amb':'')],
  ['window_start','Window','',e=>esc(when(e.window_start))+' to '+esc((e.window_end||'').slice(11))],['status','Status','',e=>pill(e.status)],['ci','Item','',(e,t)=>esc(name(e.ci))]],form)}
function cmdbForms(){if(!canEditCmdb())return'';return `<details class="card" style="margin-bottom:12px"><summary><b>New item</b></summary><div class="form" style="margin-top:8px">
  <label>Name<input class="s" id="ci_name"></label><label>Class${sel('ci_class',codes('ci_class'),'Server')}</label><label>State${sel('ci_st',codes('ci_status'),'Operational')}</label>
  <label>Environment${sel('ci_env',codes('environment'),'Production')}</label><label>Support group${sel('ci_sg',codes('support_group'),'Infrastructure')}</label>
  <label>Location<input class="s" id="ci_loc"></label><label>Criticality${sel('ci_crit',codes('criticality'),'Medium')}</label><button class="btn" id="cicreate" ${dis()}>Create item</button></div></details>
 <details class="card" style="margin-bottom:12px" id="impbox" ${IMPORT_RESULT?'open':''}><summary><b>Load from the asset spreadsheet</b> <span class="sub">paste the CSV export (asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality)</span></summary>
  <div style="margin-top:8px"><textarea class="s" id="imp_csv" rows="6" style="width:100%;font-family:monospace;font-size:12px"></textarea>
  <div class="formrow"><label class="sub">Source name <input class="s" id="imp_src" value="Asset spreadsheet (procurement)" style="width:260px"></label><button class="btn" id="impgo" ${dis()}>Check and load</button></div>
  <div id="impres">${IMPORT_RESULT||''}</div></div></details>`}
function cmdb(){return listView('ci','Configuration items','Facts about items come from feeds and people. When two sources disagree the conflict is held, not overwritten.',
 [['name','Item','',e=>`<b>${esc(e.name)}</b>`],['asset_tag','Asset tag'],['criticality','Criticality'],['location','Location'],['ci_class','Class'],['ci_status','State','',e=>pill(e.ci_status,e.ci_status=='Degraded'?'p-amb':e.ci_status=='Maintenance'?'p-blue':'p-ok')],['environment','Environment'],['os','OS'],['support_group','Support group'],
  ['open_incidents','Open incidents','n'],['health','Health','',e=>healthPill(e.health)]],cmdbForms())}
const canEditCmdb=()=>!isPartner();
/* ---------- SERVICEDESK T2: CMDB load from the procurement spreadsheet ----------
   Each row is checked before anything is stored: problem rows are rejected with a plain reason, not guessed. Case-only
   differences are folded to the standard value. Only fields that differ from what is stored are sent, so a value someone
   entered keeps its provenance, and a feed value that disagrees with another source's value is held as a conflict by the gate. */
let IMPORT_RESULT='';
function parseCsv(text){const out=[];let row=[],f='',q=false;for(let i=0;i<text.length;i++){const c=text[i];
  if(q){if(c=='"'){if(text[i+1]=='"'){f+='"';i++}else q=false}else f+=c;continue}
  if(c=='"')q=true;else if(c==','){row.push(f);f=''}else if(c=='\n'||c=='\r'){if(c=='\r'&&text[i+1]=='\n')i++;row.push(f);f='';if(row.some(x=>x.trim()!==''))out.push(row);row=[]}else f+=c}
 row.push(f);if(row.some(x=>x.trim()!==''))out.push(row);return out}
const IMPORT_STATUS={'in use':'Operational','in stock':'In stock','retired':'Retired','operational':'Operational','degraded':'Degraded','maintenance':'Maintenance'};
const fold=(v,list)=>list.find(x=>x.toLowerCase()==String(v).trim().toLowerCase());
function planImport(text,source){const cur=core.stateAt(null,ME);const grid=parseCsv(text.trim());const res={rows:[],rejected:[],skipped:[],created:[],changed:[],unchanged:[],pending:[]};
 if(!grid.length){res.rejected.push({line:0,tag:'',reason:'the file is empty'});return res}
 const head=grid[0].map(h=>h.trim().toLowerCase());const need=['asset_tag','name','ci_class','status','owner_email','location','serial_number','criticality'];
 const miss=need.filter(h=>!head.includes(h));if(miss.length){res.rejected.push({line:1,tag:'',reason:'missing column(s): '+miss.join(', ')});return res}
 const cis=Object.values(cur.ents).filter(e=>e.kind=='ci');const locs=[...new Set(cis.map(c=>c.location).filter(Boolean))];
 const seenTag={},seenName={};
 grid.slice(1).forEach((cells,i)=>{const line=i+2;const r=Object.fromEntries(head.map((h,j)=>[h,(cells[j]??'').trim()]));const rej=why=>res.rejected.push({line,tag:r.asset_tag,name:r.name,reason:why});
  if(!r.asset_tag)return rej('asset tag is blank');
  if(!r.name)return rej('name is blank');
  const cls=fold(r.ci_class,codes('ci_class'));if(!cls)return rej(`class '${r.ci_class}' is not a CMDB class (${codes('ci_class').join(', ')})`);
  const stt=IMPORT_STATUS[r.status.toLowerCase()];if(!stt)return rej(`status '${r.status}' is not a known status (In Use, In Stock, Retired)`);
  if(!r.criticality)return rej('criticality is blank; it decides whether changes need CAB, so it is not guessed');
  const crit=fold(r.criticality,codes('criticality'));if(!crit)return rej(`criticality '${r.criticality}' is not High, Medium or Low`);
  const loc=r.location?(fold(r.location,locs)||r.location):'';if(loc&&!locs.includes(loc))locs.push(loc);
  const vals={kind:'ci',name:r.name,ci_class:cls,ci_status:stt,asset_tag:r.asset_tag,serial_number:r.serial_number,owner_email:r.owner_email,location:loc,criticality:crit};
  const key=JSON.stringify(vals);
  if(seenTag[r.asset_tag]){if(seenTag[r.asset_tag].key==key)return res.skipped.push({line,tag:r.asset_tag,name:r.name,reason:'duplicate of line '+seenTag[r.asset_tag].line+'; loaded once'});
   return rej('asset tag also on line '+seenTag[r.asset_tag].line+' with different values')}
  if(seenName[r.name.toLowerCase()])return rej('name also used by asset '+seenName[r.name.toLowerCase()]);
  const byTag=cis.find(c=>c.asset_tag==r.asset_tag),byName=cis.find(c=>(c.name||'').toLowerCase()==r.name.toLowerCase());
  if(byTag&&byName&&byTag!==byName)return rej(`asset tag belongs to ${byTag.name} but the name is ${byName.name}`);
  const ex=byTag||byName;if(ex&&ex.asset_tag&&ex.asset_tag!=r.asset_tag)return rej(`${ex.name} already has asset tag ${ex.asset_tag}`);
  seenTag[r.asset_tag]={line,key};seenName[r.name.toLowerCase()]=r.asset_tag;
  const id=ex?ex.id:'ci:'+r.name.toLowerCase();const send=[];
  for(const[a,v]of Object.entries(vals)){if(ex&&(a=='kind'||a=='name'))continue;const now=ex?(ex[a]??''):'';if(ex&&now===v)continue;if(!ex&&v==='')continue;
   const open=DATA.holds.find(h=>h.code=='HOLD-CONFLICT'&&!h.resolved&&h.entity==id&&h.attr==a&&h.value==v);
   if(open){res.pending.push({line,name:r.name,attr:a,stored:now,value:v,note:'already waiting for a decision'});continue}
   const m=ex&&ex._meta[a];const kept=m&&DATA.holds.find(h=>h.code=='HOLD-CONFLICT'&&h.resolved&&h.resolved.choice=='keep'&&h.entity==id&&h.attr==a&&h.value==v&&h.resolved.at>=m.learned_at);
   if(kept){res.pending.push({line,name:r.name,attr:a,stored:now,value:v,note:'this value was turned down by '+name(kept.resolved.by)+' on '+when(kept.resolved.at)});continue}
   send.push({entity:id,attr:a,value:v})}
  (ex?(send.length?res.changed:res.unchanged):res.created).push({line,id,name:r.name});res.rows.push(...send)});
 return res}
function runImport(){const text=$('imp_csv').value,source=($('imp_src').value||'').trim()||'Asset spreadsheet';
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return}
 const plan=planImport(text,source);let r=null;
 if(plan.rows.length)r=core.commit(plan.rows,{source,origin:'observed',me:ME,label:'Asset spreadsheet load',holdAgainst:['supplied']});   // T13: the feed never overwrites a value a person entered
 const conflicts=r?r.held.filter(h=>h.code=='HOLD-CONFLICT'):[],otherHeld=r?r.held.filter(h=>h.code!='HOLD-CONFLICT'):[];
 const li=(xs,f)=>xs.length?'<ul>'+xs.map(f).join('')+'</ul>':'';
 IMPORT_RESULT=`<div class="verdict ${plan.rejected.length||conflicts.length?'bad':'ok'}" id="impsum">Loaded: ${plan.created.length} new item(s), ${plan.changed.length} updated, ${plan.unchanged.length} already up to date. Rejected: ${plan.rejected.length}. Conflicts for a person: ${conflicts.length+plan.pending.length}.</div>
  ${plan.rejected.length?`<h3>Rejected rows (not loaded)</h3><table id="imprej"><thead><tr><th>Line</th><th>Asset tag</th><th>Name</th><th>Reason</th></tr></thead><tbody>${plan.rejected.map(x=>`<tr><td>${x.line}</td><td>${esc(x.tag)}</td><td>${esc(x.name||'')}</td><td>${esc(x.reason)}</td></tr>`).join('')}</tbody></table>`:''}
  ${conflicts.length||plan.pending.length?`<h3>Conflicts: the spreadsheet disagrees with a stored value (stored value kept)</h3><table id="impconf"><thead><tr><th>Item</th><th>Field</th><th>Stored</th><th>Spreadsheet</th><th></th></tr></thead><tbody>
   ${conflicts.map(h=>{const e=core.stateAt(null,ME).ents[h.row.entity]||{};const m=(e._meta||{})[h.row.attr]||{};return `<tr><td>${esc(e.name||h.row.entity)}</td><td>${esc(h.row.attr)}</td><td>${esc(m.value??'')} <small class="sub">${esc(m.source||'')}</small></td><td>${esc(h.row.value)}</td><td><a href="#exceptions" data-go="exceptions">decide in Exceptions</a></td></tr>`}).join('')}
   ${plan.pending.map(x=>`<tr><td>${esc(x.name)}</td><td>${esc(x.attr)}</td><td>${esc(x.stored)}</td><td>${esc(x.value)}</td><td class="sub">${esc(x.note)}</td></tr>`).join('')}</tbody></table>`:''}
  ${otherHeld.length?`<h3>Held by the gate</h3>${li(otherHeld,h=>`<li>${esc(h.row.entity)} ${esc(h.row.attr)}: ${esc(h.why)}</li>`)}`:''}
  ${plan.skipped.length?`<h3>Skipped</h3>${li(plan.skipped,x=>`<li>Line ${x.line} ${esc(x.tag)} ${esc(x.name)}: ${esc(x.reason)}</li>`)}`:''}`;
 refresh();return plan}
function createCi(){const v=x=>($(x)?.value??'').trim();const nm=v('ci_name');if(!nm){toast('Give the item a name',true);return}
 const id='ci:'+nm.toLowerCase();if(kind('ci').some(c=>c.id==id||(c.name||'').toLowerCase()==nm.toLowerCase())){toast('An item called '+nm+' already exists',true);return}
 const rows=[['kind','ci'],['name',nm],['ci_class',v('ci_class')],['ci_status',v('ci_st')],['environment',v('ci_env')],['support_group',v('ci_sg')],['location',v('ci_loc')],['criticality',v('ci_crit')]].filter(([a,b])=>b!=='').map(([a,b])=>({entity:id,attr:a,value:b}));
 const r=act(rows,'Item '+nm+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}
function kb(){const rows=kind('kb').sort((a,b)=>a.name.localeCompare(b.name));
 return `<h1>Knowledge</h1><p class="sub">Articles are rows like everything else; drafts are not shown to callers.</p><div class="tbl"><table><thead><tr><th>Article</th><th>Title</th><th>Category</th><th>State</th></tr></thead><tbody>
 ${rows.map(a=>`<tr class="click" data-r="${esc(a.id)}"><td>${esc(a.id.split(':')[1])}</td><td><b>${esc(a.name)}</b><div class="sub">${esc(a.body)}</div></td><td>${esc(a.category)}</td><td>${pill(a.kb_status,a.kb_status=='Published'?'p-ok':'')}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- workspace ---------- */
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(FIELDLABEL(r.attr))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':/^person:/.test(r.value)?name(r.value):r.value)} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''} · ${esc(when(r.learned_at))}</span></div>`}).join('')}
function comments(id){const cs=(S.incoming[id+'|on']||[]).map(c=>S.ents[c]).filter(Boolean).sort((a,b)=>a._meta.body.learned_at.localeCompare(b._meta.body.learned_at));
 return `${cs.map(c=>`<div class="comment"><b>${esc(name(c.created_by))}</b> <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<p class="sub">No comments yet.</p>'}
 <div class="tools"><input class="s" id="cbody" placeholder="Add a comment" style="flex:1" ${dis()}><button class="btn sm" data-a="comment" ${dis()}>Post</button></div>`}
/* SERVICEDESK T13: on an item, every disagreement between a feed and a hand-entered value: both sides, and who decided */
function feedConflicts(id){const e=S.ents[id];if(!e||e.kind!='ci')return'';const hs=DATA.holds.filter(h=>h.entity==id&&h.code=='HOLD-CONFLICT'&&(!T||h.held_at<=T)).sort((a,b)=>b.held_at.localeCompare(a.held_at));if(!hs.length)return'';
 return `<div class="card" id="feedconf" style="margin-bottom:14px"><h2>Disagreements with feeds <span class="sub">the stored value is kept until a person decides</span></h2><table><thead><tr><th>Field</th><th>Stored</th><th>Other source said</th><th>Decision</th></tr></thead><tbody>
 ${hs.map(h=>{const m=e._meta[h.attr]||{};const open=!h.resolved||(T&&h.resolved.at>T);return `<tr><td>${esc(FIELDLABEL(h.attr))}</td><td>${esc(m.value??'')}<br><small class="sub">${esc(m.source||'')} · ${esc(m.origin||'')}</small></td><td>${esc(h.value)}<br><small class="sub">${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small></td>
  <td>${open?`<button class="btn sm ghost" data-keep="${h.id}" ${dis()}>Keep stored</button> <button class="btn sm" data-accept="${h.id}" ${dis()}>Use ${esc(h.value)}</button>`:`${esc(h.resolved.choice=='keep'?'kept stored value':h.resolved.choice=='accept'?'accepted '+h.value:h.resolved.choice)} by ${esc(name(h.resolved.by))}<br><small class="sub">${esc(when(h.resolved.at))}</small>`}</td></tr>`}).join('')}</tbody></table></div>`}
function holdsFor(id){const hs=DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits')&&!h.resolved);
 return hs.length?`<div class="card" style="border-color:var(--warn)"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr)} → '${esc(h.value)}': ${esc(h.reason)}<br><small>${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small></div>`).join('')}</div>`:''}
/* SERVICEDESK T1: the SLA clock of an incident: target, due time, and every on-hold period (paused or not) */
function holdPeriods(id){const rs=DATA.store.filter(r=>r.entity==id&&(r.attr=='status'||r.attr=='hold_type')&&(!T||r.learned_at<=T));const out=[];
 for(const r of rs.filter(r=>r.attr=='status'&&r.value=='On hold')){const ty=(rs.find(x=>x.attr=='hold_type'&&x.learned_at<=r.learned_at&&(!x.superseded_at||x.superseded_at>r.learned_at))||{}).value||'';
  const end=r.superseded_at&&(!T||r.superseded_at<=T)?r.superseded_at:'';out.push({start:r.learned_at,end,type:ty,paused:(APP.pause_reasons||'').split('|').includes(ty)})}
 return out.sort((a,b)=>a.start.localeCompare(b.start))}
/* SERVICEDESK T8: an incident as it stood at a chosen moment (recorded time, UTC), replayed from the append-only store */
let ASAT={};
function asAtCard(e){if(e.kind!='incident')return'';const t=ASAT[e.id]||'';let body='';
 if(t){const tz=t.length==16?t+'Z':t;const past=core.stateAt(tz,ME).ents[e.id];
  body=past?`<dl class="kv" id="asatvals"><dt>Priority</dt><dd>${prioPill(past.priority)}</dd><dt>Status</dt><dd>${esc(past.status)}</dd><dt>Assignment group</dt><dd>${esc(past.assignment_group||'unassigned')}</dd><dt>Assigned to</dt><dd>${esc(name(past.assigned_to)||'unassigned')}</dd><dt>SLA due</dt><dd>${esc(when(past.sla_due))}</dd></dl>`:'<p class="sub" id="asatvals">The incident was not yet recorded at that moment.</p>'}
 return `<div class="card" style="margin-top:14px"><h2>As it was at <span class="sub">recorded time, UTC</span></h2><div class="formrow"><input class="s" id="w_asat" placeholder="YYYY-MM-DDTHH:MM" value="${esc(t)}" style="width:170px">${'<button class="btn sm ghost" data-a="asat">Show</button>'}</div>${body}</div>`}
function slaCard(e){if(e.kind!='incident'||!e.opened_at)return'';const hp=holdPeriods(e.id);const f=x=>x===''||x==null?'':(Math.round(x*10)/10)+' h';
 return `<div class="card" style="margin-top:14px" id="slacard"><h2>SLA clock ${e.sla_paused?pill('paused','p-vio'):''} ${slaPill(e.sla)}</h2><dl class="kv">
  <dt>Target</dt><dd>${f(e.sla_hours)} (${esc(e.priority)})</dd><dt>Calendar</dt><dd id="slacal">${esc(e.sla_cal=='24x7'?'24x7 (P1 runs around the clock)':((DATA.calendars||{})[e.sla_cal]||{}).label||e.sla_cal)}<br><small>from the caller's location: ${esc(name(e.caller))}, ${esc((S.ents[e.caller]||{}).country||'not recorded (UK)')}</small></dd><dt>Resolution due</dt><dd id="sladue">${esc(when(e.sla_due))} UTC</dd>
  <dt>Elapsed (counted)</dt><dd>${f(e.elapsed_h)}</dd><dt>Time left</dt><dd id="slaleft">${f(e.remaining_h)}</dd><dt>Paused</dt><dd>${f(e.paused_h)}</dd></dl>
  ${hp.length?`<table class="slaholds"><thead><tr><th>On hold from</th><th>Until</th><th>Reason</th><th>Clock</th></tr></thead><tbody>${hp.map(h=>`<tr><td>${esc(when(h.start))}</td><td>${h.end?esc(when(h.end)):'ongoing'}</td><td>${esc(h.type||'(no reason recorded)')}</td><td>${h.paused?pill('paused','p-vio'):'running'}</td></tr>`).join('')}</tbody></table>`:'<p class="sub">Never on hold.</p>'}</div>`}
/* SERVICEDESK T3: who moved the record through each step and when, read from the store's status history (append-only) */
const STEPNAME={'Pending CAB>CAB approved':'Team lead approved','Pending CAB>CAB review':'Team lead approved; sent to CAB','CAB review>CAB approved':'CAB approved','CAB review>Rejected':'CAB rejected',
 'CAB review>Draft':'CAB sent back with a question','Pending CAB>Rejected':'Team lead rejected','Pending CAB>Draft':'Team lead sent back','Draft>Pending CAB':'Submitted for approval','Draft>CAB review':'Resubmitted to CAB',
 'Draft>Implementing':'Emergency implementation started (no CAB)','Completed>Closed':'Change closed','Pending approval>Fulfilling':'Approved','Awaiting manager approval>Fulfilling':'Line manager approved','Awaiting manager approval>Declined':'Line manager rejected','Pending approval>Declined':'Declined'};
const NOTEATTR=['cab_question','decision_note','review_comment'];
function trail(id){const rs=DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T));const sts=rs.filter(r=>r.attr=='status').sort((a,b)=>a.learned_at.localeCompare(b.learned_at)||a.id-b.id);
 return sts.map((r,i)=>{const prev=i?sts[i-1].value:'(new)';const note=rs.filter(x=>NOTEATTR.includes(x.attr)&&x.learned_at==r.learned_at&&x.value).map(x=>x.value).join('; ');
  return{from:prev,to:r.value,step:STEPNAME[prev+'>'+r.value]||(prev=='(new)'?'Created as '+r.value:prev+' → '+r.value),by:r.source,at:r.learned_at,note}})}
function trailCard(e){if(e.kind!='change'&&e.kind!='request')return'';const t=trail(e.id);if(!t.length)return'';
 return `<div class="card" style="margin-top:14px" id="trail"><h2>Approval trail <span class="sub">every step, who did it, when (from the store's history)</span></h2><table><thead><tr><th>Step</th><th>By</th><th>When</th><th>Note</th></tr></thead><tbody>
  ${t.map(x=>`<tr><td>${esc(x.step)}</td><td>${esc(x.by)}</td><td>${esc(when(x.at))}</td><td>${esc(x.note)}</td></tr>`).join('')}</tbody></table></div>`}
/* a value changed after sign-off stays visible beside what was signed */
const SIGNED={incident:{by:'closed_by',label:'closed',attrs:['resolution_code','resolution_method','root_cause','resolution_notes','cause']},change:{by:'approved_by',label:'approved',attrs:['risk','window_start','window_end','implementation_plan','backout_plan']}};
function signedPanel(e){const sg=SIGNED[e.kind];if(!sg||!e.amended)return'';const m=e._meta[sg.by];if(!m)return'';const t0=m.learned_at;
 const rows=sg.attrs.map(a=>{const prev=DATA.store.filter(r=>r.entity==e.id&&r.attr==a&&r.learned_at<=t0&&(!r.superseded_at||r.superseded_at>t0)).sort((x,y)=>y.id-x.id)[0];
  const cur=e._meta[a];if(!prev||!cur||(prev.value??'')===(cur.value??''))return'';
  return `<tr><td>${esc(FIELDLABEL(a))}</td><td class="was">${esc(prev.value??'')}</td><td class="now">${esc(cur.value??'')}</td><td>${esc(cur.source)}<br><small>${esc(when(cur.learned_at))}</small></td></tr>`}).join('');
 return `<div class="signed" id="signed"><b>Changed after it was ${sg.label}</b> by ${esc(name(e[sg.by]))} at ${esc(when(t0))}. The signed value is kept beside the current one.<table><thead><tr><th>Field</th><th>As signed</th><th>Now</th><th>Changed by</th></tr></thead><tbody>${rows}</tbody></table></div>`}
function fieldList(e,attrs){return `<dl class="kv">${attrs.map(a=>{const m=e._meta[a];if(!m&&e[a]===undefined)return'';if(!m&&CLABEL[a]&&e[a]==='')return'';const v=e[a]??'';const shown=/^person:/.test(v)?name(v):v;
 return `<dt>${esc(FIELDLABEL(a))}</dt><dd title="${esc(m?m.source+' · '+m.origin+' · '+when(m.learned_at):'')}">${shown===''?'<span class="sub">'+esc(core.DIC[a]?.blank_meaning||'blank')+'</span>':esc(shown)}${m?`<br><small>${esc(m.source)} · ${esc(when(m.learned_at))}</small>`:''}</dd>`}).join('')}</dl>`}
const STEPS={incident:['New','In progress','Resolved','Closed'],request:['Requested','Pending approval','Fulfilling','Fulfilled'],change:['Draft','Pending CAB','CAB approved','Implementing','Completed']};
const steps=e=>{let st=STEPS[e.kind];if(!st)return'';if(e.kind=='change'&&e.needs_cab)st=['Draft','Pending CAB','CAB review','CAB approved','Implementing','Completed'];const i=st.indexOf(e.status==='On hold'?'In progress':e.status);return `<div class="steps">${st.map((s,j)=>`<div class="${j<i?'done':j==i?'cur done':''}">${s}</div>`).join('')}</div>`};
const row=(...c)=>`<div class="formrow">${c.join('')}</div>`;
const btn=(a,l,cls='',x='')=>`<button class="btn sm ${cls}" data-a="${a}" ${x} ${dis()}>${l}</button>`;
function actions(e){const s=e.status,o=[];
 if(e.kind=='incident'){
  if(s=='New'||s=='In progress'||s=='On hold')o.push(row(sel('w_to',personOpts(),e.assigned_to||'','(choose)'),sel('w_grp',codes('assignment_group'),e.assignment_group||'Service Desk'),btn('assign',s=='New'?'Assign and start':'Reassign')));
  if(s=='In progress')o.push(row(sel('w_htype',codes('hold_type'),'','(on-hold reason)'),`<input class="s" id="w_why" placeholder="Note: what are we waiting for">`,btn('hold','Put on hold','ghost')),'<div class="sub">Only "Awaiting Caller" pauses the SLA clock; other reasons keep it running.</div>');
  if(s=='On hold')o.push(row(btn('resume','Resume')));
  if(s=='New'||s=='In progress')o.push(row(sel('w_method',codes('resolution_method'),'','(resolution method, required)'),sel('w_rc',codes('root_cause'),'','(root cause, optional)'),`<input class="s" id="w_prb" placeholder="Problem ref, if linked" value="${esc(e.problem)}" style="width:140px">`),row(`<input class="s" id="w_notes" placeholder="Resolution notes" style="flex:1">`,`<input class="s" id="w_cause" placeholder="Root-cause note (needed for P1)">`,btn('resolve','Resolve')));
  if(s=='Resolved')o.push(row(btn('closeinc','Close'),`<input class="s" id="w_reopen" placeholder="Reason to reopen">`,btn('reopen','Reopen','ghost')));
  if(e.close_review&&(S.ents[ME]||{}).role=='Service desk lead')o.push(`<div class="verdict bad" id="ccrev">Close Code '${esc(e.resolution_code)}' could mean how it was fixed or the root cause. Assign it:</div>`,row(sel('w_rvm',codes('resolution_method'),'','(resolution method)'),sel('w_rvc',codes('root_cause'),'','(root cause)'),btn('ccassign','Assign')));
  if(s=='Closed'||s=='Resolved')o.push(row(`<input class="s" id="w_amend" value="${esc(e.resolution_notes)}" style="flex:1" aria-label="Resolution notes">`,btn('amendnotes','Amend resolution notes','ghost')));
  if(isOpen(e))o.push(row(sel('w_caller',personOpts(),e.caller||''),btn('setcaller','Change caller','ghost')));
  o.push(row(`<input class="s" id="w_ci" list="cilist" placeholder="Search items by name or asset tag" value="${esc(e.ci?name(e.ci):'')}" style="width:260px"><datalist id="cilist">${kind('ci').sort((a,b)=>a.name.localeCompare(b.name)).map(c=>`<option value="${esc(c.name)}">${esc([c.asset_tag,c.ci_class,c.location].filter(Boolean).join(' · '))}</option>`).join('')}</datalist>`,btn('linkci','Link affected item','ghost')));
  o.push(row(sel('w_imp',codes('impact'),e.impact),sel('w_urg',codes('urgency'),e.urgency),sel('w_cat',CAT_MAIN,e.cat_main||'','(category)'),`<select id="w_sub" class="s" data-cur="${esc(e.cat_sub||'')}"></select>`,btn('savefacts','Save impact, urgency, category','ghost')))}
 if(e.kind=='request'){
  if(!['Fulfilled','Declined'].includes(s))o.push(row(sel('w_rgrp',codes('assignment_group'),e.assignment_group||'Service Desk'),btn('rassign','Set fulfilment group','ghost')));
  if(e.catalogue&&s=='Awaiting manager approval')o.push(`<div class="verdict bad" id="mgrwait">Waiting for ${esc(name(e.approver)||'(no line manager recorded)')}, line manager of ${esc(name(e.requested_for))}. The fulfilment group cannot start until it is approved.${e.reminder?'<br><b>'+esc(e.reminder)+'</b>':''}</div>`);
  if(e.exempted)o.push(`<div class="verdict bad" id="exempt"><b>Handled as an exception.</b> ${esc(e.exempted)}.</div>`);
  if(e.catalogue&&s=='Declined'&&e.decision_note)o.push(`<div class="verdict bad" id="rejwhy"><b>Rejected by ${esc(name(e.approved_by))}:</b> ${esc(e.decision_note)}</div>`);
  if(s=='Awaiting manager approval'&&!isPartner())o.push(row(`<input class="s" id="w_dnote" placeholder="Reason (required to reject)" style="flex:1">`,btn('mapprove','Approve as line manager'),btn('mreject','Reject','danger')));
  if(s=='Requested')o.push(row(btn('rsubmit',e.catalogue?'Send to line manager':'Send for approval')));
  if(s=='Pending approval'&&!isPartner())o.push(row(btn('rapprove','Approve'),btn('rdecline','Decline','danger')));
  if(s=='Fulfilling')o.push(row(btn('rfulfil','Mark fulfilled')))}
 if(e.kind=='change'){
  if(e.needs_cab)o.push(`<div class="verdict bad">Normal change to a High-criticality item (${esc(name(e.ci))}): after team lead approval it goes to CAB, and it cannot be scheduled until a CAB member approves.</div>`);
  if(e.change_type=='Emergency'&&s=='Draft')o.push(`<div class="verdict bad">Emergency path: once the on-call emergency approver has authorised it (phone is fine), it can be implemented without CAB. CAB reviews it within 2 business days.</div>`,
   row(sel('w_eappr',people().filter(p=>p.emergency_approver_rota=='Yes').map(p=>[p.id,p.name]),e.emergency_approver||'','(on-call approver)'),`<input class="s" id="w_eauth" placeholder="How authorised, e.g. by phone 02:10" value="${esc(e.emergency_auth)}" style="flex:1">`,btn('eauth','Record authorisation','ghost')),
   row(btn('eimpl','Implement now (emergency) as '+short(ME))));
  if(e.emergency_path)o.push(`<div class="verdict ${e.review_state=='overdue'?'bad':'ok'}" id="emerg"><b>Emergency path</b>: authorised by ${esc(name(e.emergency_approver))} (${esc(e.emergency_auth)}).${e.review_due?` Post-implementation review ${e.review_state=='reviewed'?'recorded: '+esc(e.review_outcome)+' by '+esc(name(e.reviewed_by))+' at '+esc(when(e.reviewed_at)):(e.review_state=='overdue'?'<b>OVERDUE</b>, was due ':'due by ')+esc(when(e.review_due))}.`:''}</div>`);
  if(e.emergency_path&&e.implemented_at&&!e.review_outcome&&(S.ents[ME]||{}).cab_member=='Yes')o.push(row(sel('w_rev',codes('review_outcome'),'','(review outcome)'),`<input class="s" id="w_revc" placeholder="CAB comment" style="flex:1">`,btn('ereview','Record CAB review')));
  if(s=='Completed')o.push(row(btn('cclose','Close change')));
  if(s=='Draft'&&e.cab_question)o.push(`<div class="verdict bad" id="cabq"><b>Question from CAB:</b> ${esc(e.cab_question)}</div>`);
  if(s=='Draft')o.push(row(btn('csubmit',e.needs_cab&&e.approved_by?'Resubmit to CAB':'Submit for approval')));
  if(s=='CAB review')o.push(row(btn('cabapprove','CAB approve as '+short(ME)),btn('cabreject','CAB reject','danger')),row(`<input class="s" id="w_cabq" placeholder="Question for the requester" style="flex:1">`,btn('cabback','Send back with question','ghost')));
  if(s=='Pending CAB')o.push(row(btn('capprove',(e.needs_cab?'Team lead approve (then CAB) as ':'Approve as ')+short(ME)),btn('csecond','Add second approval (manager)','ghost'),btn('creject','Reject','danger'),btn('cback','Send back','ghost')));
  if(s=='Rejected')o.push(row(btn('cback','Back to draft','ghost')));
  if(s=='CAB approved')o.push(row(btn('cstart','Start implementing as '+short(ME)),btn('cresubmit','Send back for re-approval','ghost')));
  if(s=='Implementing')o.push(row(sel('w_out',codes('outcome'),'','(outcome)'),btn('ccomplete','Complete')));
  if(s!='Completed')o.push(`<div class="form" style="margin-top:8px"><label>Window start<input class="s" id="w_ws" value="${esc(e.window_start)}"></label><label>Window end<input class="s" id="w_we" value="${esc(e.window_end)}"></label><label>Risk${sel('w_risk',codes('risk'),e.risk)}</label>
   <label>Plan<input class="s" id="w_plan" value="${esc(e.implementation_plan)}"></label><label>Backout<input class="s" id="w_back" value="${esc(e.backout_plan)}"></label>${btn('csave','Save plan and window','ghost')}</div>`)}
 if(e.kind=='ci'&&canEditCmdb())o.push(`<div class="form"><label>State${sel('w_state',codes('ci_status'),e.ci_status)}</label><label>OS<input class="s" id="w_os" value="${esc(e.os)}"></label><label>Address<input class="s" id="w_ip" value="${esc(e.ip_address)}"></label>
   <label>Support group${sel('w_sg',codes('support_group'),e.support_group)}</label><label>Location<input class="s" id="w_loc" value="${esc(e.location)}"></label>${btn('cisave','Save item facts')}</div>`);
 return o.join('')}
const FIELDS={incident:['short_description','cat_main','cat_sub','cat_original','impact','urgency','priority','sla','channel','caller','assigned_to','assignment_group','opened_at','sla_due','hold_type','hold_reason','method_shown','cause_shown','close_code_original','close_review','problem','resolution_notes','cause','resolved_by','resolved_at','closed_by','reopen_reason'],
 request:['short_description','item','catalogue','application','requested_for','exempted','approver','reminder','decision_note','assignment_group','cost','caller','opened_at','approved_by','fulfilled_by'],
 change:['short_description','change_type','risk','ci_criticality','needs_cab','requested_by','window_start','window_end','implementation_plan','backout_plan','approved_by','cab_secondary','cab_approved_by','cab_question','emergency_path','emergency_approver','emergency_auth','implementer','implemented_at','review_due','review_state','review_outcome','review_comment','reviewed_by','reviewed_at','outcome'],
 ci:['ci_class','ci_status','criticality','asset_tag','serial_number','owner_email','environment','os','ip_address','support_group','location','health','open_incidents'],kb:['category','body','kb_status'],person:['role','department','country','email','manager','designated_approver','cab_member','emergency_approver_rota']};
function ws(id){const e=S.ents[id];if(!e)return isPartner()?`<div class="wshead"><button class="x" data-a="close">×</button><h1 id="refused">Access refused</h1><p class="sub">This record is not assigned to ${PARTNER_GROUP}.</p></div>`:`<div class="wshead"><button class="x" data-a="close">×</button><h1>Not in the store at this time</h1></div>`;
 const rel=e.kind=='ci'?[...(S.incoming[id+'|affects']||[])].map(i=>S.ents[i]).filter(Boolean):[];
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1>${esc(e.name)} ${e.priority?prioPill(e.priority):''} ${pill(e.status||e.ci_status||e.kb_status)} ${slaPill(e.sla)}${flag(e,e.kind=='change'?'Amended after approval':'Amended after close')}</h1>
  <div class="sub">${esc(e.short_description||e.body||'')} · ${esc(e.kind)}${e.ci?' · item '+esc(name(e.ci)):''}</div>${steps(e)}</div>
  <div class="wsbody"><div>
   <div id="verdict"></div>${signedPanel(e)}
   <div class="card"><h2>Details</h2>${fieldList(e,FIELDS[e.kind]||[])}</div>${slaCard(e)}${asAtCard(e)}${trailCard(e)}
   <div class="card" style="margin-top:14px"><h2>Actions</h2>${isLive()?'':'<p class="sub">Read-only: you are looking at the past.</p>'}${actions(e)}</div>
   ${rel.length?`<div class="card" style="margin-top:14px"><h2>Linked tickets</h2>${rel.map(r=>`<div><a href="#" data-r="${esc(r.id)}">${esc(r.name)}</a> ${pill(r.status)} ${esc(r.short_description)}</div>`).join('')}</div>`:''}
  </div><div>${feedConflicts(id)}${holdsFor(id)}<div class="card"><h2>Conversation</h2>${comments(id)}</div>
   <div class="card" style="margin-top:14px"><h2>History <span class="sub">every value, who gave it, when</span></h2><div class="hist">${hist(id)}</div></div></div></div>`}
function openWs(id){OPEN=id;drawWs()}
function drawWs(){if(!OPEN){$('ws').className='ws';return}$('wsin').innerHTML=ws(OPEN);$('ws').className='ws open';
 if($('w_sub')){const s=$('w_sub');s.innerHTML=`<option>${esc(s.dataset.cur)}</option>`;s.value=s.dataset.cur;bindSub('w_cat','w_sub')}}
const stamp=()=>core.nextTime().slice(0,16);
function nextNum(prefix,start){const ns=[...DATA.store.map(r=>r.entity),...DATA.holds.map(h=>h.entity)].filter(x=>x.startsWith(prefix)).map(x=>parseInt(x.slice(prefix.length))||0);return Math.max(start,...ns)+1}
const edgeRows=(from,k,to,why)=>[['from',from],['kind',k],['to',to],['rule',why]].map(([a,v])=>({entity:'edge:'+from.split(':')[1]+'-'+k,attr:a,value:v}));
function wsAction(a){const id=OPEN,e=S.ents[id];const v=x=>($(x)?.value??'').trim();let r;const st=(s)=>({entity:id,attr:'status',value:s});const kv=(a,b)=>({entity:id,attr:a,value:b});
 if(a=='close'){OPEN=null;drawWs();return}
 if(a=='asat'){const t=v('w_asat');if(!/^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(t)){toast('Use the form YYYY-MM-DDTHH:MM',true);return}ASAT[id]=t;drawWs();return}
 if(a=='assign')r=act([kv('assigned_to',v('w_to')),kv('assignment_group',v('w_grp')),...(e.status=='New'?[st('In progress')]:[])],'Assigned');
 if(a=='hold'){if(!v('w_htype')&&v('w_why')){toast('Choose an on-hold reason as well',true);return}r=act([...(v('w_htype')?[kv('hold_type',v('w_htype'))]:[]),kv('hold_reason',v('w_why')||v('w_htype')),st('On hold')],'Put on hold')}
 if(a=='resume')r=act([kv('hold_type',''),st('In progress')],'Resumed');
 if(a=='resolve')r=act([kv('resolution_method',v('w_method')),...(v('w_rc')?[kv('root_cause',v('w_rc'))]:[]),...(v('w_prb')?[kv('problem',v('w_prb'))]:[]),kv('resolution_notes',v('w_notes')),kv('cause',v('w_cause')),kv('resolved_by',ME),kv('resolved_at',stamp()),st('Resolved')],'Resolved');
 if(a=='closeinc')r=act([kv('closed_by',ME),st('Closed')],'Closed');
 if(a=='reopen')r=act([kv('reopen_reason',v('w_reopen')),st('In progress')],'Reopened');
 if(a=='amendnotes')r=act([kv('resolution_notes',v('w_amend'))],'Resolution notes amended');
 if(a=='savefacts'){if(!v('w_cat')||!v('w_sub')||!subsOf(v('w_cat')).includes(v('w_sub'))){toast('Choose a category and a subcategory that belongs to it',true);return}
  const rows=changed(id,{impact:v('w_imp'),urgency:v('w_urg'),category:v('w_cat'),subcategory:v('w_sub')});if(!rows.length){toast('Nothing changed');return}r=act(rows,'Facts saved')}
 if(a=='ccassign'){if((S.ents[ME]||{}).role!='Service desk lead'){toast('Only a team lead assigns these',true);return}const rows=[...(v('w_rvm')?[kv('resolution_method',v('w_rvm'))]:[]),...(v('w_rvc')?[kv('root_cause',v('w_rvc'))]:[])];if(!rows.length){toast('Choose a resolution method or a root cause',true);return}r=act(rows,'Close Code reviewed')}
 if(a=='eauth')r=act([kv('emergency_approver',v('w_eappr')),kv('emergency_auth',v('w_eauth'))],'Emergency authorisation recorded');
 if(a=='eimpl')r=act([kv('implementer',ME),kv('implemented_at',stamp()),st('Implementing')],'Emergency implementation started');
 if(a=='ereview'){if(!v('w_rev')||!v('w_revc')){toast('Choose an outcome and write a comment',true);return}r=act([kv('review_outcome',v('w_rev')),kv('review_comment',v('w_revc')),kv('reviewed_by',ME),kv('reviewed_at',stamp())],'CAB review recorded')}
 if(a=='cclose')r=act([st('Closed')],'Change closed');
 if(a=='setcaller'){const rows=changed(id,{caller:v('w_caller')});if(!rows.length){toast('Nothing changed');return}r=act(rows,'Caller changed')}
 if(a=='linkci'){const q=v('w_ci').toLowerCase();const c=kind('ci').find(c=>(c.name||'').toLowerCase()==q||(c.asset_tag||'').toLowerCase()==q);if(!c){toast('No item called '+v('w_ci'),true);return}
  r=act(edgeRows(id,'affects',c.id,'linked on the page'),'Linked to '+c.name)}
 if(a=='rassign')r=act([kv('assignment_group',v('w_rgrp'))],'Fulfilment group set');
 if(a=='rsubmit')r=act([st(e.catalogue?'Awaiting manager approval':'Pending approval')],'Sent for approval');
 if(a=='mapprove')r=act([kv('approved_by',ME),...(v('w_dnote')?[kv('decision_note',v('w_dnote'))]:[]),st('Fulfilling')],'Approved by line manager');
 if(a=='mreject')r=act([kv('approved_by',ME),kv('decision_note',v('w_dnote')),st('Declined')],'Rejected by line manager');
 if(a=='rapprove')r=act([kv('approved_by',ME),st('Fulfilling')],'Approved');
 if(a=='rdecline')r=act([kv('approved_by',ME),st('Declined')],'Declined');
 if(a=='rfulfil')r=act([kv('fulfilled_by',ME),st('Fulfilled')],'Fulfilled');
 if(a=='csubmit')r=act(e.needs_cab&&e.approved_by?[kv('cab_question',''),st('CAB review')]:[st('Pending CAB')],e.needs_cab&&e.approved_by?'Resubmitted to CAB':'Submitted for approval');
 if(a=='capprove')r=act([kv('approved_by',ME),st(e.needs_cab?'CAB review':'CAB approved')],e.needs_cab?'Team lead approved; now at CAB':'Approved');
 if(a=='cabapprove')r=act([kv('cab_approved_by',ME),st('CAB approved')],'Approved at CAB');
 if(a=='cabreject')r=act([st('Rejected')],'Rejected at CAB');
 if(a=='cabback')r=act([kv('cab_question',v('w_cabq')),st('Draft')],'Sent back by CAB');
 if(a=='csecond')r=act([kv('cab_secondary',ME)],'Second approval recorded');
 if(a=='creject')r=act([st('Rejected')],'Rejected');
 if(a=='cback')r=act([st('Draft')],'Back to draft');
 if(a=='cresubmit')r=act([st('Pending CAB')],'Sent back for re-approval');
 if(a=='cstart')r=act([kv('implementer',ME),kv('implemented_at',stamp()),st('Implementing')],'Implementation started');
 if(a=='ccomplete')r=act([kv('outcome',v('w_out')),st('Completed')],'Completed');
 if(a=='csave'){const rows=changed(id,{window_start:v('w_ws'),window_end:v('w_we'),risk:v('w_risk'),implementation_plan:v('w_plan'),backout_plan:v('w_back')});if(!rows.length){toast('Nothing changed');return}r=act(rows,'Plan and window saved')}
 if(a=='cisave'){const rows=changed(id,{ci_status:v('w_state'),os:v('w_os'),ip_address:v('w_ip'),support_group:v('w_sg'),location:v('w_loc')});if(!rows.length){toast('Nothing changed');return}r=act(rows,'Item facts saved')}
 if(a=='comment'){const b=v('cbody');if(!b){toast('Write a comment first',true);return}const cid='comment:p'+Date.now().toString(36);
  r=act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'created_by',value:ME},...edgeRows(cid,'on',id,'comment')],'Comment posted')}
 drawWs();
 if(r&&$('verdict')){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];$('verdict').innerHTML=r.refused.length?`<div class="verdict bad">Refused: ${esc(r.refused[0])}</div>`:h?`<div class="verdict bad"><b>Held (${esc(h.code)})</b>: ${esc(h.why)}. Nothing was stored; the change waits in Exceptions with its reason.</div>`:`<div class="verdict ok">Saved through the gate at ${esc(when(r.at))}.</div>`}}
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs();return}const b=e.target.closest('[data-a]');if(b&&!b.disabled)wsAction(b.dataset.a)});

/* ---------- create ---------- */
function createIncident(){const v=x=>($(x)?.value??'').trim();
 if(!v('n_cat')||!v('n_sub')||!subsOf(v('n_cat')).includes(v('n_sub'))){toast('Category and subcategory are both required',true);return}const n=nextNum('incident:INC',10000);const id='incident:INC'+String(n).padStart(7,'0');
 const rows=[['kind','incident'],['name',id.split(':')[1]],['short_description',v('n_desc')],['category',v('n_cat')],['subcategory',v('n_sub')],['impact',v('n_imp')],['urgency',v('n_urg')],['channel',v('n_chan')],['opened_at',stamp()],['caller',v('n_caller')],['status','New']].map(([a,b])=>({entity:id,attr:a,value:b}));
 if(v('n_ci'))rows.push(...edgeRows(id,'affects',v('n_ci'),'set on the page'));
 const r=act(rows,'Incident '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}
function createRequest(){const v=x=>($(x)?.value??'').trim();const n=nextNum('request:REQ',20000);const id='request:REQ'+String(n).padStart(7,'0');
 const appAccess=v('r_item')=='Application access';if(appAccess&&!v('r_app')){toast('Choose the application the access is for',true);return}
 const opened=stamp(),exc=appAccess?activeException(v('r_for'),'Application Access',opened):null;
 const rows=[['kind','request'],['name',id.split(':')[1]],['short_description',(appAccess?'Access to '+v('r_app'):v('r_item'))+' for '+name(v('r_for'))],['item',v('r_item')],...(appAccess?[['application',v('r_app')]]:[]),['requested_for',v('r_for')],['cost',v('r_cost')],['opened_at',opened],['caller',ME],['category','Hardware'],...(exc?[['exception',exc.id]]:[]),['status',exc?'Fulfilling':appAccess?'Awaiting manager approval':'Requested']].map(([a,b])=>({entity:id,attr:a,value:b}));
 const r=act(rows,'Request '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}
function createChange(){const v=x=>($(x)?.value??'').trim();const n=nextNum('change:CHG',30000);const id='change:CHG'+String(n).padStart(7,'0');
 const rows=[['kind','change'],['name',id.split(':')[1]],['short_description',v('c_desc')],['change_type',v('c_type')],['risk',v('c_risk')],['requested_by',ME],['implementation_plan',v('c_plan')],['backout_plan',v('c_back')],['window_start',v('c_start')],['window_end',v('c_end')],['status','Draft']].map(([a,b])=>({entity:id,attr:a,value:b}));
 if(v('c_ci'))rows.push(...edgeRows(id,'affects',v('c_ci'),'set on the page'));
 const r=act(rows,'Change '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}

/* ---------- SERVICEDESK T9: approval exceptions (a named person skips an approval for a fixed window, authorised by someone) ---------- */
function activeException(person,scope,at){const d=String(at).slice(0,10);return kind('exception').find(x=>x.exc_person==person&&x.exc_scope==scope&&x.starts<=d&&d<=x.ends)||null}
function approvalexc(){const xs=kind('exception').sort((a,b)=>b.starts.localeCompare(a.starts));const lead=(S.ents[ME]||{}).role=='Service desk lead';
 const used=id=>kind('request').filter(r=>r.exception==id);
 return `<h1>Approval exceptions</h1><p class="sub">People whose requests skip an approval for a fixed period, why, and who authorised it. Requests handled under an exception say so on the record. State is relative to ${esc(when(DATA.today))}.</p>
 ${lead?`<details class="card" style="margin-bottom:12px"><summary><b>New exception</b></summary><div class="form" style="margin-top:8px"><label>Person${sel('x_person',personOpts(),'')}</label><label>Covers${sel('x_scope',codes('exc_scope'),'Application Access')}</label>
  <label>Authorised by${sel('x_by',personOpts(),'')}</label><label>First day<input class="s" id="x_start" placeholder="YYYY-MM-DD"></label><label>Last day<input class="s" id="x_end" placeholder="YYYY-MM-DD"></label>
  <label style="grid-column:span 2">Reason<input class="s" id="x_reason"></label><button class="btn" id="xcreate" ${dis()}>Record exception</button></div></details>`:''}
 <div class="tbl"><table id="exctable"><thead><tr><th>Exception</th><th>Person</th><th>Covers</th><th>Reason</th><th>Authorised by</th><th>From</th><th>To</th><th>State</th><th>Requests</th><th>Recorded by</th></tr></thead><tbody>
 ${xs.map(x=>`<tr data-x="${esc(x.id)}"><td>${esc(x.name)}</td><td>${esc(name(x.exc_person))}</td><td>${esc(x.exc_scope)}</td><td>${esc(x.exc_reason)}</td><td>${esc(name(x.granted_by))}</td><td>${esc(x.starts)}</td><td>${esc(x.ends)}</td><td>${pill(x.state,x.state=='active'?'p-amb':x.state=='expired'?'':'p-blue')}</td><td>${used(x.id).map(r=>`<a href="#" data-r="${esc(r.id)}">${esc(r.name)}</a>`).join(' ')}</td><td class="sub">${esc(x._meta.kind?.source||'')}<br>${esc(when(x._meta.kind?.learned_at))}</td></tr>`).join('')||'<tr><td colspan="10" class="empty">No approval exceptions.</td></tr>'}</tbody></table></div>`}
function createException(){const v=x=>($(x)?.value??'').trim();const need=['x_person','x_by','x_start','x_end','x_reason'].filter(x=>!v(x));if(need.length){toast('Fill in person, authorised by, dates and reason',true);return}
 if(v('x_end')<v('x_start')){toast('The last day is before the first day',true);return}
 const n=nextNum('exception:EXC',0);const id='exception:EXC'+String(n).padStart(4,'0');
 act([['kind','exception'],['name',id.split(':')[1]],['exc_person',v('x_person')],['exc_scope',v('x_scope')],['granted_by',v('x_by')],['starts',v('x_start')],['ends',v('x_end')],['exc_reason',v('x_reason')]].map(([a,b])=>({entity:id,attr:a,value:b})),'Exception '+id.split(':')[1]+' recorded')}
/* ---------- exceptions ---------- */
function conflictCards(){const cs=openHolds().filter(h=>h.code=='HOLD-CONFLICT');
 return `<h2 id="conflicts">Open conflicts <span class="sub">${cs.length} waiting for a person; nothing was overwritten</span></h2>${cs.map(h=>{const e=S.ents[h.entity],m=e&&e._meta[h.attr];
 return `<div class="conf" data-hold="${h.id}"><b>${esc(name(h.entity))}</b> · ${esc(FIELDLABEL(h.attr))}<div class="sides">
  <div class="side"><b>Stored now</b><br>${esc(m?m.value??'':'(nothing stored)')}<br><small>${m?esc(m.source)+' · '+esc(m.origin)+' · '+esc(when(m.learned_at)):''}</small></div>
  <div class="side"><b>Held</b><br>${esc(h.value)}<br><small>${esc(h.source||h.source_row)}${h.origin?' · '+esc(h.origin):''} · ${esc(when(h.held_at))}</small></div></div>
  <div class="sub">${esc(h.reason)}</div><div class="formrow"><button class="btn sm ghost" data-keep="${h.id}" ${dis()}>Keep stored value</button><button class="btn sm" data-accept="${h.id}" ${dis()}>Accept held value</button></div></div>`}).join('')||'<p class="sub">No open conflicts.</p>'}`}
function exceptions(){const hs=DATA.holds.filter(h=>!T||h.held_at<=T);const cd=[...new Set(hs.map(h=>h.code))].sort();const show=hs.filter(h=>!HOLDF||h.code==HOLDF).sort((a,b)=>b.held_at.localeCompare(a.held_at)||b.id-a.id);
 return `<h1>Exceptions &amp; conflicts</h1><p class="sub">Changes the gate would not store, each with its reason. Held rows never reached the store. Rows marked "waits" are the rest of a change held as one unit.</p>
 <div class="card" style="margin-bottom:14px">${conflictCards()}</div>
 <div class="tabs">${'<button data-hf="" class="'+(HOLDF?'':'on')+'">All '+hs.length+'</button>'}${cd.map(c=>`<button data-hf="${c}" class="${HOLDF==c?'on':''}">${c} ${hs.filter(h=>h.code==c).length}</button>`).join('')}</div>
 <div class="tbl"><table id="holdtable"><thead><tr><th>Held at</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Reason</th><th>Source</th><th>Decision</th></tr></thead><tbody>
 ${show.map(h=>`<tr class="click" data-r="${esc(h.entity)}" style="${h.reason.startsWith('waits')?'opacity:.6':''}"><td>${esc(when(h.held_at))}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(name(h.entity))}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.reason)}</td><td class="sub">${esc(h.source||h.source_row)}</td><td class="sub">${h.resolved&&(!T||h.resolved.at<=T)?esc(h.resolved.choice+' by '+name(h.resolved.by)+' '+when(h.resolved.at)):''}</td></tr>`).join('')}</tbody></table></div>`}
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!AQ||(r.entity+' '+name(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">${DATA.store.length} rows in the store (${DATA.store.filter(r=>r.superseded_at).length} archived). ${replayed?replayed+' page changes replayed from this browser through the gate.':''}</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button>${(S.ents[ME]||{}).role=='Service desk lead'?'<button class="btn danger" id="reset">Reset demo</button>':''}</div>
 <div class="tbl"><table><thead><tr><th>#</th><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>Replaced at</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The business rules are these rows (pack CSVs). The page and the build run the same gate over them.</p>
 <div class="card"><h2>Transition rules <span class="sub">rules.csv: path rows say a move is allowed; guard rows must also hold</span></h2><div class="tbl"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Mode</th><th>Requires</th><th>Message</th></tr></thead><tbody>${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${esc(r.mode||'path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>Tunables <span class="sub">app.csv</span></h2><table><tbody>${['sla_p1','sla_p1_before','sla_p1_effective','sla_p2','sla_p3','sla_p4','manager_limit'].map(k=>`<tr><td><code>param('${k}')</code></td><td>${esc(APP[k])}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv: the gate. on_conflict says what happens when a second source disagrees</span></h2><div class="tbl"><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th><th>On conflict</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b></td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc((d.allowed||'').split('|').join(', '))}</td><td class="sub">${esc(d.blank_meaning||'(held)')}</td><td>${esc(d.on_conflict)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields <span class="sub">computed.csv</span></h2><div class="tbl"><table><thead><tr><th>On</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div></div>`}

/* ---------- SERVICEDESK: reports ---------- */
let REP='category';
const REPORTS={emergency:['Emergency changes',repEmergency],category:['Incidents by category',repCategory],resolution:['Resolution methods',()=>repCount('method_shown','Resolution method','represolution')],cause:['Root causes',()=>repCount('cause_shown','Root cause','repcause')],sla:['SLA compliance by month',repSla],down:['Priority downgrades',repDown]};
/* SERVICEDESK T8: every lowering of an incident's priority, replayed from the store's impact/urgency history (rows are never edited or deleted) */
const PRIO_CHAIN=DATA.computed.filter(c=>c.kind=='incident'&&['impact_n','urgency_n','priority'].includes(c.name));
function prioOf(impact,urgency){const e={impact,urgency,_meta:{}};for(const c of PRIO_CHAIN)e[c.name]=ev(X(c.expr),e,S);return e.priority}
function downgrades(from,to){const out=[];const rows=DATA.store.filter(r=>(r.attr=='impact'||r.attr=='urgency')&&r.entity.startsWith('incident:')&&(!T||r.learned_at<=T));const by={};for(const r of rows)(by[r.entity]??=[]).push(r);
 for(const[id,rs]of Object.entries(by)){rs.sort((a,b)=>a.learned_at.localeCompare(b.learned_at)||a.id-b.id);const times=[...new Set(rs.map(r=>r.learned_at))];let cur={},prev='';
  for(const t of times){const now=rs.filter(r=>r.learned_at==t);for(const r of now)cur[r.attr]=r.value??'';if(cur.impact==null||cur.urgency==null)continue;const p=prioOf(cur.impact,cur.urgency);
   if(prev&&p>prev){const d=t.slice(0,10);if((!from||d>=from)&&(!to||d<=to))out.push({id,name:name(id),at:t,by:now[0].source,from:prev,to:p})}prev=p}}
 return out.sort((a,b)=>b.at.localeCompare(a.at))}
let DOWNF=null,DOWNT=null;
const daysBefore=(d,n)=>new Date(Date.parse(d.slice(0,10)+'T00:00:00Z')-n*864e5).toISOString().slice(0,10);
function downCsv(list){const q=v=>/[",\n]/.test(String(v))?'"'+String(v).replace(/"/g,'""')+'"':String(v);return['incident,changed_at_utc,changed_by,old_priority,new_priority'].concat(list.map(x=>[x.name,x.at,x.by,x.from,x.to].map(q).join(','))).join('\n')}
function repDown(){const today=(T||new Date().toISOString()).slice(0,10);const f=DOWNF??daysBefore(today,90),t=DOWNT??today;const list=downgrades(f,t);
 return `<div class="card"><h2>Priority downgrades <span class="sub">every time an incident's priority was lowered, who did it and when; replayed from the store's history, which no one can edit from this page</span></h2>
  <div class="formrow">From <input class="s" id="dg_from" value="${esc(f)}" style="width:120px"> to <input class="s" id="dg_to" value="${esc(t)}" style="width:120px"><button class="btn sm ghost" id="dg_go">Apply</button><button class="btn sm" id="dg_csv">Export CSV</button><span class="sub">${list.length} downgrade(s)</span></div>
  <table id="repdown"><thead><tr><th>Incident</th><th>When (UTC)</th><th>Who</th><th>From</th><th>To</th></tr></thead><tbody>
  ${list.map(x=>`<tr class="click" data-r="${esc(x.id)}"><td>${esc(x.name)}</td><td>${esc(when(x.at))}</td><td>${esc(x.by)}</td><td>${prioPill(x.from)}</td><td>${prioPill(x.to)}</td></tr>`).join('')||'<tr><td colspan="5" class="empty">No downgrades in this range.</td></tr>'}</tbody></table></div>`}
let REPM='';
function repSla(){const inc=kind('incident').filter(i=>i.opened_at);const months=[...new Set(inc.map(i=>i.opened_at.slice(0,7)))].sort();const m=REPM&&months.includes(REPM)?REPM:months[months.length-1]||'';
 const rows=inc.filter(i=>i.opened_at.slice(0,7)==m);const by={};for(const i of rows){const k=i.priority+'|'+i.sla_hours;(by[k]??={p:i.priority,h:i.sla_hours,n:0,met:0,br:0,open:0}).n++;if(i.sla=='breached')by[k].br++;else if(i.sla=='met')by[k].met++;else by[k].open++}
 return `<div class="card"><h2>SLA compliance <span class="sub">incidents opened in the month, each measured against the target that applied to it</span></h2>
  <div class="formrow">Month ${sel('repm',months,m)}</div><table id="repsla"><thead><tr><th>Priority</th><th class="n">Target (h)</th><th class="n">Incidents</th><th class="n">Met</th><th class="n">Breached</th><th class="n">Still open</th><th class="n">Met %</th></tr></thead><tbody>
  ${Object.values(by).sort((a,b)=>a.p.localeCompare(b.p)||a.h-b.h).map(v=>`<tr data-p="${v.p}" data-h="${v.h}"><td>${prioPill(v.p)}</td><td class="n">${v.h}</td><td class="n">${v.n}</td><td class="n">${v.met}</td><td class="n">${v.br}</td><td class="n">${v.open}</td><td class="n">${v.met+v.br?Math.round(v.met/(v.met+v.br)*100)+'%':''}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">No incidents opened in this month.</td></tr>'}</tbody></table>
  <p class="sub">P1 target: ${APP.sla_p1}h for P1s opened (or raised to P1) on or after ${esc(APP.sla_p1_effective)}, ${APP.sla_p1_before}h before that.</p></div>`}
function reports(){const r=REPORTS[REP]||REPORTS.category;
 return `<h1>Reports</h1><p class="sub">Computed from the same rows as every screen; old records are mapped through the pack's lookup tables, not rewritten.</p>
 <div class="tabs">${Object.entries(REPORTS).map(([k,[l]])=>`<button data-rep="${k}" class="${k==REP?'on':''}">${esc(l)}</button>`).join('')}</div>${r[1]()}`}
function repCount(attr,label,tid){const inc=kind('incident').filter(i=>i[attr]);const by={};for(const i of inc)by[i[attr]]=(by[i[attr]]||0)+1;const rev=kind('incident').filter(i=>i.close_review).length;
 return `<div class="card"><h2>${esc(label)}s <span class="sub">only ${esc(label.toLowerCase())} values; old Close Codes are counted only where they clearly mean this</span></h2><table id="${tid}"><thead><tr><th>${esc(label)}</th><th class="n">Incidents</th></tr></thead><tbody>
 ${Object.entries(by).sort((a,b)=>b[1]-a[1]).map(([k,n])=>`<tr><td>${esc(k)}</td><td class="n">${n}</td></tr>`).join('')||'<tr><td colspan="2" class="empty">None yet.</td></tr>'}</tbody></table><p class="sub">${rev} incident(s) have an old Close Code waiting for review and are not counted.</p></div>`}
let EMF=null,EMT=null;
function emergencyRows(f,t){return kind('change').filter(c=>c.emergency_path&&c.implemented_at&&(!f||c.implemented_at.slice(0,10)>=f)&&(!t||c.implemented_at.slice(0,10)<=t)).sort((a,b)=>a.implemented_at.localeCompare(b.implemented_at))}
function emergencyCsv(list){const q=v=>/[",\n]/.test(String(v??''))?'"'+String(v).replace(/"/g,'""')+'"':String(v??'');return['change,summary,ci,emergency_approver,authorised,implemented_at,review_due,reviewed_at,reviewed_by,outcome,comment,review_state'].concat(list.map(c=>[c.name,c.short_description,name(c.ci),name(c.emergency_approver),c.emergency_auth,c.implemented_at,c.review_due,c.reviewed_at,name(c.reviewed_by),c.review_outcome,c.review_comment,c.review_state].map(q).join(','))).join('\n')}
function repEmergency(){const f=EMF??'',t=EMT??'';const list=emergencyRows(f,t);
 return `<div class="card"><h2>Emergency changes <span class="sub">for the quarterly audit: approver, implementation, CAB review and outcome</span></h2>
 <div class="formrow">Implemented from <input class="s" id="em_from" value="${esc(f)}" placeholder="YYYY-MM-DD" style="width:120px"> to <input class="s" id="em_to" value="${esc(t)}" placeholder="YYYY-MM-DD" style="width:120px"><button class="btn sm ghost" id="em_go">Apply</button><button class="btn sm" id="em_csv">Export CSV</button></div>
 <table id="repemerg"><thead><tr><th>Change</th><th>Emergency approver</th><th>Implemented</th><th>Review due</th><th>Reviewed</th><th>Outcome</th><th>Review</th></tr></thead><tbody>
 ${list.map(c=>`<tr class="click" data-r="${esc(c.id)}"><td>${esc(c.name)} <span class="sub">${esc(c.short_description)}</span></td><td>${esc(name(c.emergency_approver))}<br><small class="sub">${esc(c.emergency_auth)}</small></td><td>${esc(when(c.implemented_at))}</td><td>${esc(when(c.review_due))}</td><td>${esc(when(c.reviewed_at))}</td><td>${esc(c.review_outcome)}</td><td>${pill(c.review_state,c.review_state=='overdue'?'p-bad':c.review_state=='reviewed'?'p-ok':'p-amb')}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">No emergency changes in this range.</td></tr>'}</tbody></table></div>`}
function repCategory(){const inc=kind('incident');const by={};for(const i of inc){const c=i.cat_main||'(not mapped)',sc=i.cat_sub||'(not mapped)';(by[c]??={n:0,subs:{},legacy:0}).n++;by[c].subs[sc]=(by[c].subs[sc]||0)+1;if(i.cat_original)by[c].legacy++}
 return `<div class="card"><h2>Incidents by category <span class="sub">${inc.length} incidents, old and new</span></h2><table id="repcat"><thead><tr><th>Category</th><th>Subcategory</th><th class="n">Incidents</th><th class="n">of which mapped from an old value</th></tr></thead><tbody>
 ${Object.entries(by).sort().map(([c,v])=>`<tr class="cat"><td><b>${esc(c)}</b></td><td></td><td class="n">${v.n}</td><td class="n">${v.legacy||''}</td></tr>`+Object.entries(v.subs).sort().map(([sc,n])=>`<tr><td></td><td>${esc(sc)}</td><td class="n">${n}</td><td></td></tr>`).join('')).join('')}</tbody></table></div>`}
/* ---------- render & events ---------- */
const VIEWS={dashboard,incidents,requests,changes,cmdb,kb,reports,exceptions,approvalexc,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function keepFocus(id,setter){const q=$(id);q.oninput=()=>{setter(q.value);const p=q.selectionStart;render();const n=$(id);n.focus();n.setSelectionRange(p,p)}}
function bind(){if($('q'))keepFocus('q',x=>Q=x);if($('aq'))keepFocus('aq',x=>AQ=x);
 if($('ncreate'))$('ncreate').onclick=createIncident;if($('rcreate'))$('rcreate').onclick=createRequest;if($('ccreate'))$('ccreate').onclick=createChange;
 bindSub('n_cat','n_sub');
 if($('dg_go'))$('dg_go').onclick=()=>{DOWNF=$('dg_from').value.trim();DOWNT=$('dg_to').value.trim();render()};
 if($('dg_csv'))$('dg_csv').onclick=()=>{const csv=downCsv(downgrades(DOWNF??$('dg_from').value,DOWNT??$('dg_to').value));const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='priority-downgrades.csv';a.click();toast((csv.split('\n').length-1)+' rows exported')};
 if($('xcreate'))$('xcreate').onclick=createException;
 if($('em_go'))$('em_go').onclick=()=>{EMF=$('em_from').value.trim();EMT=$('em_to').value.trim();render()};
 if($('em_csv'))$('em_csv').onclick=()=>{const csv=emergencyCsv(emergencyRows(EMF,EMT));const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='emergency-changes.csv';a.click();toast((csv.split('\n').length-1)+' rows exported')};
 if($('repm'))$('repm').onchange=e=>{REPM=e.target.value;render()};
 if($('cicreate'))$('cicreate').onclick=createCi;if($('impgo'))$('impgo').onclick=runImport;
 if($('export'))$('export').onclick=()=>{const csv=core.exportCsv();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='page-changes.csv';a.click();toast(csv.split('\n').length-1+' rows exported')};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
$('main').addEventListener('click',e=>{const t=e.target;
 const th=t.closest('th[data-sort]');if(th){const k=th.dataset.sk,c=th.dataset.sort;const cur=SORT[k]||{};SORT[k]={c,d:cur.c==c?-cur.d:1};render();return}
 const rv=t.closest('[data-rv]');if(rv){RV[rv.dataset.rk]=rv.dataset.rv;render();return}
 const rp=t.closest('[data-rep]');if(rp){REP=rp.dataset.rep;render();return}
 const hf=t.closest('[data-hf]');if(hf){HOLDF=hf.dataset.hf;render();return}
 const go=t.closest('[data-go]');if(go){e.preventDefault();VIEW=go.dataset.go;render();return}
 const kp=t.closest('[data-keep]'),ac=t.closest('[data-accept]');
 if(kp||ac){if(!isLive()){toast('Move the clock back to Live to resolve conflicts',true);return}const id=+(kp||ac).dataset[kp?'keep':'accept'];const r=core.resolveHold(id,kp?'keep':'accept',{me:ME,meName:name(ME)});
  toast(r.ok?(kp?'Kept the stored value; decision recorded':'Held value accepted and stored; decision recorded'):'Not resolved: '+r.why,!r.ok);refresh();return}
 const r=t.closest('[data-r]');if(r){openWs(r.dataset.r)}});
$('wsin').addEventListener('click',e=>{const r=e.target.closest('a[data-r]');if(r){e.preventDefault();openWs(r.dataset.r);return}
 const kp=e.target.closest('[data-keep]'),ac=e.target.closest('[data-accept]');if(kp||ac){if(!isLive()){toast('Move the clock back to Live to resolve conflicts',true);return}if(isPartner()){toast('Not allowed',true);return}
  const res=core.resolveHold(+(kp||ac).dataset[kp?'keep':'accept'],kp?'keep':'accept',{me:ME,meName:name(ME)});toast(res.ok?'Decision recorded':'Not resolved: '+res.why,!res.ok);refresh()}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});
window.rowappState=()=>S;window.rowappHolds=()=>DATA.holds;window.rowappGate=(entity,attr,value,meta)=>core.gate([{entity,attr,value}],ME,meta);window.rowappEval=(src,ent,ctx)=>ev(X(src),ent,ctx||S);
window.servicedesk={emergencyRows,emergencyCsv,activeException,core,act,downgrades,downCsv,open:id=>openWs(id),setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
refresh();
