"""Everything the cast page shows, for each member in picked/cast.csv, as one JSON file.

Reads the staging build's answer key (who the robot really is), the pipeline's work.db (what the files said, what
the gate held, what the rows became) and the metadata shelf (crosswalks). Which feed column holds a member key, the
readable label of each attribute, and each crosswalk are rows (rows/feed_keys.csv, labels.csv, xwalks.csv,
acute.csv, conformed.csv, signals.csv); this file only follows them.

    python export.py --gw /tmp/gw --work ../pipeline/out --meta /tmp/meta --out out/cast.json
"""
import argparse, collections, csv, gzip, json, os, re, sys

import earn

HERE = os.path.dirname(os.path.abspath(__file__))
rows = earn.rows
LIMITS = {r["key"]: int(r["value"]) for r in rows("limits.csv")}
SAMPLE_PER_FEED = LIMITS["sample_per_feed"]
TALL_PER_LABEL = LIMITS["tall_per_label"]


def gz_rows(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def icd_clean(v):
    return re.sub(r"[^A-Z0-9]", "", (v or "").upper())


class Xwalk:
    def __init__(self, meta):
        self.maps = {}
        for x in rows("xwalks.csv"):
            # a source is a metadata file, or spec:<file> (the generator's own spec rows) or cast:<file> (rows/ here)
            kind, _, name = x["source"].partition(":")
            if kind == "spec":
                p = os.path.join(HERE, "..", "spec", name)
            elif kind == "cast":
                p = os.path.join(HERE, "rows", name)
            else:
                p = os.path.join(meta, x["source"])
            if not os.path.exists(p):
                continue
            m = self.maps.setdefault(x["xwalk"], {})
            for r in gz_rows(p):
                if not r.get(x["key"]):
                    continue
                k = r.get(x["key"], "")
                if x["xwalk"] == "chronic_hcc":
                    if "V28" not in r.get("model_name", ""):
                        continue
                    m[k] = "HCC" + r[x["value"]]
                elif x["xwalk"] == "chronic_ccw":
                    if r.get("code_system") == "ICD-10-CM":
                        m.setdefault(k, r[x["value"]])
                else:
                    m.setdefault(k, r.get(x["value"], ""))
        chronic = {}
        p = os.path.join(meta, "hccinfhir", "hcc_is_chronic.csv")
        if os.path.exists(p):
            for r in gz_rows(p):
                if r["model_version"] == "V28":
                    chronic[r["hcc"]] = r["is_chronic"] == "Y"
        self.hcc_chronic = chronic
        self.acute_prefix = [r["ccw_condition_starts"] for r in rows("acute.csv")]

    def describe(self, kind, raw):
        if not kind or raw in ("", None):
            return {}
        if kind == "icd10":
            code = icd_clean(raw)
            out = {"clean": code, "desc": self.maps.get("icd10", {}).get(code, "")}
            ccw = self.maps.get("chronic_ccw", {}).get(code, "")
            hcc = self.maps.get("chronic_hcc", {}).get(code, "")
            chronic = bool(hcc and self.hcc_chronic.get(hcc)) or bool(
                ccw and not any(ccw.startswith(a) for a in self.acute_prefix))
            out.update({"acute": "chronic" if chronic else "acute", "ccw": ccw, "hcc": hcc})
            return out
        if kind == "money":
            try:
                return {"clean": "%.2f" % float(raw)}
            except ValueError:
                return {}
        m = self.maps.get(kind)
        if m is None:
            return {}
        v = str(raw).strip()
        for k in (v, v.lstrip("0"), v.zfill(3), v.zfill(4), v.zfill(2)):
            if k in m:
                return {"clean": k, "desc": m[k]}
        return {"clean": v, "desc": ""}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gw", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--cast", default=os.path.join(HERE, "picked", "cast.csv"))
    ap.add_argument("--out", default=os.path.join(HERE, "out", "cast.json"))
    a = ap.parse_args()
    db = earn.connect(a.work)
    cast = list(csv.DictReader(open(a.cast, encoding="utf-8")))
    ak = os.path.join(a.gw, "answer_key")
    members = {r["member_id"]: r for r in gz_rows(os.path.join(ak, "members.csv.gz"))}
    facts = [r for r in gz_rows(os.path.join(ak, "story_facts.csv.gz"))] if os.path.exists(
        os.path.join(ak, "story_facts.csv.gz")) else []
    busters = {r["id"]: r for r in csv.DictReader(open(os.path.join(HERE, "..", "spec", "busters.csv"), encoding="utf-8"))}
    hit, counts = earn.earn(db)
    need = int({r["key"]: r["value"] for r in rows("flag.csv")}["min_signals"])
    sig = {r["signal"]: r for r in rows("signals.csv")}
    xw = Xwalk(a.meta)
    keys = rows("feed_keys.csv")
    labels = collections.defaultdict(list)
    for r in rows("labels.csv"):
        labels[r["feed"]].append(r)
    conformed = {r["feed"]: r for r in rows("conformed.csv")}
    holds = collections.defaultdict(list)
    for feed, f, line, code, reason, level in db.execute("SELECT feed, file, line, code, reason, level FROM holds"):
        holds[(f, line)].append({"code": code, "reason": reason, "level": level})

    people = []
    by_mcd, by_mbi = {}, {}
    for c in cast:
        mem = members[c["member_id"]]
        mbis = {mem["mbi"]} | ({mem["previous_mbi"]} if mem["previous_mbi"] else set())
        mbis |= {r[0] for r in db.execute("SELECT mbi FROM c_mbi WHERE member = ?", (mem["medicaid_id"],))}
        p = {"slot": c["slot"], "member_id": c["member_id"], "name": c["name"], "colour": c["colour"],
             "glyph": c["glyph"], "medicaid_id": mem["medicaid_id"], "mbis": sorted(x for x in mbis if x),
             "segment_first": mem["segment_first"], "segment_last": mem["segment_last"], "dob": mem["dob"],
             "death_date": mem["death_date"], "death_reported": mem["death_reported"],
             "retro_add": mem["retro_add"], "late_term": mem["late_term"], "medicare_start": mem["medicare_start"],
             "busters": [{"id": b, "family": busters[b]["family"], "label": busters[b]["label"]}
                         for b in c["busters"].split() if b in busters],
             "signals": [{"id": s, "label": sig[s]["label"], "busters": sig[s]["busters"]}
                         for s in sorted(hit.get(mem["medicaid_id"], ()))],
             "facts": [f for f in facts if f["member_id"] == c["member_id"]],
             "feeds": {}, "tall": [], "retro": []}
        p["report_breaker"] = len(p["signals"]) >= need
        people.append(p)
        by_mcd[mem["medicaid_id"]] = p
        for x in p["mbis"]:
            by_mbi[x] = p

    def owner(k, v):
        return by_mcd.get(v) if k == "medicaid" else by_mbi.get((v or "").strip())

    for k in keys:
        feed, t = k["feed"], "raw_" + k["feed"]
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (t,)).fetchone():
            continue
        cols = [r[1] for r in db.execute("PRAGMA table_info(%s)" % t)]
        if k["key"] == "fhir":
            pats = {}
            for pid, mid in db.execute("SELECT DISTINCT patient, member FROM c_hie_encounter"):
                if mid in by_mcd:
                    pats[pid] = by_mcd[mid]
            encs = {}
            for eid, mid in db.execute("SELECT id, member FROM c_hie_encounter"):
                if mid in by_mcd:
                    encs[eid] = by_mcd[mid]
            sel = db.execute("SELECT * FROM %s" % t)

            def who(r):
                if r["resource_type"] == "Patient":
                    return pats.get(r["id"])
                if r["resource_type"] == "Encounter":
                    return encs.get(r["id"])
                return encs.get((r.get("encounter_ref") or "").replace("Encounter/", ""))
        else:
            vals = list(by_mcd) if k["key"] == "medicaid" else list(by_mbi)
            sel = db.execute("SELECT * FROM %s WHERE trim(\"%s\") IN (%s)" % (t, k["column"], ",".join("?" * len(vals))),
                             vals)

            def who(r):
                return owner(k["key"], r[k["column"]])
        for tup in sel:
            r = dict(zip(cols, tup))
            p = who(r)
            if not p:
                continue
            fd = p["feeds"].setdefault(feed, {"label": k["label"], "family": k["family"], "one_row_is": k["one_row_is"],
                                             "rows": 0, "held": 0, "noted": 0, "drops": {}, "reasons": {}, "sample": []})
            fd["rows"] += 1
            fd["drops"][r["_drop"]] = fd["drops"].get(r["_drop"], 0) + 1
            hs = holds.get((r["_file"], r["_line"]), [])
            for h in hs:
                fd["held" if h["level"] == "hold" else "noted"] += 1
                fd["reasons"][h["code"]] = h["reason"]
            if len(fd["sample"]) < SAMPLE_PER_FEED:
                fd["sample"].append({c: r[c] for c in cols if c not in ("_held",) and r[c] not in (None, "")})
            # tall rows
            for lab in labels.get(feed, []):
                v = r.get(lab["column"])
                if v in (None, ""):
                    continue
                name = re.sub(r"\{(\w+)\}", lambda mm: str(r.get(mm.group(1), "") or "").lstrip("0") or "?", lab["label"])
                n_same = sum(1 for x in p["tall"] if x["feed"] == feed and x["column"] == lab["column"])
                if n_same >= TALL_PER_LABEL:
                    continue
                ent = r.get("cur_clm_uniq_id") or r.get("claim_id") or r.get("id") or r.get("remittance_id") or \
                    r.get("message_id") or r.get("assessment_id") or ""
                d = xw.describe(lab["xwalk"], v)
                p["tall"].append({"feed": feed, "column": lab["column"], "entity": ent, "key": name, "raw": v,
                                  "clean": d.get("clean", v.strip() if isinstance(v, str) else v),
                                  "desc": d.get("desc", ""), "acute": d.get("acute", ""), "ccw": d.get("ccw", ""),
                                  "hcc": d.get("hcc", ""), "drop": r["_drop"], "file": r["_file"], "line": r["_line"],
                                  "held": ";".join(h["code"] for h in hs)})
            # retro points: the period a row is about vs the drop that brought it
            period, amt, why = None, None, ""
            if feed == "CAP_820":
                period, amt, why = r.get("coverage_month"), r.get("capitation_amount"), r.get("adjustment_reason") or ""
            elif feed == "CMS_RISK":
                period, amt, why = r.get("payment_month"), r.get("risk_payment"), r.get("adjustment_reason") or ""
            elif feed == "MCD_CLAIMS":
                period, amt = (r.get("service_from") or "")[:7], r.get("paid_amount")
                why = r.get("denial_reason") or ("denied" if r.get("claim_status") == "D" else "")
            elif feed in ("CCLF1", "CCLF5"):
                period = (r.get("clm_from_dt") or "")[:7]
                amt = r.get("clm_pmt_amt") or r.get("clm_line_cvrd_pd_amt")
                why = {"1": "cancel", "2": "replace"}.get(r.get("clm_adjsmt_type_cd") or "", "")
            elif feed == "MCD_ROSTER" and (r.get("maintenance_reason") or ""):
                period, why = (r.get("eligibility_start") or "")[:7], r.get("maintenance_reason")
            if period and re.match(r"\d{4}-\d{2}", period or ""):
                try:
                    amt = float(amt) if amt not in (None, "") else None
                except ValueError:
                    amt = None
                p["retro"].append({"feed": feed, "period": period[:7], "known": r["_drop"], "amount": amt, "why": why})
    for p in people:
        for feed, fd in p["feeds"].items():
            c = conformed.get(feed)
            if c:
                fd["conformed"] = {"label": c["label"], "n": db.execute(c["sql"], {"m": p["medicaid_id"]}).fetchone()[0]}
        p["tall_total"] = len(p["tall"])
    # the care path: every member's ER visits and stays as monthly counts per lane, the flagged members' apart,
    # and each cast member's own path. The report-breaker flag is a column of the data, so any chart can light it up.
    flagged = {m for m, v in hit.items() if len(v) >= need}
    lanes = sorted(rows("flow.csv"), key=lambda r: int(r["order"]))
    dens = {r["lane"]: collections.Counter() for r in lanes}
    dflag = {r["lane"]: collections.Counter() for r in lanes}
    for r in lanes:
        for m, start, end in db.execute(r["sql"]):
            if not start:
                continue
            dens[r["lane"]][start[:7]] += 1
            if m in flagged:
                dflag[r["lane"]][start[:7]] += 1
            p = by_mcd.get(m)
            if p is not None:
                p.setdefault("path", []).append({"lane": r["lane"], "start": start, "end": end or start})
    for p in people:
        p.setdefault("path", []).sort(key=lambda x: (x["start"], x["lane"]))
    flow = {"lanes": [{k: r[k] for k in ("lane", "label", "about")} for r in lanes],
            "all": {k: dict(v) for k, v in dens.items()}, "flagged": {k: dict(v) for k, v in dflag.items()}}
    slots = {p["medicaid_id"]: p for p in people}
    flag_rows = os.path.join(os.path.dirname(a.out), "flag.csv")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(flag_rows, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["medicaid_id", "signals", "report_breaker", "cast_slot", "colour", "glyph"])
        for m in sorted(set(hit) | set(slots)):
            c = slots.get(m)
            w.writerow([m, " ".join(sorted(hit.get(m, ()))), int(m in flagged), c["slot"] if c else "",
                        c["colour"] if c else "", c["glyph"] if c else ""])
    out = {"people": people, "flow": flow, "stages": rows("stages.csv"), "signals": [dict(r, members=n) for r, (_, n) in zip(
        rows("signals.csv"), counts)], "flag_min": need,
        "flagged": sum(1 for v in hit.values() if len(v) >= need), "members": db.execute(
            "SELECT count(*) FROM c_member").fetchone()[0],
        "families": sorted({b["family"] for b in busters.values()})}
    for s in out["signals"]:
        s.pop("sql", None)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(a.out, os.path.getsize(a.out), "bytes;", ", ".join("%s %d feeds %d tall %d retro" % (
        p["member_id"], len(p["feeds"]), len(p["tall"]), len(p["retro"])) for p in people))


if __name__ == "__main__":
    main()
