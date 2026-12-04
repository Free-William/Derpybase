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

// ---- parsing edge cases
let bad = 0; const eq = (name, got, want) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) { bad++; console.log('FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); } };
const base = {provider:'P', practice:'X', specialty:'S', member:'m1', payer:'BB', dx:'E11.9', bill_kind:'OFFICE', paid:10, held:false, service_date:'2024-01-15'};
const one = o => { K.fromRows([base, {...base, ...o}]); return K.R[1]; };
eq('held false', [one({held:'false'}).held, one({held:'0'}).held, one({held:'No'}).held, one({held:0}).held, one({held:false}).held, one({held:''}).held], [0, 0, 0, 0, 0, 0]);
eq('held true', [one({held:'true'}).held, one({held:'1'}).held, one({held:'Yes'}).held, one({held:'y'}).held, one({held:1}).held, one({held:true}).held], [1, 1, 1, 1, 1, 1]);
eq('paid strings', [one({paid:'$1,234.50'}).paid, one({paid:'(12.25)'}).paid, one({paid:'($1,000)'}).paid, one({paid:'-5'}).paid, one({paid:'abc'}).paid, one({paid:null}).paid], [1234.5, -12.25, -1000, -5, 0, 0]);
const dayOf = o => { K.fromRows([base, {...base, service_date:o}]); return K.D.dropped.badDate ? null : K.months[K.R[1].mo] + '-' + String(K.R[1].day).padStart(2, '0'); };
eq('dates ymd', [dayOf('2024-1-5'), dayOf('2024-03-09'), dayOf('2024-03-09T23:30:00'), dayOf('2024-03-09T23:30:00-08:00')], ['2024-01-05', '2024-03-09', '2024-03-09', '2024-03-09']);
eq('dates mdy', [dayOf('05/01/2024'), dayOf('5/1/2024'), dayOf('12/31/2023')], ['2024-05-01', '2024-05-01', '2023-12-31']);
eq('date object is local', dayOf(new Date(2024, 4, 1, 23, 30)), '2024-05-01');
eq('date object early morning', dayOf(new Date(2024, 4, 1, 0, 10)), '2024-05-01');
K.fromRows([base, {...base, service_date:'not a date'}, {...base, service_date:'2024-13-40'}, {...base, service_date:''}, {...base, service_date:'2024-02-30'}]);
eq('bad dates dropped and counted', [K.R.length, K.D.dropped, K.months], [1, {badDate:4}, ['2024-01']]);
K.fromRows([base]); eq('no drops', K.D.dropped, {badDate:0});
// dx labels and prototype keys
K.fromRows([base, {...base, dx:'(not given)'}, {...base, dx:'250.00'}, {...base, dx:null}, {...base, dx:'e11'}, {...base, dx:'7'}]);
eq('chapters', K.R.map(r => r.ch), ['Endocrine', 'Other', 'Other', 'Other', 'Endocrine', 'Other']);
K.fromRows([{...base, payer:'constructor', bill_kind:'toString'}, {...base, payer:'__proto__', bill_kind:'hasOwnProperty'}]);
eq('prototype keys', [K.payName(0), K.payName(1), K.payCol(0).startsWith('#'), K.kindG], ['constructor', '__proto__', true, [5, 5]]);
console.log(bad ? bad + ' parsing checks failed' : 'parsing checks pass'); if (bad) process.exit(1);
