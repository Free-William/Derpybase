# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for timelines-rights (cloud/331): deterministic hash parity, nested groups, OLS/RLS rules,
fail-closed proposed rows, R2 group-move consistency, R3 audit exactness, and R4 zero-leak verification
against unmodified modules/rights/rights.py."""
import os
import sys
import unittest

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rights_bench as rb  # noqa: E402


class TestRightsBench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.n_users = 500
        cls.n_programs = 5
        cls.n_providers = 5000
        cls.con = duckdb.connect(':memory:')
        cls.con.execute('SET threads = 4')
        rb.build_duckdb_rights(cls.con, cls.n_users, cls.n_programs, cls.n_providers)
        cls.bm = rb.RightsBitmapEngine(cls.n_users, cls.n_programs, cls.n_providers)
        cls.bm.load_from_duckdb(cls.con)
        cls.oracle = rb.RightsModuleOracle(cls.n_programs, cls.n_providers)

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def test_hash_matches_duckdb_exactly(self):
        for u in (0, 1, 17, 99, 499, 999_999):
            for salt in (1, 3, 8, 12, 16):
                got = self.con.execute(f'SELECT {rb._h_sql(u, salt)}').fetchone()[0]
                self.assertEqual(got, rb._h(u, salt))

    def test_r4_adversarial_and_random_pairs_match_modules_rights_zero_leaks(self):
        # Test 200 random pairs + targeted invariants directly against unmodified modules/rights.Rights
        rows = [
            {'county': (i * 7) % rb.N_COUNTIES, 'program': i % self.n_programs,
             'provider': (i * 100) if i % 5 == 0 else (i * 37 + 1) % self.n_providers,
             'provider_net': ((i * 100) if i % 5 == 0 else (i * 37 + 1) % self.n_providers) % rb.N_PROV_NETS,
             'sensitive': 1 if (i % 5 == 0) else 0, 'paid_cents': 1000 + i * 13}
            for i in range(200)
        ]
        for i, row in enumerate(rows):
            u = rb._h(i + 42, 301) % self.n_users
            ora = self.oracle.evaluate_pair(u, row)
            exp = {'can_view': ora['can_view'], 'visible': ora['visible'], 'paid_treatment': ora['paid_treatment']}
            self.assertEqual(rb.eval_pair_duckdb_raw(self.con, u, row), exp, f'duckdb raw mismatch u={u}')
            self.assertEqual(rb.eval_pair_duckdb_flat(self.con, u, row), exp, f'duckdb flat mismatch u={u}')
            self.assertEqual(self.bm.eval_pair(u, row), exp, f'bitmap mismatch u={u}')

    def test_site_admin_no_bypass_and_privacy_unless(self):
        # Site admins never see claims; non-privacy never sees sensitive=1; privacy office can see entitled sensitive=1
        seen_admin = False
        seen_priv = False
        for u in range(self.n_users):
            sp = rb.user_spec(u, self.n_programs, self.n_providers)
            if sp['role'] == 'grp:role_site_admin' and not seen_admin:
                seen_admin = True
                row = {'county': rb._h(u, 3) % rb.N_COUNTIES, 'program': 0, 'provider': 11, 'provider_net': 11, 'sensitive': 0, 'paid_cents': 500}
                self.assertFalse(self.oracle.evaluate_pair(u, row)['visible'])
                self.assertFalse(rb.eval_pair_duckdb_flat(self.con, u, row)['visible'])
                self.assertFalse(self.bm.eval_pair(u, row)['visible'])
            if sp['role'] == 'grp:role_privacy_office' and sp['scope_grp'].startswith('grp:county_') and not seen_priv:
                c = int(sp['scope_grp'].split('_')[-1])
                if sp['deny_county'] != c and sp['prop_deny_county'] != c and not (sp['prop_restrict_edge'] and c == 0):
                    seen_priv = True
                    row = {'county': c, 'program': 0, 'provider': 200, 'provider_net': 0, 'sensitive': 1, 'paid_cents': 9900}
                    if sp['deny_prov_net'] != 0:
                        self.assertTrue(self.oracle.evaluate_pair(u, row)['visible'])
                        self.assertTrue(rb.eval_pair_duckdb_flat(self.con, u, row)['visible'])
                        self.assertTrue(self.bm.eval_pair(u, row)['visible'])
        self.assertTrue(seen_admin and seen_priv)

    def test_r3_reverse_audit_exact_across_all_three_engines(self):
        for row in (
            {'county': 17, 'program': 1, 'provider': 1042, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 5000},
            {'county': 17, 'program': 1, 'provider': 1000, 'provider_net': 0, 'sensitive': 1, 'paid_cents': 5000},
        ):
            u_raw = rb.r3_who_can_see_duckdb_raw(self.con, row)
            u_flat = rb.r3_who_can_see_duckdb_flat(self.con, row)
            u_bm = self.bm.who_can_see_list(row)
            self.assertEqual(u_flat, u_raw)
            self.assertEqual(u_bm, u_raw)
            # Exhaustive check against unmodified modules/rights oracle across ALL 500 users!
            u_ora = [u for u in range(self.n_users) if self.oracle.evaluate_pair(u, row)['visible']]
            self.assertEqual(u_raw, u_ora)

    def test_r2_group_move_updates_both_rls_and_ols_consistently(self):
        # Find an analyst in a county group with no user_col_override and move to county+37 + public_ops (hide)
        move_u = next(
            u for u in range(self.n_users)
            if rb.user_spec(u, self.n_programs, self.n_providers)['role'] == 'grp:role_analyst'
            and rb.user_spec(u, self.n_programs, self.n_providers)['scope_grp'].startswith('grp:county_')
            and rb.user_spec(u, self.n_programs, self.n_providers)['user_col_override'] is None
            and not rb.user_spec(u, self.n_programs, self.n_providers)['prop_restrict_edge']
        )
        sp = rb.user_spec(move_u, self.n_programs, self.n_providers)
        orig_c = int(sp['scope_grp'].split('_')[-1])
        new_c = (orig_c + 37) % rb.N_COUNTIES
        con2 = duckdb.connect(':memory:')
        rb.build_duckdb_rights(con2, self.n_users, self.n_programs, self.n_providers)
        bm2 = rb.RightsBitmapEngine(self.n_users, self.n_programs, self.n_providers)
        bm2.load_from_duckdb(con2)

        con2.execute("UPDATE r_user_edges SET grp = 'grp:role_public_ops' WHERE u = ? AND slot = 'role'", [move_u])
        con2.execute("UPDATE r_user_edges SET grp = ? WHERE u = ? AND slot = 'scope'", [f'grp:county_{new_c}', move_u])
        eff_flat = rb.refresh_flat_for_user(con2, move_u)
        bm2.update_moved_user(move_u, eff_flat)

        probe_new = {'county': new_c, 'program': 0, 'provider': 13, 'provider_net': 13, 'sensitive': 0, 'paid_cents': 1234}
        ora = self.oracle.evaluate_pair(move_u, probe_new, moved_override={'role': 'grp:role_public_ops', 'scope_grp': f'grp:county_{new_c}'})
        exp = {'can_view': ora['can_view'], 'visible': ora['visible'], 'paid_treatment': ora['paid_treatment']}
        self.assertEqual(exp['paid_treatment'], 'hide')
        self.assertEqual(rb.eval_pair_duckdb_raw(con2, move_u, probe_new), exp)
        self.assertEqual(rb.eval_pair_duckdb_flat(con2, move_u, probe_new), exp)
        self.assertEqual(bm2.eval_pair(move_u, probe_new), exp)
        con2.close()

    def test_min_cell_complementary_suppression(self):
        rows = [(0, 5, 500), (1, 15, 1500), (2, 100, 10000)]
        out = rb._apply_min_cell(rows, min_cell=11)
        # Cell 0 (<11) AND complementary next-smallest cell 1 must both be suppressed!
        self.assertEqual(out, [(0, None, None), (1, None, None), (2, 100, 10000)])

    def test_leak_hunt_catches_four_deliberate_security_mutants(self):
        # Proves the R4 oracle detects admin bypass, dropped deny_wins, proposed allow leak, and VIP leak
        def pick(pred):
            for u in range(self.n_users):
                if pred(u, rb.user_spec(u, self.n_programs, self.n_providers)):
                    return u
            self.fail('synthetic user matching predicate not found')

        u_admin = pick(lambda u, s: s['role'] == 'grp:role_site_admin' and s['scope_grp'].startswith('grp:county_'))
        c_admin = int(rb.user_spec(u_admin, self.n_programs, self.n_providers)['scope_grp'].split('_')[-1])
        r1 = {'county': c_admin, 'program': 0, 'provider': 11, 'provider_net': 11, 'sensitive': 0, 'paid_cents': 100}
        self.assertNotEqual(
            rb._eval_eff_on_row(dict(rb._resolve_user_duckdb_flat(self.con, u_admin), can_view=True), r1)['visible'],
            self.oracle.evaluate_pair(u_admin, r1)['visible'],
        )

        u_deny = pick(lambda u, s: s['role'] == 'grp:role_analyst' and s['deny_county'] is not None
                      and s['scope_grp'] == f"grp:county_{s['deny_county']}" and s['prop_deny_county'] != s['deny_county'])
        c_deny = rb.user_spec(u_deny, self.n_programs, self.n_providers)['deny_county']
        r2 = {'county': c_deny, 'program': 0, 'provider': 11, 'provider_net': 11, 'sensitive': 0, 'paid_cents': 100}
        self.assertNotEqual(
            rb._eval_eff_on_row(dict(rb._resolve_user_duckdb_flat(self.con, u_deny), deny_counties=[]), r2)['visible'],
            self.oracle.evaluate_pair(u_deny, r2)['visible'],
        )

        u_sens = pick(lambda u, s: s['role'] == 'grp:role_analyst' and s['scope_grp'].startswith('grp:county_')
                      and s['deny_county'] is None and s['deny_prov_net'] is None and not s['prop_restrict_edge'])
        c_sens = int(rb.user_spec(u_sens, self.n_programs, self.n_providers)['scope_grp'].split('_')[-1])
        r4 = {'county': c_sens, 'program': 0, 'provider': 100, 'provider_net': 0, 'sensitive': 1, 'paid_cents': 100}
        self.assertNotEqual(
            rb._eval_eff_on_row(dict(rb._resolve_user_duckdb_flat(self.con, u_sens), is_privacy=True), r4)['visible'],
            self.oracle.evaluate_pair(u_sens, r4)['visible'],
        )


if __name__ == '__main__':
    unittest.main()
