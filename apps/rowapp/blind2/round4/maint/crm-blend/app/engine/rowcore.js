/* rowcore.js (BLEND engine addition, pack-agnostic): a writable row store inside the page.
   It ports the kernel's admit() path to the browser so the page can change the store through the same door:
   the dictionary is the gate (refuse unknown attrs and bad types; hold blanks without meaning, codes outside
   the domain, and in-batch conflicts), then rowapp's transition gate (rules.csv paths, guards and '(new)' starts,
   evaluated on the after state with computed fields), then one entity's change is one unit, then
   replace-and-archive with source, origin, approval and learned time on every row. Page batches persist in
   localStorage as their staged rows and are replayed through the gate on load, so nothing bypasses it.
   Depends on expr.js (parse/ev/X/num). Knows nothing about accounting. */
const RowCore=(DATA,{storageKey='rowcore',check=null}={})=>{
 const DIC=Object.fromEntries(DATA.dictionary.map(d=>[d.attr,d]));
 const allowed=a=>(DIC[a]?.allowed||'').split('|').map(s=>s.trim()).filter(Boolean);
 const EDGE_ATTRS=['from','kind','to','rule'];
 let nextId=Math.max(0,...DATA.store.map(r=>r.id))+1;
 const pad=n=>String(n).padStart(2,'0');
 const iso=d=>`${d.getUTCFullYear()}-${pad(d.getUTCMonth()+1)}-${pad(d.getUTCDate())}T${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}Z`;
 const times=()=>[...new Set(DATA.store.map(r=>r.learned_at).concat(DATA.holds.map(h=>h.held_at)))].sort();
 function nextTime(){const ts=times(),last=ts[ts.length-1];const d=new Date(Date.parse(last.replace('Z',':00Z'))+60000);
  const now=new Date();return iso(now>d?now:d)}

 /* state as believed at recorded time t (archive rows superseded by then are not current) */
 function stateAt(t,me){const ents={},edges={};
  for(const r of DATA.store){if(t&&(r.learned_at>t||(r.superseded_at&&r.superseded_at<=t)))continue;if(!t&&r.superseded_at)continue;
   if(r.entity.startsWith('edge:'))(edges[r.entity]??={})[r.attr]=r.value;
   else{(ents[r.entity]??={id:r.entity,_meta:{}})[r.attr]=r.value??'';ents[r.entity]._meta[r.attr]=r}}
  return finish(ents,edges,me)}
 function finish(ents,edges,me){const incoming={},outgoing={};
  for(const[id,ed]of Object.entries(edges)){(incoming[ed.to+'|'+ed.kind]??=[]).push(ed.from);(outgoing[ed.from]??=[]).push({...ed,id})}
  const ctx={today:DATA.today,app:DATA.app,me:me||'',ents,incoming,outgoing,edges};
  for(const cf of DATA.computed){const ex=X(cf.expr);for(const e of Object.values(ents))if(e.kind==cf.kind){try{e[cf.name]=ev(ex,e,ctx)}catch(err){e[cf.name]=''}}}
  return ctx}

 function typeOk(t,v){const x=v.trim();if(t=='text'||t=='code')return true;
  if(t=='integer')return /^-?\d+$/.test(x);
  if(t=='decimal')return /^-?\d+(\.\d+)?$/.test(x);
  if(t=='date'){if(!/^\d{4}-\d{2}-\d{2}$/.test(x))return false;const p=x.split('-').map(Number),d=new Date(Date.UTC(p[0],p[1]-1,p[2]));return d.getUTCMonth()==p[1]-1&&d.getUTCDate()==p[2]}
  return false}

 /* the gate. rows: [{entity,attr,value}]. Returns {ok, refused:[...], held:[{row,code,why}], keep:[rows]} */
 function gate(rows,me,source,resolve,date){const refused=[],held=[];const kheld=new Set();
  rows=rows.map(r=>({...r,value:r.value==null?'':String(r.value)}));
  const vals={};for(const r of rows)(vals[r.entity+'|'+r.attr]??=new Set()).add(r.value);
  rows.forEach((r,i)=>{if(r.entity.startsWith('edge:')&&EDGE_ATTRS.includes(r.attr))return;const d=DIC[r.attr];
   if(!d){refused.push(`'${r.attr}' has no dictionary entry, so the gate refuses the whole change (C3)`);return}
   if(vals[r.entity+'|'+r.attr].size>1){held.push({row:r,code:'HOLD-CONFLICT',why:`two values for ${r.attr} in one change; this one says '${r.value}'`});kheld.add(i);return}
   if(r.value.trim()===''){if(!d.blank_meaning){held.push({row:r,code:'HOLD-BLANK',why:`a blank '${r.attr}' has no declared meaning`});kheld.add(i)}return}
   if(!typeOk(d.type,r.value)){refused.push(`'${r.value}' is not a valid ${d.type} for '${r.attr}'`);return}
   if(d.type=='code'&&d.allowed&&!allowed(r.attr).includes(r.value)){held.push({row:r,code:'HOLD-UNKNOWN-CODE',why:`'${r.value}' is outside the declared domain of '${r.attr}'`});kheld.add(i)}});
  if(refused.length)return{ok:false,refused,held:[],keep:[]};
  // after state: current values + this change's rows that the dictionary gate keeps, links included
  const cur=stateAt(null,me);const ents={},edges={...cur.edges};
  for(const[id,e]of Object.entries(cur.ents)){const c={...e};ents[id]=c}
  rows.forEach((r,i)=>{if(kheld.has(i))return;if(r.entity.startsWith('edge:'))(edges[r.entity]={...(edges[r.entity]||{})})[r.attr]=r.value;
   else{(ents[r.entity]??={id:r.entity,_meta:{}})[r.attr]=r.value}});
  for(const e of Object.values(ents))for(const cf of DATA.computed)if(cf.kind==e.kind)delete e[cf.name];
  const after=finish(ents,edges,me);
  // BLEND: two sources disagree about a fact (dictionary disagree=hold): the change waits for a person, unless it is a resolution
  rows.forEach((r,i)=>{if(kheld.has(i)||resolve||r.entity.startsWith('edge:')||!(DATA.disagree||[]).includes(r.attr))return;
   if((DATA.human_first||[]).includes(r.attr)&&/^(Page: |Resolved by |Territory change by )/.test(source))return;   // MAINT T13: a person's correction replaces imported values; only machines are held
   const before=cur.ents[r.entity];if(!before||before[r.attr]===undefined)return;const m=before._meta[r.attr];
   if(m&&m.source!=source&&before[r.attr]!=r.value)held.push({row:r,code:'HOLD-CONFLICT',why:`${m.source} says '${before[r.attr]}', ${source} says '${r.value}'; a person must resolve it`})});
  const ruled=new Set(DATA.rules.map(r=>r.attr));
  rows.forEach((r,i)=>{if(kheld.has(i)||!ruled.has(r.attr)||r.entity.startsWith('edge:'))return;const before=cur.ents[r.entity];const e=after.ents[r.entity];
   const ok=x=>!x.requires||ev(X(x.requires),e,after);
   if(!before||before[r.attr]===undefined){const starts=DATA.rules.filter(x=>x.attr==r.attr&&x.from=='(new)'&&x.mode!='guard');
    if(starts.length&&!starts.some(x=>(x.to==r.value||x.to=='*')&&ok(x)))held.push({row:r,code:'HOLD-TRANSITION',why:`a new record can't start with ${r.attr} '${r.value}'`});return}
   const old=before[r.attr];if(old===r.value)return;
   const m=DATA.rules.filter(x=>x.attr==r.attr&&x.from!='(new)'&&(x.from==old||x.from=='*')&&(x.to==r.value||x.to=='*'));
   const paths=m.filter(x=>x.mode!='guard'),guards=m.filter(x=>x.mode=='guard');
   if(!paths.length){held.push({row:r,code:'HOLD-TRANSITION',why:`no rule allows ${r.attr} from '${old}' to '${r.value}'`});return}
   const g=guards.find(x=>!ok(x));if(g){held.push({row:r,code:'HOLD-TRANSITION',why:g.message||'requires '+g.requires});return}
   const fail=paths.filter(x=>!ok(x));if(fail.length==paths.length)held.push({row:r,code:'HOLD-TRANSITION',why:fail[0].message||'requires '+fail[0].requires})});
  // MAINT: pack-specific business checks (approvals, access, closing rules) run on the after state, through the same door
  if(check){for(const h of check({rows:rows.filter((r,i)=>!kheld.has(i)),cur,after,me,source,resolve,date,held})||[]){if(!held.some(x=>x.row===h.row))held.push({row:h.row,code:h.code||'HOLD-RULE',why:h.why})}}
  // one entity's change is one unit: if any part is held, the rest of that entity's change waits with it
  const blocked={};for(const h of held)blocked[h.row.entity]??=h.why;
  const heldRows=new Set(held.map(h=>h.row));const keep=[];
  for(const r of rows){if(heldRows.has(r))continue;
   const from=r.entity.startsWith('edge:')?(rows.find(x=>x.entity==r.entity&&x.attr=='from')||{}).value:null;
   const why=blocked[r.entity]||(from&&blocked[from]);
   if(why)held.push({row:r,code:'HOLD-TRANSITION',why:'waits with this record\'s held change: '+why});
   else keep.push(r)}
  return{ok:held.length==0,refused:[],held,keep}}

 /* admit one change as one unit, at one recorded moment */
 let pageBatch=0;
 function commit(rows,{source,origin='supplied',at,me,label,resolve=false,persist=true,date}={}){
  date=date||DATA.today;const g=gate(rows,me,source,resolve,date);at=at||nextTime();const batch='page-'+(++pageBatch);
  if(g.refused.length){DATA.receipts.push({run:batch,step:1,name:'refuse admission unit',check:'dictionary',result:'fail',detail:g.refused.join('; ')});return{...g,at,batch}}
  for(const h of g.held)DATA.holds.push({batch,source_row:label||'page',entity:h.row.entity,attr:h.row.attr,value:h.row.value,code:h.code,reason:h.why,held_at:at,source});
  let admitted=0;
  for(const r of g.keep){const cur=DATA.store.find(x=>x.entity==r.entity&&x.attr==r.attr&&!x.superseded_at);
   const d=DIC[r.attr];const v=r.value.trim()===''&&d?.blank_meaning?null:r.value;
   if(cur&&cur.value===v&&cur.source===source&&cur.origin===origin)continue;   // corroboration: nothing new
   if(cur){cur.superseded_at=at;cur.superseded_by=nextId}
   DATA.store.push({id:nextId++,entity:r.entity,attr:r.attr,value:v,source,origin,approval:['observed','supplied'].includes(origin)?'approved':'proposed',learned_at:at,superseded_at:null,valid_from:null,batch});admitted++}
  DATA.batches.push({batch,learned_at:at,admitted,held:g.held.length,label:label||'',source});
  if(persist){try{const log=JSON.parse(localStorage.getItem(storageKey)||'[]');log.push({rows,source,origin,at,me,label,resolve,date});localStorage.setItem(storageKey,JSON.stringify(log))}catch(e){}}
  return{...g,at,batch,admitted}}
 function replay(){let log=[];try{log=JSON.parse(localStorage.getItem(storageKey)||'[]')}catch(e){}
  for(const b of log)commit(b.rows,{...b,persist:false});return log.length}
 function reset(){try{localStorage.removeItem(storageKey)}catch(e){}}
 function exportCsv(){const q=v=>v==null?'':/[",\n]/.test(String(v))?'"'+String(v).replace(/"/g,'""')+'"':String(v);
  const out=['batch,learned_at,entity,attr,value,source,origin,valid_from'];
  for(const r of DATA.store.filter(r=>r.batch&&String(r.batch).startsWith('page-')).sort((a,b)=>a.id-b.id))out.push([r.batch,r.learned_at.replace('Z',''),r.entity,r.attr,r.value,r.source,r.origin,''].map(q).join(','));
  return out.join('\n')}
 return{DIC,allowed,stateAt,gate,commit,replay,reset,exportCsv,times,nextTime}};
