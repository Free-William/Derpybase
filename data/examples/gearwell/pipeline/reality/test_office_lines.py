"""R05 office lines end to end (Codex on DERPY's reproducer, 12-26, with the fixed answers): six one-claim visits
around a Jan 8-12 stay, each claim carrying one office line (place of service 11) and two telehealth lines under one
claim id. Only the office line, dated strictly inside the stay, may flag, on its own chain and its own date.

Standard library only:  python test_office_lines.py"""
import os, sys, csv, tempfile
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from pathlib import Path
from types import SimpleNamespace
sys.path[:0] = ['pipeline', 'pipeline/reality']
import run, reality
cases = [('before',5,5),('inside',10,10),('late',10,13),('early',5,10),('admit',5,8),('discharge',10,12)]
with tempfile.TemporaryDirectory() as root:
    Path(root,'MANIFEST.csv').touch()
    r = run.Run(SimpleNamespace(work=root, staging=root, no_admit=True, finish=False, resume=False, meta=None))
    r.time = lambda *args: None
    db = r.db
    feeds = {}
    for row in csv.DictReader(open('spec/layouts.csv')):
        feeds.setdefault(row['feed'], []).append(row['column'])
    for feed, cols in feeds.items():
        db.execute(f"CREATE TABLE IF NOT EXISTS raw_{feed} ({','.join(cols)}, _drop,_file,_line INTEGER,_held)")
    r.raw_cols = feeds
    db.execute("INSERT INTO raw_FAC_ROSTER(ccn) VALUES ('123456')")
    day = lambda n: '2025-01-%02d' % n
    for i,(m,start,visit) in enumerate(cases,1):
        db.execute("""INSERT INTO raw_CCLF1(cur_clm_uniq_id,clm_cntl_num,bene_mbi_id,clm_from_dt,clm_thru_dt,clm_type_cd,clm_adjsmt_type_cd,clm_pmt_amt,prvdr_oscar_num,bene_ptnt_stus_cd,_drop,_file,_line)
          VALUES(?,?,?,'2025-01-08','2025-01-12','60','0','900','123456','01','2025-01','a',?)""", ('A'+m,'A'+m,m,i))
        for j,(d,pos,code) in enumerate([(start,'02','99214'),(visit,'11','99213'),(14,'02','99212')],1):
            db.execute("""INSERT INTO raw_CCLF5(cur_clm_uniq_id,bene_mbi_id,clm_from_dt,clm_thru_dt,clm_line_from_dt,clm_line_thru_dt,clm_pos_cd,clm_line_hcpcs_cd,clm_line_num,clm_type_cd,clm_adjsmt_type_cd,clm_line_cvrd_pd_amt,rndrg_prvdr_npi_num,_drop,_file,_line)
              VALUES(?,?,?,?,?,?,?,?,?,'71','0','50','1234567893','2025-01','b',?)""", ('B'+m,m,day(start),day(14),day(d),day(d),pos,code,str(j),3*i+j))
    r.gate('2025-01',[('CCLF1','',''),('CCLF5','','')])
    r.conform_drop('2025-01'); r.analytic('2025-01'); reality.run(db,'c84')
    bad = 0
    for m,start,visit in cases:
        flags = db.execute("select day,b_chain from r_flag where rule='R05' and member=?",('mbi:'+m,)).fetchall()
        expected = int(8 < visit < 12)
        wrong = sum('|99213|' not in c for _,c in flags)
        good = len(flags) == expected and wrong == 0 and all(d == day(visit) for d,_ in flags)
        bad += not good
        print(m, day(start), day(visit), expected, len(flags), wrong, flags, "ok" if good else "FAIL")
    print(bad, "failed")
    db.close()   # Windows will not remove the folder while the database is open
sys.exit(1 if bad else 0)
