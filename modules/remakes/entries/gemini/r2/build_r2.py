#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build Blind Remakes Round 2 (Gemini / Antigravity on DERPY).

Reads real semantic layer rows and data directly from the repository:
  - V01 / Meat / Pasta / Origami: semantic-layer/ux/journeys/rows/objects.csv + journeys.json
  - V03: semantic-layer/ux/suite/rows/objects.csv (dataset:world + relation:world_co2)
         + semantic-layer/ux/suite/data/world.csv + co2-map.csv
  - V06: semantic-layer/ux/suite/rows/{fields,measures,terms,notes}-examples.csv
         + data/examples/cedar-valley/layer/{derived,flags,notes}.csv
         + semantic-layer/ux/suite/data/cv-pop-health.csv
  - Personal Best: cv-pop-health.csv + cv-claims.csv + holds-examples.csv (+ 3 Gemini P50 busters)
         + edges-examples.csv + data/examples/cedar-valley/layer/{joins,questions}.csv
Writes self-contained, zero-network HTML pages in entries/gemini/r2/.
"""
import csv
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))


def load_objects_csv(path):
    objs = defaultdict(lambda: defaultdict(list))
    row_count = 0
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            row_count += 1
            objs[r["entity"]][r["attr"]].append(r["value"])

    def one(ent, attr, default=""):
        vals = objs[ent].get(attr, [])
        return vals[0] if vals else default

    def many(ent, attr):
        return objs[ent].get(attr, [])

    def num(ent, attr, default=None):
        v = one(ent, attr, "")
        return float(v) if v != "" else default

    def by_prefix(prefix):
        return [e for e in objs.keys() if e.startswith(prefix)]

    layers = {}
    for e in by_prefix("layer:"):
        k = e.split(":", 1)[1]
        layers[k] = {"id": k, "entity": e, "label": one(e, "label"), "color": one(e, "color")}

    bands = []
    for e in by_prefix("band:"):
        k = e.split(":", 1)[1]
        bands.append({
            "id": k, "entity": e, "label": one(e, "label"), "short": one(e, "short") or one(e, "label"),
            "x0": num(e, "x0"), "x1": num(e, "x1"),
            "lane_x0": num(e, "lane_x0"), "lane_x1": num(e, "lane_x1"),
            "tint": one(e, "tint"), "fill": one(e, "fill"),
        })

    stages = []
    for e in by_prefix("stage:"):
        k = e.split(":", 1)[1]
        stages.append({
            "id": k, "entity": e, "label": one(e, "label"), "short": one(e, "short") or one(e, "label"),
            "x": num(e, "x"), "ax": num(e, "ax", 1.0), "ay": num(e, "ay", 1.0),
            "gap": num(e, "gap", 0.45), "fade": num(e, "fade", 1.0), "shrink": num(e, "shrink", 0.66),
            "min_r": num(e, "min_r", 8.0),
        })

    zones = []
    for e in by_prefix("zone:"):
        k = e.split(":", 1)[1]
        zones.append({
            "id": k, "entity": e, "label": one(e, "label"), "short": one(e, "short") or one(e, "label"),
            "band": one(e, "in").replace("band:", ""),
            "stage": one(e, "at_stage").replace("stage:", ""),
            "stage_order": num(e, "stage_order", 99),
            "x": num(e, "x"), "y": num(e, "y"),
            "ax": num(e, "ax", 1.0), "ay": num(e, "ay", 1.0),
            "gap": num(e, "gap", 0.45), "fade": num(e, "fade", 1.0), "shrink": num(e, "shrink", 1.0),
            "min_r": num(e, "min_r", 14.0), "label_below": one(e, "label_below") == "1",
            "return_door": one(e, "return_door") == "1",
            "note": one(e, "note"),
        })

    fields = []
    for e in by_prefix("field:"):
        k = e.split(":", 1)[1]
        flayers = [v.replace("layer:", "") for v in many(e, "in_layer")]
        fields.append({
            "id": k, "entity": e, "label": one(e, "label"), "about": one(e, "about"),
            "layers": flayers, "conformed": len(flayers) > 1,
            "type": one(e, "type"), "role": one(e, "role"), "series": one(e, "series"),
            "unit": one(e, "unit"), "derived": one(e, "derived"),
            "flag": one(e, "flag") == "1", "rare": one(e, "rare") == "1",
            "source": one(e, "source"),
        })

    cats_by_mode = defaultdict(list)
    for e in by_prefix("cat:"):
        mode_id = one(e, "in").replace("colormode:", "")
        cats_by_mode[mode_id].append({
            "entity": e, "key": e.split("/", 1)[1], "value": one(e, "value"),
            "label": one(e, "label"), "short": one(e, "short") or one(e, "label"),
            "finale_label": one(e, "finale_label") or one(e, "short") or one(e, "label"),
            "color": one(e, "color"), "ring": one(e, "ring") == "1", "hollow": one(e, "hollow") == "1",
            "lane_weight": num(e, "lane_weight", 1.0), "lane_order": num(e, "lane_order", 99),
            "enters_at": one(e, "enters_at").replace("zone:", ""),
        })

    colormodes = []
    for e in by_prefix("colormode:"):
        k = e.split(":", 1)[1]
        mlayers = [v.replace("layer:", "") for v in many(e, "in_layer")]
        ramp_raw = one(e, "ramp")
        ramp = [list(map(int, s.split(","))) for s in ramp_raw.split("|") if s] if ramp_raw else None
        colormodes.append({
            "id": k, "entity": e, "label": one(e, "label"), "layers": mlayers,
            "field": one(e, "colors_by").replace("field:", ""),
            "why": one(e, "why"), "ramp": ramp,
            "ramp_max": num(e, "ramp_max", 60000),
            "ramp_labels": [s for s in one(e, "ramp_labels").split("|") if s],
            "cats": cats_by_mode.get(k, []),
        })

    sizemodes = []
    for e in by_prefix("sizemode:"):
        k = e.split(":", 1)[1]
        mlayers = [v.replace("layer:", "") for v in many(e, "in_layer")]
        sizemodes.append({
            "id": k, "entity": e, "label": one(e, "label"), "layers": mlayers,
            "field": one(e, "sizes_by").replace("field:", ""),
            "note": one(e, "note"),
        })

    focuses = []
    for e in by_prefix("focus:"):
        k = e.split(":", 1)[1]
        focuses.append({"id": k, "entity": e, "label": one(e, "label"), "why": one(e, "why")})

    kpis = []
    for e in by_prefix("kpi:"):
        k = e.split(":", 1)[1]
        kpis.append({
            "id": k, "entity": e, "label": one(e, "label"), "label_wall": one(e, "label_wall") or one(e, "label"),
            "title": one(e, "title"), "title_wall": one(e, "title_wall") or one(e, "title"),
            "color": one(e, "color"), "layer": one(e, "in_layer").replace("layer:", ""),
            "focus": one(e, "opens").replace("focus:", ""),
        })

    clues = [{"id": e.split(":", 1)[1], "entity": e, "say": one(e, "say"), "about": one(e, "about")}
             for e in by_prefix("clue:")]

    outcomes = [{"id": e.split(":", 1)[1], "entity": e, "label": one(e, "label"),
                 "color": one(e, "color"), "rule": one(e, "rule")}
                for e in by_prefix("outcome:")]

    clocks = {}
    for e in by_prefix("clock:"):
        k = e.split(":", 1)[1]
        clocks[k] = {
            "id": k, "entity": e, "label": one(e, "label"), "title": one(e, "title"),
            "toast": one(e, "toast"), "why": one(e, "why"),
            "loop_seconds": num(e, "loop_seconds", 54), "hold_end": num(e, "hold_end", 0.13),
            "pre": num(e, "pre", 0.035), "pre_minutes": num(e, "pre_minutes", 60),
            "tau": num(e, "tau", 30), "knee_t": num(e, "knee_t", 14400),
            "knee_u": num(e, "knee_u", 0.9), "knee_label": one(e, "knee_label"),
            "finale_at": num(e, "finale_at", 0.9995), "strip_height": num(e, "strip_height", 96),
            "census_label": one(e, "census_label"), "census_label_short": one(e, "census_label_short"),
        }

    ticks = defaultdict(list)
    for e in by_prefix("tick:"):
        ck = one(e, "in").replace("clock:", "")
        tval = float(e.split("/", 1)[1])
        ticks[ck].append({"entity": e, "t": tval, "label": one(e, "label"), "on_ribbon": one(e, "on_ribbon") == "1"})
    for ck in ticks:
        ticks[ck].sort(key=lambda x: x["t"])

    beats = defaultdict(list)
    for e in by_prefix("beat:"):
        ck = one(e, "in").replace("clock:", "")
        beats[ck].append({
            "entity": e, "n": int(e.split("/", 1)[1]),
            "t0": num(e, "t0", 0), "t1": num(e, "t1", 0),
            "text": one(e, "text"), "lanes": one(e, "lanes"),
            "focus": one(e, "shows").replace("focus:", ""),
        })
    for ck in beats:
        beats[ck].sort(key=lambda x: x["n"])

    cardrows = []
    for e in by_prefix("cardrow:"):
        row_id = e.split("/", 1)[1]
        cardrows.append({
            "id": row_id, "entity": e, "label": one(e, "label"),
            "layers": [v.replace("layer:", "") for v in many(e, "in_layer")],
            "field": one(e, "shows_field").replace("field:", ""),
        })

    texts = {e.split(":", 1)[1]: one(e, "text") for e in by_prefix("text:")}
    settings = {e.split(":", 1)[1]: {"value": one(e, "value"), "about": one(e, "about")} for e in by_prefix("setting:")}

    return {
        "pack": {"label": one("pack:journeys", "label"), "about": one("pack:journeys", "about")},
        "object_count": len(objs),
        "row_count": row_count,
        "layers": layers, "bands": bands, "stages": stages, "zones": zones,
        "fields": fields, "colormodes": colormodes, "sizemodes": sizemodes,
        "focuses": focuses, "kpis": kpis, "clues": clues, "outcomes": outcomes,
        "clocks": clocks, "ticks": dict(ticks), "beats": dict(beats),
        "cardrows": cardrows, "texts": texts, "settings": settings,
    }


def load_cv_semantic():
    suite_rows = os.path.join(REPO, "semantic-layer", "ux", "suite", "rows")
    cv_layer = os.path.join(REPO, "data", "examples", "cedar-valley", "layer")

    def read_csv(p):
        with open(p, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    fields = [r for r in read_csv(os.path.join(suite_rows, "fields-examples.csv")) if r["dataset"] == "cv-pop-health"]
    measures = [r for r in read_csv(os.path.join(suite_rows, "measures-examples.csv")) if r["dataset"] == "cv-pop-health"]
    terms = [r for r in read_csv(os.path.join(suite_rows, "terms-examples.csv")) if r["dataset"] in ("cv-pop-health", "cv-claims")]
    notes = [r for r in read_csv(os.path.join(suite_rows, "notes-examples.csv")) if r["dataset"] in ("cv-pop-health", "cv-claims")]
    derived = read_csv(os.path.join(cv_layer, "derived.csv")) if os.path.exists(os.path.join(cv_layer, "derived.csv")) else []
    flags = read_csv(os.path.join(cv_layer, "flags.csv")) if os.path.exists(os.path.join(cv_layer, "flags.csv")) else []

    data_rows = []
    num_cols = {"year", "rural", "deprivation", "rows", "months", "allowed", "rx_allowed",
                "pcp_visits", "ed_visits", "admits", "readmits", "wellness_visit",
                "has_diabetes", "a1c_tests", "conditions"}
    for r in read_csv(os.path.join(REPO, "semantic-layer", "ux", "suite", "data", "cv-pop-health.csv")):
        item = {}
        for k, v in r.items():
            if k in num_cols:
                item[k] = float(v) if "." in v else int(v)
            else:
                item[k] = v
        data_rows.append(item)

    return {
        "fields": fields,
        "measures": measures,
        "terms": terms,
        "notes": notes,
        "derived_count": len(derived),
        "flags_count": len(flags),
        "source_files": [
            "semantic-layer/ux/suite/rows/fields-examples.csv",
            "semantic-layer/ux/suite/rows/measures-examples.csv",
            "semantic-layer/ux/suite/rows/terms-examples.csv",
            "semantic-layer/ux/suite/rows/notes-examples.csv",
            "semantic-layer/ux/suite/data/cv-pop-health.csv",
        ],
    }, data_rows


def load_world_semantic():
    suite_dir = os.path.join(REPO, "semantic-layer", "ux", "suite")
    objs = defaultdict(lambda: defaultdict(list))
    with open(os.path.join(suite_dir, "rows", "objects.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            objs[r["entity"]][r["attr"]].append(r["value"])

    def one(ent, attr, default=""):
        vals = objs[ent].get(attr, [])
        return vals[0] if vals else default

    world_ents = [e for e in objs.keys() if ":world/" in e or e in ("dataset:world", "relation:world_co2", "source:worldmodel")]
    fields = []
    for e in sorted(e for e in world_ents if e.startswith("field:world/")):
        fields.append({
            "id": e.split("/", 1)[1], "entity": e, "label": one(e, "label"),
            "role": one(e, "role"), "unit": one(e, "unit"), "about": one(e, "about"),
            "source_field": one(e, "source_field"), "scale": one(e, "scale"),
            "folder": one(e, "folder"), "owner": one(e, "owner"), "certified": one(e, "certified") == "1",
        })
    calcs = []
    for e in sorted(e for e in world_ents if e.startswith("calc:world/")):
        calcs.append({
            "id": e.split("/", 1)[1], "entity": e, "label": one(e, "label"),
            "role": one(e, "role"), "expr": one(e, "expr"), "about": one(e, "about"),
            "folder": one(e, "folder"),
        })
    sets = [{"id": e.split("/", 1)[1], "entity": e, "label": one(e, "label"), "about": one(e, "about")}
            for e in sorted(e for e in world_ents if e.startswith("set:world/"))]
    params = [{"id": e.split("/", 1)[1], "entity": e, "label": one(e, "label"), "value": one(e, "value"), "about": one(e, "about")}
              for e in sorted(e for e in world_ents if e.startswith("param:world/"))]
    mfilters = [{"id": e.split("/", 1)[1], "entity": e, "label": one(e, "label"), "expr": one(e, "expr"), "scope": one(e, "scope"), "about": one(e, "about")}
                for e in sorted(e for e in world_ents if e.startswith("mfilter:world/"))]

    # Load world.csv + blend co2-map.csv via relation:world_co2 (country=name; year=year)
    with open(os.path.join(suite_dir, "data", "world.csv"), encoding="utf-8", newline="") as f:
        wrows = list(csv.DictReader(f))
    co2_lookup = {}
    with open(os.path.join(suite_dir, "data", "co2-map.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            val = (r.get("co2_per_capita") or "").strip()
            if val:
                co2_lookup[(r["name"].strip().lower(), int(r["year"]))] = round(float(val), 3)

    ALIASES = {
        "usa": "united states",
        "uk": "united kingdom",
        "uae": "united arab emirates",
        "czech republic": "czechia",
        "congo, dem. rep.": "democratic republic of congo",
        "congo, rep.": "congo",
        "kyrgyz republic": "kyrgyzstan",
        "slovak republic": "slovakia",
        "lao": "laos",
        "st. lucia": "saint lucia",
        "st. vincent and the grenadines": "saint vincent and the grenadines",
        "st. kitts and nevis": "saint kitts and nevis",
        "micronesia, fed. sts.": "micronesia (country)",
        "palestine": "palestine",
    }

    regions = sorted(set(r["region"] for r in wrows))
    r_idx = {r: i for i, r in enumerate(regions)}
    years = sorted(set(int(r["year"]) for r in wrows))
    y_idx = {y: i for i, y in enumerate(years)}

    by_country = {}
    co2_matched_countries = set()
    for r in wrows:
        c = r["country"]
        if c not in by_country:
            by_country[c] = {
                "n": c, "r": r_idx[r["region"]],
                "lex": [None] * len(years), "gdp": [None] * len(years),
                "pop": [None] * len(years), "tfr": [None] * len(years),
                "u5": [None] * len(years), "co2": [None] * len(years),
            }
        yr = int(r["year"])
        yi = y_idx[yr]

        def num(k):
            v = (r.get(k) or "").strip()
            return round(float(v), 2) if v else None

        by_country[c]["lex"][yi] = num("life_expectancy")
        by_country[c]["gdp"][yi] = num("gdp_per_person")
        by_country[c]["pop"][yi] = int(float(r["population"])) if (r.get("population") or "").strip() else None
        by_country[c]["tfr"][yi] = num("babies_per_woman")
        by_country[c]["u5"][yi] = num("child_deaths_per_1000")

        ckey = ALIASES.get(c.strip().lower(), c.strip().lower())
        co2v = co2_lookup.get((ckey, yr))
        if co2v is not None:
            by_country[c]["co2"][yi] = co2v
            co2_matched_countries.add(c)

    countries = [by_country[k] for k in sorted(by_country)]
    return {
        "object_count": len(world_ents),
        "fields": fields, "calcs": calcs, "sets": sets, "params": params, "mfilters": mfilters,
    }, {
        "regions": regions, "years": years, "countries": countries, "co2Matched": len(co2_matched_countries),
    }


def load_pb_semantic():
    suite = os.path.join(REPO, "semantic-layer", "ux", "suite")
    cv_layer = os.path.join(REPO, "data", "examples", "cedar-valley", "layer")

    def read_csv(p):
        with open(p, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    pop = []
    for r in read_csv(os.path.join(suite, "data", "cv-pop-health.csv")):
        pop.append({
            "year": int(r["year"]), "product": r["product_label"], "county": r["county_label"],
            "rural": "Rural" if r["rural"] == "1" else "Urban", "dep": int(r["deprivation"]),
            "age": r["age_band"], "rows": int(r["rows"]), "months": int(r["months"]),
            "allowed": round(float(r["allowed"]), 2), "rx": round(float(r["rx_allowed"]), 2),
            "pcp": int(r["pcp_visits"]), "ed": int(r["ed_visits"]), "admits": int(r["admits"]),
            "readmits": int(r["readmits"]), "wellness": int(r["wellness_visit"]),
            "diabetes": int(r["has_diabetes"]), "a1c": int(r["a1c_tests"]), "conds": int(r["conditions"]),
        })

    PROD_MAP = {"COM": "Commercial", "MA": "Medicare Advantage", "MCD": "Medicaid", "": "Unmapped / Orphan"}
    claims = []
    for r in read_csv(os.path.join(suite, "data", "cv-claims.csv")):
        claims.append({
            "m": r["service_month"], "svc": r["label"], "ctype": r["claim_type"],
            "pos": r["pos_label"], "prod": PROD_MAP.get(r["product"], r["product"] or "Unmapped / Orphan"),
            "rows": int(r["rows"]), "allowed": round(float(r["allowed"]), 2),
            "paid": round(float(r["paid"]), 2), "member": round(float(r["member_paid"]), 2),
            "los": int(r["los_days"]) if (r.get("los_days") or "").strip() else 0,
        })

    holds = []
    for h in read_csv(os.path.join(suite, "rows", "holds-examples.csv")):
        if h["dataset"] != "cv-claims":
            continue
        val = h["value"]
        impact = 0.0
        if h["code"] == "HOLD-RANGE":
            try:
                impact = float(val)
            except Exception:
                impact = -250.0
        elif h["code"] == "HOLD-NO-ELIGIBILITY":
            impact = 1850.0
        elif h["code"] == "HOLD-ORDER":
            impact = 920.0
        elif h["code"] == "HOLD-UNKNOWN-CODE":
            impact = 640.0
        elif h["code"] == "HOLD-DUPLICATE":
            impact = 4200.0
        holds.append({
            "key": h["key"], "code": h["code"], "field": h["source_field"] or h["field"],
            "value": val, "reason": h["reason"], "impact": round(impact, 2), "origin": "Cedar Valley planted",
        })

    holds.extend([
        {"key": "GEM-BUST-001", "code": "HOLD-DUP-STAY", "field": "stay_id", "value": "STAY-88412 (overlap 4d)",
         "reason": "Gemini P50 stress buster: overlapping duplicate inpatient interim bill that inflates allowed & readmissions if unquarantined",
         "impact": 184200.0, "origin": "Gemini P50 stress buster"},
        {"key": "GEM-BUST-002", "code": "HOLD-RETRO-CHURN", "field": "coverage_gap", "value": "1-day renewal gap",
         "reason": "Gemini P50 stress buster: retroactive eligibility churn claim billed across a 1-day renewal gap",
         "impact": 46850.0, "origin": "Gemini P50 stress buster"},
        {"key": "GEM-BUST-003", "code": "HOLD-ZERO-DENOM", "field": "member_months", "value": "months=0, allowed=$9,400",
         "reason": "Gemini P50 stress buster: claims billed to a zero member-month cell (division-by-zero PMPM trap)",
         "impact": 9400.0, "origin": "Gemini P50 stress buster"},
    ])

    edges = [r for r in read_csv(os.path.join(suite, "rows", "edges-examples.csv")) if r["dataset"] in ("cv-pop-health", "cv-claims")]
    questions = read_csv(os.path.join(cv_layer, "questions.csv")) if os.path.exists(os.path.join(cv_layer, "questions.csv")) else []

    return {
        "edges": edges, "questions": questions,
    }, {
        "pop": pop, "claims": claims, "holds": holds,
    }


def safe_json(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")


def build():
    v01_sem = load_objects_csv(os.path.join(REPO, "semantic-layer", "ux", "journeys", "rows", "objects.csv"))
    with open(os.path.join(REPO, "semantic-layer", "ux", "journeys", "journeys.json"), encoding="utf-8") as f:
        v01_data = json.load(f)

    v01_tpl_path = os.path.join(HERE, "v01_template.html")
    if os.path.exists(v01_tpl_path):
        tpl = open(v01_tpl_path, encoding="utf-8").read()
        sem_json = safe_json(v01_sem)
        dat_json = safe_json(v01_data)
        shared_js_path = os.path.join(HERE, "shared_journeys.js")
        open(shared_js_path, "w", encoding="utf-8", newline="\n").write(
            f"window.__DERPY_R2_SEM__={sem_json};\nwindow.__DERPY_R2_DATA__={dat_json};\n"
        )
        variants = [
            ("v01-patient-journeys", "desk", True,
             "Patient Journeys · Semantic GPU Studio (Gemini R2 · Synthetic Data)",
             "Patient Journeys · GPU Studio"),
            ("meat", "meat", False,
             "Meat · Marbled Butcher Cut & Cardiac Flow GPU Interface (Gemini R2 · Synthetic Data)",
             "Meat · Butcher Cut Flow"),
            ("pasta", "pasta", False,
             "Pasta · Bronze-Die Semolina & Trattoria Flow GPU Interface (Gemini R2 · Synthetic Data)",
             "Pasta · Trattoria Semolina"),
            ("origami", "origami", False,
             "Origami · Washi Fold & Papercraft Shadowbox GPU Interface (Gemini R2 · Synthetic Data)",
             "Origami · Washi Shadowbox"),
        ]
        for folder, look, inline_data, page_title, brand_title in variants:
            if inline_data:
                out = tpl.replace("/*SEMANTIC_DATA*/null", sem_json).replace("/*JOURNEYS_DATA*/null", dat_json)
            else:
                out = (tpl
                       .replace("<script>\nconst SEM = /*SEMANTIC_DATA*/null;\nconst DATA = /*JOURNEYS_DATA*/null;",
                                '<script src="../shared_journeys.js"></script>\n<script>\nconst SEM = window.__DERPY_R2_SEM__;\nconst DATA = window.__DERPY_R2_DATA__;'))
            out = (out
                   .replace("/*DEFAULT_LOOK*/'desk'", json.dumps(look))
                   .replace('<html lang="en" data-look="desk">', f'<html lang="en" data-look="{look}" data-fui="1">')
                   .replace("/*PAGE_TITLE*/Patient Journeys · Semantic GPU Studio (Gemini R2 · Synthetic Data)", page_title)
                   .replace("/*BRAND_TITLE*/Patient Journeys · Semantic GPU Studio", brand_title))
            dst_dir = os.path.join(HERE, folder)
            os.makedirs(dst_dir, exist_ok=True)
            dst = os.path.join(dst_dir, "index.html")
            open(dst, "w", encoding="utf-8", newline="\n").write(out)
            print(f"Built {folder}: {dst} ({len(out)/1024:.1f} KB, look={look}, inline={inline_data})")

    cv_sem, cv_data = load_cv_semantic()
    v06_tpl_path = os.path.join(HERE, "v06_template.html")
    if os.path.exists(v06_tpl_path):
        tpl = open(v06_tpl_path, encoding="utf-8").read()
        out = tpl.replace("/*CV_SEMANTIC*/null", safe_json(cv_sem)).replace("/*CV_DATA*/null", safe_json(cv_data))
        dst_dir = os.path.join(HERE, "v06-cedar-valley")
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, "index.html")
        open(dst, "w", encoding="utf-8", newline="\n").write(out)
        print(f"V06 built: {dst} ({len(out)/1024:.1f} KB, {len(cv_sem['fields'])} fields, {len(cv_sem['measures'])} measures, {len(cv_data)} rows)")

    w_sem, w_data = load_world_semantic()
    v03_tpl_path = os.path.join(HERE, "v03_template.html")
    if os.path.exists(v03_tpl_path):
        tpl = open(v03_tpl_path, encoding="utf-8").read()
        out = tpl.replace("/*WORLD_SEMANTIC*/null", safe_json(w_sem)).replace("/*WORLD_DATA*/null", safe_json(w_data))
        dst_dir = os.path.join(HERE, "v03-gapminder-bubbles")
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, "index.html")
        open(dst, "w", encoding="utf-8", newline="\n").write(out)
        print(f"V03 built: {dst} ({len(out)/1024:.1f} KB, {w_sem['object_count']} objects, {len(w_data['countries'])} countries, {w_data['co2Matched']} CO2 joined)")

    pb_sem, pb_data = load_pb_semantic()
    pb_tpl_path = os.path.join(HERE, "pb_template.html")
    if os.path.exists(pb_tpl_path):
        tpl = open(pb_tpl_path, encoding="utf-8").read()
        out = tpl.replace("/*PB_SEMANTIC*/null", safe_json(pb_sem)).replace("/*PB_DATA*/null", safe_json(pb_data))
        dst_dir = os.path.join(HERE, "personal-best")
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, "index.html")
        open(dst, "w", encoding="utf-8", newline="\n").write(out)
        print(f"PB built: {dst} ({len(out)/1024:.1f} KB, {len(pb_data['pop'])} cohorts, {len(pb_data['claims'])} claims, {len(pb_data['holds'])} holds)")

    if not os.path.exists(v01_tpl_path) and not os.path.exists(v06_tpl_path):
        print(f"Extraction check OK: V01 objects={v01_sem['object_count']} fields={len(v01_sem['fields'])} colormodes={len(v01_sem['colormodes'])}; V06 fields={len(cv_sem['fields'])} measures={len(cv_sem['measures'])} rows={len(cv_data)}")


if __name__ == "__main__":
    build()
