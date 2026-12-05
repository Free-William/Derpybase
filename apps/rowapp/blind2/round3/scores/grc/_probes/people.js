const {open}=require('./lib');
(async()=>{const L=process.argv[2];const {b,p}=await open(L);
const out=await p.evaluate(()=>{const S=__S();return Object.entries(S.ents).filter(([i,o])=>o.kind=='person').map(([i,o])=>i+' '+o.role+' '+(o.name||''))});
console.log(out.join('\n'));
console.log(await p.evaluate(()=>Object.keys(__core.DIC).join(',')));
await b.close()})();
