// node semantic-layer/ux/suite/parity.js [SL01 ...] from a checkout with Playwright Chromium
'use strict';
const {chromium} = require('playwright');
const {pathToFileURL} = require('url');
const path = require('path');
const assert = require('node:assert/strict');
const ids = ['SL','OS','VW'].flatMap((prefix,i) => Array.from({length:[20,7,14][i]},(_,j) => prefix+String(j+1).padStart(2,'0')));
async function test(p,id) {
  const errors = [];
  p.on('pageerror',e => errors.push(e.message));
  await p.goto(pathToFileURL(path.join(__dirname,'suite.html'))+'?ds=school&viz=bar&look=desk');
  await p.evaluate(() => SUITE_APP.openPanel());
  await p.locator('.openbook').click();
  const book = p.locator('#workbook');
  const obj = k => book.locator('[data-key="'+k+'"]');
  const click = label => book.getByRole('button',{name:label,exact:true}).first().click();
  if (id==='OS04') {
    await book.locator('[aria-label="Local query file"]').setInputFiles({
      name:'local.csv',mimeType:'text/csv',buffer:Buffer.from('City,Total,Area,Private\r\n"A, B",12,E,x\r\nC,9,W,y')
    });
    await book.getByLabel('Return City').check();
    await book.getByLabel('Return Total').check();
    await book.getByLabel('Numeric Total').check();
    await book.getByLabel('Query filter').selectOption('2');
    await book.getByLabel('Equals').fill('E');
    const local=()=>p.evaluate(()=>Object.entries(SUITE.D).filter(([k])=>k.startsWith('_local_')).map(([,v])=>v));
    assert.deepEqual(await local(),[]);
    await click('Run query');
    await book.locator('table').waitFor();
    assert.deepEqual(await local(),[[{City:'A, B',Total:12}]]);
  } else if (id==='OS06') {
    await obj('school').click();
    await obj('students').click({modifiers:['Control']});
    await obj('school').dragTo(book.locator('.drop'));
    assert.equal(await book.locator('section tbody, section table').count(),1);
    assert.equal(await book.locator('section h3').innerText(),'School · Students');
  } else if (id==='OS07') {
    await obj('school').focus();
    await p.keyboard.press('Enter');
    await obj('students').focus();
    await p.keyboard.press('Space');
    await book.getByText('Run sheet',{exact:true}).focus();
    await p.keyboard.press('Enter');
    assert.ok(await book.locator('table').count());
    assert.equal(await book.locator('button:not([disabled]),input,select').evaluateAll(nodes=>nodes.filter(n=>n.tabIndex<0).length),0);
  } else if (id==='VW03') {
    await click('Close');
    await p.evaluate(()=>SUITE_APP.setViz('bar',{x:'school',y:'students',color:'-'}));
    await p.locator('#play').click();
    const year = await p.locator('#yrl').textContent();
    await p.waitForFunction(y => document.querySelector('#yrl').textContent!==y,year);
  } else if (id==='VW14') {
    await obj('school').click(); await click('Run sheet');
    const download = p.waitForEvent('download');
    await click('Slides');
    const file = await download;
    assert.match(require('fs').readFileSync(await file.path(),'utf8'),/Grand Bend High/);
    assert.ok((await p.pdf()).length>1000);
    for (const type of ['image','CSV']) {
      const pending=p.waitForEvent('download');
      await click('Export '+type);
      const artifact=await pending;
      const data=require('fs').readFileSync(await artifact.path(),'utf8');
      assert.match(data,/Grand Bend High/);
      assert.match(data,type==='image' ? /^<svg/ : /"Object","Rows"/);
    }
  } else await p.evaluate(id => {
    const d = document.querySelector('#workbook');
    const q = s => d.querySelector(s), all = s => [...d.querySelectorAll(s)];
    const ok = (v,msg) => { if (!v) throw Error(msg || q('output').textContent); };
    const btn = name => all('button').find(b => b.textContent===name);
    const hit = name => { ok(btn(name),'Missing '+name); btn(name).click(); };
    const obj = k => q('[data-key="'+k+'"]');
    const select = (...keys) => { hit('Clear selection'); keys.forEach(k=>obj(k).click()); };
    const set = (name,value,event='change') => {
      const c=q('[aria-label="'+name+'"]');
      ok(c,'Missing '+name);
      c.value=value;
      c.dispatchEvent(new Event(event,{bubbles:true}));
    };
    const apply = (action,props={},values=[]) => {
      q('details').open=true;
      set('Action',action);
      for (const [k,v] of Object.entries(props)) set(k,v);
      for (const v of values) q('.values [aria-label="'+v+'"]').click();
      hit('Apply');
    };
    const run = (...keys) => { select(...keys); hit('Run sheet'); ok(q('section')); };
    const rows = () => all('section tr').filter(tr=>tr.querySelector('td'));
    const names = () => rows().map(r=>r.cells[0].textContent);
    const numbers = () => rows().map(r=>Number(r.cells[1].textContent.replaceAll(',','').replaceAll('$','')));
    const count = () => rows().length;
    const school = 'Grand Bend High', other = 'Grand Bend Middle';
    const raw = SUITE.D.school;
    const students = raw.filter(r=>r.school===school).reduce((s,r)=>s+r.students,0);
    const join = () => { select('school'); apply('join',{'Other source':'campuses','Other key':'school'}); };
    const path = () => { select('school','grade_level'); apply('path',{Name:'Grades'}); run('school','students'); };
    switch (id) {
      case 'SL01':
        join(); run('campuses.short_name','students'); ok(names().includes('GBHS') && numbers()[names().indexOf('GBHS')]===students);
        hit('Save'); ok(JSON.parse(localStorage.getItem('suite.book.school')).steps[0].source==='campuses'); break;
      case 'SL02':
        join(); set('Edit cardinality','one to one'); ok(q('output').textContent.includes('Local key repeats') && obj('campuses.level')); break;
      case 'SL03':
        select('school','grade_level'); apply('properties',{Folder:'Locations'});
        ok(q('.objects h4:last-of-type').textContent==='Locations' && obj('school').previousSibling.tagName==='H4'); break;
      case 'SL04':
        select('school'); apply('properties',{Role:'detail'}); ok(obj('school').textContent.includes('detail'));
        run('school','students'); ok(count()===3); break;
      case 'SL05': case 'VW10':
        path(); hit('Drill'); ok(q('h3').textContent.includes('Grade level') && names().every(n=>!n.includes('Grand Bend')));
        all('section button').find(b=>b.textContent.startsWith('Back · Grand Bend')).click(); ok(count()===3); break;
      case 'SL06':
        apply('formula',{Name:'Bad',Formula:'[absent] + 2'}); ok(!obj('calc_1') && q('output').textContent.includes('Unknown field'));
        apply('formula',{Name:'Double',Formula:'([students] + [students]) * 1'}); run('school','calc_1'); ok(numbers()[names().indexOf(school)]===students*2); break;
      case 'SL07':
        select('students','school'); apply('fixed',{Name:'School total'}); run('school','subject','calc_1');
        ok(rows().filter(tr=>tr.cells[0].textContent.startsWith(school)).length===5 && rows().every((tr,i)=>!tr.cells[0].textContent.startsWith(school) || numbers()[i]===students)); break;
      case 'SL08':
        join(); select('campuses.short_name'); apply('join',{'Other source':'gb-grades','Other key':'short_name'});
        ok(q('output').textContent.includes('multiply rows') && !obj('gb-grades.rows'));
        apply('blend',{'Other source':'gb-grades','Other key':'short_name','Other measure':'numeric_grade'});
        run('school','calc_2'); ok(count()===3 && numbers().every(n=>n>0 && n<100)); break;
      case 'SL09':
        select('students'); apply('properties',{Aggregate:'max',Format:'currency'}); run('school','students');
        ok(rows()[names().indexOf(school)].cells[1].textContent==='$'+Math.max(...raw.filter(r=>r.school===school).map(r=>r.students))+'.00'); break;
      case 'SL10': ok(obj('school').title.includes('campuses') && obj('school').title.includes('School.NameOfInstitution')); break;
      case 'SL11':
        select('school'); apply('alias',{Name:'HS'},[school]); run('school','students'); ok(numbers()[names().indexOf('HS')]===students && raw[0].school===school); break;
      case 'SL12':
        select('school'); apply('group',{Name:'Secondary'},[school,other]); run('calc_1','students'); ok(count()===2 && names().includes('Secondary')); break;
      case 'SL13':
        select('school'); apply('set',{Name:'A'},[school]); apply('set',{Name:'B'},[other]);
        select('calc_1','calc_2'); apply('union',{Name:'Either'}); run('calc_3');
        ok(numbers()[names().indexOf('In')]===raw.filter(r=>[school,other].includes(r.school)).length); break;
      case 'SL14':
        select('students'); apply('bin',{Name:'Buckets','Width or N':'10'}); run('calc_1');
        ok(count()>1 && names().every(n=>Number(n)%10===0)); break;
      case 'SL15':
        apply('formula',{Name:'Scaled',Formula:'[students] * $p'}); run('school','calc_1'); set('Parameter $p',3);
        ok(numbers()[names().indexOf(school)]===students*3); break;
      case 'SL16':
        select('school'); apply('include',{Name:'High only'},[school]); run('school'); ok(count()===1);
        hit('High only · include'); ok(count()===3); hit('High only · include'); ok(count()===1); break;
      case 'SL17':
        select('school'); set('Action','include'); set('Search values','High','input'); ok(all('.values input').length===1);
        q('.values input').click(); hit('Check impact');
        ok(q('output').textContent.includes('360 → '+raw.filter(r=>r.school===school).length+' rows') && !btn('School · include'));
        hit('Apply'); run('school'); ok(count()===1 && names()[0]===school); break;
      case 'SL18': ok(!window.SUITE_DATA.school?.rows?.length,'All source rows delivered without an authenticated identity'); break;
      case 'SL19':
        run('school','students'); const before=numbers().join(); select('students'); apply('properties',{Name:'Headcount'});
        ok(q('h3').textContent.includes('Headcount') && numbers().join()===before); break;
      case 'SL20':
        join(); select('campuses.short_name'); apply('blend',{'Other source':'gb-attendance','Other key':'short_name','Other measure':'rows'});
        run('school','calc_2'); ok(numbers()[names().indexOf(school)]===SUITE.D['gb-attendance'].filter(r=>r.short_name==='GBHS').reduce((s,r)=>s+r.rows,0)); break;
      case 'OS01':
        set('Find fields','tardies','input'); ok(all('.objects button').length===1 && obj('tardies')); break;
      case 'OS02':
        obj('school').click(); obj('period').dispatchEvent(new MouseEvent('click',{shiftKey:true})); ok(all('.objects [aria-pressed=true]').length===3);
        hit('Run sheet'); ok(q('h3').textContent.includes('Grade level')); break;
      case 'OS03':
        run('school'); const cells=all('td button'); cells.slice(0,2).forEach(b=>b.dispatchEvent(new MouseEvent('click',{ctrlKey:true})));
        hit('Keep selected'); ok(count()===2); break;
      case 'OS05':
        select('school'); ok(!q('[aria-label="Show me"] option[value=bar]')); obj('students').click();
        set('Show me','bar'); hit('Preview'); ok(all('.drop svg .mk').length===3); break;
      case 'VW01':
        select('students'); apply('above',{Limit:'1'}); select('school','students'); apply('top',{'Width or N':'2'}); run('school','students'); ok(count()===2);
        select('school'); apply('exclude',{},[names()[0]]); ok(count()===1); break;
      case 'VW02': run('school'); set('School filter','0'); ok(count()===1); set('School filter',''); ok(count()===3); break;
      case 'VW04': {
        run('school','students'); const [a,b,c]=numbers();
        for (const [k,n] of Object.entries({'Percent of total':100*b/(a+b+c),'Running total':a+b,Rank:2,Difference:b-a,'Moving average':(a+b)/2})) {
          set('Table calculation',k); ok(Math.abs(parseFloat(rows()[1].cells[2].textContent.replaceAll(',','').replaceAll('$',''))-n)<.01,k);
        } break;
      }
      case 'VW05': {
        d.close(); const D=SUITE_ACTIONS.DO;
        SUITE_APP.setViz('bar',{x:'school',y:'students',color:'-'});
        D.refavg(); D.refmed(); D.band(); ok(document.querySelectorAll('.ovline').length===2 && document.querySelector('.ovband'));
        D.forecast({info:{m:'students',filt:['school',school]}}); ok(document.querySelector('.fc'));
        SUITE_APP.setViz('scatter',{x:'students',y:'avg_grade'}); D.trend(); D.cluster({k:3});
        ok(document.querySelector('.ovtrend') && document.querySelector('.ovcent')); break;
      }
      case 'VW06':
        run('school','students'); set('Order','A to Z'); ok(names().join()===names().sort().join()); set('Order','Lowest first'); ok(numbers()[0]<numbers()[2]); break;
      case 'VW07':
        select('students'); apply('properties',{Format:'currency'}); run('school','students'); set('Bar colour','#123456'); set('Axis maximum',numbers()[0]*2);
        ok(q('.meter').style.width==='30px' && q('.meter').style.backgroundColor==='rgb(18, 52, 86)' && rows()[0].cells[1].textContent.startsWith('$')); break;
      case 'VW08': run('school','students'); set('Tooltip','Hello {name} = {value}'); ok(q('td button').title.startsWith('Hello Grand Bend') && !q('td button').title.includes('{')); break;
      case 'VW09':
        run('subject','students'); run('school','students'); const n=numbers()[0]; q('td button').click();
        ok(all('section').length===2 && numbers().slice(3).reduce((a,b)=>a+b,0)===n); break;
      case 'VW11':
        run('school','subject','students'); set('Top per section','2'); set('Table calculation','Rank');
        ok(count()===6 && rows().map(r=>r.cells[2].textContent).join()==='1,2,1,2,1,2'); break;
      case 'VW12':
        run('school','subject','students'); ok(all('table').length===3 && all('table').every(t=>t.rows[6].textContent.includes('Subtotal')));
        ok(all('table').some(t=>t.rows[6].cells[1].textContent===students.toLocaleString('en-US'))); break;
      case 'VW13':
        run('school','students'); hit('Save'); hit('Remove sheet'); ok(!q('table')); hit('Reopen'); ok(count()===3 && numbers()[names().indexOf(school)]===students); break;
      default: throw Error('Unknown probe '+id);
    }
  },id);
  assert.deepEqual(errors,[]);
}
(async () => {
  const browser=await chromium.launch();
  const queue=process.argv.length>2 ? process.argv.slice(2) : [...ids];
  const total=queue.length;
  let pass=0;
  try {
    await Promise.all(Array.from({length:3},async () => {
      while (queue.length) {
        const id=queue.shift(),p=await browser.newPage({viewport:{width:1440,height:900}});
        p.setDefaultTimeout(9000);
        try { await test(p,id); pass++; console.log('PASS',id); }
        catch (e) { console.error('FAIL',id,e.message.split('\n').slice(0,4).join(' ')); }
        finally { await p.close(); }
      }
    }));
  } finally { await browser.close(); }
  console.log(pass+'/'+total);
  process.exitCode=pass===total ? 0 : 1;
})();
