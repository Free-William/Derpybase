// C82 S1, S2 and S8. Exercise the actual pick handoff and rendered marks.
const {chromium} = require('playwright'), assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage(), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    for (const [ds,x,y,values] of [['ou-students','module','rows',['AAA','GGG']],['gw-member','risk_tier','paid',['4 top 5%']]]) {
      await page.goto(require('url').pathToFileURL(__dirname+'/suite.html').href+'?ds='+ds+'&viz=bar&enc=x='+x+';y='+y+';color=-');
      await page.waitForSelector('#view .mk');
      if (ds==='ou-students') await page.evaluate(()=>SUITE.load('gb-attendance',{only:true}));
      const checks = await page.evaluate(({ds,values,x,y}) => {
        const infos = [...document.querySelectorAll('#view .mk')].map(n=>n.__info).filter(i=>i && i.filt && values.includes(i.filt[1]));
        const N = SUITE_NARROW, S = SUITE;
        if (values.length > 1) SUITE_SELECT.setMarks(infos,false);
        const out = values.length > 1 ? N.saveFromSelection('modules') : N.saveFromMark(infos[0],'tier');
        const pick = out.picks.find(q=>q.rule==='P4');
        const checks = {periods:S.times([{t:''},{t:0},{t:1}],'t').join('|')==='0|1',
          swapped:!S.fit(ds,'strip',{x:ds==='ou-students'?'module':'member',y:ds==='ou-students'?'studied_credits':'risk_score'}, {strict:true})};
        const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
        const saved = {x:y,y:x,color:'-'};
        const result = S.render(svg,ds,'bar',saved,{W:620,H:340});
        checks.bar = !!svg.querySelector('.v-bar .mk') && S.fieldOf(ds,result.enc.y).kind==='measure'
          && S.fieldOf(ds,result.enc.x).kind!=='measure' && result.enc.color==='-';
        const missing = {x:'-',y,color:'-'};
        checks.required = S.fit(ds,'bar',missing)?.y===y && !S.fit(ds,'bar',missing,{strict:true});
        if (ds==='ou-students') {
          S.render(svg,'gb-attendance','line',null,{W:620,H:340});
          const lines = [...svg.querySelectorAll('.v-line path.mk')];
          checks.dated = lines.length>0 && lines.every(m=>m.__info.pts.every(p=>p.k!=null && p.k!==''));
        }
        if (ds==='gw-member') {
          const area = S.fit(ds,'area',{x:'death_year',y:'paid'});
          checks.colour = !area || new Set(S.D[ds].map(r=>r[area.color])).size <= +S.rule('colour_auto_max');
          const shift = N.picks(ds,{...out.profile,signals:[{signal:'time_shift',field:'death_year'}]})[0];
          checks.sum = S.additive(ds,shift.enc.y);
          const bar = N.picks(ds,{...out.profile,signals:[{signal:'geo_spread',field:'county'}]})[0];
          checks.fallback = bar.viz==='bar' && !bar.enc.size && S.additive(ds,bar.enc.y);
        }
        if (pick) N.openPick(pick,out.picks.indexOf(pick));
        checks.strip = !!pick && pick.enc.x === (ds==='ou-students'?'studied_credits':'risk_score') && pick.enc.y !== 'member';
        checks.drawn = !!pick && document.querySelectorAll('#view .mk').length > 0;
        return checks;
      },{ds,values,x,y});
      console.log(ds,checks);
      for (const [name,ok] of Object.entries(checks)) if (!ok) errors.push(ds+' '+name);
    }
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
})();
