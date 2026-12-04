// fromRows round trip: rows.json -> role objects -> K.fromRows must give the same relate() result.
global.window = global; global.DOMParser = class {};
require('./kit.js');
const D = require('./rows.json'), K = HK;
K.init(D); const a = K.relate(K.R, {node:'provider', via:'member'});
const objs = D.rows.map(r => ({provider:D.dict.provider[r[0]], practice:D.dict.practice[r[1]], specialty:D.dict.specialty[r[2]], member:D.dict.member_key[r[3]], payer:D.dict.payer[r[4]],
  service_date: D.months[r[5]] + '-' + String(r[6]).padStart(2,'0'), paid:r[7], dx:D.dict.dx[r[8]], dxdesc:D.dxdesc[r[8]], bill_kind:D.dict.bill_kind[r[9]], held:!!r[10]}));
K.fromRows(objs); const b = K.relate(K.R, {node:'provider', via:'member'});
const sig = g => JSON.stringify([g.nodes.map(n => [n.name, n.paid.toFixed(2), n.cl, n.held, n.mem.size]).sort(), g.links.length]);
console.log(sig(a) === sig(b) ? 'fromRows matches init' : 'MISMATCH\n' + sig(a).slice(0,300) + '\n' + sig(b).slice(0,300));
console.log('months', K.NM, 'payers', K.NP, K.payCol(0), K.payName(0));
