// C82 S3/S5. A rights summary is aggregate only. The configured floor applies per signal field.
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
(async () => {
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage();
    await p.addInitScript(() => localStorage.setItem('suite.user','sam'));
    await p.goto(require('url').pathToFileURL(__dirname+'/suite.html').href+'?ds=gb-students&viz=bar&enc=x=short_name;y=rows');
    await p.waitForSelector('#view .mk');
    const result = await p.evaluate(() => {
      const ds = 'gb-students', N = SUITE_NARROW, S = SUITE;
      const hidden = SUITE_SECURITY.report.tables[ds].hidden;
      const info = [...document.querySelectorAll('#view .mk')].map(n => n.__info).find(i => i && i.filt && i.filt[1]==='GBHS');
      const out = N.saveFromMark(info,'GBHS');
      const drops = out.mart.dropped.filter(d=>d.rule==='M6');
      const floor = out.profile.min_keys;
      const test = 'coverage_fixture';
      S.R.fields.push({dataset:test,field:'amount',kind:'measure',label:'Amount'},
        {dataset:test,field:'period',kind:'time',label:'Period'});
      function signals(filled) {
        S.D[test] = Array.from({length:100},(_,i)=>({
          amount:i>=20 ? i : i<filled ? 900+i : '',
          period:i>=20 || i<filled ? 2000+i%5 : ''
        }));
        return N.profile(test,{flag:'sample',keys:Array.from({length:20},(_,i)=>i)}).signals.map(s=>s.signal);
      }
      const enough = signals(floor);
      return {summary:hidden.length===3 && drops.length===1 && drops[0].label==='3 fields withheld' &&
          !hidden.some(f=>JSON.stringify(drops).includes('"'+f+'"')),
        sparse:signals(3).length===0, below:signals(floor-1).length===0,
        atFloor:enough.includes('measure_shift') && enough.includes('time_span')};
    });
    console.log(result); assert.ok(Object.values(result).every(Boolean));
  } finally { await browser.close(); }
})();
