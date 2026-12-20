const W=D.id==='V03', BEST=true, F=D.fields, R=D.rows, axes=['gdp_pcap','lex']
const names=W?['Across','Up']:['Group','Events'], search=el('input'), material=id('material')
const fmt=n=>n.toLocaleString('en-US',{maximumFractionDigits:2})
const allowed=i=>W?axes:i?D.measures:D.dims
const info=k=>{
 const f=F[k]
 return '<b>'+f.label+'</b><small>'+(W?'World':'Cedar Valley')+' · '+f.unit+' · '+f.grain+'</small><small>'+f.meaning+'</small><small>↳ '+f.source+'</small>'
}
let slots,active,pin,marks,raf,restoreTrace
id('clock').hidden=id('finish').hidden=true
material.add(new Option('Light'))
id('chapter').textContent=W?'03   /   WORLD   •   1960 – 2024':'06   /   CEDAR VALLEY   •   SYNTHETIC'
el('h1').textContent=W?'A lifetime of change':'Where did care use shift?'
id('intro').textContent=W?'Choose a country and scrub the year. Swap the axes from either shelf.':'Compare 2024 with 2025 per 1,000 member-months. Change either shelf to regroup the plan.'
const cards=id('cards')
cards.innerHTML=W?'<select id="country" aria-label="Country"></select><label>Year <output id="date"></output><input id="year" type="range" min="1960" max="2024"></label><button id="toggle">Trail</button>':'<button id="toggle">Gap to plan</button><span id="totals"></span>'
if(W){
 id('country').style.cssText='font:inherit;padding:10px;max-width:100%;background:var(--panel);color:var(--ink)'
 for(const r of [...R].sort((a,b)=>a.name.localeCompare(b.name)))id('country').add(new Option(r.name))
 id('year').oninput=id('country').onchange=render
}
let alt
id('toggle').onclick=()=>{alt=!alt;render();FEEL.play('snap')}
function reset(){
 slots=W?[...axes]:[D.dims[0],D.measures[0]]
 if(W){id('country').value='India';id('year').value=2024}
 active=0;alt=W;search.value='';render()
}
const text=(x,y,s,a='start')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+a+'">'+s+'</text>'
const line=(x,y,u,v,c='var(--edge)',w=1)=>'<path d="M'+x+' '+y+' L'+u+' '+v+'" stroke="'+c+'" stroke-width="'+w+'"/>'
const dot=(x,y,r,c)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'" fill-opacity=".73" stroke="var(--ink)" stroke-width=".8"/>'
function world(a,b){
 const year=+id('year').value, target=id('country').value
 id('date').value=year
 const points=R.filter(r=>r.series[year]).sort((u,v)=>v.series[year][2]-u.series[year][2])
 const t=[[100,1000,10000,100000],[20,40,60,80]],idx=axes.indexOf(a)
 const norm=(i,v)=>i?v/100:(Math.log10(v)-2)/4
 const x=v=>90+730*norm(idx,v),y=v=>426-390*norm(1-idx,v)
 const xy=v=>[x(v[idx]),y(v[1-idx])]
 const regions={africa:'#50cbb5',americas:'#ffab52',asia:'#9895ff',europe:'#ed77a2'}
 let html=text(90,18,F[b].label+' ↑')+text(820,480,F[a].label+' →','end')
 for(const n of t[idx])html+=line(x(n),36,x(n),426)+text(x(n),450,fmt(n),'middle')
 for(const n of t[1-idx])html+=line(90,y(n),820,y(n))+text(80,y(n)+4,fmt(n),'end')
 Object.entries(regions).forEach(([k,c],i)=>{html+=dot(100+i*125,475,6,c)+text(113+i*125,480,k)})
 const table=[['Country','Region','Income','Years','People']]
 let summary=target+' · No complete observation in '+year,trail=''
 for(const r of points){
  const v=r.series[year],[u,z]=xy(v),[g,l,p]=v
  const desc=r.name+' · '+r.region+' · '+year+' · $'+fmt(g)+' · '+fmt(l)+' years · '+fmt(p)+' people'
  const prev=r.series[year-1]
  html+=mark(desc,dot(u,z,42*Math.sqrt(p/1450936000),regions[r.region])+'<circle cx="'+u+'" cy="'+z+'" r="5" fill="transparent"><title>'+desc+'</title></circle>',[...(prev?xy(prev):[u,z]),u,z])
  table.push([r.name,r.region,fmt(g),fmt(l),fmt(p)])
  if(r.name===target){
   summary=desc
   if(alt)for(let j=1961;j<=year;j++)if(r.series[j-1]&&r.series[j])trail+=line(...xy(r.series[j-1]),...xy(r.series[j]),'var(--ink)',2)
   trail+='<circle cx="'+u+'" cy="'+z+'" r="'+(6+42*Math.sqrt(p/1450936000))+'" fill="none" stroke="var(--ink)" stroke-width="2"/>'
  }
 }
 id('key').textContent=points.length+' complete observations · Income in 2021 international dollars (log scale) · Life expectancy in years · Area = population. Inspect small countries in Exact values.'
 return [500,html+'<g pointer-events="none">'+trail+'</g>',table,summary]
}
function coverage(a,b){
 const sum=(rs,k)=>rs.reduce((n,r)=>n+r[k],0)
 const pair=rs=>[2024,2025].map(y=>{
  const part=rs.filter(r=>r.year===y),n=sum(part,b),m=sum(part,'months')
  return {n,m,rate:1000*n/m}
 })
 const plan=pair(R)
 id('totals').textContent='Plan   '+plan.map(p=>fmt(p.rate)).join(' → ')+' per 1,000'
 const rows=[...new Set(R.map(r=>r[a]))].map(k=>{
  const counts=pair(R.filter(r=>r[a]===k))
  const [start,end]=counts.map((p,i)=>p.rate-(alt?plan[i].rate:0))
  return {k,counts,start,end,change:end-start}
 }).sort((p,q)=>q.change-p.change)
 const max=Math.max(1,...rows.flatMap(r=>[Math.abs(r.start),Math.abs(r.end)]))
 const x=v=>alt?426+227*v/max:184+455*v/max,h=rows.length*63+70
 let html=line(x(0),30,x(0),h-20)+text(16,19,F[a].label)+text(x(0),19,'0','middle')+text(705,19,'2024 → 2025')+text(860,19,'Δ','end')
 const table=[[F[a].label,'2024 events / months','2025 events / months','2024','2025','Δ']]
 const signed=v=>(v>0?'+':'')+fmt(v)
 rows.forEach(({k,counts,start,end,change},i)=>{
  const y=62+63*i,u=x(start),v=x(end),c=change>0?'#faa657':'#44cabb'
  const parts=counts.map(p=>fmt(p.n)+' / '+fmt(p.m))
  const desc=k+' · events / member-months   '+parts.join(' → ')+' · Δ '+signed(change)
  html+=mark(desc,'<rect y="'+(y-26)+'" width="880" height="52" fill="transparent"/>'+text(16,y+5,k)+line(184,y,639,y)+line(u,y,v,y,c,5)+dot(v,y,7,c)+'<circle cx="'+u+'" cy="'+y+'" r="10" stroke="var(--ink)" stroke-width="2" fill="none"/>'+text(743,y+5,fmt(start)+' → '+fmt(end),'middle')+text(870,y+5,signed(change),'end'),[u,y,v,y])
  table.push([k,...parts,fmt(start),fmt(end),signed(change)])
 })
 id('key').textContent='○ 2024   ● 2025   ·   '+(alt?'Each group rate minus its own year’s plan rate.':'Events ÷ covered months × 1,000.')+' Ordered by change before rounding. '+F.months.meaning+' · '+F.months.source
 return [h,html,table,(alt?'Gap to plan':'Rate')+' · '+F[b].label+' per 1,000 member-months · Select a row for counts.']
}
function render(){
 pin=null;marks=[];shelves()
 id('toggle').setAttribute('aria-pressed',alt)
 const [h,html,table,summary]=(W?world:coverage)(...slots)
