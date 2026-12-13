# SPDX-License-Identifier: Apache-2.0
"""Stage-A display rules. Load in file order so admission and exported rows stay reproducible."""
import csv
from collections import defaultdict, namedtuple
from pathlib import Path

ROWS = Path(__file__).with_name("pipeline")
Term = namedtuple("Term", "meaning type unit allowed blank grain")


def rows(path, columns, keys):
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != columns.split():
            raise ValueError(f"{path}: expected columns {columns}")
        for r in reader:
            key = tuple(r[k] for k in keys.split())
            if None in r or None in r.values() or not all(key) or key in seen:
                raise ValueError(f"{path}:{reader.line_num}: incomplete row or duplicate key {key}")
            seen.add(key)
            yield r


def load(inputs, folder=ROWS):
    domains = defaultdict(list)
    with (Path(inputs) / "status_domains.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["value"]:
                domains[r["source"], r["field"]].append(r["value"])

    terms = {}
    for r in rows(folder / "terms.csv", "key meaning type unit allowed domain_source domain_field blank_meaning grain", "key"):
        key, domain, allowed = r["key"], (r["domain_source"], r["domain_field"]), r["allowed"]
        if any(domain):
            if allowed or domain not in domains:
                raise ValueError(f"terms.csv: {key} has conflicting or unknown domain {domain}")
            allowed = "|".join(domains[domain])
        if not r["meaning"] or not r["grain"] or r["type"] not in ("date", "text", "decimal", "code"):
            raise ValueError(f"terms.csv: check meaning, grain and type of {key}")
        terms[key] = Term(r["meaning"], r["type"], r["unit"], allowed, r["blank_meaning"], r["grain"])

    anchors = {"header": "svc_from", "lines": "line_svc_from", "eligibility": "member_id"}
    mappings = {name: {} for name in anchors}
    for r in rows(folder / "columns.csv", "table source column key", "table source column"):
        table, src, key = r["table"], r["source"], r["key"]
        if table not in mappings or (key not in terms and not (key == "-" and table == "header")):
            raise ValueError(f"columns.csv: unknown table or term {r}")
        mappings[table].setdefault(src, {})[r["column"]] = None if key == "-" else key

    sources = set(terms["payer"].allowed.split("|"))
    for table, anchor in anchors.items():
        if mappings[table].keys() != sources:
            raise ValueError(f"columns.csv: {table} must cover the declared payers")
        for src, mapping in mappings[table].items():
            if list(mapping.values()).count(anchor) != 1:
                raise ValueError(f"columns.csv: {table} {src} needs exactly one {anchor}")

    adjustments, patches, releases = {}, {}, {}
    for r in rows(folder / "adjustments.csv", "id kind title what hold_code keys add_code blank_meaning", "id"):
        name, code, keys = r["id"], r["hold_code"], r["keys"]
        add, blank = r["add_code"], r["blank_meaning"]
        if (r["kind"] == "dictionary") != bool(add or blank) or (add and blank) or (not keys and (add or blank)):
            raise ValueError(f"adjustments.csv: {name} needs one change per dictionary adjustment")
        adjustments[name] = {k: r[k] for k in ("kind", "title", "what")}
        if not code and not keys:
            continue
        for key in keys.split("|"):
            if key not in terms or (code, key) in releases or code not in ("HOLD-UNKNOWN-CODE", "HOLD-BLANK", "HOLD-CONFLICT"):
                raise ValueError(f"adjustments.csv: invalid or duplicate release {name} for {code} {key}")
            releases[code, key] = name
            if add or blank:
                term = terms[key]
                if add and (code != "HOLD-UNKNOWN-CODE" or term.type != "code" or add in term.allowed.split("|")):
                    raise ValueError(f"adjustments.csv: {name} cannot add {add} to {key}")
                if blank and (code != "HOLD-BLANK" or term.blank):
                    raise ValueError(f"adjustments.csv: {name} cannot declare a blank for {key}")
                allowed = term.allowed + "|" + add if add else term.allowed
                patches.setdefault(name, {})[key] = dict(allowed=allowed, blank=blank or term.blank)
    return terms, mappings, adjustments, patches, releases
