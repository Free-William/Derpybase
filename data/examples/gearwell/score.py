# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Gearwell analytic and risk tables, computed from the true history (the answer key a pipeline is checked against).

Every grouper and weight is read from the public tables fetched by fetch_metadata.py (metadata/sources.csv): CMS-HCC
V24 and V28 (factors, hierarchies, ICD-10 maps, normalization, coding adjustment and blend weights by payment year),
Charlson and Elixhauser code lists and weights, the Hospital Frailty Risk Score, AHRQ PQI value sets, the NYU ED
algorithm (Johnston ICD-10 update), CMS Chronic Conditions Warehouse lists and AHRQ CCSR. Simplifications are named
in score_notes.csv beside the tables, never hidden."""
import collections
import csv
import datetime as dt
import gzip
import os

import sim

D = dt.date


class Meta:
    def __init__(self, root):
        self.root = root

    def rows(self, rel):
        p = os.path.join(self.root, rel)
        op = gzip.open if p.endswith(".gz") else open
        with op(p, "rt", newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))


def nodot(code):
    return (code or "").replace(".", "").strip().upper()


# ------------------------------------------------------------------ CMS-HCC
class HCC:
    T = "tuva/data-marts/cms-hcc/1.0.0/"

    def __init__(self, meta):
        r = meta.rows
        self.map = collections.defaultdict(dict)       # payment_year -> code -> {model: hcc}
        for x in r(self.T + "cms_hcc__icd_10_cm_mappings.csv.gz"):
            py = int(x["payment_year"])
            d = {}
            if x["cms_hcc_v24"] and x["cms_hcc_v24_flag"] == "Yes":
                d["CMS-HCC-V24"] = x["cms_hcc_v24"]
            if x["cms_hcc_v28"] and x["cms_hcc_v28_flag"] == "Yes":
                d["CMS-HCC-V28"] = x["cms_hcc_v28"]
            if d:
                self.map[py][x["diagnosis_code"]] = d
        self.hier = collections.defaultdict(set)
        for x in r(self.T + "cms_hcc__disease_hierarchy.csv.gz"):
            if x["hccs_to_exclude"]:
                self.hier[(x["model_version"], x["hcc_code"])].add(x["hccs_to_exclude"])
        self.demo = r(self.T + "cms_hcc__demographic_factors.csv.gz")
        self.disease = r(self.T + "cms_hcc__disease_factors.csv.gz")
        self.inter = r(self.T + "cms_hcc__disease_interaction_factors.csv.gz")
        self.disabled = r(self.T + "cms_hcc__disabled_interaction_factors.csv.gz")
        self.count = r(self.T + "cms_hcc__payment_hcc_count_factors.csv.gz")
        self.enroll = r(self.T + "cms_hcc__enrollment_interaction_factors.csv.gz")
        self.adj = collections.defaultdict(list)
        for x in r(self.T + "cms_hcc__adjustment_rates.csv.gz"):
            self.adj[int(x["payment_year"])].append(x)
        self.labels = {}
        for x in self.disease:
            self.labels[(x["model_version"], x["hcc_code"])] = x["description"]
        # Pre-index factor tables by model_version (and hcc_code where applicable) for O(1) lookup per score call.
        self._demo_m = collections.defaultdict(list)
        self._age_groups_m = collections.defaultdict(set)
        for x in self.demo:
            self._demo_m[x["model_version"]].append(x)
            self._age_groups_m[x["model_version"]].add(x["age_group"])
        self._age_groups_m = {m: sorted(gs) for m, gs in self._age_groups_m.items()}
        self._age_cache = {}
        self._disease_mh = collections.defaultdict(list)
        for x in self.disease:
            self._disease_mh[(x["model_version"], x["hcc_code"])].append(x)
        self._inter_m = collections.defaultdict(list)
        for x in self.inter:
            self._inter_m[x["model_version"]].append(x)
        self._disabled_mh = collections.defaultdict(list)
        for x in self.disabled:
            self._disabled_mh[(x["model_version"], x["hcc_code"])].append(x)
        self._count_m = collections.defaultdict(list)
        for x in self.count:
            self._count_m[x["model_version"]].append((int(x["payment_hcc_count"].lstrip(">=")), x))
        self._enroll_m = collections.defaultdict(list)
        for x in self.enroll:
            self._enroll_m[x["model_version"]].append(x)
        self._map_years = sorted(self.map)

    def map_year(self, py):
        if py in self.map:
            return py
        ys = self._map_years
        return ys[-1] if py > ys[-1] else ys[0]

    @staticmethod
    def age_group(age, groups):
        best = None
        for g in groups:
            if g.startswith(">="):
                if age >= int(g[2:]):
                    best = g
            elif "-" in g:
                a, b = g.split("-")
                if int(a) <= age <= int(b):
                    best = g
            elif g.isdigit() and int(g) == age:
                return g
        return best

    def segment(self, status):
        """status: dict(enrollment Continuing|New|Institutional, medicaid Yes|No, dual Full|Partial|Non,
        orec Aged|Disabled, inst Yes|No, gender Female|Male, age int, orig_disabled bool)."""
        return status

    @staticmethod
    def match(row, st, cols):
        for c in cols:
            v = row.get(c, "")
            if v == "":
                continue
            if v != st[c]:
                return False
        return True

    def score(self, model, py, st, dx_codes):
        cols = ("enrollment_status", "medicaid_status", "dual_status", "orec", "institutional_status")
        mp = self.map[self.map_year(py)]
        hccs = set()
        for c in dx_codes:
            row = mp.get(c)
            if row:
                h = row.get(model)
                if h:
                    hccs.add(h)
        for h in list(hccs):
            ex_set = self.hier.get((model, h))
            if ex_set:
                hccs.difference_update(ex_set)
        parts = []
        ak = (model, st["age"])
        ag = self._age_cache.get(ak)
        if ag is None:
            ag = self.age_group(st["age"], self._age_groups_m.get(model, ()))
            self._age_cache[ak] = ag
        if st["enrollment_status"] == "New":
            orec_need = "Disabled" if st["orig_disabled"] else "Aged"
            for x in self._demo_m.get(model, ()):
                if (x["enrollment_status"] == "New" and x["gender"] == st["gender"]
                        and x["age_group"] == ag and x["medicaid_status"] == st["medicaid_status"]
                        and x["orec"] == orec_need):
                    parts.append(("demographic", "", float(x["coefficient"])))
                    break
            return sum(p[2] for p in parts), sorted(hccs), parts
        for x in self._demo_m.get(model, ()):
            if (x["enrollment_status"] == st["enrollment_status"]
                    and x["gender"] == st["gender"] and x["age_group"] == ag and self.match(x, st, cols)):
                parts.append(("demographic", "", float(x["coefficient"])))
                break
        for h in hccs:
            for x in self._disease_mh.get((model, h), ()):
                if self.match(x, st, cols):
                    parts.append(("hcc", h, float(x["coefficient"])))
        seen = set()
        for x in self._inter_m.get(model, ()):
            if (x["short_name"] not in seen and x["hcc_code_1"] in hccs
                    and x["hcc_code_2"] in hccs and self.match(x, st, cols)):
                seen.add(x["short_name"])
                parts.append(("interaction", x["short_name"], float(x["coefficient"])))
        if st["orec"] == "Disabled" or st["age"] < 65:
            for h in hccs:
                for x in self._disabled_mh.get((model, h), ()):
                    if (x["short_name"] not in seen
                            and x["enrollment_status"] == st["enrollment_status"]
                            and x["institutional_status"] == st["institutional_status"]):
                        seen.add(x["short_name"])
                        parts.append(("disabled", x["short_name"], float(x["coefficient"])))
        n = sum(1 for p in parts if p[0] == "hcc")
        best_k, best = -1, None
        for k_cnt, x in self._count_m.get(model, ()):
            if k_cnt <= n and k_cnt > best_k and self.match(x, st, cols):
                best_k, best = k_cnt, x
        if best and n >= 1:
            parts.append(("count", best["payment_hcc_count"], float(best["coefficient"])))
        for x in self._enroll_m.get(model, ()):
            if x["enrollment_status"] != st["enrollment_status"]:
                continue
            if x["description"] == "Medicaid" and st["institutional_status"] == "Yes" and st["medicaid_status"] == "Yes":
                parts.append(("enrollment", "Medicaid", float(x["coefficient"])))
            elif (x["description"].startswith("Originally Disabled") and st["orig_disabled"]
                  and x["gender"] == st["gender"] and x["medicaid_status"] == st["medicaid_status"]
                  and x["dual_status"] == st["dual_status"]):
                parts.append(("enrollment", "Originally disabled", float(x["coefficient"])))
        return sum(p[2] for p in parts), sorted(hccs, key=int), parts

    def payment_score(self, py, st, dx):
        out = {"payment_year": py}
        total = 0.0
        hcc_lists = {}
        for a in self.adj.get(py, []):
            raw, hccs, parts = self.score(a["model_version"], py, st, dx)
            norm = raw / float(a["normalization_factor"])
            adj = norm * (1 - float(a["ma_coding_pattern_adjustment"]))
            tag = a["model_version"][-3:].lower()
            out["raw_" + tag] = round(raw, 3)
            out["norm_" + tag] = round(norm, 3)
            out["weight_" + tag] = float(a["blend_weight"])
            hcc_lists[a["model_version"]] = (hccs, parts)
            total += adj * float(a["blend_weight"])
        out["risk_score"] = round(total, 3)
        return out, hcc_lists


# ------------------------------------------------------------------ comorbidity, frailty, groupers
class Groupers:
    def __init__(self, meta):
        r = meta.rows
        self.cmap = collections.defaultdict(list)    # map -> [(prefix, cat)]
        for x in r("comorbidipy/comorbidity_maps.csv"):
            self.cmap[x["map"]].append((x["icd_prefix"], x["category"]))
        self.weights = collections.defaultdict(dict)
        for x in r("comorbidipy/comorbidity_weights.csv"):
            self.weights[(x["score"], x["weighting"])][x["category"]] = int(x["weight"])
        self.hfrs = {x["icd_prefix"]: float(x["points"]) for x in r("comorbidipy/hfrs_points.csv")}
        self.nyu = {x["icd10"]: x for x in r("tuva/data-marts/nyu-ed-classification/1.0.0/ed_classification__johnston_icd10.csv.gz")}
        self.pqi_sets = collections.defaultdict(set)
        for x in r("tuva/data-marts/ahrq-quality-indicators/1.0.0/pqi__value_sets.csv.gz"):
            self.pqi_sets[x["value_set_name"]].add(x["code"])
        self.ccsr = {x["icd_10_cm_code"]: x for x in r("tuva/data-marts/ccsr/2.0.0/dxccsr_v2027_1_cleaned_map.csv.gz")}
        self.ccw = collections.defaultdict(lambda: {"inc": set(), "exc": set(), "rule": "", "label": ""})
        for x in r("tuva/data-marts/cms-chronic-conditions/1.0.0/cms_chronic_conditions__cms_chronic_conditions_hierarchy.csv.gz"):
            if x["code_system"] != "ICD-10-CM":
                continue
            c = self.ccw[x["condition_column_name"]]
            c["label"] = x["condition"]
            if x["inclusion_type"] == "Include":
                c["inc"].add(x["code"])
                c["rule"] = x["claims_qualification"]
            elif x["inclusion_type"] == "Exclude":
                c["exc"].add(x["code"])

    def comorbid(self, mapname, codes):
        cats = set()
        for code in codes:
            for pre, cat in self.cmap[mapname]:
                if code.startswith(pre):
                    cats.add(cat)
        return cats

    def charlson(self, codes):
        cats = self.comorbid("charlson_icd10_quan", codes)
        if "msld" in cats:
            cats.discard("mld")
        if "diabwc" in cats:
            cats.discard("diab")
        if "metacanc" in cats:
            cats.discard("canc")
        w = self.weights[("charlson", "charlson")]
        return sum(w.get(c, 0) for c in cats), cats

    def elixhauser(self, codes):
        cats = self.comorbid("elixhauser_icd10_quan", codes)
        if "diabc" in cats:
            cats.discard("diabunc")
        if "hypc" in cats:
            cats.discard("hypunc")
        if "metacanc" in cats:
            cats.discard("solidtum")
        w = self.weights[("elixhauser", "van_walraven")]
        return sum(w.get(c, 0) for c in cats), cats

    def hfrs_score(self, codes):
        return round(sum(self.hfrs.get(p, 0.0) for p in {c[:3] for c in codes}), 1)

    def pqi(self, pdx, all_dx, age, admit_src):
        if admit_src in ("4", "5", "6") or age < 18:
            return ""
        s = self.pqi_sets
        anydx = set(all_dx)
        if pdx in s["diabetes_with_short-term_complications_diagnosis_codes"]:
            return "01"
        if pdx in s["diabetes_with_long-term_complications_diagnosis_codes"]:
            return "03"
        if age >= 40 and (pdx in s["chronic_obstructive_pulmonary_disorder"] or pdx in s["asthma"]) and not (
                anydx & s["cystic_fibrosis_and_anomalies_of_the_respiratory_system"]):
            return "05"
        if pdx in s["hypertension_diagnosis_codes"]:
            return "07"
        if pdx in s["heart_failure_diagnosis_codes"]:
            return "08"
        if pdx in s["community_acquired_bacterial_pneumonia_diagnosis_codes"] and not (
                anydx & (s["sickle_cell_anemia_or_hb-s_disease_diagnosis_codes"] |
                         s["immunocompromised_state_diagnosis_codes"])):
            return "11"
        if pdx in s["urinary_tract_infection_diagnosis_codes"] and not (
                anydx & (s["kidney_or_urinary_tract_disorder_diagnosis_codes"] |
                         s["immunocompromised_state_diagnosis_codes"])):
            return "12"
        if pdx in s["uncontrolled_diabetes_diagnosis_codes"]:
            return "14"
        return ""

    def ccw_flags(self, claims_by_type):
        """claims_by_type: list of (ctype, set(codes)) over the reference window."""
        out = []
        for col, c in self.ccw.items():
            if not c["inc"]:
                continue
            hits = [(t, cs) for t, cs in claims_by_type if cs & c["inc"]]
            if not hits:
                continue
            if c["exc"] and any(cs & c["exc"] for _, cs in claims_by_type):
                continue
            rule = c["rule"].lower()
            ip = sum(1 for t, _ in hits if t == "IP")
            ipshh = sum(1 for t, _ in hits if t in ("IP", "SNF", "HH"))
            other = sum(1 for t, _ in hits if t in ("OP", "PB"))
            ok = False
            if "3 or more" in rule:
                ok = len(hits) >= 3
            elif "inpatient/snf/hha claim or 2" in rule:
                ok = ipshh >= 1 or other >= 2
            elif "1 inpatient claim or 2" in rule:
                ok = ip >= 1 or (len(hits) - ip) >= 2
            elif "at least 1 hop or carrier" in rule:
                ok = other >= 1
            elif "at least 1 inpatient claim with" in rule:
                ok = ip >= 1
            else:
                ok = len(hits) >= 1
            if ok:
                out.append(col)
        return sorted(out)


def lace(los, acute, charlson, ed6):
    l = 0 if los < 1 else (los if los <= 3 else (4 if los <= 6 else (5 if los <= 13 else 7)))
    c = charlson if charlson < 4 else 5
    return l + (3 if acute else 0) + c + min(ed6, 4)


# ------------------------------------------------------------------ build the tables
def build(w, meta_root, log=print):
    meta = Meta(meta_root)
    hcc = HCC(meta)
    g = Groupers(meta)
    fac = {f["fac_id"]: f for f in w.facilities}
    mem = {m["mid"]: m for m in w.members}
    claims_by_m = collections.defaultdict(list)
    for c in w.claims:
        claims_by_m[c["mid"]].append(c)
    rx_by_m = collections.defaultdict(list)
    for r in w.rx:
        rx_by_m[r["mid"]].append(r)
    mcd_by_m = collections.defaultdict(list)
    for r in w.mcd:
        mcd_by_m[r["mid"]].append(r)
    stays_by_m = collections.defaultdict(list)
    for s in w.stays:
        stays_by_m[s["mid"]].append(s)
    first_year, last_year = w.first[0], w.last[0]
    out = {k: [] for k in ("member_month", "member_year", "hcc_detail", "discharges", "ed_visits", "ccw",
                           "episodes")}
    for mid, m in mem.items():
        cl = claims_by_m[mid]
        # ---------- member months
        by_month = collections.defaultdict(lambda: collections.defaultdict(float))
        for c in cl:
            ym = sim.ym_of(c["from"])
            cat = {"IP": "inpatient", "SNF": "snf", "HH": "home_health", "HOSPICE": "hospice", "DME": "dme",
                   "PB": "professional"}.get(c["type"], "outpatient")
            if c["type"] == "OP" and c.get("dialysis"):
                cat = "dialysis"
            elif c["type"] == "OP" and c.get("ed"):
                cat = "ed_obs"
            by_month[ym][cat] += c["paid"]
        for r in rx_by_m[mid]:
            by_month[sim.ym_of(r["day"])]["part_d"] += r["cost"]
        for r in mcd_by_m[mid]:
            by_month[sim.ym_of(r["from"])]["medicaid_" + r["kind"].lower()] += r["paid"]
        months = [ym for ym in w.months if w.active(m, ym)]
        mine = []
        for ym in months:
            b = by_month.get(ym, {})
            mine.append({
                "member_id": mid, "month": sim.ym_str(ym), "segment": w.seg_at(m, ym), "dual_status": w.dual_at(m, ym),
                "institutional": int(w.institutional_at(m, ym)), "age": w.age_on(m, sim.month_start(ym)),
                "in_hospice": int(bool(m["hospice_from"] and m["hospice_from"] <= sim.month_end(ym))),
                "died_this_month": int(bool(m["death"] and sim.ym_of(m["death"]) == ym)),
                **{k: round(b.get(k, 0.0), 2) for k in ("inpatient", "snf", "ed_obs", "outpatient", "dialysis",
                                                        "professional", "dme", "home_health", "hospice", "part_d",
                                                        "medicaid_ltss", "medicaid_nf", "medicaid_crossover",
                                                        "medicaid_transport")},
                "total_paid": round(sum(v for k, v in b.items() if k != "part_d"), 2)})
        out["member_month"].extend(mine)
        # ---------- diagnoses by year (risk-eligible claims)
        dx_year = collections.defaultdict(set)
        all_dx_year = collections.defaultdict(set)
        typed = collections.defaultdict(list)
        for c in cl:
            codes = {nodot(x) for x in c["dx"]}
            y = c["thru"].year
            all_dx_year[y] |= codes
            typed[y].append((c["type"] if c["type"] != "DME" else "DME", codes))
            if c["type"] in ("IP", "OP") or (c["type"] == "PB" and c.get("ra")):
                if c["type"] == "IP" and fac.get(c["fac"], {}).get("kind") in ("IRF", "LTCH", "PSY", "HOSP"):
                    dx_year[y] |= codes
                elif c["type"] != "IP":
                    dx_year[y] |= codes
        # ---------- member years
        ed_dates = sorted(c["from"] for c in cl if c["type"] == "OP" and c.get("ed"))
        for y in range(first_year, last_year + 1):
            ms = [ym for ym in months if ym[0] == y]
            if not ms:
                continue
            py = y + 1
            jan = (py, 1) if (py, 1) <= w.last else ms[-1]
            stat_ym = jan if w.active(m, jan) else ms[-1]
            dual = w.dual_at(m, stat_ym)
            age = w.age_on(m, D(py, 2, 1))
            inst = w.institutional_at(m, stat_ym)
            new = (m["medicare_start"] > D(y, 1, 1))
            st = {"enrollment_status": "Institutional" if inst else ("New" if new else "Continuing"),
                  "medicaid_status": "Yes", "dual_status": "Full" if dual in ("02", "04", "08") else "Partial",
                  "orec": "Aged" if (m["orec"] == "0" and age >= 65) or age >= 65 else "Disabled",
                  "institutional_status": "Yes" if inst else "No", "gender": "Female" if m["sex"] == "2" else "Male",
                  "age": age, "orig_disabled": m["orec"] == "1" and age >= 65}
            if inst:
                st["medicaid_status"], st["dual_status"], st["orec"] = "", "", ""
            ps, lists = hcc.payment_score(py, st, dx_year[y])
            for model, (hccs, parts) in lists.items():
                for kind, code, coef in parts:
                    out["hcc_detail"].append({"member_id": mid, "payment_year": py, "dx_year": y, "model": model,
                                              "factor_kind": kind, "factor": code,
                                              "label": hcc.labels.get((model, code), "") if kind == "hcc" else "",
                                              "coefficient": coef})
            ch, chc = g.charlson(all_dx_year[y] | all_dx_year[y - 1])
            el, elc = g.elixhauser(all_dx_year[y] | all_dx_year[y - 1])
            hf = g.hfrs_score(all_dx_year[y] | all_dx_year[y - 1])
            ccw = g.ccw_flags(typed[y] + typed[y - 1])
            for col in ccw:
                out["ccw"].append({"member_id": mid, "year": y, "condition": col, "label": g.ccw[col]["label"]})
            mm = [r for r in mine if r["month"].startswith(str(y))]
            st_y = [s for s in stays_by_m[mid] if s["from"].year == y]
            out["member_year"].append({
                "member_id": mid, "year": y, "member_months": len(ms), "segment": w.seg_at(m, ms[-1]),
                "hcc_segment": ("INS" if inst else ("NE" if new else ("C" + {"Full": "F", "Partial": "P"}[
                    st["dual_status"]] + ("A" if st["orec"] == "Aged" else "D")))),
                "age_feb1_next": age, "total_paid": round(sum(r["total_paid"] for r in mm), 2),
                "pmpm": round(sum(r["total_paid"] for r in mm) / len(ms), 2),
                "ip_admits": sum(1 for s in st_y if s["kind"] == "IP" and s["part"] == 1),
                "ed_visits": sum(1 for s in st_y if s["kind"] in ("ED", "OBS")) +
                             sum(1 for s in st_y if s["kind"] == "IP" and s["part"] == 1 and s["via_ed"]),
                "snf_stays": sum(1 for s in st_y if s["kind"] == "SNF"),
                "payment_year": py, "hccs_v24": " ".join(lists.get("CMS-HCC-V24", ([], []))[0]),
                "hccs_v28": " ".join(lists.get("CMS-HCC-V28", ([], []))[0]),
                "raw_v24": ps.get("raw_v24", ""), "raw_v28": ps.get("raw_v28", ""),
                "blend_v24": ps.get("weight_v24", 0), "blend_v28": ps.get("weight_v28", 0),
                "risk_score": ps["risk_score"], "charlson": ch, "elixhauser_vw": el, "hfrs": hf,
                "hfrs_band": "high" if hf > 15 else ("intermediate" if hf >= 5 else "low"),
                "ccw_count": len(ccw), "died": int(bool(m["death"] and m["death"].year == y))})
        # ---------- discharges (acute index stays), readmissions, LACE, PQI
        ip = sorted([s for s in stays_by_m[mid] if s["kind"] == "IP"], key=lambda s: (s["from"], s["part"]))
        episodes = []
        for s in ip:
            if s["part"] == 1:
                episodes.append([s])
            elif episodes:
                episodes[-1].append(s)
        for i, ep in enumerate(episodes):
            first, last = ep[0], ep[-1]
            c0 = next(c for c in cl if c["cid"] == first["cid"])
            los = (last["thru"] - first["from"]).days
            age = w.age_on(m, first["from"])
            prior = {nodot(x) for c in cl if first["from"] - dt.timedelta(days=365) <= c["from"] < first["from"]
                     for x in c["dx"]}
            chs, _ = g.charlson(prior)
            ed6 = sum(1 for d in ed_dates if first["from"] - dt.timedelta(days=183) <= d < first["from"])
            nxt = episodes[i + 1][0] if i + 1 < len(episodes) else None
            acute_fac = fac.get(last["fac"], {}).get("kind") in ("HOSP",) or last["fac"] == "F9901"
            index = acute_fac and last["status"] not in ("20", "07", "02") and fac.get(first["fac"], {}).get(
                "kind") != "PSY"
            gap = (nxt["from"] - last["thru"]).days if nxt else None
            readmit = bool(index and nxt and 0 <= gap <= 30 and fac.get(nxt["fac"], {}).get("kind") != "PSY")
            pdx = nodot(c0["dx"][0])
            out["discharges"].append({
                "member_id": mid, "episode_id": first["stay_id"], "claims": " ".join(s["cid"] for s in ep),
                "facilities": " ".join(s["fac"] for s in ep), "admit_date": first["from"].isoformat(),
                "discharge_date": last["thru"].isoformat(), "los_days": los, "transfers": len(ep) - 1,
                "reason": first["reason"], "principal_dx": pdx,
                "ccsr_ip": g.ccsr.get(pdx, {}).get("default_ccsr_category_ip", ""),
                "drg": c0.get("drg", ""), "discharge_status": last["status"], "via_ed": int(first["via_ed"]),
                "pqi": g.pqi(pdx, {nodot(x) for x in c0["dx"]}, age, c0.get("admit_src", "")),
                "readmit_index": int(index), "readmit_30d": int(readmit),
                "days_to_next_admit": gap if gap is not None else "",
                "next_admit_date": nxt["from"].isoformat() if nxt else "",
                "lace": lace(los, first["via_ed"], chs, ed6), "paid": round(sum(
                    c["paid"] for c in cl if c["cid"] in {s["cid"] for s in ep}), 2)})
        for s in stays_by_m[mid]:
            if s["kind"] in ("SNF", "IRF", "LTCH", "HOSPICE"):
                out["episodes"].append({"member_id": mid, "episode_id": s["stay_id"], "kind": s["kind"],
                                        "facility": s["fac"], "start": s["from"].isoformat(),
                                        "end": s["thru"].isoformat(), "days": (s["thru"] - s["from"]).days,
                                        "interim_claims": s["parts"], "end_status": s["status"],
                                        "note": s["reason"]})
        for c in cl:
            if c["type"] == "OP" and c.get("ed"):
                pdx = nodot(c["dx"][0])
                n = g.nyu.get(pdx)
                out["ed_visits"].append({
                    "member_id": mid, "claim_id": c["cid"], "date": c["from"].isoformat(), "facility": c["fac"],
                    "observation": int(bool(c.get("obs"))), "principal_dx": pdx,
                    "ccsr_op": g.ccsr.get(pdx, {}).get("default_ccsr_category_op", ""),
                    "nyu_non_emergent": n["noner"] if n else "", "nyu_emergent_pc_treatable": n["epct"] if n else "",
                    "nyu_ed_care_preventable": n["edcnpa"] if n else "",
                    "nyu_ed_care_not_preventable": n["edcnnpa"] if n else "",
                    "nyu_injury": n["injury"] if n else "", "nyu_psych": n["psych"] if n else "",
                    "nyu_alcohol": n["alcohol"] if n else "", "nyu_drug": n["drug"] if n else "",
                    "nyu_unclassified": "" if n else "1", "admitted_elsewhere": int(c.get("status") == "02"),
                    "paid": c["paid"]})
    # risk tiers by year from the blended score
    by_y = collections.defaultdict(list)
    for r in out["member_year"]:
        by_y[r["year"]].append(r)
    for y, rs in by_y.items():
        sc = sorted(r["risk_score"] for r in rs)
        cut = [sc[int(len(sc) * q)] for q in (0.5, 0.8, 0.95)]
        for r in rs:
            r["risk_tier"] = ("4 top 5%" if r["risk_score"] >= cut[2] else "3 next 15%" if r["risk_score"] >= cut[1]
                              else "2 middle 30%" if r["risk_score"] >= cut[0] else "1 lower half")
    log("  analytic: %d member-months, %d member-years, %d discharges, %d ED visits" % (
        len(out["member_month"]), len(out["member_year"]), len(out["discharges"]), len(out["ed_visits"])))
    return out


NOTES = [
    ("cost", "total_paid is what the plan side pays or reimburses: Medicare A/B paid, Medicaid paid. part_d is drug cost "
             "shown for context only (the PDP pays it, and CCLF7 carries no paid amount), so it is left out of total_paid."),
    ("hcc", "Risk scores use the CMS-HCC tables by payment year: diagnoses from service year Y score payment year "
            "Y+1; V24 and V28 are each normalized and cut by the MA coding adjustment, then blended by the payment "
            "year's weights (2024 67/33, 2025 33/67, 2026+ V28 only)."),
    ("hcc", "Segment comes from the member's status in January of the payment year (or the last enrolled month): "
            "institutional after 90 days in a nursing facility; every member is Medicaid-eligible; dual Full/Partial "
            "from the dual status code. CMS scores month by month and uses the MMR; this key uses one status a year."),
    ("hcc", "Risk-eligible sources: inpatient (acute, IRF, LTCH, psych), outpatient, and professional visits with "
            "face-to-face stand-in codes. DME, ambulance, labs and therapy are left out. CMS filters by CPT/HCPCS, "
            "which is licensed, so the stand-in codes carry a ra flag instead."),
    ("ccw", "CCW flags use a two-year window (the year and the one before) for every condition and the common "
            "claim-count rules; conditions with extra logic (drug claims, age, sex) use the simple rule only."),
    ("readmission", "30-day readmission: an acute discharge alive, not to another hospital, not against advice, not "
                    "from a psychiatric hospital; any acute admission within 30 days counts (no planned-readmission "
                    "algorithm, so the rate runs a little high)."),
    ("pqi", "PQI flags use the AHRQ value sets on the principal diagnosis with the transfer and main exclusions; "
            "they are counts for drill-down, not risk-adjusted rates."),
    ("lace", "LACE uses Charlson from the year before admission and ED visits in the 6 months before."),
    ("comorbidity", "Charlson (Quan ICD-10 codes, original weights), Elixhauser (Quan codes, van Walraven weights) "
                    "and the Hospital Frailty Risk Score use diagnoses from the year and the year before."),
]
