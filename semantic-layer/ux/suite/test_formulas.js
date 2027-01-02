// Formula language checks: node test_formulas.js (needs playwright, and a built rows.js: python build.py).
// 1. Every known answer in checks/formula_checks.csv, worked out by semantic.js (the Python twin answers the same rows:
//    python checks/formula_twin.py). 2. Totals, table calculations (across the marks), DAX CALCULATE and time
//    intelligence, iterators, VAR, Table[Column], and the enhanced layer (KEYFLAG on the tall side, RELATED across the
//    Gearwell star), each checked on real views against the rows under the marks. Exit code is the number of failures.
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('playwright-core')); }
const path = require('path'), fs = require('fs');
const dir = __dirname;
function csv(t) { const rows = []; let r = [], f = '', q = false; for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; } else if (c === '"') q = true; else if (c === ',') { r.push(f); f = ''; } else if (c === '\n') { r.push(f); rows.push(r); r = []; f = ''; } else f += c; } if (f || r.length) { r.push(f); rows.push(r); } const h = rows.shift(); return rows.map(x => Object.fromEntries(h.map((k, i) => [k, x[i]]))); }
function expect(e) { if (/^".*"$/.test(e)) return e.slice(1, -1); if (e === 'true' || e === 'false') return e === 'true'; if (e === 'null') return null; if (/^-?\d+(\.\d+)?$/.test(e) && !/^0\d/.test(e)) return +e; return e; }
const cases = [
 ['gw-month', 'x=month;y=K', 'CALCULATE(SUM([paid]), DATESINPERIOD([month], LASTDATE([month]), -3, MONTH))', `(() => { const D = SUITE.D['gw-month']; return series.length > 0 && SUITE_ACTIONS.marks().every(n => { const seg = n.__info.cat, P = n.__info.pts || []; return P.every(q => { const d = new Date(q.k + '-01T00:00:00Z'); const lo = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - 2, 1)).toISOString().slice(0, 7); const want = D.filter(r => (seg == null || r.segment === seg) && r.month >= lo && r.month <= q.k).reduce((a, r) => a + r.paid, 0); return Math.abs(q.v - want) < 0.01; }); }); })()`],
 ['gw-month', 'x=month;y=K', 'CALCULATE(SUM([paid]), PREVIOUSMONTH([month]))', `(() => { const D = SUITE.D['gw-month']; return series.length > 0 && SUITE_ACTIONS.marks().every(n => { const seg = n.__info.cat, P = n.__info.pts || []; return P.every(q => { const d = new Date(q.k + '-01T00:00:00Z'); const pm = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - 1, 1)).toISOString().slice(0, 7); const want = D.filter(r => (seg == null || r.segment === seg) && r.month === pm).reduce((a, r) => a + r.paid, 0); return Math.abs(q.v - want) < 0.01; }); }); })()`],
 ['gw-month', 'x=segment;y=K', 'SUM(IF KEYFLAG("gw-chf-now") THEN [paid] END) / SUM(IF KEYFLAG("gw-chf-now") THEN [member_month] END)', `(() => { const F = SUITE.D['gw-facts'], ks = {}; F.forEach(r => { if (r.kind === 'Chronic condition' && r.fact === 'Heart Failure and Non-Ischemic Heart Disease' && r.recency === 'Current') ks[r.member] = 1; }); return Object.keys(ks).length > 0 && ms.every(m => { const f = m.rows.filter(r => ks[r.member]); const want = S(f, 'paid') / S(f, 'member_month'); return f.length ? Math.abs(m.v - want) < 1e-6 : m.v === 0; }); })()`],
 ['gw-month', 'x=segment;y=K', 'CALCULATE(SUM([paid]), KEYFLAG("gw-chf-now")) / SUM([paid])', `(() => { const F = SUITE.D['gw-facts'], ks = {}; F.forEach(r => { if (r.kind === 'Chronic condition' && r.fact === 'Heart Failure and Non-Ischemic Heart Disease' && r.recency === 'Current') ks[r.member] = 1; }); return ms.every(m => Math.abs(m.v - S(m.rows.filter(r => ks[r.member]), 'paid') / S(m.rows, 'paid')) < 1e-9); })()`],
 ['gw-month', 'x=segment;y=K', "COUNTD(IF RELATED('gw-member'[risk_tier]) = \"High\" THEN [member] END)", `(() => { const M = {}; SUITE.D['gw-member'].forEach(r => M[r.member] = r.risk_tier); return ms.every(m => m.v === new Set(m.rows.filter(r => M[r.member] === 'High').map(r => r.member)).size); })()`],
 ['gw-month', 'x=month;y=K', 'TOTALYTD(SUM([paid]), [month])', `(() => { const D = SUITE.D['gw-month']; return series.length > 0 && SUITE_ACTIONS.marks().every(n => { const seg = n.__info.cat, P = n.__info.pts || []; return P.every(q => { const y = String(q.k).slice(0, 4); const want = D.filter(r => (seg == null || r.segment === seg) && String(r.month).slice(0, 4) === y && r.month <= q.k).reduce((a, r) => a + r.paid, 0); return Math.abs(q.v - want) < 0.01; }); }); })()`],
 ['gw-month', 'x=month;y=K', 'CALCULATE(SUM([paid]), SAMEPERIODLASTYEAR([month]))', `(() => { const D = SUITE.D['gw-month']; return series.length > 0 && SUITE_ACTIONS.marks().every(n => { const seg = n.__info.cat, P = n.__info.pts || []; return P.every(q => { const k = (+String(q.k).slice(0, 4) - 1) + String(q.k).slice(4); const want = D.filter(r => (seg == null || r.segment === seg) && r.month === k).reduce((a, r) => a + r.paid, 0); return Math.abs(q.v - want) < 0.01; }); }); })()`],
 ['world', 'x=region;y=K', 'STDEV([life_expectancy])', `ms.every(m => { const v = m.rows.map(r => r.life_expectancy).filter(x => typeof x === 'number'); const mu = v.reduce((a,b)=>a+b,0)/v.length; const sd = Math.sqrt(v.reduce((a,b)=>a+(b-mu)**2,0)/(v.length-1)); return Math.abs(m.v - sd) < 1e-9; })`],
 ['world', 'x=region;y=K', 'PERCENTILE([life_expectancy], 0.5) - MEDIAN([life_expectancy])', `ms.every(m => Math.abs(m.v) < 1e-9)`],
 ['world', 'x=region;y=K', 'RUNNING_SUM(SUM([population]))', `(() => { const by = {}; ms.forEach(m => { const k = m.key; (by[k] = by[k] || []).push(m); }); return Object.values(by).every(L => { const tot = L.reduce((a, m) => a + S(m.rows, 'population'), 0); return Math.abs(Math.max(...L.map(m => m.v)) - tot) < 1 && L.some(m => Math.abs(m.v - S(m.rows, 'population')) < 1); }); })()`],
 ['world', 'x=region;y=K', 'RANK(SUM([population]))', `(() => { const by = {}; ms.forEach(m => (by[m.key] = by[m.key] || []).push(m)); return Object.values(by).every(L => { const r = L.map(m => m.v).sort((a,b)=>a-b); const big = L.reduce((a, m) => S(m.rows,'population') > S(a.rows,'population') ? m : a); return r.every((v, i) => v === i + 1) && big.v === 1; }); })()`],
 ['world', 'x=region;y=K', 'SUM([population]) / TOTAL(SUM([population]))', `(() => { const by = {}; ms.forEach(m => (by[m.key] = by[m.key] || []).push(m)); return Object.values(by).every(L => Math.abs(L.reduce((a, m) => a + m.v, 0) - 1) < 1e-9); })()`],
 ['world', 'x=region;y=K', 'INDEX() * 10 + SIZE()', `ms.every(m => m.v % 10 === ms.filter(o => o.key === m.key).length)`],
 ['world', 'x=region;y=K', 'LOOKUP(SUM([population]), -1)', `ms.filter(m => m.v === 0).length === new Set(ms.map(m => m.key)).size`],
 ['world', 'x=region;y=K', 'CALCULATE(SUM([population]), ALL([region]))', `(() => { const by = {}; ms.forEach(m => (by[m.key] = by[m.key] || []).push(m)); return Object.values(by).every(L => { const tot = L.reduce((a, m) => a + S(m.rows, 'population'), 0); return L.every(m => Math.abs(m.v - tot) < 1); }); })()`],
 ['world', 'x=region;y=K', 'CALCULATE(SUM([population]), [region] = "Asia")', `(() => { const by = {}; ms.forEach(m => (by[m.key] = by[m.key] || []).push(m)); return Object.values(by).every(L => { const a = L.find(m => m.rows[0].region === 'Asia'); return L.every(m => Math.abs(m.v - S(a.rows, 'population')) < 1); }); })()`],
 ['world', 'x=region;y=K', 'CALCULATE(SUM([population]), KEEPFILTERS([region] = "Asia"))', `ms.every(m => m.rows[0].region === 'Asia' ? Math.abs(m.v - S(m.rows, 'population')) < 1 : m.v === 0)`],
 ['world', 'x=region;y=K', 'CALCULATE(SUM([population]), [life_expectancy] > 70)', `ms.every(m => Math.abs(m.v - S(m.rows.filter(r => r.life_expectancy > 70), 'population')) < 1)`],
 ['world', 'x=region;y=K', 'DIVIDE(SUMX(world, [population] * [life_expectancy]), SUM([population]))', `ms.every(m => { const w = m.rows.filter(r => typeof r.population === 'number' && typeof r.life_expectancy === 'number'); const v = w.reduce((a, r) => a + r.population * r.life_expectancy, 0) / S(m.rows, 'population'); return Math.abs(m.v - v) < 1e-6; })`],
 ['world', 'x=region;y=K', 'COUNTROWS(FILTER(world, [life_expectancy] > 70))', `ms.every(m => m.v === m.rows.filter(r => r.life_expectancy > 70).length)`],
 ['world', 'x=region;y=K', 'VAR p = SUM([population]) RETURN p / 1000000', `ms.every(m => Math.abs(m.v - S(m.rows, 'population') / 1e6) < 1e-6)`],
 ['world', 'x=region;y=K', 'SUM(world[population])', `ms.every(m => Math.abs(m.v - S(m.rows, 'population')) < 1)`],
 ['world', 'x=region;y=K', 'AVERAGEX(FILTER(world, [region] IN ("Asia", "Europe")), [life_expectancy])', `ms.every(m => ['Asia','Europe'].includes(m.rows[0].region) ? m.v > 0 : m.v === 0)`],
 ['world', 'x=year;y=K;color=', 'IIF(INDEX() = 1, 0, RUNNING_SUM(SUM([population])) - LOOKUP(RUNNING_SUM(SUM([population])), -1) - SUM([population]))', `all(P => P.every(q => Math.abs(q.v) < 1))`],
 ['world', 'x=year;y=K;color=', 'PREVIOUS_VALUE(0) + 1', `all(P => P.every((q, i) => q.v === i + 1))`],
 ['world', 'x=year;y=K;color=', 'MOVINGAVERAGE(SUM([population]), 2) - WINDOW_AVG(SUM([population]), -1, 0)', `all(P => P.every(q => Math.abs(q.v) < 1e-6))`],
 ['world', 'x=year;y=K;color=', 'WINDOW_AVG(SUM([population]), -1, 0) * 2 - SUM([population]) - IFNULL(LOOKUP(SUM([population]), -1), SUM([population]))', `all(P => P.every(q => Math.abs(q.v) < 1))`],
 ['world', 'x=year;y=K;color=', 'RANK_UNIQUE(SUM([population]), "asc")', `all(P => P.map(q => q.v).sort((a,b)=>a-b).every((v, i) => v === i + 1))`],
];
(async () => {
  const b = await chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH, args: ['--no-sandbox'] } : {}); const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(e.message)); let fails = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
  await p.goto('file://' + dir + '/suite.html?ds=world&viz=bar'); await p.waitForTimeout(1500);
  const K = csv(fs.readFileSync(path.join(dir, 'checks', 'formula_checks.csv'), 'utf8'));
  const got = await p.evaluate((K) => K.map(k => { const c = SUITE_SEM.compile(k.expr, 'world'); if (c.err) return 'ERR ' + c.err; try { return SUITE_SEM.ev(c.ast, {}, { dims: [], lod: {}, rows: [] }, c.lv === 'agg' ? [{}] : undefined); } catch (e) { return 'THROW ' + e.message; } }), K);
  let kb = 0; K.forEach((k, i) => { const w = expect(k.expect), v = got[i]; const good = typeof w === 'number' ? typeof v === 'number' && Math.abs(v - w) < 1e-9 : v === w; if (!good) { kb++; console.log('FAIL ' + k.id + ' ' + k.expr + ': got ' + JSON.stringify(v) + ', want ' + JSON.stringify(w)); } });
  ok(!kb, (K.length - kb) + ' of ' + K.length + ' known answers (checks/formula_checks.csv)');
  // the words a formula refuses, in plain language
  const refusals = await p.evaluate(() => [
    SUITE_SEM.compile('ALL([region])', 'world').err, SUITE_SEM.compile('CALCULATE([population])', 'world').err, SUITE_SEM.compile('RUNNING_SUM([population])', 'world').err,
    SUITE_SEM.compile('KEYFLAG("nope")', 'gw-month').err, SUITE_SEM.compile('SUMX(nowhere, [population])', 'world').err, SUITE_SEM.compile('CALCULATE(SUM([population]), SUM([population]) > 1)', 'world').err]);
  ok(refusals.every(Boolean) && /inside CALCULATE/.test(refusals[0]) && /total/.test(refusals[1]) && /across the marks/.test(refusals[2]) && /no key flag/.test(refusals[3]) && /no table/.test(refusals[4]) && /tests each row/.test(refusals[5]), 'misuse is refused in plain words: ' + refusals.map(r => (r || '').slice(0, 40)).join(' | '));
  // every measure a layer ships (rows/measures-*.csv) compiles and gives a value over its whole table
  const meas = await p.evaluate(async () => { const out = []; for (const m of (SUITE.R.measures || [])) { const t = m.table || m.dataset; if (!SUITE.byId('datasets', t)) continue; try { await SUITE.load(t, { only: true }); } catch (e) { }
    const c = SUITE_SEM.compile(m.expr, t); let v = null; if (!c.err) { const rows = SUITE.D[t] || []; v = SUITE_SEM.ev(c.ast, null, { d: t, dims: [], lod: {}, rows: rows }, rows); } out.push([t + '/' + m.name, c.err || (typeof v === 'number' && isFinite(v) ? '' : 'no number')]); } return out; });
  const mbad = meas.filter(m => m[1]); ok(!mbad.length, meas.length + ' shipped measures compile and give a number' + (mbad.length ? ': ' + mbad.map(m => m.join(' ')).join(' | ') : ''));
  for (const [ds, enc, expr, chk] of cases) {
    await p.goto('file://' + dir + '/suite.html?ds=' + ds + '&viz=bar'); await p.waitForTimeout(600);
    const err = await p.evaluate(([ds, expr]) => { localStorage.clear(); const c = SUITE_SEM.compile(expr, ds); if (c.err) return c.err; SUITE_SEM.put('calcs', [{ dataset: ds, id: 'K', label: 'K', kind: 'measure', expr: expr }]); return ''; }, [ds, expr]);
    if (err) { ok(false, expr + ' compiles: ' + err); continue; }
    const viz = /x=(year|month)/.test(enc) ? 'line' : 'bar';
    await p.goto('file://' + dir + '/suite.html?ds=' + ds + '&viz=' + viz + '&enc=' + encodeURIComponent(enc)); await p.waitForTimeout(ds.startsWith('gw') ? 2500 : 900);
    const res = await p.evaluate(([chk]) => { const S = (rows, f) => rows.reduce((a, r) => a + (typeof r[f] === 'number' ? r[f] : 0), 0);
      const series = SUITE_ACTIONS.marks().map(n => (n.__info.pts || []).slice().sort((a, b) => a.k < b.k ? -1 : a.k > b.k ? 1 : 0)).filter(x => x.length > 3); const pts = series[0] || []; const all = (f) => series.length > 0 && series.every(f);
      const ms = SUITE_ACTIONS.marks().map(n => ({ v: n.__info.v, rows: n.__info.rows || [], key: (n.__info.say || '').split(': ')[0].split(', ').slice(1).join(','), empty: n.__info.v == null })).filter(m => m.rows.length);
      let good; try { good = eval(chk); } catch (e) { good = 'THROW ' + e.message; } return [good, ms.length + series.length]; }, [chk]);
    ok(res[0] === true && res[1] > 0, ds + ': ' + expr + (res[0] === true ? '' : ' -> ' + res[0]));
  }
  ok(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.slice(0, 3).join(' | ') : ''));
  await b.close(); console.log(fails ? fails + ' failed' : 'all passed'); process.exit(fails);
})();
