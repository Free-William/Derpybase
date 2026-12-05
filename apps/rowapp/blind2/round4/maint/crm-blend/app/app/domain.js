/* domain.js (MAINT): business logic that the original app did not have. Pure functions over the page state and the pack's
   tables (aliases, policy, ...); app.js draws, core.commit() stores. Checks here run inside the store's gate (see domainCheck). */
const slug=s=>String(s||'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const uid36=()=>Date.now().toString(36).slice(-4)+Math.floor(Math.random()*1296).toString(36);
const alias=(field,raw)=>{const r=(DATA.aliases||[]).find(a=>a.field==field&&a.raw.toLowerCase()==String(raw).trim().toLowerCase());return r?r.canonical:''};
function parseCsv(text){const rows=[];let row=[],f='',q=false;text=String(text).replace(/\r\n?/g,'\n');
 for(let i=0;i<text.length;i++){const c=text[i];
  if(q){if(c=='"'){if(text[i+1]=='"'){f+='"';i++}else q=false}else f+=c}
  else if(c=='"')q=true;else if(c==','){row.push(f);f=''}else if(c=='\n'){row.push(f);rows.push(row);row=[];f=''}else f+=c}
 if(f!==''||row.length){row.push(f);rows.push(row)}
 const head=(rows.shift()||[]).map(h=>h.trim());return rows.filter(r=>r.some(x=>x.trim()!=='')).map(r=>Object.fromEntries(head.map((h,i)=>[h,(r[i]||'').trim()])))}

/* ---- T1: leads and conversion ---- */
const LEAD_FIELDS=[['name','Name'],['company','Company'],['email','Email'],['phone','Phone'],['mobile','Mobile'],['title','Title'],['lead_source','Lead source'],['country','Country'],['annual_revenue','Annual revenue'],['territory','Team (territory)'],['notes','Notes'],['lead_status','Status']];
function newLeadRows(v,me,extra={}){const id='lead:'+(v.email?slug(v.email):slug(v.name+'-'+v.company))+(v.email?'':'-'+uid36());
 const rows=[{entity:id,attr:'kind',value:'lead'},{entity:id,attr:'lead_status',value:'New'},{entity:id,attr:'created_by',value:me}];
 for(const a of ['name','company','email','phone','mobile','title','lead_source','country','annual_revenue','territory','notes'])if(v[a]!==undefined&&String(v[a]).trim()!=='')rows.push({entity:id,attr:a,value:String(v[a]).trim()});
 return{id,rows}}
/* converting a lead: account (new or existing), contact and opportunity. Every lead field is carried: those with a matching
   field are copied; the rest stay on the lead, which both new records link to (converted_from) and display. */
function convertRows(lead,accountId,me,S0){const rows=[];const sfx=uid36();
 let acc=accountId;
 if(!acc){acc='account:'+slug(lead.company||lead.name)+'-'+sfx;
  rows.push({entity:acc,attr:'kind',value:'account'},{entity:acc,attr:'name',value:lead.company||lead.name},{entity:acc,attr:'owner',value:me},{entity:acc,attr:'created_by',value:me});
  if(lead.annual_revenue)rows.push({entity:acc,attr:'annual_revenue',value:lead.annual_revenue});
  const myT=(S0.ents[me]?.territories||'').split('|')[0];const reg=['North America','EMEA','APAC','LATAM'].includes(lead.territory)?lead.territory:myT;if(reg)rows.push({entity:acc,attr:'region',value:reg})}
 const con='contact:'+slug(lead.name)+'-'+sfx,opp='opportunity:'+slug((lead.company||lead.name)+'-'+sfx)+'-'+sfx;
 rows.push({entity:con,attr:'kind',value:'contact'},{entity:con,attr:'name',value:lead.name},{entity:con,attr:'created_by',value:me});
 for(const a of ['title','email','phone','mobile'])if(lead[a])rows.push({entity:con,attr:a,value:lead[a]});
 const edge=(from,kind,to)=>{const e='edge:'+from+':'+kind;rows.push({entity:e,attr:'from',value:from},{entity:e,attr:'kind',value:kind},{entity:e,attr:'to',value:to},{entity:e,attr:'rule',value:'set by lead conversion'})};
 edge(con,'works_at',acc);edge(con,'converted_from',lead.id);
 rows.push({entity:opp,attr:'kind',value:'opportunity'},{entity:opp,attr:'name',value:(lead.company||lead.name)+' - '+lead.name},{entity:opp,attr:'stage',value:'Prospecting'},{entity:opp,attr:'owner',value:me},{entity:opp,attr:'created_by',value:me});
 if(lead.lead_source)rows.push({entity:opp,attr:'lead_source',value:lead.lead_source});
 edge(opp,'for_account',acc);edge(opp,'converted_from',lead.id);
 rows.push({entity:lead.id,attr:'lead_status',value:'Converted'});
 edge(lead.id,'converted_to',con);
 return{rows,account:acc,contact:con,opp}}

/* ---- T2: import leads from a CSV export ---- */
const EMAIL_RE=/^[^@\s]+@[^@\s]+\.[^@\s]+$/;
function cleanPhone(p,country){p=String(p||'').trim();if(!p||/^(n\/?a|none|-|\?)$/i.test(p))return'';
 if(country=='United Kingdom'&&/^0\d/.test(p.replace(/\s/g,'')))p='+44 '+p.replace(/^0/,'');return p}
function planImport(text,S,me){const out={loaded:[],duplicates:[],review:[],rejected:[],rows:[]};
 const recs=parseCsv(text);const seen=new Map();
 const byEmail={};for(const e of Object.values(S.ents))if((e.kind=='contact'||e.kind=='lead')&&e.email)(byEmail[e.email.trim().toLowerCase()]??=[]).push(e);
 const companyOf=e=>e.kind=='contact'?(S.ents[(S.outgoing[e.id]||[]).find(l=>l.kind=='works_at')?.to]?.name||''):(e.company||'');
 recs.forEach((r,i)=>{const line=i+2,who=((r.first_name||'')+' '+(r.last_name||'')).trim();const rej=why=>out.rejected.push({line,who,company:r.company,reason:why,row:r});
  if(!r.last_name)return rej('Last name is blank');if(!r.first_name)return rej('First name is blank');
  if(!r.company)return rej('Company is blank');
  const src=alias('lead_source',r.lead_source);if(!src)return rej(`Unknown lead source "${r.lead_source}"`);
  const country=r.country?alias('country',r.country):'';if(r.country&&!country)return rej(`Unknown country "${r.country}"`);
  const terr=country?alias('territory',country):'';if(!terr)return rej('No team can be assigned: country is '+(r.country?`"${r.country}" (not mapped to a territory)`:'blank'));
  const email=(r.email||'').trim().toLowerCase();if(email&&!EMAIL_RE.test(email))return rej(`Email "${r.email}" is not valid`);
  const revRaw=String(r.annual_revenue_usd||'').replace(/[,\s$]/g,'');if(revRaw&&!/^\d+(\.\d+)?$/.test(revRaw))return rej(`Annual revenue "${r.annual_revenue_usd}" is not a number`);
  if(email&&seen.has(email)){out.duplicates.push({line,who,reason:`Same email as line ${seen.get(email)} in this file (ignoring letter case)`});return}
  if(email){const ex=byEmail[email]||[];
   const con=ex.find(e=>e.kind=='contact');
   if(con){const co=companyOf(con);
    if(co.trim().toLowerCase()!=r.company.trim().toLowerCase()){out.review.push({line,who,email,company:r.company,existing:con.name,existingCompany:co,existingId:con.id,reason:`Matches existing contact ${con.name} at ${co}, but this row says ${r.company}. Not loaded; a person should review.`});seen.set(email,line);return}
    out.duplicates.push({line,who,reason:`Already a contact (${con.name} at ${co})`});seen.set(email,line);return}
   if(ex.length){out.duplicates.push({line,who,reason:'Already in the CRM as a lead'});seen.set(email,line);return}
   seen.set(email,line)}
  const {id,rows}=newLeadRows({name:who,company:r.company,email,phone:cleanPhone(r.phone,country),lead_source:src,country,territory:terr,annual_revenue:revRaw,notes:r.notes},me);
  out.loaded.push({line,who,company:r.company,id,territory:terr});out.rows.push(...rows)});
 return out}

/* ---- T3, T7, T9, T12: quotes and the approval chain ---- */
const RANK={'Sales rep':0,'Sales manager':1,'Regional VP':2,'CRO':3};
const numv=v=>{const x=parseFloat(v);return isNaN(x)?0:x};
function policyAt(date){const v=(DATA.policy||[]).filter(p=>p.effective_from<=date).sort((a,b)=>a.effective_from.localeCompare(b.effective_from));return v[v.length-1]||{mgr_over:'15',vp_over:''}}
const chainOf=(S,uid)=>{const out=[];let u=S.ents[uid],n=0;while(u&&u.manager&&n++<8){out.push(u.manager);u=S.ents[u.manager]}return out};
const quoteOpp=(S,q)=>((S.outgoing[q.id]||[]).find(l=>l.kind=='for_opp')||{}).to;
const quoteAccount=(S,q)=>{const o=S.ents[quoteOpp(S,q)];return o?((S.outgoing[o.id]||[]).find(l=>l.kind=='for_account')||{}).to:''};
/* pricing exceptions (T9): entities of kind exception linked to an account */
function activeException(S,q){const acc=quoteAccount(S,q),on=q.priced_on||'';
 return Object.values(S.ents).find(e=>e.kind=='exception'&&e.exception_account==acc&&e.starts_on<=on&&on<=e.expires_on&&numv(q.discount)<=numv(e.limit_pct))||null}
function requiredSteps(S,q){const p=policyAt(q.priced_on||DATA.today),d=numv(q.discount),steps=[];
 if(d>numv(p.mgr_over))steps.push('Sales manager');
 if(p.vp_over!==''&&p.vp_over!==undefined&&d>numv(p.vp_over))steps.push('Regional VP');
 const ex=activeException(S,q);if(ex&&steps.includes('Regional VP'))steps.splice(steps.indexOf('Regional VP'),1);
 return{steps,policy:p,exception:ex&&requiredWithout(S,q)?ex:null}}
function requiredWithout(S,q){const p=policyAt(q.priced_on||DATA.today),d=numv(q.discount);return p.vp_over!==''&&p.vp_over!==undefined&&d>numv(p.vp_over)}
/* approvals that still match the terms the approver saw */
function approvalsOf(S,q){return(S.incoming[q.id+'|approval_of']||[]).map(i=>S.ents[i]).filter(a=>a&&numv(a.approved_discount)==numv(q.discount)&&numv(a.approved_quote_amount)==numv(q.quote_amount))
 .sort((a,b)=>(a.decided_at||'').localeCompare(b.decided_at||''))}
function quoteApproval(S,q){const r=requiredSteps(S,q),aps=approvalsOf(S,q);const steps=r.steps;
 const rejected=aps.find(a=>a.decision=='Rejected');
 const done=steps.map(st=>aps.find(a=>a.decision=='Approved'&&(a.step==st||a.via=='Quarter-end fast-track')));
 const pendingIdx=done.findIndex(x=>!x);const optional=!steps.length;
 let status,pending=null;
 if(rejected)status='Rejected';
 else if(!steps.length)status=aps.some(a=>a.decision=='Approved')?'Approved':'No approval needed';
 else if(pendingIdx<0)status='Approved';
 else{pending=steps[pendingIdx];status='Awaiting '+pending+' approval'}
 return{ok:status=='Approved'||status=='No approval needed',status,steps,pending,exception:r.exception,approvals:aps,policy:r.policy,rejected}}
function canApprove(S,q,uid,step){const u=S.ents[uid];if(!u)return'Unknown user';const owner=q.owner,o=S.ents[owner]||{};
 if(uid==owner)return'You cannot approve your own quote';
 if(!chainOf(S,owner).includes(uid))return'Only someone in the rep\'s management line can approve';
 const ru=RANK[u.role],rs=RANK[step],ro=RANK[o.role]??0;
 if(ru===undefined||ru<=ro)return`You are not senior to the quote's owner (${u.role})`;
 if(ru<rs)return`This step needs a ${step} (you are ${u.role})`;
 if(ru!=rs&&ro<rs)return`This step needs a ${step} specifically (you are ${u.role})`;
 return''}
function decisionRows(q,me,step,decision,comment,S,via){const id='approval:'+uid36();const e='edge:'+id+':approval_of';const at=new Date().toISOString().slice(0,16).replace('T',' ');
 const rows=[{entity:id,attr:'kind',value:'approval'},{entity:id,attr:'step',value:step},{entity:id,attr:'decision',value:decision},{entity:id,attr:'decided_by',value:me},{entity:id,attr:'decided_on',value:DATA.today},{entity:id,attr:'decided_at',value:at},
  {entity:id,attr:'approved_discount',value:String(q.discount||'0')},{entity:id,attr:'approved_quote_amount',value:String(q.quote_amount||'0')},
  {entity:e,attr:'from',value:id},{entity:e,attr:'kind',value:'approval_of'},{entity:e,attr:'to',value:q.id},{entity:e,attr:'rule',value:'set by approval'}];
 if(comment)rows.push({entity:id,attr:'comment',value:comment});if(via)rows.push({entity:id,attr:'via',value:via});return rows}

/* the checks that run inside the store's gate (one door for page edits, imports and replays) */
function domainCheck({rows,cur,after,me,date}){const out=[];
 const ents=after.ents;
 const touched=new Set(rows.map(r=>r.entity));
 for(const r of rows){const e=ents[r.entity];if(!e)continue;
  if(r.attr=='stage'&&typeof LEGACY!='undefined'&&LEGACY[r.value])out.push({row:r,why:`'${r.value}' is a retired stage; use ${LEGACY[r.value]}`});
  if(e.kind=='quote'){
   const before=cur.ents[r.entity];
   if(r.attr=='quote_status'&&(r.value=='Sent'||r.value=='Accepted')||r.attr=='document_at'&&r.value){
    const qa=quoteApproval(after,e);if(!qa.ok)out.push({row:r,why:`This quote cannot be ${r.attr=='document_at'?'issued as a customer document':'marked '+r.value} yet: ${qa.status.toLowerCase()}.`})}
   if(before&&(r.attr=='quote_amount'||r.attr=='discount')&&numv(before[r.attr])!=numv(r.value)){
    if(before.quote_status=='Accepted')out.push({row:r,why:'An accepted quote cannot be repriced; make a new quote'});
    else if(!rows.some(x=>x.entity==r.entity&&x.attr=='priced_on'&&x.value==date))out.push({row:r,why:'A price or discount change must restamp priced_on with today\'s date'})}}
  if(e.kind=='approval'&&r.attr=='decision'&&!cur.ents[r.entity]){
   const q=ents[((after.outgoing[e.id]||[]).find(l=>l.kind=='approval_of')||{}).to];
   if(q){const step=e.step;const bad=e.via=='Quarter-end fast-track'?'':canApprove({...after,ents,incoming:{...after.incoming,[q.id+'|approval_of']:(after.incoming[q.id+'|approval_of']||[]).filter(i=>i!=e.id)}},q,e.decided_by,step);
    if(e.decided_by!=me)out.push({row:r,why:'A decision must be made by the person logged in'});
    else if(bad)out.push({row:r,why:bad});
    else if(!e.via){const qa=quoteApproval({...after,incoming:{...after.incoming,[q.id+'|approval_of']:(after.incoming[q.id+'|approval_of']||[]).filter(i=>i!=e.id)}},q);
     const ok=qa.pending==step||(!qa.steps.length&&step=='Sales manager');if(!ok&&!qa.rejected)out.push({row:r,why:qa.status=='Approved'?'Nothing is waiting for approval':`The next approval needed is ${qa.pending}, not ${step}`})}}}}
 return out}

function exceptionUses(S,ex){return Object.values(S.ents).filter(q=>q.kind=='quote').filter(q=>{const qa=quoteApproval(S,q);return qa.exception&&qa.exception.id==ex.id})}
function exceptionCheck({rows,cur,after,me}){const out=[];
 for(const r of rows){const e=after.ents[r.entity];if(!e||e.kind!='exception'||r.attr!='kind'||cur.ents[r.entity])continue;
  const u=after.ents[me];if(!u||u.role!='CRO')out.push({row:r,why:'Only the CRO can authorise a pricing exception'});
  else if(e.authorised_by!=me)out.push({row:r,why:'The exception must record the CRO as the authoriser'})}
 return out}

/* ---- T12: quarter-end fast-track ---- */
const FAST='Quarter-end fast-track';
const ymd=d=>d.toISOString().slice(0,10);const parseD=s=>{const [y,m,dd]=s.split('-').map(Number);return new Date(Date.UTC(y,m-1,dd))};
const isBiz=d=>d.getUTCDay()>0&&d.getUTCDay()<6;
function quarterEnd(date){const d=parseD(date);const qm=Math.floor(d.getUTCMonth()/3)*3+2;return new Date(Date.UTC(d.getUTCFullYear(),qm+1,0))}
const quarterLabel=date=>{const d=parseD(date);return d.getUTCFullYear()+'-Q'+(Math.floor(d.getUTCMonth()/3)+1)};
function lastTwoBusinessDays(date){let d=quarterEnd(date);while(!isBiz(d))d=new Date(d-864e5);const a=ymd(d);d=new Date(d-864e5);while(!isBiz(d))d=new Date(d-864e5);return[ymd(d),a]}
function inFastWindow(date){return lastTwoBusinessDays(date).includes(date)}
function addBizDays(date,n){let d=parseD(date);while(n>0){d=new Date(+d+864e5);if(isBiz(d))n--}return ymd(d)}
function reviewDue(date){return addBizDays(ymd(quarterEnd(date)),10)}
function fastTrackRows(q,me,S,comment,date){const rows=[];const qa=quoteApproval(S,q);const idx=qa.steps.findIndex(st=>!qa.approvals.some(a=>a.decision=='Approved'&&(a.step==st||a.via==FAST)));
 const at=new Date().toISOString().slice(0,16).replace('T',' ');
 for(const st of qa.steps.slice(Math.max(idx,0)))rows.push(...decisionRows(q,me,st,'Approved',comment,S,FAST));
 const id='fasttrack:'+uid36();
 rows.push({entity:id,attr:'kind',value:'fasttrack'},{entity:id,attr:'ft_quote',value:q.id},{entity:id,attr:'ft_quarter',value:quarterLabel(date)},{entity:id,attr:'ft_by',value:me},{entity:id,attr:'ft_at',value:at},{entity:id,attr:'decided_on',value:date},
  {entity:id,attr:'approved_discount',value:String(q.discount||'0')},{entity:id,attr:'approved_quote_amount',value:String(q.quote_amount||'0')},{entity:id,attr:'review_due',value:reviewDue(date)},{entity:id,attr:'review_status',value:'Pending'});
 return rows}
function fastTrackCheck({rows,cur,after,me,date}){const out=[];const u=after.ents[me];
 for(const r of rows){const e=after.ents[r.entity];if(!e)continue;
  const fresh=!cur.ents[r.entity];
  if(fresh&&r.attr=='via'&&r.value==FAST){if(!u||u.role!='CRO')out.push({row:r,why:'Only the CRO can fast-track an approval'});else if(!inFastWindow(date))out.push({row:r,why:'Quarter-end fast-track is only available on the last two business days of the quarter ('+lastTwoBusinessDays(date).join(' and ')+')'})}
  if(fresh&&e.kind=='fasttrack'&&r.attr=='kind'){if(!u||u.role!='CRO'||e.ft_by!=me)out.push({row:r,why:'Only the CRO can record a fast-track'});else if(!inFastWindow(date))out.push({row:r,why:'Quarter-end fast-track is only available on the last two business days of the quarter'})}
  if(e.kind=='fasttrack'&&r.attr=='review_status'&&r.value!='Pending'&&(cur.ents[r.entity]||{}).review_status!=r.value){if(!u||u.role!='Finance')out.push({row:r,why:'Only Finance can review a fast-tracked quote'});else if(e.review_by!=me)out.push({row:r,why:'The review must record who made it'})}}
 return out}

/* ---- T6: closing rules ---- */
const LOSS_REASONS=['Price','Competitor','No Decision','Product Gap','Timing'];
const isClosed=st=>st=='Closed Won'||st=='Closed Lost';
const acceptedQuote=(S,o)=>(S.incoming[o.id+'|for_opp']||[]).map(i=>S.ents[i]).some(q=>q&&q.quote_status=='Accepted');
const isPS=o=>o.business_unit=='Public Sector';
function closeWonMissing(S,o){const m=[];if(isPS(o)){if(!String(o.award_reference||'').trim())m.push('a contract award reference')}else if(!String(o.po_number||'').trim())m.push('a customer PO number');if(!acceptedQuote(S,o))m.push('an accepted quote attached to the deal');return m}
function closingCheck({rows,cur,after,me}){const out=[];
 for(const r of rows){if(r.attr!='stage')continue;const e=after.ents[r.entity],before=cur.ents[r.entity];if(!e||e.kind!='opportunity')continue;
  const was=before&&before.stage;
  if(was&&isClosed(was)&&r.value!=was){
   const u=after.ents[me];
   if(!u||u.role!='Sales ops')out.push({row:r,why:'Only Sales Operations can reopen a closed opportunity'});
   else if(!rows.some(x=>x.entity==r.entity&&x.attr=='reopened_by'&&x.value==me))out.push({row:r,why:'A reopen must be recorded with who did it (reopened_by)'});
   continue}
  if(r.value=='Closed Won'){const m=closeWonMissing(after,e);if(m.length)out.push({row:r,why:'Cannot mark Closed Won: missing '+m.join(' and ')})}
  if(r.value=='Closed Lost'){const rs=String(e.loss_reason||'').trim();
   if(!LOSS_REASONS.includes(rs))out.push({row:r,why:'Cannot mark Closed Lost: choose a loss reason ('+LOSS_REASONS.join(', ')+')'});
   else if(rs=='Competitor'&&!String(e.competitor||'').trim())out.push({row:r,why:'Cannot mark Closed Lost: name the competitor'})}}
 return out}

function legalCheck({rows,cur,after,me}){const out=[];
 for(const r of rows){const e=after.ents[r.entity];if(!e||e.kind!='opportunity')continue;
  if(r.attr=='stage'&&r.value=='Proposal'&&(cur.ents[r.entity]||{}).stage!='Proposal'&&isPS(e)&&e.legal_review!='Approved')
   out.push({row:r,why:'A Public Sector opportunity cannot move to Proposal until a legal reviewer has recorded approval'+(e.legal_review=='Rejected'?' (legal review was rejected)':'')});
  if(r.attr=='legal_review'&&r.value&&(cur.ents[r.entity]||{}).legal_review!=r.value){const u=after.ents[me];
   if(!u||u.role!='Legal reviewer')out.push({row:r,why:'Only a legal reviewer can record a legal review'});
   else if(e.legal_reviewer!=me)out.push({row:r,why:'The legal review must record who made it'})}}
 return out}

/* ---- T4: territory access. Enforced in the page's store door and views; see the log for what that does and does not protect ---- */
const GUARDED=['account','contact','opportunity','quote','task','note'];
const linkTo=(S,id,kindName)=>((S.outgoing[id]||[]).find(l=>l.kind==kindName)||{}).to;
function oppOf(S,e){if(!e)return null;if(e.kind=='opportunity')return e;
 const t=e.kind=='quote'?linkTo(S,e.id,'for_opp'):e.kind=='task'?linkTo(S,e.id,'about'):e.kind=='note'?linkTo(S,e.id,'on'):null;return t?S.ents[t]:null}
function accountOf(S,e){if(!e)return null;if(e.kind=='account')return e;
 const t=e.kind=='contact'?linkTo(S,e.id,'works_at'):linkTo(S,(oppOf(S,e)||{}).id,'for_account');return t?S.ents[t]:null}
const territoryOf=(S,e)=>((accountOf(S,e)||{}).region)||'';
function canSee(S,e,me){const u=S.ents[me];if(!u||!e||!GUARDED.includes(e.kind))return true;
 if(u.role=='Sales ops')return true;
 if(u.role=='Finance')return e.kind=='opportunity'&&e.stage=='Closed Won';
 const t=territoryOf(S,e);return !t||(u.territories||'').split('|').includes(t)}
function canEdit(S,e,me){const u=S.ents[me];if(!u||!e||!GUARDED.includes(e.kind))return true;if(u.role=='Finance')return false;return canSee(S,e,me)}
function accessCheck({rows,cur,after,me}){const out=[];const u=after.ents[me];if(!u)return out;const done=new Set();
 for(const r of rows){if(r.entity.startsWith('edge:')||done.has(r.entity))continue;done.add(r.entity);
  const before=cur.ents[r.entity],e=after.ents[r.entity];if(!e||!GUARDED.includes(e.kind))continue;
  if(u.role=='Finance'&&before&&e.kind=='opportunity'&&rows.filter(x=>x.entity==r.entity).every(x=>x.attr=='booking_entity')&&canSee(cur,before,me))continue;
  if(before&&!canEdit(cur,before,me))out.push({row:r,why:u.role=='Finance'?'Finance has read-only access to Closed Won deals':'You do not have access to this record (outside your territory)'});
  else if(!canEdit(after,e,me))out.push({row:r,why:'You cannot create or move a record into a territory you do not cover'});
  else if(before&&e.kind=='account'&&r.attr=='region'&&before.region!=r.value&&u.role!='Sales ops')out.push({row:r,why:'Only Sales Operations can move an account between territories'})}
 return out}
const allChecks=c=>domainCheck(c).concat(accessCheck(c),closingCheck(c),exceptionCheck(c),legalCheck(c),bookingCheck(c),fastTrackCheck(c));

/* ---- T11: Sales Territory (follows the account) and Booking Entity (Finance) ---- */
const salesTerritory=(S,o)=>territoryOf(S,o);
const srcName=src=>String(src||'').replace(/^(Page: |Resolved by |Territory change by )/,'');
const roleOfSource=(S,src)=>{const n=srcName(src);const u=Object.values(S.ents).find(e=>e.kind=='user'&&e.name==n);return u?u.role:''};
/* the old shared "Region" on an opportunity: who last set it decides what it meant. Nothing is rewritten; the original value and its history stay. */
function regionMeaning(S,o){if(o.region===undefined||o.region==='')return null;const m=o._meta&&o._meta.region;const role=roleOfSource(S,m&&m.source);const terr=salesTerritory(S,o);
 if(role=='Finance')return{kind:'booking',value:o.region,by:srcName(m.source),when:m.learned_at,note:'Last set by Finance: treated as the Booking Entity'};
 if(role=='Sales ops'&&o.region==terr)return{kind:'territory',value:o.region,by:srcName(m.source),when:m.learned_at,note:'Last set by Sales Ops and matches the account territory: treated as the Sales Territory'};
 if(role=='Sales ops')return{kind:'review',value:o.region,by:srcName(m.source),when:m.learned_at,note:`Last set by Sales Ops as ${o.region}, but the account's territory is ${terr||'not set'}`};
 return{kind:'review',value:o.region,by:srcName(m&&m.source)||'unknown',when:m&&m.learned_at,note:'Set by '+(m&&m.source||'an unknown source')+', which is neither Finance nor Sales Ops'}}
const bookingEntity=(S,o)=>{if(o.booking_entity)return o.booking_entity;const rm=regionMeaning(S,o);return rm&&rm.kind=='booking'?rm.value:''};
function bookingCheck({rows,cur,after,me}){const out=[];
 for(const r of rows){if(r.attr!='booking_entity')continue;const u=after.ents[me];
  if(!u||u.role!='Finance')out.push({row:r,why:'Only Finance can set the Booking Entity'})}
 return out}

/* ---- T8: pipeline as of a date, and comparison ---- */
const asOfT=d=>d+'T23:59Z';
const quarterOf=d=>{const m=/^(\d{4})-(\d{2})/.exec(String(d||''));return m?m[1]+'-Q'+(Math.floor((+m[2]-1)/3)+1):''};
function pipelineAt(core,date,me){const st=core.stateAt(asOfT(date),me);
 const opps=Object.values(st.ents).filter(e=>e.kind=='opportunity'&&canSee(st,e,me)).map(o=>({id:o.id,name:o.name,account:(st.ents[linkTo(st,o.id,'for_account')]||{}).name||'',territory:territoryOf(st,o)||'(none)',stage:o.stage||'',amount:numv(o.amount),close_date:o.close_date||'',owner:o.owner}));
 const groups={};for(const o of opps){const k=o.territory+'|'+o.stage;const g=groups[k]??={territory:o.territory,stage:o.stage,count:0,amount:0};g.count++;g.amount+=o.amount}
 return{date,opps,groups:Object.values(groups).sort((a,b)=>a.territory.localeCompare(b.territory)||(STAGE_ORDER(a.stage)-STAGE_ORDER(b.stage)))}}
const STAGE_ORDER=s=>{const r=(DATA.stages||[]).find(x=>x.stage==s);return r?+r.order:99};
function comparePipeline(a,b){const A=Object.fromEntries(a.opps.map(o=>[o.id,o])),out=[];const qa=quarterOf(a.date);
 for(const nb of b.opps){const oa=A[nb.id];if(!oa)continue;const flags=[];
  if(oa.close_date&&quarterOf(oa.close_date)==qa&&quarterOf(nb.close_date)!=qa)flags.push('close date moved out of the quarter');
  if(nb.amount<oa.amount)flags.push('amount dropped');
  if(flags.length)out.push({a:oa,b:nb,flags})}
 return out}

/* ---- T13: marketing enrichment feed ---- */
const ENRICH_FIELDS=['title','phone','mobile'];
const ENRICH_SOURCE='Enrichment feed';
function findContact(S,r){const em=(r.email||'').trim().toLowerCase();const cons=Object.values(S.ents).filter(e=>e.kind=='contact');
 return(em&&cons.find(c=>(c.email||'').toLowerCase()==em))||(r.name&&cons.filter(c=>c.name==r.name.trim()).length==1&&cons.find(c=>c.name==r.name.trim()))||null}
