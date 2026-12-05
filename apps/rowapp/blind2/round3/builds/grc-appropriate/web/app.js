/* Bastion GRC: the app-specific screens. All business data lives in the DERPYBase row store (rowcore.js); every
   user action is one change through core.commit(), so the dictionary, rules.csv and the kernel's holds decide it.
   Code-only logic here: which fields a button stamps (accepted_by / approver / reviewer / validator = acting person),
   id allocation, auto-raising an issue when a failed test is reviewed, and the screens themselves. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'bastion-grc-v1'});
core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('bastion-me')||'person:femi'}catch(e){return'person:femi'}})();
let T=null,S=null,VIEW=location.hash.slice(1)||'dashboard',RV={},Q='',SORT={},OPEN=null,HEAT=null,HOLDF='',LAST=null;
const isLive=()=>T==null;
const nm=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const of=k=>Object.values(S.ents).filter(e=>e.kind==k);
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const LABEL=Object.fromEntries(DATA.computed.map(c=>[c.name,c.label]));
const lab=a=>LABEL[a]||({res_likelihood:'Residual likelihood',res_impact:'Residual impact',accepted_by:'Accepted by',control_type:'Type',sample_size:'Sample size',exceptions_found:'Exceptions found',planned_for:'Planned for',review_by:'Review by',root_cause:'Root cause'}[a]||a.charAt(0).toUpperCase()+a.slice(1).replace(/_/g,' '));
const PEOPLE_ATTRS=['owner','accepted_by','tester','reviewer','validator','author','approver'];
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
function refresh(){S=core.stateAt(T,ME);render()}

/* one door: every action is one gated change */
function act(rows,label){
 if(!isLive()){toast('Return the clock to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Bastion page ('+nm(ME)+')',me:ME,label});
 let msg,bad=true;
 if(r.refused.length)msg='Refused: '+r.refused[0];
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];msg='Held ('+h.code+'): '+h.why}
 else{msg=label+' - saved at '+when(r.at);bad=false}
 // a held or refused change keeps what the person typed, so they can fix it and try again
 LAST={msg,bad};toast(msg,bad);keepForms(refresh,bad);return r}
function keepForms(fn,on=true){const keep=on?[...document.querySelectorAll('#drawer input[id],#drawer select[id],#drawer textarea[id],main input[id^=nr_],main select[id^=nr_]')].map(x=>[x.id,x.value]):[];
 fn();for(const[i,v]of keep){const x=$(i);if(x)x.value=v}}
const set=(id,kv)=>Object.entries(kv).map(([attr,value])=>({entity:id,attr,value}));
const link=(from,kind,to)=>set(`edge:${from}:${kind}:${to}`,{from,kind,to,rule:'set on Bastion page'});
function nextId(kind,prefix){const n=Math.max(0,...Object.keys(S.ents).concat(DATA.holds.map(h=>h.entity)).filter(i=>i.startsWith(kind+':'+prefix)).map(i=>+i.split('-').pop()||0));return prefix+String(n+1).padStart(3,'0')}

/* ---------- small renderers ---------- */
const TONE={Critical:'red',High:'red',Medium:'amber',Low:'green',Effective:'green',Ineffective:'red','Not tested':'amber','Not operating':'',Compliant:'green',Partial:'amber',Gap:'red',
 Treated:'green',Accepted:'blue',Closed:'',Identified:'amber',Assessed:'blue',Active:'green',Draft:'',Retired:'',Planned:'',Completed:'blue',Reviewed:'green',Open:'red',Remediation:'amber',Validation:'blue',
 'In review':'amber',Approved:'green',Requested:'amber',Rejected:'',Expired:'',Pass:'green',Fail:'red',over:'red',overdue:'red',due:'amber'};
const pill=v=>v===''||v==null?'':`<span class="pill ${TONE[v]||''}">${esc(v)}</span>`;
function cell(e,c){const v=e[c];if(PEOPLE_ATTRS.includes(c)||['unit','control','policy'].includes(c))return esc(nm(v));
 if(['status','severity','rating','effectiveness','compliance','over_appetite','overdue','result','review_due'].includes(c))return pill(v);return esc(v)}
const COLS={risk:['ref','name','category','owner','inherent','residual','rating','over_appetite','controls','status'],
 control:['ref','name','control_type','automation','frequency','owner','effectiveness','open_issues','status'],
 test:['ref','control','tester','reviewer','planned_for','result','status'],
 issue:['ref','name','severity','control','owner','due','overdue','age','status'],
 policy:['ref','name','version','owner','approver','review_by','review_due','exceptions','status'],
 exception:['ref','name','policy','owner','approver','expires','days_left','status']};
function table(kind,rows,id){const cols=COLS[kind];const s=SORT[kind]||{c:'ref',d:1};
 rows=[...rows].sort((a,b)=>{const x=a[s.c]??'',y=b[s.c]??'';return(typeof x=='number'&&typeof y=='number'?x-y:String(x).localeCompare(String(y)))*s.d});
 return `<table id="${id||'tbl'}"><thead><tr>${cols.map(c=>`<th data-sort="${kind}|${c}">${esc(lab(c))}${s.c==c?(s.d>0?' &#9650;':' &#9660;'):''}</th>`).join('')}</tr></thead>
 <tbody>${rows.map(e=>`<tr data-id="${esc(e.id)}">${cols.map(c=>`<td>${cell(e,c)}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="muted">Nothing matches.</td></tr>`}</tbody></table>`}

/* ---------- screens ---------- */
const NAV=[['dashboard','Dashboard'],['risks','Risk register'],['controls','Controls'],['tests','Control testing'],['issues','Issues'],['compliance','Compliance'],['policies','Policies'],['exceptions','Policy exceptions'],['quality','Data quality'],['audit','Audit trail']];
function renderNav(){const openIssues=of('issue').filter(i=>i.status!='Closed').length,holds=openHolds().length,prop=proposed().length;
 const cnt={risks:of('risk').length,controls:of('control').length,tests:of('test').filter(t=>t.status!='Reviewed').length,issues:openIssues,quality:holds+prop,policies:of('policy').length,exceptions:of('exception').filter(x=>x.status=='Requested').length};
 $('nav').innerHTML=NAV.map(([v,l])=>`<button data-v="${v}" class="${VIEW==v?'on':''}">${l}${cnt[v]!=null?`<span class="cnt ${v=='quality'&&cnt[v]?'bad':''}">${cnt[v]}</span>`:''}</button>`).join('')}

function heatColor(score){return score>=15?'#d9534f':score>=10?'#f0a04b':score>=5?'#f5d76e':'#8fd19e'}
function dashboard(){const risks=of('risk').filter(r=>r.status!='Closed'),ctl=of('control').filter(c=>c.status=='Active'),iss=of('issue'),req=of('requirement');
 const eff=ctl.filter(c=>c.effectiveness=='Effective').length,comp=req.filter(r=>r.compliance=='Compliant').length;
 const openI=iss.filter(i=>i.status!='Closed'),over=risks.filter(r=>r.over_appetite);
 const mode=RV.heat||'residual';
 const grid=(L,I)=>risks.filter(r=>(mode=='residual'?+(r.res_likelihood||r.likelihood):+r.likelihood)==L&&(mode=='residual'?+(r.res_impact||r.impact):+r.impact)==I);
 let heat='<div class="heat" id="heat">';for(let L=5;L>=1;L--){heat+=`<div class="ax">${L}</div>`;for(let I=1;I<=5;I++){const n=grid(L,I).length;heat+=`<button data-heat="${L}|${I}" style="background:${heatColor(L*I)}" title="Likelihood ${L} x impact ${I}: ${n} risks">${n||''}</button>`}}
 heat+='<div class="ax"></div>'+[1,2,3,4,5].map(i=>`<div class="ax">${i}</div>`).join('')+'</div><div class="small muted">Rows: likelihood. Columns: impact. Appetite: residual score '+esc(APP.appetite)+' or less.</div>';
 const sev=['Critical','High','Medium','Low'].map(s=>[s,openI.filter(i=>i.severity==s).length]);const maxS=Math.max(1,...sev.map(x=>x[1]));
 const fws=[...new Set(req.map(r=>r.framework))].sort().map(f=>{const rs=req.filter(r=>r.framework==f);return[f,rs.filter(r=>r.compliance=='Compliant').length,rs.filter(r=>r.compliance=='Partial').length,rs.filter(r=>r.compliance=='Gap').length,rs.length]});
 return `<h1>GRC dashboard</h1><p class="lede">${esc(APP.subtitle)} &middot; as of ${esc(T?when(T):DATA.today)}</p>
 <div class="kpis">
  <div class="kpi"><b>${risks.length}</b><span>Open risks</span></div>
  <div class="kpi"><b style="color:var(--red)">${over.length}</b><span>Risks over appetite</span></div>
  <div class="kpi"><b>${ctl.length?Math.round(eff*100/ctl.length):0}%</b><span>Active controls effective (${eff}/${ctl.length})</span></div>
  <div class="kpi"><b>${openI.length}</b><span>Open issues (${openI.filter(i=>i.overdue).length} overdue)</span></div>
  <div class="kpi"><b>${req.length?Math.round(comp*100/req.length):0}%</b><span>Requirements compliant (${comp}/${req.length})</span></div>
  <div class="kpi"><b style="color:${openHolds().length?'var(--red)':'inherit'}">${openHolds().length}</b><span>Changes held at the gate</span></div>
 </div>
 <div class="grid2">
  <div class="card"><h2>Risk heat map</h2><div class="bar tabs"><button data-heatmode="residual" class="${mode=='residual'?'on':''}">Residual</button><button data-heatmode="inherent" class="${mode=='inherent'?'on':''}">Inherent</button></div>${heat}</div>
  <div class="card"><h2>Open issues by severity</h2>${sev.map(([s,n])=>`<div class="hbar"><span>${s}</span><div class="track"><i style="width:${n*100/maxS}%;background:${s=='Critical'||s=='High'?'#d9534f':s=='Medium'?'#f0a04b':'#8fd19e'}"></i></div><b>${n}</b></div>`).join('')}
   <h2>Compliance by framework</h2>${fws.map(([f,c,p,g,n])=>`<div class="hbar"><span>${esc(f)}</span><div class="track" title="${c} compliant, ${p} partial, ${g} gap"><i style="width:${c*100/n}%;background:#4caf7a"></i><i style="width:${p*100/n}%;background:#f0a04b"></i><i style="width:${g*100/n}%;background:#d9534f"></i></div><b>${c}/${n}</b></div>`).join('')}</div>
 </div>
 <h2>Risks over appetite</h2>${table('risk',over,'overtbl')}
 <h2>Overdue issues</h2>${table('issue',openI.filter(i=>i.overdue),'overduetbl')}`}

function listScreen(kind,title,lede,extra=''){const views=DATA.views.filter(v=>v.entity_kind==kind);const cur=RV[kind]||views[0]?.id;
 let rows=of(kind);const v=views.find(v=>v.id==cur);if(v&&v.filter)rows=rows.filter(e=>{try{return ev(X(v.filter),e,S)}catch(err){return false}});
 if(kind=='risk'&&HEAT){const[L,I]=HEAT;rows=rows.filter(r=>+(r.res_likelihood||r.likelihood)==L&&+(r.res_impact||r.impact)==I)}
 if(Q)rows=rows.filter(e=>Object.values(e).some(x=>typeof x=='string'&&x.toLowerCase().includes(Q.toLowerCase()))||nm(e.owner).toLowerCase().includes(Q.toLowerCase()));
 return `<h1>${title}</h1><p class="lede">${lede}</p>
 <div class="bar">${views.length?`<span class="tabs">${views.map(x=>`<button data-rv="${kind}|${x.id}" class="${x.id==cur?'on':''}">${esc(x.label)}</button>`).join(' ')}</span>`:''}
 <input id="q" placeholder="Search" value="${esc(Q)}" style="width:220px">${HEAT&&kind=='risk'?`<span class="pill blue">Heat map cell L${HEAT[0]} x I${HEAT[1]} <a href="#" id="clearheat">clear</a></span>`:''}
 <span class="muted small">${rows.length} shown</span><span class="sp"></span>${extra}</div>${table(kind,rows)}`}

const opts=(arr,sel,blank)=>(blank!=null?`<option value="">${blank}</option>`:'')+arr.map(([v,l])=>`<option value="${esc(v)}" ${v==sel?'selected':''}>${esc(l)}</option>`).join('');
const people=()=>of('person').map(p=>[p.id,p.name+' ('+p.role+')']);
const codes=a=>core.allowed(a).map(x=>[x,x]);
const scores=[1,2,3,4,5].map(n=>[String(n),String(n)]);

function newRiskForm(){return `<details class="card" style="margin-bottom:12px"><summary><b>Register a new risk</b></summary><div class="form">
 <label>Title<input id="nr_name"></label><label>Category<select id="nr_cat">${opts(codes('category'))}</select></label>
 <label>Business unit<select id="nr_unit">${opts(of('unit').map(u=>[u.id,u.name]))}</select></label>
 <label>Owner<select id="nr_owner">${opts(people(),'',"unassigned")}</select></label>
 <label>Likelihood<select id="nr_l">${opts(scores,'','-')}</select></label><label>Impact<select id="nr_i">${opts(scores,'','-')}</select></label>
 <button class="btn pri" data-a="newrisk">Register risk</button></div></details>`}

function compliance(){const req=of('requirement');const fws=[...new Set(req.map(r=>r.framework))].sort();const f=RV.fw||'';
 const rows=req.filter(r=>!f||r.framework==f).sort((a,b)=>(a.framework+a.ref).localeCompare(b.framework+b.ref));
 const ctrls=r=>Object.values(S.edges).filter(e=>e.kind=='satisfies'&&e.to==r.id).map(e=>S.ents[e.from]).filter(Boolean);
 return `<h1>Compliance</h1><p class="lede">Requirements from each framework, mapped to controls. A requirement is compliant when every mapped control is effective (tested, with no open issues).</p>
 <div class="bar tabs"><button data-fw="" class="${!f?'on':''}">All frameworks</button>${fws.map(x=>`<button data-fw="${esc(x)}" class="${x==f?'on':''}">${esc(x)}</button>`).join('')}</div>
 <table id="reqtbl"><thead><tr><th>Framework</th><th>Ref</th><th>Requirement</th><th>Mapped controls</th><th>Compliance</th><th>Map a control</th></tr></thead><tbody>
 ${rows.map(r=>`<tr data-req="${esc(r.id)}"><td>${esc(r.framework)}</td><td>${esc(r.ref)}</td><td>${esc(r.name)}</td><td>${ctrls(r).map(c=>`<a href="#" data-open="${esc(c.id)}">${esc(c.ref)}</a> ${pill(c.effectiveness)}`).join('<br>')||'<span class="muted">none</span>'}</td><td>${pill(r.compliance)}</td>
 <td><select data-mapsel="${esc(r.id)}">${opts(of('control').filter(c=>!ctrls(r).includes(c)).map(c=>[c.id,c.ref+' '+c.name]),'','choose')}</select> <button class="btn" data-a="map" data-req="${esc(r.id)}">Map</button></td></tr>`).join('')}</tbody></table>`}

const openHolds=()=>DATA.holds.filter(h=>!S.ents[h.entity]||String(S.ents[h.entity][h.attr]??'')!==String(h.value??'')||h.code=='HOLD-CONFLICT'?true:false);
const proposed=()=>DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T));
function quality(){const hs=openHolds().filter(h=>!HOLDF||h.code==HOLDF);const codes=[...new Set(DATA.holds.map(h=>h.code))].sort();
 return `<h1>Data quality</h1><p class="lede">Every change, whether imported or made on this page, passes the DERPYBase gate: the data dictionary, the workflow rules and segregation of duties. Changes that fail are held here with the reason, instead of silently entering the register.</p>
 <h2>Proposed values (suggested by a bot, awaiting a person)</h2>
 <table id="proptbl"><thead><tr><th>Record</th><th>Field</th><th>Suggested value</th><th>Source</th><th></th></tr></thead><tbody>
 ${proposed().map(r=>`<tr><td><a href="#" data-open="${esc(r.entity)}">${esc(nm(r.entity))}</a></td><td>${esc(lab(r.attr))}</td><td>${esc(r.value)}</td><td>${esc(r.source)}</td><td><button class="btn" data-a="acceptprop" data-sid="${r.id}">Accept</button></td></tr>`).join('')||'<tr><td colspan="5" class="muted">None.</td></tr>'}</tbody></table>
 <h2>Held changes</h2><div class="bar tabs"><button data-holdf="" class="${!HOLDF?'on':''}">All</button>${codes.map(c=>`<button data-holdf="${c}" class="${HOLDF==c?'on':''}">${c}</button>`).join('')}</div>
 <table id="holdtbl"><thead><tr><th>Held at</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Reason</th><th>Source</th></tr></thead><tbody>
 ${hs.map(h=>`<tr><td class="small">${esc(when(h.held_at))}</td><td>${pill(h.code)}</td><td>${S.ents[h.entity]?`<a href="#" data-open="${esc(h.entity)}">${esc(nm(h.entity))}</a>`:esc(h.entity)}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.reason)}</td><td class="small">${esc(h.source||h.source_row)}</td></tr>`).join('')||'<tr><td colspan="7" class="muted">Nothing held.</td></tr>'}</tbody></table>`}

function audit(){const rows=DATA.store.filter(r=>!T||r.learned_at<=T).filter(r=>!r.entity.startsWith('edge:')).slice(-150).reverse();
 return `<h1>Audit trail</h1><p class="lede">Every value ever recorded, newest first, with who or what supplied it. Nothing is overwritten: a changed value archives the old one. Use "As of" at the top to see the register as it stood at any earlier moment.</p>
 <div class="bar"><button class="btn" data-a="exportrisks">Export risk register (CSV)</button><button class="btn" data-a="exportrows">Export page changes as rows</button></div>
 <h2>Batches</h2><table id="batchtbl"><thead><tr><th>Batch</th><th>Recorded</th><th>Admitted</th><th>Held</th><th>Source</th></tr></thead><tbody>
 ${DATA.batches.filter(b=>!T||b.learned_at<=T).slice().reverse().map(b=>`<tr><td>${esc(b.batch)}</td><td>${esc(when(b.learned_at))}</td><td>${b.admitted}</td><td>${b.held}</td><td>${esc(b.label||b.source||'pack import')}</td></tr>`).join('')}</tbody></table>
 <h2>Recent values</h2><table id="valtbl" class="hist"><thead><tr><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="${r.superseded_at&&(!T||r.superseded_at<=T)?'old':''}"><td>${esc(when(r.learned_at))}</td><td>${esc(nm(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value)}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${esc(r.approval)}</td></tr>`).join('')}</tbody></table>`}

function render(){renderNav();const m=$('main');
 const ban=$('banner');ban.className='banner'+(isLive()?'':' on');ban.textContent=isLive()?'':'Viewing the register as it was recorded at '+when(T)+'. Changes are disabled; set "As of" to Live to edit.';
 if(VIEW=='dashboard')m.innerHTML=dashboard();
 else if(VIEW=='risks')m.innerHTML=newRiskForm()+listScreen('risk','Risk register','Inherent and residual scores are likelihood x impact. Residual scores above the appetite ('+esc(APP.appetite)+') are flagged.');
 else if(VIEW=='controls')m.innerHTML=listScreen('control','Control library','Effectiveness is derived from reviewed tests and open issues against the control.');
 else if(VIEW=='tests')m.innerHTML=listScreen('test','Control testing','Independent operating-effectiveness tests. Testers cannot own the control; reviewers cannot be the tester.');
 else if(VIEW=='issues')m.innerHTML=listScreen('issue','Issues and remediation','Findings from testing and audits, tracked from Open through Remediation and Validation to Closed.');
 else if(VIEW=='compliance')m.innerHTML=compliance();
 else if(VIEW=='policies')m.innerHTML=listScreen('policy','Policies','Policy lifecycle: Draft, In review, Approved. The approver cannot be the author.');
 else if(VIEW=='exceptions')m.innerHTML=listScreen('exception','Policy exceptions','Time-boxed exceptions to policy. The requester cannot approve, and an exception must expire within '+esc(APP.max_exception_days)+' days.');
 else if(VIEW=='quality')m.innerHTML=quality();
 else if(VIEW=='audit')m.innerHTML=audit();
 if(OPEN)drawer(OPEN)}

/* ---------- the record drawer ---------- */
const SHOW={risk:['ref','name','description','category','unit','owner','likelihood','impact','inherent','res_likelihood','res_impact','residual','rating','over_appetite','treatment','accepted_by','status'],
 control:['ref','name','control_type','automation','frequency','owner','effectiveness','open_issues','reviewed_tests','status'],
 test:['ref','name','control','control_owner','tester','reviewer','planned_for','sample_size','exceptions_found','result','evidence','status'],
 issue:['ref','name','control','severity','owner','opened','due','overdue','plan','root_cause','evidence','validator','status'],
 policy:['ref','name','version','description','author','owner','approver','review_by','exceptions','status'],
 exception:['ref','name','policy','owner','justification','approver','expires','days_left','status'],
 requirement:['framework','ref','name','controls','effective','compliance'],person:['name','role','email'],unit:['name']};
function linksOf(id){return Object.entries(S.edges).filter(([,e])=>e.from==id||e.to==id).map(([eid,e])=>({eid,...e,other:e.from==id?e.to:e.from,dir:e.from==id?'out':'in'}))}
function drawer(id){const e=S.ents[id];const d=$('drawer');if(!e){d.classList.remove('open');return}OPEN=id;d.classList.add('open');
 const fields=(SHOW[e.kind]||Object.keys(e).filter(k=>!k.startsWith('_')&&k!='id')).map(a=>{const m=e._meta[a];let v=e[a];if(v===''||v==null)return'';
  return `<dt>${esc(lab(a))}</dt><dd>${(PEOPLE_ATTRS.includes(a)||['unit','control','control_owner','policy'].includes(a))&&S.ents[v]?`<a href="#" data-open="${esc(v)}">${esc(nm(v))}</a>`:['status','severity','rating','effectiveness','compliance','result','over_appetite','overdue'].includes(a)?pill(v):esc(v)}${m&&m.approval=='proposed'?`<span class="prop" title="from ${esc(m.source)}">proposed by ${esc(m.source)}</span>`:''}</dd>`}).join('');
 const links=linksOf(id);
 const hist=DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.id-a.id);
 const heldHere=openHolds().filter(h=>h.entity==id);
 const comments=links.filter(l=>l.kind=='on'&&l.dir=='in').map(l=>S.ents[l.other]).filter(Boolean);
 d.innerHTML=`<div class="bar"><b style="font-size:17px">${esc(e.ref?e.ref+' ':'')}${esc(e.name||id)}</b><span class="sp"></span><button class="btn" data-a="close">Close</button></div>
 <div class="muted small">${esc(e.kind)} &middot; ${esc(id)}</div>
 <div id="verdict" class="${LAST?'on '+(LAST.bad?'bad':'ok'):''}">${LAST?esc(LAST.msg):''}</div>
 <dl class="dl">${fields}</dl>
 <div id="wsact">${actions(e)}</div>
 ${links.filter(l=>l.kind!='on').length?`<h2>Relationships</h2><ul class="small">${links.filter(l=>l.kind!='on').map(l=>`<li>${l.dir=='out'?esc(l.kind)+' &rarr; ':'&larr; '+esc(l.kind)+' by '}<a href="#" data-open="${esc(l.other)}">${esc(S.ents[l.other]?.ref||'')} ${esc(nm(l.other))}</a> ${pill(S.ents[l.other]?.effectiveness||S.ents[l.other]?.status)}</li>`).join('')}</ul>`:''}
 ${heldHere.length?`<h2>Held changes</h2><ul class="small">${heldHere.map(h=>`<li>${pill(h.code)} ${esc(h.attr)} = '${esc(h.value)}': ${esc(h.reason)}</li>`).join('')}</ul>`:''}
 ${['risk','control','issue','policy'].includes(e.kind)?`<h2>Comments</h2><div id="comments" class="small">${comments.map(c=>`<p><b>${esc(nm(c._meta.body?.source?.replace(/^Bastion page \((.*)\)$/,'$1')||''))}</b> ${esc(c.body)} <span class="muted">${esc(when(c._meta.body?.learned_at))} &middot; ${esc(c._meta.body?.source)}</span></p>`).join('')||'<p class="muted">No comments.</p>'}</div>
 <div class="form"><label>Add a comment<textarea id="cbody" rows="2"></textarea></label><button class="btn" data-a="comment">Post</button></div>`:''}
 <h2>History</h2><table class="hist"><thead><tr><th>Recorded</th><th>Field</th><th>Value</th><th>Source</th><th>Origin / approval</th></tr></thead><tbody>
 ${hist.map(r=>`<tr class="${r.superseded_at&&(!T||r.superseded_at<=T)?'old':''}"><td>${esc(when(r.learned_at))}</td><td>${esc(r.attr)}</td><td>${esc(PEOPLE_ATTRS.includes(r.attr)?nm(r.value):r.value)}</td><td>${esc(r.source)}</td><td>${esc(r.origin)} / ${esc(r.approval)}</td></tr>`).join('')}</tbody></table>`}

function actions(e){if(!isLive())return'<p class="muted small">Read-only while viewing the past.</p>';const b=(a,l,cls='')=>`<button class="btn ${cls}" data-a="${a}">${l}</button>`;
 const k=e.kind,s=e.status;
 if(k=='risk')return `<h2>Assessment</h2><div class="form">
  <label>Owner<select id="r_owner">${opts(people(),e.owner,'unassigned')}</select></label>
  <label>Likelihood<select id="r_l">${opts(scores,e.likelihood,'-')}</select></label><label>Impact<select id="r_i">${opts(scores,e.impact,'-')}</select></label>
  <label>Residual likelihood<select id="r_rl">${opts(scores,e.res_likelihood,'-')}</select></label><label>Residual impact<select id="r_ri">${opts(scores,e.res_impact,'-')}</select></label>
  <label>Treatment<select id="r_tr">${opts(codes('treatment'),e.treatment,'not decided')}</select></label>${b('saverisk','Save assessment')}</div>
  <div class="actions">${s=='Identified'?b('assess','Mark assessed','pri'):''}${s=='Assessed'?b('treat','Mark treated','pri')+b('accept','Accept residual risk (as me)'):''}${s=='Treated'||s=='Accepted'?b('reassess','Re-assess')+b('closerisk','Close risk'):''}</div>
  <div class="form"><label>Link a mitigating control<select id="r_ctl">${opts(of('control').filter(c=>!linksOf(e.id).some(l=>l.other==c.id)).map(c=>[c.id,c.ref+' '+c.name]),'','choose')}</select></label>${b('linkctl','Link control')}</div>`;
 if(k=='control')return `<div class="actions">${s=='Draft'?b('activate','Activate','pri'):''}${s=='Active'?b('retire','Retire','warn'):''}</div>
  <h2>Plan a test</h2><div class="form"><label>Tester<select id="t_tester">${opts(people(),'','unassigned')}</select></label><label>Planned for<input id="t_date" type="date" value="${esc(DATA.today)}"></label>${b('plantest','Plan test')}</div>
  <h2>Raise an issue</h2><div class="form"><label>Title<input id="i_name"></label><label>Severity<select id="i_sev">${opts(codes('severity'))}</select></label><label>Owner<select id="i_owner">${opts(people(),e.owner)}</select></label>${b('raise','Raise issue')}</div>`;
 if(k=='test')return `<div class="actions">${s=='Planned'?`<select id="t_assign">${opts(people(),e.tester||'','unassigned')}</select>`+b('starttest','Start test','pri'):''}</div>
  ${s=='In progress'?`<h2>Record the result</h2><div class="form"><label>Result<select id="t_res">${opts(codes('result'),e.result,'-')}</select></label><label>Sample size<input id="t_ss" value="${esc(e.sample_size)}"></label><label>Exceptions found<input id="t_ex" value="${esc(e.exceptions_found||'0')}"></label><label>Evidence<input id="t_ev" value="${esc(e.evidence)}"></label>${b('completetest','Complete test','pri')}</div>`:''}
  ${s=='Completed'?b('reviewtest','Review and sign off (as me)','pri')+' '+b('reopentest','Send back'):''}`;
 if(k=='issue')return `${s=='Open'?`<h2>Remediation plan</h2><div class="form"><label>Plan<input id="i_plan" value="${esc(e.plan)}"></label><label>Due<input id="i_due" type="date" value="${esc(e.due)}"></label><label>Owner<select id="i_own">${opts(people(),e.owner,'unassigned')}</select></label>${b('startrem','Start remediation','pri')}</div>`:''}
  ${s=='Remediation'?`<div class="form"><label>Remediation evidence<input id="i_ev" value="${esc(e.evidence)}"></label>${b('submitval','Submit for validation','pri')}</div>`:''}
  ${s=='Validation'?b('validate','Validate and close (as me)','pri')+' '+b('sendback','Send back to remediation'):''}
  ${e._meta.root_cause&&e._meta.root_cause.approval=='proposed'?`<div class="actions">${b('acceptrc','Accept suggested root cause')}</div>`:''}`;
 if(k=='policy')return `<div class="actions">${s=='Draft'?b('submitpol','Submit for review','pri'):''}${s=='In review'?`<label class="small">Next review <input id="p_rb" type="date" value="${esc(e.review_by)}"></label>`+b('approvepol','Approve (as me)','pri')+b('returnpol','Return to draft'):''}${s=='Approved'?b('revisepol','Start revision')+b('retirepol','Retire','warn'):''}</div>
  <h2>Request an exception</h2><div class="form"><label>What and why<input id="x_name"></label><label>Expires<input id="x_exp" type="date"></label>${b('reqexc','Request exception')}</div>`;
 if(k=='exception')return `<div class="actions">${s=='Requested'?b('approveexc','Approve (as me)','pri')+b('rejectexc','Reject','warn'):''}${s=='Approved'?b('expireexc','Mark expired'):''}</div>`;
 return''}

/* ---------- events ---------- */
const val=id=>($(id)||{}).value??'';
function doAction(a,t){const e=OPEN&&S.ents[OPEN],id=OPEN;
 switch(a){
 case'close':OPEN=null;LAST=null;$('drawer').classList.remove('open');return;
 case'newrisk':{if(!val('nr_name').trim()){toast('Give the risk a title',true);return}const rid=nextId('risk','R-');const eid='risk:'+rid;
  const r=act(set(eid,{kind:'risk',ref:rid,name:val('nr_name'),category:val('nr_cat'),unit:val('nr_unit'),owner:val('nr_owner'),status:'Identified',likelihood:val('nr_l'),impact:val('nr_i')}).filter(x=>x.value!==''||x.attr=='owner'),'Registered '+rid);
  if(r&&!r.held.length){OPEN=eid;refresh()}return}
 case'saverisk':act(set(id,{owner:val('r_owner'),likelihood:val('r_l'),impact:val('r_i'),res_likelihood:val('r_rl'),res_impact:val('r_ri'),treatment:val('r_tr')}).filter(x=>x.value!==''||e[x.attr]!==undefined&&e[x.attr]!==''),'Assessment saved');return;
 case'assess':act(set(id,{status:'Assessed'}),'Risk assessed');return;
 case'treat':act(set(id,{status:'Treated'}),'Risk treated');return;
 case'accept':act(set(id,{accepted_by:ME,status:'Accepted'}),'Residual risk accepted');return;
 case'reassess':act(set(id,{status:'Assessed'}),'Risk reopened for assessment');return;
 case'closerisk':act(set(id,{status:'Closed'}),'Risk closed');return;
 case'linkctl':if(!val('r_ctl'))return toast('Choose a control',true);act(link(val('r_ctl'),'mitigates',id),'Control linked');return;
 case'activate':act(set(id,{status:'Active'}),'Control activated');return;
 case'retire':act(set(id,{status:'Retired'}),'Control retired');return;
 case'plantest':{const tid=nextId('test','T-');act([...set('test:'+tid,{kind:'test',ref:tid,name:'Operating effectiveness test of '+e.ref,status:'Planned',planned_for:val('t_date'),tester:val('t_tester')}).filter(x=>x.value!==''),...link('test:'+tid,'tests',id)],'Planned '+tid);return}
 case'raise':{if(!val('i_name').trim())return toast('Give the issue a title',true);const iid=nextId('issue','I-');
  act([...set('issue:'+iid,{kind:'issue',ref:iid,name:val('i_name'),severity:val('i_sev'),owner:val('i_owner'),opened:DATA.today,status:'Open'}),...link('issue:'+iid,'affects',id)],'Raised '+iid);return}
 case'starttest':act(set(id,{tester:val('t_assign'),status:'In progress'}).filter(x=>x.value!==''||x.attr=='status'),'Test started');return;
 case'completetest':act(set(id,{result:val('t_res'),sample_size:val('t_ss'),exceptions_found:val('t_ex'),evidence:val('t_ev'),status:'Completed'}),'Test completed');return;
 case'reviewtest':{let rows=set(id,{reviewer:ME,status:'Reviewed'});let label='Test reviewed';
  if(e.result=='Fail'){const iid=nextId('issue','I-');const owner=S.ents[e.control]?.owner||'';
   rows=rows.concat(set('issue:'+iid,{kind:'issue',ref:iid,name:`${e.exceptions_found} exception(s) in test ${e.ref} of ${S.ents[e.control]?.ref||''}`,severity:'High',owner,opened:DATA.today,status:'Open'}),link('issue:'+iid,'affects',e.control));label+='; raised '+iid}
  // the issue is raised only if the review itself passes the gate (dry run first), so a held review raises nothing
  const g=core.gate(set(id,{reviewer:ME,status:'Reviewed'}),ME);act(g.refused.length||g.held.length?set(id,{reviewer:ME,status:'Reviewed'}):rows,label);return}
 case'reopentest':act(set(id,{status:'In progress'}),'Test sent back');return;
 case'startrem':act(set(id,{plan:val('i_plan'),due:val('i_due'),owner:val('i_own'),status:'Remediation'}),'Remediation started');return;
 case'submitval':act(set(id,{evidence:val('i_ev'),status:'Validation'}),'Submitted for validation');return;
 case'validate':act(set(id,{validator:ME,status:'Closed'}),'Issue closed');return;
 case'sendback':act(set(id,{status:'Remediation'}),'Sent back to remediation');return;
 case'acceptrc':act(set(id,{root_cause:e.root_cause}),'Root cause accepted');return;
 case'submitpol':act(set(id,{status:'In review'}),'Policy submitted for review');return;
 case'approvepol':act(set(id,{approver:ME,review_by:val('p_rb'),status:'Approved'}),'Policy approved');return;
 case'returnpol':act(set(id,{status:'Draft'}),'Policy returned to draft');return;
 case'revisepol':act(set(id,{status:'Draft'}),'Revision started');return;
 case'retirepol':act(set(id,{status:'Retired'}),'Policy retired');return;
 case'reqexc':{if(!val('x_name').trim())return toast('Describe the exception',true);const xid=nextId('exception','E-');
  act([...set('exception:'+xid,{kind:'exception',ref:xid,name:val('x_name'),owner:ME,justification:val('x_name'),expires:val('x_exp'),status:'Requested'}),...link('exception:'+xid,'against',id)],'Requested '+xid);return}
 case'approveexc':act(set(id,{approver:ME,status:'Approved'}),'Exception approved');return;
 case'rejectexc':act(set(id,{approver:ME,status:'Rejected'}),'Exception rejected');return;
 case'expireexc':act(set(id,{status:'Expired'}),'Exception expired');return;
 case'comment':{const body=val('cbody').trim();if(!body)return;const cid='comment:'+Date.now().toString(36);act([...set(cid,{kind:'comment',body}),...link(cid,'on',id)],'Comment posted');return}
 case'map':{const c=document.querySelector(`[data-mapsel="${t.dataset.req}"]`).value;if(!c)return toast('Choose a control',true);act(link(c,'satisfies',t.dataset.req),'Control mapped');return}
 case'acceptprop':{const r=DATA.store.find(x=>x.id==+t.dataset.sid);act([{entity:r.entity,attr:r.attr,value:r.value}],'Accepted suggestion');return}
 case'exportrisks':{const cols=['ref','name','category','unit','owner','likelihood','impact','inherent','res_likelihood','res_impact','residual','rating','treatment','status'];
  const q=v=>/[",\n]/.test(String(v??''))?'"'+String(v).replace(/"/g,'""')+'"':String(v??'');
  download('risk-register.csv',[cols.join(','),...of('risk').sort((a,b)=>a.ref.localeCompare(b.ref)).map(r=>cols.map(c=>q(['unit','owner'].includes(c)?nm(r[c]):r[c])).join(','))].join('\n'));return}
 case'exportrows':download('bastion-page-rows.csv',core.exportCsv());return}}
function download(name,text){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/csv'}));a.download=name;document.body.appendChild(a);a.click();a.remove()}

document.addEventListener('click',ev0=>{const t=ev0.target.closest('button,a,tr[data-id],th[data-sort]');if(!t)return;
 if(t.dataset.v){VIEW=t.dataset.v;location.hash=VIEW;Q='';HEAT=null;render();return}
 if(t.dataset.a){ev0.preventDefault();doAction(t.dataset.a,t);return}
 if(t.dataset.open){ev0.preventDefault();LAST=null;drawer(t.dataset.open);return}
 if(t.dataset.rv){const[k,v]=t.dataset.rv.split('|');RV[k]=v;render();return}
 if(t.dataset.fw!=null){RV.fw=t.dataset.fw;render();return}
 if(t.dataset.holdf!=null){HOLDF=t.dataset.holdf;render();return}
 if(t.dataset.heatmode){RV.heat=t.dataset.heatmode;render();return}
 if(t.dataset.heat){HEAT=t.dataset.heat.split('|').map(Number);RV.risk='r_all';VIEW='risks';location.hash=VIEW;render();return}
 if(t.id=='clearheat'){ev0.preventDefault();HEAT=null;render();return}
 if(t.dataset.sort){const[k,c]=t.dataset.sort.split('|');const s=SORT[k]||{c:'ref',d:1};SORT[k]={c,d:s.c==c?-s.d:1};render();return}
 if(t.dataset.id){LAST=null;drawer(t.dataset.id)}});
document.addEventListener('input',ev0=>{if(ev0.target.id=='q'){Q=ev0.target.value;const pos=ev0.target.selectionStart;render();const q=$('q');if(q){q.focus();q.setSelectionRange(pos,pos)}}});
$('me').addEventListener('change',ev0=>{ME=ev0.target.value;try{localStorage.setItem('bastion-me',ME)}catch(e){}LAST=null;keepForms(refresh)});   // switching person keeps half-filled forms
$('asof').addEventListener('change',ev0=>{T=ev0.target.value||null;LAST=null;refresh()});
$('reset').addEventListener('click',()=>{if(!confirm('Forget every change made in this browser and reload the sample data?'))return;core.reset();try{localStorage.removeItem('bastion-me')}catch(e){}location.hash='';location.reload()});
window.addEventListener('keydown',ev0=>{if(ev0.key=='Escape'&&OPEN){OPEN=null;$('drawer').classList.remove('open')}});

/* ---------- boot ---------- */
document.title=APP.title;$('title').textContent=APP.title;$('subtitle').textContent=APP.subtitle;
S=core.stateAt(null,ME);
function fillTop(){$('me').innerHTML=opts(people(),ME);const ts=[...new Set(DATA.batches.map(b=>b.learned_at))].sort().reverse();$('asof').innerHTML='<option value="">Live</option>'+ts.map(t=>`<option value="${t}" ${t==T?'selected':''}>${when(t)}</option>`).join('')}
const _refresh=refresh;refresh=function(){_refresh();fillTop()};
window.grc={core,state:()=>S,data:DATA};
refresh();
