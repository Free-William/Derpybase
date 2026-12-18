#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Fetch Gearwell's metadata shelf and check every file against metadata/sources.csv.

    python fetch_metadata.py --out /tmp/meta

The shelf is not kept in the repo (about 9 MB of code systems and groupers). This script rebuilds it from where each
file lives, then checks each file's sha256 against its row in metadata/sources.csv, so a changed upstream table is
reported rather than silently used. Downloaded code is never run: Python packages are read as text (their literal
tables), and FHIR packages as JSON.

Rows of metadata/sources.csv, by `how`:
  download             the file as published (Tuva Project public resources on S3)
  copy_from_wheel      a CSV inside a PyPI wheel (hccinfhir)
  read_python_literals tables written as Python literals in a PyPI wheel (comorbidipy), read with ast
  read_fhir_packages   profile elements and code systems from FHIR npm packages (one profile family left out by a project rule)
  headers              CCLF column names from the Tuva Project's synthetic CCLF repo, kept in metadata/cclf_layouts
"""
import argparse
import ast
import csv
import glob
import hashlib
import io
import json
import os
import sys
import tarfile
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = os.path.join(HERE, "metadata", "sources.csv")
WHEELS = {"comorbidipy": "0.8.0", "hccinfhir": "0.5.0"}
FHIR = {"hl7.fhir.us.carin-bb": "2.1.0", "hl7.fhir.us.davinci-pdex": "2.1.0", "hl7.fhir.us.davinci-atr": "2.1.0",
        "hl7.terminology.r4": "7.0.1"}


def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def write(out, rel, data):
    p = os.path.join(out, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)


def wheel(name):
    meta = json.loads(get("https://pypi.org/pypi/%s/%s/json" % (name, WHEELS[name])))
    url = next(u["url"] for u in meta["urls"] if u["filename"].endswith(".whl"))
    return zipfile.ZipFile(io.BytesIO(get(url)))


def rows_csv(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def comorbidipy(out):
    z = wheel("comorbidipy")
    maps, hfrs, weights = [], {}, []
    for name in z.namelist():
        if not name.endswith(".py"):
            continue
        tree = ast.parse(z.read(name).decode("utf-8"))
        cur = None
        for n in tree.body:
            if not isinstance(n, ast.Assign):
                continue
            tg = n.targets[0]
            if isinstance(tg, ast.Name) and tg.id == "tmpn":
                cur = ast.literal_eval(n.value)
            elif isinstance(tg, ast.Name) and tg.id == "hfrs_mapping":
                hfrs = ast.literal_eval(n.value)
            elif isinstance(tg, ast.Subscript) and isinstance(tg.value, ast.Subscript) and cur is not None:
                for code in ast.literal_eval(n.value):
                    maps.append((cur, ast.literal_eval(tg.slice), code))
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript) and isinstance(n.value, ast.Dict):
                s = n.targets[0].slice
                if isinstance(s, ast.Constant):
                    d = ast.literal_eval(n.value)
                    fam = "charlson" if "ami" in d else "elixhauser"
                    weights += [(fam, s.value, k, v) for k, v in d.items()]
    write(out, "comorbidipy/comorbidity_maps.csv", rows_csv(["map", "category", "icd_prefix"], maps))
    write(out, "comorbidipy/hfrs_points.csv", rows_csv(["icd_prefix", "points"], sorted(hfrs.items())))
    write(out, "comorbidipy/comorbidity_weights.csv", rows_csv(["score", "weighting", "category", "weight"], weights))


def hccinfhir(out, files):
    z = wheel("hccinfhir")
    for f in files:
        write(out, "hccinfhir/" + f, z.read("hccinfhir/data/" + f))


def fhir(out):
    el, cs = [], []
    for name, ver in sorted(FHIR.items()):
        pkg = "%s-%s" % (name, ver)
        tgz = tarfile.open(fileobj=io.BytesIO(get("https://registry.npmjs.org/%s/-/%s-%s.tgz" % (name, name, ver))))
        for m in sorted(tgz.getmembers(), key=lambda m: m.name):
            if not (m.name.startswith("package/") and m.name.count("/") == 1 and m.name.endswith(".json")):
                continue
            try:
                r = json.loads(tgz.extractfile(m).read().decode("utf-8"))
            except (ValueError, AttributeError):
                continue
            rt = r.get("resourceType")
            if rt == "StructureDefinition" and r.get("kind") == "resource":
                if "priorauth" in (r.get("name") or "").lower():
                    continue   # left out by a standing project rule
                for e in (r.get("differential") or {}).get("element", []):
                    el.append([pkg, r.get("name"), r.get("type"), e.get("path"), e.get("sliceName", ""),
                               e.get("min", ""), e.get("max", ""), "1" if e.get("mustSupport") else "0",
                               "|".join(t.get("code", "") for t in e.get("type", [])),
                               (e.get("binding") or {}).get("valueSet", ""), (e.get("binding") or {}).get("strength", ""),
                               (e.get("short") or "").replace("\n", " ")[:200]])
            elif rt == "CodeSystem" and any(k in pkg for k in ("carin", "pdex", "atr")):
                def walk(items, parent=""):
                    for c in items:
                        cs.append([pkg, r.get("name"), r.get("url"), c.get("code"), (c.get("display") or "")[:200], parent])
                        walk(c.get("concept", []), c.get("code"))
                walk(r.get("concept", []))
    write(out, "fhir/fhir_profile_elements.csv", rows_csv(
        ["package", "profile", "resource", "path", "slice", "min", "max", "must_support", "types", "value_set",
         "strength", "short"], el))
    write(out, "fhir/fhir_code_systems.csv", rows_csv(["package", "code_system", "url", "code", "display", "parent"], cs))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", help="one set: tuva, comorbidipy, hccinfhir, fhir or cclf_layouts")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(SOURCES, encoding="utf-8")))
    sets = {r["set"] for r in rows} if not a.only else {a.only}
    for r in rows:
        if r["set"] in sets and r["how"] == "download":
            write(a.out, r["file"], get(r["source"]))
        elif r["set"] in sets and r["how"] == "headers":
            # header rows only, read once from the Tuva Project's synthetic CCLF repo and kept beside this script
            write(a.out, r["file"], open(os.path.join(HERE, "metadata", r["file"]), "rb").read())
    if "comorbidipy" in sets:
        comorbidipy(a.out)
    if "hccinfhir" in sets:
        hccinfhir(a.out, [os.path.basename(r["file"]) for r in rows if r["set"] == "hccinfhir"])
    if "fhir" in sets:
        fhir(a.out)
    bad = same = missing = 0
    for r in rows:
        if r["set"] not in sets:
            continue
        p = os.path.join(a.out, r["file"])
        if not os.path.exists(p):
            missing += 1
            print("missing  %s" % r["file"])
            continue
        if hashlib.sha256(open(p, "rb").read()).hexdigest() == r["sha256"]:
            same += 1
        else:
            bad += 1
            print("changed  %s (upstream differs from the row; check before use)" % r["file"])
    print("%d files match their rows, %d changed, %d missing" % (same, bad, missing))
    return 1 if bad or missing else 0


if __name__ == "__main__":
    sys.exit(main())
