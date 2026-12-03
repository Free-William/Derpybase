/* Clearpath UM: the prior-authorization screens. All business data and state live in the row store (rowcore.js);
   every change goes through core.commit(), so the dictionary, rules.csv and the kernel's holds decide it.
   Code-only logic is marked CODE-RULE. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'clearpath-um-v1'});
core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('clearpath-me')||'person:mara'}catch(e){return'person:mara'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),QV='open',Q='',SORT={c:'due_at',d:1},OPEN=null,LAST=null,AUDQ='';
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const reqs=()=>kind('request');
const when=t=>t?String(t).replace('T',' ').replace('Z',''):'';
const role=id=>(S.ents[id]||{}).role||'';
const meRole=()=>role(ME);
const nowT=()=>S.now;
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4500)}
/* one door: every user action is one change to the store, gated */
function act(rows,label,{origin='supplied',source}={}){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:source||'Clearpath workstation ('+name(ME)+')',origin,me:ME,label});
 LAST={label,r};
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
const ST_PILL={'Intake':'','Pended':'p-amb','Nurse review':'p-blue','Physician review':'p-vio','Approved':'p-ok','Partially approved':'p-amb','Denied':'p-bad',
 'Withdrawn':'','Dismissed':'','Appeal':'p-vio','Overturned':'p-ok','Upheld':'p-bad'};
const pill=(s,cls)=>s?`<span class="pill ${cls??ST_PILL[s]??''}">${esc(s)}</span>`:'';
const urgPill=u=>u=='Expedited'?pill('Expedited','p-bad'):pill('Standard','');
function hrs(h){if(h===''||h==null)return'';const a=Math.abs(h),d=Math.floor(a/24),x=Math.round(a%24);return(h<0?'-':'')+(d?d+'d ':'')+x+'h'}
function slaPill(e){const s=e.sla;if(s=='overdue')return pill('Overdue '+hrs(-e.hours_left),'p-bad clockpill');if(s=='at risk')return pill(hrs(e.hours_left)+' left','p-amb clockpill');
 if(s=='on time')return pill(hrs(e.hours_left)+' left','p-blue clockpill');if(s=='met')return pill('TAT met','p-ok');if(s=='missed')return pill('TAT missed','p-bad');return''}
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const byRole=r=>people().filter(p=>p.role==r);
const opt=(list,sel,blank)=>(blank!=null?`<option value="">${esc(blank)}</option>`:'')+list.map(p=>`<option value="${esc(p.id)}" ${p.id==sel?'selected':''}>${esc(p.name)}</option>`).join('');
const addDays=(d,n)=>{const t=new Date(Date.parse(d+'T00:00:00Z')+n*864e5);return t.toISOString().slice(0,10)};

/* ---------- header ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.plan_name;
function header(){
 const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').innerHTML=T==null?'':`Viewing the UM desk as it was believed at <b>${esc(when(T))}</b>. Statuses, turnaround clocks and holds are replayed from the store's two clocks; changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('clearpath-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};
$('newreq').onclick=()=>intakeModal();
$('gq').oninput=e=>{Q=e.target.value;QV='all';VIEW='queue';render();$('gq').focus()};
document.addEventListener('keydown',e=>{if(/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)){if(e.key=='Escape')e.target.blur();return}
 if(e.key=='/'){e.preventDefault();$('gq').focus()}else if(e.key=='n'){e.preventDefault();intakeModal()}else if(e.key=='Escape'){closeModal();closeWs()}});

/* ---------- nav ---------- */
const NAV=[['dashboard','Dashboard'],['queue','Work queue'],['reports','Turnaround & reports'],['directory','Members & providers'],['exceptions','Exceptions & holds'],['audit','Audit trail'],['rules','Rules & dictionary']];
const heldNow=()=>DATA.holds.filter(h=>!T||h.held_at<=T);
function nav(){const R=reqs();const cnt={queue:R.filter(r=>r.open).length,exceptions:heldNow().filter(h=>!h.reason.startsWith('waits')).length};
 const mine=R.filter(r=>r.open&&(r.nurse==ME||r.physician==ME||r.appeal_reviewer==ME)).length;
 $('nav').innerHTML='<h4>Review</h4>'+NAV.map(([id,l],i)=>(i==4?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='exceptions'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')
 +`<h4>Me</h4><div class="sub" style="padding:0 10px">${esc(name(ME))}<br>${esc(meRole())} · ${mine} open case${mine==1?'':'s'}</div>`}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- dashboard ---------- */
function trend(){return core.times().map(t=>{const c=core.stateAt(t);const r=Object.values(c.ents).filter(e=>e.kind=='request');return{t,o:r.filter(e=>e.open).length,od:r.filter(e=>e.sla=='overdue').length}})}
function lineChart(pts){const W=560,H=180,L=30,B=24,R=10,Tp=10,n=Math.max(1,...pts.map(p=>p.o));const x=i=>L+(W-L-R)*(pts.length<2?.5:i/(pts.length-1)),y=v=>H-B-(H-B-Tp)*v/n;
 const path=k=>pts.map((p,i)=>(i?'L':'M')+x(i).toFixed(1)+','+y(p[k]).toFixed(1)).join('');const cur=T==null?pts.length-1:pts.findIndex(p=>p.t==T);
 return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Open and overdue requests over recorded time">
 ${[0,.5,1].map(f=>`<line x1="${L}" x2="${W-R}" y1="${y(n*f)}" y2="${y(n*f)}" stroke="currentColor" opacity=".12"/><text x="${L-6}" y="${y(n*f)+4}" font-size="10" text-anchor="end" opacity=".6">${Math.round(n*f)}</text>`).join('')}
 <path d="${path('o')}" fill="none" stroke="var(--acc)" stroke-width="2.5"/><path d="${path('od')}" fill="none" stroke="var(--warn)" stroke-width="2" stroke-dasharray="4 3"/>
 ${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.o)}" r="${i==cur?5:2}" fill="var(--acc)"><title>${esc(when(p.t))}: ${p.o} open, ${p.od} overdue</title></circle>`).join('')}
 ${pts.map((p,i)=>i%8==0?`<text x="${x(i)}" y="${H-6}" font-size="10" text-anchor="middle" opacity=".6">${esc(p.t.slice(5,10))}</text>`:'').join('')}</svg>
 <div class="sub" style="margin:4px 0 0"><span style="color:var(--acc)">━</span> open &nbsp; <span style="color:var(--warn)">┅</span> overdue (as of each moment). Each point is recomputed from the rows as they stood then.</div>`}
const QSTAGES=['Intake','Pended','Nurse review','Physician review','Appeal'];
const STC={'Intake':'var(--rule)','Pended':'var(--amber)','Nurse review':'var(--blue)','Physician review':'var(--violet)','Appeal':'var(--warn)'};
function dashboard(){const R=reqs(),open=R.filter(r=>r.open),dec=R.filter(r=>r.decided&&r.sla);
 const od=open.filter(r=>r.sla=='overdue'),risk=open.filter(r=>r.sla=='at risk'),exp=open.filter(r=>r.urgency=='Expedited');
 const met=dec.filter(r=>r.sla=='met').length,adv=R.filter(r=>r.adverse).length,decAll=R.filter(r=>r.decided).length;
 const letters=R.filter(r=>r.letter_due),retro=R.filter(r=>r.retro_term),proposed=DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T));
 const unconf=open.filter(r=>r.crit_unconfirmed>0&&r.status!='Intake');
 const load={};for(const r of open){for(const k of [r.status=='Physician review'?r.physician:r.status=='Appeal'?r.appeal_reviewer:r.nurse]){(load[k||'']??={n:0,od:0,exp:0}).n++;if(r.sla=='overdue')load[k||''].od++;if(r.urgency=='Expedited')load[k||''].exp++}}
 const next=open.filter(r=>r.hours_left!=='').sort((a,b)=>a.hours_left-b.hours_left).slice(0,7);
 return `<h1>UM desk</h1><p class="sub">${esc(APP.plan_name)} · now ${esc(when(nowT()))} · ${R.length} requests on file</p>
 <div class="grid g4">
 <div class="card kpi"><div class="l">Open requests</div><div class="v">${open.length}</div><div class="bar" style="margin-top:8px">${QSTAGES.map(s=>`<i style="width:${open.filter(r=>r.status==s).length/Math.max(1,open.length)*100}%;background:${STC[s]}" title="${s}"></i>`).join('')}</div><div class="d">${QSTAGES.map(s=>`${s} ${open.filter(r=>r.status==s).length}`).join(' · ')}</div></div>
 <div class="card kpi"><div class="l">Overdue / at risk</div><div class="v" style="color:${od.length?'var(--warn)':'inherit'}">${od.length} <span style="font-size:16px;color:var(--amber)">/ ${risk.length}</span></div><div class="d">at risk = under ${esc(APP.at_risk_hours)} h to the decision deadline</div></div>
 <div class="card kpi"><div class="l">Expedited open</div><div class="v">${exp.length}</div><div class="d">${esc(APP['tat_Expedited_Commercial'])} h clock; standard ${esc(APP['tat_Standard_Medicare Advantage'])} h (MA, Medicaid) or ${esc(APP['tat_Standard_Commercial'])} h (commercial)</div></div>
 <div class="card kpi"><div class="l">Turnaround met</div><div class="v">${dec.length?Math.round(met/dec.length*100):0}%</div><div class="d">${met}/${dec.length} decided on time · ${decAll?Math.round(adv/decAll*100):0}% adverse</div></div></div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Next decisions due</h2><table><thead><tr><th>Request</th><th>Member</th><th>Service</th><th>Status</th><th>Clock</th></tr></thead><tbody>
 ${next.map(r=>`<tr class="click" data-r="${esc(r.id)}"><td><b>${esc(r.name)}</b> ${r.urgency=='Expedited'?urgPill(r.urgency):''}</td><td>${esc(name(r.member))}</td><td>${esc(name(r.service))}</td><td>${pill(r.status)}</td><td>${slaPill(r)}</td></tr>`).join('')||'<tr><td class="empty" colspan="5">Nothing open.</td></tr>'}</tbody></table>
 <h3>Open caseload over recorded time</h3>${lineChart(trend())}</div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">
 ${od.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('Overdue','p-bad')} <b>${esc(r.name)}</b> ${esc(name(r.service))}, ${hrs(-r.hours_left)} past due</li>`).join('')}
 ${retro.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('Eligibility','p-bad')} <b>${esc(r.name)}</b> was approved, then the eligibility file changed ${esc(name(r.member))} to ${esc(r.eligibility)}</li>`).join('')}
 ${unconf.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('AI unconfirmed','p-vio')} <b>${esc(r.name)}</b>: ${r.crit_unconfirmed} criteria assessments await a clinician</li>`).join('')}
 ${letters.map(r=>`<li data-r="${esc(r.id)}" style="cursor:pointer">${pill('Letter','p-amb')} <b>${esc(r.name)}</b> ${esc(r.status.toLowerCase())}, determination letter not sent</li>`).join('')}
 <li><a href="#exceptions" data-go="exceptions">${heldNow().filter(h=>!h.reason.startsWith('waits')).length} changes held at the gate</a> · ${proposed.length} AI suggestions still proposed</li></ul></div></div>
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>Workload</h2><table><thead><tr><th>Reviewer</th><th>Role</th><th class="n">Open</th><th class="n">Expedited</th><th class="n">Overdue</th></tr></thead><tbody>
 ${Object.entries(load).sort((a,b)=>b[1].n-a[1].n).map(([p,v])=>`<tr><td>${p?esc(name(p)):'<span class="sub">Unassigned</span>'}</td><td>${esc(role(p))}</td><td class="n">${v.n}</td><td class="n">${v.exp||''}</td><td class="n" style="color:var(--warn)">${v.od||''}</td></tr>`).join('')}</tbody></table></div>
 <div class="card"><h2>Recent activity</h2><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&r.entity.startsWith('request:')).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,8).map(r=>`<li data-r="${esc(r.entity)}" style="cursor:pointer"><b>${esc(name(r.entity))}</b> ${esc(r.attr.replace(/_/g,' '))} → ${esc(S.ents[r.value]?name(r.value):r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

/* ---------- work queue ---------- */
const QCOLS=[['name','Request'],['urgency','Urgency'],['member','Member'],['plan','Plan'],['service','Service'],['category','Category'],['status','Status'],['owner','With'],['crit','Criteria'],['due_at','Due'],['sla','Clock']];
const owner=r=>r.status=='Physician review'?r.physician:r.status=='Appeal'?r.appeal_reviewer:r.nurse;
function sortVal(e,c){if(c=='member'||c=='service')return name(e[c]);if(c=='owner')return name(owner(e));if(c=='sla')return e.hours_left===''?1e9:e.hours_left;if(c=='crit')return e.crit_met;return e[c]??''}
function queue(){const v=DATA.views.find(x=>x.id==QV)||DATA.views[0];const q=Q.toLowerCase();
 let rows=reqs().filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(e=>!q||[e.name,name(e.member),(S.ents[e.member]||{}).member_no,name(e.provider),name(e.service),e.service_code,e.auth_no,e.dx_code,e.status].join(' ').toLowerCase().includes(q));
 rows.sort((a,b)=>{const x=sortVal(a,SORT.c),y=sortVal(b,SORT.c);return(typeof x=='number'&&typeof y=='number'?x-y:String(x).localeCompare(String(y)))*SORT.d});
 return `<h1>Work queue</h1><p class="sub">Saved views are rows in views.csv; their filters use the same expression language as the rules.</p>
 <div class="tabs">${DATA.views.map(x=>`<button data-qv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${reqs().filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</span></button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search request, member, member no., provider, service, auth no." value="${esc(Q)}" aria-label="Search requests" style="width:360px"><span class="sub">${rows.length} shown</span><span class="sp" style="flex:1"></span><button class="btn ghost sm" id="csv">Export CSV</button></div>
 <div class="tbl"><table id="qtable"><thead><tr>${QCOLS.map(([c,l])=>`<th data-sort="${c}">${l}${SORT.c==c?(SORT.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}"><td><b>${esc(e.name)}</b>${e.notes?` <span class="sub">✎${e.notes}</span>`:''}</td><td>${urgPill(e.urgency)}</td><td>${esc(name(e.member))}${e.eligibility!='Active'?' '+pill(e.eligibility,'p-bad'):''}</td><td>${esc(e.plan)}</td>
 <td>${esc(name(e.service))}${e.network=='Out of network'?' '+pill('OON','p-amb'):''}</td><td>${esc(e.category)}</td><td>${pill(e.status)}</td><td>${esc(name(owner(e)))}</td>
 <td>${e.crit_total?`${e.crit_met}/${e.crit_total}${e.crit_not_met?' '+pill(e.crit_not_met+' not met','p-bad'):''}`:'<span class="sub">n/a</span>'}</td><td class="sub">${esc(when(e.due_at))}</td><td>${slaPill(e)}</td></tr>`).join('')||`<tr><td colspan="11" class="empty">Nothing in this view.</td></tr>`}</tbody></table></div>`}

/* ---------- case workspace ---------- */
const dis=()=>isLive()?'':'disabled';
function hist(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).map(r=>{const old=r.superseded_at&&(!T||r.superseded_at<=T);
 return `<div class="${old?'old':''}"><b>${esc(r.attr.replace(/_/g,' '))}</b> = ${esc(r.value==null?'(blank: '+(core.DIC[r.attr]?.blank_meaning||'')+')':S.ents[r.value]?name(r.value):r.value)} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval=='proposed'?' · <b>proposed</b>':''} · ${esc(when(r.learned_at))}</span></div>`}).join('')}
const STEPS=['Intake','Nurse review','Physician review','Determination'];
function stepIdx(s){return s=='Intake'?0:s=='Pended'||s=='Nurse review'?1:s=='Physician review'?2:3}
function letter(e){const m=S.ents[e.member]||{},sv=S.ents[e.service]||{},pr=S.ents[e.provider]||{};
 const fav=['Approved','Overturned'].includes(e.status),part=e.status=='Partially approved';
 const head=`${APP.plan_name}\nUtilization Management\n\n${e.letter_sent||DATA.today}\n\nTo: ${m.name||''} (member ${m.member_no||''})\nCc: ${pr.name||''}\nRe: ${e.name}, ${sv.name||''} (${sv.code||''})\n\n`;
 if(fav)return head+`Your request has been APPROVED.\nAuthorization: ${e.auth_no||'(pending)'}\nAuthorized: ${e.units_approved} ${sv.unit_label||'units'}, ${e.auth_from} to ${e.auth_to}.\n\nThis authorization is not a guarantee of payment; benefits and eligibility apply on the date of service.`;
 if(e.status=='Denied'||part||e.status=='Upheld')return head+`${part?`We approved ${e.units_approved} of the ${e.units_requested} ${sv.unit_label||'units'} requested (authorization ${e.auth_no}, ${e.auth_from} to ${e.auth_to}). The rest is DENIED.`:'Your request has been DENIED.'}\nReason (${e.denial_reason}): ${APP['reason_'+e.denial_reason]||''}\nClinical rationale: ${e.decision_rationale}\nCriteria applied: ${sv.criteria_set||'none'}\nReviewed by: ${name(e.decided_by)}, ${role(e.decided_by)}\n\nYou or your provider may appeal within ${APP.appeal_days} days. Your provider may ask for a peer-to-peer discussion with the reviewer.\n(Letter text is an invented template, not regulatory language.)`;
 return head+'No determination yet.'}
function caseView(id){const e=S.ents[id];if(!e)return'<div class="wshead"><button class="x" data-close>×</button>Not found (it may not exist yet at this recorded time).</div>';
 const m=S.ents[e.member]||{},sv=S.ents[e.service]||{},pr=S.ents[e.provider]||{};
 const crits=Object.values(S.ents).filter(c=>c.kind=='crit'&&c.request==id).sort((a,b)=>num(a.seq)-num(b.seq));
 const notes=Object.values(S.ents).filter(n=>n.kind=='note'&&(S.outgoing[n.id]||[]).some(l=>l.kind=='on'&&l.to==id)).sort((a,b)=>(a._meta.body?.learned_at||'').localeCompare(b._meta.body?.learned_at||''));
 const holds=DATA.holds.filter(h=>h.entity==id&&(!T||h.held_at<=T)&&!h.reason.startsWith('waits'));
 const other=reqs().filter(r=>r.member==e.member&&r.id!=id);
 const si=stepIdx(e.status),D=dis(),st=e.status;
 const nurses=byRole('UM nurse'),mds=byRole('Physician reviewer');
 const flags=[];
 if(e.eligibility&&e.eligibility!='Active')flags.push(['bad',`Member eligibility is <b>${esc(e.eligibility)}</b>${e.retro_term?' (changed after this approval: review for retro-termination)':''}.`]);
 if(e.network=='Out of network')flags.push(['',`Out-of-network provider: consider whether an in-network alternative exists.`]);
 if(e.over_max)flags.push(['',`Units requested (${esc(e.units_requested)}) exceed the most one authorization covers (${esc(e.max_units)}).`]);
 if(e.requires_pa=='No')flags.push(['',`This service needs no prior authorization; it can be dismissed at intake.`]);
 if(e.crit_unconfirmed&&crits.length)flags.push(['',`${e.crit_unconfirmed} criteria assessment${e.crit_unconfirmed==1?'':'s'} not yet confirmed by a clinician.`]);
 const fld=(k,l,v)=>`<dt>${l}</dt><dd>${v??esc(e[k])??''}</dd>`;
 const units=`<label>Units<input class="s" id="d_units" type="number" min="0" value="${esc(e.units_approved||e.units_requested||'')}"></label>`;
 const dates=`<label>Auth from<input class="s" id="d_from" type="date" value="${esc(e.auth_from||DATA.today)}"></label><label>Auth to<input class="s" id="d_to" type="date" value="${esc(e.auth_to||addDays(DATA.today,num(APP.auth_days)))}"></label>`;
 const reason=`<label>Reason code<select class="s" id="d_reason"><option value="">none</option>${core.allowed('denial_reason').map(c=>`<option value="${c}" ${e.denial_reason==c?'selected':''}>${c}: ${esc(APP['reason_'+c]||'')}</option>`).join('')}</select></label>`;
 const rat=`<label style="grid-column:1/-1">Rationale<textarea class="s" id="d_rat" rows="2">${esc(e.decision_rationale||'')}</textarea></label>`;
 let actions='';
 if(st=='Intake')actions=`<div class="form"><label>UM nurse<select class="s" id="a_nurse">${opt(nurses,e.nurse||(meRole()=='UM nurse'?ME:''),'choose')}</select></label><button class="btn" data-a="start" ${D}>Start nurse review</button><button class="btn ghost" data-a="dismiss" ${D}>Dismiss (no PA needed)</button></div>`;
 if(st=='Pended')actions=`<div class="form"><label style="grid-column:1/-1">Information received (adds to clinical documents)<input class="s" id="a_docs" placeholder="e.g. signed plan of care"></label><button class="btn" data-a="resume" ${D}>Resume nurse review</button></div>`;
 if(st=='Nurse review')actions=`<h3>Refer to physician</h3><div class="form"><label>Physician reviewer<select class="s" id="a_md">${opt(mds,e.physician,'choose')}</select></label><label style="grid-column:1/-1">Clinical summary<textarea class="s" id="a_sum" rows="2">${esc(e.nurse_summary||'')}</textarea></label><button class="btn ghost" data-a="refer" ${D}>Refer</button></div>
  <h3>Determination</h3><div class="form">${units}${dates}${reason}${rat}<button class="btn" data-a="approve" ${D}>Approve</button><button class="btn danger" data-a="deny" ${D}>Deny</button></div>`;
 if(st=='Physician review')actions=`<div class="form">${units}${dates}${reason}${rat}<button class="btn" data-a="approve" ${D}>Approve</button><button class="btn ghost" data-a="partial" ${D}>Partially approve</button><button class="btn danger" data-a="deny" ${D}>Deny</button><button class="btn ghost" data-a="back" ${D}>Return to nurse</button></div>`;
 if(st=='Denied'||st=='Partially approved')actions=`<div class="form"><label style="grid-column:1/-1">Appeal grounds<input class="s" id="a_appeal" placeholder="e.g. new clinical information"></label><label>Appeal reviewer<select class="s" id="a_ar">${opt(mds,'','choose')}</select></label><button class="btn ghost" data-a="appeal" ${D}>Log appeal</button></div>`;
 if(st=='Appeal')actions=`<p class="sub">Appeal reviewer: <b>${esc(name(e.appeal_reviewer))}</b> · original determination by ${esc(name(e.physician||e.decided_by))}. Deciding stamps you as the appeal reviewer.</p><div class="form">${units}${dates}<button class="btn" data-a="overturn" ${D}>Overturn (approve)</button><button class="btn danger" data-a="uphold" ${D}>Uphold</button></div>`;
 const pend=['Intake','Nurse review','Physician review'].includes(st)?`<details id="pendbox"><summary class="sub" style="cursor:pointer">Pend for information / withdraw</summary><div class="form" style="margin-top:6px"><label style="grid-column:1/-1">Information requested<input class="s" id="a_pend" value="${esc(e.pend_reason||'')}"></label><label>Due<input class="s" type="date" id="a_due" value="${esc(addDays(DATA.today,7))}"></label><button class="btn ghost" data-a="pend" ${D}>Pend</button></div>
  <div class="form" style="margin-top:6px"><label style="grid-column:1/-1">Withdrawal reason<input class="s" id="a_wd"></label><button class="btn danger" data-a="withdraw" ${D}>Withdraw</button></div></details>`:st=='Pended'?`<div class="form" style="margin-top:6px"><label style="grid-column:1/-1">Withdrawal reason<input class="s" id="a_wd"></label><button class="btn danger" data-a="withdraw" ${D}>Withdraw</button></div>`:'';
 const urg=e.open?`<div class="form" style="margin-top:8px">${e.urgency=='Standard'?`<button class="btn ghost sm" data-a="upgrade" ${D}>Make expedited</button>`:`<label style="grid-column:span 2">Downgrade reason<input class="s" id="a_dg"></label><button class="btn ghost sm" data-a="downgrade" ${D}>Make standard</button>`}</div>`:'';
 return `<div class="wshead"><button class="x" data-close aria-label="Close">×</button>
 <h2 style="margin:0">${esc(e.name)} · ${esc(name(e.service))} ${pill(st)} ${urgPill(e.urgency)} ${slaPill(e)}</h2>
 <div class="sub">${esc(name(e.member))} · ${esc(e.plan)} · from ${esc(name(e.provider))} · received ${esc(when(e.received))} via ${esc(e.channel)} · decision due ${esc(when(e.due_at))} (${esc(e.tat_hours)} h)</div>
 <div class="steps">${STEPS.map((s,i)=>`<div class="${i<si||(i==3&&si==3)?'done':''} ${i==si?'cur':''}">${i==3&&si==3?esc(st):s}</div>`).join('')}</div></div>
 <div class="wsbody"><div>
 ${flags.map(([c,t])=>`<div class="flag ${c}">⚠ <span>${t}</span></div>`).join('')}
 <div class="card"><h3 style="margin-top:0">Request</h3><dl class="kv">${fld('dx_code','Diagnosis')}${fld('units_requested','Units requested',esc(e.units_requested)+' '+esc(sv.unit_label||''))}${fld('service_from','Service from')}${fld('clinical_docs','Clinical documents')}
 ${fld('nurse','UM nurse',esc(name(e.nurse))||'<span class="sub">unassigned</span>')}${e.physician?fld('physician','Physician',esc(name(e.physician))):''}${e.nurse_summary?fld('nurse_summary','Nurse summary'):''}${e.pend_reason?fld('pend_reason','Pended for',esc(e.pend_reason)+' (due '+esc(e.info_due)+')'):''}
 ${e.decided_by?fld('decided_by','Decided by',esc(name(e.decided_by))+' · '+esc(when(e.decided_at))):''}${e.auth_no?fld('auth_no','Authorization',esc(e.auth_no)+' · '+esc(e.units_approved)+' '+esc(sv.unit_label||'')+' · '+esc(e.auth_from)+' to '+esc(e.auth_to)):''}${e.denial_reason?fld('denial_reason','Reason',esc(e.denial_reason)+': '+esc(APP['reason_'+e.denial_reason]||'')):''}${e.decision_rationale?fld('decision_rationale','Rationale'):''}${e.appeal_reason?fld('appeal_reason','Appeal'):''}${e.withdraw_reason?fld('withdraw_reason','Withdrawn'):''}</dl></div>
 <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Criteria · ${esc(sv.criteria_set||'none')} <span class="sub">${e.crit_met}/${e.crit_total} met</span>
  ${crits.length&&e.open?`<button class="btn ghost sm" style="float:right" data-a="ai" ${D}>Run criteria assistant</button>`:''}</h3>
 ${crits.map(c=>{const prop=c._meta.met?.approval=='proposed';return `<div class="crit" data-c="${esc(c.id)}"><div>${esc(c.criterion)}<div class="sub">${c.met?(prop?pill('AI suggests '+c.met,'p-vio'):pill(c.met,c.met=='Met'?'p-ok':c.met=='Not met'?'p-bad':'p-amb')):pill('Not assessed')} ${c.confirmed_by?'confirmed by '+esc(name(c.confirmed_by)):''} ${c.evidence?'· '+esc(c.evidence):''}</div></div>
  <div class="seg">${['Met','Not met','Unclear'].map(v=>`<button data-met="${v}" class="${c.met==v&&!prop?'on':''}" ${D}>${v}</button>`).join('')}</div></div>`}).join('')||'<p class="sub">No criteria set applies to this service.</p>'}</div>
 <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Actions <span class="sub">acting as ${esc(name(ME))} (${esc(meRole())})</span></h3>${actions||'<p class="sub">No workflow step from here.</p>'}${pend}${urg}
 ${e.decided?`<div class="form" style="margin-top:8px"><button class="btn ghost sm" data-a="letter" ${D}>${e.letter_sent?'Re-send letter':'Mark letter sent'}</button><span class="sub">${e.letter_sent?'sent '+esc(e.letter_sent):'letter not sent'}</span></div>`:''}
 <div id="verdict">${LAST&&LAST.id==id?verdictHtml(LAST.r):''}</div></div>
 <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Notes (${notes.length})</h3>${notes.map(n=>`<div class="comment"><b>${esc(name(n.author))}</b> ${pill(n.note_type)} <small>${esc(when(n._meta.body?.learned_at))}</small><div>${esc(n.body)}</div></div>`).join('')||'<p class="sub">No notes.</p>'}
 <div class="form"><label>Type<select class="s" id="n_type">${core.allowed('note_type').map(t=>`<option>${t}</option>`).join('')}</select></label><label style="grid-column:span 3">Note<input class="s" id="n_body" placeholder="Add a note"></label><button class="btn ghost" data-a="note" ${D}>Add note</button></div></div>
 ${e.decided?`<div class="card" style="margin-top:12px"><h3 style="margin-top:0">Determination letter (preview)</h3><div class="letter" id="letter">${esc(letter(e))}</div></div>`:''}
 </div><div>
 <div class="card"><h3 style="margin-top:0">Member</h3><dl class="kv"><dt>Name</dt><dd>${esc(m.name)}</dd><dt>Member no.</dt><dd>${esc(m.member_no)}</dd><dt>Plan</dt><dd>${esc(m.plan)}</dd><dt>Eligibility</dt><dd>${pill(m.eligibility,m.eligibility=='Active'?'p-ok':'p-bad')}</dd><dt>Age</dt><dd>${m.age!==''?Math.floor(m.age):''}</dd></dl>
 ${other.length?`<h3>Other requests</h3>${other.map(r=>`<div><a href="#" data-r="${esc(r.id)}">${esc(r.name)}</a> ${esc(name(r.service))} ${pill(r.status)}</div>`).join('')}`:''}</div>
 <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Provider & service</h3><dl class="kv"><dt>Provider</dt><dd>${esc(pr.name)}</dd><dt>Network</dt><dd>${pill(pr.network,pr.network=='In network'?'p-ok':'p-amb')}</dd><dt>Specialty</dt><dd>${esc(pr.specialty)}</dd><dt>Service</dt><dd>${esc(sv.code)} ${esc(sv.name)}</dd><dt>Needs PA</dt><dd>${esc(sv.requires_pa)}</dd><dt>Max units</dt><dd>${esc(sv.max_units||'no limit')}</dd></dl></div>
 ${holds.length?`<div class="card" style="margin-top:12px"><h3 style="margin-top:0">Held at the gate (${holds.length})</h3>${holds.map(h=>`<div class="flag bad"><span><b>${esc(h.code)}</b> ${esc(h.attr)} → ${esc(h.value)}: ${esc(h.reason)} <span class="sub">${esc(when(h.held_at))}</span></span></div>`).join('')}</div>`:''}
 <div class="card" style="margin-top:12px"><h3 style="margin-top:0">History (every value, with source and learned time)</h3><div class="hist">${hist(id)}</div></div></div></div>`}
function verdictHtml(r){if(r.refused.length)return`<div class="verdict bad">Refused: ${esc(r.refused[0])}</div>`;
 if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];return`<div class="verdict bad">Held (${esc(h.code)}): ${esc(h.why)}</div>`}
 return`<div class="verdict ok">Saved at ${esc(when(r.at))} (${r.admitted} value${r.admitted==1?'':'s'})</div>`}
function openWs(id){OPEN=id;WSFOR=null;$('ws').classList.add('open');drawWs()}
function closeWs(){OPEN=null;$('ws').classList.remove('open')}
let WSFOR=null;
function drawWs(){const w=$('wsin'),sc=w.scrollTop,keep={};   // keep what the user typed when the case redraws (e.g. after a hold)
 if(WSFOR==OPEN){w.querySelectorAll('input[id],select[id],textarea[id]').forEach(i=>keep[i.id]=i.value);keep._det=$('pendbox')?.open}
 w.innerHTML=caseView(OPEN);WSFOR=OPEN;if(keep._det&&$('pendbox'))$('pendbox').open=true;delete keep._det;for(const[k,v]of Object.entries(keep)){const i=$(k);if(i&&i.id!='n_body'&&!i.disabled)i.value=v}w.scrollTop=sc}
$('ws').onclick=e=>{if(e.target.id=='ws'||e.target.closest('[data-close]'))return closeWs();const rr=e.target.closest('[data-r]');if(rr){e.preventDefault();return openWs(rr.dataset.r)}
 const mb=e.target.closest('[data-met]');if(mb){const c=mb.closest('[data-c]').dataset.c;return caseAct('met',{c,v:mb.dataset.met})}
 const b=e.target.closest('[data-a]');if(b)caseAct(b.dataset.a)};
const val=id=>($(id)||{}).value??'';
function caseAct(a,x={}){const id=OPEN,e=S.ents[id];const R=(o,label)=>{const rows=Object.entries(o).map(([attr,value])=>({entity:id,attr,value}));const r=act(rows,label);if(r)LAST={id,r};drawWs();return r};
 const nextAuth=()=>'AUTH-26'+String(1+Math.max(0,...reqs().map(r=>num(String(r.auth_no||'').slice(7))))).padStart(4,'0');   // CODE-RULE: authorization number allocation
 const dec=()=>({units_approved:val('d_units'),auth_from:val('d_from'),auth_to:val('d_to'),auth_no:e.auth_no||nextAuth()});
 if(a=='met'){const r=act([{entity:x.c,attr:'met',value:x.v},{entity:x.c,attr:'confirmed_by',value:ME}],'Criterion assessed');if(r)LAST={id,r};return drawWs()}
 if(a=='ai'){   // CODE-RULE (stand-in for an external AI checker): proposes values with origin 'inferred', so they stay proposed
  const docs=String(e.clinical_docs||'').split(';').filter(s=>s.trim()).length;const crits=Object.values(S.ents).filter(c=>c.kind=='crit'&&c.request==id&&!c.confirmed_by);
  if(!crits.length)return toast('Every criterion is already confirmed by a clinician');
  const r=act(crits.flatMap(c=>[{entity:c.id,attr:'met',value:docs>=2||num(c.seq)!=2?'Met':'Unclear'},{entity:c.id,attr:'evidence',value:'auto-extracted from '+docs+' document(s)'}]),'Criteria assistant suggestions',{origin:'inferred',source:'Criteria assistant (AI)'});if(r)LAST={id,r};return drawWs()}
 if(a=='start')return R({nurse:val('a_nurse'),status:'Nurse review'},'Nurse review started');
 if(a=='dismiss')return R({status:'Dismissed',decided_by:ME},'Dismissed: no authorization needed');
 if(a=='resume'){const d=val('a_docs').trim();return R({clinical_docs:d?[e.clinical_docs,d].filter(Boolean).join('; '):e.clinical_docs||'',status:'Nurse review'},'Review resumed')}
 if(a=='refer')return R({physician:val('a_md'),nurse_summary:val('a_sum'),status:'Physician review'},'Referred to physician');
 if(a=='approve')return R({status:'Approved',decided_by:ME,...dec(),decision_rationale:val('d_rat')||'Criteria met'},'Approved');
 if(a=='partial')return R({status:'Partially approved',decided_by:ME,...dec(),denial_reason:val('d_reason'),decision_rationale:val('d_rat')},'Partially approved');
 if(a=='deny')return R({status:'Denied',decided_by:ME,denial_reason:val('d_reason'),decision_rationale:val('d_rat')},'Denied');
 if(a=='back')return R({status:'Nurse review'},'Returned to nurse');
 if(a=='pend')return R({status:'Pended',pend_reason:val('a_pend'),info_due:val('a_due')},'Pended for information');
 if(a=='withdraw')return R({status:'Withdrawn',withdraw_reason:val('a_wd')},'Withdrawn');
 if(a=='appeal')return R({status:'Appeal',appeal_reason:val('a_appeal'),appeal_reviewer:val('a_ar')},'Appeal logged');
 if(a=='overturn')return R({status:'Overturned',appeal_reviewer:ME,units_approved:val('d_units'),auth_from:val('d_from'),auth_to:val('d_to'),auth_no:e.auth_no||nextAuth()},'Appeal overturned');
 if(a=='uphold')return R({status:'Upheld',appeal_reviewer:ME},'Appeal upheld');
 if(a=='upgrade')return R({urgency:'Expedited',urgency_changed_by:ME},'Made expedited');
 if(a=='downgrade')return R({urgency:'Standard',urgency_changed_by:ME,downgrade_reason:val('a_dg')},'Made standard');
 if(a=='letter')return R({letter_sent:DATA.today},'Letter sent');
 if(a=='note'){const body=val('n_body').trim();if(!body)return toast('Write a note first',true);
  const nid='note:'+e.name.toLowerCase()+'-'+Date.now().toString(36);const r=act([{entity:nid,attr:'kind',value:'note'},{entity:nid,attr:'body',value:body},{entity:nid,attr:'author',value:ME},{entity:nid,attr:'note_type',value:val('n_type')},
   ...['from','kind','to','rule'].map((k,i)=>({entity:'edge:'+nid.slice(5),attr:k,value:[nid,'on',id,'note added in Clearpath'][i]}))],'Note added');if(r)LAST={id,r};return drawWs()}}

/* ---------- intake ---------- */
function closeModal(){$('modal').classList.remove('open')}
function intakeModal(){if(!isLive())return toast('Move the clock back to Live to log a request',true);
 const sel=(id,list,lab)=>`<label>${lab}<select class="s" id="${id}"><option value="">choose</option>${list.map(x=>`<option value="${esc(x.id)}">${esc(x.label)}</option>`).join('')}</select></label>`;
 $('modalin').innerHTML=`<h2>New prior authorization request</h2><p class="sub">Logged through the same gate: the dictionary checks every value and rules.csv decides where it may start.</p><div class="form">
 ${sel('i_member',kind('member').sort((a,b)=>a.name.localeCompare(b.name)).map(m=>({id:m.id,label:`${m.name} · ${m.member_no} · ${m.plan}${m.eligibility!='Active'?' ('+m.eligibility+')':''}`})),'Member')}
 ${sel('i_prov',kind('provider').map(p=>({id:p.id,label:`${p.name} (${p.network})`})),'Requesting provider')}
 ${sel('i_svc',kind('service').map(s=>({id:s.id,label:`${s.code} ${s.name}${s.requires_pa=='No'?' (no PA)':''}`})),'Service')}
 <label>Urgency<select class="s" id="i_urg"><option>Standard</option><option>Expedited</option></select></label>
 <label>Channel<select class="s" id="i_ch">${core.allowed('channel').map(c=>`<option>${c}</option>`).join('')}</select></label>
 <label>Units<input class="s" id="i_units" type="number" min="1" value="1"></label><label>Diagnosis code<input class="s" id="i_dx" placeholder="DX-..."></label>
 <label>Service from<input class="s" id="i_from" type="date" value="${addDays(DATA.today,7)}"></label>
 <label style="grid-column:1/-1">Clinical documents<input class="s" id="i_docs" placeholder="e.g. clinic notes; imaging report"></label></div>
 <div id="i_verdict"></div><div class="tools" style="margin-top:12px"><button class="btn" id="i_save">Log request</button><button class="btn ghost" id="i_cancel">Cancel</button></div>`;
 $('modal').classList.add('open');$('i_cancel').onclick=closeModal;
 $('i_save').onclick=()=>{const n=1+Math.max(1000,...reqs().map(r=>num(r.id.split('-')[1])).concat(DATA.holds.map(h=>num((h.entity.match(/^request:pa-(\d+)/)||[])[1]))));   // CODE-RULE: request id allocation
  const rid='pa-'+n,id='request:'+rid,svc=val('i_svc');
  const rows=[['kind','request'],['name',rid.toUpperCase()],['status','Intake'],['urgency',val('i_urg')],['channel',val('i_ch')],['units_requested',val('i_units')],['dx_code',val('i_dx')],['service_from',val('i_from')],['clinical_docs',val('i_docs')],['intake_by',ME]].map(([attr,value])=>({entity:id,attr,value}));
  const edge=(k,to,suffix)=>['from','kind','to','rule'].map((a,i)=>({entity:`edge:${rid}:${suffix}`,attr:a,value:[id,k,to,'logged in Clearpath'][i]}));
  if(!val('i_member')||!val('i_prov')||!svc){$('i_verdict').innerHTML='<div class="verdict bad">Choose a member, provider and service.</div>';return}
  rows.push(...edge('for_member',val('i_member'),'member'),...edge('from_provider',val('i_prov'),'provider'),...edge('for_service',svc,'service'));
  // the service's criteria-set parts are rows (template crits); copy them onto the request
  for(const t of Object.values(S.ents).filter(c=>c.kind=='crit'&&(S.outgoing[c.id]||[]).some(l=>l.kind=='template_for'&&l.to==svc))){const cid=`crit:${rid}-${t.seq}`;
   rows.push({entity:cid,attr:'kind',value:'crit'},{entity:cid,attr:'criterion',value:t.criterion},{entity:cid,attr:'seq',value:t.seq},...['from','kind','to','rule'].map((a,i)=>({entity:`edge:${rid}:c${t.seq}`,attr:a,value:[cid,'checks',id,'copied from the criteria set'][i]})))}
  const r=act(rows,'Request '+rid.toUpperCase()+' logged');if(!r)return;
  if(r.refused.length||r.held.length){$('i_verdict').innerHTML=verdictHtml(r);return}
  closeModal();openWs(id)}}

/* ---------- reports ---------- */
function hbars(rows,max){return rows.map(([l,v,c])=>`<div class="hbar"><span>${esc(l)}</span><div class="bar" style="height:12px"><i style="width:${v/Math.max(1,max)*100}%;background:${c||'var(--acc)'}"></i></div><span class="sub">${v}</span></div>`).join('')}
function reports(){const R=reqs();const dec=R.filter(r=>r.decided);const grp=(f,list)=>Object.entries(list.reduce((a,r)=>{const k=f(r)||'(none)';(a[k]??=[]).push(r);return a},{}));
 const tat=grp(r=>r.plan+' · '+r.urgency,R.filter(r=>r.sla=='met'||r.sla=='missed'));
 const cats=grp(r=>r.category,dec);const reasons=grp(r=>r.denial_reason,R.filter(r=>r.adverse));
 return `<h1>Turnaround & reports</h1><p class="sub">${esc(APP.tat_note)}</p>
 <div class="grid g2"><div class="card"><h2>Turnaround rules (app.csv rows)</h2><table><thead><tr><th>Plan</th><th class="n">Standard</th><th class="n">Expedited</th></tr></thead><tbody>
 ${core.allowed('plan').map(p=>`<tr><td>${esc(p)}</td><td class="n">${esc(APP['tat_Standard_'+p])} h</td><td class="n">${esc(APP['tat_Expedited_'+p])} h</td></tr>`).join('')}</tbody></table>
 <h3>Turnaround compliance (decided)</h3><table><thead><tr><th>Plan · urgency</th><th class="n">Decided</th><th class="n">On time</th><th class="n">%</th></tr></thead><tbody>
 ${tat.map(([k,l])=>{const m=l.filter(r=>r.sla=='met').length;return`<tr><td>${esc(k)}</td><td class="n">${l.length}</td><td class="n">${m}</td><td class="n">${Math.round(m/l.length*100)}%</td></tr>`}).join('')||'<tr><td colspan="4" class="empty">None decided.</td></tr>'}</tbody></table></div>
 <div class="card"><h2>Determinations by category</h2>${cats.map(([k,l])=>`<h3 style="margin:8px 0 2px">${esc(k)}</h3>${hbars([['Approved',l.filter(r=>!r.adverse).length,'var(--ok)'],['Adverse',l.filter(r=>r.adverse).length,'var(--warn)']],Math.max(...cats.map(c=>c[1].length)))}`).join('')}
 <h3>Adverse determinations by reason</h3>${hbars(reasons.map(([k,l])=>[k+' '+(APP['reason_'+k]||''),l.length,'var(--warn)']),Math.max(1,...reasons.map(r=>r[1].length)))}
 <h3>Requests by status</h3>${hbars(core.allowed('status').map(s=>[s,R.filter(r=>r.status==s).length])
 ,R.length)}</div></div>`}

/* ---------- directory ---------- */
function directory(){const ms=kind('member').sort((a,b)=>a.name.localeCompare(b.name)),ps=kind('provider'),ss=kind('service');
 return `<h1>Members, providers & services</h1><p class="sub">Reference rows from the eligibility file, provider directory and UM policy library.</p>
 <div class="grid g2"><div class="card"><h2>Members</h2><div class="tbl"><table><thead><tr><th>Name</th><th>Member no.</th><th>Plan</th><th>Eligibility</th><th class="n">Requests</th></tr></thead><tbody>
 ${ms.map(m=>`<tr><td>${esc(m.name)}</td><td>${esc(m.member_no)}</td><td>${esc(m.plan)}</td><td>${pill(m.eligibility,m.eligibility=='Active'?'p-ok':'p-bad')}</td><td class="n">${m.requests||''}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card"><h2>Providers</h2><table><thead><tr><th>Name</th><th>Specialty</th><th>Network</th></tr></thead><tbody>${ps.map(p=>`<tr><td>${esc(p.name)}</td><td>${esc(p.specialty)}</td><td>${pill(p.network,p.network=='In network'?'p-ok':'p-amb')}</td></tr>`).join('')}</tbody></table>
 <h2 style="margin-top:14px">Services</h2><table><thead><tr><th>Code</th><th>Service</th><th>PA</th><th>Criteria set</th><th class="n">Max</th><th class="n">Requests</th></tr></thead><tbody>${ss.map(s=>`<tr><td>${esc(s.code)}</td><td>${esc(s.name)}</td><td>${esc(s.requires_pa)}</td><td>${esc(s.criteria_set)} <span class="sub">${s.criteria?s.criteria+' parts':''}</span></td><td class="n">${esc(s.max_units)}</td><td class="n">${s.requests||''}</td></tr>`).join('')}</tbody></table></div></div>`}

/* ---------- exceptions ---------- */
function exceptions(){const hs=heldNow();const groups={};for(const h of hs)(groups[h.batch+'|'+h.entity]??=[]).push(h);
 return `<h1>Exceptions & holds</h1><p class="sub">Every change the gate would not store, with its reason. Held values never reach the store; the record of the attempt is kept. A conflict between two sources can be resolved by choosing the value; the rest of the held change is then re-submitted through the gate.</p>
 <div class="tbl"><table id="htable"><thead><tr><th>Held at</th><th>Record</th><th>Code</th><th>Change</th><th>Reason</th><th></th></tr></thead><tbody>
 ${Object.entries(groups).sort((a,b)=>b[1][0].held_at.localeCompare(a[1][0].held_at)).map(([k,l])=>{const main=l.filter(h=>!h.reason.startsWith('waits'));const conf=main.filter(h=>h.code=='HOLD-CONFLICT');
  return `<tr><td class="sub">${esc(when(l[0].held_at))}</td><td>${S.ents[l[0].entity]?`<a href="#" data-r="${esc(l[0].entity)}">${esc(name(l[0].entity))}</a>`:esc(l[0].entity)}</td><td>${[...new Set(main.map(h=>h.code))].map(c=>pill(c,'p-bad')).join(' ')}</td>
  <td>${main.map(h=>`${esc(h.attr)} → <b>${esc(h.value||'(blank)')}</b>`).join('<br>')}${l.length>main.length?`<div class="sub">+${l.length-main.length} values waiting with it</div>`:''}</td><td>${esc(main[0]?.reason||l[0].reason)}</td>
  <td>${conf.length&&!S.ents[l[0].entity]?.kind?`<select class="s" data-pick="${esc(k)}">${conf.map(h=>`<option>${esc(h.value)}</option>`).join('')}</select> <button class="btn sm" data-resolve="${esc(k)}" ${dis()}>Resolve</button>`:''}</td></tr>`}).join('')||'<tr><td colspan="6" class="empty">Nothing held.</td></tr>'}</tbody></table></div>`}
function resolve(k){const l=heldNow().filter(h=>h.batch+'|'+h.entity==k);const pick=document.querySelector(`[data-pick="${CSS.escape(k)}"]`).value;
 const conf=l.find(h=>h.code=='HOLD-CONFLICT').attr;const seen=new Set();const rows=[];
 for(const h of l){if(h.attr==conf||seen.has(h.attr))continue;seen.add(h.attr);rows.push({entity:h.entity,attr:h.attr,value:h.value??''})}
 rows.push({entity:l[0].entity,attr:conf,value:pick});
 // links and criteria from the same intake were admitted already; only the held request values are re-submitted
 act(rows,'Resolved conflict on '+conf+' ('+pick+')')}

/* ---------- audit ---------- */
function audit(){const q=AUDQ.toLowerCase();const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')&&(!q||[r.entity,name(r.entity),r.attr,r.value,r.source].join(' ').toLowerCase().includes(q))).sort((a,b)=>b.id-a.id);
 return `<h1>Audit trail</h1><p class="sub">Every stored value with its source, origin, approval and learned time. Replaced values are archived, never deleted. ${DATA.batches.length} admissions.</p>
 <div class="tools"><input class="s" id="aq" value="${esc(AUDQ)}" placeholder="Filter by record, field, value or source" style="width:320px" aria-label="Filter audit"><span class="sub">${rows.length} rows</span><button class="btn ghost sm" id="exp">Export page changes as rows.csv</button></div>
 <div class="tbl"><table><thead><tr><th>#</th><th>Learned</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>Status</th></tr></thead><tbody>
 ${rows.slice(0,400).map(r=>`<tr><td class="sub">${r.id}</td><td class="sub">${esc(when(r.learned_at))}</td><td>${esc(name(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td>${r.superseded_at&&(!T||r.superseded_at<=T)?'<span class="sub">archived '+esc(when(r.superseded_at))+'</span>':pill('current','p-ok')}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- rules ---------- */
function rules(){return `<h1>Rules & dictionary</h1><p class="sub">The app's business rules are these rows. The page and the build run the same gate over them.</p>
 <div class="card"><h2>Workflow rules (rules.csv)</h2><div class="tbl"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Kind</th><th>Requires</th><th>Message</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-amb'):pill('path','p-blue')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>Dictionary</h2><div class="tbl"><table><thead><tr><th>Field</th><th>Type</th><th>Meaning</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.type)}</td><td>${esc(d.meaning)}</td><td class="sub">${esc(d.allowed)}</td><td class="sub">${esc(d.blank_meaning||'(held)')}</td></tr>`).join('')}</tbody></table></div></div>
 <div class="card"><h2>Computed fields (computed.csv)</h2><div class="tbl"><table><thead><tr><th>Kind</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div></div></div>`}

/* ---------- render ---------- */
const VIEWS={dashboard,queue,reports,directory,exceptions,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='dashboard';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function bind(){const m=$('main');
 m.onclick=e=>{const g=e.target.closest('[data-go]');if(g){e.preventDefault();VIEW=g.dataset.go;return render()}
  const r=e.target.closest('[data-r]');if(r){e.preventDefault();return openWs(r.dataset.r)}
  const qv=e.target.closest('[data-qv]');if(qv){QV=qv.dataset.qv;return render()}
  const s=e.target.closest('th[data-sort]');if(s){SORT=SORT.c==s.dataset.sort?{c:SORT.c,d:-SORT.d}:{c:s.dataset.sort,d:1};return render()}
  const rs=e.target.closest('[data-resolve]');if(rs)return resolve(rs.dataset.resolve);
  if(e.target.id=='csv'){const v=DATA.views.find(x=>x.id==QV);const L=['request,status,urgency,member,plan,service,due_at,sla'].concat(reqs().filter(e=>!v.filter||ev(X(v.filter),e,S)).map(e=>[e.name,e.status,e.urgency,name(e.member),e.plan,name(e.service),e.due_at,e.sla].map(x=>'"'+String(x).replace(/"/g,'""')+'"').join(',')));dl('queue.csv',L.join('\n'))}
  if(e.target.id=='exp')dl('page-rows.csv',core.exportCsv())};
 if($('q'))$('q').oninput=e=>{Q=e.target.value;const p=e.target.selectionStart;render();$('q').focus();$('q').setSelectionRange(p,p)};
 if($('aq'))$('aq').oninput=e=>{AUDQ=e.target.value;render();$('aq').focus()}}
function dl(n,t){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/csv'}));a.download=n;a.click()}
refresh();
window.rowappState=()=>S;window.clearpath={core,act,open:openWs,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()},last:()=>LAST};
