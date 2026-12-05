/* Bastion GRC: the app-specific screens. All business data lives in the DERPYBase row store (rowcore.js); every
   change goes through core.commit(), so the dictionary, rules.csv guards and the kernel's holds decide it. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'bastion-grc-v1'});
core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('bastion-me')||'person:owen'}catch(e){return'person:owen'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),RV='all',Q='',SORT={c:'ref',d:1},OPEN=null,HEAT=null,HEATMODE='residual',HOLDF='',AQ='',NEWRISK=false;
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const short=id=>{const e=S.ents[id];return e&&e.name?e.name.split(' ')[0]:''};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const label=id=>{const e=S.ents[id];return e?(e.ref?e.ref+' ':'')+(e.name||''):id};
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
const firstHold=r=>r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];
/* one door: every user action is one change to the store, gated */
function act(rows,what){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 /* a page action is all-or-nothing across records: if the gate would hold any record's part, only the held
    records' rows are sent (so the hold is recorded with its reason) and nothing else is stored */
 const pre=core.gate(rows,ME);if(pre.held.length&&!pre.refused.length){const bad=new Set(pre.held.map(h=>h.row.entity));
  rows=rows.filter(r=>bad.has(r.entity)||rows.some(x=>x.entity==r.entity.replace(/^edge:/,'').split(':').slice(0,2).join(':')&&bad.has(x.entity)))}
 const r=core.commit(rows,{source:'Bastion page ('+name(ME)+')',me:ME,label:what});
 if(r.held.length||r.refused.length)DRAFTKEEP=true;
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=firstHold(r);toast('Held ('+h.code+'): '+h.why,true)}
 else toast(what+' - saved at '+when(r.at));
 LAST=r;refresh();return r}
let LAST=null,NF={},DRAFT={},DRAFTKEEP=false;
const PILL={'Mitigated':'p-ok','Accepted':'p-blue','Closed':'p-ok','Active':'p-ok','Completed':'p-ok','Approved':'p-ok','Effective':'p-ok',
 'Treatment':'p-amb','Remediation':'p-amb','In progress':'p-amb','In review':'p-vio','Pending validation':'p-vio','Assessed':'p-vio','Requested':'p-vio',
 'Open':'p-bad','Ineffective':'p-bad','Partially effective':'p-amb','Denied':'p-bad','Critical':'p-bad','High':'p-bad','Medium':'p-amb','Low':'p-ok',
 'Pass':'p-ok','Pass with exceptions':'p-amb','Fail':'p-bad','Covered':'p-ok','Partial':'p-amb','Not covered':'p-bad','Retired':'','Draft':'','Identified':'','Planned':'','Not tested':''};
const pill=(s,cls)=>s===''||s==null?'':`<span class="pill ${cls??PILL[s]??''}">${esc(s)}</span>`;
const band=v=>v===''?'':v>=num(APP.critical_score)?'Critical':v>=num(APP.high_score)?'High':v>=num(APP.medium_score)?'Medium':'Low';
const score=v=>v===''?'<span class="sub">-</span>':`${pill(String(v),PILL[band(v)])}`;
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the programme as it was recorded at <b>${esc(when(T))}</b>. Changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;RPT=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;RPT=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('bastion-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark';$('theme').textContent=r.dataset.theme?'Light':'Dark'};

/* ---------- nav ---------- */
const NAV=[['dashboard','Dashboard'],['risks','Risk register'],['controls','Controls & testing'],['issues','Issues & findings'],['policies','Policies & exceptions'],['compliance','Compliance'],
 ['holds','Gate holds'],['audit','Audit trail'],['rules','Rules & dictionary']];
const visHolds=()=>DATA.holds.filter(h=>(!T||h.held_at<=T)&&!h.reason.startsWith('waits'));
function nav(){const cnt={risks:kind('risk').filter(r=>r.above_appetite).length,controls:kind('test').filter(t=>t.status!='Completed').length,issues:kind('issue').filter(i=>i.is_open).length,
  policies:kind('waiver').filter(w=>w.status=='Requested').length,compliance:kind('requirement').filter(r=>r.coverage!='Covered').length,holds:visHolds().length};
 $('nav').innerHTML='<h4>Programme</h4>'+NAV.map(([id,l],i)=>(i==6?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${['holds','issues'].includes(id)&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- dashboard ---------- */
function heatmap(mode){const rs=kind('risk');const L=mode=='residual'?'res_likelihood':'likelihood',I=mode=='residual'?'res_impact':'impact';
 const cell=(l,i)=>rs.filter(r=>num(r[L])==l&&num(r[I])==i);const cls=v=>v>=num(APP.high_score)?'h4':v>num(APP.appetite)?'h3':v>=num(APP.medium_score)?'h2':'h1';
 let h='';for(let l=5;l>=1;l--){h+=`<div class="ax">${l}</div>`;for(let i=1;i<=5;i++){const n=cell(l,i).length;h+=`<div class="c ${cls(l*i)} ${HEAT==l+'-'+i?'on':''}" data-heat="${l}-${i}" title="Likelihood ${l} x impact ${i} = ${l*i}">${n||''}</div>`}}
 h+='<div></div>'+[1,2,3,4,5].map(i=>`<div class="ax">${i}</div>`).join('');
 const sel=HEAT?cell(...HEAT.split('-').map(Number)):[];
 return `<div class="tabs"><button data-hm="residual" class="${mode=='residual'?'on':''}">Residual</button><button data-hm="inherent" class="${mode=='inherent'?'on':''}">Inherent</button></div>
 <div style="display:flex;gap:8px"><div style="writing-mode:vertical-rl;transform:rotate(180deg);font-size:12px;color:var(--soft);text-align:center">Likelihood</div><div style="flex:1"><div class="heat" id="heat">${h}</div><div class="sub" style="text-align:center;margin:4px 0 0">Impact</div></div></div>
 ${HEAT?`<h3>Likelihood ${HEAT.split('-')[0]} x impact ${HEAT.split('-')[1]}</h3>${sel.map(r=>`<div class="rel" data-r="${esc(r.id)}"><span><b>${esc(r.ref)}</b> ${esc(r.name)}</span>${pill(r.status)}</div>`).join('')||'<p class="sub">No risks in this cell.</p>'}`:'<p class="sub" style="margin-top:8px">Click a cell to list its risks. Appetite: residual score up to '+esc(APP.appetite)+'.</p>'}`}
function dashboard(){const rs=kind('risk'),cs=kind('control').filter(c=>c.status=='Active'),is=kind('issue'),req=kind('requirement'),ws=kind('waiver');
 const above=rs.filter(r=>r.above_appetite),open=is.filter(i=>i.is_open),over=open.filter(i=>i.overdue),eff=cs.filter(c=>c.effectiveness=='Effective'),tested=cs.filter(c=>c.effectiveness!='Not tested');
 const cov=req.filter(r=>r.coverage=='Covered');const holds=visHolds();
 const proposed=DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T));
 const att=[...rs.filter(r=>r.review_late).map(r=>[r.id,pill('Review overdue','p-amb'),`<b>${esc(r.ref)}</b> ${esc(r.name)}: review was due ${esc(r.review_due)}`]),
  ...over.map(i=>[i.id,pill('Overdue','p-bad'),`<b>${esc(i.ref)}</b> ${esc(i.name)} (${esc(i.severity)}) is ${i.days_late} days past due`]),
  ...cs.filter(c=>c.gap).map(c=>[c.id,pill(c.effectiveness),`<b>${esc(c.ref)}</b> ${esc(c.name)}`]),
  ...kind('policy').filter(p=>p.review_late).map(p=>[p.id,pill('Policy review due','p-amb'),`<b>${esc(p.ref)}</b> ${esc(p.name)} was due for review ${esc(p.next_review)}`]),
  ...kind('test').filter(t=>t.overdue).map(t=>[t.id,pill('Test late','p-amb'),`${esc(t.name)} was due ${esc(t.due)}`]),
  ...proposed.map(p=>[p.entity,pill('Proposed','p-vio'),`${esc(p.source)} suggests ${esc(p.attr.replace(/_/g,' '))} = ${esc(p.value)} for <b>${esc(label(p.entity))}</b>`])];
 const sev=['Critical','High','Medium','Low'];const byCat={};for(const r of rs)(byCat[r.category]??=[]).push(r);
 return `<h1>Risk and compliance overview</h1><p class="sub">${esc(APP.entity_name)} · today ${esc(DATA.today)} · risk appetite: residual score ${esc(APP.appetite)} or below</p>
 <div class="grid g4">
 <div class="card kpi"><div class="l">Risks above appetite</div><div class="v" style="color:${above.length?'var(--warn)':'inherit'}">${above.length}<span class="sub" style="font-size:14px"> / ${rs.length}</span></div><div class="d">${rs.filter(r=>r.status=='Identified'||r.status=='Assessed').length} still awaiting treatment</div></div>
 <div class="card kpi"><div class="l">Open issues</div><div class="v">${open.length}</div><div class="d"><span style="color:var(--warn)">${over.length} overdue</span> · ${open.filter(i=>i.severity=='Critical'||i.severity=='High').length} critical or high</div></div>
 <div class="card kpi"><div class="l">Controls effective</div><div class="v">${tested.length?Math.round(eff.length*100/tested.length):0}%</div><div class="d">${eff.length} of ${tested.length} tested · ${cs.length-tested.length} active controls untested</div></div>
 <div class="card kpi"><div class="l">Requirements covered</div><div class="v">${req.length?Math.round(cov.length*100/req.length):0}%</div><div class="d">${cov.length} of ${req.length} · ${ws.filter(w=>w.status=='Approved').length} active policy exceptions</div></div>
 </div>
 <div class="card" style="margin-top:14px"><h2>My overdue issues</h2>${(()=>{const mine=over.filter(i=>i.owner==ME);return `<p class="sub">${mine.length} open issue${mine.length==1?'':'s'} you own ${mine.length?'are':'is'} past due (a due date of today is not overdue).</p><ul class="feed">${mine.map(i=>`<li data-r="${esc(i.id)}" style="cursor:pointer">${pill('Overdue','p-bad')} <b>${esc(i.ref)}</b> ${esc(i.name)} is ${i.days_late} days past due</li>`).join('')||'<li class="sub">None of your issues are overdue.</li>'}</ul>`})()}</div>
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>Risk heat map</h2>${heatmap(HEATMODE)}</div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">${att.map(([id,p,t])=>`<li data-r="${esc(id)}" style="cursor:pointer">${p} ${t}</li>`).join('')||'<li class="sub">Nothing needs attention.</li>'}
  <li><a href="#holds" data-go="holds">${holds.length} change${holds.length==1?'':'s'} held at the gate</a></li></ul></div></div>
 <div class="grid g2" style="margin-top:14px">
 <div class="card"><h2>Open issues by severity</h2><table><thead><tr><th>Severity</th><th class="n">Open</th><th class="n">Overdue</th><th style="width:45%"></th></tr></thead><tbody>
 ${sev.map(s=>{const o=open.filter(i=>i.severity==s);return`<tr><td>${pill(s)}</td><td class="n">${o.length}</td><td class="n">${o.filter(i=>i.overdue).length||''}</td><td><div class="bar"><i style="width:${open.length?o.length*100/open.length:0}%;background:var(--${s=='Low'?'ok':s=='Medium'?'amber':'warn'})"></i></div></td></tr>`}).join('')}</tbody></table>
 <h3>Risks by category</h3><table><thead><tr><th>Category</th><th class="n">Risks</th><th class="n">Above appetite</th><th class="n">Avg residual</th></tr></thead><tbody>
 ${Object.entries(byCat).sort().map(([c,l])=>{const sc=l.filter(r=>r.residual!=='');return`<tr><td>${esc(c)}</td><td class="n">${l.length}</td><td class="n">${l.filter(r=>r.above_appetite).length||''}</td><td class="n">${sc.length?(sc.reduce((a,r)=>a+r.residual,0)/sc.length).toFixed(1):'-'}</td></tr>`}).join('')}</tbody></table></div>
 <div class="card"><h2>Recent activity</h2><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&r.attr!='kind').sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,10).map(r=>`<li data-r="${esc(r.entity)}" style="cursor:pointer"><b>${esc(label(r.entity))}</b> ${esc(r.attr.replace(/_/g,' '))} → ${esc(r.value==null?'(blank)':S.ents[r.value]?name(r.value):r.value)} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

/* ---------- generic table ---------- */
function table(id,cols,rows,empty){rows=[...rows].sort((a,b)=>{const x=a[SORT.c],y=b[SORT.c];return(typeof x=='number'||typeof y=='number'?num(x)-num(y):String(x??'').localeCompare(String(y??'')))*SORT.d});
 return `<div class="tbl"><table id="${id}"><thead><tr>${cols.map(([c,l,k])=>`<th class="${k||''}" data-sort="${c}">${l}${SORT.c==c?(SORT.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}">${cols.map(([c,l,k,f])=>`<td class="${k||''}">${f?f(e):esc(e[c])}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="empty">${empty||'Nothing here.'}</td></tr>`}</tbody></table></div>`}
const match=(e,...f)=>!Q||f.map(x=>typeof x=='function'?x(e):e[x]).join(' ').toLowerCase().includes(Q.toLowerCase());
const search=ph=>`<input class="s" id="q" placeholder="${ph}" value="${esc(Q)}" aria-label="Search" style="width:280px">`;

/* ---------- risks ---------- */
const RCOLS=[['ref','Ref'],['name','Risk','',e=>`<b>${esc(e.name)}</b>${Object.values(e._meta).some(m=>m.approval=='proposed')?' '+pill('Suggestion','p-vio'):''}`],['category','Category'],['unit','Unit','',e=>esc(name(e.unit))],
 ['owner','Owner','',e=>esc(short(e.owner))],['inherent','Inherent','n',e=>score(e.inherent)],['residual','Residual','n',e=>score(e.residual)],['controls','Controls','n'],['open_issues','Issues','n',e=>e.open_issues||''],
 ['treatment','Treatment'],['status','Status','',e=>pill(e.status)],['review_due','Review','',e=>`<span style="${e.review_late?'color:var(--warn);font-weight:600':''}">${esc(e.review_due)}</span>`]];
function risks(){const v=DATA.views.find(x=>x.id==RV)||DATA.views[0];const all=kind('risk');const f=x=>e=>!x.filter||ev(X(x.filter),e,S);
 const rows=all.filter(f(v)).filter(e=>match(e,'ref','name','category','status',x=>name(x.owner)));
 return `<h1>Risk register</h1><p class="sub">${all.length} risks scored on 5x5 likelihood and impact. Saved views are rows in views.csv, written in the same expression language as the rules.</p>
 <div class="tabs">${DATA.views.map(x=>`<button data-rv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${all.filter(f(x)).length}</span></button>`).join('')}</div>
 <div class="tools">${search('Search ref, risk, owner, status')}<span class="sub">${rows.length} shown</span><span style="flex:1"></span><button class="btn" id="newrisk" ${isLive()?'':'disabled'}>New risk</button></div>
 ${NEWRISK?`<div class="card" style="margin-bottom:12px"><h2>Log a new risk</h2><div class="form">
  <label class="wide">Title<input class="s" id="n_name" value="${esc(NF.n_name||'')}"></label>
  <label>Category<select class="s" id="n_cat"><option value="">Choose…</option>${core.allowed('category').map(x=>`<option ${NF.n_cat==x?'selected':''}>${x}</option>`).join('')}</select></label>
  <label>Business unit<select class="s" id="n_unit">${kind('unit').map(u=>`<option value="${u.id}" ${NF.n_unit==u.id?'selected':''}>${esc(u.name)}</option>`).join('')}</select></label>
  <label>Owner<select class="s" id="n_owner">${people().map(p=>`<option value="${p.id}" ${p.id==(NF.n_owner||ME)?'selected':''}>${esc(p.name)}</option>`).join('')}</select></label>
  <label class="wide">Description<input class="s" id="n_desc" value="${esc(NF.n_desc||'')}"></label>
  <button class="btn" id="n_save">Log risk</button><button class="btn ghost" id="n_cancel">Cancel</button></div></div>`:''}
 ${table('rtable',RCOLS,rows,'No risks in this view.')}`}
function newRisk(){const v=x=>($(x)?.value??'').trim();for(const k of ['n_name','n_cat','n_unit','n_owner','n_desc'])NF[k]=v(k);const n=Math.max(0,...kind('risk').map(r=>+r.ref.slice(2)),...DATA.holds.filter(h=>h.entity.startsWith('risk:R-')).map(h=>+h.entity.slice(7)))+1;
 const ref='R-'+String(n).padStart(3,'0'),id='risk:'+ref;
 const r=act([{entity:id,attr:'kind',value:'risk'},{entity:id,attr:'ref',value:ref},{entity:id,attr:'name',value:v('n_name')},{entity:id,attr:'category',value:v('n_cat')},
  {entity:id,attr:'owner',value:v('n_owner')},{entity:id,attr:'description',value:v('n_desc')},{entity:id,attr:'status',value:'Identified'},
  {entity:'edge:'+id+':unit',attr:'from',value:id},{entity:'edge:'+id+':unit',attr:'kind',value:'in_unit'},{entity:'edge:'+id+':unit',attr:'to',value:v('n_unit')},{entity:'edge:'+id+':unit',attr:'rule',value:'logged on the page'}],'Risk '+ref+' logged');
 if(r&&!r.held.length&&!r.refused.length){NEWRISK=false;NF={};render();openWs(id)}}

/* ---------- controls & tests ---------- */
const CCOLS=[['ref','Ref'],['name','Control','',e=>`<b>${esc(e.name)}</b>`],['control_type','Type'],['in_audit_scope','In audit scope','',e=>esc(e.in_audit_scope||'not set')],['automation','Automation'],['frequency','Frequency'],['owner','Owner','',e=>esc(short(e.owner))],
 ['risks','Risks','',e=>esc((S.outgoing[e.id]||[]).filter(l=>l.kind=='mitigates').map(l=>S.ents[l.to]?.ref).join(', '))],['effectiveness','Effectiveness','',e=>pill(e.effectiveness)],['status','Status','',e=>pill(e.status)]];
const TCOLS=[['name','Test','',e=>`<b>${esc(e.name)}</b>`],['control','Control','',e=>esc(label(e.control))],['tester','Tester','',e=>esc(short(e.tester))],['due','Due','',e=>`<span style="${e.overdue?'color:var(--warn);font-weight:600':''}">${esc(e.due)}</span>`],
 ['sample_size','Sample','n'],['exceptions_found','Exceptions','n'],['result','Result','',e=>pill(e.result)],['status','Status','',e=>pill(e.status)]];
let RPT=null;
function asOfRows(){return kind('control').map(c=>{const tests=inn(c.id,'tests').map(i=>S.ents[i]).filter(t=>t&&t.result).sort((a,b)=>String(b.due).localeCompare(String(a.due)));const last=tests[0];
 const open=inn(c.id,'found_on').map(i=>S.ents[i]).filter(i=>i&&i.is_open==='open').length;
 return{ref:c.ref,id:c.id,name:c.name,owner:name(c.owner),status:c.status,frequency:c.frequency,last_result:last?last.result:'',last_test_due:last?last.due:'',open_issues:open}}).sort((a,b)=>a.ref.localeCompare(b.ref))}
function asOfCard(){const ts=core.times();const rows=RPT&&T!=null?asOfRows():null;
 return `<div class="card" style="margin-top:14px" id="asof_card"><h2>Control report as of a date</h2><p class="sub">Each control as it was recorded on or before the date you choose: owner, status, frequency, last test result (by test due date) and open issues. Read-only.</p>
 <div class="tools"><label>As of <input type="date" class="s" id="rpt_date" value="${esc(RPT||DATA.today)}"></label><button class="btn" id="rpt_run">Run report</button>${rows?`<button class="btn ghost" id="rpt_csv">Export CSV</button>`:''}<span class="sub">${ts.length} recorded change times</span></div>
 ${rows?`<table id="rpt"><thead><tr><th>Ref</th><th>Control</th><th>Owner</th><th>Status</th><th>Frequency</th><th>Last test</th><th class="n">Open issues</th></tr></thead><tbody>${rows.map(r=>`<tr data-c="${esc(r.id)}"><td>${esc(r.ref)}</td><td>${esc(r.name)}</td><td class="own">${esc(r.owner)}</td><td>${esc(r.status)}</td><td>${esc(r.frequency)}</td><td>${esc(r.last_result)} ${esc(r.last_test_due)}</td><td class="n">${r.open_issues}</td></tr>`).join('')}</tbody></table>`:''}</div>`}
function asOfCsv(){const rows=asOfRows();const cols=['ref','name','owner','status','frequency','last_result','last_test_due','open_issues'];const q=v=>'"'+String(v??'').replace(/"/g,'""')+'"';
 const csv=[cols.join(',')].concat(rows.map(r=>cols.map(c=>q(r[c])).join(','))).join('\n')+'\n';const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='controls-as-of-'+RPT+'.csv';a.click()}
function controls(){const cs=kind('control').filter(e=>match(e,'ref','name','effectiveness',x=>name(x.owner)));
 return `<h1>Controls &amp; testing</h1><p class="sub">The control library, linked to the risks it mitigates and the requirements it satisfies. Effectiveness comes from completed tests.</p>
 <div class="tools">${search('Search controls')}<span class="sub">${cs.length} shown</span></div>${table('ctable',CCOLS,cs)}${asOfCard()}
 <h2 style="margin-top:18px">Control tests</h2>${table('ttable',TCOLS,kind('test'))}`}

/* ---------- issues ---------- */
const ICOLS=[['ref','Ref'],['name','Issue','',e=>`<b>${esc(e.name)}</b>`],['severity','Severity','',e=>pill(e.severity)],['source_type','Source'],['risk','Risk','',e=>esc(S.ents[e.risk]?.ref||'')],
 ['owner','Owner','',e=>esc(short(e.owner))],['due','Due','',e=>`<span style="${e.overdue?'color:var(--warn);font-weight:600':''}">${esc(e.due)}${e.overdue?' ('+e.days_late+'d late)':''}</span>`],['status','Status','',e=>pill(e.status)]];
let IF='open';
function committeeList(){const q=kind('issue').filter(i=>i.closure_reason=='Asset Decommissioned'&&i.status=='Closed'&&i.committee_decision!='Accepted');
 return `<h2 style="margin-top:18px">Quarterly risk committee review: closed as Asset Decommissioned</h2><p class="sub">Each closure needs the committee's Accept or Reopen. Reopen returns the issue to Open with the comment in its history.</p>
 <div class="tools"><label>Decision <select class="s" id="cm_dec"><option>Accepted</option><option>Reopen</option></select></label><input class="s" id="cm_comment" placeholder="Committee comment"></div>
 <table id="cmtable"><thead><tr><th>Issue</th><th>Evidence</th><th>Approved by</th><th>Closed</th><th></th></tr></thead><tbody>${q.map(i=>`<tr data-r="${esc(i.id)}"><td><b>${esc(i.ref)}</b> ${esc(i.name)}</td><td>${esc(i.closure_evidence)}</td><td>${esc(name(i.approver))}</td><td>${esc(i.closed_on||'see history')}</td><td><button class="btn sm" data-cm="${esc(i.id)}">Record decision</button></td></tr>`).join('')||'<tr><td colspan="5" class="sub">Nothing waits for review.</td></tr>'}</tbody></table></div>`}
function issues(){const all=kind('issue');const fs={open:['Open',i=>i.is_open],overdue:['Overdue',i=>i.overdue],validation:['Pending validation',i=>i.status=='Pending validation'],all:['All',()=>true]};
 const rows=all.filter(fs[IF][1]).filter(e=>match(e,'ref','name','severity','status',x=>name(x.owner)));
 return `<h1>Issues &amp; findings</h1><p class="sub">Findings from control tests, audits, regulators and self-identification, tracked from action plan to independent validation.</p>
 <div class="tabs">${Object.entries(fs).map(([k,[l,f]])=>`<button data-if="${k}" class="${IF==k?'on':''}">${l} <span class="sub">${all.filter(f).length}</span></button>`).join('')}</div>
 <div class="tools">${search('Search issues')}<span class="sub">${rows.length} shown</span></div>${table('itable',ICOLS,rows,'No issues in this view.')}${committeeList()}`}

/* ---------- policies & exceptions ---------- */
const PCOLS=[['ref','Ref'],['name','Policy','',e=>`<b>${esc(e.name)}</b>`],['version','Version'],['owner','Owner','',e=>esc(short(e.owner))],['approver','Approved by','',e=>esc(short(e.approver))],
 ['next_review','Next review','',e=>`<span style="${e.review_late?'color:var(--warn);font-weight:600':''}">${esc(e.next_review)}</span>`],['active_waivers','Active exceptions','n',e=>e.active_waivers||''],['status','Status','',e=>pill(e.status)]];
const WCOLS=[['ref','Ref'],['name','Exception','',e=>`<b>${esc(e.name)}</b>${e.extended_flag?' '+pill('Extended: Board approved','p-bad'):''}`],['policy','Policy','',e=>esc(S.ents[e.policy]?.ref||'')],['requested_by','Requested by','',e=>esc(short(e.requested_by))],
 ['approver','Approver','',e=>esc(short(e.approver))],['expires','Expires','',e=>esc(e.expires)+(e.days_left!==''&&e.status=='Approved'?` <span class="sub">(${e.days_left}d)</span>`:'')],['status','Status','',e=>pill(e.status)]];
function policies(){return `<h1>Policies &amp; exceptions</h1><p class="sub">Policy lifecycle with independent approval, and time-boxed exceptions with compensating controls (maximum term ${esc(APP.max_waiver_days)} days).</p>
 ${table('ptable',PCOLS,kind('policy'))}<h2 style="margin-top:18px">Policy exceptions</h2>${table('wtable',WCOLS,kind('waiver'))}`}

/* ---------- compliance ---------- */
function compliance(){const req=kind('requirement');const fws=[...new Set(req.map(r=>r.framework))].sort();
 return `<h1>Compliance</h1><p class="sub">Requirements from four invented frameworks mapped to controls. Covered = every mapped control tested effective.</p>
 <div class="grid g4" style="margin-bottom:14px">${fws.map(f=>{const l=req.filter(r=>r.framework==f),c=l.filter(r=>r.coverage=='Covered').length;return`<div class="card kpi"><div class="l">${esc(f)}</div><div class="v">${Math.round(c*100/l.length)}%</div><div class="bar" style="margin-top:6px"><i style="width:${c*100/l.length}%;background:var(--ok)"></i><i style="width:${l.filter(r=>r.coverage=='Partial').length*100/l.length}%;background:var(--amber)"></i></div><div class="d">${c} of ${l.length} requirements covered</div></div>`}).join('')}</div>
 ${fws.map(f=>`<h2 style="margin-top:14px">${esc(f)}</h2>${table('req-'+f.split(' ')[0],[['ref','Ref'],['name','Requirement'],['mapped','Controls','',e=>esc(Object.values(S.edges).filter(x=>x.kind=='satisfies'&&x.to==e.id).map(x=>S.ents[x.from]?.ref).join(', ')||'none')],['coverage','Coverage','',e=>pill(e.coverage)]],req.filter(r=>r.framework==f))}`).join('')}`}

/* ---------- holds ---------- */
function holdsView(){const all=DATA.holds.filter(h=>!T||h.held_at<=T);const codes=[...new Set(all.map(h=>h.code))].sort();const hs=all.filter(h=>!HOLDF||h.code==HOLDF);
 return `<h1>Gate holds</h1><p class="sub">Changes the DERPYBase gate would not store: unknown codes, blanks with no meaning, and workflow changes that break a rule in rules.csv. Nothing here reached the store; each row keeps who sent it and why it waits.</p>
 <div class="tabs"><button data-hf="" class="${HOLDF?'':'on'}">All <span class="sub">${all.length}</span></button>${codes.map(c=>`<button data-hf="${c}" class="${HOLDF==c?'on':''}">${c} <span class="sub">${all.filter(h=>h.code==c).length}</span></button>`).join('')}</div>
 <div class="tbl"><table id="htable"><thead><tr><th>Held at</th><th>Record</th><th>Change</th><th>Code</th><th>Reason</th><th>Source</th></tr></thead><tbody>
 ${hs.map(h=>`<tr class="click" data-r="${esc(h.entity)}"><td>${esc(when(h.held_at))}</td><td>${esc(label(h.entity))}</td><td>${esc(h.attr)} → '${esc(h.value)}'</td><td>${pill(h.code,'p-bad')}</td><td>${esc(h.reason)}</td><td class="sub">${esc(h.source||h.source_row)}</td></tr>`).join('')||'<tr><td colspan="6" class="empty">No holds.</td></tr>'}</tbody></table></div>`}

/* ---------- audit trail ---------- */
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')).filter(r=>!AQ||[r.entity,label(r.entity),r.attr,r.value,r.source].join(' ').toLowerCase().includes(AQ.toLowerCase())).sort((a,b)=>b.id-a.id);
 return `<h1>Audit trail</h1><p class="sub">Every value ever stored, newest first, with source, origin, approval and recorded time. Replaced values are archived, never overwritten.</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field, value or source" value="${esc(AQ)}" style="width:320px"><span class="sub">${rows.length} rows</span><span style="flex:1"></span><button class="btn ghost" id="export">Export page changes (CSV)</button><button class="btn danger" id="reset">Reset page changes</button></div>
 <div class="tbl"><table id="atable"><thead><tr><th>#</th><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>Replaced</th></tr></thead><tbody>
 ${rows.slice(0,400).map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(label(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value==null?'(blank)':S.ents[r.value]?name(r.value):r.value)}</td><td class="sub">${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td class="sub">${esc(when(r.superseded_at||''))}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- rules ---------- */
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The app's data and workflow rules are rows, not code: dictionary.csv admits fields and codes, rules.csv allows status moves and guards them, computed.csv derives scores and coverage.</p>
 <div class="card"><h2>Workflow rules (${DATA.rules.length})</h2><div class="tbl" style="max-height:50vh"><table id="rulestable"><thead><tr><th>Field</th><th>From</th><th>To</th><th>Requires</th><th>Message</th><th>Mode</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td><td>${esc(r.mode||'path')}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>Tunables (app.csv)</h2><dl class="kv">${Object.entries(APP).map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary (${DATA.dictionary.length} fields)</h2><div class="tbl" style="max-height:50vh"><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td class="sub">${esc((d.allowed||'').replace(/\|/g,', '))}</td><td class="sub">${esc(d.blank_meaning)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields (${DATA.computed.length})</h2><div class="tbl" style="max-height:40vh"><table><thead><tr><th>Kind</th><th>Field</th><th>Expression</th></tr></thead><tbody>
 ${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div></div>`}

/* ---------- record workspace (all kinds) ---------- */
const FIELDS={risk:['name','category','description','owner','likelihood','impact','res_likelihood','res_impact','treatment','acceptance_reason','review_due'],
 control:['name','control_type','automation','frequency','owner','in_audit_scope'],test:['tester','due','sample_size','exceptions_found','result','notes'],
 issue:['name','severity','owner','due','action_plan','closure_evidence'],policy:['name','version','owner','next_review'],waiver:['justification','compensating','expires'],
 requirement:[],person:[],unit:[]};
const STAGES={risk:['Identified','Assessed','Treatment','Mitigated|Accepted','Closed'],test:['Planned','In progress','Completed'],issue:['Open','Remediation','Pending validation','Closed'],
 policy:['Draft','In review','Approved'],waiver:['Requested','Approved|Denied'],control:['Draft','Active']};
const PERSON_ATTRS=['owner','approver','tester','validator','requested_by','created_by'];
const disabled=()=>isLive()?'':'disabled';
function input(e,a){const d=core.DIC[a]||{},v=(DRAFT[e.id]||{})[a]??e[a]??'',id='f_'+a,lab=esc((d.meaning||a).replace(/ \(a person entity id\)/,''));
 if(PERSON_ATTRS.includes(a))return `<label>${lab}<select class="s" id="${id}" ${disabled()}><option value="">(${esc(d.blank_meaning||'none')})</option>${people().map(p=>`<option value="${p.id}" ${p.id==v?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}</select></label>`;
 if(['likelihood','impact','res_likelihood','res_impact'].includes(a))return `<label>${lab}<select class="s" id="${id}" ${disabled()}><option value="">(not assessed)</option>${[1,2,3,4,5].map(n=>`<option ${String(n)==String(v)?'selected':''}>${n}</option>`).join('')}</select></label>`;
 if(d.type=='code')return `<label>${lab}<select class="s" id="${id}" ${disabled()}><option value="">${d.blank_meaning?'('+esc(d.blank_meaning)+')':'(blank)'}</option>${core.allowed(a).map(x=>`<option ${x==v?'selected':''}>${esc(x)}</option>`).join('')}</select></label>`;
 if(d.type=='date')return `<label>${lab}<input class="s" type="date" id="${id}" value="${esc(v)}" ${disabled()}></label>`;
 const wide=['description','acceptance_reason','action_plan','closure_evidence','notes','justification','compensating','name'].includes(a);
 return `<label class="${wide?'wide':''}">${lab}<input class="s" id="${id}" value="${esc(v)}" ${disabled()}></label>`}
function actions(e){const s=e.status,k=e.kind,A=(a,l,cls='')=>`<button class="btn ${cls}" data-a="${a}">${l}</button>`;
 if(k=='risk')return{Identified:A('st:Assessed','Mark assessed'),Assessed:A('st:Treatment','Send to treatment'),Treatment:A('st:Mitigated','Mark mitigated')+A('accept','Accept risk (as approver)')+A('st:Assessed','Back to assessment','ghost'),
  Mitigated:A('st:Assessed','Reassess','ghost')+A('st:Closed','Close risk','danger'),Accepted:A('st:Assessed','Reassess','ghost')+A('st:Closed','Close risk','danger'),Closed:A('st:Identified','Reopen','ghost')}[s]||'';
 if(k=='control')return({Draft:A('st:Active','Activate'),Active:A('st:Retired','Retire','danger'),Retired:A('st:Active','Reactivate')}[s]||'')+(s=='Active'?` <select class="s" id="plan_tester" aria-label="Tester">${people().map(p=>`<option value="${p.id}">${esc(p.name)} - ${esc(p.role)}</option>`).join('')}</select>${A('plantest','Plan a test','ghost')}`:'');
 if(k=='test')return{Planned:A('st:In progress','Start fieldwork'),'In progress':A('complete','Complete test')+A('st:Planned','Back to planned','ghost'),Completed:A('st:In progress','Reopen','ghost')}[s]||'';
 if(k=='issue')return{Open:A('st:Remediation','Start remediation')+(isLive()?A('decom','Close as Asset Decommissioned (as compliance lead)','ghost'):''),Remediation:A('st:Pending validation','Submit for validation')+(isLive()?A('decom','Close as Asset Decommissioned (as compliance lead)','ghost'):''),'Pending validation':A('validate','Validate and close (as validator)')+A('st:Remediation','Send back','danger'),Closed:A('st:Open','Reopen','ghost')}[s]||'';
 if(k=='policy')return{Draft:A('st:In review','Submit for review'),'In review':A('approve','Approve (as approver)')+A('st:Draft','Back to draft','ghost'),Approved:A('st:In review','Start revision','ghost')+A('st:Retired','Retire','danger')}[s]||'';
 if(k=='waiver')return{Requested:A('approve','Approve (as approver)')+A('st:Denied','Deny','danger'),Approved:A('st:Closed','Close exception','ghost')}[s]||'';
 return''}
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':S.ents[r.value]?name(r.value):r.value)} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval!='approved'?' · '+esc(r.approval):''} · ${esc(when(r.learned_at))}</span></div>`}).join('')}
function rel(title,ids){const l=ids.map(i=>S.ents[i]).filter(Boolean);return `<div class="card" style="margin-top:14px"><h2>${title} <span class="sub">${l.length}</span></h2>${l.map(x=>`<div class="rel" data-r="${esc(x.id)}"><span><b>${esc(x.ref||'')}</b> ${esc(x.name)}</span><span>${pill(x.effectiveness)} ${pill(x.result)} ${pill(x.severity)} ${pill(x.status)}</span></div>`).join('')||'<p class="sub">None.</p>'}</div>`}
const inn=(id,k)=>S.incoming[id+'|'+k]||[];const outs=(id,k)=>(S.outgoing[id]||[]).filter(l=>l.kind==k).map(l=>l.to);
function related(e){const id=e.id;
 if(e.kind=='risk')return rel('Mitigating controls',inn(id,'mitigates'))+rel('Issues',inn(id,'concerns'));
 if(e.kind=='control')return rel('Risks mitigated',outs(id,'mitigates'))+rel('Requirements satisfied',outs(id,'satisfies'))+rel('Tests',inn(id,'tests'))+rel('Issues from its tests',inn(id,'found_on'));
 if(e.kind=='test')return rel('Control',[e.control].filter(Boolean))+rel('Issues raised',inn(id,'raised_from'));
 if(e.kind=='issue')return rel('Risk',[e.risk].filter(Boolean))+rel('Raised from',[e.test].filter(Boolean));
 if(e.kind=='policy')return rel('Exceptions',inn(id,'against'));
 if(e.kind=='waiver')return rel('Policy',[e.policy].filter(Boolean));
 if(e.kind=='requirement')return rel('Mapped controls',inn(id,'satisfies'));
 if(e.kind=='unit')return rel('Risks',inn(id,'in_unit'));
 return''}
function summary(e){const k=e.kind;const items=[];
 if(k=='risk')items.push(['Inherent',score(e.inherent)+' '+esc(e.inherent_rating)],['Residual',score(e.residual)+' '+esc(e.rating)+(e.above_appetite?' '+pill('Above appetite','p-bad'):'')],['Unit',esc(name(e.unit))],['Approver',esc(name(e.approver))],['Controls',`${e.controls} (${e.controls_effective} effective, ${e.controls_failing} ineffective)`],['Open issues',e.open_issues]);
 if(k=='control')items.push(['Effectiveness',pill(e.effectiveness)],['Tests',`${e.tests} (${e.tests_passed} passed, ${e.tests_open} open)`]);
 if(k=='test')items.push(['Control owner',esc(name(e.control_owner))],['Exception rate',e.exception_rate===''?'-':Math.round(e.exception_rate*10)/10+'%'],['Issues raised',e.issues_raised]);
 if(k=='issue')items.push(['Control',esc(label(e.control))],['Compliance review',e.compliance_review?pill('For review','p-amb')+' '+esc(e.compliance_review):'no'],['Source',esc(e.source_type)],['Raised by',esc(name(e.created_by))],['Validator',esc(name(e.validator))],['Overdue',e.overdue?pill(e.days_late+' days','p-bad'):'no']);
 if(k=='policy')items.push(['Approved by',esc(name(e.approver))],['Exceptions',`${e.waivers} (${e.active_waivers} active)`]);
 if(k=='waiver')items.push(['Type',e.extended_flag?pill('Extended: Board approved','p-bad')+' '+esc(e.board_approval):'Standard'],['Requested by',esc(name(e.requested_by))],['Approver',esc(name(e.approver))],['Days left',esc(e.days_left)],['Status shown',pill(e.shown_status)]);
 if(k=='requirement')items.push(['Framework',esc(e.framework)],['Coverage',pill(e.coverage)],['Mapped',e.mapped],['Effective',e.effective]);
 if(k=='person')items.push(['Role',esc(e.role)],['Department',esc(e.department)],['Email',esc(e.email)]);
 return items.length?`<div class="card"><dl class="kv">${items.map(([a,b])=>`<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl></div>`:''}
function recWs(id){const e=S.ents[id];if(!e)return`<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1>${esc(id)}</h1><p class="sub">Not in the store at this time${visHolds().some(h=>h.entity==id)?': its changes are held at the gate':''}.</p></div><div class="wsbody"><div>${holdsFor(id)}</div></div>`;
 const st=STAGES[e.kind];const si=st?st.findIndex(s=>s.split('|').includes(e.status)):-1;
 const props=Object.entries(e._meta).filter(([a,m])=>m.approval=='proposed');const fl=FIELDS[e.kind]||[];
 const cs=inn(id,'on').map(c=>S.ents[c]).filter(Boolean);
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button>
 <div class="sub" style="margin:0">${esc(e.kind)} ${esc(e.ref||'')} ${e.category?'· '+esc(e.category):''} ${e.owner?'· owner '+esc(name(e.owner)):''}</div>
 <h1>${esc(e.name)} ${pill(e.status)}</h1>
 ${st?`<div class="steps">${st.map((s,i)=>`<div class="${i<si||(i==si&&i==st.length-1)?'done':''} ${i==si?'cur':''}">${esc(s.replace('|',' / '))}</div>`).join('')}</div>`:''}
 <div class="tools" style="margin:10px 0 0">${isLive()?actions(e):'<span class="sub">Read-only: viewing an earlier moment.</span>'}</div>
 <div id="verdict"></div></div>
 <div class="wsbody"><div>
  ${summary(e)}
  ${props.map(([a,m])=>`<div class="verdict" style="background:var(--violetbg);color:var(--violet)"><b>${esc(m.source)}</b> suggests ${esc(core.DIC[a]?.meaning||a)} = <b>${esc(m.value)}</b> (inferred, so it stays proposed until a person accepts it).${isLive()?` <button class="btn sm" data-a="acceptp" data-attr="${a}">Accept</button> <button class="btn sm ghost" data-a="dismissp" data-attr="${a}">Dismiss</button>`:''}</div>`).join('')}
  ${fl.length?`<div class="card" style="margin-top:14px"><h2>Details</h2><div class="form">${fl.map(a=>input(e,a)).join('')}<button class="btn ghost" data-a="save" ${disabled()}>Save changes</button></div></div>`:''}
  ${e.kind=='test'&&e.status=='In progress'&&isLive()?`<div class="card" style="margin-top:14px"><h2>Conclude the test</h2><p class="sub">Enter sample, exceptions and result above, then complete. A result other than Pass raises an issue in the same change.</p><div class="form"><label class="wide">Issue title (if not a pass)<input class="s" id="c_issue" placeholder="What failed"></label><label class="wide">Finding description (for a Fail / Ineffective result)<input class="s" id="c_finding" placeholder="What the tester found"></label><label>Issue severity<select class="s" id="c_sev">${core.allowed('severity').map(x=>`<option ${x=='High'?'selected':''}>${x}</option>`).join('')}</select></label></div></div>`:''}
  ${related(e)}
 </div><div>
  ${holdsFor(id)}
  <div class="card"><h2>Comments</h2>${cs.map(c=>`<div class="comment"><b>${esc(name(c.created_by))}</b> <small>${esc(when(c._meta.body.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<p class="sub">No comments yet.</p>'}
   <div class="tools"><input class="s" id="cbody" placeholder="Add a comment" style="flex:1" ${disabled()}><button class="btn sm" data-a="comment" ${disabled()}>Post</button></div></div>
  <div class="card" style="margin-top:14px"><h2>History</h2><p class="sub" style="margin:0 0 6px">Every value with its source, origin and recorded time. Struck-through values were replaced and archived.</p><div class="hist">${hist(id)}</div></div>
 </div></div>`}
function holdsFor(id){const hs=visHolds().filter(h=>h.entity==id);
 return hs.length?`<div class="card" style="border-color:var(--warn);margin-bottom:14px"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad"><b>${esc(h.code)}</b> ${esc(h.attr)} → '${esc(h.value)}': ${esc(h.reason)}<br><small>${esc(h.source||h.source_row)} · ${esc(when(h.held_at))}</small></div>`).join('')}</div>`:''}
function openWs(id){OPEN=id;drawWs()}
function drawWs(){if(!OPEN){$('ws').className='ws';return}$('wsin').innerHTML=recWs(OPEN);$('ws').className='ws open'}
function link(from,kind,to,why){const eid=`edge:${from}:${kind}:${to}`;return[{entity:eid,attr:'from',value:from},{entity:eid,attr:'kind',value:kind},{entity:eid,attr:'to',value:to},{entity:eid,attr:'rule',value:why}]}
function nextRef(k,prefix,w){return prefix+String(Math.max(0,...kind(k).map(x=>+(x.ref||x.id.split(':')[1]).replace(/\D/g,'')||0))+1).padStart(w,'0')}
function wsAction(a,btn){const id=OPEN,e=S.ents[id];const v=x=>($(x)?.value??'').trim();let r;DRAFTKEEP=false;
 if(a!='close'){const d={};for(const f of FIELDS[e?.kind]||[])if($('f_'+f))d[f]=v('f_'+f);DRAFT[id]=d}
 if(a=='close'){OPEN=null;drawWs();return}
 if(a.startsWith('st:'))r=act([{entity:id,attr:'status',value:a.slice(3)}],`${e.ref||e.name}: ${e.status} → ${a.slice(3)}`);
 if(a=='save'){const ch=(FIELDS[e.kind]||[]).filter(f=>$('f_'+f)&&v('f_'+f)!==String(e[f]??'')).map(f=>({entity:id,attr:f,value:v('f_'+f)}));
  if(!ch.length){toast('Nothing changed');return}r=act(ch,`${e.ref||e.name}: ${ch.map(c=>c.attr).join(', ')} saved`)}
 if(a=='accept')r=act([{entity:id,attr:'approver',value:ME},{entity:id,attr:'status',value:'Accepted'}],`${e.ref} accepted`);
 if(a=='approve')r=act([{entity:id,attr:'approver',value:ME},{entity:id,attr:'status',value:'Approved'}],`${e.ref} approved`);
 if(a=='decom')r=act([{entity:id,attr:'closure_reason',value:'Asset Decommissioned'},{entity:id,attr:'approver',value:ME},{entity:id,attr:'status',value:'Closed'}],`${e.ref} closed as Asset Decommissioned`);
if(a=='validate')r=act([{entity:id,attr:'validator',value:ME},{entity:id,attr:'status',value:'Closed'}],`${e.ref} validated and closed`);
 if(a=='acceptp')r=act([{entity:id,attr:btn.dataset.attr,value:e[btn.dataset.attr]}],'Suggestion accepted');
 if(a=='dismissp')r=act([{entity:id,attr:btn.dataset.attr,value:''}],'Suggestion dismissed');
 if(a=='plantest'){const n=Math.max(0,...Object.keys(S.ents).filter(k=>k.startsWith('test:')).map(k=>+k.replace(/\D/g,'')))+1;const tid='test:T-'+String(n).padStart(2,'0');
  r=act([{entity:tid,attr:'kind',value:'test'},{entity:tid,attr:'name',value:'Test of '+e.ref},{entity:tid,attr:'tester',value:v('plan_tester')},{entity:tid,attr:'due',value:'2026-12-31'},{entity:tid,attr:'status',value:'Planned'},...link(tid,'tests',id,'planned on the page')],'Test '+tid.slice(5)+' planned')}
 if(a=='complete'){const ch=(FIELDS.test).filter(f=>$('f_'+f)&&v('f_'+f)!==String(e[f]??'')).map(f=>({entity:id,attr:f,value:v('f_'+f)}));
  const res=v('f_result');const rows=[...ch,{entity:id,attr:'status',value:'Completed'}];
  const eff={'Pass':'Effective','Pass with exceptions':'Partially effective','Fail':'Ineffective'}[res];
  if(eff&&e.control)rows.push({entity:e.control,attr:'effectiveness',value:eff});
  if(res=='Pass'&&e.result=='Fail')for(const iss of inn(id,'raised_from').map(i=>S.ents[i]).filter(x=>x&&x.status!='Closed'))rows.push({entity:iss.id,attr:'compliance_review',value:'Test '+e.name+' changed from Ineffective to Effective: close or keep this issue'});
  if(res&&res!='Pass'){const iref=nextRef('issue','ISS-',2),iid='issue:'+iref;const risk=outs(e.control,'mitigates')[0];const finding=v('c_finding'),due30=new Date(Date.parse(DATA.today+'T00:00:00Z')+30*864e5).toISOString().slice(0,10);
   rows.push({entity:iid,attr:'kind',value:'issue'},{entity:iid,attr:'ref',value:iref},{entity:iid,attr:'name',value:v('c_issue')||('Exceptions found in '+e.name)},{entity:iid,attr:'severity',value:v('c_sev')||'High'},
    {entity:iid,attr:'owner',value:e.control_owner},{entity:iid,attr:'due',value:due30},{entity:iid,attr:'status',value:'Open'},{entity:iid,attr:'source_type',value:'Control test'},{entity:iid,attr:'created_by',value:ME},...link(iid,'raised_from',id,'raised by test'),...(e.control?link(iid,'found_on',e.control,'found by test'):[]),...(finding?[{entity:iid,attr:'description',value:finding}]:[]));
   if(risk)rows.push(...link(iid,'concerns',risk,'raised by test'))}
  r=act(rows,`${e.name} completed`)}
 if(a=='comment'){const b=v('cbody');if(!b){toast('Write a comment first',true);return}const cid='comment:p'+Date.now().toString(36)+Math.random().toString(36).slice(2,5);
  r=act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'body',value:b},{entity:cid,attr:'created_by',value:ME},...link(cid,'on',id,'comment')],'Comment posted')}
 if(!DRAFTKEEP)delete DRAFT[id];
 drawWs();
 if(r&&$('verdict')){const h=firstHold(r);$('verdict').innerHTML=r.refused.length?`<div class="verdict bad">Refused: ${esc(r.refused[0])}</div>`:h?`<div class="verdict bad"><b>Held (${esc(h.code)})</b>: ${esc(h.why)}. Nothing was stored; the change waits in Gate holds with its reason.</div>`:`<div class="verdict ok">Saved through the gate at ${esc(when(r.at))}.</div>`}}
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs();return}const b=e.target.closest('[data-a]');if(b&&!b.disabled){wsAction(b.dataset.a,b);return}
 const rl=e.target.closest('[data-r]');if(rl)openWs(rl.dataset.r)});

/* ---------- render & wiring ---------- */
const VIEWS={dashboard,risks,controls,issues,policies,compliance,holds:holdsView,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function bind(){for(const [k,set] of [['q',x=>Q=x],['aq',x=>AQ=x]]){const q=$(k);if(q)q.oninput=()=>{set(q.value);const p=q.selectionStart;render();const n=$(k);n.focus();n.setSelectionRange(p,p)}}
 if($('newrisk'))$('newrisk').onclick=()=>{NEWRISK=true;render();$('n_name').focus()};
 if($('n_save'))$('n_save').onclick=newRisk;if($('n_cancel'))$('n_cancel').onclick=()=>{NEWRISK=false;NF={};render()};
 if($('export'))$('export').onclick=()=>{const b=new Blob([core.exportCsv()],{type:'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='bastion-page-changes.csv';a.click()};
 if($('reset'))$('reset').onclick=()=>{if(confirm('Discard every change made on this page and reload the sample programme?')){core.reset();location.reload()}}}
$('main').addEventListener('click',e=>{const t=e.target;
 const cm=t.closest('[data-cm]');if(cm){const id=cm.dataset.cm,e0=S.ents[id],dec=$('cm_dec').value,cmt=$('cm_comment').value||'no comment';
  act([{entity:id,attr:'committee_decision',value:dec},{entity:id,attr:'committee_comment',value:cmt},...(dec=='Reopen'?[{entity:id,attr:'status',value:'Open'}]:[])],`${e0.ref} ${dec=='Reopen'?'reopened by the committee':'accepted by the committee'}`);return}
 if(t.closest('#rpt_run')){const d=$('rpt_date').value||DATA.today;const ts=core.times().filter(x=>x<=d+'T23:59');if(!ts.length){toast('Nothing was recorded on or before '+d,true);return}RPT=d;T=ts[ts.length-1];refresh();return}
 if(t.closest('#rpt_csv')){asOfCsv();return}
 const th=t.closest('th[data-sort]');if(th){const c=th.dataset.sort;SORT={c,d:SORT.c==c?-SORT.d:1};render();return}
 const rv=t.closest('[data-rv]');if(rv){RV=rv.dataset.rv;render();return}
 const iff=t.closest('[data-if]');if(iff){IF=iff.dataset.if;render();return}
 const hf=t.closest('[data-hf]');if(hf){HOLDF=hf.dataset.hf;render();return}
 const hm=t.closest('[data-hm]');if(hm){HEATMODE=hm.dataset.hm;render();return}
 const hc=t.closest('[data-heat]');if(hc){HEAT=HEAT==hc.dataset.heat?null:hc.dataset.heat;render();return}
 const go=t.closest('[data-go]');if(go){e.preventDefault();VIEW=go.dataset.go;render();return}
 const r=t.closest('[data-r]');if(r&&S.ents[r.dataset.r]||r&&visHolds().some(h=>h.entity==r.dataset.r)){openWs(r.dataset.r)}});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});
window.rowappState=()=>S;window.bastion={core,act,last:()=>LAST,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
refresh();
