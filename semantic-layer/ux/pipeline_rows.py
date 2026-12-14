# SPDX-License-Identifier: Apache-2.0
"""Stage-A display rules. Load in file order so admission and exported rows stay reproducible."""
import csv
import sys
from collections import defaultdict, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rowkit"))
from rowkit import Rows  # noqa: E402

ROWS = Path(__file__).with_name("rows") / "pipeline"
Term = namedtuple("Term", "meaning type unit allowed blank grain")


def unique_rows(tables, table, *keys):
    seen = set()
    for row in tables.table(table):
        key = tuple(row[k] for k in keys)
        if not all(key) or key in seen:
            raise ValueError(f"{tables.folder}/{table}.csv: empty or duplicate key {key}")
        seen.add(key)
        yield row


def load(inputs, folder=ROWS):
    domains = defaultdict(list)
    with (Path(inputs) / "status_domains.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["value"]:
                domains[r["source"], r["field"]].append(r["value"])

    tables = Rows(folder, strict=True)
    terms = {}
    grains = {"row", "claim version", "claim adjustment", "claim line", "member", "coverage span"}
    for r in unique_rows(tables, "terms", "key"):
        key, allowed = r["key"], r["allowed"]
        if r["allowed_from"]:
            domain = tuple(r["allowed_from"].split(":", 1))
            if allowed or domain not in domains:
                raise ValueError(f"terms.csv: {key} has conflicting or unknown domain {domain}")
            allowed = "|".join(domains[domain])
        if not r["meaning"] or r["grain"] not in grains or r["type"] not in ("date", "text", "decimal", "code"):
            raise ValueError(f"terms.csv: check meaning, grain and type of {key}")
        if (r["unit"] != ("USD" if r["type"] == "decimal" else "")) or (allowed and r["type"] != "code"):
            raise ValueError(f"terms.csv: incompatible unit or domain for {key}")
        terms[key] = Term(r["meaning"], r["type"], r["unit"], allowed, r["blank_meaning"], r["grain"])

    anchors = {"header": "svc_from", "lines": "line_svc_from", "eligibility": "member_id"}
    mappings = {name: {} for name in anchors}
    for r in unique_rows(tables, "mappings", "table", "source", "column"):
        table, src, key = r["table"], r["source"], r["key"]
        if table not in mappings or (key not in terms and not (key == "-" and table == "header")):
            raise ValueError(f"mappings.csv: unknown table or term {r}")
        mappings[table].setdefault(src, {})[r["column"]] = None if key == "-" else key

    if "payer" not in terms:
        raise ValueError("terms.csv: payer is required")
    sources = set(terms["payer"].allowed.split("|"))
    for table, anchor in anchors.items():
        if mappings[table].keys() != sources:
            raise ValueError(f"mappings.csv: {table} must cover the declared payers")
        for src, mapping in mappings[table].items():
            if list(mapping.values()).count(anchor) != 1:
                raise ValueError(f"mappings.csv: {table} {src} needs exactly one {anchor}")

    adjustments, patches, fixes = {}, {}, []
    edited = set()
    for r in unique_rows(tables, "adjustments", "id"):
        name, kind = r["id"], r["kind"]
        add, blank, keys = r["add_code"], r["blank_meaning"], r["keys"]
        if kind not in ("dictionary", "intake", "policy") or not r["title"]:
            raise ValueError(f"adjustments.csv: check kind and title for {name}")
        adjustments[name] = {k: r[k] for k in ("kind", "title", "what")}
        if r["in_all_fixes"]:
            fixes.append(name)
        if kind != "dictionary":
            if keys or add or blank:
                raise ValueError(f"adjustments.csv: {name} cannot edit the dictionary")
            continue
        changes = patches[name] = {}
        if not keys:
            raise ValueError(f"adjustments.csv: {name} needs a dictionary key")
        for key in keys:
            if key not in terms or key in edited or bool(add) == bool(blank):
                raise ValueError(f"adjustments.csv: {name} needs a known key once and one change per key ({key})")
            edited.add(key)
            term = terms[key]
            if add and (term.type != "code" or not term.allowed or "|" in add or add in term.allowed.split("|")):
                raise ValueError(f"adjustments.csv: {name} cannot add {add} to {key}")
            if blank and term.blank:
                raise ValueError(f"adjustments.csv: {name} cannot declare a blank for {key}")
            allowed = term.allowed + "|" + add if add else term.allowed
            changes[key] = dict(allowed=allowed, blank=blank or term.blank)
    return terms, mappings, adjustments, patches, tuple(fixes)
