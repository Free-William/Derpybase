#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build Gearwell Integrated Care (invented; members are robots): monthly staging files plus the answer key.

    python fetch_metadata.py --out META                 # public code sets and groupers (once)
    python build.py --meta META --out OUT               # committed-size sample (settings sample_members)
    python build.py --meta META --out OUT --full        # every member: ~5,000 active a month for 59 months

OUT/staging/YYYY-MM/   what arrived that month (CCLF0-9 and the plan's own feeds), with MANIFEST.csv
OUT/answer_key/        the true history, the analytic and risk tables, and every planted algorithm buster
"""
import argparse
import csv
import gzip
import hashlib
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render  # noqa: E402
import score  # noqa: E402
import reality_plant  # noqa: E402
import reality_blind_antigravity  # noqa: E402
import sim  # noqa: E402
import relatives


def write_gz(path, rows, cols=None):
    cols = cols or (list(rows[0].keys()) if rows else ["empty"])
    with gzip.open(path, "wt", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def iso(d):
    return d.isoformat() if d else ""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True, help="folder fetch_metadata.py wrote")
    ap.add_argument("--out", required=True)
    ap.add_argument("--blind", action="store_true", help="add the independent sample challenge")
    ap.add_argument("--full", action="store_true", help="keep every member, not the sample")
    ap.add_argument("--active", type=int, help="members enrolled per month (default: settings active_target)")
    ap.add_argument("--blind-ag", action="store_true", help="also plant Antigravity blind reality cases (default off)")
    a = ap.parse_args(argv)
    if a.blind and a.full:
        ap.error("--blind is sample only")
    t0 = time.time()
    s = sim.settings()
    w = sim.World(active_target=a.active)
    print("simulating %d active members a month, %s to %s" % (w.active_target, s["first_month"], s["last_month"]))
    w.simulate()
    w.simulate_stories()
    print("dropped outside visits dated inside hospital stays or repeated that day: %(claims)d claims, %(registry)d "
          "registry shots, %(chart)d chart notes" % w.dropped_in_stays)
    rng = random.Random(int(s["seed"]) + 3)
    ids = [m["mid"] for m in w.members]
    sample = set(rng.sample(ids, min(len(ids), int(s["sample_members"]))))
    stories = [m["mid"] for m in w.story["members"]]
    keep = None if a.full else sample | set(stories)
    # reality busters B50-B54: planted on sample robots (so both builds carry the same cases), kept out of w.claims
    cases = reality_plant.plant(w, sample)
    if a.blind:
        import blind_plant
        blind_plant.plant(w, sample)
    print("planted %d reality cases (%d claims)" % (len(cases), len(w.reality)))
    if a.blind_ag:
        blind_cases = reality_blind_antigravity.plant(w, sample)
        print("planted %d blind reality cases (%d claims)" % (len(blind_cases), len(w.reality_blind)))
    print("scoring (analytic and risk tables)")
    hcc = score.HCC(score.Meta(a.meta))
    an = score.build(w, a.meta)
    # the answer key's truth includes the planted claims: score again with them (the renderer keeps the first scoring,
    # so feeds built from it, such as care management, don't move)
    # story members (spec/stories.csv) join the truth here too
    base = {k: getattr(w, k) for k in w.STORY_LISTS}
    for k in w.STORY_LISTS:
        setattr(w, k, base[k] + w.story[k])
    w.claims = sorted(base["claims"] + w.reality + w.story["claims"], key=lambda c: (c["from"], c["cid"]))
    w.stays = base["stays"] + w.reality_stays + w.story["stays"]
    an_key = score.build(w, a.meta)
    for k, v in base.items():
        setattr(w, k, v)
    if keep is not None:
        an = {k: [r for r in v if r.get("member_id") in keep] for k, v in an.items()}
        an_key = {k: [r for r in v if r.get("member_id") in keep] for k, v in an_key.items()}
    print("rendering staging files")
    rd = render.Render(w, an, hcc, a.out, keep=keep)
    if a.blind:
        rd.bust["CB"] = rd.bust["CD"] = {"family": "blind reality"}
    manifest = rd.run()
    ak = os.path.join(a.out, "answer_key")
    os.makedirs(ak, exist_ok=True)
    kept = [m for m in w.members + w.story["members"] if keep is None or m["mid"] in keep]
    write_gz(os.path.join(ak, "members.csv.gz"), [{
        "member_id": m["mid"], "mbi": m["mbi"], "previous_mbi": m["mbi_change"][1] if m["mbi_change"] else "",
        "mbi_changed": sim.ym_str(m["mbi_change"][0]) if m["mbi_change"] else "", "medicaid_id": m["medicaid_id"],
        "first_name": m["first"], "model": m["model"], "last_name": m["last"], "dob": iso(m["dob"]),
        "sex": m["sex"], "race": m["race"], "county_fips": m["county"], "zip": m["zip"],
        "segment_first": m["status_changes"][0][1] if m["status_changes"] else m["seg"], "segment_last": m["seg"],
        "orec": m["orec"], "medicare_start": iso(m["medicare_start"]), "death_date": iso(m["death"]),
        "death_reported": sim.ym_str(m["death_reported"]) if m["death_reported"] else "",
        "hospice_from": iso(m["hospice_from"]), "conditions": " ".join(sorted(m["conds"])),
        "pcp_clinician": m["pcp"]["clin_id"], "home_hospital": m["home_hosp"]["fac_id"],
        "nursing_facility": m["nf"]["fac_id"] if m["nf"] else "",
        "retro_add": "%s..%s" % (sim.ym_str(m["retro_add"][0]), sim.ym_str(m["retro_add"][1])) if m.get(
            "retro_add") else "",
        "late_term": "%s..%s" % (sim.ym_str(m["late_term"][0]), sim.ym_str(m["late_term"][1])) if m.get(
            "late_term") else ""} for m in kept])
    write_gz(os.path.join(ak, "enrollment_spans.csv.gz"), [
        {"member_id": m["mid"], "span": i + 1, "start_month": sim.ym_str(sp[0]),
         "end_month": sim.ym_str(sp[1]) if sp[1] else ""} for m in kept for i, sp in enumerate(m["spans"])])
    write_gz(os.path.join(ak, "status_changes.csv.gz"), [
        {"member_id": m["mid"], "month": sim.ym_str(ym), "kind": "segment", "from": a_, "to": b_}
        for m in kept for ym, a_, b_ in m["status_changes"]] + [
        {"member_id": m["mid"], "month": sim.ym_str(ym), "kind": "dual_status", "from": "", "to": code}
        for m in kept for ym, code in m["dual_changes"]], ["member_id", "month", "kind", "from", "to"])
    write_gz(os.path.join(ak, "story_facts.csv.gz"), [
        {"member_id": m["mid"], "story": m["story"], "fact": f, "effective": e, "known": k}
        for m in w.story["members"] for f, e, k in (
            ("aid category " + w.segments[m["seg_retro"]["old"]]["medicaid_rate_cell"] + " -> " +
             w.segments[w.seg_at(m, m["seg_retro"]["effective"])]["medicaid_rate_cell"],
             sim.ym_str(m["seg_retro"]["effective"]), sim.ym_str(m["seg_retro"]["known"])),
            ("Medicare Part A and B (disability)", sim.ym_str(sim.ym_of(m["medicare_start"])),
             sim.ym_str(m["medicare_known"])),
            ("dual status " + m["dual_changes"][0][1] if m["dual_changes"] else "dual status",
             sim.ym_str(m["dual_changes"][0][0]) if m["dual_changes"] else "", sim.ym_str(m["seg_retro"]["known"])))],
        ["member_id", "story", "fact", "effective", "known"])
    write_gz(os.path.join(ak, "facilities.csv.gz"), [
        {"facility_id": f["fac_id"], "kind": f["kind"], "name": f["name"], "ccn": f["ccn"], "npi": f["npi"],
         "tin": f["tin"], "county_fips": f["county"], "beds": f["beds"], "ownership": f["ownership"],
         "in_network": int(f["in_network"]), "on_roster": int(not f.get("off_roster")),
         "chow_month": sim.ym_str(f["chow"]["month"]) if f.get("chow") else "",
         "ccn_after_chow": f["chow"]["new_ccn"] if f.get("chow") else ""} for f in w.facilities])
    write_gz(os.path.join(ak, "clinicians.csv.gz"), [
        {"clinician_id": c["clin_id"], "true_npi": c["npi"], "npi_as_sent": rd.clin_npi(c), "first_name": c["first"],
         "last_name": c["last"], "credential": c["cred"], "specialty_code": c["spec_code"], "role": c["role"],
         "group_facility_id": c["group"]} for c in w.clinicians])
    cl = [c for c in w.claims + w.reality + w.story["claims"] if keep is None or c["mid"] in keep]
    write_gz(os.path.join(ak, "claims.csv.gz"), [
        {"claim_id": c["cid"], "member_id": c["mid"], "type": c["type"], "facility_id": c["fac"] or c.get("fac_ref") or "",
         "clinician_id": c.get("clin") or "", "from": iso(c["from"]), "thru": iso(c["thru"]),
         "dx": " ".join(x.replace(".", "") for x in c["dx"]), "code": c.get("code", ""), "drg": c.get("drg", ""),
         "bill_type": c.get("bill_type", ""), "status": c.get("status", ""), "stay_id": c.get("stay_id") or "",
         "allowed": round(c["allowed"], 2), "paid": round(c["paid"], 2), "risk_eligible": int(
             c["type"] in ("IP", "OP") or (c["type"] == "PB" and bool(c.get("ra"))))} for c in cl])
    write_gz(os.path.join(ak, "claim_versions.csv.gz"), rd.cver)
    write_gz(os.path.join(ak, "stays.csv.gz"), [
        {"stay_id": x["stay_id"], "member_id": x["mid"], "kind": x["kind"], "facility_id": x["fac"],
         "from": iso(x["from"]), "thru": iso(x["thru"]), "end_status": x["status"], "part": x["part"],
         "parts": x["parts"], "claim_id": x["cid"], "reason": x["reason"]}
        for x in w.stays + w.reality_stays + w.story["stays"] if keep is None or x["mid"] in keep])
    write_gz(os.path.join(ak, "reality_planted.csv.gz"), w.reality_cases,
             ["scenario", "buster", "member_id", "claims", "first_day", "last_day", "label"])
    if getattr(w, "reality_blind_cases", None):
        cid_map = {c["cid"]: c.get("_first_cntl", "") for c in getattr(w, "reality_blind", [])}
        blind_rows = []
        for row in w.reality_blind_cases:
            cids = row["internal_claim_ids"].split("|")
            blind_rows.append(dict(row, cclf_claim_ids="|".join(cid_map.get(x, "") for x in cids)))
        cols = ["scenario", "title", "member_id", "robot_name", "mbi", "dob", "sex", "death_date",
                "internal_claim_ids", "cclf_claim_ids", "first_day", "last_day", "codes", "what_should_be_flagged"]
        with open(os.path.join(ak, "reality_blind_antigravity.csv"), "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, cols)
            wr.writeheader()
            wr.writerows(blind_rows)
    for k, rows in an_key.items():
        write_gz(os.path.join(ak, k + ".csv.gz"), rows)
    write_gz(os.path.join(ak, "score_notes.csv.gz"), [{"topic": t, "note": n} for t, n in score.NOTES])
    write_gz(os.path.join(ak, "busters_planted.csv.gz"), rd.ledger)
    write_gz(os.path.join(ak, "measure_events.csv.gz"), rd.measure_events, ["member_id", "event", "day", "channel", "site"])
    write_gz(os.path.join(ak, "chart_sample.csv.gz"), rd.chart_sample,
             ["measure", "year", "seq", "member_id", "months_enrolled", "finding"])
    with open(os.path.join(a.out, "staging", "MANIFEST.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, ["delivery_month", "feed", "file", "rows", "bytes", "sha256"])
        wr.writeheader()
        wr.writerows(manifest)
    relatives.write(a.out, (m["mid"] for m in kept), sample, s["seed"], s["first_month"], s["last_month"])
    rows = sum(x["rows"] for x in manifest)
    print("done in %.0fs: %d members (%d kept), %d staging files, %d rows; answer key in %s" % (
        time.time() - t0, len(w.members), len(kept), len(manifest), rows, ak))
    return 0


if __name__ == "__main__":
    sys.exit(main())
