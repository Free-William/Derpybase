# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Blind second-family reality contradictions (Antigravity on DERPY) for Gearwell Integrated Care.

Planted strictly blind before reading pipeline/reality/rows/ or spec/reality_*.csv.
Uses its own independent RNG stream and appends after all other claims and reality_claims()
so every pre-existing staging row remains byte-identical."""
import datetime as dt
import random

import sim

D = dt.date


def _enrolled_window(w, m, start_ym, end_ym):
    """True if robot m is active across every month in [start_ym, end_ym] and alive through end_ym."""
    if m.get("death") and sim.ym_of(m["death"]) <= end_ym:
        return False
    ym = start_ym
    while ym <= end_ym:
        if not w.active(m, ym):
            return False
        ym = sim.add_months(ym, 1)
    return True


def _has_ip_overlap(w, mid, a, b):
    for c in w.claims:
        if c["mid"] == mid and c["type"] == "IP":
            if c["from"] <= b and c["thru"] >= a:
                return True
    return False


def _pick_member(candidates, used, rng):
    pool = [m for m in candidates if m["mid"] not in used]
    if not pool:
        raise RuntimeError("No eligible sample robot left for blind reality scenario")
    m = rng.choice(pool)
    used.add(m["mid"])
    return m


def _ip_claim(cid, m, hosp, frm, thru, dx, px, drg, status, amt, scenario, admit_type="1", admit_src="1"):
    days = max(1, (thru - frm).days)
    return {
        "cid": cid,
        "mid": m["mid"],
        "type": "IP",
        "fac": hosp["fac_id"],
        "from": frm,
        "thru": thru,
        "dx": dx,
        "px": px,
        "drg": drg,
        "status": status,
        "admit_type": admit_type,
        "admit_src": admit_src,
        "bill_type": "111",
        "freq": "1",
        "days": days,
        "allowed": amt,
        "paid": amt,
        "lines": [("0120", frm, days, round(amt * 0.65, 2)), ("0360" if px else "0300", frm, 1, round(amt * 0.35, 2))],
        "reality": scenario,
        "blind_scenario": scenario,
    }


def _op_claim(cid, m, fac, frm, thru, dx, px, bill_type, status, rev, amt, scenario):
    return {
        "cid": cid,
        "mid": m["mid"],
        "type": "OP",
        "fac": fac["fac_id"],
        "from": frm,
        "thru": thru,
        "dx": dx,
        "px": px,
        "drg": "",
        "status": status,
        "admit_type": "",
        "admit_src": "",
        "bill_type": bill_type,
        "freq": bill_type[2],
        "days": max(1, (thru - frm).days),
        "allowed": amt,
        "paid": round(amt * 0.8, 2),
        "lines": [(rev, frm, 1, amt)],
        "reality": scenario,
        "blind_scenario": scenario,
    }


def _pb_claim(cid, m, clin, svc, code, pos, day, dx, amt, scenario):
    return {
        "cid": cid,
        "mid": m["mid"],
        "type": "PB",
        "fac": None,
        "clin": clin["clin_id"],
        "svc": svc,
        "code": code,
        "pos": pos,
        "units": 1,
        "ra": True,
        "from": day,
        "thru": day,
        "dx": dx,
        "px": [],
        "allowed": amt,
        "paid": round(amt * 0.8, 2),
        "lines": [],
        "reality": scenario,
        "blind_scenario": scenario,
    }


def plant(w, sample):
    """Plant 10 blind reality-contradiction scenarios on distinct sample robots without touching w.rng or w.seq."""
    rng = random.Random(int(w.s["seed"]) * 13 + 97)
    sample_members = sorted([m for m in w.members if m["mid"] in sample], key=lambda m: m["mid"])
    # Exclude robots already carrying base reality claims so scenarios do not collide on the same member
    used = {c["mid"] for c in getattr(w, "reality", [])}
    hosps = sorted(w.fac_by_kind["HOSP"], key=lambda f: f["fac_id"])
    dials = sorted(w.fac_by_kind["DIAL"], key=lambda f: f["fac_id"])
    seq = [0]

    def next_cid():
        seq[0] += 1
        return "BGA%06d" % seq[0]

    claims = []
    cases = []

    def add_case(code, title, m, cs, expected_flag):
        for c in cs:
            claims.append(c)
        cases.append({
            "scenario": code,
            "title": title,
            "member_id": m["mid"],
            "robot_name": "%s %s %s" % (m["first"], m["model"], m["last"]),
            "mbi": m["mbi"],
            "dob": m["dob"].isoformat(),
            "sex": "F" if m["sex"] == "2" else "M",
            "death_date": m["death"].isoformat() if m["death"] else "",
            "internal_claim_ids": "|".join(c["cid"] for c in cs),
            "cclf_claim_ids": "",  # populated when rendered with final cur_clm_uniq_id values
            "first_day": min(c["from"] for c in cs).isoformat(),
            "last_day": max(c["thru"] for c in cs).isoformat(),
            "codes": "; ".join(
                "%s:%s:%s" % (
                    c["type"],
                    ",".join(c["dx"]),
                    ",".join(c.get("px") or ([c["code"]] if c.get("code") else [])),
                )
                for c in cs
            ),
            "what_should_be_flagged": expected_flag,
        })

    # AG01: Left above-knee amputation followed 90 days later by left toe fracture and left foot ulcer care
    m1 = _pick_member(
        [m for m in sample_members if _enrolled_window(w, m, (2023, 6), (2025, 6)) and "AMP" not in m["conds"]],
        used, rng,
    )
    h1 = m1["home_hosp"]
    c1a = _ip_claim(next_cid(), m1, h1, D(2024, 2, 10), D(2024, 2, 15), ["E1152", "I70262"], ["0Y6D0Z1"], "239", "01", 18400.00, "AG01")
    c1b = _pb_claim(next_cid(), m1, w.pcp_at(m1, (2024, 5)), "OFFICE", "GWEM213", "11", D(2024, 5, 15), ["S92912A", "L97521"], 92.00, "AG01")
    add_case(
        "AG01", "Left foot/toe care after left above-knee amputation", m1, [c1a, c1b],
        "Distal left toe fracture (S92912A) and left foot ulcer (L97521) treated on PB GWEM213 90 days after left above-knee detachment (0Y6D0Z1).",
    )

    # AG02: Gallbladder completely resected twice (open then laparoscopic 14 months later)
    m2 = _pick_member(
        [m for m in sample_members if _enrolled_window(w, m, (2023, 1), (2025, 6))],
        used, rng,
    )
    h2 = m2["home_hosp"]
    c2a = _ip_claim(next_cid(), m2, h2, D(2023, 3, 10), D(2023, 3, 13), ["K8000"], ["0FT40ZZ"], "418", "01", 14200.00, "AG02")
    c2b = _ip_claim(next_cid(), m2, h2, D(2024, 5, 20), D(2024, 5, 22), ["K8010"], ["0FT44ZZ"], "419", "01", 11800.00, "AG02")
    add_case(
        "AG02", "Second total cholecystectomy (open then laparoscopic)", m2, [c2a, c2b],
        "Unpaired organ (gallbladder) totally resected twice: open resection (0FT40ZZ) in 2023-03 followed by laparoscopic resection (0FT44ZZ) in 2024-05.",
    )

    # AG03: Prostate resection & prostate cancer/BPH on a confirmed female robot (sex=2)
    m3 = _pick_member(
        [m for m in sample_members if m["sex"] == "2" and _enrolled_window(w, m, (2023, 6), (2025, 6))],
        used, rng,
    )
    h3 = m3["home_hosp"]
    c3a = _ip_claim(next_cid(), m3, h3, D(2024, 4, 8), D(2024, 4, 10), ["N401", "C61"], ["0VT08ZZ"], "714", "01", 9600.00, "AG03")
    add_case(
        "AG03", "Prostate resection on female robot", m3, [c3a],
        "Male-only diagnosis (N401 BPH, C61 prostate cancer) and endoscopic prostate resection (0VT08ZZ) on a female (sex=2/F) robot.",
    )

    # AG04: Full-term live birth delivery on an 82+ year-old female robot
    m4 = _pick_member(
        [m for m in sample_members if m["sex"] == "2" and w.age_on(m, D(2024, 6, 12)) >= 82
         and _enrolled_window(w, m, (2023, 6), (2025, 6))],
        used, rng,
    )
    h4 = m4["home_hosp"]
    c4a = _ip_claim(next_cid(), m4, h4, D(2024, 6, 12), D(2024, 6, 14), ["O80", "Z370"], ["10E0XZZ"], "807", "01", 7900.00, "AG04")
    add_case(
        "AG04", "Full-term delivery on octogenarian female robot", m4, [c4a],
        "Full-term spontaneous delivery (O80, Z370, 10E0XZZ) on a female robot aged %d at service." % w.age_on(m4, D(2024, 6, 12)),
    )

    # AG05: Simultaneous multi-day acute inpatient stays at two different hospitals with no transfer
    m5 = _pick_member(
        [m for m in sample_members if _enrolled_window(w, m, (2023, 6), (2025, 6))
         and not _has_ip_overlap(w, m["mid"], D(2024, 7, 1), D(2024, 7, 20))],
        used, rng,
    )
    h5a = m5["home_hosp"]
    h5b = next(h for h in hosps if h["fac_id"] != h5a["fac_id"])
    c5a = _ip_claim(next_cid(), m5, h5a, D(2024, 7, 5), D(2024, 7, 12), ["J189"], [], "194", "01", 8900.00, "AG05")
    c5b = _ip_claim(next_cid(), m5, h5b, D(2024, 7, 7), D(2024, 7, 11), ["I5023"], [], "292", "01", 9400.00, "AG05")
    add_case(
        "AG05", "Simultaneous acute inpatient stays at two different hospitals", m5, [c5a, c5b],
        "Robot simultaneously inpatient at %s (2024-07-05..12, status 01) and %s (2024-07-07..11, status 01) with 4-day interior overlap and no transfer code (02)." % (h5a["fac_id"], h5b["fac_id"]),
    )

    # AG06: Repeated initial-encounter (7th-char A) hip fracture coding 6 and 7 months after surgical repair
    m6 = _pick_member(
        [m for m in sample_members if _enrolled_window(w, m, (2023, 6), (2025, 6))],
        used, rng,
    )
    h6 = m6["home_hosp"]
    c6a = _ip_claim(next_cid(), m6, h6, D(2024, 1, 15), D(2024, 1, 19), ["S72001A"], ["0QS604Z"], "481", "01", 15600.00, "AG06")
    c6b = _pb_claim(next_cid(), m6, w.pcp_at(m6, (2024, 7)), "OFFICE", "GWEM213", "11", D(2024, 7, 15), ["S72001A"], 92.00, "AG06")
    c6c = _op_claim(next_cid(), m6, h6, D(2024, 8, 20), D(2024, 8, 20), ["S72001A"], [], "131", "01", "0510", 240.00, "AG06")
    add_case(
        "AG06", "Repeated initial-encounter fracture code months after repair", m6, [c6a, c6b, c6c],
        "Same right femoral neck fracture coded as initial encounter (S72001A) on PB GWEM213 (+182d) and OP clinic (+218d) after surgical repair (0QS604Z).",
    )

    # AG07: Chronic maintenance hemodialysis months after kidney transplant with no graft failure/rejection
    m7 = _pick_member(
        [m for m in sample_members if _enrolled_window(w, m, (2023, 6), (2025, 6))],
        used, rng,
    )
    h7 = m7["home_hosp"]
    d7 = dials[0]
    c7a = _ip_claim(next_cid(), m7, h7, D(2024, 3, 4), D(2024, 3, 10), ["N186"], ["0TY00Z0"], "652", "01", 42500.00, "AG07")
    c7b = _op_claim(next_cid(), m7, d7, D(2024, 7, 10), D(2024, 7, 10), ["Z992", "Z940"], ["5A1D70Z"], "721", "30", "0821", 310.00, "AG07")
    c7c = _op_claim(next_cid(), m7, d7, D(2024, 8, 12), D(2024, 8, 12), ["Z992", "Z940"], ["5A1D70Z"], "721", "30", "0821", 310.00, "AG07")
    add_case(
        "AG07", "Maintenance dialysis after kidney transplant without rejection", m7, [c7a, c7b, c7c],
        "Routine outpatient hemodialysis (bill 721, rev 0821, 5A1D70Z, Z992) + functioning transplant status (Z940) 4-5 months after allogeneic kidney transplant (0TY00Z0) with no graft failure/rejection code (T861*).",
    )

    # AG08: Unreversed elective wellness visit & elective knee arthroplasty (live discharge) after timely-reported death
    m8 = _pick_member(
        [m for m in sample_members
         if m["death"] and D(2023, 1, 1) <= m["death"] <= D(2025, 6, 1)
         and m["death_reported"] == sim.ym_of(m["death"])],
        used, rng,
    )
    h8 = m8["home_hosp"]
    d_awv = m8["death"] + dt.timedelta(days=90)
    d_tka = m8["death"] + dt.timedelta(days=150)
    c8a = _pb_claim(next_cid(), m8, m8["pcp"], "AWV", "G0439", "11", d_awv, ["Z0000"], 135.00, "AG08")
    c8b = _ip_claim(next_cid(), m8, h8, d_tka, d_tka + dt.timedelta(days=3), ["M1712"], ["0SRD0J9"], "470", "01", 16200.00, "AG08", admit_type="3", admit_src="1")
    add_case(
        "AG08", "Elective care and live discharge after confirmed timely-reported death", m8, [c8a, c8b],
        "Unreversed office Annual Wellness Visit (G0439, +90d) and elective left knee replacement discharged home alive (0SRD0J9, status 01, +150d) after confirmed timely-reported death on %s." % m8["death"].isoformat(),
    )

    # AG09: Bilateral eye enucleation followed by glaucoma/cataract visit and right lens replacement
    m9 = _pick_member(
        [m for m in sample_members if _enrolled_window(w, m, (2023, 6), (2025, 6))],
        used, rng,
    )
    h9 = m9["home_hosp"]
    c9a = _ip_claim(next_cid(), m9, h9, D(2024, 2, 5), D(2024, 2, 8), ["H4450"], ["08T0XZZ", "08T1XZZ"], "115", "01", 12400.00, "AG09")
    c9b = _pb_claim(next_cid(), m9, w.pcp_at(m9, (2024, 6)), "OFFICE", "GWEM213", "11", D(2024, 6, 10), ["H401132", "H2513"], 92.00, "AG09")
    c9c = _op_claim(next_cid(), m9, h9, D(2024, 7, 8), D(2024, 7, 8), ["H2511"], ["08RJ3JZ"], "131", "01", "0360", 2150.00, "AG09")
    add_case(
        "AG09", "Glaucoma/cataract care and lens replacement after bilateral enucleation", m9, [c9a, c9b, c9c],
        "Outpatient bilateral glaucoma/cataract visit (H401132, H2513, +126d) and right lens replacement (08RJ3JZ, +154d) after bilateral eye enucleation (08T0XZZ, 08T1XZZ).",
    )

    # AG10: Two separate inpatient death discharges (status 20) 6 months apart with office visit in between
    m10 = _pick_member(
        [m for m in sample_members if _enrolled_window(w, m, (2023, 6), (2025, 6))],
        used, rng,
    )
    h10a = m10["home_hosp"]
    h10b = next(h for h in hosps if h["fac_id"] != h10a["fac_id"])
    c10a = _ip_claim(next_cid(), m10, h10a, D(2024, 3, 12), D(2024, 3, 16), ["A419"], [], "872", "20", 11200.00, "AG10")
    c10b = _pb_claim(next_cid(), m10, w.pcp_at(m10, (2024, 6)), "OFFICE", "GWEM213", "11", D(2024, 6, 15), ["I10"], 92.00, "AG10")
    c10c = _ip_claim(next_cid(), m10, h10b, D(2024, 9, 18), D(2024, 9, 22), ["J189"], [], "194", "20", 8800.00, "AG10")
    add_case(
        "AG10", "Double inpatient death discharge with living care in between", m10, [c10a, c10b, c10c],
        "Discharged expired (bene_ptnt_stus_cd=20) on two inpatient stays 6 months apart (%s in 2024-03 and %s in 2024-09), with an outpatient office visit (GWEM213) in between and active living enrollment." % (h10a["fac_id"], h10b["fac_id"]),
    )

    w.reality_blind = claims
    w.reality_blind_cases = cases
    return cases
