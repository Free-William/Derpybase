"""C80 M4 and flu labels, from Antigravity DERPY and Codex DERPY hand keys."""
import unittest

from test_c80_round3 import make_prod_db, run_conform, score_db, seed_months


class Registry(unittest.TestCase):
    def setUp(self):
        db = self.db = make_prod_db()
        self.addCleanup(db.close)
        seed_months(db, 2024)
        db.execute("""INSERT INTO raw_MCD_ROSTER
            (medicaid_id, mbi, last_name, first_name, dob, sex, eligibility_start, eligibility_end, _drop)
            VALUES ('A','MA','Smith','Pat','1950-01-01','F','2023-10-01','2024-03-31','2024-03'),
                   ('B','MB','Jones','Alex','1960-01-01','M','2023-10-01','2024-03-31','2024-03')""")
        db.execute("INSERT INTO raw_CCLF9 (crnt_num, prvs_num) VALUES ('X','MA'), ('X','MB')")
        run_conform(db, ['member_span', 'member', 'mbi', 'member_month'], '2024-03')

    def shot(self, mid='', mbi='', code='150', label=''):
        self.db.execute("""INSERT INTO raw_IMMUNIZ
            (member_medicaid_id, mbi, last_name, first_name, birth_date, cvx_code, vaccine, admin_date)
            VALUES (?,?,'Smith','Pat','1950-01-01',?,?,'2023-11-15')""", (mid, mbi, code, label))

    def test_ids(self):
        for mid, mbi in [('', 'outside'), ('', 'X'), ('outside', 'MA'), ('A', 'MB'), ('A', 'X')]:
            self.shot(mid, mbi)
        results, evidence = score_db(self.db)
        self.assertEqual(results['GW-FLU', 'claims + registry', '2024']['numerator'], 0)
        self.assertEqual((evidence['E07'], evidence['E23']), (2, 3))
        self.shot()
        self.shot(' A ', ' MA ')
        self.shot('', ' MB ')
        _, evidence = score_db(self.db)
        self.assertEqual([evidence[k] for k in ('E04', 'E05', 'E06')], [1, 1, 1])

    def test_labels(self):
        for label in ('influenza declined', 'declined influenza', 'influenza vaccine refused',
                      'refused influenza vaccine', 'Influenza vaccine not administered'):
            self.shot('A', code='', label=label)
        self.shot('A', label='Tdap')
        self.shot('A', label='influenza declined')
        self.shot('A', code='115', label='influenza trivalent')
        self.shot('A', code='', label='Tdap')
        results, evidence = score_db(self.db)
        self.assertEqual(results['GW-FLU', 'claims + registry', '2024']['numerator'], 0)
        self.assertEqual(evidence['E22'], 8)
        self.shot('A', code='', label=' Influenza Quadrivalent ')
        self.shot('B', code='', label='influenza, injectable, trivalent')
        results, _ = score_db(self.db)
        self.assertEqual(results['GW-FLU', 'claims + registry', '2024']['numerator'], 2)


if __name__ == '__main__':
    unittest.main()
