"""C80 round 3: synthetic regressions and controls for m_disch CCN normalization and N1-N7.

Each case starts from fresh in-memory tables using the production tables.csv DDL
(preserving PRIMARY KEYs as Run.setup() does) and checks pipeline scores and evidence
counts against hand keys (and score.py for N1).

Run: python3 test_c80_round3.py
"""
import calendar
import datetime as dt
import sqlite3
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import run as gw_run  # noqa: E402
import score as gw_score  # noqa: E402
from test_measures import months  # noqa: E402


def make_prod_db():
    """In-memory SQLite DB with full tables.csv schema (preserving PRIMARY KEYs)."""
    db = sqlite3.connect(":memory:", isolation_level=None)
    for t in gw_run.rows("tables.csv"):
        db.execute("CREATE TABLE %s (%s)" % (t["table"], t["columns"]))
        for i, cols in enumerate(c for c in t["index"].split("|") if c):
            db.execute("CREATE INDEX ix_%s_%d ON %s (%s)" % (t["table"], i, t["table"], cols))
    db.execute("CREATE TABLE months (ym PRIMARY KEY, first, last)")
    for name, fn, n in (
        ("nd", gw_run.nd, 1),
        ("registry_dob", gw_run.registry_dob, 1),
        ("nx", gw_run.nx, 1),
        ("num", gw_run.num, 1),
        ("lpad", gw_run.lpad, 2),
        ("npi_ok", gw_run.npi_ok, 1),
        ("ulower", gw_run.ulower, 1),
    ):
        db.create_function(name, n, fn, deterministic=True)
    gw_run.measures(db, False)
    return db


def seed_months(db, end_year):
    gw_run.Run.months(type("F", (), {"db": db})(), f"{end_year}-12")


def run_conform(db, steps, drop):
    queries = {r["step"]: r["sql"] for r in gw_run.rows("conform.csv")}
    last = calendar.monthrange(int(drop[:4]), int(drop[5:]))[1]
    for step in steps:
        for sql in gw_run.statements(queries[step]):
            db.execute(sql, {"drop": drop, "drop_end": f"{drop}-{last:02d}"})


def run_analytic_mem(db, facilities, drop="2024-12"):
    runner = gw_run.Run.__new__(gw_run.Run)
    runner.db = db
    runner.fac_kind = dict(facilities)
    runner.time = lambda *a: None
    runner.analytic(drop)


def score_db(db):
    res = {(r["measure"], r["variant"], r["year"]): r for r in gw_run.measures(db, False)}
    ev = {r["evidence"]: r["value"] for r in gw_run.measure_evidence(db)}
    return res, ev


def frac(r):
    return f"{r['numerator']}/{r['denominator']}"


def run_all_cases():
    failures = []
    counts = {"bug": 0, "control": 0}

    def check(name, is_control, expected, actual):
        counts["control" if is_control else "bug"] += 1
        if expected != actual:
            failures.append((name, "control" if is_control else "bug", expected, actual))

    # ------------------------------------------------------------------
    # P1: m_disch roster-CCN lpad/trim + same-drop rowid tie-break
    #     (30 codex grid + 6 leading-space + 6 same-drop = 42 cases: 15 bugs, 27 controls)
    # ------------------------------------------------------------------
    def eval_p1(affected, old_ccn, new_ccn, latest_kind, same_drop):
        db = make_prod_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('R1', '1960-01-01', '')")
        d1 = "2023-02" if same_drop else "2023-01"
        first_kind = "PSY" if latest_kind == "HOSP" else "HOSP"
        db.executemany(
            "INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES (?, ?, ?)",
            [(old_ccn, first_kind, d1), (new_ccn, latest_kind, "2023-02")],
        )
        db.execute(
            "INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES "
            "('R1','IP','2024-05-01','2024-05-04','036010','01'),"
            "('R1','IP','2024-05-15','2024-05-18','036010','01')"
        )
        if affected != "both":
            other = "2024-05-15" if affected == "index" else "2024-05-01"
            db.execute("UPDATE a_stay SET facilities='360001' WHERE admit=?", (other,))
            db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2023-02')")
        val = frac(score_db(db)[0]["GW-RET30", "claims", "2024"])
        db.close()
        return val

    pairs = [
        ("036010", "036010", "same_6d"),
        ("36010", "36010", "same_5d"),
        ("36010", "036010", "pad_5_to_6"),
        ("036010", "36010", "unpad_6_to_5"),
        ("036010 ", "036010", "trail_space"),
        (" 036010", "036010", "lead_space"),
    ]
    for affected in ("both", "index", "return"):
        for old_ccn, new_ccn, tag in pairs:
            for latest in ("HOSP", "PSY"):
                hand = "1/2" if latest == "HOSP" else ("0/0" if affected == "both" else "0/1")
                is_ctrl = tag.startswith("same_") or latest == "PSY"
                check(f"P1_{affected}_{tag}_{latest}", is_ctrl, hand, eval_p1(affected, old_ccn, new_ccn, latest, False))
    for affected in ("both", "index", "return"):
        for latest in ("HOSP", "PSY"):
            hand = "1/2" if latest == "HOSP" else ("0/0" if affected == "both" else "0/1")
            check(f"P1_{affected}_same_drop_{latest}", latest == "PSY", hand, eval_p1(affected, "036010", "036010", latest, True))

    # ------------------------------------------------------------------
    # N1: analytic() preserves same-hospital day-0 / day-1 bounce-backs
    #     (4 bugs + 3 controls + 2 hardened edge cases)
    # ------------------------------------------------------------------
    for gap, status1, pdx1, pdx2, label, is_ctrl in [
        (0, "01", "I509", "I509", "N1_same_hosp_day0_home01", False),
        (1, "01", "I509", "I509", "N1_same_hosp_day1_home01", False),
        (1, "06", "I509", "I509", "N1_same_hosp_day1_hha06", False),
        (1, "01", "R079", "I509", "N1_same_hosp_day1_nonhf_then_hf", False),
        (2, "01", "I509", "I509", "N1_ctrl_same_hosp_day2_home01", True),
        (1, "30", "I509", "I509", "N1_ctrl_same_hosp_day1_interim30", True),
        (0, "02", "I509", "I509", "N1_ctrl_same_hosp_day0_transfer02", True),
    ]:
        s1_d0, s1_d1 = dt.date(2024, 5, 1), dt.date(2024, 5, 4)
        s2_d0 = s1_d1 + dt.timedelta(days=gap)
        s2_d1 = s2_d0 + dt.timedelta(days=4)
        is_merged = status1 in ("30", "02")
        ak_stays = [
            {"kind": "IP", "fac": "360001", "from": s1_d0, "thru": s1_d1, "status": status1, "part": 1},
            {"kind": "IP", "fac": "360001", "from": s2_d0, "thru": s2_d1, "status": "01", "part": 2 if is_merged else 1},
        ]
        eps = gw_score.acute_episodes(ak_stays)
        ak_readmit = int(len(eps) == 2 and gw_score.readmitted(eps[1:], s1_d1, {"360001": {"kind": "HOSP"}}))
        if is_merged:
            hand = f"RET30=0/1 FUP7_ex=0 PQI08={int(pdx1 == 'I509')}"
        else:
            hand = f"RET30={ak_readmit}/{len(eps)} FUP7_ex=1 PQI08={int(pdx1 == 'I509') + int(pdx2 == 'I509')}"

        db = make_prod_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1960-01-01', '')")
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("M1", "2024-01", "2024-12"))
        db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
        db.execute(
            "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES "
            "('C1','A','V1','','M1','60',?,?,'360001',?,?,1000,0,0),"
            "('C2','A','V2','','M1','60',?,?,'360001','01',?,1000,0,0)",
            (s1_d0.isoformat(), s1_d1.isoformat(), status1, pdx1, s2_d0.isoformat(), s2_d1.isoformat(), pdx2),
        )
        db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','1')")
        db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','M1'), ('A','C2','V2','M1')")
        db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
        run_analytic_mem(db, {"360001": "HOSP"})
        rm, _ = score_db(db)
        got = f"RET30={frac(rm['GW-RET30','claims','2024'])} FUP7_ex={rm['GW-FUP7','claims','2024']['excluded']} PQI08={rm['GW-PQI08','claims','2024']['numerator']}"
        db.close()
        check(label, is_ctrl, hand, got)

    # Hardened N1: same-day stay home discharge + same-day return stays separate
    db = make_prod_db()
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1960-01-01', '')")
    db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
    db.execute(
        "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES "
        "('C1','A','V1','','M1','60','2024-05-01','2024-05-01','360001','01','I509',1000,0,0),"
        "('C2','A','V2','','M1','60','2024-05-01','2024-05-04','360001','01','I509',1000,0,0)"
    )
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','1')")
    db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','M1'), ('A','C2','V2','M1')")
    db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
    run_analytic_mem(db, {"360001": "HOSP"})
    rm, _ = score_db(db)
    check("N1_same_day_stay_and_same_day_return", False, "1/2", frac(rm["GW-RET30", "claims", "2024"]))
    db.close()

    # Hardened N1: same-day interim '30' + final '01' merges in both insertion orders
    for order_tag, rows_pair in (
        ("30_first", [("C1", "V1", "30"), ("C2", "V2", "01")]),
        ("01_first", [("C1", "V1", "01"), ("C2", "V2", "30")]),
    ):
        db = make_prod_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1960-01-01', '')")
        db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
        for ch, ver, st in rows_pair:
            db.execute(
                "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) "
                "VALUES (?,'A',?,'','M1','60','2024-05-01','2024-05-01','360001',?,'I509',1000,0,0)",
                (ch, ver, st),
            )
            db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A',?,?,'M1')", (ch, ver))
            db.execute("INSERT INTO touched VALUES (?)", (ch,))
        run_analytic_mem(db, {"360001": "HOSP"})
        n_stays = db.execute("SELECT count(*), min(status) FROM a_stay WHERE kind = 'IP'").fetchone()
        db.close()
        check(f"N1_same_day_interim30_tie_{order_tag}", order_tag == "30_first", (1, "01"), n_stays)

    # ------------------------------------------------------------------
    # N2: conform.csv claim version ordering across all sources
    #     (2 bugs + 1 control + 2 hardened edge cases)
    # ------------------------------------------------------------------
    for v1, v2, adj2, st2, pdx2, label, is_ctrl in [
        ("99999", "100000", "1", "01", "I509", "N2_parta_void_99999_to_100000", False),
        ("99999", "100000", "2", "20", "R079", "N2_parta_adj_99999_to_100000", False),
        ("099999", "100000", "1", "01", "I509", "N2_ctrl_parta_void_099999_to_100000", True),
    ]:
        db = make_prod_db()
        seed_months(db, 2024)
        db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1','MBI1','1960-01-01','F','2024-01-01','9999-12-31','2024-04')")
        db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
        db.execute(
            "INSERT INTO raw_CCLF1 (cur_clm_uniq_id, prvdr_oscar_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, "
            "bene_ptnt_stus_cd, prncpl_dgns_cd, clm_pmt_amt, clm_adjsmt_type_cd, clm_cntl_num, clm_org_cntl_num, clm_admsn_src_cd, _drop) VALUES "
            "(?,'360001','MBI1','60','2024-03-01','2024-03-05','01','I509','5000','0','CTL1','','1','2024-03')",
            (v1,),
        )
        run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_a", "touched", "claim"], "2024-03")
        run_analytic_mem(db, {"360001": "HOSP"}, "2024-03")
        db.execute(
            "INSERT INTO raw_CCLF1 (cur_clm_uniq_id, prvdr_oscar_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, "
            "bene_ptnt_stus_cd, prncpl_dgns_cd, clm_pmt_amt, clm_adjsmt_type_cd, clm_cntl_num, clm_org_cntl_num, clm_admsn_src_cd, _drop) VALUES "
            "(?,'360001','MBI1','60','2024-03-01','2024-03-05',?,?,'0',?,'CTL2','CTL1','1','2024-04')",
            (v2, st2, pdx2, adj2),
        )
        run_conform(db, ["versions_a", "touched", "claim"], "2024-04")
        run_analytic_mem(db, {"360001": "HOSP"}, "2024-04")
        rm, _ = score_db(db)
        got = f"PQI08={rm['GW-PQI08','claims','2024']['numerator']} RET30={frac(rm['GW-RET30','claims','2024'])} FUP7={frac(rm['GW-FUP7','claims','2024'])}"
        db.close()
        check(label, is_ctrl, "PQI08=0 RET30=0/0 FUP7=0/0", got)

    # Hardened N2: same-drop mixed zero-padding ('000099' vs '100') and Medicaid src='M' ('99999' vs '100000')
    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1','MBI1','1960-01-01','F','2024-01-01','9999-12-31','2024-03')")
    db.execute(
        "INSERT INTO raw_CCLF1 (cur_clm_uniq_id, prvdr_oscar_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, "
        "bene_ptnt_stus_cd, prncpl_dgns_cd, clm_pmt_amt, clm_adjsmt_type_cd, clm_cntl_num, clm_org_cntl_num, clm_admsn_src_cd, _drop) VALUES "
        "('000099','360001','MBI1','60','2024-03-01','2024-03-05','01','I509','5000','0','CTL1','','1','2024-03'),"
        "('100','360001','MBI1','60','2024-03-01','2024-03-05','01','I509','0','1','CTL2','CTL1','1','2024-03')"
    )
    db.execute(
        "INSERT INTO raw_MCD_CLAIMS (claim_id, line_no, original_claim_id, claim_status, adjustment_type, medicaid_id, claim_category, service_from, service_to, facility_ccn, dx1, paid_amount, _drop) VALUES "
        "('99999','1','','P','0','M1','IP','2024-03-01','2024-03-05','360001','I509','500','2024-03'),"
        "('100000','1','99999','P','1','M1','IP','2024-03-01','2024-03-05','360001','I509','0','2024-03')"
    )
    run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_a", "versions_m", "touched", "claim"], "2024-03")
    n_alive = db.execute("SELECT count(*) FROM c_claim").fetchone()[0]
    db.close()
    check("N2_same_drop_zero_pad_and_medicaid", False, 0, n_alive)

    # ------------------------------------------------------------------
    # N3: conform_drop / reload / analytic stale a_stay.kind & held FAC_ROSTER
    #     (4 bugs + 1 control + 1 reload check)
    # ------------------------------------------------------------------
    for d1_kind, d2_kind, d2_held, hand, label, is_ctrl in [
        (None, "LTCH", None, "PQI08=0 RET30=0/0 FUP7=0/0", "N3_late_fac_roster_missing_to_LTCH", False),
        ("HOSP", "IRF", None, "PQI08=0 RET30=0/0 FUP7=0/0", "N3_fac_roster_HOSP_to_IRF", False),
        ("LTCH", "HOSP", None, "PQI08=1 RET30=0/1 FUP7=0/1", "N3_fac_roster_LTCH_to_HOSP", False),
        ("HOSP", "LTCH", "HOLD-TEST", "PQI08=1 RET30=0/1 FUP7=0/1", "N3_held_fac_roster_row_ignored", False),
        ("HOSP", "HOSP", None, "PQI08=1 RET30=0/1 FUP7=0/1", "N3_ctrl_fac_roster_HOSP_unchanged", True),
    ]:
        db = make_prod_db()
        seed_months(db, 2024)
        runner = gw_run.Run.__new__(gw_run.Run)
        runner.db = db
        runner.fac_kind = {}
        runner.conform = gw_run.rows("conform.csv")
        runner.raw_cols = {
            f: [] for f in ("CCLF1", "CCLF2", "CCLF3", "CCLF4", "CCLF5", "CCLF6", "CCLF8", "CCLF9",
                            "MCD_CLAIMS", "MCD_ROSTER", "FAC_ROSTER", "CMS_RISK", "CAP_820")
        }
        runner.time = lambda *a: None
        db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1','MBI1','1960-01-01','F','2024-01-01','9999-12-31','2024-01')")
        if d1_kind is not None:
            db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360099',?,'2024-01')", (d1_kind,))
        db.execute(
            "INSERT INTO raw_CCLF1 (cur_clm_uniq_id, prvdr_oscar_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, "
            "bene_ptnt_stus_cd, prncpl_dgns_cd, clm_pmt_amt, clm_adjsmt_type_cd, clm_cntl_num, clm_org_cntl_num, clm_admsn_src_cd, _drop) VALUES "
            "('V1','360099','MBI1','60','2024-01-10','2024-01-15','01','I509','5000','0','CTL1','','1','2024-01')"
        )
        runner.conform_drop("2024-01")
        runner.analytic("2024-01")
        db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop, _held) VALUES ('360099',?,'2024-02',?)", (d2_kind, d2_held))
        if d2_held is not None:
            db.execute(
                "INSERT INTO raw_CCLF1 (cur_clm_uniq_id, prvdr_oscar_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, "
                "bene_ptnt_stus_cd, prncpl_dgns_cd, clm_pmt_amt, clm_adjsmt_type_cd, clm_cntl_num, clm_org_cntl_num, clm_admsn_src_cd, _drop) VALUES "
                "('V2','360099','MBI1','60','2024-01-10','2024-01-15','01','I509','5000','2','CTL2','CTL1','1','2024-02')"
            )
        runner.conform_drop("2024-02")
        runner.analytic("2024-02")
        rm, _ = score_db(db)
        got = f"PQI08={rm['GW-PQI08','claims','2024']['numerator']} RET30={frac(rm['GW-RET30','claims','2024'])} FUP7={frac(rm['GW-FUP7','claims','2024'])}"
        db.close()
        check(label, is_ctrl, hand, got)

    # Hardened N3: Run.reload() skips held FAC_ROSTER rows and respects same-drop rowid order
    db = make_prod_db()
    db.executemany(
        "INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop, _held) VALUES (?, ?, ?, ?)",
        [
            ("360099", "PSY", "2024-01", None),
            ("360099", "HOSP", "2024-01", None),
            ("360099", "LTCH", "2024-02", "HOLD-TEST"),
        ],
    )
    runner = gw_run.Run.__new__(gw_run.Run)
    runner.db = db
    runner.raw_cols = {}
    runner.fac_kind = {}
    runner.status = {}
    runner.store = None
    runner.reload()
    fk = runner.fac_kind.get("360099")
    db.close()
    check("N3_reload_ignores_held_and_respects_rowid", False, "HOSP", fk)

    # ------------------------------------------------------------------
    # N4: conform.csv mbi forward + backward directed CCLF9 traversal
    #     (2 bugs + 1 control + 2 hardened edge cases)
    # ------------------------------------------------------------------
    # 4a: roster lags CCLF9 across all measures
    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1','MBI_OLD','1960-01-01','F','2023-10-01','9999-12-31','2024-12')")
    db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES ('MBI_NEW','MBI_OLD','2024-02')")
    db.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, _drop) VALUES ('MBI_NEW','2024-02')")
    db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
    for cid, hcpcs, day in (("B1", "G0439", "2024-03-10"), ("B2", "G0444", "2024-03-10"), ("B3", "G0008", "2024-02-15")):
        db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES (?, 'MBI_NEW','71',?,?,'1111111111',?,?,'0','50','2024-03')", (cid, day, day, day, hcpcs))
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, prvdr_oscar_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, bene_ptnt_stus_cd, prncpl_dgns_cd, clm_pmt_amt, clm_adjsmt_type_cd, clm_cntl_num, clm_org_cntl_num, clm_admsn_src_cd, _drop) VALUES "
               "('A1','360001','MBI_OLD','60','2024-01-01','2024-01-05','01','R079','1000','0','CA1','','1','2024-03'),"
               "('A2','360001','MBI_NEW','60','2024-01-20','2024-01-24','01','I509','1000','0','CA2','','1','2024-03')")
    run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_a", "versions_b", "touched", "claim"], "2024-03")
    run_analytic_mem(db, {"360001": "HOSP"}, "2024-03")
    rm, ev = score_db(db)
    got = f"AWV={frac(rm['GW-AWV','claims','2024'])} DEP={frac(rm['GW-DEP','claims','2024'])} FLU={frac(rm['GW-FLU','claims','2024'])} PQI08={rm['GW-PQI08','claims','2024']['numerator']} RET30={frac(rm['GW-RET30','claims','2024'])} E20={ev['E20']}"
    db.close()
    check("N4_roster_lags_cclf9_all_measures", False, "AWV=1/1 DEP=1/1 FLU=1/1 PQI08=1 RET30=1/2 E20=0", got)

    # 4b: forward conflict isolated strictly to target MBI_NEW
    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('A','MBI_A','1960-01-01','F','2023-10-01','9999-12-31','2024-03'),('B','MBI_B','1960-01-01','F','2023-10-01','9999-12-31','2024-03')")
    db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES ('MBI_NEW','MBI_A','2024-02'),('MBI_NEW','MBI_B','2024-02')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('B1','MBI_A','71','2024-02-15','2024-02-15','1111111111','2024-02-15','G0008','0','50','2024-03'),('B2','MBI_NEW','71','2024-02-16','2024-02-16','1111111111','2024-02-16','G0008','0','50','2024-03')")
    run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_b", "touched", "claim"], "2024-03")
    rm, ev = score_db(db)
    held = sorted(r[0] for r in db.execute("SELECT mbi FROM c_mbi_held"))
    got = f"FLU={frac(rm['GW-FLU','claims','2024'])} E20={ev['E20']} held={','.join(held)}"
    db.close()
    check("N4_forward_conflict_isolated_to_target", False, "FLU=1/2 E20=1 held=MBI_NEW", got)

    # 4c: control backward chain
    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1','MBI_NEW','1960-01-01','F','2023-10-01','9999-12-31','2024-03')")
    db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES ('MBI_NEW','MBI_OLD','2024-02')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES ('B1','MBI_OLD','71','2024-02-15','2024-02-15','1111111111','2024-02-15','G0008','0','50','2024-03')")
    run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_b", "touched", "claim"], "2024-03")
    rm, ev = score_db(db)
    got = f"FLU={frac(rm['GW-FLU','claims','2024'])} E20={ev['E20']}"
    db.close()
    check("N4_ctrl_backward_cclf9_chain", True, "FLU=1/1 E20=0", got)

    # Hardened N4: 2-hop forward with whitespace + 2-hop forward conflict propagation
    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('A',' M0 ','1960-01-01','F','2023-10-01','9999-12-31','2024-03'),('B','MB','1960-01-01','F','2023-10-01','9999-12-31','2024-03')")
    db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num, _drop) VALUES (' M1 ','M0','2024-01'),('M2',' M1 ','2024-02'),('M1','MB','2024-02')")
    run_conform(db, ["member_span", "member", "mbi"], "2024-03")
    held = sorted(r[0] for r in db.execute("SELECT mbi FROM c_mbi_held"))
    mapped = dict(db.execute("SELECT mbi, member FROM c_mbi").fetchall())
    db.close()
    check("N4_two_hop_forward_conflict_and_trim", False, (["M1", "M2"], "A", "B"), (held, mapped.get("M0"), mapped.get("MB")))

    # Hardened N4 (round-2 review): late identity conflict arrival & resolution rekey Part B chains
    # When C initially maps to M1 (A->C in March) so an April C void cancels M1's March A claim,
    # a late May B->C conflict holds C in c_mbi_held; Part B chain keys must fall back to original MBI
    # and rebuild both chains so M1 recovers its $50 claim (GW-FLU 1/2 in both variants). Resolving the
    # conflict in June rekeys C back to M1 so the void applies again (GW-FLU 0/2 in both variants).
    all_steps = [r["step"] for r in gw_run.rows("conform.csv")]
    for mode, is_ctrl in (
        ("early_conflict", True),
        ("late_conflict", False),
        ("late_conflict_with_cclf8", False),
        ("late_conflict_then_resolved", False),
    ):
        db = make_prod_db()
        seed_months(db, 2024)
        db.executemany(
            "INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES (?, ?, '1960-01-01', 'F', '2023-10-01', '9999-12-31', '2024-03')",
            [("M1", "A"), ("M2", "B")],
        )
        db.execute("INSERT INTO raw_CCLF9 (prvs_num, crnt_num, _drop) VALUES ('A', 'C', '2024-03')")
        if mode == "late_conflict_with_cclf8":
            db.execute("INSERT INTO raw_CCLF8 (bene_mbi_id, _drop) VALUES ('C', '2024-03')")
        for month, mbi_val, ver, adj in (("03", "A", "1", "0"), ("04", "C", "2", "1"), ("05", None, None, None)):
            drop = "2024-" + month
            if mbi_val:
                db.execute(
                    "INSERT INTO raw_CCLF5 (clm_type_cd, cur_clm_uniq_id, rndrg_prvdr_npi_num, clm_adjsmt_type_cd, _drop, "
                    "bene_mbi_id, clm_from_dt, clm_thru_dt, clm_line_from_dt, clm_line_num, clm_line_hcpcs_cd, clm_line_cvrd_pd_amt) "
                    "VALUES ('71', ?, '1111111111', ?, ?, ?, '2024-03-01', '2024-03-01', '2024-03-01', '1', 'G0008', '50')",
                    (ver, adj, drop, mbi_val),
                )
            if month == ("03" if mode == "early_conflict" else "05"):
                db.execute("INSERT INTO raw_CCLF9 (prvs_num, crnt_num, _drop) VALUES ('B', 'C', ?)", (drop,))
            run_conform(db, all_steps, drop)
        if mode == "late_conflict_then_resolved":
            # Verify May held state first, then resolve in June so C re-joins M1's chain
            may_held = [r[0] for r in db.execute("SELECT mbi FROM c_mbi_held")]
            may_active = list(db.execute("SELECT mbi, paid FROM c_claim ORDER BY mbi"))
            may_rm, _ = score_db(db)
            may_state = (may_held, may_active, frac(may_rm["GW-FLU", "claims", "2024"]), frac(may_rm["GW-FLU", "claims + registry", "2024"]))
            db.execute("UPDATE raw_CCLF9 SET _held = 'bad link' WHERE prvs_num = 'B' AND crnt_num = 'C'")
            run_conform(db, all_steps, "2024-06")
            held = [r[0] for r in db.execute("SELECT mbi FROM c_mbi_held")]
            active = list(db.execute("SELECT mbi, paid FROM c_claim ORDER BY mbi"))
            rm, _ = score_db(db)
            got = (may_state, (held, active, frac(rm["GW-FLU", "claims", "2024"]), frac(rm["GW-FLU", "claims + registry", "2024"])))
            want = ((["C"], [("A", 50.0)], "1/2", "1/2"), ([], [], "0/2", "0/2"))
        else:
            held = [r[0] for r in db.execute("SELECT mbi FROM c_mbi_held")]
            active = list(db.execute("SELECT mbi, paid FROM c_claim ORDER BY mbi"))
            rm, _ = score_db(db)
            got = (held, active, frac(rm["GW-FLU", "claims", "2024"]), frac(rm["GW-FLU", "claims + registry", "2024"]))
            want = (["C"], [("A", 50.0)], "1/2", "1/2")
        db.close()
        check(f"N4_{mode}_part_b_rekey", is_ctrl, want, got)

    # ------------------------------------------------------------------
    # N5: m_lines includes rndrg_prvdr_npi_num and member MBI match
    #     (2 bugs + 1 hardened edge case)
    # ------------------------------------------------------------------
    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1','MBI1','1955-01-01','F','2023-01-01','9999-12-31','2024-12')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('M1','IP','2024-03-01','2024-03-05','360001','01')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES "
               "('CLM1','1','MBI1','71','2024-03-07','2024-03-20','1111111111','2024-03-07','GWEM213','0','100','2024-03'),"
               "('CLM1','2','MBI1','71','2024-03-07','2024-03-20','2222222222','2024-03-20','GWEM213','0','100','2024-03')")
    run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_b", "touched", "claim"], "2024-03")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES "
               "('CLM2','1','MBI1','71','2024-03-07','2024-03-20','1111111111','2024-03-07','GWEM213','1','-100','2024-04')")
    run_conform(db, ["versions_b", "touched", "claim"], "2024-04")
    rm, _ = score_db(db)
    got = f"FUP7={frac(rm['GW-FUP7','claims','2024'])} FUP30={frac(rm['GW-FUP30','claims','2024'])}"
    db.close()
    check("N5_fup7_voided_npi_resurrected", False, "FUP7=0/1 FUP30=1/1", got)

    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES ('M1','MBI1','1955-01-01','F','2023-01-01','9999-12-31','2024-12')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES "
               "('CLM1','1','MBI1','71','2023-12-30','2024-01-05','1111111111','2023-12-30','G0439','0','100','2024-01'),"
               "('CLM1','2','MBI1','71','2023-12-30','2024-01-05','2222222222','2024-01-05','G0439','0','100','2024-01')")
    run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_b", "touched", "claim"], "2024-01")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES "
               "('CLM2','1','MBI1','71','2023-12-30','2024-01-05','1111111111','2023-12-30','G0439','1','-100','2024-02')")
    run_conform(db, ["versions_b", "touched", "claim"], "2024-02")
    rm, _ = score_db(db)
    got = f"AWV2023={frac(rm['GW-AWV','claims','2023'])} AWV2024={frac(rm['GW-AWV','claims','2024'])}"
    db.close()
    check("N5_awv_year_span_voided_npi", False, "AWV2023=0/1 AWV2024=1/1", got)

    # Hardened N5: NULL NPI does not NULL c.chain, and same cur_clm_uniq_id on another member does not cross-credit
    db = make_prod_db()
    seed_months(db, 2024)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop) VALUES "
               "('M1','MBI1','1955-01-01','F','2023-01-01','9999-12-31','2024-12'),"
               "('M2','MBI2','1955-01-01','F','2023-01-01','9999-12-31','2024-12')")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) VALUES "
               "('SHARED','1','MBI1','71','2024-01-05','2024-01-05',NULL,'2024-01-05','G0439','0','100','2024-01'),"
               "('SHARED','2','MBI2','71','2024-01-05','2024-01-05',NULL,'2023-12-20','G0439','0','100','2024-01')")
    run_conform(db, ["member_span", "member", "mbi", "member_month", "versions_b", "touched", "claim"], "2024-01")
    rm, _ = score_db(db)
    got = f"AWV2023={frac(rm['GW-AWV','claims','2023'])} AWV2024={frac(rm['GW-AWV','claims','2024'])}"
    db.close()
    check("N5_null_npi_and_cross_member_isolation", False, "AWV2023=1/2 AWV2024=1/2", got)

    # ------------------------------------------------------------------
    # N6: GW-PQI05 cross-stay PQI_COPD_EXCL isolation
    #     (1 bug + 1 control + 1 hardened 0-day same-day readmit edge case)
    # ------------------------------------------------------------------
    for kind, hand, is_ctrl in (
        ("same_day_readmit_leak", "PQI05=1", False),
        ("ctrl_in_stay_transfer_excl", "PQI05=0", True),
        ("zero_day_same_day_readmit_single_claim", "PQI05=1", False),
    ):
        db = make_prod_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('P1', '1969-01-01', '')")
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("P1", "2024-01", "2024-12"))
        if kind == "same_day_readmit_leak":
            db.execute(
                "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES "
                "('C1','A','V1','','P1','60','2024-05-01','2024-05-03','360001','02','J441',1000,0,0),"
                "('C2','A','V2','','P1','60','2024-05-03','2024-05-05','360002','01','J441',1000,0,0),"
                "('C3','A','V3','','P1','60','2024-05-05','2024-05-08','360001','01','R079',1000,0,0)"
            )
            db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','4'), ('V3','1')")
            db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V1','J441'), ('V2','J441'), ('V3','R079'), ('V3','Q330')")
            db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','P1'), ('A','C2','V2','P1'), ('A','C3','V3','P1')")
            db.execute("INSERT INTO touched VALUES ('C1'), ('C2'), ('C3')")
        elif kind == "ctrl_in_stay_transfer_excl":
            db.execute(
                "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES "
                "('C1','A','V1','','P1','60','2024-05-01','2024-05-03','360001','02','J441',1000,0,0),"
                "('C2','A','V2','','P1','60','2024-05-03','2024-05-05','360002','01','J441',1000,0,0)"
            )
            db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','4')")
            db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V1','J441'), ('V2','J441'), ('V2','E840')")
            db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','P1'), ('A','C2','V2','P1')")
            db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
        elif kind == "zero_day_same_day_readmit_single_claim":
            db.execute(
                "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES "
                "('C1','A','V1','','P1','60','2024-05-01','2024-05-05','360001','01','J441',1000,0,0),"
                "('C2','A','V2','','P1','60','2024-05-05','2024-05-05','360001','01','R079',1000,0,0)"
            )
            db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1'), ('V2','1')")
            db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V1','J441'), ('V2','R079'), ('V2','Q330')")
            db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','P1'), ('A','C2','V2','P1')")
            db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
        run_analytic_mem(db, {"360001": "HOSP", "360002": "HOSP"})
        rm, _ = score_db(db)
        got = f"PQI05={rm['GW-PQI05','claims','2024']['numerator']}"
        db.close()
        check(f"N6_{kind}", is_ctrl, hand, got)

    # ------------------------------------------------------------------
    # N7a/b: m_chart trimmed fallback ID & order-invariant same-drop conflicts
    #        (6 bugs)
    # ------------------------------------------------------------------
    for kind, hand in (
        ("padded_id_single", "DEP=1/1 E11=1 E12=0 E16=0 E19=0"),
        ("padded_id_resend", "DEP=1/1 E11=1 E12=0 E16=0 E19=0"),
        ("same_drop_date_ab", "DEP=0/1 E11=1 E12=0 E16=1 E19=0"),
        ("same_drop_date_ba", "DEP=0/1 E11=1 E12=0 E16=1 E19=0"),
        ("same_drop_null_ab", "DEP=0/1 E11=1 E12=0 E16=1 E19=0"),
        ("same_drop_null_ba", "DEP=0/1 E11=1 E12=0 E16=1 E19=0"),
    ):
        db = make_prod_db()
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1950-01-01', '')")
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("M1", "2024-01", "2024-12"))
        if kind == "padded_id_single":
            db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, _drop, _file, _line) VALUES ('GW-DEP','2024','1',' M1 ','screening found','2025-05','a.csv',2)")
        elif kind == "padded_id_resend":
            db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, _drop, _file, _line) VALUES "
                       "('GW-DEP','2024','1','M1','no screening found','2025-04','a.csv',2),"
                       "('GW-DEP','2024','1',' M1 ','screening found','2025-05','b.csv',2)")
        elif kind == "same_drop_date_ab":
            db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, evidence_date, _drop, _file, _line) VALUES "
                       "('GW-DEP','2024','1','M1','screening found','2023-12-31','2025-05','a.csv',2),"
                       "('GW-DEP','2024','1','M1','screening found','2024-06-15','2025-05','b.csv',2)")
        elif kind == "same_drop_date_ba":
            db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, evidence_date, _drop, _file, _line) VALUES "
                       "('GW-DEP','2024','1','M1','screening found','2023-12-31','2025-05','b.csv',2),"
                       "('GW-DEP','2024','1','M1','screening found','2024-06-15','2025-05','a.csv',2)")
        elif kind == "same_drop_null_ab":
            db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, _drop, _file, _line) VALUES "
                       "('GW-DEP','2024','1','M1',NULL,'2025-05','a.csv',2),"
                       "('GW-DEP','2024','1','M1','screening found','2025-05','b.csv',2)")
        elif kind == "same_drop_null_ba":
            db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, _drop, _file, _line) VALUES "
                       "('GW-DEP','2024','1','M1',NULL,'2025-05','b.csv',2),"
                       "('GW-DEP','2024','1','M1','screening found','2025-05','a.csv',2)")
        rm, ev = score_db(db)
        got = f"DEP={frac(rm['GW-DEP','hybrid','2024'])} E11={ev['E11']} E12={ev['E12']} E16={ev['E16']} E19={ev['E19']}"
        db.close()
        check(f"N7_{kind}", False, hand, got)

    # ------------------------------------------------------------------
    # N7c: m_names authoritative DOB from c_member (drops superseded typo DOBs,
    #      preserves legitimate historical name changes)
    #      (2 bugs + 1 control)
    # ------------------------------------------------------------------
    for kind, hand, is_ctrl in (
        ("collides_m2", "FLU=1/2 E06=1 E07=0 E15=0", False),
        ("false_credit_m1", "FLU=0/1 E06=0 E07=1 E15=0", False),
        ("ctrl_historical_name_change", "FLU=1/1 E06=1 E07=0 E15=0", True),
    ):
        db = make_prod_db()
        seed_months(db, 2024)
        if kind in ("collides_m2", "false_credit_m1"):
            db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, last_name, first_name, dob, sex, eligibility_start, eligibility_end, _drop) VALUES "
                       "('M1','MBI1','Smith','Pat','1990-01-01','F','2023-10-01','9999-12-31','2023-11'),"
                       "('M1','MBI1','Smith','Pat','1960-01-01','F','2023-10-01','9999-12-31','2024-03')")
            if kind == "collides_m2":
                db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, last_name, first_name, dob, sex, eligibility_start, eligibility_end, _drop) VALUES "
                           "('M2','MBI2','Smith','Pat','1990-01-01','F','2023-10-01','9999-12-31','2024-03')")
            run_conform(db, ["member_span", "member", "mbi", "member_month"], "2024-03")
            db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, cvx_code, admin_date) VALUES "
                       "('IR1','','','Smith','Pat','1990-01-01','150','2023-11-15')")
        else:
            db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, last_name, first_name, dob, sex, eligibility_start, eligibility_end, _drop) VALUES "
                       "('M1','MBI1','Cog','Pip','1960-01-01','F','2023-10-01','9999-12-31','2023-11'),"
                       "('M1','MBI1','Cogsworth','Pip','1960-01-01','F','2023-10-01','9999-12-31','2024-03')")
            run_conform(db, ["member_span", "member", "mbi", "member_month"], "2024-03")
            db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, cvx_code, admin_date) VALUES "
                       "('IR1','','','Cog','Pip','1960-01-01','150','2023-11-15')")
        rm, ev = score_db(db)
        got = f"FLU={frac(rm['GW-FLU','claims + registry','2024'])} E06={ev['E06']} E07={ev['E07']} E15={ev['E15']}"
        db.close()
        check(f"N7c_{kind}", is_ctrl, hand, got)

    return counts, failures


class C80Round3Test(unittest.TestCase):
    def test_c80_round3_all_cases_and_controls(self):
        counts, failures = run_all_cases()
        self.assertGreaterEqual(counts["bug"], 38)
        self.assertGreaterEqual(counts["control"], 35)
        self.assertEqual(
            failures,
            [],
            f"{len(failures)}/{counts['bug'] + counts['control']} cases failed: "
            + "; ".join(f"{n} ({k}): want {w!r}, got {g!r}" for n, k, w, g in failures[:10]),
        )


def test_cases():
    counts, failures = run_all_cases()
    total = counts["bug"] + counts["control"]
    if failures:
        for n, k, w, g in failures:
            print(f"FAIL {n} [{k}]: want {w!r}, got {g!r}")
        raise SystemExit(f"{len(failures)}/{total} C80 round 3 cases failed ({counts['bug']} bugs, {counts['control']} controls)")
    print(f"OK   {total}/{total} C80 round 3 cases passed ({counts['bug']} bug regressions, {counts['control']} controls)")


if __name__ == "__main__":
    test_cases()
