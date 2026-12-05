/* Northgate Service Desk: screens only. All data, rules and history live in the DERPYBase row store (rowcore.js +
   pack CSVs). Every change goes through core.commit(), so the dictionary, rules.csv and the kernel's holds decide it.
   Code-only logic here is presentation: layout, form wiring, id allocation, which fields each form shows. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'northgate-sd-v1'});
const replayed=core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('northgate-me')||'person:ines'}catch(e){return'person:ines'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),KIND='incident',IV='open',Q='',AQ='',OPEN=null,HOLDF='',SORT={c:'priority',d:1};
const isLive=()=>T==null;
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const name=id=>{const e=S.ents[id];return e?(e.name||e.short_desc||id):(id||'')};
const when=t=>t?String(t).replace('T',' ').replace('Z',''):'';
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',5000)}
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Service desk web ('+name(ME)+')',me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits')&&!h.why.startsWith('part of'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
const PILL={'New':'p-blue','In progress':'p-amb','On hold':'p-vio','Resolved':'p-ok','Closed':'','Canceled':'','Awaiting approval':'p-vio','Approved':'p-ok','Rejected':'p-bad','Fulfilled':'p-ok',
 'Assess':'p-blue','Authorize':'p-vio','Scheduled':'p-blue','Implement':'p-amb','Review':'p-vio','Investigating':'p-amb','Known error':'p-vio'};
const pill=(s,c)=>s?`<span class="pill ${c??PILL[s]??''}">${esc(s)}</span>`:'';
const PRI={P1:'p-bad',P2:'p-amb',P3:'p-blue',P4:''};
const priPill=p=>pill(p,PRI[p]);
const slaPill=s=>s=='breached'?pill('Breached','p-bad'):s=='at risk'?pill('At risk','p-amb'):s=='met'?pill('Met','p-ok'):s=='ok'?pill('On track','p-ok'):s=='paused'?pill('Paused','p-vio'):'';
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const staff=()=>people().filter(p=>p.role!='Requester');
const groups=()=>kind('group').sort((a,b)=>a.name.localeCompare(b.name));

/* header */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the desk as it was believed at <b>${esc(when(T))}</b>. Records, statuses and holds are replayed from the store's two clocks; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('northgate-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};

/* nav */
const NAV=[['dashboard','Dashboard'],['tickets','Tickets'],['new','New incident'],['cmdb','Configuration items'],['kb','Knowledge base'],['exceptions','Exceptions & holds'],['audit','Audit trail'],['rules','Rules & dictionary']];
function nav(){const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const cnt={tickets:['incident','request','change','problem'].reduce((n,k)=>n+kind(k).filter(e=>e.open_flag=='open').length,0),exceptions:holds.length,cmdb:kind('ci').length,kb:kind('kb').length};
 $('nav').innerHTML='<h4>Service desk</h4>'+NAV.map(([id,l],i)=>(i==5?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* dashboard */
function dashboard(){const inc=kind('incident'),open=inc.filter(i=>i.open_flag=='open');
 const br=open.filter(i=>i.sla=='breached'),ar=open.filter(i=>i.sla=='at risk'),un=open.filter(i=>!i.assignee);
 const closed=inc.filter(i=>i.status=='Resolved'||i.status=='Closed'),met=closed.filter(i=>i.sla=='met');
 const reqs=kind('request').filter(r=>r.open_flag=='open'),chg=kind('change').filter(c=>c.open_flag=='open'),pr=kind('problem').filter(p=>p.open_flag=='open');
 const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const card=(l,v,d,bad)=>`<div class="card kpi"><div class="l">${l}</div><div class="v" ${bad&&v?'style="color:var(--warn)"':''}>${v}</div><div class="d">${d}</div></div>`;
 const bars=['P1','P2','P3','P4'].map(p=>{const n=open.filter(i=>i.priority==p).length;return`<div style="display:flex;gap:8px;align-items:center;margin:6px 0">${priPill(p)}<div style="flex:1;background:var(--chip);border-radius:4px"><div style="width:${Math.min(100,n*8)}%;min-width:2px;height:10px;border-radius:4px;background:var(--acc)"></div></div><b>${n}</b></div>`}).join('');
 const byG=groups().filter(g=>g.id!='g:change').map(g=>`<tr><td>${esc(g.name)}</td><td class="n">${open.filter(i=>i.assignment_group==g.id).length}</td><td class="n">${open.filter(i=>i.assignment_group==g.id&&i.sla=='breached').length}</td></tr>`).join('');
 return `<h1>Service desk overview</h1><p class="sub">${esc(APP.entity_name)} · as of ${esc(when(APP.today))}</p>
 <div class="grid g4">${card('Open incidents',open.length,`${un.length} unassigned`)}${card('SLA breached',br.length,`${ar.length} more at risk`,1)}${card('Resolved within SLA',closed.length?Math.round(100*met.length/closed.length)+'%':'-',`${met.length} of ${closed.length} resolved`)}${card('Held at the gate',holds.length,'changes the rules refused to apply',1)}</div>
 <div class="grid g4" style="margin-top:14px">${card('Open requests',reqs.length,`${reqs.filter(r=>r.status=='Awaiting approval').length} awaiting approval`)}${card('Open changes',chg.length,`${chg.filter(c=>c.status=='Scheduled').length} scheduled`)}${card('Open problems',pr.length,`${pr.filter(p=>p.status=='Known error').length} known errors`)}${card('Configuration items',kind('ci').length,`${kind('ci').filter(c=>c.open_incidents>0).length} with open incidents`)}</div>
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>Open incidents by priority</h2>${bars}<p class="sub">Priority is computed from impact and urgency (computed.csv), never typed.</p></div>
 <div class="card"><h2>Workload by group</h2><table><thead><tr><th>Group</th><th class="n">Open</th><th class="n">Breached</th></tr></thead><tbody>${byG}</tbody></table></div></div>
 <h3>Most urgent open incidents</h3>${table('incident',open.filter(i=>i.sla=='breached'||i.priority=='P1').sort(cmpPri).slice(0,6))}
 <h3>Recent activity</h3><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&r.attr=='status').sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,8).map(r=>`<li><a href="#" data-r="${esc(r.entity)}">${esc(r.entity.split(':')[1])}</a> ${esc(name(r.entity))} moved to ${pill(r.value)} <span class="sub">${esc(when(r.learned_at))} · ${esc(r.source)}</span></li>`).join('')}</ul>`}
const cmpPri=(a,b)=>String(a.priority||'').localeCompare(String(b.priority||''))||String(a.opened_at).localeCompare(String(b.opened_at));

/* tickets */
const COLS={incident:[['id','Number'],['short_desc','Summary'],['priority','Priority'],['status','Status'],['sla','SLA'],['assignee_name','Assignee'],['group_name','Group']],
 request:[['id','Number'],['short_desc','Item'],['cost','Cost'],['status','Status'],['requester_name','Requested by'],['approver_role','Approver role']],
 change:[['id','Number'],['short_desc','Summary'],['change_type','Type'],['risk','Risk'],['status','Status'],['planned_start','Planned start'],['ci_name','Config item']],
 problem:[['id','Number'],['short_desc','Summary'],['status','Status'],['incidents','Incidents'],['assignee_name','Owner'],['group_name','Group']]};
const cell=(e,c)=>c=='id'?`<b>${esc(e.id.split(':')[1])}</b>`:c=='priority'?priPill(e.priority):c=='status'?pill(e.status):c=='sla'?slaPill(e.sla):c=='cost'?'$'+num(e.cost).toFixed(2):c=='incidents'?String(e.incidents):esc(e[c]??'');
function table(k,rows){if(!rows.length)return'<div class="empty">Nothing here.</div>';const cols=COLS[k];
 return `<div class="tbl"><table><thead><tr>${cols.map(([c,l])=>`<th data-sort="${c}">${l}</th>`).join('')}</tr></thead><tbody>${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}">${cols.map(([c])=>`<td>${cell(e,c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`}
function tickets(){const all=kind(KIND);let rows=all;const v=DATA.views.find(x=>x.id==IV);
 if(KIND=='incident'&&v&&v.filter){const f=X(v.filter);rows=all.filter(e=>{try{return ev(f,e,S)}catch(_){return false}})}
 if(Q)rows=rows.filter(e=>(e.id+' '+e.short_desc+' '+(e.requester_name||'')+' '+(e.assignee_name||'')).toLowerCase().includes(Q.toLowerCase()));
 rows=rows.slice().sort((a,b)=>{const x=a[SORT.c]??'',y=b[SORT.c]??'';return(String(x).localeCompare(String(y))||String(a.opened_at).localeCompare(String(b.opened_at)))*SORT.d});
 return `<h1>Tickets</h1><div class="tabs">${['incident','request','change','problem'].map(k=>`<button data-k="${k}" class="${k==KIND?'on':''}">${k[0].toUpperCase()+k.slice(1)}s <span class="sub">${kind(k).filter(e=>e.open_flag=='open').length} open</span></button>`).join('')}</div>
 ${KIND=='incident'?`<div class="tabs" id="views">${DATA.views.map(x=>`<button data-iv="${x.id}" class="${x.id==IV?'on':''}">${esc(x.label)}</button>`).join('')}</div>`:''}
 <div class="tools"><input class="s" id="q" placeholder="Search number, summary, person" value="${esc(Q)}" style="width:300px" aria-label="Search tickets"><span class="sub">${rows.length} shown</span></div>${table(KIND,rows)}`}

/* workspace */
const FIELDS={incident:['category','impact','urgency','assignment_group','assignee','hold_reason','resolution_code','resolution_notes','cause','confirmed'],
 request:['assignment_group','assignee','approver'],
 change:['assignment_group','assignee','approver','risk','backout_plan','planned_start','planned_end','outcome'],
 problem:['assignment_group','assignee','root_cause','workaround']};
const PERSONF=new Set(['assignee','approver']);
const LABEL=a=>(DATA.dictionary.find(d=>d.attr==a)||{}).meaning||a;
let DRAFT=null;
function input(a,v){const d=core.DIC[a];const id='f_'+a;if(DRAFT&&DRAFT.id==OPEN&&a in DRAFT.v)v=DRAFT.v[a];
 if(a=='assignment_group')return`<select class="s" id="${id}"><option value="">(none)</option>${groups().map(g=>`<option value="${g.id}" ${g.id==v?'selected':''}>${esc(g.name)}</option>`).join('')}</select>`;
 if(PERSONF.has(a))return`<select class="s" id="${id}"><option value="">(none)</option>${staff().map(p=>`<option value="${p.id}" ${p.id==v?'selected':''}>${esc(p.name)} (${esc(p.role)})</option>`).join('')}</select>`;
 if(d.type=='code')return`<select class="s" id="${id}">${d.blank_meaning?'<option value="">(blank)</option>':''}${core.allowed(a).map(o=>`<option ${o==v?'selected':''}>${esc(o)}</option>`).join('')}</select>`;
 if(d.type=='date')return`<input class="s" type="date" id="${id}" value="${esc(v)}">`;
 return`<input class="s" id="${id}" value="${esc(v)}">`}
function nextStates(e){const seen=new Set();return DATA.rules.filter(r=>r.attr=='status'&&r.mode!='guard'&&r.from==e.status&&r.to!='*').filter(r=>{if(seen.has(r.to))return false;try{if(r.requires&&!ev(X(r.requires),e,S))return false}catch(_){return false}seen.add(r.to);return true}).map(r=>r.to)}
const STEPS={incident:['New','In progress','Resolved','Closed'],request:['New','Awaiting approval','Approved','In progress','Fulfilled','Closed'],change:['New','Assess','Authorize','Scheduled','Implement','Review','Closed'],problem:['New','Investigating','Known error','Resolved','Closed']};
const hist=id=>DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>`<div><b>${esc(r.attr)}</b> ${r.superseded_at?`<span class="old">${esc(r.value??'(blank)')}</span>`:esc(r.value??'(blank)')}<br><span class="sub">${esc(when(r.learned_at))} · ${esc(r.source)}</span></div>`).join('');
const holdsFor=id=>DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits')&&!h.reason.startsWith('part of'));
function ws(id){const e=S.ents[id];if(!e)return`<div class="wshead"><button class="x" data-a="close">×</button><h1>Not in the store at this time</h1></div>`;
 const k=e.kind,cs=(S.incoming[id+'|on']||[]).map(c=>S.ents[c]).filter(Boolean).sort((a,b)=>a._meta.body.learned_at.localeCompare(b._meta.body.learned_at));
 const steps=STEPS[k],ix=steps.indexOf(e.status),ns=isLive()?nextStates(e):[];
 const f=(FIELDS[k]||[]).map(a=>`<label>${esc(LABEL(a))}${input(a,e[a]??'')}</label>`).join('');
 const hs=holdsFor(id);
 const info=[['Requester',e.requester_name],['Priority',e.priority&&priPill(e.priority)],['SLA',slaPill(e.sla)],['Resolve target',e.target_h&&e.target_h+' h'],['Elapsed',e.elapsed_h!==''&&e.elapsed_h!=null&&e.elapsed_h+' h'],['Config item',e.ci_name],['Opened',when(e.opened_at)],['Cost',e.cost&&'$'+num(e.cost).toFixed(2)],['Needs approval',e.needs_approval],['Change type',e.change_type],['Linked problem',e.problem&&name(e.problem)]].filter(x=>x[1]);
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1 id="wsTitle">${esc(id.split(':')[1])} · ${esc(e.short_desc)}</h1><div>${pill(e.status)} ${priPill(e.priority)} ${slaPill(e.sla)}</div>
  <div class="steps">${steps.map((s,i)=>`<div class="${i<ix?'done':''} ${i==ix?'cur':''}">${esc(s)}</div>`).join('')}</div></div>
 <div class="wsbody"><div><div class="card"><h2>Details</h2><p>${esc(e.description||'')}</p><div class="form" id="wsform">${f}</div>
  ${isLive()?`<div class="tools" style="margin-top:12px"><button class="btn" data-a="save">Save fields</button>${ns.map(s=>`<button class="btn ghost" data-a="go" data-to="${esc(s)}">Move to ${esc(s)}</button>`).join('')}</div>`:''}
  <div id="verdict" class="verdict" style="display:none"></div></div>
  <div class="card" style="margin-top:14px"><h2>Comments and work notes</h2>${cs.map(c=>`<div class="comment"><b>${esc(name(c.author))}</b> <small>${esc(c.visibility)} · ${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<div class="sub">No comments yet.</div>'}
  ${isLive()?`<div class="tools"><input class="s" id="cbody" placeholder="Add a comment" style="flex:1" aria-label="Comment"><select class="s" id="cvis"><option>Public</option><option>Work note</option></select><button class="btn" data-a="comment">Add</button></div>`:''}</div></div>
 <div><div class="card recbox"><h2>Summary</h2><dl>${info.map(([a,b])=>`<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl></div>
  ${hs.length?`<div class="card" style="margin-top:14px"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr)} = ${esc(h.value||'(blank)')}<br>${esc(h.reason)}<br><span class="sub">${esc(when(h.held_at))}</span></div>`).join('')}</div>`:''}
  <div class="card" style="margin-top:14px"><h2>History <span class="sub">every row, with source</span></h2><div class="hist">${hist(id)}</div></div></div></div>`}
function drawWs(){if(!OPEN){$('ws').className='ws';return}$('wsin').innerHTML=ws(OPEN);$('ws').className='ws open'}
function formChanges(e){const rows=[];for(const a of FIELDS[e.kind]||[]){const el=$('f_'+a);if(!el)continue;const v=el.value.trim();const cur=e[a]??'';if(v!==cur){if(v===''&&!core.DIC[a].blank_meaning&&!cur)continue;rows.push({entity:e.id,attr:a,value:v})}}return rows}
function wsAction(a,btn){const id=OPEN,e=S.ents[id];
 if(a=='close'){OPEN=null;DRAFT=null;drawWs();return}
 if(a=='comment'){const b=($('cbody').value||'').trim();if(!b){toast('Write something first',true);return}
  const n=Math.max(0,...Object.keys(S.ents).filter(x=>x.startsWith('comment:W-')).map(x=>parseInt(x.slice(10))||0))+1,cid='comment:W-'+n;
  act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'author',value:ME},{entity:cid,attr:'visibility',value:$('cvis').value},
   {entity:'edge:'+cid,attr:'from',value:cid},{entity:'edge:'+cid,attr:'kind',value:'on'},{entity:'edge:'+cid,attr:'to',value:id},{entity:'edge:'+cid,attr:'rule',value:'added from the desk'}],'Comment');drawWs();return}
 let rows=formChanges(e);
 if(a=='go'){const to=btn.dataset.to;rows.push({entity:id,attr:'status',value:to});
  const stamp=(attr)=>{if(!(rows.some(r=>r.attr==attr))&&!(e[attr]))rows.push({entity:id,attr,value:APP.today})};
  if(to=='Resolved'&&e.kind=='incident')stamp('resolved_at');if(to=='Fulfilled')stamp('fulfilled_at')}
 else if(!rows.length){toast('No field changed');return}
 const r=act(rows,a=='go'?'Moved to '+btn.dataset.to:'Fields saved');
 DRAFT=r&&(r.held.length||r.refused.length)?{id,v:Object.fromEntries(rows.map(x=>[x.attr,x.value]))}:null;drawWs();
 if(r){const v=$('verdict');if(v){const bad=r.held.concat(r.refused.map(x=>({why:x,code:'REFUSED'}))).filter(h=>!(h.why||'').startsWith('waits'));v.style.display='block';v.className='verdict '+(bad.length?'bad':'ok');v.innerHTML=bad.length?bad.map(h=>`<b>${esc(h.code)}</b> ${esc(h.why)}`).join('<br>'):'Accepted by the gate.'}}}
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs();return}const b=e.target.closest('[data-a]');if(b&&!b.disabled)wsAction(b.dataset.a,b)});
$('wsin').addEventListener('click',e=>{const r=e.target.closest('[data-r]');if(r){e.preventDefault();OPEN=r.dataset.r;drawWs()}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});

/* new incident */
function newInc(){const opt=(a)=>core.allowed(a).map(o=>`<option>${esc(o)}</option>`).join('');
 return `<h1>New incident</h1><p class="sub">Priority, SLA target and the starting status come from the pack's rules; the gate decides whether it is accepted.</p>
 <div class="card"><div class="form">
 <label>Summary<input class="s" id="n_short" placeholder="What is wrong?"></label><label>Requester<select class="s" id="n_req">${people().filter(p=>p.role=='Requester').map(p=>`<option value="${p.id}">${esc(p.name)}</option>`).join('')}</select></label>
 <label>Category<select class="s" id="n_cat">${opt('category')}</select></label><label>Channel<select class="s" id="n_ch">${opt('channel')}</select></label>
 <label>Impact<select class="s" id="n_imp"><option>Medium</option><option>High</option><option>Low</option></select></label><label>Urgency<select class="s" id="n_urg"><option>Medium</option><option>High</option><option>Low</option></select></label>
 <label>Configuration item<select class="s" id="n_ci"><option value="">(none)</option>${kind('ci').map(c=>`<option value="${c.id}">${esc(c.name)}</option>`).join('')}</select></label>
 <label>Assignment group<select class="s" id="n_grp">${groups().map(g=>`<option value="${g.id}">${esc(g.name)}</option>`).join('')}</select></label>
 </div><label style="display:grid;gap:3px;margin-top:10px;font-size:12px;color:var(--soft)">Description<textarea class="s" id="n_desc" rows="3"></textarea></label>
 <div class="tools" style="margin-top:12px"><button class="btn" id="n_go">Create incident</button></div></div>`}
function createInc(){const v=x=>($(x).value??'').trim();
 const n=Math.max(10100,...Object.keys(S.ents).filter(x=>x.startsWith('incident:INC')).map(x=>parseInt(x.slice(12))||0),...DATA.holds.filter(h=>h.entity.startsWith('incident:INC')).map(h=>parseInt(h.entity.slice(12))||0))+1;
 const id='incident:INC'+String(n).padStart(7,'0');const E=(a,x)=>({entity:id,attr:a,value:x});
 const rows=[E('kind','incident'),E('short_desc',v('n_short')),E('description',v('n_desc')||v('n_short')),E('category',v('n_cat')),E('channel',v('n_ch')),E('impact',v('n_imp')),E('urgency',v('n_urg')),E('status','New'),E('requester',v('n_req')),E('assignment_group',v('n_grp')),E('assignee',''),E('opened_at',APP.today)];
 if(v('n_ci')){const ed='edge:'+id.split(':')[1]+':ci';rows.push({entity:ed,attr:'from',value:id},{entity:ed,attr:'kind',value:'affects'},{entity:ed,attr:'to',value:v('n_ci')},{entity:ed,attr:'rule',value:'set by service desk'})}
 const r=act(rows,'Incident '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length){KIND='incident';IV='all';VIEW='tickets';OPEN=id;render()}}

/* cmdb, kb */
function cmdb(){return `<h1>Configuration items</h1><div class="tbl"><table><thead><tr><th>Name</th><th>Type</th><th>Environment</th><th>Criticality</th><th>Health</th><th>Support group</th><th class="n">Open incidents</th></tr></thead><tbody>${kind('ci').sort((a,b)=>a.name.localeCompare(b.name)).map(c=>`<tr><td><b>${esc(c.name)}</b></td><td>${esc(c.ci_type)}</td><td>${esc(c.env)}</td><td>${pill(c.criticality,c.criticality=='High'?'p-bad':c.criticality=='Medium'?'p-amb':'')}</td><td>${esc(c.health)}</td><td>${esc(c.group_name)}</td><td class="n">${c.open_incidents}</td></tr>`).join('')}</tbody></table></div>`}
function kb(){return `<h1>Knowledge base</h1>${kind('kb').sort((a,b)=>a.id.localeCompare(b.id)).map(k=>`<div class="card" style="margin-bottom:10px"><h2>${esc(k.name)} ${pill(k.kb_state,k.kb_state=='Published'?'p-ok':'p-amb')}</h2><p>${esc(k.body)}</p><span class="sub">${esc(k.id.split(':')[1])} · by ${esc(name(k.author))}</span></div>`).join('')}`}

/* exceptions, audit, rules */
function exceptions(){const hs=DATA.holds.filter(h=>!T||h.held_at<=T);const codes=[...new Set(hs.map(h=>h.code))].sort();
 const root=hs.filter(h=>!h.reason.startsWith('waits')&&!h.reason.startsWith('part of')&&(!HOLDF||h.code==HOLDF));
 return `<h1>Exceptions &amp; holds</h1><p class="sub">Changes the gate would not apply. They are kept with their reason, never silently dropped. ${hs.length} held rows from ${root.length?'':'0'}${hs.filter(h=>!h.reason.startsWith('waits')&&!h.reason.startsWith('part of')).length} causes.</p>
 <div class="tabs" id="hf"><button data-hf="" class="${!HOLDF?'on':''}">All</button>${codes.map(c=>`<button data-hf="${c}" class="${c==HOLDF?'on':''}">${c}</button>`).join('')}</div>
 <div class="tbl"><table><thead><tr><th>Recorded</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Why</th><th>Source</th></tr></thead><tbody>${root.map(h=>`<tr class="click" data-r="${esc(h.entity)}"><td>${esc(when(h.held_at))}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(h.entity.split(':')[1])}</td><td>${esc(h.attr)}</td><td>${esc(h.value||'(blank)')}</td><td>${esc(h.reason)}</td><td>${esc(h.source_row)}</td></tr>`).join('')}</tbody></table></div>`}
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!AQ||(r.entity+' '+name(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">${DATA.store.length} rows in the store (${DATA.store.filter(r=>r.superseded_at).length} archived). ${replayed?replayed+' page changes replayed from this browser through the gate.':''}</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table><thead><tr><th>#</th><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Replaced at</th></tr></thead><tbody>${rows.map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(r.entity.split(':').pop())}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The business rules are these rows (the pack's CSVs); this page and the build run the same gate over them.</p>
 <div class="card"><h2>Workflow rules <span class="sub">rules.csv</span></h2><div class="tbl"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Type</th><th>Requires</th><th>Message when it fails</th></tr></thead><tbody>${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-amb'):pill('path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>Thresholds <span class="sub">app.csv</span></h2><table><tbody>${['sla_p1','sla_p2','sla_p3','sla_p4','autoclose_days','manager_limit','auto_approve'].map(k=>`<tr><td><code>param('${k}')</code></td><td>${esc(APP[k])}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields <span class="sub">computed.csv</span></h2><table><thead><tr><th>On</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv: the gate</span></h2><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td><code>${esc(d.attr)}</code></td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc(d.allowed)}</td></tr>`).join('')}</tbody></table></div>`}

const VIEWS={dashboard,tickets,new:newInc,cmdb,kb,exceptions,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function keepFocus(id,set){const p=$(id).selectionStart;set($(id).value);render();const n=$(id);n.focus();n.setSelectionRange(p,p)}
function bind(){
 if($('q'))$('q').oninput=()=>keepFocus('q',v=>Q=v);
 if($('aq'))$('aq').oninput=()=>keepFocus('aq',v=>AQ=v);
 if($('n_go'))$('n_go').onclick=createInc;
 if($('export'))$('export').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([core.exportCsv()],{type:'text/csv'}));a.download='rows-page-changes.csv';a.click()};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
$('main').addEventListener('click',e=>{const t=e.target;let b;
 if(b=t.closest('[data-k]')){KIND=b.dataset.k;render();return}
 if(b=t.closest('[data-iv]')){IV=b.dataset.iv;render();return}
 if(b=t.closest('[data-hf]')){HOLDF=b.dataset.hf;render();return}
 if(b=t.closest('th[data-sort]')){const c=b.dataset.sort;SORT=SORT.c==c?{c,d:-SORT.d}:{c,d:1};render();return}
 if(b=t.closest('[data-r]')){e.preventDefault();OPEN=b.dataset.r;drawWs()}});
window.rowappState=()=>S;window.rowappGate=(entity,attr,value)=>core.gate([{entity,attr,value}],ME);
window.northgate={core,DATA};
refresh();
