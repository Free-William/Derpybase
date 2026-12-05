/* Bastion GRC: the screens. Every business value, rule and past state lives in the DERPYBase row store
   (rowcore.js over the pack built by the kernel). Every user action is one core.commit(): the dictionary, rules.csv
   and computed.csv decide whether it is admitted or held. This file only lays out rows and proposes changes. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'bastion-grc-v1'});
core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('bastion-me')||'person:theo'}catch(e){return'person:theo'}})();
let T=null,S=null,VIEW=location.hash.slice(1)||'dashboard',RV='all',Q='',SORT={c:'ref',d:1},OPEN=null,HEAT='residual',FW='';
const live=()=>T==null;
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const label=id=>{const e=S.ents[id];return e?(e.ref?e.ref+' ':'')+(e.name||''):(id||'')};
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const DIC=core.DIC;
const CLABEL={};for(const c of DATA.computed)CLABEL[c.kind+'.'+c.name]=c.label;
const PERSON=new Set(['owner','tester','acceptor','validator','approver','author','requester','author_of']);
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',5000)}

/* the one door */
function act(rows,what){
 if(!live()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Bastion page ('+name(ME)+')',me:ME,label:what});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(what+' - saved at '+when(r.at));
 refresh();return r}

const PILL={Monitored:'p-ok',Passed:'p-ok',Closed:'p-ok',Approved:'p-ok',Granted:'p-ok',Effective:'p-ok',Compliant:'p-ok',Active:'p-ok',
 Assessed:'p-blue','In review':'p-blue','In progress':'p-blue','Pending validation':'p-blue',Partial:'p-amb','Retest due':'p-amb',
 Identified:'p-amb','In remediation':'p-amb',Requested:'p-amb',Draft:'p-amb','Risk accepted':'p-amb',
 Failed:'p-bad',Ineffective:'p-bad',Gap:'p-bad',Deficient:'p-bad',Denied:'p-bad',Open:'p-bad',Critical:'p-bad',High:'p-bad',Medium:'p-amb',Low:'p-ok'};
const pill=(s,c)=>s===''||s==null?'':`<span class="pill ${c??PILL[s]??''}">${esc(s)}</span>`;
const scoreCls=s=>s===''?'':s>=+APP.high_score?'p-bad':s>=+APP.medium_score?'p-amb':'p-ok';
const score=s=>s===''||s==null?'<span class="muted">-</span>':pill(String(s),scoreCls(s));

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;document.documentElement.style.setProperty('--acc',APP.accent||'#3b4fa0');
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
function header(){const ts=core.times(),sl=$('asof');sl.min=0;sl.max=ts.length-1;sl.value=T==null?ts.length-1:ts.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');
 $('banner').innerHTML=T==null?'':`Viewing the programme as it was recorded at <b>${esc(when(T))}</b>. Changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${p.id}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const ts=core.times(),i=+e.target.value;T=i>=ts.length-1?null:ts[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('bastion-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};

/* ---------- nav ---------- */
const NAV=[['dashboard','Dashboard'],['risks','Risk register'],['controls','Control library'],['tests','Control testing'],['issues','Issues & findings'],
 ['policies','Policies'],['exceptions','Policy exceptions'],['compliance','Compliance'],['holds','Gate holds'],['audit','Audit trail'],['rules','Rules & dictionary']];
const holdsNow=()=>DATA.holds.filter(h=>!T||h.held_at<=T);
function nav(){const cnt={risks:kind('risk').filter(r=>r.attention).length,issues:kind('issue').filter(i=>!i.closed).length,
  tests:kind('test').filter(t=>t.status=='Planned'||t.status=='In progress').length,exceptions:kind('exception').filter(x=>x.status=='Requested').length,holds:holdsNow().length};
 $('nav').innerHTML='<h4>Risk</h4>'+NAV.map(([id,l],i)=>(i==5?'<h4>Compliance</h4>':i==8?'<h4>Control of the store</h4>':'')+
  `<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${['holds','risks','issues'].includes(id)&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;location.hash=VIEW;Q='';closeWs();render()};

/* ---------- generic table ---------- */
function table(id,rows,cols,click=true){
 const s=[...rows].sort((a,b)=>{const x=a[SORT.c]??'',y=b[SORT.c]??'';return(typeof x=='number'&&typeof y=='number'?x-y:String(x).localeCompare(String(y),undefined,{numeric:true}))*SORT.d});
 return `<table id="${id}"><thead><tr>${cols.map(c=>`<th data-sort="${c[0]}">${c[1]}</th>`).join('')}</tr></thead><tbody>${
  s.map(r=>`<tr ${click?`data-r="${esc(r.id)}"`:''}>${cols.map(c=>`<td>${c[2]?c[2](r):esc(r[c[0]])}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="empty">Nothing here</td></tr>`}</tbody></table>`}
const search=rows=>Q?rows.filter(r=>JSON.stringify([r.ref,r.name,r.status,r.business_unit,r.category,r.framework,name(r.owner)]).toLowerCase().includes(Q.toLowerCase())):rows;
const searchBox=()=>`<input id="q" placeholder="Search" value="${esc(Q)}" style="width:220px">`;
const who=id=>id?esc(name(id)):'<span class="muted">unassigned</span>';

/* ---------- views ---------- */
const V={};
V.dashboard=()=>{const risks=kind('risk').filter(r=>r.status!='Closed'),ctr=kind('control').filter(c=>c.status!='Retired'),iss=kind('issue'),req=kind('requirement');
 const open=iss.filter(i=>!i.closed),over=risks.filter(r=>r.over_appetite),eff=ctr.filter(c=>c.effectiveness=='Effective').length,comp=req.filter(r=>r.compliance=='Compliant').length;
 const k=(v,l,bad)=>`<div class="card kpi ${bad?'bad':''}"><b>${v}</b><span>${l}</span></div>`;
 const cell={};for(const r of risks){const L=HEAT=='residual'?r.res_likelihood:r.likelihood,I=HEAT=='residual'?r.res_impact:r.impact;if(L&&I)(cell[L+'|'+I]??=[]).push(r)}
 let heat='';for(let L=5;L>=1;L--){heat+=`<div class="ax">${L}</div>`;for(let I=1;I<=5;I++){const n=(cell[L+'|'+I]||[]),sc=L*I;
   heat+=`<div class="${scoreCls(sc)}" title="${esc(n.map(r=>r.ref).join(', '))}" data-heat="${L}-${I}">${n.length||''}</div>`}}
 heat+='<div class="ax"></div>'+[1,2,3,4,5].map(i=>`<div class="ax">${i}</div>`).join('');
 const fws=[...new Set(req.map(r=>r.framework))].sort();
 const sev=['Critical','High','Medium','Low'].map(s=>[s,open.filter(i=>i.severity==s).length]);
 return `<h1>Risk and compliance dashboard</h1><p class="sub">${esc(APP.subtitle)}. Risk appetite: residual score ${esc(APP.appetite)} (likelihood x impact).</p>
 <div class="g4">${k(over.length,'risks over appetite',over.length)}${k(open.length,'open issues')}${k(open.filter(i=>i.overdue).length,'overdue issues',open.some(i=>i.overdue))}
 ${k(ctr.length?Math.round(eff*100/ctr.length)+'%':'-','controls tested effective')}${k(req.length?Math.round(comp*100/req.length)+'%':'-','requirements compliant')}</div>
 <div class="g2" style="margin-top:14px"><div class="card"><div class="tools"><b>Heat map</b><span class="sp"></span><span class="tabs"><button data-heatm="inherent" class="${HEAT=='inherent'?'on':''}">Inherent</button><button data-heatm="residual" class="${HEAT=='residual'?'on':''}">Residual</button></span></div>
  <div class="heat" id="heat">${heat}</div><p class="muted">Rows: likelihood. Columns: impact. Open risks only.</p></div>
 <div class="card"><b>Compliance by framework</b>${fws.map(f=>{const rs=req.filter(r=>r.framework==f),n=rs.length,c=x=>rs.filter(r=>r.compliance==x).length;
  return `<div style="margin:10px 0"><div class="tools" style="margin:0"><span>${esc(f)}</span><span class="sp"></span><span class="muted">${c('Compliant')}/${n} compliant</span></div>
  <div class="bar">${[['Compliant','var(--ok)'],['Partial','var(--amb)'],['Deficient','var(--bad)'],['Gap','#888']].map(([x,col])=>`<i style="width:${c(x)*100/n}%;background:${col}" title="${x}: ${c(x)}"></i>`).join('')}</div></div>`}).join('')}
  <h2>Open issues by severity</h2>${sev.map(([s,n])=>`<div class="tools" style="margin:4px 0">${pill(s)}<span class="sp"></span><b>${n}</b></div>`).join('')}</div></div>
 <h2>Needs attention</h2>${table('attn',risks.filter(r=>r.attention),[['ref','Risk'],['name','Title'],['residual','Residual',r=>score(r.residual)],['attention','Why',r=>pill(r.attention,'p-bad')],['owner','Owner',r=>who(r.owner)]])}
 <h2>Overdue issues</h2>${table('overdue',open.filter(i=>i.overdue),[['ref','Issue'],['name','Title'],['severity','Severity',r=>pill(r.severity)],['due','Due'],['days_late','Days late'],['owner','Owner',r=>who(r.owner)]])}`};

V.risks=()=>{const view=DATA.views.find(v=>v.id==RV)||DATA.views[0];
 let rows=kind('risk');if(view.filter)rows=rows.filter(r=>ev(X(view.filter),r,S));rows=search(rows);
 return `<h1>Risk register</h1><p class="sub">Inherent and residual scores, treatment and linked controls. Saved views come from views.csv.</p>
 <div class="tools"><span class="tabs">${DATA.views.map(v=>`<button data-rv="${v.id}" class="${v.id==view.id?'on':''}">${esc(v.label)}</button>`).join('')}</span><span class="sp"></span>${searchBox()}<button class="btn" id="newrisk">New risk</button></div>
 ${table('rtable',rows,[['ref','Ref'],['name','Risk'],['category','Category'],['business_unit','Unit'],['inherent','Inherent',r=>score(r.inherent)],['residual','Residual',r=>score(r.residual)],
  ['controls','Controls',r=>`${r.controls_effective}/${r.controls} effective`],['treatment','Treatment'],['status','Status',r=>pill(r.status)],['attention','Flag',r=>pill(r.attention,'p-bad')],['owner','Owner',r=>who(r.owner)]])}`};

V.controls=()=>`<h1>Control library</h1><p class="sub">Effectiveness is derived from test results and open issues (computed.csv).</p><div class="tools"><span class="sp"></span>${searchBox()}</div>
 ${table('ctable',search(kind('control')),[['ref','Ref'],['name','Control'],['control_type','Type'],['automation','Automation'],['frequency','Frequency'],['key_control','Key'],
  ['effectiveness','Effectiveness',r=>pill(r.effectiveness)],['issues_open','Open issues'],['owner','Owner',r=>who(r.owner)]])}`;

V.tests=()=>`<h1>Control testing</h1><p class="sub">Testers must be independent of the control owner; a pass needs evidence, a minimum sample of ${esc(APP.min_sample)} and zero exceptions.</p><div class="tools"><span class="sp"></span>${searchBox()}</div>
 ${table('ttable',search(kind('test')),[['ref','Ref'],['control','Control',r=>esc(label(r.control))],['period','Period'],['tester','Tester',r=>who(r.tester)],['sample_size','Sample'],['exceptions_found','Exceptions'],['status','Status',r=>pill(r.status)]])}`;

V.issues=()=>`<h1>Issues and findings</h1><p class="sub">Remediation is validated by someone other than the owner; only the Chief Risk Officer may accept a non-critical issue.</p><div class="tools"><span class="sp"></span>${searchBox()}<button class="btn" id="newissue">New issue</button></div>
 ${table('itable',search(kind('issue')),[['ref','Ref'],['name','Issue'],['severity','Severity',r=>pill(r.severity)],['control','Control',r=>esc(label(r.control))],['due','Due'],['overdue','',r=>pill(r.overdue,'p-bad')],['status','Status',r=>pill(r.status)],['owner','Owner',r=>who(r.owner)]])}`;

V.policies=()=>`<h1>Policies</h1><p class="sub">Draft, review and approval with segregation of duties; reviews due within a year of the effective date.</p><div class="tools"><span class="sp"></span>${searchBox()}<button class="btn" id="newpolicy">New policy</button></div>
 ${table('ptable',search(kind('policy')),[['ref','Ref'],['name','Policy'],['version','Version'],['status','Status',r=>pill(r.status)],['next_review','Next review'],['review_overdue','',r=>pill(r.review_overdue?'review overdue':'','p-bad')],['controls','Controls'],['exceptions_active','Exceptions'],['owner','Owner',r=>who(r.owner)]])}`;

V.exceptions=()=>`<h1>Policy exceptions</h1><p class="sub">Granted by the Compliance Officer or CRO (never the requester), for at most ${esc(APP.exception_max_days)} days.</p>
 ${table('xtable',search(kind('exception')),[['ref','Ref'],['name','Exception'],['policy','Policy',r=>esc(name(r.policy))],['requester','Requester',r=>who(r.requester)],['expires','Expires'],['status','Status',r=>pill(r.status)],['lapsed','',r=>pill(r.lapsed,'p-bad')]])}`;

V.compliance=()=>{const req=kind('requirement'),fws=[...new Set(req.map(r=>r.framework))].sort();
 return `<h1>Compliance</h1><p class="sub">Requirements mapped to controls. Status follows the effectiveness of the mapped controls.</p>
 <div class="tools"><span class="tabs"><button data-fw="" class="${FW==''?'on':''}">All</button>${fws.map(f=>`<button data-fw="${esc(f)}" class="${FW==f?'on':''}">${esc(f)}</button>`).join('')}</span></div>
 ${table('qtable',req.filter(r=>!FW||r.framework==FW),[['framework','Framework'],['clause','Clause'],['name','Requirement'],['controls','Controls'],['controls_effective','Effective'],['compliance','Status',r=>pill(r.compliance)]])}`};

V.holds=()=>{const hs=holdsNow();return `<h1>Gate holds</h1><p class="sub">Changes the DERPYBase gate did not admit: unknown codes, blanks without meaning and broken workflow rules. They never reached the store.</p>
 <table id="htable"><thead><tr><th>Batch</th><th>Record</th><th>Field</th><th>Value</th><th>Code</th><th>Reason</th><th>Held at</th></tr></thead><tbody>${hs.slice().reverse().map(h=>`<tr data-r="${esc(h.entity)}"><td>${esc(h.batch)}</td><td>${esc(label(h.entity)||h.entity)}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(h.reason)}</td><td>${esc(when(h.held_at))}</td></tr>`).join('')||'<tr><td colspan=7 class="empty">No holds</td></tr>'}</tbody></table>`};

V.audit=()=>{let rs=DATA.store.filter(r=>!T||r.learned_at<=T).filter(r=>!r.entity.startsWith('edge:'));
 if(Q)rs=rs.filter(r=>(r.entity+' '+r.attr+' '+r.value+' '+r.source).toLowerCase().includes(Q.toLowerCase()));
 return `<h1>Audit trail</h1><p class="sub">Every admitted value with its source and recorded time. Superseded values stay in the store.</p><div class="tools">${searchBox()}<span class="muted">${rs.length} rows</span></div>
 <table id="atable" class="hist"><thead><tr><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Superseded</th></tr></thead><tbody>${rs.slice(-400).reverse().map(r=>`<tr data-r="${esc(r.entity)}"><td>${esc(when(r.learned_at))}</td><td>${esc(label(r.entity)||r.entity)}</td><td>${esc(r.attr)}</td><td class="${r.superseded_at&&(!T||r.superseded_at<=T)?'old':''}">${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table>`};

V.rules=()=>`<h1>Rules and dictionary</h1><p class="sub">The business rules are rows in the DERPYBase pack. Change them there, not in code.</p>
 <h2>Workflow rules (rules.csv)</h2>${table('rules',DATA.rules.map((r,i)=>({...r,id:'rule'+i})),[['attr','Field'],['from','From'],['to','To'],['mode','Kind',r=>r.mode||'path'],['requires','Requires',r=>`<code>${esc(r.requires)}</code>`],['message','Message']],false)}
 <h2>Computed fields (computed.csv)</h2>${table('comp',DATA.computed.map((r,i)=>({...r,id:'c'+i})),[['kind','Kind'],['label','Field'],['expr','Expression',r=>`<code>${esc(r.expr)}</code>`]],false)}
 <h2>Dictionary</h2>${table('dict',DATA.dictionary.map(d=>({...d,id:d.attr})),[['attr','Field'],['meaning','Meaning'],['type','Type'],['allowed','Allowed'],['blank_meaning','Blank means']],false)}
 <h2>Tunables (app.csv)</h2>${table('tun',Object.entries(APP).map(([k,v])=>({id:k,k,v})),[['k','Key'],['v','Value']],false)}`;

/* ---------- record drawer ---------- */
const EDIT={risk:['name','description','category','business_unit','owner','likelihood','impact','res_likelihood','res_impact','treatment','acceptor','accept_until'],
 control:['name','description','owner','control_type','automation','frequency','key_control'],
 test:['tester','sample_size','exceptions_found','evidence','conclusion'],
 issue:['name','description','severity','owner','due','plan','remediation_note'],
 policy:['name','description','owner','version','effective','next_review'],
 exception:['name','justification','expires'],requirement:['name','description'],person:['name','role','email']};
const SHOW={risk:['inherent','residual','inherent_rating','residual_rating','controls','controls_effective','over_appetite','attention'],
 control:['effectiveness','tests','tests_passed','tests_failed','issues_open'],test:['control','control_owner','exception_rate','issues'],
 issue:['control','test','overdue','days_late','acceptor','validator'],policy:['author','approver','controls','exceptions_active','review_overdue'],
 exception:['policy','requester','approver','lapsed'],requirement:['framework','clause','controls','controls_effective','compliance']};
/* which person field a button stamps with the acting person (who did it is a fact the app records) */
const STAMP={'issue|Closed':'validator','issue|Risk accepted':'acceptor','policy|Approved':'approver','exception|Granted':'approver','exception|Denied':'approver'};
const VERB={Assessed:'Mark assessed',Monitored:'Approve treatment',Closed:'Close','In progress':'Start',Passed:'Pass',Failed:'Fail','In remediation':'Start remediation',
 'Pending validation':'Submit for validation','Risk accepted':'Accept risk','In review':'Submit for review',Approved:'Approve',Draft:'Return to draft',Retired:'Retire',
 Granted:'Grant',Denied:'Deny',Expired:'Mark expired',Identified:'Reopen'};
function input(a,v){const d=DIC[a]||{},id='f-'+a;
 if(PERSON.has(a))return `<select id="${id}"><option value="">(none)</option>${people().map(p=>`<option value="${p.id}" ${p.id==v?'selected':''}>${esc(p.name)}</option>`).join('')}</select>`;
 if(d.type=='code')return `<select id="${id}"><option value=""></option>${core.allowed(a).map(x=>`<option ${x==v?'selected':''}>${esc(x)}</option>`).join('')}</select>`;
 if(d.type=='date')return `<input type="date" id="${id}" value="${esc(v)}">`;
 if(d.type=='integer')return `<input type="number" id="${id}" value="${esc(v)}" style="width:100px">`;
 if(['description','plan','remediation_note','conclusion','justification'].includes(a))return `<textarea id="${id}">${esc(v)}</textarea>`;
 return `<input id="${id}" value="${esc(v)}" style="width:100%">`}
const show=(e,a)=>{const v=e[a];if(v===''||v==null)return'<span class="muted">-</span>';if(PERSON.has(a)||String(v).includes(':'))return esc(label(v)||v);
 if(['inherent','residual'].includes(a))return score(v);return PILL[v]?pill(v):esc(v)};
function edits(e){const rows=[];for(const a of EDIT[e.kind]||[]){const el=$('f-'+a);if(!el)continue;const v=el.value.trim();if(v!==String(e[a]??''))rows.push({entity:e.id,attr:a,value:v})}return rows}
function links(e){const out=[],inn=[];for(const[id,ed]of Object.entries(S.edges)){if(ed.from==e.id)out.push(ed);if(ed.to==e.id)inn.push(ed)}return{out,inn}}
const linkRow=(id,rel)=>`<tr data-open="${esc(id)}"><td>${esc(rel)}</td><td>${esc(label(id))}</td><td>${show(S.ents[id]||{},S.ents[id]?.kind=='control'?'effectiveness':S.ents[id]?.kind=='requirement'?'compliance':'status')}</td></tr>`;
const REL={mitigates:['mitigates','mitigated by'],tests:['tests','tested by'],affects:['affects','affected by issue'],raised_by:['raised by','raised issue'],satisfies:['satisfies','satisfied by'],implements:['implements','implemented by'],against:['exception to','exception'],on:['comment on','comment']};
function openWs(id){OPEN=id;drawWs()}
function closeWs(){OPEN=null;$('ws').className='ws'}
let KEEP=false;   // after a hold, keep what the user typed so they can fix it
function drawWs(){const e=S.ents[OPEN];if(!e){closeWs();return}
 const draft={};if(KEEP&&$('wsin').dataset.ent==OPEN)for(const el of $('wsin').querySelectorAll('[id^="f-"]'))draft[el.id]=el.value;KEEP=false;
 const paths=DATA.rules.filter(r=>r.attr=='status'&&r.from==e.status&&r.mode!='guard'&&(!r.requires||ev(X(r.requires),e,S)));
 const tos=[...new Set(paths.map(r=>r.to))];
 const {out,inn}=links(e);
 const hist=DATA.store.filter(r=>r.entity==e.id&&(!T||r.learned_at<=T)).sort((a,b)=>b.id-a.id);
 const comments=inn.filter(l=>l.kind=='on').map(l=>S.ents[l.from]).filter(Boolean);
 $('wsin').innerHTML=`<div class="tools"><span class="pill">${esc(e.kind)}</span><b style="font-size:17px">${esc(label(e.id))}</b><span class="sp"></span>${pill(e.status)}<button class="btn ghost sm" id="wsclose">Close</button></div>
 <div class="fields">${(SHOW[e.kind]||[]).map(a=>`<label>${esc(CLABEL[e.kind+'.'+a]||a)}</label><div data-show="${a}">${show(e,a)}</div>`).join('')}</div>
 <h2>Details</h2><div class="fields">${(EDIT[e.kind]||[]).map(a=>`<label for="f-${a}" title="${esc(DIC[a]?.meaning)}">${esc(a.replace(/_/g,' '))}</label><div>${input(a,e[a]??'')}</div>`).join('')}</div>
 <div class="actions" id="actions"><button class="btn ghost" data-act="save">Save changes</button>${tos.map(t=>`<button class="btn" data-to="${esc(t)}">${esc(VERB[t]||t)}</button>`).join('')}
 ${e.kind=='test'&&e.status=='In progress'?`<span class="muted">Fail raises an issue of severity</span><select id="failsev">${core.allowed('severity').map(s=>`<option ${s=='High'?'selected':''}>${s}</option>`).join('')}</select>`:''}
 ${e.kind=='control'?'<button class="btn ghost" data-act="plantest">Plan a test</button>':''}${e.kind=='policy'?'<button class="btn ghost" data-act="exception">Request exception</button>':''}</div>
 <p class="muted" id="wsmsg">Buttons propose a change; the DERPYBase gate admits it or holds it with a reason.</p>
 <h2>Linked records</h2><table class="hist">${out.filter(l=>l.kind!='on').map(l=>linkRow(l.to,REL[l.kind]?.[0]||l.kind)).join('')}${inn.filter(l=>l.kind!='on').map(l=>linkRow(l.from,REL[l.kind]?.[1]||l.kind)).join('')||''}</table>
 <h2>Comments</h2>${comments.map(c=>`<div class="card" style="margin-bottom:6px"><b>${esc(name(c.author_of))}</b> <span class="muted">${esc(when(c._meta?.body?.learned_at))}</span><div>${esc(c.body)}</div></div>`).join('')||'<p class="muted">No comments</p>'}
 <div class="tools"><input id="cbody" placeholder="Add a comment" style="flex:1"><button class="btn ghost sm" data-act="comment">Post</button></div>
 <h2>History</h2><table class="hist" id="hist"><thead><tr><th>Recorded</th><th>Field</th><th>Value</th><th>Source</th></tr></thead><tbody>${hist.map(r=>`<tr><td>${esc(when(r.learned_at))}</td><td>${esc(r.attr)}</td><td class="${r.superseded_at&&(!T||r.superseded_at<=T)?'old':''}">${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td></tr>`).join('')}</tbody></table>
 <h2>Held changes</h2>${DATA.holds.filter(h=>h.entity==e.id&&(!T||h.held_at<=T)).map(h=>`<div class="muted">${esc(when(h.held_at))}: ${esc(h.attr)} = '${esc(h.value)}' held (${esc(h.code)}): ${esc(h.reason)}</div>`).join('')||'<p class="muted">None</p>'}`;
 $('wsin').dataset.ent=OPEN;for(const[k,v]of Object.entries(draft))if($(k))$(k).value=v;
 $('ws').className='ws open'}
function nextRef(k,prefix){let n=0;for(const e of kind(k)){const m=/(\d+)$/.exec(e.ref||'');if(m)n=Math.max(n,+m[1])}for(const h of DATA.holds){const m=new RegExp('^'+k+':'+prefix+'-(\\d+)$').exec(h.entity);if(m)n=Math.max(n,+m[1])}return prefix+'-'+String(n+1).padStart(2,'0')}
const edgeRows=(from,k,to)=>{const id=`edge:${from}:${k}:${to}`;return[['from',from],['kind',k],['to',to],['rule','set on Bastion page']].map(([a,v])=>({entity:id,attr:a,value:v}))};
$('wsin').onclick=e=>{const ent=S.ents[OPEN];const b=e.target.closest('button,tr[data-open]');if(!b||!ent)return;
 if(b.id=='wsclose')return closeWs();
 if(b.dataset.open)return openWs(b.dataset.open);
 const rows=edits(ent);
 if(b.dataset.act=='save'){if(!rows.length)return toast('Nothing changed');KEEP=true;act(rows,'Update '+label(ent.id));KEEP=false;return}
 if(b.dataset.act=='comment'){const t=$('cbody').value.trim();if(!t)return;const id='comment:'+Date.now();return act([{entity:id,attr:'kind',value:'comment'},{entity:id,attr:'body',value:t},{entity:id,attr:'author_of',value:ME},...edgeRows(id,'on',ent.id)],'Comment')}
 if(b.dataset.act=='plantest'){const ref=nextRef('test','T'),id='test:'+ref;
  const r=act([{entity:id,attr:'kind',value:'test'},{entity:id,attr:'ref',value:ref},{entity:id,attr:'name',value:'2026-Q4 test of '+ent.ref},{entity:id,attr:'period',value:'2026-Q4'},{entity:id,attr:'status',value:'Planned'},...edgeRows(id,'tests',ent.id)],'Plan test '+ref);
  if(r&&!r.held.length)openWs(id);return}
 if(b.dataset.act=='exception'){const ref=nextRef('exception','E'),id='exception:'+ref;
  const r=act([{entity:id,attr:'kind',value:'exception'},{entity:id,attr:'ref',value:ref},{entity:id,attr:'name',value:'Exception to '+ent.name},{entity:id,attr:'requester',value:ME},{entity:id,attr:'status',value:'Requested'},...edgeRows(id,'against',ent.id)],'Request exception '+ref);
  if(r&&!r.held.length)openWs(id);return}
 const to=b.dataset.to;if(!to)return;
 rows.push({entity:ent.id,attr:'status',value:to});
 const st=STAMP[ent.kind+'|'+to];if(st)rows.push({entity:ent.id,attr:st,value:ME});
 if(ent.kind=='test'&&to=='Failed'){const ref=nextRef('issue','I'),id='issue:'+ref;   // a failed test raises its issue in the same change
  rows.push({entity:id,attr:'kind',value:'issue'},{entity:id,attr:'ref',value:ref},{entity:id,attr:'name',value:'Exceptions found in '+ent.ref+' of '+(S.ents[ent.control]?.ref||'')},
   {entity:id,attr:'severity',value:$('failsev').value},{entity:id,attr:'owner',value:ent.control_owner||''},{entity:id,attr:'status',value:'Open'},...edgeRows(id,'raised_by',ent.id),...(ent.control?edgeRows(id,'affects',ent.control):[]))}
 KEEP=true;const r=act(rows,(VERB[to]||to)+' '+label(ent.id));KEEP=false;if(r&&$('wsmsg'))$('wsmsg').textContent=r.held.length?'Held: '+(r.held.find(h=>!h.why.startsWith('waits'))||r.held[0]).why:'Saved at '+when(r.at)};

/* ---------- create forms ---------- */
function newRecord(k,prefix,fields,extra){const ref=nextRef(k,prefix);
 OPEN=null;$('wsin').innerHTML=`<div class="tools"><b style="font-size:17px">New ${k} ${ref}</b><span class="sp"></span><button class="btn ghost sm" id="nclose">Cancel</button></div>
 <div class="fields">${fields.map(a=>`<label for="f-${a}">${a.replace(/_/g,' ')}</label><div>${input(a,a=='owner'||a=='author'?ME:'')}</div>`).join('')}</div>
 <div class="actions"><button class="btn" id="ncreate">Create</button></div>`;$('ws').className='ws open';
 $('nclose').onclick=closeWs;
 $('ncreate').onclick=()=>{const id=k+':'+ref,rows=[{entity:id,attr:'kind',value:k},{entity:id,attr:'ref',value:ref},...Object.entries(extra).map(([a,v])=>({entity:id,attr:a,value:v}))];
  for(const a of fields){const v=$('f-'+a).value.trim();if(v!=='')rows.push({entity:id,attr:a,value:v})}
  const r=act(rows,'Create '+ref);if(r&&!r.held.length&&!r.refused.length)openWs(id)}}

/* ---------- render ---------- */
function render(){header();nav();$('main').innerHTML=(V[VIEW]||V.dashboard)();
 const q=$('q');if(q){q.oninput=()=>{Q=q.value;const p=q.selectionStart;render();const n=$('q');n.focus();n.setSelectionRange(p,p)}}
 if(OPEN)drawWs()}
$('main').onclick=e=>{const t=e.target;
 if(t.dataset.sort){SORT={c:t.dataset.sort,d:SORT.c==t.dataset.sort?-SORT.d:1};return render()}
 if(t.dataset.rv){RV=t.dataset.rv;return render()}
 if(t.dataset.heatm){HEAT=t.dataset.heatm;return render()}
 if(t.dataset.fw!=null&&t.closest('.tabs')){FW=t.dataset.fw;return render()}
 if(t.id=='newrisk')return newRecord('risk','R',['name','description','category','business_unit','owner'],{status:'Identified'});
 if(t.id=='newissue')return newRecord('issue','I',['name','description','severity','owner'],{status:'Open'});
 if(t.id=='newpolicy')return newRecord('policy','POL',['name','description','owner','version'],{status:'Draft',author:ME});
 const tr=t.closest('tr[data-r]');if(tr&&S.ents[tr.dataset.r])openWs(tr.dataset.r)};
document.addEventListener('keydown',e=>{if(e.key=='Escape')closeWs()});
window.grc={core,state:()=>S,reset:()=>{core.reset();location.reload()}};
window.rowappState=()=>S;
refresh();
