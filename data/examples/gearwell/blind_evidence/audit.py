"""Verify held status, identity, date, diagnosis, current version and both flag chains."""
import csv
import gzip
import json
import sqlite3
import sys
from pathlib import Path

folder = sys.argv[1] if len(sys.argv) > 1 else 'etl'
db = sqlite3.connect(':memory:')
db.deserialize(Path(folder, 'work.db').read_bytes())
db.execute('pragma query_only=on')
trace = json.loads(Path(folder + '.json').read_text())
print(trace['totals'])
with gzip.open('sample/answer_key/claim_versions.csv.gz', 'rt') as f:
    ids = {r['claim_id']: r['cur_clm_uniq_id'] for r in csv.DictReader(f) if r['claim_id'].startswith('D')}
observed = {}
for r in csv.DictReader(open('rules.csv')):
    hits = db.execute(r['sql']).fetchall()
    print(r['rule'], len(hits))
    for h in hits:
        observed[frozenset((h[2], h[5]))] = r['rule']
for r in csv.DictReader(open('ledger.csv')):
    vs = [ids[x] for x in r['claims'].split()]
    chains = []
    current = []
    for v, k, day in zip(vs, ['first', 'second'], ['first_day', 'last_day']):
        assert db.execute('select count(*) from raw_CCLF5 where cur_clm_uniq_id=? and _held is null', (v,)).fetchone() == (1,)
        [(ch, m, active)] = db.execute("""
            select distinct v.chain,c.member,c.ver from c_ver v join c_dx d on v.ver=d.ver
            join r_cc c on c.chain=v.chain where v.ver=? and d.dx=? and v.from_dt=? and v.adj='0'
            """, (v, r[k], r[day]))
        if chains:
            assert member == m
        member = m
        chains.append(ch)
        current.append(active == v)
    hits = db.execute('select rule,flag from r_flag where a_chain in (?,?) or b_chain in (?,?)', chains*2).fetchall()
    print(r['scenario'], vs, 'current', current, 'chains', len(set(chains)), 'flags', hits,
          'candidate', observed.get(frozenset(chains)))
print(db.execute('select rule,count(*) from r_flag group by rule').fetchall())
