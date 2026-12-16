// The header is the only input needed to prepare a local query.
// Result rows live in this tab. No store, upload or automatic type coercion.
(() => {
  'use strict';
  function* records(text, headerOnly=false) {
    let row=[], value='', quoted=false, closed=false;
    for (let i=0; i<text.length; i++) {
      const c=text[i];
      if (quoted) {
        if (c!=='"') value+=c;
        else if (text[i+1]==='"') { value+='"'; i++; }
        else { quoted=false; closed=true; }
      } else if (c===',' || c==='\n' || c==='\r') {
        row.push(value);
        value=''; closed=false;
        if (c!==',') {
          if (c==='\r' && text[i+1]==='\n') i++;
          yield row;
          row=[];
        }
      } else if (c==='"' && !value && !closed) quoted=true;
      else if (closed || c==='"') throw Error('Invalid CSV quoting');
      else value+=c;
    }
    if (quoted || headerOnly) throw Error('Incomplete CSV header or quoted field');
    if (row.length || value || closed) yield [...row,value];
  }
  window.localQuery = async (file, host, done, say) => {
    const cap=65536;
    const header=records(await file.slice(0,cap).text(),file.size>cap).next().value;
    if (!header || new Set(header).size!==header.length || header.some(k=>!k.trim() || k in {}))
      throw Error('Use distinct nonempty column names');
    const h=(parent,tag,text)=>SUITE_APP.h(tag,null,text,parent);
    host.replaceChildren();
    h(host,'strong','Local CSV · choose columns before running. Values start as text. Tick numeric for measures.');
    const search=h(host,'input');
    search.placeholder='Find columns';
    const panel=h(host,'div');
    panel.className='values';
    const fields=header.map((key,i)=>{
      const label=h(panel,'label',key);
      const pick=h(label,'input'), numeric=h(label,'input');
      pick.type=numeric.type='checkbox';
      pick.setAttribute('aria-label','Return '+key);
      numeric.setAttribute('aria-label','Numeric '+key);
      h(label,'span','Numeric');
      return {key,i,pick,numeric,label};
    });
    search.oninput=()=>fields.forEach(f=>f.label.style.display=f.key.toLowerCase().includes(search.value.toLowerCase())?'':'none');
    const filter=h(host,'select');
    filter.setAttribute('aria-label','Query filter');
    filter.add(new Option('All rows',''));
    header.forEach((key,i)=>filter.add(new Option(key,String(i))));
    const match=h(host,'input');
    match.setAttribute('aria-label','Equals');
    match.placeholder='Equals';
    const run=h(host,'button','Run query');
    run.onclick=async () => {
      try {
        const chosen=fields.filter(f=>f.pick.checked).map(f=>({...f,measure:f.numeric.checked}));
        if (!chosen.length) throw Error('Pick at least one result field');
        const index=filter.value, target=match.value;
        const rows=[], source=records(await file.text());
        source.next();
        let n=1;
        for (const row of source) {
          n++;
          if (row.length!==header.length) throw Error('Wrong column count at record '+n);
          if (index!=='' && row[index]!==target) continue;
          const out={};
          for (const f of chosen) {
            const v=row[f.i];
            if (f.measure && v!=='' && (!v.trim() || !Number.isFinite(Number(v)))) throw Error('Invalid '+f.key+' at record '+n);
            out[f.key]=f.measure ? (v==='' ? null : Number(v)) : v;
          }
          rows.push(out);
        }
        if (!rows.length) throw Error('No rows match');
        done(file.name,chosen.map(f=>({field:f.key,label:f.key,kind:f.measure?'measure':'dim',agg:f.measure?'sum':''})),rows);
      } catch (error) { say(error.message); }
    };
    h(host,'button','Cancel').onclick=()=>host.replaceChildren();
  };
})();
