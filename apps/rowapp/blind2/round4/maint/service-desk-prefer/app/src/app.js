/* Deskline: the app-specific screens. All data and state live in the row store (rowcore.js); every change goes through
   core.commit(), so the dictionary, rules.csv and the kernel's holds decide it. This file only draws and wires. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'deskline-v1'});
core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('deskline-me')||'person:jonah'}catch(e){return'person:jonah'}})();
let KEEP=false,T=null,S=null,VIEW=(location.hash.startsWith('#rec/')?'dashboard':location.hash.slice(1)||'dashboard'),RVIEW={},Q='',SORT={c:null,d:1},OPEN=null,CREATE=null,HQ='',AQ='';
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
/* T4: partner agents see only Partner Desktop incidents and requests, the CIs and notes on those, and people/group names.
   NOTE: this is a screen-level filter plus gate rules on me(); the page still embeds all data, so it is not a security boundary. */
const PARTNER_GROUP='group:partner-desktop';
const isPartner=()=>(S&&S.ents[ME]||{}).role=='Partner agent';
function canSee(e){if(!e||!isPartner())return true;
 if(e.kind=='incident'||e.kind=='request')return e.assignment_group==PARTNER_GROUP;
 if(e.kind=='person'||e.kind=='group')return true;
 if(e.kind=='ci')return (S.incoming[e.id+'|affects']||[]).some(t=>canSee(S.ents[t]));
 if(e.kind=='comment')return (S.outgoing[e.id]||[]).some(l=>l.kind=='on'&&canSee(S.ents[l.to]));
 if(e.kind=='slapause')return (S.outgoing[e.id]||[]).some(l=>canSee(S.ents[l.to]));
 return false}
const PARTNER_NAV=['incidents','requests','cmdb'];
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k&&canSee(e));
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
const GOOD=['Reviewed: Justified','Resolved','Closed','Published','Approved','Scheduled','In service','Successful','Met','On track'],BLUE=['New','Draft'],AMB=['In progress','Implementing','Investigating','At risk'],
 VIO=['On hold','Awaiting approval','Awaiting CAB','Info requested','Maintenance','Known error','Review','Paused'],BAD=['Rejected','Cancelled','Rolled back','Retired','Breached','P1','Overdue'];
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
  fields:[['requester','Caller','person'],['category','Category','cat'],['subcategory','Subcategory','subcat'],['impact','Impact (1 high)','code'],['urgency','Urgency (1 high)','code'],['ci','Affected CI','ci'],['problem','Problem','problem'],['assignment_group','Assignment group','group'],['assigned_to','Assigned to','staff'],['hold_reason','Hold reason','code'],['resolution_method','Resolution method','code'],['root_cause_code','Root cause','code'],['resolution_notes','Resolution notes','area'],['reopen_reason','Reopen reason','text']]},
 requests:{k:'request',title:'Service requests',one:'request',cols:[['number','Number'],['name','Request'],['status','Status'],['requester_name','Requested by'],['assignee_name','Assigned to'],['due','Due'],['overdue','']],
  flow:['New','Awaiting approval','Approved','In progress','Resolved','Closed'],
  fields:[['requester','Requested by','person'],['catalog_item','Catalogue item','code'],['requested_for','Requested for','person'],['category','Category','cat'],['approval_required','Needs approval','code'],['rejection_reason','Rejection reason','area'],['approved_by','Approved by','person'],['due','Due','date'],['assignment_group','Assignment group','group'],['assigned_to','Assigned to','staff'],['hold_reason','Hold reason','code'],['resolution_code','Resolution code','code'],['resolution_notes','Resolution notes','area'],['reopen_reason','Reopen reason','text']]},
 changes:{k:'change',title:'Changes',one:'change',cols:[['number','Number'],['name','Change'],['change_type','Type'],['risk','Risk'],['status','Status'],['ci_name','CI'],['planned_start','Window start'],['window_days','Days','n']],
  flow:['Draft','Awaiting approval','Awaiting CAB','Scheduled','Implementing','Review','Closed'],
  fields:[['requester','Requested by','staff'],['cab_question','CAB question','area'],['change_type','Type','code'],['risk','Risk','code'],['ci','Affected CI','ci'],['planned_start','Window start','date'],['planned_end','Window end','date'],['plan','Plan','area'],['backout_plan','Back-out plan','area'],['approved_by','Approved by','staff'],['implementer','Implementer','staff'],['emergency_approved_by','Emergency approver (on call)','staff'],['emergency_authorised_at','Emergency authorised (when, how)','text'],['close_code','Outcome','code'],['close_notes','Outcome notes','area']]},
 problems:{k:'problem',title:'Problems',one:'problem',cols:[['number','Number'],['name','Problem'],['status','Status'],['assignee_name','Owner'],['linked','Incidents','n'],['linked_open','Still open','n']],
  flow:['Investigating','Known error','Resolved','Closed'],
  fields:[['assignment_group','Assignment group','group'],['assigned_to','Owner','staff'],['root_cause','Root cause','area'],['workaround','Workaround','area'],['permanent_fix','Permanent fix','area']]},
 kb:{k:'kb',title:'Knowledge base',one:'article',cols:[['number','Article'],['name','Title'],['status','Status'],['author_name','Author'],['category','Category']],
  flow:['Draft','Published','Retired'],fields:[['author','Author','staff'],['reviewed_by','Reviewed by','staff'],['body','Article text','area']]},
 cmdb:{k:'ci',title:'Configuration items',one:'configuration item',cols:[['name','Configuration item'],['ci_type','Type'],['criticality','Tier'],['status','Status'],['owner_name','Owner'],['open_tickets','Open tickets','n'],['ticket_count','All tickets','n']],
  flow:['In service','Maintenance','Retired'],fields:[['owner','Owner','staff'],['criticality','Tier','code'],['ci_type','Type','code'],['location','Location','site'],['asset_tag','Asset tag','text'],['serial_number','Serial number','text'],['owner_email','Owner e-mail','text']]}};
const NAV=[['dashboard','Service desk home'],['incidents','Incidents'],['requests','Service requests'],['changes','Changes'],['problems','Problems'],['kb','Knowledge base'],['cmdb','Configuration items'],['import','Asset import'],['reports','Reports'],['exceptions','Approval exceptions'],['holds','Held changes'],['audit','Audit trail'],['rules','Rules & dictionary']];
function nav(){if(isPartner()&&!PARTNER_NAV.includes(VIEW))VIEW='incidents';const cnt={incidents:kind('incident').filter(e=>e.is_open==1).length,requests:kind('request').filter(e=>e.is_open==1).length,changes:kind('change').filter(e=>e.is_open==1).length,
  problems:kind('problem').filter(e=>e.is_open==1).length,holds:DATA.holds.filter(h=>!T||h.held_at<=T).length};
 $('nav').innerHTML='<h4>Work</h4>'+NAV.filter(([id])=>!isPartner()||PARTNER_NAV.includes(id)).map(([id,l],i)=>(isPartner()?'':i==5?'<h4>Knowledge and assets</h4>':i==9?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='holds'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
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
 return `<h1>Service desk home</h1><p class="sub">${esc(APP.entity_name)} · today ${esc(when(DATA.today))} · SLA targets P1 ${APP.sla_p1_before}h (${APP.sla_p1}h for P1s from ${esc(APP.sla_p1_from)}), P2 ${APP.sla_p2}h, P3 ${APP.sla_p3}h, P4 ${APP.sla_p4}h (set in app.csv)</p>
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
 let rows=base.filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(e=>!Q||[e.number,e.name,e.status,e.ci_name,e.requester_name,e.assignee_name,e.category,e.owner_name,e.author_name,e.asset_tag,e.serial_number].join(' ').toLowerCase().includes(Q.toLowerCase()));
 const sc=SORT.c==null?v.sort:SORT.c;
 rows.sort((a,b)=>{const x=a[sc],y=b[sc];return(typeof x=='number'&&typeof y=='number'?x-y:String(x??'').localeCompare(String(y??''),undefined,{numeric:true}))*SORT.d});
 const cell=(e,c)=>{const x=e[c];return c=='number'?`<b>${esc(x)}</b>`:c=='status'?pill(statusLabel(e),pill(e.status).match(/class="pill ([^"]*)"/)?.[1]):['priority','sla_state','overdue'].includes(c)?pill(x):c=='criticality'?pill(x,x=='Tier 1'?'p-bad':x=='Tier 2'?'p-amb':''):c=='assignee_name'&&!x&&e.is_open==1?'<span class="sub">unassigned</span>':esc(x)};
 return `<h1>${K.title}</h1><p class="sub">${base.length} records. Saved views are rows in views.csv; their filters use the same expression language as the rules.</p>
 <div class="tabs">${vs.map(x=>`<button data-rv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${base.filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</span></button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search ${K.title.toLowerCase()}" value="${esc(Q)}" aria-label="Search" style="width:280px"><span class="sub">${rows.length} shown</span><span class="sp" style="flex:1"></span>
 ${isPartner()&&K.k=='ci'?'':`<button class="btn" data-a="new" ${isLive()?'':'disabled'}>New ${K.one}</button>`}</div>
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
 else if(type=='cat')h=`<select id="${id}" class="s" ${dis}>${opts(CATS().map(x=>[x,x]).concat(v&&!CATS().includes(v)?[[v,v+' (old value)']]:[]),v)}</select>`;
 else if(type=='subcat')h=`<select id="${id}" class="s" data-subcat-of="${pre}category" ${dis}>${opts(SUBS(e?e.category:'').map(x=>[x,x]),v)}</select>`;
 else if(type=='site')h=`<select id="${id}" class="s" ${dis}>${opts(SITES().map(x=>[x,x]).concat(v&&!SITES().includes(v)?[[v,v]]:[]),v)}</select>`;
 else if(type=='area')h=`<textarea id="${id}" class="s" rows="2" ${dis}>${esc(v)}</textarea>`;
 else if(type=='date')h=`<input id="${id}" class="s" type="date" value="${esc(v)}" ${dis}>`;
 else h=`<input id="${id}" class="s" value="${esc(v)}" ${dis}>`;
 return `<label style="${type=='area'?'grid-column:1/-1':''}">${label}${h}</label>`}
function flowBar(K,e){const i=K.flow.indexOf(e.status);return `<div class="steps">${K.flow.map((s,j)=>`<div class="${j<i?'done':j==i?'cur done':''}">${s}</div>`).join('')}</div>`+(i<0?`<div>${pill(e.status)}</div>`:'')}
function nextStates(e){const out=[];for(const r of core.rulesAt(core.nextTime()))if(r.attr=='status'&&r.mode!='guard'&&r.from==e.status&&r.to!='*'&&(!r.requires||ev(X(r.requires),e,S))&&!out.includes(r.to))out.push(r.to);return out}
function collect(e,K){const rows=[];
 for(const f of K.fields){const el=$('f_'+f[0]);if(!el||el.disabled)continue;const v=el.value,old=e[f[0]]??'';
  if(v===old)continue;
  if(f[2]=='ci'||f[2]=='problem'){const lk=f[2]=='ci'?'affects':'child_of',eid='edge:'+e.id+(f[2]=='ci'?':ci':':prob');if(!v)continue;
   if(!S.edges[eid])for(const[a,x]of[['from',e.id],['kind',lk]])rows.push({entity:eid,attr:a,value:x});
   rows.push({entity:eid,attr:'to',value:v});if(!S.edges[eid])rows.push({entity:eid,attr:'rule',value:'set on the page'});continue}
  rows.push({entity:e.id,attr:f[0],value:v})}
 return rows}
function record(){const e=S.ents[OPEN];if(!e||!canSee(e))return'';const nid=navOf(e.kind),K=KINDS[nid],live=isLive(),open=e.is_open!=0&&e.status!='Retired'&&!(isPartner()&&e.kind=='ci');
 const cs=kind('comment').filter(c=>S.outgoing[c.id]?.some(l=>l.kind=='on'&&l.to==e.id)).sort((a,b)=>String(b._meta.body.learned_at).localeCompare(a._meta.body.learned_at));
 const linked=e.kind=='problem'?(S.incoming[e.id+'|child_of']||[]):e.kind=='ci'?(S.incoming[e.id+'|affects']||[]):[];
 const hist=DATA.store.filter(r=>r.entity==e.id&&(!T||r.learned_at<=T)).sort((a,b)=>b.id-a.id).slice(0,40);
 const holds=DATA.holds.filter(h=>h.entity==e.id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits'));
 const ns=nextStates(e);
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h2 style="margin:0">${esc(e.number||e.name)} <span id="rstatus">${pill(statusLabel(e),pill(e.status).match(/class="pill ([^"]*)"/)?.[1])}</span> ${e.priority?pill(e.priority):''} ${e.sla_state?pill(e.sla_state):''}</h2>
  <div class="sub" style="margin:2px 0 0">${esc(e.name)}</div>${flowBar(K,e)}</div>
 <div class="wsbody"><div><div class="card"><h3 style="margin-top:0">Details</h3><div class="form" id="fields">${K.fields.map(f=>widget(e,f,live&&open)).join('')}</div>
  <div class="tools" style="margin-top:12px">${open&&live?`<button class="btn ghost" data-a="save">Save fields</button>`:''}
  ${open&&live&&['incident','request','problem'].includes(e.kind)?`<button class="btn ghost" data-a="takeit">Assign to me</button>`:''}
  ${live&&!(isPartner()&&e.kind=='ci')?ns.map(s=>`<button class="btn" data-to="${esc(s)}" data-a="move">Move to ${esc(s)}</button>`).join(''):''}</div>
  <div id="verdict" class="verdict ${holds.length?'bad':'ok'}" style="display:${holds.length?'block':'none'}">${holds.length?'Held earlier: '+esc(holds[holds.length-1].reason):''}</div></div>
  ${e.category_legacy&&e.category_legacy!=e.category+''?`<div class="card" style="margin-top:14px" id="legacycat"><h3 style="margin-top:0">Original category</h3>${esc(e.category_legacy)} <span class="sub">(before the two-level split; now ${esc(e.category)}${e.subcategory?' / '+esc(e.subcategory):''})</span></div>`:e.category_legacy?`<div class="sub" id="legacycat" style="margin-top:8px">Original category: ${esc(e.category_legacy)}</div>`:''}
  ${e.kind=='ci'?(()=>{const ds=kind('dataconflict').filter(d=>(S.outgoing[d.id]||[]).some(l=>l.kind=='about'&&l.to==e.id));return ds.length?`<div class="card" style="margin-top:14px"><h3 style="margin-top:0">Feed disagreements</h3>${conflictTable(ds)}</div>`:''})():''}
  ${closeCodeCard(e)}${pirCard(e)}${slaCard(e)}${asOfCard(e)}${approvalCard(e)}${noticeCard(e)}
  ${e.description?`<div class="card" style="margin-top:14px"><h3 style="margin-top:0">Description</h3>${esc(e.description)}</div>`:''}
  ${linked.length?`<div class="card" style="margin-top:14px"><h3 style="margin-top:0">${e.kind=='ci'?'Tickets on this item':'Linked incidents'}</h3><table><tbody>${linked.map(id=>S.ents[id]).filter(Boolean).map(x=>`<tr class="click" data-r="${esc(x.id)}"><td><b>${esc(x.number)}</b></td><td>${esc(x.name)}</td><td>${pill(x.status)}</td></tr>`).join('')}</tbody></table></div>`:''}</div>
 <div><div class="card"><h3 style="margin-top:0">Work notes</h3>
  ${cs.map(c=>`<div class="comment"><b>${esc(name(c.created_by))}</b> ${pill(c.visibility,c.visibility=='Internal'?'p-vio':'')} <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<div class="sub">No notes yet.</div>'}
  ${live&&e.kind!='ci'&&e.kind!='kb'?`<textarea id="cbody" class="s" rows="2" placeholder="Add a work note" style="width:100%;margin-top:6px"></textarea><div class="tools" style="margin-top:6px"><select id="cvis" class="s"><option>Public</option><option>Internal</option></select><button class="btn sm" data-a="comment">Add note</button></div>`:''}</div>
  <div class="card" style="margin-top:14px"><h3 style="margin-top:0">History</h3><div class="hist">${hist.map(r=>`<div class="${r.superseded_at?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}${r.approval=='proposed'?' · proposed':''}</span></div>`).join('')}</div></div></div></div>`}
const NEWF={
 incident:[['requester','Caller','person'],['category','Category','cat'],['subcategory','Subcategory','subcat'],['impact','Impact (1 high)','code'],['urgency','Urgency (1 high)','code'],['ci','Affected CI','ci'],['contact_type','Contact type','code'],['description','Description','area']],
 request:[['requester','Requested by','person'],['catalog_item','Catalogue item','code'],['requested_for','Requested for (if on behalf)','person'],['category','Category','cat'],['approval_required','Needs approval','code'],['due','Due','date'],['ci','Related CI','ci'],['description','Details','area']],
 change:[['requester','Requested by','staff'],['change_type','Type','code'],['risk','Risk','code'],['ci','Affected CI','ci'],['planned_start','Window start','date'],['planned_end','Window end','date'],['plan','Plan','area'],['backout_plan','Back-out plan','area']],
 problem:[['category','Category','cat'],['assignment_group','Assignment group','group'],['description','Description','area']],
 kb:[['author','Author','staff'],['body','Article text','area'],['category','Category','cat']],
 ci:[['ci_type','Type','code'],['criticality','Tier','code'],['location','Location','site'],['owner','Owner','staff'],['asset_tag','Asset tag','text'],['serial_number','Serial number','text']]};
const START={incident:'New',request:'New',change:'Draft',problem:'Investigating',kb:'Draft',ci:'In service'};
const BLANKS={incident:['assigned_to','assignment_group','hold_reason','resolution_notes','resolved_at','reopen_reason','closed_by'],
 request:['approved_by','assigned_to','assignment_group','hold_reason','resolution_code','resolution_notes','resolved_at','reopen_reason','closed_by'],
 change:['implementer','approved_by','close_code','close_notes'],ci:[],problem:['assigned_to','root_cause','workaround','permanent_fix','closed_by'],kb:['reviewed_by']};
function creator(){const k=CREATE;const K=KINDS[navOf(k)];
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h2 style="margin:0">New ${esc(K.one)}</h2><div class="sub">Starts as ${START[k]}. The gate checks it like any other change.</div></div>
 <div class="wsbody" style="grid-template-columns:1fr"><div class="card"><div class="form"><label style="grid-column:1/-1">${k=='kb'?'Title':'Short description'}<input id="n_name" class="s"></label>
 ${NEWF[k].map(f=>widget(null,f,true,'n_')).join('')}</div><div class="tools" style="margin-top:12px"><button class="btn" data-a="create">Create ${esc(K.one)}</button></div></div></div>`}
function create(){const k=CREATE;const v=id=>($('n_'+id)||{}).value||'';
 if(!v('name').trim()){toast('Add a short description first',true);return}
 if(k=='incident'&&(!v('category')||!v('subcategory'))){toast('Choose a category and a subcategory',true);return}
 let num,id;
 if(k=='ci'){if(kind('ci').some(c=>c.name.toLowerCase()==v('name').trim().toLowerCase())){toast('A configuration item with that name already exists',true);return}
  num=v('name').trim();id='ci:'+num.toLowerCase().replace(/[^a-z0-9]+/g,'-');if(S.ents[id])id+='-'+Date.now()%10000}
 else{const ex=kind(k).map(e=>e.number).sort();const m=/^(\D+)(\d+)$/.exec(ex[ex.length-1]);const mx=Math.max(...kind(k).map(e=>+(/\d+$/.exec(e.number)||[0])[0]));
  num=m[1]+String(mx+1).padStart(m[2].length,'0');id=k+':'+num}
 const rows=[];const add=(a,x)=>rows.push({entity:id,attr:a,value:x});
 add('kind',k);add('name',v('name').trim());if(k!='ci'){add('number',num);add('opened_at',NOW())}add('status',START[k]);
 for(const f of NEWF[k]){if(f[2]=='ci'&&f[0]=='ci'){if(v('ci'))for(const[a,x]of[['from',id],['kind','affects'],['to',v('ci')],['rule','set on the page']])rows.push({entity:'edge:'+id+':ci',attr:a,value:x});continue}
  if(v(f[0]))add(f[0],v(f[0]))}
 if(k=='incident'||k=='request'){if(!v('requester'))add('requester',ME)}
 const appAccess=k=='request'&&v('catalog_item')=='Application Access';
 const exc=appAccess?activeException(v('requested_for')||v('requester')||ME,'Application Access',NOW()):null;
 if(exc){rows.forEach(r=>{if(r.attr=='approval_required')r.value='no'});if(!rows.some(r=>r.attr=='approval_required'))add('approval_required','no');add('approval_exception',exc.id)}
 else if(appAccess){rows.forEach(r=>{if(r.attr=='status')r.value='Awaiting approval';if(r.attr=='approval_required')r.value='yes'});if(!rows.some(r=>r.attr=='approval_required'))add('approval_required','yes')}
 for(const b of BLANKS[k])if(!rows.some(r=>r.attr==b))add(b,'');
 const r=act(rows,'Created '+num);if(r&&!r.refused.length&&!r.held.length){CREATE=null;OPEN=id;VIEW=navOf(k);
  if(appAccess&&!exc){S=core.stateAt(null,ME);const e=S.ents[id];if(e.line_manager)notify(id,e.line_manager,'Approval request',`Please approve or reject ${num}: ${e.name} (access for ${name(e.beneficiary)}).`)}
  render()}}
function action(a,el){
 if(a=='close'){OPEN=null;CREATE=null;render();return}
 if(a=='new'){CREATE=KINDS[VIEW].k;OPEN=null;render();return}
 if(a=='create'){create();return}
 if(a=='emcsv'){const b=new Blob([emCsv()],{type:'text/csv'}),u=URL.createObjectURL(b),l=document.createElement('a');l.href=u;l.download='emergency-changes.csv';document.body.appendChild(l);l.click();l.remove();return}
 if(a=='dgcsv'){const b=new Blob([dgCsv()],{type:'text/csv'}),u=URL.createObjectURL(b),l=document.createElement('a');l.href=u;l.download='priority-downgrades.csv';document.body.appendChild(l);l.click();l.remove();return}
 if(a=='import'){IMPORT_TEXT=$('imp').value;IMPORT_SRC=$('impsrc').value;IMPORT_RESULT=runImport(IMPORT_TEXT,$('impsrc').value);render();return}
 if(a=='dckeep'||a=='dctake'){decideConflict(el.dataset.dc,a=='dctake');return}
 const e=S.ents[OPEN];if(!e)return;const K=KINDS[navOf(e.kind)];
 if(a=='pir'){const o=$('pir_o').value,c=$('pir_c').value.trim();if(!o||!c){toast('Choose an outcome and write a comment',true);return}
  act([{entity:e.id,attr:'pir_by',value:ME},{entity:e.id,attr:'pir_at',value:NOW()},{entity:e.id,attr:'pir_outcome',value:o},{entity:e.id,attr:'pir_comment',value:c}],e.number+' review recorded');return}
 if(a=='ccreview'){const rows=[];for(const f of ['resolution_method','root_cause_code']){const v=$('cc_'+f).value;if(v!==(e[f]||''))rows.push({entity:e.id,attr:f,value:v})}
  rows.push({entity:e.id,attr:'close_code_reviewed_by',value:ME},{entity:e.id,attr:'close_code_review',value:'Reviewed'});act(rows,e.number+' close code sorted');return}
 if(a=='save'){const rows=collect(e,K);if(!rows.length){toast('Nothing changed');return}const r=act(rows,'Saved '+e.number);verdict();if(r&&!r.held.length&&!r.refused.length)slaPause(e.id);return}
 if(a=='takeit'){const me=S.ents[ME];act([{entity:e.id,attr:'assignment_group',value:me.team||''},{entity:e.id,attr:'assigned_to',value:ME}],'Assigned to '+me.name);verdict();return}
 if(a=='move'){const to=el.dataset.to,rows=collect(e,K),has=x=>rows.some(r=>r.entity==e.id&&r.attr==x);
  if(to=='Resolved'&&!has('resolved_at'))rows.push({entity:e.id,attr:'resolved_at',value:DATA.today.slice(0,16)});
  const cab=e.kind=='change'&&e.status=='Awaiting CAB';
  if(cab){const dec={Scheduled:'Approved',Rejected:'Rejected','Info requested':'Questions'}[to];if(dec){rows.push({entity:e.id,attr:'cab_decision',value:dec});rows.push({entity:e.id,attr:'cab_by',value:ME})}}
  else if((to=='Approved'||to=='Scheduled'||(to=='Awaiting CAB'&&e.status=='Awaiting approval'))&&!has('approved_by'))rows.push({entity:e.id,attr:'approved_by',value:ME});
  if(e.kind=='change'&&e.status=='Info requested'&&to=='Awaiting CAB')rows.push({entity:e.id,attr:'cab_decision',value:''});
  if(e.kind=='change'&&to=='Implementing'&&e.change_type=='Emergency'&&e.status!='Scheduled'&&!has('emergency_authorised_at')&&!e.emergency_authorised_at)rows.push({entity:e.id,attr:'emergency_authorised_at',value:NOW()});
  if(e.kind=='change'&&to=='Review'&&!e.implemented_at)rows.push({entity:e.id,attr:'implemented_at',value:NOW()});
  if(e.kind=='request'&&to=='Rejected'&&!has('rejected_by'))rows.push({entity:e.id,attr:'rejected_by',value:ME});
  if(e.kind=='request'&&to=='Rejected'){rows.push({entity:e.id,attr:'status',value:to});const r=act(rows,e.number+' rejected');verdict(r);
   if(r&&!r.held.length&&!r.refused.length){S=core.stateAt(null,ME);const x=S.ents[e.id];
    core.commit([{entity:e.id,attr:'closed_by',value:ME},{entity:e.id,attr:'status',value:'Closed'}],{source:'Deskline page ('+name(ME)+')',me:ME,label:e.number+' closed after rejection'});
    notify(e.id,x.requester,'Rejected',`${e.number} was rejected by ${name(ME)}: ${x.rejection_reason}`);refresh()}return}
  if(to=='Closed'&&e.kind!='change'&&!has('closed_by'))rows.push({entity:e.id,attr:'closed_by',value:ME});
  rows.push({entity:e.id,attr:'status',value:to});const r=act(rows,e.number+' to '+to);verdict(r);
  if(r&&!r.held.length&&!r.refused.length)slaPause(e.id);return}
 if(a=='comment'){const b=$('cbody').value.trim();if(!b){toast('Write the note first',true);return}
  const n=Math.max(0,...kind('comment').map(c=>+c.id.replace(/\D/g,'')))+1,cid='comment:C'+String(n).padStart(3,'0');
  act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'created_by',value:ME},{entity:cid,attr:'visibility',value:$('cvis').value},
   ...[['from',cid],['kind','on'],['to',e.id],['rule','work note']].map(([x,y])=>({entity:'edge:'+cid+':on',attr:x,value:y}))],'Note added')}}
/* T1: the SLA clock pauses only while an incident is On hold awaiting the caller ("Awaiting customer").
   Each pause is a slapause record (paused_from, paused_to) linked to the incident; sla_elapsed subtracts them. */
let CLOCK=null;const NOW=()=>CLOCK||DATA.today.slice(0,16);
const PAUSING=['Awaiting customer'];
const pausesOf=id=>(S.incoming[id+'|pauses']||[]).map(p=>S.ents[p]).filter(Boolean).sort((a,b)=>a.paused_from.localeCompare(b.paused_from));
function slaPause(id){const e=S.ents[id];if(!e||e.kind!='incident')return;
 const open=pausesOf(id).find(p=>!p.paused_to),should=e.status=='On hold'&&PAUSING.includes(e.hold_reason);
 if(should&&!open){const n=pausesOf(id).length+1,pid='slapause:'+e.number+'-'+n;
  core.commit([{entity:pid,attr:'kind',value:'slapause'},{entity:pid,attr:'paused_from',value:NOW()},{entity:pid,attr:'paused_to',value:''},{entity:pid,attr:'pause_reason',value:e.hold_reason},
   ...[['from',pid],['kind','pauses'],['to',id],['rule','SLA pause']].map(([a,v])=>({entity:'edge:'+pid,attr:a,value:v}))],{source:'Deskline SLA clock',me:ME,label:'SLA paused '+e.number})}
 else if(!should&&open)core.commit([{entity:open.id,attr:'paused_to',value:NOW()}],{source:'Deskline SLA clock',me:ME,label:'SLA resumed '+e.number});
 refresh()}
const calLabel=c=>c=='24x7'?'24x7 (P1)':c+' business hours '+(APP['cal_'+c]||'')+(c==APP.default_calendar?'':' (caller in '+c+')');
const hrs=v=>v===''||v==null?'':(Math.round(v*10)/10).toFixed(1);
function slaCard(e){if(e.kind!='incident')return'';const ps=pausesOf(e.id);
 return `<div class="card" style="margin-top:14px" id="slacard"><h3 style="margin-top:0">SLA ${pill(e.sla_state)}</h3>
 <table><tbody><tr><td>Calendar</td><td class="n" id="sla-cal">${esc(calLabel(e.calendar))}</td></tr><tr><td>Resolution target</td><td class="n">${hrs(e.sla_hours)} h</td></tr><tr><td>Time used (excluding pauses)</td><td class="n">${hrs(e.sla_elapsed)} h</td></tr>
 <tr><td>Paused</td><td class="n">${hrs(e.paused_hours)} h</td></tr><tr><td>Time remaining</td><td class="n" id="sla-left">${hrs(e.sla_remaining)} h</td></tr><tr><td>Resolution due</td><td class="n">${esc(when(e.sla_due))}</td></tr></tbody></table>
 <h3>Pause periods</h3>${ps.length?`<table id="pauses"><thead><tr><th>Paused from</th><th>Resumed</th><th>Reason</th><th class="n">Hours</th></tr></thead><tbody>${ps.map(p=>`<tr><td>${esc(when(p.paused_from))}</td><td>${p.paused_to?esc(when(p.paused_to)):'<i>still paused</i>'}</td><td>${esc(p.pause_reason)}</td><td class="n">${hrs(p.pause_hours)}</td></tr>`).join('')}</tbody></table>`:'<div class="sub">None. Only "Awaiting customer" holds pause the clock; other hold reasons keep it running.</div>'}</div>`}
/* T7: notifications are records (kind notice) linked to the request; this page has no mail server, so the notice list
   on the request is the record of what was sent. A reminder job runs when the page loads. */
function notify(rid,to,type,body){S=core.stateAt(null,ME);const n=Math.max(0,...Object.values(S.ents).filter(x=>x.kind=='notice').map(x=>+x.id.replace(/\D/g,'')))+1,id='notice:N'+String(n).padStart(5,'0');
 core.commit([...Object.entries({kind:'notice',name:type+': '+(S.ents[rid]||{}).number,notice_to:to||'',notice_type:type,body,sent_at:NOW()}).map(([a,v])=>({entity:id,attr:a,value:v})),
  ...[['from',id],['kind','regarding'],['to',rid],['rule','notification']].map(([a,v])=>({entity:'edge:'+id,attr:a,value:v}))],{source:'Deskline notifications',me:ME,label:type})}
const noticesOf=id=>(S.incoming[id+'|regarding']||[]).map(x=>S.ents[x]).filter(Boolean).sort((a,b)=>a.id.localeCompare(b.id));
function businessDays(fromIso,toIso,isWorking){/* whole working days after fromIso's date, up to and including toIso's date */
 let d=new Date(String(fromIso).slice(0,10)+'T00:00:00Z'),end=new Date(String(toIso).slice(0,10)+'T00:00:00Z'),n=0;
 while(d<end){d=new Date(d.getTime()+864e5);const day=d.toISOString().slice(0,10);if(isWorking?isWorking(day):![0,6].includes(d.getUTCDay()))n++}return n}
const REMIND_AFTER=3;
function runReminders(){if(!isLive())return 0;S=core.stateAt(null,ME);let sent=0;
 for(const e of Object.values(S.ents).filter(x=>x.kind=='request'&&x.status=='Awaiting approval'&&x.catalog_item=='Application Access')){
  const since=e._meta.status.learned_at;if(businessDays(since,NOW())<REMIND_AFTER)continue;
  if(noticesOf(e.id).some(n=>n.notice_type=='Approval reminder'))continue;
  notify(e.id,e.line_manager,'Approval reminder',`${e.number} has waited ${REMIND_AFTER} business days for your approval.`);sent++;S=core.stateAt(null,ME)}
 return sent}
function noticeCard(e){if(e.kind!='request')return'';const ns=noticesOf(e.id);const ex=S.ents[e.approval_exception];const exb=ex?`<div class="verdict" id="excused" style="display:block;background:var(--amberbg);color:var(--amber)">Exception: manager approval skipped under ${esc(ex.name)}, authorised by ${esc(ex.authorised_by)}; exception ends ${esc(ex.exc_to)}.</div>`:'';
 const warn=e.catalog_item=='Application Access'&&e.status=='Awaiting approval'&&!e.line_manager?`<div class="verdict bad" style="display:block">No line manager is recorded for ${esc(name(e.beneficiary))}; HR must add one before this can be approved.</div>`:'';
 const rej=e.rejection_reason&&e.rejected_by?`<div class="verdict bad" id="rejreason" style="display:block">Rejected by ${esc(name(e.rejected_by))}: ${esc(e.rejection_reason)}</div>`:'';
 return `<div class="card" style="margin-top:14px"><h3 style="margin-top:0">Approval and notifications</h3>${e.catalog_item=='Application Access'?`<div>Access for <b>${esc(name(e.beneficiary))}</b>; approver: <b>${esc(name(e.line_manager)||'none recorded')}</b></div>`:''}${exb}${warn}${rej}
 ${ns.length?`<table id="notices"><thead><tr><th>Sent</th><th>To</th><th>Type</th><th>Message</th></tr></thead><tbody>${ns.map(n=>`<tr><td class="sub">${esc(when(n.sent_at))}</td><td>${esc(name(n.notice_to))}</td><td>${esc(n.notice_type)}</td><td>${esc(n.body)}</td></tr>`).join('')}</tbody></table>`:'<div class="sub">No notifications.</div>'}</div>`}
/* T11: the old "Close code" (resolution_code) is kept for reference; unclear ones are sorted by a team lead */
function closeCodeCard(e){if(e.kind!='incident'||(!e.resolution_code&&!e.close_code_review))return'';const rev=e.close_code_review=='Needs review';
 const opts=(a,v)=>`<select id="cc_${a}" class="s"><option value=""></option>${core.allowed(a).map(x=>`<option ${x==v?'selected':''}>${esc(x)}</option>`).join('')}</select>`;
 return `<div class="card" style="margin-top:14px" id="cccard"><h3 style="margin-top:0">Close code ${rev?pill('Needs review','p-amb'):''}</h3>
 <div>Original close code: <b id="cc-orig">${esc(e.resolution_code||'(none)')}</b></div><div>Resolution method: <b>${esc(e.resolution_method||'-')}</b> · Root cause: <b>${esc(e.root_cause_code||'-')}</b></div>
 ${e.close_code_reviewed_by?`<div class="sub">Sorted by ${esc(name(e.close_code_reviewed_by))}</div>`:''}
 ${rev&&isLive()?`<div class="form" style="margin-top:8px"><label>Resolution method${opts('resolution_method',e.resolution_method)}</label><label>Root cause${opts('root_cause_code',e.root_cause_code)}</label></div><div class="tools" style="margin-top:8px"><button class="btn" data-a="ccreview">Save and mark reviewed</button></div>`:''}</div>`}
/* T12: emergency path and CAB post-implementation review */
function pirCard(e){if(e.kind!='change'||e.change_type!='Emergency')return'';
 return `<div class="card" style="margin-top:14px" id="pircard"><h3 style="margin-top:0">Emergency change ${e.emergency_path==1?pill('Emergency path (CAB skipped)','p-bad'):''}</h3>
 <div>Authorised by <b>${esc(name(e.emergency_approved_by)||'not recorded')}</b>${e.emergency_authorised_at?' · '+esc(when(e.emergency_authorised_at)):''}</div>
 <div>Implemented: <b>${esc(when(e.implemented_at)||'not yet')}</b></div>
 ${e.pir_required==1?`<div id="pirstate" style="margin-top:6px">${pill(e.pir_state,e.pir_outcome?'p-ok':String(e.pir_state).includes('overdue')?'p-bad':'p-amb')} deadline <b>${esc(when(e.pir_due))}</b></div>`:''}
 ${e.pir_outcome?`<div>Outcome: <b>${esc(e.pir_outcome)}</b> - ${esc(e.pir_comment)} <span class="sub">(${esc(name(e.pir_by))}, ${esc(when(e.pir_at))})</span></div>`:''}
 ${e.pir_required==1&&!e.pir_outcome&&isLive()?`<div class="form" style="margin-top:8px"><label>CAB outcome<select id="pir_o" class="s"><option></option><option>Justified</option><option>Not justified</option></select></label><label style="grid-column:1/-1">Comment<textarea id="pir_c" class="s" rows="2"></textarea></label></div><div class="tools" style="margin-top:8px"><button class="btn" data-a="pir">Record CAB review</button></div>`:''}</div>`}
/* T9: approval exceptions are records linked from the person (approval_exception); the gate re-checks the window */
function activeException(pid,item,at){const id=(S.ents[pid]||{}).approval_exception,x=S.ents[id];if(!x||x.exc_scope!=item)return null;const d=String(at).slice(0,10);return d>=x.exc_from&&d<=x.exc_to?x:null}
function exceptionsScreen(){const xs=Object.values(S.ents).filter(x=>x.kind=='approval_exception').sort((a,b)=>b.exc_from.localeCompare(a.exc_from));
 return `<h1>Approval exceptions</h1><p class="sub">People whose requests skip a required approval, who allowed it, and when. Requests that used an exception say so on the record.</p>
 <div class="tbl"><table id="exctable"><thead><tr><th>Person</th><th>Covers</th><th>Reason</th><th>Authorised by</th><th>From</th><th>To</th><th>State</th><th class="n">Requests using it</th></tr></thead><tbody>
 ${xs.map(x=>`<tr><td>${esc(name(x.exc_for))}</td><td>${esc(x.exc_scope)}</td><td>${esc(x.exc_reason)}</td><td>${esc(x.authorised_by)}</td><td>${esc(x.exc_from)}</td><td>${esc(x.exc_to)}</td><td>${pill(x.exc_state,x.exc_state=='Active'?'p-amb':'')}</td><td class="n">${kind('request').filter(r=>r.approval_exception==x.id).length}</td></tr>`).join('')||'<tr><td colspan="8" class="empty">None.</td></tr>'}</tbody></table></div>`}
const statusLabel=e=>e.kind=='request'&&e.status=='Awaiting approval'&&e.catalog_item=='Application Access'?'Awaiting Manager Approval':e.status;
/* T3: who approved or rejected at each step, and when, read straight from the store's history rows */
function approvalCard(e){if(e.kind!='change'&&e.kind!='request')return'';
 const rs=DATA.store.filter(r=>r.entity==e.id&&(!T||r.learned_at<=T)&&['approved_by','cab_decision','cab_question','status'].includes(r.attr)).sort((a,b)=>a.id-b.id);
 const byTime={};for(const r of rs)(byTime[r.learned_at]??={})[r.attr]=r.value;
 const at=r=>DATA.store.find(x=>x.entity==e.id&&x.learned_at==r&&x.attr=='cab_by')?.value;
 const steps=[];for(const[t,v]of Object.entries(byTime).sort()){
  if(v.approved_by&&v.status!==undefined)steps.push([t,'Team lead approval',name(v.approved_by),'Approved'+(v.status=='Awaiting CAB'?' (sent to CAB)':'')]);
  if(v.cab_decision)steps.push([t,'CAB',name(at(t)),v.cab_decision+(v.cab_decision=='Questions'&&v.cab_question?': '+v.cab_question:'')]);
  if(v.status=='Awaiting CAB'&&!v.approved_by)steps.push([t,'Requester','','Resubmitted to CAB']);
  if(v.status=='Rejected'&&!v.cab_decision&&e.kind=='request')steps.push([t,'Approver','','Rejected'])}
 const q=e.status=='Info requested'&&e.cab_question?`<div class="verdict bad" id="cabq" style="display:block">CAB question: ${esc(e.cab_question)} <span class="sub">(${esc(name(e.cab_by))})</span>. Answer in a work note, then move it back to Awaiting CAB.</div>`:'';
 return `<div class="card" style="margin-top:14px"><h3 style="margin-top:0">Approvals ${e.needs_cab==1?pill('CAB required','p-vio'):''}</h3>${q}${steps.length?`<table id="approvals"><thead><tr><th>When</th><th>Step</th><th>Who</th><th>Decision</th></tr></thead><tbody>${steps.map(s=>`<tr><td class="sub">${esc(when(s[0]))}</td><td>${esc(s[1])}</td><td>${esc(s[2])}</td><td>${esc(s[3])}</td></tr>`).join('')}</tbody></table>`:'<div class="sub">No approvals yet.</div>'}</div>`}
function verdict(r){const v=$('verdict');if(!v)return;const h=r&&r.held&&r.held.find(h=>!h.why.startsWith('waits'));
 if(h){v.style.display='block';v.className='verdict bad';v.textContent='Held at the gate: '+h.why}}

/* ---------- T2: asset spreadsheet import into the CMDB ----------
   Every row is checked and normalised (letter case, class, status, tier) before anything is written. Bad rows are rejected
   with a plain reason; nothing is overwritten silently: where the CMDB already holds a different value, the load records a
   dataconflict for someone to decide. Matching is by asset tag, then by name, so loading the same file twice adds nothing. */
/* T5: two-level categories. Subcategories are records (kind subcategory, parent_category), so the list is data. */
const CATS=()=>(APP.categories||'').split('|').filter(Boolean);
const SUBS=c=>Object.values(S.ents).filter(x=>x.kind=='subcategory'&&x.parent_category==c).map(x=>x.name);
document.addEventListener('change',e=>{const t=e.target;if(!/^(f_|n_)category$/.test(t.id))return;const sub=$(t.id.replace('category','subcategory'));if(!sub)return;
 sub.innerHTML='<option value=""></option>'+SUBS(t.value).map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join('')});
const SITES=()=>(APP.sites||'').split('|').filter(Boolean);
const IMPORT_SOURCE='Asset spreadsheet';
const CI_STATUS_MAP={'in use':'In service','in stock':'In stock','in service':'In service','maintenance':'Maintenance'};
const CI_TIER_MAP={'high':'Tier 1','medium':'Tier 2','low':'Tier 3','tier 1':'Tier 1','tier 2':'Tier 2','tier 3':'Tier 3'};
const IMPORT_FIELDS=['name','ci_type','status','criticality','location','serial_number','owner_email','asset_tag'];
let IMPORT_TEXT='',IMPORT_RESULT=null,IMPORT_SRC='Asset spreadsheet';
function parseCsv(t){const out=[];let row=[],f='',q=false;for(let i=0;i<t.length;i++){const c=t[i];
  if(q){if(c=='"'&&t[i+1]=='"'){f+='"';i++}else if(c=='"')q=false;else f+=c}
  else if(c=='"')q=true;else if(c==','){row.push(f);f=''}else if(c=='\n'||c=='\r'){if(c=='\r'&&t[i+1]=='\n')i++;row.push(f);f='';if(row.some(x=>x.trim()))out.push(row);row=[]}else f+=c}
 row.push(f);if(row.some(x=>x.trim()))out.push(row);return out}
function checkAssetRow(r){const pick=(list,v)=>list.find(x=>x.toLowerCase()==v.toLowerCase());const g=k=>(r[k]||'').trim();
 if(!g('asset_tag'))return{why:'asset tag is blank'};if(!g('name'))return{why:'name is blank'};
 const ci_type=pick(core.allowed('ci_type'),g('ci_class'));if(!ci_type)return{why:`unknown class '${g('ci_class')}' (expected one of ${core.allowed('ci_type').join(', ')})`};
 const status=CI_STATUS_MAP[g('status').toLowerCase()];if(!status)return{why:`unknown status '${g('status')}' (expected In Use or In Stock)`};
 if(!g('criticality'))return{why:'criticality is blank'};const criticality=CI_TIER_MAP[g('criticality').toLowerCase()];if(!criticality)return{why:`unknown criticality '${g('criticality')}' (expected High, Medium or Low)`};
 const location=pick(SITES(),g('location'));if(!location)return{why:`unknown location '${g('location')}' (expected one of ${SITES().join(', ')})`};
 if(g('owner_email')&&!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(g('owner_email')))return{why:`owner e-mail '${g('owner_email')}' is not an e-mail address`};
 return{v:{name:g('name'),ci_type,status,criticality,location,serial_number:g('serial_number'),owner_email:g('owner_email').toLowerCase(),asset_tag:g('asset_tag').toUpperCase()}}}
/* T13: a feed may refresh what a machine wrote (a feed or discovery), never what a person entered: that becomes a disagreement */
const MACHINE_SOURCES=['Asset spreadsheet','Nightly asset feed','CMDB discovery'];
const byMachine=m=>!!m&&MACHINE_SOURCES.includes(m.source);
function feedDecision(ci,attr,val){/* returns 'same' | 'set' | 'conflict' | 'decided' for one field of an existing CI */
 const cur=ci[attr]??'';if(cur===val)return'same';if(cur===''||cur==null)return'set';if(byMachine(ci._meta[attr]))return'set';
 if(kind('dataconflict').some(d=>d.conflict_status=='Kept stored value'&&(S.outgoing[d.id]||[]).some(l=>l.kind=='about'&&l.to==ci.id)&&d.conflict_attr==attr&&d.feed_value==val&&d.stored_value==cur))return'decided';
 return'conflict'}
function decideConflict(id,take){const d=S.ents[id];if(!d||d.conflict_status!='Open')return;const ci=(S.outgoing[id]||[]).find(l=>l.kind=='about')?.to;
 const rows=[{entity:id,attr:'conflict_status',value:take?'Took feed value':'Kept stored value'},{entity:id,attr:'decided_by',value:ME},{entity:id,attr:'decided_at',value:NOW()}];
 if(take)rows.push({entity:ci,attr:d.conflict_attr,value:d.feed_value});
 act(rows,(take?'Took feed value for ':'Kept stored value for ')+name(ci)+' '+d.conflict_attr)}
function openConflict(ci,attr,val){return kind('dataconflict').find(d=>d.conflict_status=='Open'&&(S.outgoing[d.id]||[]).some(l=>l.kind=='about'&&l.to==ci.id)&&d.conflict_attr==attr&&d.feed_value==val)}
function runImport(text,source){source=source||IMPORT_SOURCE;const res={created:[],updated:[],unchanged:[],conflicts:[],rejected:[],duplicates:[]};
 const rows=parseCsv(text);if(!rows.length)return res;const head=rows[0].map(h=>h.trim().toLowerCase());
 const need=['asset_tag','name','ci_class','status','location','criticality'];const miss=need.filter(h=>!head.includes(h));
 if(miss.length){res.rejected.push({line:1,tag:'',why:'header is missing '+miss.join(', ')});return res}
 const seen={};
 rows.slice(1).forEach((cells,i)=>{const line=i+2,r=Object.fromEntries(head.map((h,j)=>[h,cells[j]??'']));const tag=(r.asset_tag||'').trim().toUpperCase();
  const c=checkAssetRow(r);if(c.why){res.rejected.push({line,tag,name:(r.name||'').trim(),why:c.why});return}
  const key=JSON.stringify(c.v);if(seen[tag]){if(seen[tag].key==key)res.duplicates.push({line,tag,why:'same as line '+seen[tag].line+', skipped'});
   else res.rejected.push({line,tag,name:c.v.name,why:'asset tag repeats line '+seen[tag].line+' with different values'});return}
  seen[tag]={line,key};
  S=core.stateAt(null,ME);
  const ci=kind('ci').find(x=>(x.asset_tag||'').toUpperCase()==tag)||kind('ci').find(x=>(x.name||'').toLowerCase()==c.v.name.toLowerCase());
  if(!ci){const id='ci:'+tag.toLowerCase();const out=[{entity:id,attr:'kind',value:'ci'}];for(const a of IMPORT_FIELDS)if(c.v[a]!=='')out.push({entity:id,attr:a,value:c.v[a]});
   const g=core.commit(out,{source,origin:'supplied',me:ME,label:'Asset import '+tag});
   if(g.held.length||g.refused.length)res.rejected.push({line,tag,name:c.v.name,why:'the gate held it: '+(g.refused[0]||g.held[0].why)});else res.created.push({line,tag,name:c.v.name});return}
  const set=[],conf=[];
  for(const a of IMPORT_FIELDS){if(c.v[a]==='')continue;const d=feedDecision(ci,a,c.v[a]);if(d=='set')set.push({entity:ci.id,attr:a,value:c.v[a]});if(d=='conflict')conf.push(a);if(d=='decided')res.decided=(res.decided||0)+1}
  if(set.length){const g=core.commit(set,{source,origin:'supplied',me:ME,label:'Asset import '+tag});if(g.held.length||g.refused.length)res.rejected.push({line,tag,name:c.v.name,why:'the gate held part of it: '+(g.refused[0]||g.held[0].why)})}
  for(const a of conf){const m=ci._meta[a]||{};res.conflicts.push({line,tag,name:ci.name,ci:ci.id,attr:a,stored:ci[a],stored_source:m.source||'',feed:c.v[a]});
   if(!openConflict(ci,a,c.v[a])){const n=Math.max(0,...kind('dataconflict').map(d=>+d.id.replace(/\D/g,'')))+1,id='dataconflict:DC'+String(n).padStart(4,'0');
    core.commit([...Object.entries({kind:'dataconflict',name:ci.name+': '+a,conflict_attr:a,stored_value:ci[a],stored_source:m.source||'',feed_value:c.v[a],feed_source:source,conflict_status:'Open'}).map(([x,y])=>({entity:id,attr:x,value:y})),
     ...[['from',id],['kind','about'],['to',ci.id],['rule','feed disagreement']].map(([x,y])=>({entity:'edge:'+id,attr:x,value:y}))],{source,origin:'supplied',me:ME,label:'Feed conflict '+tag});S=core.stateAt(null,ME)}}
  if(!conf.length)(set.length?res.updated:res.unchanged).push({line,tag,name:c.v.name})});
 refresh();return res}
function importer(){const R=IMPORT_RESULT,dcs=kind('dataconflict').sort((a,b)=>b.id.localeCompare(a.id));
 const tbl=(id,rows,cols)=>rows.length?`<div class="tbl"><table id="${id}"><thead><tr>${cols.map(c=>`<th>${c[1]}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${cols.map(c=>`<td>${esc(r[c[0]])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`:'<div class="sub">None.</div>';
 return `<h1>Asset import</h1><p class="sub">Paste the procurement spreadsheet as CSV (asset_tag, name, ci_class, status, owner_email, location, serial_number, criticality). Rows are checked first; nothing in the CMDB is overwritten silently.
 Mapping: status In Use = In service, In Stock = In stock; criticality High = Tier 1, Medium = Tier 2, Low = Tier 3; locations ${esc(SITES().join(', '))}.</p>
 <textarea id="imp" class="s" rows="8" style="width:100%;font-family:monospace">${esc(IMPORT_TEXT)}</textarea>
 <div class="tools" style="margin:8px 0"><label>Source <select id="impsrc" class="s">${['Asset spreadsheet','Nightly asset feed'].map(x=>`<option ${x==IMPORT_SRC?'selected':''}>${x}</option>`).join('')}</select></label><button class="btn" data-a="import" ${isLive()?'':'disabled'}>Load into the CMDB</button></div>
 ${R?`<div class="card" id="impres"><h2>Load result</h2><p id="impsum"><b>${R.created.length}</b> created · <b>${R.updated.length}</b> updated · <b>${R.unchanged.length}</b> unchanged · <b>${R.duplicates.length}</b> duplicate rows skipped · <b>${R.conflicts.length}</b> conflicts · <b>${R.decided||0}</b> already decided · <b>${R.rejected.length}</b> rejected</p>
 <h3>Rejected rows</h3>${tbl('imprej',R.rejected,[['line','Line'],['tag','Asset tag'],['name','Name'],['why','Reason']])}
 <h3>Conflicts with values a person entered (not overwritten)</h3>${tbl('impconf',R.conflicts,[['tag','Asset tag'],['name','CI'],['attr','Field'],['stored','CMDB value'],['stored_source','Entered by'],['feed','Spreadsheet value']])}
 <h3>Duplicates</h3>${tbl('impdup',R.duplicates,[['line','Line'],['tag','Asset tag'],['why','Note']])}</div>`:''}
 <h2 style="margin-top:18px">Disagreements to decide</h2>${conflictTable(dcs)}`}
function conflictTable(dcs){return dcs.length?`<div class="tbl"><table id="dctable"><thead><tr><th>CI</th><th>Field</th><th>Stored value</th><th>From</th><th>Feed value</th><th>From</th><th>Status</th><th>Decided</th></tr></thead><tbody>${dcs.map(d=>`<tr data-dc="${esc(d.id)}"><td>${esc(name((S.outgoing[d.id]||[]).find(l=>l.kind=='about')?.to))}</td><td>${esc(d.conflict_attr)}</td><td>${esc(d.stored_value)}</td><td class="sub">${esc(d.stored_source)}</td><td>${esc(d.feed_value)}</td><td class="sub">${esc(d.feed_source)}</td><td>${pill(d.conflict_status,d.conflict_status=='Open'?'p-amb':'p-ok')}</td>
 <td>${d.conflict_status=='Open'?(isLive()&&!isPartner()?`<button class="btn sm ghost" data-a="dckeep" data-dc="${esc(d.id)}">Keep stored</button> <button class="btn sm ghost" data-a="dctake" data-dc="${esc(d.id)}">Take feed</button>`:''):`<span class="sub">${esc(name(d.decided_by))} · ${esc(when(d.decided_at))}</span>`}</td></tr>`).join('')}</tbody></table></div>`:'<div class="sub">None.</div>'}

/* ---------- reports ---------- */
let REP='category';
const REPORTS=[['category','Incidents by category'],['sla','SLA compliance by month'],['downgrades','Priority downgrades'],['resolution','Resolution methods'],['rootcause','Root causes'],['emergency','Emergency changes']];
let EM_FROM='',EM_TO='';
let DG_FROM='',DG_TO='';
let REP_MONTH='';
function reports(){const r=REPORTS.find(x=>x[0]==REP)||REPORTS[0];
 return `<h1>Reports</h1><div class="tabs">${REPORTS.map(([id,l])=>`<button data-rep="${id}" class="${id==r[0]?'on':''}">${esc(l)}</button>`).join('')}</div><div id="report">${window['rep_'+r[0]]()}</div>`}
document.addEventListener('click',e=>{const b=e.target.closest('[data-rep]');if(b){REP=b.dataset.rep;render()}});
window.rep_category=function(){const inc=kind('incident'),g={};
 for(const e of inc){const c=CATS().includes(e.category)?e.category:'Not yet mapped ('+(e.category||'blank')+')';const sc=e.subcategory||'(none)';(g[c]??={n:0,open:0,subs:{}}).n++;if(e.is_open==1)g[c].open++;g[c].subs[sc]=(g[c].subs[sc]||0)+1}
 return `<p class="sub">All incidents, open and closed, grouped under the five categories. Older incidents were mapped from their single-level category; the original value is kept on each record.</p>
 <table id="repcat"><thead><tr><th>Category</th><th>Subcategory</th><th class="n">Incidents</th><th class="n">Open</th></tr></thead><tbody>${Object.entries(g).sort().map(([c,x])=>`<tr><td><b>${esc(c)}</b></td><td></td><td class="n">${x.n}</td><td class="n">${x.open}</td></tr>`+Object.entries(x.subs).sort().map(([sc,n])=>`<tr><td></td><td>${esc(sc)}</td><td class="n">${n}</td><td></td></tr>`).join('')).join('')}</tbody></table>`};

/* T11: one report per field, so neither mixes the other's values */
const countBy=(attr,label,id)=>{const inc=kind('incident').filter(e=>e[attr]);const g={};for(const e of inc)g[e[attr]]=(g[e[attr]]||0)+1;const mx=Math.max(1,...Object.values(g));
 const pending=kind('incident').filter(e=>e.close_code_review=='Needs review').length;
 return `<p class="sub">${inc.length} incidents with a ${label.toLowerCase()}. ${pending} older incidents still need their close code sorted (Incidents, view "Close code: needs review").</p><table id="${id}"><thead><tr><th>${label}</th><th class="n">Incidents</th><th></th></tr></thead><tbody>${Object.entries(g).sort((a,b)=>b[1]-a[1]).map(([k,n])=>barRow(esc(k),n,mx,'var(--acc)')).join('')}</tbody></table>`};
window.rep_resolution=()=>countBy('resolution_method','Resolution method','represol');
window.rep_rootcause=()=>countBy('root_cause_code','Root cause','reproot');
/* T12: emergency change register for auditors */
function emRows(){const f=EM_FROM||'2000-01-01',t=EM_TO||'2999-12-31';return kind('change').filter(e=>e.change_type=='Emergency').filter(e=>{const d=String(e.implemented_at||e.opened_at).slice(0,10);return d>=f&&d<=t}).sort((a,b)=>String(a.implemented_at||a.opened_at).localeCompare(String(b.implemented_at||b.opened_at)))}
window.rep_emergency=function(){const rs=emRows();
 return `<div class="tools"><label>Implemented from <input id="emfrom" class="s" type="date" value="${esc(EM_FROM)}"></label><label>to <input id="emto" class="s" type="date" value="${esc(EM_TO)}"></label><button class="btn ghost" data-a="emcsv">Export CSV</button><span class="sub">${rs.length} emergency changes</span></div>
 <table id="repem"><thead><tr><th>Change</th><th>CI</th><th>Emergency approver</th><th>Authorised</th><th>Implemented</th><th>Review due</th><th>Reviewed</th><th>Outcome</th><th>Comment</th></tr></thead><tbody>${rs.map(e=>`<tr data-r="${esc(e.id)}" class="click"><td><b>${esc(e.number)}</b> ${esc(e.name)}</td><td>${esc(e.ci_name)}</td><td>${esc(name(e.emergency_approved_by)||name(e.approved_by)+' (normal approval)')}</td><td>${esc(when(e.emergency_authorised_at))}</td><td>${esc(when(e.implemented_at))}</td><td>${esc(when(e.pir_due))}</td><td>${esc(when(e.pir_at))}</td><td>${e.pir_outcome?esc(e.pir_outcome):e.pir_state?pill(e.pir_state.replace('Post-implementation review ',''),e.pir_state.includes('overdue')?'p-bad':'p-amb'):''}</td><td>${esc(e.pir_comment)}</td></tr>`).join('')||'<tr><td colspan="9" class="empty">None in this range.</td></tr>'}</tbody></table>`};
document.addEventListener('change',e=>{if(e.target.id=='emfrom'){EM_FROM=e.target.value;render()}if(e.target.id=='emto'){EM_TO=e.target.value;render()}});
function emCsv(){const q=v=>/[",\n]/.test(String(v??''))?'"'+String(v).replace(/"/g,'""')+'"':String(v??'');
 return ['change,name,ci,emergency_approver,authorised,implemented,review_due,reviewed,outcome,comment'].concat(emRows().map(e=>[e.number,e.name,e.ci_name,name(e.emergency_approved_by),e.emergency_authorised_at,e.implemented_at,e.pir_due,e.pir_at,e.pir_outcome,e.pir_comment].map(q).join(','))).join('\n')}
/* T6: each incident is measured against the target in force when it became that priority (sla_hours is computed per record) */
window.rep_sla=function(){const inc=kind('incident');const months=[...new Set(inc.map(e=>String(e.opened_at).slice(0,7)))].sort();
 const m=REP_MONTH||months[months.length-1]||'';const rows=inc.filter(e=>String(e.opened_at).slice(0,7)==m);
 return `<div class="tools"><label>Month opened <input id="repmonth" class="s" type="month" value="${esc(m)}"></label><span class="sub">${rows.length} incidents</span></div>
 <table id="repsla"><thead><tr><th>Priority</th><th>Target (h)</th><th class="n">Incidents</th><th class="n">Met</th><th class="n">Breached</th><th class="n">Still open, in time</th><th class="n">Compliance</th></tr></thead><tbody>
 ${['P1','P2','P3','P4'].flatMap(p=>{const ps=rows.filter(e=>e.priority==p);const tg=[...new Set(ps.map(e=>e.sla_hours))].sort((a,b)=>a-b);return(tg.length?tg:['']).map(t=>{const x=ps.filter(e=>t===''||e.sla_hours==t);
  const met=x.filter(e=>e.sla_state=='Met').length,br=x.filter(e=>e.sla_state=='Breached').length,op=x.length-met-br;
  return `<tr data-p="${p}"><td>${pill(p)}</td><td class="n">${t}</td><td class="n">${x.length}</td><td class="n">${met}</td><td class="n">${br}</td><td class="n">${op}</td><td class="n">${met+br?Math.round(met/(met+br)*100)+'%':''}</td></tr>`})}).join('')}</tbody></table>
 <p class="sub">P1 target: ${esc(APP.sla_p1_before)}h for P1s opened before ${esc(APP.sla_p1_from)}, ${esc(APP.sla_p1)}h for P1s opened or raised to P1 from then (app.csv sla_p1_before, sla_p1, sla_p1_from).</p>`};
document.addEventListener('change',e=>{if(e.target.id=='repmonth'){REP_MONTH=e.target.value;render()}});

/* T8: priority downgrades, read from the append-only store: every impact/urgency change is a stored row with its time and author */
function prioOf(imp,urg){const e={impact:imp,urgency:urg};for(const cf of DATA.computed.filter(c=>c.kind=='incident'&&(c.name=='pscore'||c.name=='priority')))e[cf.name]=ev(X(cf.expr),e,{});return e.priority}
const whoOf=r=>r.by?name(r.by):(/\(([^)]+)\)$/.exec(r.source||'')||[])[1]||r.source;
function downgrades(){const out=[],byEnt={};
 for(const r of DATA.store)if(r.entity.startsWith('incident:')&&(r.attr=='impact'||r.attr=='urgency'))(byEnt[r.entity]??=[]).push(r);
 for(const[id,rs]of Object.entries(byEnt)){rs.sort((a,b)=>a.learned_at.localeCompare(b.learned_at)||a.id-b.id);let cur={},prev=null;
  const times=[...new Set(rs.map(r=>r.learned_at))];
  for(const t of times){const at=rs.filter(r=>r.learned_at==t);for(const r of at)cur[r.attr]=r.value;const p=cur.impact&&cur.urgency?prioOf(cur.impact,cur.urgency):null;
   if(prev&&p&&p>prev)out.push({id,number:(S.ents[id]||{}).number||id,name:(S.ents[id]||{}).name||'',when:t,who:whoOf(at[at.length-1]),from:prev,to:p,source:at[at.length-1].source});if(p)prev=p}}
 return out.sort((a,b)=>b.when.localeCompare(a.when))}
function dgRange(){const to=DG_TO||DATA.today.slice(0,10);const d=new Date(to+'T00:00:00Z');d.setUTCDate(d.getUTCDate()-90);return[DG_FROM||d.toISOString().slice(0,10),to]}
window.rep_downgrades=function(){const[f,t]=dgRange();const rows=downgrades().filter(x=>x.when.slice(0,10)>=f&&x.when.slice(0,10)<=t&&canSee(S.ents[x.id]));
 return `<div class="tools"><label>From <input id="dgfrom" class="s" type="date" value="${esc(f)}"></label><label>To <input id="dgto" class="s" type="date" value="${esc(t)}"></label><button class="btn ghost" data-a="dgcsv">Export CSV</button><span class="sub">${rows.length} downgrades</span></div>
 <p class="sub">Every lowering of an incident's priority (impact or urgency change), from the store's history. Stored rows are never edited or deleted; replaced values stay in the audit trail.</p>
 <table id="repdg"><thead><tr><th>Incident</th><th>Short description</th><th>When</th><th>Who</th><th>From</th><th>To</th><th>Source</th></tr></thead><tbody>${rows.map(x=>`<tr data-r="${esc(x.id)}" class="click"><td><b>${esc(x.number)}</b></td><td>${esc(x.name)}</td><td>${esc(when(x.when))}</td><td>${esc(x.who)}</td><td>${pill(x.from)}</td><td>${pill(x.to)}</td><td class="sub">${esc(x.source)}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">No downgrades in this range.</td></tr>'}</tbody></table>`};
function dgCsv(){const[f,t]=dgRange();const q=v=>/[",\n]/.test(String(v))?'"'+String(v).replace(/"/g,'""')+'"':String(v);
 return ['incident,short_description,changed_at_utc,changed_by,from_priority,to_priority,source'].concat(downgrades().filter(x=>x.when.slice(0,10)>=f&&x.when.slice(0,10)<=t&&canSee(S.ents[x.id])).map(x=>[x.number,x.name,x.when,x.who,x.from,x.to,x.source].map(q).join(','))).join('\n')}
document.addEventListener('change',e=>{if(e.target.id=='dgfrom'){DG_FROM=e.target.value;render()}if(e.target.id=='dgto'){DG_TO=e.target.value;render()}});
/* T8: an incident as it was at a chosen moment (recorded time): what the desk showed then */
let ASOF_AT='';
function asOfCard(e){if(e.kind!='incident')return'';let body='';
 if(ASOF_AT){const t=ASOF_AT.slice(0,16)+'Z',x=core.stateAt(t,ME).ents[e.id];
  body=x?`<table id="asof-tbl"><tbody><tr><td>Priority</td><td>${pill(x.priority)}</td></tr><tr><td>Status</td><td>${pill(x.status)}</td></tr><tr><td>Assignment group</td><td>${esc(name(x.assignment_group)||'(none)')}</td></tr><tr><td>Resolution due</td><td>${esc(when(x.sla_due))}</td></tr><tr><td>SLA</td><td>${pill(x.sla_state)}</td></tr></tbody></table>`:'<div class="sub" id="asof-tbl">The incident did not exist yet at that time.</div>'}
 return `<div class="card" style="margin-top:14px"><h3 style="margin-top:0">As it was at</h3><div class="tools"><input id="asofat" class="s" type="datetime-local" value="${esc(ASOF_AT)}"><span class="sub">UTC, recorded time</span></div>${body}</div>`}
document.addEventListener('change',e=>{if(e.target.id=='asofat'){ASOF_AT=e.target.value;render()}});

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
 const row=r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-vio'):pill('path','')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td><td class="sub">${esc([r.effective_from&&'from '+r.effective_from,r.effective_to&&'until '+r.effective_to].filter(Boolean).join(' '))}</td></tr>`;
 return `<h1>Rules & dictionary</h1><p class="sub">The whole business logic is these CSV rows: ${DATA.dictionary.length} dictionary terms, ${DATA.rules.length} rules, ${DATA.computed.length} computed fields, ${DATA.views.length} saved views. Edit a row, rebuild, and the app changes.</p>
 <h2>Workflow rules (a path lists a legal move; a guard must also hold)</h2><div class="tbl"><table id="rtable-rules"><thead><tr><th>Attr</th><th>From</th><th>To</th><th>Type</th><th>Requires</th><th>Message</th><th>In force</th></tr></thead><tbody>${st.concat(other).map(row).join('')}</tbody></table></div>
 <h2 style="margin-top:18px">Computed fields</h2><div class="tbl"><table><thead><tr><th>Kind</th><th>Name</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.name)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>
 <h2 style="margin-top:18px">Dictionary</h2><div class="tbl"><table id="dtable"><thead><tr><th>Attr</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th><th>Owner</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td class="sub">${esc(d.allowed)}</td><td class="sub">${esc(d.blank_meaning)}</td><td>${esc(d.owner)}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- render ---------- */
/* links: #rec/<record id> opens a record, if the person acting may see it */
function openFromHash(){const h=decodeURIComponent(location.hash.slice(1));if(!h.startsWith('rec/'))return;const id=h.slice(4);S=core.stateAt(T,ME);
 const e=S.ents[id];if(!e||!canSee(e)){OPEN=null;render();toast(e?'Access refused: you can\'t open '+(e.number||id):'No such record',true);return}
 VIEW=navOf(e.kind)||VIEW;OPEN=id;render()}
window.addEventListener('hashchange',openFromHash);
function render(){S=S||core.stateAt(T,ME);S=core.stateAt(T,ME);if(OPEN&&!canSee(S.ents[OPEN]))OPEN=null;header();nav();
 const main=KINDS[VIEW]?list(VIEW):VIEW=='import'?importer():VIEW=='reports'?reports():VIEW=='exceptions'?exceptionsScreen():VIEW=='holds'?holds():VIEW=='audit'?audit():VIEW=='rules'?rules():dashboard();
 $('main').innerHTML=main;
 const ws=$('ws');if(CREATE){$('wsin').innerHTML=creator();ws.className='ws open'}else if(KEEP&&OPEN){ws.className='ws open'}else if(OPEN&&S.ents[OPEN]){const sc=$('wsin').scrollTop;$('wsin').innerHTML=record();ws.className='ws open';$('wsin').scrollTop=sc}else ws.className='ws'}
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&(OPEN||CREATE)){OPEN=null;CREATE=null;render()}});
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;CREATE=null;render()}});
refresh();if(runReminders())refresh();openFromHash();
window.rowappState=()=>S;window.rowappGate=(entity,attr,value)=>core.gate([{entity,attr,value}],ME);window.deskline={core,act,runReminders,dgCsv,setClock:c=>{CLOCK=c},setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
