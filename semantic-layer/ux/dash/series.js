// SPDX-License-Identifier: Apache-2.0
// Pure operators for ordered Studio dashboard series. Dates are ISO civil dates.
const Series = (() => {
  const day = 86400000
  const iso = n => new Date(n).toISOString().slice(0,10)
  function period(date, grain, weekStart=1) {
    const t = Date.parse(date)
    if (grain === 'Months') return date.slice(0,7)
    if (grain === 'Weeks') return iso(t - ((new Date(t).getUTCDay()-weekStart+7)%7)*day)
    return date
  }
  function calendar(start,end,{thresholds,weekStart},choice) {
    const span = (Date.parse(end)-Date.parse(start))/day
    if (!(span >= 0)) throw RangeError('End date must be on or after start date.')
    const grain = choice === 'Default' ? thresholds.find(([n])=>n===null || span<n)[1] : choice
    const key = d => period(d,grain,weekStart)
    const ticks = [...new Set(Array.from({length:span+1},(_,i)=>key(iso(Date.parse(start)+day*i))))]
    return {grain,key,ticks}
  }
  // Resolve roles once. Reject incompatible bindings before any chart is drawn.
  function bind({fields,sockets,measure,facts}) {
    const roles={...sockets,value:measure.sum}
    const indices=Object.entries(roles).map(([role,name])=>{
      const i=fields.indexOf(name)
      if(i<0)throw Error('Unknown '+role+' field: '+name)
      if(facts.some(r=>role==='value'?!Number.isFinite(r[i]):typeof r[i]!=='string'))
        throw Error(name+' needs '+(role==='value'?'numeric values':'dimension values')+' for '+role)
      return i
    })
    const lookup=Object.fromEntries(Object.keys(roles).map((k,i)=>[k,indices[i]]))
    return facts.map(r=>[r[lookup.group],r[lookup.time],r[lookup.detail],r[lookup.value]])
  }
  function sumBy(rows,key,value) {
    const out = new Map()
    for (const row of rows) {
      const k=key(row), v=value(row)
      if (k==null || !Number.isFinite(v)) throw Error('Missing grouping key or numeric measure.')
      out.set(k,(out.get(k)??0)+v)
    }
    return out
  }
  function path(current,level,key) {
    if (level<0 || level>current.length) throw Error('Select a parent first.')
    return [...current.slice(0,level),key]
  }
  function taper(a,b,y,tail,head) {
    return [[a,y-tail],[b,y-head],[b,y+head],[a,y+tail]].map(p=>p.join(',')).join(' ')
  }
  function pair(series,domain,end,lag) {
    const i=domain.indexOf(end)
    if(i<lag || !series.has(end) || !series.has(domain[i-lag])) return null
    return [series.get(domain[i-lag]),series.get(end)]
  }
  function duration(m) {
    return Math.floor(m/60)+'h '+String(m%60).padStart(2,'0')
  }
  return {bind,calendar,sumBy,path,taper,pair,duration}
})()
if(typeof module!=='undefined') module.exports=Series
