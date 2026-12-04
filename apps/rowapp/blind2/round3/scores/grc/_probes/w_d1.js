// W D1
const base={kind:'risk',name:'P risk',category:'Cyber',likelihood:3,impact:3,res_likelihood:1,res_impact:1,treatment:'Accept'};
CK('create risk no owner', tx(mk('risk:P1',{...base,status:'Identified'})));
CK('create risk w/ owner', tx(mk('risk:P2',{...base,owner:'person:deepak',status:'Identified'})));
CK('assess P2', tx(mk('risk:P2',{status:'Assessed'})));
CK('accept P2 by owner', tx(mk('risk:P2',{status:'Accepted',accepted_by:'person:deepak'})));
CK('accept P2 by control owner lena (low residual)', tx(mk('risk:P2',{status:'Accepted',accepted_by:'person:lena'})));
log('P2 status', getv('risk:P2','status'));
// high residual
CK('create P3 high residual',tx(mk('risk:P3',{...base,owner:'person:deepak',res_likelihood:5,res_impact:5,status:'Identified'})));
CK('assess P3', tx(mk('risk:P3',{status:'Assessed'})));
CK('accept P3 by lena (control owner)', tx(mk('risk:P3',{status:'Accepted',accepted_by:'person:lena'})));
CK('accept P3 by CRO', tx(mk('risk:P3',{status:'Accepted',accepted_by:'person:odile'})));
CK('close P3', tx(mk('risk:P3',{status:'Closed'})));
// close without owner: create risk without owner can't progress; try owner blanked then close
CK('P2 blank owner', tx(mk('risk:P2',{owner:''})));
log('P2 owner', getv('risk:P2','owner'), getv('risk:P2','status'));
CK('P2 close', tx(mk('risk:P2',{status:'Closed'})));
