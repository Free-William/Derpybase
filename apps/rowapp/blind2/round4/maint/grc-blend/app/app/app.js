/* Bastion GRC: the app-specific screens. All business data lives in the row store (rowcore.js); every change goes
   through core.commit() or core.resolve(), so the dictionary, rules.csv, the kernel's holds and the engine's conflict
   check decide it. Screens are driven by pack rows: app.csv says which fields each kind edits and lists, which
   person field a sign-off stamps, and which statuses mean "signed off"; rules.csv says which buttons exist. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'bastion-grc-v1'});
const replayed=core.replay();
const APP=DATA.app;
const list=k=>String(APP[k]||'').split('|').map(s=>s.trim()).filter(Boolean);
let ME=(()=>{try{return localStorage.getItem('bastion-me')||'person:priya'}catch(e){return'person:priya'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),TAB={},Q='',SORT={},OPEN=null,HF='open',HC='',AQ='',IMPORT_RESULT='';
const isLive=()=>T==null;
const when=t=>t?String(t).replace('T',' ').replace('Z',''):'';
const name=id=>{const e=S.ents[id];return e?(e.name||e.body||id):(id||'')};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const COMPUTED=Object.fromEntries(DATA.computed.map(c=>[c.kind+'.'+c.name,c.label]));
const label=(k,a)=>COMPUTED[k+'.'+a]||(a.charAt(0).toUpperCase()+a.slice(1)).replace(/_/g,' ');
const isPerson=a=>/person record id/.test(core.DIC[a]?.meaning||'');
const KINDS={risk:'Risk register',control:'Controls',test:'Control testing',issue:'Issues',policy:'Policies',exception:'Policy exceptions'};
const SINGULAR={risk:'risk',control:'control',test:'control test',issue:'issue',policy:'policy',exception:'policy exception'};
const fmt=(a,v)=>v===''||v==null?'':isPerson(a)?name(v):(/^(control|risk|test|issue|policy|exception):/.test(String(v))?name(v):String(v));
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',5000)}

/* one door: every user action is one change to the store, gated, recorded as this person */
function act(rows,lbl){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:ME,origin:'supplied',me:ME,label:lbl});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(lbl+' - saved at '+when(r.at));
 refresh();return r}
const PILL={'Accepted':'p-ok','Monitored':'p-ok','Operating':'p-ok','Reviewed':'p-ok','Closed':'p-ok','Published':'p-ok','Effective':'p-ok','Pass':'p-ok',
 'Assessed':'p-blue','Treatment planned':'p-vio','Fieldwork':'p-amb','Completed':'p-vio','Remediating':'p-amb','Ready for validation':'p-vio','In review':'p-vio','Drafting':'p-amb','Design':'p-amb','Planned':'',
 'Open':'p-bad','Ineffective':'p-bad','Fail':'p-bad','Partial':'p-amb','Needs improvement':'p-amb','Not tested':'','High':'p-bad','Critical':'p-bad','Medium':'p-amb','Low':'','Retired':''};
const pill=(s,cls)=>s===''||s==null?'':`<span class="pill ${cls??PILL[s]??''}">${esc(s)}</span>`;
const holdsOpen=()=>DATA.holds.filter(h=>(!T||h.held_at<=T)&&!(h.resolved&&(!T||h.resolved.at<=T)));
const primary=h=>!h.reason.startsWith('waits');

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:Math.max(0,times.indexOf(T));
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing Bastion as it was known at <b>${esc(when(T))}</b>. Every value, status, hold and sign-off is replayed from the store's recorded time; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('bastion-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};

/* ---------- nav ---------- */
const NAV=[['dashboard','Dashboard'],['risk','Risk register'],['control','Controls'],['test','Control testing'],['issue','Issues'],['policy','Policies'],['exception','Policy exceptions'],
 ['import','Import data'],['exceptions','Held for review'],['audit','Audit trail'],['report','As-of report'],['rules','Rules & dictionary']];
function nav(){const cnt={risk:kind('risk').filter(r=>r.above_appetite).length,control:kind('control').filter(c=>c.effectiveness=='Ineffective').length,
  test:kind('test').filter(t=>t.status=='Completed').length,issue:kind('issue').filter(i=>i.status!='Closed').length,policy:kind('policy').filter(p=>p.review_overdue).length,
  exceptions:holdsOpen().filter(primary).length};
 $('nav').innerHTML='<h4>Programme</h4>'+NAV.map(([id,l],i)=>(i==7?'<h4>Data &amp; control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${['exceptions','control'].includes(id)&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;Q='';try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- dashboard ---------- */
const band=s=>s>=num(APP.high)?'var(--warn)':s>=num(APP.medium)?'var(--amber)':'var(--ok)';
function heat(title,lk,ik){const rs=kind('risk').filter(r=>r[lk]!==''&&r[ik]!==''&&r[lk]!=null&&r[ik]!=null);
 let h=`<h3>${title}</h3><div class="heat" role="img" aria-label="${esc(title)}"><div class="ax"></div>${[1,2,3,4,5].map(i=>`<div class="ax">I${i}</div>`).join('')}`;
 for(const l of[5,4,3,2,1]){h+=`<div class="ax">L${l}</div>`;for(const i of[1,2,3,4,5]){const n=rs.filter(r=>+r[lk]==l&&+r[ik]==i);
  h+=`<div class="c" data-cell="${title[0]}${l}${i}" style="background:${band(l*i)};opacity:${n.length?1:.18}" title="${esc(n.map(r=>r.name).join('; '))}">${n.length||''}</div>`}}
 return h+'</div>'}
function dashboard(){const rs=kind('risk'),cs=kind('control').filter(c=>c.status=='Operating'),is=kind('issue'),ps=kind('policy');
 const above=rs.filter(r=>r.above_appetite),bad=cs.filter(c=>c.effectiveness=='Ineffective'),open=is.filter(i=>i.status!='Closed'),over=is.filter(i=>i.overdue),mine=over.filter(i=>i.owner==ME);
 const signed=Object.values(S.ents).filter(e=>e.signed_changed),hs=holdsOpen().filter(primary);
 const proposed=DATA.store.filter(r=>r.approval=='proposed'&&(!T||r.learned_at<=T)&&!(r.superseded_at&&(!T||r.superseded_at<=T)));
 const eff=['Effective','Needs improvement','Ineffective','Not tested'].map(k=>[k,cs.filter(c=>c.effectiveness==k).length]);
 const effCol={'Effective':'var(--ok)','Needs improvement':'var(--amber)','Ineffective':'var(--warn)','Not tested':'var(--rule)'};
 return `<h1>GRC dashboard</h1><p class="sub">${esc(APP.entity_name)} · risk appetite: exposure above ${esc(APP.appetite)} needs treatment or acceptance · today ${esc(DATA.today)}</p>
 <div class="grid g4">
  <div class="card kpi"><div class="l">Risks above appetite</div><div class="v" style="color:${above.length?'var(--warn)':'inherit'}">${above.length}<span class="sub" style="font-size:14px"> / ${rs.length}</span></div><div class="d">${rs.filter(r=>r.status=='Accepted').length} formally accepted</div></div>
  <div class="card kpi"><div class="l">Operating controls effective</div><div class="v">${cs.filter(c=>c.effectiveness=='Effective').length}<span class="sub" style="font-size:14px"> / ${cs.length}</span></div><div class="bar" style="margin-top:8px">${eff.map(([k,n])=>`<i style="width:${n/Math.max(1,cs.length)*100}%;background:${effCol[k]}" title="${k}: ${n}"></i>`).join('')}</div><div class="d">${bad.length} ineffective</div></div>
  <div class="card kpi"><div class="l">Open issues</div><div class="v">${open.length}</div><div class="d" style="color:${over.length?'var(--warn)':'inherit'}">${over.length} overdue</div></div>
  <div class="card kpi"><div class="l">Held for a person</div><div class="v" style="color:${hs.length?'var(--amber)':'inherit'}">${hs.length}</div><div class="d">${hs.filter(h=>h.code=='HOLD-CONFLICT').length} source conflicts · ${signed.length} changed after sign-off</div></div>
 </div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Risk heat maps</h2><div class="grid g2">${heat('Inherent','likelihood','impact')}${heat('Residual','residual_likelihood','residual_impact')}</div>
  <p class="sub" style="margin:8px 0 0">Likelihood (L) by impact (I). Bands come from app.csv: critical at ${esc(APP.critical)}, high at ${esc(APP.high)}, medium at ${esc(APP.medium)}. Hover a cell for its risks.</p></div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">
  ${signed.map(e=>`<li data-r="${esc(e.id)}" style="cursor:pointer">${pill('Changed after sign-off','p-bad')} <b>${esc(e.name)}</b> (${esc(e.status)})</li>`).join('')}
  ${hs.filter(h=>h.code=='HOLD-CONFLICT').map(h=>`<li data-go="exceptions" style="cursor:pointer">${pill('Conflict','p-amb')} <b>${esc(name(h.entity))}</b> ${esc(h.attr)}: ${esc(h.source)} disagrees</li>`).join('')}
  ${proposed.map(p=>`<li data-r="${esc(p.entity)}" style="cursor:pointer">${pill('Proposed','p-vio')} <b>${esc(name(p.entity))}</b>: ${esc(p.source)} suggests ${esc(p.attr)} = ${esc(p.value)}</li>`).join('')}
  ${over.map(i=>`<li data-r="${esc(i.id)}" style="cursor:pointer">${pill('Overdue','p-bad')} <b>${esc(i.name)}</b> due ${esc(i.due)}</li>`).join('')}
  ${ps.filter(p=>p.review_overdue).map(p=>`<li data-r="${esc(p.id)}" style="cursor:pointer">${pill('Review due','p-amb')} <b>${esc(p.name)}</b> review date ${esc(p.next_review)}</li>`).join('')}
  <li><a href="#exceptions" data-go="exceptions">${hs.length} change${hs.length==1?'':'s'} held for review</a></li></ul></div></div>
 <div class="card" style="margin-top:14px" id="my-overdue"><h2>My overdue issues</h2><p class="sub" style="margin:0 0 8px">Open issues owned by ${esc(name(ME))} with a due date before today (${esc(DATA.today)}). Count: <b>${mine.length}</b>. Same rule as the Issues list filter "Overdue".</p>
  <ul class="feed">${mine.map(i=>`<li data-r="${esc(i.id)}" style="cursor:pointer">${pill('Overdue','p-bad')} <b>${esc(i.name)}</b> due ${esc(i.due)}</li>`).join('')||'<li class="sub">None. Nothing you own is past its due date.</li>'}</ul></div>
 <div class="grid g2" style="margin-top:14px">
  <div class="card"><h2>Top risks by current exposure</h2><table><thead><tr><th>Risk</th><th>Category</th><th class="n">Inherent</th><th class="n">Residual</th><th>Status</th></tr></thead><tbody>
  ${rs.slice().sort((a,b)=>num(b.exposure)-num(a.exposure)).slice(0,6).map(r=>`<tr class="click" data-r="${esc(r.id)}"><td><b>${esc(r.name)}</b>${r.above_appetite?' '+pill('Above appetite','p-bad'):''}</td><td>${esc(r.category)}</td><td class="n">${r.inherent||''}</td><td class="n">${r.residual}</td><td>${pill(r.status)}</td></tr>`).join('')}</tbody></table></div>
  <div class="card"><h2>Issues by severity</h2><table><thead><tr><th>Severity</th><th class="n">Open</th><th class="n">Overdue</th><th class="n">Closed</th></tr></thead><tbody>
  ${['Critical','High','Medium','Low'].map(s=>`<tr><td>${pill(s)}</td><td class="n">${open.filter(i=>i.severity==s).length}</td><td class="n">${over.filter(i=>i.severity==s).length}</td><td class="n">${is.filter(i=>i.severity==s&&i.status=='Closed').length}</td></tr>`).join('')}</tbody></table>
  <h3>Recent activity</h3><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,6).map(r=>`<li><b>${esc(name(r.entity))}</b> ${esc(r.attr.replace(/_/g,' '))} → ${esc(fmt(r.attr,r.value)||'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

/* ---------- generic lists ---------- */
function listView(k){const views=DATA.views.filter(v=>v.entity_kind==k);const v=views.find(x=>x.id==TAB[k])||views[0];const cols=list('columns.'+k);
 const so=SORT[k]||{c:v.sort||cols[0],d:1};
 let rows=kind(k).filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(e=>!Q||cols.map(c=>fmt(c,e[c])).join(' ').toLowerCase().includes(Q.toLowerCase()));
 rows.sort((a,b)=>{const x=a[so.c],y=b[so.c];return(typeof x=='number'||typeof y=='number'?num(x)-num(y):String(fmt(so.c,x)).localeCompare(String(fmt(so.c,y))))*so.d});
 const cell=(e,c)=>{const v=e[c];if(c=='name')return`<b>${esc(v)}</b>${e.extended?' '+pill('Extended exception','p-bad'):''}${e.signed_changed?' '+pill('Changed after sign-off','p-bad'):''}${e.above_appetite&&c=='name'?' '+pill('Above appetite','p-bad'):''}${Object.values(e._meta||{}).some(m=>m.approval=='proposed')?' '+pill('Suggestion','p-vio'):''}`;
  if(['status','effectiveness','result','rating','severity'].includes(c))return pill(v);if(c=='overdue')return v?pill('Overdue','p-bad'):'';if(c=='extended')return v?pill('Extended','p-bad'):'';return esc(fmt(c,v))};
 return `<h1>${KINDS[k]}</h1><p class="sub">${kind(k).length} ${SINGULAR[k]} records. Saved views are rows in views.csv; their filters use the rules' expression language.</p>
 <div class="tabs">${views.map(x=>`<button data-tab="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${kind(k).filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</span></button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search" value="${esc(Q)}" aria-label="Search ${KINDS[k]}" style="width:260px"><span class="sub">${rows.length} shown</span><span style="flex:1"></span>
 ${isLive()?`<input class="s" id="newname" placeholder="New ${SINGULAR[k]} title" aria-label="New ${SINGULAR[k]} title" style="width:260px"><button class="btn" id="create" data-kind="${k}">Create ${SINGULAR[k]}</button>`:''}</div>
 <div class="tbl"><table id="ltable"><thead><tr>${cols.map(c=>`<th data-sort="${c}">${esc(label(k,c))}${so.c==c?(so.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}">${cols.map(c=>`<td>${cell(e,c)}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="empty">Nothing in this view.</td></tr>`}</tbody></table></div>`}
function createRecord(k){const n=($('newname')?.value||'').trim();if(!n){toast('Give it a title first',true);return}
 const start=(DATA.rules.find(r=>r.attr=='status'&&r.from=='(new)'&&r.requires.includes(`'${k}'`))||{}).to;
 const i=Math.max(0,...Object.keys(S.ents).concat(DATA.holds.map(h=>h.entity)).filter(x=>x.startsWith(k+':n')).map(x=>parseInt(x.split(':n')[1])||0))+1;const id=`${k}:n${i}`;
 const rows=[['kind',k],['name',n],['status',start]];
 if(k=='risk')rows.push(['owner',''],['likelihood',''],['impact',''],['treatment','']);
 if(k=='issue')rows.push(['raised_on',DATA.today],['owner','']);
 if(k=='policy')rows.push(['author',ME]);
 if(k=='exception')rows.push(['requester',ME]);
 if(k=='test')rows.push(['test_period','2026-Q4']);
 const r=act(rows.map(([a,v])=>({entity:id,attr:a,value:v})),`${SINGULAR[k]} created`);if(r&&!r.held.length&&!r.refused.length)openWs(id)}

/* ---------- generic record workspace ---------- */
const disabled=()=>isLive()?'':'disabled';
function input(a,v,meta){const d=core.DIC[a]||{};const id='f_'+a;
 if(isPerson(a))return`<select class="s" id="${id}" ${disabled()}><option value="">(${esc(d.blank_meaning||'none')})</option>${people().map(p=>`<option value="${p.id}" ${p.id==v?'selected':''}>${esc(p.name)}</option>`).join('')}</select>`;
 if(d.type=='code'){const opts=core.allowed(a);return`<select class="s" id="${id}" ${disabled()}>${d.blank_meaning||!v?`<option value="">(${esc(d.blank_meaning||'choose')})</option>`:''}${opts.map(o=>`<option ${o==v?'selected':''}>${esc(o)}</option>`).join('')}${v&&!opts.includes(v)?`<option selected>${esc(v)}</option>`:''}</select>`}
 if(d.type=='date')return`<input class="s" id="${id}" type="date" value="${esc(v)}" ${disabled()}>`;
 if(a=='description'||a=='action_plan'||a=='acceptance_rationale')return`<textarea class="s" id="${id}" rows="2" ${disabled()}>${esc(v)}</textarea>`;
 return`<input class="s" id="${id}" value="${esc(v)}" ${disabled()}>`}
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':fmt(r.attr,r.value))} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''}${r.via?' · via '+esc(r.via):''} · ${esc(when(r.learned_at))}</span></div>`}).join('')}
function links(id){const out=(S.outgoing[id]||[]).filter(l=>l.kind!='on').map(l=>[l.kind,l.to,'→']);
 const inc=[];for(const[key,froms]of Object.entries(S.incoming)){const[to,k]=key.split('|');if(to==id&&k!='on')for(const f of froms)inc.push([k,f,'←'])}
 const all=out.concat(inc);return all.length?`<table><tbody>${all.map(([k,o,d])=>`<tr class="click" data-r="${esc(o)}"><td class="sub">${d} ${esc(k.replace(/_/g,' '))}</td><td><b>${esc(name(o))}</b></td><td>${pill(S.ents[o]?.status)}</td></tr>`).join('')}</tbody></table>`:'<p class="sub">No linked records.</p>'}
function comments(id){const cs=(S.incoming[id+'|on']||[]).map(c=>S.ents[c]).filter(Boolean).sort((a,b)=>a._meta.body.learned_at.localeCompare(b._meta.body.learned_at));
 return `${cs.map(c=>`<div class="comment"><b>${esc(name(c.created_by))}</b> <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<p class="sub">No comments yet.</p>'}
 <div class="tools"><input class="s" id="cbody" placeholder="Add a comment" style="flex:1" aria-label="Comment" ${disabled()}><button class="btn sm" data-a="comment" ${disabled()}>Post</button></div>`}
function holdCard(h){const cur=S.ents[h.entity]?.[h.attr];const res=h.resolved&&(!T||h.resolved.at<=T)?h.resolved:null;
 return `<div class="verdict ${res?'':'bad'}" data-hold="${esc(h.id)}"><b>${esc(h.code)}</b> ${esc(h.attr)} → '${esc(fmt(h.attr,h.value))}'${h.code=='HOLD-CONFLICT'?` (stored now: '${esc(fmt(h.attr,cur))}')`:''}: ${esc(h.reason)}<br><small>${esc(h.source||h.source_row)} · held ${esc(when(h.held_at))}</small>
 ${res?`<br><small><b>Resolved</b> by ${esc(name(res.by))} at ${esc(when(res.at))}: ${res.choice=='accept'?'accepted'+(res.value!=null?" as '"+esc(res.value)+"'":''):'kept the stored value'}</small>`:isLive()&&primary(h)?resolveControls(h):''}</div>`}
function resolveControls(h){const id=esc(h.id);
 if(h.code=='HOLD-CONFLICT')return`<div class="tools" style="margin:6px 0 0"><button class="btn sm" data-res="accept" data-h="${id}">Use incoming</button><button class="btn sm ghost" data-res="reject" data-h="${id}">Keep stored</button></div>`;
 if(h.code=='HOLD-UNKNOWN-CODE')return`<div class="tools" style="margin:6px 0 0"><select class="s" id="fix_${id}" aria-label="Allowed value">${core.allowed(h.attr).map(o=>`<option>${esc(o)}</option>`).join('')}</select><button class="btn sm" data-res="accept" data-fix="1" data-h="${id}">Use this value</button><button class="btn sm ghost" data-res="reject" data-h="${id}">Reject</button></div>`;
 if(h.code=='HOLD-BLANK')return`<div class="tools" style="margin:6px 0 0"><input class="s" id="fix_${id}" aria-label="Value"><button class="btn sm" data-res="accept" data-fix="1" data-h="${id}">Use this value</button><button class="btn sm ghost" data-res="reject" data-h="${id}">Reject</button></div>`;
 return`<div class="tools" style="margin:6px 0 0"><button class="btn sm" data-res="accept" data-h="${id}">Retry as ${esc(name(ME))}</button><button class="btn sm ghost" data-res="reject" data-h="${id}">Reject</button></div>`}
function doResolve(btn){const h=DATA.holds.find(x=>x.id==btn.dataset.h);if(!h)return;
 const value=btn.dataset.fix?($('fix_'+h.id)?.value??''):null;
 const r=core.resolve(h.id,{choice:btn.dataset.res,value,me:ME});
 if(!r.ok)toast('Not resolved: '+r.why,true);else toast(btn.dataset.res=='accept'?'Resolved: the held value is now stored, with you as the decider':'Resolved: the stored value stands');refresh()}
function signoffCard(id){const so=core.signoff(id,T);if(!so)return'';const k=S.ents[id].kind;
 return `<div class="sign" id="signoff"><h2>Signed off: ${esc(so.state)}</h2><p class="sub" style="margin:0 0 6px">${esc(so.signedBy)} signed at ${esc(when(so.at))}.
 ${so.changed.length?`<b style="color:var(--warn)">${so.changed.length} value${so.changed.length==1?'':'s'} changed after sign-off.</b> What was signed stays beside what is current.`:'Nothing has changed since sign-off.'}</p>
 ${so.changed.length?`<table><thead><tr><th>Field</th><th>As signed</th><th>Now</th></tr></thead><tbody>${so.changed.map(c=>`<tr><td>${esc(label(k,c.attr))}</td><td>${esc(fmt(c.attr,c.signed))||'<span class="sub">(not set)</span>'}<br><small class="sub">${esc(c.signedMeta?c.signedMeta.source+' · '+when(c.signedMeta.learned_at):'')}</small></td><td><b>${esc(fmt(c.attr,c.now))}</b><br><small class="sub">${esc(c.nowMeta.source)} · ${esc(when(c.nowMeta.learned_at))}</small></td></tr>`).join('')}</tbody></table>`:''}</div>`}
function ws(id){const e=S.ents[id];if(!e)return`<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1>Not in the store at this time</h1></div>`;
 const k=e.kind;const fields=list('fields.'+k);
 const paths=DATA.rules.filter(r=>r.attr=='status'&&r.mode!='guard'&&r.from==e.status&&(!r.requires||ev(X(r.requires),e,S)));
 const comp=DATA.computed.filter(c=>c.kind==k&&!['control','test'].includes(c.name)||c.kind==k&&c.name=='control_name');
 const prop=Object.entries(e._meta).filter(([a,m])=>m.approval=='proposed');
 const hs=DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&primary(h));
 const extra=k=='risk'&&isLive()?`<div class="tools" style="margin-top:8px"><select class="s" id="linkctl" aria-label="Control to link">${kind('control').filter(c=>!(S.incoming[id+'|mitigates']||[]).includes(c.id)).map(c=>`<option value="${c.id}">${esc(c.control_ref)} ${esc(c.name)}</option>`).join('')}</select><button class="btn sm ghost" data-a="linkctl">Link mitigating control</button></div>`
  :k=='test'&&isLive()?`<div class="tools" style="margin-top:8px"><input class="s" id="issuename" placeholder="Issue title" aria-label="Issue title" style="flex:1"><select class="s" id="issuesev" aria-label="Severity">${core.allowed('severity').map(s=>`<option ${s=='Medium'?'selected':''}>${s}</option>`).join('')}</select><button class="btn sm ghost" data-a="raise">Raise issue</button></div>`:'';
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button>
 <div class="sub" style="margin:0">${esc(SINGULAR[k])} · ${esc(id)}</div>
 <h1>${esc(e.name)} ${pill(e.status)} ${e.signed_changed?pill('Changed after sign-off','p-bad'):''}</h1>
 <div class="tools" style="margin:10px 0 0">${isLive()?paths.map(p=>`<button class="btn" data-a="go" data-to="${esc(p.to)}">${esc(p.to)}</button>`).join('')||'<span class="sub">No workflow step from here.</span>':'<span class="sub">Read-only: viewing an earlier moment.</span>'}
 <span style="flex:1"></span><span class="sub">Acting as <b>${esc(name(ME))}</b></span></div><div id="verdict"></div></div>
 <div class="wsbody"><div>
  ${signoffCard(id)}
  ${prop.map(([a,m])=>`<div class="verdict" style="background:var(--violetbg);color:var(--violet)"><b>Suggested by ${esc(m.source)}</b> (inferred, so it stays proposed): ${esc(label(k,a))} = ${esc(fmt(a,e[a]))} ${isLive()?`<button class="btn sm" data-a="accept" data-attr="${a}">Accept</button> <button class="btn sm ghost" data-a="dismiss" data-attr="${a}">Dismiss</button>`:''}</div>`).join('')}
  <div class="card" style="margin-top:14px"><h2>Details</h2><div class="form">${fields.map(a=>`<label style="${/description|plan|rationale|evidence|name/.test(a)?'grid-column:1/-1':''}">${esc(label(k,a))}${input(a,e[a]??'')}<small class="sub" style="font-size:11px">${e._meta[a]?esc(e._meta[a].source+' · '+when(e._meta[a].learned_at)):'not recorded'}</small></label>`).join('')}
  <button class="btn ghost" data-a="save" ${disabled()}>Save changes</button></div></div>
  <div class="card" style="margin-top:14px"><h2>Calculated</h2><div class="recbox"><dl>${comp.map(c=>`<dt>${esc(c.label)}</dt><dd>${esc(fmt(c.name,e[c.name]))||'<span class="sub">-</span>'}</dd>`).join('')}</dl></div></div>
  <div class="card" style="margin-top:14px"><h2>Linked records</h2>${links(id)}${extra}</div>
 </div><div>
  ${hs.length?`<div class="card" style="border-color:var(--warn)"><h2>Held changes</h2>${hs.map(holdCard).join('')}</div>`:''}
  <div class="card" style="margin-top:${hs.length?14:0}px"><h2>Comments</h2>${comments(id)}</div>
  ${k=='control'?`<div class="card" style="margin-top:14px"><h2>Change history</h2>${changeLog(id)}</div>`:''}
  <div class="card" style="margin-top:14px"><h2>History</h2><p class="sub" style="margin:0 0 6px">Every value with who or what it came from, its origin and when it was learned. Struck-through values were replaced and archived.</p><div class="hist">${hist(id)}</div></div>
 </div></div>`}
function openWs(id){if(!/^(risk|control|test|issue|policy|exception):/.test(id))return;OPEN=id;drawWs()}
function drawWs(){if(!OPEN){$('ws').className='ws';return}$('wsin').innerHTML=ws(OPEN);$('ws').className='ws open'}
function wsAction(a,btn){const id=OPEN,e=S.ents[id];const v=x=>($(x)?.value??'').trim();let r;
 if(a=='close'){OPEN=null;drawWs();return}
 if(a=='go'){const to=btn.dataset.to;const rows=[{entity:id,attr:'status',value:to}];const st=APP['stamp.'+to];if(st)rows.unshift({entity:id,attr:st,value:ME});r=act(rows,`${SINGULAR[e.kind]} moved to ${to}`)}
 if(a=='save'){const rows=list('fields.'+e.kind).filter(f=>$('f_'+f)&&v('f_'+f)!==String(e[f]??'')).map(f=>({entity:id,attr:f,value:v('f_'+f),base:String(e[f]??'')}));
  if(!rows.length){toast('Nothing changed');return}r=act(rows,'Saved '+rows.map(x=>x.attr).join(', '))}
 if(a=='accept')r=act([{entity:id,attr:btn.dataset.attr,value:e[btn.dataset.attr]}],'Suggestion accepted');
 if(a=='dismiss')r=act([{entity:id,attr:btn.dataset.attr,value:''}],'Suggestion dismissed');
 if(a=='linkctl'){const c=v('linkctl');if(!c)return;const eid=`edge:${c.split(':')[1]}:${id.split(':')[1]}`;r=act([['from',c],['kind','mitigates'],['to',id],['rule','linked on the page']].map(([x,y])=>({entity:eid,attr:x,value:y})),'Control linked')}
 if(a=='raise'){const n=v('issuename');if(!n){toast('Give the issue a title',true);return}const iid='issue:p'+Date.now().toString(36);
  r=act([['kind','issue'],['name',n],['severity',v('issuesev')],['raised_on',DATA.today],['owner',e.control_owner||''],['status','Open']].map(([x,y])=>({entity:iid,attr:x,value:y}))
   .concat([['from',iid],['kind','found_in'],['to',id],['rule','raised from test']].map(([x,y])=>({entity:'edge:'+iid+':test',attr:x,value:y})))
   .concat(e.control?[['from',iid],['kind','concerns'],['to',e.control],['rule','raised from test']].map(([x,y])=>({entity:'edge:'+iid+':ctl',attr:x,value:y})):[]),'Issue raised')}
 if(a=='comment'){const b=v('cbody');if(!b){toast('Write a comment first',true);return}const cid='comment:p'+Date.now().toString(36);
  r=act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'created_by',value:ME},{entity:'edge:'+cid,attr:'from',value:cid},{entity:'edge:'+cid,attr:'kind',value:'on'},{entity:'edge:'+cid,attr:'to',value:id},{entity:'edge:'+cid,attr:'rule',value:'comment'}],'Comment posted')}
 drawWs();
 if(r&&$('verdict')){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];$('verdict').innerHTML=r.refused.length?`<div class="verdict bad">Refused: ${esc(r.refused[0])}</div>`:h?`<div class="verdict bad"><b>Held (${esc(h.code)})</b>: ${esc(h.why)}. Nothing was stored; the change waits in "Held for review" with its reason.</div>`:`<div class="verdict ok">Saved through the gate at ${esc(when(r.at))}.</div>`}}
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs();return}const rb=e.target.closest('[data-res]');if(rb){doResolve(rb);return}
 const b=e.target.closest('[data-a]');if(b&&!b.disabled){wsAction(b.dataset.a,b);return}const r=e.target.closest('[data-r]');if(r)openWs(r.dataset.r)});

/* ---------- import ---------- */
const SAMPLE_IMPORT=`entity,attr,value
control:c02,frequency,Daily
risk:r08,category,Reputational
issue:i03,description,Notice text last updated in 2023; broker portal footer links to the old version`;
function parseCsv(t){const out=[];for(const line of t.split(/\r?\n/)){if(!line.trim())continue;const cells=[];let cur='',q=false;
 for(let i=0;i<line.length;i++){const c=line[i];if(q){if(c=='"'&&line[i+1]=='"'){cur+='"';i++}else if(c=='"')q=false;else cur+=c}else if(c=='"')q=true;else if(c==','){cells.push(cur);cur=''}else cur+=c}
 cells.push(cur);out.push(cells)}return out}
function importView(){return `<h1>Import data</h1><p class="sub">Load rows from a spreadsheet, a feed or an automation. Every row goes through the same gate as a person's change: values outside a declared list are held, and a value that disagrees with what another source recorded is held for a person instead of overwriting it.</p>
 <div class="card"><div class="form"><label>Source type<select class="s" id="imp_kind"><option value="import">import</option><option value="automation">automation</option></select></label>
 <label style="grid-column:span 2">Source name<input class="s" id="imp_name" value="Q4 control attestation sheet"></label></div>
 <label class="sub" style="display:block;margin-top:8px">Rows (CSV with header entity,attr,value)<textarea class="s" id="imp_rows" rows="7" style="width:100%;font-family:ui-monospace,monospace">${esc(SAMPLE_IMPORT)}</textarea></label>
 <div class="tools" style="margin-top:8px"><button class="btn" id="imp_run" ${disabled()}>Run import</button></div><div id="imp_result">${IMPORT_RESULT}</div></div>`}
function runImport(){if(!isLive()){toast('Move the clock back to Live to import',true);return}
 const t=parseCsv($('imp_rows').value);const hdr=t.shift()||[];const ix=n=>hdr.map(h=>h.trim()).indexOf(n);
 if(ix('entity')<0||ix('attr')<0||ix('value')<0){toast('The header must name entity, attr and value',true);return}
 const rows=t.map(c=>({entity:(c[ix('entity')]||'').trim(),attr:(c[ix('attr')]||'').trim(),value:c[ix('value')]??''}));
 const src=$('imp_kind').value+':'+($('imp_name').value.trim()||'unnamed');
 const r=core.commit(rows,{source:src,origin:'observed',me:ME,label:'import by '+name(ME)});
 IMPORT_RESULT=r.refused.length?`<div class="verdict bad">Refused, nothing stored: ${esc(r.refused.join('; '))}</div>`:
  `<div class="verdict ${r.held.length?'bad':'ok'}" id="imp_summary">${r.admitted} stored, ${r.held.length} held for review · recorded at ${esc(when(r.at))} as ${esc(src)}</div>${r.held.map(h=>`<div class="sub">• ${esc(h.code)} ${esc(h.row.entity)} ${esc(h.row.attr)} = '${esc(h.row.value)}': ${esc(h.why)}</div>`).join('')}`;
 refresh()}

/* ---------- held for review ---------- */
function exceptions(){const all=DATA.holds.filter(h=>!T||h.held_at<=T);const isRes=h=>h.resolved&&(!T||h.resolved.at<=T);
 const byState=HF=='open'?all.filter(h=>!isRes(h)):HF=='resolved'?all.filter(isRes):all;const codes=[...new Set(byState.map(h=>h.code))].sort();
 const show=byState.filter(h=>!HC||h.code==HC).sort((a,b)=>(primary(b)-primary(a))||b.held_at.localeCompare(a.held_at));
 return `<h1>Held for review</h1><p class="sub">Changes the gate would not store, each with its reason and its source. Nothing here reached the store, and nothing was silently overwritten. A person settles each one; rows marked "waits" travel with the hold they belong to.</p>
 <div class="tabs">${[['open','Open'],['resolved','Resolved'],['all','All']].map(([k,l])=>`<button data-hf="${k}" class="${HF==k?'on':''}">${l} ${k=='open'?all.filter(h=>!isRes(h)).length:k=='resolved'?all.filter(isRes).length:all.length}</button>`).join('')}
 <span style="width:12px"></span><button data-hc="" class="${HC?'':'on'}">Any reason</button>${codes.map(c=>`<button data-hc="${c}" class="${HC==c?'on':''}">${c} ${byState.filter(h=>h.code==c).length}</button>`).join('')}</div>
 <div class="tbl"><table id="htable"><thead><tr><th>Held at</th><th>Reason code</th><th>Record</th><th>Field</th><th>Held value</th><th>Stored now</th><th>Why</th><th>Source</th><th>Decision</th></tr></thead><tbody>
 ${show.map(h=>{const res=isRes(h)?h.resolved:null;return`<tr data-hrow="${esc(h.id)}" style="${primary(h)?'':'opacity:.6'}"><td>${esc(when(h.held_at))}</td><td>${pill(h.code,res?'':'p-bad')}</td><td><a href="#" data-r="${esc(h.entity)}">${esc(name(h.entity))}</a></td><td>${esc(h.attr)}</td><td>${esc(fmt(h.attr,h.value))}</td><td>${esc(fmt(h.attr,S.ents[h.entity]?.[h.attr]))}</td><td>${esc(h.reason)}</td><td class="sub">${esc(h.source||h.source_row)}</td>
  <td>${res?`<span class="sub">${res.choice=='accept'?'Accepted':'Kept stored'} by ${esc(name(res.by))}<br>${esc(when(res.at))}</span>`:isLive()&&primary(h)?resolveControls(h):''}</td></tr>`}).join('')||'<tr><td colspan="9" class="empty">Nothing held.</td></tr>'}</tbody></table></div>`}

/* ---------- audit, rules ---------- */
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!AQ||(r.entity+' '+name(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">${DATA.store.length} rows in the store (${DATA.store.filter(r=>r.superseded_at).length} archived). Every row names its source (a person, an import or an automation) and when it was learned. ${replayed?replayed+' page changes replayed from this browser through the gate.':''}</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table id="atable"><thead><tr><th>#</th><th>Learned</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Kind</th><th>Origin</th><th>Approval</th><th>Replaced at</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value==null?'(blank)':fmt(r.attr,r.value))}</td><td>${esc(r.source)}${r.via?'<br><small class="sub">via '+esc(r.via)+'</small>':''}</td><td>${esc(core.sourceKind(r.source))}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The app's business rules are these rows (pack CSVs). The build and the page run the same gate over them.</p>
 <div class="card"><h2>Workflow rules <span class="sub">rules.csv</span></h2><table><thead><tr><th>From</th><th>To</th><th>Kind</th><th>Requires</th><th>Message when it fails</th></tr></thead><tbody>${DATA.rules.map(r=>`<tr><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-amb'):pill('path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Settings <span class="sub">app.csv</span></h2><table><tbody>${Object.entries(APP).filter(([k])=>!['title','subtitle','entity_name','accent'].includes(k)).map(([k,v])=>`<tr><td><code>${esc(k)}</code></td><td>${esc(v)}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv: the gate</span></h2><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b></td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc((d.allowed||'').split('|').join(', '))}</td><td class="sub">${esc(d.blank_meaning||'(held)')}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Calculated fields <span class="sub">computed.csv</span></h2><table><thead><tr><th>On</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>`}

/* ---------- render & events ---------- */
/* ---------- T8: controls as of a date, and control change history ---------- */
let RDATE=DATA.today;
function controlRows(date){const st=core.stateAt(date+'T23:59Z',ME);
 return Object.values(st.ents).filter(e=>e.kind=='control').sort((a,b)=>String(a.control_ref).localeCompare(String(b.control_ref))).map(c=>{
  const tests=(st.incoming[c.id+'|tests']||[]).map(id=>st.ents[id]).filter(t=>t&&t.result!==''&&t.result!=null&&t._meta.result);
  tests.sort((a,b)=>String(b._meta.result.learned_at).localeCompare(String(a._meta.result.learned_at)));
  const last=tests[0];
  const open=(st.incoming[c.id+'|concerns']||[]).map(id=>st.ents[id]).filter(i=>i&&i.kind=='issue'&&i.status!='Closed');
  return {id:c.id,control_ref:c.control_ref,name:c.name,owner:c.owner,status:c.status,frequency:c.frequency,
   last_test:last?last.result:'',last_test_name:last?last.name:'',last_test_on:last?last._meta.result.learned_at:'',
   open_count:open.length,open_issues:open.map(i=>i.name).join('; ')}})}
function reportCsv(date){const q=v=>v==null?'':/[",\n]/.test(String(v))?'"'+String(v).replace(/"/g,'""')+'"':String(v);
 const head=['Control ref','Control','Owner','Status','Frequency','Last test result','Last test','Test recorded','Open issues','Open issue titles'];
 return [head.join(',')].concat(controlRows(date).map(r=>[r.control_ref,r.name,r.owner,r.status,r.frequency,r.last_test,r.last_test_name,r.last_test_on,r.open_count,r.open_issues].map(q).join(','))).join('\n')+'\n'}
function reportView(){const rows=controlRows(RDATE);
 return `<h1>Controls as of a date</h1><p class="sub">Each control as the store knew it at the end of the chosen day: owner, status, frequency, the latest test result recorded by then, and the issues open on that day. Later changes are not included.</p>
 <div class="tools"><label>As of <input type="date" class="s" id="rdate" value="${esc(RDATE)}" onchange="window.bastion.setReportDate(this.value)" aria-label="As-of date"></label><span class="sub">${rows.length} controls</span><span style="flex:1"></span><button class="btn" onclick="window.bastion.exportReport()">Export CSV</button></div>
 <div class="tbl"><table><thead><tr><th>Ref</th><th>Control</th><th>Owner</th><th>Status</th><th>Frequency</th><th>Last test result</th><th class="n">Open issues</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.id)}"><td>${esc(r.control_ref)}</td><td><b>${esc(r.name)}</b></td><td>${esc(fmt('owner',r.owner))}</td><td>${esc(r.status)}</td><td>${esc(r.frequency)}</td><td>${esc(r.last_test)}${r.last_test_on?` <span class="sub">· ${esc(r.last_test_name)} · ${esc(when(r.last_test_on))}</span>`:''}</td><td class="n">${r.open_count}${r.open_issues?` <span class="sub">${esc(r.open_issues)}</span>`:''}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">No controls by this date.</td></tr>'}</tbody></table></div>`}
function changeLog(id){const rows=DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>a.learned_at.localeCompare(b.learned_at)||a.id-b.id);
 if(!rows.length)return '<p class="sub">No changes recorded.</p>';
 return `<table><thead><tr><th>When</th><th>Field</th><th>Old value</th><th>New value</th><th>By</th></tr></thead><tbody>${rows.map(r=>{const prev=DATA.store.find(x=>x.entity==id&&x.attr==r.attr&&x.superseded_by==r.id);
  return `<tr><td class="sub">${esc(when(r.learned_at))}</td><td>${esc(label('control',r.attr))}</td><td>${esc(prev?fmt(r.attr,prev.value):'(new)')}</td><td><b>${esc(fmt(r.attr,r.value))}</b></td><td class="sub">${esc(r.source)}</td></tr>`}).join('')}</tbody></table>
 <p class="sub">Entries are append-only: the page has no way to edit or delete them.</p>`}

const VIEWS={dashboard,import:importView,exceptions,audit,report:reportView,rules};
function render(){header();nav();if(!VIEWS[VIEW]&&!KINDS[VIEW])VIEW='dashboard';$('main').innerHTML=KINDS[VIEW]?listView(VIEW):VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function bind(){const q=$('q');if(q)q.oninput=()=>{Q=q.value;const p=q.selectionStart;render();const n=$('q');n.focus();n.setSelectionRange(p,p)};
 const aq=$('aq');if(aq)aq.oninput=()=>{AQ=aq.value;const p=aq.selectionStart;render();const n=$('aq');n.focus();n.setSelectionRange(p,p)};
 if($('create'))$('create').onclick=()=>createRecord($('create').dataset.kind);
 if($('imp_run'))$('imp_run').onclick=runImport;
 if($('export'))$('export').onclick=()=>{const csv=core.exportCsv();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='page-changes.csv';a.click();toast(csv.split('\n').length-1+' rows exported')};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
$('main').addEventListener('click',e=>{const t=e.target;
 const rb=t.closest('[data-res]');if(rb){doResolve(rb);return}
 const th=t.closest('th[data-sort]');if(th){const c=th.dataset.sort,cur=SORT[VIEW]||{};SORT[VIEW]={c,d:cur.c==c?-cur.d:1};render();return}
 const tb=t.closest('[data-tab]');if(tb){TAB[VIEW]=tb.dataset.tab;render();return}
 const hf=t.closest('[data-hf]');if(hf){HF=hf.dataset.hf;HC='';render();return}
 const hc=t.closest('[data-hc]');if(hc){HC=hc.dataset.hc;render();return}
 const go=t.closest('[data-go]');if(go){e.preventDefault();VIEW=go.dataset.go;render();return}
 const r=t.closest('[data-r]');if(r){e.preventDefault();openWs(r.dataset.r)}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});
window.rowappState=()=>S;window.rowappGate=(entity,attr,value,source)=>core.gate([{entity,attr,value}],ME,source||ME);window.rowappEval=(src,ent,ctx)=>ev(X(src),ent,ctx||S);
window.bastion={core,act,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()},open:openWs,
 controlRows,reportCsv,setReportDate:d=>{if(/^\d{4}-\d{2}-\d{2}$/.test(d)){RDATE=d;render()}},
 exportReport:()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([reportCsv(RDATE)],{type:'text/csv'}));a.download='controls-as-of-'+RDATE+'.csv';document.body.appendChild(a);a.click();a.remove()}};
refresh();
