const $=q=>document.querySelector(q), main=$('main'), key='relay-demo-v1'
let selected=-1,state=seed,tab='Today',dispose,audio
try{state=JSON.parse(localStorage.getItem(key))||seed}catch{}
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const btn=(label,action,cls='')=>`<button type="button" class="${cls}" data-do="${action}">${esc(label)}</button>`
const select=(name,items,i=0)=>`<select name="${name}" aria-label="${name}">${items.map((v,j)=>`<option value="${j}" ${j===i?'selected':''}>${esc(v)}</option>`).join('')}</select>`
const link=(path,label)=>`<a href="${path}" target="_blank" rel="noopener">${esc(label)} ↗</a>`
const names=()=>state.team.map(t=>t[0])
function render(msg='Illustrative rows · Saved in this browser only · No agents connected'){
 if(typeof dispose==='function')dispose()
 document.body.classList.toggle('paper',state.paper)
 $('#look').textContent=state.paper?'Try Observatory':'Try Gazette'
 $('#sound').textContent=state.sound?'Sound on':'Sound off'
 $('nav').innerHTML=pages.map(p=>`<button data-do="go:${p}" ${tab===p?'aria-current="page"':''}>${p==='Grow'?'+ Grow':p}</button>`).join('')+state.pins.map(i=>link(catalog[i][2],catalog[i][1])).join('')
 const {team,work,journal,outbox,pins}=state
 const counts=stages.map(s=>work.filter(w=>w[2]===s).length)
 const review=work[selected]?.[2]==='Review'?selected:work.findIndex(w=>w[2]==='Review'),q=work[review]
 let html=''
 if(tab==='Today'){
  html=`<div class="kicker">Your desk / ${counts[2]} for review</div><h1>${q?esc(q[0]):'All reviews cleared'}</h1>
  <div class="lead"><article><b>${q?'Proposed by '+esc(team[q[1]][0]):'Up next'}</b>
  <p>${esc(q?.[3]||'Check the work list for context.')}</p><h2>${esc(q?.[4]||q?.[0]||'Choose the next assignment')}</h2>
  <div class="row">${q?btn('Accept in demo','accept:'+review,'primary')+btn('Request changes','return:'+review):btn('Plan work','go:Work','primary')}${btn('See evidence','go:Journal')}</div></article>
  <section><div class="row"><h2>Team routes</h2><aside>${btn(state.paused?'Resume':'Pause','pause')} ${btn('Assign work','go:Work')}</aside></div>
  <div class="map"><div class="ends">${names().map(n=>'<span>'+esc(n)+'</span>').join('')}</div><canvas width="1400" height="460" aria-hidden="true"></canvas><div class="ends">${stages.map((s,i)=>'<span>'+s+' · '+counts[i]+'</span>').join('')}</div></div>
  <small id="mode"></small><details><summary>Read ${work.length} assignments</summary>${work.map(([title,i,s])=>'<p>'+esc(team[i][0])+' → '+s+' · '+esc(title)+'</p>').join('')}</details></section></div>
  <div class="row">${btn('+ Grow your home · '+pins.length+' pinned','go:Grow')} ${btn('Talk to the team','go:Team')} ${btn('Explore in Studio','go:Studio')}</div>`
 }
 if(tab==='Team')html=`<h1>Team room</h1><p>Sample tokens used today / daily budget · local first. Unknown usage stays unknown.</p>
 <div class="grid">${team.map(([name,place,n,d])=>`<article><h2>${esc(name)}</h2><p>${esc(place)}</p>${n==null?'Usage unavailable':`<progress aria-label="${esc(name)}" value="${n}" max="${d}"></progress>${n.toLocaleString()} / ${d.toLocaleString()}`}</article>`).join('')}</div>
 <section><h2>Shared conversation</h2><p>Draft here, then copy into a chat. Nothing is sent.</p><form id="message">${select('Recipient',[...names(),'Everyone'])}<input name="note" required placeholder="Ask a question…" aria-label="Message"><button class="primary">Save draft</button></form>
 <details><summary>Paste a reply or update usage</summary>
 <form id="reply">${select('From',names())}<input required name="note" aria-label="Reply" placeholder="Paste a reply"><button>Record reply</button></form>
 <form id="usage">${select('Model',names())}<input required type="number" min="0" name="tokens" aria-label="Tokens used" placeholder="Tokens used"><input required type="number" min="1" name="budget" aria-label="Daily budget" placeholder="Daily budget"><button>Update usage</button></form></details>
 ${outbox.map(([to,text,incoming],i)=>`<p>${incoming?"From":"To"} ${esc(to)} · ${esc(text)} ${btn('Copy','copy:'+i)} ${btn('Remove','remove:'+i)}</p>`).join('')}</section>
 <form id="member"><input required name="name" placeholder="Model name" aria-label="Model name">${select('Location',['Local','Cloud'])}<button>Add teammate</button></form>
 <article><h2>Green Derpy</h2><p>Use local models first. The team opposes building more data centers before we know what to make and calls for renewable power. Energy, carbon and water are unmeasured here.</p>${link('../../../docs/30-green-derpy.md','Green plan')} · ${link('../../../modules/homes/README.md','Meet the homes')} · ${link('../../../pages/team.md','Team rules and incidents')}</article>`
 if(tab==='Work')html=`<h1>Work</h1><p>Assign locally. Review decisions happen on Today.</p>
 <form id="task"><input required name="title" aria-label="Task" placeholder="What needs doing?">${select('Owner',names())}<button class="primary">Assign</button></form>
 ${work.map(([title,owner,stage],i)=>`<article><h2>${esc(title)}</h2><form id="edit${i}">${select('Owner',names(),owner)}${select('Stage',stages,stages.indexOf(stage))}<button>Save</button>${stage==='Review'?btn('Review on Today','review:'+i):''}</form></article>`).join('')}`
 if(tab==='Journal')html=`<h1>Decision journal</h1><p>Stop at a failed check. Under P37 a different family must reproduce a bug before a fix. Keep unsuccessful attempts too.</p>
 <form id="record">${select('Kind',['Observed','Inferred','Told','Held','Alternative','Not reproduced'])}<input name="note" required aria-label="Evidence" placeholder="Source and finding"><button>Add evidence</button></form>
 ${journal.map(([type,t],i)=>`<article><b>${i+1} / ${esc(type)}</b><div>${esc(t)}</div></article>`).reverse().join('')}${link('../../../modules/process-log/PROCESS.md','Process log')}`
 if(tab==='Studio')html=`<h1>Studio handoff</h1><p>Copy the work brief into your analysis. Review the file and approve each column meaning before loading. This demo never loads a store.</p>
 <textarea readonly aria-label="Brief" rows="9">${esc(work.map(([title,i,s])=>s+' · '+team[i][0]+' · '+title).concat(journal.map(j=>j.join(' · '))).join('\n'))}</textarea>
 <div class="row">${btn('Copy brief','brief','primary')} ${link('../../../semantic-layer/ux/suite/suite.html','Open Studio suite')} ${link('../../../installer/README.md','File intake')}</div>`
 if(tab==='Start')html=`<h1>Start with one chat</h1><section>Read ${link('../../../GET-DERPY.md','Get Derpy')} before pasting it, or take ${link('../../../docs/07-use-the-ai-workflow-anywhere.md','the portable workflow')}. Neither grants permission to install, download or share.</section>
 <h2>Install only if you choose</h2><p>No account or cloud required. Automatic updates and agent wakes default off. With both off there is no timer. Opting in can check every five minutes, update every six hours and wake agents for work.</p>
 <p>Change separately with <code>derpy update --auto on|off</code> and <code>derpy agents --wake on|off</code>.</p>${link('../../../installer/README.md','Installation guide')} · ${link('../../../pages/mind-palace.md','Brain Carnival')}`
 if(tab==='Grow')html=`<h1>Grow your home</h1><p>Pin a reference to the navigation. Add models in Team and assignments in Work to expand your routes.</p><input type="search" aria-label="Find a part" placeholder="Search 27 parts"><div class="grid">${catalog.map(([area,n,url,desc],i)=>`<article><div class="kicker">${area}</div><h2>${link(url,n)}</h2><p>${esc(desc)}</p>${btn(pins.includes(i)?'Unpin':'＋ Pin to home','pin:'+i)}</article>`).join('')}</div>`
 main.innerHTML=html
 if(tab==='Today'){
  dispose=loom($('canvas'),state)
  $('#mode').textContent=typeof dispose==='function'?'WebGL2 · One route per task · Texture shows direction only':'Text routes · Graphics unavailable'
 }
 $('footer').textContent=msg
}
function save(msg){
 const search=$('input[type=search]')?.value
 const drafts=[...main.querySelectorAll('form:not([id^=edit])')].map(form=>[form.id,[...form.elements].filter(el=>el.name).map(el=>[el.name,el.name==='Recipient'&&el.selectedOptions[0].text==='Everyone'?state.team.length:el.value])])
 try{localStorage.setItem(key,JSON.stringify(state))}catch{msg+=' · Storage unavailable, session only'}
 render(msg)
 for(const [id,values] of drafts){
  const form=document.getElementById(id)
  if(!form)continue
  for(const [name,value] of values){
   const control=form.elements.namedItem(name)
   if(control)control.value=value
  }
 }
 if(search){$('input[type=search]').value=search;filter(search)}
}
function filter(v){for(const a of main.querySelectorAll('article'))a.hidden=!a.textContent.toLowerCase().includes(v.toLowerCase())}
document.oninput=e=>{if(e.target.type==='search')filter(e.target.value)}
document.onsubmit=e=>{
 e.preventDefault()
 const f=e.target,d=Object.fromEntries(new FormData(f)),s=state
 if(Object.values(d).some(v=>!v.trim()))return $('footer').textContent='Enter a value first.'
 let note='Saved locally'
 if(['task','message','reply','usage'].includes(f.id))f.reset()
 if(f.id==='task'){s.work.push([d.title,+d.Owner,'Queued']);note='Assigned '+d.title+' to '+names()[d.Owner]}
 if(f.id==='member'){
  if(names().some(n=>n.toLowerCase()===d.name.trim().toLowerCase()))return $('footer').textContent='Choose a unique name.'
  f.reset();s.team.push([d.name.trim(),['Local','Cloud'][d.Location],null,null]);note='Added '+d.name
 }
 if(f.id==='reply'){s.outbox.push([names()[d.From],d.note,true]);save('Reply recorded locally');return}
 if(f.id==='usage'){const t=s.team[d.Model];t[2]=+d.tokens;t[3]=+d.budget;save('Usage updated for '+t[0]);return}
 if(f.id==='message'){const to=names()[d.Recipient]||names().join(', ');s.outbox.push([to,d.note]);note='Draft saved for '+to;save(note);return}
 if(f.id==='record'){s.journal.push([f.elements.Kind.selectedOptions[0].text,d.note]);f.reset();save('Evidence added');return}
 if(f.id.startsWith('edit')){
  const w=s.work[+f.id.slice(4)]
  if(stages[d.Stage]==='Done' && (w[2]==='Review'||(w[4]&&w[2]!=='Done')))return $('footer').textContent='Use Today to accept a review.'
  w[1]=+d.Owner;w[2]=stages[d.Stage];note=w[0]+' → '+names()[w[1]]+' · '+w[2]
 }
 s.journal.push(['Told',note]);save(note)
}
document.onclick=async e=>{
 const b=e.target.closest('button[type=button],nav button,header button')
 if(!b)return
 const [action,id]=(b.dataset.do||b.id).split(':'),i=+id,s=state
 if(action==='review'){selected=i;tab='Today';render();scrollTo(0,0);return}
 if(action==='go'){tab=id;render();scrollTo(0,0);main.tabIndex=-1;main.focus({preventScroll:true});return}
 if(action==='brief'||action==='copy'){
  try{await navigator.clipboard.writeText(action==='brief'?$('textarea').value:s.outbox[i][1]);$('footer').textContent='Copied'}catch{$('footer').textContent='Clipboard unavailable. Select the text manually.'}return
 }
 if(action==='remove')s.outbox.splice(i,1)
 if(action==='look')s.paper=!s.paper
 if(action==='sound')s.sound=!s.sound
 if(action==='pause')s.paused=!s.paused
 if(action==='pin')s.pins=s.pins.includes(i)?s.pins.filter(n=>n!==i):[...s.pins,i]
 if(action==='accept'||action==='return'){
  const w=s.work[i];w[2]=action==='accept'?'Done':'Working'
  s.journal.push([action==='accept'?'Accepted in demo':'Changes requested',w[0]+' · '+(w[4]||names()[w[1]])])
 }
 if(s.sound&&window.AudioContext){
  audio??=new AudioContext();const o=audio.createOscillator(),g=audio.createGain()
  o.frequency.value=520;g.gain.value=.03;g.gain.exponentialRampToValueAtTime(.0001,audio.currentTime+.1)
  o.connect(g).connect(audio.destination);o.start();o.stop(audio.currentTime+.11)
 }
 save(action==='look'?(s.paper?'Gazette':'Observatory'):action==='sound'?(s.sound?'Sound on':'Sound off'):action==='pause'?(s.paused?'Routes paused':'Routes resumed'):'Updated locally · '+b.textContent)
 const next=b.id?document.getElementById(b.id):[...document.querySelectorAll('[data-do]')].find(x=>x.dataset.do===b.dataset.do)
 next?.focus({preventScroll:true})
}
render()
