"""B31: the same robot sent under a second Medicaid id folds into one member; look-alikes that differ stay apart.

Run: python3 test_b31.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_c80 import new_db, seed_months, run_conform_steps, score

CONFORM = ['member_span', 'member', 'mbi', 'member_month', 'versions_b', 'touched', 'claim']


def roster(db, mid, mbi, last, first, drops, dob='1950-01-01', sex='F', start='2023-10-01', end=''):
    for d in drops:
        db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, last_name, first_name, dob, sex, eligibility_start, eligibility_end, death_date, _drop, _held) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', ?, NULL)", (mid, mbi, last, first, dob, sex, start, end, d))


def flu_claim(db, mbi):
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt, rndrg_prvdr_npi_num, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd, clm_line_cvrd_pd_amt, _drop) "
               "VALUES ('CLM1', ?, '71', '2023-11-15', '2023-11-15', '1111111111', '2023-11-15', 'G0008', '0', '30', '2024-03')", (mbi,))


def case(setup):   # coverage runs Oct 2023 to the end of the seeded months (Dec 2024) unless a span ends
    db = new_db()
    seed_months(db, 2023, 2024)
    setup(db)
    run_conform_steps(db, CONFORM, drop='2024-03')
    rm, ev = score(db)
    members = [r[0] for r in db.execute("SELECT medicaid_id FROM c_member ORDER BY 1")]
    alias = db.execute("SELECT alias, member FROM c_member_alias ORDER BY 1").fetchall()
    months = db.execute("SELECT count(*) FROM c_member_month").fetchone()[0]
    out = (members, alias, months, ev['E20'], ev['E21'], '%d/%d' % (rm['GW-FLU', 'claims', '2024']['numerator'], rm['GW-FLU', 'claims', '2024']['denominator']))
    db.close()
    return out


def test_cases():
    failures = []

    def check(name, want, got):
        if want != got:
            failures.append((name, want, got))

    drops = ['2023-%02d' % m for m in range(10, 13)] + ['2024-%02d' % m for m in range(1, 4)]

    def same_robot(db):   # B31 shape: the copy has an upper-case name, a hyphen dropped, and fewer files
        roster(db, 'A111', 'MBIX', 'Unit R2-K', 'Gauge', drops)
        roster(db, 'B222', 'MBIX', 'UNIT R2K', 'GAUGE', drops[1:4])
        flu_claim(db, 'MBIX')
    def accented(db):   # upper-casing must fold accented letters too (Diodé = DIODÉ)
        roster(db, 'A111', 'MBIX', 'Diodé', 'Ohm', drops)
        roster(db, 'B222', 'MBIX', 'DIODÉ', 'OHM', drops[1:4])
    check('B31-1b_accented_name_folds', (['A111'], [('B222', 'A111')], 15, 0, 1, '0/1'), case(accented))

    check('B31-1_same_robot_folds', (['A111'], [('B222', 'A111')], 15, 0, 1, '1/1'), case(same_robot))

    def copy_closed_earlier(db):   # the copy's last file still shows an open span; the newest file has it ending
        roster(db, 'A111', 'MBIX', 'Bolt', 'Zinc', drops[:5] , start='2023-10-01')
        roster(db, 'A111', 'MBIX', 'Bolt', 'Zinc', drops[5:], start='2023-10-01', end='2024-01-31')
        roster(db, 'B222', 'MBIX', 'BOLT', 'ZINC', drops[:4], start='2023-10-01')
    check('B31-2_newest_file_still_closes_the_span', (['A111'], [('B222', 'A111')], 4, 0, 1, '0/0'), case(copy_closed_earlier))

    def newest_file_wins(db):   # the id in the newest file is the one kept, even with fewer rows
        roster(db, 'A111', 'MBIX', 'Cog', 'Pip', drops[:5])
        roster(db, 'B222', 'MBIX', 'Cog', 'Pip', drops[3:])
    check('B31-3_newest_file_id_kept', (['B222'], [('A111', 'B222')], 15, 0, 1, '0/1'), case(newest_file_wins))

    def different_name(db):   # one Medicare id, two different names: not the same robot, the id is held
        roster(db, 'A111', 'MBIX', 'Cog', 'Pip', drops)
        roster(db, 'B222', 'MBIX', 'Sprocket', 'Ada', drops)
        flu_claim(db, 'MBIX')
    check('B31-4_ctrl_different_name_held', (['A111', 'B222'], [], 30, 1, 0, '0/2'), case(different_name))

    def different_birth(db):
        roster(db, 'A111', 'MBIX', 'Cog', 'Pip', drops)
        roster(db, 'B222', 'MBIX', 'COG', 'PIP', drops, dob='1951-01-01')
    check('B31-5_ctrl_different_birth_date', (['A111', 'B222'], [], 30, 1, 0, '0/2'), case(different_birth))

    def different_mbi(db):   # same name, birth date and sex is not enough on its own
        roster(db, 'A111', 'MBIX', 'Cog', 'Pip', drops)
        roster(db, 'B222', 'MBIY', 'COG', 'PIP', drops)
    check('B31-6_ctrl_name_alone_is_not_enough', (['A111', 'B222'], [], 30, 0, 0, '0/2'), case(different_mbi))

    def no_mbi(db):
        roster(db, 'A111', '', 'Cog', 'Pip', drops)
        roster(db, 'B222', '', 'COG', 'PIP', drops)
    check('B31-7_ctrl_no_medicare_id', (['A111', 'B222'], [], 30, 0, 0, '0/2'), case(no_mbi))

    # the copy arrives in a later drop and becomes the kept id: rows copied in earlier drops follow it
    db = new_db()
    seed_months(db, 2023, 2024)
    roster(db, 'A111', 'MBIX', 'Cog', 'Pip', drops[:3])
    run_conform_steps(db, CONFORM, drop='2023-12')
    roster(db, 'B222', 'MBIX', 'COG', 'PIP', drops[3:])
    run_conform_steps(db, CONFORM, drop='2024-03')
    got = ([r[0] for r in db.execute("SELECT medicaid_id FROM c_member")], db.execute("SELECT DISTINCT medicaid_id FROM c_roster").fetchall(),
           db.execute("SELECT count(*) FROM c_roster").fetchone()[0])
    check('B31-8_later_drop_repoints_earlier_rows', (['B222'], [('B222',)], 6), got)
    db.close()

    assert not failures, failures
    print("B31: all cases match the hand counts")


if __name__ == "__main__":
    test_cases()
