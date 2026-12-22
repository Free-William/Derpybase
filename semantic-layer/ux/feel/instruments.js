// Optional Studio Feel primitives. All dimensions are in viewBox units.
window.StudioInstruments = (() => {
  const svg = (parent, tag, attrs, text) => {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag)
    for (const [k,v] of Object.entries(attrs)) node.setAttribute(k,v)
    if (text != null) node.textContent = text
    parent.append(node)
    return node
  }
  function history(parent, samples, mode, label) {
    const peak = Math.max(0, ...samples.map(d=>d.value))
    const chart = svg(parent,'svg',{viewBox:'0 0 300 94', role:'img',
      'aria-label':label+' · '+samples.map(d=>d.label+' '+d.value).join(', ')})
    const ink = 'currentColor', line = 'var(--line)'
    const draw = (d,stroke=ink,width=2) => svg(chart,'path',{d,stroke,'stroke-width':width,fill:'none'})
    const n = samples.length || 1, step = 288/n
    const points = samples.map(({value},i)=>[6+(i+.5)*step,84-74*value/(peak||1)])
    if (mode==='orbit') {
      const polar = (a,r)=>[150+Math.sin(a)*r,48-Math.cos(a)*r]
      for (const r of [17,30,43]) svg(chart,'circle',{cx:150,cy:48,r,stroke:line,fill:'none'})
      for (const sign of [-1,1]) for(let i=0;i<5;i++){
        const x=150+sign*(57+18*i)
        draw('M'+x+' 42v12',line)
      }
      draw('M6 48H102 M198 48H294',line)
      samples.forEach(({value,label},i)=>{
        const a=2*Math.PI*i/n
        const spoke=draw('M'+polar(a,17)+'L'+polar(a,17+26*value/(peak||1)),ink,Math.min(7,78/n))
        svg(spoke,'title',{},label+' · '+value)
      })
      svg(chart,'text',{x:150,y:52,'text-anchor':'middle',fill:ink,'font-size':12},n+'d')
      return
    }
    for (let y of [10,47,84]) draw('M6 '+y+'H294',line,1)
    if(mode==='ridge' && points.length) {
      const d='M'+points.join(' L')
      svg(chart,'path',{d:d+' V84 H'+points[0][0]+'Z',fill:ink,opacity:.14})
      draw(d)
    }
    points.forEach(([x,y],i)=>{
      const g=svg(chart,'g',{fill:ink})
      svg(g,'title',{},samples[i].label+' · '+samples[i].value)
      if(mode==='ridge') svg(g,'circle',{cx:x,cy:y,r:3})
      if(mode==='track') svg(g,'path',{d:'M'+(x-step*.37)+' 84h'+step*.74+'l6 '+(y-84)+'h-'+step*.74+'Z'})
      if(mode==='blocks') for(let j=0;j<Math.round((84-y)/7.4);j++)
        svg(g,'rect',{x:x-step*.4,y:78-j*7.4,width:step*.8,height:6})
      svg(g,'rect',{x:x-step/2,y:0,width:step,height:90,fill:'transparent'})
    })
  }
  // Render shares along one axis, retaining sub-pixel shares for dense rows.
  function badge(parent, parts, mode) {
    const chart=svg(parent,'svg',{viewBox:'0 0 24 24','aria-hidden':true})
    const sum=parts.reduce((a,p)=>a+p.value,0)
    let offset=0
    for(const {value,color} of parts){
      const size=20*value/sum
      if(mode==='orbit') svg(chart,'circle',{cx:12,cy:12,r:8,pathLength:20,fill:'none',
        stroke:color,'stroke-width':6,'stroke-dasharray':size+' '+(20-size),
        'stroke-dashoffset':-offset,transform:'rotate(-90 12 12)'})
      else svg(chart,'rect',{x:2+offset,y:mode==='ridge'?6:3,width:size,height:mode==='ridge'?12:18,
        transform:({ridge:'rotate(45 12 12) scale(.85) translate(2 2)',track:'translate(3 0) skewX(-14)',blocks:''})[mode],fill:color})
      offset+=size
    }
  }
  return {history,badge}
})()
