# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A question-model layer from a DERPYBase example's semantic rows (dictionary.csv + measures.csv). EXPERIMENT.

Measures: subject = the measure's name, caption = its label. Dimensions: subject = table.field, caption = the field
name made readable the way a BI tool shows it by default ('primary_fur' -> 'Primary fur', 'hotel_id' -> 'Hotel';
a generic name such as 'name' takes its table: 'Hotel name'), values = the dictionary's allowed list. The meaning
column rides along as 'description' (unused by v0, so the first blind run is the plain model).
"""
import csv
import os
import re

TAILS = {"id", "code", "key"}
GENERIC = {"name", "meaning", "date", "group", "note", "round", "year", "month", "quarter", "weekday", "city"}


def readable(table, field):
    w = [x for x in field.split("_") if x]
    if len(w) > 1 and w[-1] in TAILS:
        w = w[:-1]
    if len(w) == 1 and w[0] in GENERIC and not table.startswith("fact_"):
        ent = [x for x in re.sub(r"^(dim|fact)_", "", table).split("_") if x]
        w = ent + w
    s = " ".join(w)
    return s[:1].upper() + s[1:]


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def layer_from_semantic(sem_dir):
    fields = []
    for r in read(os.path.join(sem_dir, "measures.csv")):
        fields.append({"subject": r["name"], "kind": "measure", "caption": r["label"], "description": r["meaning"]})
    for r in read(os.path.join(sem_dir, "dictionary.csv")):
        if r["role"] not in ("dimension", "attribute", "date"):
            continue
        fields.append({"subject": "%s.%s" % (r["table"], r["field"]), "kind": "dimension",
                       "caption": readable(r["table"], r["field"]), "description": r["meaning"],
                       "values": [v for v in r["allowed"].split("|") if v]})
    return {"fields": fields}
