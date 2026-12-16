'use strict'
const $ = id => document.getElementById(id)
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const option = (v,l) => `<option value="${esc(v)}">${esc(l)}</option>`
const fmt = n => n.toLocaleString('en-US',{maximumFractionDigits:6})
const {datasets,views,themes}=pack
const memory=new Map(), historyStack=[]
let data, state, layer=0, drag=null, audio, muted=localStorage.crossingMute!=='off'
function tell(msg){
  $('notice').textContent=msg
  if(!muted && window.AudioContext){
    audio ||= new AudioContext()
    const osc=audio.createOscillator(), gain=audio.createGain()
    gain.gain.value=.025
    osc.connect(gain).connect(audio.destination)
    osc.start()
    osc.stop(audio.currentTime+.06)
  }
}
function appearance(id){
  const theme=themes.find(t=>t.id===id)||themes[0]
  for(const k of ['paper','ink','a','b']) document.body.style.setProperty('--'+k,theme[k])
  document.body.dataset.layout=theme.layout
  $('theme').value=localStorage.crossingTheme=theme.id
  tell(theme.label+' applied · data and layers unchanged')
}
$('theme').innerHTML=themes.map(t=>option(t.id,t.label)).join('')
$('theme').onchange=e=>appearance(e.target.value)
$('menu').onpointerenter=e=>{if(e.pointerType==='mouse') $('menu').classList.add('peek')}
$('menu').onpointerleave=()=> $('menu').classList.remove('peek')
function menu(open){
  $('menu').classList.remove('peek')
  $('menu').classList.toggle('open',open)
  $('reveal').setAttribute('aria-expanded',open)
  if(open) $('theme').focus()
  else $('reveal').focus()
}
$('reset').onclick=()=>{appearance(themes[0].id);menu(false)}
$('reveal').onclick=()=>menu(true)
$('close').onclick=()=>menu(false)
$('menu').onfocusout=e=>{if(!$('menu').contains(e.relatedTarget)){
  $('menu').classList.remove('open'); $('reveal').setAttribute('aria-expanded',false)
}}
document.onkeydown=e=>{
  if(e.altKey && e.key.toLowerCase()==='m'){e.preventDefault();menu(true)}
  if(e.key==='Escape'){
    if($('menu').contains(document.activeElement)) menu(false)
    else if(drag===null && !$('drawer').hidden){drawer(false);$('edit').focus()}
  }
}
function soundLabel(){$('sound').textContent=muted?'Sound off':'Sound on'}
$('sound').onclick=()=>{muted=!muted;localStorage.crossingMute=muted?'on':'off';soundLabel();tell($('sound').textContent)}
soundLabel()
appearance(localStorage.crossingTheme)
const field=k=>data.fields.find(f=>f.field===k)
const measures=()=>data.fields.filter(f=>f.kind==='measure')
const groups=()=>data.fields.filter(f=>f.kind!=='measure')
function initial(){
  const x=groups().find(f=>f.kind==='time')||groups()[0]
  return {x:x.field,ys:[measures()[0].field],filters:{},view:x.kind==='time'?'line':'bar'}
}
function aggregate(s){
  const buckets=new Map()
  for(const row of data.data){
    if(Object.entries(s.filters).some(([k,v])=>row[k]!==v)) continue
    const key=row[s.x]
    if(!buckets.has(key)) buckets.set(key,s.ys.map(()=>0))
    buckets.get(key).forEach((v,i,a)=>a[i]=v+Number(row[s.ys[i]]))
  }
  const rows=[...buckets]
  if(field(s.x).kind==='time') rows.sort(([a],[b])=>a.localeCompare(b))
  return rows
}
const sum=(rows,i)=>rows.reduce((n,[,vals])=>n+vals[i],0)
function reason(v,s,rows){
  if(+v.time && field(s.x).kind!=='time') return 'needs a time axis'
  if(+v.measures>measures().length) return 'needs two measures'
  if(+v.positive && rows.some(([,ys])=>ys.some(y=>y<0))) return 'needs nonnegative values'
  return ''
}
function table(s,rows){
  return '<table><thead><tr>'+[s.x,...s.ys].map(k=>`<th>${esc(field(k).label+' '+field(k).unit)}</th>`).join('')+
    '</tr></thead><tbody>'+rows.map(([x,ys])=>`<tr><th>${esc(x)}</th>${ys.map(y=>'<td>'+fmt(y)+'</td>').join('')}</tr>`).join('')+'</tbody></table>'
}
function chart(s,rows,mini=false){
  if(!rows.length) return '<p>No matching rows. Clear a filter.</p>'
  if(s.view==='table' && !mini) return table(s,rows)
  const scatter=s.view==='scatter', range=rows.flatMap(([,ys])=>scatter?[ys[1]]:ys)
  const w=mini?340:Math.max(280,$('plot').clientWidth), h=mini?145:$('plot').clientHeight
  const left=mini?8:66, right=w-(mini?8:38), top=mini?10:24, bottom=h-(mini?10:52)
  const lo=Math.min(0,...range), hi=Math.max(0,...range)||1
  const y=v=>bottom-(bottom-top)*(v-lo)/(hi-lo)
  const step=(right-left)/rows.length
  const xs=rows.map(([,ys])=>ys[0]), min=Math.min(...xs), max=Math.max(...xs)
  const x=i=>left+(scatter?(right-left)*(xs[i]-min)/(max-min||1):step*(i+.5))
  const label=[...s.ys.map(k=>field(k).label+' '+field(k).unit), 'by '+field(s.x).label].join(' · ')
  let svg=`<svg role="img" aria-label="${esc(label)}" viewBox="0 0 ${w} ${h}">`
  if(!mini){
    for(let i=0;i<=4;i++){
      const v=lo+(hi-lo)*i/4
      svg+=`<path stroke="var(--rule)" d="M${left} ${y(v)}H${right}"/><text x="${left-8}" y="${y(v)+5}" text-anchor="end">${fmt(v)}</text>`
    }
    if(scatter) svg+=`<text x="${left}" y="${h-24}">${fmt(min)}</text><text text-anchor="end" x="${right}" y="${h-24}">${fmt(max)}</text><text x="${w/2}" y="${h-4}" text-anchor="middle">${esc(field(s.ys[0]).label)} →</text>`
    else rows.forEach(([key],i)=>{
      if(i%Math.ceil((field(s.x).kind==='time'?47:105)/step)===0)
        svg+=`<text x="${x(i)}" y="${bottom+26}" text-anchor="middle">${esc(field(s.x).kind==='time'?key.slice(0,7):key)}</text>`
    })
  }
  svg+=`<path stroke="currentColor" opacity=".45" d="M${left} ${y(0)}H${right}"/>`
  s.ys.forEach((k,j)=>{
    if(scatter && !j)return
    const color=j?'var(--b)':'var(--a)', points=rows.map(([,ys],i)=>x(i)+','+y(ys[j])).join(' ')
    if(s.view==='area') svg+=`<polygon fill="${color}" opacity=".18" points="${x(0)},${y(0)} ${points} ${x(rows.length-1)},${y(0)}"/>`
    if(['line','area'].includes(s.view)) svg+=`<polyline points="${points}" stroke="${color}" fill="none" stroke-width="3" stroke-dasharray="${j?'7 5':'none'}"/>`
    rows.forEach(([key,ys],i)=>{
      const v=ys[j], width=step*.68/s.ys.length
      const title=esc(key+' · '+ys.map((n,l)=>field(s.ys[l]).label+' '+fmt(n)+' '+field(s.ys[l]).unit).join(' · '))
      svg+=`<g fill="${color}"><title>${title}</title>`
      if(s.view==='bar') svg+=`<rect x="${x(i)-step*.34+j*width}" width="${width*.92}" y="${Math.min(y(0),y(v))}" height="${Math.max(2,Math.abs(y(0)-y(v)))}"/>`
      else svg+=j?`<rect x="${x(i)-4}" y="${y(v)-4}" width="8" height="8"/>`:`<circle cx="${x(i)}" cy="${y(v)}" r="4.5"/>`
      svg+='</g>'
    })
  })
  return svg+'</svg>'
}
function commit(next,msg){
  const why=reason(views.find(v=>v.id===next.view),next,aggregate(next))
  if(why){next.view='bar';msg+=' · Switched to Columns because the previous chart '+why}
  historyStack.push(state)
  state=next
  render();tell(msg)
}
function openSource(d,preset){
  if(data && state) memory.set(data.dataset,state)
  data=d
  state=preset||memory.get(d.dataset)||initial()
  historyStack.length=0; layer=0
  $('source').value=d.dataset
  $('search').value=''
  $('gallery').hidden=true;$('suite').hidden=false
  render();tell(d.label+' · '+(preset?'Example opened':memory.has(d.dataset)?'Previous question restored':'New bindings and filters for this dataset'))
}
function drawer(on){
  $('drawer').hidden=!on
  $('edit').setAttribute('aria-expanded',on)
  if(on) $('search').focus()
}
$('edit').onclick=()=>drawer($('drawer').hidden)
$('undo').onclick=()=>{if(historyStack.length){state=historyStack.pop();render();tell('Last edit undone')}}
$('back').onclick=()=>{$('suite').hidden=true;$('gallery').hidden=false;$('resume').focus()}
$('resume').onclick=()=>{if(state){$('suite').hidden=false;$('gallery').hidden=true;render()}else openSource(datasets[0])}
$('source').innerHTML=datasets.map(d=>option(d.dataset,d.label)).join('')
$('source').onchange=e=>openSource(datasets.find(d=>d.dataset===e.target.value))
$('group').onchange=e=>commit({...state,x:e.target.value},'Grouping changed')
$('view').onchange=e=>{
  const next={...state,view:e.target.value}
  if(next.view==='scatter' && state.ys.length===1) next.ys=[...state.ys,measures().filter(f=>!state.ys.includes(f.field)).at(-1).field]
  commit(next,next.view==='scatter'?'Layer 1 → horizontal · Layer 2 → vertical':'Chart changed')
}
$('remove').onclick=()=>commit({...state,ys:state.ys.slice(0,1),view:state.view==='scatter'?'dot':state.view},'Layer 2 removed')
function bind(index,j,preview){
  const f=data.fields[index]
  if(f.kind!=='measure')return tell(f.label+' is a grouping field. Use Group by instead.')
  if(state.ys[1-j]===f.field)return tell('Already on the other layer')
  const ys=state.ys.slice();ys[j]=f.field
  const next={...state,ys}
  const msg=f.label+' → Layer '+(j+1)+' · '+fmt(sum(aggregate(next),j))+' '+f.unit
  if(preview){
    const why=reason(views.find(v=>v.id===next.view),next,aggregate(next))
    $('notice').textContent='Preview · '+msg+(why?' · Changes chart to Columns':'')
  }
  else commit(next,msg)
}
function list(){
  const query=$('search').value.toLowerCase()
  $('fields').replaceChildren()
  data.fields.forEach((f,i)=>{
    if(!f.label.toLowerCase().includes(query))return
    const b=document.createElement('button')
    b.textContent=f.label+' · '+(f.unit||f.kind)
    b.title=f.about;b.draggable=true
    b.onclick=()=>bind(i,layer,false)
    b.onfocus=()=>{if(drag===null && f.kind==='measure' && state.ys[1-layer]!==f.field)bind(i,layer,true)}
    b.ondragstart=e=>{drag=i;e.dataTransfer.setData('text/plain',f.label);b.focus()}
    b.ondragend=()=>{if(drag!==null){drag=null;tell('Cancelled · layers unchanged')}}
    $('fields').append(b)
  })
  if(!$('fields').children.length)$('fields').textContent='No matching fields'
}
$('search').oninput=list
function slots(){
  $('slots').replaceChildren()
  for(let j=0;j<2;j++){
    const b=document.createElement('button')
    b.textContent='Layer '+(j+1)+' → '+(field(state.ys[j])?.label||'Add measure')
    b.setAttribute('aria-pressed',layer===j)
    b.onclick=()=>{layer=j;slots();$('search').focus();tell('Choose a field for layer '+(j+1))}
    b.ondragover=e=>{if(drag!==null){e.preventDefault();if(!b.classList.contains('over'))bind(drag,j,true);b.classList.add('over')}}
    b.ondragleave=()=>b.classList.remove('over')
    b.ondrop=e=>{e.preventDefault();b.classList.remove('over');if(drag!==null){const i=drag;drag=null;bind(i,j,false)}}
    $('slots').append(b)
  }
}
function plot(){if(state&&!$('suite').hidden)$('plot').innerHTML=chart(state,aggregate(state))}
new ResizeObserver(plot).observe($('plot'))
function render(){
  const rows=aggregate(state)
  $('about').textContent=data.about
  $('undo').disabled=!historyStack.length
  $('remove').hidden=state.ys.length===1
  $('group').innerHTML=groups().map(f=>option(f.field,'By '+f.label)).join('')
  $('group').value=state.x
  const fits=views.filter(v=>!reason(v,state,rows))
  $('view').innerHTML=fits.map(v=>option(v.id,v.label)).join('')
  $('view').value=state.view
  $('deck').replaceChildren()
  for(const v of fits){
    const b=document.createElement('button')
    b.textContent=v.label
    b.setAttribute('aria-pressed',state.view===v.id)
    b.onclick=()=>{$('view').value=v.id;$('view').dispatchEvent(new Event('change'));$('deck').querySelector('[aria-pressed=true]').focus()}
    $('deck').append(b)
  }
  $('filters').replaceChildren()
  for(const f of groups().filter(f=>!['measure','time'].includes(f.kind))){
    const k=f.field, select=document.createElement('select')
    select.setAttribute('aria-label',f.label)
    select.innerHTML=option('','All · '+f.label)+[...new Set(data.data.map(r=>r[k]))].map(v=>option(v,v)).join('')
    select.value=state.filters[k]||''
    select.onchange=()=>{
      const filters={...state.filters}
      if(select.value)filters[k]=select.value;else delete filters[k]
      const idx=[...$('filters').children].indexOf(select)
      commit({...state,filters},f.label+' · '+(select.value||'All'))
      $('filters').children[idx].focus()
    }
    $('filters').append(select)
  }
  $('totals').innerHTML=state.ys.map((k,i)=>`<span style="color:var(--${i?'b':'a'})">${i?'■':'●'} ${esc(field(k).label)} &nbsp;${fmt(sum(rows,i))} ${esc(field(k).unit)}</span>`).join('')
  $('values').innerHTML=views.filter(v=>!fits.includes(v)).map(v=>esc(v.label+' '+reason(v,state,rows))).join(' · ')+table(state,rows)
  const active=$('fields').contains(document.activeElement)?document.activeElement.textContent:null
  slots();list();plot()
  if(active)Array.from($('fields').children).find(b=>b.textContent===active)?.focus()
}
for(const d of datasets){
  data=d
  const s=initial()
  for(const v of views){
    if(reason(v,s,aggregate(s)))continue
    const example={...s,view:v.id}
    if(v.id==='scatter')example.ys=[s.ys[0],measures().at(-1).field]
    const card=document.createElement('button')
    card.innerHTML='<small>'+esc(v.label)+'</small><h2>'+esc(d.label)+'</h2>'+
      (v.id==='table'?table(example,aggregate(example).slice(0,3)):chart(example,aggregate(example),true))+
      '<p>'+esc(d.about)+' →</p>'
    card.dataset.key=d.dataset
    card.onclick=()=>{openSource(d,example);$('source').focus();window.scrollTo(0,0)}
    $('cards').append(card)
  }
}
data=null

$('browse').innerHTML=option('','All datasets')+$('source').innerHTML
$('browse').onchange=e=>{
  for(const card of $('cards').children)card.hidden=!!e.target.value && card.dataset.key!==e.target.value
}
