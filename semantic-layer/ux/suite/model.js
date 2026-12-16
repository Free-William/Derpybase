/* A workbook stores ordered transformations, never executable expressions or source records. */
(() => {
  'use strict';
  const check = (ok, why) => { if (!ok) throw Error(why); };
  function buckets(rows, key) {
    const groups = new Map();
    for (const row of rows) {
      const k = key(row);
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(row);
    }
    return groups;
  }
  function aggregate(rows, f) {
    const values = rows.map(r => r[f.field]).filter(Number.isFinite);
    if (f.agg === 'count') return rows.length;
    if (!values.length) return null;
    if (f.agg === 'min') return values.reduce((a,b) => Math.min(a,b));
    if (f.agg === 'max') return values.reduce((a,b) => Math.max(a,b));
    const sum = values.reduce((a,b) => a+b, 0);
    return f.agg === 'mean' ? sum / values.length : sum;
  }
  function formula(text, get, p) {
    const tokens = text.match(/\[[^\]]+\]|\$p|\d*\.?\d+|\S/g) || [];
    let i = 0;
    function parse(level) {
      const token = tokens[i++];
      let left;
      if (token === '(') {
        left = parse(0);
        check(tokens[i++] === ')', 'Missing closing parenthesis');
      } else if (token === '-') {
        const n = parse(3);
        left = r => -n(r);
      } else if (token === '$p') left = () => p;
      else if (token?.startsWith('[') && token.endsWith(']')) {
        const f = get(token.slice(1,-1));
        left = r => Number.isFinite(r[f.field]) ? r[f.field] : NaN;
      } else {
        check(Number.isFinite(Number(token)), 'Expected a field, parameter or number');
        left = () => Number(token);
      }
      while (true) {
        const op = tokens[i], priority = {'+':1,'-':1,'*':2,'/':2}[op] || 0;
        if (priority <= level) return left;
        i++;
        const a = left, b = parse(priority);
        left = r => op === '+' ? a(r)+b(r) : op === '-' ? a(r)-b(r) :
          op === '*' ? a(r)*b(r) : a(r)/b(r);
      }
    }
    const run = parse(0);
    check(i === tokens.length, 'Unexpected formula token');
    return run;
  }
  function catalog(S) {
    const tables = new Map(S.R.datasets.filter(d => d.hidden !== '1').map(d =>
      [d.id,{...d,fields:S.fieldsOf(d.id),rows:S.D[d.id]}]));
    for (const f of S.R.lookups) {
      if (!tables.has(f.id)) tables.set(f.id,{id:f.id,title:f.title,fields:[],rows:S.R[f.id]});
      tables.get(f.id).fields.push(f);
    }
    return tables;
  }
  function compile(S, book) {
    const tables = catalog(S);
    const {ds, steps, p} = book;
    check(Object.hasOwn(S.D,ds) && Number.isFinite(p), 'Unknown dataset or invalid parameter');
    let rows = S.D[ds].map(r => ({...r}));
    const fields = S.fieldsOf(ds).map(f => ({...f, aliases:new Map()}));
    const filters = [], paths = [], sources = new Set([ds]);
    function get(k) {
      const f = fields.find(x => x.field === k);
      check(f, 'Unknown field ' + k);
      return f;
    }
    for (const step of steps) {
      const {id, keys, name, values, source, key, remote} = step;
      const [a,b] = keys.map(get);
      check(a || id === 'formula', 'Choose fields first');
      const x = keys[0], y = keys[1], width = Number(step.width);
      function add(kind, fn, extra = {}, label = name, field = step.uid) {
        check(label && field && !fields.some(f => f.field === field) && !(field in {}), 'Give the field a unique ID and a name');
        fields.push({field,label,kind,agg:'sum',aliases:new Map(),about:step.expression || id,...extra});
        for (const r of rows) {
          const value = fn(r);
          r[field] = typeof value === 'number' && !Number.isFinite(value) ? null : value;
        }
      }
      if (id === 'properties') {
        for (const f of keys.map(get)) {
          if (name && keys.length === 1) f.label = name;
          for (const k of ['folder','agg','format','about']) if (step[k]) f[k] = step[k];
          if (step.role) f.kind = step.role;
          if (f.kind === 'measure' && !rows.some(r => Number.isFinite(r[f.field]))) f.agg = 'count';
        }
      } else if (id === 'path') {
        check(name && b && keys.every(k => get(k).kind !== 'measure'), 'Name a path with at least two levels');
        paths.push(step);
      } else if (id === 'formula') {
        const fn = formula(step.expression,get,p);
        check(rows.some(r => Number.isFinite(fn(r))), 'Formula has no numeric results');
        add('measure',fn);
      } else if (id === 'fixed') {
        check(b && a.kind === 'measure','Choose a measure and grouping fields');
        const group = r => JSON.stringify(keys.slice(1).map(k => r[k]));
        const totals = new Map([...buckets(rows,group)].map(([k,v]) => [k,aggregate(v,{...a,agg:'sum'})]));
        add('measure',r => totals.get(group(r)),{agg:'mean'});
      } else if (['alias','group','set','include','exclude'].includes(id)) {
        check(values.length,'Pick values first');
        const members = new Set(values);
        if (id === 'alias') {
          check(name && values.length === 1,'Name one value');
          a.aliases.set(values[0],name);
        } else if (id === 'group') add('dim',r => members.has(r[x]) ? name : r[x]);
        else if (id === 'set') add('dim',r => members.has(r[x]) ? 'In' : 'Out',{set:true});
        else filters.push({step, test:r => members.has(r[x]) === (id === 'include')});
      } else if (['union','intersection','difference'].includes(id)) {
        check(a.set && b?.set,'Choose two sets');
        add('dim',r => {
          const l = r[x] === 'In', h = r[y] === 'In';
          return (id === 'union' ? l || h : id === 'intersection' ? l && h : l && !h) ? 'In' : 'Out';
        },{set:true});
      } else if (id === 'bin') {
        check(width > 0 && Number.isFinite(width) && a.kind === 'measure','Enter a positive bin width for a measure');
        add('dim',r => Number.isFinite(r[x]) ? Math.floor(r[x]/width)*width : null);
      } else if (id === 'above' || id === 'below') {
        const t = step.threshold === '$p' ? p : Number(step.threshold);
        check(step.threshold && Number.isFinite(t),'Enter a number or $p');
        filters.push({step,test:r => Number.isFinite(r[x]) && (id === 'above' ? r[x]>=t : r[x]<=t)});
      } else if (id === 'top') {
        check(b?.kind === 'measure' && Number.isInteger(width) && width>0,'Choose a dimension, measure and positive N');
        filters.push({step,top:subset => new Set([...buckets(subset,r => r[x])]
          .map(([k,v]) => [k,aggregate(v,b)]).sort((l,h) => h[1]-l[1]).slice(0,width).map(pair => pair[0]))});
      } else if (id === 'join' || id === 'blend') {
        check(!sources.has(source) && tables.get(source)?.fields.some(f => f.field === key),'Repeated source or missing link key');
        sources.add(source);
        const index = buckets(tables.get(source).rows.filter(r => r[key] != null && r[key] !== ''),r => r[key]);
        check(rows.some(r => index.has(r[x])),'No matching keys');
        if (id === 'join') {
          check([...index.values()].every(v => v.length === 1),'Duplicate lookup keys would multiply rows. Use Blend totals.');
          if (step.cardinality === 'one to one') check(buckets(rows,r => r[x]).size === rows.length,'Local key repeats. Use many to one.');
          for (const f of tables.get(source).fields) {
            add(f.kind,r => index.get(r[x])?.[0][f.field] ?? null,{agg:f.agg,folder:source},f.label,source+'.'+f.field);
          }
        } else {
          const m = tables.get(source).fields.find(f => f.field === remote);
          check(m?.kind === 'measure','Choose a remote measure');
          const totals = new Map([...index].map(([k,v]) => [k,aggregate(v,m)]));
          add('measure',r => totals.get(r[x]) ?? null,{agg:'mean',folder:source},source+' · '+m.label);
        }
      } else throw Error('Unknown step '+id);
    }
    for (const {step,test,top} of filters) if (!step.off) {
      const keep = top?.(rows);
      rows = rows.filter(test || (r => keep.has(r[step.keys[0]])));
    }
    return {rows,fields,get,paths,filters};
  }
  window.WorkModel = {compile,buckets,aggregate,catalog};
})();
