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
const FIELDLABEL=a=>a.replace(/_/g,' ');
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
const srcName=()=>'Beacon page ('+name(ME)+')';
/* one door: every user action is one change to the store, gated */
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:srcName(),me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
/* only send fields that differ from what is stored, so a save never rewrites the provenance of a value it did not change */
const changed=(id,obj)=>Object.entries(obj).filter(([a,v])=>(S.ents[id]?.[a]??'')!==v).map(([entity,v])=>({entity:id,attr:entity,value:v}));
const STATUS_PILL={'Closed':'p-ok','Resolved':'p-ok','Fulfilled':'p-ok','Completed':'p-ok','CAB approved':'p-blue','Fulfilling':'p-blue','Pending approval':'p-vio','Pending CAB':'p-vio',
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
const NAV=[['dashboard','Dashboard'],['incidents','Incidents'],['requests','Service requests'],['changes','Change management'],['cmdb','CMDB'],['kb','Knowledge'],
 ['exceptions','Exceptions & conflicts'],['audit','Audit trail'],['rules','Rules & dictionary']];
const openHolds=()=>DATA.holds.filter(h=>(!T||h.held_at<=T)&&!h.reason.startsWith('waits')&&!(h.resolved&&(!T||h.resolved.at<=T)));
const isOpen=e=>e.status!='Resolved'&&e.status!='Closed';
function nav(){const cnt={incidents:kind('incident').filter(isOpen).length,requests:kind('request').filter(r=>r.status=='Pending approval').length,
  changes:kind('change').filter(c=>c.status=='Pending CAB').length,exceptions:openHolds().length};
 $('nav').innerHTML='<h4>Service</h4>'+NAV.map(([id,l],i)=>(i==6?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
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
 const proposed=DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T));
 const pts=trend();const by={};for(const i of open){const k=i.assigned_to||'';(by[k]??={n:0,p:0,b:0}).n++;if(i.priority=='P1'||i.priority=='P2')by[k].p++;if(i.sla=='breached')by[k].b++}
 return `<h1>Service desk overview</h1><p class="sub">${esc(APP.entity_name)} · ${inc.length} incidents, ${req.length} requests, ${chg.length} changes · as of ${esc(when(T||DATA.today))}</p>
 <div class="grid g4">
 <div class="card kpi"><div class="l">Open incidents</div><div class="v" id="k-open">${open.length}</div><div class="d">${unassigned.length} unassigned · ${open.filter(i=>i.status=='On hold').length} on hold</div></div>
 <div class="card kpi"><div class="l">Open P1 / P2</div><div class="v" style="color:${p12.length?'var(--warn)':'inherit'}">${p12.length}</div><div class="d">${open.filter(i=>i.priority=='P1').length} P1</div></div>
 <div class="card kpi"><div class="l">SLA breached</div><div class="v" id="k-breach" style="color:${breached.length?'var(--warn)':'inherit'}">${breached.length}</div><div class="d">targets in app.csv: P1 ${APP.sla_p1}h · P2 ${APP.sla_p2}h · P3 ${APP.sla_p3}h · P4 ${APP.sla_p4}h</div></div>
 <div class="card kpi"><div class="l">Awaiting a decision</div><div class="v">${req.filter(r=>r.status=='Pending approval').length+chg.filter(c=>c.status=='Pending CAB').length}</div><div class="d">${req.filter(r=>r.status=='Pending approval').length} requests · ${chg.filter(c=>c.status=='Pending CAB').length} changes at CAB</div></div></div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Incidents over recorded time</h2>${lineChart(pts)}</div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">
  ${amended.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill(r.kind=='change'?'Amended after approval':'Amended after close','p-bad')} <b>${esc(r.name)}</b> ${esc(r.short_description)}</li>`).join('')}
  ${breached.slice(0,4).map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('SLA breached','p-bad')} <b>${esc(r.name)}</b> ${prioPill(r.priority)} ${esc(r.short_description)}</li>`).join('')}
  ${proposed.map(p=>`<li data-r="${esc(p.entity)}" style="cursor:pointer">${pill('Proposed','p-vio')} <b>${esc(name(p.entity))}</b>: ${esc(p.source)} suggests ${esc(p.attr)}</li>`).join('')}
  <li><a href="#exceptions" data-go="exceptions">${conflicts.length} open conflict${conflicts.length==1?'':'s'} waiting for a person</a></li>
  <li><a href="#exceptions" data-go="exceptions">${openHolds().length} change${openHolds().length==1?'':'s'} held at the gate</a></li></ul></div></div>
 <div class="grid g2" style="margin-top:14px">
 <div class="card"><h2>Workload by assignee</h2><table><thead><tr><th>Assignee</th><th class="n">Open</th><th class="n">P1/P2</th><th class="n">Breached</th><th style="width:30%">Load</th></tr></thead><tbody>
 ${Object.entries(by).sort().map(([p,v])=>`<tr><td>${p?esc(name(p)):'<span class="sub">Unassigned</span>'}</td><td class="n">${v.n}</td><td class="n">${v.p||''}</td><td class="n">${v.b||''}</td><td><div class="bar"><i style="width:${v.n/open.length*100}%;background:var(--acc)"></i></div></td></tr>`).join('')}</tbody></table></div>
 <div class="card"><h2>Configuration item health</h2><table><thead><tr><th>Item</th><th>Class</th><th class="n">Open</th><th>Health</th></tr></thead><tbody>
 ${kind('ci').filter(c=>c.health!='healthy').sort((a,b)=>b.open_incidents-a.open_incidents).map(c=>`<tr class="click" data-r="${esc(c.id)}"><td>${esc(c.name)}</td><td>${esc(c.ci_class)}</td><td class="n">${c.open_incidents}</td><td>${healthPill(c.health)}</td></tr>`).join('')}</tbody></table>
 <h3>Recent activity</h3><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&r.attr=='status').sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,7).map(r=>`<li><b>${esc(name(r.entity))}</b> ${esc(r.attr)} → ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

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
const staff=()=>people().filter(p=>p.role!='Employee'&&p.role!='Manager'&&p.role!='Change manager');
const personOpts=()=>people().map(p=>[p.id,p.name+' ('+p.role+')']);
const ciOpts=()=>kind('ci').sort((a,b)=>a.name.localeCompare(b.name)).map(c=>[c.id,c.name]);
const dis=()=>isLive()?'':'disabled';

function incidents(){const form=`<details class="card" style="margin-bottom:12px"><summary><b>New incident</b></summary><div class="form" style="margin-top:8px">
  <label>Summary<input class="s" id="n_desc"></label><label>Category${sel('n_cat',codes('category'),'Software')}</label><label>Impact${sel('n_imp',codes('impact'),'Medium')}</label>
  <label>Urgency${sel('n_urg',codes('urgency'),'Medium')}</label><label>Channel${sel('n_chan',codes('channel'),'Phone')}</label><label>Affected item${sel('n_ci',ciOpts(),'','(none)')}</label>
  <label>Caller${sel('n_caller',personOpts(),ME)}</label><button class="btn" id="ncreate" ${dis()}>Create incident</button></div></details>`;
 return listView('incident','Incidents','Priority and SLA are computed from impact and urgency (computed.csv, targets in app.csv). Saved views are rows in views.csv.',
 [['name','Number'],['short_description','Summary','',e=>`<b>${esc(e.short_description)}</b>${flag(e,'Amended')}`],['priority','Priority','',e=>prioPill(e.priority)],['status','Status','',e=>pill(e.status)],
  ['sla','SLA','',e=>slaPill(e.sla)],['assigned_to','Assigned to','',(e,t)=>esc(short(e.assigned_to))],['ci','Item','',(e,t)=>esc(name(e.ci))],['opened_at','Opened','',e=>esc(when(e.opened_at))]],form)}
function requests(){const form=`<details class="card" style="margin-bottom:12px"><summary><b>New request</b></summary><div class="form" style="margin-top:8px">
  <label>Item${sel('r_item',codes('item'),'New laptop')}</label><label>For${sel('r_for',personOpts(),ME)}</label><label>Cost (USD)<input class="s" id="r_cost" placeholder="blank = no cost"></label>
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
function cmdb(){return listView('ci','Configuration items','Facts about items come from feeds and people. When two sources disagree the conflict is held, not overwritten.',
 [['name','Item','',e=>`<b>${esc(e.name)}</b>`],['ci_class','Class'],['ci_status','State','',e=>pill(e.ci_status,e.ci_status=='Degraded'?'p-amb':e.ci_status=='Maintenance'?'p-blue':'p-ok')],['environment','Environment'],['os','OS'],['support_group','Support group'],
  ['open_incidents','Open incidents','n'],['health','Health','',e=>healthPill(e.health)]])}
function kb(){const rows=kind('kb').sort((a,b)=>a.name.localeCompare(b.name));
 return `<h1>Knowledge</h1><p class="sub">Articles are rows like everything else; drafts are not shown to callers.</p><div class="tbl"><table><thead><tr><th>Article</th><th>Title</th><th>Category</th><th>State</th></tr></thead><tbody>
 ${rows.map(a=>`<tr class="click" data-r="${esc(a.id)}"><td>${esc(a.id.split(':')[1])}</td><td><b>${esc(a.name)}</b><div class="sub">${esc(a.body)}</div></td><td>${esc(a.category)}</td><td>${pill(a.kb_status,a.kb_status=='Published'?'p-ok':'')}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- workspace ---------- */
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(FIELDLABEL(r.attr))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':/^person:/.test(r.value)?name(r.value):r.value)} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''} · ${esc(when(r.learned_at))}</span></div>`}).join('')}
function comments(id){const cs=(S.incoming[id+'|on']||[]).map(c=>S.ents[c]).filter(Boolean).sort((a,b)=>a._meta.body.learned_at.localeCompare(b._meta.body.learned_at));
 return `${cs.map(c=>`<div class="comment"><b>${esc(name(c.created_by))}</b> <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<p class="sub">No comments yet.</p>'}
 <div class="tools"><input class="s" id="cbody" placeholder="Add a comment" style="flex:1" ${dis()}><button class="btn sm" data-a="comment" ${dis()}>Post</button></div>`}
function holdsFor(id){const hs=DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits')&&!h.resolved);
 return hs.length?`<div class="card" style="border-color:var(--warn)"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr)} → '${esc(h.value)}': ${esc(h.reason)}<br><small>${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small></div>`).join('')}</div>`:''}
/* a value changed after sign-off stays visible beside what was signed */
const SIGNED={incident:{by:'closed_by',label:'closed',attrs:['resolution_code','resolution_notes','cause']},change:{by:'approved_by',label:'approved',attrs:['risk','window_start','window_end','implementation_plan','backout_plan']}};
function signedPanel(e){const sg=SIGNED[e.kind];if(!sg||!e.amended)return'';const m=e._meta[sg.by];if(!m)return'';const t0=m.learned_at;
 const rows=sg.attrs.map(a=>{const prev=DATA.store.filter(r=>r.entity==e.id&&r.attr==a&&r.learned_at<=t0&&(!r.superseded_at||r.superseded_at>t0)).sort((x,y)=>y.id-x.id)[0];
  const cur=e._meta[a];if(!prev||!cur||(prev.value??'')===(cur.value??''))return'';
  return `<tr><td>${esc(FIELDLABEL(a))}</td><td class="was">${esc(prev.value??'')}</td><td class="now">${esc(cur.value??'')}</td><td>${esc(cur.source)}<br><small>${esc(when(cur.learned_at))}</small></td></tr>`}).join('');
 return `<div class="signed" id="signed"><b>Changed after it was ${sg.label}</b> by ${esc(name(e[sg.by]))} at ${esc(when(t0))}. The signed value is kept beside the current one.<table><thead><tr><th>Field</th><th>As signed</th><th>Now</th><th>Changed by</th></tr></thead><tbody>${rows}</tbody></table></div>`}
function fieldList(e,attrs){return `<dl class="kv">${attrs.map(a=>{const m=e._meta[a];if(!m&&e[a]===undefined)return'';const v=e[a]??'';const shown=/^person:/.test(v)?name(v):v;
 return `<dt>${esc(FIELDLABEL(a))}</dt><dd title="${esc(m?m.source+' · '+m.origin+' · '+when(m.learned_at):'')}">${shown===''?'<span class="sub">'+esc(core.DIC[a]?.blank_meaning||'blank')+'</span>':esc(shown)}${m?`<br><small>${esc(m.source)} · ${esc(when(m.learned_at))}</small>`:''}</dd>`}).join('')}</dl>`}
const STEPS={incident:['New','In progress','Resolved','Closed'],request:['Requested','Pending approval','Fulfilling','Fulfilled'],change:['Draft','Pending CAB','CAB approved','Implementing','Completed']};
const steps=e=>{const st=STEPS[e.kind];if(!st)return'';const i=st.indexOf(e.status==='On hold'?'In progress':e.status);return `<div class="steps">${st.map((s,j)=>`<div class="${j<i?'done':j==i?'cur done':''}">${s}</div>`).join('')}</div>`};
const row=(...c)=>`<div class="formrow">${c.join('')}</div>`;
const btn=(a,l,cls='',x='')=>`<button class="btn sm ${cls}" data-a="${a}" ${x} ${dis()}>${l}</button>`;
function actions(e){const s=e.status,o=[];
 if(e.kind=='incident'){
  if(s=='New'||s=='In progress'||s=='On hold')o.push(row(sel('w_to',personOpts(),e.assigned_to||'','(choose)'),sel('w_grp',codes('assignment_group'),e.assignment_group||'Service Desk'),btn('assign',s=='New'?'Assign and start':'Reassign')));
  if(s=='In progress')o.push(row(`<input class="s" id="w_why" placeholder="Why on hold">`,btn('hold','Put on hold','ghost')));
  if(s=='On hold')o.push(row(btn('resume','Resume')));
  if(s=='New'||s=='In progress')o.push(row(sel('w_code',codes('resolution_code'),'','(resolution code)'),`<input class="s" id="w_notes" placeholder="Resolution notes" style="flex:1">`,`<input class="s" id="w_cause" placeholder="Root cause (needed for P1)">`,btn('resolve','Resolve')));
  if(s=='Resolved')o.push(row(btn('closeinc','Close'),`<input class="s" id="w_reopen" placeholder="Reason to reopen">`,btn('reopen','Reopen','ghost')));
  if(s=='Closed'||s=='Resolved')o.push(row(`<input class="s" id="w_amend" value="${esc(e.resolution_notes)}" style="flex:1" aria-label="Resolution notes">`,btn('amendnotes','Amend resolution notes','ghost')));
  o.push(row(sel('w_imp',codes('impact'),e.impact),sel('w_urg',codes('urgency'),e.urgency),sel('w_cat',codes('category'),e.category||'Other'),btn('savefacts','Save impact, urgency, category','ghost')))}
 if(e.kind=='request'){
  if(s=='Requested')o.push(row(btn('rsubmit','Send for approval')));
  if(s=='Pending approval')o.push(row(btn('rapprove','Approve'),btn('rdecline','Decline','danger')));
  if(s=='Fulfilling')o.push(row(btn('rfulfil','Mark fulfilled')))}
 if(e.kind=='change'){
  if(s=='Draft')o.push(row(btn('csubmit','Submit to CAB')));
  if(s=='Pending CAB')o.push(row(btn('capprove','Approve as '+short(ME)),btn('csecond','Add second approval (manager)','ghost'),btn('creject','Reject','danger'),btn('cback','Send back','ghost')));
  if(s=='Rejected')o.push(row(btn('cback','Back to draft','ghost')));
  if(s=='CAB approved')o.push(row(btn('cstart','Start implementing as '+short(ME)),btn('cresubmit','Send back for re-approval','ghost')));
  if(s=='Implementing')o.push(row(sel('w_out',codes('outcome'),'','(outcome)'),btn('ccomplete','Complete')));
  if(s!='Completed')o.push(`<div class="form" style="margin-top:8px"><label>Window start<input class="s" id="w_ws" value="${esc(e.window_start)}"></label><label>Window end<input class="s" id="w_we" value="${esc(e.window_end)}"></label><label>Risk${sel('w_risk',codes('risk'),e.risk)}</label>
   <label>Plan<input class="s" id="w_plan" value="${esc(e.implementation_plan)}"></label><label>Backout<input class="s" id="w_back" value="${esc(e.backout_plan)}"></label>${btn('csave','Save plan and window','ghost')}</div>`)}
 if(e.kind=='ci')o.push(`<div class="form"><label>State${sel('w_state',codes('ci_status'),e.ci_status)}</label><label>OS<input class="s" id="w_os" value="${esc(e.os)}"></label><label>Address<input class="s" id="w_ip" value="${esc(e.ip_address)}"></label>
   <label>Support group${sel('w_sg',codes('support_group'),e.support_group)}</label><label>Location<input class="s" id="w_loc" value="${esc(e.location)}"></label>${btn('cisave','Save item facts')}</div>`);
 return o.join('')}
const FIELDS={incident:['short_description','category','impact','urgency','priority','sla','channel','caller','assigned_to','assignment_group','opened_at','hold_reason','resolution_code','resolution_notes','cause','resolved_by','resolved_at','closed_by','reopen_reason'],
 request:['short_description','item','requested_for','cost','caller','opened_at','approved_by','fulfilled_by'],
 change:['short_description','change_type','risk','requested_by','window_start','window_end','implementation_plan','backout_plan','approved_by','cab_secondary','implementer','outcome'],
 ci:['ci_class','ci_status','environment','os','ip_address','support_group','location','health','open_incidents'],kb:['category','body','kb_status'],person:['role','department','email']};
function ws(id){const e=S.ents[id];if(!e)return`<div class="wshead"><button class="x" data-a="close">×</button><h1>Not in the store at this time</h1></div>`;
 const rel=e.kind=='ci'?[...(S.incoming[id+'|affects']||[])].map(i=>S.ents[i]).filter(Boolean):[];
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1>${esc(e.name)} ${e.priority?prioPill(e.priority):''} ${pill(e.status||e.ci_status||e.kb_status)} ${slaPill(e.sla)}${flag(e,e.kind=='change'?'Amended after approval':'Amended after close')}</h1>
  <div class="sub">${esc(e.short_description||e.body||'')} · ${esc(e.kind)}${e.ci?' · item '+esc(name(e.ci)):''}</div>${steps(e)}</div>
  <div class="wsbody"><div>
   <div id="verdict"></div>${signedPanel(e)}
   <div class="card"><h2>Details</h2>${fieldList(e,FIELDS[e.kind]||[])}</div>
   <div class="card" style="margin-top:14px"><h2>Actions</h2>${isLive()?'':'<p class="sub">Read-only: you are looking at the past.</p>'}${actions(e)}</div>
   ${rel.length?`<div class="card" style="margin-top:14px"><h2>Linked tickets</h2>${rel.map(r=>`<div><a href="#" data-r="${esc(r.id)}">${esc(r.name)}</a> ${pill(r.status)} ${esc(r.short_description)}</div>`).join('')}</div>`:''}
  </div><div>${holdsFor(id)}<div class="card"><h2>Conversation</h2>${comments(id)}</div>
   <div class="card" style="margin-top:14px"><h2>History <span class="sub">every value, who gave it, when</span></h2><div class="hist">${hist(id)}</div></div></div></div>`}
function openWs(id){OPEN=id;drawWs()}
function drawWs(){if(!OPEN){$('ws').className='ws';return}$('wsin').innerHTML=ws(OPEN);$('ws').className='ws open'}
const stamp=()=>core.nextTime().slice(0,16);
function nextNum(prefix,start){const ns=[...DATA.store.map(r=>r.entity),...DATA.holds.map(h=>h.entity)].filter(x=>x.startsWith(prefix)).map(x=>parseInt(x.slice(prefix.length))||0);return Math.max(start,...ns)+1}
const edgeRows=(from,k,to,why)=>[['from',from],['kind',k],['to',to],['rule',why]].map(([a,v])=>({entity:'edge:'+from.split(':')[1]+'-'+k,attr:a,value:v}));
function wsAction(a){const id=OPEN,e=S.ents[id];const v=x=>($(x)?.value??'').trim();let r;const st=(s)=>({entity:id,attr:'status',value:s});const kv=(a,b)=>({entity:id,attr:a,value:b});
 if(a=='close'){OPEN=null;drawWs();return}
 if(a=='assign')r=act([kv('assigned_to',v('w_to')),kv('assignment_group',v('w_grp')),...(e.status=='New'?[st('In progress')]:[])],'Assigned');
 if(a=='hold')r=act([kv('hold_reason',v('w_why')),st('On hold')],'Put on hold');
 if(a=='resume')r=act([st('In progress')],'Resumed');
 if(a=='resolve')r=act([kv('resolution_code',v('w_code')),kv('resolution_notes',v('w_notes')),kv('cause',v('w_cause')),kv('resolved_by',ME),kv('resolved_at',stamp()),st('Resolved')],'Resolved');
 if(a=='closeinc')r=act([kv('closed_by',ME),st('Closed')],'Closed');
 if(a=='reopen')r=act([kv('reopen_reason',v('w_reopen')),st('In progress')],'Reopened');
 if(a=='amendnotes')r=act([kv('resolution_notes',v('w_amend'))],'Resolution notes amended');
 if(a=='savefacts'){const rows=changed(id,{impact:v('w_imp'),urgency:v('w_urg'),category:v('w_cat')});if(!rows.length){toast('Nothing changed');return}r=act(rows,'Facts saved')}
 if(a=='rsubmit')r=act([st('Pending approval')],'Sent for approval');
 if(a=='rapprove')r=act([kv('approved_by',ME),st('Fulfilling')],'Approved');
 if(a=='rdecline')r=act([kv('approved_by',ME),st('Declined')],'Declined');
 if(a=='rfulfil')r=act([kv('fulfilled_by',ME),st('Fulfilled')],'Fulfilled');
 if(a=='csubmit')r=act([st('Pending CAB')],'Submitted to CAB');
 if(a=='capprove')r=act([kv('approved_by',ME),st('CAB approved')],'Approved');
 if(a=='csecond')r=act([kv('cab_secondary',ME)],'Second approval recorded');
 if(a=='creject')r=act([st('Rejected')],'Rejected');
 if(a=='cback')r=act([st('Draft')],'Back to draft');
 if(a=='cresubmit')r=act([st('Pending CAB')],'Sent back for re-approval');
 if(a=='cstart')r=act([kv('implementer',ME),st('Implementing')],'Implementation started');
 if(a=='ccomplete')r=act([kv('outcome',v('w_out')),st('Completed')],'Completed');
 if(a=='csave'){const rows=changed(id,{window_start:v('w_ws'),window_end:v('w_we'),risk:v('w_risk'),implementation_plan:v('w_plan'),backout_plan:v('w_back')});if(!rows.length){toast('Nothing changed');return}r=act(rows,'Plan and window saved')}
 if(a=='cisave'){const rows=changed(id,{ci_status:v('w_state'),os:v('w_os'),ip_address:v('w_ip'),support_group:v('w_sg'),location:v('w_loc')});if(!rows.length){toast('Nothing changed');return}r=act(rows,'Item facts saved')}
 if(a=='comment'){const b=v('cbody');if(!b){toast('Write a comment first',true);return}const cid='comment:p'+Date.now().toString(36);
  r=act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'created_by',value:ME},...edgeRows(cid,'on',id,'comment')],'Comment posted')}
 drawWs();
 if(r&&$('verdict')){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];$('verdict').innerHTML=r.refused.length?`<div class="verdict bad">Refused: ${esc(r.refused[0])}</div>`:h?`<div class="verdict bad"><b>Held (${esc(h.code)})</b>: ${esc(h.why)}. Nothing was stored; the change waits in Exceptions with its reason.</div>`:`<div class="verdict ok">Saved through the gate at ${esc(when(r.at))}.</div>`}}
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs();return}const b=e.target.closest('[data-a]');if(b&&!b.disabled)wsAction(b.dataset.a)});

/* ---------- create ---------- */
function createIncident(){const v=x=>($(x)?.value??'').trim();const n=nextNum('incident:INC',10000);const id='incident:INC'+String(n).padStart(7,'0');
 const rows=[['kind','incident'],['name',id.split(':')[1]],['short_description',v('n_desc')],['category',v('n_cat')],['impact',v('n_imp')],['urgency',v('n_urg')],['channel',v('n_chan')],['opened_at',stamp()],['caller',v('n_caller')],['status','New']].map(([a,b])=>({entity:id,attr:a,value:b}));
 if(v('n_ci'))rows.push(...edgeRows(id,'affects',v('n_ci'),'set on the page'));
 const r=act(rows,'Incident '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}
function createRequest(){const v=x=>($(x)?.value??'').trim();const n=nextNum('request:REQ',20000);const id='request:REQ'+String(n).padStart(7,'0');
 const rows=[['kind','request'],['name',id.split(':')[1]],['short_description',v('r_item')+' for '+name(v('r_for'))],['item',v('r_item')],['requested_for',v('r_for')],['cost',v('r_cost')],['opened_at',stamp()],['caller',ME],['category','Hardware'],['status','Requested']].map(([a,b])=>({entity:id,attr:a,value:b}));
 const r=act(rows,'Request '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}
function createChange(){const v=x=>($(x)?.value??'').trim();const n=nextNum('change:CHG',30000);const id='change:CHG'+String(n).padStart(7,'0');
 const rows=[['kind','change'],['name',id.split(':')[1]],['short_description',v('c_desc')],['change_type',v('c_type')],['risk',v('c_risk')],['requested_by',ME],['implementation_plan',v('c_plan')],['backout_plan',v('c_back')],['window_start',v('c_start')],['window_end',v('c_end')],['status','Draft']].map(([a,b])=>({entity:id,attr:a,value:b}));
 if(v('c_ci'))rows.push(...edgeRows(id,'affects',v('c_ci'),'set on the page'));
 const r=act(rows,'Change '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}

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
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table><thead><tr><th>#</th><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>Replaced at</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The business rules are these rows (pack CSVs). The page and the build run the same gate over them.</p>
 <div class="card"><h2>Transition rules <span class="sub">rules.csv: path rows say a move is allowed; guard rows must also hold</span></h2><div class="tbl"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Mode</th><th>Requires</th><th>Message</th></tr></thead><tbody>${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${esc(r.mode||'path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>Tunables <span class="sub">app.csv</span></h2><table><tbody>${['sla_p1','sla_p2','sla_p3','sla_p4','manager_limit'].map(k=>`<tr><td><code>param('${k}')</code></td><td>${esc(APP[k])}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv: the gate. on_conflict says what happens when a second source disagrees</span></h2><div class="tbl"><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th><th>On conflict</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b></td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc((d.allowed||'').split('|').join(', '))}</td><td class="sub">${esc(d.blank_meaning||'(held)')}</td><td>${esc(d.on_conflict)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields <span class="sub">computed.csv</span></h2><div class="tbl"><table><thead><tr><th>On</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div></div>`}

/* ---------- render & events ---------- */
const VIEWS={dashboard,incidents,requests,changes,cmdb,kb,exceptions,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function keepFocus(id,setter){const q=$(id);q.oninput=()=>{setter(q.value);const p=q.selectionStart;render();const n=$(id);n.focus();n.setSelectionRange(p,p)}}
function bind(){if($('q'))keepFocus('q',x=>Q=x);if($('aq'))keepFocus('aq',x=>AQ=x);
 if($('ncreate'))$('ncreate').onclick=createIncident;if($('rcreate'))$('rcreate').onclick=createRequest;if($('ccreate'))$('ccreate').onclick=createChange;
 if($('export'))$('export').onclick=()=>{const csv=core.exportCsv();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='page-changes.csv';a.click();toast(csv.split('\n').length-1+' rows exported')};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
$('main').addEventListener('click',e=>{const t=e.target;
 const th=t.closest('th[data-sort]');if(th){const k=th.dataset.sk,c=th.dataset.sort;const cur=SORT[k]||{};SORT[k]={c,d:cur.c==c?-cur.d:1};render();return}
 const rv=t.closest('[data-rv]');if(rv){RV[rv.dataset.rk]=rv.dataset.rv;render();return}
 const hf=t.closest('[data-hf]');if(hf){HOLDF=hf.dataset.hf;render();return}
 const go=t.closest('[data-go]');if(go){e.preventDefault();VIEW=go.dataset.go;render();return}
 const kp=t.closest('[data-keep]'),ac=t.closest('[data-accept]');
 if(kp||ac){if(!isLive()){toast('Move the clock back to Live to resolve conflicts',true);return}const id=+(kp||ac).dataset[kp?'keep':'accept'];const r=core.resolveHold(id,kp?'keep':'accept',{me:ME,meName:name(ME)});
  toast(r.ok?(kp?'Kept the stored value; decision recorded':'Held value accepted and stored; decision recorded'):'Not resolved: '+r.why,!r.ok);refresh();return}
 const r=t.closest('[data-r]');if(r){openWs(r.dataset.r)}});
$('wsin').addEventListener('click',e=>{const r=e.target.closest('a[data-r]');if(r){e.preventDefault();openWs(r.dataset.r)}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});
window.rowappState=()=>S;window.rowappHolds=()=>DATA.holds;window.rowappGate=(entity,attr,value,meta)=>core.gate([{entity,attr,value}],ME,meta);window.rowappEval=(src,ent,ctx)=>ev(X(src),ent,ctx||S);
window.servicedesk={core,act,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
refresh();
