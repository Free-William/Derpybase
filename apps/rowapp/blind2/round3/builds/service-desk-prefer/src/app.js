/* Deskline: the app-specific screens. All data and state live in the row store (rowcore.js); every change goes through
   core.commit(), so the dictionary, rules.csv and the kernel's holds decide it. This file only draws and wires. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'deskline-v1'});
core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('deskline-me')||'person:jonah'}catch(e){return'person:jonah'}})();
let KEEP=false,T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),RVIEW={},Q='',SORT={c:null,d:1},OPEN=null,CREATE=null,HQ='',AQ='';
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const when=t=>t?String(t).replace('T',' ').replace('Z',''):'';
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Deskline page ('+name(ME)+')',me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 KEEP=!!(r.refused.length||r.held.length);refresh();KEEP=false;return r}
const GOOD=['Resolved','Closed','Published','Approved','Scheduled','In service','Successful','Met','On track'],BLUE=['New','Draft'],AMB=['In progress','Implementing','Investigating','At risk'],
 VIO=['On hold','Awaiting approval','Maintenance','Known error','Review','Paused'],BAD=['Rejected','Cancelled','Rolled back','Retired','Breached','P1','Overdue'];
const pill=(s,cls)=>s===''||s==null?'':`<span class="pill ${cls??(GOOD.includes(s)?'p-ok':BLUE.includes(s)?'p-blue':AMB.includes(s)||s=='P2'?'p-amb':VIO.includes(s)?'p-vio':BAD.includes(s)?'p-bad':s=='P3'?'p-blue':'')}">${esc(s)}</span>`;

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const staff=()=>people().filter(p=>p.role!='Employee');
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the desk as it was believed at <b>${esc(when(T))}</b>. Statuses, SLAs and holds are replayed from the store's two clocks; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('deskline-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};

/* ---------- kinds: columns, fields, flow ---------- */
const KINDS={
 incidents:{k:'incident',title:'Incidents',one:'incident',cols:[['number','Number'],['name','Short description'],['priority','Priority'],['status','Status'],['ci_name','Service / CI'],['requester_name','Caller'],['assignee_name','Assigned to'],['sla_state','SLA'],['age_hours','Age (h)','n']],
  flow:['New','In progress','Resolved','Closed'],
  fields:[['requester','Caller','person'],['category','Category','code'],['impact','Impact (1 high)','code'],['urgency','Urgency (1 high)','code'],['ci','Affected CI','ci'],['problem','Problem','problem'],['assignment_group','Assignment group','group'],['assigned_to','Assigned to','staff'],['hold_reason','Hold reason','code'],['resolution_code','Resolution code','code'],['resolution_notes','Resolution notes','area'],['reopen_reason','Reopen reason','text']]},
 requests:{k:'request',title:'Service requests',one:'request',cols:[['number','Number'],['name','Request'],['status','Status'],['requester_name','Requested by'],['assignee_name','Assigned to'],['due','Due'],['overdue','']],
  flow:['New','Awaiting approval','Approved','In progress','Resolved','Closed'],
  fields:[['requester','Requested by','person'],['category','Category','code'],['approval_required','Needs approval','code'],['approved_by','Approved by','person'],['due','Due','date'],['assignment_group','Assignment group','group'],['assigned_to','Assigned to','staff'],['hold_reason','Hold reason','code'],['resolution_code','Resolution code','code'],['resolution_notes','Resolution notes','area'],['reopen_reason','Reopen reason','text']]},
 changes:{k:'change',title:'Changes',one:'change',cols:[['number','Number'],['name','Change'],['change_type','Type'],['risk','Risk'],['status','Status'],['ci_name','CI'],['planned_start','Window start'],['window_days','Days','n']],
  flow:['Draft','Awaiting approval','Scheduled','Implementing','Review','Closed'],
  fields:[['requester','Requested by','staff'],['change_type','Type','code'],['risk','Risk','code'],['ci','Affected CI','ci'],['planned_start','Window start','date'],['planned_end','Window end','date'],['plan','Plan','area'],['backout_plan','Back-out plan','area'],['approved_by','Approved by','staff'],['implementer','Implementer','staff'],['close_code','Outcome','code'],['close_notes','Outcome notes','area']]},
 problems:{k:'problem',title:'Problems',one:'problem',cols:[['number','Number'],['name','Problem'],['status','Status'],['assignee_name','Owner'],['linked','Incidents','n'],['linked_open','Still open','n']],
  flow:['Investigating','Known error','Resolved','Closed'],
  fields:[['assignment_group','Assignment group','group'],['assigned_to','Owner','staff'],['root_cause','Root cause','area'],['workaround','Workaround','area'],['permanent_fix','Permanent fix','area']]},
 kb:{k:'kb',title:'Knowledge base',one:'article',cols:[['number','Article'],['name','Title'],['status','Status'],['author_name','Author'],['category','Category']],
  flow:['Draft','Published','Retired'],fields:[['author','Author','staff'],['reviewed_by','Reviewed by','staff'],['body','Article text','area']]},
 cmdb:{k:'ci',title:'Configuration items',one:'configuration item',cols:[['name','Configuration item'],['ci_type','Type'],['criticality','Tier'],['status','Status'],['owner_name','Owner'],['open_tickets','Open tickets','n'],['ticket_count','All tickets','n']],
  flow:['In service','Maintenance','Retired'],fields:[['owner','Owner','staff'],['criticality','Tier','code']]}};
const NAV=[['dashboard','Service desk home'],['incidents','Incidents'],['requests','Service requests'],['changes','Changes'],['problems','Problems'],['kb','Knowledge base'],['cmdb','Configuration items'],['holds','Held changes'],['audit','Audit trail'],['rules','Rules & dictionary']];
function nav(){const cnt={incidents:kind('incident').filter(e=>e.is_open==1).length,requests:kind('request').filter(e=>e.is_open==1).length,changes:kind('change').filter(e=>e.is_open==1).length,
  problems:kind('problem').filter(e=>e.is_open==1).length,holds:DATA.holds.filter(h=>!T||h.held_at<=T).length};
 $('nav').innerHTML='<h4>Work</h4>'+NAV.map(([id,l],i)=>(i==5?'<h4>Knowledge and assets</h4>':i==7?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='holds'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;Q='';SORT={c:null,d:1};OPEN=null;CREATE=null;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- dashboard ---------- */
function trend(){return core.times().map(t=>{const c=core.stateAt(t);const r=Object.values(c.ents).filter(e=>e.kind=='incident');return{t,o:r.filter(e=>e.is_open==1).length,n:r.length}})}
function lineChart(pts){const W=560,H=180,L=34,B=24,R=10,Tp=10,mx=Math.max(4,...pts.map(p=>p.o));const x=i=>L+(W-L-R)*(pts.length<2?.5:i/(pts.length-1)),y=v=>H-B-(H-B-Tp)*v/mx;
 const cur=T==null?pts.length-1:pts.findIndex(p=>p.t==T);
 return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Open incidents over recorded time">
 ${[0,.5,1].map(f=>`<line x1="${L}" x2="${W-R}" y1="${y(mx*f)}" y2="${y(mx*f)}" stroke="currentColor" opacity=".12"/><text x="${L-6}" y="${y(mx*f)+4}" font-size="10" text-anchor="end" opacity=".6">${Math.round(mx*f)}</text>`).join('')}
 <path d="${pts.map((p,i)=>(i?'L':'M')+x(i).toFixed(1)+','+y(p.o).toFixed(1)).join('')}" fill="none" stroke="var(--acc)" stroke-width="2.5"/>
 ${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.o)}" r="${i==cur?5:2.5}" fill="var(--acc)"><title>${esc(when(p.t))}: ${p.o} open of ${p.n} raised</title></circle>`).join('')}
 ${pts.map((p,i)=>i%3==0?`<text x="${x(i)}" y="${H-6}" font-size="10" text-anchor="middle" opacity=".6">${esc(p.t.slice(5,10))}</text>`:'').join('')}</svg>
 <div class="sub" style="margin:4px 0 0">Open incidents at each recorded moment, recomputed from the rows as they stood then.</div>`}
const barRow=(l,n,max,col)=>`<tr><td>${l}</td><td class="n">${n}</td><td style="width:50%"><div class="bar"><i style="width:${max?n/max*100:0}%;background:${col}"></i></div></td></tr>`;
function dashboard(){const inc=kind('incident'),open=inc.filter(e=>e.is_open==1),reqs=kind('request'),chg=kind('change');
 const p12=open.filter(e=>e.priority=='P1'||e.priority=='P2'),br=open.filter(e=>e.sla_state=='Breached'),un=open.filter(e=>e.unassigned==1);
 const appr=reqs.filter(e=>e.status=='Awaiting approval').length+chg.filter(e=>e.status=='Awaiting approval').length;
 const risk=open.filter(e=>e.sla_state=='Breached'||e.sla_state=='At risk').sort((a,b)=>String(a.priority).localeCompare(b.priority));
 const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const cats={};for(const e of open)cats[e.category]=(cats[e.category]||0)+1;const cm=Math.max(1,...Object.values(cats));
 const cis=kind('ci').filter(c=>c.open_tickets>0).sort((a,b)=>b.open_tickets-a.open_tickets).slice(0,6);
 return `<h1>Service desk home</h1><p class="sub">${esc(APP.entity_name)} · today ${esc(when(DATA.today))} · SLA targets P1 ${APP.sla_p1}h, P2 ${APP.sla_p2}h, P3 ${APP.sla_p3}h, P4 ${APP.sla_p4}h (set in app.csv)</p>
 <div class="grid g4">
 <div class="card kpi"><div class="l">Open incidents</div><div class="v" id="k-open">${open.length}</div><div class="d">${inc.length} raised in total</div></div>
 <div class="card kpi"><div class="l">P1 and P2 open</div><div class="v" id="k-p12" style="color:${p12.length?'var(--warn)':'inherit'}">${p12.length}</div><div class="d">${open.filter(e=>e.priority=='P1').length} P1 · ${open.filter(e=>e.priority=='P2').length} P2</div></div>
 <div class="card kpi"><div class="l">SLA breached</div><div class="v" id="k-breach" style="color:${br.length?'var(--warn)':'inherit'}">${br.length}</div><div class="d">${risk.length-br.length} more at risk</div></div>
 <div class="card kpi"><div class="l">Unassigned</div><div class="v" id="k-unassigned">${un.length}</div><div class="d">${appr} request or change awaiting approval</div></div>
 </div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Open incidents over recorded time</h2>${lineChart(trend())}</div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">
  ${risk.slice(0,7).map(e=>`<li data-r="${esc(e.id)}" style="cursor:pointer">${pill(e.sla_state)} ${pill(e.priority)} <b>${esc(e.number)}</b> ${esc(e.name)}</li>`).join('')}
  ${un.filter(e=>!risk.includes(e)).slice(0,3).map(e=>`<li data-r="${esc(e.id)}" style="cursor:pointer">${pill('Unassigned','')} <b>${esc(e.number)}</b> ${esc(e.name)}</li>`).join('')}
  <li><a href="#holds" data-go="holds">${holds.length} change${holds.length==1?'':'s'} held at the gate</a></li></ul></div></div>
 <div class="grid g2" style="margin-top:14px">
 <div class="card"><h2>Open incidents by priority and category</h2><table><tbody>
  ${['P1','P2','P3','P4'].map(p=>barRow(pill(p),open.filter(e=>e.priority==p).length,open.length,p=='P1'?'var(--warn)':p=='P2'?'var(--amber)':'var(--blue)')).join('')}
  </tbody></table><h3>By category</h3><table><tbody>${Object.entries(cats).sort().map(([c,n])=>barRow(esc(c),n,cm,'var(--acc)')).join('')}</tbody></table></div>
 <div class="card"><h2>Services with the most open tickets</h2><table><thead><tr><th>Configuration item</th><th>Tier</th><th class="n">Open</th></tr></thead><tbody>
  ${cis.map(c=>`<tr class="click" data-r="${esc(c.id)}"><td>${esc(c.name)}</td><td>${esc(c.criticality)}</td><td class="n">${c.open_tickets}</td></tr>`).join('')}</tbody></table>
 <h3>Recent activity</h3><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&['status','assigned_to','approved_by'].includes(r.attr)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,7).map(r=>`<li><b>${esc(name(r.entity))}</b> ${esc(r.attr.replace(/_/g,' '))} to ${esc(r.attr=='status'?r.value:name(r.value))} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

/* ---------- lists ---------- */
function list(nid){const K=KINDS[nid],vs=DATA.views.filter(v=>v.entity_kind==K.k);const v=vs.find(x=>x.id==RVIEW[nid])||vs[0];RVIEW[nid]=v.id;
 const base=kind(K.k);
 let rows=base.filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(e=>!Q||[e.number,e.name,e.status,e.ci_name,e.requester_name,e.assignee_name,e.category,e.owner_name,e.author_name].join(' ').toLowerCase().includes(Q.toLowerCase()));
 const sc=SORT.c==null?v.sort:SORT.c;
 rows.sort((a,b)=>{const x=a[sc],y=b[sc];return(typeof x=='number'&&typeof y=='number'?x-y:String(x??'').localeCompare(String(y??''),undefined,{numeric:true}))*SORT.d});
 const cell=(e,c)=>{const x=e[c];return c=='number'?`<b>${esc(x)}</b>`:['status','priority','sla_state','overdue'].includes(c)?pill(x):c=='criticality'?pill(x,x=='Tier 1'?'p-bad':x=='Tier 2'?'p-amb':''):c=='assignee_name'&&!x&&e.is_open==1?'<span class="sub">unassigned</span>':esc(x)};
 return `<h1>${K.title}</h1><p class="sub">${base.length} records. Saved views are rows in views.csv; their filters use the same expression language as the rules.</p>
 <div class="tabs">${vs.map(x=>`<button data-rv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${base.filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</span></button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search ${K.title.toLowerCase()}" value="${esc(Q)}" aria-label="Search" style="width:280px"><span class="sub">${rows.length} shown</span><span class="sp" style="flex:1"></span>
 ${K.k=='ci'?'':`<button class="btn" data-a="new" ${isLive()?'':'disabled'}>New ${K.one}</button>`}</div>
 <div class="tbl"><table id="rtable"><thead><tr>${K.cols.map(([c,l,n])=>`<th class="${n||''}" data-sort="${c}">${l}${SORT.c==c?(SORT.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}">${K.cols.map(([c,l,n])=>`<td class="${n||''}">${cell(e,c)}</td>`).join('')}</tr>`).join('')||'<tr><td colspan="9" class="empty">Nothing matches.</td></tr>'}</tbody></table></div>`}
document.addEventListener('click',ev0=>{const t=ev0.target;
 const rv=t.closest('[data-rv]');if(rv){RVIEW[VIEW]=rv.dataset.rv;SORT={c:null,d:1};render();return}
 const th=t.closest('th[data-sort]');if(th){const c=th.dataset.sort;SORT=SORT.c==c?{c,d:-SORT.d}:{c,d:1};render();return}
 const go=t.closest('[data-go]');if(go){ev0.preventDefault();VIEW=go.dataset.go;render();return}
 const r=t.closest('[data-r]');if(r&&!t.closest('#ws')){OPEN=r.dataset.r;CREATE=null;render();return}
 const r2=t.closest('#ws [data-r]');if(r2){OPEN=r2.dataset.r;render();return}
 const a=t.closest('[data-a]');if(a)action(a.dataset.a,a)});
document.addEventListener('input',e=>{if(e.target.id=='q'){Q=e.target.value;const p=e.target.selectionStart;render();const q=$('q');q.focus();q.setSelectionRange(p,p)}
 if(e.target.id=='hq'){HQ=e.target.value;const p=e.target.selectionStart;render();const q=$('hq');q.focus();q.setSelectionRange(p,p)}
 if(e.target.id=='aq'){AQ=e.target.value;const p=e.target.selectionStart;render();const q=$('aq');q.focus();q.setSelectionRange(p,p)}});

/* ---------- record drawer ---------- */
const navOf=k=>Object.keys(KINDS).find(n=>KINDS[n].k==k);
function widget(e,[attr,label,type],live,pre='f_'){
 const id=pre+attr,v=e?(e[attr]??''):'',dis=live?'':'disabled';
 const opts=(list,sel,blank=true)=>(blank?'<option value=""></option>':'')+list.map(([val,l])=>`<option value="${esc(val)}" ${val==sel?'selected':''}>${esc(l)}</option>`).join('');
 let h;
 if(type=='code')h=`<select id="${id}" class="s" ${dis}>${opts(core.allowed(attr).map(x=>[x,x]),v)}</select>`;
 else if(type=='person')h=`<select id="${id}" class="s" ${dis}>${opts(people().map(p=>[p.id,p.name]),v)}</select>`;
 else if(type=='staff')h=`<select id="${id}" class="s" ${dis}>${opts(staff().map(p=>[p.id,p.name+' ('+name(p.team)+')']),v)}</select>`;
 else if(type=='group')h=`<select id="${id}" class="s" ${dis}>${opts(kind('group').map(g=>[g.id,g.name]),v)}</select>`;
 else if(type=='ci')h=`<select id="${id}" class="s" ${dis}>${opts(kind('ci').sort((a,b)=>a.name.localeCompare(b.name)).map(c=>[c.id,c.name]),v)}</select>`;
 else if(type=='problem')h=`<select id="${id}" class="s" ${dis}>${opts(kind('problem').map(c=>[c.id,c.number+' '+c.name]),v)}</select>`;
 else if(type=='area')h=`<textarea id="${id}" class="s" rows="2" ${dis}>${esc(v)}</textarea>`;
 else if(type=='date')h=`<input id="${id}" class="s" type="date" value="${esc(v)}" ${dis}>`;
 else h=`<input id="${id}" class="s" value="${esc(v)}" ${dis}>`;
 return `<label style="${type=='area'?'grid-column:1/-1':''}">${label}${h}</label>`}
function flowBar(K,e){const i=K.flow.indexOf(e.status);return `<div class="steps">${K.flow.map((s,j)=>`<div class="${j<i?'done':j==i?'cur done':''}">${s}</div>`).join('')}</div>`+(i<0?`<div>${pill(e.status)}</div>`:'')}
function nextStates(e){const out=[];for(const r of DATA.rules)if(r.attr=='status'&&r.mode!='guard'&&r.from==e.status&&r.to!='*'&&(!r.requires||ev(X(r.requires),e,S))&&!out.includes(r.to))out.push(r.to);return out}
function collect(e,K){const rows=[];
 for(const f of K.fields){const el=$('f_'+f[0]);if(!el||el.disabled)continue;const v=el.value,old=e[f[0]]??'';
  if(v===old)continue;
  if(f[2]=='ci'||f[2]=='problem'){const lk=f[2]=='ci'?'affects':'child_of',eid='edge:'+e.id+(f[2]=='ci'?':ci':':prob');if(!v)continue;
   if(!S.edges[eid])for(const[a,x]of[['from',e.id],['kind',lk]])rows.push({entity:eid,attr:a,value:x});
   rows.push({entity:eid,attr:'to',value:v});if(!S.edges[eid])rows.push({entity:eid,attr:'rule',value:'set on the page'});continue}
  rows.push({entity:e.id,attr:f[0],value:v})}
 return rows}
function record(){const e=S.ents[OPEN];if(!e)return'';const nid=navOf(e.kind),K=KINDS[nid],live=isLive(),open=e.is_open!=0&&e.status!='Retired';
 const cs=kind('comment').filter(c=>S.outgoing[c.id]?.some(l=>l.kind=='on'&&l.to==e.id)).sort((a,b)=>String(b._meta.body.learned_at).localeCompare(a._meta.body.learned_at));
 const linked=e.kind=='problem'?(S.incoming[e.id+'|child_of']||[]):e.kind=='ci'?(S.incoming[e.id+'|affects']||[]):[];
 const hist=DATA.store.filter(r=>r.entity==e.id&&(!T||r.learned_at<=T)).sort((a,b)=>b.id-a.id).slice(0,40);
 const holds=DATA.holds.filter(h=>h.entity==e.id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits'));
 const ns=nextStates(e);
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h2 style="margin:0">${esc(e.number||e.name)} ${pill(e.status)} ${e.priority?pill(e.priority):''} ${e.sla_state?pill(e.sla_state):''}</h2>
  <div class="sub" style="margin:2px 0 0">${esc(e.name)}</div>${flowBar(K,e)}</div>
 <div class="wsbody"><div><div class="card"><h3 style="margin-top:0">Details</h3><div class="form" id="fields">${K.fields.map(f=>widget(e,f,live&&open)).join('')}</div>
  <div class="tools" style="margin-top:12px">${open&&live?`<button class="btn ghost" data-a="save">Save fields</button>`:''}
  ${open&&live&&['incident','request','problem'].includes(e.kind)?`<button class="btn ghost" data-a="takeit">Assign to me</button>`:''}
  ${live?ns.map(s=>`<button class="btn" data-to="${esc(s)}" data-a="move">Move to ${esc(s)}</button>`).join(''):''}</div>
  <div id="verdict" class="verdict ${holds.length?'bad':'ok'}" style="display:${holds.length?'block':'none'}">${holds.length?'Held earlier: '+esc(holds[holds.length-1].reason):''}</div></div>
  ${e.description?`<div class="card" style="margin-top:14px"><h3 style="margin-top:0">Description</h3>${esc(e.description)}</div>`:''}
  ${linked.length?`<div class="card" style="margin-top:14px"><h3 style="margin-top:0">${e.kind=='ci'?'Tickets on this item':'Linked incidents'}</h3><table><tbody>${linked.map(id=>S.ents[id]).filter(Boolean).map(x=>`<tr class="click" data-r="${esc(x.id)}"><td><b>${esc(x.number)}</b></td><td>${esc(x.name)}</td><td>${pill(x.status)}</td></tr>`).join('')}</tbody></table></div>`:''}</div>
 <div><div class="card"><h3 style="margin-top:0">Work notes</h3>
  ${cs.map(c=>`<div class="comment"><b>${esc(name(c.created_by))}</b> ${pill(c.visibility,c.visibility=='Internal'?'p-vio':'')} <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<div class="sub">No notes yet.</div>'}
  ${live&&e.kind!='ci'&&e.kind!='kb'?`<textarea id="cbody" class="s" rows="2" placeholder="Add a work note" style="width:100%;margin-top:6px"></textarea><div class="tools" style="margin-top:6px"><select id="cvis" class="s"><option>Public</option><option>Internal</option></select><button class="btn sm" data-a="comment">Add note</button></div>`:''}</div>
  <div class="card" style="margin-top:14px"><h3 style="margin-top:0">History</h3><div class="hist">${hist.map(r=>`<div class="${r.superseded_at?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}${r.approval=='proposed'?' · proposed':''}</span></div>`).join('')}</div></div></div></div>`}
const NEWF={
 incident:[['requester','Caller','person'],['category','Category','code'],['impact','Impact (1 high)','code'],['urgency','Urgency (1 high)','code'],['ci','Affected CI','ci'],['contact_type','Contact type','code'],['description','Description','area']],
 request:[['requester','Requested by','person'],['category','Category','code'],['approval_required','Needs approval','code'],['due','Due','date'],['ci','Related CI','ci'],['description','Details','area']],
 change:[['requester','Requested by','staff'],['change_type','Type','code'],['risk','Risk','code'],['ci','Affected CI','ci'],['planned_start','Window start','date'],['planned_end','Window end','date'],['plan','Plan','area'],['backout_plan','Back-out plan','area']],
 problem:[['category','Category','code'],['assignment_group','Assignment group','group'],['description','Description','area']],
 kb:[['author','Author','staff'],['body','Article text','area'],['category','Category','code']]};
const START={incident:'New',request:'New',change:'Draft',problem:'Investigating',kb:'Draft'};
const BLANKS={incident:['assigned_to','assignment_group','hold_reason','resolution_code','resolution_notes','resolved_at','reopen_reason','closed_by'],
 request:['approved_by','assigned_to','assignment_group','hold_reason','resolution_code','resolution_notes','resolved_at','reopen_reason','closed_by'],
 change:['implementer','approved_by','close_code','close_notes'],problem:['assigned_to','root_cause','workaround','permanent_fix','closed_by'],kb:['reviewed_by']};
function creator(){const k=CREATE;const K=KINDS[navOf(k)];
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h2 style="margin:0">New ${esc(K.one)}</h2><div class="sub">Starts as ${START[k]}. The gate checks it like any other change.</div></div>
 <div class="wsbody" style="grid-template-columns:1fr"><div class="card"><div class="form"><label style="grid-column:1/-1">${k=='kb'?'Title':'Short description'}<input id="n_name" class="s"></label>
 ${NEWF[k].map(f=>widget(null,f,true,'n_')).join('')}</div><div class="tools" style="margin-top:12px"><button class="btn" data-a="create">Create ${esc(K.one)}</button></div></div></div>`}
function create(){const k=CREATE;const v=id=>($('n_'+id)||{}).value||'';
 if(!v('name').trim()){toast('Add a short description first',true);return}
 const ex=kind(k).map(e=>e.number).sort();const m=/^(\D+)(\d+)$/.exec(ex[ex.length-1]);const mx=Math.max(...kind(k).map(e=>+(/\d+$/.exec(e.number)||[0])[0]));
 const num=m[1]+String(mx+1).padStart(m[2].length,'0'),id=k+':'+num,rows=[];const add=(a,x)=>rows.push({entity:id,attr:a,value:x});
 add('kind',k);add('name',v('name').trim());add('number',num);add('status',START[k]);add('opened_at',DATA.today.slice(0,16));
 for(const f of NEWF[k]){if(f[2]=='ci'){if(v('ci'))for(const[a,x]of[['from',id],['kind','affects'],['to',v('ci')],['rule','set on the page']])rows.push({entity:'edge:'+id+':ci',attr:a,value:x});continue}
  if(v(f[0]))add(f[0],v(f[0]))}
 if(k=='incident'||k=='request'){if(!v('requester'))add('requester',ME)}
 for(const b of BLANKS[k])if(!rows.some(r=>r.attr==b))add(b,'');
 const r=act(rows,'Created '+num);if(r&&!r.refused.length&&!r.held.length){CREATE=null;OPEN=id;VIEW=navOf(k);render()}}
function action(a,el){
 if(a=='close'){OPEN=null;CREATE=null;render();return}
 if(a=='new'){CREATE=KINDS[VIEW].k;OPEN=null;render();return}
 if(a=='create'){create();return}
 const e=S.ents[OPEN];if(!e)return;const K=KINDS[navOf(e.kind)];
 if(a=='save'){const rows=collect(e,K);if(!rows.length){toast('Nothing changed');return}act(rows,'Saved '+e.number);verdict();return}
 if(a=='takeit'){const me=S.ents[ME];act([{entity:e.id,attr:'assignment_group',value:me.team||''},{entity:e.id,attr:'assigned_to',value:ME}],'Assigned to '+me.name);verdict();return}
 if(a=='move'){const to=el.dataset.to,rows=collect(e,K),has=x=>rows.some(r=>r.entity==e.id&&r.attr==x);
  if(to=='Resolved'&&!has('resolved_at'))rows.push({entity:e.id,attr:'resolved_at',value:DATA.today.slice(0,16)});
  if((to=='Approved'||to=='Scheduled')&&!has('approved_by'))rows.push({entity:e.id,attr:'approved_by',value:ME});
  if(to=='Closed'&&e.kind!='change'&&!has('closed_by'))rows.push({entity:e.id,attr:'closed_by',value:ME});
  rows.push({entity:e.id,attr:'status',value:to});const r=act(rows,e.number+' to '+to);verdict(r);return}
 if(a=='comment'){const b=$('cbody').value.trim();if(!b){toast('Write the note first',true);return}
  const n=Math.max(0,...kind('comment').map(c=>+c.id.replace(/\D/g,'')))+1,cid='comment:C'+String(n).padStart(3,'0');
  act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'created_by',value:ME},{entity:cid,attr:'visibility',value:$('cvis').value},
   ...[['from',cid],['kind','on'],['to',e.id],['rule','work note']].map(([x,y])=>({entity:'edge:'+cid+':on',attr:x,value:y}))],'Note added')}}
function verdict(r){const v=$('verdict');if(!v)return;const h=r&&r.held&&r.held.find(h=>!h.why.startsWith('waits'));
 if(h){v.style.display='block';v.className='verdict bad';v.textContent='Held at the gate: '+h.why}}

/* ---------- control screens ---------- */
function holds(){const hs=DATA.holds.filter(h=>(!T||h.held_at<=T)&&(!HQ||(h.entity+' '+name(h.entity)+' '+h.reason+' '+h.code).toLowerCase().includes(HQ.toLowerCase())));
 const prim=DATA.holds.filter(h=>!h.reason.startsWith('waits')).length;
 return `<h1>Held changes</h1><p class="sub">Changes the gate refused to store, with the rule that stopped them. Nothing here reached the records. ${prim} primary holds; the rest wait with their record.</p>
 <div class="tools"><input class="s" id="hq" placeholder="Filter by record, code or reason" value="${esc(HQ)}" style="width:300px" aria-label="Filter holds"><span class="sub">${hs.length} shown</span></div>
 <div class="tbl"><table id="htable"><thead><tr><th>Record</th><th>Attribute</th><th>Value</th><th>Code</th><th>Why it was held</th><th>When</th></tr></thead><tbody>
 ${hs.map(h=>`<tr class="click" data-r="${esc(h.entity)}"><td><b>${esc(name(h.entity))}</b></td><td>${esc(h.attr)}</td><td>${esc(h.value||'(blank)')}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(h.reason)}</td><td class="sub">${esc(when(h.held_at))}</td></tr>`).join('')}</tbody></table></div>`}
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!AQ||(r.entity+' '+name(r.entity)+' '+r.attr+' '+r.source+' '+r.value).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">Every stored value with its source, origin, approval and the time it was learned. Replaced values stay, struck through.</p>
 <div class="tools"><input class="s" id="aq" placeholder="Search record, attribute, source" value="${esc(AQ)}" style="width:300px" aria-label="Search audit"><span class="sub">latest ${rows.length}</span></div>
 <div class="tbl"><table id="atable"><thead><tr><th>Record</th><th>Attribute</th><th>Value</th><th>Source</th><th>Origin</th><th>Learned</th></tr></thead><tbody>
 ${rows.map(r=>`<tr style="${r.superseded_at?'opacity:.6;text-decoration:line-through':''}"><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td class="sub">${esc(when(r.learned_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){const st=DATA.rules.filter(r=>r.attr=='status'),other=DATA.rules.filter(r=>r.attr!='status');
 const row=r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-vio'):pill('path','')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`;
 return `<h1>Rules & dictionary</h1><p class="sub">The whole business logic is these CSV rows: ${DATA.dictionary.length} dictionary terms, ${DATA.rules.length} rules, ${DATA.computed.length} computed fields, ${DATA.views.length} saved views. Edit a row, rebuild, and the app changes.</p>
 <h2>Workflow rules (a path lists a legal move; a guard must also hold)</h2><div class="tbl"><table id="rtable-rules"><thead><tr><th>Attr</th><th>From</th><th>To</th><th>Type</th><th>Requires</th><th>Message</th></tr></thead><tbody>${st.concat(other).map(row).join('')}</tbody></table></div>
 <h2 style="margin-top:18px">Computed fields</h2><div class="tbl"><table><thead><tr><th>Kind</th><th>Name</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.name)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>
 <h2 style="margin-top:18px">Dictionary</h2><div class="tbl"><table id="dtable"><thead><tr><th>Attr</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th><th>Owner</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td class="sub">${esc(d.allowed)}</td><td class="sub">${esc(d.blank_meaning)}</td><td>${esc(d.owner)}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- render ---------- */
function render(){S=S||core.stateAt(T,ME);S=core.stateAt(T,ME);header();nav();
 const main=KINDS[VIEW]?list(VIEW):VIEW=='holds'?holds():VIEW=='audit'?audit():VIEW=='rules'?rules():dashboard();
 $('main').innerHTML=main;
 const ws=$('ws');if(CREATE){$('wsin').innerHTML=creator();ws.className='ws open'}else if(KEEP&&OPEN){ws.className='ws open'}else if(OPEN&&S.ents[OPEN]){const sc=$('wsin').scrollTop;$('wsin').innerHTML=record();ws.className='ws open';$('wsin').scrollTop=sc}else ws.className='ws'}
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&(OPEN||CREATE)){OPEN=null;CREATE=null;render()}});
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;CREATE=null;render()}});
refresh();
window.rowappState=()=>S;window.rowappGate=(entity,attr,value)=>core.gate([{entity,attr,value}],ME);window.deskline={core,act,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
