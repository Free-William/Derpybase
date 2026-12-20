"""Rebuild from the checked-in snapshots. No downloads."""
import csv,json
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[3]
ux=root/'semantic-layer/ux'
def rows(p):
    return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def fields(spec,source,grain):
    return {key:dict(label=name,meaning=desc,unit=unit,source=source+' · '+key,grain=grain)
            for key,name,desc,unit in spec}
j=json.loads((ux/'journeys/journeys.json').read_text())
patients=[dict(**{k:i['a'][k] for k in ('channel','age_band','payer','ret','returns')},path=i['path'],people=1)
          for i in j['items'] if not i['lead']]
assert len(patients)==1414 and sum(p['returns']>0 for p in patients)==51
jf=fields([('channel','Arrival','First route into care','category'),('age_band','Age','Age at contact','year band'),
 ('payer','Payer','Plan code at contact, NONE means no payer code','code'),('ret','Return type','Recorded return classification over 30 days','category'),
 ('returns','Return visits','Sum of recorded repeat visits','visits'),('people','Patients','Count each index patient once','people'),
 ('path','Care setting','Last recorded state at or before elapsed minute','minutes since contact')],
 'journeys/journeys.json · items excluding lead-in','one index patient')
cv=ux/'suite'
keys=['county_label','age_band','product_label','year','months','ed_visits','admits','pcp_visits']
data=[{k:r[k] if k in keys[:3] else int(r[k]) for k in keys} for r in rows(cv/'data/cv-pop-health.csv')]
terms={r['field']:r for r in rows(cv/'rows/terms-examples.csv') if r['dataset']=='cv-pop-health'}
cf={k:dict(label=t['name'],meaning=t['meaning'],source='cv-pop-health.csv · '+k+' ← '+t['came_from'],
           grain='year × county × product × rural × deprivation × age band',unit=t['unit'] or 'category')
    for k in keys for t in [terms[k]]}
w=json.JSONDecoder().raw_decode((root/'modules/library/world.html').read_text().split('window.WORLD=',1)[1])[0]
metrics={m['id']:m for m in w['measures']}
world=[]
for i,(_,name,region) in enumerate(w['countries']):
    series={}
    for y in range(1960,2025):
        vals=[m['series'][i][y-m['from']] if m['from']<=y<=m['to'] else None for m in (metrics[k] for k in ('gdp_pcap','lex','pop'))]
        if all(v and v>0 for v in vals): series[y]=vals
    if series: world.append(dict(name=name,region=region,series=series))
wf=fields([('name','Country','Country or territory','name'),('region','Region','Gapminder world region','category'),
 ('year','Year','Only complete observations shown','year'),('gdp_pcap','Income','GDP per person at purchasing power parity','2021 international $'),
 ('lex','Life expectancy','Period life expectancy at birth','years'),('pop','Population','Bubble area represents population','people')],
 'Gapminder Fast Track via modules/library/world.html','country × year')
for id,title,question,records,meta,dims,measures in [
 ('V01','Follow the handoff','Where are patients after first contact?',patients,jf,['channel','age_band','payer'],['people','returns']),
 ('V03','Long arc','How far has one country moved since 1960?',world,wf,[],[]),
 ('V06','Two winters','Which groups changed most from 2024 to 2025?',data,cf,keys[:3],keys[5:]),
 ('best','The other queue','Where do events outpace the share of time covered?',data,cf,keys[:3],keys[5:])]:
    payload=dict(id=id,title=title,question=question,rows=records,fields=meta,dims=dims,measures=measures,
                 options=[o for o in rows(here/'options.csv') if o['piece']==id])
    out=here/id
    out.mkdir(exist_ok=True)
    (out/'index.html').write_text((here/'template.html').read_text().replace('/*LENS*/',(here/'lens.js').read_text()).replace('/*DATA*/',json.dumps(payload,separators=(',',':')).replace('</','<\\/')))
