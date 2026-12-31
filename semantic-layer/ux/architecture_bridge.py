#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The whole architecture in one moving picture: the DERPYBase hourglass (DRAFT).

Funnel, burst, gate, store, fan out, bloom. Every count the page shows is read here from two generated files,
never typed into the page:

  pipeline.json   the real reference-kernel run on the frozen stage-A inputs (pipeline_bridge.py): files, rows,
                  admission attempts, the refused unit, holds, store rows and the dictionary
  studio.html     Studio's draft semantic model (build_store.py + studio_bridge.py): the surfaces the planner can
                  route to, their row counts, and the fields in each semantic layer (app.html's LAYER_IDS)

The two halves come from two drafts: the input side from the kernel run, the output side from Studio's prototype
model. Neither is the flagship build, and the page says so. Nothing here opens data/stage-a/planted/.

Run from this folder:   python architecture_bridge.py      (writes architecture.html)
Python 3.9+, standard library only.
"""
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "pagekit"))
import pagekit  # noqa: E402


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


def studio_model(html):
    tag = '<script id="model" type="application/json">'
    i = html.index(tag) + len(tag)
    return json.loads(html[i:html.index("</script>", i)])


def layer_ids(app_js):
    """Studio's LAYER_IDS and CONFORMED, read from app.html so the page follows Studio if a field moves layer."""
    m = re.search(r"const LAYER_IDS = \{(.*?)\n\};", app_js, re.S)
    out = {}
    for name, body in re.findall(r"(\w+):\[([^\]]*)\]", m.group(1)):
        out[name] = re.findall(r"'([^']+)'", body)
    conf = re.findall(r"'([^']+)'", re.search(r"const CONFORMED = \[([^\]]*)\]", app_js).group(1))
    return out, conf


def build():
    p = json.loads(read("pipeline.json"))
    model = studio_model(read("studio.html"))
    layers, conformed = layer_ids(read("app.html"))

    loaded = set(p["intake_batches"])
    files = [f for f in p["files"] if f.get("batch") in loaded]
    payers = []
    for code in sorted(p["payers"]):
        fs = [f for f in files if f["src"] == code]
        payers.append({"code": code, "name": p["payers"][code], "files": len(fs), "rows": sum(f["rows"] for f in fs),
                       "kinds": sorted({f["kind"] for f in fs})})
    ref = [f for f in files if f["src"] == "ALL"]

    log = p["log"]
    data_log = [x for x in log if x["kind"] != "dictionary"]
    dict_log = [x for x in log if x["kind"] == "dictionary"]
    refused = [x for x in log if not x["ok"]]
    dict_rows = sum(x["admitted"] for x in dict_log)
    # a later period that trims an earlier one archives it and writes back what's left (kernel outcome 'trimmed'):
    # those pieces are store rows no intake row maps to
    trimmed = sum(n for _b, _a, outcome, n in p["outcomes"] if outcome == "trimmed")
    fact_rows = sum(x["admitted"] for x in data_log) + trimmed
    assert dict_rows + fact_rows == p["generated"]["store_rows"], "store rows must equal what the gate admitted and trimmed"
    gate_holds = sum(x["held"] for x in log)
    assert gate_holds == len(p["holds"])
    refusal = refused[0]
    retry = next(x for x in log if x["batch"].startswith(refusal["batch"] + ".") and x["ok"])
    rule = next(d for d in p["decisions"] if d[0] == "D-PIPE-01")

    facts = model["facts"]
    final = facts["claim_event"]["CUT-FINAL"]
    surfaces = [
        {"id": "tall", "name": "Tall rows", "what": "claim_event, partitioned by service month",
         "rows": len(final), "unit": "settled claim chains", "short": "settled claims", "tiny": "By month", "form": "tall_partitioned",
         "plain": "One row per settled claim, split by service month so it reads fast."},
        {"id": "mat", "name": "Ready-made table", "what": "mv_member_month (materialized)",
         "rows": len(facts["member_month"]), "unit": "member-month rows", "short": "member months", "tiny": "Ready-made",
         "members": len({r["member_key"] for r in facts["member_month"]}), "form": "materialized",
         "plain": "A table written out in advance for questions people ask every month."},
        {"id": "rollup", "name": "Rollup", "what": "rollup_claim_payer_month",
         "rows": len({(r["payer"], r["svc_month"]) for r in final}), "unit": "payer × month cells (counted from the claim rows; no table is written)", "short": "payer-month totals", "tiny": "Totals", "form": "rollup",
         "plain": "Totals added up ahead of time, so a dashboard doesn't have to add them again."},
        {"id": "star", "name": "Star", "what": "star (kernel/semantic_layer.py, Heronwood rows only; Studio's planner never routes to it)",
         "rows": None, "unit": "facts around shared keys", "short": "facts around shared keys", "tiny": "Star", "form": "star",
         "plain": "Facts in the middle, descriptions around them: the shape BI tools expect."},
        {"id": "held", "name": "Held view", "what": "claim_held",
         "rows": len(facts["claim_held"]["CUT-FINAL"]), "unit": "held claim chains", "short": "held claims", "tiny": "Still waiting", "form": "tall",
         "plain": "Claim chains held at settlement (F-A4), kept in view instead of quietly dropped. Not the same as the gate's holds."},
        {"id": "wide", "name": "Wide view (later)", "what": "v_claim_wide (not generated yet)",
         "rows": None, "unit": "proposed only when needed", "short": "proposed only when needed", "tiny": "Later", "form": "proposed",
         "plain": "Not built. The planner proposes it if people keep asking provider questions."},
    ]
    fields = {f["id"]: f for f in model["sem_fields"]}
    combined = [x for x in layers["both"] if x not in conformed]
    lay = {
        "fin": {"name": "Finance", "col": "#4b3fd1", "fields": len(layers["fin"]),
                "sample": [fields[x]["name"] for x in ("paid", "mm_any", "plan") if x in fields],
                "status": dict(Counter(fields[x]["status"] for x in layers["fin"]))},
        "care": {"name": "Care", "col": "#e76f51", "fields": len(layers["care"]),
                 "sample": [fields[x]["name"] for x in ("claim_events", "provider", "dx") if x in fields],
                 "status": dict(Counter(fields[x]["status"] for x in layers["care"]))},
        "shared": {"keys": [fields[x]["name"] for x in conformed], "combined": [fields[x]["name"] for x in combined]},
    }
    assert len(layers["fin"]) + len(layers["care"]) + len(layers["both"]) == len(model["sem_fields"])

    return {
        "made_by": "semantic-layer/ux/architecture_bridge.py",
        "sources": {"input": p["generated"]["by"] + " · " + p["generated"]["kernel"],
                    "output": "studio.html model (" + model["build"]["status"] + ")"},
        "payers": payers,
        "reference": {"files": len(ref), "rows": sum(f["rows"] for f in ref), "name": ", ".join(f["file"] for f in ref)},
        "files": len(files), "rows_in": sum(f["rows"] for f in files),
        "dictionary_keys": len(p["terms"]), "dictionary_rows": dict_rows,
        "attempts": len(log), "admitted_attempts": sum(1 for x in log if x["ok"]),
        "refused": {"batch": refusal["batch"], "values": refusal["rows"], "reasons": refusal.get("n_reasons"),
                    "retry": retry["batch"], "retry_admitted": retry["admitted"],
                    "rule": rule[0], "rule_text": rule[2]},
        "holds_gate": gate_holds, "holds_intake": len(p["pre_holds"]),
        "hold_codes": sorted({h[6] for h in p["holds"]} | {h["code"] for h in p["pre_holds"]}),
        "fact_rows": fact_rows, "trimmed": trimmed, "store_rows": p["generated"]["store_rows"],
        "surfaces": surfaces, "layers": lay, "fields": len(model["sem_fields"]),
        "outputs": ["People", "Power BI", "Tableau", "AI agents"],
        "payer_files": sum(x["files"] for x in payers), "stage_a_csvs": len(p["files"]),
    }


def main():
    data = build()
    pagekit.write_data(os.path.join(HERE, "architecture_app.html"), os.path.join(HERE, "architecture.html"),
                       data, ensure_ascii=False)
    print("wrote architecture.html:", data["files"], "files,", data["rows_in"], "rows in,", data["store_rows"],
          "store rows,", len(data["surfaces"]), "surfaces,", data["fields"], "fields")
    return data


if __name__ == "__main__":
    main()
