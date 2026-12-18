#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Regression & P50 adversarial buster test suite for the Gearwell intake-to-semantic-layer pipeline.

Tests both Gearwell's planted busters (B01-B45) and blind RP-1 P50 scenarios (CB01-CB24 / D01-D20)
against pipeline/run.py, fetch_metadata.py, and the semantic layer in store.db."""
import csv
import hashlib
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GW = os.path.dirname(HERE)
KERNEL = os.path.join(GW, "..", "..", "..", "kernel")
sys.path.insert(0, HERE)
sys.path.insert(0, KERNEL)

import run as pipe  # noqa: E402
import semantic_layer as sl  # noqa: E402


def _write_csv(path, headers, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(headers)
        w.writerows(rows)
    raw = open(path, "rb").read()
    return {
        "rows": len(rows),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def _build_fixture(root):
    """Build a compact 4-drop synthetic Gearwell fixture packing P50 adversarial busters."""
    stg = os.path.join(root, "staging")
    manifest = []

    def add(drop, feed, fname, headers, rows, tamper_manifest=None):
        p = os.path.join(stg, drop, fname)
        info = _write_csv(p, headers, rows)
        if tamper_manifest:
            info.update(tamper_manifest)
        manifest.append({
            "delivery_month": drop, "feed": feed, "file": fname,
            "rows": info["rows"], "bytes": info["bytes"], "sha256": info["sha256"],
        })

    # Headers matching spec/layouts.csv subsets used by pipeline
    H_ROSTER = ["maintenance_type", "maintenance_reason", "medicaid_id", "mbi", "first_name", "last_name",
                "dob", "sex", "rate_cell", "eligibility_start", "eligibility_end", "death_date",
                "county_fips", "dual_code", "ltc_flag"]
    H_CAP = ["remittance_id", "transaction_date", "payment_month", "coverage_month",
             "medicaid_id", "rate_cell", "capitation_amount", "adjustment_reason"]
    H_CCLF1 = ["cur_clm_uniq_id", "prvdr_oscar_num", "bene_mbi_id", "clm_type_cd", "clm_from_dt", "clm_thru_dt",
               "clm_bill_fac_type_cd", "clm_bill_clsfctn_cd", "clm_bill_freq_cd", "bene_ptnt_stus_cd",
               "prncpl_dgns_cd", "clm_pmt_amt", "clm_adjsmt_type_cd", "clm_cntl_num", "clm_org_cntl_num",
               "clm_admsn_type_cd", "clm_nch_prmry_pyr_cd"]
    H_CCLF4 = ["cur_clm_uniq_id", "clm_dgns_cd", "clm_from_dt"]
    H_CCLF5 = ["cur_clm_uniq_id", "clm_line_num", "bene_mbi_id", "clm_type_cd", "clm_from_dt", "clm_thru_dt",
               "rndrg_prvdr_npi_num", "clm_line_hcpcs_cd", "hcpcs_1_mdfr_cd", "clm_adjsmt_type_cd",
               "clm_line_cvrd_pd_amt", "clm_fed_type_srvc_cd", "clm_dgns_1_cd", "clm_dgns_2_cd",
               "clm_dgns_3_cd", "clm_dgns_4_cd"]
    H_CCLF6 = ["cur_clm_uniq_id", "clm_line_num", "bene_mbi_id", "clm_type_cd", "clm_from_dt", "clm_thru_dt",
               "payto_prvdr_npi_num", "clm_line_hcpcs_cd", "clm_adjsmt_type_cd", "clm_line_cvrd_pd_amt"]
    H_CCLF7 = ["cur_clm_uniq_id", "bene_mbi_id", "clm_line_ndc_cd", "clm_line_from_dt",
               "prvdr_srvc_id_qlfyr_cd", "clm_srvc_prvdr_gnrc_id_num", "clm_line_days_suply_qty",
               "clm_line_bene_pmt_amt", "clm_adjsmt_type_cd", "clm_line_rx_srvc_rfrnc_num", "clm_line_rx_fill_num"]
    H_CCLF9 = ["crnt_num", "prvs_num"]
    H_CCLF0 = ["file_type", "file_name", "record_count", "record_length", "run_date"]
    H_FAC = ["facility_id", "ccn", "npi", "tin", "name", "facility_type"]
    H_CLIN = ["npi", "last_name", "first_name"]
    H_FIN = ["facility_id", "ccn", "quarter", "report_date", "revenue_medicare", "revenue_medicaid",
             "revenue_plan", "revenue_other", "restated"]
    H_MDS = ["assessment_id", "facility_ccn", "resident_mbi", "resident_medicaid_id",
             "A2300", "J1800", "M0300_highest_stage", "submission_date"]
    H_MCD = ["claim_id", "line_no", "original_claim_id", "claim_status", "adjustment_type", "medicaid_id",
             "claim_category", "service_from", "service_to", "facility_ccn", "dx1", "paid_amount", "allowed_amount"]

    # Drop 2025-10:
    # - M1 (MBI_C) + B31 twin M1_TWIN (same MBI_C, DOB, case-variant name)
    # - M2 (MBI_2)
    # - M3 (MBI_3) for CB07 conflicting fork test
    # - FAC F1 (CCN 360001, NPI 1111111112) + simultaneous F2 & F3 sharing billing NPI/TIN (CB15/D13)
    # - CLIN bad Luhn NPI (1234567890 -> held by K11) + shared NPI under two names (K22)
    # - CCLF9 2-hop chain MBI_A -> MBI_B -> MBI_C (CB06/D05) + conflicting fork MBI_FORK -> MBI_2 & MBI_3 (CB07/D06)
    # - CCLF5 CB22/D17: two distinct adj=0 lines for M1 on same day, same NPI, same HCPCS, equal $35.00
    # - CCLF5 B03: exact resend in drop 2025-11
    # - CCLF6 B25: reversed dates held by K15
    # - CCLF1 B18: G35 on 2025-10-05 noted by K20
    # - CCLF1 CB14/D11: A->B->A 3-leg transfer on same day (out of order) + B08 planned readmit (adm_type=3)
    # - CCLF7 B44 + CB21/D19: pharmacy 1 & pharmacy 2 reuse Rx ref 999/fill 1 + one reversal
    # - MDS CB08/D07: conflicting MBI (M1) vs Medicaid ID (M2) held by K24; valid MDS kept with CB23 dates
    # - FIN CB20: original report 2025-10-15 ($1000) -> restated down 2025-11-15 ($750) -> stale replay in 2025-12 ($1000, report_date 2025-10-15)
    # - CAP_820 CB01/D01/CB24: zero-net rate-cell swap (-900 CELL_A, +900 CELL_B) + member swap CB24
    # - Unmanifested rogue file in 2025-10
    # - CCLF0 mismatch in 2025-10 (claims CCLF1 has 99 rows vs actual 5)
    add("2025-10", "MCD_ROSTER", "roster_202510.csv", H_ROSTER, [
        ["030", "", "M1", "MBI_C", "Servo", "Bolt", "1950-03-10", "1", "CELL_A", "2025-10-01", "9999-12-31", "", "39001", "02", "N"],
        ["030", "", "M1_TWIN", "MBI_C", "SERVO", "BOLT", "1950-03-10", "1", "CELL_A", "2025-10-01", "9999-12-31", "", "39001", "02", "N"],
        ["030", "", "M2", "MBI_2", "Ampere", "Coil", "1952-07-22", "2", "CELL_B", "2025-10-01", "9999-12-31", "", "39002", "02", "N"],
        ["030", "", "M3", "MBI_3", "Volt", "Gear", "1948-01-15", "1", "CELL_A", "2025-10-01", "9999-12-31", "", "39001", "02", "N"],
    ])
    add("2025-10", "FAC_ROSTER", "fac_202510.csv", H_FAC, [
        ["F1", "360001", "1111111112", "TIN1", "Alpha Repair Hosp", "ACUTE"],
        ["F2", "360002", "2222222226", "TIN2", "Beta North Hosp", "ACUTE"],
        ["F3", "360003", "2222222226", "TIN2", "Beta South Hosp", "ACUTE"],
        ["F4", "365001", "3333333330", "TIN3", "Cedar SNF", "SNF"],
    ])
    add("2025-10", "CLIN_ROSTER", "clin_202510.csv", H_CLIN, [
        ["1234567890", "BadCheck", "Doc"],          # invalid Luhn -> K11 hold
        ["1234567893", "SharedOne", "Alice"],       # valid Luhn, shared NPI -> K22 note
        ["1234567893", "SharedTwo", "Bob"],         # valid Luhn, shared NPI -> K22 note
    ])
    add("2025-10", "CCLF9", "cclf9_202510.csv", H_CCLF9, [
        ["MBI_B", "MBI_A"],       # hop 1: A -> B
        ["MBI_C", "MBI_B"],       # hop 2: B -> C (CB06/D05)
        ["MBI_2", "MBI_FORK"],    # conflicting fork -> K23 hold (CB07/D06)
        ["MBI_3", "MBI_FORK"],
    ])
    add("2025-10", "CCLF1", "cclf1_202510.csv", H_CCLF1, [
        # CB14/D11: A->B->A 3-leg acute transfer arriving out of order on 2025-10-05..2025-10-08
        ["A002", "360002", "MBI_A", "60", "2025-10-05", "2025-10-06", "1", "1", "1", "02", "I509", "5000.00", "0", "C2", "", "1", ""],
        ["A001", "360001", "MBI_A", "60", "2025-10-05", "2025-10-05", "1", "1", "1", "02", "G35", "3000.00", "0", "C1", "", "1", ""],
        ["A003", "360001", "MBI_A", "60", "2025-10-06", "2025-10-08", "1", "1", "1", "01", "I509", "4000.00", "0", "C3", "", "1", ""],
        # B08 planned readmission 10 days later (adm_type=3)
        ["A004", "360001", "MBI_C", "60", "2025-10-18", "2025-10-20", "1", "1", "1", "01", "I509", "2500.00", "0", "C4", "", "3", ""],
        # CB13 boundary-day SNF transition starting 2025-10-08 (discharge day of A003) + B27 interior overlap on 2025-10-09
        ["A005", "365001", "MBI_C", "20", "2025-10-08", "2025-10-15", "2", "1", "1", "01", "I509", "2000.00", "0", "C5", "", "1", ""],
    ])
    add("2025-10", "CCLF0", "cclf0_202510.csv", H_CCLF0, [
        ["CCLF1", "cclf1_202510.csv", "99", "", "2025-10-08"],   # intentional mismatch (actual 5 vs 99)
    ])
    add("2025-10", "CCLF5", "cclf5_202510.csv", H_CCLF5, [
        # CB22/D17: two distinct adj=0 lines with equal $35.00 on same day/NPI/HCPCS + 1 via old MBI_A
        ["B001", "1", "MBI_A", "71", "2025-10-10", "2025-10-10", "1234567893", "GWEM213", "25", "0", "35.00", "1", "E119", "", "", ""],
        ["B002", "2", "MBI_C", "71", "2025-10-10", "2025-10-10", "1234567893", "GWEM213", "59", "0", "35.00", "1", "E119", "", "", ""],
    ])
    add("2025-10", "CCLF6", "cclf6_202510.csv", H_CCLF6, [
        ["D001", "1", "MBI_C", "82", "2025-10-15", "2025-10-10", "1234567893", "E0601", "0", "120.00"],  # reversed dates -> K15 hold
        ["D002", "1", "MBI_C", "82", "2025-10-10", "2025-10-10", "1234567893", "E0601", "0", "80.00"],
    ])
    add("2025-10", "CCLF7", "cclf7_202510.csv", H_CCLF7, [
        # CB21/D19: two pharmacies reuse rx_ref 999 fill 1 for same member on same day; plus B44 reversal on RX3
        ["RX1", "MBI_C", "99207000101", "2025-10-11", "01", "PHARM_1", "30", "3.00", "0", "999", "1"],
        ["RX2", "MBI_C", "99207000202", "2025-10-11", "01", "PHARM_2", "30", "3.00", "0", "999", "1"],
        ["RX3", "MBI_C", "99207000303", "2025-10-12", "01", "PHARM_1", "30", "5.00", "0", "777", "1"],
        ["RX4", "MBI_C", "99207000303", "2025-10-12", "01", "PHARM_1", "30", "5.00", "1", "777", "1"],
    ])
    add("2025-10", "MDS", "mds_202510.csv", H_MDS, [
        ["MDS_BAD", "365001", "MBI_C", "M2", "2025-10-12", "1", "0", "2025-10-14"],   # CB08/D07 conflict -> K24 hold
        ["MDS_NEW", "365001", "MBI_C", "M1", "2025-10-20", "0", "0", "2025-10-21"],   # CB23 newer A2300 submitted first
    ])
    add("2025-10", "FIN", "fin_202510.csv", H_FIN, [
        ["F1", "360001", "2025Q3", "2025-10-15", "1000.00", "500.00", "200.00", "100.00", "0"],
    ])
    add("2025-10", "CAP_820", "cap_202510.csv", H_CAP, [
        ["R1", "2025-10-05", "2025-10", "2025-10", "M1", "CELL_A", "900.00", ""],
        ["R2", "2025-10-05", "2025-10", "2025-10", "M2", "CELL_B", "900.00", ""],
        ["R3", "2025-10-05", "2025-10", "2025-10", "M3", "CELL_A", "900.00", ""],
    ])
    add("2025-10", "MCD_CLAIMS", "mcd_202510.csv", H_MCD, [
        ["MC1", "1", "", "P", "0", "M1_TWIN", "LTSS", "2025-10-01", "2025-10-31", "365001", "I509", "500.00", "500.00"],
        ["MC2", "1", "", "P", "0", "M1", "CROSSOVER", "2025-10-05", "2025-10-08", "360001", "I509", "200.00", "200.00"],
        ["MC3", "1", "", "P", "0", "M1", "LTSS", "2025-10-15", "2025-10-10", "365001", "I509", "100.00", "100.00"],  # K17 hold
        ["MC4", "1", "", "P", "0", "M1", "LTSS", "2025-10-10", "2025-10-11", "365001", "I509", "-50.00", "50.00"],   # K19 hold
    ])
    # Plant an unmanifested rogue file in 2025-10
    with open(os.path.join(stg, "2025-10", "ROGUE_UNLISTED.csv"), "w", encoding="utf-8") as f:
        f.write("a,b\n1,2\n")

    # Drop 2025-11:
    # - M1 stays active; M2 terminates (024) at 2025-10-31 -> will re-enroll in 2025-12? No, 2025-12 is runout!
    # - F1 undergoes B28 CHOW: new CCN 360099, same NPI 1111111112!
    # - CCLF5: B03 exact resend of B001 + B02 cancel/replace of B002 ($35 -> $50) while B001 ($35) stays untouched!
    # - FIN CB20: downward restatement (report_date 2025-11-15, $750.00)
    # - MDS CB23: late submission (2025-11-10) of older clinical date A2300=2025-10-05
    # - CAP_820 CB01/CB24: M1 zero-net cell swap (-900 CELL_A, +900 CELL_B) + M3 swapped into CELL_Z (never on roster -> CB24!)
    add("2025-11", "MCD_ROSTER", "roster_202511.csv", H_ROSTER, [
        ["030", "", "M1", "MBI_C", "Servo", "Bolt", "1950-03-10", "1", "CELL_B", "2025-10-01", "9999-12-31", "", "39001", "02", "N"],
        ["024", "TERMINATED", "M2", "MBI_2", "Ampere", "Coil", "1952-07-22", "2", "CELL_B", "2025-10-01", "2025-10-31", "", "39002", "02", "N"],
        ["030", "", "M3", "MBI_3", "Volt", "Gear", "1948-01-15", "1", "CELL_A", "2025-10-01", "9999-12-31", "", "39001", "02", "N"],
    ])
    add("2025-11", "FAC_ROSTER", "fac_202511.csv", H_FAC, [
        ["F1", "360099", "1111111112", "TIN1", "Alpha Repair Hosp (CHOW)", "ACUTE"],
        ["F2", "360002", "2222222226", "TIN2", "Beta North Hosp", "ACUTE"],
        ["F3", "360003", "2222222226", "TIN2", "Beta South Hosp", "ACUTE"],
        ["F4", "365001", "3333333330", "TIN3", "Cedar SNF", "SNF"],
    ])
    add("2025-11", "CCLF5", "cclf5_202511.csv", H_CCLF5, [
        ["B001", "1", "MBI_A", "71", "2025-10-10", "2025-10-10", "1234567893", "GWEM213", "25", "0", "35.00", "1", "E119", "", "", ""],  # B03 resend
        ["B003", "2", "MBI_C", "71", "2025-10-10", "2025-10-10", "1234567893", "GWEM213", "59", "1", "35.00", "1", "E119", "", "", ""],  # cancel B002
        ["B004", "2", "MBI_C", "71", "2025-10-10", "2025-10-10", "1234567893", "GWEM213", "59", "2", "50.00", "1", "E119", "", "", ""],  # replace B002
    ])
    add("2025-11", "FIN", "fin_202511.csv", H_FIN, [
        ["F1", "360001", "2025Q3", "2025-11-15", "750.00", "500.00", "200.00", "100.00", "1"],
    ])
    add("2025-11", "MDS", "mds_202511.csv", H_MDS, [
        ["MDS_OLD_LATE", "365001", "MBI_C", "M1", "2025-10-05", "1", "2", "2025-11-10"],  # CB23 late old A2300
    ])
    add("2025-11", "CAP_820", "cap_202511.csv", H_CAP, [
        ["R4", "2025-11-05", "2025-11", "2025-10", "M1", "CELL_A", "-900.00", "RATE_CHANGE"],
        ["R5", "2025-11-05", "2025-11", "2025-10", "M1", "CELL_B", "900.00", "RATE_CHANGE"],
        ["R6", "2025-11-05", "2025-11", "2025-11", "M1", "CELL_B", "900.00", ""],
        ["R7", "2025-11-05", "2025-11", "2025-11", "M3", "CELL_Z", "900.00", ""],   # CB24 mismatch!
    ])

    # Drop 2025-12: RUNOUT MONTH (CB05: no new CAP_820 coverage_month=2025-12!) + FIN stale replay of 2025-10-15 (CB20)
    add("2025-12", "MCD_ROSTER", "roster_202512.csv", H_ROSTER, [
        ["030", "", "M1", "MBI_C", "Servo", "Bolt", "1950-03-10", "1", "CELL_B", "2025-10-01", "9999-12-31", "", "39001", "02", "N"],
        ["030", "", "M3", "MBI_3", "Volt", "Gear", "1948-01-15", "1", "CELL_A", "2025-10-01", "9999-12-31", "", "39001", "02", "N"],
    ])
    add("2025-12", "FIN", "fin_202512.csv", H_FIN, [
        ["F1", "360001", "2025Q3", "2025-10-15", "1000.00", "500.00", "200.00", "100.00", "0"],   # stale replay!
    ])

    with open(os.path.join(stg, "MANIFEST.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["delivery_month", "feed", "file", "rows", "bytes", "sha256"], lineterminator="\n")
        w.writeheader()
        w.writerows(manifest)
    return stg


def run_tests():
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        status = "PASS" if cond else "FAIL"
        print(f"  {status}  {name}" + (f" ({detail})" if detail else ""))

    with tempfile.TemporaryDirectory(prefix="gw_b39_test_") as tmp:
        stg = _build_fixture(tmp)
        work = os.path.join(tmp, "work")
        args = argparse_ns(staging=stg, answer=None, meta=None, work=work, drops=0,
                           box="test-box", no_admit=False, skip_surfaces=False,
                           quiet=True, resume=False, last=0, finish=False)
        r = pipe.Run(args)
        r.go()
        r.db.close()
        if r.store is not None:
            r.store.close()

        db = sqlite3.connect(os.path.join(work, "work.db"))
        st = sqlite3.connect(os.path.join(work, "store.db"))

        # 1. Land: unmanifested rogue file & CCLF0 mismatch caught
        unm = db.execute("SELECT count(*) FROM receipts WHERE status='unmanifested'").fetchone()[0]
        check("Land detects unmanifested rogue file", unm == 1, f"count={unm}")
        c0m = db.execute("SELECT count(*) FROM receipts WHERE status='cclf0-mismatch'").fetchone()[0]
        check("Land detects CCLF0 control count mismatch (D20)", c0m == 1, f"count={c0m}")

        # 2. Gate: K11, K15, K17, K19, K20, K22, K23, K24
        holds = {r[0]: r[1] for r in db.execute("SELECT check_id, count(*) FROM holds GROUP BY check_id")}
        check("Gate K11 holds invalid-Luhn clinician NPI (B29)", holds.get("K11", 0) == 1, str(holds.get("K11")))
        check("Gate K22 notes shared clinician NPI under two names (B29)", holds.get("K22", 0) == 2, str(holds.get("K22")))
        check("Gate K15 holds CCLF6 reversed dates (B25)", holds.get("K15", 0) == 1, str(holds.get("K15")))
        check("Gate K17 holds MCD_CLAIMS reversed dates (B25)", holds.get("K17", 0) == 1, str(holds.get("K17")))
        check("Gate K19 holds MCD_CLAIMS negative original paid (B26)", holds.get("K19", 0) == 1, str(holds.get("K19")))
        check("Gate K20 notes FY2026 retired G35 on/after 2025-10-01 (B18)", holds.get("K20", 0) == 1, str(holds.get("K20")))
        check("Gate K23 holds conflicting CCLF9 MBI fork (CB07/D06)", holds.get("K23", 0) == 2, str(holds.get("K23")))
        check("Gate K24 holds MDS dual-ID member conflict (CB08/D07)", holds.get("K24", 0) == 1, str(holds.get("K24")))

        # 3. Conform: B31 twin, CB05 no phantom runout month, CB06 2-hop CCLF9, CB07 fork isolated
        mems = [r[0] for r in db.execute("SELECT medicaid_id FROM c_member ORDER BY 1")]
        check("Conform B31 deduplicates name-variant twin to 3 canonical members", mems == ["M1", "M2", "M3"], str(mems))
        mm = db.execute("SELECT member, ym FROM c_member_month ORDER BY 1, 2").fetchall()
        check("Conform CB05 excludes runout 2025-12 & retains M2's prior Oct span",
              mm == [("M1", "2025-10"), ("M1", "2025-11"), ("M2", "2025-10"), ("M3", "2025-10"), ("M3", "2025-11")],
              str(mm))
        mbi_a = db.execute("SELECT member FROM c_mbi WHERE mbi='MBI_A'").fetchone()
        check("Conform CB06/D05 resolves 2-hop CCLF9 chain MBI_A -> MBI_B -> MBI_C -> M1",
              mbi_a == ("M1",), str(mbi_a))
        mbi_fork = db.execute("SELECT member FROM c_mbi WHERE mbi='MBI_FORK'").fetchone()
        check("Conform CB07/D06 does NOT link held conflicting fork MBI_FORK", mbi_fork is None, str(mbi_fork))

        # 4. Conform Part B: CB22/D17 + B03 + B02
        b_claims = db.execute("SELECT member, round(paid, 2) FROM c_claim WHERE src='B' ORDER BY paid").fetchall()
        check("Conform Part B preserves both distinct equal-dollar lines, skips B03 resend, replaces only B002 ($35+$50=$85)",
              b_claims == [("M1", 35.0), ("M1", 50.0)], str(b_claims))

        # 5. Conform facilities: B28 CHOW + CB15/D13 simultaneous shared NPI
        facs = db.execute("SELECT ccn, canonical_id, chow_from_ccn FROM c_facility ORDER BY ccn").fetchall()
        chow_row = [r for r in facs if r[0] == "360099"]
        sim_rows = [r for r in facs if r[0] in ("360002", "360003")]
        check("Conform B28 links sequential CHOW CCN 360099 -> 360001", chow_row == [("360099", "F1", "360001")], str(chow_row))
        check("Conform CB15/D13 keeps simultaneous shared-NPI sites 360002 & 360003 separate",
              len(sim_rows) == 2 and all(r[2] == "" for r in sim_rows), str(sim_rows))

        # 6. Conform Part D (B44 + CB21/D19), FIN (CB20), MDS (CB23 + CB08)
        rx_active = db.execute("SELECT pharmacy_id, ndc, bene_paid FROM c_rx WHERE status='active' ORDER BY pharmacy_id").fetchall()
        rx_rev = db.execute("SELECT count(*) FROM c_rx WHERE status='reversed'").fetchone()[0]
        check("Conform B44 + CB21/D19 keeps both pharmacy fills with same Rx ref and nets reversal",
              len(rx_active) == 2 and rx_rev == 1, f"active={rx_active}, rev={rx_rev}")
        fin_rev = db.execute("SELECT report_date, revenue_medicare FROM c_fin WHERE facility_id='F1' AND quarter='2025Q3'").fetchone()
        check("Conform CB20 keeps downward restatement ($750) over stale replay ($1000)",
              fin_rev == ("2025-11-15", 750.0), str(fin_rev))
        mds_rows = db.execute("SELECT assessment_id, a2300, submission_date FROM c_mds ORDER BY a2300").fetchall()
        check("Conform CB08 + CB23 drops conflicted MDS_BAD and orders clinical A2300 vs submission_date independently",
              mds_rows == [("MDS_OLD_LATE", "2025-10-05", "2025-11-10"), ("MDS_NEW", "2025-10-20", "2025-10-21")],
              str(mds_rows))

        # 7. Analytic: CB14/D11 3-leg A->B->A transfer, B08 planned readmit, CB13 boundary transition, CB01/CB24 capitation
        ip_stays = db.execute("SELECT admit, discharge, facilities, transfers, planned, round(paid,2) FROM a_stay WHERE kind='IP' ORDER BY admit").fetchall()
        check("Analytic CB14/D11 stitches 3-leg A->B->A out-of-order transfer ($12k) + marks B08 planned readmit",
              ip_stays == [("2025-10-05", "2025-10-08", "360001 360002 360001", 2, 0, 12000.0),
                           ("2025-10-18", "2025-10-20", "360001", 0, 1, 2500.0)],
              str(ip_stays))
        sf = {r[0]: r[1] for r in db.execute("SELECT flag_code, count(*) FROM a_stay_flags GROUP BY 1")}
        check("Analytic flags B08 planned 30d readmit & CB13 boundary transition separately from B27",
              sf.get("B08-PLANNED-30D-READMIT", 0) == 1 and sf.get("CB13-BOUNDARY-DAY-TRANSITION", 0) == 1 and sf.get("B27-INTERIOR-OVERLAP", 0) == 0,
              str(sf))
        cap_m1_oct = db.execute("SELECT rate_cell, round(cap, 2) FROM a_cap_cell WHERE member='M1' AND ym='2025-10' ORDER BY rate_cell").fetchall()
        check("Analytic CB01/D01 preserves zero-net rate-cell swap in a_cap_cell (CELL_A=0, CELL_B=900)",
              cap_m1_oct == [("CELL_A", 0.0), ("CELL_B", 900.0)], str(cap_m1_oct))
        cb24 = db.execute("SELECT entity_id FROM c_recon_flags WHERE flag_code='CB24-CAP-CELL-MISMATCH'").fetchall()
        check("Analytic CB24 flags M3 rate-cell mismatch (CELL_Z never on roster) with 0 false positives on M1",
              cb24 == [("M3|2025-11",)], str(cb24))

        # 8. Semantic Layer: S1..S4 surfaces witnessed & live cross-join sl.plan() matches work.db
        surfs = dict(st.execute("SELECT entity, witness FROM sem_surfaces WHERE tier IN ('S1','S2','S3','S4')").fetchall())
        check("Semantic Layer: all 4 output surfaces S1..S4 pass S0 equivalence witness",
              len(surfs) == 4 and all(v == "passed" for v in surfs.values()), str(surfs))
        res = sl.plan(st, {"measures": ["gw_paid_total"], "dimensions": ["gw_rate_cell"],
                           "known_at": "2026-01-01T00:00:00Z", "audience": "internal"}, record=False)
        work_paid = round(db.execute("SELECT sum(paid) FROM c_claim").fetchone()[0], 2)
        sem_paid = round(sum(r["gw_paid_total"] for r in res.get("rows", [])), 2)
        check("Semantic Layer: live claim->member join query (gw_paid_total by gw_rate_cell) matches c_claim to the penny",
              res.get("status") == "answered" and abs(sem_paid - work_paid) < 0.01,
              f"status={res.get('status')}, sem={sem_paid}, work={work_paid}")

        # 9. Metadata offline verifier negative test (missing/tampered fails cleanly)
        bad_meta = os.path.join(tmp, "bad_meta")
        os.makedirs(bad_meta, exist_ok=True)
        p_ver = subprocess.run([sys.executable, os.path.join(GW, "fetch_metadata.py"),
                                "--out", bad_meta, "--verify-only"], capture_output=True, text=True)
        check("Metadata --verify-only fails non-zero on missing shelf without network", p_ver.returncode == 1,
              f"rc={p_ver.returncode}")
        db.close()
        st.close()

    passed = sum(1 for _, ok, _ in checks if ok)
    failed = sum(1 for _, ok, _ in checks if not ok)
    print(f"\n{len(checks)} checks, {passed} passed, {failed} failed")
    return 1 if failed else 0


class argparse_ns:
    def __init__(self, **kw):
        self.__dict__.update(kw)


if __name__ == "__main__":
    sys.exit(run_tests())
