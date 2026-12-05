/* Derpy CRM: the sales screens. Every record lives in the DERPYBase row store (engine/rowcore.js). Every user action
   is one change through core.commit(), so the dictionary, rules.csv and the gate decide whether it lands. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LEGACY_STAGE={Qualification:'Discovery','Needs analysis':'Solution Design'};
{const q=new URLSearchParams(location.search).get('today');if(q&&/^\d{4}-\d\d-\d\d$/.test(q))DATA.today=q}   // demo/test hook: ?today=YYYY-MM-DD sets the app's date
const core=RowCore(DATA,{storageKey:'derpy-crm-v1',authorize:(rows,me,ctx)=>authorizeRows(rows,me,ctx),migrateRow:r=>r.attr=='status'&&LEGACY_STAGE[r.value]?{...r,value:LEGACY_STAGE[r.value]}:r});
core.replay();
const APP=DATA.app;
const STAGES=['Prospecting','Discovery','Solution Design','Proposal','Negotiation','Closed won'];
const ALL_STAGES=[...STAGES,'Closed lost'];
/* T5: stages retired when the 7-stage process came in. History keeps the old names; reports and replayed actions use the new ones. */
const stageOf=o=>LEGACY_STAGE[o.status]||o.status;
const LEAD_NEXT={New:'Working',Working:'Qualified',Qualified:'Converted'};
const STATUS_PILL={'Closed won':'p-ok','Converted':'p-ok','Done':'p-ok','Qualified':'p-ok','Closed lost':'p-bad','Disqualified':'p-bad',
 'Negotiation':'p-amb','Working':'p-amb','Proposal':'p-vio','Needs analysis':'p-blue','Qualification':'p-blue','Discovery':'p-blue','Solution Design':'p-blue','Prospecting':'','New':'','Planned':''};
let ME;try{ME=localStorage.getItem('derpy-crm-me')||'person:mina'}catch(e){ME='person:mina'}
let T=null,S=null,VIEW=(location.hash.slice(1)||'dashboard'),RV={},Q='',DRAWER=null;
const money=v=>{if(v===''||v==null||isNaN(+v))return'';return '$'+Math.round(+v).toLocaleString('en-US')};
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,6);
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k&&canSee(e,ME,S.ents));
const name=id=>{const e=S.ents[id];return e?(e.name||e.subject||id):(id||'')};
const pill=(s,cls)=>s?`<span class="pill ${cls??STATUS_PILL[s]??''}">${esc(s)}</span>`:'';
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
const accounts=()=>kind('account').sort((a,b)=>a.name.localeCompare(b.name));
const isOpenOpp=e=>e.open=='yes';
const passes=(view,e)=>{if(!view.filter)return true;try{return !!ev(X(view.filter),e,S)}catch(err){return false}};

/* ---------- territory access (T4) ----------
   Reps and managers see and edit records in their own territory (the account's region). Sales Ops and the CRO see and edit
   everything. Finance sees Closed won opportunities only, read-only except the fields listed in FIN_ATTRS. The check is made
   when a change is made (authorizeRows, inside core.commit) and when records are listed or opened (canSee). */
const GLOBAL_ROLES=['Sales ops','CRO'];
const FIN_ATTRS=new Set(['booking_entity','fin_review_status','fin_review_by','fin_review_comment','fin_review_date']);
function terr(e,ents){if(!e)return'';
 switch(e.kind){case'discrepancy':return terr(ents[e.dsc_contact],ents);case'exception':return terr(ents[e.exc_account],ents);case'account':return e.region||'';case'contact':case'opp':return terr(ents[e.account],ents);case'quote':return terr(ents[e.opp],ents);
  case'activity':return terr(ents[e.regarding],ents);case'lead':return e.region||(ents[e.owner]||{}).region||'';default:return''}}
function canSee(e,me,ents){const p=ents[me];if(!p||e.kind=='person')return true;
 if(GLOBAL_ROLES.includes(p.role))return true;
 if(p.role=='Legal')return e.kind=='opp'&&e.business_unit=='Public Sector';
 if(p.role=='Finance')return (e.kind=='opp'&&e.status=='Closed won')||e.kind=='exception'||(e.kind=='quote'&&(e.exception||e.fast_by));
 return !!p.region&&terr(e,ents)==p.region}
function authorizeRows(rows,me,ctx){const p=ctx.ents[me];if(!p)return'';
 for(const r of rows){let id=r.entity,attr=r.attr;
  if(id.startsWith('edge:')){if(attr!='to')continue;const t=ctx.ents[r.value];if(t&&!canSee(t,me,ctx.ents))return`You can't link to ${t.name||t.id}: it is outside your territory`;continue}
  const ex=ctx.ents[id];
  if(attr=='exception'&&r.value){const x=ctx.ents[r.value],toRow=rows.find(y=>y.entity=='edge:for:'+id&&y.attr=='to'),opp=ctx.ents[toRow?toRow.value:(ex||{}).opp];
   if(!x||x.kind!='exception'||!opp||x.exc_account!=opp.account)return'That pricing exception does not belong to this quote\'s account'}
  if(!ex){const kr=rows.find(y=>y.entity==id&&y.attr=='kind');if(kr&&kr.value=='exception'&&!['Sales ops','CRO'].includes(p.role))return'Only Sales Operations or the CRO can record a pricing exception';continue}
  if(!canSee(ex,me,ctx.ents))return`${ex.name||ex.subject||id} is outside your territory, so you can't change it`;
  if(p.role=='Finance'&&!FIN_ATTRS.has(attr))return'Finance has read-only access';
  if(p.role=='Legal'&&!attr.startsWith('legal_'))return'Legal reviewers can record a review but not change the deal'}
 for(const r of rows){if(r.attr=='fast_track'&&r.value&&(p.role!='CRO'||!isFastWindow(TODAY())))return'Quarter-end fast-track is only for the CRO, on the last two business days of a quarter';
  if(FIN_ATTRS.has(r.attr)&&r.attr.startsWith('fin_review_')&&p.role!='Finance')return'Only Finance can record the review of a fast-tracked quote'}
 for(const r of rows)if(r.attr=='booking_entity'&&!['Finance','Sales ops'].includes(p.role))return'Only Finance (or Sales Operations) can change the Booking Entity'
 for(const r of rows)if(r.attr.startsWith('legal_')&&p.role!='Legal')return'Only a legal reviewer can record a legal review'
 return''}

/* one door: every user action is one change to the store, gated */
function act(rows,label,source){
 if(T!=null){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:source||'Derpy CRM page ('+name(ME)+')',origin:'supplied',me:ME,label});
 if(r.refused.length)toast('Refused: '+r.refused[0],true);
 else if(r.held.length){const h=r.held.find(x=>!/^waits/.test(x.why))||r.held[0];toast('Held ('+h.code+'): '+h.why,true)}
 else toast(label+' - saved at '+when(r.at));
 refresh();return r}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4200)}
function refresh(){S=core.stateAt(T,ME);render();if(DRAWER)drawer()}
window.crmSetToday=d=>{DATA.today=d;refresh()};window.crmKind=kind;window.crmRefresh=()=>refresh();window.crmState=()=>S;window.crmCore=core;window.crmSetTime=t=>{T=t;refresh()};window.crmTimes=()=>core.times();

/* ---------- header and nav ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.entity_name;
function header(){const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');
 $('banner').innerHTML=T==null?'':`Viewing the pipeline as it was believed at <b>${esc(when(T))}</b>. Changes are disabled until you go back to Live.`;
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('derpy-crm-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
const NAV=[['dashboard','Dashboard'],['opps','Opportunities'],['pipeline','Pipeline as of a date'],['fasttrack','Fast-track review'],['enrich','Enrichment feed'],['regions','Commission and revenue'],['regionreview','Region review'],['quotes','Quotes'],['exceptions','Pricing exceptions'],['accounts','Accounts'],['leads','Leads'],['contacts','Contacts'],['import','Import leads'],['activities','Activities'],['holds','Exceptions & holds'],['audit','Audit trail'],['rules','Rules & fields']];
function nav(){const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const cnt={opps:kind('opp').filter(isOpenOpp).length,leads:kind('lead').filter(l=>l.status!='Converted'&&l.status!='Disqualified').length,
  activities:kind('activity').filter(a=>a.status=='Planned').length,holds:holds.length};
 $('nav').innerHTML='<h4>Sales</h4>'+NAV.map(([id,l],i)=>(NAV[i][0]=='holds'?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${id=='holds'&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- main screens ---------- */
function render(){header();nav();const m=$('main');
 const f={dashboard,opps:()=>screenList('opp'),pipeline:pipelineScreen,regions:regionsScreen,fasttrack:fastScreen,enrich:enrichScreen,regionreview:regionReviewScreen,quotes:()=>screenList('quote'),exceptions:()=>screenList('exception'),accounts:()=>screenList('account'),leads:()=>screenList('lead'),contacts:()=>screenList('contact'),import:importScreen,activities:()=>screenList('activity'),holds,audit,rules}[VIEW]||dashboard;
 m.innerHTML=f()}
function dashboard(){
 const opps=kind('opp'),open=opps.filter(isOpenOpp),won=opps.filter(o=>o.status=='Closed won'),lost=opps.filter(o=>o.status=='Closed lost');
 const sum=(a,k)=>a.reduce((s,x)=>s+num(x[k]),0);const num=v=>isNaN(+v)||v===''?0:+v;
 const closed=won.length+lost.length,rate=closed?Math.round(won.length*100/closed)+'%':'n/a';
 const overdue=opps.filter(o=>o.overdue);const planned=kind('activity').filter(a=>a.status=='Planned').sort((a,b)=>String(a.activity_date).localeCompare(String(b.activity_date)));
 const max=Math.max(1,...ALL_STAGES.map(s=>sum(opps.filter(o=>stageOf(o)==s),'amount')));
 return `<h1>Sales dashboard</h1><p class="sub">${esc(APP.subtitle)}. Figures come from the row store, as believed at ${esc(T?when(T):'now')}.</p>
 <div class="grid g4" style="margin-bottom:14px">
  <div class="card kpi"><div class="l">Open pipeline</div><div class="v">${money(sum(open,'amount'))}</div><div class="l">${open.length} open deals</div></div>
  <div class="card kpi"><div class="l">Weighted forecast</div><div class="v">${money(sum(open,'weighted'))}</div><div class="l">stage probability x amount</div></div>
  <div class="card kpi"><div class="l">Closed won</div><div class="v">${money(sum(won,'amount'))}</div><div class="l">${won.length} deals; win rate ${rate}</div></div>
  <div class="card kpi"><div class="l">Past close date</div><div class="v">${overdue.length}</div><div class="l">open deals to re-date</div></div>
 </div>
 <div class="grid g3">
  <div class="card"><h2>Pipeline by stage</h2><table><thead><tr><th>Stage</th><th class="n">Deals</th><th class="n">Amount</th><th style="width:30%"></th></tr></thead><tbody>
   ${ALL_STAGES.map(s=>{const d=opps.filter(o=>stageOf(o)==s),a=sum(d,'amount');return `<tr><td>${pill(s)}</td><td class="n">${d.length}</td><td class="n">${money(a)}</td><td><div class="bar"><i style="width:${Math.round(a*100/max)}%"></i></div></td></tr>`}).join('')}
  </tbody></table></div>
  <div class="card"><h2>Planned activities</h2>${planned.length?`<ul class="feed">${planned.slice(0,7).map(a=>`<li><b>${esc(a.subject)}</b> ${a.overdue?pill('Overdue','p-bad'):''}<br><small>${esc(a.activity_type)} on ${esc(a.activity_date)} - ${esc(a.regarding_name)}</small></li>`).join('')}</ul>`:'<div class="empty">Nothing planned</div>'}</div>
 </div>
 <div class="card" style="margin-top:14px"><h2>Past close date</h2>${overdue.length?`<table><tbody>${overdue.map(o=>`<tr class="click" data-open="${esc(o.id)}"><td>${esc(o.name)}</td><td>${pill(o.status)}</td><td class="n">${money(o.amount)}</td><td class="n">${esc(o.close_date)}</td><td>${esc(o.owner_name)}</td></tr>`).join('')}</tbody></table>`:'<div class="empty">No open deal is past its close date</div>'}</div>`}

/* a list screen for one kind of record, with the saved views from views.csv */
const COLS={
 opp:[['Opportunity',o=>`<b>${esc(o.name)}</b>`],['Account',o=>esc(o.account_name)],['Stage',o=>pill(o.status)],['Amount','n',o=>money(o.amount)],['Weighted','n',o=>money(o.weighted)],['Close date',o=>esc(o.close_date)],['Owner',o=>esc(o.owner_name)],['',o=>o.overdue?pill('Past close date','p-bad'):'']],
 account:[['Account',a=>`<b>${esc(a.name)}</b>`],['Industry',a=>esc(a.industry)],['Region',a=>esc(a.region)],['Open pipeline','n',a=>money(a.open_pipeline)],['Won','n',a=>money(a.won_value)],['Opps','n',a=>a.opp_count],['Contacts','n',a=>a.contact_count]],
 lead:[['Lead',l=>`<b>${esc(l.name)}</b>`],['Source',l=>esc(l.lead_source)],['Status',l=>pill(l.status)],['Email',l=>esc(l.email)],['Owner',l=>esc(l.owner_name)]],
 contact:[['Contact',c=>`<b>${esc(c.name)}</b>`],['Title',c=>esc(c.title)],['Account',c=>esc(c.account_name)],['Email',c=>esc(c.email)],['Phone',c=>esc(c.phone)],['Mobile',c=>esc(c.mobile)]],
 quote:[['Quote',q=>`<b>${esc(q.name)}</b>`],['Opportunity',q=>esc(q.opp_name)],['Discount','n',q=>q.quote_discount+'%'],['Amount','n',q=>money(q.amount)],['Status',q=>pill(q.status,QPILL[q.status])],['Owner',q=>esc(q.owner_name)],['',q=>q.approval_ok=='no'&&q.level>0?pill('Needs approval','p-amb'):'']],
 exception:[['Account',x=>`<b>${esc(x.account_name)}</b>`],['Limit','n',x=>x.exc_limit+'%'],['Authorised by',x=>esc(x.authoriser_name)],['Authorised on',x=>esc(x.exc_on)],['Expires',x=>esc(x.exc_until)],['State',x=>pill(x.state,x.state=='active'?'p-ok':'p-bad')],['Quotes that used it',x=>quotesUnder(x.id).map(q=>`<a href="#" data-open="${esc(q.id)}">${esc(q.name)}</a> (${esc(q.quote_discount)}%)`).join('<br>')||'none']],
 activity:[['Subject',a=>`<b>${esc(a.subject)}</b>`],['Type',a=>esc(a.activity_type)],['Regarding',a=>esc(a.regarding_name)],['Date',a=>esc(a.activity_date)],['Status',a=>pill(a.status)],['Owner',a=>esc(a.owner_name)],
   ['',a=>(a.status=='Planned'?`<button class="btn sm ghost" data-act="done" data-id="${esc(a.id)}">Mark done</button>`:'')+(a.overdue?' '+pill('Overdue','p-bad'):'')]]};
const QPILL={Draft:'',Sent:'p-blue','Awaiting approval':'p-amb',Approved:'p-ok',Rejected:'p-bad',Accepted:'p-ok',Declined:'p-bad'};
const TODAY=()=>DATA.today;
const KVIEW={opp:'opps',account:'accounts',lead:'leads',contact:'contacts',quote:'quotes',exception:'exceptions',activity:'activities'};
const KNAME={opp:'Opportunities',account:'Accounts',lead:'Leads',contact:'Contacts',quote:'Quotes',exception:'Pricing exceptions',activity:'Activities'};
function screenList(k){
 const views=DATA.views.filter(v=>v.entity_kind==k);const cur=RV[k]||views[0].id;const view=views.find(v=>v.id==cur)||views[0];
 const rows=kind(k).filter(e=>passes(view,e)).filter(e=>!Q||JSON.stringify([e.name,e.subject,e.account_name,e.owner_name]).toLowerCase().includes(Q.toLowerCase())).sort((a,b)=>String(a[view.sort]??'').localeCompare(String(b[view.sort]??'')));
 const cols=COLS[k];
 let extra='';
 if(k=='exception')extra=newExceptionForm();if(k=='opp')extra=newOppForm();if(k=='lead')extra=newLeadForm();
 return `<h1>${KNAME[k]}</h1><p class="sub">${rows.length} shown. Saved view: ${esc(view.label)}.</p>
 <div class="tabs">${views.map(v=>`<button data-rv="${esc(k)}:${esc(v.id)}" class="${v.id==view.id?'on':''}">${esc(v.label)}</button>`).join('')}</div>
 <div class="tools"><input class="s" id="q" placeholder="Search" value="${esc(Q)}"><span class="sp"></span></div>
 ${extra}
 <div class="tbl"><table><thead><tr>${cols.map(c=>`<th class="${c.length==3?'n':''}">${esc(c[0])}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-open="${esc(e.id)}">${cols.map(c=>`<td class="${c.length==3?'n':''}">${c[c.length-1](e)}</td>`).join('')}</tr>`).join('')||`<tr><td colspan="${cols.length}" class="empty">No records in this view</td></tr>`}
 </tbody></table></div>`}
const quotesUnder=id=>kind('quote').filter(q=>q.exception==id);
function newExceptionForm(){const p=people().filter(x=>x.role=='CRO');return `<div class="card" style="margin-bottom:12px"><h2>Record a pricing exception</h2><div class="form">
 <label>Account<select id="ex_acct">${accounts().map(a=>`<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('')}</select></label><label>Discount limit %<input id="ex_limit" value="40"></label>
 <label>Authorised by<select id="ex_by">${p.map(x=>`<option value="${esc(x.id)}">${esc(x.name)} - ${esc(x.role)}</option>`).join('')}</select></label><label>Authorised on<input id="ex_on" type="date" value="${esc(TODAY())}"></label>
 <label>Quotes can be created until<input id="ex_until" type="date"></label><label>Why<input id="ex_note"></label><div><button class="btn" data-act="newexception">Record exception</button></div></div>
 <small class="sub">Only Sales Operations or the CRO can record one. It lifts the Regional VP step up to the limit; the manager still approves.</small></div>`}
/* the exception active for an account on a date, if any (the latest authorised that still covers the date) */
function activeException(acctId,date){return kind('exception').filter(x=>x.exc_account==acctId&&x.exc_until>=date&&(!x.exc_on||x.exc_on<=date)).sort((a,b)=>String(b.exc_on).localeCompare(String(a.exc_on)))[0]}
function newOppForm(){return `<div class="card" style="margin-bottom:12px"><h2>New opportunity</h2><div class="form">
 <label>Name<input id="no_name"></label><label>Account<select id="no_acct">${accounts().map(a=>`<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('')}</select></label>
 <label>Business unit<select id="no_bu">${core.allowed('business_unit').map(x=>`<option>${esc(x)}</option>`).join('')}</select></label><label>Stage<select id="no_stage">${ALL_STAGES.map((st,i)=>`<option ${i?'disabled':''}>${esc(st)}</option>`).join('')}</select></label><label>Amount (USD)<input id="no_amt" inputmode="decimal"></label><label>Close date<input id="no_close" type="date" value="${esc(APP.today)}"></label>
 <div><button class="btn" data-act="newopp">Create opportunity</button></div></div><small class="sub">Starts at Prospecting, owned by the acting person.</small></div>`}
function newLeadForm(){return `<div class="card" style="margin-bottom:12px"><h2>New lead</h2><div class="form">
 <label>Name<input id="nl_name"></label><label>Source<select id="nl_src">${['Web','Referral','Trade show','Outbound','Partner'].map(s=>`<option>${s}</option>`).join('')}</select></label>
 <label>Email<input id="nl_mail"></label><label>Phone<input id="nl_phone"></label><label>Mobile<input id="nl_mobile"></label><label>Title<input id="nl_title"></label><label>Company<input id="nl_company"></label><div><button class="btn" data-act="newlead">Create lead</button></div></div></div>`}

function holds(){const hs=DATA.holds.filter(h=>(!T||h.held_at<=T)&&(!S.ents[h.entity]||canSee(S.ents[h.entity],ME,S.ents)));
 return `<h1>Exceptions and holds</h1><p class="sub">Changes the gate held back. The rest of each batch still landed. ${hs.length} held.</p>
 <div class="tbl"><table><thead><tr><th>Held at</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Why</th></tr></thead><tbody>
 ${hs.map(h=>`<tr><td>${esc(when(h.held_at))}</td><td>${pill(h.code,'p-amb')}</td><td>${esc(name(h.entity))}<br><small>${esc(h.entity)}</small></td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.reason)}</td></tr>`).join('')||'<tr><td colspan="6" class="empty">No holds</td></tr>'}
 </tbody></table></div>`}
function audit(){const bs=DATA.batches.filter(b=>!T||b.learned_at<=T);
 return `<h1>Audit trail</h1><p class="sub">Each batch is one recorded moment. Replaced values are archived, not deleted.</p>
 <div class="tbl"><table><thead><tr><th>Batch</th><th>Recorded</th><th>Source</th><th class="n">Admitted</th><th class="n">Held</th></tr></thead><tbody>
 ${bs.map(b=>`<tr><td>${esc(b.batch)}</td><td>${esc(when(b.learned_at))}</td><td>${esc(b.source||b.label)}</td><td class="n">${b.admitted}</td><td class="n">${b.held}</td></tr>`).join('')}
 </tbody></table></div>`}
function rules(){return `<h1>Rules and fields</h1><p class="sub">Every field is in the dictionary. Every change of status follows a rule. Both are data, in the pack folder.</p>
 <h2>Rules (rules.csv)</h2><div class="tbl" style="margin-bottom:14px"><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Requires</th><th>Message</th></tr></thead><tbody>
 ${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td><code>${esc(r.requires)}</code> ${r.mode=='guard'?pill('guard','p-blue'):''}</td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div>
 <h2>Fields (dictionary.csv)</h2><div class="tbl"><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>
 ${DATA.dictionary.map(d=>`<tr><td>${esc(d.attr)}</td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc(d.allowed)}</td><td>${esc(d.blank_meaning)}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- the record drawer ---------- */
function openDrawer(id){const e=S.ents[id];if(!e||!canSee(e,ME,S.ents)){toast('That record is not available to you (outside your territory or access)',true);return}DRAWER=id;$('ws').classList.add('open');drawer()}
function closeDrawer(){DRAWER=null;$('ws').classList.remove('open')}
function history(id){return DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')).sort((a,b)=>a.learned_at.localeCompare(b.learned_at)||a.id-b.id)}
/* quotes and their approvals (T3): the decision is stored on the quote; a computed 'approval_ok' says whether it still covers the price */
function canDecide(q,step){
 if(step=='mgr')return q.manager_approver==ME&&q.owner!=ME;
 if(step=='vp'){const p=S.ents[ME]||{};return p.role=='Regional VP'&&ME!=q.owner&&ME!=q.mgr_by}
 return false}
const canFast=q=>q.status=='Awaiting approval'&&(S.ents[ME]||{}).role=='CRO'&&isFastWindow(TODAY())&&q.owner!=ME&&q.level>0&&T==null;
function nextStep(q){if(q.status!='Awaiting approval')return null;if(q.mgr_status!='Approved')return'mgr';if(q.level>=2&&q.vp_status!='Approved')return'vp';return null}
function stepRow(who,st,by,cm,dt){return `<tr><td>${who}</td><td>${esc(name(by))||'-'}</td><td>${esc(st)||'-'}</td><td>${esc(cm)||'-'}</td><td>${esc(dt)||'-'}</td></tr>`}
function quoteBody(q,dis){const st=nextStep(q);const mine=st&&canDecide(q,st);const doc=QDOC[q.id];
 return `<dl class="facts"><dt>Opportunity</dt><dd><a href="#" data-open="${esc(q.opp)}">${esc(q.opp_name)}</a></dd><dt>Discount</dt><dd>${esc(q.quote_discount)}%</dd><dt>Deal size</dt><dd>${money(q.amount)}</dd>
  <dt>Rep's reason</dt><dd>${esc(q.quote_reason)||'none given'}</dd><dt>Owner</dt><dd>${esc(q.owner_name)}</dd><dt>Status</dt><dd>${pill(q.status,QPILL[q.status])}</dd>
  <dt>Approval needed</dt><dd>${q.level>0?'yes - sales manager ('+esc(name(q.manager_approver))+')'+(q.level>1?', then a Regional VP':''):'no'}</dd><dt>Approval covers current terms</dt><dd>${esc(q.approval_ok)}</dd>${q.fast_by?`<dt>Approval route</dt><dd><b>Quarter-end fast-track</b> by ${esc(name(q.fast_by))} on ${esc(q.fast_date)} at ${esc(q.fast_at)} ${q.fast_track?'':pill('superseded by a later edit','')}<br><small>Finance review due ${esc(q.fin_review_due)}: ${esc(q.fin_review_status)||'not yet reviewed'} ${esc(q.fin_review_comment)}</small></dd>`:''}${q.exception?`<dt>Pricing exception</dt><dd><b>Special arrangement</b>: up to ${esc(q.exception_limit)}% for ${esc(name(S.ents[q.exception]?.exc_account))}, authorised by ${esc(name(q.exception_by))} on ${esc(q.exception_on)}, quotes can be created until ${esc(q.exception_until)} ${q.exc_ok=='yes'?pill('applies to this quote','p-amb'):pill('not applying (over the limit or expired)','')}</dd>`:''}</dl>
  <h3>Approval</h3><div class="tbl"><table id="q_decision"><thead><tr><th>Step</th><th>Approver</th><th>Decision</th><th>Comment</th><th>Date</th></tr></thead><tbody>
   ${stepRow('Sales manager',q.mgr_status,q.mgr_by,q.mgr_comment,q.mgr_date)}${q.level>1||q.vp_status?stepRow('Regional VP',q.vp_status,q.vp_by,q.vp_comment,q.vp_date):''}${extraSteps(q)}</tbody></table></div>
  ${mine?`<div class="form"><label>Comment<input class="s" id="q_comment"></label><div><button class="btn" data-act="qapprove">Approve (${st=='vp'?'Regional VP':'sales manager'})</button> <button class="btn danger" data-act="qreject">Reject</button></div></div>`:''}
  ${canFast(q)?`<div class="form"><label>Comment<input class="s" id="q_comment"></label><div><button class="btn" data-act="qfast">Approve in one step (CRO, quarter-end fast-track)</button></div></div>`:''}${(S.ents[ME]||{}).role=='CRO'&&q.status=='Awaiting approval'&&!canFast(q)?`<p class="sub">Quarter-end fast-track is available only on the last two business days of a quarter (${esc(fastDays(TODAY()).join(' and '))} for this one). Today the normal manager and VP steps apply.</p>`:''}
  ${st&&!mine?`<p class="sub">Waiting for ${st=='mgr'?esc(name(q.manager_approver)):'a Regional VP'}.</p>`:''}
  <h3>Quote</h3><div class="tools">
   ${['Draft','Rejected','Approved'].includes(q.status)?`<button class="btn" data-act="qsubmit"${dis}>Submit for approval</button>`:''}
   ${['Draft','Approved','Awaiting approval'].includes(q.status)?`<button class="btn" data-act="qsend"${dis}>Mark Sent</button>`:''}
   <button class="btn ghost" data-act="qdoc"${dis}>Generate customer document</button>
   ${q.status=='Sent'?`<button class="btn ghost" data-act="qaccept"${dis}>Customer accepted</button><button class="btn ghost" data-act="qdecline"${dis}>Customer declined</button>`:''}</div>
  ${['Draft','Rejected','Approved','Awaiting approval'].includes(q.status)?`<div class="form"><label>Discount %<input class="s" id="q_disc" value="${esc(q.quote_discount)}"></label><label>Amount (USD)<input class="s" id="q_amt" value="${esc(q.amount)}"></label><label>Reason<input class="s" id="q_reason" value="${esc(q.quote_reason)}"></label><div><button class="btn" data-act="qsave"${dis}>Save price and discount</button></div></div>`:''}
  ${doc?`<pre id="q_doc" class="card" style="white-space:pre-wrap">${esc(doc)}</pre>`:''}`}
function extraSteps(q){return''}
const QDOC={};
function quoteDoc(q){return `QUOTE ${q.name}\nCustomer: ${name(S.ents[q.opp]?.account)}\nOpportunity: ${q.opp_name}\nList amount: ${money(q.amount)}\nDiscount: ${q.quote_discount}%\nIssued: ${TODAY()}`}
function quoteAct(a,q){const id=q.id,v=x=>($(x)||{}).value||'';
 const reset=()=>['fast_track','mgr_status','mgr_by','mgr_comment','mgr_date','vp_status','vp_by','vp_comment','vp_date','approved_discount','approved_amount'].map(k=>({entity:id,attr:k,value:''}));
 if(a=='qsubmit'){return act([...reset(),{entity:id,attr:'status',value:'Awaiting approval'}],'Submitted for approval')}
 if(a=='qsend')return act([{entity:id,attr:'status',value:'Sent'}],'Quote marked Sent');
 if(a=='qaccept')return act([{entity:id,attr:'status',value:'Accepted'}],'Quote accepted by the customer');
 if(a=='qdecline')return act([{entity:id,attr:'status',value:'Declined'}],'Quote declined by the customer');
 if(a=='qdoc'){if(q.approval_ok!='yes'){return toast('This quote needs approval before a customer document can be generated',true)}QDOC[id]=quoteDoc(q);return refresh()}
 if(a=='qsave'){const d=v('q_disc').trim(),m=v('q_amt').trim();const changed=num(d)!=num(q.quote_discount)||num(m)!=num(q.amount);
  const rows=[{entity:id,attr:'quote_discount',value:d||'0'},{entity:id,attr:'quote_reason',value:v('q_reason')}];if(m)rows.push({entity:id,attr:'amount',value:m});
  if(changed&&['Approved','Awaiting approval'].includes(q.status))rows.push(...reset(),{entity:id,attr:'status',value:'Awaiting approval'});
  delete QDOC[id];return act(rows,'Quote saved'+(changed&&q.status=='Approved'?' - needs approval again':''))}
 if(a=='qfast'){if(!canFast(q))return toast('Quarter-end fast-track is only for the CRO on the last two business days of a quarter',true);const now=new Date().toISOString().slice(11,16)+'Z';
  return act([{entity:id,attr:'mgr_status',value:'Approved'},{entity:id,attr:'mgr_by',value:ME},{entity:id,attr:'mgr_comment',value:'Quarter-end fast-track (CRO)'+(v('q_comment')?': '+v('q_comment'):'')},{entity:id,attr:'mgr_date',value:TODAY()},
   {entity:id,attr:'fast_track',value:'Quarter-end fast-track'},{entity:id,attr:'fast_by',value:ME},{entity:id,attr:'fast_date',value:TODAY()},{entity:id,attr:'fast_at',value:now},{entity:id,attr:'fast_discount',value:q.quote_discount},{entity:id,attr:'fast_amount',value:q.amount||'0'},
   {entity:id,attr:'fast_quarter',value:quarterOf(TODAY())},{entity:id,attr:'fin_review_due',value:reviewDue(TODAY())},{entity:id,attr:'approved_discount',value:q.quote_discount},{entity:id,attr:'approved_amount',value:q.amount||'0'},{entity:id,attr:'status',value:'Approved'}],'Approved by quarter-end fast-track')}
 if(a=='qapprove'||a=='qreject'){const step=nextStep(q);if(!step||!canDecide(q,step))return toast('You are not the approver for this step',true);
  const ok=a=='qapprove',P=step=='vp'?'vp':'mgr';const rows=[{entity:id,attr:P+'_status',value:ok?'Approved':'Rejected'},{entity:id,attr:P+'_by',value:ME},{entity:id,attr:P+'_comment',value:v('q_comment')},{entity:id,attr:P+'_date',value:TODAY()}];
  if(ok)rows.push({entity:id,attr:'approved_discount',value:q.quote_discount},{entity:id,attr:'approved_amount',value:q.amount||'0'});
  const last=step=='vp'||q.level<2;if(!ok||last)rows.push({entity:id,attr:'status',value:ok?'Approved':'Rejected'});return act(rows,ok?(last?'Quote approved':'Manager step approved - waiting for the Regional VP'):'Quote rejected')}}
/* everything captured on the lead a record was converted from, so nothing entered on a lead is lost */
const LEAD_FIELDS=[['name','Lead'],['company','Company'],['title','Title'],['email','Email'],['phone','Phone'],['mobile','Mobile'],['lead_source','Lead source'],['country','Country'],['annual_revenue','Annual revenue'],['notes','Notes'],['region','Territory']];
function provenance(e){const rows=FEED_FIELDS.map(f=>[f,curRow(e.id,f)]).filter(x=>x[1]);const open=Object.values(S.ents).filter(d=>d.kind=='discrepancy'&&d.dsc_contact==e.id&&d.dsc_status=='Open');
 return `<h3>Where the values came from</h3><ul class="feed">${rows.map(([f,r])=>`<li>${esc(f)}: <b>${esc(r.value)}</b> <small>${esc(r.source)}, ${esc(when(r.learned_at))}${handEntered(r)?' (typed by hand)':''}</small></li>`).join('')}</ul>${open.length?`<p class="sub">${open.length} enrichment conflict(s) wait for a person to decide: see Enrichment feed.</p>`:''}`}
function leadBlock(e){const l=S.ents[e.converted_from];if(!l)return'';
 return `<h3>Original lead details</h3><dl class="facts">${LEAD_FIELDS.filter(([k])=>l[k]).map(([k,t])=>`<dt>${t}</dt><dd>${esc(k=='annual_revenue'?money(l[k]):l[k])}</dd>`).join('')}</dl><small><a href="#" data-open="${esc(l.id)}">Open the lead</a></small>`}
function drawer(){const e=S.ents[DRAWER];if(!e||!canSee(e,ME,S.ents)){closeDrawer();return}
 const h=history(DRAWER);const ro=T!=null;const dis=ro?' disabled':'';
 let body='';
 if(e.kind=='opp'){
  const idx=STAGES.indexOf(stageOf(e));const open=e.open=='yes';const acts=(S.incoming[e.id+'|about']||[]).map(a=>S.ents[a]).filter(Boolean);
  const people_=people();const ri=regionInfo(e);const canBook=['Finance','Sales ops'].includes((S.ents[ME]||{}).role);
  body=`<div class="stages">${STAGES.map((s,i)=>`<div class="${i<=idx?'done':''} ${i==idx?'cur':''}">${esc(s)}</div>`).join('')}</div>
  <h3>Deal</h3><dl class="facts"><dt>Account</dt><dd>${esc(e.account_name)}</dd><dt>Amount</dt><dd>${money(e.amount)||'not set'}</dd><dt>Probability</dt><dd>${e.probability}% ${e.probability_override!==''&&e.probability_override!=null?'<small>(set by hand)</small>':'<small>(stage default)</small>'}</dd>
  <dt>Weighted</dt><dd>${money(e.weighted)}</dd><dt>Close date</dt><dd>${esc(e.close_date)} ${e.overdue?pill('Past close date','p-bad'):''}</dd><dt>Owner</dt><dd>${esc(e.owner_name)}</dd>
  <dt>Approver</dt><dd>${e.approver?esc(name(e.approver)):'none yet'}</dd><dt>Next step</dt><dd>${esc(e.next_step)}</dd><dt>Sales Territory</dt><dd>${esc(ri.territory)||'-'} <small>(follows the account)</small></dd><dt>Booking Entity</dt><dd id="booking_shown">${esc(ri.booking)||'not set'}</dd>${ri.legacy?`<dt>Old Region value</dt><dd>${esc(ri.legacy)} <small>set by ${esc(ri.setBy)}; treated as ${esc(ri.treated||'unclear: on the review list')}</small></dd>`:''}<dt>Business unit</dt><dd>${esc(e.business_unit||'Commercial')}</dd>${e.business_unit=='Public Sector'?`<dt>Contract award reference</dt><dd>${esc(e.award_ref)||'-'}</dd>`:`<dt>PO number</dt><dd>${esc(e.po_number)||'-'}</dd>`}${e.business_unit=='Public Sector'?`<dt>Legal review</dt><dd id="legal_state">${esc(e.legal_status)||'not reviewed'}${e.legal_by?' by '+esc(name(e.legal_by))+' on '+esc(e.legal_date):''}${e.legal_comment?' - '+esc(e.legal_comment):''}</dd>`:''}<dt>Loss reason</dt><dd>${esc(e.loss_category)||(e.loss_reason?'not categorised (recorded before the reason list)':'-')}${e.competitor?' - '+esc(e.competitor):''}${e.loss_reason?' <small>'+esc(e.loss_reason)+'</small>':''}</dd>${e.reopened_by?`<dt>Reopened</dt><dd>by ${esc(name(e.reopened_by))} on ${esc(e.reopened_on)}</dd>`:''}</dl>${leadBlock(e)}
  <h3>Move the deal</h3><div class="tools">
   ${open&&idx<4?`<button class="btn" data-act="advance"${dis}>Advance to ${esc(STAGES[idx+1])}</button>`:''}
   ${open&&idx==4?`<button class="btn" data-act="won"${dis}>Mark closed won</button>`:''}
   ${open&&idx>0&&idx<=4?`<button class="btn ghost" data-act="back"${dis}>Move back to ${esc(STAGES[idx-1])}</button>`:''}
   ${e.status=='Closed lost'?`<button class="btn ghost" data-act="reopen"${dis}>Reopen as Discovery</button>`:''}${e.status=='Closed won'?`<button class="btn ghost" data-act="reopen"${dis}>Reopen as Negotiation</button>`:''}
   ${open?`<span class="tools"><select id="losscat"><option value="">Loss reason...</option>${core.allowed('loss_category').map(x=>`<option>${esc(x)}</option>`).join('')}</select><input class="s" id="losscomp" placeholder="Competitor (if Competitor)"><input class="s" id="lossr" placeholder="Details (optional)"><button class="btn danger" data-act="lost"${dis}>Mark lost</button></span>`:''}
  </div>
  ${e.business_unit=='Public Sector'?`<h3>Legal review (Public Sector)</h3><p class="sub">The deal cannot move to Proposal until a legal reviewer has approved the tender terms.</p>${(S.ents[ME]||{}).role=='Legal'?`<div class="form"><label>Comment<input class="s" id="lg_comment"></label><div><button class="btn" data-act="legalok"${dis}>Approve</button> <button class="btn danger" data-act="legalno"${dis}>Reject</button></div></div>`:''}`:''}
  <h3>Owner, approver and details</h3><div class="form">
   <label>Owner<select id="f_owner">${people_.map(p=>`<option value="${esc(p.id)}" ${p.id==e.owner?'selected':''}>${esc(p.name)}</option>`).join('')}</select></label>
   <label>Approver<select id="f_appr"><option value="">none</option>${people_.map(p=>`<option value="${esc(p.id)}" ${p.id==e.approver?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}</select></label>
   <label>Amount (USD)<input class="s" id="f_amt" value="${esc(e.amount)}"></label>
   <label>Close date<input class="s" id="f_close" type="date" value="${esc(e.close_date)}"></label>
   <label>Probability % (blank = stage default)<input class="s" id="f_prob" value="${esc(e.probability_override)}"></label>
   <label>Booking Entity (Finance)<input class="s" id="f_book" value="${esc(e.booking_entity)}" ${canBook?'':'disabled'}></label>
   <label>Business unit<select id="f_bu">${core.allowed('business_unit').map(x=>`<option ${x==(e.business_unit||'Commercial')?'selected':''}>${esc(x)}</option>`).join('')}</select></label>
   <label>Customer PO number (commercial)<input class="s" id="f_po" value="${esc(e.po_number)}"></label>
   <label>Contract award reference (Public Sector)<input class="s" id="f_award" value="${esc(e.award_ref)}"></label>
   <label>Next step<input class="s" id="f_next" value="${esc(e.next_step)}"></label>
   <div><button class="btn" data-act="savedeal"${dis}>Save details</button> ${canBook?`<button class="btn ghost" data-act="savebooking"${dis}>Save Booking Entity only</button>`:''}</div></div>
  <h3>Quotes</h3><ul class="feed">${(S.incoming[e.id+'|for']||[]).map(q=>S.ents[q]).filter(Boolean).map(q=>`<li><a href="#" data-open="${esc(q.id)}">${esc(q.name)}</a> ${q.quote_discount}% ${money(q.amount)} ${pill(q.status,QPILL[q.status])}</li>`).join('')||'<li class="empty">None yet</li>'}</ul>
  <div class="form"><label>Discount %<input class="s" id="q_disc" value="0"></label><label>Amount (USD)<input class="s" id="q_amt" value="${esc(e.amount)}"></label><label>Reason for discount<input class="s" id="q_reason"></label>
   <div><button class="btn" data-act="newquote"${dis}>Create quote</button></div></div>
  <h3>Log an activity</h3><div class="form">
   <label>Type<select id="a_type">${['Call','Meeting','Email','Demo','Task'].map(s=>`<option>${s}</option>`).join('')}</select></label>
   <label>Subject<input class="s" id="a_subj"></label><label>Date<input class="s" id="a_date" type="date" value="${esc(APP.today)}"></label>
   <div><button class="btn" data-act="logact"${dis}>Log activity</button></div></div>
  <h3>Activities (${acts.length})</h3><ul class="feed">${acts.map(a=>`<li>${esc(a.subject)} <small>${esc(a.activity_type)} ${esc(a.activity_date)}</small> ${pill(a.status)} ${a.status=='Planned'?`<button class="btn sm ghost" data-act="done" data-id="${esc(a.id)}"${dis}>Mark done</button>`:''}</li>`).join('')||'<li class="empty">None yet</li>'}</ul>`;
 }else if(e.kind=='account'){
  const contacts=(S.incoming[e.id+'|works_at']||[]).map(c=>S.ents[c]).filter(Boolean);
  const opps=(S.incoming[e.id+'|at']||[]).map(c=>S.ents[c]).filter(Boolean);
  body=`<h3>Account</h3><dl class="facts"><dt>Industry</dt><dd>${esc(e.industry)}</dd><dt>Type</dt><dd>${esc(e.type)}</dd><dt>Region</dt><dd>${esc(e.region)}</dd>
  <dt>Annual revenue</dt><dd>${money(e.annual_revenue)||'unknown'}</dd><dt>Employees</dt><dd>${esc(e.employees)}</dd><dt>Website</dt><dd>${esc(e.website)}</dd>
  <dt>Open pipeline</dt><dd>${money(e.open_pipeline)}</dd><dt>Won</dt><dd>${money(e.won_value)}</dd></dl>
  <h3>Territory</h3><div class="form"><label>Territory<select id="f_terr">${core.allowed('region').map(r=>`<option ${r==e.region?'selected':''}>${esc(r)}</option>`).join('')}</select></label><div><button class="btn" data-act="saveacct"${dis}>Save territory</button></div></div>
  <h3>Opportunities</h3><ul class="feed">${opps.map(o=>`<li><a href="#" data-open="${esc(o.id)}">${esc(o.name)}</a> ${pill(o.status)} ${money(o.amount)}</li>`).join('')||'<li class="empty">None</li>'}</ul>
  <h3>Contacts</h3><ul class="feed">${contacts.map(c=>`<li><b>${esc(c.name)}</b> - ${esc(c.title)}<br><small>${esc(c.email)} ${esc(c.phone)} ${esc(c.mobile)}</small></li>`).join('')||'<li class="empty">None</li>'}</ul>`;
 }else if(e.kind=='lead'){
  const nxt=LEAD_NEXT[e.status];
  body=`<dl class="facts"><dt>Source</dt><dd>${esc(e.lead_source)}</dd><dt>Company</dt><dd>${esc(e.company)}</dd><dt>Title</dt><dd>${esc(e.title)}</dd><dt>Email</dt><dd>${esc(e.email)||'none'}</dd><dt>Phone</dt><dd>${esc(e.phone)}</dd><dt>Mobile</dt><dd>${esc(e.mobile)}</dd><dt>Owner</dt><dd>${esc(e.owner_name)}</dd></dl>
  ${e.status=='Converted'&&e.converted_to?`<p class="sub">Converted into <a href="#" data-open="${esc(e.converted_to)}">${esc(name(e.converted_to))}</a>.</p>`:''}
  <h3>Move the lead</h3><div class="tools">
   ${nxt&&e.status!='Qualified'?`<button class="btn" data-act="leadnext"${dis}>Move to ${esc(nxt)}</button>`:''}
   ${e.status!='Disqualified'&&e.status!='Converted'?`<button class="btn danger" data-act="disqualify"${dis}>Disqualify</button>`:''}
   ${e.status=='Disqualified'?`<button class="btn ghost" data-act="reopenlead"${dis}>Reopen as Working</button>`:''}
  </div>
  ${e.status=='Qualified'?`<h3>Convert</h3><div class="form"><label>Account<select id="cv_acct"><option value="">${e.company?'Create "'+esc(e.company)+'"':'Pick an account'}</option>${accounts().map(a=>`<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('')}</select></label>
   <div><button class="btn" data-act="convert"${dis}>Convert to account, contact and opportunity</button></div></div>`:''}`;
 }else if(e.kind=='quote'){body=quoteBody(e,dis);
 }else if(e.kind=='contact'){
  body=`<dl class="facts"><dt>Account</dt><dd>${e.account?`<a href="#" data-open="${esc(e.account)}">${esc(e.account_name)}</a>`:''}</dd><dt>Title</dt><dd>${esc(e.title)}</dd><dt>Email</dt><dd>${esc(e.email)}</dd><dt>Phone</dt><dd>${esc(e.phone)}</dd><dt>Mobile</dt><dd>${esc(e.mobile)}</dd></dl>${provenance(e)}<h3>Edit contact</h3><div class="form"><label>Title<input class="s" id="c_title" value="${esc(e.title)}"></label><label>Phone<input class="s" id="c_phone" value="${esc(e.phone)}"></label><label>Mobile<input class="s" id="c_mobile" value="${esc(e.mobile)}"></label><div><button class="btn" data-act="savecontact"${dis}>Save contact</button></div></div>${leadBlock(e)}`;
 }else if(e.kind=='activity'){
  body=`<dl class="facts"><dt>Type</dt><dd>${esc(e.activity_type)}</dd><dt>Date</dt><dd>${esc(e.activity_date)} ${e.overdue?pill('Overdue','p-bad'):''}</dd><dt>Regarding</dt><dd>${esc(e.regarding_name)}</dd><dt>Owner</dt><dd>${esc(e.owner_name)}</dd><dt>Status</dt><dd>${pill(e.status)}</dd></dl>
  ${e.status=='Planned'?`<div class="tools"><button class="btn" data-act="done" data-id="${esc(e.id)}"${dis}>Mark done</button></div>`:''}`;
 }
 $('wsin').innerHTML=`<div class="wshead"><button class="x" data-act="close" aria-label="Close">&times;</button><div class="sub" style="margin:0">${esc(e.kind)} ${esc(e.id)}</div>
  <h2 style="font-size:20px;margin:4px 0 0">${esc(e.name||e.subject)}</h2>${ro?'<div class="sub" style="margin:6px 0 0;color:var(--amber)">Read-only: viewing the past</div>':''}</div>
  <div class="wsbody">${body}<div><h3>History (archived values stay)</h3><div class="hist">${h.map(r=>`<div class="${r.superseded_at?'old':''}"><b>${esc(r.attr)}</b> = ${esc(r.value)}${r.attr=='status'&&LEGACY_STAGE[r.value]?` <em class="legacy">(retired stage; now called ${esc(LEGACY_STAGE[r.value])})</em>`:''}${/^Stage migration/.test(r.source||'')?' <em class="legacy">(deal moved to the new 7-stage process)</em>':''} <small>${esc(r.source)} - ${esc(when(r.learned_at))}${r.superseded_at?' (replaced)':''}</small></div>`).join('')}</div></div></div>`}

/* convert a qualified lead: account (new or existing), contact, opportunity, all carrying the lead's details, as one change */
function convertLead(l,acctId){
 const person=String(l.name||'').replace(/\s*\(.*\)\s*$/,'');
 if(!acctId&&!l.company)return toast('This lead has no company; pick an existing account to convert into',true);
 const rows=[];let acct=acctId;
 if(!acct){acct=newId('account');rows.push({entity:acct,attr:'kind',value:'account'},{entity:acct,attr:'name',value:l.company},{entity:acct,attr:'type',value:'Prospect'});
  const reg=l.region||(S.ents[l.owner]||{}).region||(S.ents[ME]||{}).region;if(reg)rows.push({entity:acct,attr:'region',value:reg});if(l.country)rows.push({entity:acct,attr:'country',value:l.country});if(l.annual_revenue)rows.push({entity:acct,attr:'annual_revenue',value:l.annual_revenue})}
 const c=newId('contact'),o=newId('opp');
 rows.push({entity:c,attr:'kind',value:'contact'},{entity:c,attr:'name',value:person},{entity:c,attr:'converted_from',value:l.id});
 for(const k of['title','email','phone','mobile','country','notes'])if(l[k])rows.push({entity:c,attr:k,value:l[k]});
 rows.push(...edgeRows('edge:works_at:'+c,c,'works_at',acct));
 rows.push({entity:o,attr:'kind',value:'opp'},{entity:o,attr:'name',value:(l.company||name(acct))+' - '+person},{entity:o,attr:'status',value:'Prospecting'},{entity:o,attr:'close_date',value:APP.today},
  {entity:o,attr:'owner',value:l.owner||ME},{entity:o,attr:'converted_from',value:l.id},...edgeRows('edge:at:'+o,o,'at',acct));
 if(l.lead_source)rows.push({entity:o,attr:'lead_source',value:l.lead_source});
 rows.push({entity:l.id,attr:'converted_to',value:o},{entity:l.id,attr:'status',value:'Converted'});
 return act(rows,'Lead converted')}

/* ---------- enrichment feed (T13): the feed never silently overwrites what a person typed ---------- */
const FEED_FIELDS=['title','phone','mobile'];
const handEntered=row=>!!row&&/^Derpy CRM page/.test(row.source||'');
const curRow=(id,a)=>DATA.store.find(x=>x.entity==id&&x.attr==a&&!x.superseded_at);
const FEED_SRC=l=>'Marketing enrichment feed ('+(l||'unnamed file')+')';
let FEED_REPORT=null,FEED_TEXT='';
function loadFeed(text,label){
 const out={loaded:[],agreed:[],conflicts:[],unmatched:[],skipped:[]};const rows=parseCsv(text);const src=FEED_SRC(label);
 const byEmail=new Map();for(const c of Object.values(S.ents))if(c.kind=='contact'&&c.email)byEmail.set(c.email.toLowerCase(),c);
 const dscs=Object.values(S.ents).filter(e=>e.kind=='discrepancy');const wr=[];
 for(const r of rows){const em=(r.email||'').toLowerCase();const c=byEmail.get(em);if(!c){out.unmatched.push({line:r.line,email:r.email,why:'no contact has this email'});continue}
  for(const f of FEED_FIELDS){const v=(r[f]||'').trim();if(!v)continue;const cur=c[f]||'';
   if(cur===v){out.agreed.push({line:r.line,contact:c.name,field:f,value:v});continue}
   const row=cur?curRow(c.id,f):null;
   if(cur&&handEntered(row)){
    const same=dscs.find(d=>d.dsc_contact==c.id&&d.dsc_field==f&&d.dsc_feed==v);
    if(same){out.skipped.push({line:r.line,contact:c.name,field:f,why:same.dsc_status=='Open'?'already on the conflict list':'a person already decided to '+(same.dsc_choice=='Kept'?'keep the rep\'s value':'use the feed')});continue}
    const id=newId('discrepancy');
    wr.push(...[['kind','discrepancy'],['dsc_contact',c.id],['dsc_field',f],['dsc_stored',cur],['dsc_stored_source',row.source],['dsc_stored_at',row.learned_at],['dsc_feed',v],['dsc_feed_source',src],['dsc_status','Open']].map(([a,x])=>({entity:id,attr:a,value:x})));
    out.conflicts.push({line:r.line,contact:c.name,field:f,stored:cur,feed:v});continue}
   wr.push({entity:c.id,attr:f,value:v});out.loaded.push({line:r.line,contact:c.name,field:f,value:v,was:cur})}}
 if(wr.length){const res=act(wr,'Enrichment feed loaded',src);if(res&&(res.refused.length||res.held.length)){out.error=(res.refused[0]||res.held[0].why);out.loaded=[];out.conflicts=[]}}
 return out}
window.crmLoadFeed=(t,l)=>{FEED_TEXT=t;FEED_REPORT=loadFeed(t,l);render();return FEED_REPORT};
function resolveConflict(id,choice){const d=S.ents[id];if(!d||d.dsc_status!='Open')return;
 const rows=[{entity:id,attr:'dsc_status',value:'Resolved'},{entity:id,attr:'dsc_choice',value:choice},{entity:id,attr:'dsc_by',value:ME},{entity:id,attr:'dsc_on',value:TODAY()}];
 if(choice=='Feed')rows.push({entity:d.dsc_contact,attr:d.dsc_field,value:d.dsc_feed});
 return act(rows,choice=='Feed'?'Feed value used':"Rep's value kept",choice=='Feed'?d.dsc_feed_source+', accepted by '+name(ME):undefined)}
function enrichScreen(){const rep=FEED_REPORT;const ds=Object.values(S.ents).filter(e=>e.kind=='discrepancy'&&canSee(e,ME,S.ents)).sort((a,b)=>String(a.dsc_status).localeCompare(String(b.dsc_status)));
 const t=(h,rows,f)=>`<div class="tbl" style="margin-bottom:12px"><table><thead><tr>${h.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(f).join('')||`<tr><td colspan="${h.length}" class="empty">None</td></tr>`}</tbody></table></div>`;
 return `<h1>Enrichment feed</h1><p class="sub">Load the weekly marketing file (email, title, phone, mobile). A value that agrees, or fills a field nobody typed by hand, loads. A value that disagrees with something a person typed is not applied and not thrown away: it waits below for a person to decide.</p>
 <div class="card" style="margin-bottom:12px"><div class="form"><label>Feed name<input id="fd_name" value="weekly ${esc(TODAY())}"></label></div><textarea id="fd_text" rows="6" style="width:100%;font-family:monospace" placeholder="email,title,phone">${esc(FEED_TEXT)}</textarea>
 <div class="tools" style="margin-top:8px"><button class="btn" data-act="loadfeed">Load feed</button></div></div>
 ${rep?`<p class="sub" id="fd_sum">${rep.loaded.length} values loaded, ${rep.agreed.length} already agreed, ${rep.conflicts.length} new conflicts for a person, ${rep.skipped.length} skipped, ${rep.unmatched.length} rows with no matching contact.${rep.error?' Error: '+esc(rep.error):''}</p>`:''}
 <h2>Conflicts for a person to resolve</h2><div class="tbl"><table id="conflicts"><thead><tr><th>Contact</th><th>Field</th><th>In the CRM</th><th>From the feed</th><th>Status</th><th></th></tr></thead><tbody>
 ${ds.map(d=>`<tr><td>${esc(d.contact_name)}</td><td>${esc(d.dsc_field)}</td><td><b>${esc(d.dsc_stored)}</b><br><small>${esc(d.dsc_stored_source)}, ${esc(when(d.dsc_stored_at))}</small></td><td><b>${esc(d.dsc_feed)}</b><br><small>${esc(d.dsc_feed_source)}</small></td>
  <td>${d.dsc_status=='Open'?pill('Open','p-amb'):pill('Resolved: '+(d.dsc_choice=='Kept'?"rep's value kept":'feed value used'),'p-ok')}${d.dsc_by?`<br><small>${esc(d.decider_name)}, ${esc(d.dsc_on)}</small>`:''}</td>
  <td>${d.dsc_status=='Open'?`<button class="btn sm" data-act="dscKeep" data-id="${esc(d.id)}">Keep the CRM value</button> <button class="btn sm ghost" data-act="dscFeed" data-id="${esc(d.id)}">Use the feed value</button>`:''}</td></tr>`).join('')||'<tr><td colspan="6" class="empty">No conflicts</td></tr>'}</tbody></table></div>
 ${rep?`<h2>Not matched</h2>${t(['Row','Email','Why'],rep.unmatched,x=>`<tr><td>${x.line}</td><td>${esc(x.email)}</td><td>${esc(x.why)}</td></tr>`)}`:''}`}

/* ---------- quarter-end fast-track (T12) ---------- */
const isoDate=d=>d.toISOString().slice(0,10);
const isBizDay=(d,hol)=>{const w=d.getUTCDay();return w!=0&&w!=6&&!hol.includes(isoDate(d))};
const holidays=()=>String(APP.holidays||'').split(/[;|\s]+/).filter(Boolean);
function quarterEnd(date){const y=+date.slice(0,4),q=Math.ceil(+date.slice(5,7)/3);return new Date(Date.UTC(y,q*3,0))}   // day 0 of the next quarter's first month
function fastDays(date){const hol=holidays();let d=quarterEnd(date);const out=[];while(out.length<2){if(isBizDay(d,hol))out.push(isoDate(d));d=new Date(d.getTime()-864e5)}return out}
const isFastWindow=date=>fastDays(date).includes(date);
function addBizDays(d,n){const hol=holidays();let x=new Date(d.getTime());while(n>0){x=new Date(x.getTime()+864e5);if(isBizDay(x,hol))n--}return isoDate(x)}
const reviewDue=date=>addBizDays(quarterEnd(date),10);
window.crmFastWindow=isFastWindow;
const fastQuotes=()=>Object.values(S.ents).filter(e=>e.kind=='quote'&&e.fast_by&&canSee(e,ME,S.ents));
function fastScreen(){const qs=fastQuotes().sort((a,b)=>String(a.fin_review_due).localeCompare(String(b.fin_review_due)));const isFin=(S.ents[ME]||{}).role=='Finance';
 const row=q=>`<tr><td><a href="#" data-open="${esc(q.id)}">${esc(q.name)}</a></td><td>${esc(q.fast_quarter)}</td><td class="n">${esc(q.fast_discount)}%</td><td class="n">${money(q.fast_amount)}</td><td>${esc(q.fast_date)}</td><td>${esc(q.fin_review_due)}${!q.fin_review_status&&q.fin_review_due<TODAY()?' '+pill('overdue','p-bad'):''}</td>
  <td>${q.fin_review_status?pill(q.fin_review_status,q.fin_review_status=='Accepted'?'p-ok':'p-amb')+' '+esc(name(q.fin_review_by))+' '+esc(q.fin_review_date)+' '+esc(q.fin_review_comment):(isFin?`<input class="s" id="fr_c_${esc(q.id)}" placeholder="Comment"> <button class="btn sm" data-act="frok" data-id="${esc(q.id)}">Accepted</button> <button class="btn sm danger" data-act="frq" data-id="${esc(q.id)}">Queried</button>`:'awaiting Finance')}</td></tr>`;
 const byQ={};for(const q of qs)(byQ[q.fast_quarter]??=[]).push(q);
 return `<h1>Quarter-end fast-track review</h1><p class="sub">Quotes the CRO approved in one step on the last two business days of a quarter. Finance reviews each within 10 business days after quarter-end and marks it Accepted or Queried.</p>
 <h2>Finance review list</h2><div class="tbl" style="margin-bottom:14px"><table id="fast_list"><thead><tr><th>Quote</th><th>Quarter</th><th class="n">Discount</th><th class="n">Amount</th><th>CRO approved</th><th>Review due</th><th>Finance review</th></tr></thead><tbody>${qs.filter(q=>!q.fin_review_status).map(row).join('')||'<tr><td colspan="7" class="empty">Nothing awaiting review</td></tr>'}</tbody></table></div>
 <h2>Report by quarter</h2>${Object.keys(byQ).sort().map(k=>`<h3>${esc(k)}</h3><div class="tbl" style="margin-bottom:10px"><table class="fast_report"><thead><tr><th>Quote</th><th>Quarter</th><th class="n">Discount</th><th class="n">Amount</th><th>CRO approved</th><th>Review due</th><th>Finance review</th></tr></thead><tbody>${byQ[k].map(row).join('')}</tbody></table></div>`).join('')||'<div class="empty">No fast-tracked quotes</div>'}`}

function finReview(a,id){const c=($('fr_c_'+id)||{}).value||'';if(a=='frq'&&!c.trim())return toast('Say what you are querying',true);return act([{entity:id,attr:'fin_review_status',value:a=='frok'?'Accepted':'Queried'},{entity:id,attr:'fin_review_by',value:ME},{entity:id,attr:'fin_review_date',value:TODAY()},...(c.trim()?[{entity:id,attr:'fin_review_comment',value:c.trim()}]:[])],a=='frok'?'Fast-track accepted':'Fast-track queried')}

/* ---------- Sales Territory and Booking Entity (T11) ----------
   Sales Territory is derived from the account's territory and is never typed. Booking Entity is typed by Finance.
   The retired single 'Region' field (opp_region) is kept as it was, with its history. Each old value is sorted by who last set it:
   Finance -> Booking Entity, Sales Ops -> Sales Territory, anyone else or an unclear value -> the review list. */
const TERRITORIES=['North America','EMEA','APAC'];
function regionInfo(o){
 const rows=DATA.store.filter(r=>r.entity==o.id&&r.attr=='opp_region').sort((a,b)=>a.id-b.id);
 const out={territory:o.sales_territory||'',booking:o.booking_entity||'',legacy:'',review:'',treated:'',history:rows};
 if(!rows.length)return out;
 const cur=rows.find(r=>!r.superseded_at)||rows[rows.length-1];out.legacy=cur.value||'';
 const m=/\(([^)]+)\)\s*$/.exec(cur.source||'');const who=m&&Object.values(S.ents).find(e=>e.kind=='person'&&e.name==m[1]);out.setBy=who?`${who.name} (${who.role})`:(cur.source||'unknown');out.setOn=cur.learned_at;
 if(who&&who.role=='Finance'){if(TERRITORIES.includes(out.legacy))out.review=`Finance entered '${out.legacy}', which is a sales territory, not a booking country`;else{out.treated='booking entity';if(!out.booking)out.booking=out.legacy}}
 else if(who&&who.role=='Sales ops'){if(!TERRITORIES.includes(out.legacy))out.review=`Sales Ops entered '${out.legacy}', which is not a sales territory`;else{out.treated='sales territory';if(out.territory&&out.territory!=out.legacy)out.review=`Sales Ops set ${out.legacy} but the account is in ${out.territory}`}}
 else out.review=who?`last set by ${who.name} (${who.role}), who is neither Finance nor Sales Ops`:`last set by '${cur.source||'unknown'}', so the field's intent is unknown`;
 return out}
window.crmRegionInfo=id=>regionInfo(S.ents[id]);
const allOpps=()=>Object.values(S.ents).filter(e=>e.kind=='opp');
function regionReviewScreen(){const rows=(['Sales ops','Finance'].includes((S.ents[ME]||{}).role)?allOpps():kind('opp')).map(o=>({o,i:regionInfo(o)})).filter(x=>x.i.review);
 return `<h1>Region review</h1><p class="sub">Opportunities whose old Region value could not be placed with confidence. Sales Ops decides the Sales Territory (it follows the account); Finance enters the Booking Entity on the deal.</p>
 <div class="tbl"><table id="review_list"><thead><tr><th>Opportunity</th><th>Account</th><th>Old Region value</th><th>Set by</th><th>Why it needs a person</th></tr></thead><tbody>
 ${rows.map(({o,i})=>`<tr class="click" data-open="${esc(o.id)}"><td><b>${esc(o.name)}</b></td><td>${esc(o.account_name)}</td><td>${esc(i.legacy)}</td><td>${esc(i.setBy)}</td><td>${esc(i.review)}</td></tr>`).join('')||'<tr><td colspan="5" class="empty">Nothing to review</td></tr>'}</tbody></table></div>`}
function regionsScreen(){const won=kind('opp').filter(o=>o.status=='Closed won');
 const grp=f=>{const g={};for(const o of won){const k=f(o)||'(not set)';(g[k]??={n:0,a:0});g[k].n++;g[k].a+=num(o.amount)}return Object.entries(g).sort()};
 const tb=(id,rows)=>`<div class="tbl" style="margin-bottom:14px"><table id="${id}"><thead><tr><th>Group</th><th class="n">Won deals</th><th class="n">Amount</th></tr></thead><tbody>${rows.map(([k,v])=>`<tr><td>${esc(k)}</td><td class="n">${v.n}</td><td class="n">${money(v.a)}</td></tr>`).join('')||'<tr><td colspan="3" class="empty">No won deals</td></tr>'}</tbody></table></div>`;
 return `<h1>Commission and revenue</h1><p class="sub">The same Closed won deals, grouped two ways. A deal can sit under a different value in each.</p>
 <h2>Commission report: by Sales Territory</h2>${tb('commission',grp(o=>regionInfo(o).territory))}
 <h2>Revenue report: by Booking Entity</h2>${tb('revenue',grp(o=>regionInfo(o).booking))}
 <h2>Deals</h2><div class="tbl"><table><thead><tr><th>Opportunity</th><th>Sales Territory</th><th>Booking Entity</th><th class="n">Amount</th></tr></thead><tbody>${won.map(o=>{const i=regionInfo(o);return `<tr><td>${esc(o.name)}</td><td>${esc(i.territory)}</td><td>${esc(i.booking)||'(not set)'}</td><td class="n">${money(o.amount)}</td></tr>`}).join('')}</tbody></table></div>`}

/* ---------- pipeline as of a date (T8): the store is bitemporal, so any past date is rebuilt from what was recorded by the end of that day ---------- */
const eod=d=>d+'T23:59Z';
const quarterOf=d=>{const y=+d.slice(0,4),m=+d.slice(5,7);return y+'-Q'+Math.ceil(m/3)};
const addDays=(d,n)=>new Date(Date.parse(d+'T00:00:00Z')+n*864e5).toISOString().slice(0,10);
function pipelineAt(date){const live=date>=TODAY();const ctx=core.stateAt(live?null:eod(date),ME);
 return Object.values(ctx.ents).filter(e=>e.kind=='opp'&&canSee(e,ME,ctx.ents)).map(o=>({id:o.id,name:o.name,account:o.account_name,territory:terr(o,ctx.ents)||'Unassigned',stageRecorded:o.status,stage:stageOf(o),amount:num(o.amount),close:o.close_date||'',owner:o.owner_name}))}
function pipelineReport(asof,cmp,openOnly){const A=pipelineAt(asof).filter(o=>!openOnly||!/^Closed/.test(o.stage));const B=pipelineAt(cmp).filter(o=>!openOnly||!/^Closed/.test(o.stage));
 const groups={};for(const o of A){const k=o.territory+'|'+o.stage;(groups[k]??={territory:o.territory,stage:o.stage,count:0,amount:0});groups[k].count++;groups[k].amount+=o.amount}
 const rows=Object.values(groups).sort((a,b)=>a.territory.localeCompare(b.territory)||ALL_STAGES.indexOf(a.stage)-ALL_STAGES.indexOf(b.stage));
 const q=quarterOf(asof),inQ=d=>d&&quarterOf(d)==q;const bm=Object.fromEntries(B.map(o=>[o.id,o]));const moved=[];
 for(const a of A){const b=bm[a.id];if(!b)continue;const why=[];
  if(inQ(a.close)&&b.close&&!inQ(b.close))why.push(`close date moved out of ${q}`);if(inQ(a.close)&&!b.close)why.push('close date removed');
  if(b.amount<a.amount)why.push('amount dropped by '+money(a.amount-b.amount));
  if(why.length)moved.push({a,b,why:why.join('; ')})}
 return{asof,cmp,quarter:q,list:A,groups:rows,total:{count:A.length,amount:A.reduce((s,o)=>s+o.amount,0)},moved}}
window.crmPipeline=pipelineReport;
let RP={asof:null,cmp:null,openOnly:false};
function pipelineScreen(){const asof=RP.asof||addDays(TODAY(),-1),cmp=RP.cmp||TODAY();const r=pipelineReport(asof,cmp,RP.openOnly);
 const t=(h,rows,f)=>`<div class="tbl" style="margin-bottom:12px"><table><thead><tr>${h.map(x=>`<th class="${/^(Deals|Amount)/.test(x)?'n':''}">${x}</th>`).join('')}</tr></thead><tbody>${rows.map(f).join('')||`<tr><td colspan="${h.length}" class="empty">None</td></tr>`}</tbody></table></div>`;
 return `<h1>Pipeline as of a date</h1><p class="sub">Rebuilt from what the CRM had recorded by the end of the chosen day: the amounts, stages, close dates and territories as they stood then. Compare with another date to see what slipped.</p>
 <div class="card" style="margin-bottom:12px"><div class="form"><label>As of<input type="date" id="rp_asof" value="${esc(asof)}"></label><label>Compare with<input type="date" id="rp_cmp" value="${esc(cmp)}"></label>
 <label><input type="checkbox" id="rp_open" ${RP.openOnly?'checked':''}> Open pipeline only</label><div><button class="btn" data-act="runreport">Run report</button></div></div></div>
 <h2 id="rp_title">Pipeline as of ${esc(asof)}: ${r.total.count} deals, ${money(r.total.amount)}</h2>
 ${t(['Territory','Stage','Deals','Amount'],r.groups,g=>`<tr><td>${esc(g.territory)}</td><td>${pill(g.stage)}</td><td class="n">${g.count}</td><td class="n">${money(g.amount)}</td></tr>`)}
 <h2>Deals in this figure</h2>${t(['Opportunity','Account','Territory','Stage (as recorded)','Amount','Close date','Owner'],r.list.sort((a,b)=>a.territory.localeCompare(b.territory)||a.name.localeCompare(b.name)),o=>`<tr><td>${esc(o.name)}</td><td>${esc(o.account)}</td><td>${esc(o.territory)}</td><td>${esc(o.stageRecorded)}</td><td class="n">${money(o.amount)}</td><td>${esc(o.close)}</td><td>${esc(o.owner)}</td></tr>`)}
 <h2 id="rp_cmp_title">What slipped between ${esc(asof)} and ${esc(cmp)} (quarter ${esc(r.quarter)})</h2>
 ${t(['Opportunity','Territory','Close date then','Close date now','Amount then','Amount now','Why'],r.moved,m=>`<tr><td>${esc(m.a.name)}</td><td>${esc(m.a.territory)}</td><td>${esc(m.a.close)}</td><td>${esc(m.b.close)}</td><td class="n">${money(m.a.amount)}</td><td class="n">${money(m.b.amount)}</td><td>${esc(m.why)}</td></tr>`)}`}
document.addEventListener('click',e=>{const b=e.target.closest('[data-act=runreport]');if(!b)return;RP={asof:$('rp_asof').value||null,cmp:$('rp_cmp').value||null,openOnly:$('rp_open').checked};render()});

/* ---------- lead import (T2): clean, match, load, and report what could not be loaded ---------- */
const SRC_MAP={'EXPO-RETAIL':'Retail Expo'};
const COUNTRY_MAP={uk:'United Kingdom','u.k.':'United Kingdom',gb:'United Kingdom','great britain':'United Kingdom',england:'United Kingdom',españa:'Spain',espana:'Spain',usa:'United States',us:'United States','u.s.':'United States','united states of america':'United States',deutschland:'Germany',italia:'Italy',eire:'Ireland'};
const COUNTRY_TERR={'United Kingdom':'EMEA',Italy:'EMEA',Germany:'EMEA',Ireland:'EMEA',Spain:'EMEA',France:'EMEA',Netherlands:'EMEA','United States':'North America',Canada:'North America',Mexico:'North America',Singapore:'APAC',Australia:'APAC',India:'APAC',Japan:'APAC'};
function parseCsv(t){const rows=[];let r=[],f='',q=false;for(let i=0;i<t.length;i++){const c=t[i];
 if(q){if(c=='"'){if(t[i+1]=='"'){f+='"';i++}else q=false}else f+=c}
 else if(c=='"')q=true;else if(c==','){r.push(f);f=''}else if(c=='\n'||c=='\r'){if(c=='\r'&&t[i+1]=='\n')i++;r.push(f);f='';if(r.some(x=>x!==''))rows.push(r);r=[]}else f+=c}
 if(f!==''||r.length){r.push(f);if(r.some(x=>x!==''))rows.push(r)}
 const head=(rows.shift()||[]).map(x=>x.trim());return rows.map((x,i)=>({line:i+2,...Object.fromEntries(head.map((h,j)=>[h,(x[j]??'').trim()]))}))}
const normName=n=>String(n||'').toLowerCase().replace(/\b(ltd|limited|inc|corp|corporation|gmbh|spa|llc|plc)\b\.?/g,'').replace(/[^a-z0-9]/g,'');
function cleanPhone(p,country){p=String(p||'').trim();if(p.replace(/\D/g,'').length<6)return'';
 if(/^0\d/.test(p)&&country=='United Kingdom')return '+44 '+p.slice(1);return p}
function importLeads(text){
 const rows=parseCsv(text),out={loaded:[],rejected:[],skipped:[],review:[]};
 const emails=new Map();for(const e of Object.values(S.ents)){if((e.kind=='lead'||e.kind=='contact')&&e.email)emails.set(e.email.toLowerCase(),e)}
 const seen=new Map(),add=[];const load=[];
 const counts={};for(const p of people())counts[p.id]=kind('lead').filter(l=>l.owner==p.id).length;
 for(const r of rows){const label=`${r.first_name} ${r.last_name}`.trim()||'(no name)';const rej=why=>out.rejected.push({line:r.line,who:label,company:r.company,why});
  const em=(r.email||'').toLowerCase();
  if(!r.first_name){rej('first name is blank');continue}
  if(!r.last_name){rej('last name is blank');continue}
  if(!r.company){rej('company is blank');continue}
  if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em)){rej('email is missing or not valid');continue}
  const src=SRC_MAP[r.lead_source]||core.allowed('lead_source').find(a=>a.toLowerCase()==String(r.lead_source).toLowerCase());
  if(!src){rej(`unknown lead source '${r.lead_source}'`);continue}
  let rev=String(r.annual_revenue_usd||'').replace(/[,$\s]/g,'');if(rev&&!/^\d+(\.\d+)?$/.test(rev)){rej(`annual revenue '${r.annual_revenue_usd}' is not a number`);continue}
  if(seen.has(em)){out.skipped.push({line:r.line,who:label,why:`same email as row ${seen.get(em)} in this file (letter case ignored); loaded once`});continue}
  seen.set(em,r.line);
  const ex=emails.get(em);
  if(ex&&ex.kind=='contact'){const co=ex.account_name||'';
   if(normName(co)!=normName(r.company)){out.review.push({line:r.line,who:label,company:r.company,why:`matches existing contact ${ex.name} at ${co||'no account'} (a different company); not loaded, for a person to review`});}
   else out.skipped.push({line:r.line,who:label,why:`already a contact at ${co}`});continue}
  if(ex){out.skipped.push({line:r.line,who:label,why:`already loaded as lead ${ex.name}`});continue}
  const country=COUNTRY_MAP[String(r.country).toLowerCase()]||r.country;const region=COUNTRY_TERR[country]||'';
  const owner=people().filter(p=>p.region==region&&p.role!='Sales manager').sort((a,b)=>counts[a.id]-counts[b.id])[0]||people().find(p=>p.region==region);
  if(owner)counts[owner.id]++;
  const id=newId('lead');
  const rr=[['kind','lead'],['name',`${r.first_name} ${r.last_name} (${r.company})`],['first_name',r.first_name],['last_name',r.last_name],['company',r.company],['email',r.email],['lead_source',src],['status','New'],['owner',owner?owner.id:ME]];
  const ph=cleanPhone(r.phone,country);for(const[a,v]of[['phone',ph],['country',country],['annual_revenue',rev],['notes',r.notes],['region',region]])if(v)rr.push([a,v]);
  const w=ph||!r.phone?'':`phone '${r.phone}' is not a number and was left blank`;
  load.push({line:r.line,who:label,company:r.company,id,rows:rr.map(([a,v])=>({entity:id,attr:a,value:v})),note:[w,owner?'assigned to '+owner.name+' ('+region+')':'no owner for territory'].filter(Boolean).join('; ')})}
 if(load.length){const res=act(load.flatMap(l=>l.rows),`${load.length} leads imported`);
  const heldEnt=new Set((res?res.held:[]).map(h=>h.row.entity));
  for(const l of load){if(heldEnt.has(l.id)||(res&&res.refused.length))out.rejected.push({line:l.line,who:l.who,company:l.company,why:'held at the gate: '+((res.held.find(h=>h.row.entity==l.id)||{}).why||res.refused[0])});else out.loaded.push(l)}}
 return out}
function importScreen(){
 const rep=IMPORT_REPORT;const tbl=(h,rows,f)=>rows.length?`<div class="tbl" style="margin-bottom:12px"><table><thead><tr>${h.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(f).join('')}</tbody></table></div>`:'<div class="empty">None</div>';
 return `<h1>Import leads</h1><p class="sub">Paste a CSV (first_name, last_name, company, email, phone, lead_source, country, annual_revenue_usd, notes). Rows are cleaned, matched on email (letter case ignored) against existing leads and contacts, and loaded as new leads in the owner's territory. Existing records are never overwritten.</p>
 <div class="card" style="margin-bottom:12px"><div class="tools">${Object.keys(DATA.imports||{}).map(f=>`<button class="btn ghost" data-act="useimport" data-id="${esc(f)}">Use ${esc(f)}</button>`).join('')}</div>
 <textarea id="imp_text" rows="8" style="width:100%;font-family:monospace">${esc(IMPORT_TEXT)}</textarea><div class="tools" style="margin-top:8px"><button class="btn" data-act="runimport">Run import</button></div></div>
 ${rep?`<h2>Result</h2><p class="sub" id="imp_sum">${rep.loaded.length} loaded, ${rep.rejected.length} rejected, ${rep.review.length} for review, ${rep.skipped.length} skipped as duplicates.</p>
 <h2>Rejected rows</h2>${tbl(['Row','Person','Company','Reason'],rep.rejected,x=>`<tr><td>${x.line}</td><td>${esc(x.who)}</td><td>${esc(x.company)}</td><td>${esc(x.why)}</td></tr>`)}
 <h2>For review (matches an existing record)</h2>${tbl(['Row','Person','Company','Why'],rep.review,x=>`<tr><td>${x.line}</td><td>${esc(x.who)}</td><td>${esc(x.company)}</td><td>${esc(x.why)}</td></tr>`)}
 <h2>Skipped duplicates</h2>${tbl(['Row','Person','Why'],rep.skipped,x=>`<tr><td>${x.line}</td><td>${esc(x.who)}</td><td>${esc(x.why)}</td></tr>`)}
 <h2>Loaded</h2>${tbl(['Row','Person','Company','Notes'],rep.loaded,x=>`<tr><td>${x.line}</td><td>${esc(x.who)}</td><td>${esc(x.company)}</td><td>${esc(x.note)}</td></tr>`)}`:''}`}
let IMPORT_REPORT=null,IMPORT_TEXT='';
window.crmImport=t=>{IMPORT_TEXT=t;IMPORT_REPORT=importLeads(t);render();return IMPORT_REPORT};

/* ---------- actions (each one is one change through the gate) ---------- */
function newId(prefix){return prefix+':'+uid()}
function edgeRows(eid,from,kindName,to){return [['from',from],['kind',kindName],['to',to],['rule','set by Derpy CRM page']].map(([a,v])=>({entity:eid,attr:a,value:v}))}
$('wsin').onclick=e=>{const b=e.target.closest('[data-act]');if(!b)return;const a=b.dataset.act;const id=b.dataset.id||DRAWER;const v=(x)=>($(x)||{}).value||'';
 const cur=S.ents[id];
 if(a=='close')return closeDrawer();
 if(a=='advance'){const i=STAGES.indexOf(stageOf(cur));return act([{entity:id,attr:'status',value:STAGES[i+1]}],'Moved to '+STAGES[i+1])}
 if(a=='back'){const i=STAGES.indexOf(stageOf(cur));return act([{entity:id,attr:'status',value:STAGES[i-1]}],'Moved back to '+STAGES[i-1])}
 if(a=='won'){const missing=[];if(cur.business_unit=='Public Sector'){if(!cur.award_ref)missing.push('a contract award reference')}else if(!cur.po_number)missing.push('a customer PO number');
   if(!(S.incoming[id+'|for']||[]).some(q=>(S.ents[q]||{}).status=='Accepted'))missing.push('an accepted quote attached');
   if(missing.length)return toast("Can't mark Closed won: missing "+missing.join(' and '),true);
   return act([{entity:id,attr:'status',value:'Closed won'}],'Marked closed won')}
 if(a=='reopen')return act([{entity:id,attr:'status',value:cur.status=='Closed won'?'Negotiation':'Discovery'},{entity:id,attr:'reopened_by',value:ME},{entity:id,attr:'reopened_on',value:TODAY()}],'Reopened');
 if(a=='lost'){const rows=[];for(const[k,i]of[['loss_category','losscat'],['competitor','losscomp'],['loss_reason','lossr']])if(v(i).trim())rows.push({entity:id,attr:k,value:v(i).trim()});
   rows.push({entity:id,attr:'status',value:'Closed lost'});return act(rows,'Marked lost')}
 if(a=='savebooking')return act([{entity:id,attr:'booking_entity',value:v('f_book').trim()}],'Booking Entity saved');
 if(a=='savedeal'){const rows=[{entity:id,attr:'owner',value:v('f_owner')},{entity:id,attr:'approver',value:v('f_appr')},{entity:id,attr:'next_step',value:v('f_next')}];
   if(v('f_po').trim())rows.push({entity:id,attr:'po_number',value:v('f_po').trim()});
   if(v('f_award').trim())rows.push({entity:id,attr:'award_ref',value:v('f_award').trim()});
   if(v('f_bu')&&v('f_bu')!=(cur.business_unit||'Commercial'))rows.push({entity:id,attr:'business_unit',value:v('f_bu')});
   rows.push({entity:id,attr:'probability_override',value:v('f_prob').trim()});
   if(v('f_amt').trim())rows.push({entity:id,attr:'amount',value:v('f_amt').trim()});
   if(v('f_close'))rows.push({entity:id,attr:'close_date',value:v('f_close')});
   return act(rows,'Deal details saved')}
 if(a=='logact'){const subj=v('a_subj').trim();if(!subj)return toast('Give the activity a subject',true);const aid=newId('activity');
   return act([{entity:aid,attr:'kind',value:'activity'},{entity:aid,attr:'subject',value:subj},{entity:aid,attr:'activity_type',value:v('a_type')},
    {entity:aid,attr:'activity_date',value:v('a_date')},{entity:aid,attr:'status',value:'Planned'},{entity:aid,attr:'owner',value:ME},
    ...edgeRows('edge:about:'+aid,aid,'about',id)],'Activity logged')}
 if(a=='done')return act([{entity:b.dataset.id||id,attr:'status',value:'Done'}],'Marked done');
 if(a=='leadnext')return act([{entity:id,attr:'status',value:LEAD_NEXT[cur.status]}],'Lead moved to '+LEAD_NEXT[cur.status]);
 if(a=='legalok'||a=='legalno')return act([{entity:id,attr:'legal_status',value:a=='legalok'?'Approved':'Rejected'},{entity:id,attr:'legal_by',value:ME},{entity:id,attr:'legal_date',value:TODAY()},...(v('lg_comment').trim()?[{entity:id,attr:'legal_comment',value:v('lg_comment').trim()}]:[])],a=='legalok'?'Legal review approved':'Legal review rejected');
 if(a=='frok'||a=='frq')return finReview(a,id);
 if(a=='newquote'){const d=v('q_disc').trim()||'0',m=v('q_amt').trim();const qid=newId('quote');const n=(S.incoming[id+'|for']||[]).length+1;
   const rows=[{entity:qid,attr:'kind',value:'quote'},{entity:qid,attr:'name',value:`${cur.name} - quote ${n}`},{entity:qid,attr:'quote_discount',value:d},{entity:qid,attr:'quote_reason',value:v('q_reason')},{entity:qid,attr:'created',value:TODAY()},{entity:qid,attr:'owner',value:ME},{entity:qid,attr:'status',value:'Draft'},...edgeRows('edge:for:'+qid,qid,'for',id)];
   const ex=activeException(cur.account,TODAY());if(ex)rows.push({entity:qid,attr:'exception',value:ex.id},{entity:qid,attr:'exception_limit',value:ex.exc_limit},{entity:qid,attr:'exception_until',value:ex.exc_until},{entity:qid,attr:'exception_by',value:ex.exc_by},{entity:qid,attr:'exception_on',value:ex.exc_on},...edgeRows('edge:under:'+qid,qid,'under',ex.id));
   if(m)rows.push({entity:qid,attr:'amount',value:m});return act(rows,'Quote created')}
 if(a.startsWith('q')&&cur&&cur.kind=='quote')return quoteAct(a,cur);
 if(a=='savecontact'){const rows=[];for(const[k,i]of[['title','c_title'],['phone','c_phone'],['mobile','c_mobile']])if(v(i).trim()!=(cur[k]||''))rows.push({entity:id,attr:k,value:v(i).trim()});if(!rows.length)return toast('Nothing changed');return act(rows,'Contact saved')}
 if(a=='saveacct')return act([{entity:id,attr:'region',value:v('f_terr')}],'Territory saved');
 if(a=='convert')return convertLead(cur,v('cv_acct'));
 if(a=='disqualify')return act([{entity:id,attr:'status',value:'Disqualified'}],'Lead disqualified');
 if(a=='reopenlead')return act([{entity:id,attr:'status',value:'Working'}],'Lead reopened');
};
document.addEventListener('click',e=>{
 const r=e.target.closest('[data-rv]');if(r){const[k,v]=r.dataset.rv.split(':');RV[k]=v;render();return}
 const a=e.target.closest('#main [data-act]');if(a){const id=a.dataset.id;const v=k=>(document.getElementById(k)||{}).value||'';
   if(a.dataset.act=='done')return act([{entity:id,attr:'status',value:'Done'}],'Marked done');
   if(a.dataset.act=='dscKeep')return resolveConflict(id,'Kept');
   if(a.dataset.act=='dscFeed')return resolveConflict(id,'Feed');
   if(a.dataset.act=='loadfeed'){if(((S.ents[ME]||{}).role)!='Sales ops')return toast('Only Sales Operations loads the enrichment feed',true);FEED_TEXT=v('fd_text');FEED_REPORT=loadFeed(FEED_TEXT,v('fd_name'));return render()}
   if(a.dataset.act=='frok'||a.dataset.act=='frq')return finReview(a.dataset.act,id);
   if(a.dataset.act=='useimport'){IMPORT_TEXT=DATA.imports[id];IMPORT_REPORT=null;return render()}
   if(a.dataset.act=='runimport'){const t=v('imp_text');IMPORT_TEXT=t;IMPORT_REPORT=importLeads(t);return render()}
   if(a.dataset.act=='newexception'){const u=v('ex_until'),l=v('ex_limit').trim(),by=v('ex_by');if(!u||!l||!by)return toast('Give a limit, who authorised it, and an expiry date',true);const eid=newId('exception');
     const rows=[['kind','exception'],['exc_account',v('ex_acct')],['exc_limit',l],['exc_by',by],['exc_on',v('ex_on')||TODAY()],['exc_until',u]];if(v('ex_note').trim())rows.push(['exc_note',v('ex_note').trim()]);
     return act(rows.map(([k,x])=>({entity:eid,attr:k,value:x})),'Pricing exception recorded')}
   if(a.dataset.act=='newopp'){const nm=v('no_name').trim(),amt=v('no_amt').trim();if(!nm)return toast('Give the opportunity a name',true);const oid=newId('opp');
     const rows=[{entity:oid,attr:'kind',value:'opp'},{entity:oid,attr:'name',value:nm},{entity:oid,attr:'status',value:'Prospecting'},
      {entity:oid,attr:'close_date',value:v('no_close')},{entity:oid,attr:'owner',value:ME},...edgeRows('edge:at:'+oid,oid,'at',v('no_acct'))];
     if(amt)rows.push({entity:oid,attr:'amount',value:amt});if(v('no_bu')&&v('no_bu')!='Commercial')rows.push({entity:oid,attr:'business_unit',value:v('no_bu')});
     return act(rows,'Opportunity created')}
   if(a.dataset.act=='newlead'){const nm=v('nl_name').trim();if(!nm)return toast('Give the lead a name',true);const lid=newId('lead');
     const rows=[{entity:lid,attr:'kind',value:'lead'},{entity:lid,attr:'name',value:nm},{entity:lid,attr:'lead_source',value:v('nl_src')},{entity:lid,attr:'status',value:'New'},{entity:lid,attr:'owner',value:ME}];
     for(const[a,i]of[['email','nl_mail'],['phone','nl_phone'],['mobile','nl_mobile'],['title','nl_title'],['company','nl_company']])if(v(i).trim())rows.push({entity:lid,attr:a,value:v(i).trim()});
     return act(rows,'Lead created')}
 }
 const o=e.target.closest('[data-open]');if(o){e.preventDefault();openDrawer(o.dataset.open)}
});
document.addEventListener('input',e=>{if(e.target.id=='q'){Q=e.target.value;render();const q=$('q');if(q){q.focus();q.setSelectionRange(Q.length,Q.length)}}});
$('ws').addEventListener('click',e=>{if(e.target===$('ws'))closeDrawer()});
window.addEventListener('keydown',e=>{if(e.key=='Escape')closeDrawer()});
window.addEventListener('hashchange',deepLink);
function deepLink(){const m=/^#rec\/(.+)$/.exec(location.hash);if(m)openDrawer(decodeURIComponent(m[1]));}
refresh();deepLink();
