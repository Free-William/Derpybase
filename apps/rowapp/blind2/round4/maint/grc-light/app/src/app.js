/* Ridgeback GRC: the app-specific screens. Every business fact lives in the row store (rowcore.js); every change
   goes through core.commit(), so the dictionary, rules.csv and the kernel's holds decide whether it is admitted. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'ridgeback-grc-v1'});
const replayed=core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('ridgeback-me')||'person:priya'}catch(e){return'person:priya'}})();
let CSCOPE='',ASOF=null,T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),RV='all',Q='',OPEN=null,VERDICT=null,HEATMODE='inherent',HEAT=null,HOLDF='',AQ='';
const isLive=()=>T==null;
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const short=id=>id?id.split(':')[1]:'';
const PEOPLE_ATTRS=['owner','tester','reviewer','approver','author','validator','accepted_by'];
const LONG=['description','acceptance_reason','closure_reason','plan','evidence','body','finding','justification','compensating','decision_reason','conditions','reviewer_comment','decom_evidence','committee_comment'];
const FIELDS={
 risk:['name','category','owner','description','inh_likelihood','inh_impact','treatment','res_likelihood','res_impact','next_review','acceptance_reason','closure_reason'],
 control:['name','owner','control_type','automation','frequency','key_control','description','audit_scope'],
 test:['name','period','tester','sample_size','exceptions_found','result','test_date','finding','reviewer_comment'],
 issue:['name','severity','owner','due','plan','evidence','close_reason','decom_evidence','committee_decision','committee_comment'],
 policy:['name','version','author','review_due','body'],
 requirement:['name','framework','ref'],
 exception:['name','justification','compensating','expiry','decision_reason','board_ref','board_approver','board_approved_on','board_minutes','conditions']};
const FLOW={risk:['Identified','Assessed','Treatment planned','Monitored','Closed'],control:['Draft','Active','Retired'],
 test:['Planned','In progress','Completed','Reviewed'],issue:['Open','Remediating','Validation','Closed'],policy:['Draft','In review','Approved','Retired'],exception:['Draft','Submitted','Owner approved','Approved','Rejected']};
/* which person field a status button stamps with the acting person (code-only business logic) */
const STAMP={risk:{Accepted:'accepted_by'},test:{Reviewed:'reviewer'},issue:{Closed:'validator'},policy:{Approved:'approver'},exception:{'Owner approved':'owner_approver',Approved:'ciso_approver'}};
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4500)}
/* one door: every user action is one change to the store, gated */
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Ridgeback page ('+name(ME)+')',me:ME,label});
 if(r.refused.length){VERDICT={ok:false,msg:'Refused: '+r.refused[0]};toast(VERDICT.msg,true)}
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];VERDICT={ok:false,msg:'Held ('+h.code+'): '+h.why};toast(VERDICT.msg,true)}
 else{VERDICT={ok:true,msg:label+' - saved at '+when(r.at)};toast(VERDICT.msg)}
 refresh();return r}
const PILL={Monitored:'p-ok',Active:'p-ok',Reviewed:'p-ok',Approved:'p-ok',Closed:'',Compliant:'p-ok',Effective:'p-ok',Pass:'p-ok',
 Accepted:'p-vio',Assessed:'p-blue','Treatment planned':'p-amb',Identified:'',Draft:'p-amb','In review':'p-vio',Planned:'','In progress':'p-amb','Pending review':'p-amb',Completed:'p-blue',
 Open:'p-bad',Remediating:'p-amb',Validation:'p-vio',Retired:'',Gap:'p-bad',Deficient:'p-bad',Ineffective:'p-bad',Fail:'p-bad',Untested:'p-amb','Not tested':'p-amb',
 High:'p-bad',Critical:'p-bad',Medium:'p-amb',Low:'p-ok'};
const pill=(s,cls)=>s===''||s==null?'':`<span class="pill ${cls??PILL[s]??''}">${esc(s)}</span>`;
const rlink=id=>id&&S.ents[id]?`<a href="#" data-r="${esc(id)}">${esc(name(id))}</a>`:esc(id||'');
const pname=id=>id&&S.ents[id]?esc(S.ents[id].name):'';
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const disabled=()=>isLive()?'':'disabled';
const heatCls=s=>s>=+APP.high?'h-h':s>=+APP.medium?'h-m':'h-l';

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the GRC programme as it was believed at <b>${esc(when(T))}</b>. Everything is replayed from the store's recorded time; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
function setTime(t){T=t;refresh()}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
function setMe(m){ME=m;try{localStorage.setItem('ridgeback-me',ME)}catch(_){};refresh()}
$('me').onchange=e=>{setMe(e.target.value);toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};

/* ---------- nav ---------- */
const NAV=[['dashboard','Dashboard'],['risks','Risk register'],['controls','Control library'],['testing','Control testing'],['issues','Issues & findings'],
 ['policies','Policies'],['pexceptions','Policy exceptions'],['asof','As-of report'],['compliance','Compliance'],['exceptions','Exceptions & holds'],['audit','Audit trail'],['rules','Rules & dictionary']];
function heldNow(){return DATA.holds.filter(h=>!T||h.held_at<=T)}
function nav(){
 const cnt={risks:kind('risk').filter(r=>r.over_appetite).length,testing:kind('test').filter(t=>t.status!='Reviewed').length,
  issues:kind('issue').filter(i=>i.status!='Closed').length,compliance:kind('requirement').filter(r=>r.coverage=='Gap'||r.coverage=='Deficient').length,
  policies:kind('policy').filter(p=>p.status=='In review'||p.review_late).length,exceptions:heldNow().length};
 const bad={risks:1,compliance:1,exceptions:1};
 $('nav').innerHTML='<h4>Programme</h4>'+NAV.map(([id,l],i)=>(i==7?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${bad[id]&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;go(b.dataset.v)};
function go(v){VIEW=v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()}

/* ---------- dashboard ---------- */
function heatmap(mode){const rs=kind('risk').filter(r=>r.status!='Closed');const L=mode=='inherent'?'inh_likelihood':'res_likelihood',I=mode=='inherent'?'inh_impact':'res_impact';
 let h='<div class="heat"><div class="ax"></div>'+[1,2,3,4,5].map(i=>`<div class="ax">Impact ${i}</div>`).join('');
 for(let l=5;l>=1;l--){h+=`<div class="ax">L${l}</div>`;for(let i=1;i<=5;i++){const n=rs.filter(r=>+r[L]==l&&+r[I]==i).length;
   h+=`<button class="${heatCls(l*i)}" data-heat="${mode}|${l}|${i}" title="Likelihood ${l} x impact ${i} = ${l*i}: ${n} risk(s)" aria-label="likelihood ${l} impact ${i}: ${n} risks">${n||''}</button>`}}
 const unrated=rs.filter(r=>r[L]===''||r[L]==null).length;
 return h+`</div><div class="sub" style="margin:6px 0 0">${unrated} open risk(s) not yet rated ${mode}. Scores at or above ${esc(APP.high)} are high; appetite is ${esc(APP.appetite)}.</div>`}
function dashboard(){const rs=kind('risk'),open=rs.filter(r=>r.status!='Closed'),cs=kind('control').filter(c=>c.status=='Active'),is=kind('issue'),req=kind('requirement'),pol=kind('policy');
 const over=open.filter(r=>r.over_appetite),openIss=is.filter(i=>i.status!='Closed'),lateIss=openIss.filter(i=>i.late);
 const mineLate=lateIss.filter(i=>i.owner==ME);   // T3: the same definition as the issues list: open, owned by me, due before today
 const eff=cs.filter(c=>c.effectiveness=='Effective').length,ineff=cs.filter(c=>c.effectiveness=='Ineffective').length,nt=cs.filter(c=>c.effectiveness=='Not tested').length;
 const cov={};for(const r of req){(cov[r.framework]??={Compliant:0,Untested:0,Deficient:0,Gap:0,n:0})[r.coverage]++;cov[r.framework].n++}
 const COVC={Compliant:'var(--ok)',Untested:'var(--amber)',Deficient:'var(--warn)',Gap:'#7a1d17'};
 const proposed=DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T));
 return `<h1>GRC overview</h1><p class="sub">${esc(APP.entity_name)} · today ${esc(DATA.today)} · acting as ${pname(ME)}</p>
 <div class="grid g4">
  <div class="card kpi"><div class="l">Open risks over appetite</div><div class="v" style="color:${over.length?'var(--warn)':'inherit'}">${over.length}<small style="font-size:14px;color:var(--soft)"> / ${open.length}</small></div><div class="d">${open.filter(r=>r.review_late).length} reviews overdue</div></div>
  <div class="card kpi"><div class="l">Active controls effective</div><div class="v">${eff}/${cs.length}</div><div class="bar" style="margin-top:8px"><i style="width:${eff/cs.length*100}%;background:var(--ok)"></i><i style="width:${nt/cs.length*100}%;background:var(--amber)"></i><i style="width:${ineff/cs.length*100}%;background:var(--warn)"></i></div><div class="d">${ineff} ineffective · ${nt} not tested</div></div>
  <div class="card kpi"><div class="l">Open issues</div><div class="v" style="color:${lateIss.length?'var(--amber)':'inherit'}">${openIss.length}</div><div class="d">${lateIss.length} past due · ${openIss.filter(i=>i.severity=='High'||i.severity=='Critical').length} high or critical</div></div>
  <div class="card kpi"><div class="l">Requirements compliant</div><div class="v">${req.filter(r=>r.coverage=='Compliant').length}/${req.length}</div><div class="d">${req.filter(r=>r.coverage=='Gap').length} gaps · ${pol.filter(p=>p.review_late).length} policy review(s) overdue</div></div>
 </div>
 <div class="grid g2" style="margin-top:14px">
  <div class="card"><div class="tabs" style="float:right"><button data-hm="inherent" class="${HEATMODE=='inherent'?'on':''}">Inherent</button><button data-hm="residual" class="${HEATMODE=='residual'?'on':''}">Residual</button></div><h2>Risk heat map</h2>${heatmap(HEATMODE)}</div>
  <div class="card" id="myoverdue"><h2>My Overdue Issues</h2><div class="sub">${mineLate.length} open issue(s) owned by ${pname(ME)} past their due date</div><ul class="feed">${mineLate.map(i=>`<li>${pill('Late','p-amb')} ${rlink(i.id)} due ${esc(i.due)}</li>`).join('')||'<li>None</li>'}</ul></div>
  <div class="card"><h2>Compliance coverage by framework</h2>${Object.entries(cov).map(([f,c])=>`<div style="margin:10px 0"><div style="display:flex;justify-content:space-between"><b>${esc(f)}</b><span class="sub" style="margin:0">${c.Compliant}/${c.n} compliant</span></div><div class="cov">${['Compliant','Untested','Deficient','Gap'].map(k=>`<i style="width:${c[k]/c.n*100}%;background:${COVC[k]}" title="${k}: ${c[k]}"></i>`).join('')}</div></div>`).join('')}
   <div class="sub"><span style="color:var(--ok)">■</span> compliant <span style="color:var(--amber)">■</span> untested <span style="color:var(--warn)">■</span> deficient <span style="color:#7a1d17">■</span> gap</div>
   <h3>Needs attention</h3><ul class="feed">
   ${over.map(r=>`<li>${pill('Over appetite','p-bad')} ${rlink(r.id)} (score ${r.residual===''?r.inherent+' inherent':r.residual})</li>`).join('')}
   ${lateIss.map(i=>`<li>${pill('Late','p-amb')} ${rlink(i.id)} due ${esc(i.due)}</li>`).join('')}
   ${proposed.map(r=>`<li>${pill('Proposed','p-vio')} ${esc(r.attr)} on ${rlink(r.entity)} drafted by ${esc(r.source)}</li>`).join('')}
   ${heldNow().filter(h=>!h.reason.startsWith('waits')).length?`<li>${pill(heldNow().filter(h=>!h.reason.startsWith('waits')).length+' held','p-bad')} <a href="#" data-go="exceptions">changes stopped at the gate</a></li>`:''}
   </ul></div>
 </div>`}

/* ---------- lists ---------- */
function table(rows,cols,empty){if(!rows.length)return`<div class="card empty">${empty||'Nothing here.'}</div>`;
 return `<div class="tbl"><table><thead><tr>${cols.map(c=>`<th class="${c[2]||''}">${esc(c[1])}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}">${cols.map(c=>`<td class="${c[2]||''}">${c[3]?c[3](e):esc(e[c[0]])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`}
const match=e=>!Q||Object.values(e).some(v=>typeof v=='string'&&v.toLowerCase().includes(Q.toLowerCase()))||name(e.owner).toLowerCase().includes(Q.toLowerCase());
const search=ph=>`<input class="s" id="q" placeholder="${ph}" value="${esc(Q)}" style="width:260px">`;
function risks(){const v=DATA.views.find(x=>x.id==RV)||DATA.views[0];
 let rs=kind('risk').filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(match);
 if(HEAT){const[m,l,i]=HEAT.split('|');const L=m=='inherent'?'inh_likelihood':'res_likelihood',I=m=='inherent'?'inh_impact':'res_impact';rs=kind('risk').filter(r=>+r[L]==+l&&+r[I]==+i&&r.status!='Closed')}
 rs.sort((a,b)=>a.id.localeCompare(b.id));
 return `<h1>Risk register</h1><p class="sub">Inherent and residual scores are likelihood x impact; ratings and appetite come from app.csv tunables.</p>
 <div class="tabs">${DATA.views.map(x=>`<button data-rv="${x.id}" class="${x.id==RV&&!HEAT?'on':''}">${esc(x.label)}</button>`).join('')}${HEAT?`<button class="on" data-rv="${RV}">Heat cell ${esc(HEAT.split('|').slice(1).join(' x '))} ×</button>`:''}</div>
 <div class="tools">${search('Search risks')}<span class="sp" style="flex:1"></span><input class="s" id="nr_name" placeholder="New risk title" style="width:260px">
  <select class="s" id="nr_cat">${core.allowed('category').map(c=>`<option>${c}</option>`).join('')}</select><button class="btn" id="newrisk" ${disabled()}>Add risk</button></div>
 ${table(rs,[['id','ID','',e=>esc(short(e.id))],['name','Risk'],['category','Category'],['unit','Unit','',e=>esc(name(e.unit))],['owner','Owner','',e=>pname(e.owner)],
  ['inherent','Inherent','n',e=>e.inherent?`${e.inherent} ${pill(e.inh_rating)}`:''],['residual','Residual','n',e=>e.residual!==''?`${e.residual} ${pill(e.res_rating)}`:''],
  ['controls','Controls','n',e=>e.controls+(e.ineffective?` ${pill(e.ineffective+' ineffective','p-bad')}`:'')],['status','Status','',e=>pill(e.status)+(e.over_appetite?' '+pill('Over appetite','p-bad'):'')+(e.review_late?' '+pill('Review late','p-amb'):'')]],'No risks match.')}`}
function controls(){const cs=kind('control').filter(match).filter(c=>!CSCOPE||(CSCOPE=='yes'?c.audit_scope=='Yes':c.audit_scope=='No')).sort((a,b)=>a.id.localeCompare(b.id));
 return `<h1>Control library</h1><p class="sub">Lifecycle status (Draft, Active, Retired) is separate from whether the control is in this year's audit scope.</p><div class="tools">${search('Search controls')}<select class="s" id="cscope"><option value="">All scope</option><option value="yes" ${CSCOPE=='yes'?'selected':''}>In audit scope</option><option value="no" ${CSCOPE=='no'?'selected':''}>Out of audit scope</option></select></div>
 ${table(cs,[['id','ID','',e=>esc(short(e.id))],['name','Control'],['control_type','Type'],['automation','Automation'],['frequency','Frequency'],['owner','Owner','',e=>pname(e.owner)],
  ['key_control','Key'],['status','Lifecycle','',e=>pill(e.status)],['audit_scope','In audit scope','',e=>esc(e.audit_scope||'not set')],['effectiveness','Effectiveness','',e=>pill(e.effectiveness)],['open_issues','Open issues','n']])}`}
function testing(){const ts=kind('test').filter(match).sort((a,b)=>a.id.localeCompare(b.id));
 return `<h1>Control testing</h1><p class="sub">Testers must be independent of the control owner; only an audit manager other than the tester signs off.</p><div class="tools">${search('Search tests')}</div>
 ${table(ts,[['id','ID','',e=>esc(short(e.id))],['name','Test'],['control','Control','',e=>esc(name(e.control))],['period','Period'],['tester','Tester','',e=>pname(e.tester)],
  ['result','Result','',e=>pill(e.result)],['exceptions_found','Exceptions','n'],['review_state','Status','',e=>pill(e.review_state)],['issues','Issues','n']])}`}
function issues(){const is=kind('issue').filter(match).sort((a,b)=>a.id.localeCompare(b.id));const dq=kind('issue').filter(i=>i.close_reason=='Asset Decommissioned'&&i.status=='Closed').sort((a,b)=>a.id.localeCompare(b.id));
 return `<h1>Issues &amp; findings</h1><p class="sub">Findings from testing, regulators and self-identification. Closing needs validation by internal audit.</p>
 <div class="tools">${search('Search issues')}<span style="flex:1"></span><input class="s" id="ni_name" placeholder="New issue title" style="width:260px"><select class="s" id="ni_sev">${core.allowed('severity').map(c=>`<option ${c=='Medium'?'selected':''}>${c}</option>`).join('')}</select><button class="btn" id="newissue" ${disabled()}>Raise issue</button></div>
 ${table(is,[['id','ID','',e=>esc(short(e.id))],['name','Issue'],['severity','Severity','',e=>pill(e.severity)],['control','Control','',e=>esc(name(e.control))],['owner','Owner','',e=>pname(e.owner)],
  ['due','Due','',e=>esc(e.due)+(e.late?' '+pill('Late','p-amb'):'')],['age','Age','n'],['status','Status','',e=>pill(e.status)]])}
 <h2>Decommissioned-asset closures for the quarterly risk committee (${dq.length})</h2><p class="sub">Closed without a validation test, with the decommission evidence and the compliance lead's approval. The committee accepts each one or reopens it.</p>
 ${table(dq,[['id','ID','',e=>esc(short(e.id))],['name','Issue'],['decom_evidence','Evidence'],['decom_approver','Approved by','',e=>pname(e.decom_approver)],['closed_on','Closed on','',e=>esc((e._meta&&e._meta.status?e._meta.status.learned_at:'').slice(0,10))],['committee_decision','Committee','',e=>pill(e.committee_decision||'Not yet reviewed')]],'None awaiting review.')}`}
function policies(){const ps=kind('policy').filter(match).sort((a,b)=>a.id.localeCompare(b.id));const n=people().length;
 return `<h1>Policies</h1><p class="sub">Authoring, approval by the Chief compliance officer, periodic review and staff acknowledgement.</p><div class="tools">${search('Search policies')}</div>
 ${table(ps,[['id','ID','',e=>esc(short(e.id))],['name','Policy'],['version','Version'],['author','Author','',e=>pname(e.author)],['approver','Approver','',e=>pname(e.approver)],
  ['review_due','Review due','',e=>esc(e.review_due)+(e.review_late?' '+pill('Overdue','p-bad'):'')],['acks','Acknowledged','n',e=>`${e.acks}/${n}`],['status','Status','',e=>pill(e.status)]])}`}
function pexceptions(){const xs=kind('exception').filter(match).sort((a,b)=>a.id.localeCompare(b.id));
 const act=xs.filter(x=>x.active=='yes'),open=xs.filter(x=>['Draft','Submitted','Owner approved'].includes(x.status)),closed=xs.filter(x=>!act.includes(x)&&!open.includes(x));
 const cols=[['id','ID','',e=>esc(short(e.id))],['name','Exception','',e=>esc(e.name)+(e.extended?' '+pill('Extended','p-amb'):'')],['policy','Policy','',e=>esc(name(out1(e.id,'against')))],['expiry','Expires','',e=>esc(e.expiry)+(e.reminder?' '+pill('Reminder due','p-amb'):'')],
  ['requester','Requester','',e=>pname(e.requester)],['shown_status','Status','',e=>pill(e.shown_status)]];
 const pols=kind('policy').map(p=>`<option value="${p.id}">${esc(short(p.id)+' '+p.name)}</option>`).join('');
 return `<h1>Policy exceptions</h1><p class="sub">Every exception needs a justification and compensating controls, expires within 12 months, and is approved by the policy owner and then the CISO.</p>
 <div class="tools">${search('Search exceptions')}<span style="flex:1"></span><input class="s" id="ex_name" placeholder="Exception title" style="width:220px"><select class="s" id="ex_pol">${pols}</select><input class="s" id="ex_exp" type="date" value="${esc(DATA.today)}"><button class="btn sm" id="newexc" ${disabled()}>New exception</button></div>
 <h2>Active exceptions (${act.length})</h2>${table(act,cols,'No active exceptions.')}
 <h2>Awaiting approval (${open.length})</h2>${table(open,cols,'Nothing awaiting approval.')}
 <h2>Rejected or expired (${closed.length})</h2>${table(closed,cols,'None.')}
 <h2>Extended or overridden exceptions</h2>${table(xs.filter(x=>x.extended),[['name','Exception'],['expiry','Expires'],['board_approver','Approved by'],['board_approved_on','Approved on'],['board_minutes','Minutes'],['conditions','Conditions']],'None.')}`}
function out1(id,k){return out(id,k)[0]||''}
/* T8: controls as they stood on a chosen date: the store as believed at the end of that day (recorded time) */
function asofRows(D){const A=core.stateAt(D+'T23:59Z',ME);
 return Object.values(A.ents).filter(e=>e.kind=='control').sort((a,b)=>a.id.localeCompare(b.id)).map(c=>{
  const tests=(A.incoming[c.id+'|tests']||[]).map(id=>A.ents[id]).filter(t=>t&&t.test_date&&t.test_date<=D&&t.result).sort((a,b)=>b.test_date.localeCompare(a.test_date));
  const issues=(A.incoming[c.id+'|on_control']||[]).map(id=>A.ents[id]).filter(i=>i&&i.status!='Closed');
  return {id:c.id,name:c.name,owner:c.owner,status:c.status,frequency:c.frequency,last_test:tests[0]?tests[0].test_date:'',result:tests[0]?tests[0].result:'',open_issues:issues.length}})}
function asofCsv(rows){const h=['control','name','owner','status','frequency','last_test_date','last_test_result','open_issues'];
 const q=v=>'"'+String(v??'').replace(/"/g,'""')+'"';return[h.join(','),...rows.map(r=>[r.id,r.name,r.owner,r.status,r.frequency,r.last_test,r.result,r.open_issues].map(q).join(','))].join('\n')+'\n'}
function asof(){const D=ASOF||DATA.today,rows=asofRows(D);
 return `<h1>As-of report</h1><p class="sub">Each control as it stood on the date chosen: owner, status, frequency, the last test result on or before that date, and issues open on that date.</p>
 <div class="tools"><label>As of <input class="s" type="date" id="asof_date" value="${esc(D)}"></label><button class="btn sm" id="asof_csv">Export CSV</button></div>
 ${table(rows,[['id','ID','',e=>esc(short(e.id))],['name','Control'],['owner','Owner','',e=>pname(e.owner)],['status','Status','',e=>pill(e.status)],['frequency','Frequency'],
  ['last_test','Last test','',e=>esc(e.last_test)+(e.result?' '+pill(e.result):'')],['open_issues','Open issues','n']],'No controls on that date.')}`}
function controlHistory(id){return DATA.store.filter(r=>r.entity==id).sort((a,b)=>a.id-b.id).map((r,i,all)=>{const prev=all.slice(0,i).reverse().find(p=>p.attr==r.attr);
 return {when:r.learned_at,field:r.attr,old:prev?prev.value:'',new:r.value,by:r.source,approval:r.approval}})}
function compliance(){const rq=kind('requirement').filter(match).sort((a,b)=>a.framework.localeCompare(b.framework)||a.ref.localeCompare(b.ref));
 return `<h1>Compliance</h1><p class="sub">Each requirement is satisfied by mapped controls. Gap = no active control; Deficient = a mapped control is ineffective.</p><div class="tools">${search('Search requirements')}</div>
 ${table(rq,[['framework','Framework'],['ref','Ref'],['name','Requirement'],['controls','Active controls','n'],['effective','Effective','n'],['coverage','Coverage','',e=>pill(e.coverage)]])}`}
function exceptions(){const hs=heldNow();const codes=[...new Set(hs.map(h=>h.code))].sort();const show=hs.filter(h=>!HOLDF||h.code==HOLDF).sort((a,b)=>b.held_at.localeCompare(a.held_at));
 return `<h1>Exceptions &amp; holds</h1><p class="sub">Changes the gate stopped: unknown codes, blanks without meaning, conflicts, and workflow rules from rules.csv. Nothing here reached the store.</p>
 <div class="tabs"><button data-hf="" class="${HOLDF?'':'on'}">All (${hs.length})</button>${codes.map(c=>`<button data-hf="${c}" class="${HOLDF==c?'on':''}">${c} (${hs.filter(h=>h.code==c).length})</button>`).join('')}</div>
 <div class="tbl"><table><thead><tr><th>Held at</th><th>Record</th><th>Field</th><th>Value</th><th>Code</th><th>Why</th><th>Source</th></tr></thead><tbody>
 ${show.map(h=>`<tr><td>${esc(when(h.held_at))}</td><td>${rlink(h.entity)}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(h.reason)}</td><td>${esc(h.source||h.batch)}</td></tr>`).join('')}</tbody></table></div>`}
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!AQ||(r.entity+' '+name(r.entity)+' '+r.attr+' '+r.source+' '+r.value).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">Every stored value with who said it, how they knew, and when it was recorded. ${replayed?`${replayed} page changes replayed through the gate on load.`:'No page changes yet.'}</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter the trail" value="${esc(AQ)}" style="width:280px"><button class="btn ghost" id="export">Export page changes (CSV)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table><thead><tr><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>State</th></tr></thead><tbody>
 ${rows.map(r=>`<tr><td>${esc(when(r.learned_at))}</td><td>${rlink(r.entity)}</td><td>${esc(r.attr)}</td><td>${esc(r.value)}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${pill(r.approval,r.approval=='proposed'?'p-vio':'')}</td><td>${r.superseded_at&&(!T||r.superseded_at<=T)?'archived':'current'}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The workflow and segregation-of-duties rules are rows in pack/rules.csv; the build and this page run the same gate over them.</p>
 <h3>Workflow rules (${DATA.rules.length})</h3><div class="tbl"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Kind</th><th>Requires</th><th>Message</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-vio'):pill('path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div>
 <h3>Dictionary (${DATA.dictionary.length})</h3><div class="tbl"><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc((d.allowed||'').split('|').join(', '))}</td><td>${esc(d.blank_meaning)}</td></tr>`).join('')}</tbody></table></div>
 <h3>Computed fields (${DATA.computed.length})</h3><div class="tbl"><table><thead><tr><th>Kind</th><th>Field</th><th>Expression</th></tr></thead><tbody>
 ${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>`}

/* ---------- record workspace ---------- */
function out(id,k){return (S.outgoing[id]||[]).filter(l=>l.kind==k).map(l=>l.to)}
function inc(id,k){return S.incoming[id+'|'+k]||[]}
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(r.attr)}</b> = ${esc(r.value??'(blank)')} <small>· ${esc(when(r.learned_at))} · ${esc(r.source)} · ${esc(r.origin)}${r.approval=='proposed'?' · proposed':''}</small></div>`}).join('')}
function field(e,a){const d=core.DIC[a]||{};const v=e[a]??'';const m=e._meta&&e._meta[a];const id='f_'+a;let input;
 if(PEOPLE_ATTRS.includes(a))input=`<select class="s" id="${id}" ${disabled()}><option value="">(${esc(d.blank_meaning||'none')})</option>${people().map(p=>`<option value="${p.id}" ${p.id==v?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}</select>`;
 else if(d.type=='code')input=`<select class="s" id="${id}" ${disabled()}><option value="">${d.blank_meaning?'('+esc(d.blank_meaning)+')':''}</option>${core.allowed(a).map(o=>`<option ${o==v?'selected':''}>${esc(o)}</option>`).join('')}</select>`;
 else if(LONG.includes(a))input=`<textarea class="s" id="${id}" rows="2" ${disabled()}>${esc(v)}</textarea>`;
 else input=`<input class="s" id="${id}" value="${esc(v)}" ${d.type=='date'?'type="date"':d.type=='integer'?'type="number" min="0"':''} ${disabled()}>`;
 const prop=m&&m.approval=='proposed'?`<span class="prop">proposed by ${esc(m.source)} <button class="btn sm ghost" data-a="accept" data-attr="${a}" ${disabled()}>Accept</button></span>`:'';
 return `<label class="${LONG.includes(a)||a=='name'?'wide':''}">${esc((d.meaning||a).replace(' (a person entity id)',''))} ${prop}${input}</label>`}
function transitions(e){if(!e.status)return[];const ts=DATA.rules.filter(r=>r.attr=='status'&&r.mode!='guard'&&r.from==e.status).map(r=>r.to);
 return[...new Set(ts)].filter(to=>DATA.rules.some(r=>r.attr=='status'&&r.from==e.status&&r.to==to&&r.mode!='guard'&&(!r.requires||!/kind ==/.test(r.requires)||ev(X(r.requires),e,S))))}
function links(e){const L=[];const list=(t,ids)=>L.push(`<h3>${t}</h3>`+(ids.length?`<ul class="feed">${ids.map(i=>`<li>${rlink(i)} ${pill(S.ents[i]?.status)} ${pill(S.ents[i]?.effectiveness||S.ents[i]?.result||'')}</li>`).join('')}</ul>`:'<div class="sub">None.</div>'));
 if(e.kind=='risk'){list('Mitigating controls',inc(e.id,'mitigates'));const cand=kind('control').filter(c=>!inc(e.id,'mitigates').includes(c.id)&&c.status!='Retired');
  L.push(`<div class="tools"><select class="s" id="linkctl">${cand.map(c=>`<option value="${c.id}">${esc(short(c.id)+' '+c.name)}</option>`).join('')}</select><button class="btn sm" data-a="linkctl" ${disabled()}>Link control</button></div>`)}
 if(e.kind=='control'){L.push(`<h3>History</h3>`+table(controlHistory(e.id).reverse(),[['when','When'],['field','Field'],['old','Old value'],['new','New value'],['by','By'],['approval','Approval']],'No changes recorded.'));list('Mitigates risks',out(e.id,'mitigates'));list('Satisfies requirements',out(e.id,'satisfies'));list('Tests',inc(e.id,'tests'));list('Issues',inc(e.id,'on_control'));
  if(e.status!='Retired')L.push(`<div class="tools"><button class="btn sm" data-a="plantest" ${disabled()}>Plan a test</button></div>`)}
 if(e.kind=='test'){list('Control tested',out(e.id,'tests'));list('Issues raised',inc(e.id,'raised_by'));
  L.push(`<div class="tools"><input class="s" id="ri_name" placeholder="Finding title"><select class="s" id="ri_sev">${core.allowed('severity').map(c=>`<option ${c=='Medium'?'selected':''}>${c}</option>`).join('')}</select><button class="btn sm" data-a="raise" ${disabled()}>Raise issue</button></div>`)}
 if(e.kind=='issue'){list('Control',out(e.id,'on_control'));list('Raised by test',out(e.id,'raised_by'))}
 if(e.kind=='requirement'){list('Mapped controls',inc(e.id,'satisfies'))}
 if(e.kind=='policy'){const acks=inc(e.id,'acknowledges');L.push(`<h3>Acknowledgements (${acks.length}/${people().length})</h3><div class="sub">${acks.map(pname).join(', ')||'None yet.'}</div>
  <div class="tools"><button class="btn sm" data-a="ack" ${disabled()} ${acks.includes(ME)||e.status!='Approved'?'disabled':''}>I have read and accept this policy</button></div>`)}
 return L.join('')}
function summary(e){if(e.kind=='risk')return `<dl><dt>Inherent</dt><dd>${e.inherent||'-'} ${pill(e.inh_rating)}</dd><dt>Residual</dt><dd>${e.residual===''?'-':e.residual} ${pill(e.res_rating)}</dd><dt>Appetite</dt><dd>${esc(APP.appetite)} ${e.over_appetite?pill('Over','p-bad'):''}</dd><dt>Unit</dt><dd>${esc(name(e.unit))}</dd><dt>Controls</dt><dd>${e.active_controls} active, ${e.ineffective} ineffective</dd></dl>`;
 if(e.kind=='control')return `<dl><dt>Effectiveness</dt><dd>${pill(e.effectiveness)||'-'}</dd><dt>Tests passed / failed</dt><dd>${e.passed} / ${e.failed}</dd><dt>Open issues</dt><dd>${e.open_issues}</dd></dl>`;
 if(e.kind=='test')return `<dl><dt>Control owner</dt><dd>${pname(e.control_owner)}</dd><dt>Reviewer</dt><dd>${pname(e.reviewer)||'-'}</dd><dt>Issues raised</dt><dd>${e.issues}</dd></dl>`;
 if(e.kind=='issue')return `<dl><dt>Opened</dt><dd>${esc(e.opened)}</dd><dt>Age</dt><dd>${esc(e.age)} days</dd><dt>Validator</dt><dd>${pname(e.validator)||'-'}</dd><dt>Late</dt><dd>${e.late?pill('Late','p-amb'):'no'}</dd></dl>`;
 if(e.kind=='policy')return `<dl><dt>Approver</dt><dd>${pname(e.approver)||'-'}</dd><dt>Review</dt><dd>${esc(e.review_due)} ${e.review_late?pill('Overdue','p-bad'):''}</dd></dl>`;
 if(e.kind=='requirement')return `<dl><dt>Coverage</dt><dd>${pill(e.coverage)}</dd><dt>Active / effective controls</dt><dd>${e.controls} / ${e.effective}</dd></dl>`;return''}
function ws(id){const e=S.ents[id];if(!e)return`<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><h1>Not in the store at this time</h1></div>`;
 const flow=FLOW[e.kind]||[];const ci=flow.indexOf(e.status);
 const hs=DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits'));
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><small class="sub">${esc(e.kind)} · ${esc(short(id))}</small><h1>${esc(e.name)}</h1>
 <div>${pill(e.status)} ${isLive()?'':pill('Read-only: viewing the past','p-amb')}</div>
 ${flow.length?`<div class="steps">${flow.map((s,i)=>`<div class="${i<ci?'done':''} ${i==ci?'cur':''}">${esc(s)}</div>`).join('')}</div>`:''}
 <div class="tools" style="margin:8px 0 0">${transitions(e).map(to=>`<button class="btn ${['Closed','Retired','Draft','In progress','Remediating','Assessed','Open'].includes(to)&&ci>flow.indexOf(to)?'ghost':''}" data-a="status" data-to="${esc(to)}" ${disabled()}>${esc(e.status)} → ${esc(to)}</button>`).join('')}</div>
 ${VERDICT?`<div class="verdict ${VERDICT.ok?'ok':'bad'}" id="verdict">${esc(VERDICT.msg)}</div>`:''}</div>
 <div class="wsbody"><div><div class="card"><h2>Details</h2><div class="fields">${(FIELDS[e.kind]||['name']).map(a=>field(e,a)).join('')}</div>
  <div class="tools" style="margin-top:10px"><button class="btn" data-a="save" ${disabled()}>Save changes</button></div></div>
  <div class="card" style="margin-top:14px">${links(e)}</div></div>
 <div><div class="card recbox"><h2>Summary</h2>${summary(e)}</div>
  ${hs.length?`<div class="card" style="margin-top:14px"><h2>Held changes</h2>${hs.map(h=>`<div class="verdict bad">${esc(h.attr)} = ${esc(h.value)}: ${esc(h.reason)} <small>(${esc(when(h.held_at))})</small></div>`).join('')}</div>`:''}
  <div class="card" style="margin-top:14px"><h2>History</h2><div class="hist">${hist(id)}</div></div></div></div>`}
function openWs(id){OPEN=id;VERDICT=null;drawWs()}
function drawWs(){if(!OPEN){$('ws').className='ws';return}$('wsin').innerHTML=ws(OPEN);$('ws').className='ws open'}
function nextId(prefix,pad,start){const ids=Object.keys(S.ents).concat(DATA.holds.map(h=>h.entity)).filter(k=>k.startsWith(prefix)).map(k=>parseInt(k.slice(prefix.length).replace(/\D/g,''))||0);
 return prefix+String(Math.max(start,...ids)+1).padStart(pad,'0')}
function edgeRows(from,k,to){const id='edge:'+short(from)+'-'+k+'-'+short(to);return[['from',from],['kind',k],['to',to],['rule','linked on the page by '+name(ME)]].map(([attr,value])=>({entity:id,attr,value}))}
function wsAction(a,btn){const id=OPEN,e=S.ents[id];const v=x=>($(x)?.value??'').trim();
 if(a=='close'){OPEN=null;VERDICT=null;drawWs();return}
 if(a=='save'){const rows=(FIELDS[e.kind]||[]).filter(f=>$('f_'+f)&&v('f_'+f)!==String(e[f]??'')).map(f=>({entity:id,attr:f,value:v('f_'+f)}));
  if(e.kind=='test'){const res=v('f_result')||e.result,tdate=v('f_test_date')||e.test_date||DATA.today;
   const iss=inc(id,'raised_by');   // T2: a test recorded as Fail raises its issue automatically, owned by the control owner
   if(res=='Fail'&&!iss.length){const iid=nextId('issue:I-',3,100),co=S.ents[e.control]||{},due=new Date(tdate+'T00:00:00Z');due.setUTCDate(due.getUTCDate()+30);
    rows.push({entity:iid,attr:'kind',value:'issue'},{entity:iid,attr:'name',value:v('f_finding')||e.finding||'Ineffective test: '+e.name},{entity:iid,attr:'severity',value:'Medium'},
     {entity:iid,attr:'owner',value:co.owner||''},{entity:iid,attr:'opened',value:tdate},{entity:iid,attr:'due',value:due.toISOString().slice(0,10)},{entity:iid,attr:'status',value:'Open'},
     ...edgeRows(iid,'raised_by',id),...(e.control?edgeRows(iid,'on_control',e.control):[]));
    }
   else if(e.result=='Fail'&&res=='Pass'&&iss.length)   // T2: corrected to Effective: keep the issue open, flag it for compliance
    iss.forEach(i=>rows.push({entity:i,attr:'compliance_review',value:'Linked test corrected to Pass on '+DATA.today}));}
  if(!rows.length){VERDICT={ok:true,msg:'Nothing changed'};drawWs();return}act(rows,'Saved '+rows.map(r=>r.attr).join(', '));return}
 if(a=='status'){const to=btn.dataset.to;const rows=[{entity:id,attr:'status',value:to}];const decom=e.kind=='issue'&&to=='Closed'&&(v('f_close_reason')||e.close_reason)=='Asset Decommissioned';   // T12: closed without a validation test, approved by the compliance lead
  const st=decom?'decom_approver':(STAMP[e.kind]||{})[to];if(st)rows.push({entity:id,attr:st,value:ME});
  if(e.kind=='test'&&to=='In progress'&&!e.tester)rows.push({entity:id,attr:'tester',value:ME});
  if(e.kind=='test'&&to=='Reviewed')rows.push({entity:id,attr:'reviewed_on',value:DATA.today});   // T10: sign-off date
  if(e.kind=='policy'&&to=='Draft'&&e.status=='Approved'){const p=String(e.version||'1.0').split('.');rows.push({entity:id,attr:'version',value:p[0]+'.'+((+p[1]||0)+1)})}
  act(rows,'Moved to '+to);return}
 if(a=='accept'){const f=btn.dataset.attr;act([{entity:id,attr:f,value:e[f]}],'Accepted the drafted '+f);return}
 if(a=='linkctl'){const c=v('linkctl');if(c)act(edgeRows(c,'mitigates',id),'Linked '+short(c));return}
 if(a=='ack'){act(edgeRows(ME,'acknowledges',id),'Acknowledged '+e.name);return}
 if(a=='plantest'){const tid=nextId('test:T',2,0);act([{entity:tid,attr:'kind',value:'test'},{entity:tid,attr:'name',value:'Test of '+short(id)+' (Q4 2026)'},{entity:tid,attr:'period',value:'Q4 2026'},{entity:tid,attr:'status',value:'Planned'},...edgeRows(tid,'tests',id)],'Planned '+short(tid));return}
 if(a=='raise'){const iid=nextId('issue:I-',3,100);const t=v('ri_name')||'Exception found in '+e.name;
  act([{entity:iid,attr:'kind',value:'issue'},{entity:iid,attr:'name',value:t},{entity:iid,attr:'severity',value:v('ri_sev')},{entity:iid,attr:'opened',value:DATA.today},{entity:iid,attr:'status',value:'Open'},
   ...edgeRows(iid,'raised_by',id),...(e.control?edgeRows(iid,'on_control',e.control):[])],'Raised '+short(iid));return}}
$('main').addEventListener('change',e=>{if(e.target.id=='asof_date'){ASOF=e.target.value;render()}if(e.target.id=='cscope'){CSCOPE=e.target.value;render()}});
$('main').addEventListener('click',e=>{if(e.target.id=='asof_csv'){const b=new Blob([asofCsv(asofRows(ASOF||DATA.today))],{type:'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='controls-as-of-'+(ASOF||DATA.today)+'.csv';a.click()}});
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs();return}const r=e.target.closest('[data-r]');if(r){e.preventDefault();openWs(r.dataset.r);return}
 const b=e.target.closest('[data-a]');if(b&&!b.disabled)wsAction(b.dataset.a,b)});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});

/* ---------- render and wiring ---------- */
const VIEWS={dashboard,risks,controls,testing,issues,policies,pexceptions,asof,compliance,exceptions,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function bind(){const q=$('q');if(q)q.oninput=()=>{Q=q.value;const p=q.selectionStart;render();const n=$('q');n.focus();n.setSelectionRange(p,p)};
 const aq=$('aq');if(aq)aq.oninput=()=>{AQ=aq.value;const p=aq.selectionStart;render();const n=$('aq');n.focus();n.setSelectionRange(p,p)}}
$('main').addEventListener('click',e=>{const t=e.target;
 const r=t.closest('[data-r]');if(r){e.preventDefault();openWs(r.dataset.r);return}
 const g=t.closest('[data-go]');if(g){e.preventDefault();go(g.dataset.go);return}
 const hm=t.closest('[data-hm]');if(hm){HEATMODE=hm.dataset.hm;render();return}
 const hc=t.closest('[data-heat]');if(hc){HEAT=hc.dataset.heat;Q='';go('risks');return}
 const rv=t.closest('[data-rv]');if(rv){RV=rv.dataset.rv;HEAT=null;render();return}
 const hf=t.closest('[data-hf]');if(hf){HOLDF=hf.dataset.hf;render();return}
 if(t.id=='newexc'){const n=$('ex_name').value.trim();if(!n){VERDICT={ok:false,msg:'Give the exception a title'};drawWs();return}const id=nextId('exception:E-',3,0);
  const eid='edge:'+short(id)+'-against-'+short($('ex_pol').value);
  const res=act([{entity:id,attr:'kind',value:'exception'},{entity:id,attr:'name',value:n},{entity:id,attr:'requester',value:ME},{entity:id,attr:'expiry',value:$('ex_exp').value},{entity:id,attr:'status',value:'Draft'},
   {entity:eid,attr:'from',value:id},{entity:eid,attr:'kind',value:'against'},{entity:eid,attr:'to',value:$('ex_pol').value},{entity:eid,attr:'rule',value:'linked on the page by '+name(ME)}],'Drafted '+short(id));
  if(res&&res.ok)openWs(id);return}
 if(t.id=='newrisk'){const n=$('nr_name').value.trim();const id=nextId('risk:R',2,0);
  const res=act([{entity:id,attr:'kind',value:'risk'},{entity:id,attr:'name',value:n},{entity:id,attr:'category',value:$('nr_cat').value},{entity:id,attr:'status',value:'Identified'},{entity:id,attr:'owner',value:ME}],'Added '+short(id));
  if(res&&res.ok)openWs(id);return}
 if(t.id=='newissue'){const n=$('ni_name').value.trim();const id=nextId('issue:I-',3,100);
  const res=act([{entity:id,attr:'kind',value:'issue'},{entity:id,attr:'name',value:n},{entity:id,attr:'severity',value:$('ni_sev').value},{entity:id,attr:'opened',value:DATA.today},{entity:id,attr:'status',value:'Open'}],'Raised '+short(id));
  if(res&&res.ok)openWs(id);return}
 if(t.id=='export'){const blob=new Blob([core.exportCsv()],{type:'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='ridgeback-page-changes.csv';a.click();return}
 if(t.id=='reset'){if(window.__noConfirm||confirm('Discard all page changes and return to the built store?')){core.reset();location.reload()}}});
window.grc={core,act,state:()=>S,setMe,setTime,open:openWs,gate:(entity,attr,value)=>core.gate([{entity,attr,value}],ME)};
refresh();
