const {open}=require('./lib');
(async()=>{const L=process.argv[2];const {b,p}=await open(L);
const out=await p.evaluate(()=>{const S=__S();const e=S.ents;const byk={};for(const [id,o] of Object.entries(e)){(byk[o.kind]??=[]).push(id+' '+JSON.stringify(Object.fromEntries(Object.entries(o).filter(([k,v])=>v!==''&&v!==null&&!/^(name|description|email)$/.test(k)))).slice(0,400))}return byk});
for(const [k,v] of Object.entries(out)){console.log('## '+k+' ('+v.length+')');console.log(v.slice(0,+process.argv[3]||6).join('\n'))}
await b.close()})();
