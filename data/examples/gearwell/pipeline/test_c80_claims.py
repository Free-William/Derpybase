"""C80 M3, M5, M6 and M8 from Antigravity DERPY's cross-measure panel."""
import unittest

from test_c80_round3 import make_prod_db, run_analytic_mem, run_conform, score_db, seed_months


class Claims(unittest.TestCase):
    def setUp(self):
        db = self.db = make_prod_db()
        self.addCleanup(db.close)
        seed_months(db, 2024)
        db.execute("""INSERT INTO raw_MCD_ROSTER
            (medicaid_id, mbi, dob, sex, eligibility_start, eligibility_end, _drop)
            VALUES ('M','MB','1950-01-01','F','2022-01-01','9999-12-31','2024-03')""")
        run_conform(db, ['member_span', 'member', 'mbi', 'member_month'], '2024-03')

    def institutional(self, kind, mbi, end):
        db = self.db
        db.execute("""INSERT INTO raw_CCLF1
            (cur_clm_uniq_id, prvdr_oscar_num, bene_mbi_id, clm_type_cd, clm_from_dt,
             clm_thru_dt, bene_ptnt_stus_cd, clm_adjsmt_type_cd, clm_cntl_num, _drop)
            VALUES ('V','360001',?,?,'2022-06-01',?,'30','0','C','2022-06')""", (mbi, kind, end))
        run_conform(db, ['versions_a', 'touched', 'claim'], '2022-06')
        run_analytic_mem(db, {'360001': 'HOSP'}, '2022-06')

    def test_hospice(self):
        self.institutional('50', 'MB', '9999-12-31')
        results, _ = score_db(self.db)
        for measure in ('GW-AWV', 'GW-DEP'):
            self.assertEqual([results[measure, 'claims', str(y)]['excluded']
                              for y in range(2022, 2025)], [1, 1, 1])

    def test_blank_end(self):
        self.institutional('50', 'MB', '')
        self.assertEqual(self.db.execute('SELECT discharge FROM a_stay').fetchall(), [(None,)])

    def test_padded_inpatient(self):
        self.institutional('60', ' MB ', '2022-06-03')
        self.assertEqual(self.db.execute('SELECT member FROM a_stay').fetchall(), [('M',)])

    def lines(self, adj, mbi, day):
        db = self.db
        for drop, version, action, ident, days in [
                ('2024-03', 'V1', '0', 'MB', ['2024-03-07', '2024-03-20']),
                ('2024-04', 'V2', adj, mbi, [day])]:
            for i, date in enumerate(days, 1 if action == '0' else 9):
                db.execute("""INSERT INTO raw_CCLF5
                    (cur_clm_uniq_id, clm_line_num, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt,
                     rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, _drop)
                    VALUES (?,?,?,'71','2024-03-07','2024-03-20','1111111111',?,'GWEM213',?,?)""",
                           (version, i, ident, date, action, drop))
            run_conform(db, ['versions_b', 'touched', 'claim'], drop)
        score_db(db)
        return db.execute('SELECT member, day, ver FROM m_lines ORDER BY day').fetchall()

    def test_void(self):
        self.assertEqual(self.lines('1', 'MB', '03/07/2024'), [('M', '2024-03-20', 'V1')])

    def test_padded_adjustment(self):
        self.assertEqual(self.lines('2', ' MB ', '2024-03-20'),
                         [('M', '2024-03-07', 'V1'), ('M', '2024-03-20', 'V2')])

    def test_chart(self):
        self.db.execute("""INSERT INTO raw_CHART_REVIEW
            (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, evidence_date)
            VALUES ('GW-AWV','2024','1','M','screening found','2023-01-01')""")
        self.assertEqual(score_db(self.db)[1]['E19'], 0)


if __name__ == '__main__':
    unittest.main()
