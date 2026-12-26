"""Stays and ED visits after voids, moves and tied transfers: incremental must equal a clean rebuild.

Adapted from Codex on BEAST's B35 probe (2026-12-18). Facilities are letters; E and F send ED claims.
Run: python test_analytic.py"""
import sqlite3, sys, csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import os
os.chdir(HERE)
import run
got={}
class W:
    def writerow(self,r):
        got[(r[0],r[1])]=r[2:]
out=W()
for case,legs in dict(rekey=['A02','B01'],ab=['A02','B01'],ba=['B01','A02'],split=['A01','B01','E02'],
                      double=['A01','E02','F02'],unique=['A01','E02'],
                      void_ip=['A01'],void_ed=['E01'],move=['A01']).items():
    r=run.Run.__new__(run.Run)
    db=r.db=sqlite3.connect(':memory:',isolation_level=None)
    r.fac_kind={}
    r.time=lambda *args:None
    db.create_function('num',1,run.num)
    for row in run.rows('tables.csv'):
        if row['table'] in ('c_claim','c_ver','c_rev','c_mbi','c_member_alias','touched') or row['table'].startswith('a_'):
            db.execute('CREATE TABLE {table} ({columns})'.format(**row))
            for i,cols in enumerate(filter(None,row["index"].split("|"))):
                db.execute("CREATE INDEX ix_%s_%d ON %s (%s)"%(row["table"],i,row["table"],cols))
    db.execute('CREATE TABLE raw_CAP_820(medicaid_id,coverage_month,capitation_amount,_held)')
    def add(leg,v,m,adj):
        fac=leg[0]
        ed=fac in 'EF'
        db.execute("""INSERT INTO c_ver(chain,ver,src,medicaid_id,type_cd,from_dt,thru_dt,ccn,status,paid,adj,drop_month)
        VALUES (?,?,'A',?,?,'2026-01-04','2026-01-04',?,?,100,?,?)""",
                   ('Z' if case=='rekey' and fac=='A' else fac,fac+v,m,'40' if ed else '60',fac,leg[1:],adj,'2026-0'+v))
        db.execute('INSERT INTO c_rev VALUES (?,?,0)',(fac+v,int(ed)))
    for leg in legs:
        add(leg,'1','M','0')
    def check(phase):
        month='2026-01' if phase=='initial' else '2026-02'
        for row in run.rows('conform.csv'):
            if row['step'] in ('touched','claim'):
                for sql in run.statements(row['sql']):
                    db.execute(sql,{'drop':month})
        r.analytic(month)
        def count(table):
            return db.execute('SELECT count(*) FROM '+table).fetchone()[0]
        paths=db.execute('SELECT member,facilities FROM a_stay ORDER BY member,facilities').fetchall()
        pairs=db.execute("""SELECT count(*) FROM a_stay s JOIN c_claim c ON s.member=c.medicaid_id
            AND s.admit=c.from_dt AND c.ccn<>substr(s.facilities,1,1)
            WHERE c.type_cd='40' AND c.ed=1 AND c.obs=0 AND c.status='02'""").fetchone()[0]
        out.writerow([case,phase,count('c_claim'),len(paths),'|'.join(m+'-'+p for m,p in paths),count('a_ed'),pairs])
    check('initial')
    if case.startswith('void') or case=='move':
        add(legs[0],'2','N' if case=='move' else 'M','0' if case=='move' else '1')
        check('incremental')
        for table in ('a_stay','a_ed'):
            db.execute('DELETE FROM '+table)
        check('clean')
    db.close()

WANT={('rekey','initial'):[2,1,'M-A B',0,0],('ab','initial'):[2,1,'M-A B',0,0],('ba','initial'):[2,1,'M-A B',0,0],
 ('split','initial'):[3,2,'M-A|M-B',1,2],('double','initial'):[3,1,'M-A',2,2],('unique','initial'):[2,1,'M-A',0,1],
 ('void_ip','initial'):[1,1,'M-A',0,0],('void_ip','incremental'):[0,0,'',0,0],('void_ip','clean'):[0,0,'',0,0],
 ('void_ed','initial'):[1,0,'',1,0],('void_ed','incremental'):[0,0,'',0,0],('void_ed','clean'):[0,0,'',0,0],
 ('move','initial'):[1,1,'M-A',0,0],('move','incremental'):[1,1,'N-A',0,0],('move','clean'):[1,1,'N-A',0,0]}
bad=[k for k in WANT if got.get(k)!=WANT[k]]
for k in bad:
    print('FAIL',k,'got',got.get(k),'want',WANT[k])
print('%d/%d analytic cases'%(len(WANT)-len(bad),len(WANT)))
sys.exit(1 if bad else 0)
