// usage: node t.js L file.js   (file contents run in page; has tx,get,mk,E,log)
const {open}=require('./lib');const fs=require('fs');
(async()=>{const L=process.argv[2];const code=fs.readFileSync(process.argv[3],'utf8');const {b,p}=await open(L);
await p.evaluate(()=>{
 window.OUT=[];window.log=(...a)=>OUT.push(a.map(x=>typeof x=='string'?x:JSON.stringify(x)).join(' '));
 window.tx=(rows,me)=>{const r=__core.commit(rows,{source:'probe',me:me||'',label:'probe'});return {ok:r.held.length==0&&r.refused.length==0,held:[...new Set(r.held.map(h=>h.why))],refused:r.refused}};
 window.getv=(id,a)=>{const e=__core.stateAt(null,'').ents[id];return e?e[a]:undefined};
 window.mk=(id,o)=>Object.entries(o).map(([attr,value])=>({entity:id,attr,value:String(value)}));
 window.E=(f,k,t)=>mk(`edge:${f}:${k}:${t}`,{from:f,kind:k,to:t,rule:'probe'});
 window.CK=(label,r)=>log((r.ok?'ALLOWED ':'BLOCKED ')+label+(r.ok?'':' :: '+r.held.concat(r.refused).join(' | ')));
});
const r=await p.evaluate(async code=>{try{await (new Function('return (async()=>{'+code+'})()'))()}catch(e){log('ERR '+e.message)}return OUT},code);
console.log(r.join('\n'));await b.close()})();
