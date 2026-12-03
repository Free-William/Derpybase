/* Trackline: the app-specific screens. All business data and state live in the row store (rowcore.js); every
   change goes through core.commit() or core.resolve(), so the dictionary, rules.csv and the holds decide it. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'trackline-v1'});
core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('trackline-me')||'person:priya'}catch(e){return'person:priya'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'board'),RV='all',Q='',OPEN=null,BASE={},HOLDF='',AQ='';
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const initials=id=>name(id).split(' ').map(w=>w[0]).join('').slice(0,2);
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const SRC=()=>name(ME)+' (web)';
const dis=()=>isLive()?'':'disabled';
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
let LAST=null;
function report(r,label){LAST=r;
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));refresh();return r}
/* one door: every user action is one change to the store, gated. base = the value the person saw. */
function act(rows,label){if(!isLive()){toast('Return to Live to make changes',true);return null}
 return report(core.commit(rows,{source:SRC(),me:ME,label}),label)}
const PILL={'Done':'p-ok','Closed':'p-ok','In Review':'p-blue','In Progress':'p-amb','Active':'p-amb','To Do':'','Planned':'','Cancelled':'p-bad',
 Highest:'p-bad',High:'p-amb',Medium:'',Low:'p-blue',Lowest:'p-blue',Bug:'p-bad',Story:'p-ok',Task:'p-blue',Epic:'p-vio'};
const pill=(s,cls)=>s?`<span class="pill ${cls??PILL[s]??''}">${esc(s)}</span>`:'';
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const issues=()=>kind('issue').sort((a,b)=>(parseInt(a.key.split('-')[1])||0)-(parseInt(b.key.split('-')[1])||0));
const baseOf=v=>v===undefined?'':(v===''?'(blank)':v);

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.subtitle;document.title=APP.title;
function header(){const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');
 $('banner').innerHTML=T==null?'':`Viewing Trackline as it was known at <b>${esc(when(T))}</b>. Values, statuses, sign-offs and holds are replayed from recorded time; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('trackline-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};

/* ---------- nav ---------- */
const NAV=[['board','Sprint board'],['backlog','Issues'],['sprints','Sprints'],['holds','Holds & conflicts'],['signoff','Sign-offs'],['audit','Audit trail'],['rules','Rules & dictionary']];
function nav(){const hs=core.holdsAt(T).filter(h=>!h.reason.startsWith('waits'));
 const cnt={backlog:issues().filter(i=>!['Done','Cancelled'].includes(i.status)).length,holds:hs.length,signoff:issues().filter(i=>i.unsigned||(core.signoff(i.id,T)?.changes.length)).length};
 $('nav').innerHTML='<h4>Work</h4>'+NAV.map(([id,l],i)=>(i==3?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='holds'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- board ---------- */
const COLS=['To Do','In Progress','In Review','Done'];
function issueCard(i){const so=core.signoff(i.id,T);const held=core.holdsAt(T).some(h=>h.entity==i.id&&!h.reason.startsWith('waits'));
 return `<div class="card issue" data-i="${esc(i.id)}"><div><b>${esc(i.key)}</b> ${esc(i.name)}</div><div class="meta">${pill(i.issue_type)}${pill(i.priority)}${i.points?`<span class="pill">${esc(i.points)} pt</span>`:''}
 ${i.overdue?pill('Overdue','p-bad'):''}${so?(so.changes.length?pill('Changed after sign-off','p-bad'):pill('Signed off','p-ok')):''}${held?pill('Held change','p-vio'):''}
 ${i.assignee?`<span class="av" title="${esc(name(i.assignee))}">${esc(initials(i.assignee))}</span>`:''}</div></div>`}
function activeSprint(){return kind('sprint').find(s=>s.status=='Active')}
function board(){const sp=activeSprint();
 if(!sp)return `<h1>Sprint board</h1><p class="empty">No sprint is active at this moment.</p>`;
 const its=issues().filter(i=>i.sprint==sp.id);
 return `<h1>${esc(sp.name)}</h1><p class="sub">${esc(sp.goal)} · ${esc(sp.start)} to ${esc(sp.end)} · ${sp.points_done} of ${sp.points_total} points done · ${sp.open_count} open</p>
 <div class="board">${COLS.map(c=>{const list=its.filter(i=>i.status==c||(c=='Done'&&i.status=='Cancelled'));
  return `<div class="col" data-col="${esc(c)}"><h4><span>${esc(c)}</span><span>${list.length}</span></h4>${list.map(issueCard).join('')||'<div class="empty">Nothing here</div>'}</div>`}).join('')}</div>`}

/* ---------- issues list ---------- */
function backlog(){const v=DATA.views.find(x=>x.id==RV)||DATA.views[0];let rows=issues();
 if(v.filter)rows=rows.filter(e=>{try{return ev(X(v.filter),e,S)}catch(_){return false}});
 if(Q)rows=rows.filter(e=>[e.key,e.name,name(e.assignee),e.labels,e.component].join(' ').toLowerCase().includes(Q.toLowerCase()));
 const opt=(a,blank)=>(blank?'<option value="">-</option>':'')+core.allowed(a).map(x=>`<option>${esc(x)}</option>`).join('');
 return `<h1>Issues</h1><p class="sub">Saved views are rows in views.csv; filters use the same expression language as the rules.</p>
 <div class="tabs">${DATA.views.map(x=>`<button data-rv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)}</button>`).join('')}</div>
 ${isLive()?`<div class="card" style="margin-bottom:12px"><h2>Create issue</h2><div class="form">
  <label>Summary<input class="s" id="n_name"></label><label>Type<select class="s" id="n_type">${opt('issue_type')}</select></label>
  <label>Priority<select class="s" id="n_pri">${opt('priority')}</select></label><label>Component<select class="s" id="n_comp">${opt('component',1)}</select></label>
  <label>Points<input class="s" id="n_pts" placeholder="not estimated"></label><label>Sprint<select class="s" id="n_sprint"><option value="">Backlog</option>${kind('sprint').filter(s=>s.status!='Closed').map(s=>`<option value="${esc(s.id)}">${esc(s.name)}</option>`).join('')}</select></label>
  <button class="btn" id="create">Create</button></div></div>`:''}
 <div class="tools"><input class="s" id="q" placeholder="Search key, summary, assignee, label" value="${esc(Q)}" aria-label="Search issues" style="width:300px"><span class="sub">${rows.length} shown</span></div>
 <div class="tbl"><table id="itable"><thead><tr><th>Key</th><th>Summary</th><th>Type</th><th>Status</th><th>Priority</th><th class="n">Pts</th><th>Assignee</th><th>Sprint</th><th>Due</th></tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-i="${esc(e.id)}"><td>${esc(e.key)}</td><td><b>${esc(e.name)}</b>${Object.values(e._meta).some(m=>m.approval=='proposed')?' '+pill('Bot suggestion','p-vio'):''}</td><td>${pill(e.issue_type)}</td><td>${pill(e.status)}</td><td>${pill(e.priority)}</td><td class="n">${esc(e.points)}</td><td>${esc(name(e.assignee))}</td><td>${esc(name(e.sprint))}</td><td>${esc(e.due)}${e.overdue?' '+pill('Overdue','p-bad'):''}</td></tr>`).join('')}
 </tbody></table></div>`}
function createIssue(){const v=x=>($(x)?.value??'').trim();
 const n=Math.max(100,...Object.keys(S.ents).concat(DATA.holds.map(h=>h.entity)).filter(x=>x.startsWith('issue:TWR-')).map(x=>parseInt(x.split('-')[1])||0))+1;
 const id='issue:TWR-'+n,key='TWR-'+n;
 const rows=[['kind','issue'],['key',key],['name',v('n_name')],['issue_type',v('n_type')],['status','To Do'],['priority',v('n_pri')],['component',v('n_comp')],['points',v('n_pts')],
  ['reporter',ME],['assignee',''],['reviewer',''],['signed_off_by',''],['resolution_note',''],['description',''],['labels',''],['due','']].map(([attr,value])=>({entity:id,attr,value}));
 const ed=(k,to)=>[['from',id],['kind',k],['to',to],['rule',k]].map(([attr,value])=>({entity:`edge:${key}:${k}`,attr,value}));
 rows.push(...ed('in_project','project:TWR'));if(v('n_sprint'))rows.push(...ed('in_sprint',v('n_sprint')));
 const r=act(rows,'Created '+key);if(r&&!r.held.length&&!r.refused.length)openIssue(id);return r}

/* ---------- issue drawer ---------- */
const FIELDS=[['priority','select'],['component','select'],['points','text'],['assignee','person'],['reviewer','person'],['due','date'],['labels','text'],['resolution_note','text'],['description','area']];
function openIssue(id){OPEN=id;const e=S.ents[id]||{};BASE={};for(const[a]of FIELDS.concat([['status'],['signed_off_by']]))BASE[a]=baseOf(e[a]);drawWs()}
function closeWs(){OPEN=null;$('ws').className='ws'}
function hist(id){const rows=DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.id-a.id);
 return rows.map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
  return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':S.ents[r.value]?name(r.value):r.value)} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''} · learned ${esc(when(r.learned_at))}</span></div>`}).join('')}
function drawWs(){const e=S.ents[OPEN];if(!e){closeWs();return}
 const paths=DATA.rules.filter(r=>r.attr=='status'&&r.from==e.status&&r.mode!='guard').map(r=>r.to).filter((x,i,a)=>a.indexOf(x)==i);
 const so=core.signoff(e.id,T);const hs=core.holdsAt(T).filter(h=>h.entity==e.id&&!h.reason.startsWith('waits'));
 const prop=Object.entries(e._meta).filter(([a,m])=>m.approval=='proposed');
 const comments=(S.incoming[e.id+'|on']||[]).map(c=>S.ents[c]).filter(Boolean);
 const field=([a,t])=>{const v=e[a]??'';const lab=a.replace(/_/g,' ');
  if(t=='select')return `<label>${lab}<select class="s" id="f_${a}" ${dis()}>${core.DIC[a].blank_meaning?'<option value="">-</option>':''}${core.allowed(a).map(x=>`<option ${x==v?'selected':''}>${esc(x)}</option>`).join('')}</select></label>`;
  if(t=='person')return `<label>${lab}<select class="s" id="f_${a}" ${dis()}><option value="">-</option>${people().map(p=>`<option value="${esc(p.id)}" ${p.id==v?'selected':''}>${esc(p.name)}</option>`).join('')}</select></label>`;
  if(t=='area')return `<label style="grid-column:1/-1">${lab}<textarea class="s" id="f_${a}" rows="3" ${dis()}>${esc(v)}</textarea></label>`;
  return `<label>${lab}<input class="s" id="f_${a}" ${t=='date'?'type="date"':''} value="${esc(v)}" ${dis()}></label>`};
 $('wsin').innerHTML=`<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button>
  <div class="sub">${esc(e.key)} · ${pill(e.issue_type)} · reported by ${esc(name(e.reporter))} · ${esc(name(e.sprint)||'Backlog')}${e.epic?' · epic '+esc(name(e.epic)):''}</div>
  <h1>${esc(e.name)}</h1><div>${pill(e.status)} ${pill(e.priority)} ${e.overdue?pill('Overdue','p-bad'):''}</div>
  <div class="tools" style="margin:10px 0 0">${isLive()?paths.map(p=>`<button class="btn ${p=='Cancelled'?'danger':'ghost'}" data-move="${esc(p)}">Move to ${esc(p)}</button>`).join(''):'<span class="sub">Read-only: viewing an earlier moment.</span>'}</div>
  <div id="verdict"></div></div>
 <div class="wsbody"><div>
  <div class="card"><h2>Details</h2><div class="form">${FIELDS.map(field).join('')}<button class="btn" data-a="save" ${dis()}>Save changes</button></div></div>
  <div class="card" style="margin-top:14px"><h2>Sign-off</h2>${so?`<div class="verdict ${so.changes.length?'bad':'ok'}">Signed off by <b>${esc(name(so.by))}</b> at ${esc(when(so.at))}${so.changes.length?` · ${so.changes.length} value${so.changes.length>1?'s':''} changed since`:' · nothing changed since'}</div>
   ${so.changes.length?`<table id="signedtbl"><thead><tr><th>Field</th><th>As signed</th><th>Now</th><th>Changed by</th></tr></thead><tbody>${so.changes.map(c=>`<tr><td>${esc(c.attr)}</td><td>${esc(c.signed)}</td><td><b>${esc(c.now)}</b></td><td>${esc(c.source)} · ${esc(when(c.at))}</td></tr>`).join('')}</tbody></table>`:''}`
   :`<p class="sub">${e.status=='Done'?'Done and waiting for a product owner to accept it.':'An issue can be signed off once it is Done.'}</p>`}
   ${isLive()?`<button class="btn ghost" data-a="signoff" style="margin-top:8px">${so?'Sign off again':'Sign off as '+esc(name(ME))}</button>`:''}</div>
  <div class="card" style="margin-top:14px"><h2>Comments (${comments.length})</h2>${comments.map(c=>`<div class="comment"><b>${esc(c.name)}</b> <small>${esc(when(c._meta.body?.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<p class="sub">No comments yet.</p>'}
   ${isLive()?`<div class="tools"><input class="s" id="cbody" placeholder="Add a comment" style="flex:1"><button class="btn sm" data-a="comment">Post</button></div>`:''}</div>
 </div><div>
  ${prop.length?`<div class="card"><h2>Suggestions awaiting a person</h2>${prop.map(([a,m])=>`<div class="verdict bad">${esc(m.source)} suggests <b>${esc(a)}</b> = ${esc(m.value)} (${esc(m.origin)}, proposed) ${isLive()?`<button class="btn sm" data-accept="${esc(a)}">Accept</button>`:''}</div>`).join('')}</div>`:''}
  ${hs.length?`<div class="card" style="margin-top:14px"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr)} = '${esc(h.value)}' from ${esc(h.source||'')}: ${esc(h.reason)}</div>`).join('')}<a href="#holds" data-go="holds">Resolve in Holds &amp; conflicts</a></div>`:''}
  <div class="card" style="margin-top:14px"><h2>History and provenance</h2><div class="hist">${hist(e.id)}</div></div>
 </div></div>`;
 $('ws').className='ws open'}
$('ws').onclick=e=>{if(e.target.id=='ws'){closeWs();return}
 const b=e.target.closest('button,a');if(!b)return;const id=OPEN;const cur=S.ents[id];let r=null;
 if(b.dataset.a=='close'){closeWs();return}
 if(b.dataset.go){closeWs();VIEW=b.dataset.go;render();return}
 if(b.dataset.move){const to=b.dataset.move;const rows=[];
  if(to=='In Progress'&&!cur.assignee)rows.push({entity:id,attr:'assignee',value:ME,base:BASE.assignee});
  rows.push({entity:id,attr:'status',value:to,base:BASE.status});r=act(rows,'Moved to '+to)}
 if(b.dataset.a=='save'){const rows=[];for(const[a]of FIELDS){const v=($('f_'+a)?.value??'').trim();if(v!==(cur[a]??''))rows.push({entity:id,attr:a,value:v,base:BASE[a]})}
  if(!rows.length){toast('Nothing changed');return}r=act(rows,'Saved '+rows.map(x=>x.attr).join(', '))}
 if(b.dataset.a=='signoff')r=act([{entity:id,attr:'signed_off_by',value:ME,base:BASE.signed_off_by}],'Signed off');
 if(b.dataset.accept){const a=b.dataset.accept;r=act([{entity:id,attr:a,value:cur[a],base:cur[a]}],'Accepted suggestion for '+a)}
 if(b.dataset.a=='comment'){const body=$('cbody').value.trim();if(!body)return;const n=Object.keys(S.ents).filter(x=>x.startsWith('comment:')).length+DATA.store.length;const c='comment:p'+n;
  r=act([{entity:c,attr:'kind',value:'comment'},{entity:c,attr:'body',value:body},{entity:c,attr:'name',value:name(ME)},
   ...[['from',c],['kind','on'],['to',id],['rule','on']].map(([attr,value])=>({entity:'edge:p'+n+':on',attr,value}))],'Comment posted')}
 if(r){if(!r.held.length&&!r.refused.length)openIssue(id);else{drawWs();const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];
  $('verdict').innerHTML=`<div class="verdict bad">${esc(h?(h.code+': '+h.why):r.refused[0])}</div>`}}};

/* ---------- sprints ---------- */
function sprints(){return `<h1>Sprints</h1><p class="sub">Starting and closing a sprint go through the same rules as everything else (rules.csv).</p>
 <div class="grid g2">${kind('sprint').sort((a,b)=>a.start.localeCompare(b.start)).map(s=>{const pct=s.points_total?Math.round(s.points_done*100/s.points_total):0;
  const nxt=DATA.rules.filter(r=>r.attr=='status'&&r.from==s.status&&r.mode!='guard').map(r=>r.to);
  return `<div class="card" data-sprint="${esc(s.id)}"><h2>${esc(s.name)} ${pill(s.status)}</h2><p class="sub">${esc(s.goal)} · ${esc(s.start)} to ${esc(s.end)}</p>
  <div class="bar"><i style="width:${pct}%;background:var(--ok)"></i></div><p class="sub">${s.points_done}/${s.points_total} points · ${s.done_count}/${s.issue_count} issues done · ${s.open_count} open</p>
  ${isLive()?nxt.map(n=>`<button class="btn ghost sm" data-smove="${esc(n)}" data-s="${esc(s.id)}">${n=='Active'?'Start sprint':n=='Closed'?'Close sprint':esc(n)}</button>`).join(''):''}</div>`}).join('')}</div>`}

/* ---------- holds ---------- */
function holds(){const all=core.holdsAt(T);const main=all.filter(h=>!h.reason.startsWith('waits'));const codes=[...new Set(main.map(h=>h.code))].sort();
 const show=main.filter(h=>!HOLDF||h.code==HOLDF).sort((a,b)=>b.held_at.localeCompare(a.held_at));
 const done=DATA.holds.filter(h=>h.resolved_at&&(!T||h.resolved_at<=T)&&!h.reason.startsWith('waits'));
 const resolver=(h,i)=>{if(!isLive())return'';const k=esc(core.hkey(h));const cur=S.ents[h.entity]?.[h.attr];
  const choose=h.code=='HOLD-UNKNOWN-CODE'?`<select class="s" id="hv${i}">${core.allowed(h.attr).map(x=>`<option>${esc(x)}</option>`).join('')}</select><button class="btn sm" data-res="${k}" data-in="hv${i}">Store this value</button>`
   :h.code=='HOLD-BLANK'?`<input class="s" id="hv${i}" placeholder="${esc(h.attr)}"><button class="btn sm" data-res="${k}" data-in="hv${i}">Store this value</button>`
   :`<button class="btn sm" data-res="${k}" data-val="${esc(h.value)}">Accept '${esc(h.value)}'</button>`;
  return `<div class="tools" style="margin:6px 0 0">${choose}<button class="btn sm ghost" data-dis="${k}">${cur!==undefined?`Keep '${esc(cur)}'`:'Discard'}</button></div>`};
 return `<h1>Holds &amp; conflicts</h1><p class="sub">Changes the gate would not store, each with its reason and source. Nothing here reached the store: conflicts between sources, values outside a declared list, blanks without meaning and rule breaks all wait for a person. Rows that only "wait" with a held change are resolved with it.</p>
 <div class="tabs"><button data-hf="" class="${HOLDF?'':'on'}">All (${main.length})</button>${codes.map(c=>`<button data-hf="${esc(c)}" class="${HOLDF==c?'on':''}">${esc(c)} (${main.filter(h=>h.code==c).length})</button>`).join('')}</div>
 <div id="holdlist">${show.map((h,i)=>`<div class="card" style="margin-bottom:10px" data-hold="${esc(h.code)}"><div>${pill(h.code,'p-bad')} <b>${esc(name(h.entity)||h.entity)}</b> <span class="sub">${esc(h.entity)}</span> · <b>${esc(h.attr)}</b> = '${esc(h.value)}'</div>
  <div class="sub">${esc(h.reason)}</div><div class="sub">From <b>${esc(h.source||'')}</b> (${esc(h.origin||'')}) · held ${esc(when(h.held_at))} · ${esc(h.source_row)}${S.ents[h.entity]?.[h.attr]!==undefined?` · stored value now '${esc(S.ents[h.entity][h.attr])}'`:''}</div>${resolver(h,i)}</div>`).join('')||'<p class="empty">Nothing held.</p>'}</div>
 <h2 style="margin-top:20px">Resolved (${done.length})</h2><div class="tbl"><table><thead><tr><th>Record</th><th>Field</th><th>Held value</th><th>Resolution</th><th>By</th><th>At</th></tr></thead><tbody>
 ${done.map(h=>`<tr><td>${esc(h.entity)}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.resolution)}</td><td>${esc(name(h.resolved_by))}</td><td>${esc(when(h.resolved_at))}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- sign-offs ---------- */
function signoffs(){const its=issues().filter(i=>i.status=='Done'||core.signoff(i.id,T));
 return `<h1>Sign-offs</h1><p class="sub">Product owners accept finished work. A value changed after sign-off stays listed beside what was signed until someone signs again.</p>
 <div class="tbl"><table id="sotable"><thead><tr><th>Key</th><th>Summary</th><th>Status</th><th>Signed by</th><th>Signed at</th><th>Changed since</th></tr></thead><tbody>
 ${its.map(i=>{const so=core.signoff(i.id,T);return `<tr class="click" data-i="${esc(i.id)}"><td>${esc(i.key)}</td><td>${esc(i.name)}</td><td>${pill(i.status)}</td><td>${so?esc(name(so.by)):pill('Awaiting','p-amb')}</td><td>${so?esc(when(so.at)):''}</td>
  <td>${so&&so.changes.length?so.changes.map(c=>`${pill('Changed','p-bad')} ${esc(c.attr)}: <s>${esc(c.signed)}</s> → <b>${esc(c.now)}</b>`).join('<br>'):''}</td></tr>`}).join('')}</tbody></table></div>`}

/* ---------- audit ---------- */
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&(!AQ||[r.entity,r.attr,r.value,r.source].join(' ').toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,400);
 return `<h1>Audit trail</h1><p class="sub">Every stored value with who or what supplied it, its origin (supplied by a person, observed by an import, inferred by automation), approval and when it was learned. Replaced values are archived, never deleted.</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field, value or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table id="atable"><thead><tr><th>#</th><th>Learned</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>Superseded</th></tr></thead><tbody>
 ${rows.map(r=>`<tr><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(r.entity)}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- rules ---------- */
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The business rules are rows. The page and the build run the same rows through the same gate.</p>
 <div class="card"><h2>Workflow rules <span class="sub">rules.csv</span></h2><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Requires</th><th>Message</th><th>Mode</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td><td>${esc(r.mode||'path')}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv</span></h2><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc((d.allowed||'').split('|').join(', '))}</td><td>${esc(d.blank_meaning)}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields <span class="sub">computed.csv</span></h2><table><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}.${esc(c.name)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>`}

const VIEWS={board,backlog,sprints,holds,signoff:signoffs,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='board';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function bind(){const m=$('main');
 m.querySelectorAll('[data-i]').forEach(el=>el.onclick=()=>openIssue(el.dataset.i));
 m.querySelectorAll('[data-rv]').forEach(el=>el.onclick=()=>{RV=el.dataset.rv;render()});
 m.querySelectorAll('[data-hf]').forEach(el=>el.onclick=()=>{HOLDF=el.dataset.hf;render()});
 if($('q'))$('q').oninput=e=>{Q=e.target.value;render();const q=$('q');q.focus();q.setSelectionRange(Q.length,Q.length)};
 if($('aq'))$('aq').oninput=e=>{AQ=e.target.value;render();const q=$('aq');q.focus();q.setSelectionRange(AQ.length,AQ.length)};
 if($('create'))$('create').onclick=createIssue;
 m.querySelectorAll('[data-smove]').forEach(el=>el.onclick=()=>{const s=el.dataset.s,cur=S.ents[s];act([{entity:s,attr:'status',value:el.dataset.smove,base:cur.status}],(el.dataset.smove=='Active'?'Started ':'Closed ')+cur.name)});
 const find=k=>DATA.holds.find(h=>core.hkey(h)==k);
 m.querySelectorAll('[data-res]').forEach(el=>el.onclick=()=>{const h=find(el.dataset.res);const v=el.dataset.in?$(el.dataset.in).value.trim():el.dataset.val;
  report(core.resolve(h,v,{me:ME,source:SRC()}),'Resolved hold on '+h.attr)});
 m.querySelectorAll('[data-dis]').forEach(el=>el.onclick=()=>{core.dismiss(find(el.dataset.dis),{me:ME,source:SRC()});toast('Kept the stored value; hold resolved');refresh()});
 if($('export'))$('export').onclick=()=>{const b=new Blob([core.exportCsv()],{type:'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='trackline-page-rows.csv';a.click()};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
refresh();
window.rowappState=()=>S;window.trackline={core,act,last:()=>LAST,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()},refresh};
