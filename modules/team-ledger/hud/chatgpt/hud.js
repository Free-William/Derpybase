window.LEDGER_SRC = '../../sample/ledger_data.js'
window.LedgerHUD = (() => {
  const $ = s=>document.querySelector(s)
  const looks = {track:'Slipstream', ridge:'Highland', blocks:'Bit Party', orbit:'Night Watch'}
  const make = (parent,tag,cls,text)=>{
    const el=document.createElement(tag)
    el.className=cls
    if(text!=null) el.textContent=text
    parent.append(el)
    return el
  }
  let mode=new URLSearchParams(location.search).get('look')
  if(!Object.hasOwn(looks,mode)) mode='track'
  let repaint, selected, audio, audible=false
  try { audible=localStorage.getItem('ledger-sound')==='on' } catch {}
  const sound=$('#sound')
  function labelSound(){
    sound.textContent=audible?'Sound on':'Sound off'
    sound.setAttribute('aria-pressed',String(audible))
  }
  labelSound()
  sound.onclick=()=>{
    audible=!audible
    labelSound()
    try { localStorage.setItem('ledger-sound',audible?'on':'off') } catch {}
  }
  document.addEventListener('click',event=>{
    if(!audible || !event.target.closest('button') || !window.AudioContext) return
    audio ||= new AudioContext()
    const note=audio.createOscillator(), gain=audio.createGain(), t=audio.currentTime
    note.frequency.value=event.target.closest('.task')?440:660
    gain.gain.setValueAtTime(0,t)
    gain.gain.linearRampToValueAtTime(.04,t+.005)
    gain.gain.exponentialRampToValueAtTime(.0001,t+.07)
    note.connect(gain).connect(audio.destination)
    note.start(t)
    note.stop(t+.08)
  })
  const fold = hidden=>{
    $('#side').hidden=hidden
    $('#fold').textContent=hidden?'Show panel':'Hide panel'
    $('#fold').setAttribute('aria-expanded',String(!hidden))
  }
  $('#fold').onclick=()=>fold(!$('#side').hidden)
  fold(innerWidth<850)
  function theme(){
    document.body.dataset.mode=mode
    for(const b of $('#looks').children) b.setAttribute('aria-pressed',String(b.value===mode))
    repaint?.()
  }
  for(const [key,name] of Object.entries(looks)){
    const button=make($('#looks'),'button','',name)
    button.value=key
    button.onclick=()=>{mode=key; theme()}
  }
  theme()
  function picked(kind,id){
    selected=kind==='task'?id:null
    for(const b of document.querySelectorAll('.task')) b.setAttribute('aria-pressed',String(b.value===selected))
    fold(false)
    $('#side').scrollTop=0
  }
  function render(data,columns,tasks,roles,pick,fmt){
    repaint=()=>render(data,columns,tasks,roles,pick,fmt)
    const usage=$('#usage'), grid=$('#grid'), legend=$('#legend')
    const days=[...new Set(data.usage.map(u=>u.day))].sort()
    usage.replaceChildren()
    data.members.filter(m=>m.kind==='cloud-ai').forEach((m,i)=>{
      const rows=data.usage.filter(u=>u.member===m.member)
      const total=k=>rows.reduce((n,u)=>n+Number(u[k]||0),0)
      const key=total('tokens')?'tokens':'seconds'
      const samples=days.map(label=>({label,value:rows.filter(r=>r.day===label).reduce((n,u)=>n+Number(u[key]||0),0)}))
      const card=make(usage,'button','card')
      card.onclick=()=>pick('member',m.member)
      const name=make(card,'span','pilot',m.name)
      make(name,'span','num','0'+(i+1))
      make(card,'span','big',key==='tokens'?fmt(total(key))+' tokens':(total(key)/3600).toFixed(1)+' h worked')
      StudioInstruments.history(card,samples,mode,key)
      const dates=make(card,'span','dates',days[0]?.slice(5)||'No usage')
      make(dates,'span','',key+' / day')
      make(dates,'span','',days.at(-1)?.slice(5))
      make(card,'span','stats',total('runs')+' box runs · '+fmt(total('bytes'))+'B written')
      make(card,'span','small',[...new Set(rows.map(u=>[u.box,u.surface].filter(Boolean).join(' ')))].join(' · ')||'None metered')
      make(card,'span','note',data.families?.find(f=>f.member===m.member)?.meter_note)
    })
    const palette=mode==='ridge'
      ? ['#1d54ae','#7336ac','#9c277e','#ad2144','#006957','#04627b','#815d04','#a23d06','#70431e','#465569']
      : ['#70acff','#bf91ff','#f79cff','#ff799e','#45dcc2','#60defb','#ffce52','#ff9251','#e9ae79','#b4c3d7']
    roles=Object.fromEntries(Object.keys(roles).map((r,i)=>[r,palette[i]||'currentColor']))
    legend.replaceChildren()
    for(const [role,color] of Object.entries(roles)){
      const item=make(legend,'span','key')
      StudioInstruments.badge(item,[{value:1,color}],mode)
      make(item,'span','',role)
    }
    const cells=new Map()
    for(const c of data.contributions){
      const key=c.task+'\0'+c.member
      if(!cells.has(key)) cells.set(key,new Map())
      const counts=cells.get(key)
      counts.set(c.role,(counts.get(c.role)||0)+1)
    }
    $('.count').textContent=tasks.length?'Tasks shown · '+tasks.length+'   /   '+columns.length+' members':'No matching tasks'
    grid.replaceChildren()
    grid.style.setProperty('--cols',columns.length)
    const head=make(grid,'div','band heading')
    make(head,'span','title','Task / Member')
    for(const m of columns){
      const b=make(head,'button','person',m.name)
      b.title=m.kind
      b.onclick=()=>pick('member',m.member)
    }
    for(const t of tasks){
      const b=make(grid,'button','band task')
      b.value=t.task
      b.setAttribute('aria-pressed',String(selected===t.task))
      b.onclick=()=>pick('task',t.task)
      const title=make(b,'span','title')
      make(title,'strong','',t.task)
      make(title,'span','desc',t.title)
      b.title=t.task+' '+t.title
      const names=[b.title]
      for(const m of columns){
        const slot=make(b,'span','slot')
        const counts=cells.get(t.task+'\0'+m.member)
        if(!counts) continue
        slot.title=m.name+' · '+Array.from(counts,([r,n])=>r+' '+n).join(', ')
        names.push(slot.title)
        StudioInstruments.badge(slot,Array.from(counts,([r,value])=>({color:roles[r]||'currentColor',value})),mode)
      }
      b.setAttribute('aria-label',names.join('. '))
    }
  }
  return {render,picked}
})()
