/* Deskline ITSM: the app-specific screens. All data and state live in the row store (rowcore.js); every change goes
   through core.commit(), so the dictionary, rules.csv and the kernel's holds decide it. Code-only logic: layout,
   which form fields each ticket kind shows, ticket numbering, the new-incident form. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'deskline-itsm-v1'});
const replayed=core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('deskline-me')||'person:priya'}catch(e){return'person:priya'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),RV='open',Q='',SORT={c:'priority',d:1},OPEN=null,HOLDF='',AQ='',KQ='',CQ='',KOPEN='';
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||e.title||e.short_description||id):(id||'')};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4500)}
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Deskline console ('+name(ME)+')',me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
const STATUS_PILL={'Closed':'p-ok','Resolved':'p-ok','Fulfilled':'p-ok','Completed':'p-ok','Approved':'p-blue','Scheduled':'p-blue','In progress':'p-amb','Implementing':'p-amb','On hold':'p-vio','Submitted':'p-vio','Rejected':'p-bad','Failed':'p-bad','New':'p-blue','Draft':''};
const PRI_PILL={P1:'p-bad',P2:'p-amb',P3:'p-blue',P4:''};
const pill=(s,cls)=>s?`<span class="pill ${cls??STATUS_PILL[s]??''}">${esc(s)}</span>`:'';
const priPill=p=>pill(p,PRI_PILL[p]);
const HEALTH={Healthy:'p-ok',Degraded:'p-amb',Critical:'p-bad'};

/* ---------- header and nav ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const staff=()=>people().filter(p=>p.role!='Requester');
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the service desk as it was believed at <b>${esc(when(T))}</b>. Everything is replayed from the store's two clocks; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('deskline-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};
const NAV=[['dashboard','Dashboard'],['incidents','Incidents'],['requests','Service requests'],['changes','Changes'],['cmdb','CMDB'],['kb','Knowledge base'],['exceptions','Exceptions & holds'],['audit','Audit trail'],['rules','Rules & dictionary']];
function nav(){const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const cnt={incidents:kind('incident').filter(i=>i.is_open==1).length,requests:kind('request').filter(r=>!['Closed','Rejected'].includes(r.status)).length,
  changes:kind('change').filter(c=>c.status=='Submitted').length,cmdb:kind('ci').filter(c=>c.health!='Healthy').length,exceptions:holds.length};
 $('nav').innerHTML='<h4>Service desk</h4>'+NAV.map(([id,l],i)=>(i==6?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- dashboard ---------- */
function trend(){return core.times().map(t=>{const c=core.stateAt(t);const i=Object.values(c.ents).filter(e=>e.kind=='incident'&&e.is_open==1);return{t,o:i.length,p1:i.filter(e=>e.priority=='P1').length}})}
function lineChart(pts){const W=560,H=170,L=30,B=22,R=10,Tp=10,n=Math.max(1,...pts.map(p=>p.o));const x=i=>L+(W-L-R)*(pts.length<2?.5:i/(pts.length-1)),y=v=>H-B-(H-B-Tp)*v/n;
 const path=k=>pts.map((p,i)=>(i?'L':'M')+x(i).toFixed(1)+','+y(p[k]).toFixed(1)).join('');
 return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Open incidents over recorded time">
 ${[0,.5,1].map(f=>`<line x1="${L}" x2="${W-R}" y1="${y(n*f)}" y2="${y(n*f)}" stroke="currentColor" opacity=".12"/><text x="${L-6}" y="${y(n*f)+4}" font-size="10" text-anchor="end" opacity=".6">${Math.round(n*f)}</text>`).join('')}
 <path d="${path('o')}" fill="none" stroke="var(--acc)" stroke-width="2.5"/><path d="${path('p1')}" fill="none" stroke="var(--warn)" stroke-width="2" stroke-dasharray="4 3"/>
 ${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.o)}" r="3" fill="var(--acc)"><title>${esc(when(p.t))}: ${p.o} open, ${p.p1} P1</title></circle>`).join('')}
 ${pts.map((p,i)=>i%3==0?`<text x="${x(i)}" y="${H-6}" font-size="10" text-anchor="middle" opacity=".6">${esc(p.t.slice(5,10))}</text>`:'').join('')}</svg>
 <div class="sub" style="margin:4px 0 0"><span style="color:var(--acc)">━</span> open incidents &nbsp; <span style="color:var(--warn)">┅</span> open P1. Each point is recomputed from the rows as they stood at that recorded time.</div>`}
function dashboard(){const inc=kind('incident'),open=inc.filter(i=>i.is_open==1),br=open.filter(i=>i.breached),un=open.filter(i=>i.status=='New'&&!i.assignee);
 const p1=open.filter(i=>i.priority=='P1'),chg=kind('change').filter(c=>c.status=='Submitted'),holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const pr=['P1','P2','P3','P4'].map(p=>[p,open.filter(i=>i.priority==p).length]);const mx=Math.max(1,...pr.map(x=>x[1]));
 const grp=kind('group').map(g=>({g,n:open.filter(i=>i.group==g.id).length,b:br.filter(i=>i.group==g.id).length}));
 const closed=inc.filter(i=>!i.is_open).length;
 return `<h1>Service desk dashboard</h1><p class="sub">${esc(APP.entity_name)} · today ${esc(DATA.today)} · SLA targets P1 ${esc(APP.sla_p1)}h, P2 ${esc(APP.sla_p2)}h, P3 ${esc(APP.sla_p3)}h, P4 ${esc(APP.sla_p4)}h (app.csv)</p>
 <div class="grid g4"><div class="card kpi"><div class="l">Open incidents</div><div class="v" id="k-open">${open.length}</div><div class="d">${closed} resolved or closed</div></div>
 <div class="card kpi"><div class="l">Open P1</div><div class="v" id="k-p1" style="color:var(--warn)">${p1.length}</div><div class="d">${p1.map(i=>esc(i.number)).join(', ')||'none'}</div></div>
 <div class="card kpi"><div class="l">SLA breached</div><div class="v" id="k-breach">${br.length}</div><div class="d">on-hold tickets pause the clock</div></div>
 <div class="card kpi"><div class="l">Unassigned</div><div class="v" id="k-unassigned">${un.length}</div><div class="d">${chg.length} changes awaiting approval · ${holds.length} held changes</div></div></div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Open incidents over time</h2>${lineChart(trend())}</div>
 <div class="card"><h2>Open by priority</h2><div class="hc">${pr.map(([p,n])=>`<i style="height:${Math.max(3,n/mx*100)}%;background:${p=='P1'?'var(--warn)':p=='P2'?'var(--amber)':p=='P3'?'var(--blue)':'var(--soft)'}" title="${p}: ${n}"></i>`).join('')}</div>
 <div class="hc" style="height:auto;margin-top:4px">${pr.map(([p,n])=>`<span style="flex:1;text-align:center;font-size:12px">${p}<br><b>${n}</b></span>`).join('')}</div></div></div>
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>Workload by group</h2><table><thead><tr><th>Group</th><th class="n">Open</th><th class="n">Breached</th></tr></thead><tbody>${grp.map(x=>`<tr><td>${esc(x.g.name)}</td><td class="n">${x.n}</td><td class="n">${x.b?pill(x.b,'p-bad'):0}</td></tr>`).join('')}</tbody></table></div>
 <div class="card"><h2>Needs attention</h2><table><tbody>${open.filter(i=>i.priority=='P1'||i.breached).sort((a,b)=>a.priority.localeCompare(b.priority)).slice(0,8).map(i=>`<tr class="click" data-r="${esc(i.id)}"><td>${esc(i.number)}</td><td>${esc(i.short_description)}</td><td>${priPill(i.priority)}</td><td>${i.breached?pill('breached','p-bad'):pill(i.status)}</td></tr>`).join('')||'<tr><td class="empty">Nothing urgent</td></tr>'}</tbody></table></div></div>`}

/* ---------- lists ---------- */
const slaText=i=>!i.is_open?'':i.status=='On hold'?'paused':i.breached?`<span style="color:var(--warn)">breached by ${Math.round((num(i.age_h)-num(i.sla_h))*10)/10}h</span>`:`${Math.round((num(i.sla_h)-num(i.age_h))*10)/10}h left`;
const COLS={
 incident:[['number','Number',i=>esc(i.number)],['short_description','Summary',i=>esc(i.short_description)],['priority','Priority',i=>priPill(i.priority)],['status','State',i=>pill(i.status)],['ci_name','CI',i=>esc(i.ci_name)],['assignee','Assigned to',i=>esc(name(i.assignee))||'<span class="sub">unassigned</span>'],['age_h','SLA',slaText]],
 request:[['number','Number',i=>esc(i.number)],['item','Item',i=>esc(i.item)],['cost','Cost',i=>esc(i.cost)],['status','State',i=>pill(i.status)],['caller','Requested by',i=>esc(name(i.caller))],['assignee','Assigned to',i=>esc(name(i.assignee))||'<span class="sub">unassigned</span>'],['approver','Approver',i=>esc(name(i.approver))]],
 change:[['number','Number',i=>esc(i.number)],['short_description','Summary',i=>esc(i.short_description)],['risk','Risk',i=>pill(i.risk,i.risk=='High'?'p-bad':i.risk=='Medium'?'p-amb':'')],['change_type','Type',i=>esc(i.change_type)],['status','State',i=>pill(i.status)],['ci_name','CI',i=>esc(i.ci_name)],['window_start','Window',i=>esc(i.window_start)]],
 ci:[['name','Name',i=>esc(i.name)],['ci_class','Class',i=>esc(i.ci_class)],['environment','Environment',i=>esc(i.environment)],['owner','Owner',i=>esc(name(i.owner))],['open_inc','Open incidents',i=>esc(i.open_inc)],['health','Health',i=>pill(i.health,HEALTH[i.health])]]};
function table(k,rows,id){const cols=COLS[k];const sc=SORT.c;
 const sv=(r,c)=>{const v=r[c]??'';return typeof v=='number'?v:/^-?\d+(\.\d+)?$/.test(v)?+v:String(v).toLowerCase()};
 rows=rows.slice().sort((a,b)=>{const x=sv(a,sc),y=sv(b,sc);return(x<y?-1:x>y?1:0)*SORT.d||String(a.number||a.name).localeCompare(String(b.number||b.name))});
 return `<div class="tbl"><table id="${id}"><thead><tr>${cols.map(c=>`<th data-sort="${c[0]}">${c[1]}${sc==c[0]?(SORT.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.id)}">${cols.map(c=>`<td>${c[2](r)}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="empty">Nothing matches</td></tr>`}</tbody></table></div>`}
const match=(e,q)=>!q||Object.values(e).some(v=>typeof v=='string'&&v.toLowerCase().includes(q.toLowerCase()))&&true;
const search=(e,q)=>!q||[e.number,e.short_description,e.item,e.name,e.ci_name,name(e.assignee),name(e.caller)].join(' ').toLowerCase().includes(q.toLowerCase());
function incidents(){const v=DATA.views.find(x=>x.id==RV)||DATA.views[0];const all=kind('incident');
 const rows=all.filter(e=>(!v.filter||ev(X(v.filter),e,S))&&search(e,Q));
 return `<h1>Incidents</h1><p class="sub">${all.length} incidents. Priority is computed from impact and urgency; SLA clocks run on computed age against app.csv targets. Saved views are rows in views.csv.</p>
 <div class="tabs">${DATA.views.map(x=>`<button data-rv="${x.id}" class="${RV==x.id?'on':''}">${esc(x.label)} ${all.filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search incidents" value="${esc(Q)}" style="width:260px" aria-label="Search"><button class="btn" id="newinc">New incident</button><span class="sub" id="rowcount">${rows.length} shown</span></div>${table('incident',rows,'itable')}`}
function requests(){const rows=kind('request').filter(e=>search(e,Q));
 return `<h1>Service requests</h1><p class="sub">Catalog requests. Items over ${esc(APP.approval_limit)} USD (app.csv) need an approver before work starts.</p><div class="tools"><input class="s" id="q" placeholder="Search requests" value="${esc(Q)}" style="width:260px" aria-label="Search"></div>${table('request',rows,'rtable')}`}
function changes(){const rows=kind('change').filter(e=>search(e,Q));
 return `<h1>Change management</h1><p class="sub">Normal, standard and emergency changes. Approval and scheduling are gated by rules (no self-approval, High risk needs a Change Manager, change freeze on a CI with a live P1).</p><div class="tools"><input class="s" id="q" placeholder="Search changes" value="${esc(Q)}" style="width:260px" aria-label="Search"></div>${table('change',rows,'ctable')}`}
function cmdb(){const rows=kind('ci').filter(e=>search(e,Q));SORT.c=COLS.ci.some(c=>c[0]==SORT.c)?SORT.c:'name';
 return `<h1>Configuration items</h1><p class="sub">Health is derived from open incidents linked to each CI ("affects" links, rows in the store).</p><div class="tools"><input class="s" id="q" placeholder="Search CIs" value="${esc(Q)}" style="width:260px" aria-label="Search"></div>${table('ci',rows,'cmtable')}`}
function kb(){const rows=kind('kb').filter(a=>!KQ||(a.title+' '+a.body).toLowerCase().includes(KQ.toLowerCase()));
 return `<h1>Knowledge base</h1><p class="sub">Articles agents can attach to tickets.</p><div class="tools"><input class="s" id="kq" placeholder="Search articles" value="${esc(KQ)}" style="width:300px" aria-label="Search knowledge"></div>
 <div class="grid">${rows.map(a=>`<div class="card"><h2>${esc(a.title)}</h2><p style="margin:0">${esc(a.body)}</p></div>`).join('')||'<div class="empty">No article matches</div>'}</div>`}

/* ---------- ticket workspace ---------- */
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':name(r.value)||r.value)} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></div>`}).join('')}
function holdsFor(id){const hs=DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits'));
 return hs.length?`<div class="card" style="border-color:var(--warn)"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr)} → '${esc(h.value)}': ${esc(h.reason)}<br><small>${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small></div>`).join('')}</div>`:''}
const nextStates=e=>[...new Set(DATA.rules.filter(r=>r.attr=='status'&&r.mode!='guard'&&r.from==e.status&&r.to!='*'&&(!r.requires||ev(X(r.requires),e,S))).map(r=>r.to))];
const opts=(list,cur,blank)=>(blank?`<option value="">${blank}</option>`:'')+list.map(x=>Array.isArray(x)?x:[x,x]).map(([v,l])=>`<option value="${esc(v)}" ${v==cur?'selected':''}>${esc(l)}</option>`).join('');
const dom=a=>core.allowed(a);
const FIELDS={
 incident:[['impact','Impact','sel',()=>dom('impact')],['urgency','Urgency','sel',()=>dom('urgency')],['category','Category','sel',()=>dom('category')],['group','Group','sel',()=>kind('group').map(g=>[g.id,g.name]),'(none)'],['assignee','Assigned to','sel',()=>staff().map(p=>[p.id,p.name]),'(unassigned)'],['hold_reason','On hold because','txt'],['cause','Root cause','txt'],['resolution_notes','Resolution notes','area']],
 request:[['group','Group','sel',()=>kind('group').map(g=>[g.id,g.name]),'(none)'],['assignee','Assigned to','sel',()=>staff().map(p=>[p.id,p.name]),'(unassigned)'],['approver','Approver','sel',()=>staff().map(p=>[p.id,p.name]),'(none)'],['hold_reason','On hold because','txt'],['resolution_notes','Delivery notes','area']],
 change:[['risk','Risk','sel',()=>dom('risk')],['change_type','Type','sel',()=>dom('change_type')],['backout_plan','Backout plan','area'],['window_start','Change window (YYYY-MM-DDTHH:MM)','txt'],['approver','Approver','sel',()=>staff().map(p=>[p.id,p.name]),'(none)'],['resolution_notes','Implementation result','area']]};
let DRAFT={};
function field(e,f){const [a,l,t,o,b]=f;const v=(DRAFT.id==e.id&&a in DRAFT.v)?DRAFT.v[a]:(e[a]??'');const dis=isLive()?'':'disabled';
 const inp=t=='sel'?`<select class="s" id="f-${a}" ${dis}>${opts(o(),v,b)}</select>`:t=='area'?`<textarea class="s" id="f-${a}" rows="2" style="width:100%" ${dis}>${esc(v)}</textarea>`:`<input class="s" id="f-${a}" value="${esc(v)}" style="width:100%" ${dis}>`;
 return `<dt><label for="f-${a}">${l}</label></dt><dd>${inp}</dd>`}
function related(e){if(e.kind=='ci'){const inc=(S.incoming[e.id+'|affects']||[]).map(i=>S.ents[i]).filter(Boolean);
  return `<div class="card"><h2>Linked tickets</h2><table><tbody>${inc.map(i=>`<tr class="click" data-r="${esc(i.id)}"><td>${esc(i.number)}</td><td>${esc(i.short_description)}</td><td>${pill(i.status)}</td></tr>`).join('')||'<tr><td class="empty">None</td></tr>'}</tbody></table></div>`}
 const kbs=kind('kb').filter(a=>e.category&&a.title.toLowerCase().split(/\W+/).some(w=>w.length>3&&(e.short_description||'').toLowerCase().includes(w))).slice(0,3);
 return kbs.length?`<div class="card"><h2>Suggested articles</h2>${kbs.map(a=>`<div><b>${esc(a.title)}</b><div class="sub">${esc(a.body)}</div></div>`).join('')}</div>`:''}
function comments(id){const cs=kind('comment').filter(c=>c.ticket==id).sort((a,b)=>a.id.localeCompare(b.id,undefined,{numeric:true}));
 return `<div class="card"><h2>Work notes</h2>${cs.map(c=>`<div class="comment"><b>${esc(name(c.author))}</b> <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<div class="sub">No notes yet.</div>'}
 ${isLive()?`<textarea class="s" id="cbody" rows="2" style="width:100%;margin-top:8px" placeholder="Add a work note" aria-label="Work note"></textarea><button class="btn sm" data-a="note" style="margin-top:6px">Add note</button>`:''}</div>`}
function ws(id){const e=S.ents[id];if(!e)return`<div class="wshead"><button class="x" data-a="close">×</button><h1>Not in the store at this time</h1></div>`;
 if(e.kind=='ci')return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1>${esc(e.name)}</h1><div class="sub">${esc(e.ci_class)} · ${esc(e.environment)} · owner ${esc(name(e.owner))} · ${pill(e.health,HEALTH[e.health])}</div></div><div class="wsbody one">${related(e)}<div class="card"><h2>History</h2><div class="hist">${hist(id)}</div></div></div>`;
 const f=FIELDS[e.kind]||[];const nx=nextStates(e);
 const sub=e.kind=='incident'?`${priPill(e.priority)} ${pill(e.status)} · ${esc(e.ci_name)} · caller ${esc(name(e.caller))} · opened ${esc(when(e.opened_at))} · ${slaText(e)}`:e.kind=='change'?`${pill(e.status)} · ${esc(e.ci_name)} · requested by ${esc(name(e.requested_by))}${e.ci_live_p1?' · '+pill('P1 open on this CI','p-bad'):''}`:`${pill(e.status)} · ${esc(e.item)} (${esc(e.cost)} USD) · requested by ${esc(name(e.caller))}`;
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1>${esc(e.number)} · ${esc(e.short_description)}</h1><div class="sub" id="wssub">${sub}</div></div>
 <div class="wsbody"><div><div class="card"><p style="margin:0 0 10px">${esc(e.description||'')}</p><dl class="fld">${f.map(x=>field(e,x)).join('')}</dl>
 ${isLive()?`<div class="row2"><button class="btn ghost" data-a="save">Save details</button>${nx.map(s=>`<button class="btn" data-st="${esc(s)}">${esc(s)}</button>`).join('')}${e.status=='Closed'||e.status=='Completed'||e.status=='Failed'?'<span class="sub">Final state</span>':''}</div>`:''}
 <div class="verdict ${DATA.holds.some(h=>h.entity==id)?'bad':'ok'}" id="verdict">${nx.length?'Next: '+nx.map(esc).join(', '):'No further transitions'}</div></div>${comments(id)}</div>
 <div>${holdsFor(id)}${related(e)}<div class="card"><h2>History</h2><p class="sub" style="margin:0 0 6px">Every value with its source and recorded time; struck-through values were replaced and archived.</p><div class="hist">${hist(id)}</div></div></div></div>`}
function drawWs(){if(!OPEN){$('ws').className='ws';return}$('wsin').innerHTML=ws(OPEN);$('ws').className='ws open'}
function openWs(id){if(DRAFT.id!=id)DRAFT={};OPEN=id;drawWs()}
function submit(e,rows,label){const d={};for(const x of rows)d[x.attr]=x.value;DRAFT={id:e.id,v:d};const r=act(rows,label);if(r&&!r.held.length&&!r.refused.length)DRAFT={};return r}
function formRows(e){const rows=[];for(const f of FIELDS[e.kind]||[]){const el=$('f-'+f[0]);if(!el)continue;const v=el.value.trim();if(v!==(e[f[0]]??''))rows.push({entity:e.id,attr:f[0],value:v})}return rows}
function wsAction(a,btn){const id=OPEN,e=S.ents[id];
 if(a=='close'){OPEN=null;drawWs();return}
 if(a=='save'){const rows=formRows(e);if(!rows.length){toast('No changes to save');return}submit(e,rows,'Details saved');return}
 if(a=='note'){const b=$('cbody').value.trim();if(!b)return;const n=Math.max(0,...kind('comment').map(c=>+c.id.split(':')[1]))+1;
  act(['kind','ticket','author','body'].map(k=>({entity:'comment:'+n,attr:k,value:{kind:'comment',ticket:id,author:ME,body:b}[k]})),'Note added');return}}
function transition(to){const e=S.ents[OPEN];const rows=formRows(e);rows.push({entity:e.id,attr:'status',value:to});const r=submit(e,rows,e.number+' to '+to);
 if(r&&r.held.length&&$('verdict')){$('verdict').className='verdict bad';$('verdict').textContent='Held: '+(r.held.find(h=>!h.why.startsWith('waits'))||r.held[0]).why}}

/* ---------- new incident ---------- */
function newInc(){const m=$('modal');$('modalbox').innerHTML=`<h2>New incident</h2><div class="form" style="grid-template-columns:1fr 1fr">
 <label style="grid-column:1/3">Short description<input class="s" id="n-desc"></label>
 <label>Category<select class="s" id="n-cat">${opts(dom('category'))}</select></label>
 <label>Caller<select class="s" id="n-caller">${opts(people().map(p=>[p.id,p.name]),ME)}</select></label>
 <label>Impact<select class="s" id="n-impact">${opts(dom('impact'),'Medium')}</select></label>
 <label>Urgency<select class="s" id="n-urg">${opts(dom('urgency'),'Medium')}</select></label>
 <label style="grid-column:1/3">Affected CI<select class="s" id="n-ci">${opts(kind('ci').map(c=>[c.id,c.name]),'','(none)')}</select></label></div>
 <div class="row2"><button class="btn" id="n-save">Create incident</button><button class="btn ghost" id="n-cancel">Cancel</button></div>`;m.className='modal open';
 $('n-cancel').onclick=()=>m.className='modal';
 $('n-save').onclick=()=>{const d=$('n-desc').value.trim();if(!d){toast('Enter a short description',true);return}
  const n=Math.max(1000,...kind('incident').map(i=>+i.id.split(':')[1]).filter(x=>x<9000))+1,id='inc:'+n;
  const v={kind:'incident',number:'INC'+String(n).padStart(7,'0'),short_description:d,category:$('n-cat').value,impact:$('n-impact').value,urgency:$('n-urg').value,caller:$('n-caller').value,opened_at:DATA.today+'T12:00',status:'New'};
  const rows=Object.entries(v).map(([a,x])=>({entity:id,attr:a,value:x}));const ci=$('n-ci').value;
  if(ci)rows.push(...[['from',id],['kind','affects'],['to',ci],['rule','set by new-incident form']].map(([a,x])=>({entity:'edge:'+id+'-affects',attr:a,value:x})));
  m.className='modal';const r=act(rows,'Incident INC'+String(n).padStart(7,'0')+' created');if(r&&!r.held.length&&!r.refused.length)openWs(id)}}

/* ---------- control views ---------- */
function exceptions(){const hs=DATA.holds.filter(h=>!T||h.held_at<=T);const codes=[...new Set(hs.map(h=>h.code))].sort();const show=hs.filter(h=>!HOLDF||h.code==HOLDF).sort((a,b)=>b.held_at.localeCompare(a.held_at));
 return `<h1>Exceptions &amp; holds</h1><p class="sub">Changes the gate would not store, each with its reason. Held rows never reached the store; nothing was lost or silently overwritten. Rows marked "waits" are the rest of a change held as one unit.</p>
 <div class="tabs"><button data-hf="" class="${HOLDF?'':'on'}">All ${hs.length}</button>${codes.map(c=>`<button data-hf="${c}" class="${HOLDF==c?'on':''}">${c} ${hs.filter(h=>h.code==c).length}</button>`).join('')}</div>
 <div class="tbl"><table id="holdtable"><thead><tr><th>Held at</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Reason</th><th>Source</th></tr></thead><tbody>
 ${show.map(h=>`<tr class="click" data-r="${esc(h.entity)}" style="${h.reason.startsWith('waits')?'opacity:.6':''}"><td>${esc(when(h.held_at))}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(S.ents[h.entity]?.number||name(h.entity))}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.reason)}</td><td class="sub">${esc(h.source||h.source_row)}</td></tr>`).join('')}</tbody></table></div>`}
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!AQ||(r.entity+' '+name(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">${DATA.store.length} rows in the store (${DATA.store.filter(r=>r.superseded_at).length} archived). ${replayed?replayed+' page changes replayed from this browser through the gate.':''}</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table id="audittable"><thead><tr><th>#</th><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Replaced at</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The app's business rules are these rows (pack CSVs). The page and the build run the same gate over them.</p>
 <div class="card"><h2>Workflow rules <span class="sub">rules.csv</span></h2><table><thead><tr><th>From</th><th>To</th><th>Type</th><th>Requires</th><th>Message when it fails</th></tr></thead><tbody>${DATA.rules.map(r=>`<tr><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-amb'):pill('path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>SLA targets and limits <span class="sub">app.csv</span></h2><table><tbody>${['sla_p1','sla_p2','sla_p3','sla_p4','approval_limit'].map(k=>`<tr><td><code>param('${k}')</code></td><td>${esc(APP[k])}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv: the gate</span></h2><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b></td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td class="sub">${esc(d.allowed)}</td><td class="sub">${esc(d.blank_meaning)}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields <span class="sub">computed.csv</span></h2><table><thead><tr><th>On</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>`}

/* ---------- render & events ---------- */
const VIEWS={dashboard,incidents,requests,changes,cmdb,kb,exceptions,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function keepFocus(id,set){const n=$(id);if(n)n.oninput=()=>{set(n.value);const p=n.selectionStart;render();const m=$(id);m.focus();m.setSelectionRange(p,p)}}
function bind(){keepFocus('q',v=>Q=v);keepFocus('aq',v=>AQ=v);keepFocus('kq',v=>KQ=v);
 if($('newinc'))$('newinc').onclick=newInc;
 if($('export'))$('export').onclick=()=>{const csv=core.exportCsv();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='page-changes.csv';a.click();toast(csv.split('\n').length-1+' rows exported')};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
$('main').addEventListener('click',e=>{const t=e.target;
 const th=t.closest('th[data-sort]');if(th){const c=th.dataset.sort;SORT={c,d:SORT.c==c?-SORT.d:1};render();return}
 const rv=t.closest('[data-rv]');if(rv){RV=rv.dataset.rv;render();return}
 const hf=t.closest('[data-hf]');if(hf){HOLDF=hf.dataset.hf;render();return}
 const r=t.closest('[data-r]');if(r){openWs(r.dataset.r)}});
$('wsin').addEventListener('click',e=>{const t=e.target;const st=t.closest('[data-st]');if(st){transition(st.dataset.st);return}
 const a=t.closest('[data-a]');if(a){wsAction(a.dataset.a,a);return}const r=t.closest('[data-r]');if(r){openWs(r.dataset.r)}});
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs()}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});
window.rowappState=()=>S;window.rowappGate=(entity,attr,value)=>core.gate([{entity,attr,value}],ME);window.deskline={core,act,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
refresh();
