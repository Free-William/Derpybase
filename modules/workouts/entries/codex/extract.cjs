// Run in UTC with SheetJS 0.18.5. Input names are the workout IDs.
const x = require('xlsx'), fs = require('fs'), dir = process.argv[2]
function book(file, sheet) {
  return x.utils.sheet_to_json(x.readFile(dir+'/'+file,{cellDates:true}).Sheets[sheet])
}
const orders = book('W08.xls','Orders'), hours = book('W06.xlsx','Sheet1')
const iso = d => d.toISOString().slice(0,10)
function group(id, rows, key, value) {
  const sums = new Map()
  for(const row of rows) {
    const k = JSON.stringify(key(row)), n = value(row)
    if(!Number.isFinite(n)||k.includes('null')) throw Error('Incomplete row '+k)
    sums.set(k,(sums.get(k)??0)+n)
  }
  fs.writeFileSync(id+'/facts.json','[\n'+Array.from(sums).sort(([a],[b])=>a<b?-1:1)
    .map(([k,v])=>JSON.stringify([...JSON.parse(k),+v.toFixed(6)])).join(',\n')+'\n]\n')
}
group('W05',orders,r=>[r['Sub-Category'],iso(r['Order Date']).slice(0,4)],r=>r.Sales)
group('W06',hours,r=>[r['Employee Name'],iso(r.Date),r.Project],r=>r.Minutes)
group('W08',orders,r=>[r['Sub-Category'],iso(r['Order Date']).slice(0,7)],r=>r.Sales)
