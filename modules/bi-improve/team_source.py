# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A Tableau data source the way a team builds one by hand (DRAFT, invented).

The starting point for T1b: a published data source on the Heronwood demo warehouse, in the shape Tableau Desktop
saves (written by the round trip's Tableau writer, whose files Desktop opens), then edited the way teams work around
Tableau's data pane:

- number prefixes to force an order ("01 Payer", "02 Paid Amount"), because the pane sorts A to Z;
- flat folders, numbered too ("1. Measures", "2. Dates"), because folders can't nest;
- the fact table's copy of each key still visible next to the dimension's ("payer_code" and "payer_code (dim_payer)");
- calculations named Calculation_<digits> with a caption and nothing else;
- one row-level ratio left on SUM, which adds ratios up;
- a single thin description, no drill paths, no value labels.

Every field name in it is one Tableau derived, and T1b must keep every one: a workbook built on this data source refers
to fields by name. Everything here is invented; nothing describes a real team or person.

Run: python team_source.py OUT.tds [--server host:port]
"""
import copy
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bi-blend"))
import blend  # noqa: E402
import demo_warehouse as dw  # noqa: E402

b = blend.b
USER_NS = "http://www.tableausoftware.com/xml/user"
ET.register_namespace("user", USER_NS)

# what the team typed, by Tableau field name (a name with no caption shows as itself)
CAPTIONS = {
    "payer_code (dim_payer)": "01 Payer", "payer_name": "01b Payer Name", "paid_amt": "02 Paid Amount",
    "claim_count": "03 Claim Count", "allowed_amt": "04 Allowed", "billed_amt": "05 Billed", "bill_kind": "Bill Kind",
    "claim_status": "Status", "specialty": "Specialty", "cal_year": "Year", "month_key": "Month",
}
FOLDERS = {
    "1. Measures": ["paid_amt", "claim_count", "allowed_amt", "billed_amt", "Calculation_1739204811", "Calculation_1739204812"],
    "2. Dates": ["cal_year", "month_key", "svc_month", "paid_month", "maturity"],
    "3. Payer": ["payer_code (dim_payer)", "payer_name"],
    "4. Provider": ["provider_name (dim_provider)", "specialty"],
    "zz Other": ["bill_kind", "claim_status", "settle_rule", "dx_code", "plan_on_svc", "age_band_on_svc", "load_batch"],
}
CALCS = [   # (name, caption, formula, aggregation)
    ("Calculation_1739204811", "Paid per Claim", "SUM([paid_amt]) / SUM([claim_count])", None),
    ("Calculation_1739204812", "Allowed Ratio", "[paid_amt] / [allowed_amt]", "Sum"),     # a row-level ratio, summed
]
THIN = {"paid_amt": "paid amount", "specialty": "spec group"}


def postgres_catalog(url=None):
    """The Heronwood warehouse's catalog as Postgres would report it, built from a SQLite copy when no server is given."""
    import dbconnect as dbc
    if url:
        return dbc.catalog(dbc.connect(url))
    import tempfile
    cat = dbc.catalog(dbc.connect(dw.build_sqlite(tempfile.mkdtemp(prefix="team-"))))
    cat["database"] = {"kind": "postgres", "server": "localhost", "port": 5432, "dbname": "warehouse", "schema": "heronwood", "sslmode": ""}
    return cat


def team_tds(cat, server=None):
    """The team's Claim data source as text."""
    rows = blend.facts_rows(cat) + blend.propose(cat)     # what the database declares, nothing described
    # the team joined providers by name themselves (the database declares no key for it)
    rows = [dict(r, status="approved") if r["subject"].startswith("relationship:") else r for r in rows]
    ir, _ = blend.build_ir(rows, cat)
    for t in ir["tables"]:
        for c in t["columns"]:
            c.pop("hidden", None)                        # the team never hid the fact table's keys
    ir["origin"].pop("field_order", None)
    text = next(v for k, v in blend.to_live_tds(ir, cat, server).items() if "fct_claim" in k)
    ds = ET.fromstring(text)
    ds.set("caption", "Claims (Heronwood) [SYNTHETIC]")
    for tag in ("drill-paths", "field-sort-info"):
        for e in ds.findall(tag):
            ds.remove(e)
    for e in [e for e in ds if e.tag.endswith("folders-common")]:
        ds.remove(e)
    ds.find("layout").attrib.update({"dim-ordering": "alphabetic", "measure-ordering": "alphabetic"})
    cols = {c.get("name")[1:-1]: c for c in ds.findall("column")}
    for c in cols.values():
        for k in [k for k in c.attrib if k.startswith("{%s}" % USER_NS)]:
            del c.attrib[k]
        for d in c.findall("desc"):
            c.remove(d)
        if c.get("datatype") != "table":
            c.attrib.pop("caption", None)
    for name in ("paid_amt", "allowed_amt", "billed_amt", "claim_count"):     # Tableau makes numbers measures, on SUM
        cols[name].attrib.update({"role": "measure", "type": "quantitative", "aggregation": "Sum"})
    for name, cap in CAPTIONS.items():
        cols[name].set("caption", cap)
    for name, text in THIN.items():
        b._desc(cols[name], text)
    # the calculations sit after the last column, as Desktop appends them
    last = max(i for i, e in enumerate(ds) if e.tag == "column")
    for i, (name, cap, formula, agg) in enumerate(CALCS):
        attrs = {"caption": cap, "datatype": "real", "name": "[%s]" % name, "role": "measure", "type": "quantitative"}
        if agg:
            attrs["aggregation"] = agg
        col = ET.Element("column", attrs)
        ET.SubElement(col, "calculation", {"class": "tableau", "formula": formula})
        ds.insert(last + 1 + i, col)
    fc = ET.Element("folders-common")
    for fname, items in FOLDERS.items():
        f = ET.SubElement(fc, "folder", {"name": fname})
        for it in items:
            ET.SubElement(f, "folder-item", {"name": "[%s]" % it, "type": "field"})
    ds.insert([e.tag for e in ds].index("layout"), fc)
    return b._xml_text(ds)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "team - Claims.tds")
    server = sys.argv[sys.argv.index("--server") + 1] if "--server" in sys.argv else None
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(team_tds(postgres_catalog(), server))
    print(out)
