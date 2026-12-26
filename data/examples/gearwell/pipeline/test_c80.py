"""C80 synthetic regressions adapted from Antigravity DERPY's Dec 23 hand keys."""
import calendar
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as gw_run
from test_measures import db_with_tables, months


def new_db():
    db = db_with_tables()
    db.isolation_level = None
    db.create_function("num", 1, gw_run.num)
    db.execute("CREATE TABLE months (ym PRIMARY KEY, first, last)")
    gw_run.measures(db, False)
    return db


def add_member_months(db, member, start, end):
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months(member, start, end))


def seed_months(db, start, end):
    gw_run.Run.months(type("Fixture", (), {"db": db})(), str(end) + "-12")


def run_conform_steps(db, steps, drop):
    queries = {r["step"]: r["sql"] for r in gw_run.rows("conform.csv")}
    last = calendar.monthrange(int(drop[:4]), int(drop[5:]))[1]
    for step in steps:
        for sql in gw_run.statements(queries[step]):
            db.execute(sql, {"drop": drop, "drop_end": "%s-%02d" % (drop, last)})


def run_analytic_mem(db, facilities):
    runner = gw_run.Run.__new__(gw_run.Run)
    runner.db, runner.fac_kind = db, facilities
    runner.analytic("2024-12")


def score(db):
    results = {(r["measure"], r["variant"], r["year"]): r for r in gw_run.measures(db, False)}
    return results, {r["evidence"]: r["value"] for r in gw_run.measure_evidence(db)}


def test_cases():
    failures = []

    def check(name, expected, actual):
        if expected != actual:
            failures.append((name, expected, actual))

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1950-01-01', '')")
    add_member_months(db, 'M1', '2023-10', '2024-03')
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, cvx_code, vaccine, admin_date, site_type) VALUES ('IR1', 'M1', '', 'Alpha', 'One', '1950-01-01', '208', 'COVID-19, mRNA', '2023-11-10', 'pharmacy')")
    rm, _ = score(db)
    check('F1a_covid_cvx208', '0/1', '%d/%d' % (rm['GW-FLU', 'claims + registry', '2024']['numerator'], rm['GW-FLU', 'claims + registry', '2024']['denominator']))
    db.close()

    db = new_db()
    for mid, cvx, vac in (('M1', '216', 'pneumococcal PCV20'), ('M2', '187', 'zoster recombinant'), ('M3', '115', 'Tdap'), ('M4', '150', 'influenza quadrivalent')):
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES (?, '1950-01-01', '')", (mid,))
        add_member_months(db, mid, '2023-10', '2024-03')
        db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, cvx_code, vaccine, admin_date, site_type) VALUES (?, ?, '', 'Bot', ?, '1950-01-01', ?, ?, '2023-11-12', 'pharmacy')", ('IR_' + mid, mid, mid, cvx, vac))
    rm, _ = score(db)
    check('F1b_pcv20_zoster_tdap_plus_flu_ctrl', '1/4', '%d/%d' % (rm['GW-FLU', 'claims + registry', '2024']['numerator'], rm['GW-FLU', 'claims + registry', '2024']['denominator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1950-01-01', '')")
    add_member_months(db, 'M1', '2023-10', '2024-03')
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, cvx_code, vaccine, admin_date) VALUES ('IR_FLU', 'M1', '171', 'influenza trivalent', '2023-11-14')")
    rm, _ = score(db)
    check('F1c_ctrl_flu_cvx171', '1/1', '%d/%d' % (rm['GW-FLU', 'claims + registry', '2024']['numerator'], rm['GW-FLU', 'claims + registry', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2023, 2024)
    db.execute("INSERT INTO c_member (medicaid_id, mbi, dob, death) VALUES ('M1', 'MBI1', '1950-01-01', '')")
    db.execute("INSERT INTO c_mbi (mbi, member) VALUES ('MBI1', 'M1')")
    add_member_months(db, 'M1', '2023-10', '2024-12')
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('M1', 'IP', '2024-03-01', '2024-03-05', '360001', '01')")
    for lno, hcpcs, dt_s in ((1, 'G0439', '2024-03-09'), (2, 'G0444', '2024-03-09'), (3, 'GWEM213', '2024-03-09'), (4, 'G0008', '2024-03-09')):
        db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('CLM000100', ?, 'MBI1', '71', ?, ?, '1111111111', ?, ?, '0', '100', '2024-03')", (str(lno), dt_s, dt_s, dt_s, hcpcs))
    run_conform_steps(db, ['versions_b', 'touched', 'claim'], drop='2024-03')
    for idx, hcpcs in enumerate(('G0444', 'GWEM213', 'G0008'), start=1):
        db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES (?, '1', 'MBI1', '71', '2024-03-09', '2024-03-09', '1111111111', '2024-03-09', ?, '1', '-100', '2024-04')", ('CLM00010%d' % idx, hcpcs))
    run_conform_steps(db, ['versions_b', 'touched', 'claim'], drop='2024-04')
    rm, _ = score(db)
    check('F2a_multiline_void_depscr', '0/1', '%d/%d' % (rm['GW-DEP', 'claims', '2024']['numerator'], rm['GW-DEP', 'claims', '2024']['denominator']))
    check('F2b_multiline_void_fup7_fup30', '0/1, 0/1', '%d/%d, %d/%d' % (rm['GW-FUP7', 'claims', '2024']['numerator'], rm['GW-FUP7', 'claims', '2024']['denominator'], rm['GW-FUP30', 'claims', '2024']['numerator'], rm['GW-FUP30', 'claims', '2024']['denominator']))
    check('F2c_multiline_void_flu', '0/1', '%d/%d' % (rm['GW-FLU', 'claims', '2024']['numerator'], rm['GW-FLU', 'claims', '2024']['denominator']))
    check('F2d_ctrl_surviving_awv', '1/1', '%d/%d' % (rm['GW-AWV', 'claims', '2024']['numerator'], rm['GW-AWV', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2023, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, last_name, first_name, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1', '', 'Sprocket', 'Tilda', '1948-07-09', 'F', '2023-01-01', '9999-12-31', '2024-03')")
    db.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, _drop) VALUES ('MBI_UNLINKED', '2024-03')")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month'], drop='2024-03')
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, cvx_code, admin_date) VALUES ('IR1', '', 'MBI_UNLINKED', 'SPROCKET', 'Tilda', '1948-07-09', '150', '2023-11-15')")
    rm, evm = score(db)
    check('F3a_c_mbi_placeholder_hijack', '1/1 (E05=0,E06=1)', '%d/%d (E05=%d,E06=%d)' % (rm['GW-FLU', 'claims + registry', '2024']['numerator'], rm['GW-FLU', 'claims + registry', '2024']['denominator'], evm['E05'], evm['E06']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, mbi, dob, death) VALUES ('M2', '', '1950-01-01', ''), ('M3', 'MBI3', '1950-01-01', '')")
    db.execute("INSERT INTO c_mbi (mbi, member) VALUES ('MBI3', 'M3')")
    add_member_months(db, 'M2', '2023-10', '2024-03')
    add_member_months(db, 'M3', '2023-10', '2024-03')
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, cvx_code, admin_date) VALUES ('IR_W1', ' M2 ', '', '150', '2023-11-10'), ('IR_W2', '', ' MBI3 ', '150', '2023-11-11')")
    rm, evm = score(db)
    check('F3b_whitespace_padded_ids', '2/2 (E04=1,E05=1,E07=0)', '%d/%d (E04=%d,E05=%d,E07=%d)' % (rm['GW-FLU', 'claims + registry', '2024']['numerator'], rm['GW-FLU', 'claims + registry', '2024']['denominator'], evm['E04'], evm['E05'], evm['E07']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M4', '1950-01-01', '')")
    add_member_months(db, 'M4', '2023-10', '2024-03')
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, last_name, first_name, dob) VALUES ('M4', 'Smith', 'Pat', '1950-01-01')")
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, cvx_code, admin_date) VALUES ('IR_OUT', 'OUTSIDER_999', '', 'Smith', 'Pat', '1950-01-01', '150', '2023-11-15')")
    rm, evm = score(db)
    check('F3c_outsider_id_fallthrough', '0/1 (E06=0,E07=1)', '%d/%d (E06=%d,E07=%d)' % (rm['GW-FLU', 'claims + registry', '2024']['numerator'], rm['GW-FLU', 'claims + registry', '2024']['denominator'], evm['E06'], evm['E07']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('P1', '1969-01-01', '')")
    add_member_months(db, 'P1', '2024-01', '2024-12')
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','P1','60','2024-05-01','2024-05-02','360001','02','J441',1000,0,0),('C2','A','V2','','P1','60','2024-05-02','2024-05-06','360002','01','J441',2000,0,0)")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','4')")
    db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V1','J441'), ('V2','J441'), ('V2','E840')")
    db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','P1'), ('A','C2','V2','P1')")
    db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
    run_analytic_mem(db, {'360001': 'HOSP', '360002': 'HOSP'})
    rm, _ = score(db)
    check('F4a_transfer_cf_excl_missed', '0', str(rm['GW-PQI05', 'claims', '2024']['numerator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('P2', '1969-01-01', '')")
    add_member_months(db, 'P2', '2024-01', '2024-12')
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','P2','60','2024-06-01','2024-06-15','360001','30','J441',1000,0,0),('C2','A','V2','','P2','60','2024-06-16','2024-06-25','360001','01','J441',2000,0,0)")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','1')")
    db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V1','J441'), ('V2','J441'), ('V2','Q330')")
    db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','P2'), ('A','C2','V2','P2')")
    db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
    run_analytic_mem(db, {'360001': 'HOSP'})
    rm, _ = score(db)
    check('F4b_interim_bill_anomaly_excl_missed', '0', str(rm['GW-PQI05', 'claims', '2024']['numerator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('P3', '1969-01-01', '')")
    add_member_months(db, 'P3', '2024-01', '2024-12')
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','P3','60','2024-05-01','2024-05-04','360001','01','J441',1000,0,0)")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1')")
    db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V1','J441'), ('V1','E840')")
    db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','P3')")
    db.execute("INSERT INTO touched VALUES ('C1')")
    run_analytic_mem(db, {'360001': 'HOSP'})
    rm, _ = score(db)
    check('F4c_ctrl_opening_cf_excl', '0', str(rm['GW-PQI05', 'claims', '2024']['numerator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('S1', '1960-01-01', '')")
    add_member_months(db, 'S1', '2024-01', '2024-12')
    db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01'), ('369901','HOSPICE','2024-01')")
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','S1','60','2024-05-01','2024-05-15','360001','30','I509',1000,0,0),('C2','A','V2','','S1','60','2024-05-16','2024-05-25','360001','01','I509',1000,0,0),('CH','A','VH','','S1','50','2024-05-05','2024-05-31','369901','30','Z515',500,0,0)")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','1'), ('VH','1')")
    db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','S1'), ('A','C2','V2','S1'), ('A','CH','VH','S1')")
    db.execute("INSERT INTO touched VALUES ('C1'), ('C2'), ('CH')")
    run_analytic_mem(db, {'360001': 'HOSP', '369901': 'HOSPICE'})
    rm, _ = score(db)
    check('F5a_b39_hospice_shatters_ip_interim', 'RET30=0/1, PQI08=1', 'RET30=%d/%d, PQI08=%d' % (rm['GW-RET30', 'claims', '2024']['numerator'], rm['GW-RET30', 'claims', '2024']['denominator'], rm['GW-PQI08', 'claims', '2024']['numerator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('S3', '1960-01-01', '')")
    db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','S3','60','2024-07-01','2024-07-10','360001','20','I509',5000,0,0),('C2','A','V2','','S3','60','2024-07-02','2024-07-05','360001','01','I509',1000,0,0)")
    db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','S3'), ('A','C2','V2','S3')")
    db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
    run_analytic_mem(db, {'360001': 'HOSP'})
    rm, _ = score(db)
    check('F5c_shorter_overlap_overwrites_death_status', 'RET30=0/0, FUP30=0/0', 'RET30=%d/%d, FUP30=%d/%d' % (rm['GW-RET30', 'claims', '2024']['numerator'], rm['GW-RET30', 'claims', '2024']['denominator'], rm['GW-FUP30', 'claims', '2024']['numerator'], rm['GW-FUP30', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('S4', '1960-01-01', '')")
    add_member_months(db, 'S4', '2024-01', '2024-12')
    db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','S4','60','2024-05-01','2024-05-15','360001','30','I509',1000,0,0),('C2','A','V2','','S4','60','2024-05-16','2024-05-25','360001','01','I509',1000,0,0)")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','1')")
    db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','S4'), ('A','C2','V2','S4')")
    db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
    run_analytic_mem(db, {'360001': 'HOSP'})
    rm, _ = score(db)
    check('F5d_ctrl_clean_ip_interim', 'RET30=0/1, PQI08=1', 'RET30=%d/%d, PQI08=%d' % (rm['GW-RET30', 'claims', '2024']['numerator'], rm['GW-RET30', 'claims', '2024']['denominator'], rm['GW-PQI08', 'claims', '2024']['numerator']))
    db.close()

    db = new_db()
    seed_months(db, 2024, 2024)
    for mo in range(1, 13):
        db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, death_date, _drop, _held) VALUES ('M1', 'MBI1', '1955-01-01', 'F', '2024-01-01', '9999-12-31', '', ?, NULL)", ('2024-%02d' % mo,))
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, death_date, _drop, _held) VALUES ('M1', 'MBI1', 'not-a-date', 'F', '2024-01-01', '9999-12-31', '2024-03-10', '2024-07', 'HOLD-BAD-DATE')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('CLM1', 'MBI1', '71', '2024-06-15', '2024-06-15', '1111111111', '2024-06-15', 'G0439', '0', '100', '2024-06')")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim'], drop='2024-06')
    rm, _ = score(db)
    check('F6a_held_roster_death_kills_member', 'AWV=1/1, PQI08_my=1.0', 'AWV=%d/%d, PQI08_my=%.1f' % (rm['GW-AWV', 'claims', '2024']['numerator'], rm['GW-AWV', 'claims', '2024']['denominator'], rm['GW-PQI08', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2023, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, death_date, _drop, _held) VALUES ('M2', '9ZZZ0000001', '1955-01-01', 'F', '2023-01-01', '2023-10-31', '', '2023-11', NULL),('M2', '1AAA0000002', '1955-01-01', 'F', '2024-01-01', '9999-12-31', '', '2024-12', NULL)")
    db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES ('1AAA0000002', '9ZZZ0000001', '2024-01')")
    db.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, _drop) VALUES ('1AAA0000002', '2024-01')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('CLM_AWV', '1AAA0000002', '71', '2024-03-10', '2024-03-10', '1111111111', '2024-03-10', 'G0439', '0', '100', '2024-03'),('CLM_FLU', '1AAA0000002', '71', '2024-02-10', '2024-02-10', '1111111111', '2024-02-10', 'G0008', '0', '30', '2024-03')")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim'], drop='2024-03')
    rm, _ = score(db)
    check('F6b_b11_max_mbi_orphans_current_claims', '1/1', '%d/%d' % (rm['GW-AWV', 'claims', '2024']['numerator'], rm['GW-AWV', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2023, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, death_date, _drop, _held) VALUES ('M3', 'MBI3', '1990-01-01', 'M', '2023-01-01', '2023-10-31', '', '2023-11', NULL),('M3', 'MBI3', '1960-01-01', 'M', '2024-01-01', '9999-12-31', '', '2024-12', NULL)")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month'], drop='2024-12')
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','M3','60','2024-05-01','2024-05-04','360001','01','J441',1000,0,0)")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('M3','IP','2024-05-01','2024-05-04','360001','01')")
    rm, _ = score(db)
    check('F6c_max_dob_keeps_younger_typo', 'num=1, my=1.0', 'num=%d, my=%.1f' % (rm['GW-PQI05', 'claims', '2024']['numerator'], rm['GW-PQI05', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2024, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1', 'MBI1', '1955-01-01', 'F', '2024-01-01', '9999-12-31', '2024-12')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('99999', 'MBI1', '71', '2024-03-10', '2024-03-10', '1111111111', '2024-03-10', 'G0439', '0', '100', '2024-03'),('100000', 'MBI1', '71', '2024-03-10', '2024-03-10', '1111111111', '2024-03-10', 'G0439', '1', '-100', '2024-04')")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim'], drop='2024-03')
    run_conform_steps(db, ['versions_b', 'touched', 'claim'], drop='2024-04')
    rm, _ = score(db)
    check('F7a_lexicographic_ver_resurrects_void', '0/1', '%d/%d' % (rm['GW-AWV', 'claims', '2024']['numerator'], rm['GW-AWV', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2024, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1', 'MBI1', '1955-01-01', 'F', '2024-01-01', '9999-12-31', '2024-12')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('CLM001', 'MBI1', '71', '2024-03-10', '2024-03-10', '1111111111', '2024-03-10', 'G0444', '0', '50', '2024-03'),('CLM002', 'MBI1', '71', '03/10/2024', '03/10/2024', '1111111111', '03/10/2024', 'G0444', '1', '-50', '2024-04')")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim'], drop='2024-03')
    run_conform_steps(db, ['versions_b', 'touched', 'claim'], drop='2024-04')
    rm, _ = score(db)
    check('F7b_b20_date_format_breaks_partb_void', '0/1', '%d/%d' % (rm['GW-DEP', 'claims', '2024']['numerator'], rm['GW-DEP', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2023, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1', 'MBI_NEW', '1955-01-01', 'F', '2023-10-01', '9999-12-31', '2024-04')")
    db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES ('MBI_NEW', 'MBI_OLD', '2024-04')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('CLM001', 'MBI_OLD', '71', '2023-11-10', '2023-11-10', '1111111111', '2023-11-10', 'G0008', '0', '30', '2023-11'),('CLM002', 'MBI_NEW', '71', '2023-11-10', '2023-11-10', '1111111111', '2023-11-10', 'G0008', '1', '-30', '2024-04')")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim'], drop='2023-11')
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim'], drop='2024-04')
    rm, _ = score(db)
    check('F7c_b11_mbi_change_breaks_partb_void', '0/1', '%d/%d' % (rm['GW-FLU', 'claims', '2024']['numerator'], rm['GW-FLU', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    seed_months(db, 2024, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1', 'MBI1', '1955-01-01', 'F', '2024-01-01', '9999-12-31', '2024-12')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('099999', 'MBI1', '71', '2024-03-10', '2024-03-10', '1111111111', '2024-03-10', 'G0439', '0', '100', '2024-03'),('100000', 'MBI1', '71', '2024-03-10', '2024-03-10', '1111111111', '2024-03-10', 'G0439', '1', '-100', '2024-04')")
    run_conform_steps(db, ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim'], drop='2024-03')
    run_conform_steps(db, ['versions_b', 'touched', 'claim'], drop='2024-04')
    rm, _ = score(db)
    check('F7d_ctrl_clean_partb_void', '0/1', '%d/%d' % (rm['GW-AWV', 'claims', '2024']['numerator'], rm['GW-AWV', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('R1', '1960-01-01', '')")
    db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360010','PSY','2023-01'), ('360010','HOSP','2023-02')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('R1','IP','2024-05-01','2024-05-04','360010','01'), ('R1','IP','2024-05-15','2024-05-18','360010','01')")
    rm, _ = score(db)
    check('F8a_stale_fac_roster_psy_flag', '1/2', '%d/%d' % (rm['GW-RET30', 'claims', '2024']['numerator'], rm['GW-RET30', 'claims', '2024']['denominator']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('H1', '1950-01-01', '')")
    add_member_months(db, 'H1', '2022-01', '2024-12')
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('H1','HOSPICE','2022-06-01','','30')")
    rm, _ = score(db)
    check('F8c_open_hospice_truncation', '[1, 1, 1]', str([rm['GW-AWV', 'claims', y]['excluded'] for y in ('2022', '2023', '2024')]))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('H2', '1950-01-01', '')")
    add_member_months(db, 'H2', '2022-01', '2024-12')
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('H2','HOSPICE','2022-06-01','9999-12-31','30')")
    score(db)
    m_rows = db.execute('SELECT count(*) FROM m_hospice').fetchone()[0]
    check('F8d_placeholder_9999_hospice_explosion', '5', str(m_rows))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('H3', '1950-01-01', '')")
    add_member_months(db, 'H3', '2022-01', '2024-12')
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('H3','HOSPICE','2022-06-01','2024-03-15','40')")
    rm, _ = score(db)
    check('F8e_ctrl_closed_multiyear_hospice', '[1, 1, 1]', str([rm['GW-AWV', 'claims', y]['excluded'] for y in ('2022', '2023', '2024')]))
    db.close()

    db = new_db()
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, cvx_code, admin_date, reported_date) VALUES ('IR_LATE', 'M1', '150', '11/01/2023', '07/01/2024')")
    _, evm = score(db)
    check('F9a_e10_non_iso_dates', '1', str(evm['E10']))
    db.close()

    db = new_db()
    _, evm = score(db)
    check('F9b_e13_zero_row_year_collapse', '0', str(evm['E13']))   # E13 counts only years whose chart sample arrived (PR 1131); a year with no sample is not short
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M_INELIG', '1950-01-01', ''), ('M_OK', '1950-01-01', '')")
    add_member_months(db, 'M_INELIG', '2023-03', '2023-12')
    add_member_months(db, 'M_OK', '2023-01', '2023-12')
    db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding) VALUES ('GW-DEP', '2023', '1', 'M_INELIG', 'screening found'),('GW-AWV', '2023', '1', 'M_INELIG', 'screening found')")
    _, evm = score(db)
    check('F9c_e11_e12_e14_cross_measure_and_ineligible', 'E11=1, E12=1, E14=0', 'E11=%d, E12=%d, E14=%d' % (evm['E11'], evm['E12'], evm['E14']))
    db.close()

    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M_OK', '1950-01-01', '')")
    add_member_months(db, 'M_OK', '2023-01', '2023-12')
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, cvx_code, admin_date, reported_date) VALUES ('IR_ISO', 'M_OK', '150', '2023-11-01', '2024-07-01')")
    db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding) VALUES ('GW-DEP', '2023', '1', 'M_OK', 'screening found')")
    _, evm = score(db)
    check('F9d_ctrl_iso_e10_and_clean_e14', 'E10=1, E11=1, E12=0, E14=1', 'E10=%d, E11=%d, E12=%d, E14=%d' % (evm['E10'], evm['E11'], evm['E12'], evm['E14']))
    db.close()

    assert not failures, failures




def test_boundary_cases():
    db = new_db()
    db.execute("INSERT INTO c_member (medicaid_id,dob) VALUES ('X','1950-01-01')")
    add_member_months(db, "X", "2023-10", "2024-12")
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id,last_name,first_name,dob) VALUES ('X','Ångström','Ada','1950-01-01')")
    db.execute("INSERT INTO raw_IMMUNIZ (last_name,first_name,birth_date,admin_date,cvx_code) VALUES ('A\u030Angstro\u0308m','Ada','1950-01-01','2024-02-29','150')")
    db.execute("INSERT INTO raw_IMMUNIZ (member_medicaid_id,admin_date,cvx_code,_drop) VALUES ('X','2024-02-31','150','2024-03')")
    db.execute("INSERT INTO c_claim (src,ver,medicaid_id) VALUES ('B','bad','X')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id,clm_line_from_dt,clm_line_hcpcs_cd,clm_adjsmt_type_cd,_drop) "
               "VALUES ('bad','2024-02-31','GWEM213','0','2024-03')")
    for n in range(412):
        mid = "Y" if n == 411 else "X"
        db.execute("INSERT INTO raw_CHART_REVIEW (measure,measure_year,sample_seq,member_medicaid_id) VALUES ('GW-DEP','2024',?,?)", (n, mid))
    add_member_months(db, "Y", "2024-01", "2024-12")
    for ver, ccn, dx in [('1', '360001', 'J441'), ('2', '360002', 'I509')]:
        db.execute("INSERT INTO c_claim (src,ver,medicaid_id,type_cd,from_dt,ccn,pdx) VALUES ('A',?,'X','60','2024-05-01',?,?)", (ver, ccn, dx))
        db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id,clm_admsn_src_cd) VALUES (?,'1')", (ver,))
        db.execute("INSERT INTO a_stay (member,kind,admit,discharge,facilities,status) VALUES ('X','IP','2024-05-01','2024-05-04',?,'01')", (ccn,))
    res, _ = score(db)
    assert res['GW-DEP', 'hybrid', '2024']['denominator'] == 2
    assert [res[m, 'claims', '2024']['numerator'] for m in ('GW-PQI05', 'GW-PQI08')] == [1, 1]
    assert not db.execute("SELECT 1 FROM m_lines WHERE ver = 'bad'").fetchone()
    assert db.execute("SELECT member, day FROM m_imm").fetchall() == [('X', '2024-02-29')]
    runner = gw_run.Run.__new__(gw_run.Run)
    runner.db, runner.time = db, lambda *args: None
    runner.checks = {f: [c for c in gw_run.rows("checks.csv") if c["feed"] == f] for f in ("CCLF5", "IMMUNIZ")}
    db.execute("CREATE TABLE IF NOT EXISTS holds(feed, d, file, line, rule, code, reason, level)")
    runner.gate("2024-03", [(f, None, None) for f in runner.checks])
    assert db.execute("SELECT count(*) FROM holds WHERE code='HOLD-BAD-DATE' AND reason <> ''").fetchone()[0] == 2
    db.close()


def test_line_and_hospice_dates():
    db = new_db()
    db.execute("INSERT INTO c_mbi VALUES ('B1','M')")
    db.execute("INSERT INTO a_stay(member,kind,admit,discharge,status) VALUES "
               "('M','IP','2024-03-01','2024-03-05','01'),('H','HOSPICE','06/01/2024','09/15/2024','01')")
    for drop, adj, dates in [('2024-03', '0', ['2024-03-08', '2024-03-20']), ('2024-04', '1', ['03/08/2024'])]:
        for day in dates:
            db.execute("""INSERT INTO raw_CCLF5(cur_clm_uniq_id,bene_mbi_id,clm_type_cd,clm_from_dt,
                clm_thru_dt,rndrg_prvdr_npi_num,clm_line_from_dt,clm_line_hcpcs_cd,clm_adjsmt_type_cd,
                clm_line_cvrd_pd_amt,_drop) VALUES (?, 'B1','71',?,?,'1111111111',?,'GWEM213',?,'100',?)""",
                       ('CLM20' + adj, day, day, day, adj, drop))
        run_conform_steps(db, ['versions_b', 'touched', 'claim'], drop)
    res, _ = score(db)
    assert db.execute("SELECT day FROM m_lines").fetchall() == [('2024-03-20',)]
    assert [res[m, 'claims', '2024']['numerator'] for m in ('GW-FUP7','GW-FUP30')] == [0, 1]
    assert db.execute("SELECT year FROM m_hospice").fetchall() == [('2024',)]
    db.close()


def test_invalid_evidence():
    db = new_db()
    db.execute("INSERT INTO raw_MCD_ROSTER(medicaid_id,last_name,first_name,dob) VALUES ('M','Lee','Sam','1950-01-02')")
    add_member_months(db, 'M', '2023-10', '2024-03')
    for dob in ('1950-01-02 or 1951-02-03', '1950-01-020', '19500230'):
        db.execute("""INSERT INTO raw_IMMUNIZ(last_name,first_name,birth_date,admin_date,cvx_code,_drop)
                      VALUES ('Lee','Sam',?,'2023-11-01','150','2024-03')""", (dob,))
    for i in range(1, 413):
        mid = 'M%03d' % i
        add_member_months(db, mid, '2024-01', '2024-12')
        db.execute("""INSERT INTO raw_CHART_REVIEW(measure,measure_year,sample_seq,member_medicaid_id,chart_finding,_drop)
                      VALUES ('GW-DEP','2024',?,?,?,'2024-03')""",
                   (str(i), mid, 'screening found' if i == 411 else '',))
    bad = (None, '', 'missing', '0', '-1', '4x', '0001', '9223372036854775808')
    for seq in bad:
        db.execute("UPDATE raw_CHART_REVIEW SET sample_seq=? WHERE member_medicaid_id='M412'", (seq,))
        res, _ = score(db)
        hybrid = res['GW-DEP', 'hybrid', '2024']
        assert (hybrid['numerator'], hybrid['denominator']) == (1, 411)
        assert not db.execute("SELECT 1 FROM m_chart WHERE member='M412'").fetchone()
        assert res['GW-FLU', 'claims + registry', '2024']['numerator'] == 0
    runner = gw_run.Run.__new__(gw_run.Run)
    runner.db, runner.time = db, lambda *args: None
    runner.checks = {f: [r for r in gw_run.rows('checks.csv') if r['feed'] == f] for f in ('IMMUNIZ','CHART_REVIEW')}
    runner.gate("2024-03", [(f, None, None) for f in runner.checks])
    assert dict(db.execute("SELECT check_id,count(*) FROM holds WHERE reason <> '' GROUP BY check_id")) == {'K18': 1, 'K19': 3}
    for dob in ('1950-01-02', '1/2/1950', '19500102'):
        assert gw_run.registry_dob(dob) == '1950-01-02'
    db.close()


def test_stays_and_coverage():
    from score import acute_episodes
    db = new_db()
    db.executescript("""
        CREATE TABLE k_members(member_id,medicaid_id,death_date);
        INSERT INTO k_members VALUES ('A','M',''), ('B','N','');
        CREATE TABLE k_claims(member_id,"from",code,type);
        CREATE TABLE k_measure_events(member_id,event,day,channel);
        CREATE TABLE k_member_month(member_id,month,age,in_hospice);
        INSERT INTO k_member_month VALUES ('B','2024-06','74','0');
        CREATE TABLE k_discharges(member_id,episode_id,admit_date,discharge_date,discharge_status,pqi,readmit_30d,readmit_index);
        INSERT INTO k_discharges VALUES ('A','E','2024-06-01','2024-06-20','30','08','1','1');
        INSERT INTO c_member(medicaid_id,dob) VALUES ('M','1950-01-01'), ('N','1950-01-01');
        INSERT INTO c_member_month VALUES ('N','2024-06');
    """)
    spans = [('01','10','01'), ('05','07','01'), ('09','20','30')]
    truth = []
    for i, (start, end, status) in enumerate(spans):
        a, b = '2024-06-' + start, '2024-06-' + end
        truth.append({'kind':'IP', 'from':a, 'thru':b, 'part':1, 'status':status})
        v = str(i)
        db.execute("""INSERT INTO c_claim(chain,src,ver,medicaid_id,type_cd,from_dt,thru_dt,ccn,status,pdx,paid,ed,obs)
                      VALUES (?,'A',?,'M','60',?,?,?,?,'I509',100,0,0)""", (v,v,a,b,'36000'+v,status))
        db.execute("INSERT INTO c_ver(src,chain,ver,medicaid_id) VALUES ('A',?,?,'M')", (v,v))
        db.execute("INSERT INTO touched VALUES (?)", (v,))
        db.execute("INSERT INTO raw_CCLF1(cur_clm_uniq_id,clm_admsn_src_cd) VALUES (?,'1')", (v,))
    assert acute_episodes(reversed(truth)) == [truth]
    for code, dx in [('05','J441'), ('08','I509')]:
        db.execute("UPDATE c_claim SET pdx=?", (dx,))
        db.execute("UPDATE k_discharges SET pqi=?", (code,))
        for owner, key in [('N','B'), ('M','A')]:
            db.execute("UPDATE c_member_month SET member=?", (owner,))
            db.execute("UPDATE k_member_month SET member_id=?", (key,))
            for status in ('30','01'):
                db.execute("UPDATE c_claim SET status=? WHERE ver='2'", (status,))
                db.execute("UPDATE k_discharges SET discharge_status=?, readmit_30d='0'", (status,))
                run_analytic_mem(db, {})
                assert db.execute("SELECT admit,discharge,status FROM a_stay").fetchall() == [('2024-06-01','2024-06-20',status)]
                results = gw_run.measures(db, True)
                for side in ('answer','pipeline'):
                    r = {v['measure']:v for v in results if v['side']==side and v['year']=='2024' and v['variant']=='claims'}
                    assert r['GW-PQI'+code]['numerator'] == int(owner == 'M')
                    for m in ('GW-FUP7','GW-FUP30','GW-RET30'):
                        assert (r[m]['denominator'], r[m]['numerator'], r[m]['excluded']) == (int(status=='01'),0,0)
    db.close()


if __name__ == "__main__":
    test_cases()
    test_boundary_cases()
    test_line_and_hospice_dates()
    test_invalid_evidence()
    test_stays_and_coverage()
