// B17 round 12. Run with node dash/test_watch_replay.js against the built Studio.
const {chromium} = require('playwright'), assert = require('node:assert/strict');
const cases = require('fs').readFileSync(__dirname+'/watch_replay.csv','utf8').trim().split(/\r?\n/).slice(1);
(async () => {
  const b = await chromium.launch();
  try {
    const p = await b.newPage();
    await p.goto(require('url').pathToFileURL(require('path').resolve(__dirname,'../studio.html')).href);
    await p.waitForSelector('#tiles [data-cfk]');
    const failed = [];
    for (const row of cases) {
      const [name,id,title,dim,value,live,pins] = row.split(',');
      const actual = await p.evaluate(({id,title,dim,value}) => {
        for (const w of WATCH.rows()) WATCH.remove(w.id);
        const host = document.querySelector('#tiles');
        function draw(tiles) {
          state.dash = tiles;
          host.innerHTML = tiles.map((t,i) => `<div data-ti="${i}" class="tile"><h5>${t.title}</h5><button data-cfk="${t.rows[0]}" aria-label="East: $${t.value}"></button></div>`).join('');
          WATCH.paint();
          return host.querySelector('button');
        }
        const first = {id:1,title:'Paid',rows:['region'],vals:['paid'],value:10};
        WATCH.add(draw([first]));
        const next = {id,title,rows:[dim],vals:['paid'],value};
        const mark = draw(id===1 ? [next] : [next,first]);
        const status = document.querySelector('.watch-state').textContent.trim();
        WATCH.add(mark);
        return [status,WATCH.rows().length,WATCH.rows()[0].value];
      },{id:+id,title,dim,value});
      console.log(name,actual);
      if (JSON.stringify(actual)!==JSON.stringify([live,+pins,'$10'])) failed.push(name);
    }
    assert.deepEqual(failed,[]);
  } finally { await b.close(); }
})();
