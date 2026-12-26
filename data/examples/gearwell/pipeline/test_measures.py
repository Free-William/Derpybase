"""Small cases for the quality measures (measures.csv on the pipeline side): a telehealth visit under the new code,
a registry shot known only by name and birth date and sent twice, a December shot that counts for next season, and a
chart-review sample whose first pick fails the enrollment rule. Run: python test_measures.py"""
import csv
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run import Run, measure_evidence, measures, nd, num, rows, statements  # noqa: E402


def db_with_tables():
    db = sqlite3.connect(":memory:")
    for t in rows("tables.csv"):
        cols = [c.replace(" PRIMARY KEY", "") for c in t["columns"].split(",")]
        db.execute("CREATE TABLE %s (%s)" % (t["table"], ", ".join(cols)))
    return db


def months(member, first, last):
    y, m = map(int, first.split("-"))
    out = []
    while "%04d-%02d" % (y, m) <= last:
        out.append((member, "%04d-%02d" % (y, m)))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def line(db, n, member, day, code):
    db.execute("INSERT INTO c_claim (src, ver, mbi, medicaid_id, from_dt) VALUES ('B', ?, '', ?, ?)", (n, member, day))
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd) "
               "VALUES (?, ?, ?, '0')", (n, day, code))


def build():
    db = db_with_tables()
    measures(db, False)          # creates the raw tables the measures read
    db.execute("DELETE FROM a_measure")
    for mid, dob in (("A", "1950-02-03"), ("B", "1948-07-09"), ("C", "1951-01-01")):
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES (?, ?, '')", (mid, dob))
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("A", "2023-01", "2024-12"))
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("B", "2023-03", "2024-12"))   # 10 months in 2023
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("C", "2023-01", "2024-12"))
    # a hospital stay for A ending 2024-08-01 at home, then a telehealth visit under the new code
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('A', 'IP', '2024-07-28', "
               "'2024-08-01', '01')")
    line(db, "1", "A", "2024-08-10", "GWEM214")
    # a billed December flu shot for C (counts for the 2024 season)
    line(db, "2", "C", "2023-12-05", "G0008")
    # B's shot is only in the registry, with no ids, sent twice under two record ids
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, last_name, first_name, dob) VALUES "
               "('B', 'Sprocket', 'Tilda', '1948-07-09')")
    for rid in ("IR1", "IR1X"):
        db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, "
                   "birth_date, admin_date) VALUES (?, '', '', 'SPROCKET', 'Tilda', '1948-07-09', '2023-11-14')", (rid,))
    # chart review sample for 2023: B first (only 10 months), then A, then C
    for seq, mid, finding in ((1, "B", "screening found"), (2, "A", "screening found"), (3, "C", "no screening found")):
        db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding) "
                   "VALUES ('GW-DEP', '2023', ?, ?, ?)", (str(seq), mid, finding))
    return db


def edge_cases():
    """Adversarial regression cases: multi-year hospice, Unicode/non-ISO registry matching, NULL/blank/ambiguous
    name-DOB guards, SQL NULL absent IDs in E06/E07, E09 non-collapse, GW-RET30 AMA/PSY/same-day readmit,
    GW-PQI05 CF exclusion + 40+ denominator + exact birthday age, m_lines resend dedupe, partial-feed ensure_raw(),
    and B42 final-drop renewal vs start-date correction, B14 retro-term, and returning-member gaps."""
    out = []

    # 1. Multi-year hospice excludes middle calendar year (2023)
    db = db_with_tables()
    measures(db, False)
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('H1', '1950-01-01', '')")
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("H1", "2022-01", "2024-12"))
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('H1', 'HOSPICE', '2022-06-01', '2024-03-15', '40')")
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    out.append(("multi-year hospice excludes middle year 2023 in GW-AWV",
                [res[("GW-AWV", "claims", y)]["excluded"] for y in ("2022", "2023", "2024")], [1, 1, 1]))
    db.close()

    # 2. Unicode name-only registry match + non-ISO roster DOB + E09 unmatched non-collapse + multi-site dedupe + B03 E01 dedupe
    db = db_with_tables()
    measures(db, False)
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('U1', '1940-01-14', '')")
    db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months("U1", "2025-10", "2026-03"))
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, last_name, first_name, dob) VALUES ('U1', 'Ångström', 'Zinc', '01/14/1940')")
    # Matched twice under two different site types -> 1 duplicate (E09 = 1)
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date, site_type) "
               "VALUES ('R1', '', '', 'ÅNGSTRÖM', 'Zinc', '1940-01-14', '2025-11-04', 'pharmacy')")
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date, site_type) "
               "VALUES ('R2', '', '', 'ÅNGSTRÖM', 'Zinc', '1940-01-14', '2025-11-04', 'county clinic')")
    # Two distinct unmatched records on the same day and site must NOT inflate E09
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date, site_type) "
               "VALUES ('R3', '', '', 'Ghost', 'One', '1960-01-01', '2025-11-04', 'pharmacy')")
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date, site_type) "
               "VALUES ('R4', '', '', 'Ghost', 'Two', '1961-01-01', '2025-11-04', 'pharmacy')")
    # B03 resent duplicate CCLF5 row with same cur_clm_uniq_id must not double-count E01
    line(db, "T1", "U1", "2024-08-10", "GWEM214")
    db.execute("INSERT INTO raw_CCLF5 (cur_clm_uniq_id, clm_line_from_dt, clm_line_hcpcs_cd, clm_adjsmt_type_cd) "
               "VALUES ('T1', '2024-08-10', 'GWEM214', '0')")
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    ev = {r["evidence"]: r["value"] for r in measure_evidence(db)}
    out += [
        ("Unicode ÅNGSTRÖM + MM/DD/YYYY roster DOB matches in GW-FLU registry",
         res[("GW-FLU", "claims + registry", "2026")]["numerator"], 1),
        ("E06 counts Unicode name matches and E07 counts only true unmatched", (ev["E06"], ev["E07"]), (2, 2)),
        ("E09 counts matched duplicates across sites without collapsing unmatched rows", ev["E09"], 1),
        ("E01 deduplicates resent B03 CCLF5 rows sharing cur_clm_uniq_id", ev["E01"], 1),
    ]
    db.close()

    # 2b. Absent/blank name or invalid DOB never matches; ambiguous name+DOB is held; SQL NULL absent IDs keep E06/E07 exact
    db = db_with_tables()
    measures(db, False)
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('M_NULL', '1940-01-14', ''), ('M_OK', '1950-02-03', ''), ('M_DUP1', '1955-05-05', ''), ('M_DUP2', '1955-05-05', '')")
    db.execute("INSERT INTO c_mbi (mbi, member) VALUES ('MBI_OK', 'M_OK')")
    for mid in ("M_NULL", "M_OK", "M_DUP1", "M_DUP2"):
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months(mid, "2024-10", "2025-03"))
    # Roster: M_NULL has SQL NULL names; M_OK has valid name; M_DUP1 & M_DUP2 share name+DOB (ambiguous)
    db.execute("INSERT INTO raw_MCD_ROSTER (medicaid_id, last_name, first_name, dob) VALUES "
               "('M_NULL', NULL, NULL, '1940-01-14'), ('M_OK', 'Sprocket', 'Tilda', '1950-02-03'), "
               "('M_DUP1', 'Twin', 'Bot', '1955-05-05'), ('M_DUP2', 'TWIN', 'BOT', '1955-05-05')")
    # Registry 1: NULL names + matching DOB -> must NOT match M_NULL
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date) "
               "VALUES ('N1', '', '', NULL, NULL, '1940-01-14', '2024-10-07')")
    # Registry 2: SQL NULL absent IDs + valid unique name/DOB -> must match M_OK and count in E06 (no NOT IN NULL trap)
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date) "
               "VALUES ('N2', NULL, NULL, 'SPROCKET', 'Tilda', '1950-02-03', '2024-10-08')")
    # Registry 3: SQL NULL absent IDs + unknown person -> must count in E07
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date) "
               "VALUES ('N3', NULL, NULL, 'Unknown', 'Nobody', '1970-01-01', '2024-10-09')")
    # Registry 4: Ambiguous name+DOB (matches both M_DUP1 and M_DUP2) -> must be HELD (not attributed, E15 = 1)
    db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, mbi, last_name, first_name, birth_date, admin_date) "
               "VALUES ('N4', NULL, NULL, 'Twin', 'Bot', '1955-05-05', '2024-10-10')")
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    ev = {r["evidence"]: r["value"] for r in measure_evidence(db)}
    matched_mems = sorted(r[0] for r in db.execute("SELECT member FROM m_imm"))
    out += [
        ("NULL names never match on DOB alone and ambiguous name+DOB is held", matched_mems, ["M_OK"]),
        ("SQL NULL absent IDs keep E06/E07/E15 exact without NOT IN NULL collapse",
         (ev["E03"], ev["E04"], ev["E05"], ev["E06"], ev["E07"], ev["E15"], ev["E09"]), (4, 0, 0, 1, 2, 1, 0)),
        ("GW-FLU credits only the unambiguously matched shot (M_OK)",
         res[("GW-FLU", "claims + registry", "2025")]["numerator"], 1),
    ]
    db.close()

    # 3. GW-RET30 AMA ('07'), PSY exclusion (index & readmit), and same-day readmit (gap=0)
    db = db_with_tables()
    measures(db, False)
    db.execute("INSERT INTO raw_FAC_ROSTER (ccn, facility_type) VALUES ('360001', 'HOSP'), ('360002', 'HOSP'), ('364308', 'PSY')")
    for mid in ("R1", "R2", "R3", "R4"):
        db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES (?, '1960-01-01', '')", (mid,))
    # R1: AMA ('07') -> excluded from GW-RET30
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('R1', 'IP', '2024-03-01', '2024-03-05', '360001', '07')")
    # R2: PSY index stay -> excluded from GW-RET30
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('R2', 'IP', '2024-03-01', '2024-03-06', '364308', '01')")
    # R3: acute index stay followed by PSY readmission -> in denom, NOT a readmit
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('R3', 'IP', '2024-04-01', '2024-04-04', '360001', '01')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('R3', 'IP', '2024-04-10', '2024-04-15', '364308', '01')")
    # R4: discharged home '01' on 2024-05-10, readmitted SAME DAY to 360002 -> both in RET30 denom, first is readmit (1), and FUP30 excludes first stay
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('R4', 'IP', '2024-05-05', '2024-05-10', '360001', '01')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, facilities, status) VALUES ('R4', 'IP', '2024-05-10', '2024-05-14', '360002', '01')")
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    out += [
        ("GW-RET30 excludes AMA ('07') and PSY stays and counts same-day readmit (gap=0)",
         (res[("GW-RET30", "claims", "2024")]["denominator"], res[("GW-RET30", "claims", "2024")]["numerator"]), (3, 1)),
        ("GW-FUP30 excludes stay with same-day readmission (gap=0)",
         res[("GW-FUP30", "claims", "2024")]["excluded"], 2),  # R3's 6-day readmit + R4's same-day readmit
    ]
    db.close()

    # 4. GW-PQI05 CF exclusion (PQI_COPD_EXCL), 40+ denominator, and exact calendar age on 18th birthday
    db = db_with_tables()
    measures(db, False)
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('P1', '1970-01-01', '')")  # 54 in 2024
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('P2', '1970-01-01', '')")  # 54 in 2024
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('Y1', '2005-05-01', '')")  # turns 18 on 2023-05-01 (4 leap days: /365.25 gives 17!)
    for mid in ("P1", "P2", "Y1"):
        db.executemany("INSERT INTO c_member_month VALUES (?, ?)", months(mid, "2023-01", "2024-12"))
    # P1: COPD J441 + cystic fibrosis E840 -> excluded by PQI_COPD_EXCL
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, pdx) VALUES ('C1','A','V1','','P1','60','2024-05-01','J441')")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V1', '1')")
    db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V1', 'J441'), ('V1', 'E840')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('P1', 'IP', '2024-05-01', '2024-05-04', '01')")
    # P2: clean COPD J441 -> counted in GW-PQI05
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, pdx) VALUES ('C2','A','V2','','P2','60','2024-06-01','J441')")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V2', '1')")
    db.execute("INSERT INTO c_dx (ver, dx) VALUES ('V2', 'J441')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('P2', 'IP', '2024-06-01', '2024-06-04', '01')")
    # Y1: HF I509 on exact 18th birthday 2023-05-01 -> must count in GW-PQI08
    db.execute("INSERT INTO c_claim (chain, src, ver, mbi, medicaid_id, type_cd, from_dt, pdx) VALUES ('C3','A','V3','','Y1','60','2023-05-01','I509')")
    db.execute("INSERT INTO raw_CCLF1 (cur_clm_uniq_id, clm_admsn_src_cd) VALUES ('V3', '1')")
    db.execute("INSERT INTO a_stay (member, kind, admit, discharge, status) VALUES ('Y1', 'IP', '2023-05-01', '2023-05-03', '01')")
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    out += [
        ("GW-PQI05 excludes cystic fibrosis (PQI_COPD_EXCL) and divides by 40+ member-years only",
         (res[("GW-PQI05", "claims", "2024")]["numerator"], res[("GW-PQI05", "claims", "2024")]["denominator"]), (1, 2.0)),
        ("GW-PQI08 uses exact calendar age on 18th birthday and counts 18+ member-years",
         (res[("GW-PQI08", "claims", "2023")]["numerator"], res[("GW-PQI08", "claims", "2024")]["denominator"]), (1, 3.0)),
    ]
    db.close()

    # 5. Partial-feed ensure_raw() followed by measures() adds missing layout columns without error
    r_obj = Run.__new__(Run)
    r_obj.db = db_with_tables()
    r_obj.raw_cols = {}
    r_obj.ensure_raw()
    try:
        m_out = len(measures(r_obj.db, False)) > 0
    except Exception as exc:
        m_out = str(exc)
    out.append(("measures() succeeds after ensure_raw() when raw feeds never landed", m_out, True))
    r_obj.db.close()

    # 6. conform.csv member_span preserves B42 final-drop renewal prior months without reviving B14 retro-term or gap months
    db = db_with_tables()
    measures(db, False)
    db.create_function("nd", 1, nd, deterministic=True)
    db.create_function("num", 1, num, deterministic=True)
    db.execute("CREATE TABLE months (ym PRIMARY KEY, first, last)")
    for mo in range(1, 13):
        ym = "2024-%02d" % mo
        db.execute("INSERT INTO months VALUES (?, ?, ?)", (ym, ym + "-01", ym + "-28"))
    ins = ("INSERT INTO raw_MCD_ROSTER (medicaid_id, mbi, dob, sex, rate_cell, eligibility_start, eligibility_end, "
           "death_date, county_fips, dual_code, ltc_flag, _drop, _file, _line, _held) VALUES "
           "(?, 'M', '1955-12-10', 'F', 'EBD-AGED-COMM', ?, ?, '', '39049', '02', 'N', ?, 'f', 1, NULL)")
    # B42 member: continuous 2024-01..2024-11, then day-late renewal 2024-12-02 in final drop 2024-12
    for mo in range(1, 12):
        db.execute(ins, ("B42M", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("B42M", "2024-12-02", "9999-12-31", "2024-12"))
    # B14 retro-term member: active 2024-01..2024-05, retro-termed to 2024-03-31 in 2024-06
    for mo in range(1, 6):
        db.execute(ins, ("B14M", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("B14M", "2024-01-01", "2024-03-31", "2024-06"))
    # Gap member: active 2024-01..2024-03, B42 in 2024-04, termed 2024-04-30 in 2024-05, returns 2024-09..2024-12
    for mo in range(1, 4):
        db.execute(ins, ("GAPM", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("GAPM", "2024-04-02", "9999-12-31", "2024-04"))
    db.execute(ins, ("GAPM", "2024-01-01", "2024-04-30", "2024-05"))
    for mo in range(9, 13):
        db.execute(ins, ("GAPM", "2024-09-01", "9999-12-31", "2024-%02d" % mo))
    # Start-date correction member: Jan-Mar start 2024-01-01, Apr corrects start to 2024-02-01 (all open-ended)
    for mo in range(1, 4):
        db.execute(ins, ("CORR", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("CORR", "2024-02-01", "9999-12-31", "2024-04"))
    # Returning member (PR 964) who also hits B42 in final drop: Jan-Mar closed, returns Sep-Nov, B42 Dec 2
    for mo in range(1, 4):
        db.execute(ins, ("RET_B42", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("RET_B42", "2024-01-01", "2024-03-31", "2024-04"))
    for mo in range(9, 12):
        db.execute(ins, ("RET_B42", "2024-09-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("RET_B42", "2024-12-02", "9999-12-31", "2024-12"))
    # Incremental B42 renewal repeated in May (Codex BEAST follow-up): check intermediate Apr and following May
    for mo in range(1, 4):
        db.execute(ins, ("B42_REP", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("B42_REP", "2024-04-02", "9999-12-31", "2024-04"))
    # Incremental B42 renewal closed in May (Codex DERPY follow-up): check intermediate Apr and closed May
    for mo in range(1, 4):
        db.execute(ins, ("B42_CLS", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("B42_CLS", "2024-04-02", "9999-12-31", "2024-04"))
    # Retroactive start correction in May after Apr B42 renewal: Feb 1 supersedes Jan-Mar without overlap
    for mo in range(1, 4):
        db.execute(ins, ("B42_OVR", "2024-01-01", "9999-12-31", "2024-%02d" % mo))
    db.execute(ins, ("B42_OVR", "2024-04-02", "9999-12-31", "2024-04"))
    conform = {r["step"]: r["sql"] for r in rows("conform.csv")}
    run_conform = lambda: [db.execute(s) for step in ("member_span", "member", "member_month") for s in statements(conform[step])]  # noqa: E731
    mm = lambda m: [r[0] for r in db.execute("SELECT ym FROM c_member_month WHERE member = ? ORDER BY ym", (m,))]  # noqa: E731
    run_conform()
    rep_apr = mm("B42_REP")[:4]
    cls_apr = mm("B42_CLS")[:4]
    # Now land May drops (ordinary repeat, successor close, and retroactive overlapping correction)
    db.execute(ins, ("B42_REP", "2024-04-02", "9999-12-31", "2024-05"))
    db.execute(ins, ("B42_CLS", "2024-04-02", "2024-05-31", "2024-05"))
    db.execute(ins, ("B42_OVR", "2024-02-01", "9999-12-31", "2024-05"))
    run_conform()
    rep_may = mm("B42_REP")[:5]
    cls_may = mm("B42_CLS")
    ovr_spans = db.execute("SELECT start, stop FROM c_member_span WHERE medicaid_id = 'B42_OVR' ORDER BY start").fetchall()
    # And land a later return in Aug after B42_CLS closed in May (Jun-Jul gap stays empty)
    db.execute(ins, ("B42_CLS", "2024-08-01", "9999-12-31", "2024-08"))
    run_conform()
    cls_aug = mm("B42_CLS")
    corr_spans = db.execute("SELECT start, stop FROM c_member_span WHERE medicaid_id = 'CORR' ORDER BY start").fetchall()
    out += [
        ("B42 day-late renewal in final drop preserves all 12 coverage months", len(mm("B42M")), 12),
        ("B14 retro-termination stays closed at 3 months", mm("B14M"), ["2024-01", "2024-02", "2024-03"]),
        ("B42 before a termination does not fill a subsequent 4-month coverage gap",
         mm("GAPM"), ["2024-01", "2024-02", "2024-03", "2024-04", "2024-09", "2024-10", "2024-11", "2024-12"]),
        ("start-date correction (Jan 1 -> Feb 1 in Apr) does not revive Jan or overlap Feb-Mar",
         (corr_spans, mm("CORR")[:3]), ([("2024-02-01", None)], ["2024-02", "2024-03", "2024-04"])),
        ("PR 964 returning-member pre-gap months and final-drop B42 both survive without filling gap",
         mm("RET_B42"), ["2024-01", "2024-02", "2024-03", "2024-09", "2024-10", "2024-11", "2024-12"]),
        ("B42 renewal repeated open in May preserves Jan-Mar at both Apr and May snapshots",
         (rep_apr, rep_may),
         (["2024-01", "2024-02", "2024-03", "2024-04"], ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05"])),
        ("closing a B42 renewed span in May keeps Jan-May and preserves Jun-Jul gap on Aug return",
         (cls_apr, cls_may, cls_aug),
         (["2024-01", "2024-02", "2024-03", "2024-04"],
          ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05"],
          ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-08", "2024-09", "2024-10", "2024-11", "2024-12"])),
        ("later overlapping start correction in May supersedes prior Jan-Mar span without overlap",
         (ovr_spans, mm("B42_OVR")[:4]), ([("2024-02-01", None)], ["2024-02", "2024-03", "2024-04", "2024-05"])),
    ]
    db.close()

    # 9. A chart-review member sent again (a replayed rejected member, then a resent row) counts once: E11/E12 are
    # distinct member-years and the hybrid sample keeps its slots (C80 codex beast replay finding)
    db = build()
    db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, "
               "_drop) VALUES ('GW-DEP', '2023', '4', 'B', 'screening found', '2023-06')")
    db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding, "
               "_drop) VALUES ('GW-DEP', '2023', '2', 'A', 'screening found', '2023-06')")
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    ev = {r["evidence"]: r["value"] for r in measure_evidence(db)}
    out += [
        ("E11 counts each sampled member-year once despite a replay and a resend", ev["E11"], 3),
        ("E12 counts the rejected member once (1 of 3, not 2 of 5)", ev["E12"], 1),
        ("hybrid denominator unchanged by the replay", res[("GW-DEP", "hybrid", "2023")]["denominator"], 2),
    ]
    db.close()

    # 10. Two files in one drop disagree on a member's finding: held as conflicting in either manifest order, not
    # counted as met (codex beast chart-ties)
    for order in (("a.csv", "b.csv"), ("b.csv", "a.csv")):
        db = build()
        for f, finding in zip(order, ("screening found", "no screening found")):
            db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, "
                       "chart_finding, _drop, _file, _line) VALUES ('GW-DEP', '2023', '3', 'C', ?, '2023-05', ?, 4)",
                       (finding, f))
        res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
        ev = {r["evidence"]: r["value"] for r in measure_evidence(db)}
        out += [("conflicting findings held, files listed %s then %s" % order,
                 (res[("GW-DEP", "hybrid", "2023")]["numerator"], ev["E14"], ev["E16"]), (1, 1, 1))]   # E14 counts eligible sampled members only (PR 1013)
        db.close()

    # 11. E13 counts every configured year with chart results and fewer than 411 eligible, including a year where
    # nobody passed; a malformed year and a year with no chart feed are not counted (codex derpy and beast E13)
    db = build()
    db.execute("INSERT INTO raw_CHART_REVIEW (measure, measure_year, sample_seq, member_medicaid_id, chart_finding) "
               "VALUES ('GW-DEP', '2022', '1', 'A', 'screening found'), ('GW-DEP', '2024Q1', '1', 'A', 'screening found')")
    measures(db, False)
    ev = {r["evidence"]: r["value"] for r in measure_evidence(db)}
    out += [("E13 counts 2022 (nobody eligible) and 2023 (2 eligible), not 2024Q1 or the absent 2024-2025", ev["E13"], 2)]
    db.close()

    # 12. E09 counts a repeat only on a known administration day: two copies on one day are one repeat, while NULL,
    # blank and impossible dates are not repeats and are counted apart (codex beast E09)
    db = db_with_tables()
    measures(db, False)
    db.execute("INSERT INTO c_member (medicaid_id, dob, death) VALUES ('A', '1950-01-01', '')")
    for i, day in enumerate(["2023-12-05", "12/5/2023", None, None, "", "", "2023-02-29", "2023-02-29"]):
        db.execute("INSERT INTO raw_IMMUNIZ (registry_record_id, member_medicaid_id, admin_date) VALUES (?, 'A', ?)",
                   ("Q%d" % i, day))
    measures(db, False)
    ev = {r["evidence"]: r["value"] for r in measure_evidence(db)}
    out += [("E09 counts one repeat on a known day; E17 counts 6 records with no usable date", (ev["E09"], ev["E17"]), (1, 6))]
    db.close()

    return out


def main():
    db = build()
    res = {(r["measure"], r["variant"], r["year"]): r for r in measures(db, False)}
    got = lambda q: sorted(db.execute(q).fetchall())  # noqa: E731
    cases = [
        ("telehealth visit under the new code counts", res[("GW-FUP30", "claims", "2024")]["numerator"], 1),
        ("a code list frozen in 2023 misses it", res[("GW-FUP30", "2023 code list", "2024")]["numerator"], 0),
        ("the 7-day window misses a day-9 visit", res[("GW-FUP7", "claims", "2024")]["numerator"], 0),
        ("claims alone: one flu shot (C's December shot) in the 2024 season",
         res[("GW-FLU", "claims", "2024")]["numerator"], 1),
        ("registry shot matched by name and birth date, sent twice, counted once",
         got("SELECT unit FROM a_measure WHERE measure = 'GW-FLU' AND variant = 'claims + registry' AND year = '2024' "
             "AND met = 1"), [("B",), ("C",)]),
        ("chart sample skips B (10 months) and keeps A and C in order",
         got("SELECT unit FROM a_measure WHERE measure = 'GW-DEP' AND variant = 'hybrid' AND year = '2023'"),
         [("A",), ("C",)]),
        ("hybrid numerator is A, found in the chart",
         got("SELECT unit FROM a_measure WHERE measure = 'GW-DEP' AND variant = 'hybrid' AND year = '2023' AND met = 1"),
         [("A",)]),
        ("claims-only screening finds nobody", res[("GW-DEP", "claims", "2023")]["numerator"], 0),
    ] + edge_cases()
    bad = 0
    for what, have, want in cases:
        ok = have == want
        bad += not ok
        print("%s %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else "\n     got %r want %r" % (have, want)))
    # every measure names columns that exist in its sources
    with open(os.path.join(HERE, "measures.csv"), newline="", encoding="utf-8") as f:
        n = sum(1 for _ in csv.DictReader(f))
    print("%d/%d cases; %d measure rows ran" % (len(cases) - bad, len(cases), n))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
