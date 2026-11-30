#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Validate every JSON file in a Power BI Project (PBIP/PBIR) against the $schema it declares, using Microsoft's
published schemas from https://github.com/microsoft/json-schemas (not vendored here; pass the clone's path).

Run:  python pbir_schema_check.py JSON_SCHEMAS_CLONE PBIP_FOLDER
Needs jsonschema>=4.18. A pass means "valid against the published schemas", a static check: it doesn't prove
Power BI Desktop opens the project or draws the visuals.
"""
import json
import os
import sys

from jsonschema import Draft7Validator
from referencing import Registry, Resource

PREFIX = "https://developer.microsoft.com/json-schemas/"


def registry(clone):
    def retrieve(uri):
        if not uri.startswith(PREFIX):
            raise LookupError(uri)
        path = os.path.join(clone, uri[len(PREFIX):].split("#")[0])
        with open(path, encoding="utf-8") as f:
            return Resource.from_contents(json.load(f))
    return Registry(retrieve=retrieve)


def check(clone, folder):
    reg, results = registry(clone), []
    for root, _dirs, files in os.walk(folder):
        for fn in sorted(files):
            if not (fn.endswith(".json") or fn.endswith(".pbir") or fn.endswith(".pbism") or fn.endswith(".pbip")):
                continue
            p = os.path.join(root, fn)
            doc = json.load(open(p, encoding="utf-8"))
            uri = doc.get("$schema") if isinstance(doc, dict) else None
            if not uri:
                results.append((p, None, ["no $schema declared"]))
                continue
            schema = reg.get_or_retrieve(uri).value.contents
            v = Draft7Validator(schema, registry=reg)
            errs = ["%s: %s" % ("/".join(str(x) for x in e.absolute_path), e.message[:200]) for e in v.iter_errors(doc)]
            results.append((p, uri, errs))
    return results


if __name__ == "__main__":
    bad = 0
    for p, uri, errs in check(sys.argv[1], sys.argv[2]):
        print(("PASS " if not errs else "FAIL ") + os.path.relpath(p, sys.argv[2]) + ("" if not uri else "  (" + uri[len(PREFIX):] + ")"))
        for e in errs[:10]:
            print("    " + e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)
