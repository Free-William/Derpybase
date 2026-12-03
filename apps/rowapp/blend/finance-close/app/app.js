/* Ledgerline Close: the app-specific screens. All business data and state live in the row store (rowcore.js);
   every change goes through core.commit(), so the dictionary, rules.csv and the kernel's holds decide it. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'ledgerline-close-v1'});
const replayed=core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('ledgerline-me')||'person:aiko'}catch(e){return'person:aiko'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),RV='all',Q='',SORT={c:'number',d:1},OPEN=null,SEL=new Set(),HOLDF='';
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||e.memo||id):(id||'')};
const short=id=>{const e=S.ents[id];return e&&e.name?e.name.split(' ')[0]:id};
const money=v=>{if(v===''||v==null||isNaN(+v))return'';const n=+v;const s=Math.abs(n).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});return n<0?'('+s+')':s};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const PERIOD='period:2026-11';
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
/* one door: every user action is one change to the store, gated */
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Ledgerline page ('+name(ME)+')',me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
const STATUS_PILL={'Approved':'p-ok','Posted':'p-ok','Done':'p-ok','Matched':'p-ok','Cleared':'p-ok','Reviewed':'p-blue','Prepared':'p-vio','Submitted':'p-vio',
 'In preparation':'p-amb','In progress':'p-amb','Draft':'p-amb','Rejected':'p-bad','Not started':'','To do':'','Open':'p-blue','Locked':'p-ok'};
const pill=(s,cls)=>s?`<span class="pill ${cls??STATUS_PILL[s]??''}">${esc(s)}</span>`:'';
const tiePill=t=>t=='ties'?pill('Ties','p-ok'):t=='explained'?pill('Explained','p-blue'):t=='off'?pill('Off','p-bad'):pill('No balances','');
const riskPill=r=>pill(r,r=='High'?'p-bad':r=='Medium'?'p-amb':'');

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the close as it was believed at <b>${esc(when(T))}</b>. Values, statuses and holds are replayed from the store's two clocks; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('');
 $('period').innerHTML=kind('period').map(p=>`<option value="${esc(p.id)}">${esc(p.name)} (${esc(p.status)})</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('ledgerline-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};

/* ---------- nav ---------- */
const NAV=[['dashboard','Close dashboard'],['recons','Reconciliations'],['matching','Transaction matching'],['journals','Journal entries'],['tasks','Close checklist'],
 ['exceptions','Exceptions & holds'],['audit','Audit trail'],['rules','Rules & dictionary']];
function nav(){const recs=kind('recon'),holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const cnt={recons:recs.filter(r=>r.status!='Approved').length,journals:kind('journal').filter(j=>j.status=='Submitted').length,
  tasks:kind('task').filter(t=>t.status!='Done').length,exceptions:holds.length,matching:kind('txn').filter(t=>t.status=='Unmatched').length};
 $('nav').innerHTML='<h4>Close</h4>'+NAV.map(([id,l],i)=>(i==5?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- dashboard ---------- */
function trend(){const times=core.times();return times.map(t=>{const c=core.stateAt(t);const r=Object.values(c.ents).filter(e=>e.kind=='recon');return{t,a:r.filter(e=>e.status=='Approved').length,p:r.filter(e=>['Prepared','Reviewed','Approved'].includes(e.status)).length}})}
function lineChart(pts,n){const W=560,H=180,L=34,B=24,R=10,Tp=10;const x=i=>L+(W-L-R)*(pts.length<2?.5:i/(pts.length-1)),y=v=>H-B-(H-B-Tp)*v/Math.max(1,n);
 const path=k=>pts.map((p,i)=>(i?'L':'M')+x(i).toFixed(1)+','+y(p[k]).toFixed(1)).join('');
 const cur=T==null?pts.length-1:pts.findIndex(p=>p.t==T);
 return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Reconciliations prepared and approved over recorded time">
 ${[0,.5,1].map(f=>`<line x1="${L}" x2="${W-R}" y1="${y(n*f)}" y2="${y(n*f)}" stroke="currentColor" opacity=".12"/><text x="${L-6}" y="${y(n*f)+4}" font-size="10" text-anchor="end" opacity=".6">${Math.round(n*f)}</text>`).join('')}
 <path d="${path('p')}" fill="none" stroke="var(--violet)" stroke-width="2" stroke-dasharray="4 3"/><path d="${path('a')}" fill="none" stroke="var(--acc)" stroke-width="2.5"/>
 ${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.a)}" r="${i==cur?5:2.5}" fill="var(--acc)"><title>${esc(when(p.t))}: ${p.a} approved, ${p.p} prepared or later</title></circle>`).join('')}
 ${pts.map((p,i)=>i%3==0?`<text x="${x(i)}" y="${H-6}" font-size="10" text-anchor="middle" opacity=".6">${esc(p.t.slice(5,10))}</text>`:'').join('')}</svg>
 <div class="sub" style="margin:4px 0 0"><span style="color:var(--acc)">━</span> approved &nbsp; <span style="color:var(--violet)">┅</span> prepared or later. Each point is recomputed from the rows as they stood at that recorded time.</div>`}
const STAGES=['Not started','In preparation','Prepared','Reviewed','Approved'];
const STAGE_COL={'Not started':'var(--rule)','In preparation':'var(--amber)','Prepared':'var(--violet)','Reviewed':'var(--blue)','Approved':'var(--ok)'};
function dashboard(){const P=S.ents[PERIOD]||{};const recs=kind('recon'),tasks=kind('task'),js=kind('journal');
 const off=recs.filter(r=>r.ties=='off'),late=recs.filter(r=>r.late),sub=js.filter(j=>j.status=='Submitted');
 const restated=recs.filter(r=>r.restated),flux=recs.filter(r=>r.flux_flag&&!r.flux_explanation),proposed=DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T));
 const holds=DATA.holds.filter(h=>!T||h.held_at<=T);const pts=trend();
 const byPrep={};for(const r of recs){const k=r.preparer||'';(byPrep[k]??={n:0,done:0,prep:0,off:0}).n++;if(r.status=='Approved')byPrep[k].done++;if(['Prepared','Reviewed','Approved'].includes(r.status))byPrep[k].prep++;if(r.ties=='off')byPrep[k].off++}
 return `<h1>${esc(P.name||'')} close</h1><p class="sub">${esc(APP.entity_name)} · period ${esc(P.start)} to ${esc(P.end)} · ${pill(P.status)} · today ${esc(DATA.today)}</p>
 <div class="grid g4">
 <div class="card kpi"><div class="l">Reconciliations approved</div><div class="v">${P.approved}/${P.recons}</div><div class="bar" style="margin-top:8px">${STAGES.map(s=>`<i style="width:${recs.filter(r=>r.status==s).length/recs.length*100}%;background:${STAGE_COL[s]}" title="${s}"></i>`).join('')}</div><div class="d">${Math.round(P.complete)}% complete</div></div>
 <div class="card kpi"><div class="l">Unexplained differences</div><div class="v" style="color:${off.length?'var(--warn)':'inherit'}">${money(off.reduce((s,r)=>s+Math.abs(r.unexplained),0))}</div><div class="d">${off.length} reconciliation${off.length==1?'':'s'} off, tolerance ${money(APP.tolerance)}</div></div>
 <div class="card kpi"><div class="l">Past due</div><div class="v" style="color:${late.length?'var(--amber)':'inherit'}">${late.length+tasks.filter(t=>t.late).length}</div><div class="d">${late.length} reconciliations, ${tasks.filter(t=>t.late).length} tasks</div></div>
 <div class="card kpi"><div class="l">Journals awaiting approval</div><div class="v">${sub.length}</div><div class="d">${money(sub.reduce((s,j)=>s+Math.abs(+j.amount),0))} total · ${P.tasks_done}/${P.tasks} tasks done</div></div>
 </div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Close progress over recorded time</h2>${lineChart(pts,recs.length)}</div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">
  ${restated.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('Restated','p-bad')} <b>${esc(r.name)}</b> was approved, then a later source changed its balance; it no longer ties by ${money(r.unexplained)}.</li>`).join('')}
  ${off.filter(r=>!r.restated).map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('Off','p-bad')} <b>${esc(r.name)}</b> unexplained ${money(r.unexplained)}</li>`).join('')}
  ${flux.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('Flux','p-amb')} <b>${esc(r.name)}</b> moved ${Math.round(r.flux_pct)}% · ${money(r.flux)} with no commentary</li>`).join('')}
  ${proposed.map(p=>`<li data-r="${esc(p.entity)}" style="cursor:pointer">${pill('Proposed','p-vio')} <b>${esc(name(p.entity))}</b>: ${esc(p.source)} suggests ${esc(p.attr)}</li>`).join('')}
  <li><a href="#exceptions" data-go="exceptions">${holds.length} change${holds.length==1?'':'s'} held at the gate</a></li></ul></div></div>
 <div class="grid g2" style="margin-top:14px">
 <div class="card"><h2>Workload by preparer</h2><table><thead><tr><th>Preparer</th><th class="n">Assigned</th><th class="n">Prepared+</th><th class="n">Approved</th><th class="n">Off</th><th style="width:30%">Progress</th></tr></thead><tbody>
 ${Object.entries(byPrep).sort().map(([p,v])=>`<tr><td>${p?esc(name(p)):'<span class="sub">Unassigned</span>'}</td><td class="n">${v.n}</td><td class="n">${v.prep}</td><td class="n">${v.done}</td><td class="n">${v.off||''}</td><td><div class="bar"><i style="width:${v.done/v.n*100}%;background:var(--ok)"></i><i style="width:${(v.prep-v.done)/v.n*100}%;background:var(--violet)"></i></div></td></tr>`).join('')}</tbody></table></div>
 <div class="card"><h2>Risk by status</h2><table><thead><tr><th>Risk</th>${STAGES.map(s=>`<th class="n">${s}</th>`).join('')}</tr></thead><tbody>
 ${['High','Medium','Low'].map(k=>`<tr><td>${riskPill(k)}</td>${STAGES.map(s=>{const n=recs.filter(r=>r.risk==k&&r.status==s).length;return`<td class="n">${n||'<span class="sub">·</span>'}</td>`}).join('')}</tr>`).join('')}</tbody></table>
 <h3>Recent activity</h3><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&!r.entity.startsWith('txn:')).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,7).map(r=>`<li><b>${esc(name(r.entity))}</b> ${esc(r.attr.replace(/_/g,' '))} → ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

/* ---------- reconciliation list ---------- */
const RCOLS=[['number','Acct',''],['name','Account',''],['account_type','Type',''],['risk','Risk',''],['gl_balance','GL balance','n'],['sub_balance','Supporting','n'],['unexplained','Unexplained','n'],['ties','Tie-out',''],['status','Status',''],['preparer','Preparer',''],['reviewer','Reviewer',''],['due','Due',''],['comments','',''] ];
function recons(){const v=DATA.views.find(x=>x.id==RV)||DATA.views[0];
 let rows=kind('recon').filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(e=>!Q||[e.name,e.number,e.status,name(e.preparer)].join(' ').toLowerCase().includes(Q.toLowerCase()));
 rows.sort((a,b)=>{const x=a[SORT.c],y=b[SORT.c];return(typeof x=='number'||/balance/.test(SORT.c)?num(x)-num(y):String(x??'').localeCompare(String(y??'')))*SORT.d});
 return `<h1>Reconciliations</h1><p class="sub">${kind('recon').length} balance sheet accounts for ${esc(name(PERIOD))}. Saved views are rows in views.csv; their filters use the same expression language as the rules.</p>
 <div class="tabs">${DATA.views.map(x=>`<button data-rv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${kind('recon').filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</span></button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search account, number, preparer" value="${esc(Q)}" aria-label="Search reconciliations" style="width:280px"><span class="sub">${rows.length} shown</span></div>
 <div class="tbl"><table id="rtable"><thead><tr>${RCOLS.map(([c,l,k])=>`<th class="${k}" data-sort="${c}">${l}${SORT.c==c?(SORT.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}"><td>${esc(e.number)}</td><td><b>${esc(e.name)}</b>${e.restated?' '+pill('Restated','p-bad'):''}${e._meta.explanation?.approval=='proposed'?' '+pill('Bot suggestion','p-vio'):''}</td><td>${esc(e.account_type)}</td><td>${riskPill(e.risk)}</td>
 <td class="n">${money(e.gl_balance)}</td><td class="n">${money(e.sub_balance)}</td><td class="n" style="${e.ties=='off'?'color:var(--warn);font-weight:600':''}">${money(e.unexplained)}</td><td>${tiePill(e.ties)}</td><td>${pill(e.status)}</td>
 <td>${esc(short(e.preparer))}</td><td>${esc(short(e.reviewer))}</td><td style="${e.late?'color:var(--warn);font-weight:600':''}">${esc(e.due)}${e.late?' (late)':''}</td><td class="sub">${e.comments?'💬 '+e.comments:''}</td></tr>`).join('')||`<tr><td colspan="13" class="empty">Nothing in this view.</td></tr>`}</tbody></table></div>`}

/* ---------- reconciliation workspace ---------- */
const disabled=()=>isLive()?'':'disabled';
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':/balance|amount/.test(r.attr)?money(r.value):name(r.value)||r.value)} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''} · ${esc(when(r.learned_at))}</span></div>`}).join('')}
function comments(id){const cs=(S.incoming[id+'|on']||[]).map(c=>S.ents[c]).filter(Boolean).sort((a,b)=>a._meta.body.learned_at.localeCompare(b._meta.body.learned_at));
 return `${cs.map(c=>`<div class="comment"><b>${esc(name(c.created_by))}</b> <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<p class="sub">No comments yet.</p>'}
 <div class="tools"><input class="s" id="cbody" placeholder="Add a comment" style="flex:1" ${disabled()}><button class="btn sm" data-a="comment" ${disabled()}>Post</button></div>`}
function holdsFor(id){const hs=DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits'));
 return hs.length?`<div class="card" style="border-color:var(--warn)"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr)} → '${esc(h.value)}': ${esc(h.reason)}<br><small>${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small></div>`).join('')}</div>`:''}
function recWs(id){const e=S.ents[id];if(!e)return`<div class="wshead"><button class="x" data-a="close">×</button><h1>Not in the store at this time</h1></div>`;
 const si=STAGES.indexOf(e.status);const items=(S.incoming[id+'|explains']||[]).map(i=>S.ents[i]).filter(Boolean);
 const js=(S.incoming[id+'|adjusts']||[]).map(i=>S.ents[i]).filter(Boolean);const prop=e._meta.explanation?.approval=='proposed';
 const acts={'Not started':`<select class="s" id="assign" aria-label="Preparer">${people().map(p=>`<option value="${p.id}" ${p.id==ME?'selected':''}>${esc(p.name)}</option>`).join('')}</select><button class="btn" data-a="start">Assign &amp; start</button>`,
  'In preparation':`<button class="btn" data-a="prepare">Submit for review</button>`,
  'Prepared':`<button class="btn" data-a="review">Sign off as reviewer</button><button class="btn danger" data-a="sendback">Send back</button>`,
  'Reviewed':`<button class="btn" data-a="approve">Approve</button><button class="btn danger" data-a="sendback">Send back</button>`,
  'Approved':`<button class="btn danger" data-a="sendback">Reopen</button>`}[e.status]||'';
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button>
 <div class="sub" style="margin:0">${esc(e.number)} · ${esc(e.account_type)} · ${riskPill(e.risk)} · due ${esc(e.due)}${e.late?' '+pill('Late','p-bad'):''}</div>
 <h1>${esc(e.name)} ${pill(e.status)} ${tiePill(e.ties)}</h1>
 <div class="steps">${STAGES.map((s,i)=>`<div class="${i<si||e.status=='Approved'?'done':''} ${i==si?'cur':''}">${s}</div>`).join('')}</div>
 <div class="tools" style="margin:10px 0 0">${isLive()?acts:'<span class="sub">Read-only: viewing an earlier moment.</span>'}<span class="sp" style="flex:1"></span><span class="sub">Preparer <b>${esc(name(e.preparer)||'unassigned')}</b> · Reviewer <b>${esc(name(e.reviewer)||'-')}</b> · Approver <b>${esc(name(e.approver)||'-')}</b></span></div>
 <div id="verdict"></div></div>
 <div class="wsbody"><div>
  <div class="card recbox"><h2>Balance tie-out</h2><dl>
   <dt>GL balance <span class="pill">${esc(e._meta.gl_balance?.source||'')}</span></dt><dd>${money(e.gl_balance)||'<span class="sub">not pulled</span>'}</dd>
   <dt>Posted adjustments</dt><dd>${money(e.posted_adj)}</dd>
   <dt>Supporting balance <span class="pill">${esc(e._meta.sub_balance?.source||'')}</span></dt><dd>${money(e.sub_balance)||'<span class="sub">not pulled</span>'}</dd>
   <dt class="tot">Difference</dt><dd class="tot">${money(e.difference)}</dd>
   <dt>Open reconciling items</dt><dd>${money(e.items_total)}</dd>
   <dt class="tot">Unexplained</dt><dd class="tot" style="color:${e.ties=='off'?'var(--warn)':'var(--ok)'}">${money(e.unexplained)}</dd>
   ${e.pending_adj?`<dt>Pending journals (not yet in GL)</dt><dd>${money(e.pending_adj)}</dd>`:''}</dl>
   <div class="form" style="margin-top:12px"><label>Supporting balance<input class="s" id="f_sub" value="${esc(e.sub_balance)}" ${disabled()}></label><button class="btn ghost" data-a="setsub" ${disabled()}>Update balance</button></div></div>
  <div class="card" style="margin-top:14px"><h2>Reconciling items</h2>
   <table><thead><tr><th>Type</th><th>Description</th><th>Date</th><th class="n">Age</th><th class="n">Amount</th><th>Status</th><th></th></tr></thead><tbody>
   ${items.map(i=>`<tr><td>${esc(i.item_type)}</td><td>${esc(i.memo)}</td><td>${esc(i.item_date)}</td><td class="n">${i.age}</td><td class="n">${money(i.amount)}</td><td>${pill(i.status)}</td><td>${isLive()?`<button class="btn sm ghost" data-a="${i.status=='Open'?'clear':'unclear'}" data-i="${esc(i.id)}">${i.status=='Open'?'Clear':'Reopen'}</button>`:''}</td></tr>`).join('')||'<tr><td colspan="7" class="empty">No reconciling items.</td></tr>'}</tbody></table>
   ${isLive()?`<div class="form" style="margin-top:10px"><label>Type<select class="s" id="i_type">${core.allowed('item_type').map(x=>`<option>${x}</option>`).join('')}</select></label><label>Description<input class="s" id="i_memo"></label><label>Date<input class="s" id="i_date" type="date" value="${esc(S.ents[PERIOD]?.end||'')}"></label><label>Amount<input class="s" id="i_amt" placeholder="${e.unexplained===''?'':(+e.unexplained).toFixed(2)}"></label><button class="btn ghost" data-a="additem">Add item</button></div>`:''}</div>
  <div class="card" style="margin-top:14px"><h2>Explanation &amp; support</h2>
   ${prop?`<div class="verdict" style="background:var(--violetbg);color:var(--violet)"><b>Suggested by ${esc(e._meta.explanation.source)}</b> (inferred, so it stays proposed): ${esc(e.explanation)}${isLive()?` <button class="btn sm" data-a="accept">Accept</button> <button class="btn sm ghost" data-a="dismiss">Dismiss</button>`:''}</div>`:''}
   <div class="form"><label style="grid-column:1/-1">Explanation of remaining difference<textarea class="s" id="f_expl" rows="2" ${disabled()}>${prop?'':esc(e.explanation)}</textarea></label>
   <label style="grid-column:1/-1">Supporting documents<input class="s" id="f_sup" value="${esc(e.support)}" placeholder="file names, separated by ;" ${disabled()}></label><button class="btn ghost" data-a="saveexpl" ${disabled()}>Save</button></div></div>
  <div class="card" style="margin-top:14px"><h2>Flux analysis</h2><div class="recbox"><dl><dt>Prior period</dt><dd>${money(e.prior_balance)}</dd><dt>Current</dt><dd>${money(e.gl_balance)}</dd><dt>Change</dt><dd>${money(e.flux)} (${e.flux_pct===''?'-':Math.round(e.flux_pct)+'%'}) ${e.flux_flag?pill('Over threshold','p-amb'):''}</dd></dl></div>
   <p class="sub" style="margin:6px 0">Threshold: over ${money(APP.flux_amt)} and over ${esc(APP.flux_pct)}% (app.csv rows).</p>
   <div class="form"><label style="grid-column:1/-1">Flux commentary<textarea class="s" id="f_flux" rows="2" ${disabled()}>${esc(e.flux_explanation)}</textarea></label><button class="btn ghost" data-a="saveflux" ${disabled()}>Save commentary</button></div></div>
 </div><div>
  ${holdsFor(id)}
  <div class="card"><h2>Adjusting journals</h2>${js.map(j=>`<div style="display:flex;justify-content:space-between;gap:8px;padding:5px 0;border-bottom:1px solid var(--rule)"><span><b>${esc(j.id.split(':')[1])}</b> ${esc(j.memo)}</span><span>${money(j.amount)} ${pill(j.status)}</span></div>`).join('')||'<p class="sub">None.</p>'}
   ${isLive()&&e.unexplained&&Math.abs(e.unexplained)>0.005?`<button class="btn ghost sm" style="margin-top:8px" data-a="proposeje">Draft a journal for ${money(-e.unexplained)}</button>`:''}</div>
  <div class="card" style="margin-top:14px"><h2>Comments</h2>${comments(id)}</div>
  <div class="card" style="margin-top:14px"><h2>History</h2><p class="sub" style="margin:0 0 6px">Every value with its source, origin and recorded time. Struck-through values were replaced and archived.</p><div class="hist">${hist(id)}</div></div>
 </div></div>`}
function openWs(id){OPEN=id;drawWs()}
function drawWs(){if(!OPEN){$('ws').className='ws';return}const e=S.ents[OPEN];$('wsin').innerHTML=(OPEN.startsWith('journal:')?jWs(OPEN):recWs(OPEN));$('ws').className='ws open'}
function wsAction(a,btn){const id=OPEN,e=S.ents[id];const v=x=>($(x)?.value??'').trim();let r;
 if(a=='close'){OPEN=null;drawWs();return}
 if(a=='start')r=act([{entity:id,attr:'preparer',value:v('assign')},{entity:id,attr:'status',value:'In preparation'}],'Assigned and started');
 if(a=='prepare')r=act([{entity:id,attr:'preparer',value:e.preparer||ME},{entity:id,attr:'status',value:'Prepared'}],'Submitted for review');
 if(a=='review')r=act([{entity:id,attr:'reviewer',value:ME},{entity:id,attr:'status',value:'Reviewed'}],'Review signed off');
 if(a=='approve')r=act([{entity:id,attr:'approver',value:ME},{entity:id,attr:'status',value:'Approved'}],'Approved');
 if(a=='sendback')r=act([{entity:id,attr:'status',value:'In preparation'}],e.status=='Approved'?'Reopened':'Sent back');
 if(a=='setsub')r=act([{entity:id,attr:'sub_balance',value:v('f_sub')}],'Supporting balance updated');
 if(a=='saveexpl')r=act([{entity:id,attr:'explanation',value:v('f_expl')},{entity:id,attr:'support',value:v('f_sup')}],'Explanation saved');
 if(a=='saveflux')r=act([{entity:id,attr:'flux_explanation',value:v('f_flux')}],'Flux commentary saved');
 if(a=='accept')r=act([{entity:id,attr:'explanation',value:e.explanation}],'Suggestion accepted');
 if(a=='dismiss')r=act([{entity:id,attr:'explanation',value:''}],'Suggestion dismissed');
 if(a=='clear'||a=='unclear')r=act([{entity:btn.dataset.i,attr:'status',value:a=='clear'?'Cleared':'Open'}],a=='clear'?'Item cleared':'Item reopened');
 if(a=='additem'){const n=Object.keys(S.ents).filter(k=>k.startsWith('item:')).length+1;const iid=`item:${e.number}-p${n}`;
  r=act([{entity:iid,attr:'kind',value:'item'},{entity:iid,attr:'item_type',value:v('i_type')},{entity:iid,attr:'memo',value:v('i_memo')},{entity:iid,attr:'amount',value:v('i_amt')},
   {entity:iid,attr:'item_date',value:v('i_date')},{entity:iid,attr:'status',value:'Open'},{entity:iid,attr:'created_by',value:ME},
   {entity:'edge:'+iid,attr:'from',value:iid},{entity:'edge:'+iid,attr:'kind',value:'explains'},{entity:'edge:'+iid,attr:'to',value:id},{entity:'edge:'+iid,attr:'rule',value:'added on the page'}],'Reconciling item added')}
 if(a=='proposeje'){newJournal({memo:'Adjust '+e.name+' to supporting balance',amount:(-e.unexplained).toFixed(2),recon:id,je_type:'Adjusting',debit:e.account,credit:'account:3000'})}
 if(a=='comment'){const b=v('cbody');if(!b){toast('Write a comment first',true);return}const cid='comment:p'+Date.now().toString(36);
  r=act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'created_by',value:ME},{entity:'edge:'+cid,attr:'from',value:cid},{entity:'edge:'+cid,attr:'kind',value:'on'},{entity:'edge:'+cid,attr:'to',value:id},{entity:'edge:'+cid,attr:'rule',value:'comment'}],'Comment posted')}
 if(a=='jsubmit')r=act([{entity:id,attr:'status',value:'Submitted'}],'Journal submitted');
 if(a=='jpost')r=act([{entity:id,attr:'approver',value:ME},{entity:id,attr:'status',value:'Posted'}],'Journal posted');
 if(a=='jreject')r=act([{entity:id,attr:'status',value:'Rejected'}],'Journal rejected');
 if(a=='jdraft')r=act([{entity:id,attr:'status',value:'Draft'}],'Returned to draft');
 drawWs();
 if(r&&$('verdict')){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];$('verdict').innerHTML=r.refused.length?`<div class="verdict bad">Refused: ${esc(r.refused[0])}</div>`:h?`<div class="verdict bad"><b>Held (${esc(h.code)})</b>: ${esc(h.why)}. Nothing was stored; the change waits in Exceptions with its reason.</div>`:`<div class="verdict ok">Saved through the gate at ${esc(when(r.at))}.</div>`}}
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs();return}const b=e.target.closest('[data-a]');if(b&&!b.disabled)wsAction(b.dataset.a,b)});

/* ---------- matching ---------- */
function matching(){const tx=kind('txn').filter(t=>t.recon=='recon:1010-2026-11');const un=s=>tx.filter(t=>t.side==s&&t.status=='Unmatched').sort((a,b)=>a.txn_date.localeCompare(b.txn_date));
 const sum=s=>[...SEL].map(i=>S.ents[i]).filter(t=>t&&t.side==s).reduce((a,t)=>a+num(t.amount),0);const groups={};for(const t of tx.filter(t=>t.match_group))(groups[t.match_group]??=[]).push(t);
 const tbl=s=>`<div class="card"><h2>${s=='Bank'?'Bank statement':'General ledger'} <span class="sub">${un(s).length} unmatched</span></h2><div class="tbl" style="max-height:50vh"><table><thead><tr><th></th><th>Date</th><th>Description</th><th class="n">Amount</th><th></th></tr></thead><tbody>
  ${un(s).map(t=>`<tr class="click ${SEL.has(t.id)?'sel':''}" data-t="${esc(t.id)}"><td><input type="checkbox" ${SEL.has(t.id)?'checked':''} aria-label="Select ${esc(t.memo)}" ${disabled()}></td><td>${esc(t.txn_date)}</td><td>${esc(t.memo)}</td><td class="n">${money(t.amount)}</td><td>${isLive()?`<button class="btn sm ghost" data-mk="${esc(t.id)}" title="Create a reconciling item from this line">→ item</button>`:''}</td></tr>`).join('')||'<tr><td colspan="5" class="empty">All matched.</td></tr>'}</tbody></table></div></div>`;
 const ok=SEL.size>1&&Math.abs(sum('Bank')-sum('GL'))<0.005&&sum('Bank')!==0;
 return `<h1>Transaction matching</h1><p class="sub">Operating cash (1010): bank feed against GL detail. Auto-match pairs equal amounts within ${esc(APP.match_days)} days (app.csv). Each match is written to the store as rows, so it has a source, a time and a history.</p>
 <div class="tools"><button class="btn" id="automatch" ${disabled()}>Run auto-match</button><button class="btn ghost" id="manmatch" ${ok&&isLive()?'':'disabled'}>Match selected</button>
 <span class="sub">Selected: bank ${money(sum('Bank'))} · GL ${money(sum('GL'))} ${SEL.size?(ok?pill('Balanced','p-ok'):pill('Out of balance by '+money(sum('Bank')-sum('GL')),'p-bad')):''}</span></div>
 <div class="match">${tbl('Bank')}${tbl('GL')}</div>
 <div class="card" style="margin-top:14px"><h2>Matched groups <span class="sub">${Object.keys(groups).length}</span></h2><table><thead><tr><th>Group</th><th>Bank</th><th>GL</th><th class="n">Amount</th><th>Matched by</th><th></th></tr></thead><tbody>
 ${Object.entries(groups).sort().reverse().map(([g,ts])=>`<tr><td>${esc(g)}</td><td>${ts.filter(t=>t.side=='Bank').map(t=>esc(t.memo)).join('<br>')}</td><td>${ts.filter(t=>t.side=='GL').map(t=>esc(t.memo)).join('<br>')}</td><td class="n">${money(ts.filter(t=>t.side=='Bank').reduce((a,t)=>a+num(t.amount),0))}</td><td class="sub">${esc(ts[0]._meta.match_group?.source)} · ${esc(when(ts[0]._meta.match_group?.learned_at))}</td><td>${isLive()?`<button class="btn sm danger" data-unmatch="${esc(g)}">Unmatch</button>`:''}</td></tr>`).join('')}</tbody></table></div>`}
function nextGroup(){const ns=DATA.store.filter(r=>r.attr=='match_group'&&r.value).map(r=>parseInt(String(r.value).slice(1))||0);return Math.max(0,...ns)+1}
function autoMatch(){const tx=kind('txn').filter(t=>t.status=='Unmatched');const gl=tx.filter(t=>t.side=='GL');const used=new Set();const rows=[];let g=nextGroup();
 for(const b of tx.filter(t=>t.side=='Bank')){const m=gl.find(x=>!used.has(x.id)&&Math.abs(num(x.amount)-num(b.amount))<0.005&&Math.abs(days(x.txn_date,b.txn_date))<=num(APP.match_days));
  if(m){used.add(m.id);const id='M'+String(g++).padStart(3,'0');for(const t of[b,m])rows.push({entity:t.id,attr:'match_group',value:id},{entity:t.id,attr:'status',value:'Matched'})}}
 if(!rows.length){toast('Auto-match found no new pairs');return}act(rows,`Auto-match paired ${rows.length/4} transactions`)}

/* ---------- journals ---------- */
let JF=null;
function newJournal(pre){JF=pre||{};OPEN=null;drawWs();VIEW='journals';render();setTimeout(()=>$('j_memo')?.focus(),0)}
function journals(){const js=kind('journal').sort((a,b)=>b.id.localeCompare(a.id));const accts=kind('account').sort((a,b)=>a.number.localeCompare(b.number));
 const ao=sel=>accts.map(a=>`<option value="${a.id}" ${a.id==sel?'selected':''}>${esc(a.number)} ${esc(a.name)}</option>`).join('');const f=JF||{};
 return `<h1>Journal entries</h1><p class="sub">Approval limit ${money(APP.approval_limit)}: at or above it only the controller can post. Whoever creates a journal can't post it.</p>
 ${isLive()?`<div class="card" style="margin-bottom:14px"><h2>New journal</h2><div class="form">
 <label>Type<select class="s" id="j_type">${core.allowed('je_type').map(x=>`<option ${x==f.je_type?'selected':''}>${x}</option>`).join('')}</select></label>
 <label style="grid-column:span 2">Memo<input class="s" id="j_memo" value="${esc(f.memo||'')}"></label><label>Amount<input class="s" id="j_amt" value="${esc(f.amount||'')}"></label>
 <label>Debit<select class="s" id="j_dr">${ao(f.debit)}</select></label><label>Credit<select class="s" id="j_cr">${ao(f.credit)}</select></label>
 <label>Reconciliation<select class="s" id="j_rec"><option value="">(none)</option>${kind('recon').sort((a,b)=>a.number.localeCompare(b.number)).map(r=>`<option value="${r.id}" ${r.id==f.recon?'selected':''}>${esc(r.number)} ${esc(r.name)}</option>`).join('')}</select></label>
 <button class="btn" id="jcreate">Create draft</button></div></div>`:''}
 <div class="tbl"><table><thead><tr><th>Entry</th><th>Type</th><th>Memo</th><th>Debit</th><th>Credit</th><th class="n">Amount</th><th>Created by</th><th>Approver</th><th>Status</th></tr></thead><tbody>
 ${js.map(j=>`<tr class="click" data-j="${esc(j.id)}"><td><b>${esc(j.id.split(':')[1])}</b></td><td>${esc(j.je_type)}</td><td>${esc(j.memo)}</td><td>${esc(S.ents[j.debit_account]?.number||'')}</td><td>${esc(S.ents[j.credit_account]?.number||'')}</td><td class="n">${money(j.amount)}</td><td>${esc(short(j.created_by))}</td><td>${esc(short(j.approver))}</td><td>${pill(j.status)}</td></tr>`).join('')}</tbody></table></div>`}
function createJournal(){const v=x=>($(x)?.value??'').trim();const n=Math.max(1000,...kind('journal').map(j=>parseInt(j.id.split('-')[1])||0),...DATA.holds.filter(h=>h.entity.startsWith('journal:')).map(h=>parseInt(h.entity.split('-')[1])||0))+1;const id='journal:JE-'+n;
 const rows=[['kind','journal'],['je_type',v('j_type')],['memo',v('j_memo')],['amount',v('j_amt')],['debit_account',v('j_dr')],['credit_account',v('j_cr')],['created_by',ME],['approver',''],['status','Draft']].map(([a,x])=>({entity:id,attr:a,value:x}));
 if(v('j_rec'))rows.push(...[['from',id],['kind','adjusts'],['to',v('j_rec')],['rule','page']].map(([a,x])=>({entity:'edge:'+id+':recon',attr:a,value:x})));
 rows.push(...[['from',id],['kind','in_period'],['to',PERIOD],['rule','page']].map(([a,x])=>({entity:'edge:'+id+':period',attr:a,value:x})));
 const r=act(rows,'Journal '+id.split(':')[1]+' created');if(r&&!r.held.length&&!r.refused.length){JF=null;render()}}
function jWs(id){const j=S.ents[id];if(!j)return`<div class="wshead"><button class="x" data-a="close">×</button><h1>Not in the store at this time</h1></div>`;
 const acts={'Draft':`<button class="btn" data-a="jsubmit">Submit for approval</button>`,'Submitted':`<button class="btn" data-a="jpost">Approve &amp; post</button><button class="btn danger" data-a="jreject">Reject</button>`,'Rejected':`<button class="btn ghost" data-a="jdraft">Return to draft</button>`}[j.status]||'';
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><div class="sub" style="margin:0">${esc(j.je_type)} journal · created by ${esc(name(j.created_by))}</div><h1>${esc(id.split(':')[1])} ${esc(j.memo)} ${pill(j.status)}</h1>
 <div class="tools" style="margin:8px 0 0">${isLive()?acts:''}</div><div id="verdict"></div></div>
 <div class="wsbody"><div><div class="card"><h2>Lines</h2><table><thead><tr><th>Account</th><th class="n">Debit</th><th class="n">Credit</th></tr></thead><tbody>
 <tr><td>${esc(name(j.debit_account))}</td><td class="n">${money(Math.abs(j.amount))}</td><td></td></tr><tr><td>${esc(name(j.credit_account))}</td><td></td><td class="n">${money(Math.abs(j.amount))}</td></tr></tbody></table>
 <p class="sub" style="margin-top:8px">Adjusts: ${j.recon?`<a href="#" data-r="${esc(j.recon)}">${esc(name(j.recon))}</a>`:'none'}</p></div>
 <div class="card" style="margin-top:14px"><h2>Comments</h2>${comments(id)}</div></div>
 <div>${holdsFor(id)}<div class="card"><h2>History</h2><div class="hist">${hist(id)}</div></div></div></div>`}

/* ---------- close checklist ---------- */
function tasks(){const P=S.ents[PERIOD]||{};const ts=kind('task');const wds=[...new Set(ts.map(t=>+t.workday))].sort((a,b)=>a-b);
 return `<h1>Close checklist</h1><p class="sub">Tasks by close workday. Dependencies are rules: a task can't be completed before the one it depends on.</p>
 <div class="card" style="margin-bottom:14px;display:flex;gap:18px;align-items:center;flex-wrap:wrap"><div><b>${esc(P.name)}</b> ${pill(P.status)}${P.locked_by?' <span class="sub">locked by '+esc(name(P.locked_by))+'</span>':''}</div>
 <span class="sub">${P.approved}/${P.recons} reconciliations approved · ${P.tasks_done}/${P.tasks} tasks done · ${P.journals_pending} journals pending</span><span style="flex:1"></span>
 ${isLive()?(P.status=='Open'?`<button class="btn" id="lock">Lock period</button>`:`<input class="s" id="reason" placeholder="Reason to reopen"><button class="btn danger" id="unlock">Reopen period</button>`):''}</div>
 <div class="wd">${wds.map(w=>`<div class="col"><h4>WD${w>0?'+'+w:w} · ${esc(ts.find(t=>+t.workday==w).due)}</h4>${ts.filter(t=>+t.workday==w).map(t=>`<div class="task" data-task="${esc(t.id)}"><b>${esc(t.name)}</b>
  <div class="meta">${pill(t.status)}<span class="pill">${esc(short(t.owner))}</span>${t.blocked?pill('Blocked','p-bad'):''}${t.late?pill('Late','p-bad'):''}</div>
  ${t.depends_on?`<div class="sub" style="margin:4px 0 0;font-size:12px">After: ${esc(name(t.depends_on))}</div>`:''}
  ${isLive()?`<div style="margin-top:6px">${t.status=='To do'?`<button class="btn sm ghost" data-ts="In progress">Start</button>`:t.status=='In progress'?`<button class="btn sm" data-ts="Done">Complete</button>`:`<button class="btn sm ghost" data-ts="In progress">Reopen</button>`}</div>`:''}</div>`).join('')}</div>`).join('')}</div>`}

/* ---------- exceptions, audit, rules ---------- */
function exceptions(){const hs=DATA.holds.filter(h=>!T||h.held_at<=T);const codes=[...new Set(hs.map(h=>h.code))].sort();const show=hs.filter(h=>!HOLDF||h.code==HOLDF).sort((a,b)=>b.held_at.localeCompare(a.held_at));
 return `<h1>Exceptions &amp; holds</h1><p class="sub">Changes the gate would not store, each with its reason. Held rows never reached the store; nothing was lost or silently overwritten. Rows marked "waits" are the rest of a change held as one unit.</p>
 <div class="tabs"><button data-hf="" class="${HOLDF?'':'on'}">All ${hs.length}</button>${codes.map(c=>`<button data-hf="${c}" class="${HOLDF==c?'on':''}">${c} ${hs.filter(h=>h.code==c).length}</button>`).join('')}</div>
 <div class="tbl"><table><thead><tr><th>Held at</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Reason</th><th>Source</th></tr></thead><tbody>
 ${show.map(h=>`<tr class="click" data-r="${esc(h.entity)}" style="${h.reason.startsWith('waits')?'opacity:.6':''}"><td>${esc(when(h.held_at))}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(name(h.entity))}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.reason)}</td><td class="sub">${esc(h.source||h.source_row)}</td></tr>`).join('')}</tbody></table></div>`}
let AQ='';
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!AQ||(r.entity+' '+name(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">${DATA.store.length} rows in the store (${DATA.store.filter(r=>r.superseded_at).length} archived). ${replayed?replayed+' page changes replayed from this browser through the gate.':''}</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table><thead><tr><th>#</th><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>Replaced at</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The app's business rules are these rows (pack CSVs). The page and the build run the same gate over them.</p>
 <div class="card"><h2>Workflow rules <span class="sub">rules.csv</span></h2><table><thead><tr><th>From</th><th>To</th><th>Kind</th><th>Requires</th><th>Message when it fails</th></tr></thead><tbody>${DATA.rules.map(r=>`<tr><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-amb'):pill('path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Tolerances &amp; thresholds <span class="sub">app.csv</span></h2><table><tbody>${['tolerance','flux_pct','flux_amt','approval_limit','match_days'].map(k=>`<tr><td><code>param('${k}')</code></td><td>${esc(APP[k])}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv: the gate</span></h2><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b></td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc((d.allowed||'').split('|').join(', '))}</td><td class="sub">${esc(d.blank_meaning||'(held)')}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields <span class="sub">computed.csv</span></h2><table><thead><tr><th>On</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>`}

/* ---------- render & events ---------- */
const VIEWS={dashboard,recons,matching,journals,tasks,exceptions,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function bind(){const q=$('q');if(q)q.oninput=()=>{Q=q.value;const p=q.selectionStart;render();const n=$('q');n.focus();n.setSelectionRange(p,p)};
 const aq=$('aq');if(aq)aq.oninput=()=>{AQ=aq.value;const p=aq.selectionStart;render();const n=$('aq');n.focus();n.setSelectionRange(p,p)};
 if($('automatch'))$('automatch').onclick=autoMatch;
 if($('manmatch'))$('manmatch').onclick=()=>{const id='M'+String(nextGroup()).padStart(3,'0');const rows=[];for(const t of SEL)rows.push({entity:t,attr:'match_group',value:id},{entity:t,attr:'status',value:'Matched'});SEL.clear();act(rows,'Matched as '+id)};
 if($('jcreate'))$('jcreate').onclick=createJournal;
 if($('lock'))$('lock').onclick=()=>act([{entity:PERIOD,attr:'locked_by',value:ME},{entity:PERIOD,attr:'status',value:'Locked'}],'Period locked');
 if($('unlock'))$('unlock').onclick=()=>act([{entity:PERIOD,attr:'reopen_reason',value:$('reason').value},{entity:PERIOD,attr:'status',value:'Open'}],'Period reopened');
 if($('export'))$('export').onclick=()=>{const csv=core.exportCsv();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='page-changes.csv';a.click();toast(csv.split('\n').length-1+' rows exported')};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
$('main').addEventListener('click',e=>{const t=e.target;
 const th=t.closest('th[data-sort]');if(th){const c=th.dataset.sort;SORT={c,d:SORT.c==c?-SORT.d:1};render();return}
 const rv=t.closest('[data-rv]');if(rv){RV=rv.dataset.rv;render();return}
 const hf=t.closest('[data-hf]');if(hf){HOLDF=hf.dataset.hf;render();return}
 const go=t.closest('[data-go]');if(go){e.preventDefault();VIEW=go.dataset.go;render();return}
 const mk=t.closest('[data-mk]');if(mk){const x=S.ents[mk.dataset.mk];const amt=x.side=='GL'?num(x.amount):-num(x.amount);const iid='item:1010-t'+x.id.split(':')[1];
  act([['kind','item'],['item_type',x.side=='GL'?(amt>0?'Deposit in transit':'Outstanding check'):(amt>0?'Bank fee':'Unrecorded')],['memo',x.memo],['amount',amt.toFixed(2)],['item_date',x.txn_date],['status','Open'],['created_by',ME]].map(([a,v])=>({entity:iid,attr:a,value:v}))
   .concat([['from',iid],['kind','explains'],['to',x.recon],['rule','from unmatched '+x.side+' line']].map(([a,v])=>({entity:'edge:'+iid,attr:a,value:v}))),'Reconciling item created');return}
 const um=t.closest('[data-unmatch]');if(um){const g=um.dataset.unmatch;act(kind('txn').filter(x=>x.match_group==g).flatMap(x=>[{entity:x.id,attr:'match_group',value:''},{entity:x.id,attr:'status',value:'Unmatched'}]),'Unmatched '+g);return}
 const tr=t.closest('[data-t]');if(tr&&isLive()){const id=tr.dataset.t;SEL.has(id)?SEL.delete(id):SEL.add(id);render();return}
 const ts=t.closest('[data-ts]');if(ts){const id=t.closest('[data-task]').dataset.task;act([{entity:id,attr:'status',value:ts.dataset.ts}],'Task '+ts.dataset.ts.toLowerCase());return}
 const j=t.closest('[data-j]');if(j){openWs(j.dataset.j);return}
 const r=t.closest('[data-r]');if(r){const id=r.dataset.r;if(id.startsWith('recon:')||id.startsWith('journal:'))openWs(id);return}});
$('wsin').addEventListener('click',e=>{const r=e.target.closest('[data-r]');if(r){e.preventDefault();openWs(r.dataset.r)}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});
window.rowappState=()=>S;window.rowappGate=(entity,attr,value)=>core.gate([{entity,attr,value}],ME);window.rowappEval=(src,ent,ctx)=>ev(X(src),ent,ctx||S);window.ledgerline={core,act,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
refresh();
