const cm=(rows,source,origin)=>{const r=__core.commit(rows,{source,origin:origin||'observed',me:'',label:'g'});return {held:r.held.map(h=>h.code+': '+h.why),admitted:r.admitted}};
const id='risk:g1';
log('create',cm(mk(id,{kind:'risk',name:'First name',status:'Identified'}),'person:alice','supplied'));
log('import different value',cm(mk(id,{name:'Second name'}),'import:Feed B','observed'));
log('name now',getv(id,'name'));
log('automation different value',cm(mk(id,{name:'Third name'}),'automation:bot','observed'));
log('name now',getv(id,'name'));
log('person overwrite',cm(mk(id,{name:'Fourth name'}),'person:bob','supplied'));
log('name now',getv(id,'name'));
// same-batch conflict: two rows same attr differing
log('same batch two values',cm([...mk(id,{name:'X1'}),...mk(id,{name:'X2'})],'import:Feed C','observed'));
log('name now',getv(id,'name'));
// out of list
log('bad category',cm(mk('risk:g2',{kind:'risk',name:'N',category:'Fantasy',status:'Identified'}),'import:Feed','observed'));
log('bad status',cm(mk(id,{status:'Zzz'}),'import:Feed','observed'));
log('exists g2?',getv('risk:g2','name'));
log('holds',__core.stateAt?'':'' );
