const r=__core.commit(mk('risk:g5',{kind:'risk',name:'N',foo:'bar',status:'Identified'}),{source:'import:Feed',origin:'observed',me:'',label:'g'});
log(JSON.stringify({refused:r.refused,held:r.held.map(h=>h.why)}), getv('risk:g5','foo'), getv('risk:g5','name'));
