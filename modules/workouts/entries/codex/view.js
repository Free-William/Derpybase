const $=s=>document.querySelector(s)
const {sockets,measure,rules,mark,controls}=layer
const fields=[sockets.group,sockets.time,sockets.detail,measure.sum]
let facts
try{facts=Series.bind(layer)}catch(error){
  $('#feedback').textContent=error.message
  throw error
}
const val=r=>r[3]
const fmt=measure.format==='duration'?Series.duration:n=>'$'+Math.round(n).toLocaleString('en-US')
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const distinct=(rows,i)=>[...new Set(rows.map(r=>r[i]))].sort()
const dates=distinct(facts,1)
const total=rows=>rows.reduce((n,r)=>n+val(r),0)
const sum=(rows,key)=>Series.sumBy(rows,key,val)
const ranked=m=>[...m].sort(([a,x],[b,y])=>y-x||a.localeCompare(b))
const state={}, plot=$('#plot'), feedback=$('#feedback')
let selection=[],audio,night=false
function remember(key,fallback){
  try{return localStorage.getItem('studio-'+key)||fallback}catch{return fallback}
}
function tone(){
  if(state.sound!=='On'||!window.AudioContext)return
  audio??=new AudioContext()
  const osc=audio.createOscillator(), gain=audio.createGain()
  osc.frequency.value=520
  gain.gain.setValueAtTime(.03,audio.currentTime)
  gain.gain.exponentialRampToValueAtTime(.0001,audio.currentTime+.09)
  osc.connect(gain).connect(audio.destination)
  osc.start();osc.stop(audio.currentTime+.1)
}
document.title=layer.title+' · Studio'
$('main').style.maxWidth=(layer.size[0]+238)+'px'
$('h1').textContent=layer.title
$('#edition').textContent='WORKOUT WEDNESDAY  /  '+layer.id
$('#note').textContent=layer.note
$('footer').innerHTML='<a href="'+layer.link+'">'+esc(layer.author)+' · Original challenge ↗</a><a href="'+layer.url+'">'+esc(layer.file)+' ↗</a>'
controls.push(['look','Display',['Paper','Night'],'Paper'],['sound','Sound',['Off','On'],remember('sound','Off')])
for(const [key,label,type,initial] of controls){
  state[key]=initial
  const el=document.createElement(Array.isArray(type)?'select':type==='button'?'button':'input')
  el.id=key
  if(Array.isArray(type)) for(const option of type) el.add(new Option(option,option))
  else if(type==='date'){el.type='date';el.min=dates[0];el.max=dates.at(-1)}
  else {el.type='button';el.textContent=label;el.onclick=()=>{selection=[];draw();tone()}}
  if(type!=='button'){
    const wrap=document.createElement('label')
    wrap.textContent=label;wrap.append(el);$('#controls').append(wrap)
    el.value=initial
    el.onchange=()=>{
      const next={...state,[key]:el.value}
      if(!el.value||!el.validity.valid||next.start>next.end){
        feedback.textContent='Choose dates within '+dates[0]+' – '+dates.at(-1)+', start first.'
        el.value=state[key];return
      }
      state[key]=el.value
      if(key==='sound')try{localStorage.setItem('studio-sound',el.value)}catch{}
      draw();tone()
    }
  }else $('#controls').append(el)
}
function heading(a,b){
  $('#sub').innerHTML='<span>'+esc(a)+'</span><span>'+esc(b)+'</span>'
}
function comet(){
  const before=dates[dates.indexOf(state.year)-rules.lag]
  const pairs=distinct(facts,0).map(name=>{
    const series=sum(facts.filter(r=>r[0]===name),r=>r[1])
    const [a,b]=Series.pair(series,dates,state.year,rules.lag)
    return {name,a,b,d:b-a}
  })
  if(state.sort!=='Name')pairs.sort((x,y)=>state.sort==='Change'?y.d-x.d:y.b-x.b)
  const max=Math.ceil(Math.max(...pairs.flatMap(p=>[p.a,p.b]))/20000)*20000
  const x=n=>10+480*n/max
  heading(before+' → '+state.year+'  ·  Sales',pairs.filter(p=>p.d>0).length+' of '+pairs.length+' grew')
  plot.className='comets'
  plot.innerHTML='<div class="axis comet"><span>Sub-category</span><span>$0 – '+fmt(max)+'  ·  Dot marks '+state.year+'</span><span>Sales  /  Change</span></div>'+pairs.map(({name,a,b,d})=>{
    const c=d<0?'var(--down)':'var(--accent)', A=x(a), B=x(b)
    const info=name+' · '+before+' '+fmt(a)+' → '+state.year+' '+fmt(b)+' ('+(d>=0?'+':'−')+fmt(Math.abs(d))+')'
    return '<div class="row" tabindex="0" data-info="'+esc(info)+'"><span>'+esc(name)+'</span><svg aria-hidden="true" viewBox="0 0 500 28" height="28" preserveAspectRatio="none"><path d="M10 14H490" stroke="var(--line)"/><g fill="'+c+'">'+
      (night?'<line x1="'+A+'" x2="'+B+'" y1="14" y2="14" stroke="'+c+'" stroke-width="4" stroke-dasharray="3 2"/>':'')+
      '<polygon points="'+Series.taper(A,B,14,rules.tail,rules.head)+'" opacity="'+(night?.65:1)+'"/><circle cx="'+B+'" cy="14" r="'+rules.head+'"/><circle cx="'+A+'" cy="14" r="2" fill="var(--card)" stroke="'+c+'"/></g></svg><strong>'+fmt(b)+'</strong><small style="color:'+c+'">'+(d>0?'+':'')+(100*d/a).toFixed(1)+'%</small></div>'
  }).join('')
}
function heat(){
  const {start,end,grain,project}=state
  const cal=Series.calendar(start,end,rules,grain)
  const rows=facts.filter(([n,d,p])=>d>=start&&d<=end&&(project==='All'||project===p))
  const people=ranked(sum(rows,r=>r[0]))
  const cells=sum(rows,r=>r[0]+'|'+cal.key(r[1]))
  const max=Math.max(...cells.values())
  heading(cal.grain+' · '+people.length+' people',fmt(total(rows))+' total')
  if(!people.length){plot.textContent='No entries for this project and range.';return}
  const label=d=>new Date(d).toLocaleDateString('en-GB',{timeZone:'UTC',month:'short',...(d.length===7?{year:'numeric'}:{day:'numeric',...(cal.grain==='Days'?{weekday:'short'}:{})})})
  plot.innerHTML='<table><thead><tr><th>Team</th>'+cal.ticks.map(d=>'<th>'+label(d).replace(' ','<br>')+'</th>').join('')+'<th>Total ↓</th></tr></thead><tbody>'+people.map(([name,n])=>{
    return '<tr><th>'+esc(name)+'</th>'+cal.ticks.map(d=>{
      const v=cells.get(name+'|'+d)
      if(v===undefined)return '<td aria-label="No record"></td>'
      const t=Math.round(10+90*v/max)
      const info=esc(name+' · '+(cal.grain==='Weeks'?'Week of ':'')+d+' · '+fmt(v))
      if(night)return '<td tabindex="0" data-info="'+info+'"><i class="bubble" style="--diameter:'+Math.round(21*Math.sqrt(v/max))+'px"></i>'+fmt(v)+'</td>'
      return '<td tabindex="0" data-info="'+info+'" style="background:color-mix(in srgb,var(--heat) '+(t>58?Math.max(t,72):Math.min(t,50))+'%,var(--card));color:'+(t>58?'white':'#101529')+'">'+fmt(v)+'</td>'
    }).join('')+'<td style="background-image:linear-gradient(to right,var(--shade) '+n/people[0][1]*100+'%,transparent 0);border-left:3px solid var(--accent)">'+fmt(n)+'</td></tr>'
  }).join('')+'</tbody></table>'
}
function line(name,series,max,large=false){
  const h=large?140:90, w=large?440:180, x=i=>4+(w-8)*i/(dates.length-1)
  let path='',stems='',isolated='',prev=false,top=-1,peak=0
  dates.forEach((date,i)=>{
    const v=series.get(date)
    if(v!=null){
      if(v>top){top=v;peak=i}
      const a=x(i).toFixed(1),b=(h-5-v/max*(h-12)).toFixed(1)
      if(!prev&&!series.has(dates[i+1]))isolated+='<circle cx="'+a+'" cy="'+b+'" r="1.6" fill="var(--accent)"/>'
      stems+='M'+a+' '+(h-5)+'V'+b
      path+=night && large && prev?'H'+a+'V'+b:(prev?'L':'M')+a+' '+b
    }
    prev=v!=null
  })
  const id=panels.push({name,series})-1
  return '<figure tabindex="0" data-panel="'+id+'" aria-label="'+esc(name)+' monthly sales. Use arrow keys."><figcaption><b>'+esc(name)+'</b><span>'+fmt([...series.values()].reduce((a,b)=>a+b,0))+'</span></figcaption>'+
    '<svg viewBox="0 0 '+w+' '+h+'" height="'+h+'" preserveAspectRatio="none"><path d="M4 7H'+(w-4)+'M4 '+h/2+'H'+(w-4)+'M4 '+(h-5)+'H'+(w-4)+'" stroke="var(--line)"/>'+
    (night?'<path d="'+stems+'" stroke="var(--accent)" opacity=".33" stroke-width="2"/>':'')+
    '<path d="'+path+'" stroke="var(--accent)" stroke-width="'+(night?2.2:1.6)+'" vector-effect="non-scaling-stroke" fill="none"/>'+
    isolated+'<circle cx="'+x(peak)+'" cy="'+(h-5-top/max*(h-12))+'" r="3" fill="var(--accent)"/><line class="cursor" y2="100%" stroke="var(--ink)" opacity="0"/></svg>'+
    '<output>Peak '+dates[peak]+' · '+fmt(top)+'</output></figure>'
}
let panels=[],cursor=0
function trace(i){
  cursor=Math.max(0,Math.min(dates.length-1,i))
  const d=dates[cursor]
  plot.querySelectorAll('figure').forEach((el,j)=>{
    const v=panels[j].series.get(d), line=el.querySelector('line')
    const w=el.querySelector('svg').viewBox.baseVal.width
    for(const k of ['x1','x2'])line.setAttribute(k,4+(w-8)*cursor/(dates.length-1))
    line.setAttribute('opacity','.7')
    el.querySelector('output').textContent=d+' · '+(v==null?'No orders':fmt(v))
  })
}
function trellis(){
  if(rules.domain!=='shared')throw Error('Select a shared calendar domain for linked inspection.')
  const field=fields.indexOf(rules.partition)
  const groups=ranked(sum(facts,r=>r[field]))
  if(state.sort==='Name')groups.sort(([a],[b])=>a.localeCompare(b))
  const series=groups.map(([name])=>[name,sum(facts.filter(r=>r[field]===name),r=>r[1])])
  const max=Math.ceil(Math.max(...series.flatMap(([,m])=>[...m.values()]))/5000)*5000
  heading(dates[0]+' → '+dates.at(-1),'Monthly sales · $0 – '+fmt(max))
  plot.innerHTML='<div class="grid" style="grid-template-columns:repeat('+state.cols+',minmax(133px,1fr))">'+series.map(([n,m])=>line(n,m,max)).join('')+'</div>'
}
function drill(){
  const fieldsInPath=rules.path.map(k=>fields.indexOf(k))
  const visible=facts.filter(r=>selection.every((key,i)=>r[fieldsInPath[i]]===key))
  const groups=(rows,i)=>ranked(sum(rows,r=>r[fieldsInPath[i]]))
  const parents=groups(facts,0)
  function bar([key,v],i,max){
    return '<button class="bar '+(i?'child ':'')+(selection[i]===key?'picked':'')+'" aria-pressed="'+(selection[i]===key)+'" data-level="'+i+'" data-key="'+esc(key)+'"><span>'+esc(key)+'</span><i style="width:'+100*v/max+'%"></i><strong>'+fmt(v)+'</strong></button>'
  }
  const title=selection.join(' → ')||'All categories'
  heading(title,fmt(total(visible)))
  const m=sum(visible,r=>r[1]), max=Math.ceil(Math.max(...m.values())/1000)*1000
  plot.innerHTML=parents.map(p=>bar(p,0,parents[0][1])).join('')+
    (selection.length?groups(facts.filter(r=>r[0]===selection[0]),1).map(p=>bar(p,1,parents[0][1])).join(''):'')+
    '<h2>Monthly sales</h2><div class="axis"><span>'+dates[0]+' → '+dates.at(-1)+'</span><span>$0 – '+fmt(max)+'</span></div>'+line(selection.at(-1)||'All categories',m,max,true)
  plot.querySelectorAll('button').forEach(b=>b.onclick=()=>{
    selection=Series.path(selection,+b.dataset.level,b.dataset.key)
    draw();tone()
    Array.from(plot.querySelectorAll('button')).find(el=>el.dataset.key===b.dataset.key).focus({preventScroll:true})
  })
}
// Keep comet heads round when the chart column reflows.
const resize=new ResizeObserver(entries=>{
  for(const {target,contentRect} of entries){
    if(!contentRect.width)continue
    for(const c of target.querySelectorAll('circle')){
      const cx=c.getAttribute('cx')
      c.setAttribute('transform','translate('+cx+' 0) scale('+(500/contentRect.width)+' 1) translate(-'+cx+' 0)')
    }
  }
})
function draw(){
  resize.disconnect()
  night=state.look==='Night'
  document.body.classList.toggle('night',night)
  panels=[];cursor=0
  ;({comet,heat,drill,trellis})[mark]()
  plot.querySelectorAll('.row svg').forEach(svg=>resize.observe(svg))
  feedback.textContent=$('#sub').innerText.replace(/\s*\n/g,' · ')
  for(const el of plot.querySelectorAll('[data-info]')){
    el.setAttribute('aria-label',el.dataset.info)
    el.onfocus=el.onmouseenter=()=>feedback.textContent=el.dataset.info
  }
  for(const el of plot.querySelectorAll('figure')){
    el.onpointermove=e=>{
      const rect=el.querySelector('svg').getBoundingClientRect()
      const w=el.querySelector('svg').viewBox.baseVal.width
      trace(Math.round(((e.clientX-rect.left)*w/rect.width-4)/(w-8)*(dates.length-1)))
    }
    el.onkeydown=e=>{
      if(['ArrowLeft','ArrowRight'].includes(e.key)){
        e.preventDefault();trace(cursor+(e.key==='ArrowLeft'?-1:1))
      }
    }
  }
}
draw()
