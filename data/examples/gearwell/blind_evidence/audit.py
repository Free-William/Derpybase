import csv,gzip,json,sqlite3
db=sqlite3.connect('file:etl/work.db?mode=ro',uri=True)
etl.json.load(open('trace.json'))
print(trace['totals'])
ids={r['claim_id']:r['cur_clm_uniq_id'] for r in csv.DictReader(gzip.open('sample/answer_key/claim_versions.csv.gz','rt')) if r['claim_id'].startswith('D')}
observed={}
for r in csv.DictReader(open('rules.csv')):
 hits=db.execute(r['sql']).fetchall()
 print(r['rule'],len(hits),hits[:8])
 for h in hits: observed[frozenset((h[2],h[5]))]=r['rule']
for r in csv.DictReader(open('ledger.csv')):
 vs=[ids[x] for x in r['claims'].split()]
 chains=[]
 for v,k,day in zip(vs,['first','second'],['first_day','last_day']):
    assert db.execute('select count(*) from raw_CCLF5 where cur_clm_uniq_id=? and _held is null',(v,)).fetchone()==(1,)
    [(ch,m)]=db.execute('select distinct chain,member from r_cc join c_dx using(ver) where ver=? and dx=? and from_dt=?',(v,r[k],r[day]))
    if chains: assert member==m
    member=m
    chains.append(ch)
 hits=db.execute('select rule,flag from r_flag where a_chain in (?,?) or b_chain in (?,?)',chains*2).fetchall()
 print(r['scenario'],vs,member,chains,hits,observed.get(frozenset(chains)))
print(db.execute('select rule,count(*) from r_flag group by rule').fetchall())
