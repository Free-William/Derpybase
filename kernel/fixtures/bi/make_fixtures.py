# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Invented fixtures for bi_roundtrip (DRAFT). Run: python make_fixtures.py  (writes three_state.json)

three_state(): Codex 929's fixture. One approved measure, one date and one region. For an invented month, Cedar has
two approved facts worth 120 and 65 cents plus one held candidate whose value stays out of the export; Fir has one
approved fact worth zero; Birch has no eligible fact. Expected: Cedar 185 partial, Fir confirmed zero, Birch no
eligible result. Everything here is invented.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def three_state():
    return {
        "name": "Trail desk (invented)", "synthetic": False, "audience": "internal", "origin": {"kind": "fixture", "of": "Codex 929"},
        "tables": [
            {"name": "Region", "description": "One row per maintenance region.", "source": {"kind": "csv", "file": "region.csv"},
             "columns": [
                 {"name": "region", "caption": "Region", "datatype": "string", "folder": "Places",
                  "description": "Maintenance region.", "value_labels": {"CED": "Cedar", "FIR": "Fir", "BIR": "Birch"}, "sort_by": "region_order",
                  "derpy": {"how_to_use": ["Group any cost by region."], "approval": "approved"}},
                 {"name": "region_order", "caption": "Region order", "datatype": "int64", "hidden": True}],
             "measures": [], "hierarchies": [],
             "rows": [{"region": "CED", "region_order": 1}, {"region": "FIR", "region_order": 2}, {"region": "BIR", "region_order": 3}]},
            {"name": "Repair cost", "description": "One row per approved repair cost fact.", "source": {"kind": "csv", "file": "repair_cost.csv"},
             "columns": [
                 {"name": "fact_id", "caption": "Fact", "datatype": "string", "hidden": True},
                 {"name": "region", "datatype": "string", "hidden": True},
                 {"name": "work_date", "caption": "Work date", "datatype": "date", "folder": "Time", "format": "date",
                  "description": "Date the repair was done (the measure's period anchor)."},
                 {"name": "cost_cents", "caption": "Cost (row value)", "datatype": "int64", "hidden": True, "summarize": "sum"}],
             "measures": [
                 {"name": "approved_cost", "caption": "Approved cost", "formula": "sum(Repair cost.cost_cents)",
                  "format": "integer", "folder": "Money/Approved", "description": "Approved repair cost, in cents.",
                  "derpy": {"unit": "cents", "holds": 1, "hold_attr": "cost_cents",
                            "caveats": ["Held candidates are left out, so a region with a hold is a partial subtotal."],
                            "pairings": [{"kind": "use_with", "to": "Work date", "reason": "work date is its period anchor"}]}},
                 {"name": "facts", "caption": "Approved facts", "formula": "count_rows(Repair cost)", "format": "integer", "folder": "Money/Approved"},
                 {"name": "avg_cost", "caption": "Cost per fact", "formula": "ratio([approved_cost], [facts])", "format": "decimal:1",
                  "folder": "Money/Approved", "description": "Ratio of sums: approved cost over approved facts."}],
             "hierarchies": [],
             "rows": [{"fact_id": "F1", "region": "CED", "work_date": "2024-03-04", "cost_cents": 120},
                      {"fact_id": "F2", "region": "CED", "work_date": "2024-03-19", "cost_cents": 65},
                      {"fact_id": "F3", "region": "FIR", "work_date": "2024-03-11", "cost_cents": 0}]}],
        "relationships": [{"from_table": "Repair cost", "from_column": "region", "to_table": "Region", "to_column": "region",
                           "cardinality": "many_to_one", "active": True, "cross_filter": "single"}],
        "holds": [{"attr": "cost_cents", "code": "HOLD-UNRESOLVED", "reason": "candidate fact not yet approved", "keys": {"region": "CED"}}],
        "inventory": {"recognized": [], "opaque": [], "unresolved": []}, "notes": []}


if __name__ == "__main__":
    with open(os.path.join(HERE, "three_state.json"), "w") as f:
        json.dump(three_state(), f, indent=1)
    print("wrote three_state.json")
