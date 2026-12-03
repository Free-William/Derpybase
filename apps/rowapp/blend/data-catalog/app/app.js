/* Atlas Catalog: the app-specific screens. All business data and state live in the row store (rowcore.js);
   every change goes through core.commit(), so dictionary.csv, rules.csv and the kernel's holds decide it. */
const $=id=>document.getElementById(id);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const core=RowCore(DATA,{storageKey:'atlas-catalog-v1'});
const replayed=core.replay();
const APP=DATA.app;
let ME=(()=>{try{return localStorage.getItem('atlas-me')||'person:leo'}catch(e){return'person:leo'}})();
let T=null,S=null,VIEW=(location.hash.slice(1)||'home'),RV='all',Q='',FAC={},SORT={c:'name',d:1},OPEN=null,TAB='overview',HOLDF='',AQ='',FOCUS='asset:mart.customer_360',DEPTH=3,GQ='';
const isLive=()=>T==null;
const name=id=>{const e=S.ents[id];return e?(e.name||id):(id||'')};
const fq=id=>{const e=S.ents[id];if(!e||e.kind!='asset')return name(id);const p=e.parent&&S.ents[e.parent];return p&&p.asset_type!='Database'?name(e.parent)+'.'+e.name:e.name};
const kind=k=>Object.values(S.ents).filter(e=>e.kind==k);
const assets=()=>kind('asset');
const when=t=>t?t.replace('T',' ').replace('Z',''):'';
const addDays=(d,n)=>{const x=new Date(d+'T00:00:00Z');x.setUTCDate(x.getUTCDate()+n);return x.toISOString().slice(0,10)};
const role=id=>(S.ents[id]||{}).role||'';
function refresh(){S=core.stateAt(T,ME);render()}
function toast(m,bad){const t=$('toast');t.textContent=m;t.className='toast'+(bad?' bad':'');t.style.display='block';clearTimeout(t._h);t._h=setTimeout(()=>t.style.display='none',4500)}
let LAST=null,DEP={};
/* one door: every user action is one change to the store, gated */
function act(rows,label){
 if(!isLive()){toast('Move the clock back to Live to make changes',true);return null}
 const r=core.commit(rows,{source:'Atlas page ('+name(ME)+')',me:ME,label});
 if(r.refused.length){LAST={bad:true,msg:'Refused: '+r.refused[0]};toast(LAST.msg,true)}
 else if(r.held.length){const h=r.held.find(h=>!h.why.startsWith('waits'))||r.held[0];LAST={bad:true,msg:'Held ('+h.code+'): '+h.why};toast(LAST.msg,true)}
 else{LAST={bad:false,msg:label+' - saved at '+when(r.at)};toast(LAST.msg)}
 refresh();return r}
const ST={'Certified':'p-ok','Approved':'p-ok','Granted':'p-ok','Resolved':'p-ok','Under review':'p-blue','In progress':'p-amb','Candidate':'','Draft':'','Requested':'p-vio','Open':'p-amb','Deprecated':'p-bad','Retired':'p-bad','Denied':'p-bad','Revoked':'p-bad'};
const pill=(s,cls)=>s?`<span class="pill ${cls??ST[s]??''}">${esc(s)}</span>`:'';
const CLS={Public:'p-ok',Internal:'p-blue',Confidential:'p-amb',Restricted:'p-bad'};
const clsPill=c=>c?pill(c,CLS[c]):'<span class="pill">Unclassified</span>';
const ICON={Database:'DB',Schema:'SC',Table:'TB',View:'VW',Column:'C',Report:'RP',Dashboard:'DS',Pipeline:'PL','Data product':'DP'};
const ico=t=>`<span class="ico" title="${esc(t)}">${ICON[t]||'?'}</span>`;
const score=v=>v===''||v==null?'<span class="sub">-</span>':`<span class="score" style="background:var(${+v>=+APP.cert_min_quality?'--okbg':+v>=70?'--amberbg':'--warnbg'});color:var(${+v>=+APP.cert_min_quality?'--ok':+v>=70?'--amber':'--warn'})">${esc(v)}</span>`;
const pct=v=>Math.round(num(v));
const proposedRows=()=>DATA.store.filter(r=>!r.superseded_at&&r.approval=='proposed'&&(!T||r.learned_at<=T));

/* ---------- header & nav ---------- */
$('title').textContent=APP.title;$('entity').textContent=APP.subtitle;
const people=()=>kind('person').sort((a,b)=>a.name.localeCompare(b.name));
function header(){const times=core.times();const sl=$('asof');sl.min=0;sl.max=times.length-1;sl.value=T==null?times.length-1:times.indexOf(T);
 $('asofLabel').textContent=T==null?'Live':when(T);
 $('banner').className='banner'+(T==null?'':' on');$('banner').style.display=T==null?'none':'block';
 $('banner').innerHTML=T==null?'':`Viewing the catalog as it was believed at <b>${esc(when(T))}</b>, replayed from the store's recorded-time clock. Changes are disabled. <button class="btn sm ghost" id="live2">Back to live</button>`;
 if($('live2'))$('live2').onclick=()=>{T=null;refresh()};
 $('me').innerHTML=people().map(p=>`<option value="${esc(p.id)}" ${p.id==ME?'selected':''}>${esc(p.name)} - ${esc(p.role)}</option>`).join('')}
$('asof').oninput=e=>{const times=core.times();const i=+e.target.value;T=i>=times.length-1?null:times[i];refresh()};
$('live').onclick=()=>{T=null;refresh()};
$('me').onchange=e=>{ME=e.target.value;try{localStorage.setItem('atlas-me',ME)}catch(_){};refresh();toast('Now acting as '+name(ME))};
$('theme').onclick=()=>{const r=document.documentElement;r.dataset.theme=r.dataset.theme=='dark'?'':'dark'};
$('gq').oninput=e=>{Q=e.target.value;RV='all';VIEW='catalog';render()};
document.addEventListener('keydown',e=>{if(e.key=='/'&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)){e.preventDefault();$('gq').focus()}if(e.key=='Escape'&&OPEN){OPEN=null;drawWs()}});
const NAV=[['home','Home'],['catalog','Catalog'],['lineage','Lineage'],['glossary','Business glossary'],['domains','Domains'],['inbox','My work'],['issues','Data quality'],['requests','Access requests'],['holds','Held changes'],['audit','Audit trail'],['rules','Rules & dictionary']];
function inbox(){const mine=a=>a.steward==ME||a.owner==ME||role(ME)=='Governance lead';
 return{props:proposedRows().filter(r=>{const e=S.ents[r.entity]||{};const host=e.asset_type=='Column'?S.ents[e.parent]||{}:e;return host.steward==ME||e.steward==ME||role(ME)=='Governance lead'}),
  certify:assets().filter(a=>a.status=='Under review'&&(a.steward==ME||role(ME)=='Governance lead')),
  terms:kind('glossary').filter(g=>g.status=='Under review'&&g.steward!=ME&&(role(ME)=='Governance lead'||(S.ents[g.domain]||{}).lead==ME)),
  reqs:kind('request').filter(r=>r.status=='Requested'&&(S.ents[r.asset]||{}).owner==ME||r.status=='Requested'&&(S.ents[(S.ents[r.asset]||{}).parent]||{}).owner==ME),
  issues:kind('issue').filter(i=>i.is_open&&(i.assignee==ME||!i.assignee&&mine(S.ents[i.asset]||{}))),
  risk:assets().filter(a=>(a.cert_at_risk||a.review_overdue)&&mine(a))}}
function nav(){const ib=inbox();const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const cnt={catalog:assets().filter(a=>a.asset_type!='Column').length,glossary:kind('glossary').length,inbox:Object.values(ib).reduce((s,x)=>s+x.length,0),issues:kind('issue').filter(i=>i.is_open).length,requests:kind('request').filter(r=>r.status=='Requested').length,holds:holds.length};
 $('nav').innerHTML='<h4>Discover</h4>'+NAV.map(([id,l],i)=>(i==5?'<h4>Govern</h4>':i==8?'<h4>Control</h4>':'')+`<button data-v="${id}" class="${VIEW==id?'on':''}">${l}${cnt[id]!=null?`<span class="cnt ${(id=='holds'||id=='inbox')&&cnt[id]?'bad':''}">${cnt[id]}</span>`:''}</button>`).join('')}
$('nav').onclick=e=>{const b=e.target.closest('button');if(!b)return;VIEW=b.dataset.v;try{history.replaceState(null,'','#'+VIEW)}catch(_){};render()};

/* ---------- home ---------- */
function trend(){return core.times().map(t=>{const c=core.stateAt(t);const a=Object.values(c.ents).filter(e=>e.kind=='asset'&&e.asset_type!='Column');return{t,c:a.filter(e=>e.status=='Certified').length,r:a.filter(e=>e.status=='Under review').length,n:a.length}})}
function lineChart(pts){const W=560,H=180,L=30,B=24,R=10,Tp=10,n=Math.max(1,...pts.map(p=>p.n));const x=i=>L+(W-L-R)*(pts.length<2?.5:i/(pts.length-1)),y=v=>H-B-(H-B-Tp)*v/n;
 const path=k=>pts.map((p,i)=>(i?'L':'M')+x(i).toFixed(1)+','+y(p[k]).toFixed(1)).join('');const cur=T==null?pts.length-1:pts.findIndex(p=>p.t==T);
 return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Certified and in-review assets over recorded time">
 ${[0,.5,1].map(f=>`<line x1="${L}" x2="${W-R}" y1="${y(n*f)}" y2="${y(n*f)}" stroke="currentColor" opacity=".12"/><text x="${L-6}" y="${y(n*f)+4}" font-size="10" text-anchor="end" opacity=".6">${Math.round(n*f)}</text>`).join('')}
 <path d="${path('n')}" fill="none" stroke="var(--soft)" stroke-width="1.5" opacity=".5"/><path d="${path('r')}" fill="none" stroke="var(--blue)" stroke-width="2" stroke-dasharray="4 3"/><path d="${path('c')}" fill="none" stroke="var(--ok)" stroke-width="2.5"/>
 ${pts.map((p,i)=>`<circle cx="${x(i)}" cy="${y(p.c)}" r="${i==cur?5:2.5}" fill="var(--ok)"><title>${esc(when(p.t))}: ${p.c} certified, ${p.r} in review, ${p.n} cataloged</title></circle>`).join('')}
 ${pts.map((p,i)=>i%2==0?`<text x="${x(i)}" y="${H-6}" font-size="10" text-anchor="middle" opacity=".6">${esc(p.t.slice(5,10))}</text>`:'').join('')}</svg>
 <div class="sub" style="margin:4px 0 0"><span style="color:var(--ok)">━</span> certified &nbsp; <span style="color:var(--blue)">┅</span> in review &nbsp; <span style="opacity:.6">━</span> cataloged. Each point is replayed from the rows as they stood then.</div>`}
function home(){const A=assets().filter(a=>a.asset_type!='Column'),cols=assets().filter(a=>a.asset_type=='Column');
 const cert=A.filter(a=>a.status=='Certified'),comp=A.reduce((s,a)=>s+num(a.completeness),0)/Math.max(1,A.length);
 const piiC=cols.filter(c=>c.pii=='Yes'),unassessed=cols.filter(c=>c.pii=='');const iss=kind('issue').filter(i=>i.is_open);const props=proposedRows();const holds=DATA.holds.filter(h=>!T||h.held_at<=T);
 const risk=A.filter(a=>a.cert_at_risk),od=A.filter(a=>a.review_overdue),un=A.filter(a=>!a.owner&&!['Schema'].includes(a.asset_type)),crit=iss.filter(i=>i.crit_open);
 const doms=kind('domain');const byType={};for(const a of A)byType[a.asset_type]=(byType[a.asset_type]||0)+1;
 return `<h1>Governance overview</h1><p class="sub">${esc(APP.org_name)} · ${A.length} assets and ${cols.length} columns cataloged across ${new Set(A.map(a=>a.system)).size} systems · today ${esc(DATA.today)}</p>
 <div class="grid g4">
 <div class="card kpi"><div class="l">Certified assets</div><div class="v">${cert.length}<span class="sub" style="font-size:14px"> / ${A.length}</span></div><div class="bar" style="margin-top:8px"><i style="width:${cert.length/A.length*100}%;background:var(--ok)"></i><i style="width:${A.filter(a=>a.status=='Under review').length/A.length*100}%;background:var(--blue)"></i></div><div class="d">${A.filter(a=>a.status=='Under review').length} in review · ${risk.length} at risk</div></div>
 <div class="card kpi"><div class="l">Documentation completeness</div><div class="v">${Math.round(comp)}%</div><div class="d">description, owner, steward, class, term, domain</div></div>
 <div class="card kpi"><div class="l">Personal data</div><div class="v">${piiC.length}<span class="sub" style="font-size:14px"> PII columns</span></div><div class="d">${unassessed.length} columns not yet assessed</div></div>
 <div class="card kpi"><div class="l">Open quality issues</div><div class="v" style="color:${crit.length?'var(--warn)':'inherit'}">${iss.length}</div><div class="d">${crit.length} critical · ${props.length} AI suggestions pending · ${holds.length} held</div></div></div>
 <div class="grid g3" style="margin-top:14px"><div class="card"><h2>Certification over recorded time</h2>${lineChart(trend())}</div>
 <div class="card"><h2>Needs attention</h2><ul class="feed">
 ${risk.map(a=>`<li data-r="${esc(a.id)}" style="cursor:pointer">${pill('At risk','p-bad')} <b>${esc(fq(a.id))}</b> is certified but ${a.open_critical?'has an open critical issue':a.deprecated_up?'reads from a deprecated asset':'quality fell to '+esc(a.quality_score)}</li>`).join('')}
 ${od.map(a=>`<li data-r="${esc(a.id)}" style="cursor:pointer">${pill('Review due','p-amb')} <b>${esc(fq(a.id))}</b> recertification was due ${esc(a.review_due)}</li>`).join('')}
 ${crit.map(i=>`<li data-r="${esc(i.asset)}" style="cursor:pointer">${pill('Critical','p-bad')} ${esc(i.name)} on <b>${esc(fq(i.asset))}</b></li>`).join('')}
 ${props.slice(0,4).map(p=>`<li data-r="${esc(p.entity)}" style="cursor:pointer">${pill('AI draft','p-vio')} <b>${esc(fq(p.entity))}</b>: ${esc(p.attr.replace('_',' '))} suggested by ${esc(p.source)}</li>`).join('')}
 ${un.slice(0,4).map(a=>`<li data-r="${esc(a.id)}" style="cursor:pointer">${pill('Unowned')} <b>${esc(fq(a.id))}</b> has no data owner</li>`).join('')}
 <li><a href="#holds" data-go="holds">${holds.length} change${holds.length==1?'':'s'} held at the gate</a></li></ul></div></div>
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>Domains</h2><table><thead><tr><th>Domain</th><th>Lead</th><th class="n">Assets</th><th class="n">Terms</th><th style="width:35%">Certified</th></tr></thead><tbody>
 ${doms.map(d=>`<tr class="click" data-dom="${esc(d.id)}"><td><b>${esc(d.name)}</b></td><td>${esc(name(d.lead))}</td><td class="n">${d.assets}</td><td class="n">${d.glossary_terms}</td><td><div class="bar"><i style="width:${num(d.cert_pct)}%;background:var(--ok)"></i></div><span class="sub" style="font-size:11px">${pct(d.cert_pct)}%</span></td></tr>`).join('')}</tbody></table></div>
 <div class="card"><h2>Inventory by type</h2>${Object.entries(byType).sort((a,b)=>b[1]-a[1]).map(([t,n])=>`<div style="display:flex;align-items:center;gap:8px;margin:5px 0">${ico(t)}<span style="width:110px">${esc(t)}</span><div class="bar" style="flex:1"><i style="width:${n/Math.max(...Object.values(byType))*100}%;background:var(--acc)"></i></div><b style="width:24px;text-align:right">${n}</b></div>`).join('')}
 <h3>Recent activity</h3><ul class="feed">${DATA.store.filter(r=>(!T||r.learned_at<=T)&&!r.entity.startsWith('edge:')).sort((a,b)=>b.learned_at.localeCompare(a.learned_at)||b.id-a.id).slice(0,6).map(r=>`<li><b>${esc(fq(r.entity))}</b> ${esc(r.attr.replace(/_/g,' '))} → ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(when(r.learned_at))}</span></li>`).join('')}</ul></div></div>`}

/* ---------- catalog ---------- */
const FACETS=[['asset_type','Type'],['domain_eff','Domain'],['status','Status'],['eff_class','Classification'],['system','System']];
const facetVal=(e,f)=>f=='domain_eff'?name(e[f])||'(none)':e[f]||'(none)';
function catalog(){const v=DATA.views.find(x=>x.id==RV)||DATA.views[0];
 const base=assets().filter(e=>!v.filter||ev(X(v.filter),e,S)).filter(e=>!Q||[e.name,fq(e.id),e.description,e.tags,e.asset_type,e.system,name(e.owner),name(e.steward),...kind('glossary').filter(g=>(S.outgoing[e.id]||[]).some(l=>l.kind=='means'&&l.to==g.id)).map(g=>g.name)].join(' ').toLowerCase().includes(Q.toLowerCase()));
 const rows=base.filter(e=>FACETS.every(([f])=>!FAC[f]||facetVal(e,f)==FAC[f]));
 rows.sort((a,b)=>{const x=a[SORT.c],y=b[SORT.c];return(typeof x=='number'?x-y:String(x??'').localeCompare(String(y??'')))*SORT.d});
 const counts=f=>{const m={};for(const e of base)m[facetVal(e,f)]=(m[facetVal(e,f)]||0)+1;return Object.entries(m).sort()};
 return `<h1>Catalog</h1><p class="sub">Search across names, descriptions, tags, people and glossary terms. Saved views are rows in views.csv, filtered with the same expression language as the rules.</p>
 <div class="tabs">${DATA.views.map(x=>`<button data-rv="${esc(x.id)}" class="${x.id==v.id?'on':''}">${esc(x.label)} <span class="sub">${assets().filter(e=>!x.filter||ev(X(x.filter),e,S)).length}</span></button>`).join('')}</div>
 <div class="facets"><div class="facet card" style="padding:8px 12px">${FACETS.map(([f,l])=>`<h4>${l}</h4>${counts(f).map(([k,n])=>`<label data-fac="${f}" data-fv="${esc(k)}" style="${FAC[f]==k?'font-weight:700;color:var(--acc)':''}">${esc(k)} <span>${n}</span></label>`).join('')}`).join('')}${Object.keys(FAC).some(k=>FAC[k])?'<button class="btn sm ghost" id="clearfac" style="margin-top:8px">Clear filters</button>':''}</div>
 <div><div class="tools"><input class="s" id="q" placeholder="Filter this list" value="${esc(Q)}" aria-label="Filter assets" style="width:280px"><span class="sub">${rows.length} shown</span><span class="sp" style="flex:1"></span>${isLive()?'<button class="btn" id="newasset">Register asset</button>':''}</div>
 <div id="newform"></div>
 <div class="tbl"><table id="atable"><thead><tr>${[['name','Asset'],['status','Status'],['eff_class','Class'],['domain_eff','Domain'],['owner','Owner'],['steward','Steward'],['quality_score','Quality'],['completeness','Complete']].map(([c,l])=>`<th data-sort="${c}">${l}${SORT.c==c?(SORT.d>0?' ▲':' ▼'):''}</th>`).join('')}</tr></thead><tbody>
 ${rows.map(e=>`<tr class="click" data-r="${esc(e.id)}"><td>${ico(e.asset_type)}<b>${esc(fq(e.id))}</b> <span class="sub">${esc(e.system)}</span>${e.cert_at_risk?' '+pill('At risk','p-bad'):''}${e.pii=='Yes'||e.pii_cols>0?' '+pill('PII','p-amb'):''}${Object.values(e._meta).some(m=>m.approval=='proposed')?' '+pill('AI draft','p-vio'):''}
 <div class="sub" style="margin:2px 0 0;font-size:12px;max-width:520px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(e.description||'No description')}</div></td>
 <td>${pill(e.status)}</td><td>${clsPill(e.eff_class)}</td><td>${esc(name(e.domain_eff))}</td><td>${esc(name(e.owner))}</td><td>${esc(name(e.steward))}</td><td>${score(e.quality_score)}</td><td><div class="bar" style="width:60px"><i style="width:${num(e.completeness)}%;background:var(--acc)"></i></div></td></tr>`).join('')||'<tr><td colspan="8" class="empty">No assets match</td></tr>'}</tbody></table></div></div></div>`}
function newAssetForm(){const parents=assets().filter(a=>['Database','Schema'].includes(a.asset_type));
 $('newform').innerHTML=`<div class="card" style="margin-bottom:12px"><h2>Register an asset</h2><div class="form">
 <label>Name<input class="s" id="na_name"></label><label>Type<select class="s" id="na_type">${core.allowed('asset_type').map(t=>`<option>${t}</option>`).join('')}</select></label>
 <label>System<select class="s" id="na_sys">${core.allowed('system').map(t=>`<option>${t}</option>`).join('')}</select></label>
 <label>Parent<select class="s" id="na_parent"><option value="">(none)</option>${parents.map(p=>`<option value="${esc(p.id)}">${esc(fq(p.id))}</option>`).join('')}</select></label>
 <label>Domain<select class="s" id="na_dom"><option value="">(none)</option>${kind('domain').map(d=>`<option value="${esc(d.id)}">${esc(d.name)}</option>`).join('')}</select></label>
 <label style="grid-column:span 2">Description<input class="s" id="na_desc"></label><button class="btn" id="na_go">Register</button></div></div>`;
 $('na_go').onclick=()=>{const nm=$('na_name').value.trim(),par=$('na_parent').value;const id='asset:'+(par?par.split(':')[1]+'.':'new.')+(nm.toLowerCase().replace(/[^a-z0-9_]+/g,'_')||'unnamed_'+Date.now()%10000);
  const rows=[['kind','asset'],['name',nm],['asset_type',$('na_type').value],['system',$('na_sys').value],['status','Candidate'],['owner',''],['steward',''],['classification',''],['pii',''],['description',$('na_desc').value],['created_by',ME]].map(([a,v])=>({entity:id,attr:a,value:v}));
  if(par)rows.push(...edgeRows(id,'part_of',par));if($('na_dom').value)rows.push(...edgeRows(id,'in_domain',$('na_dom').value));
  const r=act(rows,'Asset registered');if(r&&!r.held.length){OPEN=id;TAB='overview';drawWs()}}}
const edgeRows=(from,k,to)=>{const id='edge:'+from.split(':').slice(1).join(':')+'>'+k+'>'+to.split(':').slice(1).join(':');return[['from',from],['kind',k],['to',to],['rule','set on the Atlas page by '+name(ME)]].map(([a,v])=>({entity:id,attr:a,value:v}))};
const edgesOf=(from,k)=>Object.entries(S.edges).filter(([id,e])=>e.from==from&&e.kind==k).map(([id,e])=>({id,...e}));

/* ---------- lineage ---------- */
function graph(focus,depth){const nodes=new Map([[focus,0]]);const edges=[];
 const walk=(id,lvl,dir)=>{if(Math.abs(lvl)>=depth)return;const nb=dir<0?(S.outgoing[id]||[]).filter(l=>l.kind=='reads_from').map(l=>l.to):(S.incoming[id+'|reads_from']||[]);
  for(const n of nb){dir<0?edges.push([n,id]):edges.push([id,n]);if(!nodes.has(n)){nodes.set(n,lvl+dir);walk(n,lvl+dir,dir)}}};
 walk(focus,0,-1);walk(focus,0,1);
 const lv={};for(const[n,l]of nodes)(lv[l]??=[]).push(n);const ks=Object.keys(lv).map(Number).sort((a,b)=>a-b);
 const W=180,H=40,GX=70,GY=16,maxN=Math.max(...Object.values(lv).map(a=>a.length));const pos={};
 ks.forEach((k,ci)=>lv[k].sort().forEach((n,ri)=>{pos[n]={x:20+ci*(W+GX),y:20+ri*(H+GY)+(maxN-lv[k].length)*(H+GY)/2}}));
 const SW=40+ks.length*(W+GX)-GX,SH=40+maxN*(H+GY);const uniq=[...new Set(edges.map(e=>e.join('|')))].map(s=>s.split('|'));
 const svg=`<svg width="${SW}" height="${SH}" role="img" aria-label="Lineage graph">${uniq.map(([a,b])=>{const p=pos[a],q=pos[b];if(!p||!q)return'';const x1=p.x+W,y1=p.y+H/2,x2=q.x,y2=q.y+H/2;const hot=(S.ents[a]||{}).status=='Deprecated';
  return`<path class="e ${hot?'hot':''}" d="M${x1},${y1} C${x1+GX/2},${y1} ${x2-GX/2},${y2} ${x2},${y2}" marker-end="url(#arr)"/>`}).join('')}
  <defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0L10,5L0,10z" fill="currentColor" opacity=".5"/></marker></defs>
  ${[...nodes.keys()].map(n=>{const e=S.ents[n]||{};const p=pos[n];const c={Certified:'var(--ok)',Deprecated:'var(--warn)','Under review':'var(--blue)'}[e.status]||'var(--soft)';
  return`<g class="nd ${n==focus?'focus':''} ${e.status=='Deprecated'?'dep':''}" data-ln="${esc(n)}" transform="translate(${p.x},${p.y})"><rect width="${W}" height="${H}" rx="8"/><circle cx="12" cy="${H/2}" r="4" fill="${c}"/><text x="22" y="16" font-size="12" font-weight="600">${esc(fq(n).slice(0,24))}</text><text x="22" y="31" font-size="10" opacity=".65">${esc((e.asset_type||'')+' · '+(e.status||''))}${e.cert_at_risk?' · at risk':''}</text><title>${esc(fq(n))}: ${esc(e.description||'')}</title></g>`}).join('')}</svg>`;
 return{svg,nodes,down:[...nodes].filter(([n,l])=>l>0).map(([n])=>n),up:[...nodes].filter(([n,l])=>l<0).map(([n])=>n)}}
function lineage(){const g=graph(FOCUS,DEPTH);const tables=assets().filter(a=>a.asset_type!='Column'&&(a.consumers||a.upstreams));
 return `<h1>Lineage &amp; impact</h1><p class="sub">Lineage is link rows (<code>reads_from</code>) from the orchestrator and scanners. Flow runs left to right; click a node to recentre, double-click to open it.</p>
 <div class="tools"><label class="sub">Focus <select class="s" id="focus">${tables.sort((a,b)=>fq(a.id).localeCompare(fq(b.id))).map(a=>`<option value="${esc(a.id)}" ${a.id==FOCUS?'selected':''}>${esc(fq(a.id))}</option>`).join('')}</select></label>
 <label class="sub">Depth <select class="s" id="depth">${[1,2,3,5].map(d=>`<option ${d==DEPTH?'selected':''}>${d}</option>`).join('')}</select></label><button class="btn ghost" data-r="${esc(FOCUS)}">Open asset</button></div>
 <div class="lg" id="lgraph">${g.svg}</div>
 <div class="grid g2" style="margin-top:14px"><div class="card"><h2>Impact: ${g.down.length} downstream</h2><p class="sub">Who to notify before changing or deprecating ${esc(fq(FOCUS))}.</p><table><thead><tr><th>Asset</th><th>Status</th><th>Owner</th><th>Steward</th></tr></thead><tbody>${g.down.map(n=>{const e=S.ents[n];return`<tr class="click" data-r="${esc(n)}"><td>${ico(e.asset_type)}${esc(fq(n))}</td><td>${pill(e.status)}</td><td>${esc(name(e.owner))}</td><td>${esc(name(e.steward))}</td></tr>`}).join('')||'<tr><td colspan="4" class="empty">Nothing reads from it</td></tr>'}</tbody></table></div>
 <div class="card"><h2>Sources: ${g.up.length} upstream</h2><p class="sub">Trust in ${esc(fq(FOCUS))} depends on these.</p><table><thead><tr><th>Asset</th><th>Status</th><th>Quality</th><th>Issues</th></tr></thead><tbody>${g.up.map(n=>{const e=S.ents[n];return`<tr class="click" data-r="${esc(n)}"><td>${ico(e.asset_type)}${esc(fq(n))}</td><td>${pill(e.status)}</td><td>${score(e.quality_score)}</td><td>${e.open_issues||''}</td></tr>`}).join('')||'<tr><td colspan="4" class="empty">No upstream sources</td></tr>'}</tbody></table></div></div>`}

/* ---------- glossary & domains ---------- */
function glossary(){const terms=kind('glossary').filter(g=>!GQ||(g.name+' '+g.definition+' '+g.acronym).toLowerCase().includes(GQ.toLowerCase())).sort((a,b)=>a.name.localeCompare(b.name));
 return `<h1>Business glossary</h1><p class="sub">${kind('glossary').length} terms. A term moves Draft → Under review → Approved; the domain lead or a governance lead approves, never the term's own steward.</p>
 <div class="tools"><input class="s" id="gfilter" placeholder="Filter terms" value="${esc(GQ)}" style="width:260px" aria-label="Filter terms">${isLive()?`<span style="flex:1"></span><input class="s" id="nt_name" placeholder="New term name"><select class="s" id="nt_dom">${kind('domain').map(d=>`<option value="${esc(d.id)}">${esc(d.name)}</option>`).join('')}</select><button class="btn" id="nt_go">Add term</button>`:''}</div>
 <div class="g3e">${terms.map(g=>`<div class="gterm" data-r="${esc(g.id)}"><div style="display:flex;justify-content:space-between;gap:8px"><b>${esc(g.name)}${g.acronym?` <span class="sub">(${esc(g.acronym)})</span>`:''}</b>${pill(g.status)}</div>
 <div style="font-size:13px;margin:6px 0">${g.definition?esc(g.definition):'<span class="sub">No definition yet</span>'}${g._meta.definition?.approval=='proposed'?' '+pill('AI draft','p-vio'):''}</div>
 <div class="sub" style="margin:0;font-size:12px">${esc(name(g.domain))} · steward ${esc(name(g.steward))} · used by ${g.assets_linked} asset${g.assets_linked==1?'':'s'}</div></div>`).join('')}</div>`}
function domains(){return `<h1>Domains</h1><p class="sub">Business domains group assets and terms under an accountable lead.</p><div class="g3e">${kind('domain').map(d=>{const as=assets().filter(a=>a.domain==d.id);return`<div class="card"><h2>${esc(d.name)}</h2><p class="sub">Lead: ${esc(name(d.lead))}</p>
 <div class="kv"><span>Assets</span><b>${d.assets}</b><span>Certified</span><b>${d.certified} (${pct(d.cert_pct)}%)</b><span>Glossary terms</span><b>${d.glossary_terms}</b><span>Open issues</span><b>${as.reduce((s,a)=>s+num(a.open_issues),0)}</b></div>
 <ul class="feed" style="margin-top:8px">${as.map(a=>`<li data-r="${esc(a.id)}" style="cursor:pointer">${ico(a.asset_type)}${esc(fq(a.id))} ${pill(a.status)}</li>`).join('')}</ul></div>`}).join('')}</div>`}

/* ---------- my work, issues, requests ---------- */
function inboxView(){const ib=inbox();const sec=(t,items,f)=>`<div class="card"><h2>${t} <span class="sub">${items.length}</span></h2>${items.length?`<ul class="feed">${items.map(f).join('')}</ul>`:'<div class="empty">Nothing here</div>'}</div>`;
 return `<h1>My work</h1><p class="sub">Stewardship tasks for ${esc(name(ME))} (${esc(role(ME))}), derived from the rows: who owns, stewards and leads what.</p><div class="grid g2">
 ${sec('AI suggestions to review',ib.props,p=>`<li>${pill('AI draft','p-vio')} <b>${esc(fq(p.entity))}</b> ${esc(p.attr.replace('_',' '))}: <i>${esc(p.value)}</i><div style="margin-top:4px"><button class="btn sm" data-acc="${p.id}">Accept</button> <button class="btn sm ghost" data-rej="${p.id}">Reject</button> <button class="btn sm ghost" data-r="${esc(p.entity)}">Open</button></div></li>`)}
 ${sec('Assets awaiting certification',ib.certify,a=>`<li data-r="${esc(a.id)}" style="cursor:pointer">${ico(a.asset_type)}<b>${esc(fq(a.id))}</b> ${score(a.quality_score)} ${a.open_critical?pill('Critical issue','p-bad'):''}</li>`)}
 ${sec('Glossary terms to approve',ib.terms,g=>`<li data-r="${esc(g.id)}" style="cursor:pointer"><b>${esc(g.name)}</b> <span class="sub">steward ${esc(name(g.steward))}</span></li>`)}
 ${sec('Access requests to decide',ib.reqs,r=>`<li><b>${esc(name(r.requester))}</b> wants <b>${esc(fq(r.asset))}</b> ${clsPill(r.asset_class)}<div class="sub" style="margin:2px 0">${esc(r.justification||'No justification given')}</div><a href="#requests" data-go="requests">Decide in Access requests</a></li>`)}
 ${sec('Quality issues',ib.issues,i=>`<li data-r="${esc(i.asset)}" style="cursor:pointer">${pill(i.severity,i.severity=='Critical'?'p-bad':'p-amb')} ${esc(i.name)} <span class="sub">on ${esc(fq(i.asset))}</span></li>`)}
 ${sec('Certifications at risk or overdue',ib.risk,a=>`<li data-r="${esc(a.id)}" style="cursor:pointer"><b>${esc(fq(a.id))}</b> ${a.cert_at_risk?pill('At risk','p-bad'):''}${a.review_overdue?pill('Review overdue','p-amb'):''}</li>`)}</div>`}
function issues(){const is=kind('issue').sort((a,b)=>(a.status=='Resolved')-(b.status=='Resolved')||a.id.localeCompare(b.id));
 return `<h1>Data quality issues</h1><p class="sub">Raised by the quality monitor or by people. An open critical issue blocks certification and puts certified assets at risk (computed.csv).</p>
 <div class="tbl"><table><thead><tr><th>Issue</th><th>Asset</th><th>Severity</th><th>Status</th><th>Assignee</th><th class="n">Age</th><th>Resolution / action</th></tr></thead><tbody>
 ${is.map(i=>`<tr data-issue="${esc(i.id)}"><td><b>${esc(i.name)}</b><div class="sub" style="margin:0;font-size:11px">${esc(i.id)}</div></td><td><a href="#" data-r="${esc(i.asset)}">${esc(fq(i.asset))}</a></td><td>${pill(i.severity,i.severity=='Critical'?'p-bad':i.severity=='Major'?'p-amb':'')}</td><td>${pill(i.status)}</td><td>${esc(name(i.assignee))||'<span class="sub">unassigned</span>'}</td><td class="n">${i.age}</td>
 <td>${i.status=='Resolved'?esc(i.resolution):isLive()?`<button class="btn sm ghost" data-ia="assign">Assign to me</button> <button class="btn sm ghost" data-ia="start">Start</button> <input class="s" data-res placeholder="Resolution" style="width:160px"> <button class="btn sm" data-ia="resolve">Resolve</button>`:''}</td></tr>`).join('')}</tbody></table></div>`}
function requests(){const rs=kind('request').sort((a,b)=>b.id.localeCompare(a.id));const req=assets().filter(a=>a.asset_type!='Column'&&a.status!='Deprecated'&&a.asset_type!='Schema');
 return `<h1>Access requests</h1><p class="sub">Only the asset's data owner can grant. Confidential and Restricted data need a justification; Restricted access needs an expiry date. These are rules.csv rows.</p>
 ${isLive()?`<div class="card" style="margin-bottom:12px"><h2>Request access</h2><div class="form"><label>Asset<select class="s" id="rq_asset">${req.map(a=>`<option value="${esc(a.id)}">${esc(fq(a.id))} (${esc(a.eff_class||'unclassified')})</option>`).join('')}</select></label><label style="grid-column:span 2">Justification<input class="s" id="rq_just"></label><label>Expires<input class="s" id="rq_exp" type="date"></label><button class="btn" id="rq_go">Submit request</button></div></div>`:''}
 <div class="tbl"><table><thead><tr><th>Request</th><th>Requester</th><th>Asset</th><th>Class</th><th>Justification</th><th>Expires</th><th>Status</th><th>Decision</th></tr></thead><tbody>
 ${rs.map(r=>`<tr data-req="${esc(r.id)}"><td class="sub">${esc(r.id.split(':')[1])}</td><td>${esc(name(r.requester))}</td><td><a href="#" data-r="${esc(r.asset)}">${esc(fq(r.asset))}</a></td><td>${clsPill(r.asset_class)}</td><td>${esc(r.justification)}</td><td>${esc(r.expires)}</td><td>${pill(r.status)}</td>
 <td>${r.status=='Requested'&&isLive()?`<input class="s" data-note placeholder="Note" style="width:120px"> <button class="btn sm" data-ra="grant">Grant</button> <button class="btn sm danger" data-ra="deny">Deny</button>`:r.status=='Granted'&&isLive()?`${esc(name(r.approver))} <button class="btn sm ghost" data-ra="revoke">Revoke</button>`:esc(r.decision_note||name(r.approver))}</td></tr>`).join('')}</tbody></table></div>`}

/* ---------- asset / term drawer ---------- */
function openWs(id){OPEN=id;TAB='overview';LAST=null;drawWs()}
const opts=(list,cur,blank)=>(blank!=null?`<option value="">${blank}</option>`:'')+list.map(([v,l])=>`<option value="${esc(v)}" ${v==cur?'selected':''}>${esc(l)}</option>`).join('');
function histView(id){const rows=DATA.store.filter(r=>r.entity==id&&(!T||r.learned_at<=T)).sort((a,b)=>a.attr.localeCompare(b.attr)||b.id-a.id);
 return `<div class="hist">${rows.map(r=>`<div class="${r.superseded_at&&(!T||r.superseded_at<=T)?'old':''}"><b>${esc(r.attr)}</b> = ${esc(r.value??'(blank)')} <span class="sub">· ${esc(r.source)} · ${esc(r.origin)}${r.approval=='proposed'?' · proposed':''} · ${esc(when(r.learned_at))}${r.superseded_at&&(!T||r.superseded_at<=T)?' · replaced '+esc(when(r.superseded_at)):''}</span></div>`).join('')}</div>`}
function propBox(e){if(!e._meta)return'';return Object.entries(e._meta).filter(([a,m])=>m.approval=='proposed').map(([a,m])=>`<div class="prop">${pill('AI draft','p-vio')} <b>${esc(a.replace('_',' '))}</b> suggested by ${esc(m.source)}: <i>${esc(m.value)}</i>${isLive()?` <button class="btn sm" data-acc="${m.id}">Accept</button> <button class="btn sm ghost" data-rej="${m.id}">Reject</button>`:''}</div>`).join('')}
function drawWs(){const ws=$('ws');if(!OPEN||!S.ents[OPEN]){ws.className='ws';return}ws.className='ws open';const e=S.ents[OPEN];
 $('wsin').innerHTML=e.kind=='glossary'?termWs(e):assetWs(e);bindWs()}
function steps(list,cur){const i=list.indexOf(cur);return`<div class="steps">${list.map((s,j)=>`<div class="${j<i?'done':''} ${j==i?'cur done':''}">${s}</div>`).join('')}</div>`}
function assetWs(e){const L=isLive();const pp=[];let p=e.parent;while(p&&S.ents[p]){pp.unshift(p);p=S.ents[p].parent}
 const owners=people().filter(x=>['Data owner','Governance lead'].includes(x.role)).map(x=>[x.id,x.name]),stewards=people().filter(x=>['Data steward','Governance lead'].includes(x.role)).map(x=>[x.id,x.name]);
 const cols=assets().filter(c=>c.parent==e.id&&c.asset_type=='Column');const terms=edgesOf(e.id,'means');const kids=assets().filter(c=>c.parent==e.id&&c.asset_type!='Column');
 const iss=kind('issue').filter(i=>i.asset==e.id);const cm=kind('comment').filter(c=>(S.outgoing[c.id]||[]).some(l=>l.kind=='on'&&l.to==e.id));
 const tabs=[['overview','Overview'],...(cols.length||['Table','View','Data product'].includes(e.asset_type)?[['columns','Columns ('+cols.length+')']]:[]),['lineage','Lineage'],['quality','Quality ('+iss.filter(i=>i.is_open).length+')'],['comments','Comments ('+cm.length+')'],['history','History']];
 const wf=e.status=='Deprecated'?['Candidate','Deprecated']:['Candidate','Under review','Certified'];
 let body='';
 if(TAB=='overview')body=`<div class="wsbody"><div><div class="card"><h2>About</h2>${propBox(e)}
  <textarea class="s" id="f_desc" rows="3" style="width:100%" ${L?'':'disabled'}>${esc(e.description)}</textarea>${L?'<button class="btn sm" data-a="savedesc" style="margin-top:6px">Save description</button>':''}
  <h3>Governance</h3><div class="kv"><span>Owner</span><select class="s" id="f_owner" ${L?'':'disabled'}>${opts(owners,e.owner,'(unowned)')}</select>
  <span>Steward</span><select class="s" id="f_steward" ${L?'':'disabled'}>${opts(stewards,e.steward,'(none)')}</select>
  <span>Classification</span><select class="s" id="f_class" ${L?'':'disabled'}>${opts(core.allowed('classification').map(c=>[c,c]),e.classification,'(not classified)')}</select>
  <span>Domain</span><select class="s" id="f_dom" ${L?'':'disabled'}>${opts(kind('domain').map(d=>[d.id,d.name]),e.domain,'(none)')}</select>
  <span>Tags</span><input class="s" id="f_tags" value="${esc(e.tags)}" ${L?'':'disabled'}></div>${L?'<button class="btn sm" data-a="savegov" style="margin-top:8px">Save governance</button>':''}
  <h3>Glossary terms</h3><div>${terms.map(t=>`<span class="pill p-blue" style="margin:2px">${esc(name(t.to))}${L?` <a href="#" data-unlink="${esc(t.id)}" title="Unlink" style="color:inherit">×</a>`:''}</span>`).join('')||'<span class="sub">No terms linked</span>'}</div>
  ${L?`<div class="tools" style="margin-top:6px"><select class="s" id="f_term">${kind('glossary').filter(g=>g.status!='Retired'&&!terms.some(t=>t.to==g.id)).map(g=>`<option value="${esc(g.id)}">${esc(g.name)}</option>`).join('')}</select><button class="btn sm ghost" data-a="link">Link term</button></div>`:''}
  ${kids.length?`<h3>Contains</h3><ul class="feed">${kids.map(k=>`<li data-r="${esc(k.id)}" style="cursor:pointer">${ico(k.asset_type)}${esc(k.name)} ${pill(k.status)}</li>`).join('')}</ul>`:''}</div></div>
  <div><div class="card"><h2>Certification</h2>${steps(wf,e.status)}
  <div id="verdict" class="verdict ${LAST?LAST.bad?'bad':'ok':''}" style="${LAST?'':'display:none'}">${esc(LAST?.msg)}</div>
  <div class="kv" style="margin-top:8px"><span>Quality score</span><span>${score(e.quality_score)} <span class="sub">min ${esc(APP.cert_min_quality)}</span></span><span>Completeness</span><span>${pct(e.completeness)}%</span>
  <span>PII columns</span><span>${e.pii_cols||0}${e.pii=='Yes'?' (this column: '+esc(e.pii_category)+')':''}</span><span>Open critical</span><span>${e.open_critical||0}</span>
  ${e.certified_by?`<span>Certified by</span><span>${esc(name(e.certified_by))} on ${esc(e.certified_on)}</span><span>Review due</span><span>${esc(e.review_due)} ${e.review_overdue?pill('Overdue','p-bad'):''}</span>`:''}
  ${e.deprecation_reason?`<span>Deprecated</span><span>${esc(e.deprecation_reason)}${e.replaced_by?' → '+esc(fq(e.replaced_by)):''}</span>`:''}</div>
  ${L?`<div class="tools" style="margin-top:10px">${e.status=='Candidate'?'<button class="btn" data-a="review">Submit for review</button>':''}${e.status=='Under review'?'<button class="btn" data-a="certify">Certify</button><button class="btn ghost" data-a="back">Send back</button>':''}${e.status=='Certified'?'<button class="btn ghost" data-a="recert">Start recertification</button>':''}${e.status=='Deprecated'?'<button class="btn ghost" data-a="reinstate">Reinstate</button>':''}</div>
  ${e.status!='Deprecated'?`<details style="margin-top:6px" ${DEP.id==e.id?'open':''}><summary class="sub">Deprecate…</summary><div class="form" style="margin-top:6px"><label>Reason<input class="s" id="f_dep" value="${esc(DEP.id==e.id?DEP.reason:'')}"></label><label>Replaced by<select class="s" id="f_rep">${opts(assets().filter(a=>a.id!=e.id&&(e.asset_type=='Column'?a.asset_type=='Column':!['Column','Schema','Database'].includes(a.asset_type)))  .map(a=>[a.id,fq(a.id)]),DEP.id==e.id?DEP.rep:'','(none)')}</select></label><button class="btn danger" data-a="deprecate">Deprecate</button></div></details>`:''}`:'<p class="sub">Read-only in the past.</p>'}</div>
  <div class="card" style="margin-top:14px"><h2>Facts</h2><div class="kv"><span>Type</span><span>${esc(e.asset_type)}</span><span>System</span><span>${esc(e.system)}</span>${e.data_type?`<span>Data type</span><span><code>${esc(e.data_type)}</code></span>`:''}${e.row_count?`<span>Rows</span><span>${(+e.row_count).toLocaleString()}</span>`:''}<span>Upstream / downstream</span><span>${e.upstreams} / ${e.consumers}</span><span>Status since</span><span class="sub">${esc(when(e._meta.status?.learned_at))} (${esc(e._meta.status?.source)})</span></div></div></div></div>`;
 if(TAB=='columns')body=`<div style="padding:16px 20px"><div class="tbl"><table><thead><tr><th>Column</th><th>Type</th><th>Description</th><th>PII</th><th>Category</th><th>Class</th>${L?'<th></th>':''}</tr></thead><tbody>${cols.map(c=>`<tr data-col="${esc(c.id)}"><td><b>${esc(c.name)}</b></td><td><code>${esc(c.data_type)}</code></td><td style="max-width:260px">${esc(c.description)}${c._meta.description?.approval=='proposed'?' '+pill('AI draft','p-vio'):''}</td>
  <td><select class="s" data-cf="pii" ${L?'':'disabled'}>${opts([['Yes','Yes'],['No','No']],c.pii,'?')}</select>${c._meta.pii?.approval=='proposed'?' '+pill('AI','p-vio'):''}</td><td><select class="s" data-cf="pii_category" ${L?'':'disabled'}>${opts(core.allowed('pii_category').map(x=>[x,x]),c.pii_category,'-')}</select></td><td>${clsPill(c.eff_class)}</td>${L?'<td><button class="btn sm" data-a="savecol">Save</button></td>':''}</tr>`).join('')||'<tr><td colspan="7" class="empty">No columns scanned</td></tr>'}</tbody></table></div>${cols.map(c=>propBox(c)).join('')}</div>`;
 if(TAB=='lineage'){const g=graph(e.id,3);body=`<div style="padding:16px 20px"><div class="lg">${g.svg}</div><p class="sub" style="margin-top:8px">${g.up.length} upstream, ${g.down.length} downstream. <a href="#" data-lfocus="${esc(e.id)}">Open in the lineage explorer</a></p></div>`}
 if(TAB=='quality')body=`<div style="padding:16px 20px"><div class="card"><h2>Issues</h2><ul class="feed">${iss.map(i=>`<li>${pill(i.severity,i.severity=='Critical'?'p-bad':'p-amb')} ${pill(i.status)} <b>${esc(i.name)}</b> <span class="sub">${esc(i.opened)} · ${esc(name(i.assignee)||'unassigned')}${i.resolution?' · '+esc(i.resolution):''}</span></li>`).join('')||'<li class="sub">No issues</li>'}</ul>
  ${L?`<div class="form" style="margin-top:8px"><label style="grid-column:span 2">New issue<input class="s" id="i_name"></label><label>Severity<select class="s" id="i_sev">${core.allowed('severity').map(s=>`<option>${s}</option>`).join('')}</select></label><button class="btn" data-a="raise">Raise issue</button></div>`:''}</div></div>`;
 if(TAB=='comments')body=`<div style="padding:16px 20px"><div class="card">${cm.map(c=>`<div class="comment"><b>${esc(name(c.author))}</b> <small>${esc(when(c._meta.body?.learned_at))}</small><div>${esc(c.body)}</div></div>`).join('')||'<p class="sub">No comments yet</p>'}${L?`<textarea class="s" id="cbody" rows="2" style="width:100%" placeholder="Add a comment"></textarea><button class="btn sm" data-a="comment" style="margin-top:6px">Comment</button>`:''}</div></div>`;
 if(TAB=='history')body=`<div style="padding:16px 20px"><div class="card"><h2>Every value, with its source and recorded time</h2>${histView(e.id)}</div></div>`;
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><div class="crumb">${pp.map(x=>`<a data-r="${esc(x)}">${esc(name(x))}</a> / `).join('')}</div>
 <h1>${ico(e.asset_type)}${esc(e.name)} ${pill(e.status)} ${clsPill(e.eff_class)} ${e.cert_at_risk?pill('Certification at risk','p-bad'):''}</h1>
 <div class="dtabs">${tabs.map(([k,l])=>`<button data-tab="${k}" class="${TAB==k?'on':''}">${l}</button>`).join('')}</div></div>${body}`}
function termWs(g){const L=isLive();const used=assets().filter(a=>(S.outgoing[a.id]||[]).some(l=>l.kind=='means'&&l.to==g.id));const stewards=people().filter(x=>['Data steward','Governance lead'].includes(x.role)).map(x=>[x.id,x.name]);
 return `<div class="wshead"><button class="x" data-a="close" aria-label="Close">×</button><div class="crumb">Glossary / ${esc(name(g.domain))}</div><h1>${esc(g.name)} ${pill(g.status)}</h1>${steps(g.status=='Retired'?['Draft','Retired']:['Draft','Under review','Approved'],g.status)}</div>
 <div class="wsbody"><div><div class="card"><h2>Definition</h2>${propBox(g)}<textarea class="s" id="t_def" rows="3" style="width:100%" ${L?'':'disabled'}>${esc(g.definition)}</textarea>
 <div class="kv" style="margin-top:8px"><span>Acronym</span><input class="s" id="t_acr" value="${esc(g.acronym)}" ${L?'':'disabled'}><span>Steward</span><select class="s" id="t_stw" ${L?'':'disabled'}>${opts(stewards,g.steward,'(none)')}</select></div>${L?'<button class="btn sm" data-a="tsave" style="margin-top:8px">Save</button>':''}</div>
 <div class="card" style="margin-top:14px"><h2>Used by ${used.length} asset${used.length==1?'':'s'}</h2><ul class="feed">${used.map(a=>`<li data-r="${esc(a.id)}" style="cursor:pointer">${ico(a.asset_type)}${esc(fq(a.id))} ${pill(a.status)}</li>`).join('')||'<li class="sub">Not linked yet</li>'}</ul></div></div>
 <div><div class="card"><h2>Workflow</h2><div id="verdict" class="verdict ${LAST?LAST.bad?'bad':'ok':''}" style="${LAST?'':'display:none'}">${esc(LAST?.msg)}</div>
 <div class="kv"><span>Approver</span><span>${esc(name(g.approver))||'-'}</span><span>Domain lead</span><span>${esc(name((S.ents[g.domain]||{}).lead))}</span></div>
 ${L?`<div class="tools" style="margin-top:10px">${g.status=='Draft'?'<button class="btn" data-a="tsubmit">Submit for review</button>':''}${g.status=='Under review'?'<button class="btn" data-a="tapprove">Approve</button><button class="btn ghost" data-a="tback">Send back</button>':''}${g.status=='Approved'?'<button class="btn ghost" data-a="trevise">Revise</button><button class="btn danger" data-a="tretire">Retire</button>':''}${g.status=='Retired'?'<button class="btn ghost" data-a="tredraft">Back to draft</button>':''}</div>`:''}</div>
 <div class="card" style="margin-top:14px"><h2>History</h2>${histView(g.id)}</div></div></div>`}
function bindWs(){}
function accept(sid){const r=DATA.store.find(x=>x.id==sid);if(!r)return;const rows=[{entity:r.entity,attr:r.attr,value:r.value??''}];
 if(r.attr=='pii'){const c=DATA.store.find(x=>x.entity==r.entity&&x.attr=='pii_category'&&!x.superseded_at&&x.approval=='proposed');if(c)rows.unshift({entity:r.entity,attr:'pii_category',value:c.value})}
 act(rows,'Accepted '+r.attr.replace('_',' '))}
function reject(sid){const r=DATA.store.find(x=>x.id==sid);if(!r)return;const prev=DATA.store.filter(x=>x.entity==r.entity&&x.attr==r.attr&&x.id!=r.id&&x.superseded_at==r.learned_at).pop();
 const rows=[{entity:r.entity,attr:r.attr,value:prev?prev.value??'':''}];if(r.attr=='pii'){const c=DATA.store.find(x=>x.entity==r.entity&&x.attr=='pii_category'&&!x.superseded_at&&x.approval=='proposed');if(c)rows.push({entity:r.entity,attr:'pii_category',value:''})}
 act(rows,'Rejected AI '+r.attr.replace('_',' '))}
const nextId=(pre)=>{let n=1;const ids=new Set(DATA.store.map(r=>r.entity));while(ids.has(pre+n))n++;return pre+n};
$('wsin').addEventListener('click',ev2=>{const t=ev2.target;const e=S.ents[OPEN];
 const tb=t.closest('[data-tab]');if(tb){TAB=tb.dataset.tab;drawWs();return}
 const r=t.closest('[data-r]');if(r){ev2.preventDefault();openWs(r.dataset.r);return}
 const ac=t.closest('[data-acc]');if(ac){accept(+ac.dataset.acc);return}const rj=t.closest('[data-rej]');if(rj){reject(+rj.dataset.rej);return}
 const ul=t.closest('[data-unlink]');if(ul){ev2.preventDefault();act([{entity:ul.dataset.unlink,attr:'kind',value:'unlinked'}],'Term unlinked');return}
 const lf=t.closest('[data-lfocus]');if(lf){ev2.preventDefault();FOCUS=lf.dataset.lfocus;OPEN=null;VIEW='lineage';render();return}
 const ln=t.closest('[data-ln]');if(ln){openWs(ln.dataset.ln);return}
 const a=t.closest('[data-a]');if(!a)return;const id=OPEN,v=x=>($(x)||{}).value??'';
 const W=(pairs,label)=>act(pairs.map(([k,val])=>({entity:id,attr:k,value:val})),label);
 switch(a.dataset.a){
  case'close':OPEN=null;LAST=null;drawWs();return;
  case'savedesc':W([['description',v('f_desc')]],'Description saved');return;
  case'savegov':{const rows=[];for(const[k,f]of[['owner','f_owner'],['steward','f_steward'],['classification','f_class'],['tags','f_tags']])if((e[k]||'')!=v(f))rows.push({entity:id,attr:k,value:v(f)});
   if((e.domain||'')!=v('f_dom')){const ex=edgesOf(id,'in_domain')[0];if(ex&&v("f_dom"))rows.push({entity:ex.id,attr:"to",value:v("f_dom")});else if(ex)rows.push({entity:ex.id,attr:"kind",value:"unlinked"});else if(v('f_dom'))rows.push(...edgeRows(id,'in_domain',v('f_dom')))}
   if(!rows.length){toast('Nothing changed');return}act(rows,'Governance saved');return}
  case'link':if(v('f_term'))act(edgeRows(id,'means',v('f_term')),'Term linked');return;
  case'review':W([['status','Under review']],'Submitted for review');return;
  case'certify':W([['certified_by',ME],['certified_on',DATA.today],['review_due',addDays(DATA.today,+APP.review_days)],['status','Certified']],'Certified');return;
  case'back':W([['status','Candidate']],'Sent back');return;
  case'recert':W([['status','Under review']],'Recertification started');return;
  case'reinstate':W([['status','Candidate'],['deprecation_reason','']],'Reinstated');return;
  case'deprecate':DEP={id,reason:v('f_dep'),rep:v('f_rep')};W([['deprecation_reason',v('f_dep')],['replaced_by',v('f_rep')],['status','Deprecated']],'Deprecated');return;
  case'savecol':{const tr=a.closest('[data-col]');const cid=tr.dataset.col;const c=S.ents[cid];const rows=[];for(const s of tr.querySelectorAll('[data-cf]'))if((c[s.dataset.cf]||'')!=s.value||c._meta[s.dataset.cf]?.approval=='proposed')rows.push({entity:cid,attr:s.dataset.cf,value:s.value});
   if(rows.length)act(rows,'Column '+c.name+' saved');else toast('Nothing changed');return}
  case'raise':{const iid=nextId('issue:dq-2');act([['kind','issue'],['name',v('i_name')],['severity',v('i_sev')],['status','Open'],['opened',DATA.today],['assignee',''],['resolution',''],['created_by',ME]].map(([k,val])=>({entity:iid,attr:k,value:val})).concat(edgeRows(iid,'about',id)),'Issue raised');return}
  case'comment':{const cid=nextId('comment:c');act([{entity:cid,attr:'kind',value:'comment'},{entity:cid,attr:'author',value:ME},{entity:cid,attr:'body',value:v('cbody')}].concat(edgeRows(cid,'on',id)),'Comment added');return}
  case'tsave':{const rows=[];for(const[k,f]of[['definition','t_def'],['acronym','t_acr'],['steward','t_stw']])if((e[k]||'')!=v(f)||(k=='definition'&&e._meta.definition?.approval=='proposed'))rows.push({entity:id,attr:k,value:v(f)});if(rows.length)act(rows,'Term saved');else toast('Nothing changed');return}
  case'tsubmit':W([['status','Under review']],'Term submitted');return;
  case'tapprove':W([['approver',ME],['status','Approved']],'Term approved');return;
  case'tback':W([['status','Draft']],'Term sent back');return;
  case'trevise':W([['status','Under review']],'Term reopened');return;
  case'tretire':W([['status','Retired']],'Term retired');return;
  case'tredraft':W([['status','Draft']],'Term back to draft');return}});

/* ---------- held changes, audit, rules ---------- */
function holds(){const hs=DATA.holds.filter(h=>!T||h.held_at<=T);const codes=[...new Set(hs.map(h=>h.code))].sort();const show=hs.filter(h=>!HOLDF||h.code==HOLDF).sort((a,b)=>b.held_at.localeCompare(a.held_at));
 return `<h1>Held changes</h1><p class="sub">Changes the gate would not store, each with its reason: scanners that disagree, codes outside the dictionary, blanks with no meaning, and governance rules. Held rows never reached the store. "Waits" rows are the rest of a change held as one unit.</p>
 <div class="tabs"><button data-hf="" class="${HOLDF?'':'on'}">All ${hs.length}</button>${codes.map(c=>`<button data-hf="${c}" class="${HOLDF==c?'on':''}">${c} ${hs.filter(h=>h.code==c).length}</button>`).join('')}</div>
 <div class="tbl"><table id="htable"><thead><tr><th>Held at</th><th>Code</th><th>Record</th><th>Field</th><th>Value</th><th>Reason</th><th>Source</th></tr></thead><tbody>
 ${show.map(h=>`<tr class="click" data-r="${esc(h.entity)}" style="${h.reason.startsWith('waits')?'opacity:.6':''}"><td>${esc(when(h.held_at))}</td><td>${pill(h.code,'p-bad')}</td><td>${esc(S.ents[h.entity]?fq(h.entity):h.entity)}</td><td>${esc(h.attr)}</td><td>${esc(h.value)}</td><td>${esc(h.reason)}</td><td class="sub">${esc(h.source||h.source_row)}</td></tr>`).join('')}</tbody></table></div>`}
function audit(){const rows=DATA.store.filter(r=>(!T||r.learned_at<=T)&&(!AQ||(r.entity+' '+fq(r.entity)+' '+r.attr+' '+r.source).toLowerCase().includes(AQ.toLowerCase()))).sort((a,b)=>b.id-a.id).slice(0,300);
 return `<h1>Audit trail</h1><p class="sub">${DATA.store.length} rows in the store (${DATA.store.filter(r=>r.superseded_at).length} archived), across ${DATA.batches.length} batches. ${replayed?replayed+' page changes replayed from this browser through the gate.':''}</p>
 <div class="tools"><input class="s" id="aq" placeholder="Filter by record, field or source" value="${esc(AQ)}" style="width:300px" aria-label="Filter audit trail"><button class="btn ghost" id="export">Export page changes (rows.csv)</button><button class="btn danger" id="reset">Reset demo</button></div>
 <div class="tbl"><table><thead><tr><th>#</th><th>Recorded</th><th>Record</th><th>Field</th><th>Value</th><th>Source</th><th>Origin</th><th>Approval</th><th>Replaced at</th></tr></thead><tbody>
 ${rows.map(r=>`<tr class="click" data-r="${esc(r.entity)}"><td class="sub">${r.id}</td><td>${esc(when(r.learned_at))}</td><td>${esc(r.entity.startsWith('edge:')?r.entity:fq(r.entity))}</td><td>${esc(r.attr)}</td><td>${esc(r.value??'(blank)')}</td><td>${esc(r.source)}</td><td>${esc(r.origin)}</td><td>${r.approval=='proposed'?pill('proposed','p-vio'):esc(r.approval)}</td><td class="sub">${esc(when(r.superseded_at))}</td></tr>`).join('')}</tbody></table></div>`}
function rules(){return `<h1>Rules &amp; dictionary</h1><p class="sub">The catalog's governance rules are these rows (pack CSVs). The build and this page run the same gate over them.</p>
 <div class="card"><h2>Rules <span class="sub">rules.csv</span></h2><table><thead><tr><th>Field</th><th>From</th><th>To</th><th>Kind</th><th>Requires</th><th>Message</th></tr></thead><tbody>${DATA.rules.map(r=>`<tr><td>${esc(r.attr)}</td><td>${esc(r.from)}</td><td>${esc(r.to)}</td><td>${r.mode=='guard'?pill('guard','p-amb'):pill('path')}</td><td><code>${esc(r.requires)}</code></td><td>${esc(r.message)}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Thresholds <span class="sub">app.csv</span></h2><table><tbody>${['cert_min_quality','review_days','stale_days'].map(k=>`<tr><td><code>param('${k}')</code></td><td>${esc(APP[k])}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Dictionary <span class="sub">dictionary.csv: the gate</span></h2><table><thead><tr><th>Field</th><th>Meaning</th><th>Type</th><th>Allowed</th><th>Blank means</th></tr></thead><tbody>${DATA.dictionary.map(d=>`<tr><td><b>${esc(d.attr)}</b></td><td>${esc(d.meaning)}</td><td>${esc(d.type)}</td><td>${esc((d.allowed||'').split('|').join(', '))}</td><td class="sub">${esc(d.blank_meaning||'(held)')}</td></tr>`).join('')}</tbody></table></div>
 <div class="card" style="margin-top:14px"><h2>Computed fields <span class="sub">computed.csv</span></h2><table><thead><tr><th>On</th><th>Field</th><th>Expression</th></tr></thead><tbody>${DATA.computed.map(c=>`<tr><td>${esc(c.kind)}</td><td>${esc(c.label)}</td><td><code>${esc(c.expr)}</code></td></tr>`).join('')}</tbody></table></div>`}

/* ---------- render & events ---------- */
const VIEWS={home,catalog,lineage,glossary,domains,inbox:inboxView,issues,requests,holds,audit,rules};
function render(){header();nav();if(!VIEWS[VIEW])VIEW='home';$('main').innerHTML=VIEWS[VIEW]();bind();if(OPEN)drawWs()}
function keepFocus(elId,set){const el=$(elId);if(el)el.oninput=()=>{set(el.value);const p=el.selectionStart;render();const n=$(elId);n.focus();n.setSelectionRange(p,p)}}
function bind(){keepFocus('q',v=>Q=v);keepFocus('aq',v=>AQ=v);keepFocus('gfilter',v=>GQ=v);
 if($('focus'))$('focus').onchange=e=>{FOCUS=e.target.value;render()};if($('depth'))$('depth').onchange=e=>{DEPTH=+e.target.value;render()};
 if($('newasset'))$('newasset').onclick=newAssetForm;if($('clearfac'))$('clearfac').onclick=()=>{FAC={};render()};
 if($('nt_go'))$('nt_go').onclick=()=>{const nm=$('nt_name').value.trim();const id='glossary:'+(nm.toLowerCase().replace(/[^a-z0-9]+/g,'_')||'term'+Date.now()%1000);
  const r=act([['kind','glossary'],['name',nm],['status','Draft'],['steward',''],['definition',''],['acronym',''],['replaced_by',''],['created_by',ME]].map(([a,v])=>({entity:id,attr:a,value:v})).concat(edgeRows(id,'in_domain',$('nt_dom').value)),'Term added');if(r&&!r.held.length)openWs(id)};
 if($('rq_go'))$('rq_go').onclick=()=>{const rid=nextId('request:r-3');const a=$('rq_asset').value;
  act([['kind','request'],['name','Access to '+name(a)],['requester',ME],['status','Requested'],['justification',$('rq_just').value],['expires',$('rq_exp').value],['approver',''],['decision_note','']].map(([k,v])=>({entity:rid,attr:k,value:v})).concat(edgeRows(rid,'for',a)),'Access requested')};
 if($('export'))$('export').onclick=()=>{const csv=core.exportCsv();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='page-changes.csv';a.click();toast(csv.split('\n').length-1+' rows exported')};
 if($('reset'))$('reset').onclick=()=>{core.reset();location.reload()}}
$('main').addEventListener('dblclick',e=>{const n=e.target.closest('[data-ln]');if(n)openWs(n.dataset.ln)});
$('main').addEventListener('click',e=>{const t=e.target;
 const th=t.closest('th[data-sort]');if(th){const c=th.dataset.sort;SORT={c,d:SORT.c==c?-SORT.d:1};render();return}
 const rv=t.closest('[data-rv]');if(rv){RV=rv.dataset.rv;render();return}
 const fc=t.closest('[data-fac]');if(fc){const f=fc.dataset.fac;FAC[f]=FAC[f]==fc.dataset.fv?'':fc.dataset.fv;render();return}
 const hf=t.closest('[data-hf]');if(hf){HOLDF=hf.dataset.hf;render();return}
 const go=t.closest('[data-go]');if(go){e.preventDefault();VIEW=go.dataset.go;render();return}
 const dm=t.closest('[data-dom]');if(dm){VIEW='catalog';RV='all';FAC={domain_eff:name(dm.dataset.dom)};render();return}
 const ac=t.closest('[data-acc]');if(ac){accept(+ac.dataset.acc);return}const rj=t.closest('[data-rej]');if(rj){reject(+rj.dataset.rej);return}
 const ln=t.closest('[data-ln]');if(ln){FOCUS=ln.dataset.ln;render();return}
 const ia=t.closest('[data-ia]');if(ia){const tr=t.closest('[data-issue]');const id=tr.dataset.issue,k=ia.dataset.ia;
  if(k=='assign')act([{entity:id,attr:'assignee',value:ME}],'Issue assigned');if(k=='start')act([{entity:id,attr:'status',value:'In progress'}],'Issue started');
  if(k=='resolve')act([{entity:id,attr:'resolution',value:tr.querySelector('[data-res]').value},{entity:id,attr:'status',value:'Resolved'}],'Issue resolved');return}
 const ra=t.closest('[data-ra]');if(ra){const tr=t.closest('[data-req]');const id=tr.dataset.req,k=ra.dataset.ra,note=(tr.querySelector('[data-note]')||{}).value||'';
  if(k=='grant')act([{entity:id,attr:'approver',value:ME},{entity:id,attr:'decision_note',value:note},{entity:id,attr:'status',value:'Granted'}],'Access granted');
  if(k=='deny')act([{entity:id,attr:'approver',value:ME},{entity:id,attr:'decision_note',value:note},{entity:id,attr:'status',value:'Denied'}],'Access denied');
  if(k=='revoke')act([{entity:id,attr:'status',value:'Revoked'}],'Access revoked');return}
 const r=t.closest('[data-r]');if(r){e.preventDefault();const id=r.dataset.r;if(S.ents[id]&&['asset','glossary'].includes(S.ents[id].kind))openWs(id)}});
$('ws').addEventListener('click',e=>{if(e.target.id=='ws'){OPEN=null;drawWs()}});
window.rowappState=()=>S;window.rowappGate=(entity,attr,value)=>core.gate([{entity,attr,value}],ME);window.atlas={core,act,open:openWs,setMe:m=>{ME=m;refresh()},setTime:t=>{T=t;refresh()}};
refresh();
