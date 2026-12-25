"""Run in an empty scratch directory. Synthetic fixtures only."""
import os, csv, json, subprocess, importlib.metadata as meta
from pathlib import Path
if not __debug__:
 raise SystemExit("Run without Python optimization")
if any(Path(name).exists() for name in (
    "models", "tests", "target", "logs", "profiles.yml", "dbt_project.yml",
    "planted.duckdb", "run.log", "test.log", "results.csv", "k01-k09.json")):
 raise SystemExit("Use a fresh scratch directory to avoid overwriting evidence")
os.environ.update(DBT_SEND_ANONYMOUS_USAGE_STATS='false',GX_ANALYTICS_ENABLED='false',GREAT_EXPECTATIONS__ANONYMOUS_USAGE_STATISTICS__ENABLED='false')
import duckdb
c=duckdb.connect()
def total(n):
 c.execute('set threads='+str(n))
 return c.execute('select sum(i%97 * (rn%73)) from (select i,row_number() over () rn from (select distinct i from range(200000) r(i)))').fetchone()[0]
a,b=total(1),total(4)
assert a!=b,(a,b)
# SQL produces the observation and the reference. No predicate is applied at load.
cases={
'K01':("cast('1'='1.0' as int)",int(1==1.0)),
'K02':("count(distinct name) from (values ('straße'),('STRASSE')) as names(name)",len({'straße'.casefold(),'STRASSE'.casefold()})),
'K03':("cast(date '2026-06-30' < date '2026-06-30' as int)",1),
'K04':("count(person) from (select 1 as person union all select cast(null as int)) as june",2),
'K05':("case when reading < 0 then 1 else 0 end from (select -1 as reading) as meter",0),
'K06':("cast(date '2026-03-01' < date '2026-03-02' as int)",0),
'K07':("cast('2026-99-99T99:99Z' as timestamp)",None),
'K08':(str(b),a),
'K09':("count(*) from (values ('pending',1,1),('approved',1,1)) as grants(state,capability,column_access) where state <> 'approved' and (capability=1 or column_access=1)",0)}
def query(k):
 expr,ref=cases[k]
 return f'select {ref if ref!=None else "NULL"} as expected, '+expr.replace(' from ',' as actual from ',1)+('' if ' from ' in expr else ' as actual')
for folder in ['models','tests']: Path(folder).mkdir(exist_ok=True)
Path('dbt_project.yml').write_text('name: planted\nversion: "1.0"\nprofile: planted\n')
Path('profiles.yml').write_text('planted:\n  target: local\n  outputs:\n    local:\n      type: duckdb\n      path: planted.duckdb\n      threads: 1\n')
for k in cases:
 Path('models/'+k+'.sql').write_text(query(k))
 if k=='K07':Path('tests/check_K07.sql').write_text("select * from {{ ref('K07') }} where actual is null")
 else:Path('tests/check_'+k+'.sql').write_text("select * from {{ ref('"+k+"') }} where actual is distinct from expected")
def dbt(cmd):
 args=['dbt',cmd,'--profiles-dir','.','--no-use-colors']
 p=subprocess.run(args,capture_output=True,text=True)
 Path(cmd+'.log').write_text(p.stdout+p.stderr)
 assert p.returncode==int(cmd=='test'),p.stdout[-500:]+p.stderr[-500:]
 return {r['unique_id'].split('.')[-1].replace('check_',''):r for r in json.loads(Path('target/run_results.json').read_text())['results']}
runs=dbt('run')
tests=dbt('test')
assert len(runs)==9 and len(tests)==9
assert '2026-99-99' in tests['K07']['message']
import pandas as pd, great_expectations as gx
from tableauhyperapi import HyperProcess,Telemetry,Connection,HyperException
ctx=gx.get_context(mode='ephemeral')
batch=ctx.data_sources.add_pandas(name='p').add_dataframe_asset(name='cases').add_batch_definition_whole_dataframe('all')
def valid(x,y):
 frame=pd.DataFrame({'actual':[x],'expected':[y]})
 data=batch.get_batch(batch_parameters={'dataframe':frame})
 return bool(data.validate(gx.expectations.ExpectColumnPairValuesToBeEqual(column_A='actual',column_B='expected')).success)
assert valid(1,1)
results=[]; evidence={}
def add(k,t,v,d,w):
 results.append([k,t,v,d,w,'evidence/compare/k01-k09.json#'+k,''])
with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp, Connection(hp.endpoint) as h:
 for k in cases:
  q=query(k); r=runs[k]; e=evidence[k]=dict(sql=q,dbt=r['status'],message=r['message'])
  if k=='K07':
   assert r['status']=='success' and tests[k]['status']=='error'
   e['dbt_check']=tests[k]['message']
   add(k,'dbt Core + DuckDB',meta.version('dbt-core')+' / '+duckdb.__version__,'view created','query rejected timestamp on read')
   try: h.execute_list_query(q)
   except HyperException as err:
    e['hyper']=str(err); assert '2026-99-99' in str(err)
   else: raise AssertionError(k)
   data=batch.get_batch(batch_parameters={'dataframe':pd.DataFrame({'ts':['2026-99-99T99:99Z']})})
   e['gx_timestamp']=bool(data.validate(gx.expectations.ExpectColumnValuesToMatchStrftimeFormat(column='ts',strftime_format='%Y-%m-%dT%H:%MZ')).success)
   assert not e['gx_timestamp']
   add(k,'Great Expectations',gx.__version__,'text batch accepted','strftime expectation failed')
   default='typed timestamp conversion rejected'; check='unneeded'
  else:
   assert r['status']=='success' and tests[k]['status']=='fail' and tests[k]['failures']==1
   e['dbt_failed_rows']=1
   expected,actual=c.execute(q).fetchone()
   e['duckdb']=[expected,actual]
   e['gx_equal']=valid(actual,expected)
   assert not e['gx_equal']
   add(k,'Great Expectations',gx.__version__,'batch accepted without expectations','pair equality failed')
   e['hyper']=h.execute_list_query(q)
   assert e['hyper']==[[expected,actual]],e
   assert h.execute_scalar_query('select count(*) from ('+q+') as v where actual is distinct from expected')==1
   default='query succeeded'; check='one mismatch'
  if k!='K07':add(k,'dbt Core + DuckDB',meta.version('dbt-core')+' / '+duckdb.__version__,'view created',check)
  add(k,'Tableau Hyper API',meta.version('tableauhyperapi'),default,check)
  for t in ['Tableau Desktop','Power BI Desktop','Informatica IDMC','Monte Carlo','SAP BusinessObjects','Looker']:
   add(k,t,'','unrun: '+('needs desktop GUI' if 'Desktop' in t else 'no project instance available'),'unrun')
Path('k01-k09.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False))
with open('results.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('catch tool version default_result with_check_result evidence_path verified_by'.split());w.writerows(results)
