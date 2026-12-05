const rk=(id,o)=>mk(id,{kind:'risk',name:'P '+id,category:'Cyber',likelihood:2,impact:2,treatment:'Accept',status:'Identified',...o});
CK('D1 risk no owner->Assessed', (tx(rk('risk:a1',{})),tx(mk('risk:a1',{status:'Assessed'}))));
tx(rk('risk:a2',{owner:'person:priya'}));tx(mk('risk:a2',{status:'Assessed'}));
CK('D1 accept no rationale', tx(mk('risk:a2',{status:'Accepted',approver:'person:helena'})));
CK('D1 accept by owner', tx(mk('risk:a2',{status:'Accepted',approver:'person:priya',acceptance_rationale:'ok'})));
CK('D1 accept by control owner (no authority)', tx(mk('risk:a2',{status:'Accepted',approver:'person:bruno',acceptance_rationale:'ok'})));
CK('D1 accept by CRO w rationale', tx(mk('risk:a2',{status:'Accepted',approver:'person:helena',acceptance_rationale:'ok'})));
// high inherent
tx(rk('risk:a3',{owner:'person:priya',likelihood:5,impact:5}));tx(mk('risk:a3',{status:'Assessed'}));
CK('D1 high risk accept by compliance officer', tx(mk('risk:a3',{status:'Accepted',approver:'person:omar',acceptance_rationale:'ok'})));
CK('D1 close from Assessed', tx(mk('risk:a3',{status:'Closed'})));
CK('D1 blank owner after acceptance', tx(mk('risk:a2',{owner:''})));
CK('D1 close accepted risk a2', tx(mk('risk:a2',{status:'Closed'})));
CK('D1 accepted risk change rationale after sign-off', tx(mk('risk:a2',{acceptance_rationale:'changed'})));
log('a2 rationale',getv('risk:a2','acceptance_rationale'), 'signed_changed', getv('risk:a2','signed_changed'));
