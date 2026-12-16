(() => {
  'use strict';
  const S = SUITE, A = SUITE_APP, M = WorkModel, R = S.R;
  const el = (parent,tag,text,cls) => A.h(tag,cls,text,parent);
  const dialog = el(document.body,'dialog');
  dialog.id = 'workbook';
  dialog.setAttribute('aria-label','Workbook');
  dialog.onkeydown = e => e.stopPropagation();
  const bar = el(dialog,'div',null,'line'), status = el(dialog,'output');
  const grid = el(dialog,'div',null,'grid'), rail = el(grid,'div',null,'rail'), reports = el(grid,'div',null,'reports');
  let book, model, selected, anchor, cross, history, query, operation, active, marks;
  const say = text => { status.textContent = text; };
  function guard(fn) {
    return (...args) => {
      try { fn(...args); }
      catch (error) { say(error.message); }
    };
  }
  function button(parent,label,fn,cls) {
    const b = el(parent,'button',label,cls);
    b.onclick = guard(e => { fn(e); A.blip('open'); });
    return b;
  }
  function control(parent,label,value,options,type='text') {
    const wrap = el(parent,'label',label);
    const c = el(wrap,options ? 'select' : 'input');
    if (options) for (const item of options) {
      const [k,title] = Array.isArray(item) ? item : [item,item || 'Unchanged'];
      c.add(new Option(title,k));
    }
    else c.type = type;
    if (value != null) c.value = value;
    c.setAttribute('aria-label',label);
    return c;
  }
  const line = p => el(p,'div',null,'line');
  const choice = id => R.workchoices.find(r => r.id === id);
  const label = k => model.get(k).label;
  const display = (f,v) => f.aliases.get(v) ?? String(v ?? '—');
  function update(next,msg) {
    if (typeof next.title !== 'string' || !Array.isArray(next.steps) || !Array.isArray(next.sheets) ||
        next.steps.some(s => !R.workbook.some(r => r.id === s.id) || !Array.isArray(s.keys) ||
          ['folder','name','about','expression','uid'].some(k => s[k] != null && typeof s[k] !== 'string')) ||
        next.sheets.some(s => !Array.isArray(s.keys) || !s.keys.length || typeof s.tip !== 'string' ||
          !Array.isArray(s.trail) || !/^#[a-f0-9]{6}$/i.test(s.color))) throw Error('Invalid workbook');
    const candidate = M.compile(S,next);
    for (const sh of next.sheets) {
      sh.keys.forEach(candidate.get);
      sh.trail.forEach(t => { candidate.get(t.key); t.keys.forEach(candidate.get); });
    }
    if (book) history.push(book);
    book = next;
    model = candidate;
    selected = selected.filter(k => model.fields.some(f => f.field === k));
    cross = anchor = null;
    marks = new Set();
    render();
    say(msg+' · '+model.rows.length+' of '+S.D[book.ds].length+' rows');
  }
  function edit(fn,msg) {
    const copy = structuredClone(book);
    fn(copy);
    update(copy,msg);
  }
  function append(step) {
    step.uid = 'calc_'+(book.steps.length+1);
    edit(b => b.steps.push(step),'Applied '+step.id);
  }
  function download(filename,data,type) {
    const a = document.createElement('a');
    a.download = filename;
    a.href = URL.createObjectURL(new Blob([data],{type}));
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href),2000);
  }
  function render() {
    bar.replaceChildren();
    rail.replaceChildren();
    el(bar,'strong',S.byId('datasets',book.ds).title);
    control(bar,'Workbook',book.title).onchange = e => book.title = e.target.value;
    control(bar,'Parameter $p',book.p,null,'number').onchange = guard(e => edit(b => b.p = e.target.valueAsNumber,'Recalculated'));
    button(bar,'Undo',() => {
      if (!history.length) return say('No earlier edit');
      const prev = history.pop();
      book = null;
      update(prev,'Restored');
    }).disabled = !history.length;
    if (book.ds.startsWith('_local_')) {
      el(bar,'small','Local query · available in this tab only');
      button(bar,'Return to suite source',()=> {
        selected=[]; query=''; operation='';
        update({ds:A.st.ds,title:A.st.ds,p:1,steps:[],sheets:[]},'Returned');
      });
    }
    button(bar,'Save',() => { localStorage.setItem('suite.book.'+book.title,JSON.stringify(book)); say('Saved in this browser'); }).disabled=book.ds.startsWith('_local_');
    button(bar,'Reopen',() => {
      const saved = localStorage.getItem('suite.book.'+book.title);
      if (!saved) return say('No workbook saved under this name');
      update(JSON.parse(saved),'Reopened');
    });
    button(bar,'Share JSON',() => download('workbook.json',JSON.stringify(book),'application/json')).disabled=book.ds.startsWith('_local_');
    const file = el(bar,'input');
    file.hidden = true;
    button(bar,'Open JSON',()=>file.click());
    file.type = 'file';
    file.accept = '.json';
    file.setAttribute('aria-label','Open workbook file');
    file.onchange = async () => {
      try {
        const data = JSON.parse(await file.files[0].text());
        update(data,'Opened file');
      } catch (error) { say(error.message); }
    };
    const csv = el(bar,'input');
    csv.type='file';
    csv.accept='.csv';
    csv.hidden=true;
    csv.setAttribute('aria-label','Local query file');
    button(bar,'Query CSV',()=>csv.click());
    const queryBox=el(rail,'div');
    csv.onchange=()=> {
      if (!csv.files.length) return;
      localQuery(csv.files[0],queryBox,(name,fields,rows)=>{
        const ds='_local_'+crypto.randomUUID();
        S.adopt(ds,name,fields,rows);
        selected=fields.map(f=>f.field);
        query=''; operation='';
        update({ds,title:name,p:1,steps:[],sheets:[{keys:selected,calc:'Value',sort:'Highest first',limit:0,color:'#327ab6',tip:'{name} · {value}',trail:[]}]},'Local result · this tab only');
      },say).catch(error=>say(error.message));
    };
    button(bar,'Print / PDF',() => window.print());
    button(bar,'Slides',slides);
    button(bar,'Close',() => dialog.close());
    const search = control(rail,'Find fields',query,null,'search');
    const picks = line(rail);
    button(picks,'Clear selection',() => { selected=[]; anchor=null; list(); });
    const listBox = el(rail,'div',null,'objects');
    function list() {
      listBox.replaceChildren();
      const visible = model.fields.filter(f => [f.label,f.field,f.about,f.folder].join(' ').toLowerCase().includes(query.toLowerCase()))
        .sort((a,b) => (a.folder || '').localeCompare(b.folder || ''));
      let folder;
      for (const f of visible) {
        if (folder !== (f.folder || 'Fields')) el(listBox,'h4',folder = f.folder || 'Fields');
        const k = f.field;
        const node = button(listBox,f.label,e => {
          if (e.shiftKey && visible.includes(anchor)) {
            const i = visible.indexOf(anchor), j = visible.indexOf(f);
            selected = [...new Set(selected.concat(visible.slice(Math.min(i,j),Math.max(i,j)+1).map(o => o.field)))];
          } else {
            selected = selected.includes(k) ? selected.filter(v => v!==k) : [...selected,k];
            anchor = f;
          }
          list();
          [...listBox.querySelectorAll('button')].find(b => b.dataset.key === k)?.focus({preventScroll:true});
        });
        node.dataset.key = k;
        node.draggable = true;
        node.ondragstart = e => { if (!selected.includes(k)) selected=[k]; e.dataTransfer.setData('text/plain',JSON.stringify(selected)); };
        node.setAttribute('aria-pressed',selected.includes(k));
        el(node,'small',f.kind+' · '+k);
        node.title = [f.about,f.source_field,f.agg,f.format].filter(Boolean).join(' · ');
      }
      workspace();
    }
    search.oninput = () => { query = search.value; list(); };
    list();
  }
  function editor(parent) {
    const box = el(parent,'details');
    box.open = !!operation;
    el(box,'summary','Model and filters · '+book.steps.length+' steps');
    for (const [i,s] of book.steps.entries()) {
      const row = line(box);
      el(row,'span',s.keys.map(label).join(' + ')+' → '+s.id+' '+(s.name || s.source || '')+' '+(s.cardinality || '')+' '+(s.key || ''));
      if (s.id === 'join') {
        const cardinality=control(row,'Edit cardinality',s.cardinality,choice('cardinality').options.split('|'));
        cardinality.onchange=guard(() => {
          const value=cardinality.value;
          cardinality.value=s.cardinality;
          edit(b => b.steps[i].cardinality=value,'Join checked');
        });
      }
    }
    const op = control(box,'Action',operation || 'properties',R.workbook.map(r => [r.id,r.title]));
    const body = el(box,'div');
    op.onchange = () => { operation = op.value; form(); };
    function form() {
      const rule = R.workbook.find(r => r.id === op.value);
      body.replaceChildren();
      el(body,'p',rule.hint);
      const inputs = line(body), controls = {}, picked = new Set();
      for (const k of rule.inputs.split('|')) {
        const def = choice(k);
        let opts = def.options ? def.options.split('|') : null;
        if (k === 'source') opts = [...M.catalog(S).values()].filter(d => d.id !== book.ds && d.hidden !== '1').map(d => [d.id,d.title]);
        if (k === 'key' || k === 'remote') opts = [];
        const c = controls[k] = control(inputs,def.title,null,opts);
        if (k === 'values' && selected.length) {
          const values = [...new Set(model.rows.map(r => r[selected[0]]))];
          const list = el(body,'div',null,'values');
          c.oninput = () => {
            list.replaceChildren();
            for (const v of values.filter(v => String(v).toLowerCase().includes(c.value.toLowerCase()))) {
              const cb = control(list,String(v),null,null,'checkbox');
              cb.checked = picked.has(v);
              cb.onchange = () => cb.checked ? picked.add(v) : picked.delete(v);
            }
          };
          c.oninput();
        }
      }
      if (controls.source) {
        controls.source.onchange = () => {
          for (const k of ['key','remote']) if (controls[k]) {
            controls[k].replaceChildren();
            for (const f of M.catalog(S).get(controls.source.value).fields) if (k === 'key' || f.kind === 'measure') controls[k].add(new Option(f.label,f.field));
          }
        };
        controls.source.onchange();
      }
      function draft() {
        const step = {id:op.value,keys:[...selected]};
        for (const [k,c] of Object.entries(controls)) step[k] = c.value.trim();
        step.values = [...picked];
        return step;
      }
      const actions=line(body);
      button(actions,'Apply',()=>append(draft()),'primary');
      button(actions,'Check impact',()=>{
        const step=draft();
        step.uid='calc_'+(book.steps.length+1);
        const after=M.compile(S,{...book,steps:[...book.steps,step]});
        const added=after.fields.slice(model.fields.length);
        const sample=added.map(f=>f.label+' = '+display(f,after.rows[0]?.[f.field])).join(' · ');
        say('Preview only · '+model.rows.length+' → '+after.rows.length+' rows · '+
          model.fields.length+' → '+after.fields.length+' fields'+(sample ? ' · First row · '+sample : ''));
      });
    }
    form();
  }
  function workspace() {
    reports.replaceChildren();
    const drop = el(reports,'div',null,'line drop');
    el(drop,'strong',selected.length ? selected.map(label).join(' → ') : 'Select fields in order or drag them here');
    button(drop,'Run sheet',run,'primary').disabled=!selected.length;
    drop.ondragover = e => e.preventDefault();
    drop.ondrop = guard(e => { e.preventDefault(); if (e.dataTransfer.getData('text/plain') === JSON.stringify(selected)) run(); });
    if (selected.length) {
      const fs = selected.map(model.get);
      const fits = R.viz.filter(v => {
        const pool = [...fs];
        for (const slot of S.slotsOf(v).filter(s => !s.opt)) {
          const i = pool.findIndex(f => slot.kinds.includes(f.kind));
          if (i<0) return false;
          pool.splice(i,1);
        }
        return true;
      });
      const viz = control(drop,'Show me',null,fits.map(v => [v.id,v.title]));
      button(drop,'Preview',() => preview(viz.value,fs,drop)).disabled=!fits.length;
    }
    editor(reports);
    const shelf = line(reports);
    for (const {step} of model.filters) {
      const b = button(shelf,(step.name || label(step.keys[0]))+' · '+step.id,() => edit(b => b.steps[book.steps.indexOf(step)].off=!step.off,'Filter changed'));
      b.setAttribute('aria-pressed',!step.off);
    }
    if (cross) button(shelf,'Clear '+label(cross.key)+' = '+cross.value,() => { cross=null; workspace(); });
    book.sheets.forEach((sh,i) => sheet(sh,i));
    if (!book.sheets.length) el(reports,'p','Choose a dimension and a measure, then run a sheet. Add a second sheet to filter one from the other.');
  }
  function preview(viz,fs,drop) {
    drop.querySelector('svg')?.remove();
    const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
    drop.append(svg);
    const fields = R.fields, datasets = R.datasets;
    try {
      S.adopt('_preview','Preview',fs.map(f => ({...f,dataset:'_preview'})),model.rows);
      const result = S.render(svg,'_preview',viz,{}, {W:780,H:350,look:A.st.look});
      say(result.year == null ? 'Selected fields' : 'Showing '+result.year);
    } finally { R.fields=fields; R.datasets=datasets; delete S.D._preview; }
  }
  function run() {
    edit(b => b.sheets.unshift({keys:[...selected],calc:'Value',sort:'Highest first',limit:0,color:'#327ab6',tip:'{name} · {value}',trail:[]}), 'Sheet added');
  }
  function sheet(sh,index) {
    const section = el(reports,'section');
    const change = patch => edit(b => Object.assign(b.sheets[index],patch),'Updated sheet');
    const dims = sh.keys.map(model.get).filter(f => f.kind !== 'measure');
    const measures = sh.keys.map(model.get).filter(f => f.kind === 'measure');
    const first = dims[0], metric = measures[0];
    el(section,'h3',sh.keys.map(label).join(' · '));
    const tools = line(section);
    for (const id of ['calc','sort']) {
      const def = choice(id);
      control(tools,def.title,sh[id],def.options.split('|')).onchange = e => change({[id]:e.target.value});
    }
    control(tools,'Top per section',sh.limit,null,'number').onchange = e => change({limit:Math.max(0,Math.floor(+e.target.value))});
    control(tools,'Axis maximum',sh.axis || '',null,'number').onchange = e => change({axis:Math.max(0,+e.target.value)});
    control(tools,'Bar colour',sh.color,null,'color').onchange = e => change({color:e.target.value});
    control(tools,'Tooltip',sh.tip).onchange = e => change({tip:e.target.value});
    button(tools,'Export image',() => exportSheet(section,true));
    button(tools,'Export CSV',() => exportSheet(section,false));
    button(tools,'Remove sheet',() => edit(b => b.sheets.splice(index,1),'Sheet removed'));
    let rows = model.rows.filter(r => (!cross || index===cross.index || r[cross.key] === cross.value) &&
      sh.trail.every(t => r[t.key] === t.value));
    if (sh.trail.length) button(tools,'Back · '+sh.trail.map(t => t.value).join(' › '),() => {
      const t = sh.trail.at(-1);
      change({keys:t.keys,trail:sh.trail.slice(0,-1)});
    });
    if (first) {
      const options = [...new Set(model.rows.map(r => r[first.field]))];
      const quick = control(tools,first.label+' filter',sh.quick == null ? '' : String(options.indexOf(sh.quick)),
        [['','All'],...options.map((v,i) => [String(i),display(first,v)])]);
      quick.onchange = () => change({quick:quick.value === '' ? null : options[+quick.value]});
      if (sh.quick != null) rows=rows.filter(r => r[first.field]===sh.quick);
      for (const id of ['include','exclude']) button(tools,id==='include'?'Keep selected':'Exclude selected',() => {
        if (active!==index || !marks.size) return say('Select marks on this sheet');
        append({id,keys:[first.field],values:[...marks],name:first.label});
      });
    }
    el(section,'small',rows.length+' source rows · Select names to filter other sheets. Ctrl-click for multiple values.');
    const group = dims.length>1 ? first : null;
    if (group) el(section,'small','Selections use the section field, '+first.label+'.');
    for (const [name,part] of M.buckets(rows,r => group ? r[group.field] : '')) {
      if (group) el(section,'h4',display(group,name));
      const items = [...M.buckets(part,r => JSON.stringify(dims.map(f => r[f.field])))].map(([,members]) => ({
        row:members[0],values:measures.length ? measures.map(f => M.aggregate(members,f)) : [members.length],
        name:dims.map(f => display(f,members[0][f.field])).join(' / ') || 'Total'
      }));
      items.sort((a,b) => sh.sort==='A to Z' ? a.name.localeCompare(b.name) : sh.sort==='Z to A' ? b.name.localeCompare(a.name) :
        (sh.sort==='Lowest first' ? 1 : -1)*(a.values[0]-b.values[0]));
      const ranks = new Map();
      items.map(it => it.values[0]).sort((a,b) => b-a).forEach((v,i) => { if (!ranks.has(v)) ranks.set(v,i+1); });
      const sum = items.reduce((s,it) => s+it.values[0],0);
      const max = sh.axis || items.reduce((m,it) => Math.max(m,Math.abs(it.values[0])),1);
      const table = el(section,'table'), header = el(table,'tr');
      for (const title of ['Object',...measures.map(f => f.label)]) el(header,'th',title);
      if (!metric) el(header,'th','Rows');
      if (sh.calc !== 'Value') el(header,'th',sh.calc);
      let running = 0;
      items.slice(0,sh.limit || undefined).forEach((it,i) => {
        const tr = el(table,'tr'), cell = el(tr,'td'), v = it.values[0];
        running+=v;
        const key = first?.field, value = it.row[key];
        if (first) {
          const mark = button(cell,it.name,e => {
            if (active!==index || !(e.ctrlKey || e.metaKey || e.shiftKey)) marks.clear();
            active=index;
            marks.has(value) ? marks.delete(value) : marks.add(value);
            cross=marks.size===1 ? {key,value:[...marks][0],index} : null;
            workspace();
            say(marks.size+' values selected');
          });
          mark.setAttribute('aria-pressed',active===index && marks.has(value));
          mark.title = sh.tip.replaceAll('{name}',()=>it.name).replaceAll('{value}',()=>format(metric,v));
          const path = model.paths.find(s => s.keys.includes(key) && s.keys.at(-1)!==key);
          if (path) button(cell,'Drill',() => change({keys:sh.keys.map(k => k===key ? path.keys[path.keys.indexOf(k)+1] : k),
            quick:null,trail:[...sh.trail,{key,value,keys:sh.keys}]}));
        } else cell.textContent=it.name;
        it.values.forEach((n,j) => {
          const col = el(tr,'td');
          if (!j) {
            const meter = el(col,'span',null,'meter');
            meter.style.width=Math.min(60,60*Math.abs(n)/max)+'px';
            meter.style.backgroundColor=sh.color;
          }
          el(col,'span',format(measures[j],n));
        });
        const windowRows = items.slice(Math.max(0,i-2),i+1);
        const calc = {'Running total':running,'Percent of total':sum ? v/sum : null,Rank:ranks.get(v),
          Difference:i ? v-items[i-1].values[0] : null,'Moving average':windowRows.reduce((s,x)=>s+x.values[0],0)/windowRows.length};
        if (sh.calc!=='Value') el(tr,'td',format({format:sh.calc==='Percent of total'?'percent':''},calc[sh.calc]));
      });
      if (group) {
        const tr=el(table,'tr');
        el(tr,'th','Subtotal · all');
        if (!metric) el(tr,'th',part.length);
        for (const f of measures) el(tr,'th',format(f,M.aggregate(part,f)));
      }
    }
    if (!rows.length) el(section,'p','No matching rows');
  }
  function format(f,v) {
    if (v==null) return '—';
    const style = f?.format;
    return v.toLocaleString('en-US',{maximumFractionDigits:style==='integer'?0:2,
      style:style==='currency'?'currency':style==='percent'?'percent':'decimal',currency:'USD'});
  }
  function exportSheet(section, image) {
    const lines = [...section.querySelectorAll('h3,h4,tr')].map(n =>
      n.cells ? [...n.cells].map(cell => cell.textContent) : [n.textContent]);
    if (!image) {
      const quote = value => '"' + (/^\s*[=+@-]/.test(value) ? "'" : '') + value.replaceAll('"','""') + '"';
      return download('sheet.csv',lines.map(row => row.map(quote).join(',')).join('\r\n'),'text/csv');
    }
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns,'svg');
    const widths = [];
    for (const row of lines) row.forEach((v,i) => widths[i]=Math.max(widths[i] || 0, v.length*12+36));
    svg.setAttribute('width',widths.reduce((a,b)=>a+b,0));
    svg.setAttribute('height',lines.length*28+12);
    const background=document.createElementNS(ns,'rect');
    background.setAttribute('width','100%');
    background.setAttribute('height','100%');
    background.setAttribute('fill','white');
    svg.append(background);
    lines.forEach((row,i) => {
      let x=12;
      row.forEach((label,j) => {
        const t=document.createElementNS(ns,'text');
        t.setAttribute('x',x);
        t.setAttribute('y',i*28+24);
        t.setAttribute('font-family','monospace');
        t.setAttribute('fill',i ? '#17334a' : '#205ca4');
        t.textContent=label;
        svg.append(t);
        x+=widths[j];
      });
    });
    download('sheet.svg',new XMLSerializer().serializeToString(svg),'image/svg+xml');
  }
  function slides() {
    const deck = document.createElement('main');
    for (const source of reports.querySelectorAll('section')) {
      const slide = source.cloneNode(true);
      slide.querySelectorAll('.line,small').forEach(n => n.remove());
      deck.append(slide);
    }
    download('slides.html','<!doctype html><meta charset=utf-8><title>Workbook</title><style>body{font:20px system-ui}section{padding:3vw;min-height:95vh;break-after:page}table{width:100%}td,th{text-align:left;padding:6px;border-bottom:1px solid #ddd}button{font:inherit;background:none;border:0}.meter{display:inline-block;height:10px}</style>'+deck.outerHTML,'text/html');
  }
  window.openWorkbook = () => {
    if (book?.ds!==A.st.ds && !book?.ds.startsWith('_local_')) {
      selected=[]; history=[]; query=''; operation=''; book=null;
      update({ds:A.st.ds,title:A.st.ds,p:1,steps:[],sheets:[]},'Ready');
    }
    dialog.showModal();
  };
})();
