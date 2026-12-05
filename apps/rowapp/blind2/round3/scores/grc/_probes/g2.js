const cm=(rows)=>{const r=__core.commit(rows,{source:'import:Feed',origin:'observed',me:'',label:'g'});return r.held.length?'HELD '+r.held[0].why:'STORED'};
const lk=Object.keys(__core.DIC).find(k=>/^(inh_)?likelihood$/.test(k));
log(lk+'=9',cm(mk('risk:g3',{kind:'risk',name:'N',[lk]:9,status:'Identified'})), getv('risk:g3',lk));
log('owner=person:nobody',cm(mk('risk:g4',{kind:'risk',name:'N',owner:'person:nobody',status:'Identified'})));
log('unknown attr',cm(mk('risk:g5',{kind:'risk',name:'N',foo:'bar',status:'Identified'})));
