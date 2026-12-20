// Run inside the offline page's browser console. Restores the current choices.
(()=>{
 const saved={...s}
 try {
  let n=0
  function verify(condition,why){if(!condition)throw Error(why);n++}
  function inspect(){
   draw()
   verify(!/NaN|undefined|Infinity/.test($('#plot').innerHTML),'invalid')
   const svg=$('svg')
   for(const t of svg.querySelectorAll('text')){
    const r=t.getBBox()
    verify(r.x>=-1&&r.x+r.width<=841,'cropped '+t.textContent)
   }
  }
  if(W){
   for(s.year=1960;s.year<=2024;s.year++){
    inspect()
    for(const dot of document.querySelectorAll('.mark'))verify(+dot.getAttribute('cx')<=840,'domain')
   }
  }else for(s.group of D.dims)for(s.measure of D.measures){
   if(J)for(s.minute of [15,60,120,360,1440,10080,43200])for(s.back of [false,true]){
    inspect()
    verify([...document.querySelectorAll('tbody tr')].reduce((a,r)=>a+Number(r.lastChild.textContent),0)===(s.measure==='returns'?56:s.back?51:1414),'conservation')
   }else for(s.year of (B?[2024,2025]:[2025])){
    inspect()
    const table=[...document.querySelectorAll('tbody tr')]
    if(B)verify(table.at(-1).children[5].textContent==='100','share')
   }
  }
  s={...initial};controls();draw()
  return n
 } finally { s=saved; controls(); draw() }
})()
