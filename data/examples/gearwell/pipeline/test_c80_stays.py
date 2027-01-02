"""C80 M1, M2 and M7 (Fork B: a_stay_claim bridge + terminal-status-last FUP ordering).

Regression cases and paired controls from Discussions/2026-12-31-c80-cross-measure-antigravity-derpy.cases.csv,
plus bridge lifecycle, legacy fallback and answer-side symmetry checks.

Run: python3 test_c80_stays.py
"""
import datetime as dt
import unittest

from test_c80_round3 import make_prod_db, run_analytic_mem, score_db
from test_measures import months


def _frac_ex(row):
    return f"{row['numerator']}/{row['denominator']}(ex={row['excluded']})"


class C80StaysTests(unittest.TestCase):
    # ------------------------------------------------------------------
    # M1: m_disch same-day separate stays at the same hospital
    # ------------------------------------------------------------------
    def _eval_m1(self, v1, v2, pdx1, pdx2, src1, src2, dx1_extra=None, dx2_extra=None, gap_days=0):
        db = make_prod_db()
        self.addCleanup(db.close)
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1960-01-01', '')")
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("M1", "2024-01", "2024-12"))
        db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES ('360001','HOSP','2024-01')")
        d2_from = (dt.date(2024, 5, 1) + dt.timedelta(days=gap_days)).isoformat()
        d2_thru = (dt.date(2024, 5, 4) + dt.timedelta(days=gap_days)).isoformat()
        db.execute(
            "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES "
            "('C1','A',?,'','M1','60','2024-05-01','2024-05-01','360001','01',?,1000,0,0),"
            "('C2','A',?,'','M1','60',?,?,'360001','01',?,2000,0,0)",
            (v1, pdx1, v2, d2_from, d2_thru, pdx2),
        )
        db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES (?,?), (?,?)", (v1, src1, v2, src2))
        db.execute("INSERT INTO c_dx (ver, dx) VALUES (?,?), (?,?)", (v1, pdx1, v2, pdx2))
        if dx1_extra:
            db.execute("INSERT INTO c_dx (ver, dx) VALUES (?,?)", (v1, dx1_extra))
        if dx2_extra:
            db.execute("INSERT INTO c_dx (ver, dx) VALUES (?,?)", (v2, dx2_extra))
        db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1',?,'M1'), ('A','C2',?,'M1')", (v1, v2))
        db.execute("INSERT INTO touched VALUES ('C1'), ('C2')")
        run_analytic_mem(db, {"360001": "HOSP"})
        n_stays = db.execute("SELECT count(*) FROM a_stay WHERE kind='IP'").fetchone()[0]
        rm, _ = score_db(db)
        return f"stays={n_stays} PQI08={rm['GW-PQI08','claims','2024']['numerator']} PQI05={rm['GW-PQI05','claims','2024']['numerator']}"

    def test_m1_same_day_stays_isolated(self):
        cases = [
            ("M1a_pqi08_double_count", "V1", "V2", "I509", "R079", "1", "1", None, None, 0, "stays=2 PQI08=1 PQI05=0"),
            ("M1b_pqi08_erased", "V1", "V2", "R079", "I509", "1", "1", None, None, 0, "stays=2 PQI08=1 PQI05=0"),
            ("M1c_pqi08_ver_order_flip", "V2", "V1", "R079", "I509", "1", "1", None, None, 0, "stays=2 PQI08=1 PQI05=0"),
            ("M1d_pqi08_admit_src_erased", "V1", "V2", "I509", "I509", "4", "1", None, None, 0, "stays=2 PQI08=1 PQI05=0"),
            ("M1e_pqi08_admit_src_double", "V1", "V2", "I509", "I509", "1", "4", None, None, 0, "stays=2 PQI08=1 PQI05=0"),
            ("M1f_pqi05_double_count", "V1", "V2", "J441", "R079", "1", "1", None, None, 0, "stays=2 PQI08=0 PQI05=1"),
            ("M1g_pqi05_excl_leaks_to_clean", "V1", "V2", "J441", "J441", "1", "1", "E840", None, 0, "stays=2 PQI08=0 PQI05=1"),
            ("M1h_pqi05_clean_hides_excl", "V1", "V2", "J441", "J441", "1", "1", None, "E840", 0, "stays=2 PQI08=0 PQI05=1"),
            ("M1i_ctrl_next_day_hf_nonhf", "V1", "V2", "I509", "R079", "1", "1", None, None, 1, "stays=2 PQI08=1 PQI05=0"),
            ("M1j_ctrl_next_day_copd_cf", "V1", "V2", "J441", "J441", "1", "1", "E840", None, 1, "stays=2 PQI08=0 PQI05=1"),
        ]
        for cid, v1, v2, p1, p2, s1, s2, dx1, dx2, gap, want in cases:
            with self.subTest(case=cid):
                self.assertEqual(self._eval_m1(v1, v2, p1, p2, s1, s2, dx1, dx2, gap), want)

    # ------------------------------------------------------------------
    # M2: GW-PQI05 multi-claim stays isolated from separate 0-day returns
    # ------------------------------------------------------------------
    def _eval_m2(self, claims, dxs):
        db = make_prod_db()
        self.addCleanup(db.close)
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1960-01-01', '')")
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("M1", "2024-01", "2024-12"))
        db.execute(
            "INSERT INTO raw_FAC_ROSTER (ccn, facility_type, _drop) VALUES "
            "('360001','HOSP','2024-01'), ('360002','HOSP','2024-01'), ('360003','HOSP','2024-01')"
        )
        for ch, ver, d0, d1, ccn, st, pdx, src in claims:
            db.execute(
                "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) "
                "VALUES (?,'A',?,'','M1','60',?,?,?,?,?,1000,0,0)",
                (ch, ver, d0, d1, ccn, st, pdx),
            )
            db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES (?,?)", (ver, src))
            db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A',?,?,'M1')", (ch, ver))
            db.execute("INSERT INTO touched VALUES (?)", (ch,))
        db.executemany("INSERT INTO c_dx (ver, dx) VALUES (?,?)", dxs)
        run_analytic_mem(db, {"360001": "HOSP", "360002": "HOSP", "360003": "HOSP"})
        n_stays = db.execute("SELECT count(*) FROM a_stay WHERE kind='IP'").fetchone()[0]
        rm, _ = score_db(db)
        return f"stays={n_stays} PQI05={rm['GW-PQI05','claims','2024']['numerator']}"

    def test_m2_pqi05_multiclaim_0day_isolated(self):
        cases = [
            ("M2a_transfer_0day_same_dest", [
                ("C1", "V1", "2024-05-01", "2024-05-03", "360001", "02", "J441", "1"),
                ("C2", "V2", "2024-05-03", "2024-05-05", "360002", "01", "J441", "4"),
                ("C3", "V3", "2024-05-05", "2024-05-05", "360002", "01", "R079", "1"),
            ], [("V1", "J441"), ("V2", "J441"), ("V3", "R079"), ("V3", "Q330")], "stays=2 PQI05=1"),
            ("M2b_transfer_0day_origin_hosp", [
                ("C1", "V1", "2024-05-01", "2024-05-03", "360001", "02", "J441", "1"),
                ("C2", "V2", "2024-05-03", "2024-05-05", "360002", "01", "J441", "4"),
                ("C3", "V3", "2024-05-05", "2024-05-05", "360001", "01", "R079", "1"),
            ], [("V1", "J441"), ("V2", "J441"), ("V3", "R079"), ("V3", "E840")], "stays=2 PQI05=1"),
            ("M2c_interim_0day_same_hosp", [
                ("C1", "V1", "2024-05-01", "2024-05-15", "360001", "30", "J441", "1"),
                ("C2", "V2", "2024-05-16", "2024-05-20", "360001", "01", "J441", "1"),
                ("C3", "V3", "2024-05-20", "2024-05-20", "360001", "01", "R079", "1"),
            ], [("V1", "J441"), ("V2", "J441"), ("V3", "R079"), ("V3", "E840")], "stays=2 PQI05=1"),
            ("M2d_ctrl_0day_other_hosp", [
                ("C1", "V1", "2024-05-01", "2024-05-03", "360001", "02", "J441", "1"),
                ("C2", "V2", "2024-05-03", "2024-05-05", "360002", "01", "J441", "4"),
                ("C3", "V3", "2024-05-05", "2024-05-05", "360003", "01", "R079", "1"),
            ], [("V1", "J441"), ("V2", "J441"), ("V3", "R079"), ("V3", "Q330")], "stays=2 PQI05=1"),
            ("M2e_ctrl_true_leg2_cf", [
                ("C1", "V1", "2024-05-01", "2024-05-03", "360001", "02", "J441", "1"),
                ("C2", "V2", "2024-05-03", "2024-05-05", "360002", "01", "J441", "4"),
            ], [("V1", "J441"), ("V2", "J441"), ("V2", "E840")], "stays=1 PQI05=0"),
        ]
        for cid, claims, dxs, want in cases:
            with self.subTest(case=cid):
                self.assertEqual(self._eval_m2(claims, dxs), want)

    # ------------------------------------------------------------------
    # M7: GW-FUP7 / GW-FUP30 same-day 0-day stay ordering (terminal last,
    #     interchangeable home deduped, ambiguous mixed non-terminal held)
    # ------------------------------------------------------------------
    def _eval_m7(self, stay_rows, visit_day, death=""):
        db = make_prod_db()
        self.addCleanup(db.close)
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1', '1960-01-01', ?)", (death,))
        for d0, d1, ccn, st in stay_rows:
            db.execute(
                "INSERT INTO a_stay (member, kind, admit, discharge, facilities, claims, transfers, status, paid, via_ed) "
                "VALUES ('M1','IP',?,?,?,1,0,?,1000,0)",
                (d0, d1, ccn, st),
            )
        if visit_day:
            visits = [visit_day] if isinstance(visit_day, str) else list(visit_day)
            for i, vday in enumerate(visits, 1):
                ver = f"VB{i}"
                db.execute("INSERT INTO c_claim (src, ver, mbi, medicaid_id, from_dt) VALUES ('B',?,'','M1',?)", (ver, vday))
                db.execute(
                    "INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd) "
                    "VALUES (?,?,'GWEM213','0')",
                    (ver, vday),
                )
        rm, ev = score_db(db)
        return (
            f"FUP7={_frac_ex(rm['GW-FUP7','claims','2024'])} "
            f"FUP30={_frac_ex(rm['GW-FUP30','claims','2024'])} "
            f"FUP30_23={_frac_ex(rm['GW-FUP30','2023 code list','2024'])} "
            f"E18={ev.get('E18', 0)} E24={ev.get('E24', -1)}"
        )

    def test_m7_fup_same_day_ordering(self):
        cases = [
            ("M7a_two_0day_stays_mutual_self_excl", [
                ("2024-05-01", "2024-05-01", "360001", "01"),
                ("2024-05-01", "2024-05-01", "360002", "01"),
            ], "2024-05-04", "", "FUP7=1/1(ex=1) FUP30=1/1(ex=1) FUP30_23=1/1(ex=1) E18=0 E24=0"),
            ("M7a_rev_two_0day_stays_mutual_self_excl", [
                ("2024-05-01", "2024-05-01", "360002", "01"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=1/1(ex=1) FUP30=1/1(ex=1) FUP30_23=1/1(ex=1) E18=0 E24=0"),
            ("M7b_ctrl_0day_death_first_order_fup", [
                ("2024-05-01", "2024-05-01", "360002", "20"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=0/0(ex=1) FUP30=0/0(ex=1) FUP30_23=0/0(ex=1) E18=0 E24=0"),
            ("M7b_ctrl_0day_death_second_order_fup", [
                ("2024-05-01", "2024-05-01", "360001", "01"),
                ("2024-05-01", "2024-05-01", "360002", "20"),
            ], "2024-05-04", "", "FUP7=0/0(ex=1) FUP30=0/0(ex=1) FUP30_23=0/0(ex=1) E18=0 E24=0"),
            ("M7c_ctrl_multiday_then_0day_return", [
                ("2024-05-01", "2024-05-05", "360001", "01"),
                ("2024-05-05", "2024-05-05", "360002", "01"),
            ], "2024-05-08", "", "FUP7=1/1(ex=1) FUP30=1/1(ex=1) FUP30_23=1/1(ex=1) E18=0 E24=0"),
            ("M7d_ctrl_0day_return_lower_rowid_than_multiday", [
                ("2024-05-05", "2024-05-05", "360002", "01"),
                ("2024-05-01", "2024-05-05", "360001", "01"),
            ], "2024-05-08", "", "FUP7=1/1(ex=1) FUP30=1/1(ex=1) FUP30_23=1/1(ex=1) E18=0 E24=0"),
            ("M7e_ctrl_0day_home01_and_hha06_01_first", [
                ("2024-05-01", "2024-05-01", "360001", "01"),
                ("2024-05-01", "2024-05-01", "360002", "06"),
            ], "2024-05-04", "", "FUP7=1/1(ex=1) FUP30=1/1(ex=1) FUP30_23=1/1(ex=1) E18=0 E24=0"),
            ("M7e_ctrl_0day_home01_and_hha06_06_first", [
                ("2024-05-01", "2024-05-01", "360002", "06"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=1/1(ex=1) FUP30=1/1(ex=1) FUP30_23=1/1(ex=1) E18=0 E24=0"),
            ("M7f_ambig_01_07_01_first_held", [
                ("2024-05-01", "2024-05-01", "360001", "01"),
                ("2024-05-01", "2024-05-01", "360002", "07"),
            ], "2024-05-04", "", "FUP7=0/0(ex=0) FUP30=0/0(ex=0) FUP30_23=0/0(ex=0) E18=0 E24=1"),
            ("M7f_ambig_01_07_07_first_held", [
                ("2024-05-01", "2024-05-01", "360002", "07"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=0/0(ex=0) FUP30=0/0(ex=0) FUP30_23=0/0(ex=0) E18=0 E24=1"),
            ("M7g_ambig_01_03_01_first_held", [
                ("2024-05-01", "2024-05-01", "360001", "01"),
                ("2024-05-01", "2024-05-01", "360002", "03"),
            ], "2024-05-04", "", "FUP7=0/0(ex=0) FUP30=0/0(ex=0) FUP30_23=0/0(ex=0) E18=0 E24=1"),
            ("M7g_ambig_01_03_03_first_held", [
                ("2024-05-01", "2024-05-01", "360002", "03"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=0/0(ex=0) FUP30=0/0(ex=0) FUP30_23=0/0(ex=0) E18=0 E24=1"),
            ("M7h_ambig_01_null_status_held", [
                ("2024-05-01", "2024-05-01", "360002", None),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=0/0(ex=0) FUP30=0/0(ex=0) FUP30_23=0/0(ex=0) E18=0 E24=1"),
            ("M7i_ambig_two_01_and_07_held", [
                ("2024-05-01", "2024-05-01", "360002", "07"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
                ("2024-05-01", "2024-05-01", "360003", "01"),
            ], "2024-05-04", "", "FUP7=0/0(ex=0) FUP30=0/0(ex=0) FUP30_23=0/0(ex=0) E18=0 E24=2"),
            ("M7j_unambig_01_07_and_same_day_death20", [
                ("2024-05-01", "2024-05-01", "360003", "20"),
                ("2024-05-01", "2024-05-01", "360002", "07"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=0/0(ex=1) FUP30=0/0(ex=1) FUP30_23=0/0(ex=1) E18=0 E24=0"),
            ("M7k_window_split_01_07_plus_day9_stay", [
                ("2024-05-01", "2024-05-01", "360002", "07"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
                ("2024-05-10", "2024-05-12", "360003", "01"),
            ], ["2024-05-04", "2024-05-14"], "", "FUP7=1/1(ex=0) FUP30=1/1(ex=1) FUP30_23=1/1(ex=1) E18=0 E24=1"),
            ("M7l_unambig_01_07_plus_day2_death", [
                ("2024-05-01", "2024-05-01", "360002", "07"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "2024-05-03", "FUP7=0/0(ex=1) FUP30=0/0(ex=1) FUP30_23=0/0(ex=1) E18=0 E24=0"),
            ("M7m_predischarge_death_e18_not_double_counted_e24", [
                ("2024-05-01", "2024-05-01", "360002", "07"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "2024-04-30", "FUP7=0/0(ex=0) FUP30=0/0(ex=0) FUP30_23=0/0(ex=0) E18=1 E24=0"),
            ("M7n_ctrl_multiday_01_then_0day_07", [
                ("2024-05-05", "2024-05-05", "360002", "07"),
                ("2024-05-01", "2024-05-05", "360001", "01"),
            ], "2024-05-08", "", "FUP7=0/0(ex=1) FUP30=0/0(ex=1) FUP30_23=0/0(ex=1) E18=0 E24=0"),
            ("M7o_ctrl_multiday_07_then_0day_01", [
                ("2024-05-05", "2024-05-05", "360002", "01"),
                ("2024-05-01", "2024-05-05", "360001", "07"),
            ], "2024-05-08", "", "FUP7=1/1(ex=0) FUP30=1/1(ex=0) FUP30_23=1/1(ex=0) E18=0 E24=0"),
            ("M7p_ctrl_0day_01_then_multiday_07", [
                ("2024-05-01", "2024-05-04", "360002", "07"),
                ("2024-05-01", "2024-05-01", "360001", "01"),
            ], "2024-05-04", "", "FUP7=0/0(ex=1) FUP30=0/0(ex=1) FUP30_23=0/0(ex=1) E18=0 E24=0"),
        ]
        for cid, stays, visit, death, want in cases:
            with self.subTest(case=cid):
                self.assertEqual(self._eval_m7(stays, visit, death), want)

    def test_m7_answer_side_parity(self):
        import run as gw_run
        scenarios = [
            # (label, k_discharges rows [(ep_id, admit, disch, status), ...], visit, want_fup7, want_fup30)
            ("home_01_01_asc", [("EP_A", "2024-05-01", "2024-05-01", "01"), ("EP_Z", "2024-05-01", "2024-05-01", "01")], "2024-05-04", "1/1(ex=1)", "1/1(ex=1)"),
            ("home_01_01_desc", [("EP_Z", "2024-05-01", "2024-05-01", "01"), ("EP_A", "2024-05-01", "2024-05-01", "01")], "2024-05-04", "1/1(ex=1)", "1/1(ex=1)"),
            ("home_01_06_asc", [("K1", "2024-05-01", "2024-05-01", "01"), ("K9", "2024-05-01", "2024-05-01", "06")], "2024-05-04", "1/1(ex=1)", "1/1(ex=1)"),
            ("home_01_06_desc", [("K9", "2024-05-01", "2024-05-01", "01"), ("K1", "2024-05-01", "2024-05-01", "06")], "2024-05-04", "1/1(ex=1)", "1/1(ex=1)"),
            ("death_20_lo_id", [("A0", "2024-05-01", "2024-05-01", "20"), ("Z9", "2024-05-01", "2024-05-01", "01")], "2024-05-04", "0/0(ex=1)", "0/0(ex=1)"),
            ("death_20_hi_id", [("Z9", "2024-05-01", "2024-05-01", "20"), ("A0", "2024-05-01", "2024-05-01", "01")], "2024-05-04", "0/0(ex=1)", "0/0(ex=1)"),
            ("ambig_01_07_01_lo_id", [("A0", "2024-05-01", "2024-05-01", "01"), ("Z9", "2024-05-01", "2024-05-01", "07")], "2024-05-04", "0/0(ex=0)", "0/0(ex=0)"),
            ("ambig_01_07_01_hi_id", [("Z9", "2024-05-01", "2024-05-01", "01"), ("A0", "2024-05-01", "2024-05-01", "07")], "2024-05-04", "0/0(ex=0)", "0/0(ex=0)"),
            ("ambig_01_03_01_lo_id", [("M1", "2024-05-01", "2024-05-01", "01"), ("Q8", "2024-05-01", "2024-05-01", "03")], "2024-05-04", "0/0(ex=0)", "0/0(ex=0)"),
            ("ambig_01_03_01_hi_id", [("Q8", "2024-05-01", "2024-05-01", "01"), ("M1", "2024-05-01", "2024-05-01", "03")], "2024-05-04", "0/0(ex=0)", "0/0(ex=0)"),
            ("unambig_01_07_20_any_ids", [("B2", "2024-05-01", "2024-05-01", "20"), ("A1", "2024-05-01", "2024-05-01", "07"), ("Z9", "2024-05-01", "2024-05-01", "01")], "2024-05-04", "0/0(ex=1)", "0/0(ex=1)"),
            ("multiday_then_0day_desc", [("A1", "2024-05-05", "2024-05-05", "01"), ("Z9", "2024-05-01", "2024-05-05", "01")], "2024-05-08", "1/1(ex=1)", "1/1(ex=1)"),
            ("window_split_01_07_day9", [("Z9", "2024-05-01", "2024-05-01", "01"), ("A1", "2024-05-01", "2024-05-01", "07"), ("M5", "2024-05-10", "2024-05-12", "01")], "2024-05-14", "1/1(ex=0)", "1/1(ex=1)"),
        ]
        for label, ep_rows, visit, want7, want30 in scenarios:
            with self.subTest(case=label):
                db = make_prod_db()
                self.addCleanup(db.close)
                db.execute("CREATE TABLE k_members (member_id, medicaid_id, death_date)")
                db.execute("CREATE TABLE k_member_month (member_id, month, age, in_hospice)")
                db.execute('CREATE TABLE k_claims (member_id, type, "from", code)')
                db.execute("CREATE TABLE k_measure_events (member_id, event, day, channel)")
                db.execute("CREATE TABLE k_discharges (episode_id, member_id, admit_date, discharge_date, discharge_status, pqi, readmit_30d, readmit_index)")
                db.execute("INSERT INTO k_members VALUES ('1','M1','')")
                db.execute("INSERT INTO k_claims VALUES ('1','PB',?,'GWEM213')", (visit,))
                for eid, d0, d1, st in ep_rows:
                    db.execute("INSERT INTO k_discharges VALUES (?,'1',?,?,?,'','0','1')", (eid, d0, d1, st))
                res = {(r["measure"], r["variant"], r["side"], r["year"]): r for r in gw_run.measures(db, True)}
                self.assertEqual(_frac_ex(res["GW-FUP7", "claims", "answer", "2024"]), want7)
                self.assertEqual(_frac_ex(res["GW-FUP30", "claims", "answer", "2024"]), want30)
                self.assertEqual(_frac_ex(res["GW-FUP30", "2023 code list", "answer", "2024"]), want30)

    # ------------------------------------------------------------------
    # Bridge lifecycle: a_stay_claim markers, rebuild hygiene & legacy DB
    # ------------------------------------------------------------------
    def test_bridge_markers_and_incremental_rebuild(self):
        db = make_prod_db()
        self.addCleanup(db.close)
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1','1960-01-01',''), ('M2','1960-01-01','')")
        db.execute(
            "INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES "
            "('C1','A','V1','','M1','60','2024-05-01','2024-05-03','360001','02','J441',1000,0,0),"
            "('C2','A','V2','','M1','60','2024-05-03','2024-05-05','360002','01','J441',1000,0,0),"
            "('C3','A','V3','','M2','60','2024-06-01','2024-06-02','360001','01','I509',1000,0,0)"
        )
        db.execute("INSERT INTO c_ver (src, chain, ver, medicaid_id) VALUES ('A','C1','V1','M1'), ('A','C2','V2','M1'), ('A','C3','V3','M2')")
        db.execute("INSERT INTO touched VALUES ('C1'), ('C2'), ('C3')")
        run_analytic_mem(db, {"360001": "HOSP", "360002": "HOSP"}, "2024-06")
        rows = db.execute("SELECT ver, seq, is_open, is_close, ccn, status FROM a_stay_claim ORDER BY ver").fetchall()
        self.assertEqual(rows, [
            ("V1", 1, 1, 0, "360001", "02"),
            ("V2", 2, 0, 1, "360002", "01"),
            ("V3", 1, 1, 1, "360001", "01"),
        ])
        # Rebuild only M1 after voiding C2; M2's bridge stays intact and M1 has no orphan rows
        db.execute("DELETE FROM c_claim WHERE chain = 'C2'")
        db.execute("DELETE FROM touched")
        db.execute("INSERT INTO touched VALUES ('C2')")
        run_analytic_mem(db, {"360001": "HOSP", "360002": "HOSP"}, "2024-07")
        rows_after = db.execute("SELECT ver, seq, is_open, is_close FROM a_stay_claim ORDER BY ver").fetchall()
        self.assertEqual(rows_after, [("V1", 1, 1, 1), ("V3", 1, 1, 1)])
        orphans = db.execute("SELECT count(*) FROM a_stay_claim WHERE stay_rowid NOT IN (SELECT rowid FROM a_stay)").fetchone()[0]
        self.assertEqual(orphans, 0)

    def test_legacy_db_without_bridge_table_scores(self):
        db = make_prod_db()
        self.addCleanup(db.close)
        db.execute("DROP TABLE IF EXISTS a_stay_claim")
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M1','1960-01-01','')")
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("M1", "2024-01", "2024-12"))
        db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, thru_dt, ccn, status, pdx, paid, ed, obs) VALUES ('C1','A','V1','','M1','60','2024-05-01','2024-05-03','360001','01','I509',1000,0,0)")
        db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1','1')")
        db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, claims, transfers, status, paid, via_ed) VALUES ('M1','IP','2024-05-01','2024-05-03','360001',1,0,'01',1000,0)")
        rm, _ = score_db(db)
        self.assertEqual(rm["GW-PQI08", "claims", "2024"]["numerator"], 1)


if __name__ == "__main__":
    unittest.main()
