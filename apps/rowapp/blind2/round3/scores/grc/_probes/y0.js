const r=tx(mk('risk:zz',{kind:'risk',name:'P',category:'Cyber',inh_likelihood:2,inh_impact:2,res_likelihood:1,res_impact:1,status:'Identified',owner:'person:felix',treatment:'Accept'}));log(r);
log(getv('risk:zz','status'));
log(tx(mk('risk:zz',{status:'Assessed'})));
log(getv('risk:zz','status'),getv('risk:zz','inherent'));
