"""Run from this directory with Python 3. No network or packages required."""
import csv, json
from pathlib import Path
root = Path('../../../..')
data = root/'semantic-layer/ux/suite/data'
def rows(path):
    with open(path, encoding='utf8') as f:
        return list(csv.DictReader(f))
patients = [r for r in rows(data/'journeys-steps.csv') if r['step']=='1']
assert len(patients)==len({r['patient'] for r in patients})==1414
journeys = [[r[k] for k in ('way_in','acuity','outcome_30','came_back')] for r in patients]
cv = [[r[k] for k in ('county_label','product_label','age_band')]+
      [int(r[k]) for k in ('year','months','ed_visits','admits','pcp_visits')]
      for r in rows(data/'cv-pop-health.csv')]
w=json.JSONDecoder().raw_decode((root/'modules/library/world.html').read_text().split('window.WORLD=')[1])[0]
assert [m['id'] for m in w['measures'][:3]]==['lex','gdp_pcap','pop']
world = [[name,region,[[m['series'][i][y-m['from']] for m in w['measures'][:3]]
          for y in range(1960,2021,5)]] for i,(_,name,region) in enumerate(w['countries'])]
world = [r for r in world if any(all(v) for v in r[2])]
for key, records in [('V01',journeys),('V03',world),('V06',cv),('Best',cv)]:
    config = [key,records,[o for o in rows('options.csv') if o['piece']==key]]
    Path(key).mkdir(exist_ok=True)
    (Path(key)/'index.html').write_text(Path('page.in').read_text().replace('@@',json.dumps(config,ensure_ascii=False)))
