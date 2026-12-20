#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build Blind Remakes Round 2 (Gemini / Antigravity on DERPY).

Reads real semantic layer rows and synthetic data directly from the repository:
  - V01: semantic-layer/ux/journeys/rows/objects.csv + journeys.json
  - V06: semantic-layer/ux/suite/rows/{fields,measures,terms,notes}-examples.csv
         + data/examples/cedar-valley/layer/{derived,flags,notes}.csv
         + semantic-layer/ux/suite/data/cv-pop-health.csv
Writes self-contained, zero-network HTML pages:
  - entries/gemini/r2/v01-patient-journeys/index.html
  - entries/gemini/r2/v06-cedar-valley/index.html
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

    if not os.path.exists(v01_tpl_path) and not os.path.exists(v06_tpl_path):
        print(f"Extraction check OK: V01 objects={v01_sem['object_count']} fields={len(v01_sem['fields'])} colormodes={len(v01_sem['colormodes'])}; V06 fields={len(cv_sem['fields'])} measures={len(cv_sem['measures'])} rows={len(cv_data)}")


if __name__ == "__main__":
    build()
