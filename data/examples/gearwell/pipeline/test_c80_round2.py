"""C80 round 2: synthetic regressions for the Dec 23 box findings, with the owner rulings of that day.

Each case starts from fresh in-memory tables and checks pipeline (and, where the rule touches it, answer-key)
scores against a hand count. Run: python3 test_c80_round2.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as gw_run
from test_c80 import new_db, add_member_months, seed_months, run_conform_steps, run_analytic_mem, score

ANSWER_TABLES = (
    "CREATE TABLE k_members (member_id, medicaid_id, death_date)",
    "CREATE TABLE k_member_month (member_id, month, age, in_hospice)",
    "CREATE TABLE k_discharges (episode_id, member_id, admit_date, discharge_date, discharge_status, pqi, readmit_30d, readmit_index)",
    'CREATE TABLE k_claims (member_id, "from", code, type)',
    "CREATE TABLE k_measure_events (member_id, event, day, channel)",
)


def answer_db():
    db = new_db()
    for sql in ANSWER_TABLES:
        db.execute(sql)
    return db


def both(db):
    res = {(r["measure"], r["variant"], r["side"], r["year"]): r for r in gw_run.measures(db, True)}
    return res


def frac(r):
    return "%d/%d" % (r["numerator"], r["denominator"])


def flu_claim(db, ver, mbi, day):
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES (?, ?, '71', ?, ?, '1111111111', ?, 'G0008', '0', '30', '2024-03')", (ver, mbi, day, day, day))


def roster(db, mid, mbi, start='2023-10-01', end='2024-03-31'):
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, death_date, _drop, _held) VALUES (?, ?, '1950-01-01', 'F', ?, ?, '', '2024-03', NULL)", (mid, mbi, start, end))


CONFORM = ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim']


def test_cases():
    failures = []

    def check(name, expected, actual):
        if expected != actual:
            failures.append((name, expected, actual))

    # 1. Medicare id crosswalk followed to the end: X -> Y -> Z, roster knows only Z
    for order in ((('Y', 'X'), ('Z', 'Y')), (('Z', 'Y'), ('Y', 'X'))):
        db = new_db()
        seed_months(db, 2023, 2024)
        roster(db, 'A', 'Z')
        for crnt, prvs in order:
            db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES (?, ?, '2024-01')", (crnt, prvs))
        db.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, _drop) VALUES ('X', '2024-01')")
        flu_claim(db, 'CLM_X', 'X', '2023-11-15')
        run_conform_steps(db, CONFORM, drop='2024-03')
        rm, ev = score(db)
        check('R2-1a_two_id_changes_keep_flu_shot', '1/1, E20=0', '%s, E20=%d' % (frac(rm['GW-FLU', 'claims', '2024']), ev['E20']))
        db.close()

    # 1b. one id linked to two members: held, credits neither, whichever loads first
    for first in ('A', 'B'):
        db = new_db()
        seed_months(db, 2023, 2024)
        for mid, mbi in (('A', 'Y'), ('B', 'Z')) if first == 'A' else (('B', 'Z'), ('A', 'Y')):
            roster(db, mid, mbi, end='2024-03-31' if mid == 'A' else '2024-01-31')
        db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES ('Y', 'X', '2024-01'), ('Z', 'X', '2024-01')")
        db.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, _drop) VALUES ('X', '2024-01')")
        flu_claim(db, 'CLM_X', 'X', '2023-11-15')
        run_conform_steps(db, CONFORM, drop='2024-03')
        rm, ev = score(db)
        held = db.execute("SELECT mbi, members FROM c_mbi_held").fetchall()
        check('R2-1b_conflicting_ids_held_%s_first' % first, "0/1, E20=1, [('X', 'A,B')]",
              '%s, E20=%d, %s' % (frac(rm['GW-FLU', 'claims', '2024']), ev['E20'], sorted((m, ','.join(sorted(o.split(',')))) for m, o in held)))
        db.close()

    # 1c. control: a repeated path to the same owner is not a conflict
    db = new_db()
    seed_months(db, 2023, 2024)
    roster(db, 'A', 'Z')
    db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES ('Z', 'X', '2024-01'), ('Y', 'X', '2024-01'), ('Z', 'Y', '2024-01'), ('X', 'Z', '2024-02')")
    flu_claim(db, 'CLM_X', 'X', '2023-11-15')
    run_conform_steps(db, CONFORM, drop='2024-03')
    rm, ev = score(db)
    check('R2-1c_ctrl_repeat_path_and_cycle', '1/1, E20=0', '%s, E20=%d' % (frac(rm['GW-FLU', 'claims', '2024']), ev['E20']))
    db.close()

    # 2. an acute readmission later transferred to psychiatry still counts (day 10 and 30 yes, 31 no)
    for gap, want in ((10, '1/1'), (30, '1/1'), (31, '0/1')):
        db = new_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('R1', '1960-01-01', '')")
        add_member_months(db, 'R1', '2024-01', '2024-12')
        db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01'), ('360002','HOSP','2024-01'), ('364001','PSY','2024-01')")
        import datetime as dt
        back = (dt.date(2024, 1, 5) + dt.timedelta(days=gap)).isoformat()
        moved = (dt.date(2024, 1, 5) + dt.timedelta(days=gap + 3)).isoformat()
        home = (dt.date(2024, 1, 5) + dt.timedelta(days=gap + 12)).isoformat()
        db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','R1','60','2024-01-01','2024-01-05','360001','01','I509',1000,0,0),('C2','A','V2','','R1','60',?,?,'360002','02','I509',1000,0,0),('C3','A','V3','','R1','60',?,?,'364001','01','F329',1000,0,0)", (back, moved, moved, home))
        db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','1'), ('V3','4')")
        db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','R1'), ('A','C2','V2','R1'), ('A','C3','V3','R1')")
        db.execute("INSERT INTO touched VALUES ('C1'), ('C2'), ('C3')")
        run_analytic_mem(db, {'360001': 'HOSP', '360002': 'HOSP', '364001': 'PSY'})
        rm, _ = score(db)
        check('R2-2_readmit_then_psych_day%d' % gap, want, frac(rm['GW-RET30', 'claims', '2024']))
        db.close()

    # 3. PQI: an admission only counts in a month that counts toward member-years (both sides)
    for dob, admit, want in (('2006-12-15', '2024-12-16', '0, 0.0'), ('2006-12-15', '2024-12-14', '0, 0.0'),
                             ('2006-12-01', '2024-12-15', '1, 0.1')):
        db = answer_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('P1', ?, '')", (dob,))
        add_member_months(db, 'P1', '2024-01', '2024-12')
        db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','P1','60',?,?,'360001','01','I509',1000,0,0)", (admit, admit))
        db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1')")
        db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('P1','IP',?,?,'360001','01')", (admit, admit))
        db.execute("INSERT INTO k_members VALUES ('K1', 'P1', '')")
        for mo in range(1, 13):
            age = 2024 - int(dob[:4]) - (('%02d-01' % mo) < dob[5:])
            db.execute("INSERT INTO k_member_month VALUES ('K1', ?, ?, '0')", ('2024-%02d' % mo, age))
        db.execute("INSERT INTO k_discharges VALUES ('E1', 'K1', ?, ?, '01', ?, '0', '1')", (admit, admit, '08' if admit >= dob[:4].replace(dob[:4], '2024') + dob[4:] else ''))
        res = both(db)
        p, a = res['GW-PQI08', 'claims', 'pipeline', '2024'], res['GW-PQI08', 'claims', 'answer', '2024']
        got = '%d, %.1f' % (p['numerator'], round(p['denominator'], 1))
        check('R2-3_pqi_birthday_%s_admit_%s' % (dob, admit), (want, want), (got, '%d, %.1f' % (a['numerator'], round(a['denominator'], 1))))
        db.close()

    # 4. FUP: a death dated before the discharge is held; only 0..N days after excludes
    for death, want, e18 in (('2023-03-02', '0/0', 1), ('2024-02-29', '0/0', 1), ('2024-03-01', '0/0', 0),
                             ('2024-03-05', '0/0', 0), ('2024-03-09', '0/1', 0), ('', '0/1', 0)):
        db = answer_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('D1', '1950-01-01', ?)", (death,))
        add_member_months(db, 'D1', '2024-01', '2024-12')
        db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('D1','IP','2024-02-25','2024-03-01','360001','01')")
        db.execute("INSERT INTO k_members VALUES ('K1', 'D1', ?)", (death,))
        db.execute("INSERT INTO k_discharges VALUES ('E1', 'K1', '2024-02-25', '2024-03-01', '01', '', '0', '1')")
        res = both(db)
        ev = {r["evidence"]: r["value"] for r in gw_run.measure_evidence(db)}
        p, a = res['GW-FUP7', 'claims', 'pipeline', '2024'], res['GW-FUP7', 'claims', 'answer', '2024']
        excl = 1 if want == '0/0' and not e18 else 0   # held stays never reach the denominator, so they are not "excluded"
        got = (frac(p), frac(a), p['excluded'], a['excluded'], ev['E18'])
        check('R2-4_fup7_death_%s' % (death or 'none'), (want, want, excl, excl, e18), got)
        db.close()

    # 5. a chart screening dated outside the measure year is held, not met (blank date still counts)
    for ev_date, want, e19 in (('2023-12-31', '0/1', 1), ('2025-01-01', '0/1', 1), ('2024-02-30', '0/1', 1),
                               ('12/31/2023', '0/1', 1), ('2024-02-29', '1/1', 0), ('02/29/2024', '1/1', 0), ('', '1/1', 0)):
        db = new_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('C1', '1950-01-01', '')")
        add_member_months(db, 'C1', '2024-01', '2024-12')
        db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, evidence_date, _drop) VALUES ('GW-DEP', '2024', '1', 'C1', 'screening found', ?, '2025-05')", (ev_date,))
        rm, ev = score(db)
        check('R2-5_chart_date_%s' % (ev_date or 'blank'), (want, e19), (frac(rm['GW-DEP', 'hybrid', '2024']), ev['E19']))
        db.close()

    # 6. E08 counts registry records, as its label says
    for n_records in (1, 3):
        db = new_db()
        db.execute("INSERT INTO c_member (medicaid_id, mbi, dob, death) VALUES ('F1', 'MBIF', '1950-01-01', '')")
        db.execute("INSERT INTO c_mbi (mbi, member) VALUES ('MBIF', 'F1')")
        add_member_months(db, 'F1', '2023-10', '2024-03')
        db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, from_dt, thru_dt) VALUES (NULL, 'B', 'CF', 'MBIF', 'F1', '2023-12-05', '2023-12-05')")
        db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_from_dt, clm_thru_dt, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd) VALUES ('CF', '2023-12-05', '2023-12-05', '2023-12-05', 'G0008', '0')")
        for i in range(n_records):
            db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, cvx_code, admin_date) VALUES (?, 'F1', '150', '2023-12-05')", ('IR%d' % i,))
        rm, ev = score(db)
        check('R2-6_e08_records_%d' % n_records, (n_records, '1/1'), (ev['E08'], frac(rm['GW-FLU', 'claims + registry', '2024'])))
        db.close()

    # 7. Part B lines with impossible dates earn no credit
    for bad in ('2024-02-30', '2024', ''):
        for code, measure, variant in (('G0439', 'GW-AWV', 'claims'), ('G0444', 'GW-DEP', 'claims'), ('G0008', 'GW-FLU', 'claims')):
            db = new_db()
            db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('B1', '1950-01-01', '')")
            add_member_months(db, 'B1', '2023-10', '2024-12')
            db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, from_dt) VALUES (NULL, 'B', 'CB', '', 'B1', ?)", (bad,))
            db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd) VALUES ('CB', ?, ?, '0')", (bad, code))
            rm, _ = score(db)
            check('R2-7_partb_%s_%s' % (code, bad or 'blank'), '0/1', frac(rm[measure, variant, '2024']))
            db.close()

    assert not failures, failures
    print("C80 round 2: all cases match the hand counts")


if __name__ == "__main__":
    test_cases()
